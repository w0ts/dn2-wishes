# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' table of a sample, as the DSP builds it (docs/design/sampling/stretch-capicola.md section 15), in numpy.

This is the reference the DSP's builder (dnfw.sampler.hitsbuild) is held to, and the one the listening prototype's decisions
(worktrees/stretchab c3fix.py: hits_better, cfix.attack_length, cfix.tonality) were checked against. It works the DSP's way: one pass
over the frames with biquads (Butterworth, order 4 for the finder's bands, 2 for the expander's), levels every millisecond as dB from the
float's bits, then the hits, their attacks, their tonal test and their bands' peaks from those levels.

The finder's bands are not the prototype's brick walls (an FFT of the whole file). On the User's three recordings [M, 2026-12-27,
worktrees/stretch211-scratch/tabvar3.py]: the prototype's 49, 22 and 15 hits; this finder keeps 49, 17 and 10 of them within 10 ms and
adds 1 (order 2: 49, 17, 8, adding 2; RISE 12 dB: 49, 17, 11, adding 7). The five synth hits it misses need the brick walls.

A table (words): HEADER, then a hit's HIT_WORDS each, then the levels, a word a millisecond (the expander's three bands' 20 ms
levels, LEVEL_BITS each, in 1/8 dB from FLOOR_DB).
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

FS = 48000
MS = 48                                         # frames a millisecond: the levels' step
FIND_HZ = (150.0, 2500.0, 5000.0)               # the hit finder's bands: under 150, 150-2,500, over 5,000; and the whole band
EXP_HZ = (200.0, 2500.0)                        # the expander's: under 200, 200-2,500, over 2,500
FIND_MS, EXP_MS = 5, 20                         # the levels' windows
RISE_DB, FLOOR_DB_UNDER = 14.0, 18.0            # a hit: 14 dB over the 30 ms before, within 18 dB of the band's loudest
BEFORE_MS, GAP_MS = 30, 5                       # the 30 ms before it, ending 5 ms before
MIN_GAP = 2400                                  # frames between two hits (50 ms)
PRE, JOIN = 96, 128                             # a segment starts PRE frames before its hit; none in the first JOIN
ATTACK_MIN, ATTACK_MAX = 960, 1920              # frames: an attack is 20 .. 40 ms
DROP_DB = 9.0                                   # it ends where the 5 ms level is 9 dB under its peak
TONAL_FRAMES, TONAL_MEAN, TONAL_LAGS, TONAL = 3072, 4, (24, 300, 1), 0.6   # the tonal test: means of 4 frames (12 kHz), lags 24..300
                                                # of them (2 to 25 ms: 40 to 500 Hz), every 2nd, then the ones beside the best; at or over 0.6
PEAK_FRAMES = 1920 + 960                        # a hit's bands' peaks: the top of their 20 ms level over this much of the segment
LEVEL_BITS, STEP_DB, FLOOR_DB = 10, 0.125, -128.0
LOG2_DB = 10.0 * math.log10(2.0)                # dB a doubling of the power
LOG2_FLOOR, LEVEL_SCALE = -FLOOR_DB / LOG2_DB, LOG2_DB / STEP_DB   # a level: trunc((log2 p + LOG2_FLOOR) x LEVEL_SCALE)
FIND_SHIFT = 2                                  # the finder's levels: a level >> 2, 0.5 dB steps, 8 bits
RISE_U, FLOOR_U, DROP_U = 28, 36, 18            # RISE_DB, FLOOR_DB_UNDER, DROP_DB in those steps
HEADER, HIT_WORDS = 4, 4
TINY = 1e-12
DOWN = 4                                        # the bands under 2,500 Hz: every 4th frame (12 kHz)
# the peak rule (stretch_capicola_proto.onsets, which the prototype's hits_better adds): a millisecond's peak PEAK_RISE x the mean of the
# PEAK_PAST before it, plus PEAK_ADD; the hit at its first frame
PEAK_BLOCK, PEAK_PAST, PEAK_RISE, PEAK_ADD = MS, 21, 4.0, 0.01   # (the prototype's: 64 frames, 16 before)
BUTTER4, BUTTER2 = (0.54120, 1.30656), (0.70711,)


class Hit(NamedTuple):
    start: int                                  # the segment's first frame (the hit less PRE)
    attack: int                                 # its attack's frames
    tonal: bool
    peaks: tuple[int, int, int]                 # the expander's bands' peaks, as levels (1/8 dB from FLOOR_DB)


class Table(NamedTuple):
    frames: int
    hits: tuple[Hit, ...]
    levels: np.ndarray                          # (milliseconds, 3) ints: the expander's bands' 20 ms levels


def log2_approx(p: np.ndarray) -> np.ndarray:
    """log2 the DSP's way: the float's exponent, and its mantissa m - 1 = f through f (1.3466 - 0.3466 f) (within 0.01)"""
    b = np.asarray(p, np.float32).view(np.uint32).astype(np.int64)
    f = (b & 0x7FFFFF).astype(np.float64) / (1 << 23)
    return ((b >> 23) - 127) + f * (1.3466 - 0.3466 * f)


def level(power: np.ndarray) -> np.ndarray:
    """the levels of POWER: 1/8 dB from FLOOR_DB, 0 .. 1023, from log2_approx as the DSP has it"""
    v = np.trunc((log2_approx(np.maximum(power, TINY)) + LOG2_FLOOR) * LEVEL_SCALE)
    return np.clip(v, 0, (1 << LEVEL_BITS) - 1).astype(np.int64)


def biquad(x: np.ndarray, hz: float, q: float, high: bool, fs: float = FS) -> np.ndarray:
    """one RBJ biquad (a low- or a high-pass at HZ, Q, at the rate FS), transposed direct form II, as the DSP runs it"""
    w = 2.0 * math.pi * hz / fs
    c, a = math.cos(w), math.sin(w) / (2.0 * q)
    b = ((1 + c) / 2, -(1 + c), (1 + c) / 2) if high else ((1 - c) / 2, 1 - c, (1 - c) / 2)
    b0, b1, b2 = (v / (1 + a) for v in b)
    a1, a2 = -2 * c / (1 + a), (1 - a) / (1 + a)
    s1 = s2 = 0.0
    out = np.empty_like(x)
    for k, v in enumerate(x):
        y = b0 * v + s1
        s1 = b1 * v - a1 * y + s2
        s2 = b2 * v - a2 * y
        out[k] = y
    return out


def butter(x: np.ndarray, hz: float, qs: tuple[float, ...], high: bool = False, fs: float = FS) -> np.ndarray:
    for q in qs:
        x = biquad(x, hz, q, high, fs)
    return x


def bands(m: np.ndarray) -> tuple[list[tuple[np.ndarray, int]], list[tuple[np.ndarray, int]]]:
    """(the finder's three bands, the expander's three) of the mono frames M, each with its rate's step (1 or DOWN): the order-4
    low-pass at 2,500 Hz at the full rate, then every DOWN-th of its frames for the bands under it; over 5,000 Hz an order-4
    high-pass; the expander's high band what the low-pass leaves"""
    lo, mid_lo, hi = FIND_HZ
    low = butter(m, mid_lo, BUTTER4)
    q = low[::DOWN]
    e_low = butter(q, EXP_HZ[0], BUTTER2, fs=FS / DOWN)
    find = [(butter(q, lo, BUTTER4, fs=FS / DOWN), DOWN), (butter(q, lo, BUTTER4, True, fs=FS / DOWN), DOWN),
            (butter(m, hi, BUTTER4, True), 1)]
    return find, [(e_low, DOWN), (q - e_low, DOWN), (m - low, 1)]


def ms_levels(v: np.ndarray, window_ms: int, step: int = 1) -> np.ndarray:
    """the level of V's power over the WINDOW_MS milliseconds ending at each millisecond's end (V: every STEP-th frame)"""
    per = MS // step
    n = len(v) // per
    sq = (v[:n * per] ** 2).reshape(n, per).sum(1) * step
    c = np.concatenate((np.zeros(window_ms), np.cumsum(sq)))
    return level((c[window_ms:] - c[:-window_ms]) / (window_ms * MS))


def peak_hits(m: np.ndarray) -> list[int]:
    """the peak rule's hits (stretch_capicola_proto.onsets, on milliseconds): the first frame of a millisecond whose peak is PEAK_RISE
    x the mean of the PEAK_PAST before it, plus PEAK_ADD; more than MIN_GAP after the last (the prototype's hit is the first frame
    over a quarter of the peak, 0 to 2 ms later)"""
    p = np.max(np.abs(m[:len(m) // PEAK_BLOCK * PEAK_BLOCK]).reshape(-1, PEAK_BLOCK), 1).astype(np.float32)
    q = np.concatenate((np.zeros(PEAK_PAST, np.float32), p))
    out: list[int] = []
    for k in range(len(p)):
        if p[k] > PEAK_RISE * q[k:k + PEAK_PAST].sum() / PEAK_PAST + PEAK_ADD and (not out or k * PEAK_BLOCK - out[-1] > MIN_GAP):
            out.append(k * PEAK_BLOCK)
    return out


def find_hits(find: list[np.ndarray], m: np.ndarray) -> list[int]:
    """the hits' frames, MIN_GAP apart (the earliest of those closer): in each band, every millisecond's end where its 5 ms level is
    RISE_DB over the mean of its 30 ms before and within FLOOR_DB_UNDER of the band's loudest, MIN_GAP apart in a band; and the peak
    rule's"""
    lv = [ms_levels(v, FIND_MS, step) >> FIND_SHIFT for v, step in find]
    n = min(len(d) for d in lv)
    lv = [d[:n] for d in lv]
    top = [int(d.max()) for d in lv]
    found, last = list(peak_hits(m)), [-MIN_GAP] * len(lv)
    for k in range(BEFORE_MS + GAP_MS, n):
        for c, d in enumerate(lv):
            before = int(d[k - GAP_MS - BEFORE_MS:k - GAP_MS].sum())
            if BEFORE_MS * (int(d[k]) - RISE_U) > before and d[k] > top[c] - FLOOR_U and (k + 1) * MS - last[c] >= MIN_GAP:
                last[c] = (k + 1) * MS
                found.append((k + 1) * MS)
    out: list[int] = []
    for h in sorted(found):
        if not out or h - out[-1] >= MIN_GAP:
            out.append(h)
    return out


def attack(full5: np.ndarray, start: int, end: int) -> int:
    """frames of the attack of the segment START..END: until its 5 ms level falls DROP_DB under its peak in the first ATTACK_MIN,
    within ATTACK_MIN .. ATTACK_MAX, and at most half the segment"""
    a, b = start // MS, min(len(full5), (start + ATTACK_MAX) // MS + 1)
    if b <= a:
        return ATTACK_MIN
    seg = full5[a:b]
    top = int(np.argmax(seg[:ATTACK_MIN // MS]))
    under = np.nonzero(seg[top:] < seg[top] - DROP_U)[0]
    got = (top + int(under[0])) * MS if len(under) else ATTACK_MAX
    return int(min(max(got, ATTACK_MIN), ATTACK_MAX, (end - start) // 2))


def tonality(m: np.ndarray, at: int, end: int) -> float:
    """the tonal test of the tail M[AT:END]: means of TONAL_MEAN frames of its first TONAL_FRAMES, less their mean; the peak of the
    normalised correlation at TONAL_LAGS, every 2nd, then the two lags beside the best"""
    v = m[at:min(end, at + TONAL_FRAMES)]
    v = v[:len(v) // TONAL_MEAN * TONAL_MEAN].reshape(-1, TONAL_MEAN).mean(1)
    v = v - v.mean() if len(v) else v
    lo, hi, step = TONAL_LAGS
    top = min(hi, len(v) // 2)

    def r(k: int) -> float:
        a, b = v[:-k], v[k:]
        return float(np.dot(a, b) / math.sqrt(np.dot(a, a) * np.dot(b, b) + TINY))
    coarse = [(r(k), k) for k in range(lo, top, 2 * step)]
    if not coarse:
        return 0.0
    best, k = max(coarse)
    return max([best] + [r(j) for j in (k - step, k + step) if lo <= j < top])


def build(x: np.ndarray) -> Table:
    """the table of the frames X (frames, or frames x 2: their mean)"""
    m = np.asarray(x, np.float64)
    m = m.mean(1) if m.ndim == 2 else m
    find, exp = bands(m)
    full5 = ms_levels(m, FIND_MS) >> FIND_SHIFT
    lv = [ms_levels(v, EXP_MS, step) for v, step in exp]
    levels = np.stack([d[:min(len(e) for e in lv)] for d in lv], 1)
    starts = [h - PRE for h in find_hits(find, m) if h - PRE > JOIN]
    bounds = [0, *starts, len(m)]
    hits = []
    for s, e in zip(bounds[:-1], bounds[1:], strict=True):
        att = attack(full5, s, e)
        top = levels[s // MS:max(s // MS + 1, (s + PEAK_FRAMES) // MS)].max(0)
        hits.append(Hit(s, att, tonality(m, s + att, e) >= TONAL, tuple(int(v) for v in top)))
    return Table(len(m), tuple(hits), levels)


def pack(a: int, b: int, c: int) -> int:
    """a word of three levels"""
    return int(a) | int(b) << LEVEL_BITS | int(c) << 2 * LEVEL_BITS


def words(t: Table) -> list[int]:
    """the table as the DSP stores it"""
    out = [t.frames, len(t.hits), len(t.levels), 0]
    for h in t.hits:
        out += [h.start, h.attack | (1 << 31 if h.tonal else 0), pack(*h.peaks), 0]
    out += [pack(*row) for row in t.levels]
    return out
