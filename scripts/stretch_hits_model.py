# SPDX-License-Identifier: AGPL-3.0-or-later
"""HITS (STRETCH's ALGO, 2.1.1; docs/design/sampling/stretch-capicola.md section 15) as the DSP is to play it, in numpy. Offline.

It is the listening prototype's C3c (worktrees/stretchab c3fix.py) with the DSP's choices in place of the prototype's offline ones:
the table of dnfw.sampler.hitstab (biquad bands, levels every millisecond), 4 soft grains at once read with one tap, their level made
up once a block (32 samples), the expander's three bands split by order-2 biquads with gains moved once a block. Tonal tails go on
with SMOOTH's search (stretch_compare.way_search, the copy of STRETCH's).

    python scripts/stretch_hits_model.py render SOURCES OUTDIR     the User's recordings (SOURCES/{drums,synth,field}_source.wav)
"""

from __future__ import annotations

import pathlib
import sys
import wave

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import stretch_capicola_proto as proto
import stretch_compare as sc

from dnfw.sampler import hitstab as HT

BLOCK = 32
XFADE = 384                                     # output samples: the attack into its tail
JOIN, END_FADE = 128, 960                       # into the next segment; a segment cut short
GRAIN, GRAINS, JITTER = 2880, 4, 384            # the soft grains: Hann 2,880, 4 at once, +-384 frames from the grid
HOP_LO, HOP_HI = 0.6, 1.4                       # a grain starts GRAIN / GRAINS x U(0.6, 1.4) after the last
MIN_SEP, RECENT, TRIES = 240, 4800, 4           # 240 frames from the places read in the last 100 ms, the best of 4 tries
RATIO = 0.3                                     # the expander: 0.3 dB down for every dB the source's tail is under its hit
DEPTH_DB = -80.0
SMOOTH_GRAIN, SMOOTH_FADE, SMOOTH_REACH = 2048, 1024, 768
RUNS = (("drums", 1.5), ("drums", 2.0), ("synth", 1.5), ("field", 1.5))


def ramp(n: int) -> np.ndarray:
    return ((np.arange(n) + 0.5) / n)[:, None]


def faded(seg: np.ndarray, n: int) -> np.ndarray:
    """SEG's first N samples, the last END_FADE of them faded out, zeros after"""
    y = np.zeros((n, seg.shape[1]))
    m = min(n, len(seg))
    y[:m] = seg[:m]
    f = min(END_FADE, m)
    y[m - f:m] *= 1 - ramp(f)
    return y


def grains(tail: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """N samples of TAIL by soft grains, GRAINS at most at once, one tap each (whole frames); the sum's level made up once a block"""
    frames = len(tail)
    g = min(GRAIN, max(256, frames // 2))
    win = np.hanning(g)
    hop = g / GRAINS
    rate = max(0.0, frames - g) / max(1, n)
    top = max(0, frames - g)
    out = np.zeros((n + g, tail.shape[1]))
    power = np.zeros(n + g)
    ends: list[int] = []                               # the playing grains' last output samples
    recent: list[tuple[int, int]] = []
    t = -g + int(hop)
    while t < n:
        ends = [e for e in ends if e > t]
        if len(ends) >= GRAINS:                          # (all GRAINS playing: the next waits for the first to end)
            t = min(ends)
            continue
        recent = [(u, q) for u, q in recent if t - u < RECENT]
        centre = max(t, 0) * rate
        best, far = 0, -1.0
        for _ in range(TRIES):
            c = int(np.clip(round(centre) + rng.integers(-JITTER, JITTER + 1), 0, top))
            d = min((abs(c - q) for _, q in recent), default=float(frames))
            if d > far:
                best, far = c, d
            if d >= MIN_SEP:
                break
        recent.append((t, best))
        piece = tail[best:best + g]
        a, b = max(0, t), t + len(piece)
        if b > a:
            out[a:b] += piece[a - t:] * win[a - t:len(piece), None]
            power[a:b] += win[a - t:len(piece)] ** 2
        ends.append(t + g)
        t += int(round(hop * rng.uniform(HOP_LO, HOP_HI)))
    p = power[:n]
    nb = -(-n // BLOCK)
    p = np.pad(p, (0, nb * BLOCK - n), mode="edge").reshape(nb, BLOCK)[:, 0]     # (each block's first sample's)
    gain = np.repeat(1.0 / np.sqrt(np.maximum(p, 1e-3)), BLOCK)[:n]
    return out[:n] * gain[:, None]


def smooth(tail: np.ndarray, n: int) -> np.ndarray:
    """N samples of TAIL by SMOOTH's search (shorter grains in a short tail)"""
    grain = min(SMOOTH_GRAIN, len(tail) // 2)
    way = sc.way_search(tail, len(tail) / n, 1.0, grain, grain // 2, min(SMOOTH_REACH, grain // 2))
    return sc.play(way, n, 1.0, [lambda p, c=c: proto.read_pcm(tail[:, c], p) for c in (0, 1)])[0]


def split(y: np.ndarray) -> list[np.ndarray]:
    """Y's three expander bands, as the DSP splits them (hitstab's order-2 biquads, each side)"""
    lo_hz, hi_hz = HT.EXP_HZ
    low = np.stack([HT.butter(y[:, c], lo_hz, HT.BUTTER2) for c in range(y.shape[1])], 1)
    high = np.stack([HT.butter(y[:, c], hi_hz, HT.BUTTER2, True) for c in range(y.shape[1])], 1)
    return [low, y - low - high, high]


def expand(y: np.ndarray, levels: np.ndarray, at: int, frames: int, peaks: tuple[int, int, int]) -> np.ndarray:
    """the tail Y (the source's frames AT .. AT + FRAMES stretched), each band down by RATIO x how far the source's 20 ms level there
    is under the hit's peak; the gains moved once a block, at the block's first sample's place"""
    n = len(y)
    first = np.arange(0, n, BLOCK)
    ms = np.clip((at + first * (frames / max(1, n))).astype(int) // HT.MS, 0, len(levels) - 1)
    out = np.zeros_like(y)
    for b, part in enumerate(split(y)):
        depth = (levels[ms, b] - peaks[b]) * HT.STEP_DB
        g = 10.0 ** (RATIO * np.clip(depth, DEPTH_DB, 0.0) / 20.0)
        out += part * np.repeat(g, BLOCK)[:n, None]
    return out


def segment(x: np.ndarray, t: HT.Table, k: int, n: int, rng: np.random.Generator) -> np.ndarray:
    """segment K of table T played in N output samples, and JOIN more"""
    h = t.hits[k]
    end = t.hits[k + 1].start if k + 1 < len(t.hits) else len(x)
    seg = x[h.start:end + JOIN]
    play = end - h.start                         # (the last segment has no JOIN frames after it)
    att = min(h.attack, play // 2)
    if n <= att + XFADE or n <= play:                 # (not slowed: the segment as it is, cut at its slot)
        return seg[:n + JOIN].copy() if n + JOIN <= len(seg) else faded(seg, n + JOIN)
    y = np.zeros((n + JOIN, seg.shape[1]))
    y[:att + XFADE] = seg[:att + XFADE]
    y[att:att + XFADE] *= 1 - ramp(XFADE)
    tail = seg[att:]
    m = n + JOIN - att
    z = smooth(tail, m) if h.tonal else grains(tail, m, rng)
    z = expand(z, t.levels, h.start + att, len(tail), h.peaks)
    z[:XFADE] *= ramp(XFADE)
    y[att:] += z
    return y


def hits(x: np.ndarray, s: float, t: HT.Table | None = None, seed: int = 1) -> np.ndarray:
    """X (frames x 2) S times as long, by HITS"""
    t = t or HT.build(x)
    rng = np.random.default_rng(seed)
    bounds = [h.start for h in t.hits] + [len(x)]
    total = int(round(len(x) * s))
    out = np.zeros((total + JOIN, x.shape[1]))
    for k in range(len(t.hits)):
        o0 = int(round(bounds[k] * s))
        o1 = int(round(bounds[k + 1] * s)) if k + 2 < len(bounds) else total
        y = segment(x, t, k, o1 - o0, rng)
        if k:
            y[:JOIN] *= ramp(JOIN)
        y[-JOIN:] *= 1 - ramp(JOIN)
        out[o0:o0 + len(y)] += y[:len(out) - o0]
    return out[:total]


def load(path: pathlib.Path) -> np.ndarray:
    """a 24-bit stereo WAV as floats"""
    with wave.open(str(path)) as f:
        b = np.frombuffer(f.readframes(f.getnframes()), np.uint8).reshape(-1, 3)
    v = b[:, 0].astype(int) | b[:, 1].astype(int) << 8 | b[:, 2].astype(np.int8).astype(int) << 16
    return (v / 8388608.0).reshape(-1, 2)


def render(sources: pathlib.Path, out: pathlib.Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for label, s in RUNS:
        x = load(sources / f"{label}_source.wav")
        t = HT.build(x)
        name = out / f"{label}_slower-x{s:.1f}_hits-model.wav"
        proto.write(name, hits(x, s, t))
        print(f"{name}: {len(t.hits)} segments, {sum(h.tonal for h in t.hits)} tonal", flush=True)


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "render":
        render(pathlib.Path(argv[1]), pathlib.Path(argv[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
