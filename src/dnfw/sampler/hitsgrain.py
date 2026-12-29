# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' noisy tails, soft grains (scripts/stretch_hits_model.py grains(), docs/design/sampling/stretch-capicola.md section 15).

Once a block, a HITS voice with its table (dnfw.sampler.hitsplay):

- `segment`: the hit the grid is in (the voice's word seg), its tail (ts .. te: the attack as it is before ts), tail frames tl, tonal,
  the grains' length g (GRAIN, or half a short tail, at least GRAIN_MIN) and hop g / GRAINS.
- `share`: x, the grains' share of the voice: up over XFADE samples once the head has played the attack of a noisy tail that is
  slowed (the grid slower than the head), down over JOIN samples before the next attack (the head's jump onto it fades in then).
- `grains`: the grains (GRAINS at most), each a Hann window of g samples read with one tap (whole frames, at the head's rate) from
  where the grid is in the tail, mapped onto the room the grains have (tl - g x rate), +-JITTER frames, MIN_SEP frames from the
  places read in the last RECENT samples (the best of TRIES); the next one HOP_LO .. HOP_HI hops later (whole blocks), when one is
  free. On entering a tail they start already overlapping (the model's first grain begins a whole grain early). Their sum's level
  made up once a block (1 / the square root of their windows' power at the block's first sample), the head's share 1 - x.
"""

from __future__ import annotations

from ..perc import machines as PM
from ..perc.dsl import Prog
from . import hitsrun as HR
from . import hitstab as HT
from . import program as P
from . import stretch as ST

XFADE, JOIN = 384, 128                          # samples: the attack into its tail; the tail out before the next attack
GRAIN, GRAIN_MIN, GRAINS = 2880, 256, HR.GRAINS
JITTER, MIN_SEP, TRIES = 384, 240, 4
RECENT = 4800 // 32                             # blocks a grain's place counts as read
HOP_LO, HOP_HI = 0.6, 1.4
POWER_FLOOR = 1e-3
LCG_A, LCG_C = 1664525, 1013904223
ABOUT = HT.PRE - ST.EARLY                       # an attack's frames after its segment's start (hitsplay's)


def get(p: Prog, d: int, w: str) -> None:
    p.ldi(d, HR.vw(w), 1)


def put(p: Prog, w: str, s: int) -> None:
    p.sti(HR.vw(w), 1, s)


def grid(p: Prog, d: int) -> None:
    """Rd = the grid's frame from the sample's start (the voice's word gu is from the region's). Clobbers R12"""
    get(p, d, "gu")
    P.v(p, 12, "lo")
    p.iop(d, 12, "+", d)


# -- the segment ----------------------------------------------------------------------------------------------------------------
def _start_of(p: Prog, d: int, k: int) -> None:
    """Rd = hit Rk's start; R14 its hits' address. Clobbers R12, I3"""
    p.lsh(12, k, 4)
    p.iop(12, 12, "+", 14)
    p.seti(3, 12)
    p.ldi(d, 0, 3)


def segment(p: Prog, L) -> None:
    """the segment the grid is in, and its tail's words. I1 the voice's words. Clobbers R0..R15, I0, I3"""
    grid(p, 9)
    get(p, 11, "tab")
    p.seti(0, 11)
    p.ldi(13, 1, 0)                              # the hits
    p.ldi(14, 3, 0)                              # their address
    p.ldi(15, 0, 0)                              # the sample's frames
    get(p, 10, "seg")
    p.if_(10, "GE", 13, lambda: p.iconst(10, 0), kind="i")
    _start_of(p, 0, 10)
    p.if_(9, "LT", 0, lambda: p.iconst(10, 0), kind="i")

    def on():
        p.iconst(12, 1)
        p.iop(8, 12, "+", 10)

        def next_one():
            _start_of(p, 0, 8)
            p.if_(0, "LE", 9, lambda: p.ipass(10, 8), kind="i")
        p.if_(8, "LT", 13, next_one, kind="i")
    on()
    on()
    put(p, "seg", 10)
    p.lsh(12, 10, 4)
    p.iop(12, 12, "+", 14)
    p.seti(3, 12)
    p.ldi(0, 0, 3)                               # its start
    p.ldi(1, 1, 3)                               # its attack | tonal << 31
    p.ldi(2, 2, 3)                               # its peaks
    p.ipass(3, 15)                               # its end: the next one's start, or the sample's
    p.iconst(12, 1)
    p.iop(8, 12, "+", 10)
    p.if_(8, "LT", 13, lambda: p.ldi(3, 4, 3), kind="i")
    put(p, "pk", 2)
    put(p, "te", 3)
    p.lsh(4, 1, -31)
    put(p, "tonal", 4)
    p.iop(4, 3, "-", 0)
    p.lsh(4, 4, -1)                              # half the segment
    p.iconst(12, 0x7FFFFFFF)
    p.iop(5, 1, "AND", 12)
    p.iop(5, 5, "MIN", 4)                        # the attack's frames
    p.ipass(8, 0)
    p.iop(8, 8, "+", 5)
    put(p, "ts", 8)
    p.iconst(12, HT.JOIN)
    p.iop(6, 12, "+", 3)
    p.iop(6, 6, "MIN", 15)
    p.iop(6, 6, "-", 8)
    p.iconst(12, 1)
    p.iop(6, 6, "MAX", 12)
    put(p, "tl", 6)
    p.lsh(7, 6, -1)
    p.iconst(12, GRAIN_MIN)
    p.iop(7, 7, "MAX", 12)
    p.iconst(12, GRAIN)
    p.iop(7, 7, "MIN", 12)
    put(p, "g", 7)
    p.lsh(0, 7, -2)
    put(p, "hop", 0)
    p.float0(1, 7)
    PM._recip_inline(p, 0, 1, 2)
    put(p, "ig", 0)


# -- the grains' share --------------------------------------------------------------------------------------------------------
def share(p: Prog, L) -> None:
    """x0 = x; x = the share after this block (above). I1 the voice's words. Clobbers R0..R9, R12"""
    K = ST.scratch(L)
    p.iconst(7, 1)
    get(p, 0, "tonal")
    p.ifz(0, "NE", lambda: p.iconst(7, 0))
    p.ld(0, K["t"])
    p.ld(1, K["rate"])
    p.if_(0, "GE", 1, lambda: p.iconst(7, 0))    # (not slowed: the segment as it is)
    p.ld(8, K["u"])
    P.v(p, 2, "lo")
    p.iop(8, 8, "+", 2)
    get(p, 2, "ts")
    p.if_(8, "LT", 2, lambda: p.iconst(7, 0), kind="i")
    get(p, 3, "te")
    p.float0(3, 3)
    p.fconst(12, float(ABOUT))
    p.fop(3, 3, "+", 12)
    p.fconst(12, float(ST.LAND + 32))
    p.fop(4, 12, "*", 0)
    p.fop(3, 3, "-", 4)                          # the grid's frame from which the next attack's jump may come
    grid(p, 9)
    p.float0(5, 9)
    p.if_(5, "GE", 3, lambda: p.iconst(7, 0))
    get(p, 0, "x")
    put(p, "x0", 0)

    def up():
        p.fconst(12, 32.0 / XFADE)
        p.fop(0, 0, "+", 12)
        p.fconst(12, 1.0)
        p.fop(0, 0, "MIN", 12)

    def down():
        p.fconst(12, 32.0 / JOIN)
        p.fop(0, 0, "-", 12)
        p.fconst(12, 0.0)
        p.fop(0, 0, "MAX", 12)
    p.ifz(7, "NE", up, down)
    put(p, "x", 0)


def off(p: Prog) -> None:
    """no grains, none due. I1 the voice's words. Clobbers R0"""
    p.iconst(0, -1)
    for k in range(GRAINS):
        put(p, f"gf{k}", 0)
    p.iconst(0, 0)
    put(p, "nx", 0)


# -- a grain's place ------------------------------------------------------------------------------------------------------------
def _random(p: Prog, d: int) -> None:
    """Rd = the voice's next random number (its word rng, a linear congruence). Clobbers R12"""
    get(p, d, "rng")
    p.iconst(12, LCG_A)
    p.mul_ssi(d, d, 12)
    p.iconst(12, LCG_C)
    p.iop(d, 12, "+", d)
    put(p, "rng", d)


def _unit(p: Prog, d: int, r: int) -> None:
    """Rd = bits 8..23 of Rr, 0 .. 65535. Clobbers R12"""
    p.lsh(d, r, -8)
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


def _nearest(p: Prog, L) -> None:
    """R4 = the frames from R1 to the nearest place a grain started at in the last RECENT blocks (the tail's frames when none).
    Clobbers R2, R3, R5, R6, R12, R13, I3"""
    get(p, 4, "tl")
    get(p, 5, "bk")
    p.geti(12, 1)
    p.iconst(13, 4 * HR.vw("rp0"))
    p.iop(12, 12, "+", 13)
    p.seti(3, 12)

    def one():
        p.ldi(6, HR.RING, 3)                     # its block
        p.ldpost(2, 3)                           # its place
        p.iop(6, 5, "-", 6)
        p.iconst(12, RECENT)

        def near():
            p.iop(3, 1, "-", 2)
            p.iop(2, 2, "-", 1)
            p.iop(3, 3, "MAX", 2)
            p.iop(4, 4, "MIN", 3)
        p.if_(6, "LT", 12, near, kind="i")
    p.loop_r(13, HR.RING, one, one=13)


def _place(p: Prog, L) -> None:
    """R11 = a new grain's first frame (above), recorded among the last places. I1 the voice's words. Clobbers R0..R15, I3"""
    K = ST.scratch(L)
    get(p, 7, "tl")
    p.float0(7, 7)
    get(p, 8, "g")
    p.float0(8, 8)
    p.ld(9, K["rate"])
    p.fop(8, 8, "*", 9)
    p.fop(8, 7, "-", 8)
    p.fconst(12, 0.0)
    p.fop(8, 8, "MAX", 12)                       # F8 the grains' room, frames
    PM._recip_inline(p, 9, 7, 10)
    p.fop(9, 9, "*", 8)                          # the room / the tail
    grid(p, 0)
    get(p, 1, "ts")
    p.iop(0, 0, "-", 1)
    p.iconst(12, 0)
    p.iop(0, 0, "MAX", 12)
    p.float0(0, 0)
    p.fop(0, 0, "*", 9)
    p.fconst(12, 0.5)
    p.fop(0, 0, "+", 12)
    p.trunc(10, 0)
    p.iop(10, 10, "+", 1)                        # R10 the grid's place in the tail, mapped onto the room
    p.trunc(15, 8)
    p.iop(15, 15, "+", 1)                        # R15 the last first frame there is room for
    p.iconst(11, 0)
    p.iconst(14, -1)                             # the best so far, its distance

    def one():
        _random(p, 0)
        _unit(p, 1, 0)
        p.iconst(12, 2 * JITTER + 1)
        p.mul_ssi(1, 1, 12)
        p.lsh(1, 1, -16)
        p.iconst(12, -JITTER)
        p.iop(1, 12, "+", 1)
        p.iop(1, 10, "+", 1)
        get(p, 2, "ts")
        p.iop(1, 1, "MAX", 2)
        p.iop(1, 1, "MIN", 15)                   # R1 this try
        _nearest(p, L)
        p.if_(4, "GT", 14, lambda: (p.ipass(11, 1), p.ipass(14, 4)), kind="i")
    p.iconst(9, TRIES)

    def tries():
        p.iconst(12, MIN_SEP)
        p.if_(14, "LT", 12, one, kind="i")
    p.loop_r(9, None, tries, one=9)
    get(p, 0, "rk")
    p.geti(12, 1)
    p.lsh(1, 0, 2)
    p.iop(12, 12, "+", 1)
    p.seti(3, 12)
    p.sti(HR.vw("rp0"), 3, 11)
    get(p, 1, "bk")
    p.sti(HR.vw("rt0"), 3, 1)
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.iconst(12, HR.RING - 1)
    p.iop(0, 0, "AND", 12)
    put(p, "rk", 0)


def _start(p: Prog, L, slot: int, at: int) -> None:
    """grain SLOT begins, AT hops (of the voice's) into it. I1 the voice's words. Clobbers R0..R15, I3"""
    K = ST.scratch(L)
    p.call("hg_place", lambda: _place(p, L))
    get(p, 0, "hop")
    p.iconst(1, at)
    p.mul_ssi(0, 0, 1)
    put(p, f"gf{slot}", 0)
    p.float0(0, 0)
    p.ld(1, K["rate"])
    p.fop(0, 0, "*", 1)
    p.float0(2, 11)
    p.fop(0, 0, "+", 2)
    put(p, f"gp{slot}", 0)


def _due(p: Prog, L) -> None:
    """the next grain, when it is due and one is free: the first free slot; then the next one HOP_LO .. HOP_HI hops on"""
    p.iconst(0, 0)                               # 1 once one began
    for k in range(GRAINS):
        def free(k=k):
            _start(p, L, k, 0)
            p.iconst(0, 1)
        get(p, 1, f"gf{k}")
        p.ifz(0, "EQ", lambda free=free: p.ifz(1, "LT", free))

    def later():
        _random(p, 0)
        _unit(p, 1, 0)
        p.iconst(12, -16)
        p.float_(1, 1, 12)
        p.fconst(12, HOP_HI - HOP_LO)
        p.fop(1, 1, "*", 12)
        p.fconst(12, HOP_LO)
        p.fop(1, 1, "+", 12)
        get(p, 2, "hop")
        p.float0(2, 2)
        p.fop(1, 1, "*", 2)
        p.trunc(1, 1)
        get(p, 8, "nx")
        p.iop(8, 8, "+", 1)
        put(p, "nx", 8)
    p.ifz(0, "NE", later)


def schedule(p: Prog, L) -> None:
    """grains begun as they are due (above). I1 the voice's words. Clobbers R0..R15, I3"""
    p.iconst(2, 0)
    for k in range(GRAINS):
        get(p, 1, f"gf{k}")
        p.ifz(1, "GE", lambda: p.iconst(2, 1))

    def first():                                 # (entering a tail: GRAINS of them, already overlapping)
        for k in range(GRAINS):
            _start(p, L, k, k)
        get(p, 0, "hop")
        put(p, "nx", 0)

    def on():
        get(p, 8, "nx")
        p.iconst(12, -32)
        p.iop(8, 8, "+", 12)
        put(p, "nx", 8)
        p.ifz(8, "LE", lambda: _due(p, L))
    p.ifz(2, "EQ", first, on)
