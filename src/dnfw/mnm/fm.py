"""FM+ STAT, FM+ PAR and FM+ DYN (v0.59, docs/design/md-mnm/mnm.md): the Monomachine's three FM machines, a
carrier phase-modulated by two or three sine operators, all at twice the output rate (32
samples a block), then a 2:1 decimator of two allpass pairs.

The operators (the Monomachine's P:0x145D12.. / 0x145EC9.. / 0x14619D..):
- a *ramped* operator: an interpolated sine at its listed ratio (the ROM's table, by knob) of
  the carrier's increment, the increment ramped over the block from the last one; then
  differentiated, the one-pole lowpass (TONE's coefficient, DYN 0.5), and an amplitude
  feedback above 64 (out + 16 (x - 0.5) prev, prev the operator's last input);
- a *feedback* operator: the sine without interpolation, its phase offset by its own last
  output x FB (self feedback); differentiated, the lowpass;
- the carrier: the interpolated sine / 4 at the note's increment (ramped), its phase moved on by
  the operators' mix (each at its level), lowpassed, x 2^-12 of a turn.

Numbers. Phases are 32-bit (the sine's 13-bit index << 19, the 56300's 24 fraction bits less
five); signals float32 as Q23 words. The Monomachine's sine is its own (dnfw.mnm.rom.fm_sine,
word for word), and three of its truncations are kept, as they integrate: the lowpasses' state
is floored to a Q23 word at the end of each block (stored as a word: otherwise -0.5 LSB a block
reaches the carrier's phase), and the envelopes decay by floored products. test/test_mnm.py holds
each machine to the Monomachine within 60 dB, but its self feedback at 32 and above (STAT's
1FB, DYN's 2FB), which is chaotic: an LSB anywhere sends it elsewhere (even 37-bit phases with
the increments five bits short do), so those are held by their level and spectrum
(bench.likeness), as the trimmed machines are.

State words (per machine): the operators' (phase, ramp, last input, lowpass, feedback's last),
the carrier's (phase, ramp), the mix's lowpass, the envelopes, the decimator's six.
"""

from __future__ import annotations

from . import core as C
from ..md import core as K
from ..perc.dsl import Prog

SH = 19                                     # a phase's index shift (13-bit index)
FRAC = (1 << SH) - 1
CARRIER_X = 2 * 0xBE37C / 32.0              # the carrier's increment from A (VW A = A / 2^24)
DEC = (0x2BC9CA, 0x0CFCE3, 0x6F0F12, 0x4E63DF)   # the decimator's allpass coefficients (Q23)
TOP = K.TOP


def exact_inc(A: int) -> int:
    """the carrier's increment exactly as the Monomachine's (2 x 0xBE37C x A >> 24), in our
    phase units (>> 5)"""
    a = A & ((1 << 48) - 1)
    if a >> 47:
        a -= 1 << 48
    return (2 * 0xBE37C * a) >> 29


def pitch(p: Prog, L: C.Layout) -> None:
    """VW i1 = the carrier's increment from VW A"""
    C.vw(p, 1, "A")
    p.fconst(12, CARRIER_X)
    p.fop(1, 1, "*", 12)
    p.trunc(1, 1)
    C.vws(p, "i1", 1)


def exact(A: int, F: int, knobs, pre: int = 0) -> dict:
    return {"i1": exact_inc(A)}


def zero(p: Prog, n: int) -> None:
    from ..md import core as MK
    MK.zero_words(p, 0, n)


def sine_at(p: Prog, L: C.Layout, d: int, ph: int, interp: bool = True) -> None:
    """Fd = the sine at phase Rph: linear interpolation (the Monomachine's: x0 + (x1 - x0) f) or
    its word. Clobbers R12-R15, I1 (d not among them)."""
    p.lsh(13, ph, -SH)
    p.lsh(13, 13, 2)
    p.iconst(12, L.FM["sine"])
    p.iop(13, 12, "+", 13)
    p.seti(1, 13)
    p.ldi(d, 0, 1)
    if not interp:
        return
    p.ldi(14, 1, 1)
    p.iconst(12, FRAC)
    p.iop(15, ph, "AND", 12)
    p.iconst(12, -SH)
    p.float_(15, 15, 12)
    p.fop(14, 14, "-", d)
    p.fop(14, 14, "*", 15)
    p.fop(d, d, "+", 14)


def floor23(p: Prog, x: int, t: int = 13, u: int = 14) -> None:
    """Fx = floor(Fx 2^23) 2^-23: the 56300's word of an accumulator (|Fx| < 1). Clobbers
    R12, Rt, Ru."""
    p.fconst(12, 2.0 ** 23)
    p.fop(x, x, "*", 12)
    p.trunc(t, x)
    p.iconst(12, 0)
    p.float_(u, t, 12)

    def down():
        p.iconst(12, -1)
        p.iop(t, 12, "+", t)
    p.if_(u, "GT", x, down)
    p.iconst(12, -23)
    p.float_(x, t, 12)


def fext(p: Prog, d: int, a: int, pos: int, n: int) -> None:
    """Rd = Ra's N bits from bit POS (the shifter's FEXT, one instruction; as inserts.program's): 2026-11-29 (fm-fast),
    the phase's fraction in one instruction where two shifts made it (the same bits)"""
    p.e(f"R{d} = FEXT R{a} BY {pos}:{n};")
    if p.run:
        p.setR(d, (p.r[a] >> pos) & ((1 << n) - 1))


def knobf(p: Prog, d: int, k: int) -> None:
    """Fd = knob k as the Monomachine's Q23 word (k / 128)"""
    C.par(p, d, k)


def ratio(p: Prog, L: C.Layout, d: int, k: int) -> None:
    """Fd = the listed ratio for knob k: the ROM's table at (6 knob + 3) >> 5 (the
    Monomachine's (2 x 24 x (knob << 16 + 0x8000)) >> 24). Clobbers R1-R3, R12, R13, I1."""
    C.knob(p, 1, k)
    p.lsh(2, 1, 1)
    p.lsh(3, 1, 2)
    p.iconst(12, 3)
    p.iop(2, 12, "+", 2)
    p.ipass(12, 2)
    p.iop(2, 12, "+", 3)
    p.lsh(2, 2, -5)
    p.lsh(2, 2, 2)
    p.iconst(12, L.FM["flist"])
    p.iop(2, 12, "+", 2)
    p.seti(1, 2)
    p.ldi(d, 0, 1)


def tone(p: Prog, L: C.Layout, d: int, k: int) -> None:
    """Fd = TONE's lowpass coefficient (the ROM's table, by knob k). Clobbers R1, R2, R12, I1."""
    C.knob(p, 1, k)
    p.lsh(2, 1, 2)
    p.iconst(12, L.FM["tone"])
    p.iop(2, 12, "+", 2)
    p.seti(1, 2)
    p.ldi(d, 0, 1)


def ampfb(p: Prog, L: C.Layout, k: int, word: str) -> None:
    """W[word] = 16 max(0, knob k - 0.5): the amplitude feedback's gain (0 below 64)"""
    knobf(p, 1, k)
    p.fconst(12, 0.5)
    p.fop(1, 1, "-", 12)
    p.fconst(12, 0.0)
    p.fop(1, 1, "MAX", 12)
    p.fconst(12, 16.0)
    p.fop(1, 1, "*", 12)
    p.st(L.W[word], 1)


def level(p: Prog, L: C.Layout, k: int, s_env: int, d: int) -> None:
    """Fd = an operator's level, sat(4 ENV^2) x its envelope (state word s_env), the envelope
    first decayed when ENV (knob k) >= 64: env = floor(env x d), d = 0x7FFFFF - ceil(e^4 / 32),
    e = knob - 64 (the Monomachine's word(1 - (ENV - 0.5)^4), exactly). A leaf subroutine (one
    copy). Clobbers R0-R5, R9-R15, I2, I12."""
    state_ptr(p, L, s_env)
    C.knob(p, 1, k)
    p.call("fm_level", lambda: _level(p, L))
    if d != 4:
        p.fpass(d, 4)


def _level(p: Prog, L: C.Layout) -> None:
    p.ldi(4, 0, 2)
    p.ipass(5, 1)
    p.iconst(12, 64)

    def decay():
        p.iconst(12, -64)
        p.iop(1, 12, "+", 1)
        p.iconst(12, 0)
        p.float_(2, 1, 12)
        p.fop(2, 2, "*", 2)
        p.fop(2, 2, "*", 2)                      # e^4 (< 2^24: exact)
        p.fconst(12, 31.0)
        p.fop(2, 2, "+", 12)
        p.fconst(12, 1.0 / 32)
        p.fop(2, 2, "*", 12)
        p.trunc(2, 2)                            # ceil(e^4 / 32)
        p.iconst(12, 0x7FFFFF)
        p.iop(2, 12, "-", 2)
        p.iconst(12, -23)
        p.float_(11, 2, 12)
        p.fpass(9, 4)
        K.mpyf_any(p, 4, 11, 9)                 # floor(d env) (inline: we are a subroutine)
        p.sti(0, 2, 4)
    p.if_(1, "GE", 12, decay, kind="i")
    p.iconst(12, -7)
    p.float_(1, 5, 12)                          # knob / 128
    p.fop(1, 1, "*", 1)
    p.fconst(12, 4.0)
    p.fop(1, 1, "*", 12)
    K.sat(p, 1)
    p.fop(4, 4, "*", 1)


def state_ptr(p: Prog, L: C.Layout, s: int) -> None:
    """I2 = state word s's address (the slot's words + S0 + s). Clobbers R12, R13."""
    p.ld(12, L.md.C["mdb"])
    p.iconst(13, 4 * (K.S0 + s))
    p.iop(13, 12, "+", 13)
    p.seti(2, 13)


def _ld(p: Prog, d: int, k: int) -> None:
    p.ldi(d, k, 2)


def _st(p: Prog, k: int, r: int) -> None:
    p.sti(k, 2, r)


# The operators, the carrier and the decimator are leaf subroutines, one copy each for the
# three machines (PERC's L2 span): their state at I2 (state_ptr), their output at I5.
def ramped(p: Prog, L: C.Layout, s: int, out: int) -> None:
    """A ramped operator into OUT (32 floats): its increment's target in R1 (int); state
    words s.. (phase, ramp, last input, lowpass, feedback's last); the lowpass's coefficient
    W["c"], the feedback's gain W["fb"]. Clobbers R0-R15, I1, I2, I5, I12."""
    state_ptr(p, L, s)
    p.iconst(12, out)
    p.seti(5, 12)
    p.call("fm_ramped", lambda: _ramped(p, L))


def _ramped(p: Prog, L: C.Layout) -> None:
    """2026-11-21 (eng-simd): the same operations on the same floats as before (scripts/fm_identity.py), the loop
    re-coded: its constants in registers (the sine's base, the index scale, the limiter's two bounds), two samples a
    turn of a hardware loop, so the sine's word and the lowpass's state swap registers instead of being copied (no
    PASS), and the output through I0 (a move on a compute). 36 -> 22 instructions a sample.
    2026-11-29 (fm-fast): the registers re-assigned so that the feedback's product (the last input x 16 fb) rides
    with the interpolation's subtraction as one multifunction instruction: 22 -> 21."""
    PH, RMP, DP, LP, FBP = range(5)
    _ld(p, 11, RMP)                              # a, from the last increment
    _st(p, RMP, 1)
    p.iop(2, 1, "-", 11)
    p.ash(10, 2, -5)                             # its step a sample
    _ld(p, 9, PH)                                # R9 the phase
    _ld(p, 12, DP)                               # F12 / F13: the last input (DP) and the new sine, swapped a sample
    _ld(p, 0, LP)                                # F0 / F1: the lowpass and its last state, swapped a sample
    _ld(p, 1, FBP)
    p.ld(5, L.W["c"])                            # F5 the lowpass's coefficient, F4 the feedback's gain
    p.ld(4, L.W["fb"])
    p.iconst(2, L.FM["sine"])                    # R2 the sine's base, R3 the index's scale,
    p.iconst(3, -SH)                             # F6 / F7 the limiter's bounds (K.sat's)
    p.fconst(6, TOP)
    p.fconst(7, -1.0)
    p.geti(14, 5)
    p.seti(0, 14)                                # I0 the output (I0 is free here: carrier sets its own)

    def one(x: int, dp: int, lp: int, la: int, pad: bool) -> None:
        def padst():                             # a harmless move: the loop's last 11 instructions must be 48-bit
            if pad:                              # (hwrules); LP is stored again after the loop
                p.sti(LP, 2, 5)
        p.iop(11, 10, "+", 11)
        p.lsh(14, 9, -SH)                        # sine_at's index, as before
        p.lsh(14, 14, 2)
        p.iop(14, 14, "+", 2)
        p.seti(1, 14)
        fext(p, 15, 9, 0, SH)                    # the fraction: the phase's low SH bits (as AND FRAC)
        p.float_(15, 15, 3)
        p.ldi(x, 0, 1)                           # (the moves ride on the computes before them)
        p.iop(9, 11, "+", 9)
        p.ldi(8, 1, 1)
        p.par(("*", 14, la, 4), ("-", 8, 8, x))  # 16 fb x the last input | the interpolation's x1 - x0
        p.fop(8, 8, "*", 15)
        padst()
        p.fop(x, x, "+", 8)
        padst()
        p.fop(8, x, "-", dp)                     # differentiated
        padst()
        p.fop(8, 8, "MIN", 6)                    # K.sat
        padst()
        p.fop(8, 8, "MAX", 7)
        padst()
        p.fop(8, 8, "-", lp)                     # the lowpass's step
        padst()
        p.fop(8, 8, "*", 5)
        padst()
        p.fop(14, 14, "+", lp)                   # + the lowpass's last state
        padst()
        p.fop(14, 14, "MIN", 6)
        padst()
        p.fop(14, 14, "MAX", 7)
        padst()
        p.fop(la, lp, "+", 8)                    # the new state, where the last was
        p.stpost(0, 14)

    def two() -> None:
        one(13, 12, 0, 1, False)
        one(12, 13, 1, 0, True)
    p.loop_hw(16, two, cnt=14)
    _st(p, PH, 9)
    _st(p, DP, 12)
    floor23(p, 0)
    _st(p, LP, 0)
    _st(p, FBP, 1)


def feedback(p: Prog, L: C.Layout, s: int, out: int, fbk: int) -> None:
    """A feedback operator into OUT (32 floats): its increment in R1 (int), its FB the knob
    FBK; state words s.. (phase, offset, last input, lowpass); the lowpass's coefficient
    W["c"]. The offset is the last output x FB x 2^31 (the Monomachine's 2 x (FB >> 11) x out,
    in our phase units). Clobbers R0-R15, I1, I2, I5, I12."""
    knobf(p, 7, fbk)
    p.fconst(12, 2.0 ** 31)
    p.fop(7, 7, "*", 12)
    state_ptr(p, L, s)
    p.iconst(12, out)
    p.seti(5, 12)
    p.call("fm_feedback", lambda: _feedback(p, L))


def _feedback(p: Prog, L: C.Layout) -> None:
    PH, OFF, DP, LP = range(4)
    p.ipass(10, 1)
    _ld(p, 3, PH)
    _ld(p, 11, OFF)
    _ld(p, 4, DP)
    _ld(p, 5, LP)
    p.ld(6, L.W["c"])
    # 2026-11-21 (eng-simd): the same operations as before (scripts/fm_identity.py), re-coded as _ramped: the
    # constants in registers (R0 the sine's base, F12 / F14 the limiter's bounds), two samples a turn of a hardware
    # loop, the sine's word (F9 / F4) and the lowpass (F5 / F2) swapping registers, the output through I0; the
    # second sample's index is made while the first finishes (I1's latency). 25 -> 15 instructions a sample.
    p.iconst(0, L.FM["sine"])
    p.fconst(12, TOP)
    p.fconst(14, -1.0)
    p.geti(13, 5)
    p.seti(0, 13)

    def index() -> None:
        p.iop(3, 10, "+", 3)
        p.iop(13, 11, "+", 3)
        p.lsh(13, 13, -SH)                       # sine_at's index (no interpolation)
        p.lsh(13, 13, 2)
        p.iop(13, 13, "+", 0)
        p.seti(1, 13)

    def head(x: int, pad: bool) -> None:
        p.ldi(x, 0, 1)
        p.fop(1, x, "*", 7)
        if pad:
            p.sti(LP, 2, 7)
        p.trunc(11, 1)
        if pad:
            p.sti(LP, 2, 7)

    def tail(x: int, dp: int, lp: int, ln: int, pad: bool) -> None:
        def padst():                             # a harmless move: the loop's last 11 instructions must be 48-bit
            if pad:                              # (hwrules); LP is stored again after the loop
                p.sti(LP, 2, 7)
        p.fop(1, x, "-", dp)
        padst()
        p.fop(1, 1, "MIN", 12)                   # K.sat
        padst()
        p.fop(1, 1, "MAX", 14)
        padst()
        p.fop(1, 1, "-", lp)
        padst()
        p.fop(1, 1, "*", 6)
        padst()
        p.fop(ln, lp, "+", 1)                    # the new state; out: the last
        p.stpost(0, lp)

    def two() -> None:
        index()
        head(9, False)
        index()                                  # the second sample's: R3, R11 are the first's already
        tail(9, 4, 5, 2, True)
        head(4, True)
        tail(4, 9, 2, 5, True)
    p.loop_hw(16, two, cnt=13)
    _st(p, PH, 3)
    _st(p, OFF, 11)
    _st(p, DP, 4)
    floor23(p, 5)
    _st(p, LP, 5)


def carrier(p: Prog, L: C.Layout, s: int, n_ops: int) -> None:
    """The mix and the carrier into IN + 96 (32 floats): the operators' outputs at IN, IN + 32
    (and IN + 64), their levels in F5, F6 (and F8): sat(F5 a + F6 b) (+ F8 c, saturated
    again), lowpassed (W["c"]), moving the carrier's phase on by 2^30 of it; state words s..
    (the carrier's phase, ramp, the mix's lowpass). Clobbers R0-R4, R7, R9-R15, I0-I2, I5, I12."""
    state_ptr(p, L, s)
    p.call(f"fm_carrier{n_ops}", lambda: _carrier(p, L, n_ops))


def _carrier(p: Prog, L: C.Layout, n_ops: int) -> None:
    """2026-11-21 (eng-simd): the same operations on the same floats as before (scripts/fm_identity.py), in two
    hardware loops. The mix and its lowpass do not depend on the carrier, so the first loop runs them alone (two
    samples a turn, the lowpass swapping F4 / F14, the limiter's bounds in F0 / F15) and leaves each sample's last
    lowpass state where that sample's output goes (IN + 96); the second runs the carrier's sine and phase, reading
    that word just before it writes the output over it (the sine's base in R1, the scales in R12, F6, F7). The
    second sample's index is made before the first's interpolation (I1's latency); the moves on the last 11
    instructions of each loop keep them 48-bit (hwrules). 45 / 37 -> ~31 / 27 instructions a sample (3 / 2 ops)."""
    PH, RMP, LP = range(3)
    # 2026-11-29 (fm-fast): the mix re-coded, the same operations on the same floats (scripts/fm_identity.py): the
    # levels in F5 / F6 / F4 and the coefficient in F7 (the multiplier's second operands), the inputs in F0..F2, the
    # sums in F8 / F9, the lowpass swapping F12 / F13, the bounds in F10 / F11; the second sample's products ride
    # with the first's additions (multifunction), the next turn's inputs are loaded during this one (I0 the first
    # operator's, the second's 31 words on; I1 the outputs, the third's 32 words back). 3 ops 9.5, 2 ops 6.5
    # instructions a sample (14.5 / 11 before). The carrier's increment and phase are read after it.
    if n_ops == 3:
        p.fpass(4, 8)
    _ld(p, 12, LP)
    p.ld(7, L.W["c"])
    p.iconst(13, L.IN)
    p.seti(0, 13)
    p.iconst(13, L.IN + 4 * 96)
    p.seti(1, 13)
    p.fconst(10, TOP)
    p.fconst(11, -1.0)
    p.ldpost(0, 0)                               # the first sample's inputs
    p.ldi(1, 31, 0)
    if n_ops == 3:
        p.ldi(2, -32, 1)

    def padm() -> tuple:                         # a harmless move: LP is stored again after the loop (PH is read
        return ("stk", LP, 2, 7)                 # after it)

    def mixes3() -> None:
        p.par(("op", 8, 0, "*", 5), ("ld", 0, 0))                      # A: a g1; B's a
        p.par(("op", 14, 1, "*", 6), ("ldk", 1, 31, 0))                # A: b g2; B's b
        p.par(("*", 15, 2, 4), ("+", 8, 8, 14), ("ldk", 2, -31, 1))    # A: c g3 | m1 + m2; B's c
        p.par(("op", 8, 8, "MIN", 10), ("st", 1, 12))                  # A: sat; A's output (its last state)
        p.par(("op", 8, 8, "MAX", 11))
        p.par(("*", 9, 0, 5), ("+", 8, 8, 15))                         # B: a g1 | A: + m3
        p.par(("op", 8, 8, "MIN", 10), ("ld", 0, 0))                   # A: sat; the next turn's a
        p.par(("op", 8, 8, "MAX", 11))
        p.par(("*", 14, 1, 6), ("-", 3, 8, 12), padm())                 # B: b g2 | A: - its last state
        p.par(("*", 8, 3, 7), ("+", 9, 9, 14), ("ldk", 1, 31, 0))      # A: x c | B: m1 + m2; the next b
        p.par(("*", 15, 2, 4), ("+", 13, 8, 12), ("ldk", 2, -31, 1))   # B: c g3 | A: the new state; the next c
        p.par(("op", 9, 9, "MIN", 10), ("st", 1, 13))                  # B: sat; B's output
        p.par(("op", 9, 9, "MAX", 11), padm())
        p.par(("op", 9, 9, "+", 15), padm())                            # B: + m3
        p.par(("op", 9, 9, "MIN", 10), padm())
        p.par(("op", 9, 9, "MAX", 11), padm())
        p.par(("op", 3, 9, "-", 13), padm())                            # B: - its last state
        p.par(("op", 8, 3, "*", 7), padm())
        p.par(("op", 12, 13, "+", 8), padm())                           # B: the new state

    def mixes2() -> None:
        p.par(("op", 8, 0, "*", 5), ("ld", 0, 0))                      # A: a g1; B's a
        p.par(("op", 14, 1, "*", 6), ("ldk", 1, 31, 0))                # A: b g2; B's b
        p.par(("*", 9, 0, 5), ("+", 8, 8, 14), ("st", 1, 12))          # B: a g1 | A: m1 + m2; A's output
        p.par(("op", 8, 8, "MIN", 10), padm())                          # A: sat
        p.par(("op", 8, 8, "MAX", 11), padm())
        p.par(("*", 14, 1, 6), ("-", 3, 8, 12), ("ld", 0, 0))          # B: b g2 | A: - its last state; next a
        p.par(("*", 8, 3, 7), ("+", 9, 9, 14), padm())                  # A: x c | B: m1 + m2
        p.par(("op", 13, 12, "+", 8), ("ldk", 1, 31, 0))               # A: the new state; the next b
        p.par(("op", 9, 9, "MIN", 10), ("st", 1, 13))                  # B: sat; B's output
        p.par(("op", 9, 9, "MAX", 11), padm())
        p.par(("op", 3, 9, "-", 13), padm())                            # B: - its last state
        p.par(("op", 8, 3, "*", 7), padm())
        p.par(("op", 12, 13, "+", 8), padm())                           # B: the new state
    p.loop_hw(16, mixes3 if n_ops == 3 else mixes2, cnt=13)
    p.fpass(4, 12)
    floor23(p, 4)
    _st(p, LP, 4)
    C.vw(p, 1, "i1")
    _ld(p, 11, RMP)
    _st(p, RMP, 1)
    p.iop(2, 1, "-", 11)
    p.ash(10, 2, -5)
    _ld(p, 3, PH)

    def pad(on: bool) -> None:                   # a harmless move: PH is stored again after the loops
        if on:
            p.sti(PH, 2, 7)
    p.iconst(1, L.FM["sine"])
    p.iconst(12, -SH)
    p.fconst(6, 2.0 ** 30)
    p.fconst(7, 0.25)
    p.iconst(13, L.IN + 4 * 96)
    p.seti(0, 13)

    def index() -> None:
        p.lsh(13, 3, -SH)                        # sine_at's index and fraction, as before
        p.lsh(13, 13, 2)
        fext(p, 15, 3, 0, SH)
        p.iop(13, 13, "+", 1)
        p.seti(1, 13)

    def head(k: int, last: bool) -> None:      # the phase on: + the last lowpass state's 2^30 (F2, scaled already)
        p.float_(4, 15, 12)
        p.ldi(9, 0, 1)
        p.trunc(13, 2)
        p.ldi(14, 1, 1)
        p.iop(3, 11, "+", 3)
        p.ldi(2, k, 0)                           # the next sample's last state
        p.iop(3, 13, "+", 3)
        pad(last)

    def interp() -> None:                        # 2026-11-29 (fm-fast): the next sample's x 2^30 rides on the add
        p.fop(14, 14, "-", 9)
        pad(True)
        p.fop(14, 14, "*", 4)
        pad(True)
        p.par(("*", 2, 2, 6), ("+", 9, 9, 14), ("stk", PH, 2, 7))
        p.fop(9, 9, "*", 7)
        pad(True)

    def carriers() -> None:
        p.iop(11, 10, "+", 11)
        index()
        head(1, False)
        p.iop(11, 10, "+", 11)
        index()
        interp()
        p.stpost(0, 9)
        head(1, True)
        interp()
        p.stpost(0, 9)
    p.ldi(2, 0, 0)                               # the first sample's last state, x 2^30
    p.fop(2, 2, "*", 6)
    p.loop_hw(16, carriers, cnt=13)
    _st(p, PH, 3)


def decimate(p: Prog, L: C.Layout, s: int) -> None:
    """IN + 96's 32 samples -> 16 at I4: the even and the odd samples each through two
    first-order allpasses (y = x[-1] + c (x - y[-1]), saturated), the output (C + D) / 4; state
    words s.. (the last even and odd inputs, A, B, C, D; Q_WORD its 0.25). Clobbers R0-R15, I0-I2, I12."""
    state_ptr(p, L, s)
    p.call("fm_decimate", lambda: _decimate(p, L))


Q_WORD = 6                                  # the decimator's 0.25, a word after its six (inside the machine's 96)
# v16 (2026-12-25): the even and the odd allpass chains as the two lanes of a pair() region (PEx the even samples, PEy
# the odd ones: each pair of words, input and state, is one SIMD move), 10 instructions an output, then the sum
# (C + D) x 0.25 in a short loop of its own (a lane cannot read the other's word). False: the 19-instruction loop.
DEC_PAIR = True


def _decimate(p: Prog, L: C.Layout) -> None:
    if DEC_PAIR:
        return _decimate_pair(p, L)
    _decimate_one(p, L)


def _decimate_pair(p: Prog, L: C.Layout) -> None:
    """v16: the same operations on the same floats as _decimate_one, per lane (the even chain on PEx, the odd on PEy):
    a = sat(E + c0 (xe - A)), C' = sat((a - C) c2 + A) (the odd b, D' with c1, c3, O, B, D), then out = (C' + D') x 0.25.
    The pairs C'|D' go to IN's first 34 words (the first operator's output and two of the second's, read by the carrier
    already): pair 0 a dummy (the store of a turn rides on the next output's first instruction), pairs 1..16 the
    outputs. Registers swap each output (two a turn): the input pair F8 / F9 (the last input is the other), A|B F12 /
    F11, C|D F13 / F15. The last turn's next-pair load reads two words past the input (the render scratch, as before)."""
    E, O, A, B, CC, D = range(6)
    IN = L.IN + 4 * 96
    p.fconst(2, TOP)
    p.fconst(3, -1.0)
    p.fconst(4, DEC[1] * C.Q23)                  # PEy's c1, c3 first (dup), then PEx's c0, c2
    p.fconst(6, DEC[3] * C.Q23)
    p.geti(7, 2)                                 # R7 the state's address, R5 the pairs', R1 the turns
    p.iconst(5, L.IN)
    p.iconst(1, 8)
    p.dup(2, 3, 4, 6, 7, 5, 1)
    p.fconst(4, DEC[0] * C.Q23)
    p.fconst(6, DEC[2] * C.Q23)
    p.iconst(13, IN)
    p.seti(0, 13)                                # I0 the input

    def one(x: int, last: int, abo: int, abn: int, cdo: int, cdn: int, pad: bool) -> None:
        def mv():                                # a harmless move (the loop's last 11 instructions 48-bit, hwrules):
            return (("stk", -2, 2, cdo),) if pad else ()     # the pair just stored, stored again
        p.par(("op", 0, x, "-", abo), ("st2", 2, cdo))       # x - A | x - B; the last output's C'|D'
        p.par(("op", 14, 0, "*", 4), *mv())                  # x c0 | x c1
        p.par(("op", abn, last, "+", 14), *mv())             # + E | + O
        p.par(("op", abn, abn, "MIN", 2), ("ld2", last, 0))  # sat; the next input pair
        p.par(("op", abn, abn, "MAX", 3), *mv())             # a | b
        p.par(("op", 0, abn, "-", cdo), *mv())               # a - C | b - D
        p.par(("op", 14, 0, "*", 6), *mv())                  # x c2 | x c3
        p.par(("op", cdn, 14, "+", abo), *mv())              # + A | + B (the old)
        p.par(("op", cdn, cdn, "MIN", 2), *mv())             # sat
        p.par(("op", cdn, cdn, "MAX", 3), *(("stk", -2, 2, cdo),))   # C' | D'

    def two() -> None:
        one(8, 9, 12, 11, 13, 15, False)
        one(9, 8, 11, 12, 15, 13, True)

    def region() -> None:
        _ld(p, 9, E)                             # E|O, A|B, C|D, the first input pair
        _ld(p, 12, A)
        _ld(p, 13, CC)
        p.ldpost(8, 0, step=2)
        p.seti(2, 5)                             # I2 the pairs
        p.loop_hw(None, two, cnt=1)
        p.stpost(2, 13, step=2)                  # the last output's pair (with a PASS: an immediate step needs a compute)
        p.seti(2, 7)
        _st(p, E, 9)                             # the last input pair, A|B, C|D
        _st(p, A, 12)
        _st(p, CC, 13)
    p.pair(region, keep=(1, 2, 3, 4, 5, 6, 7))
    p.iconst(13, L.IN + 8)
    p.seti(0, 13)                                # I0 pair 1
    p.geti(13, 4)
    p.seti(1, 13)                                # I1 the output (I4, given back after the loop)
    p.fconst(4, 0.25)
    p.ldpost(8, 0)
    p.ldpost(12, 0)

    def out() -> None:
        p.par(("op", 1, 8, "+", 12), ("ld", 8, 0))           # C' + D'; the next pair
        p.par(("op", 1, 1, "*", 4), ("ld", 12, 0))           # x 0.25
        p.stpost(1, 1)
    p.loop_hw(16, out, cnt=14)
    p.geti(13, 1)
    p.seti(4, 13)


def _decimate_one(p: Prog, L: C.Layout) -> None:
    """2026-11-29 (fm-fast): the same operations on the same floats as before (scripts/fm_identity.py: each allpass
    y = sat(x[-1] + c (x - y[-1])), the output (C + D) x 0.25), in a hardware loop of 19 instructions an output
    (38 before): the coefficients in F4..F7 and the limiter's bounds in F2 / F3 for the whole loop; the states A..D
    and the 0.25 read and written in their state words by moves riding on the computes (I2); the last even and odd
    inputs read again from the input (the state's two first written just before it, at IN + 94, 95: the third
    operator's output, read by the carrier already); four multiply + add / subtract pairs. The next sample's even
    input, A and B are loaded before the turn ends (the last turn's reads land in the render scratch past IN)."""
    E, O, A, B, CC, D = range(6)
    IN = L.IN + 4 * 96
    for k, cc in enumerate(DEC):
        p.fconst(4 + k, cc * C.Q23)              # F4..F7 the coefficients (the multiplier's second operands)
    p.fconst(2, TOP)
    p.fconst(3, -1.0)
    p.fconst(9, 0.25)
    _st(p, Q_WORD, 9)
    _ld(p, 10, E)
    p.st(IN - 8, 10)
    _ld(p, 11, O)
    p.st(IN - 4, 11)
    p.iconst(13, IN)
    p.seti(0, 13)                                # I0 the input
    p.geti(13, 4)
    p.seti(1, 13)                                # I1 the output (I4, given back after the loop)
    p.ldpost(8, 0)                               # the first even input, A, B
    _ld(p, 12, A)
    _ld(p, 13, B)

    def one() -> None:
        p.par(("op", 0, 8, "-", 12), ("ld", 9, 0))                      # xe - A; the odd input
        p.par(("*", 14, 0, 4), ("-", 1, 9, 13), ("ldk", 10, -4, 0))     # x c0 | xo - B; the last even input
        p.par(("*", 15, 1, 5), ("+", 10, 10, 14), ("ldk", 11, -3, 0))   # x c1 | + e; the last odd input
        p.par(("op", 10, 10, "MIN", 2), ("ldk", 8, CC, 2))              # sat; C
        p.par(("op", 11, 11, "+", 15), ("ldk", 9, Q_WORD, 2))           # + o; 0.25
        p.par(("op", 10, 10, "MAX", 3), ("ldk", 15, D, 2))              # a; D
        p.par(("op", 11, 11, "MIN", 2), ("stk", A, 2, 10))              # sat; A = a
        p.par(("op", 0, 10, "-", 8))                                    # a - C
        p.par(("op", 11, 11, "MAX", 3), ("stk", CC, 2, 8))              # b; (C again: a 48-bit move, hwrules)
        p.par(("*", 8, 0, 6), ("-", 1, 11, 15), ("stk", B, 2, 11))      # x c2 | b - D; B = b
        p.par(("*", 15, 1, 7), ("+", 8, 8, 12), ("stk", B, 2, 11))      # x c3 | + A (the old); (B again)
        p.par(("op", 8, 8, "MIN", 2), ("ldk", 12, A, 2))                # sat; A for the next sample
        p.par(("op", 15, 15, "+", 13), ("stk", A, 2, 12))               # + B (the old); (A again)
        p.par(("op", 8, 8, "MAX", 3), ("ldk", 13, B, 2))                # C'; B for the next sample
        p.par(("op", 15, 15, "MIN", 2), ("stk", CC, 2, 8))              # sat; C = C'
        p.par(("op", 15, 15, "MAX", 3), ("stk", CC, 2, 8))              # D'; (C again)
        p.par(("op", 14, 8, "+", 15), ("stk", D, 2, 15))                # C' + D'; D = D'
        p.par(("op", 14, 14, "*", 9), ("ld", 8, 0))                     # x 0.25; the next even input
        p.stpost(1, 14)
    p.loop_hw(16, one, cnt=14)
    p.ld(10, IN + 4 * 30)
    _st(p, E, 10)
    p.ld(11, IN + 4 * 31)
    _st(p, O, 11)
    p.geti(13, 1)
    p.seti(4, 13)


# -- the three machines --------------------------------------------------------------------
class _Machine:
    pitch = staticmethod(pitch)
    exact = staticmethod(exact)


class Stat(_Machine):
    """FM+ STAT: operator 2 (ramped, 2FRQ's ratio, its 2VOL feedback, level sat(4 2VOL^2)) and
    operator 1 (feedback, 2FRQ's ... 1FRQ's ratio x the fine tune 1FIN, its 1FB, level
    sat(4 1ENV^2) x its envelope), TONE's lowpass on each and on the mix."""
    NAME, ID = "FM+STAT", 8
    PNAMES = ("1FRQ", "1FIN", "1ENV", "1FB", "2FRQ", "2VOL", "TONE", "TUNE")
    DEFAULTS = (60, 64, 80, 30, 80, 64, 98, 64)
    FB_KNOB = 3
    N = 19
    S_OP2, S_OP1, S_CAR, S_LPM, S_ENV, S_DEC = 0, 5, 9, 11, 12, 13

    @staticmethod
    def init(p: Prog, L: C.Layout) -> None:
        zero(p, Stat.N)

    @staticmethod
    def trig(p: Prog, L: C.Layout) -> None:
        p.fconst(0, TOP)
        C.sts(p, Stat.S_ENV, 0)

    @staticmethod
    def half(p: Prog, L: C.Layout) -> None:
        W = L.W
        tone(p, L, 1, 6)
        p.st(W["c"], 1)
        ampfb(p, L, 5, "fb")
        # operator 2: 2FRQ's ratio x the increment x 8
        ratio(p, L, 1, 4)
        C.vw(p, 2, "i1")
        p.iconst(12, 0)
        p.float_(2, 2, 12)
        p.fop(1, 1, "*", 2)
        p.fconst(12, 8.0)
        p.fop(1, 1, "*", 12)
        p.trunc(1, 1)
        ramped(p, L, Stat.S_OP2, L.IN)
        # operator 1: sat(2 fine ratio) x the increment x 8, fine = (1FIN - 0.5) / 4 + 0.5
        ratio(p, L, 4, 0)
        knobf(p, 1, 1)
        p.fconst(12, 0.5)
        p.fop(1, 1, "-", 12)
        p.fconst(12, 0.25)
        p.fop(1, 1, "*", 12)
        p.fconst(12, 0.5)
        p.fop(1, 1, "+", 12)
        p.fop(1, 1, "*", 4)
        p.fop(1, 1, "+", 1)
        K.sat(p, 1)
        C.vw(p, 2, "i1")
        p.iconst(12, 0)
        p.float_(2, 2, 12)
        p.fop(1, 1, "*", 2)
        p.fconst(12, 8.0)
        p.fop(1, 1, "*", 12)
        p.trunc(1, 1)
        feedback(p, L, Stat.S_OP1, L.IN + 4 * 32, 3)
        # the levels: F5 operator 2's (sat(4 2VOL^2)), F6 operator 1's
        level(p, L, 2, Stat.S_ENV, 6)
        p.st(W["g"], 6)
        knobf(p, 5, 5)
        p.fop(5, 5, "*", 5)
        p.fconst(12, 4.0)
        p.fop(5, 5, "*", 12)
        K.sat(p, 5)
        p.ld(6, W["g"])
        carrier(p, L, Stat.S_CAR, 2)
        decimate(p, L, Stat.S_DEC)


class Par(_Machine):
    """FM+ PAR: three ramped operators (xFRQ's ratio, xENV's feedback above 64), each at
    sat(4 xENV^2) x its own envelope, TONE's lowpass on each and on the mix."""
    NAME, ID = "FM+PAR", 9
    PNAMES = ("1FRQ", "1ENV", "2FRQ", "2ENV", "3FRQ", "3ENV", "TONE", "TUNE")
    DEFAULTS = (60, 64, 80, 64, 102, 80, 98, 64)
    FB_KNOB = None
    N = 27
    S_OPS, S_CAR, S_LPM, S_ENV, S_DEC = 0, 15, 17, 18, 21

    @staticmethod
    def init(p: Prog, L: C.Layout) -> None:
        zero(p, Par.N)

    @staticmethod
    def trig(p: Prog, L: C.Layout) -> None:
        p.fconst(0, TOP)
        for j in range(3):
            C.sts(p, Par.S_ENV + j, 0)

    @staticmethod
    def half(p: Prog, L: C.Layout) -> None:
        W = L.W
        tone(p, L, 1, 6)
        p.st(W["c"], 1)
        for j in range(3):
            ampfb(p, L, 2 * j + 1, "fb")
            ratio(p, L, 1, 2 * j)
            C.vw(p, 2, "i1")
            p.iconst(12, 0)
            p.float_(2, 2, 12)
            p.fop(1, 1, "*", 2)
            p.fconst(12, 8.0)
            p.fop(1, 1, "*", 12)
            p.trunc(1, 1)
            ramped(p, L, Par.S_OPS + 5 * j, L.IN + 4 * 32 * j)
        level(p, L, 1, Par.S_ENV, 5)
        p.st(W["g"], 5)
        level(p, L, 3, Par.S_ENV + 1, 6)
        p.st(W["m"], 6)
        level(p, L, 5, Par.S_ENV + 2, 8)
        p.ld(5, W["g"])
        p.ld(6, W["m"])
        carrier(p, L, Par.S_CAR, 3)
        decimate(p, L, Par.S_DEC)


class Dyn(_Machine):
    """FM+ DYN: operator 1 (ramped, the carrier's increment + its frequency envelope 1FEN,
    x 1FRQ x 2; level 1VOL plus its volume envelope 1VEN, which also sets its feedback) and
    operator 2 (feedback, 2FRQ^2 x 4, its 2FB; level sat(4 2ENV^2) x its envelope); a fixed
    0.5 lowpass where STAT has TONE."""
    NAME, ID = "FM+DYN", 10
    PNAMES = ("1FRQ", "1FEN", "1VOL", "1VEN", "2FRQ", "2ENV", "2FB", "TUNE")
    DEFAULTS = (64, 64, 64, 64, 74, 80, 30, 64)
    FB_KNOB = 6
    N = 21
    S_OP1, S_OP2, S_CAR, S_LPM, S_ENV, S_VENV, S_FENV, S_DEC = 0, 5, 9, 11, 12, 13, 14, 15

    @staticmethod
    def init(p: Prog, L: C.Layout) -> None:
        zero(p, Dyn.N)

    @staticmethod
    def trig(p: Prog, L: C.Layout) -> None:
        p.fconst(0, TOP)
        C.sts(p, Dyn.S_ENV, 0)
        # the volume envelope: sat(4 (1VEN - 0.5) (x 1VOL below 64))
        knobf(p, 1, 3)
        p.fconst(12, 0.5)
        p.fop(1, 1, "-", 12)
        knobf(p, 2, 2)
        p.fop(2, 1, "*", 2)
        p.ifz(1, "LT", lambda: p.fpass(1, 2), kind="f")
        p.fconst(12, 4.0)
        p.fop(1, 1, "*", 12)
        K.sat(p, 1)
        C.sts(p, Dyn.S_VENV, 1)
        # the frequency envelope: b |b|, b = 1FEN - 0.5 (halved below 64)
        knobf(p, 1, 1)
        p.fconst(12, 0.5)
        p.fop(1, 1, "-", 12)

        def half_():
            p.fconst(12, 0.5)
            p.fop(1, 1, "*", 12)
        p.ifz(1, "LT", half_, kind="f")
        p.fpass(2, 1)
        p.fconst(12, 0.0)
        p.ifz(2, "LT", lambda: p.fop(2, 12, "-", 2), kind="f")
        p.fop(1, 1, "*", 2)
        C.sts(p, Dyn.S_FENV, 1)

    @staticmethod
    def envt(p: Prog, L: C.Layout, d: int, k: int) -> None:
        """Fd = -the ROM's envelope multiplier at 128 - 2 |knob k - 64|. Clobbers R1, R2, R12, I1."""
        C.knob(p, 1, k)
        p.iconst(12, -64)
        p.iop(1, 12, "+", 1)

        def neg():
            p.iconst(12, 0)
            p.iop(1, 12, "-", 1)
        p.ifz(1, "LT", neg)
        p.lsh(1, 1, 1)
        p.iconst(12, 128)
        p.iop(1, 12, "-", 1)
        p.lsh(1, 1, 2)
        p.iconst(12, L.FM["envt"])
        p.iop(1, 12, "+", 1)
        p.seti(1, 1)
        p.ldi(d, 0, 1)
        p.fconst(12, 0.0)
        p.fop(d, 12, "-", d)

    @staticmethod
    def half(p: Prog, L: C.Layout) -> None:
        W = L.W
        p.fconst(1, 0.5)
        p.st(W["c"], 1)
        # the frequency envelope: fenv x -envt(1FEN); operator 1's increment is the carrier's
        # + 2^30 of it, x 1FRQ (1.0 at 127) x 2
        Dyn.envt(p, L, 3, 1)
        C.st(p, 4, Dyn.S_FENV)
        p.fop(3, 3, "*", 4)
        p.fpass(5, 3)
        floor23(p, 5)
        C.sts(p, Dyn.S_FENV, 5)
        p.fconst(12, 2.0 ** 30)
        p.fop(3, 3, "*", 12)
        p.trunc(3, 3)
        C.vw(p, 2, "i1")
        p.ipass(12, 2)
        p.iop(3, 12, "+", 3)                      # a
        p.iconst(12, 0)
        p.float_(3, 3, 12)
        Dyn.frq(p, 1, 0)
        p.fop(1, 1, "*", 3)
        p.fconst(12, 2.0)
        p.fop(1, 1, "*", 12)
        p.trunc(1, 1)
        p.st(W["minc"], 1)
        # the volume envelope: venv x -envt(1VEN); the feedback 16 max(0, sat(1VOL + v - 0.5))
        Dyn.envt(p, L, 3, 3)
        C.st(p, 4, Dyn.S_VENV)
        p.fop(3, 3, "*", 4)
        p.fpass(5, 3)
        floor23(p, 5)
        C.sts(p, Dyn.S_VENV, 5)
        knobf(p, 1, 2)
        p.fop(1, 1, "+", 3)
        p.fconst(12, 0.5)
        p.fop(1, 1, "-", 12)
        K.sat(p, 1)
        p.fconst(12, 0.0)
        p.fop(1, 1, "MAX", 12)
        p.fconst(12, 16.0)
        p.fop(1, 1, "*", 12)
        p.st(W["fb"], 1)
        p.ld(1, W["minc"])
        ramped(p, L, Dyn.S_OP1, L.IN)
        # operator 2: 2FRQ^2 (1.0 at 127) x the increment x 4, its 2FB
        Dyn.frq(p, 1, 4)
        p.fop(1, 1, "*", 1)
        C.vw(p, 2, "i1")
        p.iconst(12, 0)
        p.float_(2, 2, 12)
        p.fop(1, 1, "*", 2)
        p.fconst(12, 4.0)
        p.fop(1, 1, "*", 12)
        p.trunc(1, 1)
        feedback(p, L, Dyn.S_OP2, L.IN + 4 * 32, 6)
        # the levels: F5 operator 1's, sat(4 (1VOL^2 + venv)); F6 operator 2's
        level(p, L, 5, Dyn.S_ENV, 6)
        p.st(W["g"], 6)
        knobf(p, 5, 2)
        p.fop(5, 5, "*", 5)
        C.st(p, 1, Dyn.S_VENV)
        p.fop(5, 5, "+", 1)
        p.fconst(12, 4.0)
        p.fop(5, 5, "*", 12)
        K.sat(p, 5)
        p.ld(6, W["g"])
        carrier(p, L, Dyn.S_CAR, 2)
        decimate(p, L, Dyn.S_DEC)

    @staticmethod
    def frq(p: Prog, d: int, k: int) -> None:
        """Fd = knob k / 128, or 1.0 at 127 (the Monomachine's 0x7FFFFF over 0x7EFFFF)"""
        knobf(p, d, k)
        p.fconst(12, 127.0 / 128)
        p.fconst(13, TOP)
        p.if_(d, "GE", 12, lambda: p.fpass(d, 13))
