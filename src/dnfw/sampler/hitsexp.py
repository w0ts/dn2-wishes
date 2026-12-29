# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' expander (scripts/stretch_hits_model.py expand(), docs/design/sampling/stretch-capicola.md section 15).

A HITS voice's block (OUT, after dnfw.sampler.hitsmix) in three bands, split as the table's levels were (hitstab.EXP_HZ: an order-2
low-pass at 200 Hz and high-pass at 2,500, the middle what they leave), each band times its gain: RATIO dB down for every dB the
source's 20 ms level at the grid's place is under the hit's peak in that band (DEPTH_DB at most), set once a block and moved to
sample by sample. Only in a
slowed tail (the grid past the attack); anywhere else the gains are 1, 1, 1 and OUT stays what it was. A mono sample's two words are
added first (the second becomes 0); a stereo one's sides each have their filters.
"""

from __future__ import annotations

import math

from ..perc.dsl import Prog, f32
from . import hitsbuild as HB
from . import hitsmath as HM
from . import hitstab as HT
from . import machines as SM
from . import program as P
from . import stretch as ST
from .hitsgrain import get, grid, put

RATIO, DEPTH_DB = 0.3, -80.0
N = 32
PER_UNIT = RATIO * HT.STEP_DB / 20.0 * math.log2(10.0)     # log2 of a gain, a level unit under the peak
DEEPEST = round(DEPTH_DB / HT.STEP_DB)                      # -640 units
LO_AT, HI_AT = ST.TAPS_AT, ST.TAPS_AT + N                   # L1: a side's low and high bands (stretch.read is done with its taps)


def coefs(hz: float, high: bool) -> tuple[float, float, float]:
    """b0 (b2 = b0, b1 = +-2 b0), a1, a2 of hitstab.biquad's order-2 Butterworth at HZ (as f32)"""
    w = 2.0 * math.pi * hz / HT.FS
    c, a = math.cos(w), math.sin(w) / (2.0 * HT.BUTTER2[0])
    b0 = ((1 + c) / 2 if high else (1 - c) / 2) / (1 + a)
    return f32(b0), f32(-2 * c / (1 + a)), f32((1 - a) / (1 + a))


LOW, HIGH = coefs(HT.EXP_HZ[0], False), coefs(HT.EXP_HZ[1], True)


def gains(p: Prog, L) -> None:
    """gm, gl = g low - gm, gh = g high - gm for this block. I1 the voice's words. Clobbers R0..R11, R12"""
    K = ST.scratch(L)
    p.iconst(7, 1)
    p.ld(0, K["t"])
    p.ld(1, K["rate"])
    p.if_(0, "GE", 1, lambda: p.iconst(7, 0))
    grid(p, 9)
    get(p, 2, "ts")
    p.if_(9, "LT", 2, lambda: p.iconst(7, 0), kind="i")
    for w in ("gl", "gm", "gh"):                # (the last block's, which this block's samples move from)
        get(p, 0, w)
        put(p, "p" + w, 0)
    for w in ("gl", "gm", "gh"):
        p.fconst(0, 1.0)
        put(p, w, 0)

    def on():
        get(p, 11, "tab")
        p.seti(0, 11)
        p.ldi(3, 2, 0)                           # its milliseconds
        p.float0(0, 9)
        p.fconst(12, 1.0 / HT.MS)
        p.fop(0, 0, "*", 12)
        p.trunc(0, 0)
        p.iconst(12, -1)
        p.iop(3, 12, "+", 3)
        p.iop(0, 0, "MIN", 3)
        p.lsh(0, 0, 2)
        p.iop(0, 11, "+", 0)
        p.iconst(12, 4 * HB.HEADER)
        p.iop(0, 12, "+", 0)
        p.seti(0, 0)
        p.ldi(4, 0, 0)                           # the levels there
        get(p, 5, "pk")
        for b, w in enumerate(("gl", "gm", "gh")):
            p.lsh(0, 4, -HT.LEVEL_BITS * b)
            p.lsh(1, 5, -HT.LEVEL_BITS * b)
            p.iconst(12, (1 << HT.LEVEL_BITS) - 1)
            p.iop(0, 0, "AND", 12)
            p.iop(1, 1, "AND", 12)
            p.iop(0, 0, "-", 1)
            p.iconst(12, 0)
            p.iop(0, 0, "MIN", 12)
            p.iconst(12, DEEPEST)
            p.iop(0, 0, "MAX", 12)
            p.float0(0, 0)
            p.fconst(12, PER_UNIT)
            p.fop(0, 0, "*", 12)
            HM.exp2(p, 6, 0, 1, 2)
            put(p, w, 6)
    p.ifz(7, "NE", on)
    get(p, 0, "gl")
    get(p, 1, "gm")
    get(p, 2, "gh")
    p.fop(0, 0, "-", 1)
    p.fop(2, 2, "-", 1)
    put(p, "gl", 0)
    put(p, "gh", 2)


def _at(p: Prog, i: int, addr: int) -> None:
    p.iconst(12, addr)
    p.seti(i, 12)


def _bands(p: Prog, L, side: int, mono: bool) -> None:
    """a side's low and high bands to LO_AT, HI_AT (its filters' states in the voice's words); a mono block's pairs added first"""
    names = ("lz1", "lz2", "hz1", "hz2") if side == 0 else ("rlz1", "rlz2", "rhz1", "rhz2")
    for d, w in zip((3, 4, 5, 6), names, strict=True):
        get(p, d, w)
    _at(p, 0, L.fast + 4 * (ST.OUT_AT + side))
    _at(p, 3, L.fast + 4 * LO_AT)
    _at(p, 4, L.fast + 4 * HI_AT)
    for d, v in zip((7, 8, 9, 10, 11, 13), LOW + HIGH, strict=True):
        p.fconst(d, v)

    def one():
        if mono:
            p.ldi(0, 0, 0)
            p.ldi(1, 1, 0)
            p.fop(0, 0, "+", 1)
            p.sti(0, 0, 0)
            p.iconst(1, 0)
            p.sti(1, 0, 1)
            p.ldpost(1, 0, step=2)
        else:
            p.ldpost(0, 0, step=2)
        p.fop(1, 7, "*", 0)                      # the low band
        p.fop(2, 1, "+", 3)
        p.fop(14, 1, "+", 1)
        p.fop(15, 8, "*", 2)
        p.fop(14, 14, "-", 15)
        p.fop(3, 14, "+", 4)
        p.fop(15, 9, "*", 2)
        p.fop(4, 1, "-", 15)
        p.stpost(3, 2)
        p.fop(1, 10, "*", 0)                     # the high band
        p.fop(2, 1, "+", 5)
        p.fop(14, 1, "+", 1)
        p.fop(15, 11, "*", 2)
        p.fop(14, 6, "-", 14)
        p.fop(5, 14, "-", 15)
        p.fop(15, 13, "*", 2)
        p.fop(6, 1, "-", 15)
        p.stpost(4, 2)
    p.loop_r(12, N, one, one=12)
    for d, w in zip((3, 4, 5, 6), names, strict=True):
        put(p, w, d)


def _sum(p: Prog, L, side: int) -> None:
    """a side's OUT = gm x OUT + gl x low + gh x high, each gain moving from the last block's to this one's sample by sample"""
    for g, d, inc in (("gm", 5, 8), ("gl", 6, 9), ("gh", 7, 10)):
        get(p, d, "p" + g)
        get(p, inc, g)
        p.fop(inc, inc, "-", d)
        p.fconst(12, 1.0 / N)
        p.fop(inc, inc, "*", 12)
    _at(p, 0, L.fast + 4 * (ST.OUT_AT + side))
    _at(p, 3, L.fast + 4 * LO_AT)
    _at(p, 4, L.fast + 4 * HI_AT)

    def one():
        p.fop(5, 5, "+", 8)
        p.fop(6, 6, "+", 9)
        p.fop(7, 7, "+", 10)
        p.ldi(0, 0, 0)
        p.ldpost(1, 3)
        p.ldpost(2, 4)
        p.fop(0, 0, "*", 5)
        p.fop(1, 1, "*", 6)
        p.fop(2, 2, "*", 7)
        p.fop(0, 0, "+", 1)
        p.fop(0, 0, "+", 2)
        p.stpost(0, 0, step=2)
    p.loop_r(13, N, one, one=13)


def expand(p: Prog, L) -> None:
    """the block's bands and their gains (above). I1 the voice's words. Clobbers R0..R15, I0, I3, I4"""
    gains(p, L)

    def mono():
        _bands(p, L, 0, True)
        _sum(p, L, 0)

    def stereo():
        for side in (0, 1):
            _bands(p, L, side, False)
            _sum(p, L, side)
    if not L.right:
        mono()
        return
    P.v(p, 0, "fmt")
    p.iconst(12, SM.FMT_I16S)
    p.if_(0, "EQ", 12, stereo, mono, kind="i")
