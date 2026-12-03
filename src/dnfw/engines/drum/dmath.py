"""DRUM's arithmetic in the DSL (dnfw.perc.dsl): state words, constants, e^x for x <= 0, log2, the LCG, and the
drive's soft clip with first-order antiderivative anti-aliasing (ADAA). Leaf subroutines (`p.call`), one copy each.

Every helper names the registers it clobbers. R12 is the DSL's scratch (mulk / addk / clamp use it).
"""

from __future__ import annotations

import math

from ...mnm import core as C
from ...perc import machines as PM
from ...perc.dsl import Prog
from ..plaits import plk as K

LOG2E = 1.0 / math.log(2.0)
LN2 = math.log(2.0)
SERIES_TOP = -0.125                          # e^x by its series above this, by exp2p below
# log2 on the mantissa m in 1..2 as a polynomial in t = m - 1, degree 8 (Chebyshev fit, float32 coefficients,
# highest first; 1.7e-7 off log2 evaluated in float32): no reciprocal
LOG2_POLY = (-0.008874696679413319, 0.05027750879526138, -0.13453425467014313, 0.2392316609621048,
             -0.34599602222442627, 0.4783235490322113, -0.7211146354675293, 1.4426867961883545,
             4.886357629629856e-08)


def ld(p: Prog, d: int, k: int) -> None:
    """Rd = state word k (0..95)"""
    C.st(p, d, k)


def sv(p: Prog, k: int, s: int) -> None:
    C.sts(p, k, s)


# engines-fast (2026-11-29): the sample loop's float constants as words of an L1 row read through I2 (as SOPHIE's,
# 64 words, I2 at the row's word 32), so that a constant's load is a move riding on the compute before it, not an
# instruction of its own: the same values, bit for bit. _KT[0] is the type's row while its sample loop is emitted
# (drum.half: kt_loop), else None (everything as before). Never inside a subroutine's body (emitted at the program's
# end, without the row), but sinp's own copy (dr_sinp: its constants the row's first eight, the same for every type).
KT_ROW = True
_KT: list = [None]
KT_N = 64
KT_SKIP = ("clap", "snare", "hat", "cym")     # measured: their rows cost more upload room (25-32 instructions each) than
                                             # their 0.1-0.2k a voice is worth; CLAP's costs more to write than it saves


class KTab64:
    def __init__(self, base: int, values) -> None:
        from ...perc.dsl import bits, f32
        self.base, self.ic = base, 2
        self.words = []
        for v in values:
            w = bits(f32(v))
            if w not in self.words:
                self.words.append(w)
        assert len(self.words) <= KT_N

    def write(self, p: Prog) -> None:
        p.iconst(0, self.base + 4 * 32)
        p.seti(2, 0)
        for k, w in enumerate(self.words):
            p.iconst(12, w)
            p.sti(k - 32, 2, 12)

    def has(self, x: float) -> bool:
        from ...perc.dsl import bits, f32
        return bits(f32(x)) in self.words

    def ld(self, p: Prog, d: int, x: float) -> None:
        from ...perc.dsl import bits, f32
        p.ldi(d, self.words.index(bits(f32(x))) - 32, 2)


class _Count:
    """a stand-in row while the constants are counted (every one asked for: none is in it)"""

    def __init__(self):
        import collections
        self.n = collections.Counter()

    def has(self, x: float) -> bool:
        from ...perc.dsl import bits, f32
        self.n[bits(f32(x))] += 1
        return False


def kc(p: Prog, d: int, x: float) -> None:
    """Fd = the float constant X: from the row (a move) in a type's sample loop, else a constant load"""
    kt = _KT[0]
    if kt is not None and not p.in_sub and kt.has(x):
        kt.ld(p, d, x)
    else:
        p.fconst(d, x)


def mulk(p: Prog, d: int, a: int, x: float, t: int = 12) -> None:
    kc(p, t, x)
    p.fop(d, a, "*", t)


def addk(p: Prog, d: int, a: int, x: float, t: int = 12) -> None:
    kc(p, t, x)
    p.fop(d, a, "+", t)


def clamp(p: Prog, x: int, lo: float, hi: float) -> None:
    """CONSTRAIN(x, lo, hi). Clobbers R12."""
    kc(p, 12, lo)
    p.fop(x, x, "MAX", 12)
    kc(p, 12, hi)
    p.fop(x, x, "MIN", 12)


_ROWS: dict = {}


def kt_loop(p: Prog, L, key: str, sample) -> None:
    """the type KEY's sample loop (16 samples, SAMPLE(p) one) with its constant row: sinp's eight first, then the
    float constants its sample asks for most (counted on an emitted copy, once a layout)"""
    if not KT_ROW or key in KT_SKIP:
        p.loop(L.W["n4"], 16, lambda: sample(p))
        return
    k = (key, L.XB)
    if k not in _ROWS:
        cnt = _Count()
        _KT[0] = cnt
        try:
            q = Prog("emit")
            q.spill = p.spill
            sample(q)
        finally:
            _KT[0] = None
        from ...perc.dsl import flt
        first = list(K.SIN_KTAB)
        rest = [flt(w) for w, _n in cnt.n.most_common() if flt(w) not in first]
        _ROWS[k] = KTab64(L.XB, (first + rest)[:KT_N])
    kt = _ROWS[k]
    kt.write(p)
    _KT[0] = kt
    try:
        p.loop(L.W["n4"], 16, lambda: sample(p))
    finally:
        _KT[0] = None


def sinp(p: Prog, d: int, x: int) -> None:
    """plk.sinp (Fd = sin(2 pi Fx), any Fx), in a type's sample loop as DRUM's own copy whose constants come from
    the row (plk.sinp_body's KT form: the same values, the loads on the computes). Clobbers R0, R1, R12-R15, I12."""
    kt = _KT[0]
    if kt is None or p.in_sub or isinstance(kt, _Count):
        K.sinp(p, d, x)
        return
    assert kt.words[:len(K.SIN_KTAB)] == KTab64(0, K.SIN_KTAB).words
    p.fpass(15, x)
    p.call("dr_sinp", lambda: K.sinp_body(p, kt))
    if d != 15:
        p.fpass(d, 15)


def on_hit(p: Prog, fn) -> None:
    """2026-11-21 (live knobs): FN only in a hit (S_TRIG, word 0, set), not when drum.half runs the same hit code
    with S_TRIG 0 on the voice's turn (the hit's values re-read: what FN sets is the hit's state, kept). Clobbers R0
    before FN."""
    ld(p, 0, 0)
    p.ifz(0, "NE", fn)


def balance_inline(p: Prog, d1: int, d2: int, x: int) -> None:
    """a balance knob's gains (ref.balance): Fd1 = min(1, (1 - Fx) 127/63), Fd2 = min(1, Fx 127/64). d1, d2, x
    distinct, not R12. Clobbers R12."""
    from . import ref as R
    kc(p, 12, 1.0)
    p.fop(d1, 12, "-", x)
    mulk(p, d1, d1, R.BAL_L)
    kc(p, 12, 1.0)
    p.fop(d1, d1, "MIN", 12)
    mulk(p, d2, x, R.BAL_R)
    kc(p, 12, 1.0)
    p.fop(d2, d2, "MIN", 12)


def balance(p: Prog, d1: int, d2: int, x: int) -> None:
    """balance_inline as one copy (2026-11-21, DSP room): F13 in, F14 / F15 out, moved to Fd1 / Fd2. d1, d2, x
    distinct, not R12. Clobbers R12-R15, I12 (and Fx kept unless it is R14 or R15)."""
    if x != 13:
        p.fpass(13, x)
    p.call("dr_bal", lambda: balance_inline(p, 14, 15, 13))
    if d1 != 14:
        p.fpass(d1, 14)
    if d2 != 15:
        p.fpass(d2, 15)


def declick_on(p: Prog) -> None:
    """the hit's last act on every type (2026-11-21, DSP room: one copy): the declick from the last sample if a
    sound was on (S_DK = S_LAST), then the sound on. Clobbers R0, R1, R12, I12."""
    from . import kick as KI

    def body():
        ld(p, 0, KI.S_ON)
        p.ifz(0, "NE", lambda: (ld(p, 1, KI.S_LAST), sv(p, KI.S_DK, 1)))
        p.iconst(0, 1)
        sv(p, KI.S_ON, 0)
    if p.in_sub:
        p.tail("dr_dkon", body)
    else:
        p.call("dr_dkon", body)


def exp_neg(p: Prog) -> None:
    """F14 = e^F15 for F15 <= 0: 1 + x (1 + x (1/2 + x (1/6 + x / 24))) above SERIES_TOP (|error| < 2.6e-7
    there: the decays' coefficients near 1 keep their last bits), 2^(x log2 e) by plk.exp2p below.
    Clobbers R0, R1, R12, R13, I12."""
    p.call("dr_exp", lambda: exp_neg_body(p))


def exp_neg_body(p: Prog) -> None:
    """exp_neg's subroutine (2026-11-20: kick._coef's tail-jumps to it too)"""
    def series():
        kc(p, 14, 1.0 / 24.0)
        p.fop(14, 14, "*", 15)
        addk(p, 14, 14, 1.0 / 6.0)
        p.fop(14, 14, "*", 15)
        addk(p, 14, 14, 0.5)
        p.fop(14, 14, "*", 15)
        addk(p, 14, 14, 1.0)
        p.fop(14, 14, "*", 15)
        addk(p, 14, 14, 1.0)

    def power():                             # (2026-11-20: exp2's one copy, its return this one's)
        mulk(p, 13, 15, LOG2E)
        p.tail("dr_exp2", lambda: K.exp2p(p, 14, 13))
    kc(p, 13, SERIES_TOP)
    p.if_(15, "GT", 13, series, power)


def exp2(p: Prog, d: int, x: int) -> None:
    """Fd = 2^Fx: plk.exp2p, one copy (a leaf subroutine; 2026-11-20, the DSP upload's room: each inline copy of the
    hits' was ~170 B of PERC). d is not x. Clobbers R0, R1, R12-R14, I12 (Fx kept unless x is 13)."""
    if x != 13:
        p.fpass(13, x)
    p.call("dr_exp2", lambda: K.exp2p(p, 14, 13))
    if d != 14:
        p.fpass(d, 14)


def log2_inline(p: Prog) -> None:
    """F9 = log2(F8), F8 > 0 and finite: the exponent, and LOG2_POLY on the mantissa. Inline (a subroutine's
    body may use it). Clobbers R8-R12."""
    p.lsh(10, 8, -23)
    p.iconst(12, -127)
    p.iop(10, 12, "+", 10)                       # e
    p.iconst(12, 0)
    p.float_(10, 10, 12)
    p.iconst(12, 0x7FFFFF)
    p.iop(11, 8, "AND", 12)
    p.iconst(12, 0x3F800000)
    p.iop(11, 11, "OR", 12)                      # m, 1..2
    addk(p, 11, 11, -1.0)                        # t
    kc(p, 9, LOG2_POLY[0])
    for c in LOG2_POLY[1:]:
        p.fop(9, 9, "*", 11)
        addk(p, 9, 9, c)
    p.fop(9, 9, "+", 10)


def log2(p: Prog) -> None:
    """F9 = log2(F8) (log2_inline, one copy). Clobbers R8-R12, I12."""
    p.call("dr_log2", lambda: log2_inline(p))


def noise(p: Prog, d: int, s_rng: int) -> None:
    """Fd = Plaits' LCG, a signed sample: int32(word) / 2^31 (state word S_RNG). Clobbers R12-R14."""
    ld(p, 13, s_rng)
    p.iconst(14, 1664525)
    p.mul_ssi(13, 13, 14)
    p.iconst(14, 1013904223)
    p.iop(13, 13, "+", 14)
    sv(p, s_rng, 13)
    p.iconst(12, -31)
    p.float_(d, 13, 12)


SOFT_F3 = 0.5 + 4.0 / 3.0 * math.log(12.0)
SOFT_F0 = 4.0 / 3.0 * math.log(3.0)           # the antiderivative at 0 (a voice's first ADAA state)


def soft_antider(p: Prog, t_u: int, t_v: int) -> None:
    """F9 = SoftClip's antiderivative at F15: v^2 / 18 + 4/3 ln(3 + v^2) + max(|u| - 3, 0), v = clamp(u, -3, 3).
    State words T_U, T_V hold u and v^2 / 18 across log2. Clobbers R8-R15 (F15 = u again at the end), I12."""
    def body():
        sv(p, t_u, 15)
        p.fpass(8, 15)
        clamp(p, 8, -3.0, 3.0)
        p.fop(8, 8, "*", 8)                      # v^2
        mulk(p, 9, 8, 1.0 / 18.0)
        sv(p, t_v, 9)
        addk(p, 8, 8, 3.0)
        log2_inline(p)                           # F9 = log2(3 + v^2)
        mulk(p, 9, 9, 4.0 / 3.0 * LN2)
        ld(p, 14, t_v)
        p.fop(9, 14, "+", 9)
        ld(p, 15, t_u)
        K.fabs(p, 13, 15)
        addk(p, 13, 13, -3.0)
        kc(p, 12, 0.0)
        p.fop(13, 13, "MAX", 12)
        p.fop(9, 9, "+", 13)
        from ...perc import program as PP        # 2026-11-20 (clip-inner): |u| past 3, where the curve is flat: the
        PP.clip_flag(p, 13, "GT", 12, 13)        # voice's clip (a drive's hard clip; F13 = |u| - 3 > 0, nonzero)
    p.call("dr_softF", body)
