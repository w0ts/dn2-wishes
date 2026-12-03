"""(perf, 2026-11-29, plaits-fast) STRG's string sample at unity, scheduled: the same operations on the same operands
as dnfw.engines.plaits.plaits_string's _string_sample runs them one at a time (bit for bit its output), packed by
dnfw.mnm.vsched into multifunction instructions with a memory move each; the constants and the half's parameters
are read from the string's pool row (I2) by those moves.

One loop for every ratio (the old general loop's form; at unity the phase stays 1.0, and its crossfade's x 1.0 is
the unity loop's word: every float, NaN's all-ones too, is its own product by 1.0), each output sample regions:
  step         the phase + the ratio; above 1 (as phase - 1 above 0) less 1, and a string sample:
  dispersion   A (the delay, the jitter, the allpass and main delays), then the stretched read (both delays 4 or
               more) or the Hermite read, each with the close;
  bridge       the delay, the bridge's shortening, the Hermite read, the curve and the close: one region;
  mix          the crossfade (out1, out0, phase) into the accumulator.
The close: + the excitation, the clamp, the DC blocker, the damping SVF, the line written (its mirror word below
3: a jump around one store, as before), the outputs. The dispersion or the bridge for the whole half (U_DISP).
The line and stretch line (DDR, through I4) are lone moves ordered by tokens (I4's settings) between them; the
excitation's row (I0) one word on a sample, the accumulator its 16 words further (I0 offset 15 after the move).
The voice's random generator through its pool word (P_RNG) instead of R13, the ratio P_SRCR; the count in R15.
"""

from __future__ import annotations

from ...mnm.vsched import VS, KTab
from . import plaits_string as S

LINE = S.LINE
WINDOW = 96


# -- the lone instructions (FN(p, d, *srcs); extra sources are orders only) --------------------------------------
def _trunc(p, d, a, *_):
    p.trunc(d, a)


def _float0(p, d, a, *_):
    p.float0(d, a)


def _float_by(p, d, a, s, *_):
    p.float_(d, a, s)


def _iadd(p, d, a, b, *_):
    p.iop(d, a, "+", b)


def _iand(p, d, a, b, *_):
    p.iop(d, a, "AND", b)


def _lsh2(p, d, a, *_):
    p.lsh(d, a, 2)


def _lshm1(p, d, a, *_):
    p.lsh(d, a, -1)


def _dec(p, d, a, *_):
    p.dec(d, a)


def _mul_ssi(p, d, a, b, *_):
    p.mul_ssi(d, a, b)


def _seti4(p, d, a, *_):
    p.seti(4, a)                                 # (D: the token, no instruction writes it)


def _ld4(k):
    def fn(p, d, tok, *_):
        p.ldi(d, k, 4)
    return fn


def _st4(p, d, tok, a, *_):
    p.sti(0, 4, a)


def _mirror(p, wp, k3, x, tok, *_):
    p.if_(wp, "LT", k3, lambda: p.sti(LINE, 4, x), kind="i")   # the mirror: the same word + 1024


def _isub(p, d, a, b, *_):
    p.iop(d, a, "-", b)


# the computes a memory move may join (the DSL merges a move into these; a shift by an immediate it never does)
MOVES = (_trunc, _float0, _float_by, _iadd, _iand, _isub)
I8 = {0: list(range(8, 16))}                     # an integer add's first operand (G5)


class Gen:
    """one region's operations"""

    def __init__(self, p, kt: KTab):
        self.p = p
        self.s = VS(p, ktab=kt, window=WINDOW, reserved=(15,))
        self.tok = None                          # the last I4 operation's value (its order)
        self.tok_reads: list[int] = []           # the reads through I4's last setting

    # memory
    def ld(self, w: int) -> int:                 # a state word (I1)
        return self.s.ld(1, w)

    def st(self, w: int, v: int) -> None:
        self.s.st(1, w, v)

    def pl(self, w: int) -> int:                 # a pool word (I2)
        return self.s.ld(2, w)

    def k(self, x) -> int:
        return self.s.ki(x[1]) if isinstance(x, tuple) else self.s.k(x)

    def f(self, op, a, b):
        return self.s.f(op, a, b)

    def raw(self, fn, srcs, write=True, wishes=None):
        return self.s.raw(fn, srcs, write=write, wishes=wishes, move=fn in MOVES)

    # the lines (I4)
    def ld4(self, k: int) -> int:
        v = self.raw(_ld4(k), [self.tok])
        self.tok_reads.append(v)
        return v

    def addr(self, idx: int, mask, base_w: int | None, base=None) -> int:
        """the line word (idx & MASK) from the pool word BASE_W (or the value BASE): I4; returns the base's value"""
        if mask is not None:
            idx = self.raw(_iand, [idx, self.k(("i", mask))])
        idx = self.raw(_lsh2, [idx])
        if base is None:
            base = self.pl(base_w)
        a = self.raw(_iadd, [base, idx], wishes=I8)
        self.at_after(a)
        return base

    def at_after(self, a: int) -> None:
        """I4 = Ra after every read of the last setting"""
        deps = list(self.tok_reads)
        if self.tok is not None:
            deps.append(self.tok)
        self.tok = self.raw(_seti4, [a] + deps)
        self.tok_reads = []

    def emit(self, key: str) -> None:
        self.s.emit(key)


# -- the pieces (the operations of plaits_string's, in its order) --------------------------------------------------
def _delay(g: Gen) -> int:
    d = g.f("+", g.ld(S.DLY), g.pl(S.P_INC))
    g.st(S.DLY, d)
    return d


def _disp(g: Gen, d: int):
    """plaits_string._disp: (d5, ap, main)"""
    rng = g.pl(S.P_RNG)
    rng = g.raw(_mul_ssi, [rng, g.k(("i", 1664525))])
    rng = g.raw(_iadd, [g.k(("i", 1013904223)), rng], wishes=I8)
    g.s.st(2, S.P_RNG, rng)
    t = g.raw(_lshm1, [rng])
    f = g.raw(_float_by, [t, g.k(("i", -31))])
    f = g.f("+", f, g.k(-0.5))
    disp = g.ld(S.DISP)
    f = g.f("-", f, disp)
    f = g.f("*", g.pl(S.P_NF), f)
    disp = g.f("+", disp, f)
    na = g.pl(S.P_NA)
    g.st(S.DISP, disp)
    t = g.f("*", disp, na)
    t = g.f("+", t, g.k(1.0))
    d5 = g.f("*", d, t)
    ap = g.f("*", d5, g.pl(S.P_SP))
    m = g.f("*", ap, g.pl(S.P_SPK))
    m = g.f("*", m, g.pl(S.P_SC))
    main = g.f("-", d5, m)
    return d5, ap, main


def _bridge(g: Gen, d: int) -> int:
    t = g.f("*", g.ld(S.BRG), g.pl(S.P_BC))
    t = g.f("-", g.k(1.0), t)
    return g.f("*", d, t)


def _stretched(g: Gen, ap: int, main: int) -> int:
    i4 = g.raw(_trunc, [ap])
    i0 = g.raw(_trunc, [main])
    fr = g.f("-", main, g.raw(_float0, [i0]))
    wp = g.ld(S.WP)
    a = g.raw(_iadd, [wp, i0], wishes=I8)
    g.addr(a, LINE - 1, S.P_LB)
    x0 = g.ld4(0)
    x1 = g.ld4(1)
    t = g.f("-", x1, x0)
    t = g.f("*", t, fr)
    s = g.f("+", x0, t)
    wp2 = g.ld(S.WP2)
    b = g.raw(_iadd, [wp2, i4], wishes=I8)
    sb = g.addr(b, S.STRETCH - 1, S.P_SB)
    rd = g.ld4(0)
    apg = g.pl(S.P_APG)
    w = g.f("*", apg, rd)
    w = g.f("+", s, w)
    c = g.raw(_lsh2, [wp2])
    c = g.raw(_iadd, [sb, c], wishes=I8)
    g.at_after(c)
    g.tok = g.raw(_st4, [g.tok, w])
    w = g.f("*", w, apg)
    s = g.f("-", rd, w)
    n = g.raw(_isub, [wp2, g.k(("i", 1))])        # (wp2 - 1: DEC's result)
    n = g.raw(_iand, [n, g.k(("i", S.STRETCH - 1))])
    g.st(S.WP2, n)
    return s


def _hermite(g: Gen, d5: int) -> int:
    i0 = g.raw(_trunc, [d5])
    fr = g.f("-", d5, g.raw(_float0, [i0]))
    wp = g.ld(S.WP)
    a = g.raw(_iadd, [wp, i0], wishes=I8)
    a = g.raw(_isub, [a, g.k(("i", 1))])
    g.addr(a, LINE - 1, S.P_LB)
    xm1, x0, x1, x2 = (g.ld4(k) for k in range(4))
    c = g.f("-", x1, xm1)
    c = g.f("*", c, g.k(0.5))
    v = g.f("-", x0, x1)
    w = g.f("+", c, v)
    a2 = g.f("-", x2, x0)
    a2 = g.f("*", a2, g.k(0.5))
    v = g.f("+", w, v)
    a = g.f("+", v, a2)
    bneg = g.f("+", w, a)
    t = g.f("*", a, fr)
    t = g.f("-", t, bneg)
    t = g.f("*", t, fr)
    t = g.f("+", t, c)
    t = g.f("*", t, fr)
    return g.f("+", t, x0)


def _curve(g: Gen, s: int) -> None:
    z = g.k(0.0)
    a = g.f("MAX", s, g.f("-", z, s))
    a = g.f("+", a, g.k(-0.025))
    b = g.f("MAX", a, g.f("-", g.k(0.0), a))
    c = g.f("+", b, a)
    sg = g.k(-1.5)
    one, z = g.k(1.0), g.k(0.0)
    g.s.flag("-", s, z)                          # s - 0: the flags of COMP(s, 0) (GT: s above +-0, NaN neither)
    sg = g.s.iff("GT", sg, one)
    g.st(S.BRG, g.f("*", c, sg))


def _svf(g: Gen, x: int, kg: int) -> int:
    """plaits_string.svf_lp's operations, its g, h, s1, s2 the state words KG.."""
    gg = g.ld(kg)
    s1 = g.ld(kg + 2)
    s2 = g.ld(kg + 3)
    h = g.f("-", x, g.f("+", s1, s1))
    h = g.f("-", h, g.f("*", gg, s1))
    h = g.f("-", h, s2)
    h = g.f("*", h, g.ld(kg + 1))
    ghp = g.f("*", gg, h)
    bp = g.f("+", ghp, s1)
    g.st(kg + 2, g.f("+", ghp, bp))
    gbp = g.f("*", gg, bp)
    out = g.f("+", gbp, s2)
    g.st(kg + 3, g.f("+", gbp, out))
    return out


def _close(g: Gen, s: int) -> None:
    exc = g.s.ld(0, 0)                           # the excitation (its row by I0, moved on by _mix)
    s = g.f("+", s, exc)
    s = g.f("MAX", s, g.k(-20.0))
    s = g.f("MIN", s, g.k(20.0))
    dcx = g.ld(S.DCX)
    g.st(S.DCX, s)
    y = g.f("*", g.ld(S.DCY), g.k(S.DC_POLE))
    y = g.f("+", y, s)
    y = g.f("-", y, dcx)
    g.st(S.DCY, y)
    out = _svf(g, y, S.DG)
    # the line at WP (its mirror below 3), WP one back
    wp = g.ld(S.WP)
    g.addr(wp, None, S.P_LB)
    g.tok = g.raw(_st4, [g.tok, out])
    g.raw(_mirror, [wp, g.k(("i", 3)), out, g.tok], write=False)
    n = g.raw(_isub, [wp, g.k(("i", 1))])
    n = g.raw(_iand, [n, g.k(("i", LINE - 1))])
    g.st(S.WP, n)
    g.st(S.O1, g.ld(S.O0))
    g.st(S.O0, out)


def _step(g: Gen) -> int:
    """the upsampler's phase: + the ratio; above 1, less 1 (a string sample then). Returns phase - 1 (the test)"""
    ph = g.f("+", g.ld(S.SRC), g.pl(S.P_SRCR))
    one = g.k(1.0)
    q = g.s.flag("-", ph, one)                   # ph - 1: above 0 exactly when ph is above 1 (neither for a NaN)
    g.st(S.SRC, g.s.iff("GT", ph, q, "PASS"))
    return q


def _mix(g: Gen) -> None:
    """Crossfade(out1, out0, phase) into the accumulator; the excitation's row one word on"""
    o1 = g.ld(S.O1)
    t = g.f("-", g.ld(S.O0), o1)
    t = g.f("*", t, g.ld(S.SRC))
    t = g.f("+", o1, t)
    on = g.s.ldp(0)                              # (only I0 moved on: its word unused)
    acc = g.s.ld(0, S.ACC_ROW - 1, after=[on])
    g.s.st(0, S.ACC_ROW - 1, g.f("+", acc, t))


# -- the loops ------------------------------------------------------------------------------------------------------
def ktab(pool) -> KTab:
    """the pool's words (plk.KTab) as vsched's table through I2 (frozen: a constant not in it loads alone)"""
    kt = KTab({2: 0})
    for w in pool.words:
        kt.at(w)
    kt.frozen = True
    return kt


def _disp_sample(p, kt: KTab) -> None:
    g = Gen(p, kt)
    d = _delay(g)
    d5, ap, main = _disp(g, d)
    mn = g.f("MIN", ap, main)
    k4 = g.k(4.0)
    g.s.end(mn, k4, d5, ap, main)
    g.emit("strg_a")
    r = g.s.preg
    rd5, rap, rmain = r[d5], r[ap], r[main]

    def stretched():
        h = Gen(p, kt)
        s = _stretched(h, h.s.inp(rap), h.s.inp(rmain))
        _close(h, s)
        h.emit("strg_sc")

    def hermite():
        h = Gen(p, kt)
        s = _hermite(h, h.s.inp(rd5))
        _close(h, s)
        h.emit("strg_hc")
    p.if_(r[mn], "GE", r[k4], stretched, hermite)   # both delays 4 or more (MIN: neither is a NaN here)


def _bridge_sample(p, kt: KTab) -> None:
    g = Gen(p, kt)
    d = _delay(g)
    s = _hermite(g, _bridge(g, d))
    _curve(g, s)
    _close(g, s)
    g.emit("strg_b")


def _sample(p, kt: KTab, disp: bool) -> None:
    g = Gen(p, kt)
    q = _step(g)
    g.s.end(q)
    g.emit("strg_step")
    p.ifz(g.s.preg[q], "GT", lambda: (_disp_sample if disp else _bridge_sample)(p, kt), kind="f")
    m = Gen(p, kt)
    _mix(m)
    m.emit("strg_mix")


def string_loop(p, kt: KTab, disp: bool) -> None:
    """the half's 16 samples (I0 the excitation's row, the accumulator 16 words on; I1 the string, I2 the pool,
    R15 the count); DISP: the dispersion (U_DISP, fixed for the half), else the bridge"""
    p.loop_r(15, S.K.HALF, lambda: _sample(p, kt, disp))


# -- the excitation (2026-11-29): plaits_string._excite's samples, the noise ones then the rest -------------------
def _noise(g: Gen) -> int:
    """rnd01 x 2 - 1 (plk.rnd01_inline's operations, the generator in its pool word)"""
    rng = g.pl(S.P_RNG)
    rng = g.raw(_mul_ssi, [rng, g.k(("i", 1664525))])
    rng = g.raw(_iadd, [g.k(("i", 1013904223)), rng], wishes=I8)
    g.s.st(2, S.P_RNG, rng)
    x = g.raw(_float_by, [g.raw(_lshm1, [rng]), g.k(("i", -31))])
    x = g.f("+", x, x)
    return g.f("+", x, g.k(-1.0))


def _excite_sample(p, kt: KTab, noise: bool) -> None:
    g = Gen(p, kt)
    x = _noise(g) if noise else g.k(0.0)
    g.s.stp(0, _svf(g, x, S.EG))
    g.emit("strg_xn" if noise else "strg_xq")


def excite(p, kt: KTab) -> None:
    """16 samples of the excitation at I0 (its row; I1 the string): min(REM, 16) with noise, then the rest with
    0.0 in (the old loop's samples, in its order: REM counted down at once). R0 = REM on entry; clobbers every
    register"""
    p.iconst(12, S.K.HALF)
    p.iop(1, 0, "MIN", 12)                       # n: the noise samples (REM is never below 0)
    p.iop(0, 0, "-", 1)
    p.sti(S.REM, 1, 0)
    p.iop(12, 12, "-", 1)
    p.sti(S.P_T, 2, 12)                          # 16 - n
    p.ipass(15, 1)
    p.ifz(15, "GT", lambda: p.loop_r(15, None, lambda: _excite_sample(p, kt, True)))
    p.ldi(15, S.P_T, 2)
    p.ifz(15, "GT", lambda: p.loop_r(15, None, lambda: _excite_sample(p, kt, False)))
