"""drum-fold: FM DRUM's wave folder (sw 0x1c8832), its four passes fused into one loop, two samples at once (stockopt-brief.md, saving 5).

Stock's folder, called once a voice (from 0x1c7977), runs four passes over the body's 32 samples, each
`y = k x - T(x)` with T the 1,024-point table at 0x267428 read at `x 511.5 + 511.5` and interpolated (k = 1.12, 1.12,
2.24, 1.12; the first pass takes the input times a gain that moves a step a sample, clipped to +-1), through the buffer
at 0x2673a8, then a mix loop. Each pass is software-pipelined in its own loop: 21 + 3 x 15 instructions a sample.

This loop does the four passes for one sample after the other in registers, PEx sample i and PEy sample i + 1, every
operation stock's in stock's order (the unsigned index conversion with 2^31 and 2^32 included): 68 instructions a pair.

- The table reads are by lane: PEy's through `DM(M3, I3)` and `DM(M3, I1)` (I3 = T - 1, so S takes T[iy] and T[iy + 1];
  M3 = S2), PEx's through `IF NOT TF DM(M4, I1)` and `DM(M4, I0)` (I0 = T + 1; M4 = R2), BTF set in ASTATY only.
- The gain: PEx starts at stock's g, PEy at g + step, each adds the step twice a pair: stock's sums in stock's order.
- An odd count runs the loop body once more in SISD (PEx alone; S2 = 0 keeps PEy's unused read in the table).
- Stock's prologue is kept up to 0x1c888f (its count-0 jump now goes to 0x1c8a25; stock's own count-0 path writes only
  R2 and the shifter flags on its way there, and 0x1c8a25 writes both again first), and so is everything from 0x1c8a25
  (the mix loop and the exit): the loop jumps there with R10, R13, R14, I3, I5 as stock's.
- The machine state at the folder's return is stock's (the proof compares it there): R10, R13, I3, M1-M3, ASTATY,
  ASTATX and every S register the loop writes (stock's folder writes none) are saved in a 24-word frame below the stack
  and put back before 0x1c8a25. ASTATX goes back to its value at 0x1c8891: stock's passes leave it so but for the
  ALU, multiplier and shifter flags, which the mix rewrites before it reads them (stock's folder has no compare and
  no BTF write). M4 ends as stock's, the last sample's index (PEy's, M3, or the tail run's).

Its words were made from stock's own instruction words with their fields set, digikit's decoder checking every field
(a scratch generator, not kept); LISTING is each word and what it does. The hardware rules (`gate_hwrules.py`)
hold: I3 and M1-M3 are saved through R0 (never stored through their own DAG), the loop's last 11 instructions are in
their 48-bit form, and 16-bit NOPs, never run, fill the span up to 0x1c8a25.

Not verified on the unit (the SHARC runner only): the per-PE conditional loads in SIMD (Type 3a), BTF from ASTATY
alone, M3 = S2 in SIMD. STKYX and STKYY may differ from stock's (PEy's sticky flags land in STKYY): stock never reads
the arithmetic sticky bits (its STKY reads are context saves and tests of bit 26, the loop stack).
"""
from __future__ import annotations

from . import Patch, Saving

AT = 0x1C8891                                   # stock's first pass starts here (I4 = MODIFY(I5, M5))
JZ_AT = 0x1C8889                                # stock's `IF SV JUMP 0x1c88dc (DB)`: the count-0 path
MIX = 0x1C8A25                                  # stock's mix loop, kept
LISTING = (
    (0x1c8891, "1587ffffffe8", "I7 = MODIFY(I7, -24)"),
    (0x1c8894, "9f080501", "DM(1, I7) = ureg 0xa"),
    (0x1c8896, "9f080682", "DM(2, I7) = ureg 0xd"),
    (0x1c8898, "713f803f", "R0 = ureg 0x13"),
    (0x1c889a, "9f080003", "DM(3, I7) = ureg 0x0"),
    (0x1c889c, "723e803f", "R0 = ureg 0x21"),
    (0x1c889e, "9f080004", "DM(4, I7) = ureg 0x0"),
    (0x1c88a0, "723f003f", "R0 = ureg 0x22"),
    (0x1c88a2, "9f080005", "DM(5, I7) = ureg 0x0"),
    (0x1c88a4, "723f803f", "R0 = ureg 0x23"),
    (0x1c88a6, "9f080006", "DM(6, I7) = ureg 0x0"),
    (0x1c88a8, "9f083b87", "DM(7, I7) = ureg 0x77"),
    (0x1c88aa, "9f083b08", "DM(8, I7) = ureg 0x76"),
    (0x1c88ac, "9f082809", "DM(9, I7) = ureg 0x50"),
    (0x1c88ae, "9f08288a", "DM(10, I7) = ureg 0x51"),
    (0x1c88b0, "9f08290b", "DM(11, I7) = ureg 0x52"),
    (0x1c88b2, "9f08298c", "DM(12, I7) = ureg 0x53"),
    (0x1c88b4, "9f082a0d", "DM(13, I7) = ureg 0x54"),
    (0x1c88b6, "9f082a8e", "DM(14, I7) = ureg 0x55"),
    (0x1c88b8, "9f082b0f", "DM(15, I7) = ureg 0x56"),
    (0x1c88ba, "9f082b90", "DM(16, I7) = ureg 0x57"),
    (0x1c88bc, "9f082c11", "DM(17, I7) = ureg 0x58"),
    (0x1c88be, "9f082c92", "DM(18, I7) = ureg 0x59"),
    (0x1c88c0, "9f082d13", "DM(19, I7) = ureg 0x5a"),
    (0x1c88c2, "9f082d94", "DM(20, I7) = ureg 0x5b"),
    (0x1c88c4, "9f082e15", "DM(21, I7) = ureg 0x5c"),
    (0x1c88c6, "9f082e96", "DM(22, I7) = ureg 0x5d"),
    (0x1c88c8, "9f082f97", "DM(23, I7) = ureg 0x5f"),
    (0x1c88ca, "0f1100267428", "I1 = 0x267428   (the table)"),
    (0x1c88cd, "0f12002673a8", "I2 = 0x2673a8   (the buffer)"),
    (0x1c88d0, "04be7a000000", "I3 = MODIFY(I1, M7)   (T - 1)"),
    (0x1c88d3, "04be71000000", "I0 = MODIFY(I1, M6)   (T + 1)"),
    (0x1c88d6, "717e8a3f", "I4 = I5   (the input)"),
    (0x1c88d8, "0fa20002", "M2 = 2"),
    (0x1c88da, "0fa10000", "M1 = 0   (no tail run yet)"),
    (0x1c88dc, "0f0c43ffc000", "R12 = 0x43ffc000   (511.5)"),
    (0x1c88df, "70fe2e3f", "S12 = R12"),
    (0x1c88e1, "0f044f000000", "R4 = 0x4f000000   (2^31)"),
    (0x1c88e4, "707e2a3f", "S4 = R4"),
    (0x1c88e6, "0f053f8f5c29", "R5 = 0x3f8f5c29   (1.12)"),
    (0x1c88e9, "707eaabf", "S5 = R5"),
    (0x1c88eb, "0f06400f5c29", "R6 = 0x400f5c29   (2.24)"),
    (0x1c88ee, "707f2b3f", "S6 = R6"),
    (0x1c88f0, "70ffafbf", "S15 = R15"),
    (0x1c88f2, "70bfadbf", "S11 = R11"),
    (0x1c88f4, "707fabbf", "S7 = R7"),
    (0x1c88f6, "01881079", "F0 = F7 + F9   (PEy's first gain)"),
    (0x1c88f8, "703e2cbf", "S9 = R0"),
    (0x1c88fa, "0f0000040000", "R0 = 0x40000"),
    (0x1c88fd, "703e3bbf", "ASTATY = R0   (BTF 1: PEy)"),
    (0x1c88ff, "0f810000", "R1 = 0"),
    (0x1c8901, "703ebb3f", "ASTATX = R1   (BTF 0: PEx)"),
    (0x1c8903, "703ea93f", "S2 = R1   (a tail run's PEy index)"),
    (0x1c8905, "0f00ffffffff", "R0 = -1"),
    (0x1c8908, "01a000e0", "R0 = LSHIFT R14 BY R0   (pairs)"),
    (0x1c890a, "01821000", "R0 = PASS R0"),
    (0x1c890c, "0700000000c0", "IF EQ JUMP tail   (no pair)"),
    (0x1c890f, "140200200000", "BIT SET MODE1 0x200000 (SIMD)"),
    (0x1c8912, "0001", "NOP"),
    (0x1c8913, "0d00000000b2", "LCNTR = R0, DO end UNTIL LCE"),
    (0x1c8916, "58be01000000", "R2 = DM(I4, M2)   (x_in: R2 sample i, S2 sample i + 1)"),
    (0x1c8919, "01930292", "F2 = F9 * F2   (gain)"),
    (0x1c891b, "018e322b", "F2 = CLIP F2 BY F11"),
    (0x1c891d, "0193082c", "pass 1: F8 = F2 * F12   (x * 511.5)"),
    (0x1c891f, "01d80190", "F0 = F2 * F5, F1 = F8 + F12   (x k, idx)"),
    (0x1c8921, "703e81082314", "F3 = F1 - F4, R2 = R1   (- 2^31; S2 = S1 too)"),
    (0x1c8924, "012200082234", "IF GE F2 = F3 - F4"),
    (0x1c8927, "018cd220", "R2 = TRUNC F2"),
    (0x1c8929, "753f118ca320", "F3 = FLOAT R2, M3 = S2   (PEy's index)"),
    (0x1c892c, "01020008133f", "IF LT F3 = F3 + F15   (+ 2^32)"),
    (0x1c892f, "703f12082813", "F8 = F1 - F3, M4 = R2   (f; PEx's index)"),
    (0x1c8932, "46fe00882ab8", "F10 = F11 - F8, R1 = DM(M3, I3)   (1 - f; S1 = T[iy])"),
    (0x1c8935, "42fe01081979", "F9 = F7 + F9, R2 = DM(M3, I1)   (S2 = T[iy + 1])"),
    (0x1c8938, "433a00800000", "IF NOT TF R1 = DM(M4, I1)   (R1 = T[ix])"),
    (0x1c893b, "413a01000000", "IF NOT TF R2 = DM(M4, I0)   (R2 = T[ix + 1])"),
    (0x1c893e, "01930d1a", "F13 = F1 * F10   (T0 (1 - f))"),
    (0x1c8940, "01930382", "F3 = F8 * F2   (f T1)"),
    (0x1c8942, "01881d3d", "F13 = F3 + F13"),
    (0x1c8944, "0188220d", "F2 = F0 - F13   (y)"),
    (0x1c8946, "0193082c", "pass 2: F8 = F2 * F12   (x * 511.5)"),
    (0x1c8948, "01d80190", "F0 = F2 * F5, F1 = F8 + F12   (x k, idx)"),
    (0x1c894a, "703e81082314", "F3 = F1 - F4, R2 = R1   (- 2^31; S2 = S1 too)"),
    (0x1c894d, "012200082234", "IF GE F2 = F3 - F4"),
    (0x1c8950, "018cd220", "R2 = TRUNC F2"),
    (0x1c8952, "753f118ca320", "F3 = FLOAT R2, M3 = S2   (PEy's index)"),
    (0x1c8955, "01020008133f", "IF LT F3 = F3 + F15   (+ 2^32)"),
    (0x1c8958, "703f12082813", "F8 = F1 - F3, M4 = R2   (f; PEx's index)"),
    (0x1c895b, "46fe00882ab8", "F10 = F11 - F8, R1 = DM(M3, I3)   (1 - f; S1 = T[iy])"),
    (0x1c895e, "42fe01000000", "R2 = DM(M3, I1)   (S2 = T[iy + 1])"),
    (0x1c8961, "433a00800000", "IF NOT TF R1 = DM(M4, I1)   (R1 = T[ix])"),
    (0x1c8964, "413a01000000", "IF NOT TF R2 = DM(M4, I0)   (R2 = T[ix + 1])"),
    (0x1c8967, "01930d1a", "F13 = F1 * F10   (T0 (1 - f))"),
    (0x1c8969, "01930382", "F3 = F8 * F2   (f T1)"),
    (0x1c896b, "01881d3d", "F13 = F3 + F13"),
    (0x1c896d, "0188220d", "F2 = F0 - F13   (y)"),
    (0x1c896f, "0193082c", "pass 3: F8 = F2 * F12   (x * 511.5)"),
    (0x1c8971, "01d801a0", "F0 = F2 * F6, F1 = F8 + F12   (x k, idx)"),
    (0x1c8973, "703e81082314", "F3 = F1 - F4, R2 = R1   (- 2^31; S2 = S1 too)"),
    (0x1c8976, "012200082234", "IF GE F2 = F3 - F4"),
    (0x1c8979, "018cd220", "R2 = TRUNC F2"),
    (0x1c897b, "753f118ca320", "F3 = FLOAT R2, M3 = S2   (PEy's index)"),
    (0x1c897e, "01020008133f", "IF LT F3 = F3 + F15   (+ 2^32)"),
    (0x1c8981, "703f12082813", "F8 = F1 - F3, M4 = R2   (f; PEx's index)"),
    (0x1c8984, "46fe00882ab8", "F10 = F11 - F8, R1 = DM(M3, I3)   (1 - f; S1 = T[iy])"),
    (0x1c8987, "42fe01000000", "R2 = DM(M3, I1)   (S2 = T[iy + 1])"),
    (0x1c898a, "433a00800000", "IF NOT TF R1 = DM(M4, I1)   (R1 = T[ix])"),
    (0x1c898d, "413a01000000", "IF NOT TF R2 = DM(M4, I0)   (R2 = T[ix + 1])"),
    (0x1c8990, "01930d1a", "F13 = F1 * F10   (T0 (1 - f))"),
    (0x1c8992, "01930382", "F3 = F8 * F2   (f T1)"),
    (0x1c8994, "01881d3d", "F13 = F3 + F13"),
    (0x1c8996, "0188220d", "F2 = F0 - F13   (y)"),
    (0x1c8998, "0193082c", "pass 4: F8 = F2 * F12   (x * 511.5)"),
    (0x1c899a, "01d80190", "F0 = F2 * F5, F1 = F8 + F12   (x k, idx)"),
    (0x1c899c, "703e81082314", "F3 = F1 - F4, R2 = R1   (- 2^31; S2 = S1 too)"),
    (0x1c899f, "012200082234", "IF GE F2 = F3 - F4"),
    (0x1c89a2, "018cd220", "R2 = TRUNC F2"),
    (0x1c89a4, "753f118ca320", "F3 = FLOAT R2, M3 = S2   (PEy's index)"),
    (0x1c89a7, "01020008133f", "IF LT F3 = F3 + F15   (+ 2^32)"),
    (0x1c89aa, "703f12082813", "F8 = F1 - F3, M4 = R2   (f; PEx's index)"),
    (0x1c89ad, "46fe00882ab8", "F10 = F11 - F8, R1 = DM(M3, I3)   (1 - f; S1 = T[iy])"),
    (0x1c89b0, "42fe01000000", "R2 = DM(M3, I1)   (S2 = T[iy + 1])"),
    (0x1c89b3, "433a00800000", "IF NOT TF R1 = DM(M4, I1)   (R1 = T[ix])"),
    (0x1c89b6, "413a01000000", "IF NOT TF R2 = DM(M4, I0)   (R2 = T[ix + 1])"),
    (0x1c89b9, "013e00130d1a", "F13 = F1 * F10   (T0 (1 - f))"),
    (0x1c89bc, "013e00130382", "F3 = F8 * F2   (f T1)"),
    (0x1c89bf, "013e00081d3d", "F13 = F3 + F13"),
    (0x1c89c2, "013e00082d0d", "F13 = F0 - F13   (y)"),
    (0x1c89c5, "54be86881979", "F9 = F7 + F9, DM(I2, M2) = R13   (buf i, i + 1)"),
    (0x1c89c8, "142200200000", "BIT CLR MODE1 0x200000"),
    (0x1c89cb, "0001", "NOP"),
    (0x1c89cc, "723e803f", "R0 = M1"),
    (0x1c89ce, "01821000", "R0 = PASS R0"),
    (0x1c89d0, "072000000016", "IF NE JUMP done   (the tail ran)"),
    (0x1c89d3, "01802111", "R1 = R1 - R1"),
    (0x1c89d5, "723f923f", "M4 = M3   (PEy's index: the last sample's, as stock leaves M4; a tail run sets it again)"),
    (0x1c89d7, "01acc0e1", "BTST R14 BY R1"),
    (0x1c89d9, "07100000000d", "IF SZ JUMP done   (even count)"),
    (0x1c89dc, "0fa10001", "M1 = 1"),
    (0x1c89de, "703ea93f", "S2 = R1   (0)"),
    (0x1c89e0, "073e04ffff33", "JUMP do (DB)"),
    (0x1c89e3, "0f800001", "R0 = 1   (one pass, SISD: PEx alone)"),
    (0x1c89e5, "0001", "NOP"),
    (0x1c89e6, "9e080501", "ureg 0xa = DM(1, I7)"),
    (0x1c89e8, "9e080682", "ureg 0xd = DM(2, I7)"),
    (0x1c89ea, "9e080983", "ureg 0x13 = DM(3, I7)"),
    (0x1c89ec, "9e081084", "ureg 0x21 = DM(4, I7)"),
    (0x1c89ee, "9e081105", "ureg 0x22 = DM(5, I7)"),
    (0x1c89f0, "9e081186", "ureg 0x23 = DM(6, I7)"),
    (0x1c89f2, "9e083b87", "ureg 0x77 = DM(7, I7)"),
    (0x1c89f4, "9e083b08", "ureg 0x76 = DM(8, I7)"),
    (0x1c89f6, "9e082809", "ureg 0x50 = DM(9, I7)"),
    (0x1c89f8, "9e08288a", "ureg 0x51 = DM(10, I7)"),
    (0x1c89fa, "9e08290b", "ureg 0x52 = DM(11, I7)"),
    (0x1c89fc, "9e08298c", "ureg 0x53 = DM(12, I7)"),
    (0x1c89fe, "9e082a0d", "ureg 0x54 = DM(13, I7)"),
    (0x1c8a00, "9e082a8e", "ureg 0x55 = DM(14, I7)"),
    (0x1c8a02, "9e082b0f", "ureg 0x56 = DM(15, I7)"),
    (0x1c8a04, "9e082b90", "ureg 0x57 = DM(16, I7)"),
    (0x1c8a06, "9e082c11", "ureg 0x58 = DM(17, I7)"),
    (0x1c8a08, "9e082c92", "ureg 0x59 = DM(18, I7)"),
    (0x1c8a0a, "9e082d13", "ureg 0x5a = DM(19, I7)"),
    (0x1c8a0c, "9e082d94", "ureg 0x5b = DM(20, I7)"),
    (0x1c8a0e, "9e082e15", "ureg 0x5c = DM(21, I7)"),
    (0x1c8a10, "9e082e96", "ureg 0x5d = DM(22, I7)"),
    (0x1c8a12, "9e082f97", "ureg 0x5f = DM(23, I7)"),
    (0x1c8a14, "073e04000011", "JUMP 0x1c8a25 (DB)"),
    (0x1c8a17, "158700000018", "I7 = MODIFY(I7, 24)"),
    (0x1c8a1a, "0001", "NOP"),
    (0x1c8a1b, "0001", "NOP   (never run)"),
    (0x1c8a1c, "0001", "NOP   (never run)"),
    (0x1c8a1d, "0001", "NOP   (never run)"),
    (0x1c8a1e, "0001", "NOP   (never run)"),
    (0x1c8a1f, "0001", "NOP   (never run)"),
    (0x1c8a20, "0001", "NOP   (never run)"),
    (0x1c8a21, "0001", "NOP   (never run)"),
    (0x1c8a22, "0001", "NOP   (never run)"),
    (0x1c8a23, "0001", "NOP   (never run)"),
    (0x1c8a24, "0001", "NOP   (never run)"),
)
BROKEN_AT, BROKEN_WORD = 0x1c88eb, "0f06404f5c29"   # the control: 2.24 one bit off
STOCK = bytes.fromhex(   # stock's bytes over the same span, load order
    "bf0400690000120f2600a873080fff4300c0040f004f0000110f260028740c0f8f3f295c0e0d800036009299930192028e012b3293012801"
    "93012c0018c83e70088114262201080064228c0120d23f700c1220a6020108006f163e01080079193e0108001625be04006100007e518800"
    "b522be41000300003e01130012023e01130056013e01080012123e0108000222be55008100000e0700006c00140f2600a873090fff4300c0"
    "90999301090288012911070f004f00003e700881172c120f2600a87322010800c7228c0120d23f700c1220ac02010800cf1c2ec600070004"
    "3700110f26002874040f8f3f295c020d80002b001cc9be0402610012be410806b1207e5193001c08be591300100c3e01130009013e015800"
    "808c3e01080019123e0108008c21be558880272c3f708000000022010800c7223e010c0020d23f700c1220ac02010800cf1cbe0408651c2c"
    "be49820000127e5959008c829301c101930102028801121288018222b295a801e0820e0700006c00140f2600a873090fff4300c090999301"
    "090288012911070f004f00003e700881172c120f2600a87322010800c7228c0120d23f700c1220ac02010800cf1c2ec6000700043700110f"
    "26002874040f0f40295c020d80002b001cc9be0402610012be410806b1207e5193001c08be591300100c3e01130009013e015800808c3e01"
    "080019123e0108008c21be558880272c3f708000000022010800c7223e010c0020d23f700c1220ac02010800cf1cbe0408651c2cbe498200"
    "00127e5959008c829301c101930102028801121288018222b295a801e0820e0700006d00140f2600a873090fff4300c09099930109028801"
    "2911070f004f00003e700881172c120f2600a87322010800c7218c0110d13e700c9210ac02010800cf1c1ec6000700043800110f26002874"
    "040f8f3f295c010d80002c0088012c21be0402610012be410806b1207e5193001c08be591300100c3e01130009013e01580080c23e010800"
    "19113e010800c222be550881172c3e700081000022010800c7213e010c0010d13e700c9210ac02010800cf1cbe0408652c2cbe4982000012"
    "7e5959008c829301c101930102028801121288018222b295")


def _word(value: int, nbytes: int) -> bytes:
    """an instruction word in load order: each 16-bit parcel little-endian"""
    be = value.to_bytes(nbytes, "big")
    return b"".join(be[i:i + 2][::-1] for i in range(0, nbytes, 2))


def assemble(broken: bool = False) -> bytes:
    """LISTING's words in load order (broken: the control's one word in place)"""
    return b"".join(_word(int(BROKEN_WORD if broken and at == BROKEN_AT else w, 16), len(w) // 2)
                    for at, w, _ in LISTING)


def _patches(code: bytes) -> list[Patch]:
    return [Patch(JZ_AT, _word(0x070E04000053, 6), _word(0x070E04000000 | (MIX - JZ_AT), 6)),
            Patch(AT, STOCK, code)]


RETURN = 0x1C8AA3                               # the folder's RETURN's last delay slot (RFRAME): its only way out

SAVINGS = {"drum-fold": Saving(
    "FM DRUM: the wave folder's four passes in one loop, two samples at once (PEx, PEy)",
    patches=lambda: _patches(assemble()), broken=lambda: _patches(assemble(broken=True)),
    exits=lambda: (RETURN,),
    declared={"ASTATX": "equal in every bit the runner knows in both runs; only its knowledge of CACC (bits 24-31) "
                        "differs: the rewrite reads ASTATX at 0x1c8891 and writes the word back before 0x1c8a25, and "
                        "stock's folder (0x1c8891 .. 0x1c8a25) has no COMP and no ASTAT write, so on the unit CACC is "
                        "the entry's in both and the mix's COMP at 0x1c8a47 shifts the same bits; stock reads ASTATX "
                        "as a word only to save and restore a context",
              "mem below I7": "the rewrite's 24-word frame under the stack pointer (I7 - 23 .. I7 - 1 once it has "
                              "returned: its saved registers); free stack, which stock's own frames, calls and interrupts "
                              "write before they read"})}
