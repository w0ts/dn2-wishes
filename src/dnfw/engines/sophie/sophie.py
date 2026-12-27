"""SOPHIE: percussive metal, pipes and kicks, a port of Matt Estela's Schwung Sophie
(github.com/mestela/schwung-sophie, src/dsp/sophie.c, MIT; THIRD-PARTY.md) to a Monomachine-style
machine slot (docs/design/machines/sophie.md).

One voice per track, at 44.1 kHz as Sophie runs (no oversampling, no decimator): a carrier,
three modulators, a pitch envelope, a metal envelope, an amplitude envelope (its own DCAY,
inside the DN2's amp envelope), operator feedback and per-hit noise; then the crusher and the
soft clip. Sophie's per-pad filter, drive, ring delay, level and its second page (metal decay,
feedback mode, tail mode) are left to the DN2's track (filter, overdrive) or out: this is
Sophie's Raw feedback, Hit tail and its original metal contour (metal decay 0).

Phases are kept in turns (0..1) where Sophie keeps radians; a modulation of r radians is
r / 2 pi turns. Sines are the PERC sine table (256 a turn, linear), exp2 PERC's table, and a
division is PERC's reciprocal (dnfw.perc.machines).

MODL (seven choices): FUSE, STAK, SPLT, SHRD, PIPE, BOOM (Sophie's models 0..5), KICK (Sophie's
pad-1 kick topology with model 0). State: S0.. below; per-half values from the knobs after them.
Parameters: DCAY COLR METL FBK SWEP CRSH TUNE MODL (2026-11-11, the User: the engine on page 1 knob H on every
machine with engines, as MACHINEDRUM's TYPE; MODL and TUNE swapped places, old projects not converted).
"""

from __future__ import annotations

import math

from ...md import core as MK
from ...mnm import core as C
from ...perc.dsl import Prog

NAME, ID = "SOPHIE", 64
PNAMES = ("DCAY", "COLR", "METL", "FBK", "SWEP", "CRSH", "TUNE", "MODL")
TUNE_K, MODL_K = 6, 7                                                      # their places (G, H)
MODELS = ("FUSE", "STAK", "SPLT", "SHRD", "PIPE", "BOOM", "KICK")
FUSE, STAK, SPLT, SHRD, PIPE, BOOM, KICK = range(7)
# Sophie's factory snare-ish start: decay 0.24 s, color 52, metal 76, feedback 18, sweep 28,
# crush 30 (pad 3), FUSE, in tune
DEFAULTS = (61, 66, 97, 23, 82, 38, 64, 9)   # MODL 9: the middle of FUSE's knobs, where fmt.c's quantiser stores the
                                             # first engine (mnm_rep); 0 was stored as 7 on record 240 (2026-11-11)

SR = 44100.0
TAU = 2.0 * math.pi
DEC_LO, DEC_HI = 0.03, 4.0                       # DCAY's range (s), exponential
AMP_END = 0.00012                                # the amplitude envelope's end
PMUL = math.exp(-1.0 / (0.028 * SR))             # the pitch envelope (the kick's 0.075 s)
PMUL_KICK = math.exp(-1.0 / (0.075 * SR))
MMUL = math.exp(-1.0 / (0.135 * SR))             # the metal envelope (Sophie's 135 ms)
SEED = 0x534F5048

# state (slot words S0..): phases (turns), envelopes, feedback and noise, crusher, on
(S_CAR, S_M1, S_M2, S_M3, S_AMP, S_PEN, S_MEN, S_ATK, S_AMUL, S_FBZ, S_NZ, S_RNG, S_CH, S_CC,
 S_ON, S_BASE) = range(16)
# per half, from the knobs (slot words, after the state)
(D_COL, D_MET, D_FBK, D_M25, D_SWP, D_R1, D_R2, D_R3, D_IX0, D_IX1, D_MOD, D_RDIV, D_LEV,
 D_ILEV, D_PMUL, D_NZK) = range(16, 32)
# per sample scratch (slot words)
(T_B, T_IDX, T_M1, T_M2, T_M3, T_OUT, T_INC, T_CNT) = range(32, 40)


def _pm():
    from ...perc import machines as PM
    return PM


def _ld(p: Prog, d: int, k: int) -> None:
    C.st(p, d, k)


def _sv(p: Prog, k: int, s: int) -> None:
    C.sts(p, k, s)


# 2026-11-21 (eng-simd): the sample loop's constants as words of an L1 row read through I2 (plk.KTab), so a constant's
# load is a move on the compute before it, not an instruction of its own; the same values, bit for bit. A constant
# not in the row is loaded as before. _KT[0] is the row while the sample loop is emitted (half), else None.
_KT: list = [None]
KT_VALUES = (MMUL, 0.000001, 1.0, 0.085, AMP_END, 0.0, 18.0 / SR, 18000.0 / SR, 1.4, -1.0, 2.0 / 16777215.0, ("i", 0xFFFFFF), ("i", -1),
             ("i", 1), ("i", 2), ("i", 3), ("i", 4), ("i", 5), ("i", 6),
             2.2, 1.0 / TAU, -0.08, 0.86, 0.08, 0.14, 128.0 / 127.0, 1.35 / TAU, 0.18 / TAU, 0.18, 0.035, 0.012)


def _kt_has(v) -> bool:
    from ...perc.dsl import bits, f32
    kt = _KT[0]
    if kt is None:
        return False
    w = (v[1] & 0xFFFFFFFF) if isinstance(v, tuple) else bits(f32(v))
    return w in kt.words


def _k(p: Prog, d: int, x: float) -> None:
    if _kt_has(x):
        _KT[0].ld(p, d, x)
    else:
        p.fconst(d, x)


def _ki(p: Prog, d: int, n: int) -> None:
    if _kt_has(("i", n)):
        _KT[0].ld(p, d, ("i", n))
    else:
        p.iconst(d, n)


def _mulk(p: Prog, d: int, a: int, x: float, t: int = 12) -> None:
    _k(p, t, x)
    p.fop(d, a, "*", t)


def _addk(p: Prog, d: int, a: int, x: float, t: int = 12) -> None:
    _k(p, t, x)
    p.fop(d, a, "+", t)


def _unit(p: Prog, d: int, k: int) -> None:
    """Fd = parameter k as 0..1 (knob / 127)."""
    C.par(p, d, k)
    _mulk(p, d, d, 128.0 / 127.0)


SIN_FAST = True                                  # engines-fast (2026-11-29): _sinw_body, its constants from the row
# v16 (2026-12-25, 16 voices): the sine, reciprocal and exp2 bodies written out where the sample loop runs them on every
# path of the target models (FUSE, SHRD, PIPE, BOOM) and on every model's shared path (m1, m2, both soft clips, the sweep),
# instead of a call: the same instructions on the same operands, without the call's four and its two jumps (one of them
# the return through I12, an indirect jump). STAK, SPLT, KICK and m3 still call so_sinw. False: the calls as before.
INLINE = True
# v16 (2026-12-25): exp2 written out too: its body reads PERC's exp2 table (dsp.PERC_EXP2_DM) by address, through lamp
# ABI 1.1's import of it (imports.PERC_EXP2, the User: 1.1 is not released, so it may still grow). A tree without that
# import (DN2_CHAIN=0 or DN2_STEREO=0: ABI 1.0) keeps PERC's call (exp2_inline). False: PERC's call everywhere.
INLINE_EXP2 = True
# 2.1 (2026-12-26, sophiefast; the User: 16 voices of KICK and STAK, "2.1, if bit exact"): the sines v16 left as calls
# written out too: STAK's three operators and m3, SPLT's two and m3, KICK's body, fold and texture. The same body on the
# same operands as so_sinw's, without the call's instructions and its two jumps (the return through I12). With it no
# path of the sample loop calls so_sinw, so its copy is not emitted. False: those sines call so_sinw as before.
INLINE_REST = True


def exp2_inline() -> bool:
    """the written-out exp2: INLINE, INLINE_EXP2 and the base's import of the table (a 1.0 tree has none)"""
    from ...waverider import imports as IM
    return INLINE and INLINE_EXP2 and IM.PERC_EXP2 in IM.NAMES


class _KTab64:
    """engines-fast (2026-11-29): plk.KTab's row with I2 at its word 32 (offsets -32..31: 64 words, plk's 32 a pool
    are too few for the sine's three more). The same words, the same loads."""

    def __init__(self, base: int, ic: int, values) -> None:
        from ...perc.dsl import bits, f32
        self.base, self.ic = base, ic
        self.words = []
        for v in values:
            w = (v[1] & 0xFFFFFFFF) if isinstance(v, tuple) else bits(f32(v))
            if w not in self.words:
                self.words.append(w)
        assert len(self.words) <= 64, "a pool's offsets stay in -32..31"

    def write(self, p: Prog) -> None:
        p.iconst(0, self.base + 4 * 32)
        p.seti(self.ic, 0)
        for k, w in enumerate(self.words):
            p.iconst(12, w)
            p.sti(k - 32, self.ic, 12)

    def ld(self, p: Prog, d: int, v) -> None:
        from ...perc.dsl import bits, f32
        w = (v[1] & 0xFFFFFFFF) if isinstance(v, tuple) else bits(f32(v))
        p.ldi(d, self.words.index(w) - 32, self.ic)


def _sinw_body(p: Prog, kt, base: int, pos: bool = False) -> None:
    """F15 = sin(2 pi F15), any F15: PERC's sin_(wrap=True) (frac, then interp on the 256-a-turn table), the same
    operations on the same operands: frac's `x < float(trunc x)` test as the sign of x - float(trunc x) (exact, so
    the same test) and the - 1 as a conditional compute (no jump); interp's constants (256, 0, 256 - 0.001, the
    table) from the row KT through I2, each a move on the compute before it. POS: F15 is never below 0, so trunc is
    floor and the test (which would never take its - 1) is left out. Clobbers R0-R3, R12, R13, I1."""
    p.trunc(0, 15)
    p.float0(1, 0)
    if not pos:
        kt.ld(p, 12, 1.0)                        # (rides on the FLOAT)
        p.fop(13, 15, "-", 1)
        p.fop_if("LT", 1, 1, "-", 12)            # floor
    p.fop(15, 15, "-", 1)                        # frac
    kt.ld(p, 12, 256.0)
    p.fop(15, 15, "*", 12)
    if not SIN_NOMAX:
        kt.ld(p, 12, 0.0)
        p.fop(15, 15, "MAX", 12)
    kt.ld(p, 12, 256.0 - 0.001)
    p.fop(15, 15, "MIN", 12)
    p.trunc(0, 15)
    kt.ld(p, 12, ("i", base))
    p.float0(1, 0)
    p.lsh(0, 0, 2)
    p.iop(0, 12, "+", 0)
    p.seti(1, 0)
    p.ldi(2, 0, 1)
    p.fop(1, 15, "-", 1)
    p.ldi(3, 1, 1)
    p.fop(3, 3, "-", 2)
    p.fop(3, 1, "*", 3)
    p.fop(15, 2, "+", 3)


def _exp2_body_kt(p: Prog, kt, base: int) -> None:
    """F15 = 2^F15: PERC's exp2 body (dnfw.perc.machines._exp2_body and interp), the same operations on the same operands,
    its constants (16, the scale 16, 0, the top, the table) read from the row KT. Clobbers R0-R3, R12, I1."""
    PM = _pm()
    kt.ld(p, 12, -PM.EXP2_LO)
    p.fop(15, 15, "+", 12)
    kt.ld(p, 12, float(PM.EXP2_STEPS))
    p.fop(15, 15, "*", 12)
    kt.ld(p, 12, ("i", 0))
    p.fop(15, 15, "MAX", 12)
    kt.ld(p, 12, float(PM.EXP2_N - 1) - 0.001)
    p.fop(15, 15, "MIN", 12)
    p.trunc(0, 15)
    p.float0(1, 0)
    p.lsh(0, 0, 2)
    kt.ld(p, 12, ("i", base))
    p.iop(0, 12, "+", 0)
    p.seti(1, 0)
    p.ldi(2, 0, 1)
    p.fop(1, 15, "-", 1)
    p.ldi(3, 1, 1)
    p.fop(3, 3, "-", 2)
    p.fop(3, 1, "*", 3)
    p.fop(15, 2, "+", 3)


def exp2(p: Prog, L: C.Layout, d: int, x: int) -> None:
    """Fd = 2^Fx (PERC's exp2): written out from the row in the sample loop (INLINE), else PERC's call. Clobbers R0-R3,
    R12, R15, I1 (I12 too as a call)."""
    kt = _KT[0]
    if not (exp2_inline() and SIN_FAST and kt is not None):
        _pm().exp2(p, L.perc, d, x)
        return
    if x != 15:
        p.fpass(15, x)
    _exp2_body_kt(p, kt, L.perc.T["exp2"])
    if d != 15:
        p.fpass(d, 15)


def _exp2_row(L: C.Layout) -> tuple:
    """the row's words _exp2_body_kt reads (exp2_inline), none otherwise"""
    if not exp2_inline():
        return ()
    PM = _pm()
    return (-PM.EXP2_LO, float(PM.EXP2_STEPS), ("i", 0), float(PM.EXP2_N - 1) - 0.001, ("i", L.perc.T["exp2"]))


# v16 (2026-12-25): the sine's MAX(frac x 256, 0) dropped: frac = x - f is never below 0 (f = trunc x, less 1 exactly
# when x - f < 0, so f <= x and x - f rounds to >= 0; x - f = 0 gives +0 or -0, and both read entry 0 the same), so the
# MAX never changes its operand. The MIN stays (x - f rounds up to 1.0 for a tiny negative x). False: the MAX as before.
SIN_NOMAX = True


def _recip_body(p: Prog, kt) -> None:
    """F15 = 1 / F15: PERC's recip (the seed 0x7ef311c7 - bits, three Newton steps), the same operations, the seed
    and the 2.0s read from the row KT (moves on the computes before them). Clobbers R12-R14."""
    kt.ld(p, 12, ("i", 0x7EF311C7))
    p.iop(14, 12, "-", 15)
    for n in range(3):
        p.fop(13, 15, "*", 14)
        kt.ld(p, 12, 2.0)
        p.fop(13, 12, "-", 13)
        p.fop(15 if RECIP_F15 and n == 2 else 14, 14, "*", 13)
    if not RECIP_F15:
        p.fpass(15, 14)


def sinw(p: Prog, L: C.Layout, d: int, x: int, inline: bool = False, pos: bool = False) -> None:
    """Fd = sin(2 pi Fx), any Fx; INLINE (with the module's INLINE): the body written out, no call. POS: Fx is never
    below 0 (the carrier's phase alone, WRAP_POS), so a written-out body leaves out floor's test (SIN_POS). Clobbers
    R0-R3, R12, R15, I1, I12."""
    kt = _KT[0]
    if not (SIN_FAST and kt is not None):
        _pm().sin_(p, L.perc, d, x, wrap=True)
        return
    if x != 15:
        p.fpass(15, x)
    base = L.perc.sin
    if (inline or INLINE_REST) and INLINE:
        _sinw_body(p, kt, base, pos and SIN_POS and WRAP_POS)
    else:
        p.call("so_sinw", lambda: _sinw_body(p, kt, base))
    if d != 15:
        p.fpass(d, 15)


def frac(p: Prog, x: int) -> None:
    """Fx = x - floor(x). Clobbers R0, R1, R12 (R13 in the sample loop)."""
    kt = _KT[0]
    if not (SIN_FAST and kt is not None):
        _pm().frac(p, x)
        return
    p.trunc(0, x)                                # (engines-fast: PERC's frac, the test as _sinw_body's, no jump)
    p.float0(1, 0)
    kt.ld(p, 12, 1.0)
    p.fop(13, x, "-", 1)
    p.fop_if("LT", 1, 1, "-", 12)
    p.fop(x, x, "-", 1)


def softclip(p: Prog, d: int, x: int) -> None:
    """Fd = x / (1 + |x|) (INLINE: the reciprocal written out). Clobbers R4, R5, R12-R15, I12; d, x not R4/R5/R15."""
    if CLIP_ABS:
        p.fabs_(4, x)                            # |x|
    else:
        _k(p, 4, 0.0)
        p.fop(4, 4, "-", x)
        p.fop(4, 4, "MAX", x)                    # |x|
    _addk(p, 15, 4, 1.0)                         # (perf, 2026-11-12: in and out through F15, no copies)
    p.fpass(5, x)
    kt = _KT[0]
    if SIN_FAST and kt is not None and INLINE:
        _recip_body(p, kt)
    elif SIN_FAST and kt is not None:            # (engines-fast: PERC's recip body, its constants from the row)
        p.call("so_recip", lambda: _recip_body(p, kt))
    else:
        _pm().recip(p, 15, 15)
    p.fop(d, 5, "*", 15)


def noise(p: Prog, d: int) -> None:
    """Fd = the voice's xorshift32 as Sophie's noise_bipolar (24 bits, -1..1).
    Clobbers R0, R1, R12."""
    _ld(p, 0, S_RNG)
    p.lsh(1, 0, 13)
    p.xor(0, 0, 1, 12)
    p.lsh(1, 0, -17)
    p.xor(0, 0, 1, 12)
    p.lsh(1, 0, 5)
    p.xor(0, 0, 1, 12)
    _sv(p, S_RNG, 0)
    _ki(p, 12, 0xFFFFFF)
    p.iop(0, 0, "AND", 12)
    _ki(p, 12, 0)
    p.float_(d, 0, 12)
    _mulk(p, d, d, 2.0 / 16777215.0)
    _addk(p, d, d, -1.0)


def exact(A: int, F: int, knobs, pre: int = 0) -> dict:
    """no Monomachine increments: SOPHIE takes its pitch from VW pitch (pitch below)"""
    return {}


def init(p: Prog, L: C.Layout) -> None:
    MK.zero_words(p, 0, S_BASE + 1)
    p.iconst(0, SEED)
    _sv(p, S_RNG, 0)


def trig(p: Prog, L: C.Layout) -> None:
    """A hit: the phases restart (two modulators a little apart), the envelopes at full; the amplitude envelope's
    rate from DCAY is `live_coefs`' (2026-11-20: run after the trig, and again on the voice's turn while it rings)."""
    p.fconst(0, 0.0)
    for k in (S_CAR, S_M1, S_ATK, S_FBZ, S_NZ, S_CH):
        _sv(p, k, 0)
    p.iconst(0, 0)
    _sv(p, S_CC, 0)
    p.fconst(0, 1.0)
    for k in (S_AMP, S_PEN, S_MEN):
        _sv(p, k, 0)
    noise(p, 2)
    _mulk(p, 2, 2, 0.12 / TAU)
    _sv(p, S_M2, 2)
    noise(p, 2)
    _mulk(p, 2, 2, 0.08 / TAU)
    _sv(p, S_M3, 2)
    p.iconst(0, 1)
    _sv(p, S_ON, 0)


def live_coefs(p: Prog, L: C.Layout) -> None:
    """2026-11-20 (live knobs): the amplitude envelope's rate from DCAY, at a trig (after it, in the render) and on
    the voice's turn (dnfw.md.voice.live_turn, ~94 Hz): DCAY follows modulation and p-locks while a hit rings."""
    # decay = 0.03 x 2^(DCAY log2(4 / 0.03)) s; the envelope falls to AMP_END in that time:
    # amul = 2^(log2(AMP_END) / (decay x SR)) = e^y, y = ln(AMP_END) / (decay x SR), small
    _unit(p, 4, 0)
    _mulk(p, 4, 4, math.log2(DEC_HI / DEC_LO))
    _pm().exp2(p, L.perc, 4, 4)
    _mulk(p, 4, 4, DEC_LO * SR)
    _pm().recip(p, 4, 4)
    _mulk(p, 4, 4, math.log(AMP_END))           # y, -0.007..0
    p.fpass(5, 4)
    _mulk(p, 6, 4, 1.0 / 6.0)
    _addk(p, 6, 6, 0.5)
    p.fop(6, 6, "*", 5)
    _addk(p, 6, 6, 1.0)
    p.fop(6, 6, "*", 5)
    _addk(p, 6, 6, 1.0)                          # 1 + y + y^2/2 + y^3/6
    _sv(p, S_AMUL, 6)


def pitch(p: Prog, L: C.Layout) -> None:
    """S_BASE = the note's frequency in turns a sample: 440 x 2^((note - 69 + TUNE) / 12),
    TUNE -24..+24 semitones (64 in tune), 20..10000 Hz as Sophie."""
    C.vw(p, 1, "pitch")
    C.par(p, 2, TUNE_K)
    _mulk(p, 2, 2, 48.0)
    _addk(p, 2, 2, -24.0)                        # TUNE: knob x 48 / 128 - 24
    p.fop(1, 1, "+", 2)
    _addk(p, 1, 1, -69.0)
    _mulk(p, 1, 1, 1.0 / 12.0)
    _pm().exp2(p, L.perc, 1, 1)
    _mulk(p, 1, 1, 440.0)
    _k(p, 12, 20.0)
    p.fop(1, 1, "MAX", 12)
    _k(p, 12, 10000.0)
    p.fop(1, 1, "MIN", 12)
    _mulk(p, 1, 1, 1.0 / SR)
    _sv(p, S_BASE, 1)


def _params(p: Prog, L: C.Layout) -> None:
    """The per-half values from the knobs (Sophie's Live tail without its slew)."""
    PM = _pm()
    _unit(p, 4, 1)                               # color
    _sv(p, D_COL, 4)
    _unit(p, 5, 2)                               # metal
    _sv(p, D_MET, 5)
    _unit(p, 6, 3)                               # feedback
    _mulk(p, 7, 5, 10.0)
    _addk(p, 7, 7, 2.0)
    p.fop(6, 6, "*", 7)
    _mulk(p, 6, 6, 1.0 / TAU)                    # feedback x (2 + 10 metal), in turns
    _sv(p, D_FBK, 6)
    _mulk(p, 6, 5, 2.5 / TAU)                    # m1's depth into m2 (turns)
    _sv(p, D_M25, 6)
    p.fop(6, 5, "*", 5)                          # metal^2: index = metal^2 (8 + 18 b) rad
    _mulk(p, 7, 6, 8.0 / TAU)
    _sv(p, D_IX0, 7)
    _mulk(p, 7, 6, 18.0 / TAU)
    _sv(p, D_IX1, 7)
    # MODL: the choice (knob x 7) >> 7, as the page's (fmt.c mnm_ch)
    C.knob(p, 0, MODL_K)
    p.lsh(1, 0, 3)
    p.iop(0, 1, "-", 0)                          # knob x 7
    p.lsh(0, 0, -7)
    _sv(p, D_MOD, 0)
    # the sweep's range and the pitch envelope by topology (the kick's own)
    C.par(p, 7, 4)
    _mulk(p, 7, 7, 2.0)
    _addk(p, 7, 7, -1.0)                         # SWEP: -1..1
    p.iconst(1, KICK)

    def kick():
        _mulk(p, 8, 7, 2.5)
        p.fconst(9, PMUL_KICK)

    def other():
        _mulk(p, 8, 7, 4.5)
        p.fconst(9, PMUL)
    p.if_(0, "EQ", 1, kick, other, kind="i")
    _sv(p, D_SWP, 8)
    _sv(p, D_PMUL, 9)
    # the ratios (deliberately non-integer: COLR moves through the clang zones)
    p.fop(8, 4, "*", 4)
    _mulk(p, 8, 8, 7.6)
    _addk(p, 8, 8, 0.47)                         # r1
    p.iconst(1, PIPE)
    p.if_(0, "EQ", 1, lambda: (_mulk(p, 8, 4, 6.0), _addk(p, 8, 8, 1.31)), kind="i")
    p.iconst(1, BOOM)
    p.if_(0, "EQ", 1, lambda: (_mulk(p, 8, 4, 4.2), _addk(p, 8, 8, 0.60)), kind="i")
    _sv(p, D_R1, 8)
    _mulk(p, 8, 4, 11.17)
    _addk(p, 8, 8, 1.31)
    _sv(p, D_R2, 8)
    p.fconst(8, 1.0)
    p.fop(8, 8, "-", 4)
    _mulk(p, 8, 8, 15.73)
    _addk(p, 8, 8, 2.07)
    _sv(p, D_R3, 8)
    # SHRD's noise smoothing (0.02 + 0.35 color), the kick's 0.32
    _mulk(p, 8, 4, 0.35)
    _addk(p, 8, 8, 0.02)
    p.iconst(1, KICK)
    p.if_(0, "EQ", 1, lambda: p.fconst(8, 0.32), kind="i")
    _sv(p, D_NZK, 8)
    # CRSH: off below 0.005; else hold every 1 + crush^2 x 31 samples, 15 - 12 crush bits
    _unit(p, 4, 5)
    p.iconst(0, 0)
    _sv(p, D_RDIV, 0)
    _k(p, 12, 0.005)

    def crush():
        p.fop(5, 4, "*", 4)
        _mulk(p, 5, 5, 31.0)
        p.trunc(5, 5)
        p.iconst(12, 1)
        p.iop(5, 12, "+", 5)
        _sv(p, D_RDIV, 5)
        p.fpass(6, 4)
        _mulk(p, 4, 4, -12.0)
        _addk(p, 4, 4, 15.0)
        PM.exp2(p, L.perc, 4, 4)
        _sv(p, D_LEV, 4)
        _mulk(p, 6, 6, 12.0)
        _addk(p, 6, 6, -15.0)
        PM.exp2(p, L.perc, 6, 6)
        _sv(p, D_ILEV, 6)
    p.if_(4, "GE", 12, crush)


# 2026-12-14 (opt16syn, the User: 16 voices on one track): the sample's state updates (the envelopes, the swept
# frequency and the four phases) as dnfw.mnm.vsched regions: the same operations on the same operands, packed into
# multifunction instructions with the state's loads and stores on them; the two ifs as conditional computes (an
# ALU subtraction's flags in place of COMP: x - c < 0 exactly when x < c here, every operand a normal float or 0,
# Sterbenz), S_ON stored back each sample (its own word, or 0 once the amp is done, as before). Bit for bit.
VSCHED = True


def _vs(p: Prog):
    """a vsched region on this half's row (I2 at its word 32: the row's own words, no others) and the slot's words
    through I3 at their offsets (`_vsk`)"""
    from ...mnm.vsched import VS, KTab
    kt = KTab({2: 32})
    for w in _KT[0].words:
        kt.index[w] = len(kt.words)
        kt.words.append(w)
    kt.frozen = True
    return VS(p, ktab=kt)


def _vsk(p: Prog, k: int) -> int:
    """slot word k's offset from I3 (its bias applied, as C.st's)"""
    return p.bk(3, MK.S0 + k)


def _vs_emit(p: Prog, s, key: str) -> None:
    """emit S with I3's offsets as given (`_vsk` applied the bias already)"""
    b3 = p.ibias.pop(3, None)
    try:
        s.emit(key)
    finally:
        if b3 is not None:
            p.ibias[3] = b3


# 2.1 (2026-12-26, sophiefast): the carrier's and m1's phases wrapped without floor's - 1. Both are never below 0: the trig
# sets them to 0 (and S_ON is 0 before the first trig, so no sample runs on init's zeros alone ... which are 0 too), and
# every sample adds a positive step (the carrier's inc, at least 18 / SR by its MAX; m1's D_R1 x inc, D_R1 = 0.47 + 7.6 c^2,
# 1.31 + 6 c or 0.60 + 4.2 c with COLR's c in 0..128/127, so above 0.4); x >= 0 then, trunc x is floor x, x - float(trunc x)
# is never below 0 and the test's - 1 never ran. m2 and m3 start at the trig's noise (+-0.12 / TAU, +-0.08 / TAU) and keep
# it. False: the test on all four as before.
WRAP_POS = True
# 2.1 (sophiefast): the soft clip's |x| as ABS x (was MAX(0 - x, x): the same word for every number x but -0, where both
# give a zero and 1 + |x| is 1.0 either way), and the reciprocal's third Newton step written into F15 (was F14, then a
# PASS into F15: the same product). False: as before.
CLIP_ABS = True
RECIP_F15 = True
# 2.1 (sophiefast): a written-out sine of the carrier's phase alone (KICK's and BOOM's body: S_CAR, 0 <= x < 1 by
# WRAP_POS) without floor's test, which never takes its - 1 there. False: the test in every sine.
SIN_POS = True


def _envelopes_vs(p: Prog) -> None:
    s = _vs(p)

    def ld(k):
        return s.ld(3, _vsk(p, k))

    def st(k, v):
        s.st(3, _vsk(p, k), v)
    amp = s.f("*", ld(S_AMP), ld(S_AMUL))
    st(S_AMP, amp)
    st(S_PEN, s.f("*", ld(S_PEN), ld(D_PMUL)))
    men = s.f("*", ld(S_MEN), s.k(MMUL))
    zero = s.k(0.0)                            # (0.0 and the integer 0: the same word)
    s.flag("-", men, s.k(0.000001))
    men = s.iff("LT", men, zero, "PASS")
    st(S_MEN, men)
    atk = ld(S_ATK)
    t = s.f("-", s.k(1.0), atk)
    t = s.f("*", t, s.k(0.085))
    st(S_ATK, s.f("+", atk, t))
    on = ld(S_ON)
    zero = s.k(0.0)
    s.flag("-", amp, s.k(AMP_END))
    st(S_ON, s.iff("LT", on, zero, "PASS"))
    _vs_emit(p, s, "so_env")


def _advance_vs(p: Prog) -> None:
    """_advance after its exp2 (F15 in)"""
    s = _vs(p)

    def ld(k):
        return s.ld(3, _vsk(p, k))

    def st(k, v):
        s.st(3, _vsk(p, k), v)
    inc = s.f("*", s.inp(15), ld(S_BASE))
    inc = s.f("MAX", inc, s.k(18.0 / SR))
    inc = s.f("MIN", inc, s.k(18000.0 / SR))
    st(T_INC, inc)
    one = s.k(1.0)
    for ph, r in ((S_CAR, None), (S_M1, D_R1), (S_M2, D_R2), (S_M3, D_R3)):
        d = inc if r is None else s.f("*", ld(r), inc)
        x = s.f("+", ld(ph), d)
        r0 = s.raw(lambda p_, d_, a: p_.trunc(d_, a), [x], move=True)
        f1 = s.raw(lambda p_, d_, a: p_.float0(d_, a), [r0], move=True)
        if not (WRAP_POS and ph in (S_CAR, S_M1)):
            s.flag("-", x, f1)
            f1 = s.iff("LT", f1, f1, "-", one)
        st(ph, s.f("-", x, f1))
    _vs_emit(p, s, "so_adv")


def _envelopes(p: Prog) -> None:
    """amp, pitch and metal envelopes, the attack ramp; S_ON 0 once the amp is done."""
    if VSCHED and _KT[0] is not None:
        _envelopes_vs(p)
        return
    _ld(p, 4, S_AMP)
    _ld(p, 5, S_AMUL)
    p.fop(4, 4, "*", 5)
    _sv(p, S_AMP, 4)
    _ld(p, 5, S_PEN)
    _ld(p, 6, D_PMUL)
    p.fop(5, 5, "*", 6)
    _sv(p, S_PEN, 5)
    _ld(p, 6, S_MEN)
    _mulk(p, 6, 6, MMUL)
    _k(p, 12, 0.000001)
    p.if_(6, "LT", 12, lambda: _k(p, 6, 0.0))
    _sv(p, S_MEN, 6)
    _ld(p, 7, S_ATK)
    _k(p, 8, 1.0)
    p.fop(8, 8, "-", 7)
    _mulk(p, 8, 8, 0.085)
    p.fop(7, 7, "+", 8)
    _sv(p, S_ATK, 7)
    _k(p, 12, AMP_END)
    p.if_(4, "LT", 12, lambda: (_ki(p, 0, 0), _sv(p, S_ON, 0)))


def _advance(p: Prog, L: C.Layout) -> None:
    """The swept frequency, then the four phases (turns, wrapped)."""
    _ld(p, 4, D_SWP)
    _ld(p, 5, S_PEN)
    p.fop(15, 4, "*", 5)
    exp2(p, L, 15, 15)
    if VSCHED and _KT[0] is not None:
        _advance_vs(p)
        return
    _ld(p, 5, S_BASE)
    p.fop(4, 15, "*", 5)
    _k(p, 12, 18.0 / SR)
    p.fop(4, 4, "MAX", 12)
    _k(p, 12, 18000.0 / SR)
    p.fop(4, 4, "MIN", 12)
    _sv(p, T_INC, 4)
    for ph, r in ((S_CAR, None), (S_M1, D_R1), (S_M2, D_R2), (S_M3, D_R3)):
        if r is None:
            p.fpass(6, 4)
        else:
            _ld(p, 6, r)
            p.fop(6, 6, "*", 4)
        _ld(p, 7, ph)
        p.fop(7, 7, "+", 6)
        frac(p, 7)
        _sv(p, ph, 7)


def _mods(p: Prog, L: C.Layout) -> None:
    """m1 (with the operator feedback), m2 (m1 into it), m3; b and the index."""
    _ld(p, 4, S_FBZ)
    _ld(p, 5, D_FBK)
    p.fop(4, 4, "*", 5)
    _ld(p, 5, S_M1)
    p.fop(15, 4, "+", 5)                         # (perf, 2026-11-12: the sines in and out through F15)
    sinw(p, L, 15, 15, inline=True)
    _sv(p, T_M1, 15)
    _ld(p, 5, D_M25)
    p.fop(4, 15, "*", 5)
    _ld(p, 5, S_M2)
    p.fop(15, 4, "+", 5)
    sinw(p, L, 15, 15, inline=True)
    _sv(p, T_M2, 15)
    def m3():
        _ld(p, 15, S_M3)
        sinw(p, L, 15, 15)
        _sv(p, T_M3, 15)
    if HOIST:                                    # (v16: m3, b and the index in the bodies that read them)
        return
    # (perf, 2026-11-12) m3 is read by STAK and SPLT alone (this sample's T_M3): the others skip its sine (S_M3 still
    # moves on in _advance, so a model changed mid-note finds the same phase)
    _ld(p, 0, D_MOD)
    _ki(p, 1, STAK)
    p.if_(0, "EQ", 1, m3, lambda: (_ki(p, 1, SPLT), p.if_(0, "EQ", 1, m3, kind="i")), kind="i")
    # b: the metal envelope for PIPE and BOOM (Sophie's shaped models), else the pitch one
    _ld(p, 4, S_PEN)
    _ld(p, 0, D_MOD)
    _ki(p, 1, PIPE)
    p.if_(0, "GE", 1, lambda: _ld(p, 4, S_MEN), kind="i")
    _ki(p, 1, KICK)
    p.if_(0, "EQ", 1, lambda: _ld(p, 4, S_PEN), kind="i")
    _sv(p, T_B, 4)
    _ld(p, 5, D_IX1)
    p.fop(5, 5, "*", 4)
    _ld(p, 6, D_IX0)
    p.fop(5, 5, "+", 6)
    _sv(p, T_IDX, 5)


# v16 (2026-12-25): the index (IX1 b + IX0) and m3 made in the model's own body, where the model is known: b is the pitch
# envelope for FUSE, STAK, SPLT, SHRD and the metal one for PIPE and BOOM (the KICK reads neither), m3 the sine of this
# sample's S_M3, read by STAK and SPLT alone. The same operations on the same operands as _mods made them before, so
# the four tests of D_MOD a sample go (two of them branches every model took). The targets keep the index in F7 / F9
# instead of T_IDX. False: _mods makes them as before.
HOIST = True


def _idx(p: Prog, d: int, b: int, t: int) -> None:
    """Fd = the index, IX1 x b + IX0, b the slot word B (S_PEN or S_MEN); Rt a scratch register (not d)"""
    _ld(p, d, D_IX1)
    _ld(p, t, b)
    p.fop(d, d, "*", t)
    _ld(p, t, D_IX0)
    p.fop(d, d, "+", t)


def _m3_idx(p: Prog, L: C.Layout) -> None:
    """(HOIST) STAK's and SPLT's: T_IDX from the pitch envelope, then T_M3 = sin(S_M3)"""
    if not HOIST:
        return
    _idx(p, 5, S_PEN, 6)
    _sv(p, T_IDX, 5)
    _ld(p, 15, S_M3)
    sinw(p, L, 15, 15)
    _sv(p, T_M3, 15)


def _op(p: Prog, L: C.Layout, d: int, car_mul: float, idx_mul: float, m: int | None, inline: bool = False,
        idx7: bool = False) -> None:
    """Fd = sin(car x CAR_MUL + index x IDX_MUL x m) (turns); IDX7: the index is in F7 already (not T_IDX). Clobbers
    R0-R3, R6, R7, R12, R15, I1, I12."""
    if m is None and car_mul == 1.0:             # (perf, 2026-11-12: the argument made in F15, no copy in)
        _ld(p, 15, S_CAR)
    else:
        _ld(p, 6, S_CAR)
        if car_mul != 1.0:
            _mulk(p, 6 if m is not None else 15, 6, car_mul)
    if m is not None:
        if not idx7:
            _ld(p, 7, T_IDX)
        if idx_mul != 1.0:
            _mulk(p, 7, 7, idx_mul)
        _ld(p, 0, m)
        p.fop(7, 7, "*", 0)
        p.fop(15, 6, "+", 7)
    sinw(p, L, d, 15, inline, pos=m is None and car_mul > 0.0)     # (the carrier alone: never below 0, WRAP_POS)


# v16 (2026-12-25): a model's output stays in F8 for the sample's end (both soft clips read it there) instead of a store
# to T_OUT and two loads back; KICK still keeps its own T_OUT while it builds it. False: through T_OUT as before.
OUT_REG = True


def _out(p: Prog, r: int) -> None:
    """the model's output, Fr: F8 (OUT_REG) or T_OUT"""
    if OUT_REG:
        if r != 8:
            p.fpass(8, r)
    else:
        _sv(p, T_OUT, r)


def _fuse(p: Prog, L: C.Layout) -> None:
    _ld(p, 8, T_M2)
    _mulk(p, 8, 8, 0.72)
    _ld(p, 9, T_M1)
    _mulk(p, 9, 9, 0.28)
    p.fop(8, 8, "+", 9)
    if HOIST:
        _idx(p, 9, S_PEN, 10)
    else:
        _ld(p, 9, T_IDX)
    p.fop(8, 8, "*", 9)
    _ld(p, 9, S_CAR)
    p.fop(15, 8, "+", 9)
    sinw(p, L, 15, 15, inline=True)
    _out(p, 15)


def _stak(p: Prog, L: C.Layout) -> None:
    _m3_idx(p, L)
    _op(p, L, 8, 1.0, 0.62, T_M1)
    _op(p, L, 9, 0.501, 0.35, T_M2)
    _mulk(p, 9, 9, 0.55)
    p.fop(8, 8, "+", 9)
    _op(p, L, 9, 1.997, 0.22, T_M3)
    _mulk(p, 9, 9, 0.32)
    p.fop(8, 8, "+", 9)
    _mulk(p, 8, 8, 0.56)
    _out(p, 8)


def _splt(p: Prog, L: C.Layout) -> None:
    _m3_idx(p, L)
    _op(p, L, 8, 1.0, 1.0, T_M1)
    _mulk(p, 8, 8, 0.62)
    _op(p, L, 9, 1.003, -0.71, T_M2)
    _mulk(p, 9, 9, 0.38)
    p.fop(8, 8, "+", 9)
    _ld(p, 9, T_M3)
    _mulk(p, 9, 9, 0.18)
    p.fop(8, 8, "+", 9)
    _out(p, 8)


def _noise_z(p: Prog, d: int) -> None:
    """Fd = the smoothed noise: nz += (noise - nz) x D_NZK. Clobbers R0, R1, R6, R12."""
    noise(p, 6)
    _ld(p, d, S_NZ)
    p.fop(6, 6, "-", d)
    _ld(p, 0, D_NZK)
    p.fop(6, 6, "*", 0)
    p.fop(d, d, "+", 6)
    _sv(p, S_NZ, d)


def _shrd(p: Prog, L: C.Layout) -> None:
    _ld(p, 6, S_CAR)
    _mulk(p, 6, 6, 32.0)
    p.trunc(6, 6)                                # car >= 0: floor
    p.iconst(12, 0)
    p.float_(6, 6, 12)
    _mulk(p, 6, 6, 1.0 / 32.0)                   # the 32-step stair
    if HOIST:
        _idx(p, 7, S_PEN, 0)
    else:
        _ld(p, 7, T_IDX)
    _mulk(p, 7, 7, 0.55)
    _ld(p, 0, T_M1)
    p.fop(7, 7, "*", 0)
    p.fop(15, 6, "+", 7)
    sinw(p, L, 8, 15, inline=True)
    _ld(p, 9, D_MET)
    _mulk(p, 10, 9, -0.25)
    _addk(p, 10, 10, 0.85)
    p.fop(8, 8, "*", 10)
    _noise_z(p, 10)
    p.fop(10, 10, "*", 9)
    _mulk(p, 10, 10, 0.42)
    p.fop(8, 8, "+", 10)
    _out(p, 8)


def _pipe(p: Prog, L: C.Layout) -> None:
    if HOIST:
        _idx(p, 7, S_MEN, 0)
    _op(p, L, 8, 1.0, 1.0, T_M1, inline=True, idx7=HOIST)    # body
    _ld(p, 9, D_MET)
    _mulk(p, 9, 9, 0.5)
    _ld(p, 10, S_MEN if HOIST else T_B)
    _mulk(p, 10, 10, 0.125)
    p.fop(9, 9, "+", 10)
    _addk(p, 9, 9, 0.3125)                       # the ring mix
    _ld(p, 10, T_M1)
    _addk(p, 10, 10, -1.0)
    p.fop(10, 10, "*", 9)
    _addk(p, 10, 10, 1.0)                        # (1 - mix) + m1 mix
    p.fop(8, 8, "*", 10)
    _mulk(p, 8, 8, 1.25)
    _out(p, 8)


def _boom(p: Prog, L: C.Layout) -> None:
    _op(p, L, 8, 1.0, 1.0, None, inline=True)    # body
    if HOIST:
        _idx(p, 7, S_MEN, 0)
    _op(p, L, 9, 1.0, 1.0, T_M1, inline=True, idx7=HOIST)    # edge
    _ld(p, 10, D_MET)
    _ld(p, 11, S_MEN if HOIST else T_B)
    p.fop(10, 10, "*", 11)
    _mulk(p, 10, 10, 0.5)
    _addk(p, 10, 10, 0.0625)                     # the edge's mix
    p.fop(9, 9, "-", 8)
    p.fop(9, 9, "*", 10)
    p.fop(8, 8, "+", 9)
    _out(p, 8)


def _kick(p: Prog, L: C.Layout) -> None:
    """Sophie's pad-1 kick: a tuned sine body, its fold, a quiet FM texture and a click."""
    _op(p, L, 8, 1.0, 1.0, None)                 # body
    _ld(p, 10, D_COL)
    _mulk(p, 9, 10, 2.2)
    _addk(p, 9, 9, 1.0)
    p.fop(9, 9, "*", 8)
    _mulk(p, 15, 9, 1.0 / TAU)
    sinw(p, L, 9, 15)                            # folded = sin(body (1 + 2.2 color))
    _ld(p, 10, D_COL)
    _mulk(p, 11, 10, -0.08)
    _addk(p, 11, 11, 0.86)
    p.fop(8, 8, "*", 11)
    _mulk(p, 11, 10, 0.08)
    _addk(p, 11, 11, 0.14)
    p.fop(9, 9, "*", 11)
    p.fop(8, 8, "+", 9)
    _sv(p, T_OUT, 8)
    # texture = sin(car + m2 (0.18 + 1.35 feedback)) x metal x 0.18
    _unit(p, 9, 3)
    _mulk(p, 9, 9, 1.35 / TAU)
    _addk(p, 9, 9, 0.18 / TAU)
    _ld(p, 0, T_M2)
    p.fop(9, 9, "*", 0)
    _ld(p, 6, S_CAR)
    p.fop(15, 9, "+", 6)
    sinw(p, L, 9, 15)
    _ld(p, 10, D_MET)
    p.fop(9, 9, "*", 10)
    _mulk(p, 9, 9, 0.18)
    _ld(p, 8, T_OUT)
    p.fop(8, 8, "+", 9)
    # click = nz x pitch env x (0.012 + 0.035 metal)
    _noise_z(p, 9)
    _ld(p, 0, S_PEN)
    p.fop(9, 9, "*", 0)
    _ld(p, 10, D_MET)
    _mulk(p, 10, 10, 0.035)
    _addk(p, 10, 10, 0.012)
    p.fop(9, 9, "*", 10)
    p.fop(8, 8, "+", 9)
    _out(p, 8)


BODIES = ((FUSE, _fuse), (STAK, _stak), (SPLT, _splt), (SHRD, _shrd), (PIPE, _pipe),
          (BOOM, _boom), (KICK, _kick))


def _model(p: Prog, L: C.Layout) -> None:
    """T_OUT = the model's output (D_MOD), a chain of tests."""
    if MODEL_TREE:
        _ld(p, 0, D_MOD)
        _tree(p, L, list(BODIES))
        return

    def chain(k: int) -> None:
        mod, body = BODIES[k]
        if k == len(BODIES) - 1:
            body(p, L)
            return
        _ld(p, 0, D_MOD)
        p.iconst(1, mod)
        p.if_(0, "EQ", 1, lambda: body(p, L), lambda: chain(k + 1), kind="i")
    chain(0)


MODEL_TREE = True                                # (perf, 2026-11-12) _tree; False = the chain of tests


def _tree(p: Prog, L: C.Layout, arms) -> None:
    """the body of the model in R0 (D_MOD) among ARMS (model, body) sorted by model: halves by a test on the
    middle, at most three tests for seven (the chain made KICK, the last, pass six); a model outside them plays
    the last arm, as the chain does. The bodies leave R0 alone until they start, so R0 is loaded once."""
    if len(arms) == 1:
        arms[0][1](p, L)
        return
    mid = len(arms) // 2
    _ki(p, 1, arms[mid][0])
    p.if_(0, "LT", 1, lambda: _tree(p, L, arms[:mid]), lambda: _tree(p, L, arms[mid:]), kind="i")


def _crush(p: Prog) -> None:
    """F8 = the crushed F8: held every D_RDIV samples, rounded to D_LEV levels."""
    _ld(p, 0, S_CC)
    _ld(p, 1, D_RDIV)
    p.ifz(0, "LE", lambda: (_sv(p, S_CH, 8), _sv(p, S_CC, 1)))
    _ld(p, 8, S_CH)
    _ld(p, 0, S_CC)
    _ki(p, 12, -1)
    p.iop(0, 12, "+", 0)
    _sv(p, S_CC, 0)
    _ld(p, 9, D_LEV)
    p.fop(8, 8, "*", 9)
    _addk(p, 8, 8, 0.5)
    p.fpass(9, 8)
    frac(p, 9)
    p.fop(8, 8, "-", 9)                          # floor(x lev + 0.5)
    _ld(p, 9, D_ILEV)
    p.fop(8, 8, "*", 9)


def _sample(p: Prog, L: C.Layout) -> None:
    """One sample at I4 (Sophie's render_voice, as the docstring at the top cuts it)."""
    _envelopes(p)

    def silent():
        _k(p, 8, 0.0)
        p.stpost(4, 8)

    def sound():
        _advance(p, L)
        _mods(p, L)
        _model(p, L)
        if not OUT_REG:
            _ld(p, 8, T_OUT)
        _mulk(p, 9, 8, 1.4)
        softclip(p, 9, 9)                        # (F8 kept: softclip clobbers R4, R5, R12-R15)
        _sv(p, S_FBZ, 9)                         # the operator feedback (Raw)
        if not OUT_REG:
            _ld(p, 8, T_OUT)
        _ld(p, 9, S_AMP)
        p.fop(8, 8, "*", 9)
        _ld(p, 9, S_ATK)
        p.fop(8, 8, "*", 9)
        _ld(p, 0, D_RDIV)
        p.ifz(0, "GT", lambda: _crush(p))
        softclip(p, 8, 8)                        # Sophie's drive stage at 0, halved
        p.stpost(4, 8)
    _ld(p, 0, S_ON)
    p.ifz(0, "EQ", silent, sound)


def half(p: Prog, L: C.Layout) -> None:
    """16 samples at I4."""
    _params(p, L)
    _ld(p, 0, S_ON)

    def zeros():
        p.fconst(8, 0.0)
        for _ in range(16):
            p.stpost(4, 8)

    def run():
        from ..plaits.plk import KTab
        if SIN_FAST:                            # (engines-fast: 64 words, the sine's three more)
            _KT[0] = _KTab64(L.XB, 2, KT_VALUES + (256.0, 256.0 - 0.001, ("i", L.perc.sin), ("i", 0x7EF311C7), 2.0)
                             + _exp2_row(L))
        else:
            _KT[0] = KTab(L.XB, 2, KT_VALUES)   # (the render scratch's XB row: anyone's between halves)
        _KT[0].write(p)
        try:
            p.loop(L.W["n4"], 16, lambda: _sample(p, L))
        finally:
            _KT[0] = None
    p.ifz(0, "EQ", zeros, run)
