# SPDX-License-Identifier: AGPL-3.0-or-later
"""A machine's knobs from the frame's record, in fewer cycles than DN2-Rift's half-word reads (strata_fast.py, organ_fast.py)."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple

from .dual import one
from .fascia import program as FP
from .perc.dsl import bits, f32, s32
from .perc.program import t146

FRAME_MID = 256                                # bytes from the record to I0: every knob's word within its short reach


class Knob(NamedTuple):
    offset: int                                # bytes from the record's start
    top: int
    scale: int                                 # the bits of what a knob of fewer than 128 steps is multiplied by; 0: none


def record(rides: Any) -> list[Knob]:
    """the knobs on the stock controls RIDES (their names in FASCIA's table)"""
    from .fascia import machines as FM
    out = []
    for ride in rides:
        _rid, slot, low, top = FM.SLOTS[ride]
        assert low == 0
        out.append(Knob(168 + 2 * slot, top, 0 if top == 127 else bits(f32(254.0 / (200 if top == 100 else 240)))))
    return out


def read(p: Any, t_word: int, knobs: list[Knob], store: Callable[[int], None], whole: Callable[[int], None] | None = None) -> None:
    """each knob's high byte, at most its top, as a float in F0 for STORE(j) (WHOLE(j): the whole number in R0, before that; they leave
    R4..R11 alone, but R8..R10 are theirs). A slot's record starts on an even word or between two: the knobs on the one half word and on the
    other go through an index register and a shift of their own"""
    p.ld(9, t_word)
    t146(p, 10, 9)
    p.iconst(11, FP.FRAME + FRAME_MID)
    p.iop(10, 11, "+", 10)                     # (its bit 1: the slot is odd)
    p.iconst(12, 2)
    p.iop(11, 10, "AND", 12)                   # 0 or 2
    p.iop(13, 10, "-", 11)
    p.seti(0, 13)                              # the knobs at 4n: this word
    p.iop(13, 10, "+", 11)
    p.seti(1, 13)                              # those at 4n + 2: the next one in an odd slot
    p.lsh(12, 11, 3)                           # 0 or 16
    p.iconst(13, -8)
    p.iop(6, 13, "-", 12)
    p.iconst(13, -24)
    p.iop(7, 13, "+", 12)
    p.iconst(4, 0xFF)
    p.iconst(5, 127)
    for j, (off, top, scale) in enumerate(knobs):
        at, i = divmod(off - FRAME_MID, 4)
        i //= 2
        p.ldi(0, at, i)
        p.e(f"R0 = LSHIFT R0 BY R{6 + i};")
        if p.run:
            p.setR(0, p.r[0] >> -s32(p.r[6 + i]))
        p.iop(0, 0, "AND", 4)
        if top == 127:
            p.iop(0, 0, "MIN", 5)
        else:
            p.iconst(12, top)
            p.iop(0, 0, "MIN", 12)
        if scale:
            one(p, ("flt", 0, 0))
            p.iconst(12, scale)
            p.fop(0, 0, "*", 12)
            p.fconst(12, 0.502)
            p.fop(0, 0, "+", 12)
            p.trunc(0, 0)
        if whole:
            whole(j)
        one(p, ("flt", 0, 0))
        store(j)
