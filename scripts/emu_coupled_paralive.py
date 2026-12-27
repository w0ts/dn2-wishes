"""paralive: PARA chords played live on the KEYBOARD, through the ColdFire's own UI, ISR and allocator, OS 1.12
(2026-11-18; the unit, v0.59.1: stale chords, members ending a frame after they joined, key-ups that never released a
member; docs/design/dsp-load/paraphonic-onevoice.md section 10).

Track 3 plays ANALOG 2 (MACHINE SEL's commit) with PARA ON, KEYBOARD on; the trig keys 9..16 (one panel group) are
the notes. The ColdFire runs alone (the coupled harness with dsp=False: the UI, the sequencer and the audio ISR are
the build's own); the DSP's telemetry (its per-slot cost, link.c smp_tlm_cost, and when it came, smp_room_at) is the
one stand-in, written here as an idle packet would write it (check C). Checks, each a FAIL on main f9d570db:

 A  joins: N keys (3, 4, 6, 8) pressed 0, 1, 5 and 20 ms apart (0: one panel message with every key): one chord start
    and N - 1 joins, N notes in the chord's places, every one sounding; after 30 periods held every place still HELD
    (main: the joined notes' HELD went at the next frame: pv_final's "no key held" test read stock's ARP key list)
 B  key-up: a member's key up: that place alone ends (pv_rels + 1), the chord held, no note-off; the leader's key up:
    the chord held, the leader's note-off kept back; the last key up: the chord's note-off goes out (pv_kept clear),
    nothing held, the track's next note starts a new chord
 C  the end: a chord with nothing held stays live for the DSP (its row unchanged) while the DSP reports its slot
    sounding (a release tail), and ends (live 0, its row zero) once a report that came after the release says it is
    quiet (main: live forever, its row read every frame)
 F  (2026-12-18, the DN2 on 1.1.0 and 1.1.1) the first key pressed again: keys 1 and 2 held, 1 up, 1 down, 1 up, 2 up (and
    2 up first): the chord ends, its note-off out, the next key starts a new chord (until then place 0 stayed held for
    ever); on ANALOG 2 and on JUNO
 G  the STOP key with a chord held: one STOP leaves it held, as stock leaves a held key's note; the second (stock's
    stop-all) lets it go, keys down or up, the first key pressed again or not, and the next key starts a new chord that
    ends by its key-up (until then the track stayed silent: its notes joined the dead chord); on both engines
 H  (2026-12-18) one STOP with notes the sequencer plays (real trigs on steps 1 and 2, PLAY, STOP; their notes and
    lengths as a lock would set them), PARA OFF for stock's own answer, then ON: long and INF notes end at once, in the
    chord as stock's own; a key held through it goes on; the ARP's overlapping notes end; PLAY again starts a new chord
    (until then a joined note played its whole length on, an INF one for ever); on both engines
 I  (2026-12-18, the DN2: in every 16th chord the joined note was missing for the chord's whole length) chords in a row, so
    that a chord's number and its places' wrap round: 40 plain ones, each ended before the next; with the one before still
    releasing; the first note pressed again; the joined note pressed again; UNISON 3; on both engines. Each frame the
    ColdFire writes goes through the DSP's own PARA pass (dnfw.perc.program para_prepass in its model, the program the
    SHARC runs): in every chord and every copy each joined note of the frame's row has its shadow, of that chord's and
    place's number. (Until then one chord a run was all any check played through both, and the rows the DSP-only checks
    write by hand had the number 1.) The plain runs play on VOICES 1, one slot, so its numbers wrap (2.1: JUNO and
    ANALOG 2 keep the track's VOICES; on DYN every chord took the next slot and no number wrapped)
 J  (2026-12-18, the User: a note let go stops while the others go on) keys C, E, G let go one by one in four orders: each
    note's place plays on in the DSP's PARA pass for 33 ms after its key-up and is gone by 60 ms, the first note's own
    render too (its fade begun), the others play on, the chord held; three keys lifted within 30 ms: every place stays for
    the release tail; the first note pressed again after it has gone plays from a joined place; on both engines
 D  pv_dirty: gone (main: 0xFFFF, set and never read or cleared)
 E  the ARP's key list: no ARP, so stock's list (0x4059D868, what 0x4002a3a6 reads) stays empty with keys held (the
    cause of A, measured)
--dsp: the DSP too (the coupled harness's DSP block, its own telemetry): one 3-note chord held, its keys up, the chord
must end by the DSP's own report, its shadows' pool blocks all free again (about 11 s a period: one chord only).
--measure: the audio ISR's instructions a frame (every instruction, by function) at rest after the chords, and with
4 and 16 chords held (the chord table written as N held chords of 4 / 8 notes before every frame: the same state each
frame, on main and on the fix).

Usage (bench, the build's own snapshot):
  python -u scripts/emu_coupled_paralive.py --build X.syx --stock 1.12.syx --snapshot S [--measure] [--json OUT]"""

from __future__ import annotations

import argparse
import bisect
import collections
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
SN = importlib.import_module("emu_coupled_stocknote")       # its smoother model, keys and addresses
EC = importlib.import_module("emu_coupled")

TRACK = 2                                    # track 3 (the gate's parachord track: Multimode filter)
A2, JUNO = 51, 57
K_STOP = 21                                  # emu_coupled_seqnote.K_STOP
K_RECORD, K_PLAY, SEQ_PATTERN, STEP_FLAGS = 19, 20, 0x42C5B9A0, 1701   # (emu_f2_seq: a track's step flags, 2 bytes a step, bit 0 a trig)
ARP_LEN = 354                                # the sound's ARP length (0x40026a66)
EVENT_AT = 0x40026992                        # the ISR about to read the note event (a2: +2 the note, +4 its LEN; d3 the track)
MOD_AT = 20 + 2 * 37                         # the sound's MOD (PARA) value
ARP_AT = 351                                 # the sound's ARP on byte (0x40029cd4 tstb 351(a1): the list kept only then)
KEYS_LIST = 0x4059D868                       # stock's per-track ARP key list (0x4002a3a6 reads it)
OWNER = 0x80005308
STOCK_HELD = 0x4059DD1C                      # stock's held slots (a key-held note's slot until its key-up)
VSOUND = 0x800052A8
PERIOD_MS = 2 / 3
CHORD, HEAD, PLACES = 168, 4, 10            # one.h pv_chord (2026-11-30: each place's note flags seq pitch at 8 + 4 k)
HELD, SOUND, USED = 2, 4, 1
KEY_CODES = list(range(SN.NOTE_KEY, SN.NOTE_KEY + 8))   # trig keys 9..16: one panel group (codes 33..40)
OK: list[bool] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    OK.append(bool(ok))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), flush=True)
    return bool(ok)


class Live:
    def __init__(self, a):
        self.c = EC.Coupled(a.build, a.snapshot, a.stock, verbose=False, dsp=a.dsp)
        self.c.watchdog()
        SN.install_smoother_model(self.c)
        self.P = self.c.panel.panelin
        self.lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
        self.down = 0                            # the group's keys held now

    # -- state ---------------------------------------------------------------------------------------------------
    def n(self, name: str) -> int:
        return self.c.long(self.lay[name]) if name in self.lay else -1

    def counts(self) -> dict:
        return {k: self.n("pv_" + k) for k in ("starts", "joins", "rels", "nets", "lens", "drops", "lost", "taken")}

    def chord(self, s: int) -> dict:
        raw = self.c.read(self.lay["pv_ch"] + CHORD * s, CHORD)
        places = []
        for k in range(PLACES):
            note, fl = raw[8 + HEAD * k], raw[9 + HEAD * k]
            if fl & USED:
                places.append((note, fl))
        return {"live": raw[0], "track": raw[1], "places": places}

    def cur(self) -> int:
        return self.c.read(self.lay["pv_cur"] + TRACK, 1)[0] - 1

    def frame_row(self, s: int) -> list[int]:
        """the 12 halfwords pv_out wrote into voice S's words 50..61 of the smoother's output (the frame's source),
        as the last ISR left them"""
        return list(struct.unpack(">12H", self.c.read(SN.SM_OUT + 2 * (17 + 101 * s + 50), 24)))

    # -- the panel -----------------------------------------------------------------------------------------------
    def keys(self, codes: list[int], on: bool) -> None:
        """the keys CODES down (or up) in one panel message (the group's other held keys kept)"""
        ch = (codes[0] - 1) // 8
        bits = 0
        for code in codes:
            assert (code - 1) // 8 == ch
            bits |= 1 << ((code - 1) % 8)
        self.down = (self.down | bits) if on else (self.down & ~bits)
        self.c.machine.pc = self.P.buttons(self.c.machine.m, self.c.panel.profile, ch, self.down)

    def tap(self, code: int) -> None:
        ch, bit = divmod(code - 1, 8)
        self.c.machine.pc = self.P.press(self.c.machine.m, self.c.panel.profile, ch, bit)
        self.c.periods(3)
        self.c.machine.pc = self.P.release(self.c.machine.m, self.c.panel.profile, ch, bit)
        self.c.periods(3)

    def setup(self) -> None:
        c = self.c
        c.periods(8)
        owner = c.call(SN.OWNER_FN)[0]
        c.call(self.lay["smp_machine_commit"], owner + 0xF4, TRACK, A2, 1, 1)
        c.periods(2)
        self.snd = c.long(SN.KIT) + 52 + SN.STRIDE * TRACK
        c.poke(self.snd + MOD_AT, struct.pack(">H", 3 << 8))
        c.periods(4)
        ch, bit = divmod(SN.TRK - 1, 8)
        c.machine.pc = self.P.press(c.machine.m, c.panel.profile, ch, bit)
        c.periods(3)
        self.tap(SN.TRIG1 + TRACK)
        c.machine.pc = self.P.release(c.machine.m, c.panel.profile, ch, bit)
        c.periods(4)
        if not c.read(SN.KB_ON, 1)[0]:
            self.tap(SN.KEYBOARD)
        c.periods(4)
        print(f"  track 3: type {c.read(self.snd + 0xDE, 1)[0]}, MOD {c.read(self.snd + MOD_AT, 2).hex()}, ARP byte "
              f"{c.read(self.snd + ARP_AT, 1)[0]}, KEYBOARD {c.read(SN.KB_ON, 1)[0]}", flush=True)

    def telemetry(self, s: int, cost16: int) -> None:
        """an idle packet's telemetry as link.c stores it: slot S's cost / 16, every other slot at rest, now"""
        costs = [0] * 16
        costs[s] = cost16
        self.c.poke(self.lay["smp_tlm_cost"], struct.pack(">16H", *costs))
        self.c.poke(self.lay["smp_room_at"], struct.pack(">I", self.n("smp_periods") | 1))


def one_chord(L: Live, n: int, ms: float, rep: dict) -> None:
    c = L.c
    name = f"{n} notes {ms:g} ms apart"
    codes = KEY_CODES[:n]
    before = L.counts()
    gap = round(ms / PERIOD_MS)
    if gap == 0:
        L.keys(codes, True)
        c.periods(2)
    else:
        for code in codes:
            L.keys([code], True)
            c.periods(gap)
    c.periods(30)
    after = L.counts()
    s = L.cur()
    ch = L.chord(s) if s >= 0 else {"live": 0, "places": []}
    starts, joins = after["starts"] - before["starts"], after["joins"] - before["joins"]
    keys_list = c.long(KEYS_LIST + 4 * TRACK)
    r = {"starts": starts, "joins": joins, "slot": s, "places": ch["places"], "arp_list": keys_list}
    check(f"A {name}: one start, {n - 1} joins, {n} notes sounding",
          starts == 1 and joins == n - 1 and len(ch["places"]) == n and all(f & SOUND for _, f in ch["places"]),
          f"starts {starts}, joins {joins}, slot {s}, places {ch['places']}")
    check(f"A {name}: after 30 periods every note still HELD", len(ch["places"]) == n
          and all(f & HELD for _, f in ch["places"]), f"flags {[f for _, f in ch['places']]}")
    check(f"E {name}: stock's ARP key list empty (no ARP)", keys_list == 0, f"{keys_list:#x}")
    # B: a member's key up, then the leader's, then the rest
    lead_note = ch["places"][0][0] if ch["places"] else None
    member = codes[1]
    rels0 = L.n("pv_rels")
    L.keys([member], False)
    c.periods(4)
    ch1 = L.chord(s) if s >= 0 else {"places": []}
    held1 = [f & HELD != 0 for _, f in ch1["places"]]
    kept = L.n("pv_kept")
    check(f"B {name}: a member's key up ends that note alone", L.n("pv_rels") - rels0 == 1 and len(held1) == n
          and not held1[1] and all(held1[:1] + held1[2:]) and L.cur() == s and not kept & (1 << s),
          f"rels +{L.n('pv_rels') - rels0}, held {held1}, cur {L.cur()}, kept {kept:#x}")
    L.keys([codes[0]], False)
    c.periods(4)
    ch2 = L.chord(s) if s >= 0 else {"places": []}
    held2 = [f & HELD != 0 for _, f in ch2["places"]]
    kept = L.n("pv_kept")
    if n > 2:
        check(f"B {name}: the leader's key up: the chord held, its note-off kept back",
              L.cur() == s and bool(kept & (1 << s)) and not held2[0] and all(held2[2:]),
              f"cur {L.cur()}, kept {kept:#x}, held {held2}")
    L.keys(codes, False)
    c.periods(6)
    ch3 = L.chord(s) if s >= 0 else {"places": []}
    kept = L.n("pv_kept")
    stock_held = c.long(STOCK_HELD)
    check(f"B {name}: the last key up: the note-off out, nothing held, stock's slot let go",
          not kept & (1 << s) and not any(f & HELD for _, f in ch3["places"]) and L.cur() < 0
          and not stock_held & (1 << s), f"kept {kept:#x}, flags {[f for _, f in ch3['places']]}, cur {L.cur()}, "
                                         f"stock's held slots {stock_held:#06x}")
    r.update({"lead": lead_note, "after_member_up": held1, "after_leader_up": held2,
              "rels": L.n("pv_rels") - rels0})
    # C: the end of the chord, by the DSP's reports (one a period, as link.c stores an idle packet's)
    row_live = L.frame_row(s)

    def report(cost16):
        return lambda cc: L.telemetry(s, cost16)
    busy, quiet = 20000 // 16, 200                   # a chord's tail (the unit: 1,446..2,807); at rest (166..230)
    c.periods(30, each=report(busy))
    c.periods(20, each=report(quiet))            # a dip shorter than the 48 quiet reports in a row
    c.periods(4, each=report(busy))
    live_busy, row_busy = L.chord(s)["live"], L.frame_row(s)
    check(f"C {name}: released, the DSP reporting its tail (a 20-report dip in it): the row kept for the DSP",
          live_busy != 0 and row_busy == row_live and row_busy[0] & 0x8000 != 0,
          f"live {live_busy}, row {[hex(x) for x in row_busy[:4]]}..")
    c.periods(60)                                # no report (the telemetry stopped): nothing ends
    live_stale = L.chord(s)["live"]
    c.periods(60, each=report(quiet))
    end = L.chord(s)
    row_end = L.frame_row(s)
    check(f"C {name}: no report: kept; 60 quiet reports in a row: the chord ends, its row zero",
          live_stale != 0 and end["live"] == 0 and not any(row_end),
          f"live {live_stale} then {end['live']}, row {[hex(x) for x in row_end[:4]]}..")
    r.update({"live_busy": live_busy, "live_end": end["live"]})
    rep.setdefault("chords", {})[name] = r
    c.periods(10)


def machine(L: Live, ty: int) -> None:
    """MACHINE SEL's commit of TY on the track, PARA ON"""
    c = L.c
    owner = c.call(SN.OWNER_FN)[0]
    c.call(L.lay["smp_machine_commit"], owner + 0xF4, TRACK, ty, 1, 1)
    c.periods(2)
    c.poke(L.snd + MOD_AT, struct.pack(">H", 3 << 8))
    c.periods(4)


def next_chord(L: Live) -> tuple[bool, str]:
    """the track's next key starts a chord of its own and its key-up ends it"""
    c = L.c
    n0 = L.counts()
    L.keys([KEY_CODES[4]], True)
    c.periods(6)
    s = L.cur()
    n1 = L.counts()
    ch = L.chord(s) if s >= 0 else {"live": 0, "places": []}
    L.keys([KEY_CODES[4]], False)
    c.periods(6)
    ok = (n1["starts"] - n0["starts"] == 1 and n1["joins"] == n0["joins"] and ch["live"] == 1 and len(ch["places"]) == 1
          and L.cur() < 0 and L.chord(s)["live"] != 1)
    return ok, f"starts +{n1['starts'] - n0['starts']}, joins +{n1['joins'] - n0['joins']}, slot {s}, {ch['places']}"


def again(L: Live, name: str, rep: dict) -> None:
    """F: the first key pressed again, G: STOP once and twice with a chord held"""
    c = L.c
    k1, k2 = KEY_CODES[0], KEY_CODES[2]

    def do(steps, gap=8):
        for code, on in steps:
            L.keys([code], on)
            c.periods(gap)
    for what, ups in (("1 up, 2 up", (k1, k2)), ("2 up, 1 up", (k2, k1))):
        do([(k1, True), (k2, True), (k1, False), (k1, True)])
        s = L.cur()
        both = [bool(f & HELD) for _, f in L.chord(s)["places"]] if s >= 0 else []
        do([(x, False) for x in ups])
        left = L.chord(s)["live"] if s >= 0 else -1
        cur, kept = L.cur(), L.n("pv_kept")
        ok, text = next_chord(L)
        rep.setdefault("again", {})[f"{name} {what}"] = {"live": left, "next": ok}
        check(f"F {name}: keys 1, 2 down, 1 up, 1 down again, then {what}: the chord ends, the next key starts a new one",
              both == [True, True] and left != 1 and cur < 0 and kept == 0 and ok,
              f"held {both}, then live {left}, cur {cur}, kept {kept:#x}; next: {text}")
        c.periods(10)
    for what, steps, down in (("keys down", [(k1, True), (k2, True)], (k1, k2)),
                              ("1 up and down again", [(k1, True), (k2, True), (k1, False), (k1, True)], (k1, k2)),
                              ("1 up, down, up", [(k1, True), (k2, True), (k1, False), (k1, True), (k1, False)], (k2,))):
        do(steps)
        s = L.cur()
        L.tap(K_STOP)
        c.periods(6)
        one = L.cur() == s and L.chord(s)["live"] == 1
        L.tap(K_STOP)
        c.periods(6)
        two = L.cur() < 0 and L.chord(s)["live"] != 1 and L.n("pv_kept") == 0
        do([(x, False) for x in down])
        ok, text = next_chord(L)
        rep.setdefault("stop", {})[f"{name} {what}"] = {"held_after_one": one, "gone_after_two": two, "next": ok}
        check(f"G {name}, {what}: one STOP leaves the chord held, the second lets it go, the next key starts a new one",
              s >= 0 and one and two and ok, f"after one held {one}, after two gone {two}; next: {text}")
        c.periods(10)


def one_stop(L: Live, ty: int, name: str, rep: dict) -> None:
    """H: one STOP with notes of the sequencer's in the chord"""
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A2, UC_M68K_REG_D3
    c = L.c
    lock = {"notes": (), "len": 0}
    key = KEY_CODES[4]

    def on_event(uc, at, size, user):                   # (the trigs' notes and lengths, as a lock on each step sets them)
        a2 = uc.reg_read(UC_M68K_REG_A2)
        if lock["notes"] and uc.reg_read(UC_M68K_REG_D3) == TRACK and bytes(uc.mem_read(a2 + 4, 1)) != b"\x7f":
            uc.mem_write(a2 + 2, bytes([lock["notes"][0]]))
            uc.mem_write(a2 + 4, bytes([lock["len"]]))
            lock["notes"] = lock["notes"][1:]
    hook = c.uc.hook_add(UC_HOOK_CODE, on_event, begin=EVENT_AT, end=EVENT_AT)
    c.machine.flush()                                   # (code translated before the hook would run without it)
    flags = c.long(SEQ_PATTERN) + STEP_FLAGS * TRACK
    words = lambda: struct.unpack(">16H", c.read(flags, 32))    # noqa: E731
    if c.read(SN.KB_ON, 1)[0]:
        L.tap(SN.KEYBOARD)
    L.tap(K_RECORD)                                     # GRID RECORDING: trigs on steps 1 and 2 by their keys
    c.periods(10)
    for k in (0, 1):
        if not words()[k] & 1:
            L.tap(SN.TRIG1 + k)
            c.periods(10)
    L.tap(K_RECORD)
    c.periods(6)
    L.tap(SN.KEYBOARD)
    two = words()
    placed = [k for k in range(16) if two[k] & 1]
    check(f"H {name}: trigs on steps 1 and 2", placed[:2] == [0, 1], f"trigs on steps {[k + 1 for k in placed]}")

    def trigs(on):                                      # (the other steps' trigs off)
        c.poke(flags, struct.pack(">16H", *(w if on and k < 2 else w & ~1 for k, w in enumerate(two))))

    def held():
        """stock's held slots of the track, the notes the chord holds"""
        own = struct.unpack(">16I", c.read(OWNER, 64))
        s = L.cur()
        return (sum(1 for v in range(16) if c.long(STOCK_HELD) >> v & 1 and own[v] == TRACK),
                [n for n, f in L.chord(s)["places"] if f & HELD] if s >= 0 else [])
    out = {}
    for what, para, length, arp, with_key in (("long", 0, 100, 0, 0), ("INF", 0, 127, 0, 0), ("long", 3, 100, 0, 0),
                                              ("INF", 3, 127, 0, 0), ("INF, a key held", 3, 127, 0, 1),
                                              ("the ARP's", 0, 14, 1, 2), ("the ARP's", 3, 14, 1, 2)):
        if ty != A2 and not para:                       # (stock's own answer once)
            continue
        c.poke(L.snd + MOD_AT, struct.pack(">H", para << 8))
        c.poke(L.snd + ARP_AT, bytes([arp]))
        arp_len = c.read(L.snd + ARP_LEN, 1)
        if arp:
            c.poke(L.snd + ARP_LEN, bytes([100]))       # longer than the ARP's step: its notes overlap
        trigs(not arp)
        c.periods(4)
        lock.update(notes=() if arp else (60, 64), len=length)
        if with_key == 1:
            L.keys([key], True)
            c.periods(8)
        L.tap(K_PLAY)
        if with_key == 2:
            c.periods(30)
            L.keys([KEY_CODES[0], KEY_CODES[2]], True)
        c.periods(700 if arp else 300)
        was = held()
        starts = L.n("pv_starts")
        L.tap(K_STOP)
        c.periods(4)
        now = held()
        c.periods(60)
        later = held()
        good = was[0] >= 1 and not was[1] if not para else (len(was[1]) >= 2 if arp else {60, 64} <= set(was[1]))
        if with_key == 1:
            want = [was[1][0]] if was[1] else None
            good &= len(was[1]) == 3 and now[1] == later[1] == want and L.n("pv_starts") == starts
            L.keys([key], False)
            c.periods(6)
            good &= held() == (0, [])
        else:
            good &= now == later == (0, []) and not any(L.chord(s)["live"] == 1 for s in range(16))
        if with_key == 2:
            L.keys([KEY_CODES[0], KEY_CODES[2]], False)
            c.periods(6)
        again_ok, text = True, "-"
        if para and not arp:                            # PLAY again: step 1 starts a chord, step 2 joins it
            n0 = L.counts()
            lock.update(notes=(60, 64), len=100)
            L.tap(K_PLAY)
            c.periods(300)
            n1 = L.counts()
            text = f"starts +{n1['starts'] - n0['starts']}, joins +{n1['joins'] - n0['joins']}, {held()}"
            again_ok = n1["starts"] - n0["starts"] == 1 and n1["joins"] - n0["joins"] == 1 and held()[1] == [60, 64]
            L.tap(K_STOP)
            c.periods(6)
            again_ok &= held() == (0, [])
        c.poke(L.snd + ARP_AT, b"\0")
        c.poke(L.snd + ARP_LEN, arp_len)
        out[f"{what} {'PARA ON' if para else 'PARA OFF'}"] = {"before": was, "after": now, "later": later, "again": text}
        check(f"H {name}, {what} notes, PARA {'ON' if para else 'OFF (stock)'}: one STOP ends the sequencer's and the "
              f"ARP's notes{', the key goes on to its key-up' if with_key == 1 else ''}", good and again_ok,
              f"held {was}, after STOP {now}, 60 periods on {later}; PLAY again: {text}")
        lock["notes"] = ()
        L.tap(K_STOP)
        c.periods(10)
    trigs(False)
    c.poke(L.snd + MOD_AT, struct.pack(">H", 3 << 8))
    c.periods(4)
    c.uc.hook_del(hook)
    c.machine.flush()
    rep.setdefault("one_stop", {})[name] = out


class Pass:
    """the DSP's PARA pass (mnm_ages, para_prepass) over the frames the ColdFire writes, one block a frame; no voice is
    rendered (the buffers stay silent, so a slot rests after its quiet blocks and its old shadows are freed)"""
    def __init__(self):
        self.PP = importlib.import_module("dnfw.perc.program")
        self.PM = importlib.import_module("dnfw.perc.machines")
        self.PA = importlib.import_module("dnfw.engines.analog2.para")
        self.Prog = importlib.import_module("dnfw.perc.dsl").Prog
        self.h = importlib.import_module("dnfw.perc.live").Harness()
        for u in range(16):
            self.h.mem.put(self.PP.BUFFERS + 4 * u, 0x00310000 + 0x100 * u)      # (the host tests' buffers, silent)

    def block(self, c) -> None:
        """EC.Coupled.periods' each: the frame of the last interrupt, then the pass"""
        if c.last_frame is None:
            return
        half = struct.unpack(f">{len(c.last_frame) // 2}H", c.last_frame)
        for i in range(0, len(half) - 1, 2):
            self.h.mem.put(self.PM.FRAME + 2 * i, half[i] | half[i + 1] << 16)
        self.h.mem.put(self.h.L.C["mcost"], 0)
        p = self.Prog("run", mem=self.h.mem)
        p.spill = self.h.L.md.C["ash"]
        self.PP.mnm_ages(p, self.h.L)
        self.PP.para_prepass(p, self.h.L)

    def shadows(self, s: int) -> dict:
        """slot S's playing shadows {place: (chord number, place number, offset)}"""
        out = {}
        for b in range(self.PA.POOL_N):
            m = self.h.mem.get(self.PA.block_at(b) + 4 * self.PA.META)
            if m & self.PA.M_USE and m >> self.PA.M_SLOT & 15 == s and not m >> self.PA.M_FADE & 7:
                out[m >> self.PA.M_PLACE & 15] = (m >> self.PA.M_CSEQ & 15, m >> self.PA.M_PSEQ & 15, m >> self.PA.M_OFF & 0xFF)
        return out

    def row(self, s: int) -> tuple[int, dict]:
        """slot S's row in the last frame: (halfword 0, {joined place: (chord number, place number, offset)} sounding)"""
        hw = [self.h.mem.get((a := self.PM.FRAME + self.PM.frame_offset(self.PA.ROW_SLOT + i) + 146 * s) & ~3)
              >> (16 if a & 2 else 0) & 0xFFFF for i in range(1 + PLACES)]
        q, want = hw[0] >> 8 & 15, self.PA.P_SOUND | self.PA.P_USED
        return hw[0], {k: (q, x >> 12, x & 0xFF) for k, x in enumerate(hw[1:]) if k and x & want == want}


def in_a_row(L: Live, name: str, rep: dict) -> None:
    """I: chords in a row through the ColdFire and the DSP's PARA pass"""
    c, D = L.c, Pass()
    CP = importlib.import_module("emu_coupled_para")
    k1, k2 = KEY_CODES[0], KEY_CODES[2]
    quiet, busy = 200, 20000 // 16
    state = {"cost": quiet}
    # (2.1, 8ec29577, the User 2026-12-26: "not for juno and analog": MACHINE SEL leaves JUNO and ANALOG 2 on the track's
    # VOICES, DYN here, where until then the one-voice rule put them on VOICES 1. On DYN each chord takes the next slot,
    # 40 chords give a slot 2 or 3 and no number wraps. The plain runs need one slot, so the track goes on VOICES 1
    # through the page's own setter, as the one-voice rule did; UNISON 3 below runs on DYN with the numbers wrapped)
    SN.set_track_voices(c, L.lay, TRACK, 1)

    def each(cc):
        costs = [state["cost"]] * 16
        cc.poke(L.lay["smp_tlm_cost"], struct.pack(">16H", *costs))
        cc.poke(L.lay["smp_room_at"], struct.pack(">I", L.n("smp_periods") | 1))
        D.block(cc)

    def key(code, on, n):
        L.keys([code], on)
        c.periods(n, each=each)
    for what, chords, steps, gap, unison in (
            ("plain, each ended before the next", 40, (), 62, 1),
            ("the one before still releasing", 18, (), 4, 1),
            ("the first note pressed again", 18, ((k1, False), (k1, True)), 62, 1),
            ("the joined note pressed again", 18, ((k2, False), (k2, True)), 62, 1),
            ("UNISON 3", 18, (), 62, 3)):
        if unison > 1:                                  # (the commit's VOICES 1 holds one copy: the shared pool's voices)
            SN.set_track_voices(c, L.lay, TRACK)
            CP.set_unison(c, unison)
            CP.wrap_numbers(c, L.lay)                   # (the copies take the next free slots: each one's first chord wraps)
        state["cost"] = busy if gap < 48 else quiet
        missing, left, chord_nos, place_nos, slots = [], 0, set(), set(), set()
        for i in range(chords):
            key(k1, True, 3)
            key(k2, True, 6)
            for code, on in steps:
                key(code, on, 6)
            copies = [s for s in range(16) if L.chord(s)["live"] == 1 and L.chord(s)["track"] == TRACK]
            for s in copies:
                head, want = D.row(s)
                got = D.shadows(s)
                chord_nos.add(head >> 8 & 15)
                place_nos |= {x[1] for x in want.values()}
                slots.add(s)
                if not head & 0x8000 or len(want) != 1 or got != want:
                    missing.append((i + 1, s, hex(head), want, got))
            if len(copies) != unison:
                missing.append((i + 1, f"{len(copies)} copies"))
            L.keys([k1, k2], False)
            c.periods(gap, each=each)
            left += sum(1 for s in copies if L.chord(s)["live"])
        wrapped = {1, 15} <= chord_nos or unison > 1     # (one slot, 18 chords or more: every number)
        ended = left == 0 if gap >= 48 else left == chords * unison
        rep.setdefault("in_a_row", {})[f"{name}, {what}"] = {
            "missing": missing, "chord_numbers": sorted(chord_nos), "place_numbers": sorted(place_nos), "slots": sorted(slots)}
        check(f"I {name}, {chords} chords in a row, {what}: the joined note has its shadow in every one",
              not missing and ended and wrapped, f"slots {sorted(slots)}, chord numbers {sorted(chord_nos)}, place numbers "
              f"{sorted(place_nos)}, live after the gap {left}; missing in {len(missing)}: {missing[:3]}")
        state["cost"] = quiet
        c.periods(70, each=each)
    c.call(CP.VS_SET_UNISON, c.call(CP.VS_OBJ, c.call(CP.VS_HOLDER, c.call(CP.UI_OWNER)[0])[0])[0], TRACK, 0)
    SN.set_track_voices(c, L.lay, TRACK, 1)
    c.periods(4)


def let_go(L: Live, name: str, rep: dict) -> None:
    """J (2026-12-18, the User): a key let go stops its note alone, the others play on, through the ColdFire's frames and the
    DSP's PARA pass; three keys lifted within 30 ms keep every note for the release tail"""
    c, D = L.c, Pass()
    PA = D.PA
    keys = dict(zip("CEG", (KEY_CODES[0], KEY_CODES[2], KEY_CODES[4])))
    place = dict(zip("CEG", range(3)))
    state = {"cost": 20000 // 16}                           # (the tail still sounds; end: the slot quiet)

    def each(cc):
        cc.poke(L.lay["smp_tlm_cost"], struct.pack(">16H", *[state["cost"]] * 16))
        cc.poke(L.lay["smp_room_at"], struct.pack(">I", L.n("smp_periods") | 1))
        D.block(cc)

    def key(code, on, n):
        L.keys([code], on)
        c.periods(n, each=each)

    def plays(s):
        """the chord's places the DSP plays on: the first note's own unless its fade runs or is over, the shadows"""
        own = set() if D.h.mem.get(PA.ROLE + 4 * s) >> PA.FADE_SHIFT & 7 else {0}
        return own | set(D.shadows(s))

    def end():
        state["cost"] = 200
        c.periods(80, each=each)
        state["cost"] = 20000 // 16
    out = {}
    for order in ("CEG", "ECG", "GCE", "GEC"):
        for k in "CEG":
            key(keys[k], True, 4)
        s = L.cur()
        on, seen = {0, 1, 2}, []
        good = s >= 0 and plays(s) == on
        for x in order[:2]:
            key(keys[x], False, 50)                         # (33 ms: it still sounds)
            good &= plays(s) == on
            c.periods(40, each=each)                        # (60 ms: gone)
            on = on - {place[x]}
            seen.append(sorted(plays(s)))
            good &= plays(s) == on and L.chord(s)["live"] == 1 and not L.n("pv_kept") & ~(1 << s)
        key(keys[order[2]], False, 100)
        seen.append(sorted(plays(s)))
        good &= plays(s) == on and L.chord(s)["live"] == 2
        out[f"one by one, {order}"] = good or f"slot {s}, {seen}"
        end()
    for order, gaps in (("CEG", (0, 0)), ("CEG", (22, 22)), ("GEC", (22, 22)), ("ECG", (2, 40))):
        for k in "CEG":
            key(keys[k], True, 4)
        s = L.cur()
        for x, n in zip(order, (*gaps, 120)):
            if n:
                key(keys[x], False, n)
            else:
                L.keys([keys[x]], False)
        good = s >= 0 and plays(s) == {0, 1, 2} and L.chord(s)["live"] == 2
        out[f"lifted {order}, {gaps} periods apart"] = good or f"slot {s}, plays {sorted(plays(s))}, {L.chord(s)}"
        end()
    key(keys["C"], True, 4)
    key(keys["E"], True, 4)
    s = L.cur()
    key(keys["C"], False, 90)
    was = sorted(plays(s))
    key(keys["C"], True, 90)
    now = sorted(plays(s))
    out["the first note gone and pressed again"] = (was == [1] and now == [1, 2] and L.cur() == s) or f"{was} then {now}"
    key(keys["C"], False, 90)
    key(keys["E"], False, 4)
    end()
    rep.setdefault("let_go", {})[name] = out
    check(f"J {name}: a key let go stops its note alone on the DSP, the others play on; keys lifted within 30 ms keep every "
          "note for the tail", all(v is True for v in out.values()),
          "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:500])


def arp_list(L: Live, rep: dict) -> None:
    """E, the cause: stock's key list (what 0x4002a3a6 reads) fills only with the sound's ARP on"""
    c = L.c
    c.poke(L.snd + ARP_AT, bytes([1]))
    c.periods(4)
    L.keys(KEY_CODES[:2], True)
    c.periods(6)
    on_held = c.long(KEYS_LIST + 4 * TRACK)
    L.keys(KEY_CODES[:2], False)
    c.periods(6)
    on_up = c.long(KEYS_LIST + 4 * TRACK)
    c.poke(L.snd + ARP_AT, bytes([0]))
    c.periods(40)
    rep["arp_list"] = {"held": on_held, "up": on_up}
    check("E the ARP on: stock's key list holds the keys while held, empty after", on_held != 0 and on_up == 0,
          f"held {on_held:#x}, up {on_up:#x}")


# -- the measure ----------------------------------------------------------------------------------------------------

class Count:
    """every instruction of the audio ISR (EC.ISR to its rte), by function (our C chunk's symbols, stock as one)"""
    def __init__(self, L: Live, syms: dict):
        self.L, self.c = L, L.c
        self.addrs = sorted((v, k) for k, v in syms.items())
        self.keys = [a for a, _ in self.addrs]
        self.in_isr = False
        self.pcs: collections.Counter = collections.Counter()
        self.frames = 0

    def start(self) -> None:
        from unicorn import UC_HOOK_CODE
        pcs = self.pcs

        def hk(uc, ad, sz, us):
            if self.in_isr:
                pcs[ad] += 1
        self.h = self.c.uc.hook_add(UC_HOOK_CODE, hk)
        orig = self.c.call

        def call(fn, *args, **kw):
            if fn == EC.ISR:
                self.in_isr = True
                self.frames += 1
                try:
                    return orig(fn, *args, **kw)
                finally:
                    self.in_isr = False
            return orig(fn, *args, **kw)
        self._orig, self.c.call = orig, call
        self.c.machine.flush()

    def stop(self) -> dict:
        self.c.uc.hook_del(self.h)
        self.c.call = self._orig
        self.c.machine.flush()
        stock_end = 0x40000400 + len(self.c.stock3)
        by = collections.Counter()
        for pc, k in self.pcs.items():
            if 0x40000400 <= pc < stock_end:
                by["stock"] += k
                continue
            i = bisect.bisect_right(self.keys, pc) - 1
            by[self.addrs[i][1] if i >= 0 and pc - self.keys[i] < 0x2000 else "other"] += k
        f = max(1, self.frames)
        total = sum(self.pcs.values())
        pv = {k: round(v / f, 1) for k, v in by.items() if k.startswith(("pv_", "held_any", "place_word"))}
        return {"frames": self.frames, "isr_a_frame": round(total / f, 1), "pv_a_frame": round(sum(pv.values()), 1),
                "pv": pv, "top": [(k, round(v / f, 1)) for k, v in by.most_common(12)]}


def held_table(L: Live, chords: int, notes: int) -> tuple[bytes, list[tuple[int, int]]]:
    """the chord table with CHORDS held chords of NOTES key-held notes each (slot s on track s, ANALOG 2, PARA ON)"""
    out = bytearray(16 * CHORD)
    for s in range(chords):
        c = bytearray(CHORD)
        c[0], c[1], c[2] = 1, s, 1
        struct.pack_into(">I", c, 4, notes)
        for k in range(notes):
            e = 8 + HEAD * k
            c[e], c[e + 1], c[e + 2] = 48 + 3 * k, USED | HELD | SOUND, 1
            struct.pack_into(">i", c, 48 + 4 * k, 0)            # len, age, born (arrays of 10)
            struct.pack_into(">I", c, 88 + 4 * k, k + 1)
            struct.pack_into(">I", c, 128 + 4 * k, 0)
        out[CHORD * s:CHORD * (s + 1)] = c
    return bytes(out), [(s, s) for s in range(chords)]


def measure(L: Live, rep: dict) -> None:
    c = L.c
    wc = json.loads(pathlib.Path(L.args_layout).read_text())
    syms = dict(wc.get("c_text_symbols") or {})
    out = {}
    m = Count(L, syms)
    m.start()
    c.periods(60)
    out["rest after the chords"] = m.stop()
    kit = c.long(SN.KIT)
    for t in range(16):                          # every track ANALOG 2, PARA ON; each voice its track's sound
        snd = kit + 52 + SN.STRIDE * t
        c.poke(snd + 0xDE, bytes([A2]))
        c.poke(snd + MOD_AT, struct.pack(">H", 3 << 8))
    c.poke(OWNER, struct.pack(">16I", *range(16)))
    c.poke(VSOUND, struct.pack(">16I", *[kit + 52 + SN.STRIDE * v for v in range(16)]))
    for chords, notes in ((0, 0), (4, 4), (16, 8)):
        table, _ = held_table(L, chords, notes)

        def each(cc, table=table):
            cc.poke(L.lay["pv_ch"], table)
            if "pv_live" in L.lay:                      # (2026-12-02) the packed live flags (one.c pv_live)
                cc.poke(L.lay["pv_live"], bytes(table[CHORD * s] != 0 for s in range(16)))
            cc.poke(L.lay["pv_cur"], bytes(range(1, chords + 1)) + bytes(16 - chords))
        each(c)
        m = Count(L, syms)
        m.start()
        c.periods(40, each=each)
        out[f"{chords} chords of {notes} held (every track ANALOG 2)"] = m.stop()
    for k, v in out.items():
        print(f"  measure, {k}: the ISR {v['isr_a_frame']} instructions a frame, PARA's functions "
              f"{v['pv_a_frame']} {v['pv']}", flush=True)
    rep["measure"] = out


def with_dsp(L: Live, rep: dict, limit: int) -> None:
    """--dsp: one 3-note chord through both processors, the DSP's own telemetry: held 20 periods, its keys up, then
    up to LIMIT periods for the chord to end; the DSP's pool (dnfw.engines.analog2.para FREE, LOST) after"""
    PA = importlib.import_module("dnfw.engines.analog2.para")
    c = L.c
    c.dsp_clock()                                # the DSP's per-slot costs measured (its telemetry), as on the unit
    c.clock_calibrate()
    free0, lost0 = c.dsp_word(PA.FREE), c.dsp_word(PA.LOST)
    codes = KEY_CODES[:3]
    for code in codes:
        L.keys([code], True)
        c.periods(3)
    c.periods(20)
    s = L.cur()
    held_free = c.dsp_word(PA.FREE)
    own = c.dsp_word(PA.OWN + 4 * s) if s >= 0 else 0
    print(f"  dsp: chord on slot {s}, places {L.chord(s)['places'] if s >= 0 else None}, pool free {free0:#06x} -> "
          f"{held_free:#06x}, the slot's shadows {own:#x}, telemetry {L.n('smp_room_at')} / {L.n('smp_periods')}",
          flush=True)
    L.keys(codes, False)
    trace, ended = [], None
    for k in range(limit):
        if not c.period():
            break
        cost = struct.unpack('>H', c.read(L.lay['smp_tlm_cost'] + 2 * s, 2))[0]
        live = L.chord(s)['live']
        trace.append((k, live, cost, L.n('smp_room_at')))
        if live == 0 and ended is None:
            ended = k
        if ended is not None and k >= ended + 12:
            break
    free1, lost1 = c.dsp_word(PA.FREE), c.dsp_word(PA.LOST)
    rep['dsp'] = {'slot': s, 'free': [free0, held_free, free1], 'lost': [lost0, lost1], 'ended_after': ended,
                  'trace': trace}
    print(f"  dsp: trace (period, live, the slot's cost / 16, report at) {trace[::8]}", flush=True)
    check("C (DSP) the chord's shadows took pool blocks while held", s >= 0 and held_free != free0 and own != 0,
          f"free {free0:#06x} -> {held_free:#06x}, shadows {own:#x}")
    check("C (DSP) the keys up: the chord ends by the DSP's own report", ended is not None,
          f"after {ended} periods" if ended is not None else f"not in {limit} periods")
    line = 8000 // 16
    rel = [t for t in trace if t[1] == 2]
    before_end = [t[2] for t in trace if ended is not None and ended - 48 <= t[0] < ended]
    check("C (DSP) the chord kept while the DSP reported its slot over the line, ended only after 48 quiet reports",
          ended is not None and any(t[2] > line for t in rel) and before_end and max(before_end) <= line,
          f"releasing {len(rel)} periods, costs while releasing {sorted(set(t[2] for t in rel))[:6]}.."
          f"{sorted(set(t[2] for t in rel))[-3:]}, the last 48 before the end at most {max(before_end or [0])}")
    check("C (DSP) its pool blocks all free again, no place left out", free1 == free0 and lost1 == lost0,
          f"free {free1:#06x} (before {free0:#06x}), lost {lost0} -> {lost1}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--sizes", default="3,4,6,8")
    p.add_argument("--apart", default="0,1,5,20", help="ms between key presses")
    p.add_argument("--measure", action="store_true")
    p.add_argument("--row", action="store_true", help="checks I and J alone")
    p.add_argument("--dsp", action="store_true", help="the DSP too: one chord, its end by the DSP's own report")
    p.add_argument("--dsp-limit", type=int, default=900)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    L = Live(a)
    L.args_layout = a.layout
    L.setup()
    rep: dict = {}
    if a.dsp:
        with_dsp(L, rep, a.dsp_limit)
        if a.json:
            pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
        print(f"{sum(OK)} of {len(OK)} checks pass", flush=True)
        print("PASS" if all(OK) else "FAIL", flush=True)
        return 0 if all(OK) else 1
    if a.row:
        for ty, name in ((JUNO, "JUNO"), (A2, "ANALOG 2")):
            machine(L, ty)
            let_go(L, name, rep)
            in_a_row(L, name, rep)
        if a.json:
            pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
        print(f"{sum(OK)} of {len(OK)} checks pass", flush=True)
        print("PASS" if all(OK) else "FAIL", flush=True)
        return 0 if all(OK) else 1
    for n in (int(x) for x in a.sizes.split(",")):
        for ms in (float(x) for x in a.apart.split(",")):
            one_chord(L, n, ms, rep)
            if L.c.halt:
                break
    arp_list(L, rep)
    for ty, name in ((JUNO, "JUNO"), (A2, "ANALOG 2")):      # (ANALOG 2 last: the measure's engine)
        if not L.c.halt:
            machine(L, ty)
            again(L, name, rep)
            in_a_row(L, name, rep)
            let_go(L, name, rep)
            one_stop(L, ty, name, rep)
    check("D pv_dirty gone", "pv_dirty" not in L.lay, f"{L.n('pv_dirty'):#x}" if "pv_dirty" in L.lay else "")
    rep["counts"] = L.counts()
    rep["halt"] = L.c.halt
    rep["faults"] = len(L.c.faults())
    check("no halt, no fault", not L.c.halt and not L.c.faults(), f"halt {L.c.halt}, faults {len(L.c.faults())}")
    if a.measure and not L.c.halt:
        measure(L, rep)
    print(f"  counts {rep['counts']}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    ok = all(OK)
    print(f"{sum(OK)} of {len(OK)} checks pass", flush=True)
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
