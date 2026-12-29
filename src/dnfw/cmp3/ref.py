# SPDX-License-Identifier: GPL-3.0-or-later
"""CMP3, the reference: float32 throughout (numpy's IEEE single, rounded to nearest), every operation in the order
the DSP code (dnfw.cmp3.program) does it, so the two agree bit for bit; the SHARC runner then holds the assembled code
to the program (scripts/sharc_cmp3_step.py). Ported from Digiwerk's fx/mbcomp.c (GPL-2.0-or-later, used under
GPL-3.0-or-later; dnfw.cmp3).

    r = Ref(tables)                       # tables: design.stock_tables(section7) (address -> word)
    out_l, out_r = r.block(par, in_l, in_r, sc_l, sc_r)    # par: design.par_words(...); sc None: self-detection

Where it follows Digiwerk and where it does not:

- the same: the crossover (two Linkwitz-Riley splits from five TPT state-variable filters a channel, the low band
  allpassed at the upper edge so the bands sum to a flat allpass), each band's stock-law detector (the stock
  side-chain filter at its neutral SCF 64 on the band, max(|L|, |R|)), its log2 (degree 4) and 2^x (degree 3)
  polynomials, the stock smoothing pair, makeup's ramp over a block, the stock tables read in place, the crossovers'
  glide, the wet clip at +-1.0 after the bands' gains, the stock MIX one-poles a band (CMP3's per-band form);
- branch-free where Digiwerk branches: the curve is MIN((l2 - thr) (1/r - 1), 0) (the same law, rounded once
  differently), and RAT 0 (1:1) has 1/r - 1 = 0, so its gain reduction is exactly 0; floor() in 2^x is
  trunc(y + 128) - 128; every band runs every block (no idle paths: the cost is the worst case's, always);
- no dry crossfade to the raw input at MIX 0 (Digiwerk's CMP2 bypass): the dry is always the bands' sum, an allpassed
  input in phase with the wet; with CMP3 off the stock compressor runs instead, which is the bypass;
- the sidechain: stock's SCS picks the bus (the master passes it); SCS 0 (the comp input itself) detects each band on
  its own signal, any other source detects every band on the key (as Digiwerk's SCS 1);
- the crossovers' coefficients from 2^x, the Taylor sin / cos and Newton's 1/x (no division on the DSP);
- the guard: a block whose output reaches 2^12 or holds a NaN is silent, and the next block starts fresh (every
  state at rest, the MIX gains from 0: the stock one-poles fade it in); no scrub (Digiwerk's CMP1 repairs);
- a fresh start (the first block after CMP3 was off, or a guard trip) fades in the same way.
"""

from __future__ import annotations

import math
import struct

import numpy as np

from . import design as D

F = np.float32
BLOCK = D.BLOCK


def bits(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(F(x))))[0]


def flt(b: int) -> np.float32:
    return F(struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0])


def s32(v: int) -> int:
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >> 31 else v


def fmin(a, b):
    """the SHARC's MIN: a NaN operand gives all ones (as dnfw.perc.dsl)"""
    if math.isnan(a) or math.isnan(b):
        return flt(0xFFFFFFFF)
    return F(min(a, b))


def fmax(a, b):
    if math.isnan(a) or math.isnan(b):
        return flt(0xFFFFFFFF)
    return F(max(a, b))


def fabs(a):
    return flt(0xFFFFFFFF) if math.isnan(a) else flt(bits(a) & 0x7FFFFFFF)


def poly(c, x) -> np.float32:
    """Horner from the top coefficient, ending on c[0] (no constant term): ((c_n x + c_n-1) x + ...) x + c_0"""
    p = F(c[-1])
    for k in range(len(c) - 2, -1, -1):
        p = p * x
        p = p + F(c[k])
    return p


def log2(lev) -> np.float32:
    """Digiwerk's MB_LOG2 without its branch: the exponent field as a float, minus 127, plus t p(t)"""
    u = bits(lev)
    e = F(float(s32(u & 0x7F800000)) * 2.0 ** -23)
    e = e - F(127.0)
    t = flt((u & 0x7FFFFF) | 0x3F800000) - F(1.0)
    p = poly(D.LOG2_C, t)
    p = p * t
    return e + p


def exp2(y) -> np.float32:
    """Digiwerk's MB_EXP2 for y >= -126: 2^floor(y) in the exponent bits, times 1 + f p(f)"""
    y = fmax(y, F(-126.0))
    s = y + F(128.0)
    n = int(math.trunc(float(s))) if math.isfinite(float(s)) else 0
    n = max(-(1 << 31), min((1 << 31) - 1, n)) - 128       # TRUNC saturates
    f = y - F(float(n))
    p = poly(D.EXP2_C, f)
    p = p * f
    p = p + F(1.0)
    return flt(bits(p) + (n << 23))


def recip(x) -> np.float32:
    r = flt(D.RECIP_MAGIC - bits(x))
    for _ in range(D.NEWTON):
        t = x * r
        t = F(2.0) - t
        r = r * t
    return r


def even(c, x2) -> np.float32:
    """c0 + x2 (c1 + x2 (c2 + ...)): fxmath's fx_cos_q form"""
    p = F(c[-1])
    for k in range(len(c) - 2, -1, -1):
        p = p * x2
        p = p + F(c[k])
    return p


def coefs(lf) -> tuple:
    """the SVF's a1, a2, a3 at 2^lf Hz, Butterworth"""
    hz = exp2(lf)
    hz = fmax(hz, F(D.FC_LO))
    hz = fmin(hz, F(D.FC_HI))
    w = hz * F(math.pi / D.FS)
    x2 = w * w
    s = even(D.SIN_C, x2)
    s = s * w
    c = even(D.COS_C, x2)
    g = s * recip(c)
    t = g + F(D.K_BW)
    t = g * t
    t = t + F(1.0)
    a1 = recip(t)
    a2 = g * a1
    a3 = g * a2
    return a1, a2, a3


def svf(st: dict, i1: str, i2: str, a, v0) -> tuple:
    """one TPT SVF step on state words I1, I2 (fxmath FX_SVF's order) -> (lp, bp)"""
    a1, a2, a3 = a
    ic1, ic2 = st[i1], st[i2]
    v3 = v0 - ic2
    v1 = a1 * ic1
    t = a2 * v3
    v1 = v1 + t
    v2 = a2 * ic1
    v2 = ic2 + v2
    t = a3 * v3
    v2 = v2 + t
    t = v1 + v1
    st[i1] = t - ic1
    t = v2 + v2
    st[i2] = t - ic2
    return v2, v1


def undenorm(x):
    return (x + F(D.UNDENORM)) - F(D.UNDENORM)


class Ref:
    def __init__(self, tables: dict[int, int]):
        self.tab = tables
        self.s = {n: F(0.0) for n in D.PERSIST}
        self.fresh = True
        self.trips = 0
        self.y2db = F(0.0)

    def t(self, addr: int) -> np.float32:
        return flt(self.tab[addr])

    def control(self, par: dict[int, int]) -> dict:
        s = self.s
        k = {n: s32(par.get(D.P[n], 0)) for n in D.PAR_NAMES[1:]}
        d = {}
        for b in range(3):
            thr = min(max(k[f"thr{b}"], 0), 127)
            rat = min(max(k[f"rat{b}"], 0), 8)
            atk = min(max(k[f"atk{b}"], 0), 127)
            rel = min(max(k[f"rel{b}"], 0), 127)
            mup = min(max(k[f"mup{b}"], 0), 127)
            mix = min(max(k[f"mix{b}"], 0), 127)
            v = F(float(thr)) * F(1.0 / 127.0)
            v = v * F(60.0)
            v = v + F(-60.0)
            d[f"thr{b}"] = v * F(D.LOG2_PER_DB)
            d[f"q{b}"] = F(0.0) if rat == 0 else self.t(D.TAB_RINV + 4 * (rat - 1)) - F(1.0)
            ca = self.t(D.TAB_ATK + 4 * atk)
            d[f"ca{b}"], d[f"ca1{b}"] = ca, F(1.0) - ca
            cr = self.t(D.TAB_REL + 4 * rel)
            d[f"cr{b}"], d[f"cr1{b}"] = cr, F(1.0) - cr
            d[f"tmk{b}"] = F(float(mup)) * F(D.MUP_LOG2 / 127.0)
            d[f"tw{b}"] = self.t(D.TAB_MIX + 4 * mix)
            d[f"td{b}"] = self.t(D.TAB_MIX + 4 * (127 - mix))
        xlo = min(max(k["xlo"], 0), 127)
        xhi = min(max(k["xhi"], 0), 127)
        tlo = F(float(xlo)) * F(D.XLO_OCT / 127.0)
        tlo = tlo + F(D.LOG2_30)
        thi = F(float(xhi)) * F(D.XHI_OCT / 127.0)
        thi = thi + F(D.LOG2_1000)
        if self.fresh:
            for n in D.PERSIST:
                s[n] = F(0.0)
            s["lflo"], s["lfhi"] = tlo, thi
            for b in range(3):
                s[f"mk{b}"] = d[f"tmk{b}"]
            self.fresh = False
        for n, tg in (("lflo", tlo), ("lfhi", thi)):
            e = tg - s[n]
            e = e * F(1.0 - D.XO_A)
            e = s[n] + e
            a = e - tg
            a = fabs(a)
            if a < F(1e-5):
                e = tg
            s[n] = e
        lo = fmin(s["lflo"], s["lfhi"])
        hi = fmax(s["lflo"], s["lfhi"])
        d["la"] = coefs(lo)
        d["ha"] = coefs(hi)
        for b in range(3):
            e = d[f"tmk{b}"] - s[f"mk{b}"]
            d[f"mks{b}"] = e * F(1.0 / BLOCK)
        for n in D.PERSIST:
            if not n.startswith(("xl", "xr", "lf", "mk")):
                s[n] = undenorm(s[n])
        return d

    def block(self, par: dict[int, int], in_l, in_r, sc_l=None, sc_r=None):
        """one block -> (out L, out R) as float32 lists; "stock" when the block has no MAGIC"""
        if par.get(D.P["magic"], 0) & 0xFFFFFFFF != D.MAGIC:
            self.fresh = True
            return "stock"
        s = self.s
        d = self.control(par)
        x = [[F(v) for v in in_l], [F(v) for v in in_r]]
        lo, md, hi = [[], []], [[], []], [[], []]
        k2 = F(2.0 * D.K_BW)
        for c in range(2):
            ls, ts = [], []
            for v in x[c]:
                lp, bp = svf(s, f"p1{c}", f"p2{c}", d["la"], v)
                ap = v - k2 * bp
                lq, _ = svf(s, f"q1{c}", f"q2{c}", d["la"], lp)
                ls.append(lq)
                ts.append(ap - lq)
            for v, tv in zip(ls, ts):
                _, bp = svf(s, f"u1{c}", f"u2{c}", d["ha"], v)
                lo[c].append(v - k2 * bp)
                lp, bp = svf(s, f"v1{c}", f"v2{c}", d["ha"], tv)
                ap = tv - k2 * bp
                m, _ = svf(s, f"w1{c}", f"w2{c}", d["ha"], lp)
                md[c].append(m)
                hi[c].append(ap - m)
        scf = D.TAB_SCF + 4 * min(max(s32(par.get(D.P["scf"], 0)), 0), 127)    # (2.2.0) stock's table at SCF
        sb0 = F(0.5) - F(0.5) * self.t(scf)
        sp = F(0.0) - self.t(scf)
        key = sc_l is not None

        def detect(b, srcl, srcr):
            out = []
            for xl, xr in zip(srcl, srcr):
                xl, xr = F(xl), F(xr)
                e = xl - s[f"xl{b}"]
                e = sb0 * e
                f = sp * s[f"yl{b}"]
                yl = e + f
                e = xr - s[f"xr{b}"]
                e = sb0 * e
                f = sp * s[f"yr{b}"]
                yr = e + f
                s[f"xl{b}"], s[f"yl{b}"], s[f"xr{b}"], s[f"yr{b}"] = xl, yl, xr, yr
                out.append(fmax(fabs(yl), fabs(yr)))
            return out
        if key:
            kb = detect(3, sc_l, sc_r)
            levels = [kb, kb, kb]
        else:
            levels = [detect(b, src[0], src[1]) for b, src in enumerate((lo, md, hi))]
        gains = []
        for b in range(3):
            thr, q = d[f"thr{b}"], d[f"q{b}"]
            ca, ca1, cr, cr1 = d[f"ca{b}"], d[f"ca1{b}"], d[f"cr{b}"], d[f"cr1{b}"]
            mks = d[f"mks{b}"]
            y1, y2, mk = s[f"y1{b}"], s[f"y2{b}"], s[f"mk{b}"]
            g = []
            for lev in levels[b]:
                l2 = log2(lev)
                e = l2 - thr
                e = e * q
                gc = fmin(e, F(0.0))
                f = cr * y1
                e = cr1 * gc
                y1 = e + f
                y1 = fmin(y1, gc)
                y1 = y1 + F(0.0)                  # the DSP's MIN of two zeros is -0 (the PGR), Python's the first:
                                                  # + 0 makes both +0 (a zero's sign goes nowhere else)
                e = ca * y2
                f = ca1 * y1
                y2 = e + f
                y = y2 + mk
                mk = mk + mks
                g.append(exp2(y))
            s[f"y1{b}"], s[f"y2{b}"], s[f"mk{b}"] = y1, y2, mk
            gains.append(g)
        wet, dry = [], []
        for b in range(3):
            w, dg, tw, td = s[f"mw{b}"], s[f"md{b}"], d[f"tw{b}"], d[f"td{b}"]
            e_, d_ = [], []
            for g in gains[b]:
                e_.append(g * w)
                d_.append(dg)
                a = w - tw
                a = F(D.MIX_C) * a
                w = tw + a
                a = dg - td
                a = F(D.MIX_C) * a
                dg = td + a
            s[f"mw{b}"], s[f"md{b}"] = w, dg
            wet.append(e_)
            dry.append(d_)
        out = [[], []]
        peak = F(0.0)
        for i in range(BLOCK):
            for c in range(2):
                a, m, h = lo[c][i], md[c][i], hi[c][i]
                w = wet[0][i] * a
                e = wet[1][i] * m
                w = w + e
                e = wet[2][i] * h
                w = w + e
                w = fmin(w, F(1.0))
                w = fmax(w, F(-1.0))
                y = dry[0][i] * a
                e = dry[1][i] * m
                y = y + e
                e = dry[2][i] * h
                y = y + e
                y = y + w
                out[c].append(y)
                peak = fmax(peak, fabs(y))
        if (bits(peak) & 0x7FFFFFFF) >= D.GUARD:
            out = [[F(0.0)] * BLOCK, [F(0.0)] * BLOCK]
            self.fresh = True
            self.trips += 1
        y2m = fmin(fmin(s["y20"], s["y21"]), s["y22"])
        self.y2db = y2m * F(D.DB_PER_LOG2) + F(0.0)
        return out[0], out[1]
