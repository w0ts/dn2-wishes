"""The send reverb's BOOST (2026-12-23, the User: "i wish the reverb could be louder compared to the dry signal ... we
have knob H that is not used"; "all reverbs in the send (so our long, fdn8 and stock). we just had a post gain/boost
knob"; "0 +12db, and you can do it in increments of 3db").

**What it does.** The Reverb page's place H (empty on stock 1.12's page: its record list holds 0 there) is BOOST: a
gain on the send reverb's wet output, 0, +3, +6, +9 or +12 dB, whatever the reverb's TYPE (STOCK, FDN8, LONG). The
reverb writes its block into the FX bus's output pair; BOOST multiplies that pair by the step's gain before the bus
goes on (it then adds the return to the mix with the page's VOL, as ever). Step 0 (every project that never turned H,
and every project saved before this build) runs no multiply: the call is exactly today's.

**Where it runs.** The FX bus calls the reverb with `CJUMP (DB)` at sw 0x1c1d11 (dnfw.waverider.dsp.REVERB_SITE_SW).
That CJUMP's target is wr_rvboost (this text, at the end of xdly.asm's span: FDN8's own span had 86 B left, XDLY's
host span ~240 B). It reads the step (the high byte of the Reverb engine's change word, design.EX: csrc/fxpage
fxp_words w[6]; 0 until the ColdFire sends it, and a load's page writes 0 there):

- step 0: JUMP wr_fdn8 (dnfw.waverider.dsp.FDN8_SW), entered exactly as the bus's CJUMP entered it until now (R4, R8,
  R12 and the frame untouched; only R0 and ASTAT, the C convention's scratch, moved). wr_fdn8 returns to the bus.
- step 1..4: a C call of wr_fdn8 (CJUMP with the frame and the return address pushed, as stock's C code makes it, R4
  R8 R12 untouched), which runs the stock reverb, FDN8 or LONG and returns here; then the step read again, its gain
  G (GAINS, float32: 2^(s>>1), x sqrt(2) for an odd s), out L and out R (the bus's I/O descriptor IO + 0xc, 32
  floats each) each x G in place, and the C return to the bus. Only the C convention's scratch registers are used
  (R0 R1 R2 R4 R8 R12, I4, I12, ASTAT), so the bus finds every other register as it left it.

**Number format.** The FX bus is float32 end to end (the reverb's output, the return, the main bus), so a boosted
sample cannot wrap; the gain's x 2 and x 4 are exact (an exponent step), x sqrt(2) and x 2 sqrt(2) round once. The
output stage's own float -> integer conversion takes the mix as it always has (it already takes a full VOL on a loud
reverb).

**Cost** (a block, the SHARC runner's count): step 0, 4 instructions and one DDR read more than before; steps 1..4,
GATE_COST at most (the two 32-sample loops, 3 instructions a sample).
"""

from __future__ import annotations

import math
import struct

from . import design as D

LABEL = "wr_rvboost"                 # (dnfw.waverider.dsp.reverb_cjump: the CJUMP's target, by loader._label_sw)
EX = D.EX                            # the Reverb engine's change word (csrc/fxpage fxp_words w[6]): the step in bits 24..31
SHIFT = 24
STEPS = 5                            # 0, +3, +6, +9, +12 dB
STEP_MAX = STEPS - 1
DB_STEP = 3
IO = 0x257E6C                        # the FX bus's I/O descriptor: + 0xc -> {out L, out R}
IO_OUT = IO + 0xC
BLOCK = D.BLOCK
F_ONE, F_SQRT2 = 0x3F800000, 0x3FB504F3
GATE_COST = 260                      # instructions a block at most with a step > 0 (the runner checks it: boost step)


def f32(bits: int) -> float:
    return struct.unpack("<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]


def gain_bits(step: int) -> int:
    """the float32 bits of the step's gain, as the code makes it: 1.0 or sqrt(2), then SCALB by step >> 1"""
    s = max(0, min(STEP_MAX, step))
    base = F_SQRT2 if s & 1 else F_ONE
    return base + ((s >> 1) << 23)


GAINS = tuple(gain_bits(s) for s in range(STEPS))
assert [round(20 * math.log10(f32(g)), 2) for g in GAINS] == [0.0, 3.01, 6.02, 9.03, 12.04]


def step_of(word: int) -> int:
    """the step the code reads from the change word (held to STEP_MAX)"""
    return min((word & 0xFFFFFFFF) >> SHIFT, STEP_MAX)


def apply(block: list[float], step: int) -> list[float]:
    """the model: one output block x the step's gain, float32 as the code multiplies"""
    if step_of(step << SHIFT) == 0:
        return list(block)
    import numpy as np
    return [float(v) for v in (np.asarray(block, dtype=np.float32) * np.float32(f32(gain_bits(step))))]


def asm_lines(fdn8_sw: int) -> list[str]:
    """wr_rvboost's text (appended to xdly.asm by dnfw.xdly.program.host_program). Branch targets are written as the
    resolver wants them (scripts/sharc_resolve_jumps.py): `JUMP 0x0; // -> label.` and the return address's push"""
    L = LABEL
    lines = [
        "",
        "// wr_rvboost -- the send reverb's BOOST (dnfw.fdn8.boost; docs/design/effects/fdn8.md \"BOOST\"): the FX bus's",
        "// CJUMP to the reverb lands here. Step 0: wr_fdn8 as before. Steps 1..4: wr_fdn8 called, its output pair x the gain.",
        f".GLOBAL {L}.;",
        f"{L}.:",
        f"      R0 = DM({EX:#x});".ljust(40) + "// the Reverb engine's change word: the step in its high byte",
        f"      R0 = LSHIFT R0 BY -{SHIFT};",
        "      R0 = PASS R0;",
        f"      IF EQ JUMP {fdn8_sw:#x};".ljust(40) + "// step 0: wr_fdn8, entered as the bus's CJUMP entered it",
        "      NOP;",
        "      NOP;",
        "      NOP;",
        f"      CJUMP {fdn8_sw:#x} (DB);".ljust(40) + "// wr_fdn8 as a C call: the reverb (stock, FDN8, LONG)",
        "      DM(I7, M7) = R2;",
        f"      DM(I7, M7) = 0x0;".ljust(40) + f"// return address - 1: {L}_back. - 1",
        f".GLOBAL {L}_back.;",
        f"{L}_back.:",
        f"      R0 = DM({EX:#x});",
        f"      R0 = LSHIFT R0 BY -{SHIFT};",
        f"      R8 = {STEP_MAX:#x};",
        "      R0 = MIN(R0, R8);",
        f"      R1 = {F_ONE:#x};".ljust(40) + "// 1.0",
        f"      R4 = {F_SQRT2:#x};".ljust(40) + "// sqrt(2)",
        "      R8 = 0x1;",
        "      R8 = R0 AND R8;",
        "      IF NE R1 = PASS R4;".ljust(40) + "// an odd step: sqrt(2)",
        "      R8 = LSHIFT R0 BY -1;",
        "      F1 = SCALB F1 BY R8;".ljust(40) + "// x 2^(step >> 1): the gain",
        f"      R0 = DM({IO_OUT:#x});".ljust(40) + "// {out L, out R}",
        "      I4 = R0;",
        "      R2 = DM(1, I4);",
        "      R0 = DM(0, I4);",
        "      I4 = R0;",
        f"      LCNTR = {BLOCK:#x}, DO {L}_l. UNTIL LCE;",
        "      F0 = DM(0, I4);",
        "      F0 = F0 * F1;",
        f".GLOBAL {L}_l.;",
        f"{L}_l.:",
        "      DM(I4, M6) = F0;",
        "      I4 = R2;",
        f"      LCNTR = {BLOCK:#x}, DO {L}_r. UNTIL LCE;",
        "      F0 = DM(0, I4);",
        "      F0 = F0 * F1;",
        f".GLOBAL {L}_r.;",
        f"{L}_r.:",
        "      DM(I4, M6) = F0;",
        "      NOP;",
        "      I12 = DM(M7, I6);".ljust(40) + "// the C return to the bus",
        "      JUMP (M14, I12) (DB);",
        "      RFRAME;",
        "      NOP;",
        f".{L}..end:",
        f"      .type {L}.,STT_FUNC;",
    ]
    return lines
