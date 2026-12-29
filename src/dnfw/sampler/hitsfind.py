# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' table, the steps after the filter (dnfw.sampler.hitsbuild): the finder (F_FIND) and the hits (F_HITS), then F_READY.

FIND, FIND_PER milliseconds a block: the peak rule's candidates and each finder band's rule (hitstab.find_hits) offer hits in time order;
one is kept MIN_GAP after the last kept, and stored (its start PRE frames before it) when that start is past JOIN. The first hit starts
at frame 0.
HITS, one stage of one hit a block: 0 its attack and its bands' peaks; 1 the tonal test's means of 4 frames (TONAL_CHUNKS chunks a
block); 2 their mean taken off, their energies; 3 the lags, LAGS_PER a block (every 2nd); 4 the two beside the best, and the verdict.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import hitsbuild as HB
from . import hitstab as HT

FIND_PER = 80                                  # milliseconds a block
TONAL_CHUNKS = 16                               # frame chunks a block (HB.CHUNK frames each)
LAGS_PER = 5                                    # lags a block
BEFORE = HT.BEFORE_MS + HT.GAP_MS               # the first millisecond a band's rule looks at (its 30 ms before end 5 ms before it)
LOW, HIGH, STEP = HT.TONAL_LAGS
NONE = -0x40000000                              # the last kept hit before there is one
WORST = -1e30


def _fbase(p: Prog, w: HB.Where, d: int) -> None:
    """Rd = the finder words' address (the table's, after its level words). Clobbers R12"""
    p.ld(d, w.j("table"))
    p.ld(12, w.j("nms"))
    p.lsh(12, 12, 2)
    p.iop(d, d, "+", 12)
    p.iconst(12, 4 * HB.HEADER)
    p.iop(d, d, "+", 12)


def _word_at(p: Prog, d: int, base: int, k: int) -> None:
    """Rd = the word K (a register) after the address in BASE. Clobbers R12, I0"""
    p.lsh(12, k, 2)
    p.iop(12, 12, "+", base)
    p.seti(0, 12)
    p.ldi(d, 0, 0)


def _byte(p: Prog, d: int, word: int, c: int) -> None:
    """Rd = byte C of WORD. Clobbers R12"""
    p.lsh(d, word, -8 * c)
    if c < 3:
        p.iconst(12, 0xFF)
        p.iop(d, d, "AND", 12)


def _bump(p: Prog, w: HB.Where, name: str, by: int = 1) -> None:
    """the job's word NAME, BY more. Clobbers R8, R12"""
    p.ld(8, w.j(name))
    p.iconst(12, by)
    p.iop(8, 8, "+", 12)
    p.st(w.j(name), 8)


def _hit_addr(p: Prog, w: HB.Where, d: int, k: int) -> None:
    """Rd = hit K's (a register) address. Clobbers R12"""
    p.lsh(12, k, 4)
    p.ld(d, w.j("hits_at"))
    p.iop(d, d, "+", 12)


# -- the finder ------------------------------------------------------------------------------------------------------------------
def _offer(p: Prog, w: HB.Where) -> None:
    """the hit at frame R8: kept MIN_GAP after the last kept, stored when its start is past JOIN. Clobbers R9..R11, R13, R14, I0"""
    p.ld(9, w.j("lasthit"))
    p.iop(10, 8, "-", 9)
    p.iconst(11, HT.MIN_GAP)

    def keep():
        p.st(w.j("lasthit"), 8)
        p.iconst(11, HT.PRE + HT.JOIN)

        def store():
            p.ld(9, w.j("nh"))
            p.lsh(10, 9, 4)
            p.ld(13, w.j("hits_at"))
            p.iop(13, 13, "+", 10)
            p.seti(0, 13)
            p.iconst(14, HT.PRE)
            p.iop(14, 8, "-", 14)
            p.sti(0, 0, 14)
            p.iconst(14, 0)
            for k in (1, 2, 3):
                p.sti(k, 0, 14)
            p.iconst(14, 1)
            p.iop(9, 9, "+", 14)
            p.st(w.j("nh"), 9)
        p.if_(8, "GT", 11, store, kind="i")
    p.if_(10, "GE", 11, keep, kind="i")


def _find_init(p: Prog, w: HB.Where) -> None:
    """the finder's first block: one hit (at 0), none kept, the bands' sums 0, the hits' address. Clobbers R0, R1, R8, R9, R12, R13, I0"""
    p.iconst(0, 1)
    p.st(w.j("nh"), 0)
    p.iconst(0, NONE)
    p.st(w.j("lasthit"), 0)
    p.iconst(0, -HT.MIN_GAP)
    for c in range(3):
        p.st(w.j(f"last{c}"), 0)
    p.ld(8, w.j("frames"))
    HB.divide(p, 9, 8, HT.MIN_GAP)
    p.iconst(12, 2)
    p.iop(9, 9, "+", 12)                         # HB.cands_max
    p.lsh(9, 9, 2)
    p.ld(8, w.j("nms"))
    p.lsh(8, 8, 3)
    p.iop(9, 9, "+", 8)
    p.iconst(12, 4 * HB.HEADER)
    p.iop(9, 9, "+", 12)
    p.ld(8, w.j("table"))
    p.iop(9, 9, "+", 8)
    p.st(w.j("hits_at"), 9)
    p.seti(0, 9)
    p.iconst(0, 0)
    for k in range(HT.HIT_WORDS):
        p.sti(k, 0, 0)


def _peak_offer(p: Prog, w: HB.Where) -> None:
    """millisecond MS's peak-rule candidate, if the next one is at it. Clobbers R8..R15, I0"""
    p.ld(9, w.j("pc"))
    p.ld(10, w.j("ncand"))

    def look():
        _fbase(p, w, 11)
        p.ld(13, w.j("nms"))
        p.lsh(13, 13, 2)
        p.iop(11, 11, "+", 13)                   # the candidates, after the finder words
        _word_at(p, 13, 11, 9)
        p.ld(8, w.j("ms"))

        def take():
            _bump(p, w, "pc")
            p.ld(8, w.j("ms"))
            p.iconst(12, HT.MS)
            p.mul_ssi(8, 8, 12)
            p.call("hb_offer", lambda: _offer(p, w))
        p.if_(13, "EQ", 8, take, kind="i")
    p.if_(9, "LT", 10, look, kind="i")


def _sums_init(p: Prog, w: HB.Where) -> None:
    """the bands' sums over milliseconds 0 .. BEFORE_MS - 1. Clobbers R0..R2, R11..R15, I0"""
    _fbase(p, w, 11)
    p.seti(0, 11)
    for d in (13, 14, 15):
        p.iconst(d, 0)

    def one():
        p.ldpost(1, 0)
        for c, s in enumerate((13, 14, 15)):
            p.lsh(2, 1, -8 * c)
            p.iconst(11, 0xFF)
            p.iop(2, 2, "AND", 11)
            p.iop(s, s, "+", 2)
    p.loop_r(12, HT.BEFORE_MS, one)
    for c, s in enumerate((13, 14, 15)):
        p.st(w.j(f"sum{c}"), s)


def _band(p: Prog, w: HB.Where, c: int) -> None:
    """band C's rule at millisecond MS (its finder word in the job's dk). Clobbers R2..R5, R8..R15, I0"""
    p.ld(4, w.j("dk"))
    _byte(p, 2, 4, c)
    p.iconst(3, HT.RISE_U)
    p.iop(3, 2, "-", 3)
    p.iconst(4, HT.BEFORE_MS)
    p.mul_ssi(3, 3, 4)
    p.ld(4, w.j(f"sum{c}"))

    def loud():
        p.ld(4, w.j(f"top{c}"))
        p.iconst(5, HT.FLOOR_U)
        p.iop(4, 4, "-", 5)

        def apart():
            p.ld(8, w.j("ms"))
            p.iconst(12, 1)
            p.iop(8, 8, "+", 12)
            p.iconst(12, HT.MS)
            p.mul_ssi(8, 8, 12)
            p.ld(4, w.j(f"last{c}"))
            p.iop(4, 8, "-", 4)
            p.iconst(5, HT.MIN_GAP)

            def found():
                p.st(w.j(f"last{c}"), 8)
                p.call("hb_offer", lambda: _offer(p, w))
            p.if_(4, "GE", 5, found, kind="i")
        p.if_(2, "GT", 4, apart, kind="i")
    p.if_(3, "GT", 4, loud, kind="i")


def _sums_on(p: Prog, w: HB.Where) -> None:
    """the bands' sums one millisecond on: + MS - GAP_MS's, - MS - BEFORE's. Clobbers R1..R5, R8..R15, I0"""
    _fbase(p, w, 11)
    p.ld(8, w.j("ms"))
    p.iconst(12, HT.GAP_MS)
    p.iop(9, 8, "-", 12)
    _word_at(p, 1, 11, 9)
    p.iconst(12, BEFORE)
    p.iop(9, 8, "-", 12)
    _word_at(p, 2, 11, 9)
    for c in range(3):
        _byte(p, 3, 1, c)
        _byte(p, 4, 2, c)
        p.ld(13, w.j(f"sum{c}"))
        p.iop(13, 13, "+", 3)
        p.iop(13, 13, "-", 4)
        p.st(w.j(f"sum{c}"), 13)


def _find_ms(p: Prog, w: HB.Where) -> None:
    """millisecond MS: its peak candidate, the bands' rules, MS one on"""
    _peak_offer(p, w)
    p.ld(8, w.j("ms"))
    p.iconst(9, BEFORE)

    def bands():
        p.ld(8, w.j("ms"))
        p.iconst(9, BEFORE)
        p.if_(8, "EQ", 9, lambda: _sums_init(p, w), kind="i")
        _fbase(p, w, 11)
        p.ld(8, w.j("ms"))
        _word_at(p, 1, 11, 8)
        p.st(w.j("dk"), 1)
        for c in range(3):
            _band(p, w, c)
        _sums_on(p, w)
    p.if_(8, "GE", 9, bands, kind="i")
    _bump(p, w, "ms")


def find_step(p: Prog, w: HB.Where) -> None:
    """state F_FIND: FIND_PER milliseconds; after the last, the table's hit count and address, and F_HITS"""
    p.ld(0, w.j("nh"))
    p.ifz(0, "EQ", lambda: _find_init(p, w))

    def one():
        p.ld(8, w.j("ms"))
        p.ld(9, w.j("nms"))
        p.if_(8, "LT", 9, lambda: _find_ms(p, w), kind="i")
    p.loop(w.j("jloop"), FIND_PER, one)
    p.ld(8, w.j("ms"))
    p.ld(9, w.j("nms"))

    def done():
        p.ld(12, w.j("table"))
        p.seti(3, 12)
        p.ld(0, w.j("nh"))
        p.sti(1, 3, 0)
        p.ld(0, w.j("hits_at"))
        p.sti(3, 3, 0)
        p.iconst(0, 0)
        p.st(w.j("seg"), 0)
        p.st(w.j("stage"), 0)
        p.iconst(0, HB.F_HITS)
        p.st(w.j("state"), 0)
    p.if_(8, "GE", 9, done, kind="i")
