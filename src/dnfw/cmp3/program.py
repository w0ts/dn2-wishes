# SPDX-License-Identifier: GPL-3.0-or-later
"""CMP3's DSP code, in the DSL (dnfw.perc.dsl): one program, emitted as SHARC assembly (cmp3.asm) and run in Python as
its exact model. Held bit for bit to dnfw.cmp3.ref, which spells out the design and the order of every operation; this
module says where each value lives and which register holds it. Ported from Digiwerk's fx/mbcomp.c
(GPL-2.0-or-later, used under GPL-3.0-or-later; dnfw.cmp3).

**The entry.** The master's CJUMP to the stock compressor lands on wr_cmp3 (design.SITE_SW). R0, R1 and ASTAT into the
state; the parameter block's first word not MAGIC: 1 into the state's `fresh`, R0, R1 and ASTAT back, and a JUMP to the
stock compressor with every register as the CJUMP left it: the stock compressor, unchanged. MAGIC: every register
CMP3 uses saved (R0-R15, I0-I4, I12, ASTAT), one block, every register
back, and the stock C epilogue back to the master (sw 0x1c2163).

**The block**, in passes over the 32 samples, each a hardware loop with its state in registers:

1. the controls (the knobs clamped, the stock tables read, the crossovers' glide and coefficients, a fresh start);
2. split 1 (per channel): the input -> the low band before its allpass (into lo) and the rest (into hi);
3. split 2 (per channel): lo -> its allpass at the upper edge (lo); the rest -> mid (md) and high (hi);
4. the detector: a band's own signal (or the key) through the stock side-chain filter, max(|L|, |R|) -> g;
5. the gain computer a band: g -> log2, the curve, the smoothing, makeup, 2^x -> g;
6. the MIX a band: g x its wet gain -> g, its dry gain -> d, the stock one-poles;
7. the output: L and R = the bands x their dry gains + the clipped sum of the bands x g; the peak;
8. the guard (the peak at 2^12 or a NaN: a silent block, and the next one fresh), the meter word.
"""

from __future__ import annotations

import math

from ..perc.dsl import Mem, Prog
from . import design as D

C, P, BUF = D.C, D.P, D.BUF
N = D.BLOCK
SAVE_I = (0, 1, 2, 3, 4, 12)
LABEL = "wr_cmp3"


# -- small pieces --------------------------------------------------------------------------------------------------

def clampi(p: Prog, r: int, top: int, t: int) -> None:
    p.iconst(t, 0)
    p.iop(r, r, "MAX", t)
    p.iconst(t, top)
    p.iop(r, r, "MIN", t)


def table(p: Prog, d: int, idx: int, base: int, t: int) -> None:
    """Fd = the word at BASE + 4 x R<idx> (R<idx> and R<t> clobbered; T one of R8..R15)"""
    p.lsh(idx, idx, 2)
    p.iconst(t, base)
    p.iop(idx, t, "+", idx)
    p.seti(4, idx)
    p.ldi(d, 0, 4)


def horner(p: Prog, d: int, x: int, c, t: int) -> None:
    """Fd = (..(c_n x + c_n-1) x + ..) x + c_0 (ref.poly / ref.even)"""
    p.fconst(d, c[-1])
    for k in range(len(c) - 2, -1, -1):
        p.fop(d, d, "*", x)
        p.fconst(t, c[k])
        p.fop(d, d, "+", t)


def recip(p: Prog, d: int, x: int, t: int, u: int) -> None:
    """Fd = 1 / Fx (ref.recip: the bit guess, then NEWTON steps); T, U scratch (U one of R8..R15 not needed)"""
    p.iconst(t, D.RECIP_MAGIC)
    p.iop(d, t, "-", x)
    for _ in range(D.NEWTON):
        p.fop(t, x, "*", d)
        p.fconst(u, 2.0)
        p.fop(t, u, "-", t)
        p.fop(d, d, "*", t)


def exp2(p: Prog, y: int, n: int, f: int, a: int, t: int) -> None:
    """Fy = 2^Fy (ref.exp2); N, F, A, T scratch; N one of R8..R15"""
    p.fconst(t, -126.0)
    p.fop(y, y, "MAX", t)
    p.fconst(t, 128.0)
    p.fop(n, y, "+", t)
    p.trunc(n, n)
    p.iconst(t, 128)
    p.iop(n, n, "-", t)
    p.float0(f, n)
    p.fop(f, y, "-", f)                          # the fraction
    horner(p, a, f, D.EXP2_C, t)
    p.fop(a, a, "*", f)
    p.fconst(t, 1.0)
    p.fop(a, a, "+", t)
    p.lsh(n, n, 23)
    p.iop(y, n, "+", a)                          # 2^n in the exponent


def svf(p: Prog, v: int, s1: int, s2: int, a1: int, a2: int, a3: int, v1: int, v2: int, t: int) -> None:
    """one TPT SVF step (ref.svf): Fv in (destroyed), states Fs1 / Fs2, coefficients; -> Fv1 = bp, Fv2 = lp"""
    p.fop(v, v, "-", s2)
    p.fop(v1, a1, "*", s1)
    p.fop(t, a2, "*", v)
    p.fop(v1, v1, "+", t)
    p.fop(v2, a2, "*", s1)
    p.fop(v2, s2, "+", v2)
    p.fop(t, a3, "*", v)
    p.fop(v2, v2, "+", t)
    p.fop(t, v1, "+", v1)
    p.fop(s1, t, "-", s1)
    p.fop(t, v2, "+", v2)
    p.fop(s2, t, "-", s2)


def ptr(p: Prog, i: int, word: int, r: int = 0) -> None:
    p.ld(r, word)
    p.seti(i, r)


def addr(p: Prog, i: int, a: int, r: int = 0) -> None:
    p.iconst(r, a)
    p.seti(i, r)


# -- 1. the controls -----------------------------------------------------------------------------------------------

def _coef(p: Prog) -> None:
    """F0 = log2 Hz -> F1, F2, F3 = the Butterworth SVF's a1, a2, a3 (ref.coefs); clobbers R0-R11"""
    exp2(p, 0, 8, 1, 2, 3)                       # F0 = Hz
    p.fconst(3, D.FC_LO)
    p.fop(0, 0, "MAX", 3)
    p.fconst(3, D.FC_HI)
    p.fop(0, 0, "MIN", 3)
    p.fconst(3, math.pi / D.FS)
    p.fop(0, 0, "*", 3)                          # w
    p.fop(4, 0, "*", 0)                          # w^2
    horner(p, 5, 4, D.SIN_C, 3)
    p.fop(5, 5, "*", 0)                          # sin w
    horner(p, 6, 4, D.COS_C, 3)                  # cos w
    recip(p, 7, 6, 3, 9)
    p.fop(7, 5, "*", 7)                          # g = tan w
    p.fconst(3, D.K_BW)
    p.fop(8, 7, "+", 3)
    p.fop(8, 7, "*", 8)
    p.fconst(3, 1.0)
    p.fop(8, 8, "+", 3)
    recip(p, 1, 8, 3, 9)                         # a1
    p.fop(2, 7, "*", 1)                          # a2
    p.fop(3, 7, "*", 2)                          # a3


def coef(p: Prog) -> None:
    p.call("coef", lambda: _coef(p))


def bands_control(p: Prog) -> None:
    for b in range(3):
        p.ld(0, P[f"thr{b}"])
        clampi(p, 0, 127, 8)
        p.float0(0, 0)
        p.fconst(1, 1.0 / 127.0)
        p.fop(0, 0, "*", 1)
        p.fconst(1, 60.0)
        p.fop(0, 0, "*", 1)
        p.fconst(1, -60.0)
        p.fop(0, 0, "+", 1)
        p.fconst(1, D.LOG2_PER_DB)
        p.fop(0, 0, "*", 1)
        p.st(C[f"thr{b}"], 0)
        p.ld(0, P[f"rat{b}"])
        clampi(p, 0, 8, 8)

        def ratio():
            p.dec(0, 0)
            table(p, 1, 0, D.TAB_RINV, 8)
            p.fconst(2, 1.0)
            p.fop(1, 1, "-", 2)
        p.fconst(1, 0.0)
        p.ifz(0, "NE", ratio)
        p.st(C[f"q{b}"], 1)
        for knob, tab, a, a1 in (("atk", D.TAB_ATK, "ca", "ca1"), ("rel", D.TAB_REL, "cr", "cr1")):
            p.ld(0, P[f"{knob}{b}"])
            clampi(p, 0, 127, 8)
            table(p, 1, 0, tab, 8)
            p.st(C[f"{a}{b}"], 1)
            p.fconst(2, 1.0)
            p.fop(2, 2, "-", 1)
            p.st(C[f"{a1}{b}"], 2)
        p.ld(0, P[f"mup{b}"])
        clampi(p, 0, 127, 8)
        p.float0(0, 0)
        p.fconst(1, D.MUP_LOG2 / 127.0)
        p.fop(0, 0, "*", 1)
        p.st(C[f"tmk{b}"], 0)
        p.ld(0, P[f"mix{b}"])
        clampi(p, 0, 127, 8)
        p.iconst(1, 127)
        p.iop(1, 1, "-", 0)                      # 127 - m
        table(p, 2, 0, D.TAB_MIX, 8)
        p.st(C[f"tw{b}"], 2)
        table(p, 2, 1, D.TAB_MIX, 8)
        p.st(C[f"td{b}"], 2)


def xover_targets(p: Prog) -> None:
    for knob, oct_, base, word in (("xlo", D.XLO_OCT, D.LOG2_30, "tlo"), ("xhi", D.XHI_OCT, D.LOG2_1000, "thi")):
        p.ld(0, P[knob])
        clampi(p, 0, 127, 8)
        p.float0(0, 0)
        p.fconst(1, oct_ / 127.0)
        p.fop(0, 0, "*", 1)
        p.fconst(1, base)
        p.fop(0, 0, "+", 1)
        p.st(C[word], 0)


def fresh_start(p: Prog) -> None:
    """every kept word at rest, the crossovers on their targets, makeup on its target (ref.control)"""
    first, n = C[D.PERSIST[0]], len(D.PERSIST)
    assert all(C[w] == first + 4 * k for k, w in enumerate(D.PERSIST))
    addr(p, 0, first)
    p.iconst(0, 0)
    p.loop_r(1, n, lambda: p.stpost(0, 0))
    p.ld(0, C["tlo"])
    p.st(C["lflo"], 0)
    p.ld(0, C["thi"])
    p.st(C["lfhi"], 0)
    for b in range(3):
        p.ld(0, C[f"tmk{b}"])
        p.st(C[f"mk{b}"], 0)
    p.iconst(0, 0)
    p.st(C["fresh"], 0)


def glide(p: Prog) -> None:
    for word, tg in (("lflo", "tlo"), ("lfhi", "thi")):
        p.ld(0, C[tg])
        p.ld(1, C[word])
        p.fop(2, 0, "-", 1)
        p.fconst(3, 1.0 - D.XO_A)
        p.fop(2, 2, "*", 3)
        p.fop(2, 1, "+", 2)
        p.fop(3, 2, "-", 0)
        p.fabs_(3, 3)
        p.fconst(4, 1e-5)
        p.if_(3, "LT", 4, lambda: p.fpass(2, 0))
        p.st(C[word], 2)


def controls(p: Prog) -> None:
    bands_control(p)
    xover_targets(p)
    p.ld(0, C["fresh"])
    p.ifz(0, "NE", lambda: fresh_start(p))
    glide(p)
    for op, names in (("MIN", ("la1", "la2", "la3")), ("MAX", ("ha1", "ha2", "ha3"))):
        p.ld(0, C["lflo"])
        p.ld(1, C["lfhi"])
        p.fop(0, 0, op, 1)
        coef(p)
        for k, n in enumerate(names):
            p.st(C[n], k + 1)
    for b in range(3):
        p.ld(0, C[f"tmk{b}"])
        p.ld(1, C[f"mk{b}"])
        p.fop(0, 0, "-", 1)
        p.fconst(1, 1.0 / N)
        p.fop(0, 0, "*", 1)
        p.st(C[f"mks{b}"], 0)
    p.fconst(1, D.UNDENORM)
    for n in D.PERSIST:
        if not n.startswith(("xl", "xr", "lf", "mk")):
            p.ld(0, C[n])
            p.fop(0, 0, "+", 1)
            p.fop(0, 0, "-", 1)
            p.st(C[n], 0)
    p.ld(0, P["scf"])                      # (2.2.0) the detectors' filter: stock's table at SCF (64: the stage-1 program)
    clampi(p, 0, 127, 8)
    table(p, 0, 0, D.TAB_SCF, 8)
    p.fconst(1, 0.5)
    p.fop(2, 1, "*", 0)
    p.fop(2, 1, "-", 2)
    p.st(C["sb0"], 2)
    p.fconst(1, 0.0)
    p.fop(2, 1, "-", 0)
    p.st(C["sp"], 2)


# -- 2, 3. the crossover -------------------------------------------------------------------------------------------

def split1(p: Prog, c: int) -> None:
    st = [C[f"{n}{c}"] for n in ("p1", "p2", "q1", "q2")]
    for k, a in enumerate(st):
        p.ld(1 + k, a)
    for k, n in enumerate(("la1", "la2", "la3")):
        p.ld(5 + k, C[n])
    p.fconst(8, 2.0 * D.K_BW)
    ptr(p, 0, C["pinr" if c else "pinl"])
    addr(p, 1, BUF[f"lo{c}"])
    addr(p, 2, BUF[f"hi{c}"])

    def body():
        p.ldpost(9, 0)                           # x
        p.fpass(14, 9)
        svf(p, 14, 1, 2, 5, 6, 7, 10, 11, 13)    # split 1's first SVF: bp R10, lp R11
        p.fop(13, 8, "*", 10)
        p.fop(9, 9, "-", 13)                     # the allpass AP2(lo)
        svf(p, 11, 3, 4, 5, 6, 7, 10, 14, 13)    # LP4(lo): R14
        p.stpost(1, 14)
        p.fop(9, 9, "-", 14)                     # HP4(lo): the rest
        p.stpost(2, 9)
    p.loop_hw(N, body)
    for k, a in enumerate(st):
        p.st(a, 1 + k)


def split2(p: Prog, c: int) -> None:
    st = [C[f"{n}{c}"] for n in ("u1", "u2", "v1", "v2", "w1", "w2")]
    for k, a in enumerate(st):
        p.ld(1 + k, a)
    for k, n in enumerate(("ha1", "ha2", "ha3")):
        p.ld(7 + k, C[n])
    p.fconst(10, 2.0 * D.K_BW)
    addr(p, 0, BUF[f"lo{c}"])
    addr(p, 2, BUF[f"hi{c}"])
    addr(p, 3, BUF[f"md{c}"])

    def body():
        p.ldi(11, 0, 0)                          # the low band before its allpass
        p.fpass(0, 11)
        svf(p, 0, 1, 2, 7, 8, 9, 13, 14, 15)
        p.fop(15, 10, "*", 13)
        p.fop(11, 11, "-", 15)                   # the low band: AP2(hi) of LP4(lo)
        p.stpost(0, 11)
        p.ldi(11, 0, 2)                          # the rest
        p.fpass(0, 11)
        svf(p, 0, 3, 4, 7, 8, 9, 13, 14, 15)
        p.fop(15, 10, "*", 13)
        p.fop(11, 11, "-", 15)                   # AP2(hi) of the rest
        svf(p, 14, 5, 6, 7, 8, 9, 13, 0, 15)     # LP4(hi): the mid band, R0
        p.stpost(3, 0)
        p.fop(11, 11, "-", 0)                    # HP4(hi): the high band
        p.stpost(2, 11)
    p.loop_hw(N, body)
    for k, a in enumerate(st):
        p.st(a, 1 + k)


# -- 4. the detector -----------------------------------------------------------------------------------------------

def detect(p: Prog, b: int, src_l, src_r, dst: int) -> None:
    """band B's states (3: the key's); SRC_L / SRC_R: a buffer address (int) or a pointer word ("pscl")"""
    st = [C[f"{n}{b}"] for n in ("xl", "yl", "xr", "yr")]
    for k, a in enumerate(st):
        p.ld(1 + k, a)
    p.ld(5, C["sb0"])
    p.ld(6, C["sp"])
    for i, s in ((0, src_l), (1, src_r)):
        if isinstance(s, str):
            ptr(p, i, C[s])
        else:
            addr(p, i, s)
    addr(p, 2, dst)

    def body():
        p.ldpost(7, 0)
        p.ldpost(8, 1)
        p.fop(9, 7, "-", 1)
        p.fop(9, 5, "*", 9)
        p.fop(10, 6, "*", 2)
        p.fop(11, 9, "+", 10)
        p.fop(9, 8, "-", 3)
        p.fop(9, 5, "*", 9)
        p.fop(10, 6, "*", 4)
        p.fop(13, 9, "+", 10)
        p.fpass(1, 7)
        p.fpass(2, 11)
        p.fpass(3, 8)
        p.fpass(4, 13)
        p.fabs_(11, 11)
        p.fabs_(13, 13)
        p.fop(11, 11, "MAX", 13)
        p.stpost(2, 11)
    p.loop_hw(N, body)
    for k, a in enumerate(st):
        p.st(a, 1 + k)


def detectors(p: Prog) -> None:
    def keyed():
        detect(p, 3, "pscl", "pscr", BUF["key"])

    def own():
        for b, n in enumerate(("lo", "md", "hi")):
            detect(p, b, BUF[f"{n}0"], BUF[f"{n}1"], BUF[f"g{b}"])
    p.ld(0, C["key"])
    p.ifz(0, "NE", keyed, own)


# -- 5. the gain computer ------------------------------------------------------------------------------------------

def gains(p: Prog, b: int) -> None:
    names = ("thr", "q", "ca", "ca1", "cr", "cr1")
    for k, n in enumerate(names):
        p.ld(1 + k, C[f"{n}{b}"])
    p.ld(7, C[f"y1{b}"])
    p.ld(8, C[f"y2{b}"])
    p.ld(9, C[f"mk{b}"])
    p.ld(10, C[f"mks{b}"])
    p.ld(0, C["key"])
    p.iconst(11, BUF[f"g{b}"])
    p.iconst(13, BUF["key"])
    p.ifz(0, "NE", lambda: p.ipass(11, 13))
    p.seti(0, 11)                                # the levels: the band's own, or the key's
    addr(p, 1, BUF[f"g{b}"])

    def body():
        p.ldpost(0, 0)                           # the level
        p.iconst(11, 0x7F800000)
        p.iop(11, 0, "AND", 11)
        p.iconst(13, -23)
        p.float_(11, 11, 13)
        p.fconst(13, 127.0)
        p.fop(11, 11, "-", 13)                   # the exponent
        p.iconst(13, 0x7FFFFF)
        p.iop(0, 0, "AND", 13)
        p.iconst(13, 0x3F800000)
        p.iop(0, 0, "OR", 13)
        p.fconst(13, 1.0)
        p.fop(0, 0, "-", 13)                     # t: the mantissa - 1
        horner(p, 14, 0, D.LOG2_C, 13)
        p.fop(14, 14, "*", 0)
        p.fop(11, 11, "+", 14)                   # log2 of the level
        p.fop(11, 11, "-", 1)
        p.fop(11, 11, "*", 2)
        p.fconst(13, 0.0)
        p.fop(11, 11, "MIN", 13)                 # gc
        p.fop(14, 5, "*", 7)
        p.fop(7, 6, "*", 11)
        p.fop(7, 7, "+", 14)
        p.fop(7, 7, "MIN", 11)                   # y1: instant attack, release one-pole
        p.fop(7, 7, "+", 13)                     # (+ 0: a MIN of two zeros is -0 on the DSP, ref.Ref.block)
        p.fop(13, 3, "*", 8)
        p.fop(14, 4, "*", 7)
        p.fop(8, 13, "+", 14)                    # y2
        p.fop(0, 8, "+", 9)                      # + makeup
        p.fop(9, 9, "+", 10)
        exp2(p, 0, 13, 14, 15, 11)
        p.stpost(1, 0)
    p.loop_hw(N, body)
    p.st(C[f"y1{b}"], 7)
    p.st(C[f"y2{b}"], 8)
    p.st(C[f"mk{b}"], 9)


# -- 6. the MIX -----------------------------------------------------------------------------------------------------

def mixes(p: Prog, b: int) -> None:
    p.ld(1, C[f"mw{b}"])
    p.ld(2, C[f"md{b}"])
    p.ld(3, C[f"tw{b}"])
    p.ld(4, C[f"td{b}"])
    p.fconst(5, D.MIX_C)
    addr(p, 0, BUF[f"g{b}"])
    addr(p, 2, BUF[f"d{b}"])

    def body():
        p.ldi(6, 0, 0)
        p.fop(6, 6, "*", 1)
        p.stpost(0, 6)                           # g x the wet gain
        p.stpost(2, 2)                           # the dry gain
        p.fop(7, 1, "-", 3)
        p.fop(7, 5, "*", 7)
        p.fop(1, 3, "+", 7)
        p.fop(7, 2, "-", 4)
        p.fop(7, 5, "*", 7)
        p.fop(2, 4, "+", 7)
    p.loop_hw(N, body)
    p.st(C[f"mw{b}"], 1)
    p.st(C[f"md{b}"], 2)


# -- 7. the output ---------------------------------------------------------------------------------------------------

def output(p: Prog) -> None:
    gk = [(BUF[n] - BUF["g0"]) // 4 for n in ("g0", "g1", "g2", "d0", "d1", "d2")]
    bk = {n: (BUF[n] - BUF["lo0"]) // 4 for n in ("lo0", "lo1", "md0", "md1", "hi0", "hi1")}
    assert gk[0] == 0 and bk["lo0"] == 0
    addr(p, 0, BUF["g0"])
    addr(p, 1, BUF["lo0"])
    ptr(p, 2, C["poutl"])
    ptr(p, 3, C["poutr"])
    p.fconst(7, 1.0)
    p.fconst(8, -1.0)
    p.fconst(9, 0.0)

    def chan(c, o):
        p.fop(14, 1, "*", 10)
        p.fop(0, 2, "*", 11)
        p.fop(14, 14, "+", 0)
        p.fop(0, 3, "*", 13)
        p.fop(14, 14, "+", 0)
        p.fop(14, 14, "MIN", 7)
        p.fop(14, 14, "MAX", 8)                  # the wet, clipped at +-1.0
        p.fop(15, 4, "*", 10)
        p.fop(0, 5, "*", 11)
        p.fop(15, 15, "+", 0)
        p.fop(0, 6, "*", 13)
        p.fop(15, 15, "+", 0)
        p.fop(15, 15, "+", 14)
        p.stpost(o, 15)
        p.fabs_(0, 15)
        p.fop(9, 9, "MAX", 0)

    def body():
        for k, r in zip(gk[1:], (2, 3, 4, 5, 6)):
            p.ldi(r, k, 0)
        p.ldpost(1, 0)                           # g0 last: I0 one word on
        p.ldi(11, bk["md0"], 1)
        p.ldi(13, bk["hi0"], 1)
        p.ldpost(10, 1)                          # lo0 last: I1 one word on
        chan(0, 2)
        p.ldi(10, bk["lo1"] - 1, 1)
        p.ldi(11, bk["md1"] - 1, 1)
        p.ldi(13, bk["hi1"] - 1, 1)
        chan(1, 3)
    p.loop_hw(N, body)
    p.st(C["peak"], 9)


def guard(p: Prog) -> None:
    def silent():
        for w in ("poutl", "poutr"):
            ptr(p, 0, C[w])
            p.iconst(1, 0)
            p.loop_r(2, N, lambda: p.stpost(0, 1))
        p.iconst(0, 1)
        p.st(C["fresh"], 0)
    p.ld(0, C["peak"])
    p.iconst(1, 0x7FFFFFFF)
    p.iop(0, 0, "AND", 1)
    p.iconst(1, D.GUARD)
    p.if_(0, "GE", 1, silent, kind="i")
    p.ld(0, C["y20"])
    p.ld(1, C["y21"])
    p.fop(0, 0, "MIN", 1)
    p.ld(1, C["y22"])
    p.fop(0, 0, "MIN", 1)
    p.fconst(1, D.DB_PER_LOG2)
    p.fop(0, 0, "*", 1)
    p.fconst(1, 0.0)
    p.fop(0, 0, "+", 1)
    p.st(D.STOCK_Y2, 0)                          # the stock Compressor page's meter: the deepest band


# -- the program -----------------------------------------------------------------------------------------------------

def save(p: Prog) -> None:
    """R2-R15 and the I registers (R0, R1 and ASTAT went first: entry)"""
    for k in range(2, 16):
        p.st(C[f"sv{k}"], k)
    for i in SAVE_I:
        p.e(f"DM({C[f'svi{i}']:#x}) = I{i};")
        if p.run:
            p.mem.put(C[f"svi{i}"], p.i[i] if i < 8 else 0)


def _restore_regs(p: Prog) -> None:
    p.e(f"ASTAT = DM({C['sva']:#x});")
    for i in SAVE_I:
        if i != 12:
            p.e(f"I{i} = DM({C[f'svi{i}']:#x});")
            if p.run:
                p.i[i] = p.mem.get(C[f"svi{i}"])
    for k in range(16):
        p.ld(k, C[f"sv{k}"])


def ret(p: Prog) -> None:
    """every register back, and back to the master as a C function returns"""
    _restore_regs(p)
    if p.run:
        p.mem.put(C["went"], 2)
        return
    p.e("I12 = DM(M7, I6);")
    p.e("JUMP (M14, I12) (DB);")
    p.e("RFRAME;")
    p.e("NOP;")


def pointers(p: Prog) -> None:
    """the I/O descriptor the master passed in R12 (design.IO): its buffers' addresses into the state"""
    p.ld(0, C["sv12"])
    p.seti(4, 0)
    p.ldi(0, 1, 4)
    p.seti(4, 0)
    for k, w in enumerate(("pinl", "pinr", "pscl", "pscr")):
        p.ldi(1, k, 4)
        p.st(C[w], 1)
    p.ld(0, C["sv12"])
    p.seti(4, 0)
    p.ldi(0, 3, 4)
    p.seti(4, 0)
    for k, w in enumerate(("poutl", "poutr")):
        p.ldi(1, k, 4)
        p.st(C[w], 1)
    p.ld(0, C["pinl"])
    p.ld(1, C["pscl"])
    p.iop(0, 0, "-", 1)
    p.iconst(1, 0)
    p.ifz(0, "NE", lambda: p.iconst(1, 1))       # a sidechain bus that is not the input: the key
    p.st(C["key"], 1)


def block(p: Prog) -> None:
    pointers(p)
    controls(p)
    for c in range(2):
        split1(p, c)
    for c in range(2):
        split2(p, c)
    detectors(p)
    for b in range(3):
        gains(p, b)
    for b in range(3):
        mixes(p, b)
    output(p)
    guard(p)


def entry(p: Prog, ready: bool = True) -> None:
    """from the master's CJUMP: the stock compressor (no MAGIC), or one block of CMP3"""
    def off():
        p.iconst(0, 1)
        p.st(C["fresh"], 0)
        p.ld(0, C["sv0"])
        p.ld(1, C["sv1"])
        p.e(f"ASTAT = DM({C['sva']:#x});")
        if p.run:
            p.mem.put(C["went"], 1)
            return
        p.jump_abs("", D.STOCK_COMP, "the stock compressor, entered as the master called it: every register its")
    if p.run:
        p.mem.put(C["went"], 0)
    p.st(C["sv0"], 0)
    p.st(C["sv1"], 1)
    p.e(f"DM({C['sva']:#x}) = ASTAT;")
    if ready:
        take_words(p)
    p.ld(0, P["magic"])
    p.iconst(1, D.MAGIC)
    p.if_(0, "NE", 1, off, kind="i")
    if p.run and p.mem.get(C["went"]) == 1:
        return
    save(p)
    if ready:
        gap(p)
    block(p)
    ret(p)


def take_words(p: Prog) -> None:
    """(2.2.0) the ColdFire's words: the parameter block copied from the READY page (design.ready_ddr) when its change
    word moved, and every block while it is 0 (nothing sent since the boot: K_READY's zeros, so no MAGIC). L1 holds no boot
    image of the words (dnfw.waverider.dsp L1B2_FREE), so whatever `pgen` and the block hold at power-on, the first block
    takes the page's. One DDR read a block otherwise. R0, R1 only (saved)"""
    at = D.ready_ddr()

    def copy():
        p.st(C["pgen"], 0)
        for k, n in enumerate(D.PAR_NAMES):
            p.ld(1, at + 4 + 4 * k)
            p.st(P[n], 1)
    p.ld(0, at)
    p.ld(1, C["pgen"])
    p.ifz(0, "EQ", lambda: p.iconst(1, 1))    # (change word 0: R1 made unequal, so the copy runs)
    p.if_(0, "NE", 1, copy, kind="i")


def gap(p: Prog) -> None:
    """(2.2.0) after save(): a block since CMP3 last ran that it did not run (the unit not LIVE: the host's stock path; a
    switch to STOCK) starts it fresh, as the stock path's own fresh would (block_count.asm's count, design.BLOCKS)"""
    def stale():
        p.iconst(1, 1)
        p.st(C["fresh"], 1)
    p.ld(0, D.BLOCKS)
    p.ld(1, C["seen"])
    p.iconst(13, 1)                        # (R12: the master's I/O descriptor, read by pointers())
    p.iop(1, 13, "+", 1)
    p.if_(0, "NE", 1, stale, kind="i")
    p.st(C["seen"], 0)


def program(prefix: str = "c3") -> str:
    from ..perc import flow as _FLOW
    p = Prog("emit", prefix=prefix)
    p.raw("// cmp3.asm -- CMP3, the 3-band master compressor (dnfw.cmp3; ported from Digiwerk's fx/mbcomp.c,")
    p.raw("// GPL-2.0-or-later, used under GPL-3.0-or-later). GENERATED from dnfw.cmp3.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(f".GLOBAL {LABEL}.;")
    p.raw(f"{LABEL}.:")
    entry(p)
    p.emit_subs()
    p.raw(f".{LABEL}..end:")
    p.raw(f"      .type {LABEL}.,STT_FUNC;")
    return _FLOW.fold_text(p.text())


def run(mem: Mem, regs: dict[int, int] | None = None) -> tuple[str, Prog]:
    """the model: one call on MEM (the parameter block, the I/O descriptor and its buffers, the tables, the state)
    -> ('stock' | 'ours', the Prog)"""
    p = Prog("run", mem=mem)
    for k, v in (regs or {}).items():
        p.r[k] = v & 0xFFFFFFFF
    entry(p)
    return ("stock" if mem.get(C["went"]) == 1 else "ours"), p


def init_words() -> dict[int, int]:
    """the state as the code expects it at power-on: zeros, `fresh` 1 (the first block with MAGIC starts fresh)"""
    out = {a: 0 for a in D.state_addrs()}
    out[C["fresh"]] = 1
    return out


# -- (2.2.0) CMP3 a genie of the wish-fx lamp (the User 2026-12-28: "it should fit like any lamp"): cmp3.asm the host in the
# base, three instructions (the master's CJUMP lands on its one-entry genie table: a JUMP to wr_cm3_gnone as built, to the
# unit's entry once the loader made it LIVE; wr_cm3_gnone: the stock compressor, every register as the master left them);
# u_cmp3.asm the whole program above (dnfw.waverider.loader CMP3_UNITS). A block the unit did not run starts it fresh (gap)
HOST_LABEL = "wr_cmp3"
GNONE = "wr_cm3_gnone"


def host_program() -> str:
    """cmp3.asm: the master's CJUMP target, its genie table's one entry, wr_cm3_gnone"""
    from ..waverider import loader as LD
    p = Prog("emit", prefix="cm3h")
    p.raw("// cmp3.asm -- CMP3's host in the master compressor's slot: its genie table (the engine is the unit u_cmp3).")
    p.raw("// GENERATED by scripts/gen_cmp3_asm.py from dnfw.cmp3.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(f".GLOBAL {HOST_LABEL}.;")
    p.raw(f"{HOST_LABEL}.:")
    LD.fall_table(p, "cmp3", GNONE)
    p.e("NOP;", "(BRANCH-WIN: 3 parcels between two branches, scripts/gate_hwrules.py)")
    p.jump_abs("", D.STOCK_COMP, "the stock compressor, entered as the master called it")
    p.raw(f".{HOST_LABEL}..end:")
    p.raw(f"      .type {HOST_LABEL}.,STT_FUNC;")
    return p.text()


def unit_program() -> str:
    """u_cmp3.asm: CMP3, entered from cmp3.asm's genie table with the master's registers"""
    from ..perc import flow as _FLOW
    from ..waverider import loader as LD
    name = LD.ins_entry_label("CMP3", "run")
    p = Prog("emit", prefix="c3")
    p.raw("// u_cmp3.asm -- CMP3, the 3-band master compressor, as a genie's unit (dnfw.waverider.loader CMP3_UNITS; ported from")
    p.raw("// Digiwerk's fx/mbcomp.c, GPL-2.0-or-later, used under GPL-3.0-or-later). GENERATED by scripts/gen_cmp3_asm.py from")
    p.raw("// dnfw.cmp3.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(f".GLOBAL {name}.;")
    p.raw(f"{name}.:")
    entry(p)
    p.emit_subs()
    p.raw(f".{name}..end:")
    p.raw(f"      .type {name}.,STT_FUNC;")
    return _FLOW.fold_text(p.text())
