# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' grains into the voice's block (dnfw.sampler.hitsgrain's grains, after stretch.read wrote the head into OUT).

OUT's head times its share 1 - x (x0 at the block's first sample to x at the next block's, a line); then each grain playing, read with
one tap a sample (the whole frame under its place, at the head's rate), times x, its Hann window and the level make-up (1 / the square
root of the playing grains' windows' power at the block's first sample), a line from this block's first sample to the next block's.
OUT as stretch.read leaves it: a pair a sample (a mono sample's two words are added later; a stereo one's are its sides).
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import hitsmath as HM
from . import program as P
from . import stretch as ST
from .hitsgrain import GRAINS, POWER_FLOOR, get, put

N = 32                                          # samples a block


def _out(p: Prog, L, i: int, at: int = 0) -> None:
    p.iconst(12, L.fast + 4 * (ST.OUT_AT + at))
    p.seti(i, 12)


def head_share(p: Prog, L) -> None:
    """OUT times 1 - x, a line over the block. I1 the voice's words. Clobbers R0..R3, R9, R12, I0, I3"""
    get(p, 0, "x0")
    get(p, 1, "x")
    p.fconst(12, 1.0)
    p.fop(2, 12, "-", 0)                         # F2 the head's share now
    p.fop(9, 0, "-", 1)
    p.fconst(12, 1.0 / N)
    p.fop(9, 9, "*", 12)                         # F9 its step
    _out(p, L, 0)
    _out(p, L, 3)

    def one():
        p.ldpost(0, 0)
        p.ldpost(1, 0)
        p.fop(0, 0, "*", 2)
        p.fop(1, 1, "*", 2)
        p.stpost(3, 0)
        p.stpost(3, 1)
        p.fop(2, 2, "+", 9)
    p.loop_r(13, N, one, one=13)


def makeup(p: Prog) -> None:
    """mk = 1 / sqrt(the playing grains' windows' power, at least POWER_FLOOR). I1 the voice's words. Clobbers R0..R6, R12"""
    p.fconst(5, 0.0)
    get(p, 6, "ig")
    for k in range(GRAINS):
        def on(k=k):
            p.float0(1, 0)
            p.fop(1, 1, "*", 6)
            HM.window(p, 2, 1, 3)
            p.fop(2, 2, "*", 2)
            p.fop(5, 5, "+", 2)
        get(p, 0, f"gf{k}")
        p.ifz(0, "GE", on)
    p.fconst(12, POWER_FLOOR)
    p.fop(5, 5, "MAX", 12)
    HM.rsqrt(p, 0, 5, 1)
    put(p, "mk", 0)


# -- one grain's block ----------------------------------------------------------------------------------------------------------
def _frame(p: Prog, size_log: int) -> None:
    """R0 = the address of the frame under F4 (at most the last, R5), from the frames at R8. Clobbers R0"""
    p.trunc(0, 4)
    p.iop(0, 0, "MIN", 5)
    p.lsh(0, 0, size_log)
    p.iop(0, 8, "+", 0)


def _add(p: Prog, v: int, i: int) -> None:
    """OUT's word at Ii += Fv x the gain F2, Ii two words on. Clobbers R3"""
    p.fop(v, v, "*", 2)
    p.ldi(3, 0, i)
    p.fop(3, 3, "+", v)
    p.stpost(i, 3, step=2)


def _on(p: Prog) -> None:
    """the gain and the place a sample on"""
    p.fop(2, 2, "+", 9)
    p.fop(4, 4, "+", 10)


def _float(p: Prog) -> None:
    def one():
        _frame(p, 2)
        p.seti(4, 0)
        p.ldi(1, 0, 4)
        _add(p, 1, 3)
        _on(p)
    p.loop_r(13, N, one, one=13)


def _i16(p: Prog) -> None:
    p.iconst(11, -4)
    p.iconst(7, 2)
    p.iconst(6, 0)
    p.iconst(15, 0x10000)
    p.iconst(14, -31)

    def one():
        _frame(p, 1)
        p.iop(1, 0, "AND", 11)
        p.seti(4, 1)
        p.ldi(1, 0, 4)
        p.iop(0, 0, "AND", 7)
        p.lsh(0, 0, 3)
        p.iop(0, 6, "-", 0)                      # -16 for the upper half
        ST._lshift(p, 1, 0)
        p.mul_ssi(1, 1, 15)
        p.float_(1, 1, 14)
        _add(p, 1, 3)
        _on(p)
    p.loop_r(13, N, one, one=13)


def _stereo(p: Prog, L) -> None:
    p.iconst(15, 0x10000)
    p.iconst(14, -31)
    p.iconst(11, ST.TOP)
    _out(p, L, 0, 1)

    def one():
        _frame(p, 2)
        p.seti(4, 0)
        p.ldi(1, 0, 4)
        p.mul_ssi(6, 1, 15)
        p.float_(6, 6, 14)                       # the left side, the word's lower half
        p.iop(1, 1, "AND", 11)
        p.float_(1, 1, 14)
        _add(p, 6, 3)
        _add(p, 1, 0)
        _on(p)
    p.loop_r(13, N, one, one=13)


def _read(p: Prog, L) -> None:
    """the grain at F4 (frames), gain F2 stepping F9, into OUT; F4 a block on (the rate F10). Clobbers R0, R1, R3, R5..R8, R11,
    R13..R15, I0, I3, I4"""
    P.v(p, 5, "frames")
    p.iconst(12, -1)
    p.iop(5, 12, "+", 5)
    P.v(p, 8, "base")
    _out(p, L, 3)
    ST._by_format(p, L, lambda: _i16(p), lambda: _stereo(p, L), lambda: _float(p))


def grain(p: Prog, L, k: int) -> None:
    """grain K's block, when it plays; then it is a block on, and done after its window. I1 the voice's words. Clobbers R0..R15,
    I0, I3, I4"""
    K = ST.scratch(L)

    def on():
        get(p, 6, "ig")
        get(p, 7, "mk")
        p.float0(1, 0)
        p.fop(1, 1, "*", 6)
        HM.window(p, 2, 1, 3)
        get(p, 3, "x0")
        p.fop(2, 2, "*", 3)
        p.fop(2, 2, "*", 7)                      # F2 its gain now
        get(p, 0, f"gf{k}")
        p.iconst(12, N)
        p.iop(0, 12, "+", 0)
        p.float0(1, 0)
        p.fop(1, 1, "*", 6)
        p.fconst(12, 1.0)
        p.fop(1, 1, "MIN", 12)
        HM.window(p, 9, 1, 3)
        get(p, 3, "x")
        p.fop(9, 9, "*", 3)
        p.fop(9, 9, "*", 7)
        p.fop(9, 9, "-", 2)
        p.fconst(12, 1.0 / N)
        p.fop(9, 9, "*", 12)                     # F9 its step
        get(p, 4, f"gp{k}")
        p.ld(10, K["rate"])
        p.call("hg_read", lambda: _read(p, L))
        put(p, f"gp{k}", 4)
        get(p, 0, f"gf{k}")
        p.iconst(12, N)
        p.iop(0, 12, "+", 0)
        get(p, 1, "g")
        p.if_(0, "GE", 1, lambda: p.iconst(0, -1), kind="i")
        put(p, f"gf{k}", 0)
    get(p, 0, f"gf{k}")
    p.ifz(0, "GE", on)


def mix(p: Prog, L) -> None:
    """the head's share, the make-up, each grain (above)"""
    head_share(p, L)
    makeup(p)
    for k in range(GRAINS):
        grain(p, L, k)
