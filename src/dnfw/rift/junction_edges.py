# SPDX-License-Identifier: AGPL-3.0-or-later
"""JUNCTION's branches in packed code (dnfw.rift.packed), for dnfw.rift.junction_fast: the same operations on the same operands in
the same order a value as DN2-Rift's (junction.program edge_fast), so the same bits.

A branch is a record of 15 words (REC). While a block renders, two of its words are not DN2-Rift's: NEXT, the address of the code
that does the branch after it, and SELF, where its own code's address is. A branch's code depends on what it is: PLAIN (no
junction), OFF (its junction does not conduct) or ON (it does), and which of these forms:
    d    its junction conducts one way (DIODE): the voltage itself against the threshold, not its magnitude
    t    page 4's TRANS: the threshold divided by 1 + 4 |v[0]| (RV holds that, for v[0] as it is)
    n    with TRANS, the branch moves v[0]: RV is worked out again
Each ends with a jump to the next branch's code. No count, no test of what the branch is. When a junction begins or stops
conducting it writes its new code's address at SELF.

Registers from branch to branch: F0 the last branch's current j (stored by the next one), F3 j x damp, F5 cos, F6 sin, I3 and I1
the nodes a and b (all of the branch that starts), I2 its NEXT, I12 the running code's; F4 SQ, R10 the noise, F11 1.0, R12 -31,
F14 the junctions' flow, I0 the voice, M4 the record's length."""
from __future__ import annotations

from ..perc.dsl import bits, f32, imm
from .junction import live as LV
from .junction import program as JP

REC = {n: k for k, n in enumerate(("a", "NEXT", "b", "j", "cond", "cc", "ss", "damp", "SELF", "th", "tl", "tr", "jit", "diode",
                                   "pj"))}
REC["rate"], REC["drop"] = REC["NEXT"], REC["SELF"]        # (before the block's branches start)
STRIDE = 15
RECORDS = JP.VOICE["j"]                    # the first one's word in the voice
assert RECORDS + STRIDE * JP.EM == JP.VOICE_WORDS and REC["a"] == REC["NEXT"] - 1 and REC["b"] == REC["NEXT"] + 1
# the five words before the voice (junction.program's `ps`, done with once a hit is built)
HALF, RV, FOUR, TWO = -5, -4, -3, -2
V0 = JP.VOICE["v"]
SEED = "0x7ef311c7"                        # 1 / x: this less x's bits, then r = r (2 - x r) three times (fascia.program _recip_body)


def lit(x: float) -> str:
    return imm(bits(f32(x)))


def ahead(name: str) -> str:
    """a word of the branch that starts (before NEXT is read) or of the one after (once it is)"""
    return f"DM({REC[name] - REC['NEXT']}, I2)"


def own(name: str) -> str:
    """a word of the running branch, once NEXT is read"""
    return f"DM({REC[name] - REC['NEXT'] - STRIDE}, I2)"


NEXT_A, NEXT_B = "I3 = DM(M7, I2)", "I1 = DM(M6, I2)"      # (M7 -1, M6 1)
LAST_J = f"{own('j')} = F0"
STEP = "I12 = DM(I2, M4)"
GO = "JUMP (M14, I12)"


def newton(x: int, r: int, t: int, two: int) -> list[str]:
    """Fr = 1 / Fx from the seed in Rr"""
    return [f"F{t} = F{x} * F{r}", f"F{t} = F{two} - F{t}", f"F{r} = F{r} * F{t}"] * 3


def rv() -> list[str]:
    """F9 = RV = 1 / (1 + 4 |v[0]|). Uses F7, F13, F15"""
    return [f"F7 = DM({V0}, I0)", f"F7 = ABS F7, F15 = DM({FOUR}, I0)", "F7 = F7 * F15", f"F7 = F11 + F7, F15 = DM({TWO}, I0)",
            f"R9 = {SEED}", "R9 = R9 - R7", *newton(7, 9, 13, 15), f"DM({RV}, I0) = F9"]


def plain(form: str) -> list[str]:
    return [f"PLAIN{form}:",
            "F8 = DM(0, I3)", "F15 = DM(0, I1)",
            f"F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, {LAST_J}",
            f"F2 = F1 * F4, {STEP}",
            "F8 = F2 * F5",
            f"F9 = F2 * F6, F15 = F8 - F13, F6 = {ahead('ss')}",
            f"F8 = F0 * F4, F7 = {ahead('damp')}",
            f"F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = {ahead('j')}",
            f"F8 = F0 * F4, F0 = F9 + F13, F5 = {ahead('cc')}",
            "F15 = F1 * F4, DM(0, I3) = F8",
            "F3 = F3 * F7, DM(0, I1) = F15",
            *(rv() if "n" in form else []),
            f"I3 = {ahead('a')}", f"I1 = {ahead('b')}", GO]


def _conduct(form: str) -> list[str]:
    """(a junction that has just begun to conduct) F9 = ad - tl over 0: the charge across, its nodes read again"""
    return [f"I3 = {own('a')}", f"I1 = {own('b')}", "F8 = DM(0, I3)", "F15 = DM(0, I1)", "F2 = F8 - F15", f"F7 = DM({HALF}, I0)",
            "F2 = F2 * F7", f"F7 = {own('tr')}", "F9 = F9 * F7", "F2 = CLIP F2 BY F9", "F8 = F8 - F2",
            "F15 = F15 + F2, DM(0, I3) = F8", "F14 = F14 + F2, DM(0, I1) = F15", *(rv() if "n" in form else [])]


def off(form: str) -> list[str]:
    ad = "F8 = PASS F8" if "d" in form else "F8 = ABS F8"
    if "n" in form:
        over = [f"{ad}, {NEXT_A}", *rv(), "F1 = F1 * F9"]
    elif "t" in form:
        over = [f"{ad}, F7 = DM({RV}, I0)", f"F1 = F1 * F7, {NEXT_A}"]
    else:
        over = [f"{ad}, {NEXT_A}"]
    return [f"OFF{form}:",
            "R9 = LSHIFT R10 BY 13", "R10 = R10 XOR R9, F8 = DM(0, I3)",
            "R9 = LSHIFT R10 BY -17", "R10 = R10 XOR R9, F15 = DM(0, I1)",
            f"F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, {LAST_J}",
            f"F2 = F1 * F4, {STEP}",
            "R9 = LSHIFT R10 BY 5", f"R10 = R10 XOR R9, F7 = {own('jit')}",
            "F8 = F2 * F5, F1 = FLOAT R10 BY R12",
            f"F9 = F2 * F6, F15 = F8 - F13, F2 = {own('th')}",
            f"F13 = F1 * F7, F6 = {ahead('damp')}",
            "F8 = F0 * F4, F7 = F11 + F13",
            f"F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = {ahead('j')}",
            f"F8 = F0 * F4, F0 = F9 + F13, F5 = {ahead('cc')}",
            "F15 = F1 * F4, DM(0, I3) = F8",
            "F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15",
            *over,
            f"F3 = F3 * F6, F6 = {ahead('ss')}",
            f"COMP(F8, F1), {NEXT_B}",
            f"IF GT JUMP FIRE{form}",
            GO,
            f"FIRE{form}:",
            "R9 = 0x1", f"{own('cond')} = R9", f"I3 = {own('SELF')}", f"R9 = &ON{form.replace('t', '')}", "DM(0, I3) = R9",
            f"F13 = {own('tl')}", "F9 = F8 - F13", f"IF LE JUMP LIT{form}", *_conduct(form),
            f"LIT{form}:", f"I3 = {ahead('a')}", f"I1 = {ahead('b')}", GO]


def on(form: str, off_at: str) -> list[str]:
    """OFF_AT: loads R9 with its OFF form's address"""
    again = rv() if "n" in form else []
    return [f"ON{form}:",
            "R9 = LSHIFT R10 BY 13", "R10 = R10 XOR R9, F8 = DM(0, I3)",
            "R9 = LSHIFT R10 BY -17", "R10 = R10 XOR R9, F15 = DM(0, I1)",
            f"F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, {LAST_J}",
            f"F2 = F1 * F4, {STEP}",
            f"F8 = F2 * F5, F7 = DM({HALF}, I0)",
            f"F9 = F2 * F6, F15 = F8 - F13, F6 = {ahead('ss')}",
            "F8 = F0 * F4",
            f"F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = {ahead('j')}",
            f"F8 = F0 * F4, F0 = F9 + F13, F5 = {ahead('cc')}",
            f"F15 = F1 * F4, F13 = {own('tl')}",
            "F2 = F8 - F15",
            "F9 = PASS F2" if "d" in form else "F9 = ABS F2",
            f"F2 = F2 * F7, F9 = F9 - F13, F7 = {own('tr')}",
            f"IF LE JUMP REST{form}",
            "R1 = LSHIFT R10 BY 5",
            f"F9 = F9 * F7, F7 = {ahead('damp')}",
            "F2 = CLIP F2 BY F9",
            "F8 = F8 - F2",
            "F15 = F15 + F2, DM(0, I3) = F8",
            "R10 = R10 XOR R1, DM(0, I1) = F15",
            f"F14 = F14 + F2, {NEXT_A}",
            f"F3 = F3 * F7, {NEXT_B}",
            *again, GO,
            f"REST{form}:",
            "DM(0, I3) = F8", "DM(0, I1) = F15", f"IF EQ JUMP HELD{form}",
            "R9 = 0x0", f"{own('cond')} = R9", f"I3 = {own('SELF')}", off_at, "DM(0, I3) = R9",
            f"HELD{form}:",
            "R1 = LSHIFT R10 BY 5", f"R10 = R10 XOR R1, {NEXT_A}", f"F7 = {ahead('damp')}", f"F3 = F3 * F7, {NEXT_B}",
            *again, GO]


def kinds(off_word: dict[str, str]) -> list[str]:
    """every form's code; OFF_WORD: where the block keeps the address of OFF ("" and "d") as its TRANS has it"""
    out = [*plain(""), *plain("n")]
    for d in ("", "d"):
        for t in ("", "t", "tn"):
            out += off(d + t)
        out += [*on(d, f"R9 = {off_word[d]}"), *on(d + "n", f"R9 = &OFF{d}tn")]
    return out


def link(entry: str, first_at: int, entry_at: int, off_word: dict[str, str]) -> list[str]:
    """a block's codes: each branch's address in the word before it says (FIRST the first one's; ENTRY what a sample jumps to:
    the same, or with TRANS the code that works out RV first). FIRST_AT, ENTRY_AT: their addresses. R13: the first record's NEXT,
    R5 v[0]'s address"""
    out = [f"R7 = DM({JP.VOICE['E']}, I0)", f"R3 = DM({JP.VOICE['trans']}, I0)",
            "R9 = &OFF", "R1 = &OFFt", "R3 = PASS R3", "IF NE R9 = PASS R1", f"{off_word['']} = R9",
            "R9 = &OFFd", "R1 = &OFFdt", "R3 = PASS R3", "IF NE R9 = PASS R1", f"{off_word['d']} = R9",
            f"R6 = {imm(entry_at)}", "IF EQ JUMP LINKED", f"R6 = {imm(first_at)}", "R9 = &TRANS", f"{entry} = R9",
            "LINKED:", "I2 = R13", f"R2 = {4 * STRIDE:#x}"]
    out += ["ONE:",
            "I3 = R6", f"{ahead('SELF')} = R6",
            f"F1 = {ahead('tr')}", "F1 = PASS F1", "IF LE JUMP NONE",
            f"R1 = {ahead('diode')}", "R1 = PASS R1", f"R1 = {ahead('cond')}", "IF NE JUMP DIODE",
            "R1 = PASS R1", "IF NE JUMP LIVE",
            f"R9 = {off_word['']}", "R3 = PASS R3", "IF EQ JUMP SET", "R8 = &OFFtn", "JUMP NODE",
            "LIVE:", "R9 = &ON", "R3 = PASS R3", "IF EQ JUMP SET", "R8 = &ONn", "JUMP NODE",
            "DIODE:", "R1 = PASS R1", "IF NE JUMP DLIVE",
            f"R9 = {off_word['d']}", "R3 = PASS R3", "IF EQ JUMP SET", "R8 = &OFFdtn", "JUMP NODE",
            "DLIVE:", "R9 = &ONd", "R3 = PASS R3", "IF EQ JUMP SET", "R8 = &ONdn", "JUMP NODE",
            "NONE:", "R9 = &PLAIN", "R3 = PASS R3", "IF EQ JUMP SET", "R8 = &PLAINn",
            "NODE:",                                       # (TRANS) R8 when one of its nodes is v[0], whose address is R5
            f"R1 = {ahead('a')}", "COMP(R1, R5)", "IF EQ R9 = PASS R8", f"R1 = {ahead('b')}", "COMP(R1, R5)", "IF EQ R9 = PASS R8",
            "SET:",
            "DM(0, I3) = R9", "R6 = PASS R13", "R13 = R13 + R2", "R1 = DM(I2, M4)", "R7 = R7 - 1", "IF NE JUMP ONE",
            "R9 = &EXIT", "I3 = R6", "DM(0, I3) = R9"]
    return out


def start(entry: str, base: int) -> list[str]:
    """a sample's branches: the registers, then the first one's code (BASE: the voice's address)"""
    rec = base + 4 * RECORDS
    return [f"I2 = {imm(rec + 4 * REC['NEXT'])}", f"R4 = {lit(LV.SQ)}", "R11 = 0x3f800000", "R12 = -0x1f", "R14 = 0x0",
            f"I3 = {ahead('a')}", f"I1 = {ahead('b')}", f"F3 = {ahead('j')}", f"F6 = {ahead('damp')}",
            f"F3 = F3 * F6, F6 = {ahead('ss')}", f"F5 = {ahead('cc')}", f"F0 = {own('j')}",
            f"R10 = DM({JP.VOICE['rng']}, I0)", f"I12 = {entry}", GO]
