"""FM TONE's savings (DN2_STOCKOPT; docs/research/sharc/stock-machines.md sections 4, 9 and 11).

**fmtone-mix**: the render's mix loop (sw 0x1c5762, 64 samples at 96 kHz, every voice). Stock, per sample:

    a = g1 * C;  b = g1 * X;  g1 = g1 - d;  s1 = b + a;  c = g2 * Y;  s2 = c + s1;  e = g2 * Z;  g2 = d + g2;  s3 = e + s2

and it stores a, s1, s2 and s3 one after the other at the same word of the 96 kHz buffer (DDR 0x804ace90, the halver's
input): only s3 is ever read. 19 instructions a sample. The rewrite does the same operations on the same operands in the
same order, every intermediate in a register as in stock, and stores s3 once: 6 instructions a sample, software-pipelined
(the next sample's a and b computed in this one's last instructions; the last sample after the loop). C is operator 0's buffer (I0), X (I4), Y (I5, copied to I1: a multifunction's move goes through
I0..I3, dnfw.perc.mf) and Z (I2) are the algorithm's choice, the store goes through I3; M6 = 1.

Stock's setup before the loop is kept word for word (sw 0x1c5745..0x1c575c and its `I0 = 0x25e1e8`), all but `I2 =
modify(I3, M5)`: I2 keeps Z's pointer, the loop's. After the loop (sw 0x1c5796, reached by a JUMP; the rest of the span is
NOPs) stock reads R4 (kept, see below), M13 and I15, then restores R3, R5 .. R7, R9 .. R11, R13 .. R15, I0 .. I3, I5, I10,
I11, I14, I15 from the stack and returns; R0, R1, R2, R8, R12, I1 (restored), I4, I12 (loaded) and I13 it never reads.
I13: stock leaves it at the buffer's end, the rewrite at its start (the caller and the halver set their own, measured by
the proof: every output word equal).
"""

from __future__ import annotations

import functools
import json
import pathlib

from . import Patch, Saving

MIX_SW, MIX_END = 0x1C5745, 0x1C5796
MIX_RETURN = 0x1C57D1                   # the render 0x1c54c7's RETURN's last delay slot (RFRAME): its only way out
# stock's 162 bytes there (load order), checked against the image by the build
MIX_STOCK = bytes.fromhex(
    "ff713f88089208000c0fa13ef7e43f71130e0c04010fa03e2da102a000008800be410804422012c9be0413ea0808be0400e90000100f2500e8e100"
    "0c8040310090913e71130f1000b0979c993f71938d1c0cfe7188091821fe710888c010b095be5b000600003e0113002c0c3e010800c010be5300"
    "800000be57000600003f71138e2c0cbf71888982123e010800c010be51008000003e71800e0000ff7100080000")
KEEP = ((0, 46), (52, 58))              # stock's setup: sw 0x1c5745..0x1c575c, then `I0 = 0x25e1e8` (0x1c575f..0x1c5762)
NOP16 = bytes.fromhex("0100")           # the firmware's own 16-bit NOP (dnfw.waverider.dsp.NOP16)
JUMP_BY = 5                             # the last instruction's `JUMP (PC, 5)`: to MIX_END

_LOOP = """
I1 = I5;
R3 = R4;
F4 = DM(I0, M6);
F5 = DM(I4, M6);
F6 = DM(I1, M6);
F12 = F1 * F4, F7 = DM(I2, M6);
F9 = F1 * F5;
LCNTR = {count}, DO .so_mix_end UNTIL LCE;
F1 = F1 - F8, F5 = DM(I4, M6);
F10 = F2 * F6, F14 = F9 + F12, F4 = DM(I0, M6);
F11 = F2 * F7, F15 = F10 + F14, F6 = DM(I1, M6);
F12 = F1 * F4, F13 = F11 + F15, F7 = DM(I2, M6);
F9 = F1 * F5, DM(I3, M6) = F13;
.so_mix_end:
F2 = F8 + F2;
F1 = F1 - F8;
F10 = F2 * F6, F14 = F9 + F12;
F15 = F10 + F14, R4 = R3;
F12 = F2 * F7;
F2 = F8 + F2;
F0 = F12 + F15;
DM(I3, M6) = F0;
I13 = I3;
LCNTR = 64;
JUMP (PC, {jump});
"""
# R4 is stock's F4 = F0 * F12 (the mix's new target), stored into the voice's state after the loop (sw 0x1c579d): kept in R3
# (restored from the stack after that store), F4 holds C. Samples 0..62 in the loop, per sample n, with a_n = F12 and
# b_n = F9 made before it, F6 = Y_n, F7 = Z_n loaded:
#   g1 -= d (X_{n+1});  c_n, s1_n = b_n + a_n (C_{n+1});  e_n, s2_n = c_n + s1_n (Y_{n+1});
#   a_{n+1}, s3_n = e_n + s2_n (Z_{n+1});  b_{n+1}, store s3_n;  g2 = d + g2
# sample 63 after it, without the next sample's loads and products: no word past a buffer is read, and the operations are
# exactly stock's 64 x 9, so the sticky status is stock's; the last ALU operation is s3_63 and the last multiplication
# e_63, each on its own as in stock, so ASTAT's ALU and multiplier flags are stock's too (`R3 = R4` is a fixed-point PASS
# the float operations after it overwrite; `R4 = R3` rides as a register transfer, no flag).
# What the render leaves at its RETURN is stock's (scripts/stockopt_exits.py compares it): R0 = s3_63 and R12 = e_63 (in
# F0 and F12, as stock's last iteration leaves them), I13 = I3 at the buffer's end (stock's fourth store pointer, I13,
# walks the same words: M5 = 0 makes I1 = I2 = I3, and `I13 = I3` at 0x1c56fc, on every path here), LCNTR = 64 (stock's count; the loop here
# runs 63).
ASM = {"mix": _LOOP.format(count=63, jump=JUMP_BY),
       "mix-broken": _LOOP.format(count=61, jump=JUMP_BY)}  # the control: two samples never written


@functools.cache
def _code() -> dict:
    return json.loads(pathlib.Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))


def _mix(name: str) -> list[Patch]:
    rec = _code()[name]
    loop = bytes.fromhex(rec["load_hex"])
    head = b"".join(MIX_STOCK[a:b] for a, b in KEEP)
    jump_sw = MIX_SW + (len(head) + len(loop)) // 2 - rec["widths"][-1]
    if jump_sw + JUMP_BY != MIX_END:
        raise ValueError(f"the mix's JUMP at sw {jump_sw:#x} does not land on {MIX_END:#x}")
    pad = len(MIX_STOCK) - len(head) - len(loop)
    if pad < 0 or pad % 2:
        raise ValueError(f"the mix does not fit stock's {len(MIX_STOCK)} bytes")
    return [Patch(MIX_SW, MIX_STOCK, head + loop + NOP16 * (pad // 2))]


SAVINGS = {
    "fmtone-mix": Saving("FM TONE's mix loop: s3 stored once, 6 instructions a sample instead of 19",
                         patches=lambda: _mix("mix"), broken=lambda: _mix("mix-broken"),
                         exits=lambda: (MIX_RETURN,)),
}


# -- fmtone-op2: the two-input operator's loop (sw 0x1c3997, 64 samples) ---------------------------------------------
#
# Stock, per sample (25 instructions): p' = p + inc; m1 = d1 x1; m2 = d2 x2; s = m2 + m1; d1 += st1; si = trunc s;
# d2 += st2; th = fext(p + si, 0:24); idx = th >> 16; fr = fext(th, 0:16); frs = float(fr) * 2^-16; t0, t1 = T[idx],
# T[idx + 1]; y = frs (t1 - t0) + t0; out[n] = y; neg = -y; lout[n] = lev neg; lev += stl; p = fext(p', 0:24).
# The rewrite does those operations on the same operands, in an order the data allows, in 19 instructions:
# - `float(fr) * 2^-16` becomes `FLOAT fr BY -16`: fr < 2^16 converts exactly and scaling by a power of two is exact
#   (no result under 2^-16 but 0), so the word is the same;
# - the two table reads use pre-modify addressing (`DM(M4, I2)`, `DM(M4, I0)` with I0 = I2 + 4,
#   the next word in byte addresses, set once through R3 and R5: selas writes `Id = MODIFY (Is, Mm)` with a
#   relocation), so the
#   `I0 = modify(I2, M4)` of each sample goes;
# - additions and multiplications whose operands stock writes in the other order (m1 + m2, R12 + si) are IEEE / two's
#   complement commutative.
# What the function leaves is stock's: R0, R1, R2 (d2, d1, lev after 64 steps; callers push R0 as an argument),
# R8 = R12 = the new phase (stored at +2), M4 = the last index, R4, R14, R15 (stock's copies of +27, +7, +26); I0, I1,
# I3, I5, R3, R5 .. R7, R9 .. R11, R13 are restored from the stack by stock's exit. The multiplier's flags are stock's
# (the last product is the level's), and so are the ALU's and the shifter's: stock's code from the loop's end to the
# RETURN computes nothing, the last ALU operation is stock's `F2 = F9 + F2` and the last shift stock's fext(th, 0:16), on
# the same data, so ASTAT at the RETURN is stock's for every caller (the 24 direct calls of 0x1c3911 and any indirect
# one; the only branch into this range is stock's `JUMP IF SV` to its first word, kept). Scratch registers: at the 24
# call sites (and 0x1c37b4's 18) only R0 and R12 are read after a return, by some of them; both are stock's here.
# Sticky status: the same operations on the same data, plus FLOAT BY in place of FLOAT and a multiplication, neither
# of which can round, overflow or underflow.
OP2_SW, OP2_END = 0x1C3971, 0x1C39DC
OP2_RETURN = 0x1C3A0E                   # 0x1c3911's RETURN's last delay slot (RFRAME): its only way out
OP2_STOCK = bytes.fromhex(
    "fe71bf08fe713f08080f803c00000d0f8037000008989c000898150908981e0a08920707089208013e6288d7e2293e6208daf12b3e6213e898"
    "0908929f083e600816402a3e60931bb80ba8cf000c80404200be590004c715be5313041806930108033e0210308500880136168801b1118c01"
    "60d68801a0108001c6163e02103066003e020078c6f0fe703f123e021020360033ca3e0113003d05be0400a200007e5180010000be410006"
    "0000be700806c3263e01130056063e0108006316be5b008300003e010a0060253e0113002505be5788829212")
OP2_KEEP = ((0, 14), (20, 76))          # stock's set-up: sw 0x1c3971..0x1c3978, then 0x1c397b..0x1c3997
_OP2 = """
R13 = -16;
R3 = I2;
R5 = 4;
R3 = R3 + R5;
I0 = R3;
LCNTR = {count}, DO .so_op2_end UNTIL LCE;
R6 = R12 + R7, F5 = DM(I4, M6);
F5 = F1 * F5, F3 = DM(I1, M6);
F3 = F0 * F3;
F8 = F5 + F3;
R8 = TRUNC F8;
R8 = R12 + R8;
R8 = FEXT R8 BY 0:24;
R12 = FEXT R6 BY 0:24;
R3 = LSHIFT R8 BY -16;
F1 = F11 + F1, M4 = R3;
R8 = FEXT R8 BY 0:16;
F5 = FLOAT R8 BY R13, R3 = DM(M4, I2);
F0 = F10 + F0, R6 = DM(M4, I0);
F6 = F6 - F3, R8 = R12;
F6 = F5 * F6;
F6 = F6 + F3;
F6 = -F6, DM(I5, M6) = R6;
F6 = F2 * F6;
.so_op2_end:
F2 = F9 + F2, DM(I3, M6) = R6;
"""
# registers in the loop: R12 phase, R7 inc, R13 = -16, F1 / F11 d1 and its step, F0 / F10 d2, F2 / F9 the level; I4, I1
# the inputs, I2 the table, I0 = I2 + 4 (one word on), I5 / I3 the outputs; R6 p + inc, then t1 .. lev neg; F5 x1, m1, then the
# fraction; F3 x2, m2, the index, then t0; R8 s .. the fraction's integer. R4, R14, R15 (stock's copies, stored after
# the loop) are not touched. `R8 = R12` rides as a register transfer (no flags) on `F6 = F6 - F3`, after R8's last
# read and R12's last write of the sample: a PASS after the loop would leave the phase's ALU flags, not stock's.
ASM["op2"] = _OP2.format(count=64)
ASM["op2-broken"] = _OP2.format(count=63)              # the control: the last sample never written


def _op2(name: str) -> list[Patch]:
    rec = _code()[name]
    code = bytes.fromhex(rec["load_hex"])
    lit = 2 * rec["widths"][0]                         # `R13 = -16`, in place of stock's `R13 = 0x37800000`
    a, b = OP2_KEEP
    new = OP2_STOCK[a[0]:a[1]] + code[:lit] + OP2_STOCK[b[0]:b[1]] + code[lit:]
    pad = len(OP2_STOCK) - len(new)
    if pad < 0 or pad % 2:
        raise ValueError(f"the operator's loop is {len(new)} bytes, stock's {len(OP2_STOCK)}")
    if pad > 6:                                      # at most 3 NOPs a call (they replace the `R8 = R12` after the loop)
        raise ValueError(f"{pad // 2} NOPs to run each call: end the code with a JUMP instead")
    return [Patch(OP2_SW, OP2_STOCK, new + NOP16 * (pad // 2))]


SAVINGS["fmtone-op2"] = Saving("FM TONE's two-input operator loop: 19 instructions a sample instead of 25",
                               patches=lambda: _op2("op2"), broken=lambda: _op2("op2-broken"),
                               exits=lambda: (OP2_RETURN,))
