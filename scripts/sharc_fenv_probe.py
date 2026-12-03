"""Where stock 1.12 keeps a voice's FILTER envelope level on the DSP (FILTER 2 stage 3, 2026-11-22): the shared
envelope filter 2 reads (docs/design/effects/filter2.md). The SHARC runner, stock section 7, track 0 on WaveTone, one note.

    python scripts/sharc_fenv_probe.py --image STOCK.syx [--json OUT]

Two runs that differ only in the filter envelope's ATK (knob 0 against 60) and, for each, the filter types Multimode
(ColdFire 0) and "no filter" (6: the DSP's 0, the A2 types' path too). After every block (at the amp stage's return)
every word (SHARC word addresses) of the stage states and the track records (0x24f000..0x25a000) is read as a float. A candidate is a word
that, on Multimode, stays put before the note, then in the slow-ATK run rises over several blocks while in the fast
run it reaches its top within two blocks; printed with its series in both runs and both filter types.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

LO, HI = 0x24F000, 0x25A000                 # word addresses: the per-track stage states (0x24f320..0x2547a0) and the records
BLOCKS, NOTE_AT = 40, 4
ENV_SLOTS = {70: 0, 72: 127, 73: 127, 74: 127, 69: 0x7F, 67: 32}   # DEL 0, DEC/SUS/REL 127, ENV depth top, FREQ 32 (room to open)
ATK = 71


WIDE = (0x240000, 0x2C0000)                        # --wide: all of L1, read only at the blocks in WIDE_AT
WIDE_AT = (NOTE_AT - 1, NOTE_AT + 1, NOTE_AT + 2, NOTE_AT + 4, NOTE_AT + 8, NOTE_AT + 16, NOTE_AT + 30)
AUDIO: dict = {}
LEVELS_ONLY = [False]


def run(digikit, image, atk: int, ftype: int, wide: bool = False, depth: int = 0x7F, masks=(34, 38)) -> list[list[float]]:
    import sharc_waverider_m5 as m5
    import stock_units_measure as SU
    from dnfw.waverider import frame as FR
    from dnfw.waverider import voice as V

    class A:
        pass
    A.digikit, A.image = digikit, image
    dk, stock, sound, machines, img = SU._setup(A)
    rows, cur = [], [0]
    a_levels_only = LEVELS_ONLY[0]

    def after_amp(r):
        if len(rows) == cur[0]:
            buf = m5.m2.word(r.state, V.TRACK_BUFFERS)              # track 0's block after the amp (byte addresses)
            audio = [V.bits_f32(m5.m2.word(r.state, buf + 4 * k) or 0) for k in range(32)]
            AUDIO.setdefault((atk, ftype), []).append(audio)
            if not wide and a_levels_only:
                rows.append(None)
                return
            if wide:
                rows.append([m5.m2.word(r.state, a) or 0 for a in range(WIDE[0], WIDE[1], 4)] if cur[0] in WIDE_AT
                            else None)
            else:
                rows.append([V.bits_f32(m5.m2.word(r.state, a) or 0) for a in range(LO, HI)])
    with tempfile.TemporaryDirectory() as tmp:
        snap, m2mach = m5.snapshot_path(dk, stock, pathlib.Path(tmp))
        init = m5.init_on(snap, m2mach, img)

        def frames_of(b):
            cur[0] = b
            while len(rows) < b:
                rows.append(None)
            f = m5.base_frame(sound, machines, t0=SU.WAVETONE, note=60 << 8, trigger=False, overrides=SU.STEADY)
            if b == NOTE_AT:                                 # note on (+34) and the filter envelope's on (+38) only: init_frame's
                f.trigger(0, masks=masks)                 # trigger sets all four, +36 / +40 (the offs) in the same block
            f.header(FR.FILTER, 0, ftype)
            for slot, k in ENV_SLOTS.items():
                f.param(0, slot, k << 8)
            f.param(0, ATK, atk << 8)
            f.param(0, 69, depth << 8)
            return f.to_bytes()
        r = m5.run_blocks(init, frames_of, BLOCKS + 1, extra_hooks={m5.AMP_RETURN: after_amp})
    if not r["ok"]:
        raise SystemExit(f"the runner halted: {r.get('halt')}")
    return rows[:BLOCKS]


def run_env(digikit, image, track: int, knobs: dict, sched: dict, addrs, ftype: int = 0) -> list[list[int]]:
    """track TRACK on WaveTone (every other track MIDI), the filter knobs KNOBS (frame index -> knob), SCHED: block ->
    masks raised for TRACK; every block the words at ADDRS (byte addresses) as raw bits"""
    import sharc_waverider_m5 as m5
    import stock_units_measure as SU
    from dnfw.waverider import frame as FR

    class A:
        pass
    A.digikit, A.image = digikit, image
    dk, stock, sound, machines, img = SU._setup(A)
    rows, cur = [], [0]

    def hook(r):
        if len(rows) == cur[0]:
            rows.append([m5.m2.word(r.state, a) or 0 for a in addrs])
    with tempfile.TemporaryDirectory() as tmp:
        snap, m2mach = m5.snapshot_path(dk, stock, pathlib.Path(tmp))
        init = m5.init_on(snap, m2mach, img)

        def frames_of(b):
            cur[0] = b
            while len(rows) < b:
                rows.append(None)
            f = m5.base_frame(sound, machines, t0=SU.WAVETONE, note=60 << 8, trigger=False, overrides=SU.STEADY)
            if track:
                f.header(FR.MACHINE, track, SU.WAVETONE)
            f.header(FR.FILTER, track, ftype)
            for slot, k in knobs.items():
                f.param(track, slot, k << 8)
            if b in sched:
                f.trigger(track, masks=sched[b])
            return f.to_bytes()
        r = m5.run_blocks(init, frames_of, BLOCKS + 1, extra_hooks={m5.AMP_RETURN: hook})
    if not r["ok"]:
        raise SystemExit(f"the runner halted: {r.get('halt')}")
    return rows[:BLOCKS]


def series(rows, i):
    return [None if r is None else r[i] for r in rows]


def candidates(slow, fast) -> list[int]:
    out = []
    n = len(slow[NOTE_AT + 1])
    for i in range(n):
        s, f = series(slow, i), series(fast, i)
        if any(x is None for x in s[NOTE_AT - 2:] + f[NOTE_AT - 2:]):
            continue
        pre = s[NOTE_AT - 2:NOTE_AT]
        if not all(abs(x) < 1e30 for x in s[NOTE_AT - 2:] + f[NOTE_AT - 2:]) or pre[0] != pre[1]:
            continue
        top_f = f[NOTE_AT + 3]
        if abs(top_f - pre[0]) < 1e-3:                       # the fast run moved within 3 blocks
            continue
        mid = s[NOTE_AT + 3]
        if not (abs(mid - pre[0]) < 0.8 * abs(top_f - pre[0]) and abs(mid - pre[0]) > 1e-6):
            continue                                         # the slow run part of the way there
        out.append(i)
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--json", default="out/fenv_probe.json")
    p.add_argument("--env", action="store_true", help="slot 0 and 1: the envelope block's words, decay and release")
    p.add_argument("--trig", action="store_true", help="all of L1: the filter envelope not started against started")
    p.add_argument("--levels", action="store_true", help="track 0's output level a block: depth and ATK cases")
    p.add_argument("--wide", action="store_true", help="all of L1 at a few blocks: words that differ slow vs fast")
    a = p.parse_args()
    LEVELS_ONLY[0] = a.levels
    if a.levels:
        for name, kw in (("depth 64 (none), ATK 0", dict(atk=0, depth=64)), ("depth 127, ATK 0", dict(atk=0)),
                         ("depth 127, ATK 60", dict(atk=60)), ("depth 127, ATK 60, +34 only", dict(atk=60, masks=(34,))),
                         ("depth 127, ATK 60, +34 +40", dict(atk=60, masks=(34, 40)))):
            AUDIO.clear()
            run(a.digikit, a.image, ftype=0, **kw)
            au = AUDIO[(kw["atk"], 0)]
            rms = [round((sum(x * x for x in blk) / 32) ** 0.5, 6) for blk in au]
            print(f"{name}: track 0 rms a block {rms[NOTE_AT - 1:NOTE_AT + 20]}", flush=True)
        return 0
    if a.env:
        from dnfw.waverider import voice as V
        addrs = list(range(0x250000, 0x251000, 4))
        knobs = {70: 0, 71: 0, 72: 40, 73: 64, 74: 30, 69: 0x7F, 67: 32}
        sched = {NOTE_AT: (34, 38), NOTE_AT + 20: (36, 40)}
        for tr, ft in ((0, 6), (0, 7), (0, 1)):
            rows = run_env(a.digikit, a.image, tr, knobs, sched, addrs, ft)
            moved = [i for i in range(len(addrs)) if rows[NOTE_AT - 1] is not None and any(
                rows[b] is not None and rows[b][i] != rows[NOTE_AT - 1][i] for b in range(NOTE_AT, BLOCKS))]
            print(f"track {tr} filter type {ft}: {len(moved)} words of 0x250000..0x251000 move after the note", flush=True)
            for i in moved[:40]:
                print(f"  {addrs[i]:#x}: {[None if r is None else round(V.bits_f32(r[i]), 5) for r in rows[NOTE_AT - 1:BLOCKS]]}",
                      flush=True)
        return 0
    if a.trig:
        from dnfw.waverider import voice as V
        off = run(a.digikit, a.image, 0, 0, True, masks=(34,))
        on = run(a.digikit, a.image, 0, 0, True, masks=(34, 38))
        slow = run(a.digikit, a.image, 127, 0, True, masks=(34, 38))
        n = (WIDE[1] - WIDE[0]) // 4
        diff = [i for i in range(n) if any(off[b] is not None and on[b] is not None and off[b][i] != on[b][i]
                                           for b in WIDE_AT)]
        print(f"{len(diff)} words of L1 differ: the filter envelope not started (+34) against started (+34 +38)", flush=True)
        for i in diff[:150]:
            print(f"  {WIDE[0] + 4 * i:#x}: +34 {[round(V.bits_f32(off[b][i]), 6) for b in WIDE_AT]}  +38 "
                  f"{[round(V.bits_f32(on[b][i]), 6) for b in WIDE_AT]}  +38 ATK127 "
                  f"{[round(V.bits_f32(slow[b][i]), 6) for b in WIDE_AT]}", flush=True)
        return 0
    if a.wide:
        from dnfw.waverider import voice as V
        for ft in (0, 6):
            s_, f_ = run(a.digikit, a.image, 60, ft, True), run(a.digikit, a.image, 0, ft, True)
            n = (WIDE[1] - WIDE[0]) // 4
            a_s, a_f = AUDIO[(60, ft)], AUDIO[(0, ft)]
            rms = [round(sum((x - y) ** 2 for x, y in zip(a_s[b], a_f[b])) ** 0.5, 6) for b in range(len(a_s))]
            print(f"type {ft}: track 0's output, slow vs fast ATK, difference a block: {rms[NOTE_AT - 1:NOTE_AT + 16]}",
                  flush=True)
            diff = [i for i in range(n) if any(s_[b] is not None and f_[b] is not None and s_[b][i] != f_[b][i]
                                               for b in WIDE_AT)]
            print(f"type {ft}: {len(diff)} words of L1 differ slow vs fast (raw bits)", flush=True)
            for i in diff[:120]:
                print(f"  {WIDE[0] + 4 * i:#x}: slow {[round(V.bits_f32(s_[b][i]), 6) for b in WIDE_AT]}  "
                      f"fast {[round(V.bits_f32(f_[b][i]), 6) for b in WIDE_AT]}", flush=True)
        return 0
    runs = {(atk, ft): run(a.digikit, a.image, atk, ft) for atk in (60, 0) for ft in (0, 6)}
    # diagnostics: the amp's level (ENV1's word 0x2547c8, docs/design/modulation/matrix.md) proves the note sounded; then how many words
    # moved around the note in each run, and the first few that differ between the slow and the fast run
    amp = 0x2547C8 - LO
    for key, rows in runs.items():
        lv = [None if r is None else round(r[amp], 5) for r in rows]
        moved = [i for i in range(HI - LO) if rows[NOTE_AT - 1] is not None and rows[NOTE_AT + 6] is not None
                 and rows[NOTE_AT - 1][i] != rows[NOTE_AT + 6][i]]
        print(f"atk {key[0]} type {key[1]}: amp level {lv[NOTE_AT - 2:NOTE_AT + 10]}; {len(moved)} words moved", flush=True)
    s, f = runs[(60, 0)], runs[(0, 0)]
    import math
    def same(x, y):
        return x == y or (math.isnan(x) and math.isnan(y))
    diff = [i for i in range(HI - LO) if any(s[b] is not None and f[b] is not None and not same(s[b][i], f[b][i])
                                              for b in range(NOTE_AT, NOTE_AT + 12))]
    print(f"{len(diff)} words differ (bit for bit, NaN = NaN) slow vs fast in the 12 blocks from the note", flush=True)
    for i in diff[:200]:
        print(f"  {LO + i:#x}: slow {[round(x[i], 5) for x in s[NOTE_AT - 1:NOTE_AT + 10]]}", flush=True)
        print(f"            fast {[round(x[i], 5) for x in f[NOTE_AT - 1:NOTE_AT + 10]]}", flush=True)
    cand = candidates(runs[(60, 0)], runs[(0, 0)])
    rep = {}
    for i in cand[:40]:
        addr = LO + i
        rep[f"{addr:#x}"] = {f"atk{atk}_type{ft}": [None if x is None else round(x, 6) for x in series(rows, i)]
                             for (atk, ft), rows in runs.items()}
        print(f"{addr:#x}: slow {rep[f'{addr:#x}']['atk60_type0'][NOTE_AT - 1:NOTE_AT + 12]}", flush=True)
        print(f"          no-filter slow {rep[f'{addr:#x}']['atk60_type6'][NOTE_AT - 1:NOTE_AT + 12]}", flush=True)
    pathlib.Path(a.json).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.json).write_text(json.dumps({"candidates": rep, "count": len(cand)}, indent=1))
    print(f"{len(cand)} candidate word(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
