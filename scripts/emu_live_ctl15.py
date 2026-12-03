"""Live control's stage 15 on the emulator (csrc/livectl/edit.c, docs/design/live-control/live-control.md "Stage 15"): the Launchpad's
step commands: STEP ops 3 ADD and 4 REMOVE (a step's chord), and the commands the later commits add (chord read, step mute, grid speed).

The ColdFire alone on the coupled emulator (as emu_live_ctl2.py). Two runs from the same snapshot, compared by the gate:

    (build)   LIVE ON; the writes through STEP (48) and the later requests, each checked against the pattern's bytes
    --stock   the stock image: the same end states made through stock's own routines (the trig toggle 0x40054850, the whole-chord
              setter 0x400350b6 with the same records), the pattern hashed at the same checkpoints

The pattern (up to its length word, the pool's allocation map included) is hashed at each checkpoint; the gate requires the build's
hashes to equal stock's. Nothing here needs the sequencer to run, except the mute check (a later commit).

Usage (bench): python -u scripts/emu_live_ctl15.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock] [--json OUT]"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from emu_live_ctl import Paced, SEQ_PATTERN, STRIDE, P_POOL, P_FIRST, P_NEXT, P_LEN, T_LEN, SCRATCH  # noqa: E402
from emu_live_ctl2 import setup, APP, TRK_BASE, TRIG_SET, P_END  # noqa: E402

CHORD_SET = 0x400350B6
VEC = SCRATCH + 0x800                                   # the records and the vector the stock control passes
TRK, STEP = 0, 4
FREE = 0xFF                                             # vel / len 255: the track's own


MUTE_SET = 0x40054988
MUTE_STEPS = {0: 60, 4: 62, 8: 64, 12: 65}              # track 1's trigs; step 8 gets muted


def mute_part(c, a, rx, tobj, flags, pat_hash, step_op, chord, pat, fails, cps, rep, lay):
    """STEP MUTE (75): the flag, the sequencer's builders, and stock's own setter as the control"""
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    from emu_live_ctl import TICK_SITE, START_SITE, FRAMES, SEQ_PLAYING, K_PLAY, K_STOP
    log: list[list[int]] = []                           # [src, track, step, record made]

    def on_site(uc_, address, size, user):
        sp = c.uc.reg_read(K.UC_M68K_REG_A7)
        trk, _p, _k, step = struct.unpack(">4I", bytes(c.uc.mem_read(sp, 16)))
        log.append([int(address == START_SITE), trk, step & 0xFF, int(c.uc.reg_read(K.UC_M68K_REG_D0) != 0)])
    for va in (TICK_SITE, START_SITE):
        c.uc.hook_add(UC_HOOK_CODE, on_site, begin=va, end=va)

    def key(code):
        return divmod(code - 1, 8)

    def place(t, s, note):
        if a.stock:
            c.call(TRIG_SET, tobj(t), s, 1)
            idx = struct.unpack(">h", c.read(pat + P_FIRST + 256 * t + 2 * s, 2))[0]
            c.poke(pat + P_POOL + 6 * idx + 2, bytes([note, 100, 10]))
            c.periods(4)
        else:
            step_op(2, note, 100, 10, t, s)

    def mute(t, s, on):
        if a.stock:
            c.call(MUTE_SET, tobj(t), s, on)
            c.periods(4)
            return 0
        n0 = c.long(lay["lc_ops"]) + c.long(lay["lc_orefused"])
        st, _ = rx(75, bytes([t, s, on]))
        for _ in range(60):
            c.periods(1)
            if st or c.long(lay["lc_ops"]) + c.long(lay["lc_orefused"]) > n0:
                break
        c.periods(2)
        return st

    def play_until(loops):
        """PLAY, run until track 1 has had `loops` x 16 tick calls, STOP -> the tick calls of track 1"""
        log.clear()
        c.panel.tap(key(K_PLAY))
        for _ in range(60):
            c.periods(1)
            if c.long(SEQ_PLAYING) == 1:
                break
        last = c.long(FRAMES)
        for _ in range(20000):
            if not c.period():
                break
            if not a.stock and c.long(FRAMES) - last > 6000:
                rx(44, bytes([0]))
                last = c.long(FRAMES)
            if sum(1 for e in log if not e[0] and e[1] == 0) >= 16 * loops:
                break
        c.panel.tap(key(K_STOP))
        c.periods(30)
        return [e for e in log if not e[0] and e[1] == 0]

    def made(calls):
        """{step: made a record in every call}, for the steps with a trig"""
        out: dict[int, bool] = {}
        for _src, _t, s, m in calls:
            if s in MUTE_STEPS:
                out[s] = out.get(s, True) and bool(m)
        return out

    for s in range(16):                                 # a clean track 1 (the chord check left step 5)
        if flags(0, s) & 1:
            if a.stock:
                c.call(TRIG_SET, tobj(0), s, 0)
            else:
                step_op(0, 0, 100, 10, 0, s)
    c.periods(4)
    for s, note in MUTE_STEPS.items():
        place(0, s, note)
    cps["mute_pre"] = pat_hash()
    if flags(0, 8) & 4:
        fails.append("step 9 has its mute bit before any mute")
    if not a.stock:
        for bad in (bytes([16, 8, 1]), bytes([0, 128, 1]), bytes([0, 8, 2]), bytes([0, 8])):
            st, _ = rx(75, bad)
            if st != 2:
                fails.append(f"STEP MUTE {bad.hex()}: status {st}, not 2")
        st = mute(0, 9, 1)
        if st != 2:
            fails.append(f"STEP MUTE of a step with no trig: status {st}, not 2")
        if pat_hash() != cps["mute_pre"]:
            fails.append("a refused STEP MUTE changed the pattern")
    played_before = made(play_until(2))
    rep["played_unmuted"] = played_before
    if played_before != {0: True, 4: True, 8: True, 12: True}:
        fails.append(f"before the mute the builders made {played_before} (control: every trig step plays)")
    mute(0, 8, 1)
    cps["mute_on"] = pat_hash()
    if not flags(0, 8) & 4 or flags(0, 4) & 4:
        fails.append(f"after the mute: step 9 flags {flags(0, 8):#x}, step 5 flags {flags(0, 4):#x}")
    if not a.stock:                                     # STEPS (46) gives the bit: flags u16 of entry 8, after the 8 byte header
        st, d = rx(46, bytes([0, 0]))
        fl8 = (d[8 + 8 * 6] << 8) | d[8 + 8 * 6 + 1]
        fl4 = (d[8 + 4 * 6] << 8) | d[8 + 4 * 6 + 1]
        if st != 0 or not fl8 & 4 or fl4 & 4 or fl8 != flags(0, 8):
            fails.append(f"STEPS flags of the muted step {fl8:#x} (bit 2 expected), of another {fl4:#x} (clear expected)")
    played_muted = made(play_until(2))
    rep["played_muted"] = played_muted
    if played_muted != {0: True, 4: True, 8: False, 12: True}:
        fails.append(f"with step 9 muted the builders made {played_muted} (step 9 should make no record, the others should)")
    mute(0, 8, 0)
    cps["mute_off"] = pat_hash()
    if cps["mute_off"] != cps["mute_pre"]:
        fails.append("unmuting did not give the pattern back byte for byte")
    played_after = made(play_until(2))
    if played_after != {0: True, 4: True, 8: True, 12: True}:
        fails.append(f"after the unmute the builders made {played_after}")
    print(f"  mute: played {played_before} -> muted {played_muted} -> unmuted {played_after}", flush=True)


TRACK_SPEED_SET, PAT_SPEED_SET = 0x4004FE7C, 0x4003A88A
GRIDS = ((0, 5), (1, 4), (2, 2), (3, 0))                # (jank's grid 1/4 1/8 1/16 1/32, the Digitone's speed index)
P_MODE_OFF, P_SPEED_OFF, T_SPEED_OFF = 0x1DD59, 0x1DD5A, 0x48F


def grid_part(c, a, rx, tobj, pat_hash, pat, fails, cps, rep, lay):
    """GRID SPEED (73): read and set in both speed modes against stock's own setters; the step rate measured at each division"""
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    from emu_live_ctl import TICK_SITE, FRAMES, SEQ_PLAYING, K_PLAY, K_STOP
    ticks = {"n": 0}

    def on_tick(uc_, address, size, user):
        sp = c.uc.reg_read(K.UC_M68K_REG_A7)
        if struct.unpack(">I", bytes(c.uc.mem_read(sp, 4)))[0] == 0:
            ticks["n"] += 1
    c.uc.hook_add(UC_HOOK_CODE, on_tick, begin=TICK_SITE, end=TICK_SITE)

    def wait_applied(n0):
        for _ in range(60):
            c.periods(1)
            if c.long(lay["lc_ops"]) + c.long(lay["lc_orefused"]) > n0:
                break
        c.periods(2)

    def setg(mode, g, idx):
        if a.stock:
            o = tobj(0)
            if mode:
                c.call(TRACK_SPEED_SET, o, idx)
            else:
                c.call(PAT_SPEED_SET, c.long(o + 64) + 44, idx)
            c.periods(4)
            return 0, b""
        n0 = c.long(lay["lc_ops"]) + c.long(lay["lc_orefused"])
        st, d = rx(73, bytes([0, g]))
        wait_applied(n0)
        return st, d

    def rate():
        """track 1's tick calls in 6000 frames of PLAY"""
        c.panel.tap(divmod(K_PLAY - 1, 8))
        for _ in range(60):
            c.periods(1)
            if c.long(SEQ_PLAYING) == 1:
                break
        t0, f0, last = ticks["n"], c.long(FRAMES), c.long(FRAMES)
        for _ in range(40000):
            if not c.period():
                break
            if not a.stock and c.long(FRAMES) - last > 6000:
                rx(44, bytes([0]))
                last = c.long(FRAMES)
            if c.long(FRAMES) - f0 >= 6000:
                break
        n = ticks["n"] - t0
        c.panel.tap(divmod(K_STOP - 1, 8))
        c.periods(30)
        return n

    rep["grid"] = {}
    for mode in (0, 1):
        c.poke(pat + P_MODE_OFF, bytes([mode]))
        c.poke(pat + P_SPEED_OFF, bytes([2]))
        for t in range(16):
            c.poke(pat + STRIDE * t + T_SPEED_OFF, bytes([2]))
        c.periods(4)
        if not a.stock:
            st, d = rx(73, bytes([0]))
            if st != 0 or d != bytes([0, 2, 2, mode]):
                fails.append(f"GRID SPEED read, mode {mode}, speed 1x: status {st}, {d.hex()}, expected {bytes([0, 2, 2, mode]).hex()}")
            for bad in (bytes([16]), bytes([0, 4]), bytes()):
                st, _ = rx(73, bad)
                if st != 2:
                    fails.append(f"GRID SPEED {bad.hex()}: status {st}, not 2")
        for g, idx in GRIDS:
            st, _ = setg(mode, g, idx)
            if st:
                fails.append(f"GRID SPEED set {g}: status {st}")
            own = c.read(pat + STRIDE * 0 + T_SPEED_OFF, 1)[0]
            other = c.read(pat + STRIDE * 1 + T_SPEED_OFF, 1)[0]
            pspeed = c.read(pat + P_SPEED_OFF, 1)[0]
            want = (idx, 2, 2) if mode else (2, 2, idx)  # track 1's byte, track 2's, the pattern's: only the mode's one moves
            if (own, other, pspeed) != want:
                fails.append(f"mode {mode} grid {g}: bytes (track 1, track 2, pattern) {(own, other, pspeed)}, expected {want}")
            cps[f"grid_m{mode}_g{g}"] = pat_hash()
            if not a.stock:
                st, d = rx(73, bytes([0]))
                if st != 0 or d != bytes([0, g, idx, mode]):
                    fails.append(f"GRID SPEED read after set {g}, mode {mode}: {d.hex()}")
            if mode == 0:
                rep["grid"][g] = rate()
    if not a.stock:                                     # a speed that is none of the four reads 255
        c.poke(pat + P_MODE_OFF, bytes([0]))
        c.poke(pat + P_SPEED_OFF, bytes([1]))
        st, d = rx(73, bytes([0]))
        if st != 0 or d[1] != 255:
            fails.append(f"GRID SPEED of 3/2x (index 1): {d.hex()}, grid 255 expected")
    r = rep["grid"]
    print(f"  grid: step rate in 6000 frames by division {r}", flush=True)
    if len(r) == 4 and not (r[3] > r[2] > r[1] > r[0] > 0 and abs(r[3] - 2 * r[2]) <= 2 and abs(r[2] - 2 * r[1]) <= 2
                            and abs(r[1] - 2 * r[0]) <= 2):
        fails.append(f"the step rate does not double per division: {r}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
    p.add_argument("--debug", action="store_true")
    a = p.parse_args()
    c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
    m, uc = c.machine, c.uc
    sent, syms = setup(c, a.stock)
    lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    fails: list[str] = []
    rep: dict = {"stock": a.stock, "fails": fails}
    cost = {"our": 0, "polls": 0}
    if not a.stock:
        from unicorn import UC_HOOK_CODE
        order = sorted(syms.items(), key=lambda x: x[1])
        for name in ("lc_edit_poll", "apply_op", "chord_op", "chord_get", "chord_put", "track_obj"):
            if name in syms:
                lo = syms[name]
                hi = next(v for k, v in order if v > lo)
                uc.hook_add(UC_HOOK_CODE, lambda *_: cost.__setitem__("our", cost["our"] + 1), begin=lo, end=hi - 1)
        uc.hook_add(UC_HOOK_CODE, lambda *_: cost.__setitem__("polls", cost["polls"] + 1),
                    begin=syms["lc_edit_poll"], end=syms["lc_edit_poll"])
    m.flush()

    def rx(cmd, args: bytes):
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, r)
        return out[3], out[4:]

    def tobj(t):
        app = c.call(APP)[0] & 0xFFFFFFFF
        return (c.call(TRK_BASE, app)[0] & 0xFFFFFFFF) + 112 + 132 * t

    def flags(t, s):
        return struct.unpack(">H", c.read(pat + STRIDE * t + 2 * s, 2))[0]

    def pat_hash():
        return hashlib.sha256(c.read(pat, P_END)).hexdigest()[:24]

    def chord(t=TRK, s=STEP):
        """the step's notes as the pool chains them: [(note, vel, len, +5)]"""
        out = []
        idx = struct.unpack(">h", c.read(pat + P_FIRST + 256 * t + 2 * s, 2))[0]
        while 0 <= idx < 8192 and len(out) < 12:
            e = c.read(pat + P_POOL + 6 * idx, 6)
            out.append((e[2], e[3], e[4], e[5]))
            idx = struct.unpack(">h", c.read(pat + P_NEXT + 2 * idx, 2))[0]
        return out

    def stock_chord(recs):
        """stock's whole-chord setter with these records (the control for ADD / REMOVE)"""
        c.poke(VEC + 16, b"".join(bytes(r) for r in recs))
        c.poke(VEC, struct.pack(">3I", VEC + 16, VEC + 16 + 4 * len(recs), VEC + 16 + 4 * len(recs)))
        o = tobj(TRK)
        c.call(CHORD_SET, c.long(o + 48), c.long(o + 60), STEP, VEC)
        c.periods(4)

    def step_op(op, note, vel=FREE, ln=FREE, t=TRK, s=STEP):
        n0 = c.long(lay["lc_ops"]) + c.long(lay["lc_orefused"])
        st, d = rx(48, bytes([t, s, op, note, vel, ln]))
        for _ in range(60):                             # the UI pass applies it between two ticks: wait for it to be counted
            c.periods(1)
            if st or c.long(lay["lc_ops"]) + c.long(lay["lc_orefused"]) > n0:
                break
        c.periods(2)
        if a.debug:
            print(f"    op {op} note {note}: status {st}, chord {chord(t, s)}, trig {flags(t, s) & 1}, ops {c.long(lay['lc_ops'])} refused {c.long(lay['lc_orefused'])}", flush=True)
        return st, d

    c.periods(8)
    pat = c.long(SEQ_PATTERN)
    for t in range(16):                                 # a clean pattern, as stage 2's check makes it
        for s in range(128):
            if flags(t, s) & 1:
                c.call(TRIG_SET, tobj(t), s, 0)
    c.poke(pat + P_LEN, struct.pack(">h", 16))
    for t in range(16):
        c.poke(pat + STRIDE * t + T_LEN, struct.pack(">h", 16))
    c.periods(4)
    rep["clean"] = pat_hash()
    cps: dict = {}

    def read_notes(name, t=TRK, s=STEP):
        """STEP NOTES (74) against the pool's own chain (the data stock keeps), vel / len -1 resolved to the track's"""
        st, d = rx(74, bytes([t, s]))
        tb = pat + STRIDE * t
        vd, ld = c.read(tb + 0x480, 1)[0], c.read(tb + 0x481, 1)[0]
        got = chord(t, s) if flags(t, s) & 1 else []
        want = bytes([t, s, len(got)]) + b"".join(bytes([n, v if v < 128 else vd, ln if ln < 128 else ld]) for n, v, ln, _ in got)
        if st != 0 or d != want:
            fails.append(f"{name}: STEP NOTES status {st}, {d.hex()}, expected {want.hex()}")

    def checkpoint(name, expect_chord, expect_trig=True):
        got = chord()
        if not a.stock:
            read_notes(name)
        cps[name] = pat_hash()
        if [g[0] for g in got] != [e[0] for e in expect_chord]:
            fails.append(f"{name}: chord {[g[0] for g in got]}, expected {[e[0] for e in expect_chord]}")
        if bool(flags(TRK, STEP) & 1) != expect_trig:
            fails.append(f"{name}: trig {flags(TRK, STEP) & 1}, expected {int(expect_trig)}")

    N = lambda n: (n, FREE, FREE, 0)                    # noqa: E731  an added note's record
    first = (60, 100, 10, 0)
    if a.stock:
        c.call(TRIG_SET, tobj(TRK), STEP, 1)
        e0 = struct.unpack(">h", c.read(pat + P_FIRST + 256 * TRK + 2 * STEP, 2))[0]
        c.poke(pat + P_POOL + 6 * e0 + 2, bytes(first[:3]))
        c.periods(4)
        checkpoint("one", [first])
        stock_chord([first, N(64), N(67)])
        checkpoint("three", [first, N(64), N(67)])
        stock_chord([first, N(67)])
        checkpoint("minus64", [first, N(67)])
        stock_chord([N(67)])
        checkpoint("minus60", [N(67)])
        c.call(TRIG_SET, tobj(TRK), STEP, 0)
        c.periods(4)
        checkpoint("empty", [], False)
        c.call(TRIG_SET, tobj(TRK), STEP, 1)            # ADD on a step with no trig: stock's trig with the entry's note
        e0 = struct.unpack(">h", c.read(pat + P_FIRST + 256 * TRK + 2 * STEP, 2))[0]
        c.poke(pat + P_POOL + 6 * e0 + 2, bytes([72, FREE, FREE]))
        c.periods(4)
        checkpoint("placed", [N(72)])
        stock_chord([N(72)] + [N(n) for n in (60, 61, 62, 63, 64, 65, 66)])
        cps["full"] = pat_hash()
    else:
        st, _ = rx(48, bytes([TRK, STEP, 3, 64, FREE, FREE]))
        if st != 4:
            fails.append(f"ADD before LIVE ON: status {st}, not 4")
        st, d = rx(44, bytes([1, 1]))
        if st != 0:
            fails.append(f"LIVE ON: status {st}")
        for bad in (bytes([TRK, STEP, 5, 60, 1, 1]), bytes([TRK, STEP, 3, 128, 1, 1]), bytes([TRK, STEP, 3, 60, 0, 1]),
                    bytes([TRK, STEP, 4, 128, 1, 1])):
            st, _ = rx(48, bad)
            if st != 2:
                fails.append(f"STEP {bad.hex()}: status {st}, not 2")
        step_op(2, 60, 100, 10)
        checkpoint("one", [first])
        before = pat_hash()
        for op, note, what in ((3, 60, "ADD of a note already in the chord"), (4, 99, "REMOVE of a note not in it")):
            st, _ = step_op(op, note)
            if st != 0 or pat_hash() != before:
                fails.append(f"{what}: status {st}, pattern changed: {pat_hash() != before}")
        step_op(3, 64)
        step_op(3, 67)
        checkpoint("three", [first, N(64), N(67)])
        step_op(4, 64)
        checkpoint("minus64", [first, N(67)])
        step_op(4, 60)                                  # the first note: the next one becomes the step's main note
        checkpoint("minus60", [N(67)])
        step_op(4, 67)                                  # the last note: the trig goes (stock's trig removal)
        checkpoint("empty", [], False)
        # (the pattern is not byte-identical to the clean one: stock's trig removal leaves the flags 0x0380; the gate compares it
        # with stock's own removal, the same hash)
        before = pat_hash()
        step_op(4, 67)                                  # control: REMOVE on a step with no trig changes nothing
        if pat_hash() != before:
            fails.append("REMOVE on a step with no trig changed the pattern")
        step_op(3, 72)                                  # ADD on a step with no trig: the trig is placed
        checkpoint("placed", [N(72)])
        for n in (60, 61, 62, 63, 64, 65, 66):          # up to the chord's 8
            st, _ = step_op(3, n)
            if st != 0:
                fails.append(f"ADD {n}: status {st}")
        if len(chord()) != 8:
            fails.append(f"chord of {len(chord())} notes, 8 expected")
        full = cps["full"] = pat_hash()
        st, _ = step_op(3, 90)
        if st != 2 or pat_hash() != full:
            fails.append(f"ADD to a full chord: status {st} (2 expected), pattern changed: {pat_hash() != full}")
        st, _ = step_op(3, 60)                          # a full chord still takes the note it has (nothing to do)
        if st != 0:
            fails.append(f"ADD of a note in a full chord: status {st}")
        read_notes("full chord")                        # eight notes
        if len(chord()) == 8 and rx(74, bytes([TRK, STEP]))[1][2] != 8:
            fails.append("STEP NOTES of a full chord does not give 8")
        read_notes("step with no trig (control)", TRK, STEP + 4)
        for bad in (bytes([16, 0]), bytes([0, 128]), bytes([0])):
            st, _ = rx(74, bad)
            if st != 2:
                fails.append(f"STEP NOTES {bad.hex()}: status {st}, not 2")
        rep["cost"] = {"our_instructions": cost["our"], "polls": cost["polls"]}
        print(f"  our instructions in the UI pass: {cost}", flush=True)
    mute_part(c, a, rx, tobj, flags, pat_hash, step_op, chord, pat, fails, cps, rep, lay)
    grid_part(c, a, rx, tobj, pat_hash, pat, fails, cps, rep, lay)
    rep["cps"] = cps
    print(f"  checkpoints {cps}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl15 {'stock' if a.stock else 'build'}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
