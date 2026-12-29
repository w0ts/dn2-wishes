# SPDX-License-Identifier: AGPL-3.0-or-later
"""THRU's small DSL helpers (dnfw.thru.genie; as dnfw.loop.ops): a frame half, a shift by a register, 1/x, a knob, a choice, a table"""
from __future__ import annotations

from ..perc.dsl import Prog
from .words import FRAME, KNOBS, Layout


# -- (as dnfw.perc.program's, without its imports) ---------------------------------------------------------
def _half(p: Prog, d: int, at: int, off: int) -> None:
    """Rd = the 16-bit half at AT + R_OFF (bytes). Clobbers R0, R1, R12, I1"""
    p.iconst(12, at)
    p.iop(0, 12, "+", off)
    p.iconst(12, 2)
    p.iop(1, 0, "AND", 12)
    p.iconst(12, -4)
    p.iop(0, 0, "AND", 12)
    p.seti(1, 0)
    p.ldi(d, 0, 1)
    p.ifz(1, "NE", lambda: p.lsh(d, d, -16))
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


def _shift_by(p: Prog, d: int, s: int) -> None:
    """Rd = LSHIFT Rd BY Rs (Rs 0..31)"""
    p.e(f"R{d} = LSHIFT R{d} BY R{s};")
    if p.run:
        n = p.r[s] & 0xFFFFFFFF
        assert n < 32, hex(n)
        p.setR(d, p.r[d] << n)


def _recip(p: Prog, d: int, x: int, t: int) -> None:
    """Fd = 1 / Fx (Fx > 0): perc.machines._recip_inline (the seed, three Newton steps). Clobbers R12, Rt"""
    p.iconst(12, 0x7EF311C7)
    p.iop(d, 12, "-", x)
    for _ in range(3):
        p.fop(t, x, "*", d)
        p.fconst(12, 2.0)
        p.fop(t, 12, "-", t)
        p.fop(d, d, "*", t)


def _knob(p: Prog, L: Layout, d: int, name: str) -> None:
    """Rd = the knob's k, 0..127 (its slot's frame word >> 8). Needs C['k146']; clobbers R0, R1, R10, R12, I1"""
    slot = KNOBS[name][0]
    p.ld(10, L.C["k146"])
    _half(p, d, FRAME + 168 + 2 * slot, 10)
    p.lsh(d, d, -8)
    p.iconst(12, 127)
    p.iop(d, d, "MIN", 12)


def _choice(p: Prog, L: Layout, d: int, name: str) -> None:
    """Rd = the knob's choice, 0..n-1 (lampdesc's rule, through floats: exact for k x n < 2^24)"""
    n = len(KNOBS[name][1])
    _knob(p, L, d, name)
    p.float0(d, d)
    p.fconst(12, n / 128.0)
    p.fop(d, d, "*", 12)
    p.trunc(d, d)
    p.iconst(12, n - 1)
    p.iop(d, d, "MIN", 12)


def _table(p: Prog, L: Layout, d: int, table: int, idx: int) -> None:
    """Rd = the const word TABLE[R_IDX]. Clobbers R12, R13, I1"""
    p.lsh(13, idx, 2)
    p.iconst(12, L.a1 + table)
    p.iop(13, 12, "+", 13)
    p.seti(1, 13)
    p.ldi(d, 0, 1)


def _unit(p: Prog, L: Layout, d: int, k: int, scale: float) -> None:
    """Fd = Rk x SCALE (Rk an integer)"""
    p.float0(d, k)
    p.fconst(12, scale)
    p.fop(d, d, "*", 12)
