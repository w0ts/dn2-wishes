"""wave-osc: WAVETONE's two oscillators in one SIMD loop, osc1 in PEx and osc2 in PEy (stockopt-brief.md, saving 4).

Stock renders a WAVETONE voice with two calls, osc1 (sw 0x1c44ae, called from 0x1c6d89) then osc2 (sw 0x1c43ca, from
0x1c6d98), each called from nowhere else (dn2.sqlite edges). Both run the same loop: the phase, its two-segment map
(break point, slopes, offset), two packed 16-bit wavetables read at the mapped phase and interpolated, the crossfade of
the two by gains that move by a step a sample, the output word, and the update of the map's words when the phase wraps.
osc1 adds a hard sync that osc2 lacks: 42 instructions a sample for osc1, 36 for osc2, 78 a sample for the pair.

This function does both in 42 a sample: one loop in SIMD, osc1's values in the R registers, osc2's in the S registers.

- osc1's loop, run with its sync word F5 = 0 and sync step F8 = 0, computes osc2's samples operation by operation
  (R7 = FIX 0 = 0, a multiply by 1 - 0, a float add of +0, an exact zero test), so S5 = S8 = 0 makes PEy run osc2.
- The tables are read by lane: PEx through I1 = I2 + index, PEy through I0 = I3 + index (M3 = R1, M4 = S1, so M4
  ends as stock's: osc2's last index), each a short-word MODIFY as stock's own; the SIMD read DM(I0) gives S its word
  (I3 = osc2's table - 1 word) and the read IF NOT TF DM(I1) gives R its word in PEx only (BTF is set in ASTATY
  alone). The output stores are split the same way: out1 (I5) by PEx, out2 (I5 + 4 M0 + 4) by PEy.
- The wrap update is one per-lane condition: R2 = THR, but R2 = R15 when osc1 synced this sample (R7 != 0, LEFTZ not
  SV), so COMP(R15, R2) is GE either way; IF GE then moves the new map words in (shifter moves BY R6 = 0, which set no
  ALU flag) with their loads riding along.
- Stock reads each MRF sum with `Rn = SAT MRF`; this loop writes it with `Rn = MRF + Rx*Ry (SSF)`, the same MR1 word:
  the sums never come near saturation (|lo*(1-f) + hi*f| < 2^15 * 2^31, |a*g1 + b*g2| < 2^16 * 2^31; SAT changes only
  2^63 and more).
- The per-lane constants (1, 0x7fffffff, 0x3ffffff, the increments, the gain steps, the next map words) sit in pairs in
  a 60-word frame (x at I6 - k, y at I6 - k + 1), the callee-saved R and S registers too; I0-I3, I5, M0-M3 and ASTATY
  are saved alone (I3 is not: it is R13 at the only call, 0x1c6d7a, and is put back from R13). The state words are read
  into R and S in SISD (explicit S loads move S alone) and written back so.
- With no samples (R12 = 0) it writes back only what stock's two would, w14 = FLOAT(FIX(w14)) of each, and leaves the
  registers as stock's two do (R0 = w16, R1 = FLOAT FIX w14, R2 = w17, R4 = FIX w14, R8 = w15, S0 = w12, S1 = w11,
  I4 = osc2's words, S2 = osc1's w12; the last ALU operation FLOAT R4).
- Call 2's sequence (0x1c6d90..0x1c6d9e), run after the return on both paths, leaves what stock's two leave on both of
  theirs: I4 = osc2's words, S0 = osc2 w12, S1 = osc2 w11, S2 = osc1 w12 (neither writes those words), I12 = 0x1c6d9e
  (stock's call 2's return address), and R8 = osc2 w15.
- The proof compares the machine state at 0x1c6d9f with stock's; DECLARED says what may differ there and why.

The function takes stock's place at 0x1c43ca (the span of osc2's and osc1's code it covers; the rest of osc1's code is
left, unreachable). Call 1 targets it, and call 2's sequence (0x1c6d90..0x1c6d9e) is replaced (see below); the render
goes on at 0x1c6d9f. Its words were made from stock's own instruction words with their fields set, digikit's decoder
checking every field (a scratch generator, not kept); LISTING is each word and what it does. The hardware rules
(`gate_hwrules.py`) hold: I0-I3, I5 and M0-M3 are saved through R0 (never stored through their own DAG), and the loop's
last 11 instructions are all 48-bit (g2 += d2 in its 48-bit form).

Not verified on the unit (the SHARC runner only): the per-PE conditional loads and stores in SIMD (Type 3a), BTF from
ASTATY alone, M4 = S1 in SIMD, the conditional shifter moves with a load. STKYX and STKYY may differ from stock's
(osc2's sticky flags land in STKYY): stock never reads the arithmetic sticky bits (its STKY reads are context saves and tests of
bit 26, the loop stack).
"""
from __future__ import annotations

from . import Patch, Saving

AT = 0x1C43CA                                   # osc2's first word; osc1 ends at 0x1c45bf
CALL1 = 0x1C6D89                                # CALL (linked, delayed) 0x1c44ae
SKIP2 = 0x1C6D90                                # call 2's sequence: R2 = 0xd0; R8 = DM(I3 + 0x91); ...; CALL 0x1c43ca
AFTER2 = 0x1C6D9F                               # where the render goes on after call 2
LISTING = (
    (0x1c43ca, "01a881c0", "R1 = LEFTZ R12          (SV: no samples)"),
    (0x1c43cc, "070e040001de", "IF SV JUMP zero (DB)"),
    (0x1c43cf, "15bb00000034", "I4 = MODIFY(I3, 52)   (delay slot: osc2's words; I3 = R13 = the voice)"),
    (0x1c43d2, "0001", "NOP   (delay slot: I4 is not used in the next instruction)"),
    (0x1c43d3, "1587ffffffc4", "I7 = MODIFY(I7, -60)"),
    (0x1c43d6, "713e003f", "R0 = ureg 0x10"),
    (0x1c43d8, "9d08004e", "DM(-50, I6) = R0"),
    (0x1c43da, "713e803f", "R0 = ureg 0x11"),
    (0x1c43dc, "9d08004d", "DM(-51, I6) = R0"),
    (0x1c43de, "713f003f", "R0 = ureg 0x12"),
    (0x1c43e0, "9d08004c", "DM(-52, I6) = R0"),
    (0x1c43e2, "717e803f", "R0 = ureg 0x15"),
    (0x1c43e4, "9d08004a", "DM(-54, I6) = R0"),
    (0x1c43e6, "723e003f", "R0 = ureg 0x20"),
    (0x1c43e8, "9d080049", "DM(-55, I6) = R0"),
    (0x1c43ea, "723e803f", "R0 = ureg 0x21"),
    (0x1c43ec, "9d080048", "DM(-56, I6) = R0"),
    (0x1c43ee, "723f003f", "R0 = ureg 0x22"),
    (0x1c43f0, "9d080047", "DM(-57, I6) = R0"),
    (0x1c43f2, "723f803f", "R0 = ureg 0x23"),
    (0x1c43f4, "9d080046", "DM(-58, I6) = R0"),
    (0x1c43f6, "9d083bc5", "DM(-59, I6) = ASTATY"),
    (0x1c43f8, "140200200000", "BIT SET MODE1 0x200000 (SIMD)"),
    (0x1c43fb, "0001", "NOP"),
    (0x1c43fc, "9d0801e7", "DM(-25, I6) = R3   (and S3)"),
    (0x1c43fe, "9d080265", "DM(-27, I6) = R4   (and S4)"),
    (0x1c4400, "9d0802e3", "DM(-29, I6) = R5   (and S5)"),
    (0x1c4402, "9d080361", "DM(-31, I6) = R6   (and S6)"),
    (0x1c4404, "9d0803df", "DM(-33, I6) = R7   (and S7)"),
    (0x1c4406, "9d08045d", "DM(-35, I6) = R8   (and S8)"),
    (0x1c4408, "9d0804db", "DM(-37, I6) = R9   (and S9)"),
    (0x1c440a, "9d080559", "DM(-39, I6) = R10   (and S10)"),
    (0x1c440c, "9d0805d7", "DM(-41, I6) = R11   (and S11)"),
    (0x1c440e, "9d080655", "DM(-43, I6) = R12   (and S12)"),
    (0x1c4410, "9d0806d3", "DM(-45, I6) = R13   (and S13)"),
    (0x1c4412, "9d080751", "DM(-47, I6) = R14   (and S14)"),
    (0x1c4414, "9d0807cf", "DM(-49, I6) = R15   (and S15)"),
    (0x1c4416, "142200200000", "BIT CLR MODE1 0x200000"),
    (0x1c4419, "0001", "NOP"),
    (0x1c441a, "0f810060", "R1 = 0x60"),
    (0x1c441c, "c014", "R1 = R1 + R4"),
    (0x1c441d, "703e88bf", "I1 = R1                 (osc1 + 24 words)"),
    (0x1c441f, "9d0800ee", "DM(P1) = R1"),
    (0x1c4421, "0f820120", "R2 = 0x120"),
    (0x1c4423, "c024", "R2 = R2 + R4"),
    (0x1c4424, "703f083f", "I0 = R2                 (osc2 + 24 words)"),
    (0x1c4426, "9d080169", "DM(P2) = R2"),
    (0x1c4428, "a60000000091", "R0 = DM(0x91, I3)       (out2)"),
    (0x1c442b, "0f810004", "R1 = 4"),
    (0x1c442d, "c108", "R0 = R0 - R8"),
    (0x1c442e, "c101", "R0 = R0 - R1"),
    (0x1c442f, "023e7801fe00", "R0 = ASHIFT R0 BY -2"),
    (0x1c4432, "703e103f", "M0 = R0                 ((out2 - out1) / 4 - 1)"),
    (0x1c4434, "92080912", "I2 = DM(18, I1)         (osc1 table 1)"),
    (0x1c4436, "92080013", "R0 = DM(19, I1)         (osc1 table 2)"),
    (0x1c4438, "713f013f", "R2 = I2"),
    (0x1c443a, "c102", "R0 = R0 - R2"),
    (0x1c443b, "023e7801ff00", "R0 = ASHIFT R0 BY -1"),
    (0x1c443e, "703e10bf", "M1 = R0                 ((T2x - T1x) / 2: short words)"),
    (0x1c4440, "90080112", "R2 = DM(18, I0)         (osc2 table 1)"),
    (0x1c4442, "90080013", "R0 = DM(19, I0)         (osc2 table 2)"),
    (0x1c4444, "c102", "R0 = R0 - R2"),
    (0x1c4445, "023e7801ff00", "R0 = ASHIFT R0 BY -1"),
    (0x1c4448, "703e113f", "M2 = R0                 ((T2y - T1y) / 2)"),
    (0x1c444a, "c121", "R2 = R2 - R1"),
    (0x1c444b, "703f09bf", "I3 = R2                 (osc2 table 1 - 1 word)"),
    (0x1c444d, "70be0abf", "I5 = R8                 (out1)"),
    (0x1c444f, "1596ffffffeb", "I4 = MODIFY(I6, -21)"),
    (0x1c4452, "0f800001", "R0 = 0x1"),
    (0x1c4454, "9d08007d", "DM(-3, I6) = R0    (ONE x)"),
    (0x1c4456, "9d08007e", "DM(-2, I6) = R0    (ONE y)"),
    (0x1c4458, "0f007fffffff", "R0 = 0x7fffffff"),
    (0x1c445b, "9d08007b", "DM(-5, I6) = R0    (MAX x)"),
    (0x1c445d, "9d08007c", "DM(-4, I6) = R0    (MAX y)"),
    (0x1c445f, "0f0003ffffff", "R0 = 0x3ffffff"),
    (0x1c4462, "9d080079", "DM(-7, I6) = R0    (THR x)"),
    (0x1c4464, "9d08007a", "DM(-6, I6) = R0    (THR y)"),
    (0x1c4466, "92080075", "R0 = osc1 w13"),
    (0x1c4468, "9d08006a", "DM(-22, I6) = R0"),
    (0x1c446a, "90080075", "R0 = osc2 w13"),
    (0x1c446c, "9d08006b", "DM(-21, I6) = R0"),
    (0x1c446e, "92080074", "R0 = osc1 w12"),
    (0x1c4470, "9d080071", "DM(-15, I6) = R0"),
    (0x1c4472, "90080074", "R0 = osc2 w12"),
    (0x1c4474, "9d080072", "DM(-14, I6) = R0"),
    (0x1c4476, "9208006f", "R0 = osc1 w7"),
    (0x1c4478, "9d08006f", "DM(N7 x) = R0"),
    (0x1c447a, "c100", "R0 = R0 - R0   (0)"),
    (0x1c447b, "9d080070", "DM(N7 y) = R0           (osc2 has no sync)"),
    (0x1c447d, "703e3b3f", "ASTATX = R0             (BTF 0: PEx)"),
    (0x1c447f, "920807eb", "R15 = osc1 w3"),
    (0x1c4481, "90082feb", "S15 = osc2 w3"),
    (0x1c4483, "92080277", "R4 = osc1 w15"),
    (0x1c4485, "90082a77", "S4 = osc2 w15"),
    (0x1c4487, "920805f8", "R11 = osc1 w16"),
    (0x1c4489, "90082df8", "S11 = osc2 w16"),
    (0x1c448b, "920804f9", "R9 = osc1 w17"),
    (0x1c448d, "90082cf9", "S9 = osc2 w17"),
    (0x1c448f, "9208077d", "R14 = osc1 w21"),
    (0x1c4491, "90082f7d", "S14 = osc2 w21"),
    (0x1c4493, "92080684", "R13 = osc1 w28"),
    (0x1c4495, "90082e84", "S13 = osc2 w28"),
    (0x1c4497, "92080576", "R10 = osc1 w14"),
    (0x1c4499, "90082d76", "S10 = osc2 w14"),
    (0x1c449b, "920800ff", "R1 = osc1 w23"),
    (0x1c449d, "900828ff", "S1 = osc2 w23"),
    (0x1c449f, "92080386", "R7 = osc1 w30"),
    (0x1c44a1, "90082b86", "S7 = osc2 w30"),
    (0x1c44a3, "92080171", "R2 = osc1 w9"),
    (0x1c44a5, "90082971", "S2 = osc2 w9"),
    (0x1c44a7, "920801ec", "R3 = osc1 w4"),
    (0x1c44a9, "900829ec", "S3 = osc2 w4"),
    (0x1c44ab, "92080373", "R6 = osc1 w11"),
    (0x1c44ad, "90082b73", "S6 = osc2 w11"),
    (0x1c44af, "920802ee", "R5 = osc1 w6"),
    (0x1c44b1, "9c082af0", "S5 = 0"),
    (0x1c44b3, "92080470", "R8 = osc1 w8"),
    (0x1c44b5, "9c082c70", "S8 = 0"),
    (0x1c44b7, "0f0000040000", "R0 = 0x40000"),
    (0x1c44ba, "703e3bbf", "ASTATY = R0             (BTF 1: PEy)"),
    (0x1c44bc, "0f80001f", "R0 = 31"),
    (0x1c44be, "703e283f", "S0 = R0"),
    (0x1c44c0, "140200200000", "BIT SET MODE1 0x200000 (SIMD)"),
    (0x1c44c3, "0001", "NOP"),
    (0x1c44c4, "018d9ee0", "R14 = FIX F14 BY R0  (g1)"),
    (0x1c44c6, "018d9dd0", "R13 = FIX F13 BY R0  (g2)"),
    (0x1c44c8, "018c9aa0", "R10 = FIX F10        (bp)"),
    (0x1c44ca, "018d9110", "R1 = FIX F1 BY R0    (d1)"),
    (0x1c44cc, "018d9770", "R7 = FIX F7 BY R0    (d2)"),
    (0x1c44ce, "018c9220", "R2 = FIX F2          (new bp)"),
    (0x1c44d0, "9d0800f5", "DM(D1) = R1   (pair)"),
    (0x1c44d2, "9d0803f3", "DM(D2) = R7   (pair)"),
    (0x1c44d4, "9f080101", "DM(NBP (I7+1)) = R2   (pair)"),
    (0x1c44d6, "9d0801f7", "DM(INC) = R3   (pair)"),
    (0x1c44d8, "9d08036c", "DM(N11) = R6   (pair)"),
    (0x1c44da, "c166", "R6 = R6 - R6"),
    (0x1c44db, "0d0c00000070", "LCNTR = R12, DO loop_end UNTIL LCE"),
    (0x1c44de, "6c3fe90c9750", "R7 = FIX F5, R2 <- ONE"),
    (0x1c44e1, "c127", "R2 = R2 - R7"),
    (0x1c44e2, "c7f2", "R15 = R15 * R2 (SSI)"),
    (0x1c44e3, "018dac76", "F12 = FLOAT R7 BY R6"),
    (0x1c44e5, "018da2f6", "F2 = FLOAT R15 BY R6"),
    (0x1c44e7, "01882c5c", "F12 = F5 - F12"),
    (0x1c44e9, "0193012b", "F1 = F2 * F11"),
    (0x1c44eb, "6c3fb9580580", "F0 = F2 * F4, F5 = F8 + F12, R2 <- INC"),
    (0x1c44ee, "6c3fde00a0fa", "COMP(R15, R10), R12 <- MAX"),
    (0x1c44f1, "012200081019", "IF GE F0 = F1 + F9"),
    (0x1c44f4, "c0f2", "R15 = R15 + R2"),
    (0x1c44f5, "018c9000", "R0 = FIX F0"),
    (0x1c44f7, "023e7801f010", "R1 = ASHIFT R0 BY -16"),
    (0x1c44fa, "703e91bf", "M3 = R1   (PEx's index)"),
    (0x1c44fc, "023e20100030", "R3 = FEXT R0 BY 0:16"),
    (0x1c44ff, "753e923f", "M4 = S1   (PEy's: osc2's index, which stock leaves in M4)"),
    (0x1c4501, "023e00000f33", "R3 = LSHIFT R3 BY 15"),
    (0x1c4504, "043e9b802cc3", "R12 = R12 - R3, I1 = MODIFY(I2, M3)"),
    (0x1c4507, "043ee3800000", "I0 = MODIFY(I3, M4)"),
    (0x1c450a, "9151", "R1 = DM(I0, M5)   (S1 = T1y[i])"),
    (0x1c450b, "437a00800000", "IF NOT TF R1 = DM(M5, I1)   (R1 = T1x[i])"),
    (0x1c450e, "023e20120001", "R0 = FEXT R1 BY 0:16 (SE)"),
    (0x1c4511, "043e4897c00c", "MRF = R0 * R12 (SSF), I1 = MODIFY(I1, M1)   (T2x + 2 i)"),
    (0x1c4514, "023e7801f011", "R1 = ASHIFT R1 BY -16"),
    (0x1c4517, "043e109b8113", "R1 = MRF + R1 * R3 (SSF), I0 = MODIFY(I0, M2)   (T2y - 4 + 2 i)"),
    (0x1c451a, "9152", "R2 = DM(I0, M5)   (S2 = T2y[i])"),
    (0x1c451b, "437a01000000", "IF NOT TF R2 = DM(M5, I1)   (R2 = T2x[i])"),
    (0x1c451e, "023e20120002", "R0 = FEXT R2 BY 0:16 (SE)"),
    (0x1c4521, "023e7801f022", "R2 = ASHIFT R2 BY -16"),
    (0x1c4524, "6c3fa817c00c", "MRF = R0 * R12 (SSF), R0 <- D1"),
    (0x1c4527, "6c3f999b8223", "R2 = MRF + R2 * R3 (SSF), R3 <- D2"),
    (0x1c452a, "6c3f8897c01e", "MRF = R1 * R14 (SSF), R1 <- N12"),
    (0x1c452d, "6c3fc91b8c2d", "R12 = MRF + R2 * R13 (SSF), R2 <- THR"),
    (0x1c4530, "013e00001dd3", "R13 = R13 + R3         (g2 += d2; 48-bit: a loop's last 11, hwrules LOOP-ISA)"),
    (0x1c4533, "6c3fc9801ee0", "R14 = R14 + R0, R3 <- THR   (g1 += d1)"),
    (0x1c4536, "4b7a86000000", "IF NOT TF DM(M5, I5) = R12   (out1)"),
    (0x1c4539, "4a1a86000000", "IF TF DM(M0, I5) = R12   (out2 = S12)"),
    (0x1c453c, "6c3f7ba88070", "R0 = LEFTZ R7, R7 <- N7"),
    (0x1c453f, "012e000212f0", "IF NOT SV R2 = PASS R15   (osc1 synced: COMP equal, GE)"),
    (0x1c4542, "04bf7000a0f2", "COMP(R15, R2), I5 = MODIFY(I5, M6) (NW)"),
    (0x1c4545, "49e204a00b16", "IF GE R11 = LSHIFT R1 BY R6, R9 = DM(M7, I4)   (N12, N13)"),
    (0x1c4548, "4fa205200876", "IF GE R8 = LSHIFT R7 BY R6, R10 = DM(M6, I7)   (N7, NBP)"),
    (0x1c454b, "49a202040ff3", "IF GE R15 = R15 AND R3, R4 = DM(M6, I4)   (fext 0:26, N11)"),
    (0x1c454e, "caaa", "F10 = FLOAT R10"),
    (0x1c454f, "142200200000", "BIT CLR MODE1 0x200000"),
    (0x1c4552, "0001", "NOP"),
    (0x1c4553, "9c0808ee", "I1 = DM(P1)"),
    (0x1c4555, "9c080869", "I0 = DM(P2)"),
    (0x1c4557, "930807eb", "osc1 w3 = R15"),
    (0x1c4559, "930802ee", "osc1 w6 = R5"),
    (0x1c455b, "93080470", "osc1 w8 = R8"),
    (0x1c455d, "930804f9", "osc1 w17 = R9"),
    (0x1c455f, "93080277", "osc1 w15 = R4"),
    (0x1c4561, "930805f8", "osc1 w16 = R11"),
    (0x1c4563, "93080576", "osc1 w14 = R10"),
    (0x1c4565, "91082feb", "osc2 w3 = S15"),
    (0x1c4567, "91082cf9", "osc2 w17 = S9"),
    (0x1c4569, "91082a77", "osc2 w15 = S4"),
    (0x1c456b, "91082df8", "osc2 w16 = S11"),
    (0x1c456d, "91082d76", "osc2 w14 = S10"),
    (0x1c456f, "140200200000", "BIT SET MODE1 0x200000 (SIMD)"),
    (0x1c4572, "0001", "NOP"),
    (0x1c4573, "9c0801e7", "R3 = DM(-25, I6)   (and S3)"),
    (0x1c4575, "9c080265", "R4 = DM(-27, I6)   (and S4)"),
    (0x1c4577, "9c0802e3", "R5 = DM(-29, I6)   (and S5)"),
    (0x1c4579, "9c080361", "R6 = DM(-31, I6)   (and S6)"),
    (0x1c457b, "9c0803df", "R7 = DM(-33, I6)   (and S7)"),
    (0x1c457d, "9c08045d", "R8 = DM(-35, I6)   (and S8)"),
    (0x1c457f, "9c0804db", "R9 = DM(-37, I6)   (and S9)"),
    (0x1c4581, "9c080559", "R10 = DM(-39, I6)   (and S10)"),
    (0x1c4583, "9c0805d7", "R11 = DM(-41, I6)   (and S11)"),
    (0x1c4585, "9c080655", "R12 = DM(-43, I6)   (and S12)"),
    (0x1c4587, "9c0806d3", "R13 = DM(-45, I6)   (and S13)"),
    (0x1c4589, "9c080751", "R14 = DM(-47, I6)   (and S14)"),
    (0x1c458b, "9c0807cf", "R15 = DM(-49, I6)   (and S15)"),
    (0x1c458d, "142200200000", "BIT CLR MODE1 0x200000"),
    (0x1c4590, "0001", "NOP"),
    (0x1c4591, "9c08084e", "ureg 0x10 = DM(-50, I6)"),
    (0x1c4593, "9c0808cd", "ureg 0x11 = DM(-51, I6)"),
    (0x1c4595, "9c08094c", "ureg 0x12 = DM(-52, I6)"),
    (0x1c4597, "9c080aca", "ureg 0x15 = DM(-54, I6)"),
    (0x1c4599, "9c081049", "ureg 0x20 = DM(-55, I6)"),
    (0x1c459b, "9c0810c8", "ureg 0x21 = DM(-56, I6)"),
    (0x1c459d, "9c081147", "ureg 0x22 = DM(-57, I6)"),
    (0x1c459f, "9c0811c6", "ureg 0x23 = DM(-58, I6)"),
    (0x1c45a1, "70fe89bf", "I3 = R13                (as at the call: 0x1c6d7a I3 = R13)"),
    (0x1c45a3, "4dfe0e3f", "I12 = DM(M7, I6)"),
    (0x1c45a5, "083f343f", "JUMP (M14, I12) (DB)"),
    (0x1c45a7, "9c083bc5", "ureg 0x77 = DM(-59, I6)   (delay slot)"),
    (0x1c45a9, "1901", "RFRAME"),
    (0x1c45aa, "9808005e", "R0 = osc1 w14"),
    (0x1c45ac, "683e720c9000", "R0 = FIX F0, R4 = osc2 w14"),
    (0x1c45af, "ca00", "F0 = FLOAT R0"),
    (0x1c45b0, "9908005e", "osc1 w14 = R0"),
    (0x1c45b2, "683e800c9440", "R4 = FIX F4, R0 = osc2 w16"),
    (0x1c45b5, "ca14", "F1 = FLOAT R4"),
    (0x1c45b6, "9908008e", "osc2 w14 = R1"),
    (0x1c45b8, "4dfe0e3f", "I12 = DM(M7, I6)"),
    (0x1c45ba, "083f343f", "JUMP (M14, I12) (DB)"),
    (0x1c45bc, "98080111", "R2 = osc2 w17   (delay slot)"),
    (0x1c45be, "1901", "RFRAME"),
)
BROKEN_AT, BROKEN_WORD = 0x1c4501, "023e00000e33"   # the control: R3 = LSHIFT R3 BY 14, one bit off
STOCK = bytes.fromhex(   # stock's bytes over the same span, load order
    "8715fffff0ff3e713f817e703f0a089d7a013f713f01089d7b013f713f81089d7c017e713f81089df303089df404089df907bf6c28e9c082"
    "089df001089df102089d7203089d7505089df605089df706089d7807870f1f00089895003e680de0179f3e680dbd07993e688df5a79a3e68"
    "0d4fb79b3e680c72e09e3e688c234094be70bf0a08982a090898ab0908988b2808980c2808988d060898110108988300089810000e070004"
    "6600089dfe0308980f040c0d80005c007e723f863f6c8df11ca614c3930160079301680c22010800721c13c08c01c095030fff7fffff3e02"
    "0178c5f0fe703f123e02102075003e020000570f35c1060fff03ffff3e0480a316a056933e02122076003e0497e273c07e83017e66f09b01"
    "65c03e0212207c00900100963e020178ccf0970173c03e011b00c5c03e011000009c3e0117006fc03e011b00c9c03e011000009c22021030"
    "1180227500000000227500840000e3700202d012be5b00869b193e010000fa1ffe4d3f0ebe688c1840a10899110108990f04089910000899"
    "8e00089cfa08089c7b09089cfc09089cfd0a089cf001089cf102089c7203089cf303089cf404089c7505089cf605089cf706089c78073f08"
    "3f34089cf90701198715ffffecff3e712881c0817e703f0a089d76013f713f01089d77013f713f81089d78017e713f81089d7105089df306"
    "089d7407089dec01089ded02089d6e03089def03089df004089df205089df507089d7901089809013e688cb82092800f1f00be708d0a1091"
    "08981e043e680daa80983e688de7409e3e688d75f09d3f700c28b09a089dfd0008988b0308980d0108988400089d7c0408982a090898ab09"
    "08980c2908989104089886020898872808980f020898830708989005089dfa03089d7b010e0700047f00089dfe00089808047e723f830c0d"
    "000073007f720c01509727c1f2c78d0176ac8d01f6a288015c2c93012b013f6c58f180050c0fff7ffffffac322010800191080012f1f8c01"
    "0090020fff03ffff3e02017810f03e703f923e02102030003e020000330fc3c1f2c33e0480a3000051933e02122001003e0497e20cc07e83"
    "017911f09b0113c03e0212200200900100913e02017822f097010cc09b0123c0900100923f6c97d01ec09b012dc0220700040e0090010092"
    "be5b008100003e01280070820e07000012003f6c02d910143e021030ff803e75020520193f75800500003e750084000001acfffffcff3f6c"
    "00e9d11d3e010000e21efe4d0c0ea0a20899830708998602089908040899910408990f020899900508990e01089cf608089c7709089cf809"
    "089cf90a089cec01089ced02089c6e03089cef03089cf004089c7105089cf205089cf306089c74073f083f34089cf5070119")
SKIP2_LISTING = (   # call 2's sequence 0x1c6d90 .. 0x1c6d9e: what stock leaves, run on both paths
    ("15bb00000034", "I4 = MODIFY(I3, 52)   (osc2's words; I3 = R13)"),
    ("0f1c001c6d9e", "I12 = 0x1c6d9e   (stock's call 2's return address)"),
    ("9808280c", "S0 = osc2 w12"),
    ("9808288b", "S1 = osc2 w11"),
    ("9808295c", "S2 = osc1 w12"),
    ("9808040f", "R8 = osc2 w15"),
    ("0001", "NOP"),
)


def _word(value: int, nbytes: int) -> bytes:
    """an instruction word in load order: each 16-bit parcel little-endian"""
    be = value.to_bytes(nbytes, "big")
    return b"".join(be[i:i + 2][::-1] for i in range(0, nbytes, 2))


def assemble(broken: bool = False) -> bytes:
    """LISTING's words in load order (broken: the control's one word in place)"""
    return b"".join(_word(int(BROKEN_WORD if broken and at == BROKEN_AT else w, 16), len(w) // 2)
                    for at, w, _ in LISTING)


def _patches(code: bytes) -> list[Patch]:
    return [Patch(AT, STOCK, code),
            Patch(CALL1, _word(0x1804001C44AE, 6), _word(0x1804001C0000 | AT, 6)),
            Patch(SKIP2, SKIP2_STOCK, b"".join(_word(int(w, 16), len(w) // 2) for w, _ in SKIP2_LISTING))]


SKIP2_STOCK = bytes.fromhex("820fd00008a6000091007f700086d21404181c00ca43f29fc09f1c009e6d")   # stock's 0x1c6d90 .. 0x1c6d9e


_FALL = "written before it is read on the render's way on with samples (from 0x1c6d9f, SISD to 0x1c6db2, then SIMD): "
_ZERO = "; the no-sample path leaves stock's value"
DECLARED = {
    "ASTATX": "the flags the render tests after 0x1c6d9f are written first: SV, SZ and SS by 0x1c6d9f's LEFTZ R7 (read by "
              "0x1c6da1's IF SV), the ALU flags by 0x1c6db8 before 0x1c6dc2's IF EQ, the multiplier flags by 0x1c6dc0; "
              "stock tests BTF only right after a BIT TST, and reads ASTATX as a word only in context saves and an "
              "exception handler; the no-sample path ends with stock's flag-setting operations (LEFTZ R12, last ALU "
              "operation FLOAT R4 on the same word) and leaves BTF and the compare history alone",
    "R0": _FALL + "R0 = 0x10 at 0x1c6db6" + _ZERO + " (osc2 w16)",
    "R1": _FALL + "R1 = R2 - 1 at 0x1c6db8" + _ZERO + " (FLOAT FIX osc2 w14)",
    "R2": _FALL + "0x1c6d9f's LEFTZ R7" + _ZERO + " (osc2 w17)",
    "R4": _FALL + "R4 at 0x1c6dcc before 0x1c6dd4 reads it, or (0x1c6dc2 taken) R4 = PASS R15 at 0x1c6e25" + _ZERO
          + " (FIX osc2 w14)",
    "R8": _FALL + "R8 at 0x1c6dc9, or (0x1c6dc2 taken) R8 = FIX F1 at 0x1c6dff" + _ZERO
          + " (osc2 w15, set in call 2's sequence)",
    "R12": _FALL + "R12 at 0x1c6dbb" + _ZERO + " (R12 = 0: untouched)",
    "MSF": _FALL + "MRF = R2 * R12 in SIMD at 0x1c6dc0, before 0x1c6dc7's SAT MRF; the no-sample path does not touch it "
           "(nor does stock)",
    "MRF": _FALL + "MRF = R2 * R12 at 0x1c6dc0, before 0x1c6dc7's SAT MRF; the no-sample path does not touch it "
           "(nor does stock)",
    "mem below I7": "the rewrite's 60-word frame under the stack pointer (stock's two oscillators use 16 and 20 words "
                    "there); free stack, which stock's own frames, calls and interrupts write before they read",
}

SAVINGS = {"wave-osc": Saving("WAVETONE: osc1 and osc2 in one SIMD loop (osc1 in PEx, osc2 in PEy)",
                              patches=lambda: _patches(assemble()), broken=lambda: _patches(assemble(broken=True)),
                              exits=lambda: (AFTER2,),           # where both images go on after the two oscillators
                              declared=DECLARED)}
