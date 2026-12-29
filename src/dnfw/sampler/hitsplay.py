# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS played from its table (docs/design/sampling/stretch-capicola.md section 15).

`attacks`, in place of BEATS' finder (stretch._scan_at, _scanned) when the voice has its table (hitsrun: the voice's word tab) and
plays forward: the next attacks are the table's hits, not guesses from the frames ahead. Each hit's attack is its start + PRE (where
hitstab found it rise) less stretch.EARLY, as BEATS' own; a0 and a1 (frames from the grid) are filled from the voice's next hit
(its word hk), at most STEPS hits looked at a block. When the grid has gone back (a loop, a new note) the walk starts again at hit 1
(hit 0 starts the sample: no attack). Everything after that is BEATS' (stretch._beats, target): the jump that lands on an attack,
the splices kept off it.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import hitsrun as HR
from . import hitstab as HT
from . import program as P
from . import stretch as ST

STEPS = 8                                       # hits looked at a block


def forward(p: Prog, L, d: int) -> None:
    """Rd = 1 when the voice plays HITS or ONSET (K beats 2 or more), has its table and plays forward, else 0. Clobbers R12, R13, I1"""
    K = ST.scratch(L)
    HR.voice(p, L, 1)
    p.ldi(d, HR.vw("tab"), 1)
    p.ld(12, K["step"])
    p.ifz(12, "LE", lambda: p.iconst(d, 0))
    p.ld(12, K["beats"])
    p.iconst(13, ST.BEATS_K["HITS"])
    p.if_(12, "LT", 13, lambda: p.iconst(d, 0), kind="i")
    p.ifz(d, "NE", lambda: p.iconst(d, 1))


SEED_A, SEED_C = 0x9E3779B9 - (1 << 32), 0x2545F491     # a voice's first random number: SEED_C + its index x SEED_A
FAR = -1_000_000                                # a last place's block that is no one's


def reset(p: Prog, L) -> None:
    """the voice's HITS words from the start (a new note, a new table): the walk at hit 1, no grains, the filters still, the
    voice's own seed. I1 the voice's words. Clobbers R0, R12"""
    from . import hitsgrain as HG
    p.iconst(0, 1)
    HG.put(p, "hk", 0)
    p.iconst(0, 0)
    for w in ("seg", "nx", "bk", "rk"):
        HG.put(p, w, 0)
    p.fconst(0, 0.0)
    for w in ("x", "x0", "gl", "gh", "lz1", "lz2", "hz1", "hz2", "rlz1", "rlz2", "rhz1", "rhz2"):
        HG.put(p, w, 0)
    p.fconst(0, 1.0)
    HG.put(p, "gm", 0)
    p.iconst(0, -1)
    for k in range(HR.GRAINS):
        HG.put(p, f"gf{k}", 0)
    p.iconst(0, FAR)
    for k in range(HR.RING):
        HG.put(p, f"rt{k}", 0)
    p.ld(0, L.C["t"])
    p.iconst(12, SEED_A)
    p.mul_ssi(0, 0, 12)
    p.iconst(12, SEED_C)
    p.iop(0, 12, "+", 0)
    HG.put(p, "rng", 0)


WET_STEP = 32.0 / 512                           # HITS' share of the output a block: a turn of ALGO to or from HITS fades in 512 samples
HEAD_AT = 640                                   # L1: the head's output (64 words)
assert ST.FS_AT + 2 * ST.FINE <= HEAD_AT and HEAD_AT + 64 <= 704


def play(p: Prog, L) -> None:
    """every voice's block after stretch.read (OUT: the head): a HITS voice forward with its table gets the grains in its noisy tails
    and the expander (dnfw.sampler.hitsgrain, hitsmix, hitsexp); else none (BEATS' block as it is). Their share of the output (the voice
    words w0 before the block, w after it) moves WET_STEP a block, so a turn of ALGO to HITS or away from it (where they go on while they fade) is no click"""
    from . import hitsexp as HE
    from . import hitsgrain as HG
    from . import hitsmix as HX
    K = ST.scratch(L)

    def chain():
        HG.get(p, 0, "bk")
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)
        HG.put(p, "bk", 0)
        HG.segment(p, L)
        HG.share(p, L)
        HG.get(p, 0, "x0")
        HG.get(p, 1, "x")
        p.fop(0, 0, "+", 1)
        p.fconst(12, 0.0)

        def grains():
            HG.schedule(p, L)
            HX.mix(p, L)
        p.if_(0, "GT", 12, grains, lambda: HG.off(p))
        HE.expand(p, L)

    def none():
        p.fconst(0, 0.0)
        HG.put(p, "x", 0)
        HG.put(p, "x0", 0)
        HG.put(p, "w", 0)
        HG.off(p)

    def faded():                                 # (some of the head's own output in this block)
        HG.get(p, 0, "w0")
        HG.get(p, 1, "w")
        p.fconst(12, 1.0)
        p.if_(0, "LT", 12, lambda: p.iconst(15, 1))
        p.if_(1, "LT", 12, lambda: p.iconst(15, 1))

    def on():
        p.iconst(15, 0)
        faded()
        p.ifz(15, "NE", lambda: _copy(p, L))
        chain()
        p.iconst(15, 0)
        faded()
        p.ifz(15, "NE", lambda: _mix(p, L))
    HR.voice(p, L, 1)
    p.ldi(4, HR.vw("tab"), 1)                    # R4 1: the table, forward; R5 1: and HITS
    p.ld(12, K["step"])
    p.ifz(12, "LE", lambda: p.iconst(4, 0))
    p.ifz(4, "NE", lambda: p.iconst(4, 1))
    p.iconst(5, 0)
    p.ld(12, K["beats"])
    p.iconst(13, ST.BEATS_K["HITS"])
    p.if_(12, "EQ", 13, lambda: p.ipass(5, 4), kind="i")
    HG.get(p, 6, "w")
    HG.put(p, "w0", 6)
    p.fconst(12, WET_STEP)
    p.fop(7, 6, "-", 12)
    p.ifz(5, "NE", lambda: p.fop(7, 6, "+", 12))
    p.fconst(12, 0.0)
    p.fop(7, 7, "MAX", 12)
    p.fconst(12, 1.0)
    p.fop(7, 7, "MIN", 12)
    HG.put(p, "w", 7)
    p.iconst(3, 0)                               # R3 1: the chain runs (HITS, or fading out of it)
    p.ifz(5, "NE", lambda: p.iconst(3, 1))
    p.fconst(12, 0.0)
    p.if_(6, "GT", 12, lambda: p.iconst(3, 1))
    p.ifz(4, "EQ", lambda: p.iconst(3, 0))
    p.ifz(3, "NE", on, none)


def _out_head(p: Prog, L) -> None:
    """I0 = OUT, I3 = the head's output (L1): OUT's address once in the code (a relocation; reloc.RELOC_MAX a unit). Clobbers R12, R13"""
    p.iconst(12, L.fast + 4 * ST.OUT_AT)
    p.seti(0, 12)
    p.iconst(13, 4 * (HEAD_AT - ST.OUT_AT))
    p.iop(12, 12, "+", 13)
    p.seti(3, 12)


def _copy(p: Prog, L) -> None:
    """the head's output = OUT (64 words). Clobbers R0, R12, R13, I0, I3"""
    _out_head(p, L)
    p.loop_r(12, 64, lambda: (p.ldpost(0, 0), p.stpost(3, 0)))


def _mix(p: Prog, L) -> None:
    """OUT = the head's + the share x (OUT - the head's), the share moving from w0's to w's over the block. I1 the voice's words.
    Clobbers R0, R1, R8, R9, R12, R13, I0, I3"""
    p.ldi(8, HR.vw("w0"), 1)
    p.ldi(9, HR.vw("w"), 1)
    p.fop(9, 9, "-", 8)
    p.fconst(12, 1.0 / 32)
    p.fop(9, 9, "*", 12)
    _out_head(p, L)

    def one():
        p.fop(8, 8, "+", 9)
        for _ in range(2):
            p.ldi(0, 0, 0)
            p.ldpost(1, 3)
            p.fop(0, 0, "-", 1)
            p.fop(0, 0, "*", 8)
            p.fop(0, 0, "+", 1)
            p.stpost(0, 0)
    p.loop_r(13, 32, one, one=13)


def _fresh(p: Prog) -> None:
    """a new note's (or a voice turned to HITS): no attacks known, none past"""
    p.fconst(1, ST.BIG)
    for w in ("a0", "a1"):
        ST._vs(p, w, 1)
    p.fconst(1, 0.0)
    for w in ("past", "scan", "hstep"):
        ST._vs(p, w, 1)


def attacks(p: Prog, L) -> None:
    """a0 / a1 from the table, when one is free. R15 = 0 (no finder points for stretch._beats). Clobbers R0..R15, I0, I1"""
    K = ST.scratch(L)
    ST._v(p, 0, "hstep")

    def fresh():
        _fresh(p)
        HR.voice(p, L, 1)
        reset(p, L)
    p.ifz(0, "LT", fresh, kind="f")
    # the grid's frame: u + gd + f, along the play from the region's start
    ST._v(p, 0, "gd")
    p.ld(1, K["f"])
    p.fop(0, 0, "+", 1)
    p.trunc(9, 0)
    p.ld(0, K["u"])
    p.iop(9, 9, "+", 0)
    HR.voice(p, L, 1)
    p.ldi(0, HR.vw("gu"), 1)
    p.sti(HR.vw("gu"), 1, 9)
    p.iconst(1, 1)
    p.if_(9, "LT", 0, lambda: p.sti(HR.vw("hk"), 1, 1), kind="i")
    p.ldi(0, HR.vw("hk"), 1)
    p.ifz(0, "EQ", lambda: (p.iconst(0, 1), p.sti(HR.vw("hk"), 1, 0)))
    ST._v(p, 5, "a1")
    p.fconst(6, ST.SOME)
    p.if_(5, "GT", 6, lambda: _fill(p, L))
    p.iconst(15, 0)


def _fill(p: Prog, L) -> None:
    """the voice's next hit past the attack it knows (a0, when it knows one; else the grid) into a0, or a1. R9 the grid's frame"""
    p.iconst(10, 0)                              # the least frames from the grid a new attack may be at
    ST._v(p, 4, "a0")
    p.fconst(6, ST.SOME)
    p.if_(4, "LT", 6, lambda: p.trunc(10, 4))
    p.ldi(11, HR.vw("tab"), 1)
    p.seti(0, 11)
    p.ldi(13, 1, 0)                              # the hits
    p.ldi(11, 3, 0)                              # their address
    P.v(p, 14, "lo")
    p.iconst(12, HT.PRE - ST.EARLY)
    p.iop(14, 12, "-", 14)
    p.iop(14, 14, "-", 9)                        # R14: + a hit's start = its attack's frames from the grid
    p.iconst(15, 0)                              # 1 when found

    def one():
        p.ldi(0, HR.vw("hk"), 1)

        def look():
            p.lsh(12, 0, 4)
            p.iop(12, 12, "+", 11)
            p.seti(0, 12)
            p.ldi(2, 0, 0)
            p.iop(2, 14, "+", 2)                 # its frames from the grid
            p.if_(2, "GT", 10, lambda: p.iconst(15, 1), kind="i")
            p.ifz(15, "EQ", lambda: (p.iconst(12, 1), p.iop(0, 12, "+", 0), p.sti(HR.vw("hk"), 1, 0)))
        p.ifz(15, "EQ", lambda: p.if_(0, "LT", 13, look, kind="i"))
    p.loop_r(8, STEPS, one, one=8)

    def found():                                 # R2 its frames from the grid; the walk one on
        p.ldi(0, HR.vw("hk"), 1)
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)
        p.sti(HR.vw("hk"), 1, 0)
        p.float0(2, 2)
        ST._v(p, 4, "a0")
        p.fconst(6, ST.SOME)
        p.if_(4, "GT", 6, lambda: (ST._vs(p, "a0", 2), ST._drop(p, L)), lambda: ST._vs(p, "a1", 2))
    p.ifz(15, "NE", found)
