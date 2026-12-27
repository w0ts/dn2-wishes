# SPDX-License-Identifier: AGPL-3.0-or-later
"""A RIFT voice's knobs read in fewer cycles (JUNCTION's, LIGATURE's: their read_knobs' `one`, bit for bit): the frame's words of
all of them unpacked in one loop, then each put in its place, instead of a record from DDR a knob.

A record (organ.program _krec): the knob's halfword in the slot's frame words, its top, the number of its choices (0: none) and
its scale (0: the value as it is; else to 0..127). The value is the halfword's upper byte."""
from __future__ import annotations

from typing import Any

from ..perc.dsl import imm
from .junction_edges import lit
from .packed import run
from .perc import program as PP

STEP = 146                                 # bytes a slot in the frame's words
HALF_UP = 0.502                            # (junction.program read_knobs)


def records(words: list[int]) -> list[tuple[int, int, int, int]]:
    return [(words[k], words[k + 1], words[k + 2], words[k + 3]) for k in range(0, len(words), 4)]


def room(krec: list[tuple[int, int, int, int]]) -> int:
    """the words of L1 the read takes"""
    offs = [r[0] for r in krec]
    return 2 * ((max(offs) - min(offs)) // 4 + 2)


def read(p: Any, t_word: int, krec: list[tuple[int, int, int, int]], eff: int, at: int) -> None:
    """the knobs of slot DM(T_WORD) as floats into EFF; AT: room() words of L1 for it. Clobbers R0..R9, R12, R13, I1, I4"""
    first = min(r[0] for r in krec)
    base = PP.FRAME + first
    assert base % 2 == 0 and STEP % 4 == 2
    pairs = room(krec) // 2

    def value(off: int, top: int, n: int, scale: int) -> list[str]:
        out = [f"F0 = DM({(off - first) // 2}, I4)"]
        if top != 127:
            out += [f"R1 = {lit(float(top))}", "F0 = MIN(F0, F1)"]
        if scale:
            out += [f"R1 = {imm(scale)}", "F0 = F0 * F1", f"R1 = {lit(HALF_UP)}", "F0 = F0 + F1", "R0 = TRUNC F0",
                    "F0 = FLOAT R0 BY R6"]
        if n:                                  # (value n) >> 7: under n, as the value is at most 127
            assert n <= 128
            out += [f"R1 = {lit(n / 128)}", "F0 = F0 * F1", "R0 = TRUNC F0", "F0 = FLOAT R0 BY R6"]
        return [*out, "DM(I1, M6) = F0"]
    run(p, [f"R9 = DM({imm(t_word)})", "R12 = LSHIFT R9 BY 7", "R13 = LSHIFT R9 BY 4", "R12 = R12 + R13", "R13 = LSHIFT R9 BY 1",
            "R12 = R12 + R13", f"R13 = {imm(base)}", "R12 = R12 + R13", "R5 = 0x2", "R5 = R12 AND R5", "R1 = -0x4", "R12 = R12 AND R1",
            "I1 = R12", f"R8 = {imm(at)}", "I4 = R8", "R8 = R8 + R5", "R8 = R8 + R5", f"R7 = {pairs:#x}", "R6 = 0x0",
            "TWO:", "R0 = DM(I1, M6)", "R1 = LSHIFT R0 BY 16", "R1 = LSHIFT R1 BY -24", "R2 = LSHIFT R0 BY -24",
            "F1 = FLOAT R1 BY R6", "F2 = FLOAT R2 BY R6", "DM(I4, M6) = F1", "DM(I4, M6) = F2", "R7 = R7 - 1", "IF NE JUMP TWO",
            "I4 = R8", f"I1 = {imm(eff)}", *[x for r in krec for x in value(*r)]])
