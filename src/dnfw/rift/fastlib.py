# SPDX-License-Identifier: AGPL-3.0-or-later
"""What our faster RIFT machines (silt_fast.py, spall_fast.py) share: the 64-word windows their packed code reads (dnfw.rift.pack), the
xorshift draw, the knobs' loop."""
from __future__ import annotations

from typing import Any

from .pack import Graph, Instr, Ref
from .perc import program as PP
from .perc.dsl import bits, f32

NEG0 = 0x80000000                                      # -0: added to anything, it changes nothing
FLOAT_31 = 0xFFFFFFE1                                  # -31: a random word as a number in -1..1
RECIP_SEED = 0x7EF311C7                                # fascia.program _recip_body
DRAW = tuple(Instr((op,), None) for sh in (13, -17, 5)
             for op in (("shl" if sh > 0 else "shr", 14, 8, sh), ("xor", 8, 8, 14)))         # xorshift32 of R8 (R14 between)


class Win:
    """64 words round an I register: names from word FIRST on"""

    def __init__(self, first: int, *names: str | tuple[str, int]) -> None:
        self.at: dict[str, int] = {}
        for n in names:
            name, words = n if isinstance(n, tuple) else (n, 1)
            self.at[name] = first
            first += words
        self.end = first
        assert self.end <= 32, (self.end, "past the window")

    def __getitem__(self, name: str) -> int:
        return self.at[name]

    def ref(self, i: int, name: str, j: int = 0) -> Ref:
        return i, self.at[name] + j


def w(x: float) -> int:
    return bits(f32(float(x)))


def word(g: Graph, win: Win, i: int, name: str) -> int:
    """a word of WIN nobody writes"""
    return g.k(win.ref(i, name))


def place(words: dict[str, int], i: int, name: str) -> Ref:
    return i, words[name]


def spill(g: Graph, i: int, win: Win, *names: str) -> None:
    ends = sorted([*win.at.values(), win.end])
    for n in names:
        a = win[n]
        g.spill += [(i, k) for k in range(a, next(e for e in ends if e > a))]


def xs(g: Graph, x: int) -> int:
    """the next xorshift32"""
    for n in (13, -17, 5):
        x = g.op("xor", x, g.sh(x, n))
    return x


def at(p: Any, ireg: int, addr: int) -> None:
    """I<ireg> = ADDR. Uses R12"""
    p.iconst(12, addr)
    p.seti(ireg, 12)


def read_records(gen: Any, n: int, first: int) -> None:
    """N knobs from the frame (FASCIA's records: silt.program and spall.program read_knobs), the table's place (its word FIRST) and the
    constants in registers. R7 the slot's frame"""
    p, C, L = gen.p, gen.L.C, gen.L
    p.ld(9, L.t_word)
    PP.t146(p, 10, 9)
    p.st(C["k146"], 10)
    p.iconst(12, PP.FRAME)
    p.iop(7, 12, "+", 10)
    at(gen.p, 1, L.tables + 4 * first)
    at(gen.p, 4, L.A["eff"])
    for r, x in ((2, 2), (3, -4), (6, 0xFF), (15, 0)):
        p.iconst(r, x)
    p.fconst(14, 0.502)

    def scaled() -> None:
        p.float_(4, 4, 15)
        p.fop(4, 4, "*", 5)
        p.fop(4, 4, "+", 14)
        p.trunc(4, 4)

    def opt() -> None:
        p.mul_ssi(4, 4, 8)
        p.lsh(4, 4, -7)
        p.iop(8, 8, "-", 13)
        p.iop(4, 4, "MIN", 8)

    def one() -> None:
        for r in (10, 9, 8, 5):                    # its place in the frame, its top, its options, its scale
            p.ldpost(r, 1)
        p.iop(0, 10, "+", 7)
        p.iop(1, 0, "AND", 2)
        p.iop(0, 0, "AND", 3)
        p.seti(3, 0)
        p.ldi(4, 0, 3)
        p.ifz(1, "NE", lambda: p.lsh(4, 4, -16))
        p.lsh(4, 4, -8)
        p.iop(4, 4, "AND", 6)
        p.iop(4, 4, "MIN", 9)
        p.ifz(5, "NE", scaled)
        p.ifz(8, "NE", opt)
        p.float_(4, 4, 15)
        p.stpost(4, 4)
    p.loop_par(11, n, one, 13)
