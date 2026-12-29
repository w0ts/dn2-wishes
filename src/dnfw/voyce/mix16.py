"""(2.1.x stage 2) Voyce's grain loop (vendor/vy_asm.py `mix`, Voyce's own, AGPL-3.0-or-later) for the 16-bit sound.

What changes from Voyce's loop, and only that:
- the two samples a turn come as 16-bit words: `Rn = DM(M4, Ia) (SWSE)` (the modifier counts 16-bit words) and
  `Fn = FLOAT Rn`, so a and b are the sound times 32768; the next sample's pointer is 2 bytes on (I1 = x + 2);
- the fade w, its slope d and the slope's step eg are scaled by 2^-15 for the loop (and back when it stores them), so
  (a - (a - b) r) w is the sound's value exactly: a power-of-two scale changes no rounding (away from the denormals).
Ten instructions a sample became fourteen: the two loads left their multifunction lines. The loads are the 32-bit
Type 3b word (selache patch 0004: their only form), which a DO loop body may hold but not among its last two
instructions (selas refuses it there: stock 1.12's 180 DO loops never do), so the last load comes one line up.
"""
from __future__ import annotations

TWO_M15 = 0x38000000                 # 2^-15 as a float's bits
TWO_15 = 0x47000000                  # 2^15


def mix(keep: int, pad: int = 0) -> list[str]:
    """PAD > 0 (bench only, a cost measure, never built into a lamp): PAD NOPs a sample in the loop, the instruction
    count of a loop that takes its two samples out of 32-bit words instead of SWSE loads (selas drops the width).
    I5 -> the first place of a voice's list, R14 -> the mix (one word before its first sample); R0: 16 when any grain
    sounded, +1 when one has rung out and nobody sings there any more (Voyce's vy_mix)"""
    L = [".GLOBAL vy_mix.;", "vy_mix.:", "R2 = 0;", f"DM({keep:#x}) = R2;", f"DM({keep + 4:#x}) = R2;", "I0 = R14;",
         "vy_mix_p:", "R8 = DM(2, I5);", "R3 = 16;", "R8 = PASS R8;", "IF LE JUMP vy_mix_e;", "R8 = R8 - R3;",
         "DM(2, I5) = R8;", f"DM({keep:#x}) = R3;"]
    for k in range(4):
        n = f"vy_mix_n{k}"
        g = lambda i: f"DM({8 * k + i + 4}, I5)"              # noqa: E731,B023
        L += [f"R8 = {g(1)};", "R8 = PASS R8;", f"IF LE JUMP {n};", "R9 = LSHIFT R8 BY -16;          // where it begins in this frame",
              "R2 = 0xFFFF;", "R8 = R8 AND R2;", "R2 = 16;", "R2 = R2 - R9;", "R15 = MIN(R2, R8);", "R8 = R8 - R15;",
              f"{g(1)} = R8;", "R15 = PASS R15;", f"IF LE JUMP {n};",
              f"F8 = {g(0)};", f"R7 = {g(4)};", f"F12 = {g(6)};", "I4 = R7;                       // the recording (16-bit)",
              "R2 = TRUNC F8;", "R3 = 2;", "R3 = R7 + R3;", "I1 = R3;                       // and its next sample",
              "M4 = R2;", "F13 = FLOAT R2;", "R9 = LSHIFT R9 BY 2;", "R3 = I0;",
              "F4 = F8 - F13;                  // how far between, sample 0", "R3 = R3 + R9;", "F8 = F8 + F12;",
              "I2 = R3;                       // the mix, read ahead",
              "R11 = DM(M4, I4) (SWSE);", "F11 = FLOAT R11;", "R13 = DM(M4, I1) (SWSE);", "F13 = FLOAT R13;",
              "I3 = R3;                       // the mix, written", "F3 = F11 - F13;", "R2 = TRUNC F8;",
              f"R5 = {TWO_M15:#x};              // 2^-15: the fade's scale in the loop",
              f"F6 = {g(2)};", "F6 = F6 * F5;", "M4 = R2;", "F13 = FLOAT R2;", f"F9 = {g(3)};", "F9 = F9 * F5;",
              "R0 = R8;", "F2 = F3 * F4, F4 = F8 - F13;",
              f"F1 = {g(5)};", f"F14 = {g(7)};", "F14 = F14 * F5;", "F3 = F11 - F2;", "F10 = DM(I2, M6);",
              "R11 = DM(M4, I4) (SWSE);", "F11 = FLOAT R11;",
              f"LCNTR = R15, DO vy_mix_l{k} UNTIL LCE;",
              "F15 = F3 * F6, F8 = F8 + F12;                   // k times the fade; position on",
              "R13 = DM(M4, I1) (SWSE);                        // the next sample for k+1",
              "F13 = FLOAT R13;",
              "F3 = F11 - F13, DM(I3, M6) = F10;               // k-1 is in the mix",
              "R2 = TRUNC F8, F10 = DM(I2, M6);                // where k+2 lies; the mix so far",
              "F5 = F1 * F6, F9 = F9 + F14;                    // the fade's bend; its slope",
              "F13 = FLOAT R2, M4 = R2;",
              "F9 = F9 - F5, R7 = R0;                          // R7: the position after this turn's sample",
              "F2 = F3 * F4, F4 = F8 - F13;                    // between the two samples of k+1; how far between for k+2",
              "F6 = F6 + F9, R0 = R8;                          // the fade on",
              "F3 = F11 - F2;                                  // the sound of k+1",
              "R11 = DM(M4, I4) (SWSE);                        // the sample of k+2 (not among the body's last two)",
              "F10 = F10 + F15;                                // k into the mix",
              *(["NOP;"] * pad),
              f"vy_mix_l{k}:",
              "F11 = FLOAT R11;",
              "DM(0, I3) = F10;", f"{g(0)} = R7;", f"R5 = {TWO_15:#x};", "F6 = F6 * F5;", "F9 = F9 * F5;",
              f"{g(2)} = R6;", f"{g(3)} = R9;", n + ":"]
    return L + ["vy_mix_e:", "R2 = DM(3, I5);", "R8 = DM(2, I5);", "R3 = DM(1, I5);", "I5 = R2;                       // the next one",
                "R8 = PASS R8;", "IF GT JUMP vy_mix_x;", "R3 = PASS R3;", "IF NE JUMP vy_mix_x;", "R3 = 1;",
                f"DM({keep + 4:#x}) = R3;", "vy_mix_x:", "R2 = PASS R2;", "IF NE JUMP vy_mix_p;", f"R0 = DM({keep:#x});",
                f"R1 = DM({keep + 4:#x});", "R0 = R0 OR R1;", "RTS;"]
