# SPDX-License-Identifier: AGPL-3.0-or-later
"""LIGATURE's maths in packed code (dnfw.rift.packed), for dnfw.rift.ligature_kernels: DN2-Rift's leaves (organ.program exp2f,
sin_turns, tanf; fascia.program recip) inline, the same operations on the same operands in the same order. TAG makes a text's
labels its own. Constants wait in a pool of L1 words by I0."""
from __future__ import annotations

from ..perc.dsl import bits, f32, imm
from .junction_edges import SEED, newton
from .ligature import program as LP
from .organ import live as OL
from .organ.program import EXP2_C, SIN_C

# the pool lies where these words of DN2-Rift's do (one after the other in its Layout): ligature_fast uses none of them after it is
# filled
POOL_AT = ("last", "ri")
_NAMES = sorted(n for n in LP.WORDS if POOL_AT[0] <= n <= POOL_AT[1])
CONST: dict[str, float] = {"zero": 0.0, "one": 1.0, "half": 0.5, "two": 2.0, "q": 0.25, "mq": -0.25, "mh": -0.5, "emin": -126.0,
                           "emax": 127.0, "twopi": float(OL.TWO_PI), "five": 5.0, "eight": 8.0, "four": 4.0,
                           **{f"e{j}": c for j, c in enumerate(EXP2_C)}, **{f"s{j}": c for j, c in enumerate(SIN_C)}}
assert len(CONST) <= len(_NAMES) <= 64
POOL_NAMES = frozenset(_NAMES)
PLACE = {n: j for j, n in enumerate(CONST)}
assert len(CONST) <= 32                    # (in reach beside a compute)


def lit(x: float) -> str:
    return imm(bits(f32(x)))


def K(name: str) -> str:
    return f"DM({PLACE[name]}, I0)"


def fill(base: int) -> list[str]:
    """the pool's words, and I0 on it"""
    return [f"I0 = {imm(base)}", f"I1 = {imm(base)}", *[x for c in CONST.values() for x in (f"R0 = {lit(c)}", "DM(I1, M6) = R0")]]


def exp2(tag: str) -> list[str]:
    """F15 = exp2f(F15). F12, F13, F14"""
    out = [f"F12 = {K('emin')}", f"COMP(F15, F12), F12 = {K('emax')}", f"IF LT JUMP XU{tag}", "F15 = MIN(F15, F12)",
           f"R13 = TRUNC F15, F12 = {K('zero')}", f"F14 = FLOAT R13 BY R12, F12 = {K('one')}", "COMP(F15, F14)",
           "IF LT F14 = F14 - F12", "IF LT R13 = R13 - 1", f"F15 = F15 - F14, F14 = {K('e6')}"]
    for j in range(5, -1, -1):
        out += [f"F14 = F14 * F15, F12 = {K(f'e{j}')}", "F14 = F14 + F12"]
    return [*out, "R12 = 0x7f", "R13 = R13 + R12", "R13 = LSHIFT R13 BY 23", "F15 = F14 * F13", f"XD{tag}:"]


def exp2_rare(tag: str) -> list[str]:
    return [f"XU{tag}:", "R15 = 0x0", f"JUMP XD{tag}"]


def sin_poly() -> list[str]:
    """F15 = the sine of F15 turns, within a quarter. F12, F13, F14"""
    return [f"F12 = {K('twopi')}", f"F15 = F15 * F12, F13 = {K('s4')}", f"F14 = F15 * F15, F12 = {K('s3')}",
            "F13 = F13 * F14", f"F13 = F13 + F12, F12 = {K('s2')}", "F13 = F13 * F14", f"F13 = F13 + F12, F12 = {K('s1')}",
            "F13 = F13 * F14", f"F13 = F13 + F12, F12 = {K('s0')}", "F13 = F13 * F14", "F13 = F13 + F12",
            "F14 = F15 * F14", "F14 = F14 * F13", "F15 = F15 + F14"]


def sin_fold() -> list[str]:
    """F15, within half a turn -> its sine"""
    return [f"F12 = {K('q')}", f"COMP(F15, F12), F12 = {K('half')}", "IF GT F15 = F12 - F15", f"F12 = {K('mq')}",
            f"COMP(F15, F12), F12 = {K('mh')}", "IF LT F15 = F12 - F15", *sin_poly()]


def sint() -> list[str]:
    """F15 = sin_turns(F15). F12, F13, F14"""
    return [f"F12 = {K('half')}", f"F14 = F15 + F12, F12 = {K('zero')}", "R13 = TRUNC F14",
            f"F13 = FLOAT R13 BY R12, F12 = {K('one')}", "COMP(F14, F13)", "IF LT F13 = F13 - F12", "F15 = F15 - F13", *sin_fold()]


def sint_unit() -> list[str]:
    """sint for F15 in 0 .. under 1.5: the floor of F15 + 0.5 is 0 or 1"""
    return [f"F12 = {K('half')}", f"F14 = F15 + F12, F12 = {K('one')}", "COMP(F14, F12)", "IF GE F15 = F15 - F12", *sin_fold()]


LOG2E = OL.LOG2E
INV_TWOPI = 0.159154943                    # (organ.program _o_sinf's)


def tan_low() -> list[str]:
    """F15 = tanf(F15) for F15 in 0 .. 1.2: sinf's k is 0 for it and for F15 + pi/2, the cosine is over 0.36 (organ.program tanf).
    F10, F11, F12, F13, F14, R9"""
    return [f"R11 = {lit(1.57079633)}", "F11 = F15 + F11", f"R12 = {lit(INV_TWOPI)}", "F10 = F15 * F12", "F15 = F11 * F12",
            *sin_fold(), "F11 = PASS F15", "F15 = PASS F10", *sin_poly(), f"R9 = {SEED}", "R9 = R9 - R11", f"F12 = {K('two')}",
            *newton(11, 9, 13, 12), "F15 = F15 * F9"]


def floor_sub(x: int, t: int, i: int, one: int) -> list[str]:
    """Fx -= floorf(Fx). Ft, Ri; F(one) 1.0"""
    return [f"R{i} = TRUNC F{x}", f"R{t} = 0x0", f"F{t} = FLOAT R{i} BY R{t}", f"COMP(F{x}, F{t})", f"IF LT F{t} = F{t} - F{one}",
            f"F{x} = F{x} - F{t}"]


def wrap(tag: str, x: int, t: int, i: int, one: int, below: bool = True) -> tuple[list[str], list[str]]:
    """live.wwrap(Fx), Fx just added up (the flags are its): (in line, out of the way). BELOW: it can be under 0"""
    under = [f"IF LT JUMP UN{tag}"] if below else []
    line = [*under, f"F{t} = F{x} - F{one}", f"IF GE JUMP OV{tag}", f"IN{tag}:"]
    rare = [f"OV{tag}:", f"F{x} = PASS F{t}", f"F{t} = F{x} - F{one}", f"IF LT JUMP IN{tag}", f"FL{tag}:",
            *floor_sub(x, t, i, one), f"JUMP IN{tag}"]
    if below:
        rare += [f"UN{tag}:", f"F{x} = F{x} + F{one}", f"IF GE JUMP IN{tag}", f"JUMP FL{tag}"]
    return line, rare


def u01(state: str) -> list[str]:
    """F15 = the next of the generator at STATE, 0 to 1. R12, R14"""
    return [f"R15 = {state}", "R14 = LSHIFT R15 BY 13", "R15 = R15 XOR R14", "R14 = LSHIFT R15 BY -17", "R15 = R15 XOR R14",
            "R14 = LSHIFT R15 BY 5", "R15 = R15 XOR R14", f"{state} = R15", "R15 = LSHIFT R15 BY -8", "R12 = -0x18",
            "F15 = FLOAT R15 BY R12"]


SAT = {"three": 14, "k27": 7, "k9": 5, "two": 6, "seed": 11}       # the registers sat() needs its constants in


def sat(tag: str) -> tuple[list[str], list[str]]:
    """F0 = live.sat(F0); SAT's registers hold its constants. F1, F2, F8, F9, F10, F12"""
    line = ["F8 = ABS F0", "COMP(F8, F14)", f"IF GT JUMP FT{tag}", "F1 = F0 * F0", "F8 = F7 + F1", "F12 = F1 * F5",
            "F12 = F7 + F12", "F8 = F0 * F8", "R1 = R11 - R12", *newton(12, 1, 13, 6), "F0 = F8 * F1", f"SD{tag}:"]
    rare = [f"FT{tag}:", "F0 = PASS F0", f"R0 = {lit(1.0)}", f"R1 = {lit(-1.0)}", "IF LT F0 = PASS F1", f"JUMP SD{tag}"]
    return line, rare


SAT_WORDS = [f"R14 = {lit(3.0)}", f"R7 = {lit(27.0)}", f"R5 = {lit(9.0)}", f"R6 = {lit(2.0)}", f"R11 = {SEED}"]
