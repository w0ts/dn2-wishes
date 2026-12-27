"""SWARMER's swarm oscillator (`0x1c3daf`, six a voice): its sample loop rewritten, the output word for word stock's.

Stock spends 26 instructions a sample; this loop spends 20, plus one a call (docs/research/sharc/stock-machines.md,
"SWARMER"). The arithmetic is stock's own, operation for operation, in the same order and the same modes (ALUSAT on,
the 80-bit MRF):

    P = fext(P + I, 0:26)        the phase (ALU add, saturating, as stock)
    s = P + D*mod                (SSI multiply; saturating add)
    idx = s[16:26], f = s[0:16] << 15, nf = 0x7fffffff - f
    a = MR1(alo*nf + ahi*f)      the two 16-bit samples of table A at idx, interpolated (SSF)
    b = the same for table B
    g += dA, h += dB             (saturating adds)
    out = MR1(a*g + b*h)         (SSF)

Where it differs from stock is only how the results are read and where the work sits:

- stock accumulates into MRF and reads it with `Rn = SAT MRF (SF)`; this loop uses the register-result form
  `Rn = MRF + Rx*Ry (SSF)`, which writes the same MR1 word. They agree because the sums never come near saturation:
  |alo*nf + ahi*f| <= 2^15 * (2^31 - 1), so the 80-bit value is under 2^47; |a*g + b*h| <= 2 * 2^15 * 2^31, so under 2^48.
  SAT only changes a value of 2^63 or more.
- after the last sample, one `MRF = MRF + b*h (SSF)` leaves MRF holding stock's last sum, as stock's SAT read does (the
  proof's state check at every exit compares it).
- `q = fext(s, 0:26)` then `idx = q >> 16` and `fext(q, 0:16)` read the same bits as `fext(s, 16:10)` and `fext(s, 0:16)`.
- loads, the table index move, the two MODIFYs and the store ride on compute instructions (stock gives several of them an
  instruction of their own), and the output store of sample k rides in the loop pass of sample k + 1.

The rewrite covers the loop region only, `0x1c3e1d` .. `0x1c3eae`: stock's set-up before it and its exit after it (the
target of the n = 0 jump) stay as they are, so no jump into or out of the region moves. The rewrite is shorter than the
region; the rest is unreachable (behind an unconditional jump that only the n = 1 path takes) and holds NOPs.

Register use is stock's: scratch R0 R1 R2 R4 R8 R12 M4 I0 (I0 restored by stock's exit), and R5 R6 R7 R9 R10 R11 R13 R14
R15 that stock's entry saved and its exit restores. R3 is not touched.
"""

from __future__ import annotations

from . import Patch, Saving

START, END = 0x1c3e1d, 0x1c3eae                     # stock's loop region (END: stock's exit, kept)

STOCK = bytes.fromhex(
    "92939701d202800112123e021030a2803e0200782af03f703f123e0210202a003e020000620f0a0fff7fffff3e0480a2a6277e510201f0a9"
    "3e021220f2003e0497e3f7c07e81817f22f09b0126c03e0212202f00900100953e020178fff0970127c09b01f6c090010092970154c09b012c"
    "c000070004530090010092b29b090d80004a00be5380001b129701d10f3e021030128080011f123e021030f2803e0200782ff03f703f123e02"
    "10202f003e020000720f8001a7293e0480a2ce1c7e51000140143e021220f2003e0497e3f9c07e81817f22f03e011b0027c03e0212202f003e"
    "01100000963e01170029c03e0201782ff03e011b0027c03e01100000923e01170064c03e011b002cc03e0110000092be5b0081000080011b12"
    "3e0210301280")

TRUE, EQ, NE = 31, 0, 16                            # condition codes
I0, I1, I2, I3, I5 = 0, 1, 2, 3, 5
M4, M5, M6 = 4, 5, 6
UREG_M4 = 0x24
NOP16 = (1).to_bytes(2, "little")                  # Type 21c NOP, 16 bits (stock uses it 679 times)


# -- compute fields (23 bits), the encodings stock itself uses -----------------------------------------------------------
def _alu(op: int, rn: int, rx: int, ry: int) -> int:
    return op << 12 | rn << 8 | rx << 4 | ry


def add(rn: int, rx: int, ry: int) -> int:           # Rn = Rx + Ry (saturating under ALUSAT)
    return _alu(0x01, rn, rx, ry)


def sub(rn: int, rx: int, ry: int) -> int:           # Rn = Rx - Ry
    return _alu(0x02, rn, rx, ry)


def dec(rn: int, rx: int) -> int:                    # Rn = Rx - 1 (stock 0x1c3e36)
    return _alu(0x2a, rn, rx, 0)


def _mul(op: int, rn: int, rx: int, ry: int) -> int:
    return 0x100000 | op << 12 | rn << 8 | rx << 4 | ry


def mul_ssi(rn: int, rx: int, ry: int) -> int:       # Rn = Rx * Ry (SSI)
    return _mul(0x70, rn, rx, ry)


def mrf_ssf(rx: int, ry: int) -> int:                # MRF = Rx * Ry (SSF)
    return _mul(0x7c, 0, rx, ry)


def rn_mac_ssf(rn: int, rx: int, ry: int) -> int:    # Rn = MRF + Rx * Ry (SSF): MR1 of the sum, MRF unchanged
    return _mul(0xb8, rn, rx, ry)


def mrf_mac_ssf(rx: int, ry: int) -> int:            # MRF = MRF + Rx * Ry (SSF), stock's 0x1c3ea0
    return _mul(0xbc, 0, rx, ry)




# -- immediate shifter fields (Type 6): (dataex, shiftimm23) ---------------------------------------------------------------
def fext(rn: int, rx: int, pos: int, length: int) -> tuple[int, int]:
    return length >> 2, 0x10 << 16 | (pos | (length & 3) << 6) << 8 | rn << 4 | rx


def fext_se(rn: int, rx: int, pos: int, length: int) -> tuple[int, int]:
    return length >> 2, 0x12 << 16 | (pos | (length & 3) << 6) << 8 | rn << 4 | rx


def _shift(op: int, rn: int, rx: int, by: int) -> tuple[int, int]:
    amount = by & 0xfff
    return amount >> 8, op << 16 | (amount & 0xff) << 8 | rn << 4 | rx


def lshift(rn: int, rx: int, by: int) -> tuple[int, int]:
    return _shift(0x00, rn, rx, by)


def ashift(rn: int, rx: int, by: int) -> tuple[int, int]:
    return _shift(0x01, rn, rx, by)


# -- instruction forms: (short words, frame) with the frame MSB-aligned in 48 bits ---------------------------------------
def c32(compute: int) -> tuple[int, int]:            # Type 2a short: compute alone, 32 bits
    return 2, (0x01800000 | compute) << 16


def c48(compute: int) -> tuple[int, int]:            # Type 2a: compute alone, 48 bits (a hardware loop's last 11
    return 3, 0x010000000000 | TRUE << 33 | compute  # instructions must be 48-bit, PRM 4-42; stock's loop does so too)


def shf(op: tuple[int, int]) -> tuple[int, int]:     # Type 6b: immediate shift alone
    dataex, imm = op
    return 3, 0x020000000000 | TRUE << 33 | dataex << 27 | imm


def shf_mem(op: tuple[int, int], i: int, m: int, dreg: int, store: bool) -> tuple[int, int]:   # Type 6a: shift + DM(Ii,Mm)
    dataex, imm = op
    return 3, (0x800000000000 | i << 41 | m << 38 | TRUE << 33 | int(store) << 31 | dataex << 27 | dreg << 23 | imm)


def cmem(compute: int, i: int, m: int, ureg: int, store: bool) -> tuple[int, int]:   # Type 3a: compute + DM(Ii,Mm), post-modify
    return 3, (0x400000000000 | 1 << 44 | i << 41 | m << 38 | TRUE << 33 | int(store) << 31 | ureg << 23 | compute)


def cmove(compute: int, dst: int, src: int) -> tuple[int, int]:   # Type 5a: compute + ureg = ureg
    return 3, (0x700000000000 | (src >> 2) << 38 | TRUE << 33 | (src >> 1 & 1) << 32 | (src & 1) << 31 | dst << 23 | compute)


def cmod_i2(compute: int) -> tuple[int, int]:        # Type 7a: compute + I0 = MODIFY(I2, M4), stock's word 0x1c3e79
    return 3, 0x043ea2800000 | compute


def cmod_i3(compute: int) -> tuple[int, int]:        # Type 7a: compute + I0 = MODIFY(I3, M4), stock's word 0x1c3e82
    return 3, 0x043ee3800000 | compute


def load16(i: int, m: int, dreg: int) -> tuple[int, int]:   # Type 3c: Rd = DM(Ii, Mm), 16 bits
    return 1, 0x901000000000 | i << 41 | m << 38 | dreg << 32


def r10_max() -> tuple[int, int]:                    # Type 17a: R10 = 0x7fffffff, stock's word 0x1c3e30
    return 3, 0x0f0a7fffffff


def jump(cond: int, label: str) -> tuple[int, str, int]:   # Type 8a relative, delayed
    return 3, label, 0x070000000000 | cond << 33 | 1 << 26


def do_lce(count: int, label: str) -> tuple[int, str, int]:   # Type 12a: LCNTR = Rcount, DO label UNTIL LCE
    return 3, label, 0x0d0000800000 | count << 32


def _program(broken: bool) -> list:
    """the region's code, labels as strings; BROKEN: every output word MR1(a*g + a*g), the proof's control"""
    r1, r2, r4, r5, r6, r7, r9, r10, r11, r12, r13, r14, r15 = 1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15
    r0 = 0
    return [
        # sample 0, with stock's P0, g0, h0 (r1, r4, r12); D = r13, I = r11, dA = r0, dB = r14, n = r15
        load16(I1, M6, r5),                                  # mod[0]
        r10_max(),                                           # C = 0x7fffffff
        c32(mul_ssi(r5, r13, r5)),                           # m = D * mod
        c32(add(r2, r1, r5)),                                # s = P + m
        shf(fext(r5, r2, 16, 10)),                           # idx
        shf(fext(r6, r2, 0, 16)),
        shf(lshift(r6, r6, 15)),                             # f
        cmove(sub(r7, r10, r6), UREG_M4, r5),                # nf = C - f; M4 = idx
        cmod_i2(dec(r9, r15)),                               # loop count n - 1 (its AZ decides n = 1); I0 = A + idx
        load16(I0, M5, r2),                                  # A[idx], A[idx + 1]
        shf(fext_se(r15, r2, 0, 16)),                        # alo
        cmod_i3(mrf_ssf(r15, r7)),                           # MRF = alo * nf; I0 = B + idx
        shf_mem(ashift(r2, r2, -16), I0, M5, r5, False),     # ahi; B[idx], B[idx + 1]
        c32(rn_mac_ssf(r15, r2, r6)),                        # a = MR1(MRF + ahi * f)
        shf(fext_se(r2, r5, 0, 16)),                         # blo
        shf(ashift(r5, r5, -16)),                            # bhi
        c32(mrf_ssf(r2, r7)),                                # MRF = blo * nf
        c32(rn_mac_ssf(r7, r5, r6)),                         # b
        jump(NE, "loop"),                                    # n != 1: the loop; its two delay slots finish sample 0
        c32(mrf_ssf(r15, r4)),                               # MRF = a * g
        c32(rn_mac_ssf(r6, *((r15, r4) if broken else (r7, r12)))),   # out0 = MR1(MRF + b * h), stored below
        # n = 1: MRF left as stock leaves it (a*g + b*h), the store and the phase step, then stock's exit
        c32(mrf_mac_ssf(r7, r12)),
        jump(TRUE, "exit"),
        cmem(add(r2, r1, r11), I5, M6, r6, True),            # DM(I5, M6) = out; P + I
        shf(fext(r1, r2, 0, 26)),                            # P
        "pad",
        "loop",
        do_lce(r9, "last"),
        # samples 1 .. n-1, a pass each; the pass of sample k stores the output word of sample k - 1. Every
        # instruction of the body is 48-bit (the last 11 must be, PRM 4-42)
        cmem(add(r2, r1, r11), I1, M6, r5, False),           # P + I; mod[k]
        shf_mem(fext(r1, r2, 0, 26), I5, M6, r6, True),      # P; DM(I5, M6) = out[k - 1]
        c48(mul_ssi(r5, r13, r5)),                           # m
        c48(add(r2, r1, r5)),                                # s
        shf(fext(r5, r2, 16, 10)),                           # idx
        cmove(add(r4, r4, r0), UREG_M4, r5),                 # g += dA; M4 = idx
        shf(fext(r6, r2, 0, 16)),
        shf(lshift(r6, r6, 15)),                             # f
        cmod_i2(sub(r7, r10, r6)),                           # nf; I0 = A + idx
        cmem(add(r12, r12, r14), I0, M5, r2, False),         # h += dB; A[idx], A[idx + 1]
        shf(fext_se(r9, r2, 0, 16)),                         # alo
        cmod_i3(mrf_ssf(r9, r7)),                            # MRF = alo * nf; I0 = B + idx
        shf_mem(ashift(r2, r2, -16), I0, M5, r5, False),     # ahi; B[idx], B[idx + 1]
        c48(rn_mac_ssf(r9, r2, r6)),                         # a
        shf(fext_se(r15, r5, 0, 16)),                        # blo
        shf(ashift(r5, r5, -16)),                            # bhi
        c48(mrf_ssf(r15, r7)),                               # MRF = blo * nf
        c48(rn_mac_ssf(r15, r5, r6)),                        # b
        c48(mrf_ssf(r9, r4)),                                # MRF = a * g
        "last",
        c48(rn_mac_ssf(r6, *((r9, r4) if broken else (r15, r12)))),   # out[k]
        # after the loop: the last store and the phase step, and MRF left as stock leaves it (a*g + b*h), falling into
        # stock's exit at END
        cmem(add(r2, r1, r11), I5, M6, r6, True),
        shf(fext(r1, r2, 0, 26)),
        c32(mrf_mac_ssf(r15, r12)),
    ]


def _words(frame: int, nsw: int) -> bytes:
    """load order: each short word little-endian, the frame's most significant short word first"""
    return b"".join(((frame >> (32 - 16 * k)) & 0xffff).to_bytes(2, "little") for k in range(nsw))


def assemble(broken: bool = False) -> bytes:
    """the region's new bytes, as long as stock's"""
    prog = _program(broken)
    total = END - START
    fixed = sum(x[0] for x in prog if not isinstance(x, str))
    if fixed > total:
        raise ValueError(f"the rewrite needs {fixed} short words, the region has {total}")
    pad = total - fixed
    labels, at = {"exit": END}, START
    for x in prog:
        if isinstance(x, str):
            if x == "pad":
                at += pad
            else:
                labels[x] = at
        else:
            at += x[0]
    out, at = bytearray(), START
    for x in prog:
        if x == "pad":
            out += NOP16 * pad                           # unreachable: after the n = 1 path's jump
            at += pad
            continue
        if isinstance(x, str):
            continue
        nsw = x[0]
        if len(x) == 3:                                  # a branch: (nsw, label, frame without the offset)
            frame = x[2] | (labels[x[1]] - at) & (0xffffff if x[2] >> 40 == 0x07 else 0x7fffff)
        else:
            frame = x[1]
        out += _words(frame, nsw)
        at += nsw
    if at != END or len(out) != len(STOCK):
        raise ValueError("the rewrite does not end at stock's exit")
    return bytes(out)


def _patches() -> list[Patch]:
    return [Patch(START, STOCK, assemble())]


def _broken() -> list[Patch]:
    return [Patch(START, STOCK, assemble(broken=True))]   # out = a*g twice: wrong wherever a*g != b*h


SAVINGS = {
    "swarm-osc": Saving("SWARMER: the swarm oscillator's sample loop (0x1c3daf), 20 instructions a sample for stock's 26",
                        _patches, _broken,
                        exits=lambda: (0x1C3ED0,)),     # 0x1c3daf's RETURN's last delay slot (RFRAME): its only way out
}
