# SPDX-License-Identifier: AGPL-3.0-or-later
"""GROOVE (2.2.0, docs/design/modulation/groove.md): a weight a step in place of swing, as csrc/groove does it, in
integers. A re-implementation from Overtone 2.3's README description only (its source is not readable); no code,
values or text of Overtone's are used.

A cycle of LEN master steps (1..16), each step a weight W[j] (1..96, 24 is straight). The cycle keeps its length: step
j starts at LEN x (W[0] + .. + W[j-1]) / (W[0] + .. + W[LEN-1]) master steps into the cycle, in place of j. The cycle
runs from PLAY on the sequencer's global position (0x42c5b9d0 steps, 0x42c5b9d4 ticks), so every track, whatever its
length or scale, hears the same time warp: a track step that falls inside master step j moves by the warp there (linear
inside the step). The offset is in the sequencer's time units (900,000 a tick) and takes stock swing's place: the
builder's swing out (the tick ISR's 96(%sp)), which goes into the record's base time and so moves its note, micro timing,
retrigs and note length with it. DRIFT adds a nudge a master step, fresh every cycle: up to a quarter of a step either
way at 127, the same for every track at that place. A step is never moved earlier than its build (the sequencer builds
a step one step ahead): the offset is clamped so the record's base time and its queue time are not before now.

The pattern keeps it in its wishes record (tag TAG, a pattern's field): FIELD bytes, version 1, LEN, DRIFT, PRESET, then
16 weights. No field: GROOVE is off, stock's swing plays.
"""
from __future__ import annotations

import dataclasses

TAG = 0x0201                    # a pattern's field (kits' are 0x01xx: csrc/fxpage/fxp.c)
VERSION = 1
FIELD = 20
STEPS = 16
W_MIN, W_MAX, W_STRAIGHT = 1, 96, 24
DRIFT_MAX = 127
TIME_A_TICK = 900_000           # the tick ISR adds this to its time each tick (0x400d9a18)
TPS = (3, 4, 6, 8, 12, 24, 48)  # ticks a step by scale (stock 1.12's table 0x401f6f18, longs)
CUSTOM = 255                    # PRESET: the weights were edited


@dataclasses.dataclass(frozen=True)
class Preset:
    name: str
    weights: tuple[int, ...]


def _swing(p: int) -> tuple[int, ...]:
    return (p, 100 - p)


def _swing8(p: int) -> tuple[int, ...]:
    return (p, p, 100 - p, 100 - p)


# OFF (no field), then ours: straight, swing on 16ths and on 8ths (the first of each pair P % of the pair), PUSH (the
# off 16th early), SHFL (2:1, a triplet shuffle), LAZY (each 16th of a beat later than the one before, the beat in time)
PRESETS = (Preset("OFF", ()), Preset("STRT", (24, 24)),
           *(Preset(f"S{p}", _swing(p)) for p in (54, 58, 62, 66, 71)),
           *(Preset(f"E{p}", _swing8(p)) for p in (54, 58, 62, 66, 71)),
           Preset("PUSH", (44, 56)), Preset("SHFL", (64, 32)), Preset("LAZY", (26, 25, 24, 21)))


@dataclasses.dataclass(frozen=True)
class Groove:
    length: int
    weights: tuple[int, ...]    # 16, the first LENGTH heard
    drift: int = 0
    preset: int = CUSTOM

    def encode(self) -> bytes:
        w = tuple(self.weights) + (W_STRAIGHT,) * (STEPS - len(self.weights))
        return bytes([VERSION, self.length, self.drift, self.preset, *w[:STEPS]])


def of_preset(i: int, drift: int = 0) -> Groove | None:
    p = PRESETS[i]
    if not p.weights:
        return None
    n = len(p.weights)
    return Groove(n, tuple(p.weights[j % n] for j in range(STEPS)), drift, i)


def decode(v: bytes) -> Groove | None:
    """a field's value -> its groove; None when it is not one this build plays (then stock's swing, as no field)"""
    if len(v) < FIELD or v[0] != VERSION or not 1 <= v[1] <= STEPS or v[2] > DRIFT_MAX:
        return None
    w = tuple(v[4:4 + STEPS])
    if any(not W_MIN <= x <= W_MAX for x in w[:v[1]]):
        return None
    return Groove(v[1], w, v[2], v[3])


def _muldiv(a: int, num: int, den: int) -> int:
    """a x num / den toward 0, as gr_rt.c muldiv does it in 32 bits"""
    neg = num < 0
    u = -num if neg else num
    r = (a // den) * u + ((a % den) * u) // den
    return -r if neg else r


def _s8(x: int) -> int:
    x &= 0xFF
    return x - 256 if x & 0x80 else x


def nudge(cycle: int, j: int, tps: int, drift: int) -> int:
    """DRIFT's nudge of master step J in cycle CYCLE (time units), gr_rt.c nudge"""
    x = (cycle * 16 + j) & 0xFFFFFFFF
    x = (x * 0x9E3779B1) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x85EBCA6B) & 0xFFFFFFFF
    x ^= x >> 13
    rnd = _s8(x >> 24)
    amp = tps * (TIME_A_TICK // 4) // DRIFT_MAX * drift
    q = amp * rnd
    return -((-q) // 128) if q < 0 else q // 128


def offset(g: Groove, pos: int, tps: int, d4: int, micro: int) -> int:
    """the step whose boundary is POS ticks after PLAY (global position: 0x42c5b9d0 x TPS + 0x42c5b9d4 + D4, D4 its
    ticks to come) -> its offset in time units (stock swing's place), clamped to no earlier than now"""
    L = g.length
    w = g.weights[:L]
    W = sum(w)
    c = L * tps
    n, q = divmod(pos, c)
    j, r = divmod(q, tps)
    cum = sum(w[:j])
    num = L * (cum * tps + w[j] * r) - q * W
    off = _muldiv(TIME_A_TICK, num, W)
    if g.drift:
        off += nudge(n, j, tps, g.drift)
    lo = -(d4 - 1) * TIME_A_TICK
    lo = max(lo, lo - micro)
    return max(off, lo)
