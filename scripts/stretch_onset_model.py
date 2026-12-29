# SPDX-License-Identifier: AGPL-3.0-or-later
"""ONSET (STRETCH's ALGO, 2.1.1; docs/design/sampling/stretch-capicola.md section 15) as the DSP is to play it, in numpy. Offline.

It is the listening page's "ONSET (Capicola)" (stretch_compare.variants' 7-onset: stretch_capicola_proto.plan, a KEY-PCM leash of 128
keyframes that lands on every onset at its time) with the DSP's choices in place of the prototype's offline ones:

- the keyframes are counted, not kept: a count every COUNT_STEP frames of the sides' mean, read between two counts in a straight line;
  a splice's fade is the frames those counts say the next LEASH keyframes take;
- the onsets are the table's hits (dnfw.sampler.hitstab), as HITS'; the splice limit is LIMIT_MANY when the sample has more than MANY
  of the peak rule's hits (the prototype's own onsets), else LIMIT_FEW (as the page). The User's choice, 2026-12-27 ("onset-a");
- the splices begin on a block (32 samples): a landing on an onset begins LAND samples before it or up to a block more (BEATS' landing).

    python scripts/stretch_onset_model.py render SOURCES OUTDIR     the User's recordings (SOURCES/{drums,synth,field}_source.wav)
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import stretch_capicola_proto as proto
import stretch_hits_model as hm

from dnfw.sampler import hitstab as HT

BLOCK = 32
COUNT_STEP = 64                                 # frames between two keyframe counts
LEASH = proto.K                                 # keyframes the heads may be apart
LIMIT_MANY, LIMIT_FEW, MANY = 2400, 4800, 4     # the splice limit: frames
FLOOR = proto.FLOOR                             # the shortest fade, frames
LAND = proto.ONSET_XF                           # samples of the fade that lands on an onset
LOOP = proto.ONSET_LOOP                         # frames played again and again before an onset, at least
HOLD = proto.ONSET_HOLD                         # samples after an onset without a splice
EARLY = 24                                      # frames: the onset is taken this much before the table's hit (stretch.EARLY)
RUNS = hm.RUNS


def counts(times: np.ndarray, frames: int) -> np.ndarray:
    """C[b]: the keyframes at or before frame COUNT_STEP x b, for every b up to the last frame's and one more"""
    at = np.arange(frames // COUNT_STEP + 2) * COUNT_STEP
    return np.searchsorted(times, at, "right").astype(np.int64)


def count_at(c: np.ndarray, x: np.ndarray) -> np.ndarray:
    """the count at frames X, in a straight line between the two counts round it"""
    u = np.clip(np.asarray(x, float) / COUNT_STEP, 0, len(c) - 1.000001)
    b = np.floor(u).astype(int)
    return c[b] + (c[b + 1] - c[b]) * (u - b)


def span_of(c: np.ndarray, x: float, n: int, limit: int) -> float:
    """frames from X to where the count is LEASH more (at most LIMIT, at least FLOOR)"""
    want = float(count_at(c, x)) + n
    b = int(x // COUNT_STEP) + 1
    top = min(len(c) - 1, int((x + limit) // COUNT_STEP) + 1)
    while b <= top and c[b] < want:
        b += 1
    if b > top:
        return float(limit)
    lo = c[b - 1]
    at = (b - 1 + (want - lo) / max(1, c[b] - lo)) * COUNT_STEP if c[b] > lo else b * COUNT_STEP
    return float(min(max(at - x, FLOOR), limit))


def onsets(t: HT.Table, m: np.ndarray) -> tuple[list[int], int]:
    """(the onsets' frames: every hit of the table but the sample's start; the count of the peak rule's hits)"""
    hits = [h.start + HT.PRE for h in t.hits if h.start > 0]
    return [max(0, h - EARLY) for h in hits], len(HT.peak_hits(m))


def plan(c: np.ndarray, frames: int, rate: float, hits: list[int], limit: int) -> list[tuple]:
    """the heads' way, as stretch_capicola_proto.plan (the grid's RATE, the own pitch), the splices on blocks"""
    total, end = int(round(frames / rate)), frames - 1
    way = [(0, 0.0, 0)]
    n, pos, free = 0, 0.0, 0
    marks = [(int(round(o / rate)), float(o)) for o in hits if o > 0]
    while n < total:
        span = np.arange(n, min(total, n + 4096))
        head, grid = pos + (span - n), rate * span
        go = np.abs(count_at(c, head) - count_at(c, grid)) > LEASH
        go |= np.abs(head - grid) > limit
        go |= (head + FLOOR >= end) & (grid < end - 4 * FLOOR) & (head > grid + 1)
        due = marks[0] if marks else None
        if due:
            go |= (span < due[0]) & (head + LAND >= due[1])
        go &= (span >= free) & (span % BLOCK == 0)
        first = int(span[np.argmax(go)]) if go.any() else None
        if due:
            at = (due[0] - LAND) // BLOCK * BLOCK     # the block whose start is LAND .. LAND + 31 samples before the onset
            if at <= (span[-1] if first is None else first):
                at = max(n, at)
                xf = max(16, due[0] - at)
                marks = marks[1:]
                if abs(pos + (at - n) + xf - due[1]) > 1:
                    n, pos = at, due[1] - (due[0] - at)
                    way.append((n, pos, min(xf, LAND)))
                    free = due[0] + HOLD
                continue
        if first is None:
            pos += len(span)
            n += len(span)
            continue
        length = span_of(c, rate * first, LEASH, limit)
        n, pos = first, float(int(rate * first))
        xf = max(1, int(length))
        if due:
            pos = max(0.0, min(pos, due[1] - (LAND + LOOP)))
            xf = max(1, min(xf, (due[0] - LAND) // BLOCK * BLOCK - n, int(due[1] - pos) - LAND))   # (over before the landing)
        way.append((n, pos, xf))
        free = n + xf
        n, pos = n + xf, pos + xf
    return way


def onset(x: np.ndarray, s: float, t: HT.Table) -> np.ndarray:
    """X (frames x 2) S times slower by ONSET"""
    m = x.mean(1)
    hits, peaks = onsets(t, m)
    c = counts(proto.keyframes(m)[0], len(x))
    way = plan(c, len(x), 1 / s, hits, LIMIT_MANY if peaks > MANY else LIMIT_FEW)
    total = int(round(len(x) * s))
    return np.stack([proto.play(way, total, 1.0, lambda p, v=x[:, k]: proto.read_pcm(v, p)) for k in (0, 1)], 1)


def render(sources: pathlib.Path, out: pathlib.Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for label, s in RUNS:
        x = hm.load(sources / f"{label}_source.wav")
        t = HT.build(x)
        name = out / f"{label}_slower-x{s:.1f}_onset-a-model.wav"
        proto.write(name, onset(x, s, t))
        print(f"{name}: {len(onsets(t, x.mean(1))[0])} onsets", flush=True)


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "render":
        render(pathlib.Path(argv[1]), pathlib.Path(argv[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
