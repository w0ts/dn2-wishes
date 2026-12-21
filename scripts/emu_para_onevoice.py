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
2026-12-18 (the DN2, 1.1.0 and 1.1.1: hold C, hold E, release C, press C again, release C, release E: the note hung; a
double STOP ended the sound and left the track silent until PARA OFF and ON), on ANALOG 2 and on JUNO:
26  the chord's first note pressed again once its own key is up: it ends by its key-up (every order of the key-ups, again
    and again, twice without a key-up between, two other notes, UNISON 3), the chord's note-off goes out, the next note
    starts a new chord
27  the same frame: the first note's key up and down again (or its gate over and its next trig) between two frames: the
    new press is held, and ends by its own key-up (or its own gate)
28  timed and held mixed on the first note: a trig on it after its key ends by its own gate length; a trig over the
    running gate ends by the later of the two; a key on top of a gate holds to the key-up; a gate on top of a held key
    holds to the key-up
29  the first note dropped for a ninth, then pressed again: it sounds from a place of its own (the DSP never brings a
    dropped place 0 back), eight sound, its key-up ends it
30  the ARP's net ends a first note pressed again as any joined note
31  the chord's slot taken, lost and given up for the pool after the first note was pressed again: nothing stuck
32  stop-all as stock does it (its own 0x4002580a(2), what a double STOP calls, then the interrupt's own reset at
    0x400273fe..0x40027420) with a chord held, its keys down or up: every chord let go, its row left for the release
    tail, and the next note starts a new chord on a slot of its own; PARA OFF or the slot lost in that frame: cut
33  every sequence of up to RANDOM steps of key presses, key-ups, trigs and frames on three notes (seeded) against a
    model of which notes are held: the chord holds exactly those, each once, and its
    note-off goes out when there is none, never before
One STOP (2026-12-18). Stock ends every note the sequencer plays at once, whatever its length (its ISR pass at
0x40026fd6, the notes whose slot's record says source 1; one that starts in that frame goes on), and the ARP's (the STOP
key empties its key lists); a held key's goes on. Until then PARA's joined notes ignored it: a long one played its whole
gate, an INF one for ever. On ANALOG 2 and JUNO, with stock's pass run as stock runs it, then the build's hook in it:
34  a chord of sequenced notes (short, long, INF; UNISON; the first note's next trig in it): nothing held after the STOP,
    the note-off out, the next note a new chord
35  keys and sequenced notes in one chord, the same note from both: the keys' go on, the sequenced ones end; a joined
    note-on in the STOP's own frame goes on, and the next STOP ends it
36  the ARP's notes end, their gates running or not
The chord's number (2026-12-18, the DN2: every 16th chord played its first note alone), on ANALOG 2 and JUNO:
37  chords in a row, 18 a slot (stock gives each the next free slot), each ended before the next (alone and UNISON 3):
    each row live with a number of 1..15 (0 is the DSP's "no chord", dnfw.engines.analog2.para CSEQ), never the last
    chord's; every one of the 15 used; the joined note's number another one each time, all 16 used
A note let go stops while the others go on (2026-12-18, the User; until then it sounded until the last key-up), on ANALOG 2
and JUNO, alone and with UNISON 3:
38  C, E, G, let go one after the other in every order: each sounds 64..79 frames more (43..53 ms), then its SOUND goes in
    every copy, the first note's too; the others stay held and sounding, no note-off; the last one keeps its SOUND for the
    chord's release tail
39  the three keys let go within 30 ms, in every order: the chord is let go with all three sounding, and they stay so
40  a note pressed again while it waits, and after it has gone (the first note too: it then takes a joined place): it sounds
    once, held, for as long as its key is down
41  a sequenced chord of three different lengths (the first note the shortest, the middle, the longest): each ends by its own
    gate, then goes alone, the last in the chord's tail
42  eight held, one let go, a ninth pressed: the note let go makes room, never a held one; once it has gone nothing is dropped
43  one STOP, and the ARP's empty list, with other notes held: those notes go alone, the keys' play on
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
STOP_ALL = 0x4058F550                           # stock 1.12's stop-all word (until 2026-12-18 1.11's 0x4058E550 here and in
                                                # one.c, which 1.12 never writes: the check could not see it)
STOP_ONE = 0x4058F55C                           # stock's word for one STOP (its STOP key's handler 0x40025594 sets it)
SOURCE = 0x40288308                             # each slot's record, +4: its note's source (0x4002b256; 20 bytes a slot)
STOP_ALL_SET = 0x4002580A                       # stock's own setter (its double STOP, 0x400d9932, calls it with 2)
CTX, EVENT = LB.SCRATCH + 0x800, LB.SCRATCH + 0x900
A2_TYPE, MOD_AT, ARP_AT = 51, 20 + 2 * 37, 351   # ANALOG 2: 51 (22 until 2026-11-18)
SPANS = LB.SPANS + [(PER_NOTE, 16), (KEYS, 64), (LB.DUE, 4)]   # (the tick copy due: a join leaves it due, as a muted note)
PV_USED, PV_HELD, PV_SOUND, PV_TIMED = 1, 2, 4, 8
WAIT = (64, 79)                                 # frames a note let go sounds on before it goes alone (one.h PV_WAIT_TURNS)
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
        self.engine = A2_TYPE                       # track 0's machine type (26..36 run on JUNO too)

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

    def on(self, t, n, length=None, hook=True, new_tick=True, source=0):
        """a note-on (LEN byte LENGTH; None: a live note's, no timer; SOURCE the allocator's sixth argument, kept in the slot's
        record: 1 the sequencer, 2 a key): -> (slots given, older voices)"""
        if length is None:
            length = self.live
        if new_tick:
            self.e.w32(LB.DUE, 1)
        args = (t, n, 1, 0xF, LB.SCRATCH, source, 0, 0, self.kit + 52 + 1163 * t)
        d0, d1 = self._call(self.sym["load_alloc_hook"] if hook else LB.ALLOC, args, t, n, length)
        for s in range(16):                         # (2026-11-25) each slot given -> its track, as the ISR writes it
            if d1 >> s & 1:                         # (0x40026a00..: 0x80005308[k]; the rig had left every slot 0's)
                self.e.w32(OWNER + 4 * s, t)
        return d1, d0

    def off(self, t, n, hook=True, source=0):
        """a key-up (the ISR's second allocator call): -> (slots released, d0)"""
        args = (t, n, REL_TYPE, 0xF, 0, source, 0, 0, 0)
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
        e.write(snd + 0xDE, bytes([self.engine]))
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


# -- 2026-12-18: the chord's first note pressed again; stop-all ----------------------------------------------------------

GATE = 0x80005220                               # stock's gate timer a slot (0x40025f18)
RANDOM, SEEDS = 24, 60                          # 33: steps a sequence, sequences an engine


class Play:
    """keys, trigs and frames on track 0 as the ISR brings them: stock's releases (key-ups and gates) of one frame go
    into the note-off word the frame hook gets, the gates counted as 0x40025f18 counts them"""

    def __init__(self, r: Rig):
        self.r, self.e = r, r.e
        self.off = 0                                # this frame's note-offs so far (the ISR's fp-164)
        self.sent = 0                               # every note-off that went out
        self.new = 0                                # the slots with a note-on in this frame (the ISR's fp-172)
        self.step = r.e.r32(0x402A132C)

    def gate_of(self, length):
        return struct.unpack(">i", self.e.read(0x401D8CE4 + 4 + 4 * length, 4))[0]

    def on(self, n, length=None, source=0):
        got, _ = self.r.on(0, n, length=length, source=source)
        self.new |= got
        for s in copies_of(got):                    # the ISR's gate timer of a slot given (0x40026b04)
            self.e.w32(GATE + 4 * s, max(0, self.gate_of(length)) if length is not None else 0)
        self.off &= ~got
        return got

    def up(self, n, source=0):
        rel, _ = self.r.off(0, n, source=source)
        for s in copies_of(rel):                    # (0x40026df4.. : a released slot's gate is over)
            self.e.w32(GATE + 4 * s, 0)
        self.off |= rel
        return rel

    def gates(self):
        """the next ISR's first part: stock's gate timers (0x40025f18..0x40025f54), before its note events"""
        for s in range(16):
            left = struct.unpack(">i", self.e.read(GATE + 4 * s, 4))[0]
            if left > 0:
                self.e.w32(GATE + 4 * s, (left - self.step) & 0xFFFFFFFF)
                if left - self.step <= 0:
                    self.e.call(LB.KEY_UP, s)
                    self.off |= 1 << s

    def frame(self):
        o36, o40 = self.r.frame(off36=self.off, w40=self.off)
        self.off = self.new = 0
        self.sent |= o36
        self.gates()                                # (the next ISR's, so a trig after frame() comes after them)
        return o36

    def stop(self):
        """the ISR's pass for one STOP (0x40026fd6, the word 0x4058f55c): every slot whose note the sequencer played and
        that has no note-on in this frame is released; then the instruction that clears the word (0x40027064) as the build
        has it: stock's own, or the build's call there"""
        for s in range(16):
            if self.e.read(SOURCE + 20 * s, 1)[0] == 1 and not self.new >> s & 1:
                self.e.w32(GATE + 4 * s, 0)
                self.e.call(LB.KEY_UP, s)
                self.off |= 1 << s
        self.e.w32(STOP_ONE, 1)
        if "pv_stop_hook" in self.r.sym:
            self.e.call(self.r.sym["pv_stop_hook"])
            assert self.e.r32(STOP_ONE) == 0, "the hook leaves the STOP word set: the pass would run every frame"
        self.e.w32(STOP_ONE, 0)

    def live(self):
        return [s for s in range(16) if self.r.chord(s)["live"] == 1]

    def held(self):
        """the notes each copy of the current chord holds (one list: every copy the same), [] no chord holds one"""
        each = [sorted(set(self.r.held(s))) for s in self.live()]
        return each[0] if each and all(x == each[0] for x in each) else (each if each else [])


def ended(p: Play, lead: int) -> bool:
    """nothing held any more: the note-off of every slot of LEAD went out, and the next note starts a new chord"""
    r = p.r
    starts = r.count("pv_starts")
    quiet = not p.live() and p.sent & lead == lead and not r.count("pv_kept")
    got = p.on(72)
    return quiet and bool(got) and r.count("pv_starts") == starts + 1


def stop_one(r: Rig, res: dict, name: str) -> None:
    """34..36, one STOP (stock: a sequenced note ends at once whatever its length, an ARP's too, a held key's goes on)"""
    e = r.e
    C, E, G = 60, 64, 67
    SEQ, KEY, INF, LONG = 1, 2, 127, 100

    def after(p):
        """the frame of the STOP and two more: what is held at its end, in both"""
        p.frame()
        h = p.held()
        p.frame()
        p.frame()
        return h if h == p.held() else [h, p.held()]
    # 34: every note sequenced
    out = {}
    for what, lens in (("short", (14, 14, 14)), ("long", (LONG,) * 3), ("INF", (INF,) * 3), ("mixed", (3, INF, LONG))):
        for uni in (None, 3):
            for twice in (False, True):                     # (the first note's next trig while the chord holds)
                r.reset(unison=uni)
                p = Play(r)
                lead = p.on(C, length=lens[0], source=SEQ)
                for n, ln in zip((E, G), lens[1:]):
                    p.on(n, length=ln, source=SEQ)
                for _ in range(2):
                    p.frame()
                if twice:
                    p.on(C, length=lens[1], source=SEQ)
                    p.frame()
                down = p.held()
                p.sent = 0
                p.stop()
                left = after(p)
                out[f"{what}{', UNISON 3' if uni else ''}{', C again' if twice else ''}"] = (
                    down == [C, E, G] and left == [] and p.sent & lead == lead and ended(p, lead)) or f"{down} then {left}"
    res[f"one_stop_{name}"] = out
    check(f"34 {name}: one STOP ends every sequenced note of a chord at once, as stock's own (short, long, INF, the first "
          "note's next trig), its note-off goes out, the next note starts a new chord",
          all(v is True for v in out.values()), "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:300])
    # 35: keys and sequenced notes mixed; a note-on in the STOP's own frame
    out = {}
    for what, notes, want in (("keys alone", ((C, KEY), (E, KEY)), [C, E]),
                              ("a key joined a trig", ((C, SEQ), (E, KEY)), [E]),
                              ("a trig joined a key", ((C, KEY), (E, SEQ)), [C]),
                              ("the key's note pressed by a trig too", ((C, KEY), (E, KEY), (C, SEQ)), [C, E]),
                              ("the trig's note pressed by a key too", ((C, SEQ), (E, SEQ), (C, KEY)), [C]),
                              ("a joined trig's note pressed by a key too", ((C, SEQ), (E, SEQ), (E, KEY)), [E]),
                              ("a joined key's note pressed by a trig too", ((C, KEY), (E, KEY), (E, SEQ)), [C, E]),
                              ("a trig, a key, a trig on the first note", ((C, SEQ), (E, KEY), (C, KEY), (C, SEQ)), [C, E])):
        for uni in (None, 3):
            r.reset(unison=uni)
            p = Play(r)
            lead = 0
            for n, src in notes:
                lead |= p.on(n, length=INF, source=src)
                p.frame()
            p.sent = 0
            p.stop()
            left = after(p)
            early = p.sent & lead
            starts, joins = r.count("pv_starts"), r.count("pv_joins")
            p.on(G, length=INF, source=KEY)                 # a key more joins the chord that goes on
            p.frame()
            goes = r.count("pv_starts") == starts and r.count("pv_joins") == joins + 1 and p.held() == sorted(want + [G])
            for n in want + [G]:
                p.up(n, source=KEY)
            p.frame()
            out[f"{what}{', UNISON 3' if uni else ''}"] = (left == want and not early and goes and ended(p, lead)
                                                           ) or f"held {left}, not {want}; note-off {early:#x}"
    r.reset()
    p = Play(r)
    lead = p.on(C, length=INF, source=SEQ)
    p.on(E, length=INF, source=SEQ)
    p.frame()
    p.on(G, length=INF, source=SEQ)                         # its note-on in the STOP's frame: stock lets such a note go on
    p.stop()
    left = after(p)
    out["a joined note-on in the STOP's own frame goes on, as stock's"] = left == [G] or f"held {left}"
    p.stop()
    left = after(p)
    out["... and the next STOP ends it"] = (left == [] and ended(p, lead)) or f"held {left}"
    res[f"one_stop_keys_{name}"] = out
    check(f"35 {name}: one STOP with keys held: their notes go on, the sequenced ones end", all(v is True for v in out.values()),
          "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:400])
    # 36: the ARP's notes (timed, whoever holds its keys): the STOP key empties stock's key lists, stock lets its slots go
    out = {}
    for what, src, keys, want in (("its keys held, STOP", KEY, 0, []), ("from a trig, STOP", SEQ, 0, []),
                                  ("a STOP that left its list", KEY, 1, [C, E])):
        r.reset()
        e.write(r.kit + 52 + ARP_AT, bytes([1]))
        e.w32(KEYS, 1)
        p = Play(r)
        lead = p.on(C, length=14, source=src)
        p.on(E, length=LONG, source=src)
        p.frame()
        e.w32(KEYS, keys)
        if not keys:                                        # (stock's own pass over its ARP slots, 0x40026f68)
            e.call(LB.KEY_UP, slot_of(lead))
            p.off |= lead
        p.stop()
        left = after(p)
        e.w32(KEYS, 0)
        e.write(r.kit + 52 + ARP_AT, bytes([0]))
        out[what] = left == want or f"held {left}, not {want}"
        if not want:
            out[what] = (out[what] is True and ended(p, lead)) or f"{out[what]}; not ended"
    res[f"one_stop_arp_{name}"] = out
    check(f"36 {name}: one STOP ends the ARP's notes, their gates running or not", all(v is True for v in out.values()),
          "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:300])


def numbers_in_a_row(r: Rig, res: dict, name: str) -> None:
    """37: the chord's number and its places', 18 chords a slot"""
    e, row = r.e, LB.SCRATCH + 0x780
    for uni in (None, 3):
        r.reset(unison=uni)
        last: dict = {}
        bad, nos, joined = [], set(), set()
        chords = 18 * 16 // (uni or 1)
        for i in range(chords):
            got, _ = r.on(0, 60)
            r.on(0, 64)
            r.frame()
            for s in (s for s in range(16) if got >> s & 1):
                e.call(r.sym["pv_row"], s, row)
                w = struct.unpack(">12H", e.read(row, 24))          # (pv_row's words: halfword 2 j low, 2 j + 1 high)
                h0, h2 = w[1], w[3]
                head, place = h0 >> 8 & 15, h2 >> 12
                was = last.get(s)
                if not h0 & 0x8000 or not head or (was and (was[0] == head or was[1] == place)):
                    bad.append((i + 1, s, hex(h0), hex(h2), was))
                last[s] = (head, place)
                nos.add(head)
                joined.add(place)
            for n in (60, 64):
                rel, _ = r.off(0, n)
                r.frame(off36=rel, w40=rel)
            for s in (s for s in range(16) if got >> s & 1):        # (the chord over: as the DSP's quiet reports end it)
                e.write(r.sym["pv_ch"] + CHORD * s, b"\0")
                e.write(r.sym["pv_live"] + s, b"\0")
                for k in range(PLACES):
                    e.write(r.sym["pv_ch"] + CHORD * s + 9 + HEAD * k, b"\0")
        res[f"numbers_{name}_{uni or 1}"] = {"bad": bad[:4], "chord": sorted(nos), "joined": sorted(joined)}
        check(f"37 {name}{', UNISON 3' if uni else ''}: {chords} chords in a row: each row's number 1..15, never the last one's",
              not bad and len(last) == 16 and nos == set(range(1, 16)) and joined == set(range(16)),
              f"slots {sorted(last)}, chord numbers {sorted(nos)}, joined {sorted(joined)}, wrong {len(bad)}: {bad[:2]}")


def let_go_alone(r: Rig, res: dict, name: str) -> None:
    """38..43: a note let go while others hold stops alone"""
    import itertools
    e = r.e
    C, E, G = 60, 64, 67
    SEQ, KEY, INF = 1, 2, 127

    def begin(notes, unison=None, lens=None, source=0, wait=1):
        r.reset(unison=unison)
        e.write(GATE, bytes(64))
        p = Play(r)
        lead = p.on(notes[0], length=lens[0] if lens else None, source=source)
        for i, n in enumerate(notes[1:], 1):
            p.on(n, length=lens[i] if lens else None, source=source)
        for _ in range(wait):
            p.frame()
        return p, lead, copies_of(lead)

    def snd(slots):
        return [sorted(r.sounding(s)) for s in slots]

    def goes(p, slots, gone, stay, lead):
        """frames on until GONE sounds in no copy: ({slot: frames}, what went wrong with the others)"""
        at, wrong = {}, ""
        for n in range(1, 3 * WAIT[1]):
            o = p.frame()
            for s in slots:
                x = r.sounding(s)
                if gone not in x and s not in at:
                    at[s] = n
                if sorted(y for y in x if y != gone) != stay or sorted(r.held(s)) != stay or o & lead:
                    wrong = wrong or f"frame {n}, slot {s}: sounding {x}, held {r.held(s)}, note-off {o & lead:#x}"
            if len(at) == len(slots):
                break
        return at, wrong

    def in_time(at, slots):
        return len(at) == len(slots) and all(WAIT[0] < n <= WAIT[1] + 1 for n in at.values())   # (its key-up's frame is 1)
    # 38
    bad, seen = [], set()
    for uni in (None, 3):
        for i, order in enumerate(itertools.permutations((C, E, G))):
            p, lead, slots = begin((C, E, G), uni, wait=1 + 5 * i)       # (another phase of the chord's turn each time)
            p.sent = 0
            stay = [C, E, G]
            for x in order[:2]:
                p.up(x)
                stay.remove(x)
                at, wrong = goes(p, slots, x, stay, lead)
                seen |= set(at.values())
                if wrong or not in_time(at, slots):
                    bad.append(f"UNISON {uni or 1}, up {order}, {x}: {at} {wrong}")
            p.up(order[2])
            p.frame()
            off = p.sent & lead == lead
            for _ in range(2 * WAIT[1]):
                p.frame()
            if not off or p.live() or snd(slots) != [[order[2]]] * len(slots):
                bad.append(f"UNISON {uni or 1}, up {order}, the last: note-off {off}, sounding {snd(slots)}")
    res[f"alone_{name}"] = {"frames": sorted(seen), "bad": bad[:4]}
    check(f"38 {name}: C, E, G let go one by one in every order: each stops alone {WAIT[0]}..{WAIT[1]} frames later in every copy, "
          "the last in the chord's tail", not bad, f"gone in frames {min(seen, default=0)}..{max(seen, default=0)} (1: the "
          f"key-up's); {len(bad)} wrong: {bad[:2]}")
    # 39
    bad, n_lifts = [], 0
    for uni, phases in ((None, range(0, 16, 3)), (3, (0, 7))):
        for order in itertools.permutations((C, E, G)):
            for gaps in ((0, 0), (0, 15), (15, 15), (22, 23), (45, 0), (0, 45)):        # (45 frames: 30 ms)
                for phase in phases:
                    p, lead, slots = begin((C, E, G), uni, wait=1 + phase)
                    p.sent = 0
                    for x, gap in zip(order, (*gaps, 1)):
                        p.up(x)
                        for _ in range(gap):
                            p.frame()
                    first = (p.sent & lead, p.live(), snd(slots))
                    for _ in range(WAIT[1] + 20):
                        p.frame()
                    n_lifts += 1
                    if first != (lead, [], [[C, E, G]] * len(slots)) or snd(slots) != [[C, E, G]] * len(slots):
                        bad.append(f"UNISON {uni or 1}, up {order} {gaps} frames apart: {first}, later {snd(slots)}")
    check(f"39 {name}: the keys let go within 30 ms: every note in the chord's release tail ({n_lifts} lifts)", not bad,
          f"{len(bad)} wrong: {bad[:2]}")
    # 40
    out = {}
    for x in (C, E):
        for what, n in (("while it waits", 20), ("as its wait ends", WAIT[0]), ("after it has gone", 2 * WAIT[1])):
            for uni in (None, 3):
                p, lead, slots = begin((C, E, G), uni)
                p.sent = 0
                p.up(x)
                for _ in range(n):
                    p.frame()
                was = [x in r.sounding(s) for s in slots]
                p.on(x)
                for _ in range(3 * WAIT[1]):
                    p.frame()
                on = snd(slots) == [[C, E, G]] * len(slots) and p.held() == [C, E, G] and not p.sent & lead
                at = [[k for k, y in enumerate(r.chord(s)["places"]) if y["note"] == x and y["flags"] & PV_SOUND] for s in slots]
                own = all(k == [0] for k in at) if x == C and n <= WAIT[0] else all(len(k) == 1 and k[0] > 0 for k in at)
                p.up(x)
                a, wrong = goes(p, slots, x, sorted({C, E, G} - {x}), lead)
                for y in {C, E, G} - {x}:
                    p.up(y)
                p.frame()
                out[f"{x} {what}, UNISON {uni or 1}"] = (
                    was == [n <= WAIT[0]] * len(slots) and on and own and in_time(a, slots) and not wrong and ended(p, lead)
                ) or f"before {was}, sounds on {on}, places {at}, then {a} {wrong}"
    check(f"40 {name}: a note let go and pressed again, in its wait and after it: it sounds once, held to its key-up",
          all(v is True for v in out.values()), "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:400])
    # 41
    bad = []
    for uni in (None, 3):
        for lens in ((3, 12, 30), (12, 30, 3), (30, 3, 12), (30, 12, 3)):
            p, lead, slots = begin((C, E, G), uni, lens=lens, source=SEQ, wait=0)
            p.sent = 0
            want = {n: -(-p.gate_of(ln) // p.step) for n, ln in zip((C, E, G), lens)}
            end: dict = {n: {} for n in (C, E, G)}
            gone: dict = {n: {} for n in (C, E, G)}
            for f in range(max(want.values()) + 2 * WAIT[1]):               # (frame 0: the note-ons')
                p.frame()
                for s in slots:
                    h, x = r.held(s), r.sounding(s)
                    for n in (C, E, G):
                        if n not in h:
                            end[n].setdefault(s, f)
                        if n not in x:
                            gone[n].setdefault(s, f)
            last = max(want, key=lambda n: want[n])
            for n in (C, E, G):
                each = [(end[n].get(s, -1), gone[n].get(s)) for s in slots]
                good = all(abs(a - want[n]) <= 1 and (b is None if n == last else b is not None and WAIT[0] <= b - a <= WAIT[1])
                           for a, b in each)
                if not good:
                    bad.append(f"UNISON {uni or 1}, LEN {lens}, {n}: (held to, sounding to) {each}, its gate {want[n]}")
            if p.sent & lead != lead or p.live():
                bad.append(f"UNISON {uni or 1}, LEN {lens}: not let go")
    check(f"41 {name}: a sequenced chord of three lengths: each note ends by its own gate and goes alone, the last in the tail",
          not bad, f"{len(bad)} wrong: {bad[:2]}")
    # 42
    eight = (60, 62, 64, 65, 67, 69, 71, 72)
    out = {}
    for x in (60, 67, 72):
        for what, n in (("in its wait", 10), ("gone", 2 * WAIT[1])):
            p, lead, slots = begin(eight)
            p.up(x)
            for _ in range(n):
                p.frame()
            p.on(74)
            p.frame()
            want = sorted({*eight, 74} - {x})
            drops = r.count("pv_drops")
            out[f"{x} {what}"] = (snd(slots) == [want] and p.held() == want and drops == (n == 10)
                                  ) or f"sounding {snd(slots)}, held {p.held()}, dropped {drops}"
    check(f"42 {name}: eight held, one let go, a ninth pressed: the note let go makes room, no held note dropped",
          all(v is True for v in out.values()), "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:400])
    # 43
    out = {}
    for what, first, rest in (("the first note the sequencer's", SEQ, KEY), ("the first note a key's", KEY, SEQ)):
        for uni in (None, 3):
            r.reset(unison=uni)
            e.write(GATE, bytes(64))
            p = Play(r)
            lead = p.on(C, length=INF, source=first)
            slots = copies_of(lead)
            p.on(E, length=INF, source=rest)
            p.frame()
            p.frame()
            p.sent = 0
            x, stay = (C, [E]) if first == SEQ else (E, [C])
            p.stop()
            at, wrong = goes(p, slots, x, stay, lead)
            out[f"STOP, {what}, UNISON {uni or 1}"] = (in_time(at, slots) and not wrong) or f"{at} {wrong}"
    p, lead, slots = begin((C, E))
    e.write(r.kit + 52 + ARP_AT, bytes([1]))                # (the ARP on, its list empty: the joined note's net)
    at, wrong = goes(p, slots, E, [C], lead)
    e.write(r.kit + 52 + ARP_AT, bytes([0]))
    out["the ARP's list empty"] = (in_time(at, slots) and not wrong) or f"{at} {wrong}"
    check(f"43 {name}: one STOP, the ARP's empty list: the notes they end go alone, the others play on",
          all(v is True for v in out.values()), "; ".join(f"{k}: {v}" for k, v in out.items() if v is not True)[:400])


def again_scenarios(r: Rig, res: dict, name: str) -> None:
    """26..36 on the Rig's engine"""
    e = r.e
    C, E, G = 60, 64, 67

    def begin(*notes, unison=None, length=None):
        r.reset(unison=unison)
        e.write(GATE, bytes(64))
        p = Play(r)
        lead = p.on(notes[0], length=length)
        for n in notes[1:]:
            p.on(n)
        p.frame()
        return p, lead

    def run(p, *steps):
        for x in steps:
            (p.on if x > 0 else p.up)(abs(x))
            p.frame()
    # 26
    orders = {"C up, C, C up, E up": ((C, E), (-C, C, -C, -E)), "C up, C, E up, C up": ((C, E), (-C, C, -E, -C)),
              "C again four times": ((C, E), (-C, C, -C, C, -C, C, -C, C, -C, -E)),
              "C twice, no key-up between": ((C, E), (-C, C, C, -C, -E)),
              "C twice from the start": ((C, E), (C, -C, -E)), "E again": ((C, E), (-E, E, -E, -C)),
              "E twice, no key-up between": ((C, E), (E, -E, -C)),
              "C and E again": ((C, E), (-C, C, -E, E, -C, -E)),
              "three notes, C again, up in the order E G C": ((C, E, G), (-C, C, -E, -G, -C)),
              "three notes, C again, up in the order G C E": ((C, E, G), (-C, C, -G, -C, -E)),
              "UNISON 3": ((C, E), (-C, C, -C, -E))}
    bad, hung = [], []
    for what, (first, steps) in orders.items():
        p, lead = begin(*first, unison=3 if what == "UNISON 3" else None)
        down = set(first)
        for x in steps:
            run(p, x)
            down = down | {x} if x > 0 else down - {-x}
            if p.held() != sorted(down):
                bad.append(f"{what}: after {x:+d} held {p.held()}, the keys {sorted(down)}")
        if not ended(p, lead):
            hung.append(what)
    check(f"26 {name}: the first note pressed again: held by its key, ended by its key-up, the chord ends and the next "
          f"note starts a new one ({len(orders)} orders)", not bad and not hung, "; ".join(
              ([f"HANGS: {hung}"] if hung else []) + bad[:3]))
    # 27
    p, lead = begin(C, E)
    p.up(C), p.on(C)                                        # both in one frame
    p.frame()
    h1 = p.held()
    run(p, -E)
    h2, sent = p.held(), p.sent & lead
    run(p, -C)
    ok = h1 == [C, E] and h2 == [C] and not sent and ended(p, lead)
    p, lead = begin(C)                                      # alone: the key up and down in one frame
    p.up(C), p.on(C)
    p.frame()
    h3 = p.held()
    run(p, -C)
    ok3 = h3 == [C] and ended(p, lead)
    check(f"27 {name}: the first note's key up and down in one frame: the new press held to its own key-up", ok and ok3,
          f"with E held {h1} then {h2}; alone {h3}")
    p, lead = begin(C, length=3)
    gate = p.gate_of(3)
    frames = -(-gate // p.step)
    for _ in range(frames - 1):
        p.frame()
    over = bool(p.off & lead)                               # its gate ended in this ISR's first part ...
    p.on(C, length=3)                                       # ... and its next trig comes in the same one
    p.frame()
    h1 = p.held()
    n = 1
    while p.held() and n < 10 * frames:
        p.frame()
        n += 1
    res[f"same_frame_gate_{name}"] = {"frames": n, "gate": frames}
    check(f"27 {name}: its gate over and its next trig in one frame: the trig plays its own gate", over and h1 == [C]
          and abs(n - frames) <= 1 and ended(p, lead), f"held {h1}, {n} frames, a gate is {frames}")
    # 28
    out = {}

    def length_of(p, limit):
        k = 0
        while C in (p.held() or []) and k < limit:
            p.frame()
            k += 1
        return k
    p, lead = begin(C, E)
    run(p, -C)
    p.on(C, length=3)                                       # a trig on the released first note
    out["trig after the key"] = length_of(p, 10 * frames)
    run(p, -E)
    ok = abs(out["trig after the key"] - frames) <= 1 and ended(p, lead)
    p, lead = begin(C, E, length=3)
    for _ in range(frames // 2):
        p.frame()
    p.on(C, length=3)                                       # a trig over the running gate
    out["trig over a gate"] = length_of(p, 10 * frames)
    run(p, -E)
    ok &= abs(out["trig over a gate"] - frames) <= 1 and ended(p, lead)
    p, lead = begin(C, E, length=3)
    p.on(C)                                                 # a key on top of the gate
    for _ in range(2 * frames):
        p.frame()
    out["key over a gate"] = p.held()
    run(p, -C, -E)
    ok &= out["key over a gate"] == [C, E] and ended(p, lead)
    p, lead = begin(C, E)
    p.on(C, length=3)                                       # a trig on top of the held key
    for _ in range(2 * frames):
        p.frame()
    out["trig over a key"] = p.held()
    run(p, -C, -E)
    ok &= out["trig over a key"] == [C, E] and ended(p, lead)
    res[f"mixed_{name}"] = out
    check(f"28 {name}: gates and keys mixed on the first note", ok, f"{out}, a gate is {frames} frames")
    # 29
    p, lead = begin(C, 62, 64, 65, 67, 69, 71, 72)
    run(p, 74)                                              # the ninth: C dropped
    dropped = C not in r.sounding(slot_of(lead))
    run(p, -C, C)
    c = r.chord(slot_of(lead))
    own = [k for k, x in enumerate(c["places"]) if x["note"] == C and x["flags"] & PV_SOUND]
    snd = len(r.sounding(slot_of(lead)))
    run(p, -C, -62, -64, -65, -67, -69, -71, -72, -74)
    check(f"29 {name}: the dropped first note pressed again: a joined place of its own, eight sound, it all ends",
          dropped and own and own[0] > 0 and snd == 8 and ended(p, lead), f"dropped {dropped}, C at place {own}, {snd} sound")
    # 30
    p, lead = begin(C, E)
    run(p, -C, C)
    e.write(r.kit + 52 + ARP_AT, bytes([1]))
    e.w32(KEYS, 1)
    p.frame()
    h1 = p.held()
    e.w32(KEYS, 0)
    p.frame()
    h2 = p.held()
    e.write(r.kit + 52 + ARP_AT, bytes([0]))
    check(f"30 {name}: the ARP's net: the first note pressed again held while its key list holds a key, then ended",
          h1 == [C, E] and h2 == [] and ended(p, lead), f"held {h1} then {h2}")
    # 31
    p, lead = begin(C, E)
    run(p, -C, C)
    L = slot_of(lead)
    e.w32(OWNER + 4 * L, 5)                                 # the slot another track's
    p.frame()
    lost = not r.chord(L)["live"] and not p.held()
    e.w32(OWNER + 4 * L, 0)
    r.reset(reserve={0: 0x0001})
    p = Play(r)
    lead = p.on(C)
    p.on(E)
    p.frame()
    run(p, -C, C)
    e.write(r.kit + 52 + MOD_AT, struct.pack(">H", 0))      # (PARA OFF: the note cannot join, its one slot is the chord's)
    t0 = r.count("pv_taken")
    got = p.on(36)
    taken = got == lead and r.count("pv_taken") == t0 + 1 and not r.chord(slot_of(lead))["live"]
    r.reset(unison=4)
    snd = r.kit + 52 + 1163                                 # track 1 too: an 8-note chord, its first note pressed again
    e.write(snd + 0xDE, bytes([r.engine]))
    e.write(snd + MOD_AT, struct.pack(">H", 3 << 8))
    e.write(snd + ARP_AT, bytes([0]))
    l1, _ = r.on(1, 40)
    for n in (41, 43, 45, 47, 48, 50, 52):
        r.on(1, n)
    rel, _ = r.off(1, 40)
    r.frame(rel, rel)
    r.on(1, 40)
    r.frame()
    for n in (60, 62, 64, 65, 67, 69, 71, 72):
        r.on(0, n)
    given = not r.chord(slot_of(l1))["live"] and e.r32(LB.SCRATCH + 0x400 - 164) & l1 and not r.count("pv_kept") & l1
    check(f"31 {name}: the chord's slot lost, taken, given up for the pool, the first note pressed again: nothing stuck",
          lost and taken and given, f"lost {bool(lost)}, taken {bool(taken)}, for the pool {bool(given)}")
    # 32
    out = {}
    for what, steps in (("keys down", ()), ("C's key up", (-C,)), ("C pressed again", (-C, C)),
                        ("C again and up", (-C, C, -C))):
        for uni in (None, 3):
            p, lead = begin(C, E, unison=uni)
            run(p, *steps)
            row = LB.SCRATCH + 0x780
            e.call(r.sym["pv_row"], slot_of(lead), row)
            was = e.read(row, 24)
            e.call(STOP_ALL_SET, 2)                         # stock's double STOP: the word ...
            word = e.r32(STOP_ALL)
            o36 = p.frame()
            e.call(LB.RESET)                                # ... and what the interrupt does with it after the hook
            e.w32(STOP_ALL, 1)                              # (0x40027402 the allocator's reset, 0x40027420 the word 1)
            e.call(r.sym["pv_row"], slot_of(lead), row)
            now = e.read(row, 24)
            old, new = ([x & ~0x0100 for x in struct.unpack(">12H", b)] for b in (was, now))   # (all but the held bits)
            tail = old == new and any(old)
            rest = [s for s in range(16) if r.chord(s)["live"] == 1]
            starts = r.count("pv_starts")
            p.frame()
            got = p.on(E)                                   # E's key: pressed again, its old press still down or not
            p.frame()
            new = bool(got) and r.count("pv_starts") == starts + 1 and p.held() == [E]
            p.up(E)
            p.sent = 0
            p.frame()
            out[f"{what}{', UNISON 3' if uni else ''}"] = bool(word == 2 and not rest and o36 & lead == (lead if steps
                                                               and steps[0] == -C else 0) and tail and new
                                                               and not p.held() and p.sent & got == got)
    for what in ("PARA OFF", "the slot lost"):              # (a kit or project load: both in the stop-all's frame)
        p, lead = begin(C, E)
        s = slot_of(lead)
        if what == "PARA OFF":
            e.write(r.kit + 52 + MOD_AT, struct.pack(">H", 0))
        else:
            e.w32(OWNER + 4 * s, 5)
        e.call(STOP_ALL_SET, 2)
        p.frame()
        out[f"{what} in the same frame: cut"] = r.chord(s)["live"] == 0 and not p.held()
        e.w32(OWNER + 4 * s, 0)
    e.w32(STOP_ALL, 0)
    res[f"stop_{name}"] = out
    check(f"32 {name}: a double STOP with a chord held: let go with its tail, the next note a new chord on its own slot",
          all(out.values()), ", ".join(f"{k}: {'ok' if v else 'SILENT / STUCK'}" for k, v in out.items()))
    # 34, 35, 36 (2026-12-18): one STOP
    stop_one(r, res, name)
    # 33
    import random
    bad = []
    for seed in range(SEEDS):
        rnd = random.Random(seed)
        uni = 3 if seed % 5 == 4 else None
        r.reset(unison=uni)
        e.write(GATE, bytes(64))
        p = Play(r)
        keys: set = set()
        log = []
        lead = 0                                            # the current chord's slots, their note-off not out yet
        left: dict = {}                                     # each note let go while others hold: its frames since
        wrong = ""
        for _ in range(RANDOM):
            n = rnd.choice((C, E, G))
            act = rnd.choice(("on", "on", "up", "up", "frame", "frame"))
            rest = rnd.choice((1, 1, 1, 17, 40, 90))        # (2026-12-18: waits begun, pressed into and over)
            if act == "on":                                 # (its key down already: MIDI may send a note-on twice)
                got = p.on(n)
                if got:
                    lead, p.sent, left = got, 0, {}
                keys.add(n)
                left.pop(n, None)
            elif act == "up" and n in keys:
                p.up(n)
                keys.discard(n)
                left[n] = 0
            else:
                act = "frame"
            log.append(f"{rest} frames" if act == "frame" else f"{act} {n}")
            for _f in range(rest if act == "frame" else 0):
                p.frame()
                left = {k: v + 1 for k, v in left.items()}
                for s in p.live():                          # each held note sounds; one let go for its wait, then no more
                    x = r.sounding(s)
                    off = [k for k in keys if k not in x] + [k for k, v in left.items()
                                                             if (v <= WAIT[0] and k not in x) or (v > WAIT[1] and k in x)]
                    if off or len(x) != len(set(x)):
                        wrong = f"slot {s} sounds {x}, the keys {sorted(keys)}, let go {left}"
                twice = any(len(set(r.held(s))) != len(r.held(s)) for s in p.live())
                if p.held() != sorted(keys) or twice:
                    wrong = f"held {p.held()}, the keys {sorted(keys)}{', one twice' if twice else ''}"
                elif not wrong and p.sent & lead != (0 if keys else lead):
                    wrong = f"the note-off {p.sent & lead:#x} of {lead:#x} out with the keys {sorted(keys)}"
                lead = lead if keys else 0
                if wrong:
                    break
            if wrong:
                break
        if not wrong:
            for n in sorted(keys):
                p.up(n)
            p.frame()
            if p.live() or r.count("pv_kept") or p.sent & lead != lead:
                wrong = f"every key up: chords {p.live()}, the note-off {p.sent & lead:#x} of {lead:#x}"
        if wrong:
            bad.append(f"seed {seed}: {', '.join(log)}: {wrong}")
    res[f"random_{name}"] = {"bad": len(bad), "first": bad[:1]}
    check(f"33 {name}: {SEEDS} random key sequences: the chord holds exactly the keys held, its note-off goes out with the last and never before",
          not bad, f"{len(bad)} wrong; {bad[0] if bad else ''}"[:400])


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
    for rig.engine, name in ((A2_TYPE, "ANALOG 2"), (LB.JUNO_TYPE, "JUNO")):
        again_scenarios(rig, res, name)
        numbers_in_a_row(rig, res, name)
        let_go_alone(rig, res, name)
    res["pass"] = all(OK)
    print(("PASS" if all(OK) else "FAIL") + f": {sum(OK)} of {len(OK)} checks")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    return 0 if all(OK) else 1


if __name__ == "__main__":
    sys.exit(main())
