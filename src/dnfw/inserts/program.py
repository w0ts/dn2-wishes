"""The inserts' DSP code, in the DSL (dnfw.perc.dsl Prog): emitted as SHARC assembly (inserts.asm)
and run in Python as its exact model, held bit for bit to dnfw.inserts.ref.

**Where it runs.** Our per-block chain before the stock voice chain: the block counter, PERC, the
sample machines (smp.asm), which JUMPs here (dnfw.waverider.dsp.INS_SW) instead of to PING; this
pass ends with a JUMP to PING (dnfw.waverider.dsp.PING_SW), which restores the registers the chain
saved and returns to the stock chain. So every machine has rendered into its track buffer, and the
filter, amp and pan are still to come. Like PING it uses the registers freely.

2026-11-10, two slots a track: first, when the ColdFire's change word (design.GEN) moved, the 56
packed words (design.PACK) are unpacked into TABLE (32 records x 8 words: type | instance << 4, MIX,
K1..K6), which this pass, the post pass and the bus pass read. Then for each voice slot s and insert
slot j (i = 2 s + j, slot 1 before slot 2): the track s plays, its record 2 tr + j; when that is a built
type, its state (8 words at STATE + 32 i, zeros when the type or the track changed), the insert run over
the voice's buffer in place. OFF (and a type this pass does not run) costs a load and a compare.

2026-11-28 (fx1-swap, the User): four slots a track, i = 4 s + j: INSERT 1 (j 0), then FX 1/3's swaps of BR, OVER, SRR
(j 1..3, voice types only); INSERT 2 and its move to the bus (2026-11-11, design.MOVERS) are gone. Records in two
areas (unpack), the instances' state in L1 block 2 (STATE). The insert itself (one) is a callable at
design.INS_ONE_SW, after the entry's JUMP.

SUB, DIST, GATER, RING (types 9..12, either slot): ported from Optimist (GPL-3.0-only, the User's own),
firmware/src/fx/insfx/insfx.c, fx.c, insfx/gater.c (dnfw.inserts.ref, docs/design/effects/inserts.md). DIST shares
FUZZ's loop (fz_loop, emitted once). Each is a builder part (design.PART): left out, it is not emitted
and plays as OFF.
"""

from __future__ import annotations

import contextlib

import functools
import struct

from ..engines.analog2 import para as PARA
from ..fdn8 import program as FP
from ..perc import guard as G
from ..perc import msched as MS
from ..perc.dsl import Mem, Prog
from . import design as D
from . import paragain as PG

# 2026-11-28 (four slots, fx1-swap): 64 x 32 bytes of state in L1 block 2 (dnfw.waverider.dsp.INS_STATE_L1B2, between
# the P-I delay lines and FILTER 2's data; L1 0x2e3000 + 1 KB until then); the claim at dnfw.waverider.dsp.INS_STATE_DM
# (0x2e3000) holds the unpacked records and flags, then the pass's words and tables, then K2_TAB
STATE = 0x31A000
STATE_BYTES = D.RECORDS * 4 * D.STATE_WORDS
TABLE = D.TABLE                  # the unpacked records (design.TABLE), and the last change word seen
CLAIM = TABLE                    # the L1 claim's start (dnfw.waverider.dsp.INS_STATE_DM)
SCRATCH = D.FLAGS + 4 * D.FLAG_WORDS     # the pass's own words
_NAMES = ["t", "i", "j", "rec", "w1", "sa", "buf", "gn"] + [f"p{k}" for k in range(7)] + [f"s{k}" for k in range(8)] + [
    "g", "c", "b", "y0", "k", "thr", "cnt",
    "gd", "step", "lvl", "d", "rb", "sel", "tr",
    # SUB DIST GATER RING (ports3, 2026-11-09): FUZZ's loop's values (DIST shares it), GATER's block values
    "pa", "rel", "a1", "lv", "kl", "fz", "inv", "inc", "sl", "nsl", "pat", "nx", "b1", "h0", "h1",
    "ret",                       # one's return address - 1 (2026-11-11: the bus pass calls it too)
    "aa", "au", "at",            # AUTO (design.AUTO_L2): the aux words' address, on (1.0) / off, PGAIN's gain T
    "icost", "ist", "d0", "d31",  # the gate (2026-11-12): this type's bound, its status, the dry's first and last
    "qa", "zin", "ap0", "ap1",   # quiet (2026-11-12): the mark's address, the input's OR, AUTO's powers before
    "tpg",                       # TAPE's PGAIN (2026-11-13), the gain
    "lb", "ddr",                 # (2026-11-29, swap-fast) the slot's block in L1 (LBUF): 1 / 0, its DDR buffer
    "np", "bk",                  # (2026-12-07, fix5auto) passes left (2: a fresh instance measures its own first block), the real
                                 # buffer's address while pass 1 runs on XBUF
    "rc",                        # (2026-12-12, fx-ports) RECT's rectifier c in the shared loop (1.0 for FUZZ and DIST)
    "rz",                        # (2026-12-19) 1: a TAPE or FLNG that starts or comes back this block: its ring to clear, once let run
    "gl"]                        # (2.0 stage 3) a genie step's return address - 1 (genie_call: the unit's leaf calls use I12)
C = {n: SCRATCH + 4 * k for k, n in enumerate(_NAMES)}
assert len(C) == len(_NAMES)
SCRATCH_BYTES = 4 * len(_NAMES)
# GATER's tables after the words: RATE's 1 / ticks (float32), the 16 patterns (loaded with the state)
RATE_TAB = SCRATCH + SCRATCH_BYTES
PAT_TAB = RATE_TAB + 4 * len(D.GT_RATE)
COST_TAB = PAT_TAB + 4 * len(D.GT_PAT)            # 2026-11-12: each type's guard bound (design.COST, 0 for the others)
TP_TAB = COST_TAB + 4 * len(D.NAMES)               # 2026-11-14 (insfx): TAPE's stage 2 reads these through I2
TP_CONST = (D.LCG_A, D.LCG_C, (-31) & 0xFFFFFFFF, 4)   # the LCG's multiplier and increment, its scale, a word's bytes
FZ_TAB = TP_TAB + 4 * len(TP_CONST)               # 2026-11-14 (insfx): the held loops' constants, read through I2
_K_NAMES = ("nin", "in", "zero", "one", "gk", "m1", "half", "x15", "dcr", "quarter", "fdoff", "four", "two31",
            "three", "hmdrv", "sbdn", "sbup", "sbthr", "two")
FZ_CONST = (-D.IN_MAX, D.IN_MAX, 0.0, 1.0, D.FZ_GATE_K, -1.0, 0.5, 1.5, D.FZ_DC_R, 0.25, 0.25 + D.FD_OFFSET, 4.0,
            2.0 ** 31, 3.0, D.HM_DRIVE, D.SB_DN, D.SB_UP, D.SB_THR, 2.0)
assert len(_K_NAMES) == len(FZ_CONST)
GT_CONST = (D.GT_PAIR - 1, 14)                     # GATER's integers, after FZ_CONST (the same I2; the table is full)
TABLE_WORDS = ([struct.unpack("<I", struct.pack("<f", 1.0 / d))[0] for d in D.GT_RATE] + list(D.GT_PAT)
               + [D.COST.get(t, 0) for t in range(len(D.NAMES))] + list(TP_CONST)
               + [struct.unpack("<I", struct.pack("<f", x))[0] for x in FZ_CONST] + list(GT_CONST))
TABLES_END = FZ_TAB + 4 * (len(FZ_CONST) + len(GT_CONST))
assert STATE + STATE_BYTES <= 0x31B000           # (FILTER 2's data, dnfw.filter2.design.STATE)
# 2026-11-29 (swap-fast): a voice slot's block, copied from its DDR buffer into L1 once before its inserts (all four
# records) and back after them, when its track has a record the pass runs (PRE_TAB[t], set at the unpack): every
# insert then reads and writes L1, not DDR (the same words, so the same output bit for bit)
LBUF = STATE + STATE_BYTES                       # 32 floats (2026-12-26, abcfast: TAPE_SIMD's y between its two passes; the inserts work in place)
PRE_TAB = LBUF + 4 * D.BLOCK                     # 16 words: track t has a record the pre pass runs (BUILT)
XBUF = PRE_TAB + 4 * D.TRACKS                    # (2026-12-07, fix5auto) a copy of the block: a fresh AUTO instance's pass 1
assert XBUF + 4 * D.BLOCK <= 0x31B000
FRESH_TYPES = (D.FUZZ, D.DIST, D.FOLD, D.HARM, D.RECT)   # the types with AUTO that the fresh pass is for (TAPE: tapeclick's own fix)
FRESH_POWER = D.BLOCK * D.AUTO_FLOOR   # a block's sum of squares above which its input is not silence


def state_bytes() -> bytes:
    """the L1 claim from CLAIM: the unpacked records, the last change word and the skip flags, the pass's words (zeros),
    GATER's and the loops' tables, then K2_TAB (the held loops' sine coefficients and 2^30)"""
    head = bytes(RATE_TAB - CLAIM) + struct.pack(f"<{len(TABLE_WORDS)}I", *TABLE_WORDS)
    head += bytes(K2_TAB - CLAIM - len(head))
    return head + struct.pack(f"<{len(K2_WORDS)}I", *K2_WORDS)      # 2026-11-21 (fx-opt2): K2_TAB


def state_l1b2() -> bytes:
    """(2026-11-28) the instances' state (zeros), at STATE in L1 block 2"""
    return bytes(STATE_BYTES)


def auto_pre(p: Prog) -> None:
    """AUTO's gain this block (ref.Ref.auto_gain) in F10: 1.0 off (C['au'] 0), else C['at'] x sqrt(Pin / Pout) of the
    powers at C['aa']; F8, F9 = 0, the block's sums of squares (auto_sample). One copy, a leaf (its 1/x and sqrt
    inline: the inserts' L2 span). Clobbers R0-R5, R12, I4, I12"""
    p.call("ins_auto_pre", lambda: _auto_pre(p))


def _auto_pre(p: Prog) -> None:
    p.ld(2, C["aa"])
    p.seti(4, 2)
    p.ldi(5, 0, 4)                               # Pin
    p.ldi(0, 1, 4)                               # Pout
    p.fconst(1, D.AUTO_FLOOR)
    p.fop(5, 5, "MAX", 1)
    p.fop(0, 0, "MAX", 1)
    FP._recip(p)
    p.fop(0, 0, "*", 5)
    p.fconst(1, D.AUTO_R_MIN)
    p.fop(0, 0, "MAX", 1)
    p.fconst(1, D.AUTO_R_MAX)
    p.fop(0, 0, "MIN", 1)
    FP._sqrt(p)
    p.ld(1, C["at"])
    p.fop(10, 0, "*", 1)
    p.ld(1, C["au"])
    p.ifz(1, "EQ", lambda: p.fconst(10, 1.0), kind="f")
    p.fconst(8, 0.0)
    p.fconst(9, 0.0)


def auto_sample(p: Prog, x: int, o: int) -> None:
    """the dry F{x} and the wet F{o} into the sums (F8, F9), then the wet x AUTO's gain (F10). Clobbers F4"""
    p.fop(4, x, "*", x)
    p.fop(8, 8, "+", 4)
    p.fop(4, o, "*", o)
    p.fop(9, 9, "+", 4)
    p.fop(o, o, "*", 10)


def auto_post(p: Prog) -> None:
    """the block's sums into AUTO's powers at C['aa'] (ref.Ref.auto_end), on or off. One copy, a leaf. Clobbers
    R1-R3, R12, I4, I12"""
    p.call("ins_auto_post", lambda: _auto_post(p))


def _auto_post(p: Prog) -> None:
    p.ld(2, C["aa"])
    p.seti(4, 2)
    for k, acc in ((0, 8), (1, 9)):
        p.fconst(1, 1 / 32)
        p.fop(acc, acc, "*", 1)
        p.ldi(2, k, 4)
        p.fop(3, acc, "-", 2)
        p.fconst(1, D.AUTO_A)
        p.fop(3, 3, "*", 1)
        p.fop(2, 2, "+", 3)
        p.sti(k, 4, 2)


def fresh_np(p: Prog) -> None:
    """C['np'] = 2 when this instance is a FRESH one (ref.Ref.auto_fresh): any type but TAPE (its ring, and tapeclick's own fix;
    the types with AUTO are FUZZ, DIST, FOLD, HARM; the others, and AUTO off, give the same words twice) whose input power
    (Pin, at C['aa']) is at AUTO_FLOOR or less, on a block whose own input power (its 32 squares) is above 32 x AUTO_FLOOR;
    else 1. A note on a slot unused for about a second has both powers at the floor, so AUTO's gain was T, un-levelled
    (fix5auto: FUZZ +24 dB over its dry in the first block). A fresh block runs the type twice: C['icost'] (the guard's
    bound, set before) doubles. Inline (one call site; I4 at the powers (C['aa']) on entry and on exit). Clobbers R0-R2, R5, R6, R8, R11, R12, I0"""
    p.iconst(0, 1)
    p.st(C["np"], 0)
    p.ld(5, C["sel"])
    p.iconst(6, 1)
    for typ in (D.TAPE, D.FLNG, D.FILT):         # TAPE: its ring, and tapeclick's own fix; (2026-12-12) FLNG: its ring;
        if typ in D.BUILT:                       # FILT: no AUTO (the same words twice, twice the cost)
            p.iconst(1, typ)
            p.if_(5, "EQ", 1, lambda: p.iconst(6, 0), kind="i")

    def twice():
        p.iconst(0, 2)
        p.st(C["np"], 0)
        p.ld(8, C["icost"])
        p.lsh(8, 8, 1)
        p.st(C["icost"], 8)

    def own():
        p.ld(2, C["buf"])
        p.seti(0, 2)
        p.fconst(8, 0.0)

        p.ldpost(1, 0)                           # (2026-12-26, abcfast) the same squares and sums, each load riding on a

        def sq(last: bool = False):              # multiply, in a hardware loop
            p.fop(2, 1, "*", 1)
            if not last:
                p.ldpost(1, 0)
            p.fop(8, 8, "+", 2)
        hw(p, D.BLOCK - 1, sq)
        sq(True)
        p.ldi(0, 0, 4)                           # Pin (I4 at the powers: the caller set it)
        p.fconst(1, D.FRESH_K * D.BLOCK)
        p.fop(0, 0, "*", 1)
        p.fconst(1, FRESH_POWER)
        p.fop(0, 0, "MAX", 1)
        p.if_(8, "GT", 0, twice)
    p.ifz(6, "NE", own)


def _fresh_prep(p: Prog) -> None:
    """pass 1 of a fresh instance: the type runs over a copy of the block (XBUF), from the powers as they are"""
    p.ld(2, C["buf"])
    p.st(C["bk"], 2)
    p.seti(0, 2)
    p.iconst(2, XBUF)
    p.seti(1, 2)
    p.st(C["buf"], 2)

    def one_():
        p.ldpost(3, 0)
        p.stpost(1, 3)
    hw(p, D.BLOCK, one_)
    p.ld(2, C["aa"])                             # the powers from zero: pass 1 leaves A x the block's means
    p.seti(4, 2)
    p.fconst(0, 0.0)
    p.sti(0, 4, 0)
    p.sti(1, 4, 0)


def _fresh_between(p: Prog) -> None:
    """after pass 1: the real buffer again, the state words as the instance began; the powers are pass 1's (about A x the
    block's means: their ratio is the block's own), scaled by 1 / A to the means themselves"""
    p.ld(2, C["aa"])
    p.seti(4, 2)
    p.fconst(1, 1 / D.AUTO_A)
    for k in range(2):
        p.ldi(0, k, 4)
        p.fop(0, 0, "*", 1)
        p.sti(k, 4, 0)
    p.ld(2, C["bk"])
    p.st(C["buf"], 2)
    p.ld(2, C["sa"])
    p.seti(4, 2)
    p.iconst(2, C["s0"])
    p.seti(1, 2)

    def one_():
        p.ldpost(8, 4)
        p.stpost(1, 8)
    hw(p, D.STATE_WORDS, one_)


def passes(p: Prog, body) -> None:
    """BODY once; twice when C['np'] is 2 (fresh_np): pass 1 on a copy of the block, then (between) the real run on the
    powers it left. Emit mode: a loop over the passes"""
    p.ld(0, C["np"])
    p.iconst(1, 2)
    p.if_(0, "EQ", 1, lambda: _fresh_prep(p), kind="i")
    top = p.label("pass")
    p.place(top)
    if p.run:
        while True:
            body()
            p.ld(0, C["np"])
            p.dec(0, 0)
            p.st(C["np"], 0)
            if p.r[0] == 0:
                break
            _fresh_between(p)
        return
    body()
    p.ld(0, C["np"])
    p.dec(0, 0)
    p.st(C["np"], 0)
    done = p.label("passed")
    p.jump("EQ", done)
    _fresh_between(p)
    p.jump("", top)
    p.place(done)


def auto_set(p: Prog, t: float | None) -> None:
    """C['au'] = 1.0 when the type's knob G (p6) is on, C['at'] = p5 x T (None: no AUTO, FUZZ). Clobbers R0, R1"""
    p.fconst(0, 0.0)
    if t is None:
        p.st(C["au"], 0)
        return
    p.st(C["au"], 0)
    p.ld(0, C["p6"])
    p.fconst(1, D.AUTO_ON)
    p.if_(0, "GT", 1, lambda: (p.fconst(0, 1.0), p.st(C["au"], 0)))
    p.ld(0, C["p5"])
    if t != 1.0:
        p.fconst(1, t)
        p.fop(0, 0, "*", 1)
    p.st(C["at"], 0)


def fuzz(p: Prog) -> None:
    """FUZZ's block values (ref.Ref.fuzz); fz_loop runs it. Values p0 MIX, p1..p6"""
    p.ld(0, C["p1"])
    p.fconst(1, D.FZ_DRIVE_OCT)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.st(C["g"], 0)
    p.ld(0, C["p4"])
    p.fconst(1, D.FZ_PRE_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["k"], 0)
    p.ld(0, C["p5"])
    p.fconst(1, D.FZ_GATE_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["thr"], 0)
    p.fconst(1, 0.0)                             # (2026-11-29, fx-cost) no gate (thr 0): gg 1, no fade-in (as DIST's)

    def no_gate():
        p.fconst(1, 1.0)
        p.st(C["s2"], 1)
    p.if_(0, "EQ", 1, no_gate)
    p.fconst(0, D.FZ_PRE_A)
    p.st(C["pa"], 0)
    p.fconst(0, D.FZ_ENV_REL)
    p.st(C["rel"], 0)
    p.fconst(0, 1.0)
    p.st(C["a1"], 0)
    p.st(C["fz"], 0)
    p.ld(0, C["p6"])
    p.st(C["lv"], 0)
    p.st(C["at"], 0)                             # AUTO's T: PGAIN (2026-11-13)
    p.fconst(0, 0.0)
    p.st(C["kl"], 0)
    p.st(C["au"], 0)
    p.ld(2, C["rec"])                            # AUTO: field 0's bit 4 (design.FZ_AUTO_BIT)
    p.seti(4, 2)
    p.ldi(1, 0, 4)
    p.iconst(12, D.FZ_AUTO_BIT)
    p.iop(1, 1, "AND", 12)
    p.ifz(1, "NE", lambda: (p.fconst(0, 1.0), p.st(C["au"], 0)))
    fz_peak(p)                                   # (2026-11-21: the input's clip flag, the block's at once)


def dist(p: Prog) -> None:
    """DIST's block values (ref.Ref.dist): the drive over the peak (the follower s1 and the block's own, fz_peak), the low
    band (s0) dry"""
    auto_set(p, D.DS_LEV_MAX)                    # (first: lv reads C['au'])
    p.ld(0, C["p1"])
    p.fconst(1, D.DS_DRIVE_OCT)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.DS_DRIVE_LO)
    p.fop(0, 0, "*", 1)                          # G
    p.fconst(1, 1.0)
    p.fop(4, 0, "MIN", 1)
    p.fconst(2, 1.5)
    p.fop(4, 4, "*", 2)                          # h = 1.5 min(G, 1), the make-up's divisor
    p.fop(5, 0, "*", 4)                          # G h
    fz_peak(p)
    p.ld(1, C["s1"])
    p.fop(0, 0, "MAX", 1)
    p.fconst(1, D.DS_FLOOR)
    p.fop(0, 0, "MAX", 1)                        # pk: the follower, this block's samples (2026-11-21), the floor
    p.fop(6, 0, "*", 0)                          # pk^2
    p.fop(0, 0, "*", 4)
    FP.recip(p)                                  # 1 / (pk h): one reciprocal for the drive and the make-up
    p.fop(5, 5, "*", 0)
    p.st(C["g"], 5)                              # G / pk
    p.ld(1, C["p5"])
    p.fconst(2, D.DS_LEV_MAX)
    p.fop(1, 1, "*", 2)                          # LEV x 2 ...
    p.ld(2, C["au"])
    p.fop(3, 2, "+", 2)
    p.fop_if("NE", 1, 2, "PASS")                 # ... AUTO on: 1 (AUTO's T is LEV x 2: not twice, 2026-11-21)
    p.fop(1, 1, "*", 6)
    p.fop(1, 1, "*", 0)
    p.st(C["lv"], 1)                             # LEV x 2 (AUTO on: 1) x pk / h
    pole_c(p, "p4", D.W_DL, D.LOG2_DL_SPAN)
    p.st(C["pa"], 0)
    p.fconst(0, 1.0)
    p.st(C["k"], 0)
    p.st(C["kl"], 0)
    p.st(C["fz"], 0)
    p.st(C["s2"], 0)                             # gg 1: no gate, and no fade-in from a fresh state (2026-11-21)
    p.fconst(0, 0.0)
    p.st(C["thr"], 0)
    p.st(C["a1"], 0)
    p.fconst(0, D.DS_REL)
    p.st(C["rel"], 0)


def fz_peak(p: Prog) -> None:
    """FUZZ's and DIST's look at the block before their loop (2026-11-21, dist-onset), one copy: F0 = the largest |x| of
    the buffer at C['buf'], held to IN_MAX (ref.Ref.ds_peak: DIST's peak; its drive and level from the follower alone
    lagged a block, so a hit after silence was driven from the follower's floor and AUTO overshot it ~7x), the input's
    clip flag (that largest |x| past IN_MAX: fz_loop's samples raised it one by one until then). Two instructions a
    sample, four samples a pass: the same count whatever the samples. fz_loop reads the buffer again (main, 2026-11-21:
    no L1 copy, FZ_COPY's place is the bus XDLY stores'; on the unit the buffers are in L1). Clobbers R1, R2, R7, R12,
    I0"""
    p.call("fz_peak", lambda: _fz_peak(p))


def _fz_peak(p: Prog) -> None:
    p.ld(2, C["buf"])
    p.seti(0, 2)
    p.fconst(1, 0.0)
    p.fpass(12, 1)

    def four():
        for _ in range(4):
            p.par(("abs", 2, 1), ("ld", 1, 0))                    # |x(n - 1)| (0 at the first); x(n)
            p.fop(12, 12, "MAX", 2)                            # the largest
    p.loop_r(7, D.BLOCK // 4, four, one=7)          # (a hardware loop's 48-bit body overfills inserts.asm's L2 span)
    p.fabs_(2, 1)
    p.fop(12, 12, "MAX", 2)                      # x31
    p.fconst(1, D.IN_MAX)
    _clip(p, 12, "GT", 1)                        # the input held (fz_loop): a clip
    p.fop(0, 12, "MIN", 1)


def fz_loop(p: Prog) -> None:
    """FUZZ's and DIST's loop over the buffer at C['buf'] (ref.Ref.fz_loop): TONE p2, BIAS p3; state
    s0 lp, s1 env, s2 gg, s3 dx, s4 dy, s5 tl"""
    tone_c(p, "p2")
    p.st(C["c"], 0)
    p.ld(0, C["p3"])
    p.fconst(1, D.FZ_BIAS_MAX)
    p.fop(0, 0, "*", 1)                          # b
    p.st(C["b"], 0)
    p.fop(2, 0, "*", 0)
    p.fop(2, 2, "*", 0)
    p.fconst(1, 0.5)
    p.fop(2, 2, "*", 1)
    p.fconst(1, 1.5)
    p.fop(3, 0, "*", 1)
    p.fop(2, 3, "-", 2)
    p.st(C["y0"], 2)
    auto_pre(p)
    p.ld(4, C["buf"])
    p.seti(0, 4)                                 # the input: the buffer (read again after fz_peak; no L1 copy)
    p.seti(1, 4)
    if FZ_STAGED:
        _fz_held(p)
        return

    def one():
        p.ldpost(0, 0)                           # x
        p.fconst(1, -D.IN_MAX)
        p.fop(0, 0, "MAX", 1)
        p.fconst(1, D.IN_MAX)
        p.fop(0, 0, "MIN", 1)
        p.ld(2, C["s0"])                         # lp
        p.fop(3, 0, "-", 2)
        p.ld(1, C["pa"])
        p.fop(3, 3, "*", 1)
        p.fop(2, 2, "+", 3)
        p.st(C["s0"], 2)
        p.fop(3, 0, "-", 2)
        p.ld(1, C["k"])
        p.fop(3, 3, "*", 1)
        p.ld(1, C["a1"])
        p.fop(5, 0, "*", 1)
        p.fop(5, 5, "+", 3)                      # xe
        p.fconst(1, 0.0)
        p.fop(1, 1, "-", 0)
        p.fop(6, 0, "MAX", 1)                    # a
        p.ld(2, C["s1"])
        p.ld(1, C["rel"])
        p.fop(2, 2, "*", 1)
        p.fop(2, 6, "MAX", 2)                    # env
        p.st(C["s1"], 2)
        p.fconst(6, 1.0)                         # tg
        p.ld(3, C["thr"])
        p.fconst(1, 0.0)

        def gated():
            p.if_(2, "LE", 3, lambda: p.fconst(6, 0.0))
        p.if_(3, "GT", 1, gated)
        p.ld(2, C["s2"])
        p.fop(6, 6, "-", 2)
        p.fconst(1, D.FZ_GATE_K)
        p.fop(6, 6, "*", 1)
        p.fop(2, 2, "+", 6)
        p.st(C["s2"], 2)                         # gg
        p.ld(1, C["g"])
        p.fop(5, 5, "*", 1)
        p.ld(1, C["rc"])                         # (2026-12-12) RECT's rectifier (_fz_sample's)
        p.fop(6, 5, "*", 1)
        p.fop(5, 5, "MAX", 6)
        p.ld(1, C["b"])
        p.fop(5, 5, "+", 1)
        p.fconst(1, -1.0)
        p.fop(5, 5, "MAX", 1)
        p.fconst(1, 1.0)
        p.fop(5, 5, "MIN", 1)                    # v
        p.fop(6, 5, "*", 5)
        p.fop(6, 6, "*", 5)
        p.fconst(1, 0.5)
        p.fop(6, 6, "*", 1)
        p.fconst(1, 1.5)
        p.fop(5, 5, "*", 1)
        p.fop(5, 5, "-", 6)
        p.ld(1, C["y0"])
        p.fop(5, 5, "-", 1)                      # y
        p.ld(2, C["s3"])
        p.fop(6, 5, "-", 2)
        p.ld(2, C["s4"])
        p.fconst(1, D.FZ_DC_R)
        p.fop(2, 2, "*", 1)
        p.fop(6, 6, "+", 2)                      # d
        p.st(C["s3"], 5)
        p.st(C["s4"], 6)
        p.ld(2, C["s5"])
        p.fop(3, 6, "-", 2)
        p.ld(1, C["c"])
        p.fop(3, 3, "*", 1)
        p.fop(2, 2, "+", 3)
        p.st(C["s5"], 2)                         # tl
        p.ld(1, C["lv"])
        p.fop(3, 2, "*", 1)
        p.ld(1, C["s2"])
        p.fop(3, 3, "*", 1)
        p.ld(2, C["s0"])
        p.ld(1, C["kl"])
        p.fop(2, 2, "*", 1)
        p.fop(3, 3, "+", 2)                      # (DIST: the low band back, dry)
        auto_sample(p, 0, 3)
        p.fop(3, 3, "-", 0)
        p.ld(1, C["p0"])
        p.fop(3, 3, "*", 1)
        p.fop(3, 0, "+", 3)
        p.stpost(1, 3)
    hw(p, D.BLOCK, one)
    auto_post(p)


# 2026-11-14 (insfx): fz_loop's samples with the state in registers, the constants through I2 (FZ_TAB) and the block's
# values through I3, each move placed to ride on a compute: the same operations on the same values (test_inserts'
# A/B); False: the loop as it was
FZ_STAGED = True
_FZ_I3 = "g"


def _fz_k(name: str) -> int:
    return (C[name] - C[_FZ_I3]) // 4


_FZ = {name: k for k, name in enumerate(_K_NAMES)}


def _kc(p: Prog, d: int, name: str) -> None:
    """F<d> = FZ_CONST's NAME through I2 (FZ_TAB)"""
    p.ldi(d, _FZ[name], 2)


def _kw(p: Prog, d: int, name: str) -> None:
    """R<d> = the word C[NAME] through I3 (C[_FZ_I3])"""
    p.ldi(d, _fz_k(name), 3)


def _held(p: Prog, regs, sample, auto: bool = True) -> None:
    """the held loops' frame: I2 FZ_TAB, I3 C[_FZ_I3], the state words s<k> in registers (REGS: (reg, k)), SAMPLE 32
    times, the state back, AUTO's sums (auto_post) when AUTO. I0 / I1 the buffer (set by the caller)"""
    p.iconst(4, FZ_TAB)
    p.seti(2, 4)
    p.iconst(4, C[_FZ_I3])
    p.seti(3, 4)
    for r, k in regs:
        p.ld(r, C[f"s{k}"])
    p.loop_r(11, D.BLOCK, sample, one=11)
    for r, k in regs:
        p.st(C[f"s{k}"], r)
    if auto:
        auto_post(p)


def _held_in(p: Prog, x: int = 7) -> None:
    """F<x> = x, the input held to +-IN_MAX (clamp_in's); its word C['k'] is the caller's to store"""
    p.ldpost(x, 0)
    _kc(p, 1, "nin")
    _clip(p, x, "LT", 1)                         # 2026-11-20 (clip-inner): the input held: a clip
    p.fop(x, x, "MAX", 1)
    _kc(p, 1, "in")
    _clip(p, x, "GT", 1)
    p.fop(x, x, "MIN", 1)


def _held_dc_tone(p: Prog, y: int) -> None:
    """dc_tone_out's, held: F13 dx, F15 dy, F14 tl; the tone's coefficient C['c']. Clobbers F1 F3 F6"""
    p.fop(6, y, "-", 13)
    _kc(p, 1, "dcr")
    p.fop(15, 15, "*", 1)
    _kw(p, 1, "c")
    p.fop(15, 6, "+", 15)                        # d
    p.fpass(13, y)
    p.fop(3, 15, "-", 14)
    p.fop(3, 3, "*", 1)
    p.fop(14, 14, "+", 3)                        # tl


def _held_out(p: Prog) -> None:
    """F3 the wet, F7 x: AUTO's sums and gain (auto_sample's), the mix, out through I1"""
    p.fop(4, 7, "*", 7)
    p.fop(8, 8, "+", 4)
    _kw(p, 1, "p0")
    p.fop(4, 3, "*", 3)
    p.fop(9, 9, "+", 4)
    p.fop(3, 3, "*", 10)
    p.fop(3, 3, "-", 7)
    p.fop(3, 3, "*", 1)
    p.fop(3, 7, "+", 3)
    p.stpost(1, 3)


def _fold_sample(p: Prog) -> None:
    """FOLD's one(), held: F7 x, F13 dx (s0), F15 dy (s1), F14 tl (s2); the sine's R1-R3 R12 left to it"""
    _held_in(p)
    _kw(p, 1, "g")
    p.fop(5, 7, "*", 1)
    _kw(p, 1, "b")
    p.fop(5, 5, "+", 1)                          # v
    _kc(p, 1, "quarter")
    p.fop(5, 5, "*", 1)
    _kc(p, 1, "fdoff")
    p.fop(5, 5, "+", 1)                          # u
    p.sti(_fz_k("k"), 3, 7)                      # (x's word, on the next compute)
    p.trunc(6, 5)
    p.float0(1, 6)
    _kc(p, 2, "half")
    p.fop(5, 5, "-", 1)                          # fr
    p.sti(_fz_k("y0"), 3, 5)
    p.fop(6, 5, "-", 2)
    _kc(p, 1, "zero")
    p.fop(1, 1, "-", 6)
    _kc(p, 2, "four")
    p.fop(6, 6, "MAX", 1)
    _kc(p, 1, "one")
    p.fop(6, 6, "*", 2)
    _kc(p, 2, "two31")
    p.fop(6, 6, "-", 1)                          # tri
    p.sti(_fz_k("thr"), 3, 6)
    p.fop(0, 5, "*", 2)
    p.trunc(0, 0)
    p.lsh(0, 0, 1)
    p.iconst(1, 1 << 30)
    p.iop(0, 0, "-", 1)                          # ph
    FP.sine(p)
    p.fop(0, 0, "-", 6)
    _kw(p, 1, "p3")
    p.fop(0, 0, "*", 1)
    p.fop(5, 6, "+", 0)                          # y
    _held_dc_tone(p, 5)
    _kw(p, 1, "p5")
    p.fop(3, 14, "*", 1)
    _held_out(p)


# 2026-11-21 (fx-opt2): the held loops as dnfw.perc.msched multifunction code, written on value names (a template) and
# given registers by a map found by a search over msched's slot count (each map checked: no two values live at once
# share a register). Two samples a pass: the x read at I0 (no modify), the outputs stored through I0 (post-modify);
# constants ride on computes through I1 (K2_TAB), I2 (FZ_TAB; TP_TAB's words at -4..-1) and I3 (C[_FZ_I3]). The input
# clip is taken once a block (_in_clip; main, 2026-11-21) from R<im>, the bits of the block's largest |x|.
K2_TAB = TABLES_END                              # the inserts' claim's last words (to POST's state; 0x2e3a10 until 2026-11-28)
K2_WORDS = [struct.unpack("<I", struct.pack("<f", c))[0] for c in FP.R.SIN_C] + [1 << 30]
assert len(FP.R.SIN_C) == 5 and K2_TAB + 4 * len(K2_WORDS) <= D.PRE_CLAIM_END
_K2 = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4, "k30": 5}
_FZK = dict(_FZ, m31=(TP_TAB - FZ_TAB) // 4 + 2)


def _sx(kind: str, w: tuple, r: tuple, carry: bool = True) -> tuple:
    return ("x", kind, w, r, carry)


def _tz(name: str, dst: str) -> tuple:
    return ("mov", "ldk", (dst,), (), ("I2", _FZK[name]))


def _tc(name: str, dst: str) -> tuple:
    return ("mov", "ldk", (dst,), (), ("I3", _fz_k(name)))


def _t2(name: str, dst: str) -> tuple:
    return ("mov", "ldk", (dst,), (), ("I1", _K2[name]))


_XEMIT = {
    "abs": lambda p, w, r: p.fabs_(w[0], r[0]),
    "imax": lambda p, w, r: p.iop(w[0], r[0], "MAX", r[1]),
    "trunc": lambda p, w, r: p.trunc(w[0], r[0]),
    "float": lambda p, w, r: p.float0(w[0], r[0]),
    "lsh1": lambda p, w, r: p.lsh(w[0], r[0], 1),
    "isub": lambda p, w, r: p.iop(w[0], r[0], "-", r[1]),
    "floatby": lambda p, w, r: p.float_(w[0], r[0], r[1]),
    "iadd": lambda p, w, r: _iadd_regs(p, w[0], r[0], r[1]),
}


def _iadd_regs(p: Prog, d: int, a: int, b: int) -> None:
    """Rd = Ra + Rb, the operand in R8..R15 first (the DSL's integer add; the same sum)"""
    x, y = (a, b) if 8 <= a <= 15 else (b, a)
    p.iop(d, x, "+", y)


def mf_ops(sym: list, regs: dict) -> list:
    """a template's operations (value names) as msched's (registers REGS: name -> 'Fn')"""
    out = []
    for o in sym:
        g = lambda t: tuple(v if v.startswith("I") else regs[v] for v in t)
        if o[0] != "x":
            out.append((o[0], o[1], g(o[2]), g(o[3]), o[4]))
            continue
        w, r = g(o[2]), g(o[3])
        fn = _XEMIT[o[1]]

        def emit(p, fn=fn, w=w, r=r):
            fn(p, [_rn(x) for x in w], [_rn(x) for x in r])
        emit.tag = o[1]
        out.append(("x", emit, w, r, o[4]))
    return out


def _sine_sym(s, x: str) -> list:
    """FP.sine's operations on the phase X (a value name; an integer of 2^32), branch-free: x > 0.5 -> 1 - x is MIN(x, 1 - x), then
    x < -0.5 -> -1 - x is MAX(x, -1 - x) (the same values: each picks the branch's own result, and at +-0.5 both are
    the same bits); the polynomial as FP._poly. Leaves S('sn')"""
    ops = [_tz("m31", s("Km31")), _sx("floatby", (s("sx"),), (x, s("Km31"))),
           _tz("one", s("K1b")), ("alu", "-", (s("s1"),), (s("K1b"), s("sx")), None),
           ("alu", "MIN", (s("s2"),), (s("sx"), s("s1")), None),
           _tz("m1", s("Km1")), ("alu", "-", (s("s3"),), (s("Km1"), s("s2")), None),
           ("alu", "MAX", (s("s4"),), (s("s2"), s("s3")), None),
           ("mul", "*", (s("z"),), (s("s4"), s("s4")), None),
           _t2("P4", s("P4"))]
    d = s("P4")
    for j in (3, 2, 1, 0):
        ops += [("mul", "*", (s(f"pm{j}"),), (d, s("z")), None),
                _t2(f"P{j}", s(f"P{j}")), ("alu", "+", (s(f"pa{j}"),), (s(f"pm{j}"), s(f"P{j}")), None)]
        d = s(f"pa{j}")
    return ops + [("mul", "*", (s("sn"),), (d, s("s4")), None)]


def _in_sym(s) -> list:
    """the input held to +-IN_MAX (S('xc')), the bits of |x| into the block's largest (im)"""
    return [_sx("abs", (s("ax"),), (s("x"),), False),
            _sx("imax", ("im",), ("im", s("ax"))),
            _tz("nin", s("Knin")), ("alu", "MAX", (s("c"),), (s("x"), s("Knin")), None),
            _tz("in", s("Kin")), ("alu", "MIN", (s("xc"),), (s("c"), s("Kin")), None)]


def _out_sym(s, wet: str) -> list:
    """_held_out's: AUTO's sums and gain, the mix of S(wet) with the held x S('xc'): S('o6')"""
    return [("mul", "*", (s("q"),), (s("xc"), s("xc")), None),
            ("alu", "+", ("s8",), ("s8", s("q")), None),
            ("mul", "*", (s("q2"),), (s(wet), s(wet)), None),
            ("alu", "+", ("s9",), ("s9", s("q2")), None),
            ("mul", "*", (s("o3"),), (s(wet), "gain"), None),
            ("alu", "-", (s("o4"),), (s("o3"), s("xc")), None),
            _tc("p0", s("Kp0")), ("mul", "*", (s("o5"),), (s("o4"), s("Kp0")), None),
            ("alu", "+", (s("o6"),), (s("xc"), s("o5")), None)]


def _dc_tone_sym(s, y: str, dx: str) -> list:
    """_held_dc_tone's on S(y) (or the name Y), the last input DX; dy, tl carried"""
    return [("alu", "-", (s("e"),), (y, dx), None),
            _tz("dcr", s("Kdcr")), ("mul", "*", (s("dym"),), ("dy", s("Kdcr")), None),
            ("alu", "+", ("dy",), (s("e"), s("dym")), None),
            ("alu", "-", (s("g3"),), ("dy", "tl"), None),
            _tc("c", s("Kc")), ("mul", "*", (s("g4"),), (s("g3"), s("Kc")), None),
            ("alu", "+", ("tl",), ("tl", s("g4")), None)]


def _pair(sample, ns: int = 2) -> list:
    """NS samples a pass: each x read at its sample's start (I0 + k), the outputs stored last (I0, post-modify)"""
    ops = []
    for k in range(ns):
        ops += [("mov", "ldk", (f"x{k}",), (), ("I0", k))] + sample(k, k == ns - 1)
    return ops + [("mov", "st", (), (f"o6{k}",), "I0") for k in range(ns)]


def _fold_sym(k: int, last: bool) -> list:
    """FOLD's held sample k of the pass (_fold_sample's operations); the last one's y is the carried dx"""
    s = lambda n: f"{n}{k}"
    y = "dx" if last else s("y")
    return (_in_sym(s) + [
        _tc("g", s("Kg")), ("mul", "*", (s("v0"),), (s("xc"), s("Kg")), None),
        _tc("b", s("Kb")), ("alu", "+", (s("v"),), (s("v0"), s("Kb")), None),
        _tz("quarter", s("Kq")), ("mul", "*", (s("u0"),), (s("v"), s("Kq")), None),
        _tz("fdoff", s("Kf")), ("alu", "+", (s("u"),), (s("u0"), s("Kf")), None),
        _sx("trunc", (s("ti"),), (s("u"),)), _sx("float", (s("fl"),), (s("ti"),)),
        ("alu", "-", (s("fr"),), (s("u"), s("fl")), None),
        _tz("half", s("Kh")), ("alu", "-", (s("h"),), (s("fr"), s("Kh")), None),
        _tz("zero", s("Kz")), ("alu", "-", (s("nh"),), (s("Kz"), s("h")), None),
        ("alu", "MAX", (s("ah"),), (s("h"), s("nh")), None),
        _tz("four", s("K4")), ("mul", "*", (s("t4"),), (s("ah"), s("K4")), None),
        _tz("one", s("K1")), ("alu", "-", (s("tri"),), (s("t4"), s("K1")), None),
        _tz("two31", s("K31")), ("mul", "*", (s("f31"),), (s("fr"), s("K31")), None),
        _sx("trunc", (s("pi"),), (s("f31"),)), _sx("lsh1", (s("pl"),), (s("pi"),), False),
        _t2("k30", s("K30")), _sx("isub", (s("ph"),), (s("pl"), s("K30")))]
        + _sine_sym(s, s("ph")) + [
        ("alu", "-", (s("w"),), (s("sn"), s("tri")), None),
        _tc("p3", s("Kp3")), ("mul", "*", (s("w2"),), (s("w"), s("Kp3")), None),
        ("alu", "+", (y,), (s("tri"), s("w2")), None)]
        + _dc_tone_sym(s, y, "dx" if k == 0 else f"y{k - 1}")
        + [_tc("p5", s("Kp5")), ("mul", "*", (s("wet"),), ("tl", s("Kp5")), None)]
        + _out_sym(s, "wet"))


def _harm_sym(k: int, last: bool) -> list:
    """HARM's held sample k of the pass (_harm_sample's operations); the last one's h is the carried dx"""
    s = lambda n: f"{n}{k}"
    h = "dx" if last else s("y")
    return (_in_sym(s) + [
        _tc("g", s("Kg")), ("alu", "-", (s("a"),), (s("xc"), "lp"), None),
        ("mul", "*", (s("a2"),), (s("a"), s("Kg")), None),
        ("alu", "+", ("lp",), ("lp", s("a2")), None),
        ("alu", "-", (s("b0"),), (s("xc"), "lp"), None),
        _tz("hmdrv", s("Kd")), ("mul", "*", (s("b1"),), (s("b0"), s("Kd")), None),
        _tz("m1", s("Km1")), ("alu", "MAX", (s("b2"),), (s("b1"), s("Km1")), None),
        _tz("one", s("K1")), ("alu", "MIN", (s("bn"),), (s("b2"), s("K1")), None),
        ("mul", "*", (s("sq"),), (s("bn"), s("bn")), None),
        ("mul", "*", (s("o1"),), (s("sq"), s("bn")), None),
        _tz("four", s("K4")), ("mul", "*", (s("o2"),), (s("o1"), s("K4")), None),
        _tz("three", s("K3")), ("mul", "*", (s("b3"),), (s("bn"), s("K3")), None),
        ("alu", "-", (s("o"),), (s("o2"), s("b3")), None),
        ("alu", "-", (s("eo"),), (s("sq"), s("o")), None),
        _tc("p3", s("Kp3")), ("mul", "*", (s("eo2"),), (s("eo"), s("Kp3")), None),
        ("alu", "+", (h,), (s("o"), s("eo2")), None)]
        + _dc_tone_sym(s, h, "dx" if k == 0 else f"y{k - 1}")
        + [_tc("b", s("Kb")), ("mul", "*", (s("t1"),), ("tl", s("Kb")), None),
           ("alu", "+", (s("t2"),), (s("xc"), s("t1")), None),
           _tc("p5", s("Kp5")), ("mul", "*", (s("wet"),), (s("t2"), s("Kp5")), None)]
        + _out_sym(s, "wet"))


def _ring_sym(k: int, last: bool) -> list:
    """RING's held sample k of the pass (_ring_sample's operations): the sine at the phase ph, then ph += inc"""
    s = lambda n: f"{n}{k}"
    return (_in_sym(s) + _sine_sym(s, "ph") + [
        _tc("inc", s("Kinc")), ("x", "iadd", ("ph",), ("ph", s("Kinc")), True),
        _tc("g", s("Kg")), ("mul", "*", (s("c0"),), (s("sn"), s("Kg")), None),
        _tz("m1", s("Km1c")), ("alu", "MAX", (s("c1"),), (s("c0"), s("Km1c")), None),
        _tz("one", s("K1c")), ("alu", "MIN", (s("c2"),), (s("c1"), s("K1c")), None),
        ("alu", "-", (s("d0"),), (s("K1c"), s("c2")), None),
        _tc("p3", s("Kp3")), ("mul", "*", (s("d1"),), (s("d0"), s("Kp3")), None),
        ("alu", "+", (s("car"),), (s("c2"), s("d1")), None),
        ("mul", "*", (s("m0"),), (s("xc"), s("car")), None),
        _tc("p4", s("Kp4")), ("mul", "*", (s("m1"),), (s("m0"), s("Kp4")), None),
        ("alu", "-", (s("o4"),), (s("m1"), s("xc")), None),
        _tc("p0", s("Kp0")), ("mul", "*", (s("o5"),), (s("o4"), s("Kp0")), None),
        ("alu", "+", (s("o6"),), (s("xc"), s("o5")), None)])


RING_SYM = _pair(_ring_sym, 1)                   # (one sample a pass: 32 slots a sample, two a pass only 31, for 30 more
                                                 # instructions: inserts.asm's room, 2026-11-21)
RING_CARRIED = ("im", "ph")
RING_MF = True
# RING_SYM's registers (fx-opt2's search: msched slots for one sample, R11 the loop's count left out; RING has no
# AUTO; mf_conflicts holds the map)
RD = {"K1b0": "F7", "K1c0": "F2", "Kg0": "F0", "Kin0": "F2", "Kinc0": "F3", "Km10": "F13", "Km1c0": "F8", "Km310":
      "F3", "Knin0": "F6", "Kp00": "F10", "Kp30": "F6", "Kp40": "F7", "P00": "F9", "P10": "F9", "P20": "F2", "P30":
      "F9", "P40": "F0", "ax0": "F10", "c0": "F8", "c00": "F10", "c10": "F0", "c20": "F9", "car0": "F5", "d00": "F13",
      "d10": "F2", "im": "F1", "m00": "F12", "m10": "F9", "o40": "F8", "o50": "F7", "o60": "F0", "pa00": "F10",
      "pa10": "F8", "pa20": "F3", "pa30": "F0", "ph": "F15", "pm00": "F10", "pm10": "F12", "pm20": "F10", "pm30":
      "F7", "s10": "F10", "s20": "F4", "s30": "F8", "s40": "F4", "sn0": "F9", "sx0": "F9", "x0": "F13", "xc0": "F14",
      "z0": "F13"}
HARM_SYM = _pair(_harm_sym)
HARM_CARRIED = ("im", "lp", "dx", "dy", "tl", "s8", "s9", "gain")
HARM_MF = True
# HARM_SYM's registers (fx-opt2's search: msched slots for two samples, R11 the loop's count left out; F8 F9 F10
# AUTO's sums and gain; mf_conflicts holds the map)
HD = {"K10": "F12", "K11": "F14", "K30": "F7", "K31": "F14", "K40": "F1", "K41": "F14", "Kb0": "F12", "Kb1": "F4",
      "Kc0": "F4", "Kc1": "F4", "Kd0": "F12", "Kd1": "F5", "Kdcr0": "F1", "Kdcr1": "F7", "Kg0": "F7", "Kg1": "F5",
      "Kin0": "F6", "Kin1": "F7", "Km10": "F1", "Km11": "F7", "Knin0": "F12", "Knin1": "F14", "Kp00": "F1", "Kp01":
      "F7", "Kp30": "F4", "Kp31": "F4", "Kp50": "F1", "Kp51": "F6", "a0": "F12", "a1": "F4", "a20": "F4", "a21": "F4",
      "ax0": "F4", "ax1": "F5", "b00": "F7", "b01": "F14", "b10": "F4", "b11": "F4", "b20": "F4", "b21": "F5", "b30":
      "F7", "b31": "F4", "bn0": "F12", "bn1": "F4", "c0": "F4", "c1": "F1", "dx": "F13", "dy": "F3", "dym0": "F7",
      "dym1": "F7", "e0": "F4", "e1": "F6", "eo0": "F12", "eo1": "F14", "eo20": "F4", "eo21": "F14", "g30": "F12",
      "g31": "F6", "g40": "F4", "g41": "F7", "gain": "F10", "im": "F2", "lp": "F15", "o0": "F1", "o1": "F7", "o10":
      "F4", "o11": "F7", "o20": "F14", "o21": "F7", "o30": "F7", "o31": "F5", "o40": "F4", "o41": "F5", "o50": "F1",
      "o51": "F5", "o60": "F12", "o61": "F5", "q0": "F14", "q1": "F6", "q20": "F14", "q21": "F14", "s8": "F8", "s9":
      "F9", "sq0": "F6", "sq1": "F5", "t10": "F12", "t11": "F5", "t20": "F4", "t21": "F7", "tl": "F0", "wet0": "F7",
      "wet1": "F7", "x0": "F7", "x1": "F7", "xc0": "F5", "xc1": "F1", "y0": "F6"}
FOLD_SYM = _pair(_fold_sym)
FOLD_CARRIED = ("im", "dx", "dy", "tl", "s8", "s9", "gain")
FOLD_MF = True
# FOLD_SYM's registers (fx-opt2's search: msched slots for two samples, R11 the loop's count left out; F8 F9 F10
# AUTO's sums and gain; mf_conflicts holds the map)
FD = {"K10": "F3", "K11": "F7", "K1b0": "F4", "K1b1": "F12", "K300": "F14", "K301": "F1", "K310": "F1", "K311": "F4",
      "K40": "F3", "K41": "F14", "Kb0": "F1", "Kb1": "F4", "Kc0": "F1", "Kc1": "F3", "Kdcr0": "F1", "Kdcr1": "F14",
      "Kf0": "F5", "Kf1": "F12", "Kg0": "F12", "Kg1": "F14", "Kh0": "F3", "Kh1": "F1", "Kin0": "F4", "Kin1": "F1",
      "Km10": "F4", "Km11": "F4", "Km310": "F12", "Km311": "F14", "Knin0": "F5", "Knin1": "F7", "Kp00": "F1", "Kp01":
      "F4", "Kp30": "F7", "Kp31": "F12", "Kp50": "F4", "Kp51": "F7", "Kq0": "F4", "Kq1": "F14", "Kz0": "F14", "Kz1":
      "F14", "P00": "F12", "P01": "F14", "P10": "F12", "P11": "F1", "P20": "F3", "P21": "F1", "P30": "F7", "P31":
      "F14", "P40": "F14", "P41": "F1", "ah0": "F5", "ah1": "F7", "ax0": "F0", "ax1": "F7", "c0": "F0", "c1": "F7",
      "dx": "F13", "dy": "F6", "dym0": "F5", "dym1": "F1", "e0": "F4", "e1": "F7", "f310": "F1", "f311": "F4", "fl0":
      "F5", "fl1": "F4", "fr0": "F7", "fr1": "F12", "g30": "F7", "g31": "F14", "g40": "F4", "g41": "F14", "gain":
      "F10", "h0": "F12", "h1": "F4", "im": "F15", "nh0": "F4", "nh1": "F7", "o30": "F5", "o31": "F14", "o40": "F4",
      "o41": "F14", "o50": "F4", "o51": "F12", "o60": "F5", "o61": "F12", "pa00": "F14", "pa01": "F1", "pa10": "F14",
      "pa11": "F1", "pa20": "F3", "pa21": "F14", "pa30": "F14", "pa31": "F14", "ph0": "F7", "ph1": "F4", "pi0": "F12",
      "pi1": "F1", "pl0": "F3", "pl1": "F12", "pm00": "F3", "pm01": "F1", "pm10": "F3", "pm11": "F14", "pm20": "F7",
      "pm21": "F14", "pm30": "F14", "pm31": "F1", "q0": "F12", "q1": "F14", "q20": "F14", "q21": "F1", "s10": "F3",
      "s11": "F14", "s20": "F1", "s21": "F14", "s30": "F7", "s31": "F4", "s40": "F1", "s41": "F4", "s8": "F8", "s9":
      "F9", "sn0": "F4", "sn1": "F1", "sx0": "F7", "sx1": "F1", "t40": "F5", "t41": "F14", "ti0": "F1", "ti1": "F4",
      "tl": "F2", "tri0": "F5", "tri1": "F7", "u0": "F12", "u00": "F12", "u01": "F1", "u1": "F14", "v0": "F1", "v00":
      "F12", "v01": "F1", "v1": "F1", "w0": "F4", "w1": "F4", "w20": "F4", "w21": "F4", "wet0": "F4", "wet1": "F12",
      "x0": "F12", "x1": "F12", "xc0": "F0", "xc1": "F0", "y0": "F3", "z0": "F4", "z1": "F12"}


def mf_conflicts(sym: list, regs: dict, carried) -> list:
    """the pairs of values of SYM given one register while both are live (program order over a pass; a carried value
    is live through all of it; a value written where another is last read may take its register: the core reads every
    operand before it writes). Empty for a usable map"""
    first, last = {}, {}
    for k, o in enumerate(sym):
        for v in o[3]:
            if not v.startswith("I"):
                first.setdefault(v, -1)
                last[v] = k
        for v in o[2]:
            if not v.startswith("I"):
                first.setdefault(v, k)
                last.setdefault(v, k)
    rng = {v: (-1, len(sym) + 1) if v in carried else (first[v], last[v]) for v in first}
    names = sorted(rng)
    unset = [(v, "read before it is written") for v in names if rng[v][0] < 0 and v not in carried]
    return unset + [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if regs[a] == regs[b]
            and rng[a][0] < rng[b][1] and rng[b][0] < rng[a][1]]


def _held_mf(p: Prog, sym: list, regs: dict, state, ns: int = 2, auto: bool = True, k2: bool = True) -> None:
    """the held loops' frame for an msched template: I1 K2_TAB, I2 FZ_TAB, I3 C[_FZ_I3], the state words s<k> in the
    registers of their names (STATE: (name, k)), R<im> 0; the pass NS samples at a time; the state back, the input's
    clip, AUTO's sums (auto_post). I0 the buffer (the caller's)"""
    n = {k: _rn(v) for k, v in regs.items()}
    assert k2 or not any(o[0] == "mov" and isinstance(o[4], tuple) and o[4][0] == "I1" for o in sym)
    if k2:                                       # (K2: FP.sine's coefficients; a loop with no sine leaves I1 alone)
        p.iconst(4, K2_TAB)
        p.seti(1, 4)
    p.iconst(4, FZ_TAB)
    p.seti(2, 4)
    p.iconst(4, C[_FZ_I3])
    p.seti(3, 4)
    for name, k in state:
        p.ld(n[name], C[f"s{k}"])
    p.iconst(n["im"], 0)
    ops = mf_ops(sym, regs)
    hw(p, D.BLOCK // ns, lambda: MS.emit(p, ops, chain=False))
    for name, k in state:
        p.st(C[f"s{k}"], n[name])
    _in_clip(p, n["im"])
    if auto:
        auto_post(p)


def _in_clip(p: Prog, im: int) -> None:
    """the input held this block (|x| > IN_MAX for a sample: x < -IN_MAX or x > IN_MAX, _held_in's tests) from R<im>,
    the bits of the block's largest |x| (an integer MAX of ABS's bits: a NaN's ABS is all ones, -1, never the largest,
    as a NaN never compared past the hold). guard.CLIP_HIT is only read as zero or not (clip_note_track)"""
    from ..perc import program as PP
    p.iconst(12, struct.unpack("<I", struct.pack("<f", D.IN_MAX))[0])
    PP.clip_flag(p, im, "GT", 12, 12, kind="i")   # (R12: IN_MAX's bits, a nonzero word)


def _ring_sample(p: Prog) -> None:
    """RING's one(), held: F7 x, R8 the phase, R9 its step; the sine's R1-R3 R12 left to it"""
    _held_in(p)
    p.sti(_fz_k("k"), 3, 7)                      # (on the next compute)
    p.ipass(0, 8)
    FP.sine(p)
    p.iop(8, 8, "+", 9)
    _kw(p, 1, "g")
    p.fop(0, 0, "*", 1)
    _kc(p, 1, "m1")
    p.fop(0, 0, "MAX", 1)
    _kc(p, 1, "one")
    p.fop(0, 0, "MIN", 1)
    p.fop(2, 1, "-", 0)
    _kw(p, 1, "p3")
    p.fop(2, 2, "*", 1)
    p.fop(0, 0, "+", 2)                          # the carrier
    p.fop(3, 7, "*", 0)
    _kw(p, 1, "p4")
    p.fop(3, 3, "*", 1)
    _kw(p, 1, "p0")
    p.fop(3, 3, "-", 7)
    p.fop(3, 3, "*", 1)
    p.fop(3, 7, "+", 3)
    p.stpost(1, 3)


def _sub_sample(p: Prog) -> None:
    """SUB's one(), held: F0 x, F12 lp (s0), F13 e (s1), F14 l1 (s2); ff, trig, ff2 (s3 s4 s5) through I3"""
    def w(d, n):
        _kw(p, d, n)

    def ws(n, r):
        p.sti(_fz_k(n), 3, r)

    def fire():
        w(7, "s3")
        p.fconst(1, 1.0)
        p.fop(7, 1, "-", 7)
        ws("s3", 7)
        ws("s4", 1)

        def second():
            w(7, "s5")
            p.fconst(1, 1.0)
            p.fop(7, 1, "-", 7)
            ws("s5", 7)
        p.fconst(1, 0.5)
        p.if_(7, "GT", 1, second)

    def rearm():
        p.fconst(1, 0.0)
        p.fop(1, 1, "-", 5)

        def armed():
            p.fconst(1, 0.0)
            ws("s4", 1)
        p.if_(12, "LT", 1, armed)
    _held_in(p, 0)
    w(1, "g")
    p.fop(3, 0, "-", 12)
    ws("k", 0)
    p.fop(3, 3, "*", 1)
    _kc(p, 1, "zero")
    p.fop(12, 12, "+", 3)                        # lp
    p.fop(1, 1, "-", 12)
    _kc(p, 6, "sbdn")
    p.fop(3, 12, "MAX", 1)                       # |lp|
    p.fop(5, 3, "-", 13)
    _kc(p, 1, "sbup")
    p.if_(3, "GT", 13, lambda: p.fpass(6, 1))
    p.fop(5, 5, "*", 6)
    _kc(p, 1, "sbthr")
    p.fop(13, 13, "+", 5)                        # e
    w(6, "s4")
    p.fop(5, 13, "*", 1)                         # th
    p.ifz(6, "EQ", lambda: p.if_(12, "GT", 5, fire), rearm, kind="f")
    w(6, "s3")
    w(7, "s5")
    p.fop(7, 7, "-", 6)
    w(1, "b")
    p.fop(7, 7, "*", 1)
    _kc(p, 1, "two")
    p.fop(7, 6, "+", 7)
    p.fop(7, 7, "*", 1)
    _kc(p, 1, "one")
    p.fop(7, 7, "-", 1)
    w(1, "c")
    p.fop(7, 13, "*", 7)                         # the square at e
    p.fop(7, 7, "-", 14)
    p.fop(7, 7, "*", 1)
    w(1, "p5")
    p.fop(14, 14, "+", 7)                        # rounded
    p.fop(3, 0, "*", 1)
    w(1, "p1")
    p.fop(2, 14, "*", 1)
    w(1, "p0")
    p.fop(3, 3, "+", 2)
    p.fop(3, 3, "-", 0)
    p.fop(3, 3, "*", 1)
    p.fop(3, 0, "+", 3)
    p.stpost(1, 3)


_GT = {name: len(FZ_CONST) + k for k, name in enumerate(("pairm1", "k14"))}


def _gater_sample(p: Prog) -> None:
    """GATER's one(), its block values through I3 and its constants through I2: F0 x, R8 the phase, R9 its step, F5
    the closure, R13 the pattern, R14 its open bits (as one() keeps them)"""
    def g(d, name):
        p.ldi(d, _GT[name], 2)
    _held_in(p, 0)
    g(12, "pairm1")
    p.sti(_fz_k("k"), 3, 0)                      # (on the next compute)
    p.iop(1, 8, "AND", 12)                       # q
    g(12, "k14")
    p.lsh(2, 8, -28)
    p.iop(2, 2, "AND", 12)                       # k
    _kw(p, 3, "b1")

    def first():
        _kw(p, 6, "h0")
        p.ipass(7, 3)

    def second():
        p.iconst(12, 1)
        p.iop(2, 12, "+", 2)
        _kw(p, 6, "h1")
        p.iconst(7, D.GT_PAIR)
    p.if_(1, "LT", 3, first, second, kind="i")
    p.iconst(3, 1)
    p.float_(3, 3, 2)
    p.trunc(3, 3)                                # 1 << k
    p.iop(4, 14, "AND", 3)
    p.ifz(4, "EQ", lambda: p.ipass(6, 7))        # the next step closed: open to this one's end
    _kw(p, 4, "p1")
    p.iop(10, 13, "AND", 3)
    p.ifz(10, "NE", lambda: p.if_(1, "LT", 6, lambda: p.fconst(4, 0.0), kind="i"))
    _kw(p, 1, "sl")
    p.fop(4, 4, "-", 5)
    p.fop(4, 4, "MIN", 1)
    _kw(p, 1, "nsl")
    p.fop(4, 4, "MAX", 1)
    _kc(p, 1, "one")
    p.fop(5, 5, "+", 4)                          # the closure
    p.fop(1, 1, "-", 5)
    _kw(p, 2, "p0")
    p.fop(1, 0, "*", 1)
    p.fop(1, 1, "-", 0)
    p.fop(1, 1, "*", 2)
    p.fop(1, 0, "+", 1)
    p.stpost(1, 1)
    p.iop(8, 8, "+", 9)


def _harm_sample(p: Prog) -> None:
    """HARM's one(), held: F7 x, F12 lp (s0), F13 dx (s1), F15 dy (s2), F14 tl (s3)"""
    _held_in(p)
    _kw(p, 1, "g")
    p.fop(3, 7, "-", 12)
    p.sti(_fz_k("k"), 3, 7)
    p.fop(3, 3, "*", 1)
    _kc(p, 1, "hmdrv")
    p.fop(12, 12, "+", 3)                        # lp
    p.fop(5, 7, "-", 12)
    _kc(p, 2, "m1")
    p.fop(5, 5, "*", 1)
    _kc(p, 1, "one")
    p.fop(5, 5, "MAX", 2)
    _kc(p, 2, "four")
    p.fop(5, 5, "MIN", 1)                        # bnd
    _kc(p, 1, "three")
    p.fop(6, 5, "*", 5)                          # e
    p.fop(4, 6, "*", 5)
    p.fop(4, 4, "*", 2)
    p.fop(3, 5, "*", 1)
    _kw(p, 1, "p3")
    p.fop(4, 4, "-", 3)                          # o
    p.fop(6, 6, "-", 4)
    p.fop(6, 6, "*", 1)
    p.fop(5, 4, "+", 6)                          # h
    _held_dc_tone(p, 5)
    _kw(p, 1, "b")
    p.fop(3, 14, "*", 1)
    _kw(p, 1, "p5")
    p.fop(3, 7, "+", 3)
    p.fop(3, 3, "*", 1)
    _held_out(p)


def _fz_held(p: Prog) -> None:
    """fz_loop's loop: F7 lp (s0), F12 env (s1), F13 gg (s2), F14 dx (s3), F15 dy (s4); tl (s5) through I3; F8 F9 F10
    AUTO's (auto_pre's); I0 / I1 the buffer"""
    p.iconst(4, FZ_TAB)
    p.seti(2, 4)
    p.iconst(4, C[_FZ_I3])
    p.seti(3, 4)
    for r, k in ((7, 0), (12, 1), (13, 2), (14, 3), (15, 4)):
        p.ld(r, C[f"s{k}"])
    p.loop_r(11, D.BLOCK, lambda: _fz_sample(p), one=11)
    for r, k in ((7, 0), (12, 1), (13, 2), (14, 3), (15, 4)):
        p.st(C[f"s{k}"], r)
    auto_post(p)


def _fz_sample(p: Prog) -> None:
    def c(d, name):
        p.ldi(d, _FZ[name], 2)

    def w(d, name):
        p.ldi(d, _fz_k(name), 3)
    p.ldpost(0, 0)                               # x
    c(1, "nin")
    p.fop(0, 0, "MAX", 1)                        # (the input held: its clip flag is fz_peak's, the block's at once)
    c(1, "in")
    p.fop(0, 0, "MIN", 1)
    w(1, "pa")
    p.fop(3, 0, "-", 7)
    p.fop(3, 3, "*", 1)
    w(1, "k")
    p.fop(7, 7, "+", 3)                          # lp
    w(2, "a1")
    p.fop(3, 0, "-", 7)
    p.fop(3, 3, "*", 1)
    w(1, "rel")
    p.fop(5, 0, "*", 2)
    p.fop(5, 5, "+", 3)                          # xe
    w(3, "thr")
    p.fabs_(6, 0)                                # a (2026-11-21, dist-onset: ABS, one instruction for max(x, 0 - x))
    p.fop(12, 12, "*", 1)
    c(1, "zero")
    p.fop(12, 6, "MAX", 12)                      # env
    c(6, "one")                                  # tg

    def gated():
        p.if_(12, "LE", 3, lambda: p.fconst(6, 0.0))
    p.if_(3, "GT", 1, gated)
    p.fop(6, 6, "-", 13)
    c(1, "gk")
    p.fop(6, 6, "*", 1)
    w(1, "g")
    p.fop(13, 13, "+", 6)                        # gg
    w(2, "b")
    p.fop(5, 5, "*", 1)                          # u = xe g
    w(1, "rc")                                   # (2026-12-12, fx-ports) RECT's rectifier: u = max(u, c u); FUZZ, DIST:
    p.fop(6, 5, "*", 1)                          # c 1.0, u itself bit for bit
    p.fop(5, 5, "MAX", 6)
    c(1, "m1")
    p.fop(5, 5, "+", 2)
    c(2, "one")
    _clip(p, 5, "LT", 1)                         # 2026-11-20 (clip-inner): v held at +-1, flat: a clip
    p.fop(5, 5, "MAX", 1)
    _clip(p, 5, "GT", 2)
    c(1, "half")
    p.fop(5, 5, "MIN", 2)                        # v
    c(2, "x15")
    p.fop(6, 5, "*", 5)
    p.fop(6, 6, "*", 5)
    p.fop(6, 6, "*", 1)
    w(1, "y0")
    p.fop(5, 5, "*", 2)
    c(2, "dcr")
    p.fop(5, 5, "-", 6)
    p.fop(5, 5, "-", 1)                          # y
    p.fop(6, 5, "-", 14)
    p.fop(15, 15, "*", 2)
    w(2, "s5")                                   # tl
    p.fop(15, 6, "+", 15)                        # d (dy)
    p.fpass(14, 5)                               # dx
    w(1, "c")
    p.fop(3, 15, "-", 2)
    p.fop(3, 3, "*", 1)
    w(1, "lv")
    p.fop(2, 2, "+", 3)
    p.sti(_fz_k("s5"), 3, 2)                     # (rides on the next compute)
    p.fop(3, 2, "*", 1)
    p.fop(3, 3, "*", 13)
    w(1, "kl")
    p.fop(2, 7, "*", 1)
    p.fop(3, 3, "+", 2)                          # (DIST: the low band back, dry)
    p.fop(4, 0, "*", 0)                          # auto_sample's, inline
    p.fop(8, 8, "+", 4)
    w(1, "p0")
    p.fop(4, 3, "*", 3)
    p.fop(9, 9, "+", 4)
    p.fop(3, 3, "*", 10)
    p.fop(3, 3, "-", 0)
    p.fop(3, 3, "*", 1)
    p.fop(3, 0, "+", 3)
    p.stpost(1, 3)


def tape(p: Prog) -> None:
    """TAPE over the buffer at C['buf'] (ref.Ref.tape); state s0 lp, s1 s2 phases, s3 d1, s4 seed, s5 wp"""
    p.ld(0, C["p1"])
    p.fconst(1, D.TP_DRIVE_OCT)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.st(C["gd"], 0)
    p.ld(0, C["p2"])
    p.fconst(1, D.TP_WOW_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["g"], 0)                              # wd
    p.ld(0, C["p4"])
    p.fconst(1, D.TP_FLUT_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["b"], 0)                              # fd
    p.ld(0, C["p3"])
    p.fconst(1, D.LOG2_WRAT_SPAN)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.TP_WRAT_LO * D.PH_PER_HZ)
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)                                # inc
    p.ld(8, C["s1"])
    p.iop(8, 8, "+", 0)
    p.st(C["s1"], 8)                             # phw
    p.ld(8, C["s2"])
    p.iconst(9, D.TP_FLUT_INC)
    p.iop(8, 8, "+", 9)
    p.st(C["s2"], 8)                             # phf
    p.ld(0, C["s1"])
    FP.sine(p)
    p.ld(1, C["g"])
    p.fop(0, 0, "*", 1)
    p.st(C["y0"], 0)
    p.ld(0, C["s2"])
    FP.sine(p)
    p.ld(1, C["b"])
    p.fop(0, 0, "*", 1)
    p.ld(1, C["y0"])
    p.fop(0, 1, "+", 0)
    p.fconst(1, D.TP_D0)
    p.fop(0, 0, "+", 1)                          # d1
    p.ld(2, C["s3"])                             # d0
    p.fconst(3, 0.0)
    p.if_(2, "EQ", 3, lambda: p.fpass(2, 0))
    p.st(C["d"], 2)
    p.st(C["s3"], 0)
    p.fop(0, 0, "-", 2)
    p.fconst(1, 1 / D.BLOCK)
    p.fop(0, 0, "*", 1)
    p.st(C["step"], 0)
    p.ld(0, C["p5"])
    p.fconst(1, -3.0)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.W_AGE)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, 1.0)
    p.fop(0, 1, "-", 0)
    p.st(C["c"], 0)
    p.ld(0, C["p6"])
    p.fop(0, 0, "*", 0)
    p.fconst(1, D.TP_HISS_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["lvl"], 0)                            # (the ring: C['rb'], the caller's)
    if TAPE_STAGED:
        _tape_staged(p)
        return
    tape_pgain(p)
    auto_pre(p)                                  # AUTO's sums and gain in F13, F14, F15 here (the loop uses R4, R8, R9)
    p.fpass(13, 8)
    p.fpass(14, 9)
    p.fpass(15, 10)
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)

    def ring_at(idx):                            # I4 = the ring's word R{idx} (masked here)
        p.iconst(12, D.TP_RING - 1)
        p.iop(idx, idx, "AND", 12)
        p.lsh(idx, idx, 2)
        p.ld(12, C["rb"])
        p.iop(idx, 12, "+", idx)
        p.seti(4, idx)

    def one():
        p.ldpost(0, 0)
        p.fconst(1, -D.IN_MAX)
        p.fop(0, 0, "MAX", 1)
        p.fconst(1, D.IN_MAX)
        p.fop(0, 0, "MIN", 1)
        p.st(C["k"], 0)                          # x
        p.ld(1, C["gd"])
        p.fop(5, 0, "*", 1)
        p.fconst(1, -D.TP_SAT_MAX)
        p.fop(5, 5, "MAX", 1)
        p.fconst(1, D.TP_SAT_MAX)
        p.fop(5, 5, "MIN", 1)                    # xs
        p.fop(6, 5, "*", 5)                      # t2
        p.fconst(1, 27.0)
        p.fop(7, 6, "+", 1)
        p.fop(7, 7, "*", 5)                      # num
        p.fconst(1, 9.0)
        p.fop(0, 6, "*", 1)
        p.fconst(1, 27.0)
        p.fop(0, 0, "+", 1)                      # den
        FP.recip(p)
        p.fop(7, 7, "*", 0)                      # y
        p.fop(3, 7, "*", 7)                      # AUTO's out sum: y^2 (2026-11-30, tapeclick: before the delay)
        p.fop(14, 14, "+", 3)
        p.ld(8, C["s5"])
        p.iconst(12, 1)
        p.iop(8, 12, "+", 8)
        p.iconst(12, D.TP_RING - 1)
        p.iop(8, 8, "AND", 12)
        p.st(C["s5"], 8)                         # wp
        p.ipass(9, 8)
        ring_at(9)
        p.sti(0, 4, 7)
        p.ld(0, C["d"])
        p.ld(1, C["step"])
        p.fop(0, 0, "+", 1)
        p.st(C["d"], 0)
        p.trunc(5, 0)                            # i
        p.iconst(1, 0)
        p.float_(1, 5, 1)
        p.fop(6, 0, "-", 1)                      # fr
        p.ld(8, C["s5"])
        p.iop(9, 8, "-", 5)
        ring_at(9)
        p.ldi(2, 0, 4)                           # y0
        p.ld(8, C["s5"])
        p.iop(9, 8, "-", 5)
        p.iconst(12, 1)
        p.iop(9, 9, "-", 12)
        ring_at(9)
        p.ldi(3, 0, 4)                           # y1
        p.fop(3, 3, "-", 2)
        p.fop(3, 3, "*", 6)
        p.fop(2, 2, "+", 3)                      # r
        p.ld(1, C["s0"])
        p.fop(3, 2, "-", 1)
        p.ld(4, C["c"])
        p.fop(3, 3, "*", 4)
        p.fop(1, 1, "+", 3)
        p.st(C["s0"], 1)                         # lp
        p.ld(8, C["s4"])
        p.iconst(9, D.LCG_A)
        p.mul_ssi(8, 8, 9)
        p.iconst(9, D.LCG_C)
        p.iop(8, 8, "+", 9)
        p.st(C["s4"], 8)                         # seed
        p.iconst(9, -31)
        p.float_(2, 8, 9)
        p.ld(3, C["lvl"])
        p.fop(2, 2, "*", 3)                      # n
        p.fop(2, 1, "+", 2)                      # o = lp + n
        p.ld(3, C["tpg"])
        p.fop(2, 2, "*", 3)                      # x PGAIN
        p.ld(0, C["k"])
        p.fop(3, 0, "*", 0)                      # AUTO's in sum, its gain (in F13, F15)
        p.fop(13, 13, "+", 3)
        p.fop(2, 2, "*", 15)
        p.fop(2, 2, "-", 0)
        p.ld(3, C["p0"])
        p.fop(2, 2, "*", 3)
        p.fop(2, 0, "+", 2)
        p.stpost(1, 2)
    hw(p, D.BLOCK, one)
    p.fpass(8, 13)
    p.st(C["k"], 14)
    tape_out_sum(p)
    auto_post(p)


def tape_out_sum(p: Prog) -> None:
    """(2026-11-30, tapeclick; the User: "tape FX clicks like hell on start of note") F9 = AUTO's out sum, C['k'] (the
    block's sum of y^2, the saturation's output before the delay, without PGAIN; AUTO's T is 1.0: tape_pgain) (ref.Ref.
    tape). Until then the out sum was the delayed output's: a note from silence fed Pin for 2.7 ms (128 samples) while
    Pout stayed at its floor, AUTO's gain went to its x 64 limit and the note's first delayed samples came out at up to
    62 (a -12 dBFS saw)"""
    p.ld(9, C["k"])


# 2026-11-14 (insfx): TAPE's samples in two stages (_tape_staged), the same operations on the same values as the sample
# loop, bit for bit (test_inserts' A/B); False: the sample loop
TAPE_STAGED = True
# the stage-2 loop's values ride on its computes as DM(k, I3) (I3 = C['lv'], 2026-11-14: c lvl p0 tpg in reach) and
# DM(k, I2) (I2 = TP_TAB)
_TP_I3 = "lv"


def _tp_k(name: str) -> int:
    return (C[name] - C[_TP_I3]) // 4


def _tape_staged(p: Prog) -> None:
    """stage 1, over the block: x held to +-IN_MAX (back into the buffer: stage 2's dry), the Pade tanh, into the ring
    (wp + 1 .. wp + 32, split where it wraps); stage 2: the delay's read (at least 44 samples back: never a word stage 1
    just wrote), the age one-pole, the hiss, PGAIN, AUTO, the mix. The state's words s0 s4 s5 and C['d'] are left as
    the sample loop leaves them; C['k'] (the last x there) and C['thr'] (here the first segment's count) are the
    block's scratch"""
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)
    p.ld(0, C["s5"])                             # the first write place, wp + 1
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.iconst(12, D.TP_RING - 1)
    p.iop(0, 0, "AND", 12)
    p.lsh(2, 0, 2)
    p.ld(12, C["rb"])
    p.iop(2, 12, "+", 2)
    p.seti(2, 2)
    p.iconst(12, D.TP_RING)
    p.iop(11, 12, "-", 0)                        # the words before the ring's end
    p.iconst(12, D.BLOCK)
    p.iop(11, 11, "MIN", 12)
    p.st(C["thr"], 11)                           # (the walk counts in C["cnt"])
    def sat():
        if TAPE_MF:
            p.call("tp_sat", _tp_sat_body(p))
        else:
            p.call("tp_sat", lambda: p.loop_r(11, None, lambda: _tape_sat(p), one=11))

    def wrapped():
        p.ld(2, C["rb"])
        p.seti(2, 2)
        sat()

    def scalar():                                # one sample a pass (I0 I1 the buffer, I2 the ring, R11 the first run)
        if TAPE_MF:                              # (2026-11-30, tapeclick) AUTO's out sum, y^2, in C['k']
            p.iconst(12, C["k"])
            p.seti(3, 12)                        # (stage 1's sum through I3)
            _tape_sat_setup(p)
            p.st(C["k"], _rn(TS["im"]))          # (its R1: 0, +0.0)
        else:
            p.fconst(15, 0.0)
            p.st(C["k"], 15)
            for r, v in ((4, -D.IN_MAX), (5, D.IN_MAX), (7, -D.TP_SAT_MAX), (8, D.TP_SAT_MAX), (9, 27.0), (10, 9.0),
                         (13, 2.0)):
                p.fconst(r, v)
            p.ld(6, C["gd"])
            p.iconst(14, FP.R.RECIP_MAGIC)
        sat()
        p.ld(0, C["thr"])
        p.iconst(12, D.BLOCK)
        p.iop(11, 12, "-", 0)
        p.ifz(11, "NE", wrapped)
        if not TAPE_MF:
            p.st(C["k"], 15)
    if TAPE_SIMD:                                # (2026-12-26, abcfast) SIMD reaches internal memory only: a buffer in
        p.ld(12, C["buf"])                       # DDR (never seen: the voices' are in L1, trackbuf.asm) the scalar way
        p.ifz(12, "LT", scalar, lambda: _tape_sat_simd(p))
    else:
        scalar()
    if TAPE_MF:
        _tape_sat_clips(p)
    tape_pgain(p)
    auto_pre(p)                                  # (its sums and gain stay in F8, F9, F10)
    if TAPE_MF:
        _tape_read_mf(p)
        return
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)
    p.iconst(4, TP_TAB)
    p.seti(2, 4)
    p.iconst(4, C[_TP_I3])
    p.seti(3, 4)
    p.ld(5, C["d"])
    p.ld(6, C["step"])
    p.ld(7, C["s0"])
    p.ld(13, C["s4"])
    p.ld(14, C["s5"])
    p.lsh(14, 14, 2)
    p.ld(15, C["rb"])
    p.iconst(12, 4 * (D.TP_RING - 1))
    p.loop_r(11, D.BLOCK, lambda: _tape_read(p), one=11)
    p.st(C["d"], 5)
    p.st(C["s0"], 7)
    p.st(C["s4"], 13)
    p.lsh(14, 14, -2)
    p.iconst(12, D.TP_RING - 1)
    p.iop(14, 14, "AND", 12)
    p.st(C["s5"], 14)
    tape_out_sum(p)
    auto_post(p)


def _tape_sat(p: Prog) -> None:
    """stage 1, one sample: F4 / F5 -+IN_MAX, F6 gd, F7 / F8 -+SAT_MAX, F9 27, F10 9, F13 2, R14 recip's magic; x back to
    the buffer (I1), y into the ring (I2)"""
    p.ldpost(0, 0)
    _clip(p, 0, "LT", 4)                         # 2026-11-20 (clip-inner): the input held, then the curve's input
    _clip(p, 0, "GT", 5)                         # held where it is flat: clips
    p.fop(0, 0, "MAX", 4)
    p.fop(0, 0, "MIN", 5)                        # x
    p.stpost(1, 0)
    p.fop(1, 0, "*", 6)
    _clip(p, 1, "LT", 7)
    _clip(p, 1, "GT", 8)
    p.fop(1, 1, "MAX", 7)
    p.fop(1, 1, "MIN", 8)                        # xs
    p.fop(0, 1, "*", 1)                          # t2
    p.fop(2, 0, "+", 9)
    p.fop(2, 2, "*", 1)                          # num
    p.fop(1, 0, "*", 10)
    p.fop(1, 1, "+", 9)                          # den
    p.iop(0, 14, "-", 1)                         # 1 / den: the bit guess, then Newton (fdn8.program._recip)
    for _ in range(FP.R.NEWTON):
        p.fop(3, 1, "*", 0)
        p.fop(3, 13, "-", 3)
        p.fop(0, 0, "*", 3)
    p.fop(2, 2, "*", 0)                          # y
    p.stpost(2, 2)
    p.fop(3, 2, "*", 2)                          # AUTO's out sum (2026-11-30, tapeclick), in F15
    p.fop(15, 15, "+", 3)


def _tape_read(p: Prog) -> None:
    """stage 2, one sample: F5 d, F6 step, F7 lp, R13 seed, R14 4 wp (unmasked), R15 the ring, R12 its byte mask; I3 at
    C['lv'] (c lvl p0 tpg), I2 at TP_TAB; F8 F9 the sums, F10 AUTO's gain (auto_pre's); the dry x at I0, the out to I1"""
    p.fop(5, 5, "+", 6)                          # d
    p.trunc(0, 5)                                # i
    p.float0(1, 0)
    p.fop(1, 5, "-", 1)                          # fr
    p.lsh(0, 0, 2)
    p.ldi(4, 3, 2)                    # 4
    p.iop(14, 14, "+", 4)                        # wp
    p.iop(2, 14, "-", 0)
    p.iop(3, 2, "AND", 12)
    p.iop(3, 3, "OR", 15)
    p.seti(4, 3)
    p.iop(2, 2, "-", 4)
    p.ldi(3, 0, 4)                               # y0
    p.iop(2, 2, "AND", 12)
    p.iop(2, 2, "OR", 15)
    p.seti(4, 2)
    p.ldi(2, 0, 4)                               # y1
    p.fop(2, 2, "-", 3)
    p.fop(2, 2, "*", 1)
    p.fop(3, 3, "+", 2)                          # r
    p.ldi(4, _tp_k("c"), 3)
    p.fop(3, 3, "-", 7)
    p.fop(3, 3, "*", 4)
    p.ldi(4, 0, 2)                      # the LCG's multiplier
    p.fop(7, 7, "+", 3)                          # lp
    p.mul_ssi(13, 13, 4)
    p.ldi(4, 1, 2)
    p.iop(13, 13, "+", 4)                        # seed
    p.ldi(4, 2, 2)
    p.float_(2, 13, 4)
    p.ldi(4, _tp_k("lvl"), 3)
    p.fop(2, 2, "*", 4)                          # n
    p.ldi(4, _tp_k("tpg"), 3)                    # PGAIN's gain
    p.fop(2, 7, "+", 2)                          # o
    p.ldpost(0, 0)                               # x
    p.fop(2, 2, "*", 4)
    p.fop(3, 0, "*", 0)
    p.fop(8, 8, "+", 3)
    p.ldi(4, _tp_k("p0"), 3)
    p.fop(2, 2, "*", 10)
    p.fop(2, 2, "-", 0)
    p.fop(2, 2, "*", 4)
    p.fop(2, 0, "+", 2)
    p.stpost(1, 2)


# 2026-11-21 (fx-opt2): stage 2's sample as dnfw.perc.msched multifunction code: the same operations on the same values
# (_tape_read's), a multiply and an add sharing an instruction and every constant's load riding on a compute. The dry
# x is read at I0 (no modify) and the output stored through I0 (post-modify), so I1 is free for the ring's two reads,
# which then ride too. The second read's address is (a + mask) & mask | ring: the bits of (a - 4) & mask | ring (mask
# 0x7FC: a + 0x7FC = a - 4 + 0x800, and bit 11 is masked out), with no constant 4 to load. False: _tape_read
TAPE_MF = True
# registers (found by a search over msched's slot count, checked for no two live values sharing one): F0 step, F2 d,
# F7 lp, R14 seed, R15 4 wp (unmasked), R6 the ring's byte mask, R13 the ring, F8 F9 AUTO's sums, F10 its gain
TR = {"step": "F0", "d": "F2", "lp": "F7", "seed": "F14", "wp": "F15", "mask": "F6", "ring": "F13", "s8": "F8",
      "s9": "F9", "gain": "F10",
      "A": "F5", "C": "F1", "a": "F12", "a0": "F4", "a0b": "F4", "a1": "F12", "a1b": "F4", "a1c": "F4", "c": "F5",
      "fi": "F5", "four": "F1", "fr": "F5", "i": "F3", "i4": "F3", "lvl": "F4", "m31": "F12", "n": "F1", "n2": "F1",
      "o": "F12", "o2": "F5", "o3": "F3", "o4": "F3", "o5": "F5", "o6": "F12", "p0": "F5", "q": "F4", "q2": "F12",
      "r": "F1", "t": "F12", "t2": "F4", "tpg": "F5", "u": "F4", "u2": "F3", "x": "F1", "y0": "F3", "y1": "F1"}


def _rn(reg: str) -> int:
    return int(reg[1:])


def _xop(tag: str, emit, w: tuple, r: tuple, carry: bool = True) -> tuple:
    emit.tag = tag
    return ("x", emit, w, r, carry)


def _xi(op: str, d: str, a: str, b: str) -> tuple:
    """Rd = Ra op Rb as an msched x op ('+': the operand in R8..R15 first, the DSL's integer add)"""
    v = TR
    x, y = v[a], v[b]
    if op == "+" and not 8 <= _rn(x) <= 15:
        x, y = y, x
    return _xop(op, lambda p: p.iop(_rn(v[d]), _rn(x), op, _rn(y)), (v[d],), (v[a], v[b]))


def _seti1(reg: str) -> tuple:
    return _xop("seti1", lambda p: p.seti(1, _rn(TR[reg])), ("I1",), (TR[reg],), False)


@functools.cache
def _tape_read_ops() -> list:
    v = TR
    k = _tp_k
    return [
        ("alu", "+", (v["d"],), (v["d"], v["step"]), None),
        _xop("trunc", lambda p: p.trunc(_rn(v["i"]), _rn(v["d"])), (v["i"],), (v["d"],)),
        _xop("float", lambda p: p.float0(_rn(v["fi"]), _rn(v["i"])), (v["fi"],), (v["i"],)),
        ("alu", "-", (v["fr"],), (v["d"], v["fi"]), None),
        _xop("lsh", lambda p: p.lsh(_rn(v["i4"]), _rn(v["i"]), 2), (v["i4"],), (v["i"],), False),
        ("mov", "ldk", (v["four"],), (), ("I2", 3)),
        _xi("+", "wp", "wp", "four"),
        _xi("-", "a", "wp", "i4"),
        _xi("AND", "a0", "a", "mask"),
        _xi("OR", "a0b", "a0", "ring"),
        _seti1("a0b"),
        ("mov", "ldk", (v["y0"],), (), ("I1", 0)),
        _xi("+", "a1", "a", "mask"),
        _xi("AND", "a1b", "a1", "mask"),
        _xi("OR", "a1c", "a1b", "ring"),
        _seti1("a1c"),
        ("mov", "ldk", (v["y1"],), (), ("I1", 0)),
        ("alu", "-", (v["t"],), (v["y1"], v["y0"]), None),
        ("mul", "*", (v["t2"],), (v["t"], v["fr"]), None),
        ("alu", "+", (v["r"],), (v["y0"], v["t2"]), None),
        ("mov", "ldk", (v["c"],), (), ("I3", k("c"))),
        ("alu", "-", (v["u"],), (v["r"], v["lp"]), None),
        ("mul", "*", (v["u2"],), (v["u"], v["c"]), None),
        ("alu", "+", (v["lp"],), (v["lp"], v["u2"]), None),
        ("mov", "ldk", (v["A"],), (), ("I2", 0)),
        _xop("mulssi", lambda p: p.mul_ssi(_rn(v["seed"]), _rn(v["seed"]), _rn(v["A"])), (v["seed"],),
             (v["seed"], v["A"]), False),
        ("mov", "ldk", (v["C"],), (), ("I2", 1)),
        _xi("+", "seed", "seed", "C"),
        ("mov", "ldk", (v["m31"],), (), ("I2", 2)),
        _xop("floatby", lambda p: p.float_(_rn(v["n"]), _rn(v["seed"]), _rn(v["m31"])), (v["n"],),
             (v["seed"], v["m31"])),
        ("mov", "ldk", (v["lvl"],), (), ("I3", k("lvl"))),
        ("mul", "*", (v["n2"],), (v["n"], v["lvl"]), None),
        ("mov", "ldk", (v["tpg"],), (), ("I3", k("tpg"))),
        ("alu", "+", (v["o"],), (v["lp"], v["n2"]), None),
        ("mov", "ldk", (v["x"],), (), ("I0", 0)),
        ("mul", "*", (v["o2"],), (v["o"], v["tpg"]), None),
        ("mul", "*", (v["q"],), (v["x"], v["x"]), None),
        ("alu", "+", (v["s8"],), (v["s8"], v["q"]), None),
        ("mul", "*", (v["o3"],), (v["o2"], v["gain"]), None),
        ("alu", "-", (v["o4"],), (v["o3"], v["x"]), None),
        ("mov", "ldk", (v["p0"],), (), ("I3", k("p0"))),
        ("mul", "*", (v["o5"],), (v["o4"], v["p0"]), None),
        ("alu", "+", (v["o6"],), (v["x"], v["o5"]), None),
        ("mov", "st", (), (v["o6"],), "I0"),
    ]


# stage 1 (TAPE_MF): the sample's operations as msched code, the clips taken once a block (main, 2026-11-21: as the DIST
# onset fix). Its registers (the same search; the block's values kept off R0, R2, R11, R12, which the code between the
# two segments and the call use): F10 / F3 -+IN_MAX, F5 gd, F7 / F14 -+SAT_MAX, F8 27, F13 9, F15 2, R4 recip's magic,
# R1 the largest |x| (integer MAX of ABS's bits: a NaN's ABS is all ones, -1, which never wins)
TS = {"nin": "F10", "in": "F3", "gd": "F5", "nsat": "F7", "sat": "F14", "k27": "F8", "k9": "F13", "two": "F15",
      "magic": "F4", "im": "F1",
      "ax": "F12", "c": "F6", "c2": "F6", "den": "F12", "den2": "F12", "e0": "F0", "e1": "F6", "e2": "F12", "f0": "F6",
      "f1": "F2", "f2": "F2", "num": "F2", "num2": "F9", "r0": "F2", "r1": "F0", "r2": "F0", "r3": "F12", "t2": "F12",
      "x": "F6", "xs": "F0", "xs2": "F6", "xs3": "F6", "y": "F2", "yy": "F0", "sy": "F12", "sy2": "F12"}


@functools.cache
def _tape_sat_ops() -> list:
    """_tape_sat's operations, the clips left out (_tape_sat_clips): x held, back to the buffer (I1); the Pade tanh
    (the reciprocal's guess and three Newton steps), into the ring (I2); R1 = MAX(R1, the bits of |x|)"""
    v = TS
    n = _rn
    ops = [("mov", "ld", (v["x"],), (), "I0"),
           _xop("abs", lambda p: p.fabs_(n(v["ax"]), n(v["x"])), (v["ax"],), (v["x"],), False),
           _xop("imax", lambda p: p.iop(n(v["im"]), n(v["im"]), "MAX", n(v["ax"])), (v["im"],), (v["im"], v["ax"])),
           ("alu", "MAX", (v["c"],), (v["x"], v["nin"]), None),
           ("alu", "MIN", (v["c2"],), (v["c"], v["in"]), None),
           ("mov", "st", (), (v["c2"],), "I1"),
           ("mul", "*", (v["xs"],), (v["c2"], v["gd"]), None),
           ("alu", "MAX", (v["xs2"],), (v["xs"], v["nsat"]), None),
           ("alu", "MIN", (v["xs3"],), (v["xs2"], v["sat"]), None),
           ("mul", "*", (v["t2"],), (v["xs3"], v["xs3"]), None),
           ("alu", "+", (v["num"],), (v["t2"], v["k27"]), None),
           ("mul", "*", (v["num2"],), (v["num"], v["xs3"]), None),
           ("mul", "*", (v["den"],), (v["t2"], v["k9"]), None),
           ("alu", "+", (v["den2"],), (v["den"], v["k27"]), None),
           _xop("isub", lambda p: p.iop(n(v["r0"]), n(v["magic"]), "-", n(v["den2"])), (v["r0"],),
                (v["magic"], v["den2"]))]
    r = "r0"
    for j in range(FP.R.NEWTON):
        ops += [("mul", "*", (v[f"e{j}"],), (v["den2"], v[r]), None),
                ("alu", "-", (v[f"f{j}"],), (v["two"], v[f"e{j}"]), None),
                ("mul", "*", (v[f"r{j + 1}"],), (v[r], v[f"f{j}"]), None)]
        r = f"r{j + 1}"
    return ops + [("mul", "*", (v["y"],), (v["num2"], v[r]), None),
                  ("mov", "st", (), (v["y"],), "I2"),
                  # (2026-11-30, tapeclick) AUTO's out sum, y^2, at C['k'] through I3 (_tape_staged sets both)
                  ("mul", "*", (v["yy"],), (v["y"], v["y"]), None),
                  ("mov", "ldk", (v["sy"],), (), ("I3", 0)),
                  ("alu", "+", (v["sy2"],), (v["sy"], v["yy"]), None),
                  ("mov", "stk", (), (v["sy2"],), ("I3", 0))]


# 2026-12-26 (abcfast, B): stage 1 two samples an instruction, x(n) on PEx and x(n + 1) on PEy (Prog.pair, a hardware loop
# of 16 passes): _tape_sat_ops' operations on each lane, the same floats bit for bit; the curve's y into LBUF (L1; SIMD
# moves only reach internal memory, the ring is in DDR), then one scalar pass in sample order: y to the ring (split where it
# wraps) and AUTO's out sum y^2 added in the same order as the sample loop's (from +0.0). The input's largest |x| bits:
# each lane its own MAX in R1 / S1, then MAX of the two (an integer MAX: any order gives the same word). The base's tp_sat
# (a lamp ABI service, wr_in_abi_tp_sat) stays for the lamps built before; this unit no longer calls it
TAPE_SIMD = True
TS_CONST = ("nin", "in", "gd", "nsat", "sat", "k27", "k9", "two", "magic", "im")
TY = {"y": "F0", "yy": "F2", "sum": "F9"}       # the scalar pass's (TS's stage temporaries: free there; R12 is the walk's)


@functools.cache
def _tape_sat2_ops() -> list:
    """_tape_sat_ops for a lane pair: its moves two words on, the curve's y through I3 (LBUF), no AUTO sum (the pass after)"""
    out = []
    for o in _tape_sat_ops()[:-4]:              # (the last four: y^2 and its sum through I3)
        if o[0] == "mov" and o[1] in ("ld", "st"):
            ir = {"I0": "I0", "I1": "I2", "I2": "I3"}[o[4]]   # (pair(): I1 only broadcasts; the buffer's store through I2)
            o = (o[0], o[1] + "2", o[2], o[3], ir)
        out.append(o)
    assert [o[1] for o in out if o[0] == "mov"] == ["ld2", "st2", "st2"], out
    return out


@functools.cache
def _tape_copy_ops() -> list:
    """the scalar pass's sample: y from LBUF (I0) to the ring (I2), sum += y^2"""
    v = TY
    return [("mov", "ld", (v["y"],), (), "I0"),
            ("mov", "st", (), (v["y"],), "I2"),
            ("mul", "*", (v["yy"],), (v["y"], v["y"]), None),
            ("alu", "+", (v["sum"],), (v["sum"], v["yy"]), None)]


def _tp_sat_body(p: Prog):
    """the base's tp_sat (a lamp ABI service): R11 samples of _tape_sat_ops (loop_r: a hardware loop's 48-bit body
    overfills inserts.asm's L2 span)"""
    return lambda: p.loop_r(11, None, lambda: MS.emit(p, _tape_sat_ops(), chain=False), one=11)


def _tape_sat_simd(p: Prog) -> None:
    """stage 1 (TAPE_SIMD): I0 / I1 the buffer, I2 the ring's first write place, R11 / C['thr'] the words before its end"""
    v = {k: _rn(r) for k, r in TS.items()}
    _tape_sat_setup(p)
    p.ld(12, C["buf"])
    p.seti(2, 12)                                # the buffer's store (I2 the ring's again for the pass after)
    p.iconst(12, LBUF)
    p.seti(3, 12)
    p.iconst(11, D.BLOCK // 2)                   # (the loop's count: both lanes hold it, as the run of each lane reads it)
    keep = tuple(v[k] for k in TS_CONST) + (11,)
    p.dup(*keep)
    p.pair(lambda: p.loop_hw(None, lambda: MS.emit(p, _tape_sat2_ops(), chain=False), cnt=11), keep=keep)
    p.e(f"R12 = S{v['im']};")                    # PEy's largest |x| bits
    if p.run:
        p.r[12] = p.s[v["im"]]
    p.iop(v["im"], v["im"], "MAX", 12)
    t = {k: _rn(r) for k, r in TY.items()}
    p.iconst(12, LBUF)
    p.seti(0, 12)
    p.ld(0, C["s5"])                             # the ring's first write place again, wp + 1
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.iconst(12, D.TP_RING - 1)
    p.iop(0, 0, "AND", 12)
    p.lsh(2, 0, 2)
    p.ld(12, C["rb"])
    p.iop(2, 12, "+", 2)
    p.seti(2, 2)
    p.fconst(t["sum"], 0.0)
    p.ld(11, C["thr"])
    p.loop_hw(None, lambda: MS.emit(p, _tape_copy_ops(), chain=False), cnt=11)
    p.ld(0, C["thr"])
    p.iconst(12, D.BLOCK)
    p.iop(11, 12, "-", 0)

    def wrapped():
        p.ld(2, C["rb"])
        p.seti(2, 2)
        p.loop_hw(None, lambda: MS.emit(p, _tape_copy_ops(), chain=False), cnt=11)
    p.ifz(11, "NE", wrapped)
    p.st(C["k"], t["sum"])


def _tape_sat_setup(p: Prog) -> None:
    """stage 1's block values in TS's registers, R1 (the largest |x|'s bits) 0"""
    v = {k: _rn(r) for k, r in TS.items()}
    for k, x in (("nin", -D.IN_MAX), ("in", D.IN_MAX), ("nsat", -D.TP_SAT_MAX), ("sat", D.TP_SAT_MAX), ("k27", 27.0),
                 ("k9", 9.0), ("two", 2.0)):
        p.fconst(v[k], x)
    p.ld(v["gd"], C["gd"])
    p.iconst(v["magic"], FP.R.RECIP_MAGIC)
    p.iconst(v["im"], 0)


def _tape_sat_clips(p: Prog) -> None:
    """stage 1's clips, once a block from R1, the bits of the block's largest |x| (NaNs never count): the input held
    (|x| > IN_MAX: x < -IN_MAX or x > IN_MAX, as the sample loop's tests), then the curve's input held (|x held| gd >
    SAT_MAX: x held is at most min(|x|, IN_MAX) in size, and rounding a product keeps its order). guard.CLIP_HIT is only
    read as zero or not (clip_note_track), so the alerts and the memory after the insert are the sample loop's"""
    v = {k: _rn(r) for k, r in TS.items()}
    from ..perc import program as PP
    p.iconst(12, struct.unpack("<I", struct.pack("<f", D.IN_MAX))[0])
    PP.clip_flag(p, v["im"], "GT", 12, 12, kind="i")   # (R12: IN_MAX's bits, a nonzero word)
    p.fop(v["im"], v["im"], "MIN", v["in"])
    p.fop(v["im"], v["im"], "*", v["gd"])
    _clip(p, v["im"], "GT", v["sat"])


def _tape_read_mf(p: Prog) -> None:
    """stage 2 over the block, _tape_read's operations as msched code (TAPE_MF); the state's words as _tape_staged
    leaves them"""
    v = {n: _rn(r) for n, r in TR.items()}
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.iconst(4, TP_TAB)
    p.seti(2, 4)
    p.iconst(4, C[_TP_I3])
    p.seti(3, 4)
    p.ld(v["d"], C["d"])
    p.ld(v["step"], C["step"])
    p.ld(v["lp"], C["s0"])
    p.ld(v["seed"], C["s4"])
    p.ld(v["wp"], C["s5"])
    p.lsh(v["wp"], v["wp"], 2)
    p.ld(v["ring"], C["rb"])
    p.iconst(v["mask"], 4 * (D.TP_RING - 1))
    hw(p, D.BLOCK, lambda: MS.emit(p, _tape_read_ops(), chain=False))
    p.st(C["d"], v["d"])
    p.st(C["s0"], v["lp"])
    p.st(C["s4"], v["seed"])
    p.lsh(v["wp"], v["wp"], -2)
    p.iconst(12, D.TP_RING - 1)
    p.iop(v["wp"], v["wp"], "AND", 12)
    p.st(C["s5"], v["wp"])
    tape_out_sum(p)
    auto_post(p)


def tape_pgain(p: Prog) -> None:
    """TAPE's PGAIN and AUTO (2026-11-13; ref.Ref.tape): C['tpg'] = 2^(dB / 6.02) of its record's byte at
    design.TP_PG_DDR (7-bit two's complement; 0: exactly 1.0), C['at'] (AUTO's T) 1.0 (2026-11-30; PGAIN until then), C['au']
    field 0's bit 4.
    Clobbers R0-R3, R12, I4"""
    p.ld(2, C["rec"])
    p.iconst(12, (-TABLE) & 0xFFFFFFFF)
    p.iop(1, 12, "+", 2)
    p.lsh(1, 1, -7)                              # the track t (2026-11-28: a byte a track, INSERT 1's; the record i
    p.lsh(3, 1, -2)                              # until then)
    p.lsh(3, 3, 2)
    p.iconst(12, D.TP_PG_DDR)
    p.iop(3, 12, "+", 3)
    p.seti(4, 3)
    p.ldi(0, 0, 4)                               # its word
    p.iconst(12, 2)
    p.iop(2, 1, "AND", 12)
    p.ifz(2, "NE", lambda: p.lsh(0, 0, -16))
    p.iconst(12, 1)
    p.iop(2, 1, "AND", 12)
    p.ifz(2, "NE", lambda: p.lsh(0, 0, -8))
    p.iconst(12, 0x7F)
    p.iop(0, 0, "AND", 12)                       # the byte
    p.ld(2, C["rec"])                            # (2026-11-28) a swap's slot (j 1..3): 0 dB
    p.iconst(12, (-TABLE) & 0xFFFFFFFF)
    p.iop(2, 12, "+", 2)
    p.iconst(12, 3 << 5)
    p.iop(2, 2, "AND", 12)
    p.ifz(2, "NE", lambda: p.iconst(0, 0))
    p.fconst(1, 1.0)
    p.st(C["tpg"], 1)
    p.st(C["at"], 1)                             # AUTO's T: 1.0 (2026-11-30, tapeclick: its out sum is PGAIN's already)

    def gain():
        p.iconst(12, 64)
        p.if_(0, "GE", 12, lambda: (p.iconst(12, -128), p.iop(0, 12, "+", 0)), kind="i")
        p.iconst(1, 0)
        p.float_(0, 0, 1)
        p.fconst(1, D.TP_PG_DB)
        p.fop(0, 0, "*", 1)
        FP.exp2(p)
        p.st(C["tpg"], 0)
    p.ifz(0, "NE", gain)
    p.fconst(0, 0.0)
    p.st(C["au"], 0)
    p.ld(2, C["rec"])
    p.seti(4, 2)
    p.ldi(1, 0, 4)
    p.iconst(12, D.FZ_AUTO_BIT)
    p.iop(1, 1, "AND", 12)
    p.ifz(1, "NE", lambda: (p.fconst(0, 1.0), p.st(C["au"], 0)))


def pole_c(p: Prog, src: str, w: float, l2: float) -> None:
    """F0 = a one-pole's coefficient at f_lo x span^C[src] (ref.Ref.pole_c)"""
    p.ld(0, C[src])
    p.fconst(1, l2)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, w)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, 1.0)
    p.fop(0, 1, "-", 0)


def tone_c(p: Prog, src: str) -> None:
    """F0 = a one-pole's coefficient at 300 Hz x 40^C[src] (ref.Ref.tone_c)"""
    pole_c(p, src, D.W_TONE, D.LOG2_TONE_SPAN)


def _clip(p: Prog, x: int, cond: str, b: int) -> None:
    """2026-11-20 (clip-inner; the User: "NO DIGITAL CLIPPING ... if the clamp is flat, flag it"): Fx past the hold in
    Fb (a nonzero word): the insert's clip (perc.program clip_flag; one() hands it to its track, clip_note_track)"""
    from ..perc import program as PP
    PP.clip_flag(p, x, cond, b, b)


def clamp_in(p: Prog) -> None:
    p.ldpost(0, 0)
    p.fconst(1, -D.IN_MAX)
    _clip(p, 0, "LT", 1)
    p.fop(0, 0, "MAX", 1)
    p.fconst(1, D.IN_MAX)
    _clip(p, 0, "GT", 1)
    p.fop(0, 0, "MIN", 1)
    p.st(C["k"], 0)                              # x


def dc_tone_out(p: Prog, y: int, sx: str, sy: str, st: str) -> None:
    """the DC blocker on F{y} (state sx, sy), the tone one-pole (st, coefficient C['c']); leaves F2 = tl"""
    p.ld(2, C[sx])
    p.fop(6, y, "-", 2)
    p.ld(2, C[sy])
    p.fconst(1, D.FZ_DC_R)
    p.fop(2, 2, "*", 1)
    p.fop(6, 6, "+", 2)                          # d
    p.st(C[sx], y)
    p.st(C[sy], 6)
    p.ld(2, C[st])
    p.fop(3, 6, "-", 2)
    p.ld(1, C["c"])
    p.fop(3, 3, "*", 1)
    p.fop(2, 2, "+", 3)
    p.st(C[st], 2)


def fold(p: Prog) -> None:
    """FOLD (ref.Ref.fold); values p0 MIX, p1 AMNT, p2 SYMM, p3 SHPE, p4 TONE, p5 LEV; s0 dx s1 dy s2 tl"""
    p.ld(0, C["p1"])
    p.fconst(1, D.FD_GAIN_OCT)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.st(C["g"], 0)
    p.ld(0, C["p2"])
    p.fconst(1, D.FD_SYMM_ZERO)                  # (2026-11-29, fx-cost) SYMM 64 = no bias
    p.fop(0, 0, "-", 1)
    p.fconst(1, 2 * D.FD_BIAS_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["b"], 0)
    tone_c(p, "p4")
    p.st(C["c"], 0)
    auto_set(p, 1.0)
    auto_pre(p)
    p.ld(4, C["buf"])
    p.seti(0, 4)
    if FZ_STAGED and FOLD_MF:                       # (I0 alone: the msched loop stores through it)
        _held_mf(p, FOLD_SYM, FD, (("dx", 0), ("dy", 1), ("tl", 2)))
        return
    p.seti(1, 4)
    if FZ_STAGED:
        _held(p, ((13, 0), (15, 1), (14, 2)), lambda: _fold_sample(p))
        return

    def one():
        clamp_in(p)
        p.ld(1, C["g"])
        p.fop(5, 0, "*", 1)
        p.ld(1, C["b"])
        p.fop(5, 5, "+", 1)                      # v
        p.fconst(1, 0.25)
        p.fop(5, 5, "*", 1)
        p.fconst(1, 0.25 + D.FD_OFFSET)
        p.fop(5, 5, "+", 1)                      # u
        p.trunc(6, 5)
        p.iconst(1, 0)
        p.float_(1, 6, 1)
        p.fop(5, 5, "-", 1)                      # fr
        p.st(C["y0"], 5)
        p.fconst(1, 0.5)
        p.fop(6, 5, "-", 1)
        p.fconst(1, 0.0)
        p.fop(1, 1, "-", 6)
        p.fop(6, 6, "MAX", 1)
        p.fconst(1, 4.0)
        p.fop(6, 6, "*", 1)
        p.fconst(1, 1.0)
        p.fop(6, 6, "-", 1)                      # tri
        p.st(C["thr"], 6)
        p.fconst(1, 2.0 ** 31)
        p.fop(0, 5, "*", 1)
        p.trunc(0, 0)
        p.lsh(0, 0, 1)
        p.iconst(1, 1 << 30)
        p.iop(0, 0, "-", 1)                      # ph
        FP.sine(p)
        p.ld(6, C["thr"])
        p.fop(0, 0, "-", 6)
        p.ld(1, C["p3"])
        p.fop(0, 0, "*", 1)
        p.fop(5, 6, "+", 0)                      # y
        dc_tone_out(p, 5, "s0", "s1", "s2")
        p.ld(1, C["p5"])
        p.fop(3, 2, "*", 1)
        p.ld(0, C["k"])
        auto_sample(p, 0, 3)
        p.fop(3, 3, "-", 0)
        p.ld(1, C["p0"])
        p.fop(3, 3, "*", 1)
        p.fop(3, 0, "+", 3)
        p.stpost(1, 3)
    hw(p, D.BLOCK, one)
    auto_post(p)


def harm(p: Prog) -> None:
    """HARM (ref.Ref.harm); p1 AMNT, p2 FREQ, p3 EVEN, p4 TONE, p5 LEV; s0 lp s1 dx s2 dy s3 tl"""
    p.ld(0, C["p2"])
    p.fconst(1, D.LOG2_HM_SPAN)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.W_HM)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, 1.0)
    p.fop(0, 1, "-", 0)
    p.st(C["g"], 0)                              # a
    tone_c(p, "p4")
    p.st(C["c"], 0)
    p.ld(0, C["p1"])
    p.fconst(1, D.HM_AMNT_MAX)
    p.fop(0, 0, "*", 1)
    p.st(C["b"], 0)                              # k
    auto_set(p, 1.0)
    auto_pre(p)
    p.ld(4, C["buf"])
    p.seti(0, 4)
    if FZ_STAGED and HARM_MF:                       # (I0 alone: the msched loop stores through it)
        _held_mf(p, HARM_SYM, HD, (("lp", 0), ("dx", 1), ("dy", 2), ("tl", 3)), k2=False)
        return
    p.seti(1, 4)
    if FZ_STAGED:
        _held(p, ((12, 0), (13, 1), (15, 2), (14, 3)), lambda: _harm_sample(p))
        return

    def one():
        clamp_in(p)
        p.ld(2, C["s0"])
        p.fop(3, 0, "-", 2)
        p.ld(1, C["g"])
        p.fop(3, 3, "*", 1)
        p.fop(2, 2, "+", 3)
        p.st(C["s0"], 2)                         # lp
        p.fop(5, 0, "-", 2)
        p.fconst(1, D.HM_DRIVE)
        p.fop(5, 5, "*", 1)
        p.fconst(1, -1.0)
        p.fop(5, 5, "MAX", 1)
        p.fconst(1, 1.0)
        p.fop(5, 5, "MIN", 1)                    # bnd
        p.fop(6, 5, "*", 5)                      # e
        p.fop(7, 6, "*", 5)
        p.fconst(1, 4.0)
        p.fop(7, 7, "*", 1)
        p.fconst(1, 3.0)
        p.fop(3, 5, "*", 1)
        p.fop(7, 7, "-", 3)                      # o
        p.fop(6, 6, "-", 7)
        p.ld(1, C["p3"])
        p.fop(6, 6, "*", 1)
        p.fop(5, 7, "+", 6)                      # h
        dc_tone_out(p, 5, "s1", "s2", "s3")
        p.ld(1, C["b"])
        p.fop(3, 2, "*", 1)
        p.ld(0, C["k"])
        p.fop(3, 0, "+", 3)
        p.ld(1, C["p5"])
        p.fop(3, 3, "*", 1)
        auto_sample(p, 0, 3)
        p.fop(3, 3, "-", 0)
        p.ld(1, C["p0"])
        p.fop(3, 3, "*", 1)
        p.fop(3, 0, "+", 3)
        p.stpost(1, 3)
    hw(p, D.BLOCK, one)
    auto_post(p)


def sub(p: Prog) -> None:
    """SUB (ref.Ref.sub); p1 LEV, p2 BAND, p3 TONE, p4 OCT, p5 DRY; s0 lp, s1 e, s2 l1, s3 ff, s4 trig, s5 ff2"""
    pole_c(p, "p2", D.W_SB, D.LOG2_SB_SPAN)
    p.st(C["g"], 0)
    pole_c(p, "p3", D.W_ST, D.LOG2_ST_SPAN)
    p.st(C["c"], 0)
    p.ld(0, C["p4"])
    p.fconst(1, 0.5)
    p.fconst(2, 0.0)
    p.if_(0, "GE", 1, lambda: p.fconst(2, 1.0))
    p.st(C["b"], 2)                              # two octaves down
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)

    if FZ_STAGED:
        _held(p, ((12, 0), (13, 1), (14, 2)), lambda: _sub_sample(p), auto=False)
        return

    def fire():                                  # a rising crossing: the flip-flop turns, the trigger fires
        p.ld(7, C["s3"])
        p.fconst(1, 1.0)
        p.fop(7, 1, "-", 7)
        p.st(C["s3"], 7)
        p.st(C["s4"], 1)

        def second():
            p.ld(7, C["s5"])
            p.fconst(1, 1.0)
            p.fop(7, 1, "-", 7)
            p.st(C["s5"], 7)
        p.fconst(1, 0.5)
        p.if_(7, "GT", 1, second)

    def rearm():
        p.fconst(1, 0.0)
        p.fop(1, 1, "-", 5)

        def armed():
            p.fconst(1, 0.0)
            p.st(C["s4"], 1)
        p.if_(2, "LT", 1, armed)

    def one():
        clamp_in(p)
        p.ld(2, C["s0"])
        p.fop(3, 0, "-", 2)
        p.ld(1, C["g"])
        p.fop(3, 3, "*", 1)
        p.fop(2, 2, "+", 3)
        p.st(C["s0"], 2)                         # lp
        p.fconst(1, 0.0)
        p.fop(1, 1, "-", 2)
        p.fop(3, 2, "MAX", 1)                    # |lp|
        p.ld(4, C["s1"])
        p.fop(5, 3, "-", 4)
        p.fconst(6, D.SB_DN)
        p.if_(3, "GT", 4, lambda: p.fconst(6, D.SB_UP))
        p.fop(5, 5, "*", 6)
        p.fop(4, 4, "+", 5)
        p.st(C["s1"], 4)                         # e
        p.fconst(1, D.SB_THR)
        p.fop(5, 4, "*", 1)                      # th
        p.ld(6, C["s4"])
        p.ifz(6, "EQ", lambda: p.if_(2, "GT", 5, fire), rearm, kind="f")
        p.ld(6, C["s3"])
        p.ld(7, C["s5"])
        p.fop(7, 7, "-", 6)
        p.ld(1, C["b"])
        p.fop(7, 7, "*", 1)
        p.fop(7, 6, "+", 7)
        p.fconst(1, 2.0)
        p.fop(7, 7, "*", 1)
        p.fconst(1, 1.0)
        p.fop(7, 7, "-", 1)
        p.fop(7, 4, "*", 7)                      # the square at e
        p.ld(2, C["s2"])
        p.fop(7, 7, "-", 2)
        p.ld(1, C["c"])
        p.fop(7, 7, "*", 1)
        p.fop(2, 2, "+", 7)
        p.st(C["s2"], 2)                         # rounded
        p.ld(1, C["p5"])
        p.fop(3, 0, "*", 1)
        p.ld(1, C["p1"])
        p.fop(2, 2, "*", 1)
        p.fop(3, 3, "+", 2)
        p.fop(3, 3, "-", 0)
        p.ld(1, C["p0"])
        p.fop(3, 3, "*", 1)
        p.fop(3, 0, "+", 3)
        p.stpost(1, 3)
    hw(p, D.BLOCK, one)


def ring(p: Prog) -> None:
    """RING (ref.Ref.ring_mod); p1 FREQ, p2 SHPE, p3 AM, p4 LEV; s0 the phase"""
    p.ld(0, C["p1"])
    p.fconst(1, D.LOG2_RG_SPAN)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.RG_LO * D.RG_PH_PER_HZ)
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)
    p.st(C["inc"], 0)
    p.ld(0, C["p2"])
    p.fconst(1, D.RG_SHAPE_MAX)
    p.fop(0, 0, "*", 1)
    p.fconst(1, 1.0)
    p.fop(0, 0, "+", 1)
    p.st(C["g"], 0)
    p.ld(4, C["buf"])
    p.seti(0, 4)
    if FZ_STAGED and RING_MF:                    # (I0 alone; inc is read from its word)
        _held_mf(p, RING_SYM, RD, (("ph", 0),), ns=1, auto=False)
        return
    p.seti(1, 4)
    p.ld(9, C["inc"])
    if FZ_STAGED:
        _held(p, ((8, 0),), lambda: _ring_sample(p), auto=False)
        return
    p.ld(8, C["s0"])

    def one():
        clamp_in(p)
        p.ipass(0, 8)
        FP.sine(p)
        p.iop(8, 8, "+", 9)
        p.ld(1, C["g"])
        p.fop(0, 0, "*", 1)
        p.fconst(1, -1.0)
        p.fop(0, 0, "MAX", 1)
        p.fconst(1, 1.0)
        p.fop(0, 0, "MIN", 1)
        p.fop(2, 1, "-", 0)
        p.ld(1, C["p3"])
        p.fop(2, 2, "*", 1)
        p.fop(0, 0, "+", 2)                      # the carrier
        p.ld(5, C["k"])
        p.fop(3, 5, "*", 0)
        p.ld(1, C["p4"])
        p.fop(3, 3, "*", 1)
        p.fop(3, 3, "-", 5)
        p.ld(1, C["p0"])
        p.fop(3, 3, "*", 1)
        p.fop(3, 5, "+", 3)
        p.stpost(1, 3)
    hw(p, D.BLOCK, one)
    p.st(C["s0"], 8)


def _in_held(p: Prog) -> None:
    """F0 = the next input sample (I0), held to +-IN_MAX, its clip flagged. Clobbers F1"""
    p.ldpost(0, 0)
    p.fconst(1, -D.IN_MAX)
    _clip(p, 0, "LT", 1)
    p.fop(0, 0, "MAX", 1)
    p.fconst(1, D.IN_MAX)
    _clip(p, 0, "GT", 1)
    p.fop(0, 0, "MIN", 1)


def flng(p: Prog) -> None:
    """FLNG (2026-12-12, fx-ports; ref.Ref.flng, Optimist's ifx_fl_side): p1 DPTH, p2 DLY, p3 RATE, p4 FDBK; the line is the
    instance's TAPE ring (C['rb']); s0 the phase, s1 the write place, s2 the DC blocker, s3 the delay at the last block's end
    (0: none yet). The loop: F7 d, F8 step, F9 FDBK, F10 dc, F6 MIX, R14 the write place, R15 the ring"""
    p.ld(0, C["p2"])
    p.fconst(1, D.FL_D_SPAN)
    p.fop(0, 0, "*", 1)
    p.fconst(1, D.FL_D_MIN)
    p.fop(0, 0, "+", 1)
    p.st(C["d"], 0)                              # top
    p.fop(0, 0, "-", 1)
    p.ld(1, C["p1"])
    p.fop(0, 0, "*", 1)
    p.st(C["g"], 0)                              # the sweep's span: (top - 12) DPTH
    p.ld(0, C["p3"])
    p.fconst(1, D.LOG2_FL_SPAN)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.FL_RATE_LO * D.PH_PER_HZ)
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)                                # the phase's step a block
    p.ld(8, C["s0"])
    p.iop(8, 8, "+", 0)
    p.st(C["s0"], 8)                             # ph
    p.ifz(8, "LT", lambda: (p.iconst(12, -1), p.iop(8, 12, "-", 8)))   # ph or ~ph: Optimist's triangle
    p.lsh(8, 8, -8)
    p.iconst(1, -23)
    p.float_(0, 8, 1)                            # tri, 0 .. 1 (exact)
    p.fop(0, 0, "*", 0)
    p.fconst(1, 1.0)
    p.fop(0, 1, "-", 0)
    p.ld(1, C["g"])
    p.fop(0, 1, "*", 0)
    p.ld(1, C["d"])
    p.fop(0, 1, "-", 0)                          # d1 = top - span (1 - tri^2)
    p.ld(7, C["s3"])                             # d0
    p.fconst(3, 0.0)
    p.if_(7, "EQ", 3, lambda: p.fpass(7, 0))
    p.st(C["s3"], 0)
    p.fop(8, 0, "-", 7)
    p.fconst(1, 1 / D.BLOCK)
    p.fop(8, 8, "*", 1)                          # step
    p.ld(0, C["p4"])
    p.fconst(1, D.FL_FB_MAX)
    p.fop(9, 0, "*", 1)                          # FDBK
    p.ld(10, C["s2"])
    p.ld(6, C["p0"])
    p.ld(14, C["s1"])
    p.ld(15, C["rb"])
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)

    def ring_at(r):                              # I4 = the ring's word R{r} (masked here)
        p.iconst(12, D.TP_RING - 1)
        p.iop(r, r, "AND", 12)
        p.lsh(r, r, 2)
        p.iop(r, 15, "+", r)
        p.seti(4, r)

    def one():
        _in_held(p)                              # x
        p.iconst(12, 1)
        p.iop(14, 12, "+", 14)
        p.iconst(12, D.TP_RING - 1)
        p.iop(14, 14, "AND", 12)                 # wp
        p.fop(7, 7, "+", 8)                      # d
        p.trunc(5, 7)                            # i
        p.iconst(1, 0)
        p.float_(1, 5, 1)
        p.fop(4, 7, "-", 1)                      # fr
        p.iop(2, 14, "-", 5)
        p.iconst(12, 1)
        p.iop(3, 2, "-", 12)
        ring_at(2)
        p.ldi(2, 0, 4)                           # y0
        ring_at(3)
        p.ldi(3, 0, 4)                           # y1
        p.fop(3, 3, "-", 2)
        p.fop(3, 3, "*", 4)
        p.fop(2, 2, "+", 3)                      # v
        p.fop(3, 2, "*", 9)
        p.fop(3, 0, "+", 3)                      # x + FDBK v
        p.lsh(5, 14, 2)
        p.iop(5, 15, "+", 5)
        p.seti(4, 5)
        p.sti(0, 4, 3)                           # into the line
        p.fconst(1, 0.5)
        p.fop(2, 2, "*", 1)                      # v / 2
        p.fop(3, 2, "-", 10)
        p.fconst(4, D.FL_DC_K)
        p.fop(3, 3, "*", 4)
        p.fop(10, 10, "+", 3)                    # dc
        p.fop(3, 0, "*", 1)
        p.fop(3, 3, "+", 2)
        p.fop(3, 3, "-", 10)                     # wet = x / 2 + v / 2 - dc
        p.fop(3, 3, "-", 0)
        p.fop(3, 3, "*", 6)
        p.fop(3, 0, "+", 3)
        p.stpost(1, 3)
    p.loop_r(11, D.BLOCK, one)
    p.st(C["s1"], 14)
    p.st(C["s2"], 10)


def filt(p: Prog) -> None:
    """FILT (2026-12-12, fx-ports; ref.Ref.filt, Optimist's DJ filter tflt_block / tflt_run): v = K1 - 64 (the record's
    word, an integer), p2 RESO; s0 ic1, s1 ic2, s2 the cutoff index, s3 the side (-1 LP, 0 off, 1 HP). Off: the buffer
    is left as it is (the dry, bit for bit)"""
    p.ld(2, C["rec"])
    p.seti(4, 2)
    p.ldi(8, 2, 4)
    p.iconst(12, 64)
    p.iop(8, 8, "-", 12)                         # v
    p.ld(14, C["s3"])                            # the side

    def to_lp():                                 # from open, the state cleared, ic2 the block's first input (the seed)
        p.fconst(14, -1.0)
        p.fconst(0, 127.0)
        p.st(C["s2"], 0)
        p.fconst(0, 0.0)
        p.st(C["s0"], 0)
        p.ld(2, C["buf"])
        p.seti(4, 2)
        p.ldi(0, 0, 4)
        p.fconst(1, -D.IN_MAX)
        p.fop(0, 0, "MAX", 1)
        p.fconst(1, D.IN_MAX)
        p.fop(0, 0, "MIN", 1)
        p.st(C["s1"], 0)

    def to_hp():
        p.fconst(14, 1.0)
        p.fconst(0, 0.0)
        p.st(C["s2"], 0)
        p.st(C["s0"], 0)
        p.st(C["s1"], 0)
    p.fconst(1, 0.0)
    p.ifz(8, "LT", lambda: p.if_(14, "GE", 1, to_lp))
    p.fconst(1, 0.0)
    p.ifz(8, "GT", lambda: p.if_(14, "LE", 1, to_hp))
    p.st(C["s3"], 14)

    def on():
        p.iconst(1, 0)
        p.float_(2, 8, 1)
        p.fconst(1, D.FT_IDX_K)
        p.fop(2, 2, "*", 1)                      # to
        p.fconst(1, 0.0)
        p.if_(14, "LT", 1, lambda: (p.fconst(1, 127.0), p.fop(2, 2, "+", 1)))
        p.ld(3, C["s2"])                         # the index
        p.fop(4, 2, "-", 3)
        p.fconst(1, -D.FT_GLIDE)
        p.fop(5, 4, "MAX", 1)
        p.fconst(1, D.FT_GLIDE)
        p.fop(5, 5, "MIN", 1)                    # the glide's step
        p.if_(5, "EQ", 4, lambda: p.fpass(3, 2), lambda: p.fop(3, 3, "+", 5))
        p.st(C["s2"], 3)
        p.iconst(9, 1)

        def off():                               # fully open again: off (this block the dry)
            p.fconst(14, 0.0)
            p.st(C["s3"], 14)
            p.iconst(9, 0)
        p.ifz(8, "EQ", lambda: p.if_(3, "EQ", 2, off))
        p.ifz(9, "NE", lambda: _filt_run(p))
    p.ifz(14, "NE", on, kind="f")


def _filt_run(p: Prog) -> None:
    """FILT's coefficients at the index C['s2'] (g = tan(pi fc / FS) as sine / cosine), then the TPT SVF over the block.
    F14 the side. The loop: F7 ic1, F8 ic2, F9 a1, F10 a2, F6 a3, F13 x's share of out - x, F15 MIX"""
    p.ld(0, C["s2"])
    p.fconst(1, D.FT_IDX_LOG2)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, D.FT_CUT_LO * D.FT_PH_PER_HZ)
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)                                # pi fc / FS, a phase of 2^32
    p.st(C["inc"], 0)
    FP.sine(p)
    p.st(C["g"], 0)
    p.ld(8, C["inc"])
    p.iconst(9, 1 << 30)
    p.iop(0, 8, "+", 9)
    FP.sine(p)
    FP.recip(p)
    p.ld(1, C["g"])
    p.fop(5, 1, "*", 0)                          # g
    p.ld(0, C["p2"])
    p.fconst(1, D.FT_RESO_SPAN)
    p.fop(0, 0, "*", 1)
    p.fconst(1, D.FT_RESO_LO)
    p.fop(0, 0, "+", 1)
    p.fconst(1, D.FT_RESO_K)
    p.fop(0, 0, "*", 1)
    p.fconst(1, 2.0)
    p.fop(0, 1, "-", 0)                          # k
    p.fop(0, 5, "+", 0)
    p.fop(0, 0, "*", 5)
    p.fconst(1, 1.0)
    p.fop(0, 0, "+", 1)
    FP.recip(p)
    p.fpass(9, 0)                                # a1
    p.fop(10, 5, "*", 9)                         # a2
    p.fop(6, 5, "*", 10)                         # a3
    p.fconst(13, 0.0)
    p.fconst(1, 0.0)
    p.if_(14, "LT", 1, lambda: p.fconst(13, -1.0))   # out - x = x hm - v2 side (LP v2 - x, HP -v2)
    p.ld(7, C["s0"])
    p.ld(8, C["s1"])
    p.ld(15, C["p0"])
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)

    def one():
        _in_held(p)
        p.fop(3, 0, "-", 8)                      # v3
        p.fop(2, 9, "*", 7)
        p.fop(4, 10, "*", 3)
        p.fop(2, 2, "+", 4)                      # v1
        p.fop(4, 10, "*", 7)
        p.fop(5, 6, "*", 3)
        p.fop(4, 4, "+", 5)
        p.fop(4, 8, "+", 4)                      # v2
        p.fop(5, 2, "+", 2)
        p.fop(7, 5, "-", 7)                      # ic1
        p.fop(5, 4, "+", 4)
        p.fop(8, 5, "-", 8)                      # ic2
        p.fop(3, 0, "*", 13)
        p.fop(5, 4, "*", 14)
        p.fop(3, 3, "-", 5)
        p.fop(3, 3, "*", 15)
        p.fop(3, 0, "+", 3)
        p.stpost(1, 3)
    p.loop_r(11, D.BLOCK, one)
    p.st(C["s0"], 7)
    p.st(C["s1"], 8)


def gater(p: Prog) -> None:
    """GATER (ref.Ref.gater); p1 DPTH, p2 PATN, p3 RATE, p4 SHPE, p5 SWNG; s0 the phase (Q28 a step),
    s1 the closure, s2 the clock word last seen (design.CLK)"""
    p.ld(0, D.TEMPO)
    p.iconst(12, 0xFFFF)
    p.iop(0, 0, "AND", 12)
    p.ifz(0, "EQ", lambda: p.iconst(0, 120 * 120))
    p.iconst(1, 0)
    p.float_(0, 0, 1)
    p.fconst(1, D.TICKS_PER_BPM120)
    p.fop(0, 0, "*", 1)                          # ticks a block
    p.ld(1, C["p3"])
    p.fconst(2, float(len(D.GT_RATE)))
    p.fop(1, 1, "*", 2)
    p.trunc(1, 1)
    p.iconst(2, len(D.GT_RATE) - 1)
    p.iop(1, 1, "MIN", 2)
    p.lsh(1, 1, 2)
    p.iconst(12, RATE_TAB)
    p.iop(2, 12, "+", 1)
    p.seti(4, 2)
    p.ldi(1, 0, 4)
    p.st(C["inv"], 1)                            # 1 / the step's ticks
    p.fop(0, 0, "*", 1)
    p.fconst(1, 2.0 ** 23)
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)
    p.st(C["inc"], 0)                            # a sample's step, Q28
    p.iconst(1, -27)
    p.float_(2, 0, 1)
    p.st(C["sl"], 2)
    p.ld(0, C["p4"])
    p.fconst(1, 1.0)
    p.fop(0, 1, "-", 0)
    p.fconst(1, D.GT_SHAPE_OCT)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.ld(1, C["sl"])
    p.fop(0, 1, "*", 0)
    p.fconst(1, D.GT_SMIN)
    p.fop(0, 0, "MAX", 1)
    p.fconst(1, D.GT_SMAX)
    p.fop(0, 0, "MIN", 1)
    p.st(C["sl"], 0)
    p.fconst(1, 0.0)
    p.fop(1, 1, "-", 0)
    p.st(C["nsl"], 1)
    p.ld(0, C["p2"])
    p.fconst(1, 16.0)
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)
    p.iconst(1, 15)
    p.iop(0, 0, "MIN", 1)
    p.lsh(0, 0, 2)
    p.iconst(12, PAT_TAB)
    p.iop(2, 12, "+", 0)
    p.seti(4, 2)
    p.ldi(13, 0, 4)                              # the pattern
    p.lsh(1, 13, -1)
    p.lsh(2, 13, 15)
    p.iop(1, 1, "OR", 2)
    p.iconst(12, 0xFFFF)
    p.iop(14, 1, "AND", 12)                      # bit k: step k + 1 is open
    p.ld(0, C["p5"])
    p.fconst(1, D.GT_SWING_MAX)
    p.fop(0, 0, "*", 1)
    p.fconst(1, 1.0)
    p.fop(0, 0, "+", 1)
    p.fconst(1, float(D.GT_STEP))
    p.fop(0, 0, "*", 1)
    p.trunc(0, 0)
    p.st(C["b1"], 0)                             # a pair's first step (the swing)
    p.lsh(1, 0, -1)
    p.st(C["h0"], 1)
    p.iconst(12, D.GT_STEP)
    p.iop(1, 12, "+", 1)
    p.st(C["h1"], 1)
    p.ld(8, C["s0"])

    def snap():                                  # the clock word: the sequencer's place, to the phase
        p.iconst(12, 0xFFF)
        p.iop(1, 0, "AND", 12)
        p.iconst(2, 0)
        p.float_(1, 1, 2)
        p.ld(2, C["inv"])
        p.fop(1, 1, "*", 2)
        p.trunc(3, 1)
        p.iconst(4, 0)
        p.float_(4, 3, 4)
        p.fop(1, 1, "-", 4)
        p.fconst(4, float(D.GT_STEP))
        p.fop(1, 1, "*", 4)
        p.trunc(1, 1)
        p.lsh(12, 3, 28)
        p.iop(3, 12, "+", 1)                     # the target
        p.fconst(4, D.GT_TOL_TICKS * float(D.GT_STEP))
        p.fop(2, 2, "*", 4)
        p.trunc(2, 2)                            # the tolerance
        p.iop(4, 8, "-", 3)
        p.iconst(5, 0)
        p.iop(6, 5, "-", 2)

        def take():
            p.ipass(8, 3)
        p.if_(4, "GT", 2, take, lambda: p.if_(4, "LT", 6, take, kind="i"), kind="i")

    def seen():
        p.st(C["s2"], 0)
        p.ifz(0, "LT", snap)
    p.ld(0, D.CLK)
    p.ld(1, C["s2"])
    p.if_(0, "NE", 1, seen, kind="i")
    p.ld(5, C["s1"])
    p.ld(9, C["inc"])
    p.ld(4, C["buf"])
    p.seti(0, 4)
    p.seti(1, 4)
    if FZ_STAGED:
        p.iconst(4, FZ_TAB)
        p.seti(2, 4)
        p.iconst(4, C[_FZ_I3])
        p.seti(3, 4)
        p.loop_r(11, D.BLOCK, lambda: _gater_sample(p), one=11)
        p.st(C["s0"], 8)
        p.st(C["s1"], 5)
        return

    def one():
        clamp_in(p)
        p.iconst(12, D.GT_PAIR - 1)
        p.iop(1, 8, "AND", 12)                   # q
        p.lsh(2, 8, -28)
        p.iconst(12, 14)
        p.iop(2, 2, "AND", 12)                   # k
        p.ld(3, C["b1"])

        def first():
            p.ld(6, C["h0"])
            p.ipass(7, 3)

        def second():
            p.iconst(12, 1)
            p.iop(2, 12, "+", 2)
            p.ld(6, C["h1"])
            p.iconst(7, D.GT_PAIR)
        p.if_(1, "LT", 3, first, second, kind="i")
        p.iconst(3, 1)
        p.float_(3, 3, 2)
        p.trunc(3, 3)                            # 1 << k
        p.iop(4, 14, "AND", 3)
        p.ifz(4, "EQ", lambda: p.ipass(6, 7))    # the next step closed: open to this one's end
        p.ld(4, C["p1"])
        p.iop(10, 13, "AND", 3)
        p.ifz(10, "NE", lambda: p.if_(1, "LT", 6, lambda: p.fconst(4, 0.0), kind="i"))
        p.fop(4, 4, "-", 5)
        p.ld(1, C["sl"])
        p.fop(4, 4, "MIN", 1)
        p.ld(1, C["nsl"])
        p.fop(4, 4, "MAX", 1)
        p.fop(5, 5, "+", 4)                      # the closure
        p.fconst(1, 1.0)
        p.fop(1, 1, "-", 5)
        p.fop(1, 0, "*", 1)
        p.fop(1, 1, "-", 0)
        p.ld(2, C["p0"])
        p.fop(1, 1, "*", 2)
        p.fop(1, 0, "+", 1)
        p.stpost(1, 1)
        p.iop(8, 8, "+", 9)
    hw(p, D.BLOCK, one)
    p.st(C["s0"], 8)
    p.st(C["s1"], 5)


def hw(p: Prog, n: int | None, body, cnt: int = 11) -> None:
    """(2026-12-26, abcfast) BODY N times in a hardware loop (Prog.loop_hw, the firmware's own form: no counter, no jump;
    the DN2 pays no branch an iteration), its count in R11 (the loops' counter here; loop_r's). BODY straight-line. Only in
    inserts.asm (prefix "in": reached by a JUMP in the voice chain's hand-on, as a2f.asm and FILTER 2, which loop the same
    way); the shared helpers emitted into another pass (the post pass, inside stock's FX sends call, whose LCNTR use is not
    known) keep loop_r there (ONE R11 itself: a BODY may keep R12 across its runs, as the unpack's mask; the model's
    Prog runs either the same). N None: the count is in R<CNT> already (not 0); after a hardware loop R<CNT> keeps it,
    after loop_r it is 0: no caller reads it after the loop. The units of the swaps (prefix "in" too) loop this way from
    2026-12-26 (abcfast, C): their sample loops' msched bodies are straight-line"""
    if p.prefix == "in":
        p.loop_hw(n, body, cnt=cnt)
    else:
        p.loop_r(cnt, n, body, one=cnt)


def track(p: Prog) -> None:
    """voice slot C['t']: the track it plays (design.ROUTE), that track's bytes, then its insert. 2026-12-26 (abcfast): the
    track is looked up at the slot's first record only (C['tr'] holds it for the other three: nothing in the walk writes
    it), about 13 instructions a record fewer"""
    def first():
        p.ld(0, C["t"])
        p.lsh(1, 0, -1)
        p.lsh(1, 1, 2)
        p.iconst(12, D.ROUTE)
        p.iop(2, 12, "+", 1)
        p.seti(4, 2)
        p.ldi(3, 0, 4)                           # the slot pair's word: even slot low half, odd high
        p.iconst(12, 1)
        p.iop(1, 0, "AND", 12)
        p.ifz(1, "NE", lambda: p.lsh(3, 3, -16))
        p.iconst(12, 0xFFFF)
        p.iop(3, 3, "AND", 12)
        p.st(C["tr"], 3)
        block_in(p)                              # (2026-11-29, swap-fast) the slot's first record: its block (paragain)
    p.ld(1, C["j"])
    p.ifz(1, "EQ", first)
    record(p, C)
    para_off(p, C)

    def run():                                   # its state at STATE + 32 i, its ring, the voice's buffer
        p.ld(0, C["i"])
        p.lsh(1, 0, 5)
        p.iconst(12, STATE)
        p.iop(2, 12, "+", 1)
        p.st(C["sa"], 2)
        if D.TAPE in D.BUILT:
            p.lsh(1, 0, 11)                      # 2 KB a voice slot and insert slot
            p.iconst(12, D.TP_RING_DDR)
            p.iop(1, 12, "+", 1)
            p.st(C["rb"], 1)
        p.ld(0, C["t"])
        p.lsh(1, 0, 2)
        p.iconst(12, D.BUFFERS)
        p.iop(2, 12, "+", 1)
        p.seti(4, 2)
        p.ldi(3, 0, 4)
        p.st(C["buf"], 3)                        # (2026-12-26: in place, no LBUF copy)
        call_one(p, lambda: p.jump("", ONE))
    _is_built(p, run, lambda: forget(p))         # (2026-11-14) not run: it starts fresh when it runs again


ONE = "wr_in_one"                                # one's label (design.INS_ONE_SW)
MASK_TOP = 30                                    # (2026-12-12, fx-ports: 15 until FILT, type 16) the types' masks: bit min(type,
                                                 # 30) (2^30 as FLOAT 1 BY 30 truncates exactly; 2^31 would not), never a type


def call_one(p: Prog, go) -> None:
    """one(): run mode runs it here; emit mode puts the return address - 1 in C['ret'] and GO() jumps to
    it (one calls the leaf subroutines, so it cannot be one itself). Clobbers what one does"""
    if p.run:
        one(p)
        return
    ret = p.label("oret")
    p.ret_addr(12, ret)
    p.st(C["ret"], 12)
    go()
    p.place(ret)


def in_types(p: Prog, d: int, s: int, w: int, types) -> None:
    """Rd nonzero when Rs (a type) is one of TYPES: bit min(Rs, MASK_TOP) of their mask. Clobbers Rw, R12"""
    assert max(types) < MASK_TOP
    p.iconst(12, MASK_TOP)
    p.iop(w, s, "MIN", 12)
    p.iconst(d, 1)
    p.float_(d, d, w)
    p.trunc(d, d)
    p.iconst(12, sum(1 << t for t in types))
    p.iop(d, d, "AND", 12)


def para_off(p: Prog, C: dict) -> None:
    """2026-11-15 (main: "inserts running on members' silent slots can cost more than PARA saves"): voice slot C['t']
    playing as a PARA chord's MEMBER or DROPPED (dnfw.engines.analog2.para ROLE, set this block by PERC's prepass,
    which runs before this pass) writes silence; its chord plays on its LEADER, whose inserts run on the chord. So
    its inserts play as OFF (C['sel'] = 0): no cost, and they forget (start fresh when the slot plays again). A
    slot with no role (no chord, PARA off, every other engine) is untouched, bit for bit. Clobbers R0, R1, R12, I4"""
    p.ld(0, C["t"])
    p.lsh(1, 0, 2)
    p.iconst(12, PARA.ROLE)
    p.iop(1, 12, "+", 1)
    p.seti(4, 1)
    p.ldi(0, 0, 4)
    p.lsh(0, 0, 31 - PARA.ROLE_SHIFT)            # MEMBER 1, DROPPED 3: the role's low bit; LEADER 2 and none 0: clear
    p.lsh(0, 0, -31)                             # (that bit alone: to bit 31, then down to bit 0)

    def off():
        p.iconst(1, 0)
        p.st(C["sel"], 1)
    p.ifz(0, "NE", off)


assert PARA.MEMBER & 1 and PARA.DROPPED & 1 and not PARA.LEADER & 1


def _or_buf(p: Prog) -> None:
    """R3 = the OR of the 32 words at C['buf'] (0: all +0.0), R4 their AND (R3 = R4 = 0x80000000: all -0.0). Clobbers
    R1, R2, R11, I0"""
    p.ld(2, C["buf"])
    p.seti(0, 2)
    p.iconst(3, 0)
    p.iconst(4, -1)
    p.ldpost(1, 0)                               # (2026-12-26, abcfast) word 0; then each load rides on a compute

    def two(last: bool = False):                 # R1 holds word 2k: OR, AND it and word 2k + 1 (R2)
        p.iop(3, 3, "OR", 1)
        p.ldpost(2, 0)
        p.iop(4, 4, "AND", 1)
        p.iop(3, 3, "OR", 2)
        if not last:
            p.ldpost(1, 0)                       # word 2k + 2 (none after the last pair: no read past the block)
        p.iop(4, 4, "AND", 2)
    hw(p, D.BLOCK // 2 - 1, two)
    two(True)


def _zero_class(p: Prog) -> None:
    """R3 = the input's zero class from _or_buf's R3, R4: 0 all +0.0, 0x80000000 all -0.0, 1 anything else (not
    quiet). Clobbers R12"""
    p.iconst(12, 0x80000000)

    def neg():
        p.iconst(3, 1)
        p.if_(4, "EQ", 12, lambda: p.iconst(3, 0x80000000), kind="i")
    p.ifz(3, "NE", lambda: p.if_(3, "EQ", 12, neg, lambda: p.iconst(3, 1), kind="i"))


def quiet(p: Prog, gated) -> None:
    """2026-11-12 (main; opt-host's measure: a per-voice insert runs on every slot its track owns, sounding or not):
    GATED() (the insert, its gate and smoothing) unless the input is all +0.0 or all -0.0 and the instance's quiet
    mark (C['qa']) is the change word + 1 with that sign in bit 31: then its last run had the same input and left
    all +0.0 output, its state and AUTO words as they were, under the same records, so running it again would give
    the same: the skip writes the +0.0s, bit-identical. (The runner's silent slots hold -0.0s, not +0.0s.) Clobbers
    R0-R4, R11, R12, I0, I4 (and GATED's)"""
    _or_buf(p)
    _zero_class(p)
    p.st(C["zin"], 3)
    p.ld(0, TABLE + 4 * D.RECORDS * D.FIELDS)    # the change word + 1, the sign in bit 31
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.iop(0, 0, "OR", 3)
    p.ld(2, C["qa"])
    p.seti(4, 2)
    p.ldi(1, 0, 4)
    p.iconst(2, 0)                               # 1: skip

    def marked():
        p.if_(1, "EQ", 0, lambda: p.iconst(2, 1), kind="i")
    p.iconst(12, 1)
    p.if_(3, "NE", 12, marked, kind="i")

    def skip():                                  # what the run gave: +0.0s
        p.ld(2, C["buf"])
        p.seti(0, 2)
        p.iconst(1, 0)
        hw(p, D.BLOCK // 2, lambda: (p.stpost(0, 1), p.stpost(0, 1)))
    p.ifz(2, "EQ", gated, skip)


def quiet_mark(p: Prog) -> None:
    """after a run: the quiet mark = the change word + 1, the input's sign in bit 31, when the input was all +0.0 or all
    -0.0 (C['zin'] 0 or 0x80000000), the gate ran it (status 0), the output is all +0.0, and the state words
    (C['s0'..'s5'] against the stored) and AUTO's powers are as they were; else 0. Clobbers R0-R4, R8, R9, R11, R12, I0,
    I4"""
    p.iconst(8, 0)                               # the mark

    def check():
        _or_buf(p)
        p.iconst(9, 1)                           # all as they were

        def same():
            for stored, kept, n in (("sa", "s0", D.STATE_WORDS - 2), ("aa", "ap0", 2)):
                p.ld(2, C[stored])
                p.seti(4, 2)
                p.iconst(2, C[kept])
                p.seti(0, 2)

                def one():
                    p.ldpost(0, 4)
                    p.ldpost(1, 0)
                    p.if_(0, "NE", 1, lambda: p.iconst(9, 0), kind="i")
                p.loop_r(11, n, one)

            def mark():
                p.ld(8, TABLE + 4 * D.RECORDS * D.FIELDS)
                p.iconst(12, 1)
                p.iop(8, 8, "+", 12)
                p.ld(0, C["zin"])
                p.iop(8, 8, "OR", 0)
            p.ifz(9, "NE", mark)
        p.ifz(3, "EQ", same)
    p.ld(0, C["zin"])                            # 0 or 0x80000000, and status 0
    p.iconst(12, 0x7FFFFFFF)
    p.iop(0, 0, "AND", 12)
    p.ld(1, C["ist"])
    p.iop(0, 0, "OR", 1)
    p.ifz(0, "EQ", check)
    p.ld(2, C["qa"])
    p.seti(4, 2)
    p.sti(0, 4, 8)


def auto_addr(p: Prog) -> None:
    """C['aa'] = the aux words (design.AUX_WORDS) for the state at R2 (C['sa'], STATE + 32 i) at AUTO_L2 + 16 i; C['qa']
    its quiet mark, QUIET_L2 + 4 i. Keeps R2 (2026-11-28: a moved slot 2's, after them, gone)"""
    p.lsh(1, 2, -5)
    p.iconst(12, D.RECORDS - 1)
    p.iop(1, 1, "AND", 12)
    p.lsh(1, 1, 4)
    p.iconst(12, D.AUTO_L2)
    p.iop(8, 12, "+", 1)
    p.st(C["aa"], 8)
    p.lsh(1, 1, -2)                              # the quiet mark (design.QUIET_L2): 4 i
    p.iconst(12, D.QUIET_L2)
    p.iop(1, 12, "+", 1)
    p.st(C["qa"], 1)


def dry_ends(p: Prog, buf_at: int | None = None, d0_at: int | None = None, d31_at: int | None = None) -> None:
    """the first and last samples of the buffer (address at BUF_AT) before the insert, to D0_AT and D31_AT (smooth's;
    the pre pass's words by default). Clobbers R0-R2, I0"""
    p.ld(2, C["buf"] if buf_at is None else buf_at)
    p.seti(0, 2)
    p.ldi(0, 0, 0)
    p.st(C["d0"] if d0_at is None else d0_at, 0)
    p.ldi(1, D.BLOCK - 1, 0)
    p.st(C["d31"] if d31_at is None else d31_at, 1)


def smooth(p: Prog, aa_at: int | None = None, ist_at: int | None = None, buf_at: int | None = None,
           d0_at: int | None = None, d31_at: int | None = None, diff: int = 3) -> None:
    """2026-11-12 (perc.guard.ins_gate): no step where an instance goes out or comes back. Its aux word DIFF holds
    the last block's wet - dry at its last sample; the block it goes out (status 2), the dry gets that difference,
    fading to 0 over the block; the block it comes back (1), the wet gets dry - wet at its first sample, fading
    likewise. Every block it runs (0, 1), word DIFF = its last wet - the dry's; out (2, 3), 0. The buffer's address
    is at BUF_AT, the status at IST_AT, the dry's ends at D0_AT, D31_AT, the aux words' address at AA_AT (the pre
    pass's words by default; ramp reads the buffer's address at BUF_AT too). Clobbers R0-R3, R11, R12, I0, I1, I4"""
    aa_at = C["aa"] if aa_at is None else aa_at
    buf_at = C["buf"] if buf_at is None else buf_at
    p.ld(2, aa_at)
    p.seti(4, 2)
    p.ld(3, C["ist"] if ist_at is None else ist_at)
    p.iconst(1, 2)

    def left_out():
        def went():
            p.ldi(0, diff, 4)
            ramp(p, buf_at)
        p.iconst(1, 2)
        p.if_(3, "EQ", 1, went, kind="i")
        p.fconst(0, 0.0)
        p.ld(2, aa_at)
        p.seti(4, 2)
        p.sti(diff, 4, 0)

    def ran():
        def back():
            p.ld(2, buf_at)
            p.seti(0, 2)
            p.ldi(1, 0, 0)
            p.ld(0, C["d0"] if d0_at is None else d0_at)
            p.fop(0, 0, "-", 1)
            ramp(p, buf_at)
        p.iconst(1, 1)
        p.if_(3, "EQ", 1, back, kind="i")
        p.ld(2, buf_at)
        p.seti(0, 2)
        p.ldi(0, D.BLOCK - 1, 0)
        p.ld(1, C["d31"] if d31_at is None else d31_at)
        p.fop(0, 0, "-", 1)
        p.ld(2, aa_at)
        p.seti(4, 2)
        p.sti(diff, 4, 0)
    p.if_(3, "GE", 1, left_out, ran, kind="i")


def ramp(p: Prog, buf_at: int) -> None:
    """the buffer at the address at BUF_AT + F0 x (31 - j) / 32, j = 0..31 (one copy a program, a leaf: every call
    in a program passes the same BUF_AT). Clobbers R0-R3, R11, R12, I0, I1, I12"""
    p.call("ins_ramp", lambda: _ramp(p, buf_at))


def _ramp(p: Prog, buf_at: int) -> None:
    p.fconst(1, 1.0 / D.BLOCK)
    p.fop(1, 0, "*", 1)                          # the step
    p.ld(2, buf_at)
    p.seti(0, 2)
    p.seti(1, 2)

    def one():
        p.fop(0, 0, "-", 1)
        p.ldpost(2, 0)
        p.fop(2, 2, "+", 0)
        p.stpost(1, 2)
    hw(p, D.BLOCK, one)


def one(p: Prog) -> None:
    """one insert: the record at C['rec'] (type C['sel'], a BUILT one, played by track C['tr']) over the 32
    floats at C['buf'], in place; its state the 8 words at C['sa'] (zeros when the type or the track changed
    since it last ran there), TAPE's ring at C['rb']. The pre pass runs it for each voice slot's insert; the
    bus pass for a moved slot 2 on the track's L and R (2026-11-11). 2026-12-19: a ring is cleared only when the guard
    lets its insert run, and charged in that block (design.RING_COST): 16 TAPEs refused in the block they started in had
    cleared 16 rings first, 14.5 % of the frame"""
    p.iconst(0, 0)
    p.st(C["rz"], 0)
    p.ld(2, C["sa"])
    auto_addr(p)
    p.seti(4, 2)
    p.ldi(7, D.STATE_WORDS - 1, 4)               # the last M.SEL
    p.ldi(6, D.STATE_WORDS - 2, 4)               # the last track
    p.ld(5, C["sel"])
    p.ld(8, C["tr"])

    def fresh():
        p.ld(2, C["sa"])
        p.seti(4, 2)
        p.iconst(9, 0)
        for k in range(D.STATE_WORDS - 2):
            p.sti(k, 4, 9)
        p.ld(8, C["tr"])
        p.ld(5, C["sel"])
        p.sti(D.STATE_WORDS - 2, 4, 8)
        p.sti(D.STATE_WORDS - 1, 4, 5)
        p.ld(2, C["aa"])                         # the aux words too (AUTO's powers, the gate's), and the quiet mark
        p.seti(4, 2)
        for k in range(D.AUX_WORDS):
            p.sti(k, 4, 9)
        p.ld(2, C["qa"])
        p.seti(4, 2)
        p.sti(0, 4, 9)

        if D.TAPE in D.BUILT:                    # dnfw.builder: no ring without TAPE
            p.iconst(0, 1)                       # (its type is looked at once, with the guard's bound below)
            p.st(C["rz"], 0)
    p.iconst(9, 0)

    def differs():
        p.iconst(9, 1)
    p.if_(7, "NE", 5, differs, kind="i")
    p.if_(6, "NE", 8, differs, kind="i")
    p.ifz(9, "NE", fresh)
    p.ld(2, C["sa"])
    p.seti(4, 2)
    for k in range(D.STATE_WORDS):
        p.ldi(8, k, 4)
        p.st(C[f"s{k}"], 8)
    values(p, C)
    rect_values(p)
    fzd = D.FUZZ in D.BUILT or D.DIST in D.BUILT or D.RECT in D.BUILT

    def restart():                               # (2026-11-14) back after the guard held it out: from silence
        p.iconst(0, 0)                           # (its state words; a TAPE's or FLNG's ring by C['rz'], run())
        p.iconst(1, C["s0"])
        p.seti(4, 1)
        p.loop_r(11, D.STATE_WORDS - 2, lambda: p.stpost(4, 0))

    def run():
        p.ld(0, C["ist"])
        p.iconst(1, 1)
        p.if_(0, "EQ", 1, restart, kind="i")
        if D.TAPE in D.BUILT:                    # its ring, which another track's sound may be in
            p.ld(0, C["rz"])
            p.ifz(0, "NE", lambda: p.call("tp0", lambda: tape_ring0(p)))
        if fzd:                                  # FUZZ and DIST set it: their shared loop, emitted once, runs after
            p.iconst(0, 0)
            p.st(C["fz"], 0)
        _by_type(p, [(typ, _as_genie(typ, fn)) for typ, fn in ((D.FUZZ, fuzz), (D.TAPE, tape), (D.FOLD, fold),
                                                                (D.HARM, harm), (D.SUB, sub), (D.DIST, dist),
                                                                (D.GATER, gater), (D.RING, ring))
                     if typ in D.BUILT]          # dnfw.builder: only the inserts this build runs
                    + [(typ, fn) for typ, fn in ((D.RECT, _rect_run), (D.FLNG, _flng_genie), (D.FILT, _filt_genie))
                       if typ in D.BUILT])
        if fzd:
            p.ld(0, C["fz"])
            p.ifz(0, "NE", lambda: fz_loop(p))

    fresh = any(t in D.BUILT for t in FRESH_TYPES)

    def gated():
        dry_ends(p)
        p.ld(5, C["sel"])                        # the type's bound (COST_TAB)
        p.lsh(1, 5, 2)
        p.iconst(12, COST_TAB)
        p.iop(1, 12, "+", 1)
        p.seti(4, 1)
        p.ldi(1, 0, 4)
        p.ld(2, C["aa"])                         # (AUTO's powers as they were, quiet_mark: read below)
        p.seti(4, 2)
        if D.TAPE in D.BUILT:                    # (2026-12-19) a ring to clear: charged in the block it is cleared in

            def ring_cost():
                p.iconst(12, D.RING_COST)
                p.iop(1, 12, "+", 1)

            def starts():                        # it starts, or (the last block of its hold, guard.ins_gate) comes back if it fits
                p.iconst(0, 0)
                for typ in (D.TAPE, D.FLNG):     # (2026-12-12) FLNG's line: the instance's TAPE ring
                    if typ in D.BUILT:
                        p.iconst(6, typ)
                        p.if_(5, "EQ", 6, lambda: p.iconst(0, 1), kind="i")
                p.st(C["rz"], 0)
                p.ifz(0, "NE", ring_cost)
            p.ld(0, C["rz"])
            p.ldi(3, 2, 4)                       # the out count
            p.iconst(12, 1)
            p.if_(3, "EQ", 12, lambda: p.iconst(0, 1), kind="i")
            p.ifz(0, "NE", starts)
        else:
            assert D.FLNG not in D.BUILT         # (its line is TAPE's ring)
        p.st(C["icost"], 1)
        if fresh:                                # (2026-12-07, fix5auto) a fresh block runs the type twice: twice its bound
            fresh_np(p)                          # (leaves I4 as it is)
        for k in range(2):
            p.ldi(1, k, 4)
            p.st(C[f"ap{k}"], 1)
        G.ins_gate(p, C["icost"], C["aa"], C["ist"], (lambda: passes(p, run)) if fresh else run, typ_at=C["sel"])
        smooth(p)
        quiet_mark(p)
    quiet(p, gated)
    from ..perc import program as PP             # 2026-11-20 (clip-inner): a clip of this insert: its track's
    PP.clip_note_track(p, C["tr"])
    p.ld(2, C["sa"])
    p.seti(4, 2)
    for k in range(D.STATE_WORDS - 2):
        p.ld(8, C[f"s{k}"])
        p.sti(k, 4, 8)


def _as_genie(typ: int, fn):
    """(2.0 stage 4, plugins.md 10.4) a voice insert's run: FN in the base, or (design.GENIE) its unit's through genie_call"""
    return lambda p: genie_call(p, typ, "run", lambda: fn(p))


def _rect_run(p: Prog) -> None:
    """RECT's run: DIST's block values (its fields moved by rect_values), a genie (2.0 stage 3: design.GENIE)"""
    genie_call(p, D.RECT, "run", lambda: dist(p))


def _flng_genie(p: Prog) -> None:
    """(item 6) FLNG's run, a genie: flng in its unit (its line still the instance's TAPE ring, cleared by the base's fresh
    and restart paths)"""
    genie_call(p, D.FLNG, "run", lambda: flng(p))


def _filt_genie(p: Prog) -> None:
    """(item 6) FILT's run, a genie: filt in its unit (its leaf calls exp2, sine, recip through the base's ABI table)"""
    genie_call(p, D.FILT, "run", lambda: filt(p))


def rect_values(p: Prog) -> None:
    """(2026-12-12, fx-ports) C['rc'] = 1.0 (FUZZ's and DIST's loop: u itself); RECT (ref.Ref.rect): c = 1 - 2 p1 there, and
    its fields moved to DIST's places (p1 DRIV, p2 TONE, p3 BIAS 0), once before the passes (a fresh block runs the type
    twice on the same values). Clobbers R0, R1, R5, R6"""
    p.fconst(0, 1.0)
    p.st(C["rc"], 0)
    if D.RECT not in D.BUILT:
        return

    def rect():
        p.ld(0, C["p1"])
        p.fconst(1, D.RC_K)
        p.fop(0, 0, "*", 1)
        p.fconst(1, 1.0)
        p.fop(0, 1, "-", 0)
        p.st(C["rc"], 0)
        p.ld(0, C["p2"])
        p.st(C["p1"], 0)
        p.ld(0, C["p3"])
        p.st(C["p2"], 0)
        p.fconst(0, 0.0)
        p.st(C["p3"], 0)
    p.ld(5, C["sel"])
    p.iconst(6, D.RECT)
    p.if_(5, "EQ", 6, lambda: genie_call(p, D.RECT, "values", rect), kind="i")


def genie_call(p: Prog, typ: int, step: str, body) -> None:
    """(2.0 stage 3) insert type TYP's STEP: BODY in the base when TYP is not a genie (design.GENIE); a genie's: run mode
    runs BODY here (the model: the unit is BODY's code), emit mode puts the return address - 1 in C['gl'] and jumps to
    TYP's genie table entry (a 48-bit JUMP to wr_in_gnone until the loader patches it to the unit's entry), and emits BODY
    into the genie's unit (its own span, dnfw.waverider.loader: resolved at its place in DDR's VISA window), ending with
    the return through C['gl'] (as one() returns through C['ret']). No hardware CALL or RTS: the chain keeps off the PC
    stack (test_inserts_hand_on_to_ping_and_write_only_saved_registers). BODY's leaf calls go to the base's copies
    (absolute, resolved with the unit); it takes nothing from the registers but the I-register biases it is emitted
    under, as BODY in the base did. Clobbers R12 and I12 besides what BODY does"""
    if typ not in D.GENIE:
        body()
        return
    if p.run:
        body()
        return
    from ..waverider import loader as LD
    name = D.NAMES[typ]
    entry = LD.ins_entry_label(name, step)
    assert entry not in _EMITTED, f"{entry}: emitted twice"
    _EMITTED.add(entry)
    ret = p.label("gret")
    p.ret_addr(12, ret)
    p.st(C["gl"], 12, f"{name} {step}: the genie's return")
    p.jump("", LD.gtab_label(name, step))
    p.place(ret)
    with p.span(LD.span_name(name)), _via_abi(p):
        p.comment(f"---- {name} {step} (the genie's unit) ----")
        p.place(entry)
        if step == "run" and LD.COUNT and name in LD.COUNTED:   # (D5) the unit's run count, for the DN2 readout
            for line in LD.genie_count_lines(name):
                p.e(line)
        body()
        genie_return(p)


@contextlib.contextmanager
def _via_abi(p: Prog):
    """(2.0 stage 3 item 2) inside a genie's unit: every leaf call goes through the base's ABI table (design.ABI_DSP)"""
    def via(name: str) -> str:
        assert name in D.ABI_DSP, f"a genie's unit calls {name}, not a DSP service (design.ABI_DSP: append it)"
        return abi_label(name)
    was, p.call_via = p.call_via, via
    try:
        yield
    finally:
        p.call_via = was


def abi_label(name: str) -> str:
    return f"wr_in_abi_{name}"


def genie_return(p: Prog) -> None:
    """(2.0 stage 3) back from a genie step (its unit's end, or wr_in_gnone): to C['gl'] + 1"""
    p.ld(12, C["gl"])
    p.e("I12 = R12;")
    p.e("JUMP (M14, I12);", "back to the genie step's caller")


def genie_table(p: Prog) -> None:
    """(2.0 stage 3) the genie table at wr_in_gtab: for each genie of design.GENIE and each of its steps (loader.gtab_order), a
    48-bit JUMP to wr_in_gnone (straight back) that the loader patches into a JUMP to the unit's entry (its dispatch range)"""
    if not D.GENIE:
        return
    from ..waverider import loader as LD
    p.e("NOP;", "(never run: hwrules' BRANCH-WIN, the last subroutine's return is right before the table)")
    p.place("wr_in_gtab")
    assert LD.INS_UNITS == tuple(D.NAMES[y] for y in D.GENIE), (LD.INS_UNITS, D.GENIE)
    for name, step in LD.gtab_order():
        p.place(LD.gtab_label(name, step))
        p.jump("", "wr_in_gnone")
    # (item 2) the DSP services (design.ABI_DSP, append-only): each a 48-bit JUMP to the base's copy; "none" is the
    # silence stub below. A service no unit calls in this build still gets its entry (the table is the list, whole)
    p.place("wr_in_abi")
    for svc in D.ABI_DSP:
        p.place(abi_label(svc))
        p.jump("", "wr_in_gnone" if svc == "none" else f"wr_in_sub_{svc}")
    p.place("wr_in_gnone")                      # a genie with no lamp: nothing (its voices pass dry)
    genie_return(p)


def tape_ring0(p: Prog) -> None:
    """TAPE's ring (C['rb']) to zeros (a leaf subroutine: it starts fresh, or comes back after a hold). Clobbers
    R0, R1, R11, I1"""
    p.ld(1, C["rb"])
    p.seti(1, 1)
    p.fconst(0, 0.0)

    def eight():                                 # (2026-11-14: 8 a pass, not 16: code room for TAPE's stages)
        for _ in range(8):
            p.stpost(1, 0)
    p.loop_r(11, D.TP_RING // 8, eight)


def forget(p: Prog) -> None:
    """(2026-11-14, delay leaks: "start fresh") instance C['i'] did not run: its last M.SEL to 0, so its next run
    starts from silence. Clobbers R0-R2, R12, I4"""
    p.ld(0, C["i"])
    p.lsh(1, 0, 5)
    p.iconst(12, STATE + 4 * (D.STATE_WORDS - 1))
    p.iop(2, 12, "+", 1)
    p.seti(4, 2)
    p.iconst(0, 0)
    p.sti(0, 4, 0)


def forget_all(p: Prog, at: int) -> None:
    """every instance's last M.SEL (the word at AT + 32 k, k < 32) to 0. Clobbers R0, R1, R11, R13, I4"""
    p.iconst(1, at)
    p.iconst(0, 0)
    p.iconst(13, 4 * D.STATE_WORDS)

    def one_():
        p.seti(4, 1)
        p.sti(0, 4, 0)
        p.iop(1, 13, "+", 1)
    p.loop_r(11, D.RECORDS, one_)


def _is_built(p: Prog, run, else_=None) -> None:
    """RUN once when M.SEL (C['sel']) is a type this build runs (design.BUILT): bit min(sel, MASK_TOP) of
    the built types' mask (1 << n as FLOAT 1 BY n, TRUNC); else ELSE_"""
    assert max(D.BUILT) < MASK_TOP
    p.ld(5, C["sel"])
    p.iconst(6, MASK_TOP)
    p.iop(5, 5, "MIN", 6)
    p.iconst(7, 1)
    p.float_(7, 7, 5)
    p.trunc(7, 7)
    p.iconst(12, sum(1 << t for t in D.BUILT))
    p.iop(7, 7, "AND", 12)
    p.ifz(7, "NE", run, else_)


def _by_type(p: Prog, table) -> None:
    """the insert of C['sel'] from TABLE [(type, fn)]"""
    def pick(rest):
        if not rest:
            return
        typ, fn = rest[0]
        p.ld(5, C["sel"])
        p.iconst(6, typ)
        p.if_(5, "EQ", 6, lambda: fn(p), lambda: pick(rest[1:]), kind="i")
    pick(table)


def record(p: Prog, C: dict) -> None:
    """C['tr'] (the track voice slot C['t'] plays, past 15 none) and C['j'] (the insert slot) -> C['rec']
    the record's address in TABLE, C['sel'] its type (0 when the slot plays no track). Clobbers R0-R5, R12"""
    p.iconst(5, 0)
    p.ld(3, C["tr"])
    p.iconst(12, 15)

    def plays():
        p.ld(0, C["tr"])
        p.lsh(1, 0, 7)                           # 4 records x 32 bytes a track (2026-11-28)
        p.ld(0, C["j"])
        p.lsh(0, 0, 5)
        p.ipass(12, 1)
        p.iop(1, 12, "+", 0)
        p.iconst(12, TABLE)
        p.iop(2, 12, "+", 1)
        p.st(C["rec"], 2)
        p.seti(4, 2)
        p.ldi(3, 0, 4)
        type_of(p, 5, 3)                         # the type
    p.if_(3, "LE", 12, plays, kind="i")
    p.st(C["sel"], 5)


def type_of(p: Prog, d: int, s: int) -> None:
    """Rd = the type of field 0 in Rs (design.type_of): its nibble; a nonzero field 0 with nibble 0 is type EXT_BASE +
    (field 0 >> 4) (2026-12-12, fx-ports: FILT is field 0 = 16; the saved records and the link unchanged). D != S.
    Clobbers R12"""
    assert d != s
    p.iconst(12, (1 << D.TYPE_BITS) - 1)
    p.iop(d, s, "AND", 12)

    def ext():
        p.lsh(d, s, -D.TYPE_BITS)
        p.iconst(12, D.EXT_BASE)
        p.iop(d, 12, "+", d)
    p.ifz(d, "EQ", lambda: p.ifz(s, "NE", ext))


def values(p: Prog, C: dict) -> None:
    """MIX, K1..K6 of the record at C['rec'] -> C['p0'] .. C['p6'], each / 127. Clobbers R2, R8, R9, R11, R12,
    I1, I4. (2026-11-14, code room: a loop of seven, not seven copies: the same words, a few cycles more)"""
    assert all(C[f"p{k}"] == C["p0"] + 4 * k for k in range(7))
    p.ld(2, C["rec"])
    p.iconst(12, 4)
    p.iop(2, 12, "+", 2)
    p.seti(4, 2)
    p.iconst(2, C["p0"])
    p.seti(1, 2)
    p.iconst(9, 0)                               # (2026-12-26, abcfast) the constants once, a hardware loop
    p.fconst(2, 1 / 127)

    def one():
        p.ldpost(8, 4)
        p.float_(8, 8, 9)
        p.fop(8, 8, "*", 2)
        p.stpost(1, 8)
    hw(p, 7, one)


def unpack(p: Prog, C: dict) -> None:
    """when the change word moved: the packed words into TABLE (design.unpack). 2026-11-28 (four slots): two areas, area
    1's groups 0..7 then area 2's 8..15 (only while its word 1 is design.AREA2_MAGIC); the change word is the sum of
    both areas' (area 2's counting 0 without its magic). Clobbers R0-R3, R5, R6, R8, R11, R12, I0, I4"""
    def group():
        p.iconst(3, 0)                           # X: the words' top nibbles
        p.iconst(12, 0x7F)                       # (2026-12-26, abcfast) the mask once, a hardware loop

        def word():
            p.ldpost(0, 4)
            for sh in (0, 7, 14, 21):
                p.lsh(1, 0, -sh) if sh else p.ipass(1, 0)
                p.iop(1, 1, "AND", 12)
                p.stpost(0, 1)
            p.lsh(3, 3, -4)
            p.lsh(1, 0, -28)
            p.lsh(1, 1, 24)
            p.iop(3, 3, "OR", 1)
        hw(p, 7, word)
        for sh in (0, 7, 14, 21):
            p.lsh(1, 3, -sh) if sh else p.ipass(1, 3)
            p.iop(1, 1, "AND", 12)
            p.stpost(0, 1)

    def magic():                                 # R2 = 1 while area 2 holds its magic
        p.ld(1, D.GEN2 + 4)
        p.iconst(12, D.AREA2_MAGIC)
        p.iconst(2, 0)
        p.if_(1, "EQ", 12, lambda: p.iconst(2, 1), kind="i")

    def area2():                                 # (at group 8, only with the magic: R6 = 8 then, else 0)
        p.iconst(1, D.PACK2)
        p.seti(4, 1)

    def each():
        p.if_(5, "EQ", 6, area2, kind="i")
        group()

    def go():                                    # (R2: the magic, from the change word's sum below)
        p.st(TABLE + 4 * D.RECORDS * D.FIELDS, 0)
        p.iconst(1, D.PACK)
        p.seti(4, 1)
        p.iconst(1, TABLE)
        p.seti(0, 1)
        p.lsh(6, 2, 3)                           # one loop of 8 groups, or 16 with area 2's (code size: one copy)
        p.iconst(12, D.AREA_GROUPS)
        p.iop(5, 12, "+", 6)
        p.loop_r(5, None, each)
        set_flags(p)
    magic()
    p.ld(0, D.GEN)
    p.ld(8, D.GEN2)
    p.ifz(2, "NE", lambda: p.iop(0, 8, "+", 0))
    p.ld(1, TABLE + 4 * D.RECORDS * D.FIELDS)
    p.if_(0, "NE", 1, go, kind="i")


def set_flags(p: Prog) -> None:
    """D.FLAGS from the records just unpacked (design.flags), 2026-11-10 (perf): any BUILT, POST, BUS record (2026-11-28:
    the moved slot 2's case gone). Clobbers R0-R8, R11, R12, I4"""
    p.iconst(1, PRE_TAB)                         # (2026-11-29, swap-fast) PRE_TAB[t]: track t has a record the pre
    p.seti(1, 1)                                 # pass runs (block_in: its slots' blocks go to L1)
    p.iconst(0, 0)
    hw(p, D.TRACKS // 2, lambda: (p.stpost(1, 0), p.stpost(1, 0)))
    p.iconst(1, TABLE)
    p.seti(4, 1)
    for r in (5, 6, 7):
        p.iconst(r, 0)

    def pre_mark():
        p.iconst(5, 1)
        p.geti(2, 4)
        p.iconst(12, TABLE)
        p.iop(2, 2, "-", 12)
        p.lsh(2, 2, -7)
        p.lsh(2, 2, 2)                           # 4 x the record's track
        p.iconst(12, PRE_TAB)
        p.iop(2, 12, "+", 2)
        p.seti(1, 2)
        p.sti(0, 1, 5)

    def rec():
        p.ldi(3, 0, 4)
        type_of(p, 0, 3)                         # (2026-12-12: FILT's field 0 = 16)
        p.iconst(12, MASK_TOP)                   # (2026-12-26, abcfast) R3: the type's bit (in_types' bit), once
        p.iop(8, 0, "MIN", 12)
        p.iconst(3, 1)
        p.float_(3, 3, 8)
        p.trunc(3, 3)
        for r, group in ((5, D.BUILT), (6, D.POST), (7, D.BUS)):
            p.iconst(12, sum(1 << t for t in group))
            p.iop(4, 3, "AND", 12)
            p.ifz(4, "NE", (lambda: pre_mark()) if r == 5 else (lambda r=r: p.iconst(r, 1)))
        p.geti(1, 4)
        p.iconst(12, 4 * D.FIELDS)
        p.iop(1, 12, "+", 1)
        p.seti(4, 1)
    p.loop_r(11, D.RECORDS, rec, one=12)
    for k, r in enumerate((5, 6, 7)):
        p.st(D.FLAGS + 4 * k, r)
    # 2026-11-29 (fx-cost, the User): the fourth, any swap record sent (records 4 t + 1 .. 3): stock's BR / OVER / SRR
    # calls (bypass) go straight on to stock's stage without it
    p.iconst(1, TABLE)
    p.seti(4, 1)
    p.iconst(3, 0)

    def trk():
        for j in range(1, D.SLOTS):
            p.ldi(0, 4 * D.FIELDS * j, 4)
            p.iop(3, 3, "OR", 0)
        p.geti(1, 4)
        p.iconst(12, 4 * D.FIELDS * D.SLOTS)
        p.iop(1, 12, "+", 1)
        p.seti(4, 1)
    hw(p, D.TRACKS, trk)
    p.ifz(3, "NE", lambda: p.iconst(3, 1))
    p.st(D.FLAGS + 12, 3)



def body(p: Prog) -> None:
    G.ins_start(p, 1)
    unpack(p, C)
    p.ld(0, D.FLAGS)                             # (perf) no BUILT record: nothing to walk (2026-11-14: every
    p.ifz(0, "NE", lambda: _walk(p), lambda: forget_all(p, STATE + 4 * (D.STATE_WORDS - 1)))   # instance forgets)


def _walk(p: Prog) -> None:
    p.iconst(0, 0)
    p.st(C["i"], 0)

    def each():
        p.ld(0, C["i"])
        p.lsh(1, 0, -2)                          # (2026-11-28) i = 4 s + j
        p.st(C["t"], 1)
        p.iconst(12, D.SLOTS - 1)
        p.iop(1, 0, "AND", 12)
        p.st(C["j"], 1)
        track(p)                                 # (its first record: the slot's block to L1, block_in)
        p.ld(1, C["j"])
        p.iconst(12, D.SLOTS - 1)
        p.if_(1, "EQ", 12, lambda: block_out(p), kind="i")   # its last: the block back
        p.ld(0, C["i"])
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)
        p.st(C["i"], 0)
    _tracks(p, each, D.RECORDS)


def block_in(p: Prog) -> None:
    """2026-11-29 (swap-fast): voice slot C['t'], playing track C['tr'] (track(), at the slot's first record): when that
    track has a record the pre pass runs (PRE_TAB), C['lb'] 1, C['ddr'] the slot's buffer; else C['lb'] 0. (2026-12-22) A
    PARA chord's leader: the block times paragain's gain in (1 / sqrt(n)). 2026-12-26 (abcfast): the inserts work on the
    slot's buffer in place, no copy to LBUF and back. On the DN2 the buffers are in L1 already (trackbuf.asm, since
    2026-11-10; the runner keeps them in DDR, which is what swap-fast's copy saved there): the copy was 256 instructions a
    voice slot for nothing. The same words through the same operations: bit for bit. Clobbers R0-R6, R8, R9, R11-R13, I0,
    I1, I4"""
    p.iconst(2, 0)
    p.st(C["lb"], 2)
    p.ld(3, C["tr"])

    def plays():
        p.lsh(1, 3, 2)
        p.iconst(12, PRE_TAB)
        p.iop(2, 12, "+", 1)
        p.seti(4, 2)
        p.ldi(1, 0, 4)

        def copy():
            p.ld(0, C["t"])
            p.lsh(1, 0, 2)
            p.iconst(12, D.BUFFERS)
            p.iop(2, 12, "+", 1)
            p.seti(4, 2)
            p.ldi(3, 0, 4)
            p.st(C["ddr"], 3)
            p.seti(0, 3)
            p.seti(1, 3)                         # (2026-12-26) in place
            PG.copy_in(p, C["t"], lambda: None)  # (2026-12-22) a PARA chord's level into the inserts: paragain
            p.iconst(2, 1)
            p.st(C["lb"], 2)
        p.ifz(1, "NE", copy)
    p.iconst(12, 15)
    p.if_(3, "LE", 12, plays, kind="i")


def block_out(p: Prog) -> None:
    """a PARA chord leader's gain back out (paragain), in place on the slot's buffer, when block_in took it. Clobbers R0,
    R1, R2, R11, I0, I1"""
    def back():
        p.ld(2, C["ddr"])
        p.seti(0, 2)
        p.seti(1, 2)
        PG.copy_out(p, lambda: None)             # (2026-12-22) its gain back out (paragain)
    p.ld(1, C["lb"])
    p.ifz(1, "NE", back)


def _tracks(p: Prog, each, n: int = D.TRACKS) -> None:
    """EACH n times (the caller counts; a scratch word counts down)"""
    p.iconst(0, n)
    p.st(C["cnt"], 0)
    top = p.label("trk")
    p.place(top)
    if p.run:
        while True:
            each()
            p.ld(0, C["cnt"])
            p.iconst(12, 1)
            p.iop(0, 0, "-", 12)
            p.st(C["cnt"], 0)
            if p.r[0] == 0:
                break
        return
    each()
    p.ld(0, C["cnt"])
    p.iconst(12, 1)
    p.iop(0, 0, "-", 12)
    p.st(C["cnt"], 0)
    p.jump("NE", top)


_EMITTED: set[str] = set()                       # (2.0 stage 3) the genie entries program() emitted (each once)


def program(next_sw: int, prefix: str = "in") -> str:
    _EMITTED.clear()
    p = Prog("emit", prefix=prefix)
    p.raw("// inserts.asm -- the per-track inserts (docs/design/effects/inserts.md). GENERATED by")
    p.raw("// scripts/gen_inserts_asm.py from dnfw.inserts.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_ins.;")
    p.raw("wr_ins.:")
    main = "wr_in_main"
    p.jump("", main)                             # (48 bits: the swaps' three entries at INS_SW + 3 k + 3, then one)
    for k in range(len(D.BYP_SITES)):            # 2026-11-29 (fx-cost): stock's BR / OVER / SRR call sites' targets
        p.jump("", f"wr_in_byp{k}" if D.BYP_EMIT else main)
    p.place(ONE)                                 # 2026-11-11: one insert, a callable for the bus pass too
    one(p)
    p.ld(12, C["ret"])
    p.e("I12 = R12;")
    p.e("JUMP (M14, I12);", "back to the caller (the walk here, or dnfw.inserts.bus)")
    p.place(main)
    body(p)
    G.ins_end(p)
    p.jump_abs("", next_sw, "ping.asm's wr_ping (it returns to the stock chain)")
    if D.BYP_EMIT:
        bypass(p)
    if TAPE_SIMD and "tp_sat" not in p.subs:     # (2026-12-26, abcfast) no unit of this build calls it (TAPE's stage 1 is
        p.subs["tp_sat"] = _tp_sat_body(p)       # its own, TAPE_SIMD): the lamps built before still do
        p.sub_callers.setdefault("tp_sat", set()).add(p.cur_span)
        p.sub_bias.setdefault("tp_sat", [dict(p.ibias)])
    p.emit_subs()
    genie_table(p)                               # (2.0 stage 3) after the code: every jump to it is absolute
    p.raw(".wr_ins..end:")
    p.raw("      .type wr_ins.,STT_FUNC;")
    # 2026-11-20 (DRUM's room): the R12 loads nothing reads, folded (dnfw.perc.flow)
    from ..perc import flow as _FLOW
    spans = {name: _FLOW.fold_text(text) for name, text in p.span_texts().items()}
    for name in spans:
        spans[name] = (f"// {name}.asm -- an insert genie's unit of the 2.0 loader (dnfw.waverider.loader INS_UNITS): its\n"
                       "// steps, called from inserts.asm's genie table once loaded, run from DDR. GENERATED by\n"
                       "// scripts/gen_inserts_asm.py with inserts.asm; do not edit by hand.\n\n.SECTION/PM seg_pmco;\n\n"
                       + spans[name])
    _SPANS.clear()
    _SPANS.update(spans)
    return _FLOW.fold_text(p.text())


_SPANS: dict[str, str] = {}                      # (2.0 stage 3) program()'s genie units: span name -> text


def program_spans(next_sw: int, prefix: str = "in") -> dict[str, str]:
    """inserts.asm ("inserts") and each insert genie's unit (dnfw.waverider.loader.span_name)"""
    main = program(next_sw, prefix)
    return {"inserts": main, **_SPANS}


def bypass(p: Prog) -> None:
    """2026-11-29 (fx-cost, the User: "the swap REPLACES stock's work"): stock's call of its BR / OVER / SRR stage for a
    voice slot (D.BYP_SITES[k]: a CJUMP (DB) and its two pushes, in loops whose R15 counts the slots 16 .. 1) lands on
    entry k (D.BYP_SW[k]), which sets R1 to swap k's record offset and I12 to the stage, then the shared body: the slot
    s = 16 - R15 plays track t (the slot map, as track() reads it); when t's swap record k (4 t + 1 + k) is sent (its
    type: the ColdFire sends it for a picked swap, at MIX 0 when the knob is at 0), the stage is left out: the frame
    returns as the stage would, the voice's block and the stage's state untouched. Else (no swap, a slot on no track)
    JUMP to the stage itself, its frame as stock made it: stock bit for bit. Only R0, R1, R2, I4 and I12 are written
    (and one scratch word of the pass; the ABI's scratch; each stage writes them before reading them: its args are R4, R8, R12; R15 is kept)"""
    body = "wr_in_bypc"
    for k, (site, name, stage) in enumerate(D.BYP_SITES):
        p.place(f"wr_in_byp{k}")
        p.e(f"R1 = {32 * (1 + k):#x};", f"{name}: swap {k}'s record, slot {1 + k} (called from sw {site:#x})")
        p.e(f"I12 = {stage:#x};", f"stock's {name} stage")
        p.jump("", body)
    p.place(body)
    p.e(f"R0 = DM({D.FLAGS + 12:#x});", "(2026-11-29) no swap record anywhere: stock's stage at once")
    p.e("R0 = PASS R0;")
    p.e("IF EQ JUMP (M13, I12);")
    p.e(f"DM({C['cnt']:#x}) = R1;", "(a word of the pass's scratch: the pass does not run in the chain's stages)")
    p.e("R0 = 0x10;")
    p.e("R0 = R0 - R15;", "the slot (the stock loop counts R15 16 .. 1)")
    p.e("R1 = LSHIFT R0 BY -1;")
    p.e("R1 = LSHIFT R1 BY 2;")
    p.e(f"R2 = {D.ROUTE:#x};")
    p.e("R1 = R1 + R2;")
    p.e("I4 = R1;")
    p.e("R2 = DM(0, I4);", "the slot pair's word (design.ROUTE): even slot low half, odd high (as track() reads it)")
    p.e("BTST R0 BY 0;")
    p.e("IF NOT SZ R2 = LSHIFT R2 BY -16;")
    p.e("R0 = FEXT R2 BY 0:16;", "the track")
    p.e("R2 = 0xf;")
    p.e("COMP(R0, R2);")
    p.e("IF GT JUMP (M13, I12);", "no track: stock's stage")
    p.e("R0 = LSHIFT R0 BY 7;", "4 records x 32 a track")
    p.e(f"R1 = DM({C['cnt']:#x});")
    p.e(f"R2 = {TABLE:#x};")
    p.e("R1 = R1 + R2;")
    p.e("R1 = R1 + R0;")
    p.e("I4 = R1;")
    p.e("R1 = DM(0, I4);")
    p.e(f"R1 = FEXT R1 BY 0:{D.TYPE_BITS};", "its type")
    p.e("IF SZ JUMP (M13, I12);", "no swap: stock's stage (FEXT, a shifter op, sets SZ, not AZ)")
    p.e("I12 = DM(M7, I6);", "swapped: return as the stage would")
    p.e("JUMP (M14, I12) (DB);")
    p.e("RFRAME;")
    p.e("NOP;")


def run(mem: Mem) -> Prog:
    p = Prog("run", mem=mem)
    for k, w in enumerate(TABLE_WORDS):          # (on the DSP: state_bytes, loaded with the code)
        mem.put(RATE_TAB + 4 * k, w)
    for k, w in enumerate(K2_WORDS):
        mem.put(K2_TAB + 4 * k, w)
    PG.put_tables(mem)                           # (2026-12-22; on the DSP: with the post pass's claim, post.state_bytes)
    body(p)
    return p
