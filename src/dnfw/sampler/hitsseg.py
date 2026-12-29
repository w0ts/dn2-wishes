# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' table, its last step (F_HITS, dnfw.sampler.hitsfind's docstring): each hit's attack, its bands' peaks and the tonal
test (hitstab.attack, build, tonality), one stage of one hit a block; and `block`, the job's step a block.

The tonal test's r >= TONAL is decided as d |d| / (aa bb + TINY) >= TONAL^2 (d the lag's dot product, aa and bb the energies of the two
sides), which orders the lags as r does: no square root. aa and bb go down by two squares a lag (every 2nd lag)."""

from __future__ import annotations

from ..perc import machines as PM
from ..perc.dsl import Prog
from . import hitsbuild as HB
from . import hitsfind as HF
from . import hitstab as HT

QUADS_HEAD = HF.LOW // 4                        # the first LOW means, four a step


def _v(w: HB.Where) -> int:
    return w.job + 4 * HB.V_AT


def _dot(p: Prog) -> None:
    """F9 = the sum of DM(I0) x DM(I1), R14 x 4 words of each (R14 > 0; one word more of each is read). Clobbers R0, R4, R8, R12, R14,
    I0, I1"""
    p.fconst(8, 0.0)
    p.fconst(12, 0.0)
    p.ldpost(0, 0)
    p.ldpost(4, 1)

    def quad():
        for _ in range(4):
            p.par(("*", 8, 0, 4), ("+", 12, 8, 12), ("ld", 0, 0))
            p.ldpost(4, 1)
    p.loop_r(14, None, quad, one=14)
    p.fop(9, 8, "+", 12)


def _to_l1(p: Prog, w: HB.Where) -> None:
    """the means (and their zeros) into the voice's L1 scratch, for this block's dot products (their area may be DDR). Clobbers R0, R12,
    I0, I3"""
    p.iconst(12, _v(w))
    p.seti(0, 12)
    p.iconst(12, w.fast)
    p.seti(3, 12)
    p.loop_r(12, HB.V_WORDS // 4, lambda: [f() for _ in range(4) for f in (lambda: p.ldpost(0, 0), lambda: p.stpost(3, 0))])


def _dot_lag(p: Prog, w: HB.Where, lag: int) -> None:
    """F9 = the means' dot product with themselves LAG (a register) on: (nv - lag) rounded up to 4 (the zeros after them), from their
    copy in L1 (_to_l1). Clobbers R0, R4, R8, R10..R14, I0, I1"""
    p.ld(10, w.j("nv"))
    p.iop(10, 10, "-", lag)
    p.iconst(12, 3)
    p.iop(10, 10, "+", 12)
    p.lsh(14, 10, -2)
    p.iconst(12, w.fast)
    p.seti(0, 12)
    p.lsh(11, lag, 2)
    p.iop(12, 12, "+", 11)
    p.seti(1, 12)
    p.call("hb_dot", lambda: _dot(p))


def _rs(p: Prog, aa: int, bb: int) -> None:
    """F1 = d |d| / (aa bb + TINY), d in F9. Clobbers R1..R5, R12"""
    p.fabs_(2, 9)
    p.fop(2, 2, "*", 9)
    p.fop(3, aa, "*", bb)
    p.fconst(12, HB.TINY)
    p.fop(3, 3, "+", 12)
    PM._recip_inline(p, 4, 3, 5)
    p.fop(1, 2, "*", 4)


def _vsq(p: Prog, w: HB.Where, d: int, idx: int, t: int) -> None:
    """Fd = the square of the mean IDX (a register). Clobbers R12, Rt, I0"""
    p.iconst(t, _v(w))
    p.lsh(12, idx, 2)
    p.iop(12, 12, "+", t)
    p.seti(0, 12)
    p.ldi(d, 0, 0)
    p.fop(d, d, "*", d)


def _hit(p: Prog, w: HB.Where, d: int) -> None:
    """Rd = the hit SEG's address. Clobbers R12"""
    p.ld(d, w.j("seg"))
    HF._hit_addr(p, w, d, d)


# -- stage 0: the attack and the peaks ---------------------------------------------------------------------------------------------
def _bounds(p: Prog, w: HB.Where) -> None:
    """hstart, hend (the next hit's start, or the frames), ha (the first millisecond). Clobbers R0, R1, R8..R15, I1"""
    _hit(p, w, 10)
    p.seti(1, 10)
    p.ldi(8, 0, 1)
    p.st(w.j("hstart"), 8)
    p.ld(14, w.j("frames"))
    p.st(w.j("hend"), 14)
    p.ld(9, w.j("seg"))
    p.ld(11, w.j("nh"))
    p.iconst(12, 1)
    p.iop(11, 11, "-", 12)
    p.if_(9, "LT", 11, lambda: (p.ldi(14, HT.HIT_WORDS, 1), p.st(w.j("hend"), 14)), kind="i")
    HB.divide(p, 15, 8, HT.MS)
    p.st(w.j("ha"), 15)


def _ms_after(p: Prog, w: HB.Where, d: int, frames: int) -> None:
    """Rd = min(nms, (hstart + FRAMES) // MS). Clobbers R0, R1, R8, R12, R13"""
    p.ld(8, w.j("hstart"))
    p.iconst(12, frames)
    p.iop(8, 8, "+", 12)
    HB.divide(p, d, 8, HT.MS)
    p.ld(12, w.j("nms"))
    p.iop(d, d, "MIN", 12)


def _finder_at(p: Prog, w: HB.Where, ms: int) -> None:
    """I0 = the finder word of millisecond MS (a register). Clobbers R11, R12"""
    HF._fbase(p, w, 11)
    p.lsh(12, ms, 2)
    p.iop(11, 11, "+", 12)
    p.seti(0, 11)


def _attack(p: Prog, w: HB.Where) -> None:
    """hatt: until the 5 ms level falls DROP_U under its loudest in the first ATTACK_MIN, within ATTACK_MIN .. ATTACK_MAX and half the
    hit. Clobbers R0..R2, R8..R15, I0"""
    _ms_after(p, w, 14, HT.ATTACK_MAX)
    p.iconst(12, 1)
    p.iop(14, 14, "+", 12)                       # b: (hstart + ATTACK_MAX) // MS + 1, at most nms (the + 1 first: hitstab's order)
    p.ld(12, w.j("nms"))
    p.iop(14, 14, "MIN", 12)
    p.ld(15, w.j("ha"))
    p.iconst(12, HT.ATTACK_MIN // HT.MS)
    p.iop(9, 15, "+", 12)
    p.iop(9, 9, "MIN", 14)
    p.iop(9, 9, "-", 15)                         # the first ATTACK_MIN's milliseconds (at least 1)
    _finder_at(p, w, 15)
    p.iconst(13, -1)
    p.iconst(14, 0)
    p.iconst(15, 0)

    def loudest():
        p.ldpost(1, 0)
        p.lsh(1, 1, -24)
        p.if_(1, "GT", 13, lambda: (p.ipass(13, 1), p.ipass(14, 15)), kind="i")
        p.iconst(10, 1)
        p.iop(15, 15, "+", 10)
    p.loop_r(9, None, loudest, one=9)
    p.st(w.j("lag"), 14)                         # (the loudest's offset, for a moment)
    p.iconst(12, HT.DROP_U)
    p.iop(13, 13, "-", 12)
    p.st(w.j("best"), 13)                        # (and the level under it that ends the attack)
    # its fall: from the loudest to b
    _ms_after(p, w, 14, HT.ATTACK_MAX)
    p.iconst(12, 1)
    p.iop(14, 14, "+", 12)
    p.ld(12, w.j("nms"))
    p.iop(14, 14, "MIN", 12)
    p.ld(15, w.j("ha"))
    p.ld(8, w.j("lag"))
    p.iop(15, 15, "+", 8)                        # the loudest's millisecond
    p.iop(9, 14, "-", 15)                        # its count, at least 1
    _finder_at(p, w, 15)
    p.ld(15, w.j("lag"))
    p.ld(13, w.j("best"))
    p.iconst(14, HT.MS)
    p.iconst(10, 0)
    p.iconst(11, HT.ATTACK_MAX)

    def fall():
        p.ldpost(1, 0)
        p.lsh(1, 1, -24)
        p.ifz(10, "EQ", lambda: p.if_(1, "LT", 13, lambda: (p.iconst(10, 1), p.mul_ssi(11, 15, 14)), kind="i"))
        p.iconst(2, 1)
        p.iop(15, 15, "+", 2)
    p.loop_r(9, None, fall, one=9)
    p.iconst(12, HT.ATTACK_MIN)
    p.iop(11, 11, "MAX", 12)
    p.iconst(12, HT.ATTACK_MAX)
    p.iop(11, 11, "MIN", 12)
    p.ld(8, w.j("hend"))
    p.ld(9, w.j("hstart"))
    p.iop(8, 8, "-", 9)
    p.lsh(8, 8, -1)
    p.iop(11, 11, "MIN", 8)
    p.st(w.j("hatt"), 11)


def _peaks(p: Prog, w: HB.Where) -> None:
    """the hit's word 1 (its attack) and word 2 (its bands' loudest 20 ms levels over its first PEAK_FRAMES). Clobbers R0..R2, R8..R15,
    I0, I1"""
    _ms_after(p, w, 14, HT.PEAK_FRAMES)
    p.ld(15, w.j("ha"))
    p.iop(9, 14, "-", 15)                        # at least 1
    p.ld(11, w.j("table"))
    p.iconst(12, 4 * HB.HEADER)
    p.iop(11, 11, "+", 12)
    p.lsh(12, 15, 2)
    p.iop(11, 11, "+", 12)
    p.seti(0, 11)
    p.iconst(10, (1 << HT.LEVEL_BITS) - 1)
    for d in (13, 14, 15):
        p.iconst(d, 0)

    def row():
        p.ldpost(1, 0)
        for c, d in enumerate((13, 14, 15)):
            p.lsh(2, 1, -HT.LEVEL_BITS * c)
            p.iop(2, 2, "AND", 10)
            p.iop(d, d, "MAX", 2)
    p.loop_r(9, None, row, one=9)
    p.lsh(14, 14, HT.LEVEL_BITS)
    p.lsh(15, 15, 2 * HT.LEVEL_BITS)
    p.iop(13, 13, "OR", 14)
    p.iop(13, 13, "OR", 15)
    _hit(p, w, 10)
    p.seti(1, 10)
    p.sti(2, 1, 13)
    p.ld(0, w.j("hatt"))
    p.sti(1, 1, 0)


def _tonal_setup(p: Prog, w: HB.Where) -> None:
    """the tonal test's frames (from the attack's end, at most TONAL_FRAMES) and lags: stage 1, or no test (not tonal: the next hit)"""
    p.ld(8, w.j("hstart"))
    p.ld(9, w.j("hatt"))
    p.iop(8, 8, "+", 9)
    p.st(w.j("pos"), 8)
    p.iconst(12, HT.TONAL_FRAMES)
    p.iop(9, 8, "+", 12)
    p.ld(10, w.j("hend"))
    p.iop(9, 9, "MIN", 10)
    p.st(w.j("tend"), 9)
    p.iop(10, 9, "-", 8)
    p.lsh(10, 10, -2)
    p.st(w.j("nv"), 10)
    p.lsh(11, 10, -1)
    p.iconst(12, HF.HIGH)
    p.iop(11, 11, "MIN", 12)
    p.st(w.j("top"), 11)
    p.iconst(12, HF.LOW)

    def go():
        p.iconst(0, 0)
        p.st(w.j("lag"), 0)
        p.iconst(0, 1)
        p.st(w.j("stage"), 0)
    p.if_(11, "GT", 12, go, lambda: HF._bump(p, w, "seg"), kind="i")


def _head(p: Prog, w: HB.Where) -> None:
    _bounds(p, w)
    _attack(p, w)
    _peaks(p, w)
    _tonal_setup(p, w)


# -- stage 1: the means; stage 2: their mean off, the energies at the first lag ------------------------------------------------------
def _means(p: Prog, w: HB.Where) -> None:
    def chunk():
        p.ld(8, w.j("pos"))
        p.ld(9, w.j("tend"))
        p.iop(15, 9, "-", 8)
        p.iconst(12, HB.CHUNK)
        p.iop(15, 15, "MIN", 12)
        HB.frames_in(p, w)
        p.iconst(12, w.l1(HB.M_AT))
        p.seti(0, 12)
        p.ld(8, w.j("lag"))
        p.lsh(9, 8, 2)
        p.iconst(12, _v(w))
        p.iop(12, 12, "+", 9)
        p.seti(3, 12)
        p.fconst(5, 1.0 / HT.TONAL_MEAN)

        def one():
            p.ldpost(0, 0)
            for _ in range(HT.TONAL_MEAN - 1):
                p.ldpost(1, 0)
                p.fop(0, 0, "+", 1)
            p.fop(0, 0, "*", 5)
            p.stpost(3, 0)
        p.loop_r(12, HB.CHUNK // HT.TONAL_MEAN, one)
        HF._bump(p, w, "lag", HB.CHUNK // HT.TONAL_MEAN)
        HF._bump(p, w, "pos", HB.CHUNK)

    def guarded():
        p.ld(8, w.j("pos"))
        p.ld(9, w.j("tend"))
        p.if_(8, "LT", 9, chunk, kind="i")
    p.loop(w.j("jloop"), HF.TONAL_CHUNKS, guarded)
    p.ld(8, w.j("pos"))
    p.ld(9, w.j("tend"))
    p.if_(8, "GE", 9, lambda: (p.iconst(0, 2), p.st(w.j("stage"), 0)), kind="i")


def _prep(p: Prog, w: HB.Where) -> None:
    p.iconst(12, _v(w))
    p.seti(0, 12)
    p.fconst(9, 0.0)
    p.ld(13, w.j("nv"))
    p.loop_r(13, None, lambda: (p.ldpost(1, 0), p.fop(9, 9, "+", 1)), one=13)
    p.ld(8, w.j("nv"))
    p.float0(1, 8)
    PM._recip_inline(p, 2, 1, 3)
    p.fop(9, 9, "*", 2)                          # their mean
    p.iconst(12, _v(w))
    p.seti(0, 12)
    p.seti(3, 12)
    p.ld(13, w.j("nv"))
    p.loop_r(13, None, lambda: (p.ldpost(1, 0), p.fop(1, 1, "-", 9), p.stpost(3, 1)), one=13)
    p.fconst(1, 0.0)
    p.loop_r(13, HB.V_WORDS - HT.TONAL_FRAMES // HT.TONAL_MEAN, lambda: p.stpost(3, 1), one=13)
    # E, then the first LOW and the last LOW means' energies
    p.ld(10, w.j("nv"))
    p.iconst(12, 3)
    p.iop(10, 10, "+", 12)
    p.lsh(14, 10, -2)
    p.iconst(12, _v(w))
    p.seti(0, 12)
    p.seti(1, 12)
    p.call("hb_dot", lambda: _dot(p))
    p.st(w.j("aa"), 9)
    p.st(w.j("bb"), 9)
    p.iconst(14, QUADS_HEAD)
    p.iconst(12, _v(w))
    p.seti(0, 12)
    p.seti(1, 12)
    p.call("hb_dot", lambda: _dot(p))
    p.ld(11, w.j("bb"))
    p.fop(11, 11, "-", 9)
    p.st(w.j("bb"), 11)
    p.ld(10, w.j("nv"))
    p.iconst(12, HF.LOW)
    p.iop(10, 10, "-", 12)
    p.lsh(10, 10, 2)
    p.iconst(12, _v(w))
    p.iop(12, 12, "+", 10)
    p.seti(0, 12)
    p.seti(1, 12)
    p.iconst(14, QUADS_HEAD)
    p.call("hb_dot", lambda: _dot(p))
    p.ld(10, w.j("aa"))
    p.fop(10, 10, "-", 9)
    p.st(w.j("aa"), 10)
    p.iconst(0, HF.LOW)
    p.st(w.j("lag"), 0)
    p.fconst(0, HF.WORST)
    p.st(w.j("best"), 0)
    p.iconst(0, 3)
    p.st(w.j("stage"), 0)


# -- stage 3: the lags; stage 4: beside the best, the verdict ---------------------------------------------------------------------
def _one_lag(p: Prog, w: HB.Where) -> None:
    p.ld(9, w.j("lag"))
    _dot_lag(p, w, 9)
    p.ld(10, w.j("aa"))
    p.ld(11, w.j("bb"))
    _rs(p, 10, 11)
    p.ld(6, w.j("best"))

    def better():
        p.st(w.j("best"), 1)
        p.ld(8, w.j("lag"))
        p.st(w.j("blag"), 8)
        p.st(w.j("baa"), 10)
        p.st(w.j("bbb"), 11)
    p.if_(1, "GE", 6, better)
    # the next lag's energies: aa less v[nv - lag - 1], v[nv - lag - 2]; bb less v[lag], v[lag + 1]
    p.ld(8, w.j("nv"))
    p.ld(9, w.j("lag"))
    p.iop(13, 8, "-", 9)
    p.iconst(12, 1)
    p.iop(13, 13, "-", 12)                         # nv - lag - 1, then nv - lag - 2
    for side, way in (("aa", "-"), ("bb", "+")):
        if side == "bb":
            p.ld(13, w.j("lag"))                  # lag, then lag + 1
        _vsq(p, w, 2, 13, 14)
        p.iconst(12, 1)
        p.iop(13, 13, way, 12)
        _vsq(p, w, 3, 13, 14)
        p.ld(10, w.j(side))
        p.fop(10, 10, "-", 2)
        p.fop(10, 10, "-", 3)
        p.st(w.j(side), 10)
    HF._bump(p, w, "lag", 2 * HF.STEP)


def _lags(p: Prog, w: HB.Where) -> None:
    _to_l1(p, w)

    def guarded():
        p.ld(8, w.j("lag"))
        p.ld(9, w.j("top"))
        p.if_(8, "LT", 9, lambda: _one_lag(p, w), kind="i")
    p.loop(w.j("jloop"), HF.LAGS_PER, guarded)
    p.ld(8, w.j("lag"))
    p.ld(9, w.j("top"))
    p.if_(8, "GE", 9, lambda: (p.iconst(0, 4), p.st(w.j("stage"), 0)), kind="i")


def _beside(p: Prog, w: HB.Where, sign: int) -> None:
    """the lag beside the best (SIGN -1 or 1): its energies from the best's, its r, the best of both"""
    p.ld(8, w.j("nv"))
    p.ld(9, w.j("blag"))
    p.iop(13, 8, "-", 9)                         # aa: + v[nv - k] (k - 1), - v[nv - k - 1] (k + 1)
    if sign > 0:
        p.iconst(12, 1)
        p.iop(13, 13, "-", 12)
    _vsq(p, w, 2, 13, 14)
    p.ld(10, w.j("baa"))
    p.fop(10, 10, "+" if sign < 0 else "-", 2)
    p.ld(13, w.j("blag"))                        # bb: + v[k - 1] (k - 1), - v[k] (k + 1)
    if sign < 0:
        p.iconst(12, 1)
        p.iop(13, 13, "-", 12)
    _vsq(p, w, 2, 13, 14)
    p.ld(11, w.j("bbb"))
    p.fop(11, 11, "+" if sign < 0 else "-", 2)
    p.st(w.j("aa"), 10)
    p.st(w.j("bb"), 11)
    p.ld(9, w.j("blag"))
    p.iconst(12, 1)
    p.iop(9, 9, "+" if sign > 0 else "-", 12)
    _dot_lag(p, w, 9)
    p.ld(10, w.j("aa"))
    p.ld(11, w.j("bb"))
    _rs(p, 10, 11)
    p.ld(6, w.j("best"))
    p.fop(6, 6, "MAX", 1)
    p.st(w.j("best"), 6)


def _verdict(p: Prog, w: HB.Where) -> None:
    _to_l1(p, w)
    p.ld(8, w.j("blag"))
    p.iconst(9, HF.LOW + HF.STEP)
    p.if_(8, "GE", 9, lambda: _beside(p, w, -1), kind="i")
    p.ld(8, w.j("blag"))
    p.iconst(12, HF.STEP)
    p.iop(8, 8, "+", 12)
    p.ld(9, w.j("top"))
    p.if_(8, "LT", 9, lambda: _beside(p, w, 1), kind="i")
    p.ld(1, w.j("best"))
    p.fconst(2, HT.TONAL * HT.TONAL)

    def tonal():
        _hit(p, w, 10)
        p.seti(1, 10)
        p.ldi(0, 1, 1)
        p.iconst(12, -0x80000000)
        p.iop(0, 0, "OR", 12)
        p.sti(1, 1, 0)
    p.if_(1, "GE", 2, tonal)
    p.iconst(0, 0)
    p.st(w.j("stage"), 0)
    HF._bump(p, w, "seg")


def hits_step(p: Prog, w: HB.Where) -> None:
    """state F_HITS: the stage of the hit SEG; after the last hit, F_READY"""
    p.ld(8, w.j("seg"))
    p.ld(9, w.j("nh"))

    def stage():
        p.ld(0, w.j("stage"))
        steps = (_head, _means, _prep, _lags, _verdict)

        def pick(k: int):
            if k == len(steps) - 1:
                return steps[k](p, w)
            p.iconst(12, k)
            p.if_(0, "EQ", 12, lambda: steps[k](p, w), lambda: pick(k + 1), kind="i")
        pick(0)
    p.if_(8, "LT", 9, stage, lambda: (p.iconst(0, HB.F_READY), p.st(w.j("state"), 0)), kind="i")


def block(p: Prog, w: HB.Where) -> None:
    """the job's step this block (nothing when it is idle or ready)"""
    p.ld(0, w.j("state"))
    p.iconst(12, HB.F_FILTER)

    def rest():
        p.iconst(12, HB.F_FIND)

        def later():
            p.iconst(12, HB.F_HITS)
            p.if_(0, "EQ", 12, lambda: hits_step(p, w), kind="i")
        p.if_(0, "EQ", 12, lambda: HF.find_step(p, w), later, kind="i")
    p.if_(0, "EQ", 12, lambda: HB.filter_step(p, w), rest, kind="i")
