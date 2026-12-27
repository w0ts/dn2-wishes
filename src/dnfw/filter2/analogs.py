# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2's ANALOG types on two lanes at once (docs/design/dsp-load/voice-chain.md, section 24): what filter2.twos (two mono voices) and
filter2.right (a voice's two sides) share. The loops are in the models' own units (dnfw.engines.analog2.filters.twos).

A lane's knobs, envelope and cutoffs are made by a2f's slot work as ever, run with a model that does not exist: it then
filters nothing and leaves what the filter would have taken. The mono pass skips a voice whose input and state are all zeros; a lane
like that is filtered here and stays the same zeros (the worst case counts, and the test would cost every pair)."""

from __future__ import annotations

from ..engines.analog2.filters import models as M, program as AP, twos as AT
from ..perc.dsl import Prog
from . import design as D, program as P

C = D.C
NO_MODEL = len(M.MODELS)
FIRST = 7                                       # TYPE 7..11: the models in their order
LP24_KNOBS = (26, 50)                           # MODE 1 is this span of the knob: trunc(5 G / 127)
_MID = AT.W["res"]                              # I3 stands here (+ 4 for lane B)


def _word(name: str) -> int:
    return (AT.W[name] - _MID) // 4


def lane(p: Prog, X: M.Ctx, slot_sw: int, states: int, side: int | None, word: int = 0) -> None:
    """slot C[s] as lane SIDE (0, 4; None: what the word WORD holds): its slot work on the state in STATES, then the lane's words"""
    def point() -> None:
        if side is None:
            p.ld(8, word)
            p.iconst(12, _MID)
            p.iop(8, 8, "+", 12)
        else:
            p.iconst(8, _MID + side)
        p.seti(3, 8)
        P._ptr(p, 8, states, AP.SLOT_BYTES.bit_length() - 1)
        p.seti(2, 8)
    p.known.clear()
    point()
    p.ldi(0, AP.C01, 2)
    p.sti(_word("cut0"), 3, 0)                  # the cutoff the last block ended on, below 0 when there is none
    P._analog_run(p, X, slot_sw, states, model=NO_MODEL)
    p.known.clear()
    point()
    p.ldi(0, _word("cut0"), 3)
    p.ldi(1, AP.C01, 2)
    p.fconst(12, 0.0)
    p.if_(0, "LT", 12, lambda: p.sti(_word("cut0"), 3, 1))      # (AP._filter's: this block's end)
    for name, of in (("gA", "gs"), ("gB", "ge"), ("res", "res"), ("mode", "mode"), ("zp", "zp")):
        p.ld(0, X.C[of])                        # (its two halves are over: gs is the first one's end, ge the second's)
        p.sti(_word(name), 3, 0)


def run(p: Prog, X: M.Ctx, half_sw: int, block: int) -> None:
    """both lanes through the model of C[typ], the pairs at BLOCK"""
    p.iconst(0, block)
    p.st(AT.BLOCK, 0)
    p.iconst(0, AT.HALVES)
    p.st(AT.COUNT, 0)
    p.ld(0, C["typ"])
    p.iconst(12, -FIRST)
    p.iop(0, 12, "+", 0)
    p.st(X.C["model"], 0)
    M.half_call(p, X, half_sw, "a2f.asm's models' one entry (wr_a2f_half)")
    p.known.clear()
    p.ibias.clear()
    p.iconst(0, 0)
    p.st(AT.COUNT, 0)                           # (still set when the model's lamp is not loaded)
