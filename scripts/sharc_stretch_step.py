# SPDX-License-Identifier: AGPL-3.0-or-later
"""STRETCH's search and reader (dnfw.sampler.stretch) as the DSP runs them: the assembled code in the SHARC runner against its model,
every word the model writes, tolerance 0 (scripts/sharc_pair_step.py's way), and what a block costs.

A case is VOICES voices of one sample through BLOCKS blocks, all of them started together (so that they all splice in the same blocks) or
SPREAD blocks apart. The "bars" cases are a whole loop at 120 BPM with BARS' own word (16 and 32: dnfw.sampler.machines.BARS_WORDS), whose
speed is measured on the place the voice has come to. A block's cost is the sum over its voices: instructions + 0.9 (4 L2 reads + 10 DDR reads), the rule of
docs/design/dsp-load/voice-chain.md.

    DNFW_SELAS=selas python scripts/sharc_stretch_step.py --image STOCK.syx --digikit DIR [--case NAME ...] [--jobs N]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import resource
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import sharc_pair_step as PS

ROOT = pathlib.Path(__file__).resolve().parent.parent
FRAME = 666_667                                  # a block's cycles
# 2.1.1: HITS' areas (dnfw.sampler.hitsrun) where the runner has room, as the loader would place them: L2 at the lamps' pool's
# start (dnfw.waverider.lou.POOL_A), the store at the lamps' DDR pool's (lou.DDR_POOL); stock writes neither
HITS_L2, HITS_STORE = 0x20098300, 0x81600000
# 2026-12-27 (2.1.1, HITS and ONSET): what SMOOTH, BEATS and PADS played on main before the two new ALGOs came in, a sha256 of each case's
# output words (digest()); the model must still play exactly that, whatever else STRETCH's code holds now
GOLDEN = ROOT / "scripts" / "stretch_golden.json"


class Case(NamedTuple):
    fmt: int                                     # 0 float32, 1 int16, 2 stereo
    speed: float                                 # frames a sample the tempo asks for (T); with FRAMES given at most frames / 21,094
    voices: int = 1
    blocks: int = 200
    note: float = 60.0
    play: int = 127
    spread: int = 0
    moves: bool = False                          # the tempo, STRT and LEN move while it plays
    again: tuple = ()                            # blocks with another note
    frames: int = 0                              # 0: a bar at 480 BPM at SPEED
    word: int | None = None                      # BARS' word: the tempo is 120 BPM, and SPEED what it must come to
    machine: str = "STRETCH"
    algos: tuple = ()                            # ((block, ALGO's name), ...): the knob turned then, for every voice; none: SMOOTH
    drums: int = 0                               # a hit every so many frames in the sound


FWD_LOOP, REV_LOOP, REV = 80, 40, 0
CASES = {
    **{f"x{t:g}": Case(1, t) for t in (0.25, 0.5, 1.0, 2.0, 4.0)},
    "float x2": Case(0, 2.0), "stereo x0.5": Case(2, 0.5), "stereo x2": Case(2, 2.0), "stereo x4": Case(2, 4.0),
    "fifth up": Case(1, 2.0, note=67.0), "octave down": Case(2, 2.0, note=48.0),
    "loop": Case(1, 0.5, play=FWD_LOOP, frames=2500), "backward loop": Case(2, 2.0, play=REV_LOOP, frames=2500),
    "backward": Case(1, 0.5, play=REV, frames=7000), "to its end": Case(2, 0.5, frames=3000), "one grain": Case(1, 1.5, frames=2047),
    "retrigger": Case(1, 2.0, again=(12, 40, 80), blocks=130), "all moves": Case(1, 1.0, moves=True, play=FWD_LOOP, frames=9000),
    "16 mono x2": Case(1, 2.0, 16, 140, play=FWD_LOOP), "16 stereo x2": Case(2, 2.0, 16, 140, play=FWD_LOOP),
    "16 mono x0.5 spread": Case(1, 0.5, 16, 140, play=FWD_LOOP, spread=4),
    "16 stereo fifth up": Case(2, 0.5, 16, 140, note=67.0, play=FWD_LOOP),
}
ALGO_CASES = {
    f"{name.lower()} {what}": case._replace(algos=((0, name),), drums=5000) for name in ("BEATS", "PADS") for what, case in {
        **{f"x{t:g}": Case(1, t, frames=24000, blocks=400) for t in (0.25, 0.5, 1.0, 1.5, 2.0, 4.0)},
        "float x2": Case(0, 2.0), "stereo x0.5": Case(2, 0.5, frames=24000, blocks=400), "stereo x2": Case(2, 2.0, blocks=400),
        "fifth up": Case(1, 2.0, note=67.0), "octave down": Case(2, 2.0, note=48.0),
        "loop": Case(1, 0.5, play=FWD_LOOP, frames=6000, blocks=500), "short loop": Case(2, 1.5, play=FWD_LOOP, frames=700),
        "tiny loop": Case(1, 1.5, play=FWD_LOOP, frames=40), "backward loop": Case(2, 2.0, play=REV_LOOP, frames=9000),
        "backward": Case(1, 0.5, play=REV, frames=9000, blocks=500), "to its end": Case(2, 0.5, frames=6000, blocks=400),
        "one grain": Case(1, 1.5, frames=2047), "retrigger": Case(1, 2.0, again=(12, 40, 80, 141, 142, 148), blocks=200),
        "all moves": Case(1, 1.0, moves=True, play=FWD_LOOP, frames=20000, blocks=500),
        "16 mono x2": Case(1, 2.0, 16, 140, play=FWD_LOOP), "16 stereo x2": Case(2, 2.0, 16, 140, play=FWD_LOOP),
        "16 stereo x4": Case(2, 4.0, 16, 100, play=FWD_LOOP), "16 mono x1.5 spread": Case(1, 1.5, 16, 140, play=FWD_LOOP, spread=4),
    }.items()}
# 2.1.1: HITS and ONSET (no golden output: they are new). HITS' slowed cases run past its table's building (about 372 blocks for 24,000
# frames: 1,488 measured for 96,000), into its grains and expander; ONSET plays as BEATS until its own code is in
NEW_CASES = {f"hits {what}": case._replace(algos=((0, "HITS"),), drums=5000) for what, case in {
    "x1.5": Case(1, 1.5, frames=24000, blocks=400), "x0.5": Case(1, 0.5, frames=24000, blocks=600),
    "float x0.5": Case(0, 0.5, frames=24000, blocks=600), "stereo x0.5": Case(2, 0.5, frames=24000, blocks=600),
    "16 stereo x0.5": Case(2, 0.5, 16, 500, play=FWD_LOOP, frames=12000),
    "16 mono x0.5 spread": Case(1, 0.5, 16, 500, play=FWD_LOOP, spread=4, frames=12000)}.items()}
NEW_CASES |= {f"onset {what}": case._replace(algos=((0, "ONSET"),), drums=5000) for what, case in {
    "x1.5": Case(1, 1.5, frames=24000, blocks=700), "stereo x0.5": Case(2, 0.5, frames=24000, blocks=600),
    "16 stereo x2": Case(2, 2.0, 16, 500, play=FWD_LOOP, frames=12000),
    "16 mono x0.5 spread": Case(1, 0.5, 16, 500, play=FWD_LOOP, spread=4, frames=12000)}.items()}
ALGO_CASES |= NEW_CASES
TURNS = tuple((b, ("BEATS", "PADS", "SMOOTH", "PADS", "BEATS", "SMOOTH")[k % 6]) for k, b in enumerate(range(0, 500, 23)))
CASES |= ALGO_CASES | {
    "algo turned mono": Case(1, 1.5, blocks=500, frames=30000, algos=TURNS, drums=5000),
    "algo turned stereo": Case(2, 0.5, blocks=500, frames=9000, play=FWD_LOOP, algos=TURNS, drums=3000),
    "algo turned, new notes": Case(2, 2.0, blocks=300, again=(47, 70, 93, 94, 140), algos=TURNS, drums=5000),
}
LOOP = 1_559_082                                 # a loop of 16 bars, 1.5 % longer than at 120 BPM (1,536,000 samples)
CASES |= {f"{m.lower()} bars {word:#06x} {('float', 'int16', 'stereo')[fmt]}{'' if play else ' from its end'}":
          Case(fmt, LOOP / (96000 * bars), frames=LOOP, word=word, machine=m, play=play)
          for m in ("STRETCH", "REPITCH") for word, bars, play in ((0x4BA5, 16, 127), (0x4BA5, 16, REV), (0x4B5B, 32, 127), (0x4B00, 8, 127)) for fmt in (1, 2)}


def sound(n: int, seed: int) -> list[float]:
    g = random.Random(seed)
    parts = [(0.12 / h, 2 * math.pi * f * h / 48000, g.uniform(0, 6)) for f in (110.0, 164.8, 277.2) for h in (1, 2, 3)]
    return [sum(a * math.sin(w * k + ph) for a, w, ph in parts) + 0.01 * g.uniform(-1, 1) for k in range(n)]


def drums(n: int, seed: int, every: int) -> list[float]:
    """a hit every EVERY frames, a low one and a bright one in turn"""
    g = random.Random(seed)
    out = [0.0] * n
    for k, at in enumerate(range(0, n, every)):
        a = g.uniform(0.4, 0.8)
        for j in range(min(n - at, 9000)):
            out[at + j] += a * (0.8 * math.exp(-j / 2000) * math.sin(0.009 * j) if k % 2 == 0 else 0.5 * math.exp(-j / 700) * g.uniform(-1, 1))
    return [max(-0.99, min(0.99, v)) for v in out]


def model(case: Case):
    """(layout, the memory at first, [(the words before a voice's block, those after it, its instructions)])"""
    from dnfw.perc import program as PP
    from dnfw.perc.dsl import Prog, bits
    from dnfw.sampler import live as SL
    from dnfw.sampler import machines as SM
    from dnfw.sampler import pair, stretch
    from dnfw.sampler import program as P
    n = case.frames or round(24000 * case.speed)
    few = min(n, 65536)                          # (a whole loop: the same second or so over and over)
    one = (lambda seed: drums(few, seed, case.drums)) if case.drums else (lambda seed: sound(few, seed))
    left = (one(1) * (n // few + 1))[:n]
    x = list(zip(left, (one(2) * (n // few + 1))[:n], strict=True)) if case.fmt == SM.FMT_I16S else left
    h = SL.Harness(0, samples=[x], rates=[1.0], fmts=[case.fmt])
    L, mem, kind = h.L, h.mem, SM.TYPE_OF[case.machine]
    L.hits, L.hstore = HITS_L2, HITS_STORE
    L.right = pair.Sides(PS.MASK, PS.BLOCKS, PS.DEC)
    g = random.Random(5)
    for t in range(case.voices):
        h.t = t
        h.defaults()
        h.set(SM.PLAY_REC, case.play)
        h.set_word(SM.BARS_REC, case.word or 0)
        PS.happen(h, {})

    def tempo(speed):                            # 1 bar = 11,520,000 / BPM samples
        a = SL.PM.FRAME + P.TEMPO_OFFSET
        mem.put(a, mem.get(a) & 0xFFFF0000 | min(65535, round(11_520_000 * 120 * speed / n) if case.word is None else 120 * 120))
    tempo(case.speed)
    PS.happen(h, {"insert": 0, "filter": 0, "route": 0})
    rows: list = []
    last: dict = {}
    guard, P.out_guard = P.out_guard, lambda p, L: None
    try:
        for b in range(case.blocks):
            for name in (name for at, name in case.algos if at == b):
                for t in range(case.voices):
                    h.t = t
                    h.set_word(SM.ALGO_REC, SM.algo_word(name))
            if case.moves and b % 7 == 3:
                tempo(g.uniform(0.2, 4.5))
                h.set(SM.STRT_REC, g.randrange(100))
                h.set(SM.LEN_REC, g.randrange(128))
            front = Prog("run", mem=mem, fast=True)
            pair.new_block(front, L)
            stretch.new_block(front)
            for t in range(case.voices):
                a = SL.PM.FRAME + 148 + 2 * t    # (the frame's type word for the track)
                w = mem.get(a & ~3)
                mem.put(a & ~3, (w & 0xFFFF) | (kind << 16) if a & 2 else (w & 0xFFFF0000) | kind)
                trig = 1 << (16 + t) if b == 1 + case.spread * t or b in case.again else 0
                for at, v in ((PP.NOTE_CELLS + 4 * t, bits(case.note)), (PP.TRIG_WORD, trig), (PP.MNM_SCRATCH + PP.TRIG_EFF_OFF, trig),
                              (PP.BUFFERS + 4 * t, SL.BUF), (L.C["type"], kind), (L.C["t"], t)):
                    mem.put(at, v)
                for k in range(32):
                    mem.put(SL.BUF + 4 * k, 0)
                before = {a: w for a, w in mem.w.items() if last.get(a) != w}
                p, _ = P.run_voice(L, None, t, kind, mem)
                last = dict(mem.w)
                rows.append((before, last, p.steps))
    finally:
        P.out_guard = guard
    from dnfw.sampler import hitsrun
    zeros = dict.fromkeys(range(HITS_L2, HITS_L2 + hitsrun.AREA_BYTES, 4), 0)     # (the loader zeroes area 0; the store is
    return L, {**zeros, **h.words}, rows                                         # read only where it was written)


def measured(case: Case, L, rows: list) -> float:
    """the frames a sample the voice went from its third block to its last, by its own place (STRETCH: its head and what the tempo's
    place is ahead of it)"""
    from dnfw.perc.dsl import flt
    from dnfw.sampler import program as P
    first, last = ({k: w.get(L.state + 4 * P.V[k], 0) for k in ("gp0", "pos")} for w in (rows[2][1], rows[-1][1]))
    went = (last["pos"] - first["pos"]) * (-1 if case.play == REV else 1)
    ahead = flt(last["gp0"]) - flt(first["gp0"]) if case.machine == "STRETCH" else 0     # (counted the way it plays)
    return (went + ahead) / (32 * (len(rows) - 3))


def digest(rows: list) -> str:
    """a sha256 of what the voices played: block by block, the words of the track's buffer, the right blocks and their mask"""
    from dnfw.sampler import live as SL
    out = ((SL.BUF, SL.BUF + 128), (PS.BLOCKS, PS.BLOCKS + 16 * 128), (PS.MASK, PS.MASK + 4))
    h = hashlib.sha256()
    for _before, after, _steps in rows:
        for a in sorted(a for a in after if any(lo <= a < hi for lo, hi in out)):
            h.update(a.to_bytes(4, "little") + after[a].to_bytes(4, "little"))
    return h.hexdigest()


def golden(name: str) -> str | None:
    """the case's output on main before HITS and ONSET (GOLDEN); None: a case that has none"""
    return json.loads(GOLDEN.read_text(encoding="utf-8")).get(name)     # (no file: the step fails, never passes unchecked)


def _usage() -> tuple[float, int]:
    """(CPU seconds, peak resident MiB) of this worker and its children so far (Linux: ru_maxrss in KiB, macOS in bytes)"""
    me, kids = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    unit = 1 << 20 if sys.platform == "darwin" else 1 << 10
    return (me.ru_utime + me.ru_stime + kids.ru_utime + kids.ru_stime,
            max(me.ru_maxrss, kids.ru_maxrss) * unit >> 20)


def run(job: tuple) -> dict:
    name, image, digikit = job
    case = CASES[name]
    t0, (c0, _m) = time.monotonic(), _usage()
    L, words, rows = model(case)
    played = digest(rows)
    if image is None:                            # (--write-golden: the model alone)
        return {"case": name, "digest": played}
    r = PS.run_rows(name, image, digikit, L, words, rows)
    r = {**r, "digest": played, "golden": golden(name)}
    r = r if case.word is None else {**r, "speed": measured(case, L, rows)}
    c1, peak = _usage()
    return {**r, "wall_s": time.monotonic() - t0, "cpu_s": c1 - c0, "peak_mb": peak}


def weight(name: str) -> int:
    """a case's work, voices x blocks (its time grows with it, measured 2026-12-28): the heaviest are given out first, so the last
    lane to finish is not a long case started last"""
    return CASES[name].voices * CASES[name].blocks


def write_golden(names: list[str], jobs: int) -> int:
    """GOLDEN from this tree's model, every case named (run it on the revision whose output is the reference)"""
    with ProcessPoolExecutor(jobs) as pool:
        got = {r["case"]: r["digest"] for r in pool.map(run, [(c, None, None) for c in names])}
    GOLDEN.write_text(json.dumps(dict(sorted(got.items())), indent=1) + "\n", encoding="utf-8")
    print(f"{len(got)} cases written to {GOLDEN.relative_to(ROOT)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path)
    ap.add_argument("--digikit", type=pathlib.Path)
    ap.add_argument("--case", choices=CASES, action="append")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--write-golden", action="store_true", help="write GOLDEN from the model alone (no runner)")
    a = ap.parse_args()
    if a.write_golden:
        return write_golden(a.case or list(CASES), a.jobs)
    if not (a.image and a.digikit):
        ap.error("--image and --digikit are needed to run the cases")
    failed = False
    t0 = time.monotonic()
    names = sorted(a.case or CASES, key=weight, reverse=True)
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(run, [(c, a.image, a.digikit) for c in names]):
            if "halt" in r:
                print(f"FAIL {r['case']}: {r['halt']}", flush=True)
                failed = True
                continue
            n = CASES[r["case"]].voices
            off = abs(r.get("speed", 0) - CASES[r["case"]].speed) if "speed" in r else 0
            same = r["golden"] is None or r["golden"] == r["digest"]
            ok = not r["diff"] and r["sounding"] >= 3 and off < 5e-4 and same
            failed |= not ok
            blocks = [[sum(c[k] for c in r["costs"][b:b + n]) for k in (0, 1, 2, 3, 4)] for b in range(n, len(r["costs"]), n)]
            cost = [b[4] for b in blocks]
            worst = max(blocks, key=lambda b: b[4])
            print(f"{'PASS' if ok else 'FAIL'} {r['case']}: {'differs' if r['diff'] else 'every word the model wrote'}, {len(blocks)} blocks of {n}; "
                  f"a block costs {sum(cost) / len(cost):,.0f} on average, {worst[4]:,} at worst ({100 * worst[4] / FRAME:.1f} % of the DSP; "
                  f"{worst[0]:,} instructions, {worst[2]:,} L2, {worst[3]:,} DDR reads)"
                  + ("" if r["golden"] is None else "; as main played it" if same else "; NOT as main played it (scripts/stretch_golden.json)") + (f"; it ran at {r['speed']:.4f}, {CASES[r['case']].speed:.4f} asked" if "speed" in r else "")
                  + f"; {r['wall_s']:,.0f} s, {r['cpu_s']:,.0f} s CPU, worker peak {r['peak_mb']:,} MiB", flush=True)
            for row in r["diff"][:2]:
                print(f"     block {row[0] // n} voice {row[0] % n}: {row[1]} words {row[2]}")
    print(f"{len(names)} cases in {time.monotonic() - t0:,.0f} s with --jobs {a.jobs}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
