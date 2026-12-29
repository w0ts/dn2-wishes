# SPDX-License-Identifier: GPL-3.0-or-later
"""CMP3's numbers: where it lives, its knobs' laws, the stock tables it reads (ported from Digiwerk's fx/mbcomp.c,
GPL-2.0-or-later, used under GPL-3.0-or-later; see dnfw.cmp3).

**The slot.** The master calls the stock compressor with `CJUMP 0xb8541d (DB)` at sw 0x1c215c and its two pushes
(R4 = its state 0x257ab0, R8 = its parameter struct 0x257964, R12 = the I/O descriptor 0x257e6c: +4 -> {in L, in R,
sidechain L, sidechain R}, +0xc -> {out L, out R}, 32 floats each); it comes back at sw 0x1c2163 (Digiwerk T6.4 1.2,
measured again by scripts/sharc_cmp3_step.py). A CMP3 build changes only that CJUMP's target, to wr_cmp3.

**Stage 1 places (2026-12-27): the runner's own.** The code, the parameter block and the state sit where neither stock
1.12's stream nor the base image loads anything (scripts/sharc_cmp3_step.py checks both); the build's places come with
the 2.1.x code room (ROOM211), and the ColdFire's words with the switch's UI.
"""

from __future__ import annotations

import math
import struct

FS = 48000
BLOCK = 32

# -- the slot ------------------------------------------------------------------------------------------------------
SITE_SW = 0x1C215C                       # the master: CJUMP 0xb8541d (DB), then its two pushes
BACK_SW = 0x1C2163                       # where the compressor returns to the master
SITE_STOCK = bytes.fromhex("0418b8001d54")   # (Digiwerk T6.4 1.2: the stock bytes of the CJUMP; checked on the image)
STOCK_COMP = 0xB8541D
STOCK_STATE = 0x257AB0
STOCK_PAR = 0x257964
IO = 0x257E6C                            # +4 -> {in L, in R, sc L, sc R}; +0xc -> {out L, out R}
STOCK_Y2 = 0x257C1C                      # the stock compressor's y2 (dB), what its gain-reduction meter reads

# -- the stock tables (Digiwerk T6.4 1.5; read in place: DM byte addresses) -----------------------------------------
TAB = 0x2CFDE0
TAB_RINV = TAB                           # 1/r for the stock ratios 1.5 2 3 4 6 8 16 20
TAB_ATK = TAB + 4 * 8                    # the attack one-pole's coefficient a knob value (0.1 .. 100 ms)
TAB_REL = TAB + 4 * 136                  # the release one-pole's (10 .. 2000 ms)
TAB_MIX = TAB + 4 * 264                  # MIX: wet T[m], dry T[127 - m]
TAB_SCF = TAB + 4 * 392                  # the side-chain filter's T a knob value (64: high-pass 20 Hz, neutral)
TAB_WORDS = 520
SCF_NEUTRAL = 64
GENIE = True                             # (2.2.0) a unit of the wish-fx lamp (dnfw.waverider.loader CMP3_UNITS), its host in the base

# -- the code: in a build a unit of the wish-fx lamp (dnfw.waverider.loader CMP3_UNITS), placed by the planner in the L2
# lamp pool; the base keeps only its host (cmp3.asm, dnfw.waverider.dsp CMP3_L2_LOAD). scripts/sharc_cmp3_step.py runs it
# in an image of its own, at a place of its own (CODE_L2 there)
# -- the build's L1 places (2.2.0, the User 2026-12-28: "split it in two holes"; docs/memmap.json). The parameter block and
# the words in L1 block 2's free run after MD's P-I lines' last user (0x301800 .. 0x301A80: no object's footprint touches it,
# docs/memmap-footprint.json); the block's buffers in the F4 claim's unused tail (dnfw.perc.pairs: used to 0x2E2980)
PAR = 0x301800                           # the parameter block: the unit copies it from the READY page (READY_OFF) on change
STATE = PAR + 0x60                       # the words (PERSIST, then the block's derived values and the register saves)
BUFS = 0x2E2980                          # the block's buffers (13 x 128 B), to 0x2E3000 (the inserts' state)

# -- the parameter block (int words, as the ColdFire will send them) -------------------------------------------------
MAGIC = 0x434D5033                       # "CMP3": CMP3 on; any other word: the stock compressor
BAND_KNOBS = ("THR", "RAT", "ATK", "REL", "MUP", "MIX")
PAR_NAMES = ["magic", "xlo", "xhi"] + [f"{k.lower()}{b}" for b in range(3) for k in BAND_KNOBS] + ["scf"]   # (2.2.0) SCF last: stock's knob G, the detectors' filter for all three bands
P = {n: PAR + 4 * k for k, n in enumerate(PAR_NAMES)}
PAR_BYTES = 4 * len(PAR_NAMES)
KNOB_TOP = {"SCF": 127, "THR": 127, "RAT": 8, "ATK": 127, "REL": 127, "MUP": 127, "MIX": 127, "XLO": 127, "XHI": 127}
# Digiwerk's defaults (fx/mbcomp.c mbcomp_init, the Mac tools'): every band -20 dB 2:1, ATK 40 (10 ms), REL 44, no
# makeup, wet; crossovers 196 Hz and 2.61 kHz
DEFAULTS = {"xlo": 68, "xhi": 44, "scf": SCF_NEUTRAL, **{f"{k.lower()}{b}": v for b in range(3)
                                    for k, v in zip(BAND_KNOBS, (85, 2, 40, 44, 0, 127))}}

# -- the state (float words unless named) ----------------------------------------------------------------------------
# kept from block to block (PERSIST), cleared by a fresh start; then the block's derived values and buffers
_FILT = [f"{n}{c}" for c in range(2) for n in ("p1", "p2", "q1", "q2", "u1", "u2", "v1", "v2", "w1", "w2")]
_DET = [f"{n}{b}" for b in range(4) for n in ("xl", "yl", "xr", "yr")]      # band 3: the key's
_ENV = [f"{n}{b}" for b in range(3) for n in ("y1", "y2", "mk", "mw", "md")]
PERSIST = _FILT + _DET + _ENV + ["lflo", "lfhi"]
_DERIVED = ([f"{n}{b}" for b in range(3) for n in ("thr", "q", "ca", "ca1", "cr", "cr1", "mks", "tmk", "tw", "td")]
            + ["la1", "la2", "la3", "ha1", "ha2", "ha3", "tlo", "thi", "sb0", "sp",
               "pinl", "pinr", "pscl", "pscr", "poutl", "poutr"])
# (2.2.0) "seen": the block counter (BLOCKS) at the last block CMP3 ran, so a gap (the unit not LIVE, or the stock path)
# starts it fresh; "pgen": the READY page's change word at the last copy of the parameter block
_WORDS = (PERSIST + ["fresh", "key", "peak", "went", "seen", "pgen"] + _DERIVED
          + [f"sv{k}" for k in range(16)] + [f"svi{i}" for i in (0, 1, 2, 3, 4, 12)] + ["sva"])
C = {n: STATE + 4 * k for k, n in enumerate(_WORDS)}
WORDS_END = STATE + 4 * len(_WORDS)
BUF_NAMES = ("lo0", "lo1", "md0", "md1", "hi0", "hi1", "g0", "g1", "g2", "d0", "d1", "d2", "key")
BUF = {n: BUFS + 4 * BLOCK * k for k, n in enumerate(BUF_NAMES)}
BUFS_END = BUFS + 4 * BLOCK * len(BUF_NAMES)
SPANS = ((STATE, WORDS_END), (BUFS, BUFS_END))     # the state's two L1 runs [lo, hi)
STATE_BYTES = sum(hi - lo for lo, hi in SPANS)
assert PAR + PAR_BYTES <= STATE and WORDS_END <= 0x301A80 and BUFS_END <= 0x2E3000, (hex(WORDS_END), hex(BUFS_END))


def state_addrs() -> list[int]:
    """every word of the state, both runs"""
    return [a for lo, hi in SPANS for a in range(lo, hi, 4)]


# -- (2.2.0) the ColdFire's words: 23 in the pool's READY page after the mixer box's (dnfw.waverider.mbx.pool_off; K_READY
# zeroes the page at every boot, so a DSP with no words yet sees gen 0 and no MAGIC: the stock compressor), sent by
# csrc/sampler/link.c: +0 the change word (gen, never 0 once sent), +4 .. the 22 words of the parameter block (PAR_NAMES)
READY_WORDS = 1 + len(PAR_NAMES)
BLOCKS = 0x2DE118                        # block_count.asm's count (dnfw.waverider.dsp COUNT_DM; dnfw.rift.walk BLOCKS)


def ready_off() -> int:
    from ..sampler import machines as SM
    from ..waverider import mbx
    off = mbx.pool_off() + 4 * mbx.POOL_WORDS
    assert off + 4 * READY_WORDS <= SM.TABLE_READY + 512, hex(off)
    return off


def ready_ddr() -> int:
    from ..waverider import dsp
    return dsp.SMP_POOL_DDR + ready_off()


def ready_words(par: dict[int, int], gen: int) -> dict[int, int]:
    """the READY page's 23 words (DDR address -> word) for the parameter block PAR (par_words' form) and change word GEN"""
    at = ready_ddr()
    return {at: gen & 0xFFFFFFFF, **{at + 4 + 4 * k: par[P[n]] for k, n in enumerate(PAR_NAMES)}}


# -- the ColdFire's record (csrc/cmp3/cmp3.c cmp3_rec; stored per project, csrc/inserts/store.c's 'CMP3' block) ----------
# TYPE (0 STOCK, 1 CMP3), XLO, XHI, the three bands' THR RAT ATK REL MUP MIX, then page 1's six values when TYPE turned to
# CMP3 (the references of the offset rule), in BAND_KNOBS' order: 27 bytes, a pad byte to 28 (seven words)
TYPE_STOCK, TYPE_CMP3 = 0, 1
REC_BYTES = 28
REC_TYPE, REC_XLO, REC_XHI, REC_BAND, REC_REF = 0, 1, 2, 3, 3 + 3 * len(BAND_KNOBS)
assert REC_REF + len(BAND_KNOBS) == 27


def record_defaults() -> bytes:
    """a NEW project's record, and a project's saved before (STOCK, DEFAULTS; the references 0)"""
    r = bytearray(REC_BYTES)
    r[REC_XLO], r[REC_XHI] = DEFAULTS["xlo"], DEFAULTS["xhi"]
    for b in range(3):
        for k, n in enumerate(BAND_KNOBS):
            r[REC_BAND + len(BAND_KNOBS) * b + k] = DEFAULTS[f"{n.lower()}{b}"]
    return bytes(r)


def effective(rec: bytes, page1: dict[str, int]) -> dict[str, int]:
    """the offset rule: each band's value moved by page 1's (PAGE1: THR RAT ATK REL MUP MIX SCF, stock's knobs) change
    since its reference, held at the band's ends (RAT 0..8, the rest 0..127) -> the knobs par_words takes"""
    out = {"xlo": rec[REC_XLO], "xhi": rec[REC_XHI], "scf": page1["SCF"]}
    for b in range(3):
        for k, n in enumerate(BAND_KNOBS):
            v = rec[REC_BAND + len(BAND_KNOBS) * b + k] + page1[n] - rec[REC_REF + k]
            out[f"{n.lower()}{b}"] = min(max(v, 0), KNOB_TOP[n])
    return out

# -- the knobs' laws (Digiwerk's, fx/mbcomp.c / mbcomp.h) ------------------------------------------------------------
LOG2_PER_DB = 0.16609640                 # 1 / 6.0205999
DB_PER_LOG2 = 6.0205999
MUP_LOG2 = 4.0                           # 0 .. +24.08 dB
LOG2_30 = math.log2(30.0)                # the low/mid crossover: 30 Hz x (1000/30)^(v/127)
XLO_OCT = math.log2(1000.0 / 30.0)
LOG2_1000 = math.log2(1000.0)            # the mid/high crossover: 1 kHz x 16^(v/127)
XHI_OCT = 4.0
XO_A = 0.98347                           # the crossovers' glide a block (tau 40 ms at 1,500 blocks a second)
K_BW = 1.4142136                         # 1/Q: Butterworth, two in series = Linkwitz-Riley 4th order
MIX_C = 0.995                            # the stock MIX one-pole (state word 0x3f7eb852)
FC_LO, FC_HI = 10.0, 0.45 * FS
GUARD = 0x45800000                       # |out| at 2^12 (+72 dBFS) or a NaN: a silent block and a fresh start
UNDENORM = 1e-18
# the per-sample polynomials (Digiwerk's MB_LOG2, degree 4, and MB_EXP2, degree 3: the octave's ends exact)
LOG2_C = (1.4387257, -0.67778403, 0.32118902, -0.082130730)     # t, t^2, t^3, t^4 (Horner from the top)
EXP2_C = (0.69542432, 0.22630768, 0.078267969)                  # f, f^2, f^3
# sin and cos on 0 .. pi/2, Taylor to x^11 / x^10 (fxmath.h fx_sin_q / fx_cos_q)
SIN_C = (1.0, -1.0 / 6.0, 1.0 / 120.0, -1.0 / 5040.0, 1.0 / 362880.0, -1.0 / 39916800.0)
COS_C = (1.0, -0.5, 1.0 / 24.0, -1.0 / 720.0, 1.0 / 40320.0, -1.0 / 3628800.0)
RECIP_MAGIC = 0x7EF311C3                 # 1/x: the bit guess, then NEWTON steps (as dnfw.fdn8.ref)
NEWTON = 3


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def table_words(read) -> dict[int, int]:
    """the stock table block, address -> word, through READ(address) (the image's memory)"""
    return {TAB + 4 * k: read(TAB + 4 * k) & 0xFFFFFFFF for k in range(TAB_WORDS)}


def stock_tables(section7: bytes) -> dict[int, int]:
    """the table block from stock 1.12's section 7 (its stored data: DM byte address + 0x28000000 in the stream)"""
    from ..image import bootstream
    raw = bootstream.read_span(section7, 0x28000000 + TAB, 4 * TAB_WORDS)
    return {TAB + 4 * k: struct.unpack_from("<I", raw, 4 * k)[0] for k in range(TAB_WORDS)}


def par_words(knobs: dict[str, int] | None = None, on: bool = True) -> dict[int, int]:
    """the parameter block for KNOBS (names of PAR_NAMES; the rest DEFAULTS), MAGIC when ON"""
    k = {**DEFAULTS, **(knobs or {})}
    out = {P["magic"]: MAGIC if on else 0}
    for n in PAR_NAMES[1:]:
        out[P[n]] = int(k[n]) & 0xFFFFFFFF
    return out


def xlo_hz(v: float) -> float:
    return 30.0 * (1000.0 / 30.0) ** (v / 127.0)


def xhi_hz(v: float) -> float:
    return 1000.0 * 16.0 ** (v / 127.0)
