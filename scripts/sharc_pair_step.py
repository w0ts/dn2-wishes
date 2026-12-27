# SPDX-License-Identifier: AGPL-3.0-or-later
"""The stereo sample reader (dnfw.sampler.pair) as the DSP runs it: its assembled code in the SHARC runner against its model.

One voice of the reader is assembled alone, placed in memory stock's 1.12 leaves free and entered from stock's per-block driver where
the voice chain starts (so with the driver's own registers). Before each block the runner gets what the model's memory
got from outside (the frame, the trigger); after it every word the model wrote (the buffer, the right side, the voice, both
decimators, the scratch) must be the runner's. CHANGES: the same for every machine that plays a stereo sample, for a pool entry
that changes its format under a sounding or a fading note, and for a voice whose right side has no path (it plays the mono mix; the
words themselves: test_sampler_stereo). "control": one coefficient's bit flipped in the runner: it must be seen.

    DNFW_SELAS=selas python scripts/sharc_pair_step.py --image STOCK.syx --digikit DIR [--case NAME ...] [--jobs N]
"""

from __future__ import annotations

import argparse
import math
import pathlib
import random
import sys
import tempfile
from typing import NamedTuple
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

SPAN_AT = 0x200C0000                            # (smp.asm's second span: dnfw.sampler.stereo)
CODE_AT, MASK, BLOCKS, DEC = 0x200B0000, 0x2DE000, 0x2DE100, 0x2DE900     # the prototype's own places, no build's
# name -> (stereo, frames a sample, note, controls by name, the blocks with a note, blocks)
CASES = {
    "held": (True, 1.0, 67.0, {}, (1,), 6),
    "own pitch": (True, 1.0, 60.0, {}, (1,), 5),
    "loop": (True, 1.0, 72.0, {"LEN": 2, "LOOP": 0, "PLAY": 80}, (1,), 7),                 # 100 frames, two blocks a round
    "one-frame loop": (True, 1.0, 72.0, {"LEN": 5, "LOOP": 60, "PLAY": 80}, (1,), 5),      # (its start past its end: hi - 1)
    "backward loop": (True, 1.0, 72.0, {"LEN": 5, "LOOP": 0, "PLAY": 40}, (1,), 7),
    "backward": (True, 0.5, 65.0, {"PLAY": 0}, (1,), 5),
    "retrigger": (True, 1.0, 64.0, {}, (1, 3), 5),
    "end": (True, 1.0, 72.0, {"LEN": 5, "PLAY": 127}, (1,), 9),
    "mono": (False, 1.0, 67.0, {}, (1,), 6),
    "mono own pitch": (False, 1.0, 60.0, {}, (1,), 5),
    "mono retrigger": (False, 1.0, 67.0, {}, (1, 3), 5),
    "mono loop": (False, 1.0, 72.0, {"LEN": 2, "LOOP": 0, "PLAY": 80}, (1,), 7),
    "mono before its loop": (False, 1.0, 67.0, {"LEN": 100, "LOOP": 60, "PLAY": 80}, (1,), 5),
    "control": (True, 1.0, 67.0, {}, (1,), 4),
}


class Change(NamedTuple):
    """a voice through BLOCKS blocks. FMTS: the pool's samples' formats (0 float32, 1 int16, 2 stereo), sample 1 playing; EVENTS:
    block -> what happens before it: "note" (a trigger), "entry" (sample 1's directory entry becomes sample N's, as the link
    rewrites it), "machine", "insert" / "filter" (the words the mono list reads)"""
    machine: str
    fmts: tuple
    events: dict
    blocks: int = 7
    controls: dict = {}


ON = {1: {"note": 1}}
CHANGES = {
    "SLICE": Change("SLICE", (2,), ON),
    "GRID": Change("GRID", (2,), ON),
    "WERP": Change("WERP", (2,), ON, 12),
    "REPITCH": Change("REPITCH", (2,), ON),
    "STRETCH": Change("STRETCH", (2,), {1: {"note": 1}, 4: {"note": 1}}),
    "STRETCH mono": Change("STRETCH", (1,), ON),
    "float": Change("ONESHOT", (0,), ON),
    "entry to mono at a note": Change("ONESHOT", (2, 1), {1: {"note": 1}, 4: {"entry": 2, "note": 1}}),
    "entry to stereo at a note": Change("ONESHOT", (1, 2), {1: {"note": 1}, 4: {"entry": 2, "note": 1}}),
    "entry to other stereo at a note": Change("ONESHOT", (2, 2), {1: {"note": 1}, 4: {"entry": 2, "note": 1}}),
    "entry to float at a note": Change("ONESHOT", (2, 0), {1: {"note": 1}, 4: {"entry": 2, "note": 1}}),
    "entry under a held note": Change("ONESHOT", (2, 1), {1: {"note": 1}, 3: {"entry": 2}, 5: {"note": 1}}, 8),
    "STRETCH over stereo": Change("ONESHOT", (2, 2), {1: {"note": 1}, 4: {"machine": "STRETCH", "entry": 2, "note": 1}}),
    "stereo over STRETCH": Change("STRETCH", (2, 2), {1: {"note": 1}, 4: {"machine": "ONESHOT", "entry": 2, "note": 1}}),
    "insert": Change("ONESHOT", (2, 1), {0: {"insert": 1}, 1: {"note": 1}, 4: {"entry": 2, "note": 1}}),
    "insert put on": Change("ONESHOT", (2,), {1: {"note": 1}, 3: {"insert": 1}, 5: {"insert": 0}}),
    "A2 filter": Change("ONESHOT", (2, 2), {0: {"filter": 8}, 1: {"note": 1}, 4: {"entry": 2, "note": 1}, 5: {"filter": 1}}),
}


def code_texts(L) -> dict[str, str]:
    """the reader's one voice as a program of its own, ending on wr_pair_end; and its second span"""
    from dnfw.perc.dsl import Prog
    from dnfw.sampler import program as P
    from dnfw.sampler import stretch
    p = Prog("emit", prefix="pr", fast=True)
    for line in (".SECTION/PM seg_pmco;", "", ".GLOBAL wr_pair.;", "wr_pair.:"):
        p.raw(line)
    P.voice(p, L)
    p.place("wr_pair_end")
    p.raw("      NOP;")
    p.raw("      NOP;")
    p.emit_subs(stretch.homes(p))
    return {"pair": p.text(), **{n: ".SECTION/PM seg_pmco;\n\n" + t for n, t in p.span_texts().items()}}


def two_sides(seed: int):
    g = random.Random(seed)
    return ([0.6 * math.sin(w * k) + 0.1 * g.uniform(-1, 1) for k in range(6000)] for w in (0.02 * seed / 4, 0.05 * seed / 4))


def as_change(case: str) -> tuple[Change, list[float]]:
    """(the case, its samples' frames a sample)"""
    if case in CHANGES:
        return CHANGES[case], [1.0] * len(CHANGES[case].fmts)
    stereo, rate, _note, controls, notes, blocks = CASES[case]
    return Change("ONESHOT", (2 if stereo else 1,), {b: {"note": 1} for b in notes}, blocks, controls), [rate]


def happen(h, what: dict) -> None:
    """EVENTS' words into the model's memory (all but "note" and "machine")"""
    from dnfw.engines.analog2.filters import program as A2F
    from dnfw.inserts import program as INS
    if "entry" in what:
        for k in range(4):
            h.mem.put(h.L.pool + 8 + 4 * k, h.mem.get(h.L.pool + 8 + 16 * (what["entry"] - 1) + 4 * k))
    if "insert" in what:
        h.mem.put(INS.PRE_TAB, what["insert"])
    if "filter" in what:
        h.mem.put(A2F.FTYPE, what["filter"])
    if "route" in what:
        h.mem.put(A2F.ROUTE, what["route"])


def model_blocks(case: str):
    """(layout, all of the model's memory, [(the words set before the block, the words after it, its instructions)])"""
    from dnfw.sampler import live as SL
    from dnfw.sampler import machines as SM
    from dnfw.sampler import pair
    from dnfw.sampler import program as P
    change, rates = as_change(case)
    samples = []
    for k, f in enumerate(change.fmts):
        left, right = two_sides(4 + k)
        samples.append(list(zip(left, right, strict=True)) if f == SM.FMT_I16S else left)
    h = SL.Harness(0, samples=samples, rates=rates, fmts=list(change.fmts),
                   slices=[[(750 * k, 750 * (k + 1), 750 * k) for k in range(8)]] * len(samples))
    h.L.right = pair.Sides(MASK, BLOCKS, DEC)
    h.defaults()
    for name, value in change.controls.items():
        h.set(getattr(SM, name + "_REC"), value)
    at = SL.PM.FRAME + P.TEMPO_OFFSET
    h.mem.put(at, h.mem.get(at) & 0xFFFF0000 | 130 * 120)                # (its other half is a control: TUNE)
    happen(h, {"insert": 0, "filter": 0, "route": 0})
    rows: list[tuple[dict, dict, int]] = []
    last: dict[int, int] = {}
    real = P.run_voice

    def spy(L, read, t, mtype, mem=None):
        mem.put(L.C["type"], mtype)
        mem.put(L.C["t"], t)
        before = {a: w for a, w in mem.w.items() if last.get(a) != w}
        p, mem = real(L, read, t, mtype, mem)
        last.clear()
        last.update(mem.w)
        rows.append((before, dict(mem.w), p.steps))
        return p, mem
    P.run_voice = spy
    P_guard, P.out_guard = P.out_guard, lambda p, L: None
    machine, note = change.machine, CASES[case][2] if case in CASES else 67.0
    try:
        for b in range(change.blocks):
            what = change.events.get(b, {})
            machine = what.get("machine", machine)
            happen(h, what)
            pair.new_block(P.Prog("run", mem=h.mem, fast=True), h.L)
            h.block(SM.TYPE_OF[machine], note, "note" in what)
    finally:
        P.run_voice, P.out_guard = real, P_guard
    return h.L, h.words, rows


def run_case(job: tuple) -> dict:
    case, image, digikit = job
    return run_rows(case, image, digikit, *model_blocks(case))


def run_rows(case: str, image, digikit, L, words: dict, rows: list) -> dict:
    """the assembled code on every row of the model's: a voice's block, from the words before it to the words after it"""
    import prof_stock_hotspots as H
    import sharc_resolve_jumps as R

    from dnfw.sampler import live as SL, machines as SM, stereo, stretch
    from dnfw.voicechain import design as D
    sw = 0xB80000 + (CODE_AT - 0x20000000) // 2
    with tempfile.TemporaryDirectory() as tmp:
        sws = {"pair": sw, stereo.SPAN: 0xB80000 + (SPAN_AT - 0x20000000) // 2, stretch.SPAN: stretch.code_sw()}
        done = R.resolve_many({n: (t, sws[n]) for n, t in code_texts(L).items()}, pathlib.Path(tmp))
    text, code, offs = done["pair"]
    others = {at: done[n][1] for n, at in ((stereo.SPAN, SPAN_AT), (stretch.SPAN, stretch.AT)) if n in done}
    end = sw + offs[R.labels(text)["wr_pair_end"]] // 2
    from dnfw.image import bootstream
    from dnfw.image.sharc_object import load_bytes
    bench = H.Bench(image, digikit)
    m2, prof = H.M5.m2, bench.prof
    stream = bootstream.insert_before_final(bench.stock.stream, b"".join(bootstream.block(at, load_bytes(c)) for at, c in {CODE_AT: code, **others}.items()))
    state = H.M5.init_on(bench.snap, bench.m2mach, H.M5.Image(bench.dk, stream))
    for a, w in {**dict.fromkeys(range(stretch.TEMPLATE, stretch.AT + stretch.ROOM, 4), 0), **words}.items():
        m2.poke(state.state, a, w)
    if case == "control":
        for k in range(0, 24 * 256, 24):
            a = L.T["poly"] + k + 8
            m2.poke(state.state, a, words[a] ^ 0x00400000)
    from dnfw.waverider import frame as FR
    fix = H.M5.fixups({})
    r = H.m4.unpack_call(state, FR.Frame().to_bytes())
    got = H.fx.run(r, 40_000_000, fix, stop_at=(D.TAKE_SW,))
    if got[0] != "stop":
        return {"case": case, "halt": f"stock never reached the voice chain: {got[0]} {got[1]}"}
    notes, costs, diff, seen = {}, [], [], 0
    for b, (before, after, steps) in enumerate(rows):
        for a, w in before.items():
            m2.poke(r.state, a, w)
        r.state.pc_sw = sw
        prof.mem.clear()
        prof.on = True
        got = H.fx.run(r, 400_000, fix, stop_at=(end,))
        prof.on = False
        if got[0] != "stop":
            return {"case": case, "halt": f"block {b}: {got[0]} {getattr(got[1], 'reason', got[1])} at {r.state.pc_sw:#x}"}
        l2, ddr = (sum(v[k] for v in prof.mem.values()) for k in (1, 2))
        shared = fix.counts["broadcast load (G19)"] - seen         # a broadcast load is one read on the DSP: the runner's two
        seen += shared                                             # passes counted it twice (the frames' in DDR; the coefficients'
        if shared and after[L.C["type"]] != SM.TYPE_OF["STRETCH"]:  # are in L1, not counted here; STRETCH reads frames one by one)
            ddr //= 2
        costs.append((got[2], steps, l2, ddr, round(got[2] + 0.9 * (4 * l2 + 10 * ddr))))
        bad = [(a, w, m2.word(r.state, a)) for a, w in after.items() if (m2.word(r.state, a) or 0) & 0xFFFFFFFF != w]
        if bad:
            diff.append((b, len(bad), [f"{a:#x}: {x:#x} / {y if y is None else hex(y & 0xFFFFFFFF)}" for a, x, y in sorted(bad)[:4]]))
    for k, n in fix.counts.items():
        if "G19" in k or "G1)" in k:
            notes[k] = n
    sounding = sum(1 for _b, after, _s in rows if any(after.get(SL.BUF + 4 * k, 0) & 0x7FFFFFFF for k in range(32)))
    return {"case": case, "diff": diff, "costs": costs, "bytes": len(code) + sum(map(len, others.values())), "notes": notes, "sounding": sounding, "blocks": len(rows)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", choices=sorted([*CASES, *CHANGES]), action="append")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    failed = False
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(run_case, [(c, a.image, a.digikit) for c in a.case or [*CASES, *CHANGES]]):
            if "halt" in r:
                print(f"FAIL {r['case']}: {r['halt']}")
                failed = True
                continue
            ok = r["sounding"] >= 3 and bool(r["diff"]) == (r["case"] == "control")
            failed |= not ok
            print(f"{'PASS' if ok else 'FAIL'} {r['case']}: {'differs' if r['diff'] else 'every word the model wrote'}, "
                  f"{r['sounding']}/{r['blocks']} blocks sound, {r['bytes']} B, {r['notes']}")
            print("     a block (runner instructions, model's, L2, DDR, cost): " + " ".join(map(str, r["costs"])))
            for row in r["diff"][:2]:
                print(f"     block {row[0]}: {row[1]} words {row[2]}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
