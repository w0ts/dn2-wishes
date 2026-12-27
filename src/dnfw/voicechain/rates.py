# SPDX-License-Identifier: AGPL-3.0-or-later
"""Rate and bit reduction of two lanes while they are on in both, both at once (docs/design/dsp-load/voice-chain.md, section 15).

Rate reduction holds two samples, one taken every N + 1 samples, one every N + 2, and mixes them by what is left of the rate after
N. Stock counts up from the last one taken and compares; here each count runs down to the next one, so the ALU's zero flag says
when: six instructions a sample (HOLD). The mix is stored one sample late, so the first store goes to the pair before the
block. Each lane has its own amount and counts, as in stock's state.

Bit reduction has no history: two roundings of the sample, to 2^n - 1 and 2^(n + 1) - 1 steps, mixed. Its factors of two are moved
into the constants (exact), and stock's +4 dB after it is in the same loop.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import design as D, pairs as PR

LAST = 0x42FE0000                               # 127.0
SRR_TABLE, BR_TABLE = 0x26E9C8, 0x26E7C8        # 128 words each, made at power-on: the rate, the bits
HELD, COUNT = (1, 2), (3, 4)                    # the rate reduction's state, in words
# x R4; the held samples R5 R6, their weights F3 F2; what is left to the next R0 R7, the periods R1 R14; R13 = 1
HOLD = ("R0 = R0 - R13, R4 = DM(I2, M4);", "IF EQ R0 = PASS R1, R5 = R4;", "R7 = R7 - R13;", "IF EQ R7 = PASS R14, R6 = R4;",
        "F8 = F3 * F5, F9 = F8 + F12;", "F12 = F2 * F6, DM(I3, M4) = R9;")


def _amount(p: Prog, own: int, settings: int) -> None:
    """each lane's amount (the state's first word) x 127, 0 to 127: F2; dual-data on"""
    PR._states(p, own, settings)
    PR._both(p, 0, 0, history=False)
    PR._simd(p, True)
    p.e("R1 = 0x0;")
    p.e("F0 = MAX(F0, F1);")
    p.e(f"R1 = {PR.ONE:#x};")
    p.e("F0 = MIN(F0, F1);")
    p.e(f"R1 = {LAST:#x};")
    p.e("F2 = F0 * F1;")


def _entry(p: Prog, r: int) -> None:
    """dual-data off: Rr = the word at the address Rr, in each lane"""
    p.e(f"I4 = R{r};")
    p.e(f"I2 = S{r};")
    p.e(f"R{r} = DM(0, I4);")
    p.e(f"S{r} = DM(0, I2);")


def rate(p: Prog, at: D.Right) -> None:
    kept = tuple(zip((5, 6, 9, 10), (*HELD, *COUNT), strict=True))
    settings = D.SETTINGS_AT["SRR"]
    _amount(p, D.SRR, settings)
    p.e("R2 = TRUNC F2;")
    p.e("R4 = LSHIFT R2 BY 2;")
    p.e(f"R7 = {SRR_TABLE:#x};")
    p.e("R4 = R7 + R4;")
    PR._simd(p, False)
    _entry(p, 4)
    PR._states(p, D.SRR, None)
    for r, word in kept:
        PR._both(p, r, word)
    p.e(f"I2 = {at.work + PR.BLOCK:#x};")
    p.e(f"I3 = {at.work + PR.BLOCK - 8:#x};")
    p.e("M4 = 0x2;")
    PR._simd(p, True)
    p.e("R15 = TRUNC F4;")
    p.e("F3 = FLOAT R15;")
    p.e("F2 = F4 - F3;")
    p.e(f"R1 = {PR.ONE:#x};")
    p.e("F3 = F1 - F2;")
    p.e("R13 = 0x1;")
    p.e("R1 = R13 + R15;")
    p.e("R14 = R1 + R13;", "the two periods")
    for left, period, count in ((0, 1, 9), (7, 14, 10)):
        p.e(f"R{left} = R{period} - R{count};")
        p.e(f"R{left} = MAX(R{left}, R13);")
        p.e(f"R{left} = R13 + R{left};")
        p.e(f"R{count} = PASS R{count};")
        p.e(f"IF EQ R{left} = PASS R13;", "it takes the block's first sample")
    p.e("R8 = 0x0;")
    p.e("R12 = 0x0;")
    end = p.label("hwend")
    p.e(f"LCNTR = {D.BLOCK:#x}, DO {end}. UNTIL LCE;")
    for ln in HOLD[:-1]:
        p.raw(f"      {ln}")
    p.lines += [f".GLOBAL {end}.;", f"{end}.:"]
    p.raw(f"      {HOLD[-1]}")
    p.e("F9 = F8 + F12;")
    p.e("DM(I3, M4) = R9;")
    p.e("R4 = 0x0;")
    for left, period, count in ((0, 1, 9), (7, 14, 10)):        # stock's count: from the last one taken, 0 when one is due
        p.e(f"R{count} = R{period} - R{left};")
        p.e(f"R{count} = R{count} + R13;")
        p.e(f"COMP(R13, R{left});")
        p.e(f"IF EQ R{count} = PASS R4;")
    PR._simd(p, False)
    PR._states(p, D.SRR, None)
    for r, word in kept:
        PR._back(p, r, word)


def bits(p: Prog, at: D.Right) -> None:
    """the block of pairs through bit reduction and stock's gain"""
    f = PR._Loop(p, "br")
    settings = D.SETTINGS_AT["BR"]
    _amount(p, D.BR, settings)
    p.e("R3 = TRUNC F2;")
    p.e("F1 = FLOAT R3;")
    p.e("F2 = F2 - F1;", "between two words of the table")
    p.e("R4 = LSHIFT R3 BY 2;")
    p.e("R3 = R3 + 1;")
    p.e("R1 = 0x7f;")
    p.e("R3 = MIN(R3, R1);")
    p.e("R5 = LSHIFT R3 BY 2;")
    p.e(f"R7 = {BR_TABLE:#x};")
    p.e("R4 = R7 + R4;")
    p.e("R5 = R7 + R5;")
    PR._simd(p, False)
    _entry(p, 4)
    _entry(p, 5)
    PR._ends(p, at)
    PR._simd(p, True)
    p.e(f"R1 = {PR.ONE:#x};")
    p.e("F3 = F1 - F2;")
    p.e("F3 = F3 * F4;")
    p.e("F2 = F2 * F5;")
    p.e("F2 = F2 + F3;", "the bits")
    p.e("R3 = TRUNC F2;")
    p.e("F4 = FLOAT R3;")
    p.e("F2 = F2 - F4;", "how much of one bit more")
    p.e("F5 = F1 - F2;")
    p.e("R6 = -R3;")
    p.e("F4 = SCALB F2 BY R6;", "that x 2^-n: x 2 x 2^-(n + 1)")
    f.put("wb", 4)
    p.e("R6 = R6 + 1;")
    p.e("F5 = SCALB F5 BY R6;")
    f.put("wa", 5)
    f.const("half", PR.HALF, 7)
    p.e("R8 = 0x1;")
    for name, r in (("la", 9), ("lb", 10)):
        if name == "lb":
            p.e("R3 = R3 + 1;")
        p.e(f"R{r} = LSHIFT R8 BY R3;")
        p.e(f"R{r} = R{r} - R8;")
        p.e(f"F{r} = FLOAT R{r};", "steps")
        p.e(f"F{r} = F{r} * F7;")
        f.put(name, r)
    f.const("one", PR.ONE, 12)
    f.const("gain", D.GAIN_IN, 11)
    p.e("R0 = DM(I2, M4);", "the first sample's half")
    p.e("F0 = CLIP F0 BY F12;")
    p.e("F0 = F0 + F12;")
    for name, steps, r in (("a", 9, 2), ("b", 10, 3)):
        p.e(f"F1 = F0 * F{steps};")
        p.e("F1 = F1 + F7;")
        p.e("R1 = TRUNC F1;")
        p.e(f"F{r} = FLOAT R1;")
        f.put(name, r)
    f.run()
