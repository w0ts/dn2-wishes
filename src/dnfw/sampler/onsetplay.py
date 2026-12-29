# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: ONSET played from its table (docs/design/sampling/stretch-capicola.md section 15; the sound: scripts/stretch_onset_model.py).

ONSET is BEATS' landings on the table's hits (dnfw.sampler.hitsplay.attacks, stretch._beats, as HITS) with the leash of the listening
page's "ONSET (Capicola)" in place of SMOOTH's search: no splice while the head and the grid are within LEASH keyframes of each other
(the table's keyframe counts, dnfw.sampler.hitskeys), and within the limit (LIMIT_MANY frames when the sample has more than MANY of the
peak rule's hits, else LIMIT_FEW). Past either, the head jumps to the grid, its fade as long as the next LEASH keyframes from there
(FLOOR .. the limit, as frames of the head). Before an attack the head never jumps to within LAND + LOOP frames of it, a fade is over
before the landing, and a head that would play the attack early (within LAND frames of it) jumps back. For HOLD samples after an
attack (and a note's start) no splice. A voice without its table, playing backward, or with the table's job not done plays BEATS.
"""

from __future__ import annotations

from ..perc import machines as PM
from ..perc.dsl import Prog
from . import hitsbuild as HB
from . import hitskeys as HK
from . import hitsrun as HR
from . import program as P
from . import stretch as ST

LEASH = 128                                     # keyframes the head and the grid may be apart
LIMIT_MANY, LIMIT_FEW, MANY = 2400.0, 4800.0, 4
FLOOR = 48.0                                    # frames: the shortest fade
LOOP = 1200.0                                   # frames: the least a jump before an attack goes back from it
HOLD = 1024.0                                   # samples after an attack without a splice
FADE_LEAST = 32.0                               # samples: the shortest fade, and the room a fade needs before a landing
TOP_LESS = 1.0 / 256                            # (a count read at most this far before the last one)
# a block's words in the voice's L1 scratch (stretch.jump's: nothing else there reads them; stretch.stage writes its own after it): the
# head, the grid (frames from the region's start), the grid's count, the limit, the counts' last place less TOP_LESS, the jump. Read
# and written through I5 (ON_I; Prog.based), so their address is in the code once, not a relocation a word (reloc.RELOC_MAX a unit)
WORDS = ("o_h", "o_g", "o_cg", "o_lim", "o_top", "o_j")
ON_AT = 704
ON_I = 5                                        # (jump's: stretch.head and the search set their own I5)
assert ST.FS_AT + 2 * ST.FINE <= ON_AT and ON_AT + len(WORDS) <= ST.K_AT


def _o(L, w: str) -> int:
    return L.fast + 4 * (ON_AT + WORDS.index(w))


def on(p: Prog, L, d: int) -> None:
    """Rd = 1 when the voice plays ONSET, has its table and plays forward, else 0. Clobbers R12, R13, I1"""
    from . import hitsplay
    hitsplay.forward(p, L, d)
    p.ld(12, ST.scratch(L)["beats"])
    p.iconst(13, ST.BEATS_K["ONSET"])
    p.if_(12, "NE", 13, lambda: p.iconst(d, 0), kind="i")


def leash(p: Prog, L) -> None:
    """in stretch.jump, for an ONSET voice with its table when no landing is due: R15 = 1 when the head jumps now, R8 frames, F13
    1 / its fade; else 0. No fade going on, and HOLD samples past the last attack"""
    K = ST.scratch(L)
    ST._drop(p, L)                               # (a search a voice began before it turned to ONSET is no one's)
    p.iconst(15, 0)

    def free():
        ST._v(p, 1, "past")
        p.ld(2, K["t"])
        p.fconst(12, -HOLD)
        p.fop(2, 2, "*", 12)
        p.if_(1, "LE", 2, lambda: _leash(p, L))
    ST._v(p, 0, "old")
    p.ifz(0, "EQ", free)


def _count(p: Prog) -> None:
    """F1 = the keyframes up to frame F0 (from the sample's start), in a straight line between two counts; F2 the last count's
    place less TOP_LESS, R10 the counts. Clobbers R0, R2, R3, R12, I0"""
    p.fconst(12, 1.0 / HK.STEP)
    p.fop(0, 0, "*", 12)
    p.fconst(12, 0.0)
    p.fop(0, 0, "MAX", 12)
    p.fop(0, 0, "MIN", 2)
    p.trunc(3, 0)
    p.float0(1, 3)
    p.fop(0, 0, "-", 1)                          # F0 the place between the two
    p.lsh(3, 3, 2)
    p.iop(3, 10, "+", 3)
    p.seti(0, 3)
    p.ldi(2, 0, 0)
    p.ldi(3, 1, 0)
    p.iop(3, 3, "-", 2)
    p.float0(3, 3)
    p.float0(1, 2)
    p.fop(3, 3, "*", 0)
    p.fop(1, 1, "+", 3)


def _places(p: Prog, L) -> None:
    """o_h, o_g: the head and the grid, frames from the region's start (the grid round a loop, else held to the
    region); o_top: the counts' last place less TOP_LESS; o_lim the limit. R10 the counts. Clobbers R0 .. R6,
    R11 .. R14, I0"""
    K = ST.scratch(L)
    HR.voice(p, L, 1)
    p.ldi(11, HR.vw("tab"), 1)
    p.seti(0, 11)
    p.ldi(0, HB.H_PEAKS, 0)
    p.ldi(10, HB.H_KEYS_AT, 0)
    p.ldi(3, HB.H_FRAMES, 0)
    p.fconst(14, LIMIT_FEW)
    p.iconst(12, MANY)
    p.if_(0, "GT", 12, lambda: p.fconst(14, LIMIT_MANY), kind="i")
    p.st(_o(L, "o_lim"), 14)
    p.lsh(3, 3, -6)                              # (hitskeys.STEP = 64)
    p.iconst(12, HK.COUNTS_EXTRA - 1)
    p.iop(3, 12, "+", 3)
    p.float0(3, 3)
    p.fconst(12, TOP_LESS)
    p.fop(3, 3, "-", 12)
    p.st(_o(L, "o_top"), 3)
    p.ld(0, K["u"])
    P.tofloat(p, 4, 0)
    p.ld(1, K["f"])
    p.fop(4, 4, "+", 1)                          # F4 the head
    ST._v(p, 5, "gd")
    p.fop(5, 4, "+", 5)                          # F5 the grid

    def loop():
        p.ld(6, K["span"])
        P.tofloat(p, 6, 6)
        p.ld(12, K["inv"])
        p.fop(0, 5, "*", 12)
        p.trunc(0, 0)
        p.float0(0, 0)
        p.fop(0, 0, "*", 6)
        p.fop(5, 5, "-", 0)
        p.fconst(12, 0.0)
        p.if_(5, "LT", 12, lambda: p.fop(5, 5, "+", 6))

    def once():
        p.fconst(12, 0.0)
        p.fop(5, 5, "MAX", 12)
        p.ld(6, K["last"])
        P.tofloat(p, 6, 6)
        p.fop(5, 5, "MIN", 6)
    p.ld(0, K["wrap"])
    p.ifz(0, "NE", loop, once)
    p.st(_o(L, "o_h"), 4)
    p.st(_o(L, "o_g"), 5)


def _counts(p: Prog, L) -> None:
    """o_cg the count at the grid; F3 |the head's count - it|. R10 the counts, I1 the voice's words. Clobbers R0 .. R3, R6, R12, I0"""
    P.v(p, 6, "lo")
    P.tofloat(p, 6, 6)
    p.ld(0, _o(L, "o_g"))
    p.fop(0, 0, "+", 6)
    p.ld(2, _o(L, "o_top"))
    _count(p)
    p.st(_o(L, "o_cg"), 1)
    p.ld(0, _o(L, "o_h"))
    p.fop(0, 0, "+", 6)
    p.ld(2, _o(L, "o_top"))
    _count(p)
    p.ld(3, _o(L, "o_cg"))
    p.fop(3, 1, "-", 3)
    p.fabs_(3, 3)


def _leash(p: Prog, L) -> None:
    """is the head off its leash? R15 = 1 and the jump (_splice) if so. Clobbers I5 (ON_I)"""
    p.iconst(12, _o(L, WORDS[0]))
    p.seti(ON_I, 12)
    with p.based(_o(L, WORDS[0]), 4 * len(WORDS), ON_I):
        _off(p, L)


def _off(p: Prog, L) -> None:
    K = ST.scratch(L)
    _places(p, L)
    _counts(p, L)
    p.fconst(12, float(LEASH))
    p.if_(3, "GT", 12, lambda: p.iconst(15, 1))
    p.ld(4, _o(L, "o_h"))
    p.ld(5, _o(L, "o_g"))
    p.fop(0, 5, "-", 4)
    p.fabs_(0, 0)
    p.ld(1, _o(L, "o_lim"))
    p.if_(0, "GT", 1, lambda: p.iconst(15, 1))

    def end():                                   # the head at the region's end, the grid not: it goes back to the grid
        p.ld(6, K["last"])
        P.tofloat(p, 6, 6)
        p.fconst(12, FLOOR)
        p.fop(0, 4, "+", 12)
        p.fconst(12, 4 * FLOOR)
        p.fop(1, 6, "-", 12)
        p.fconst(12, 1.0)
        p.fop(2, 5, "+", 12)

        def gap():
            p.if_(4, "GT", 2, lambda: p.iconst(15, 1))
        p.if_(0, "GE", 6, lambda: p.if_(5, "LT", 1, gap))
    p.ld(0, K["wrap"])
    p.ifz(0, "EQ", end)

    def early():                                 # the head within LAND frames of the attack, before its time (and its landing's)
        ST._v(p, 1, "gd")
        p.fop(0, 0, "+", 1)
        p.fconst(12, float(ST.LAND))
        p.if_(0, "LE", 12, lambda: p.iconst(15, 1))
    ST._v(p, 0, "a0")
    p.ld(1, K["t"])
    p.fconst(12, ST.LAND + FADE_LEAST)
    p.fop(1, 1, "*", 12)
    p.fconst(12, ST.SOME)
    p.if_(0, "LT", 12, lambda: p.if_(0, "GT", 1, early))
    p.ifz(15, "NE", lambda: _splice(p, L))


def _jump(p: Prog, L) -> None:
    """o_j = the jump, frames: to the grid, but not to within LAND + LOOP frames of the next attack, nor before the region. Clobbers R0,
    R1, R4, R5, R12"""
    p.ld(4, _o(L, "o_h"))
    p.ld(5, _o(L, "o_g"))
    p.fop(5, 5, "-", 4)

    def before():
        ST._v(p, 1, "gd")
        p.fop(0, 0, "+", 1)
        p.fconst(12, ST.LAND + LOOP)
        p.fop(0, 0, "-", 12)
        p.fop(5, 5, "MIN", 0)
    ST._v(p, 0, "a0")
    p.fconst(12, ST.SOME)
    p.if_(0, "LT", 12, before)
    p.fconst(12, 0.0)
    p.fop(0, 12, "-", 4)
    p.fop(5, 5, "MAX", 0)
    p.iconst(1, 0)
    p.fix_by(0, 5, 1)
    P.tofloat(p, 5, 0)
    p.st(_o(L, "o_j"), 5)


def _span(p: Prog) -> None:
    """F6 = the frames from F0 (a frame from the sample's start) to where the counts reach F1, FLOOR .. F7 (the limit; none there: the
    limit). R10 the counts, R11 the last count's index. Clobbers R0, R2, R3, R9, R12 .. R14, I0"""
    p.fconst(12, 1.0 / HK.STEP)
    p.fop(2, 0, "*", 12)
    p.trunc(9, 2)
    p.iconst(12, 1)
    p.iop(9, 9, "+", 12)                         # R9 the first count after F0
    p.fop(2, 0, "+", 7)
    p.fconst(12, 1.0 / HK.STEP)
    p.fop(2, 2, "*", 12)
    p.trunc(13, 2)
    p.iconst(12, 1)
    p.iop(13, 13, "+", 12)
    p.iop(13, 13, "MIN", 11)
    p.iop(13, 13, "-", 9)
    p.iconst(12, 1)
    p.iop(13, 13, "+", 12)                       # R13 the counts to look at
    p.fpass(6, 7)
    p.iconst(14, 0)                              # 1: found (R9 its index)

    def look():
        p.lsh(3, 9, 2)
        p.iop(3, 10, "+", 3)
        p.seti(0, 3)

        def one():
            def test():
                p.ldpost(3, 0)
                p.float0(3, 3)
                p.if_(3, "GE", 1, lambda: p.iconst(14, 1), lambda: (p.iconst(12, 1), p.iop(9, 9, "+", 12)))
            p.ifz(14, "EQ", test)
        p.loop_r(13, None, one, one=13)

    def found():                                 # between counts R9 - 1 and R9
        p.lsh(3, 9, 2)
        p.iop(3, 10, "+", 3)
        p.seti(0, 3)
        p.ldi(2, -1, 0)
        p.ldi(3, 0, 0)
        p.iop(3, 3, "-", 2)
        p.float0(3, 3)
        p.float0(2, 2)
        p.fop(2, 1, "-", 2)
        PM._recip_inline(p, 6, 3, 13)
        p.fop(6, 6, "*", 2)
        p.iconst(12, -1)
        p.iop(3, 9, "+", 12)
        p.float0(3, 3)
        p.fop(6, 6, "+", 3)
        p.fconst(12, float(HK.STEP))
        p.fop(6, 6, "*", 12)
        p.fop(6, 6, "-", 0)
        p.fconst(12, FLOOR)
        p.fop(6, 6, "MAX", 12)
        p.fop(6, 6, "MIN", 7)
    p.ifz(13, "GT", look)
    p.ifz(14, "NE", found)


def _splice(p: Prog, L) -> None:
    """R8 the jump (o_j), F13 1 / its fade: the frames of the next LEASH keyframes from where it lands, at the head's rate, over
    before the landing on the next attack; R15 = 0 when there is no room for one"""
    K = ST.scratch(L)
    _jump(p, L)
    P.v(p, 6, "lo")
    P.tofloat(p, 6, 6)
    p.ld(0, _o(L, "o_g"))
    p.fop(0, 0, "+", 6)                          # (the fade's keyframes are the grid's, as the page's)
    p.ld(1, _o(L, "o_cg"))
    p.fconst(12, float(LEASH))
    p.fop(1, 1, "+", 12)
    p.ld(7, _o(L, "o_lim"))
    p.ld(11, _o(L, "o_top"))
    p.trunc(11, 11)
    p.iconst(12, 1)
    p.iop(11, 11, "+", 12)                       # (the last count's index: o_top is it less TOP_LESS)
    _span(p)
    p.ld(7, K["rate"])
    PM._recip_inline(p, 9, 7, 13)
    p.fop(6, 6, "*", 9)                          # F6 the fade, samples

    def room():                                  # over before the landing: a0 / t - LAND - 32 samples; and LAND before the attack
        ST._v(p, 0, "a0")
        p.ld(7, K["t"])
        PM._recip_inline(p, 1, 7, 13)
        p.fop(1, 1, "*", 0)
        p.fconst(12, ST.LAND + FADE_LEAST)
        p.fop(1, 1, "-", 12)
        p.fop(6, 6, "MIN", 1)
        ST._v(p, 1, "gd")
        p.fop(0, 0, "+", 1)
        p.ld(1, _o(L, "o_j"))
        p.fop(0, 0, "-", 1)
        p.fop(0, 0, "*", 9)
        p.fconst(12, float(ST.LAND))
        p.fop(0, 0, "-", 12)
        p.fop(6, 6, "MIN", 0)
    ST._v(p, 0, "a0")
    p.fconst(12, ST.SOME)
    p.if_(0, "LT", 12, room)
    p.fconst(12, FADE_LEAST)
    p.if_(6, "LT", 12, lambda: p.iconst(15, 0))
    PM._recip_inline(p, 13, 6, 14)
    p.ld(8, _o(L, "o_j"))
    p.trunc(8, 8)
