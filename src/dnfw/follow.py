# SPDX-License-Identifier: AGPL-3.0-or-later
"""The envelope followers (2.2.0, docs/design/modulation/followers.md), as csrc/follow/fol.c does them, in integers.

Two a sound, matrix sources FOL1 / FOL2 (source bytes 5 and 6), heard at the matrix's rate (one step a frame). A
follower's source SRC is one of the shared source selector's choices (dnfw.srcsel CHOICES), CUST a mask of its 22 taps.
The levels come in the DSP's levels packet (dnfw.sampler.machines LV_CH units, 1.0 = 0x4000, each channel's peak since
the last packet); each follower's level is the largest of its taps'. Each frame the follower moves toward it (ATK when
it rises, DEC when it falls; a one-pole, Q16 steps), THR is taken off it, and the result (1.31, 0..full scale) is the
source a route reads, as ENV1's level (no attenuverter). A re-implementation from Overtone 2.3's README description only.

The sound keeps them in its wishes record, tag TAG: version 1, then SRC ATK DEC THR M0 M1 M2 for FOL1 and FOL2 (M: CUST's
22-bit mask, low byte first). No field: both OFF.
"""
from __future__ import annotations

import dataclasses

from . import srcsel

TAG = 0x001D
VERSION = 1
EACH = 7
FIELD = 1 + 2 * EACH
N = 2
CHOICES = srcsel.CHOICES
TAPS = len(srcsel.TAPS)
CUST = srcsel.CUST
MASK = srcsel.CUST_MASK
KNOB_MAX = 127
SOURCE_BYTES = (5, 6)                   # the matrix's FOL1, FOL2
C12 = tuple(round(65536 * 2 ** (-i / 12)) for i in range(12))


def coef(knob: int) -> int:
    """a knob 0..127 -> the one-pole's step (Q16): fol.c fol_coef"""
    knob = min(knob, KNOB_MAX)
    return C12[knob % 12] >> (knob // 12)


@dataclasses.dataclass(frozen=True)
class Follower:
    src: int = 0                        # CHOICES' index
    atk: int = 0
    dec: int = 0
    thr: int = 0
    cust: int = 0                       # CUST's taps (bits 0..21)


def mask_of(f: Follower) -> int:
    """SRC (and CUST's mask) -> the taps' mask (fol.c fol_mask_of)"""
    if not 0 < f.src < len(CHOICES):
        return 0
    if f.src == CUST:
        return f.cust & MASK
    return 1 << (f.src - 1 if f.src < CUST else f.src - 2)


def encode(f1: Follower, f2: Follower) -> bytes:
    def one(f: Follower) -> bytes:
        return bytes([f.src, f.atk, f.dec, f.thr, f.cust & 0xFF, f.cust >> 8 & 0xFF, f.cust >> 16 & 0xFF])
    return bytes([VERSION]) + one(f1) + one(f2)


def decode(v: bytes) -> tuple[Follower, Follower]:
    """a field -> both followers as fol.c fol_poll reads them (anything it does not play: OFF / 0)"""
    if len(v) != FIELD or v[0] != VERSION:
        return Follower(), Follower()

    def one(f: bytes) -> Follower:
        def k(x: int) -> int:
            return x if x <= KNOB_MAX else 0
        return Follower(f[0] if f[0] < len(CHOICES) else 0, k(f[1]), k(f[2]), k(f[3]), f[4] | f[5] << 8 | f[6] << 16)
    return one(v[1:1 + EACH]), one(v[1 + EACH:1 + 2 * EACH])


def taps_of(units: list[int]) -> list[int]:
    """a levels packet's units (LV_CH, 1.0 = 0x4000) -> the 22 taps, 0..0x7FFF (fol.c fol_lvl_in): T1..T16 the tracks'
    channels, MAIN the larger of the analog outputs and Overbridge / USB main, IN the input, USB none (0), CHO / DEL /
    REV the send returns (units 18, 16, 17)"""
    def one(x: int) -> int:
        return 0x7FFF if x >= 0x4000 else x << 1
    main = max(units[19], units[20], units[22], units[23])
    return ([one(units[k]) for k in range(16)] + [one(main), one(units[21]), 0]
            + [one(units[18]), one(units[16]), one(units[17])])


def level_of(f: Follower, taps: list[int]) -> int:
    """the follower's level: the largest of its taps' (0 OFF), << 16"""
    m = mask_of(f)
    return max((taps[k] for k in range(TAPS) if m >> k & 1), default=0) << 16


def _s32(x: int) -> int:
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def step(f: Follower, y: int, x: int) -> tuple[int, int]:
    """one frame of follower F from level Y (s32) toward X (level_of) -> (the new level, the source's value)"""
    d = x - y
    c = coef(f.atk if d >= 0 else f.dec)
    y = _s32(y + ((d * c) >> 16))      # floor(d c / 65536), as fol.c splits it
    thr = f.thr << 24
    return y, (y - thr if y > thr else 0)
