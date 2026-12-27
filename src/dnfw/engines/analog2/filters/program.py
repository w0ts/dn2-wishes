# SPDX-License-Identifier: AGPL-3.0-or-later
"""The filter machines' DSP pass (a2f.asm), in the DSL: ANALOG 2's filters (dnfw.engines.analog2.filters.models, ported
from Optimist, GPL-3.0-only, firmware/src/engines/analog/a2_models.c and eng_analog2.c) on the voices
whose track's filter type is 7..11 (dnfw.engines.analog2.filters.design: SVF LADR OTA DIOD MS20). Its exact model is the
same calls run in Python (dnfw.engines.analog2.filters.live); dnfw.engines.analog2.filters.ref.Pass spells it out operation by operation.

**Where it runs.** Our per-block chain, after the inserts' pass (inserts.asm JUMPs here instead of to
PING) and before PING (this pass ends with a JUMP to NEXT_SW, PING's wr_ping, which restores the chain's
registers and returns to the stock chain). Every machine has rendered into its voice slot's buffer;
the stock filter is skipped for these types (the unpack maps ColdFire types past 5 to DSP filter 0,
"no filter"), the base-width filter, amp and pan come after. Like PING and the inserts it uses the
registers freely (R0-R15, I0-I4, I12; M6 = 1 and M14 = 1 as the chain leaves them).

**Per voice slot** s (the 16 buffers are slots, not tracks): the track it plays (the s16 map at ROUTE +
2 s; past 15: none), the slot's ColdFire filter type (the frame's 180 + 2 s); 7..11 and built: the
slot's state (16 words at STATE + 64 s; all zero, the last cutoffs "none", when its model or track
changed), the envelope (a trig of the slot starts its attack), then the one filter (2026-12-20, the User: "analog
filters should be one filter"; until then a second one, FRQ2 RES2 MOD2, ran in series), over the slot's 32 floats in
two halves with the model's code (dnfw.engines.analog2.filters.models.half). Any other
type: the slot's model tag is cleared (so it starts afresh when it comes back) and its buffer left.

**The page** (dnfw.waverider.frame.RECORD_FIELDS offsets, floats in the slot's record):
page 1  ATK (+0x1f0) DEC (+0x1f4) . . / FREQ (+0x1cc) RES (+0x1d0)
        MODE (+0x1c8: LP12 LP24 BP HP NOTCH) ENV (+0x204, 0.5 = none, +-6 octaves)
page 2  . . . KEY.T (+0x208) / BASE WDTH BW.RT RSET (stock's, untouched).
(The places of FRQ2 +0x1f8, RES2 +0x1fc and MOD2 +0x1ec, the second filter's until 2026-12-20, are read by nothing.)
A choice from a float x: min(4, trunc(clamp(x, 0, 1) x 5)).

**The cutoff** in CUT units (0..127, 0.856 semitones each): FREQ x 128 + KEY.T x (note - 60) semitones (the note cell 0x254b14 + 4 s, as PING reads it) + ENV's depth x
the envelope, clamped to 0..127. The cutoff moves smoothly: the last block's end, this
block's middle (the envelope after the first half), its end; the SVF's coefficients ramp per sample
between them, the models' are set at each half's end (Optimist's a2_filter / a2m_block, with the
middle from the envelope instead of halfway).

**The envelope**: attack-decay a slot (16 words' 10, 11), stepped twice a block. (2026-12-20, the User) DEL (+0x1ec,
stock's Env. Delay record, MOD2's place until then): a trig waits stock's delay (its table at trunc(DEL x 127), samples;
word 5 counts it down 16 a step, the level held) before the attack. A trig: attack, from
where it is, a linear rise to 1 over ATK (0.1 ms x 4000^ATK: 0.1 ms .. 400 ms); then the decay, x c a
half (an exponential to -40 dB in DEC: 2 ms x 5000^DEC, 2 ms .. 10 s).
"""

from __future__ import annotations

import math

from ....fdn8 import program as FP
from ....perc import guard as G
from ....perc.dsl import Mem, Prog, imm
from . import design as DS
from . import models as M

ONE_VOICE = False                 # 2026-11-11 (perf, main): every A2 voice is filtered, the ADMIT models admitted against the frame deadline (COST_BY_MODEL); 2026-11-10 it was True (one voice, the newest note's, while a voice cost 17-36 % of a frame: it ran all 16 slots, and its state was in L2). True: one voice a block
# cycles a voice's pass is expected to take, by model (SVF LADR OTA DIOD MS20): the runner's instructions
# + 4 x L2 + 10 x DDR accesses, one voice with the machine's defaults (2026-11-10, HOLD6): 72.6k+, 109.7k+, 115k+, 135k+26k L2, 102k+
COST_BY_MODEL = {"SVF": 8_000, "LADR": 9_500, "OTA": 10_000, "DIOD": 12_000, "MS20": 9_000}
# 2026-11-10 (the User: on HOLD7 the filters do "nothing", warmth only): is the deadline starving them? The runner's
# unit-like clock (silent frame 416k, tail 193k) admits every model, but the unit's tail is unknown. The models that fit
# a frame beside the silent load (silent 64 % + at most 26 %) run without the deadline test; DIOD (36 %) keeps it
ADMIT = {"SVF": 0, "LADR": 0, "OTA": 0, "DIOD": 1, "MS20": 0}
LOAD = 0x200ACE00                 # L2 (0x200AD000 until the 2.0 + v1.09 merge): the code (dnfw.waverider.dsp.A2F_L2_LOAD; 0x200B0E80 until 2.0 stage 4 family 6)
STATE = 0x2DD600                  # L1 (perf, 2026-11-11: was L2 0x200B5800, 4 cycles an access): 16 slots x 64 bytes, then the pass's words, the models', the tables
SLOT_WORDS = 16
SLOT_BYTES = 4 * SLOT_WORDS
Z1, C01, Z2, C02, LVL, STG, TAG, TRK = 0, 4, 5, 9, 10, 11, 12, 13      # a slot's words (Z2..C02: the second filter's
                                                                         # until 2026-12-20; the layout kept)
DLY = Z2                          # (2026-12-20) the envelope's delay left, samples (DEL; Z2 + 1 .. C02 unused)
NONE = -1.0                       # a last cutoff not yet known

FRAME = 0x25C48C
FTYPE = FRAME + 180               # 16 x s16: the ColdFire filter type (dnfw.waverider.frame.FILTER)
TRIGW = FRAME + 32                # its high half: TRIG_NOTE, bit t (frame offset 34)
RECORDS, RECORD_STRIDE = 0x2554B8, 0x234
NOTES = 0x254B14                  # float semitones, 4 t
BUFFERS = 0x254A60                # 16 pointers: the voice slots' 32 floats
ROUTE = 0x257898                  # 16 x s16: the track each slot plays
TYPE0 = min(DS.TYPES)             # 7: SVF

R_MODE1, R_FREQ, R_RES = 0x1C8, 0x1CC, 0x1D0
R_ATK, R_DEC, R_ENV, R_KEY = 0x1F0, 0x1F4, 0x204, 0x208
R_DEL = 0x1EC                     # (2026-12-20, the User: "A on page 2 and 4 should be DEL for each filter") stock's Env.
                                  # Delay, the envelope's delay; MOD2, the second filter's mode, was there until then
OLD_SECOND = {"mode2": R_DEL, "frq2": 0x1F8, "res2": 0x1FC}   # the second filter's places until 2026-12-20: FRQ2 RES2
                                                               # read by nothing since; MOD2's place is DEL's
T_DEL = 0x26B180                  # stock 1.12's 128 words: the filter envelope's delay in samples (dnfw.filter2.design)
DEL_STEP = 16                     # samples an envelope step (a half block)

UNITS_PER_SEMI = 127.0 / (12.0 * M.OCT)
ENV_UNITS = 2.0 * 6.0 * 12.0 * UNITS_PER_SEMI      # (ENV - 0.5) x this: +-6 octaves
KEY_MAX = 2.0
ATK_A0 = math.log2(M.N / (1e-4 * M.FS))            # log2 of the step a half at ATK 0 (0.1 ms)
ATK_A1 = math.log2(4000.0)
DEC_K = 4.6 * M.N / (0.002 * M.FS) / math.log(2.0)  # -log2 of the decay a half at DEC 0 (2 ms)
DEC_A1 = math.log2(5000.0)

_NAMES = ["s", "cnt", "tr", "sp", "rec", "lvlA", "lvlB", "kmod", "dmod", "bufb", "fp", "hcnt", "dly",
          "g0", "gA", "gB", "cA", "cB", "step", "coef", "ok",
          "f1b", "f1r", "f1m", "f1z",
          "ps", "ptr", "pcnt", "first", "pick", "cost", "nfil", "ndry", "quiet"]
SCRATCH = STATE + 16 * SLOT_BYTES
C = {n: SCRATCH + 4 * k for k, n in enumerate(_NAMES)}
MSCRATCH = SCRATCH + 4 * len(_NAMES)
TABLES = MSCRATCH + 4 * M.SCRATCH_WORDS
STATE_SPAN = 0x800
# 2026-11-22 (FILTER 2, dnfw.filter2): the models' code is one copy (models.half_copy) at HALF, entered by this pass's
# two filters and by FILTER 2's wr_f2 (at its sw address, half_sw()); its return address kept in the span's last word
HALF = "wr_a2f_half"
HALF_RET = STATE + STATE_SPAN - 4
# 2026-11-26 (FILTER 2 TYPE 7..11 = filter 1's ANALOG machine, the User): a slot's work (the controls from a record, the
# envelope, both filters) is one copy too (slot_copy), entered by this pass for each A2 slot and by FILTER 2's wr_f2 (at
# its sw address) with its own record, state and block in the words below (slot_work's inputs); its return address kept
# in the word before HALF_RET
SLOT = "wr_a2f_slot"
SLOT_RET = HALF_RET - 4


def ctx(models=None) -> M.Ctx:
    return M.Ctx(MSCRATCH, TABLES, DS.BUILT_MODELS if models is None else models, hw=True)


def state_bytes(models=None) -> bytes:
    """the L2 state's initial contents: zeros, then the models' mix tables"""
    import struct
    X = ctx(models)
    words, _ = M.table_layout(X.models)
    out = bytes(TABLES - STATE) + struct.pack(f"<{len(words)}f", *words)
    assert len(out) <= SLOT_RET - STATE, "the tables reach the models' return words"
    return out


# -- helpers ------------------------------------------------------------------------------------
def lshr(p: Prog, d: int, a: int, s: int) -> None:
    """Rd = LSHIFT Ra BY Rs (the form ping.asm uses): left for Rs > 0, logical right below"""
    p.e(f"R{d} = LSHIFT R{a} BY R{s};")
    if p.run:
        n = p.r[s] - (1 << 32) if p.r[s] >> 31 else p.r[s]
        x = p.r[a]
        p.setR(d, (x << n) if n >= 0 else (x >> -n))


def _clamp(p: Prog, r: int, lo: float, hi: float) -> None:
    p.fconst(12, lo)
    p.fop(r, r, "MAX", 12)
    p.fconst(12, hi)
    p.fop(r, r, "MIN", 12)


def _half16(p: Prog, d: int, base: int, idx: str) -> None:
    """Rd = the s16 (zero-extended) at BASE + 2 C[idx]: its word, the high half for an odd index"""
    p.ld(0, C[idx])
    p.lsh(1, 0, -1)
    p.lsh(1, 1, 2)
    p.iconst(12, base)
    p.iop(2, 12, "+", 1)
    p.seti(4, 2)
    p.ldi(d, 0, 4)
    p.iconst(12, 1)
    p.iop(1, 0, "AND", 12)
    p.ifz(1, "NE", lambda: p.lsh(d, d, -16))
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


def _choice(p: Prog, d: int, k: int) -> None:
    """Rd = min(4, trunc(clamp(DM(k, I4)) x 5))"""
    p.ldi(d, k // 4, 4)
    _clamp(p, d, 0.0, 1.0)
    p.fconst(12, 5.0)
    p.fop(d, d, "*", 12)
    p.trunc(d, d)
    p.iconst(12, 4)
    p.iop(d, d, "MIN", 12)


def _units(p: Prog, d: int, k: int, scale: float) -> None:
    """Fd = clamp(DM(k, I4) x scale, 0, 127)"""
    p.ldi(d, k // 4, 4)
    p.fconst(12, scale)
    p.fop(d, d, "*", 12)
    _clamp(p, d, 0.0, 127.0)


# -- the slot -----------------------------------------------------------------------------------
def _fresh(p: Prog, model_plus1: int) -> None:
    """the slot's words to zero, the last cutoff to NONE, its tag and track (I2: the slot)"""
    p.ld(0, C["sp"])
    p.seti(3, 0)
    p.iconst(8, 0)
    p.loop_r(11, SLOT_WORDS, lambda: p.stpost(3, 8))
    p.fconst(8, NONE)
    p.sti(C01, 2, 8)
    p.sti(TAG, 2, model_plus1)
    p.ld(8, C["tr"])
    p.sti(TRK, 2, 8)


def _record(p: Prog) -> None:
    """C["rec"] = the slot's record, RECORDS + 0x234 s"""
    p.ld(0, C["s"])
    if SLIM:                                     # (a2f-fast) one integer multiply for the four shifts and adds
        p.iconst(12, RECORD_STRIDE)
        p.mul_ssi(8, 0, 12)
        p.iconst(12, RECORDS)
        p.iop(8, 12, "+", 8)
        p.st(C["rec"], 8)
        return
    p.lsh(1, 0, 9)
    p.lsh(2, 0, 5)
    p.iconst(8, 0)
    p.iop(8, 8, "+", 1)
    p.iop(8, 8, "+", 2)
    p.lsh(2, 0, 4)
    p.iop(8, 8, "+", 2)
    p.lsh(2, 0, 2)
    p.iop(8, 8, "+", 2)
    p.iconst(12, RECORDS)
    p.iop(8, 12, "+", 8)
    p.st(C["rec"], 8)


def _controls(p: Prog, X: M.Ctx) -> None:
    """the slot's record (C["rec"]) -> the filter's words, kmod, dmod, the envelope's step and coef (2026-11-12:
    the records and the note cells are per voice slot, as PERC reads them; they were read at the slot's track)"""
    p.ld(8, C["rec"])                            # the record (slot_work's input)
    p.seti(4, 8)
    _units(p, 5, R_FREQ, 128.0)
    p.st(C["f1b"], 5)
    _units(p, 5, R_RES, 128.0)
    p.st(C["f1r"], 5)
    _choice(p, 5, R_MODE1)
    p.st(C["f1m"], 5)
    p.ldi(5, R_ENV // 4, 4)
    p.fconst(12, 0.5)
    p.fop(5, 5, "-", 12)
    p.fconst(12, ENV_UNITS)
    p.fop(5, 5, "*", 12)
    p.st(C["dmod"], 5)                           # (ENV - 0.5) x 6 octaves x 2, in units
    p.ldi(5, R_KEY // 4, 4)
    _clamp(p, 5, 0.0, KEY_MAX)
    p.ld(0, C["s"])                              # the slot's note, validated as PING does it
    p.lsh(1, 0, 2)
    p.iconst(12, NOTES)
    p.iop(1, 12, "+", 1)
    p.seti(1, 1)
    p.ldi(6, 0, 1)
    p.lsh(7, 6, -23)
    p.iconst(12, 0xFF)
    p.iop(7, 7, "AND", 12)

    def zero():
        p.iconst(6, 0)
    p.if_(7, "EQ", 12, zero, lambda: p.ifz(6, "LT", zero), kind="i")
    p.fconst(12, 60.0)
    p.fop(6, 6, "-", 12)
    p.fop(5, 5, "*", 6)
    p.fconst(12, UNITS_PER_SEMI)
    p.fop(5, 5, "*", 12)
    p.st(C["kmod"], 5)                           # KEY.T (note - 60), in units
    p.ldi(0, R_ATK // 4, 4)
    _clamp(p, 0, 0.0, 1.0)
    p.fconst(1, -ATK_A1)
    p.fop(0, 0, "*", 1)
    p.fconst(1, ATK_A0)
    p.fop(0, 1, "+", 0)
    FP.exp2(p)
    p.st(C["step"], 0)                           # the attack's rise a half
    p.ldi(0, R_DEC // 4, 4)
    _clamp(p, 0, 0.0, 1.0)
    p.fconst(1, -DEC_A1)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.fconst(1, -DEC_K)
    p.fop(0, 0, "*", 1)
    FP.exp2(p)
    p.st(C["coef"], 0)                           # the decay's factor a half
    p.ldi(0, R_DEL // 4, 4)                      # (2026-12-20) DEL: stock's table at trunc(clamp(DEL) x 127), samples
    _clamp(p, 0, 0.0, 1.0)
    p.fconst(12, 127.0)
    p.fop(0, 0, "*", 12)
    p.trunc(0, 0)
    p.lsh(1, 0, 2)
    p.iconst(12, T_DEL)
    p.iop(1, 12, "+", 1)
    p.seti(1, 1)
    p.ldi(0, 0, 1)
    p.st(C["dly"], 0)                            # the delay a trig starts


def _envelope(p: Prog) -> None:
    """the trig, then the level after each half (lvlA, lvlB); I2: the slot. 2026-11-12: the slot's own trig bit
    (frame +34 is per voice slot); bit `track` made a note on slot 8 restart every T9 voice's envelope (clicks)"""
    p.ld(0, TRIGW)
    p.lsh(0, 0, -16)
    p.ld(2, C["s"])
    p.iconst(1, 1)
    lshr(p, 1, 1, 2)
    p.iop(0, 0, "AND", 1)

    def trig():
        p.iconst(0, 1)
        p.sti(STG, 2, 0)
        p.ld(0, C["dly"])
        p.sti(DLY, 2, 0)                         # (2026-12-20) DEL: the attack waits this many samples
    p.ifz(0, "NE", trig)
    p.ldi(1, LVL, 2)
    p.ldi(5, DLY, 2)
    p.ldi(2, STG, 2)
    p.ld(3, C["step"])
    p.ld(4, C["coef"])

    def wait():                                  # the delay running: the level held, a step's samples off
        p.iconst(12, DEL_STEP)
        p.iop(5, 5, "-", 12)
    for dst in ("lvlA", "lvlB"):
        def attack():
            p.fop(1, 1, "+", 3)
            p.fconst(12, 1.0)

            def top():
                p.fpass(1, 12)
                p.iconst(2, 0)
            p.if_(1, "GE", 12, top)

        def decay():
            p.fop(1, 1, "*", 4)
        p.ifz(5, "GT", wait, lambda: p.ifz(2, "NE", attack, decay))
        p.st(C[dst], 1)
    p.iconst(12, 0)
    p.iop(5, 5, "MAX", 12)
    p.ld(0, C["sp"])
    p.seti(2, 0)
    p.sti(LVL, 2, 1)
    p.sti(DLY, 2, 5)
    p.sti(STG, 2, 2)


def _cut(p: Prog, d: int, lvl: str) -> None:
    """Fd = clamp(base + kmod + dmod x lvl) (F7: base + kmod)"""
    p.ld(d, C["dmod"])
    p.ld(6, C[lvl])
    p.fop(d, d, "*", 6)
    p.fop(d, 7, "+", d)
    _clamp(p, d, 0.0, 127.0)


def _quiet(p: Prog, X: M.Ctx) -> None:
    """C["quiet"] = the OR of the filter's four state words and the slot buffer's 32 (zero bits): 0 when the
    buffer is all +0.0 and the states are zeros, so the filter's output is the same zeros and its states stay
    zeros (every model's offsets are products and sums of the input and the states). Clobbers R0, R8, R9, R11,
    R12, I3.
    (perf, 2026-11-29, a2f-fast) QHW: the same ORs of the same words in the same order, each word's load riding on the
    OR before it (one instruction a word), the buffer's in a hardware loop; no word past the buffer's 32 is read."""
    p.ld(8, X.C["zp"])
    p.seti(3, 8)
    p.iconst(9, 0)
    if QHW:
        def orld():
            p.iop(9, 9, "OR", 0)
            p.ldpost(0, 3)                       # (the next word: joins the OR, which read R0 first)
        p.ldpost(0, 3)
        for _ in range(3):
            orld()
        p.iop(9, 9, "OR", 0)                     # the states' four
        p.ld(8, C["bufb"])
        p.seti(3, 8)
        p.ldpost(0, 3)
        p.loop_hw(M.N - 1, lambda: (orld(), orld()))  # words 0..29 ORed, 30 loaded
        orld()
        p.iop(9, 9, "OR", 0)                     # 30, 31
        p.st(C["quiet"], 9)
        return

    def word():
        p.ldpost(0, 3)
        p.iop(9, 9, "OR", 0)
    p.loop_r(11, 4, word)
    p.ld(8, C["bufb"])
    p.seti(3, 8)
    p.loop_r(11, 2 * M.N, word)
    p.st(C["quiet"], 9)


SLIM = True                       # (perf, 2026-11-29, a2f-fast) a slot's model, bound and record with fewer instructions
QHW = True                        # (perf, 2026-11-29, a2f-fast) _quiet's ORs pipelined, the buffer's in a hardware loop
GMAX = True                       # (perf, 2026-11-29, a2f-fast) the states' guard as one compare of their largest |word|


def _filter(p: Prog, X: M.Ctx) -> None:
    """one filter (its words at fp) over the slot's buffer"""
    p.ld(8, C["fp"])
    p.seti(1, 8)
    p.ldi(7, 0, 1)
    p.ld(6, C["kmod"])
    p.fop(7, 7, "+", 6)                          # base + kmod
    _cut(p, 5, "lvlA")
    p.st(C["cA"], 5)
    _cut(p, 5, "lvlB")
    p.st(C["cB"], 5)
    p.ld(8, C["fp"])
    p.seti(1, 8)
    p.ldi(0, 1, 1)
    p.st(X.C["res"], 0)
    p.ldi(0, 2, 1)
    p.st(X.C["mode"], 0)
    p.ldi(0, 3, 1)
    p.ld(8, C["sp"])
    p.iop(8, 8, "+", 0)
    p.st(X.C["zp"], 8)
    p.seti(2, 8)
    p.ldi(0, 4, 2)                               # the last cutoff
    p.ld(5, C["cB"])
    p.fconst(12, 0.0)
    p.if_(0, "LT", 12, lambda: p.fpass(0, 5))
    p.st(C["g0"], 0)
    p.sti(4, 2, 5)
    p.iconst(9, 0)                               # the states' guard: NaN or 1e4 on, all four cleared
    p.ld(8, X.C["zp"])
    p.seti(3, 8)

    def clear():
        p.iconst(0, 0)
        for k in range(4):
            p.sti(k, 2, 0)
    if GMAX:                                     # (a2f-fast) some |word| (bits, signed: all >= 0) >= 1e4's: their largest
        p.iconst(12, 0x7FFFFFFF)
        p.ldpost(0, 3)
        for k in range(4):
            p.iop(0, 0, "AND", 12)
            if k < 3:
                p.iop(9, 9, "MAX", 0)
                p.ldpost(0, 3)                   # (joins the MAX, which read R0 first)
            else:
                p.iop(9, 9, "MAX", 0)
        p.iconst(12, 0x461C4000)
        p.if_(9, "GE", 12, clear, kind="i")
    else:
        def look():
            p.ldpost(0, 3)
            p.iconst(12, 0x7FFFFFFF)
            p.iop(0, 0, "AND", 12)
            p.iconst(12, 0x461C4000)
            p.if_(0, "GE", 12, lambda: p.iconst(9, 1), kind="i")
        p.loop_r(11, 4, look)
        p.ifz(9, "NE", clear)
    if "SVF" in X.models:                        # the SVF ramps from the last block's cutoff
        p.ld(0, X.C["model"])
        p.iconst(1, M.SVF)

        def g0():
            p.ld(15, C["g0"])
            M.g_of(p)
            p.st(C["g0"], 15)
        p.if_(0, "EQ", 1, g0, kind="i")
    for c, g in (("cA", "gA"), ("cB", "gB")):
        p.ld(15, C[c])
        M.g_of(p)
        p.st(C[g], 15)
    p.ld(0, C["bufb"])
    p.st(X.C["buf"], 0)
    p.iconst(0, 2)
    p.st(C["hcnt"], 0)
    _quiet(p, X)

    def half():
        p.ld(0, C["g0"])
        p.st(X.C["gs"], 0)
        p.ld(0, C["gA"])
        p.st(X.C["ge"], 0)
        p.ld(0, C["quiet"])
        p.ifz(0, "NE", lambda: M.half_call(p, X, HALF))     # (perf, 2026-11-11) a silent input and a state of zeros stay zero: nothing to run
        p.ld(0, C["gA"])
        p.st(C["g0"], 0)
        p.ld(0, C["gB"])
        p.st(C["gA"], 0)
        p.ld(8, X.C["buf"])
        p.iconst(9, 4 * M.N)
        p.iop(8, 8, "+", 9)
        p.st(X.C["buf"], 8)
    M.mloop(p, C["hcnt"], half)


def slot_work(p: Prog, X: M.Ctx) -> None:
    """one slot's work, filter 1's ANALOG machine: its controls from the record at C["rec"], its envelope (the trig bit
    of slot C["s"], the state at C["sp"]: 16 words, a slot's layout), then the one filter over the 32 floats at
    C["bufb"], the model X.C["model"] (2026-12-20, the User: one filter; a second, FRQ2 RES2 MOD2, ran in series until
    then). Its inputs are those words: this pass's own slots and FILTER 2's (dnfw.filter2.program) set them and run it
    through its one copy (slot_call)"""
    p.iconst(0, 0)                               # the filter's state offset (a constant word)
    p.st(C["f1z"], 0)
    _controls(p, X)
    p.ld(0, C["sp"])
    p.seti(2, 0)
    _envelope(p)
    p.iconst(0, C["f1b"])
    p.st(C["fp"], 0)
    _filter(p, X)


def _bias_out(p: Prog, body) -> dict:
    """the I-register biases BODY leaves, emitted from no bias (a trial emission, its lines dropped; as
    models._half_bias_out)"""
    mark, outer, n = len(p.lines), p.ibias, p.n_label
    p.ibias = {}
    body()
    out = dict(p.ibias)
    del p.lines[mark:]
    p.ibias, p.n_label = outer, n
    p._mg = p._mv = None
    p.known.clear()
    return out


def slot_call(p: Prog, X: M.Ctx, target, note: str = "") -> None:
    """slot_work through its one copy (slot_copy): run mode runs it here; emit mode jumps to TARGET (the copy's label
    in this program, or its sw address in another's) with the return address - 1 in I12 (as models.half_call)"""
    if p.run:
        slot_work(p, X)
        return
    out = _bias_out(p, lambda: slot_work(p, X))
    ret = p.label("sret")
    p._mg = p._mv = None
    p.known.clear()
    p.ret_addr(12, ret)
    p.e("I12 = R12;")
    if isinstance(target, int):
        p.jump_abs("", target, note or "a2f.asm's one copy of a slot's work (wr_a2f_slot)")
    else:
        p.jump("", target)
    p.place(ret)
    p.ibias = out


def slot_copy(p: Prog, X: M.Ctx) -> None:
    """emit mode: slot_work's one copy at SLOT, entered by slot_call (I12 = the return address - 1), left by a jump
    back through I12, which SLOT_RET keeps while it runs (its own calls clobber I12)"""
    assert not p.run
    outer = p.ibias
    p.ibias = {}
    p.place(SLOT)
    p.e(f"DM({imm(SLOT_RET)}) = I12;")
    slot_work(p, X)
    p.e(f"I12 = DM({imm(SLOT_RET)});")
    p.e("NOP;")                                   # (a DAG register loaded, then a jump through it: an instruction apart)
    p.e("JUMP (M14, I12);")
    p.ibias = outer
    p._mg = p._mv = None
    p.known.clear()


def _admit(p: Prog, run) -> None:
    """RUN() if the pass of the slot (its cost in C["cost"], cycles) is expected to end before the guard's
    INS_DLP (its pass's deadline), or no deadline is known yet (the runner, the model); else INS_SKIPS + 1 and the slot
    left dry. (dnfw.perc.guard.ins_admit with the bound from a word.) Clobbers R8-R10 before RUN."""
    if p.run:
        run()
        return
    go = p.label("a2go")
    done = p.label("a2done")
    p.ld(10, G.INS_DLP)                          # 2026-11-11: this pass's deadline (guard.ins_start)
    p.e("R10 = PASS R10;")
    p.jump("EQ", go)
    p.e("R8 = EMUCLK;")
    p.ld(9, G.MARK0)
    p.e("R8 = R8 - R9;", "into the frame")
    p.ld(9, C["cost"])
    p.e("R8 = R8 + R9;", "and this model's bound")
    p.e("COMP(R8, R10);")
    p.jump("LE", go)
    p.ld(8, G.INS_SKIPS)
    p.iconst(9, 1)
    p.e("R8 = R8 + R9;")
    p.st(G.INS_SKIPS, 8)
    p.jump("", done)
    p.place(go)
    run()
    p.place(done)


def _is_a2(p: Prog, X: M.Ctx, sname: str, trname: str) -> None:
    """R5 = the model + 1 the slot C[sname] plays (0: none), its track in C[trname]"""
    _half16(p, 3, ROUTE, sname)
    p.st(C[trname], 3)
    p.iconst(5, 0)
    p.iconst(12, 15)

    def plays():
        _half16(p, 4, FTYPE, sname)              # 2026-11-12: the slot's own (the frame is per voice slot)
        p.iconst(12, TYPE0)
        p.iop(4, 4, "-", 12)
        for m in X.models:
            i = M.MODELS.index(m)
            p.iconst(6, i)
            p.if_(4, "EQ", 6, lambda i=i: p.iconst(5, i + 1), kind="i")
    p.if_(3, "LE", 12, plays, kind="i")


def _pick(p: Prog, X: M.Ctx) -> None:
    """C["pick"] = the slot + 1 whose filters run this block: the newest note's (a trig of its track this
    block), else the last pick while it still plays a filter machine, else the first such slot; 0: none"""
    p.iconst(0, 0)
    p.st(C["ps"], 0)
    p.st(C["first"], 0)
    p.iconst(0, 16)
    p.st(C["pcnt"], 0)

    def one():
        _is_a2(p, X, "ps", "ptr")

        def yes():
            p.ld(0, C["first"])

            def set_first():
                p.ld(8, C["ps"])
                p.iconst(9, 1)
                p.iop(8, 8, "+", 9)
                p.st(C["first"], 8)
            p.ifz(0, "EQ", set_first)
            p.ld(8, C["ps"])                     # its trig bit (frame +34, bit s: per voice slot)
            p.iconst(9, 16)
            p.iop(8, 8, "+", 9)
            p.iconst(7, 0)
            p.iop(6, 7, "-", 8)
            p.ld(0, TRIGW)
            lshr(p, 0, 0, 6)
            p.iconst(12, 1)
            p.iop(0, 0, "AND", 12)

            def newest():
                p.ld(8, C["ps"])
                p.iconst(9, 1)
                p.iop(8, 8, "+", 9)
                p.st(C["pick"], 8)
            p.ifz(0, "NE", newest)
        p.ifz(5, "NE", yes)
        p.ld(8, C["ps"])
        p.iconst(9, 1)
        p.iop(8, 8, "+", 9)
        p.st(C["ps"], 8)
    M.mloop(p, C["pcnt"], one)
    # the last pick must still play a filter machine
    p.ld(0, C["pick"])

    def check():
        p.iconst(9, 1)
        p.iop(0, 0, "-", 9)
        p.st(C["ps"], 0)
        _is_a2(p, X, "ps", "ptr")
        p.ifz(5, "EQ", lambda: (p.iconst(0, 0), p.st(C["pick"], 0)))
    p.ifz(0, "NE", check)
    p.ld(0, C["pick"])
    p.ifz(0, "EQ", lambda: (p.ld(8, C["first"]), p.st(C["pick"], 8)))


def _slot(p: Prog, X: M.Ctx) -> None:
    p.ld(0, C["s"])
    p.lsh(1, 0, 6)
    p.iconst(12, STATE)
    p.iop(1, 12, "+", 1)
    p.st(C["sp"], 1)
    _half16(p, 3, ROUTE, "s")
    p.st(C["tr"], 3)
    p.iconst(5, 0)                               # the model + 1; 0: none
    p.iconst(12, 15)

    def plays():
        _half16(p, 4, FTYPE, "s")                # 2026-11-12: the slot's own (the frame is per voice slot)
        p.iconst(12, TYPE0)
        p.iop(4, 4, "-", 12)                     # the model
        if SLIM and X.models == M.MODELS:        # (a2f-fast) all five built: 0..4 -> the model + 1, two compares
            p.iconst(6, 0)

            def low():
                p.iconst(6, len(M.MODELS) - 1)
                p.iconst(12, 1)
                p.if_(4, "LE", 6, lambda: p.iop(5, 12, "+", 4), kind="i")
            p.if_(4, "GE", 6, low, kind="i")
            return
        for m in X.models:
            i = M.MODELS.index(m)
            p.iconst(6, i)
            p.if_(4, "EQ", 6, lambda i=i: p.iconst(5, i + 1), kind="i")
    p.if_(3, "LE", 12, plays, kind="i")
    p.ld(0, C["sp"])
    p.seti(2, 0)

    def off():
        p.iconst(0, 0)
        p.sti(TAG, 2, 0)

    def on():
        p.st(C["ok"], 5)
        p.ldi(6, TAG, 2)
        p.ldi(7, TRK, 2)
        p.ld(8, C["tr"])
        p.iconst(9, 0)
        p.if_(6, "NE", 5, lambda: p.iconst(9, 1), kind="i")
        p.if_(7, "NE", 8, lambda: p.iconst(9, 1), kind="i")
        p.ifz(9, "NE", lambda: _fresh(p, 5))

        def work():
            p.ld(8, C["ok"])
            p.iconst(12, -1)
            p.iop(8, 8, "+", 12)
            p.st(X.C["model"], 8)
            _record(p)
            p.ld(0, C["s"])
            p.lsh(1, 0, 2)
            p.iconst(12, BUFFERS)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.ldi(0, 0, 1)
            p.st(C["bufb"], 0)
            slot_call(p, X, SLOT)
            p.ld(8, C["nfil"])                   # voices filtered, cumulative (the diagnostic page)
            p.iconst(9, 1)
            p.iop(8, 8, "+", 9)
            p.st(C["nfil"], 8)

        def dry():
            p.ld(8, C["ndry"])
            p.iconst(9, 1)
            p.iop(8, 8, "+", 9)
            p.st(C["ndry"], 8)

        def admitted():
            p.ld(8, C["ok"])
            if SLIM:                             # (a2f-fast) the bound 0 but for the admitted models: one compare each
                p.iconst(10, 0)
                for m in X.models:
                    if ADMIT[m]:
                        p.iconst(9, M.MODELS.index(m) + 1)
                        p.iconst(12, COST_BY_MODEL[m])
                        p.comp_iop_if(8, 9, "EQ", 10, 12, "+", 10)
                p.st(C["cost"], 10)
                _admit(p, work)
                return
            for m in X.models:
                i = M.MODELS.index(m)
                p.iconst(9, i + 1)
                p.if_(8, "EQ", 9, lambda m=m: (p.iconst(10, COST_BY_MODEL[m] if ADMIT[m] else 0), p.st(C["cost"], 10)), kind="i")
            _admit(p, work)
        if ONE_VOICE:
            p.ld(8, C["s"])
            p.iconst(9, 1)
            p.iop(8, 8, "+", 9)
            p.ld(7, C["pick"])
            p.if_(8, "EQ", 7, admitted, dry, kind="i")
        else:
            admitted()
    p.ifz(5, "EQ", off, on)


def body(p: Prog, X: M.Ctx) -> None:
    # 2026-11-29 (the User): TB-303 / JUNO / ANALOG 2 voices skip stock's filter 1 from the next block (the frame
    # copy's FILTER header -> 6; dnfw.waverider.ownfilter), first, whatever the models
    from ....waverider import ownfilter as OF
    OF.emit(p, C["s"], C["cnt"])
    if not X.models:                             # dnfw.builder: no model, no pass
        return
    p.iconst(0, 0)
    p.st(C["s"], 0)
    p.iconst(0, 16)
    p.st(C["cnt"], 0)
    G.ins_start(p, 0)                            # 2026-11-10: this pass's time apart (the guard's INS_ACC), out of the stock's tail
    if ONE_VOICE:
        _pick(p, X)
    p.iconst(0, 0)
    p.st(C["s"], 0)
    p.iconst(0, 16)
    p.st(C["cnt"], 0)

    def each():
        _slot(p, X)                              # (a slot's filters run only when picked and expected to end before the frame's deadline)
        from ....perc import program as PP       # 2026-11-20 (clip-inner): a clip of the slot's filters: its track
        PP.clip_note_track(p, C["tr"])
        p.ld(8, C["s"])
        p.iconst(9, 1)
        p.iop(8, 8, "+", 9)
        p.st(C["s"], 8)
    M.mloop(p, C["cnt"], each)


# -- 2.0 stage 4 family 4: the models as genies (design.GENIE_MODELS, dnfw.waverider.loader FILT_UNITS) ---------------------
# wr_a2f_half keeps its entry and its return word (HALF_RET): it picks the slot's model (the word model) and JUMPs to that
# model's genie table entry (wr_a2f_gt_<model>_run, a 48-bit JUMP to wr_a2f_gnone until the loader patches it to the unit);
# the unit runs the model's arm of models.half and returns through HALF_RET; wr_a2f_gnone returns at once, so a model with
# no lamp leaves the 16 samples as they came (unfiltered). Each unit is a program of its own (its leaf subroutines a2rc,
# a2th, a2lad its own copies: a2f.asm keeps none of them), emitted from no I-register bias as the copy was. Run mode (the
# model) runs half() itself: the units LIVE (loader.preloaded) are bit for bit the copy as it was
_UNITS: dict[str, str] = {}


def _genie_on(models) -> bool:
    from ....waverider import loader as LD
    return models is None and bool(DS.GENIE_MODELS) and LD.ENABLED and LD.FILT_UNITS == DS.GENIE_MODELS


def half_genie_copy(p: Prog, X: M.Ctx) -> None:
    """emit mode: wr_a2f_half as the models' dispatch: I12 kept in HALF_RET, the model's table entry, else none"""
    from ....waverider import loader as LD
    assert not p.run
    outer = p.ibias
    p.ibias = {}
    p.place(HALF)
    p.e(f"DM({imm(HALF_RET)}) = I12;")
    p.ld(0, X.C["model"])
    for m in LD.FILT_UNITS:
        p.iconst(1, M.MODELS.index(m))
        p.e("COMP(R0, R1);")
        p.jump("EQ", LD.gtab_label(m, "run"))
    p.place(f"wr_{p.prefix}_gnone")              # a model with no lamp, or no model: nothing (the samples pass unfiltered)
    p.e(f"I12 = DM({imm(HALF_RET)});")
    p.e("NOP;")                                   # (a DAG register loaded, then a jump through it: an instruction apart)
    p.e("JUMP (M14, I12);", "back to the caller")
    p.e("NOP;", "(never run: hwrules' BRANCH-WIN, a return right before the table)")
    p.place(f"wr_{p.prefix}_gtab")
    for name, step in LD.gtab_order("a2f"):
        p.place(LD.gtab_label(name, step))
        p.jump("", f"wr_{p.prefix}_gnone")
    p.ibias = outer
    p._mg = p._mv = None
    p.known.clear()


def unit_program(X: M.Ctx, model: str, prefix: str = "a2f") -> str:
    """genie MODEL's unit (u_<model>.asm): its entry, the model's arm of half from no bias, the return through HALF_RET,
    then its own leaf subroutines"""
    from ....perc import flow as _FLOW
    from ....waverider import loader as LD
    q = Prog("emit", prefix=f"{prefix}{LD.slug(model)}")
    q.raw(f"// {LD.span_name(model)}.asm -- the A2 filter model {model} as a genie's unit of the 2.0 loader (dnfw.waverider.loader")
    q.raw("// FILT_UNITS): called from a2f.asm's genie table once loaded. GENERATED by scripts/gen_inserts_asm.py with a2f.asm")
    q.raw("// from dnfw.engines.analog2.filters.program; do not edit by hand.")
    q.raw("")
    q.raw(".SECTION/PM seg_pmco;")
    q.raw("")
    q.place(LD.ins_entry_label(model, "run"))
    from ....voicechain import live as VC
    both = q.label("both") if VC.chain_on() else None
    if both:
        from . import twos
        q.ld(0, twos.COUNT)
        q.e("R0 = PASS R0;", "two lanes at once (FILTER 2's)")
        q.jump("NE", both)
    M.arm(model)(q, X)
    q.e(f"I12 = DM({imm(HALF_RET)});")
    q.e("NOP;")                                   # (a DAG register loaded, then a jump through it: an instruction apart)
    q.e("JUMP (M14, I12);", "back to half's caller (HALF_RET)")
    if both:
        q.place(both)
        twos.arm(q, model)
        q.e(f"I12 = DM({imm(HALF_RET)});")
        q.e("NOP;")
        q.e("JUMP (M14, I12);", "back to half's caller (HALF_RET)")
    q.emit_subs()
    return _FLOW.fold_text(q.text())


def _called_subs_only(p: Prog) -> None:
    """(family 4) only the leaf subroutines a line of this program jumps to: half_call's and slot_call's trial emissions
    register every subroutine the models call (a2rc, a2th, a2lad), which only the units run now (as
    dnfw.filter2.program._called_subs_only)"""
    import re
    called = {m.group(1) for ln in p.lines for m in re.finditer(rf"wr_{p.prefix}_sub_(\w+)", ln)}
    for name in [n for n in p.subs if n not in called]:
        del p.subs[name]
        p.sub_bias.pop(name, None)


def program(next_sw: int, models=None, prefix: str = "a2f") -> str:
    """the SHARC source: wr_a2f, then JUMP NEXT_SW (PING's wr_ping)"""
    X = ctx(models)
    p = Prog("emit", prefix=prefix)
    p.raw("// a2f.asm -- ANALOG 2's filters as filter machines (dnfw.engines.analog2.filters). GENERATED from")
    p.raw("// dnfw.engines.analog2.filters.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_a2f.;")
    p.raw("wr_a2f.:")
    body(p, X)
    if X.models:
        G.ins_end(p)
    p.jump_abs("", next_sw, "ping.asm's wr_ping, or FILTER 2's wr_f2cap, which JUMPs on to it")
    genie = X.models and _genie_on(models)
    _UNITS.clear()
    if X.models:
        if genie:
            half_genie_copy(p, X)
        else:
            M.half_copy(p, X, HALF, HALF_RET)
        slot_copy(p, X)
    if genie:
        _called_subs_only(p)
        from ....waverider import loader as LD
        _UNITS.update({LD.span_name(m): unit_program(X, m, prefix) for m in LD.FILT_UNITS})
    p.emit_subs()
    p.raw(".wr_a2f..end:")
    p.raw("      .type wr_a2f.,STT_FUNC;")
    # 2026-11-20 (DRUM's room): the R12 loads nothing reads, folded (dnfw.perc.flow)
    from ....perc import flow as _FLOW
    return _FLOW.fold_text(p.text())


def run(mem: Mem, models=None) -> Prog:
    p = Prog("run", mem=mem)
    body(p, ctx(models))
    return p


def sw(load: int = LOAD) -> int:
    return 0xB80000 + (load - 0x20000000) // 2
