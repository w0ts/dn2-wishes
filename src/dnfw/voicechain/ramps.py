# SPDX-License-Identifier: AGPL-3.0-or-later
"""The straight ramps after the amp, two samples of one voice at once (docs/design/dsp-load/voice-chain.md, section 23): the pan of
the 16 voices in place of stock's loop (`pan`, wr_vp), and the right sides' volume, fade and pan (`ramp`, for right.tail).

A ramp is g, g + d, (g + d) + d ...: each step rounds, so a step of 2 d would not be stock's. In dual-data mode the first unit has
the even samples and the second the odd ones, and each adds d twice a turn: the second add of one is the step the other
also makes, so every gain is made by the same adds in the same order, and only the multiplies and the moves are halved.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import design as D

SIMD_ON, SIMD_OFF = ("BIT SET MODE1 0x200000;", "NOP;"), ("BIT CLR MODE1 0x200000;", "NOP;")
PAIRS = D.BLOCK // 2
# stock's pan (0x1c9ae7..0x1c9b30): I3 the buffers' table, I5 the outputs' (a pair of pointers a voice), I4 the gains, 7 words a voice
PAN_SW, PAN_BACK_SW = 0x1C9AE4, D.TAIL_SW        # `I4 = modify(I4, 0x354)`, 6 bytes: the JUMP's place
PAN_L = D.PAN_R - 0x1C0
PAN_FROM, PAN_LOOP_SW = 0x354, 0x1C9AE7


def _second(p: Prog, gain: int, step: int) -> None:
    """the second unit's gain one step on"""
    p.e(f"F3 = F{gain} + F{step};")
    p.e(f"S{gain} = R3;")


def ramp(p: Prog) -> None:
    """I2's block = I4's x a ramp: F0 its start, F12 its step. Uses R3 R4 R5 R8 R10, M4"""
    p.e("S12 = R12;")
    _second(p, 0, 12)
    p.e("M4 = 0x2;")
    p.e(f"R10 = {PAIRS - 1:#x};")
    for ln in SIMD_ON:
        p.e(ln)
    p.e("F8 = F0 + F12, R4 = DM(I4, M4);")
    p.e("F5 = F0 * F4, F0 = F8 + F12;")

    def pair() -> None:
        p.raw("      F8 = F0 + F12, R4 = DM(I4, M4);")
        p.raw("      F5 = F0 * F4, F0 = F8 + F12, DM(I2, M4) = R5;")
    p.loop_hw(None, pair, cnt=10)
    p.e("DM(I2, M4) = R5;")
    for ln in SIMD_OFF:
        p.e(ln)


# a pair of samples in four instructions: F1 F2 the gains left and right, F12 F13 their steps, F4 the samples; what a multiply
# made is stored in the next turn's first instruction. The second instruction's read is only there to make it a long one
# (gate_hwrules: the last eleven of a loop)
PAN = ("F8 = F1 + F12, DM(I3, M4) = R11;", "F14 = F1 * F4, F1 = F8 + F12, R15 = DM(0, I0);", "F10 = F2 + F13, DM(I2, M4) = R14;",
       "F11 = F2 * F4, F2 = F10 + F13, R4 = DM(I0, M4);")


def pan(p: Prog) -> None:
    """wr_vp, in the place of stock's pan loop (the block's length not 0): every voice's block x the left ramp and x the right one,
    into its two outputs. Free here: every data register but R9 (the block's length), I0..I5, M4: the chain's end sets what it reads"""
    voice, other = "wr_vp_voice", "wr_vp_stock"
    p.place("wr_vp")
    p.e(f"R0 = {D.BLOCK:#x};")
    p.e("COMP(R9, R0);")
    p.jump("NE", other)
    p.e(f"R5 = {PAN_L:#x};")
    p.e(f"R6 = {D.RAMP_STRIDE:#x};")
    p.e("I1 = I3;")
    p.e(f"R7 = {D.VOICES:#x};")
    p.e("M4 = 0x2;")
    p.place(voice)
    for ln in ("R8 = DM(I1, M6);", "R0 = DM(I5, M6);", "I2 = R0;", "R0 = DM(I5, M6);", "I3 = R0;"):
        p.e(ln)
    p.e("I0 = R5;")
    p.e("R1 = DM(0, I0);", "the left gain, its step")
    p.e("R12 = DM(2, I0);")
    p.e(f"R2 = DM({(D.PAN_R - PAN_L) // 4}, I0);", "the right one's")
    p.e(f"R13 = DM({(D.PAN_R - PAN_L) // 4 + 2}, I0);")
    p.e("I0 = R8;", "the voice's block")
    for gain, step in ((1, 12), (2, 13)):
        p.e(f"S{step} = R{step};")
        _second(p, gain, step)
    p.e(f"R3 = {PAIRS - 1:#x};", "(the loop's sums use R8 and R10)")
    for ln in SIMD_ON:
        p.e(ln)
    p.e("R4 = DM(I0, M4);")
    p.e(PAN[0].split(",")[0] + ";")
    for ln in PAN[1:]:
        p.e(ln)

    def pair() -> None:
        for ln in PAN:
            p.raw(f"      {ln}")
    p.loop_hw(None, pair, cnt=3)
    p.e("DM(I3, M4) = R11;")
    for ln in SIMD_OFF:
        p.e(ln)
    p.e("R5 = R5 + R6;")
    p.e("R7 = R7 - 1;")
    p.jump("NE", voice)
    p.jump_abs("", PAN_BACK_SW, "after stock's pan")
    p.place(other)                              # (another length, none seen: stock's loop)
    p.e("R0 = I4;")
    p.e(f"R2 = {PAN_FROM:#x};")
    p.e("R0 = R2 + R0;")                       # (`R0 = R0 + R2` is read as a longer one: gen_voicechain.check_widths)
    p.e("I4 = R0;", "the instruction the JUMP took the place of")
    p.jump_abs("", PAN_LOOP_SW, "stock's pan")
