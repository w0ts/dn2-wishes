"""PARA as one voice on stock 1.12's own voice allocator, in the emulator (csrc/para/one.c,
docs/design/dsp-load/paraphonic-onevoice.md, 2026-11-16).

    # inside the bench (bench_ns112.sh), as scripts/emu_load_budget.py:
    python scripts/emu_para_onevoice.py [--snapshot S] [--json OUT]

The build's ColdFire over a stock 1.12 UI snapshot (emu_load_budget's install); the note-on and key-up calls entered
as the audio ISR enters them: the hook at the note-on's jsr (load_alloc_hook) and at the key-up's (pv_rel_hook) with
the nine arguments the ISR pushes, a2 the event, a6 a frame whose fp-36 is the track's context; hold_final as the
frame hook calls it. Track 0 plays ANALOG 2 with PARA ON unless a check says otherwise. The checks, crash risk first
(the User, 2026-11-16: every note-off route a scenario; the chord's slot kept, "re-home", the riskiest):

 1  a chord's first note takes one slot from stock (its chord starts); PARA OFF, UNISON 3 gives three slots (stock's)
 2  a joining note: no allocator call: no slot, nothing released, stock's allocator state byte for byte as before
 3  nine notes: eight sound, the oldest dropped; still one slot held
 4  a joined note's key-up (the key-up hook): its place ends; stock's state byte for byte as stock's own call leaves it
 5  the leader's own key-up: stock releases its slot; the frame's note-off for it is kept back while joined notes hold
 6  the last joined note's key-up: the chord's note-off goes out in the next frame, and the track's next note starts
    a new chord (a slot from stock)
 7  a sequenced joined note: its gate length as stock computes a slot's, counted down a period a frame; it ends then
 8  the ARP's net (2026-11-18): with the ARP off, stock's ARP key list (0x4059d868, what 0x4002a3a6 reads) is always
    empty, and a key-held joined note stays held (it ends by its key-up, 4); with the ARP on and its list empty, it
    ends at the next frame (the ARP's key-ups never reach the allocator's key-up call); with keys in the list, held
 9  the chord's slot kept: with its own key up (stock sees it free) and every other slot busy, another track's note
    takes another slot; stock alone takes the chord's; the live masks back after the call
10  every candidate a held chord (a track with reserved slots, all leaders): the oldest chord's slot may go; that chord
    ends (counted), nothing stuck
11  stop-all, and PARA turned off mid-chord: every held note ends, the chord's note-off goes out
12  a non-PARA track's note with no chord held anywhere: through the hook = stock's allocator, byte for byte
13  the DSP's row: the chord, each place's offset, held and sounding bits
14  the interrupt's stack: the deepest the join and the start go below the hook's entry, against stock's alone
2026-11-25 (the User: each unison voice carries a copy of the whole PARA chord, with its own detune and SPREAD, as
stock's UNISON does for one note; until then UNISON was set to one on a PARA track), track 0 with UNISON 3:
15  the first note: stock's three slots, exactly the slots stock alone gives (the UNISON count untouched), each a copy
    of the chord (live, the track's, the note at place 0, its row), pv_grp the three
16  a joining note: no slot, stock's allocator state byte for byte, the note held and sounding in every copy
17  nine notes: each copy sounds the newest eight, the oldest dropped in every copy; still three slots held
18  a joined note's key-up reaches every copy (stock's state as its own call leaves it); a sequenced joined note ends
    in every copy after stock's LEN for a slot
19  the leader's key-up: stock releases all three slots; every copy's note-off is kept back while a joined note holds;
    the last key-up sends every copy's note-off in the same frame; the next note starts three new copies
20  one copy's slot lost (another track's machine on it): the other two still take every join, nothing stuck; stop-all
    ends every copy
21  the rows: every copy's row the same places, each its own slot's
22  the stack with three copies (a join into three, the start of three) within 256 bytes of stock's allocator alone
The DSP's shadow pool (one.h PV_POOL_N 32 blocks, a sounding joined note one; the User, 2026-11-25: "we run what fits on
cpu"): a join that would need more steals, never leaves a copy without a note:
23  UNISON 5, eight notes (5 x 7 = 35 blocks): each copy drops its oldest joined note (25 + 5 = 30), every copy the
    same notes, the pool never over 32
24  a held 8-note chord on track 1 (7 blocks) beside UNISON 4 x 7 notes on track 0 (24): track 0's 8th note (4 more)
    takes track 1's chord (its slot released as the VOICE BUDGET releases a voice); every copy then holds all 8;
    with track 1's own key already up (its note-off kept back), the steal sends that note-off
25  a releasing chord (track 2) is taken before a held one (track 1)
Exit 0 when every check passes.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import emu_load_budget as LB  # noqa: E402

OK: list[bool] = []
REL_TYPE = 0                                    # an event type that is not a note-on (the key-up's call)
KEYS = 0x4059D868                               # each track's keys held (stock's 0x4002a3a6 reads it)
PER_NOTE = 0x4059DA00
OWNER = 0x80005308                              # each slot's track (the ISR's slot -> track words)
STOP_ALL = 0x4058E550
CTX, EVENT = LB.SCRATCH + 0x800, LB.SCRATCH + 0x900
A2_TYPE, MOD_AT, ARP_AT = 51, 20 + 2 * 37, 351   # ANALOG 2: 51 (22 until 2026-11-18)
SPANS = LB.SPANS + [(PER_NOTE, 16), (KEYS, 64), (LB.DUE, 4)]   # (the tick copy due: a join leaves it due, as a muted note)
PV_USED, PV_HELD, PV_SOUND, PV_TIMED = 1, 2, 4, 8
PLACES = 10
HEAD, LEN_AT = 4, 8 + 4 * PLACES                # one.h (2026-11-30): live track seq pad, ages, then each place's
CHORD = 8 + 16 * PLACES                         # note flags seq pitch, its len, age, born (arrays of 10)


def check(name, ok, detail=""):
    OK.append(bool(ok))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), flush=True)


class Rig:
    def __init__(self, e, sym):
        self.e, self.sym = e, sym
        self.kit = e.r32(LB.KIT_PTR)

    # -- the ISR's calls -----------------------------------------------------------------------------------------
    def _call(self, fn, args, t, n, length):
        from unicorn.m68k_const import UC_M68K_REG_A2, UC_M68K_REG_D2
        e = self.e
        frame = LB.SCRATCH + 0x400
        e.write(frame - 0x100, bytes(0x100))
        e.w32(frame - 36, CTX)
        ctx = bytearray(0x60)
        struct.pack_into(">I", ctx, 44, self.kit + 52 + 1163 * t)     # the sound
        struct.pack_into(">I", ctx, 56, 0)                            # flags: stock's LEN table, the usual path
        e.write(CTX, bytes(ctx))
        ev = bytearray(14)
        ev[2], ev[4], ev[5] = n & 0xFF, length & 0xFF, t
        e.write(EVENT, bytes(ev))
        e.uc.reg_write(UC_M68K_REG_A2, EVENT)
        e.uc.reg_write(UC_M68K_REG_D2, (n & 0x7F) << 16)   # the ISR's pitch << 16 at the call (no transpose: the note)
        return e.call(fn, *args, a6=frame)

    def on(self, t, n, length=None, hook=True, new_tick=True):
        """a note-on (LEN byte LENGTH; None: a live note's, no timer): -> (slots given, older voices)"""
        if length is None:
            length = self.live
        if new_tick:
            self.e.w32(LB.DUE, 1)
        args = (t, n, 1, 0xF, LB.SCRATCH, 0, 0, 0, self.kit + 52 + 1163 * t)
        d0, d1 = self._call(self.sym["load_alloc_hook"] if hook else LB.ALLOC, args, t, n, length)
        for s in range(16):                         # (2026-11-25) each slot given -> its track, as the ISR writes it
            if d1 >> s & 1:                         # (0x40026a00..: 0x80005308[k]; the rig had left every slot 0's)
                self.e.w32(OWNER + 4 * s, t)
        return d1, d0

    def off(self, t, n, hook=True):
        """a key-up (the ISR's second allocator call): -> (slots released, d0)"""
        args = (t, n, REL_TYPE, 0xF, 0, 0, 0, 0, 0)
        d0, d1 = self._call(self.sym["pv_rel_hook"] if hook else LB.ALLOC, args, t, n, 0)
        return d1, d0

    def frame(self, off36=0, w40=0):
        """the frame hook: hold_final(+36, &+40) -> (+36, +40)"""
        e = self.e
        p = LB.SCRATCH + 0x700
        e.w32(p, w40)
        o, _ = e.call(self.sym["hold_final"], off36, p)
        return o & 0xFFFF_FFFF, e.r32(p)

    # -- the kit ---------------------------------------------------------------------------------------------------
    def reset(self, para=3, unison=None, reserve=None):
        e, sym = self.e, self.sym
        LB.Kit(e, sym, [8000] * 16, reserve=reserve)
        snd = self.kit + 52
        e.write(snd + 0xDE, bytes([A2_TYPE]))
        e.write(snd + MOD_AT, struct.pack(">H", para << 8))
        e.write(sym["pv_ch"], bytes(16 * CHORD))
        if "pv_live" in sym:                            # (2026-12-02: the packed live flags, one.c pv_live)
            e.write(sym["pv_live"], bytes(16))
        e.write(sym["pv_cur"], bytes(16))
        e.write(sym["pv_grp"], bytes(32))
        for n in ("pv_copies", "pv_cjoins", "pv_pool_steals", "pv_pool_drops", "pv_pool_used", "pv_kept", "pv_ends", "pv_joins", "pv_starts", "pv_rels", "pv_lens", "pv_nets", "pv_drops",
                  "pv_lost", "pv_hidden", "pv_taken", "para_live", "para_kept", "hold_seq", "hold_rel"):
            e.w32(sym[n], 0)
        e.write(KEYS, bytes(64))
        e.write(OWNER, bytes(64))                   # every slot track 0's, as the rig always had them
        e.write(self.kit + 52 + ARP_AT, bytes([0]))     # the ARP off: its key list empty, as stock keeps it then
        e.write(PER_NOTE, bytes([unison or 1] + [1] * 15))
        e.write(LB.STAGING + 0x94, bytes([unison or 1] + [1] * 15))   # (the tick copies the staging block's)
        self.live = self.live_len()
        e.w32(STOP_ALL, 0)

    def live_len(self):
        """a LEN byte stock's table maps to no timer (<= 0: a key held, as a live note's): the first such index"""
        for d in range(128):                        # (127: INF, 0 in the table)
            if struct.unpack(">i", self.e.read(0x401D8CE4 + 4 + 4 * d, 4))[0] <= 0:
                return d
        raise SystemExit("no LEN index without a timer in stock's table")

    def chord(self, s):
        raw = self.e.read(self.sym["pv_ch"] + CHORD * s, CHORD)
        live, track, seq = raw[0], raw[1], raw[2]
        places = []
        for k in range(PLACES):
            b = 8 + HEAD * k
            note, flags, pseq = raw[b], raw[b + 1], raw[b + 2]
            length = struct.unpack(">i", raw[LEN_AT + 4 * k:LEN_AT + 4 * k + 4])[0]
            places.append({"note": note, "flags": flags, "seq": pseq, "len": length})
        return {"live": live, "track": track, "seq": seq, "places": places}

    def sounding(self, s):
        return [p["note"] for p in self.chord(s)["places"] if p["flags"] & PV_SOUND]

    def held(self, s):
        return [p["note"] for p in self.chord(s)["places"] if p["flags"] & PV_HELD]

    def count(self, name):
        return self.e.r32(self.sym[name])


def slot_of(m):
    return (m & -m).bit_length() - 1


def scenarios(r: Rig, res: dict) -> None:
    e = r.e
    held = lambda: e.r32(LB.HELD)                      # noqa: E731
    # 1: the first note (UNISON: 15..22)
    r.reset()
    got, _ = r.on(0, 60)
    s = slot_of(got)
    c = r.chord(s) if got else {}
    check("1 a chord's first note takes one slot",
          got and bin(got).count("1") == 1 and c["live"] and c["track"] == 0 and r.count("pv_starts") == 1,
          f"slots {got:#06x}")
    r.reset(para=0, unison=3)
    off3, _ = r.on(0, 60)
    check("1 ... PARA OFF, UNISON 3: three slots, no chord", bin(off3).count("1") == 3 and r.count("pv_starts") == 0,
          f"slots {off3:#06x}")
    # 2: a joining note leaves stock's state as it was
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    e.w32(LB.DUE, 1)                                       # (a new tick, before the state is taken)
    before = e.save(SPANS)
    got, d0 = r.on(0, 64, new_tick=False)
    after = e.save(SPANS)
    check("2 a joining note: no slot, nothing released, stock's allocator state byte for byte",
          got == 0 and d0 == 0 and before == after and r.count("pv_joins") == 1 and 64 in r.held(L),
          f"d1 {got:#06x} d0 {d0:#06x}, joins {r.count('pv_joins')}, held {r.held(L)}")
    res["join"] = r.chord(L)
    # 3: nine notes
    for n in (67, 71, 74, 77, 81, 84, 88):
        r.on(0, n)
    snd = r.sounding(L)
    check("3 nine notes: eight sound, the oldest (the leader's own 60) dropped; one slot held",
          len(snd) == 8 and 60 not in snd and r.count("pv_drops") == 1 and held() == lead,
          f"sounding {sorted(snd)}, held slots {held():#06x}")
    # 4: a joined note's key-up
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64)
    r.on(0, 67)
    base = e.save(SPANS)
    got, d0 = r.off(0, 64)
    hooked = e.save(SPANS)
    e.restore(base)
    ref, d0r = r.off(0, 64, hook=False)
    stock = e.save(SPANS)
    e.restore(hooked)
    res["keyup_diff"] = [(hex(va + i), a[i], b[i]) for (va, a), (_, b) in zip(hooked, stock) for i in range(len(a))
                         if a[i] != b[i]][:12]
    print("   ", res["keyup_diff"])
    check("4 a joined note's key-up: its place ends; stock gives back nothing, its state as its own call leaves it",
          got == 0 and d0 == 0 and ref == 0 and hooked == stock and 64 not in r.held(L) and 67 in r.held(L)
          and r.count("pv_rels") == 1, f"held {r.held(L)}, d1 {got:#x} d0 {d0:#x} stock {ref:#x}, same {hooked == stock}, "
                                         f"rels {r.count('pv_rels')}")
    # 5: the leader's own key-up
    rel, _ = r.off(0, 60)
    o36, o40 = r.frame(off36=rel, w40=rel)
    check("5 the leader's own key-up: stock releases its slot; its note-off kept back while 67 holds",
          rel == lead and not (o36 & lead) and not (o40 & lead) and (r.count("pv_kept") & lead) and r.held(L) == [67],
          f"released {rel:#06x}, +36 {o36:#06x}, kept {r.count('pv_kept'):#06x}")
    # 6: the last one
    r.off(0, 67)
    o36, o40 = r.frame()
    nxt, _ = r.on(0, 72)
    check("6 the last joined key-up: the chord's note-off goes out; the next note starts a new chord (a slot)",
          (o36 & lead) and (o40 & lead) and nxt and r.count("pv_starts") == 2,
          f"+36 {o36:#06x}, next {nxt:#06x}")
    # 7: a sequenced joined note
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64, length=3)
    tbl = 0x401D8CE4
    want = struct.unpack(">i", e.read(tbl + 4 + 4 * 3, 4))[0]
    step = e.r32(0x402A132C)
    p = next(x for x in r.chord(L)["places"] if x["note"] == 64)
    frames = 0
    while 64 in r.held(L) and frames < 100000:
        r.frame()
        frames += 1
    expect = -(-want // step) + 1                          # counted from the frame after it came
    check("7 a sequenced joined note: stock's LEN for a slot, counted a period a frame, it ends then",
          p["len"] == want and p["flags"] & PV_TIMED and frames == expect and r.count("pv_lens") == 1,
          f"len {p['len']} (stock's {want}), step {step}, ended after {frames} frames (expected {expect})")
    # 8: the safety net
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64)
    for _ in range(30):
        r.frame()
    check("8 the ARP off (its list empty, as stock keeps it): a key-held joined note stays held over 30 frames",
          64 in r.held(L) and r.count("pv_nets") == 0, f"held {r.held(L)}, nets {r.count('pv_nets')}")
    e.write(r.kit + 52 + ARP_AT, bytes([1]))
    e.w32(KEYS, 1)
    r.frame()
    held_list = 64 in r.held(L)
    e.w32(KEYS, 0)
    r.frame()
    e.write(r.kit + 52 + ARP_AT, bytes([0]))
    check("8 the ARP on: held while its key list holds a key, ends at the next frame once it is empty",
          held_list and 64 not in r.held(L) and r.count("pv_nets") == 1, f"held {r.held(L)}, nets {r.count('pv_nets')}")
    # 9: the chord's slot kept
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64)
    r.off(0, 60)                                           # stock: the leader's slot free
    for n in range(15):                                    # every other slot held: stock sees only the chord's free
        r.on(1, 30 + n, hook=False)
    busy = held()
    base = e.save(SPANS)
    got, _ = r.on(2, 90)
    pool = e.r32(LB.LIVE)
    hooked = e.save(SPANS)
    e.restore(base)
    ref, _ = r.on(2, 90, hook=False)
    e.restore(hooked)
    res["kept"] = {"leader": lead, "busy": busy, "hook": got, "stock": ref, "pool": pool}
    check("9 the chord's slot kept: another track's note takes another slot, stock alone takes the chord's",
          got and not (got & lead) and ref == lead and (pool & lead) and r.count("pv_hidden") >= 1
          and 64 in r.held(L), f"leader {lead:#06x}: hook {got:#06x}, stock {ref:#06x}, pool after {pool:#06x}")
    # 10: every candidate a held chord
    r.reset(reserve={0: 0x0001})                           # track 0 owns slot 0 only
    a1, _ = r.on(0, 60)
    r.on(0, 64)
    r.off(0, 60)
    r.frame(a1, a1)
    e.write(r.kit + 52 + MOD_AT, struct.pack(">H", 0))     # (PARA OFF for this note: it cannot join, nor go elsewhere)
    t0 = r.count("pv_taken")
    d1, _ = r.on(0, 36)
    stuck = [s for s in range(16) if r.chord(s)["live"] and (d1 >> s) & 1]
    check("10 every candidate a held chord: the oldest chord's slot may go; that chord ends, nothing stuck",
          d1 == a1 and r.count("pv_taken") == t0 + 1 and not stuck, f"took {d1:#06x}, the chord's {a1:#06x}")
    # 11: stop-all, PARA off
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64)
    r.off(0, 60)
    r.frame(lead, lead)
    e.w32(STOP_ALL, 2)
    o36, _ = r.frame()
    e.w32(STOP_ALL, 0)
    check("11 stop-all: every held note ends, the chord's note-off goes out", (o36 & lead) and not r.held(L),
          f"+36 {o36:#06x}, held {r.held(L)}")
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64)
    r.off(0, 60)
    r.frame(lead, lead)
    e.write(r.kit + 52 + MOD_AT, struct.pack(">H", 0))
    o36, _ = r.frame()
    check("11 ... PARA turned off mid-chord: the same", (o36 & lead) and not r.held(L), f"+36 {o36:#06x}")
    # 12: a non-PARA note, no chord: the hook is stock
    r.reset(para=0)
    for n in range(5):
        r.on(3, 40 + n, hook=False)
    base = e.save(SPANS)
    got, d0 = r.on(4, 70)
    hooked = e.save(SPANS)
    e.restore(base)
    ref, d0r = r.on(4, 70, hook=False)
    stock = e.save(SPANS)
    check("12 a note with no chord anywhere: through the hook = stock's allocator, byte for byte",
          (got, d0) == (ref, d0r) and hooked == stock, f"{got:#06x} / {ref:#06x}")
    # 13: the row
    r.reset()
    lead, _ = r.on(0, 60)
    L = slot_of(lead)
    r.on(0, 64)
    r.on(0, 55)
    r.off(0, 64)
    row = LB.SCRATCH + 0x780
    e.call(r.sym["pv_row"], L, row)
    w = [e.r32(row + 4 * j) for j in range(6)]
    h = [w[j // 2] >> (16 * (j & 1)) & 0xFFFF for j in range(12)]
    places = {(x & 0xFF) - (256 if x & 0x80 else 0): x for x in h[1:11] if x & 0x400}
    res["row"] = h
    check("13 the DSP's row: the chord live, its places' offsets (0, +4, -5), held and sounding bits",
          h[0] & 0x8000 and (h[0] & 0x7F) == 60 and set(places) == {0, 4, -5}
          and places[0] & 0x300 == 0x300 and places[4] & 0x300 == 0x200 and places[-5] & 0x300 == 0x300,
          " ".join(f"{x:04x}" for x in h))
    # 14: the stack
    from unicorn import UC_HOOK_CODE
    low = {"sp": LB.STACK}

    def deep(uc, addr, size, data):
        sp = uc.reg_read(LB.SP_REG)
        low["sp"] = min(low["sp"], sp)
    r.reset()
    hk = e.uc.hook_add(UC_HOOK_CODE, deep)
    r.on(0, 60)
    r.on(0, 64)
    r.off(0, 64)
    d_hook = LB.STACK - low["sp"]
    low["sp"] = LB.STACK
    r.on(5, 60, hook=False)
    d_stock = LB.STACK - low["sp"]
    e.uc.hook_del(hk)
    res["stack"] = {"hook": d_hook, "stock": d_stock}
    check("14 the interrupt's stack: the hook paths within 256 bytes of stock's allocator alone",
          d_hook - d_stock <= 256, f"hook {d_hook} B, stock {d_stock} B")



def copies_of(m):
    return [s for s in range(16) if m >> s & 1]


def unison_scenarios(r: Rig, res: dict) -> None:
    """15..22: PARA with UNISON 3 on track 0 (2026-11-25, the User: each unison voice carries a copy of the chord)"""
    e = r.e
    held = lambda: e.r32(LB.HELD)                      # noqa: E731
    grp = lambda: struct.unpack(">H", e.read(r.sym["pv_grp"], 2))[0]   # noqa: E731  (track 0's)
    # 15: the first note
    r.reset(unison=3)
    base = e.save(SPANS)
    lead, d0 = r.on(0, 60)
    hooked = e.save(SPANS)
    chords = {s: r.chord(s) for s in copies_of(lead)}
    pv = {n: r.count(n) for n in ("pv_starts", "pv_copies")}
    g = grp()
    e.restore(base)
    ref, d0r = r.on(0, 60, hook=False)
    e.restore(hooked)
    good = all(c["live"] == 1 and c["track"] == 0 and c["places"][0]["note"] == 60
               and c["places"][0]["flags"] == PV_USED | PV_HELD | PV_SOUND for c in chords.values())
    res["u15"] = {"hook": lead, "stock": ref, "grp": g, **pv}
    check("15 UNISON 3, the first note: stock's three slots exactly (its state byte for byte), each a copy of the chord",
          bin(lead).count("1") == 3 and (lead, d0) == (ref, d0r) and hooked == e.save(SPANS) and good and g == lead
          and pv == {"pv_starts": 1, "pv_copies": 2} and e.read(PER_NOTE, 1)[0] == 3,
          f"hook {lead:#06x} stock {ref:#06x}, pv_grp {g:#06x}, {pv}, UNISON {e.read(PER_NOTE, 1)[0]}")
    # 16: a joining note joins every copy
    e.w32(LB.DUE, 1)
    before = e.save(SPANS)
    got, d0 = r.on(0, 64, new_tick=False)
    after = e.save(SPANS)
    inall = all(64 in r.held(s) and 64 in r.sounding(s) for s in copies_of(lead))
    check("16 a joining note: no slot, stock's state byte for byte, the note held and sounding in every copy",
          got == 0 and d0 == 0 and before == after and inall and r.count("pv_joins") == 1
          and r.count("pv_cjoins") == 2, f"d1 {got:#06x}, joins {r.count('pv_joins')} (copies {r.count('pv_cjoins')}), "
                                         f"held {[r.held(s) for s in copies_of(lead)]}")
    # 17: nine notes
    for n in (67, 71, 74, 77, 81, 84, 88):
        r.on(0, n)
    snd = [sorted(r.sounding(s)) for s in copies_of(lead)]
    check("17 nine notes: each copy sounds the newest eight, the oldest (60) dropped in each; three slots held",
          all(len(x) == 8 and 60 not in x for x in snd) and len({tuple(x) for x in snd}) == 1
          and r.count("pv_drops") == 3 and held() == lead, f"sounding {snd}, held slots {held():#06x}")
    # 18: a joined key-up, a sequenced joined note
    r.reset(unison=3)
    lead, _ = r.on(0, 60)
    r.on(0, 64)
    r.on(0, 67)
    base = e.save(SPANS)
    got, d0 = r.off(0, 64)
    hooked = e.save(SPANS)
    e.restore(base)
    ref, _ = r.off(0, 64, hook=False)
    stock = e.save(SPANS)
    e.restore(hooked)
    check("18 a joined note's key-up reaches every copy; stock's state as its own call leaves it",
          got == 0 and ref == 0 and hooked == stock and r.count("pv_rels") == 3
          and all(64 not in r.held(s) and 67 in r.held(s) for s in copies_of(lead)),
          f"rels {r.count('pv_rels')}, held {[r.held(s) for s in copies_of(lead)]}")
    r.reset(unison=3)
    lead, _ = r.on(0, 60)
    r.on(0, 64, length=3)
    want = struct.unpack(">i", e.read(0x401D8CE4 + 4 + 4 * 3, 4))[0]
    step = e.r32(0x402A132C)
    ends = {}
    frames = 0
    while len(ends) < 3 and frames < 100000:
        r.frame()
        frames += 1
        for s in copies_of(lead):
            if s not in ends and 64 not in r.held(s):
                ends[s] = frames
    expect = -(-want // step) + 1
    check("18 ... a sequenced joined note ends in every copy after stock's LEN for a slot, in the same frame",
          sorted(ends.values()) == [expect] * 3 and r.count("pv_lens") == 3,
          f"ended {ends} (expected frame {expect}), lens {r.count('pv_lens')}")
    # 19: the leader's key-up, the last key-up, the next note
    r.reset(unison=3)
    lead, _ = r.on(0, 60)
    r.on(0, 64)
    rel, _ = r.off(0, 60)
    o36, o40 = r.frame(off36=rel, w40=rel)
    kept = r.count("pv_kept")
    r.off(0, 64)
    p36, p40 = r.frame()
    nxt, _ = r.on(0, 72)
    check("19 the leader's key-up: stock releases the three slots, every copy's note-off kept back while 64 holds; the "
          "last key-up sends all three in one frame; the next note starts three new copies",
          rel == lead and not (o36 & lead) and not (o40 & lead) and kept & lead == lead and p36 & lead == lead
          and p40 & lead == lead and bin(nxt).count("1") == 3 and grp() == nxt and r.count("pv_starts") == 2,
          f"released {rel:#06x}, +36 {o36:#06x} then {p36:#06x}, kept {kept:#06x}, next {nxt:#06x}")
    # 20: one copy's slot lost; stop-all
    r.reset(unison=3)
    lead, _ = r.on(0, 60)
    r.on(0, 64)
    x = copies_of(lead)[1]
    was = e.r32(OWNER + 4 * x)
    e.w32(OWNER + 4 * x, 5)
    r.frame()
    got, _ = r.on(0, 67)
    rest = [s for s in copies_of(lead) if s != x]
    e.w32(OWNER + 4 * x, was)
    lost_ok = got == 0 and not r.chord(x)["live"] and all(67 in r.held(s) for s in rest)
    rel, _ = r.off(0, 60)
    r.frame(rel, rel)
    e.w32(STOP_ALL, 2)
    o36, _ = r.frame()
    e.w32(STOP_ALL, 0)
    keep = sum(1 << s for s in rest)
    check("20 one copy's slot lost: the other two take every join, nothing stuck; stop-all ends every copy",
          lost_ok and o36 & keep == keep and not any(r.held(s) for s in range(16)),
          f"lost slot {x}: joined {[r.held(s) for s in rest]}, +36 {o36:#06x}")
    # 21: the rows
    r.reset(unison=3)
    lead, _ = r.on(0, 60)
    r.on(0, 64)
    r.on(0, 55)
    r.off(0, 64)
    rows = {}
    for s in copies_of(lead):
        row = LB.SCRATCH + 0x780
        e.call(r.sym["pv_row"], s, row)
        w = [e.r32(row + 4 * j) for j in range(6)]
        rows[s] = [w[j // 2] >> (16 * (j & 1)) & 0xFFFF for j in range(12)]
    shape = {s: (h[0] & 0x80FF, tuple(x & 0x0FFF for x in h[1:11])) for s, h in rows.items()}
    res["u21"] = {s: " ".join(f"{x:04x}" for x in h) for s, h in rows.items()}
    check("21 the rows: every copy's row live with the same places (0, +4 held off, -5)",
          len(set(shape.values())) == 1 and all(h[0] & 0x8000 and (h[0] & 0x7F) == 60 for h in rows.values()),
          "; ".join(f"{s}: {v}" for s, v in res["u21"].items()))
    # 22: the stack
    from unicorn import UC_HOOK_CODE
    low = {"sp": LB.STACK}

    def deep(uc, addr, size, data):
        low["sp"] = min(low["sp"], uc.reg_read(LB.SP_REG))
    r.reset(unison=3)
    hk = e.uc.hook_add(UC_HOOK_CODE, deep)
    r.on(0, 60)
    r.on(0, 64)
    r.off(0, 64)
    d_hook = LB.STACK - low["sp"]
    low["sp"] = LB.STACK
    r.on(5, 60, hook=False)
    d_stock = LB.STACK - low["sp"]
    e.uc.hook_del(hk)
    res["u22_stack"] = {"hook": d_hook, "stock": d_stock}
    check("22 the stack with three copies: the hook paths within 256 bytes of stock's allocator alone",
          d_hook - d_stock <= 256, f"hook {d_hook} B, stock {d_stock} B")


POOL_N = 32                                     # csrc/para/one.h PV_POOL_N (dnfw.engines.analog2.para POOL_N)


def pool_scenarios(r: Rig, res: dict) -> None:
    """23..25: the shadow pool's limit (csrc/para/one.c pool_room)"""
    e = r.e

    def para_on(t):
        snd = r.kit + 52 + 1163 * t
        e.write(snd + 0xDE, bytes([A2_TYPE]))
        e.write(snd + MOD_AT, struct.pack(">H", 3 << 8))
        e.write(snd + ARP_AT, bytes([0]))

    def blocks():
        return sum(1 for s in range(16) if r.chord(s)["live"]
                   for p in r.chord(s)["places"][1:] if p["flags"] & PV_SOUND)

    def per_copy(m):
        return [sorted(r.sounding(s)) for s in copies_of(m)]
    # 23: the joining chord's copies alone over the pool
    r.reset(unison=5)
    lead, _ = r.on(0, 60)
    peak = 0
    for n in (62, 64, 65, 67, 69, 71, 72):
        r.on(0, n)
        peak = max(peak, blocks())
    snd = per_copy(lead)
    res["u23"] = {"copies": snd, "blocks": blocks(), "drops": r.count("pv_pool_drops")}
    check("23 UNISON 5, eight notes: each copy drops its oldest joined note for the pool; every copy the same notes, "
          "never over 32 blocks", bin(lead).count("1") == 5 and len({tuple(x) for x in snd}) == 1 and 72 in snd[0]
          and peak <= POOL_N and r.count("pv_pool_drops") == 1 and r.count("pv_pool_steals") == 0,
          f"copies {snd}, peak {peak} blocks, pool drops {r.count('pv_pool_drops')}")
    # 24: another note's held chord taken
    r.reset(unison=4)
    para_on(1)
    l1, _ = r.on(1, 40)
    for n in (41, 43, 45, 47, 48, 50, 52):
        r.on(1, n)
    l0, _ = r.on(0, 60)
    for n in (62, 64, 65, 67, 69, 71):
        r.on(0, n)
    before = blocks()
    r.on(0, 72)
    snd = per_copy(l0)
    gone = not r.chord(slot_of(l1))["live"] and not (e.r32(LB.HELD) & l1)
    res["u24"] = {"before": before, "after": blocks(), "copies": snd, "steals": r.count("pv_pool_steals")}
    check("24 a held chord of another note is taken for the pool (its slot released); every copy then holds all 8",
          before == 31 and gone and all(len(x) == 8 and 72 in x for x in snd) and blocks() <= POOL_N
          and r.count("pv_pool_steals") == 1, f"blocks {before} -> {blocks()}, track 1's chord ended {gone}, copies {snd}")
    # 24b: the taken chord's own key already up (its note-off kept back by PARA's HOLD): the note-off goes out then
    r.reset(unison=4)
    para_on(1)
    l1, _ = r.on(1, 40)
    for n in (41, 43, 45, 47, 48, 50, 52):
        r.on(1, n)
    rel, _ = r.off(1, 40)
    r.frame(rel, rel)
    kept = r.count("pv_kept") & l1
    l0, _ = r.on(0, 60)
    for n in (62, 64, 65, 67, 69, 71):
        r.on(0, n)
    r.on(0, 72)
    frame = LB.SCRATCH + 0x400
    off_bits = e.r32(frame - 164) & l1
    check("24b ... its own key already up (its note-off kept back): the steal sends that note-off, nothing stuck",
          rel == l1 and kept and off_bits and not r.chord(slot_of(l1))["live"] and not r.count("pv_kept") & l1,
          f"kept {kept:#06x}, the ISR's note-off bits {off_bits:#06x}")
    # 25: a releasing chord before a held one
    r.reset(unison=3)
    para_on(1)
    para_on(2)
    l1, _ = r.on(1, 40)
    for n in (41, 43, 45, 47, 48, 50, 52):
        r.on(1, n)
    l2, _ = r.on(2, 80)
    for n in (81, 83, 85, 87, 88, 90, 92):
        r.on(2, n)
    rel = 0
    for n in (80, 81, 83, 85, 87, 88, 90, 92):
        got, _ = r.off(2, n)
        rel |= got
    r.frame(rel, rel)
    l0, _ = r.on(0, 60)
    for n in (62, 64, 65, 67, 69, 71):
        r.on(0, n)
    before = blocks()
    releasing = r.chord(slot_of(l2))["live"]
    r.on(0, 72)
    ok = (releasing == 2 and not r.chord(slot_of(l2))["live"] and r.chord(slot_of(l1))["live"] == 1
          and all(len(x) == 8 for x in per_copy(l0)) and r.count("pv_pool_steals") == 1)
    check("25 a releasing chord is taken before a held one", ok,
          f"blocks {before}, track 2's chord {releasing} -> {r.chord(slot_of(l2))['live']}, track 1's "
          f"{r.chord(slot_of(l1))['live']}, steals {r.count('pv_pool_steals')}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", default=LB.SNAP)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    e = LB.Emu(a.snapshot)
    sym = LB.install(e)
    LB.bitrev_hooks(e)
    res: dict = {}
    rig = Rig(e, sym)
    scenarios(rig, res)
    unison_scenarios(rig, res)
    pool_scenarios(rig, res)
    res["pass"] = all(OK)
    print(("PASS" if all(OK) else "FAIL") + f": {sum(OK)} of {len(OK)} checks")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    return 0 if all(OK) else 1


if __name__ == "__main__":
    sys.exit(main())
