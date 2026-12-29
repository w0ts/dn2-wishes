# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: the few float functions HITS' player needs once a block (dnfw.sampler.hitsgrain, hitsexp), inline: a grain's window, 1 / a
square root, 2 to a power. Each is the DSP's own arithmetic in run mode (the model is the code)."""

from __future__ import annotations

import math

from ..perc.dsl import Prog

PI = math.pi
COS_TAYLOR = (1.0, -1.0 / 2, 1.0 / 24, -1.0 / 720, 1.0 / 40320)       # cos z, |z| <= pi / 2: sin^2 within 3e-6 [M]
EXP2_POLY = (1.0, 0.6931472, 0.2402265, 0.0555041, 0.0096181)        # 2^f, 0 <= f < 1: within 7e-4 (0.006 dB) [M]
EXP2_LOW = 16                                                          # 2^x for -16 <= x <= 0


def poly(p: Prog, d: int, x: int, coefs: tuple[float, ...]) -> None:
    """Fd = coefs[0] + Fx (coefs[1] + Fx (...)), Horner. d, x distinct; clobbers R12"""
    p.fconst(d, coefs[-1])
    for c in reversed(coefs[:-1]):
        p.fop(d, d, "*", x)
        p.fconst(12, c)
        p.fop(d, d, "+", 12)


def window(p: Prog, d: int, x: int, t: int) -> None:
    """Fd = sin^2(pi Fx), Fx in 0..1 (Hann over the grain): cos(pi (x - 1/2)) squared. Clobbers Fx, Ft, R12"""
    p.fconst(12, 0.5)
    p.fop(x, x, "-", 12)
    p.fconst(12, PI)
    p.fop(x, x, "*", 12)
    p.fop(t, x, "*", x)
    poly(p, d, t, COS_TAYLOR)
    p.fop(d, d, "*", d)


def rsqrt(p: Prog, d: int, x: int, t: int) -> None:
    """Fd = 1 / sqrt(Fx), Fx > 0: the seed 0x5f3759df - bits / 2, three Newton steps. d, x, t distinct; clobbers R12"""
    p.lsh(d, x, -1)
    p.iconst(12, 0x5F3759DF)
    p.iop(d, 12, "-", d)
    for _ in range(3):
        p.fop(t, d, "*", d)
        p.fop(t, t, "*", x)
        p.fconst(12, 0.5)
        p.fop(t, t, "*", 12)
        p.fconst(12, 1.5)
        p.fop(t, 12, "-", t)
        p.fop(d, d, "*", t)


def exp2(p: Prog, d: int, x: int, t: int, u: int) -> None:
    """Fd = 2^Fx, -EXP2_LOW <= Fx <= 0 (2^0 is 1 exactly): the whole part into the exponent's bits, the rest by EXP2_POLY.
    d, x, t, u distinct; clobbers Fx, R12"""
    p.fconst(12, float(EXP2_LOW))
    p.fop(x, x, "+", 12)
    p.trunc(u, x)
    p.float0(t, u)
    p.fop(x, x, "-", t)
    poly(p, d, x, EXP2_POLY)
    p.iconst(12, 127 - EXP2_LOW)
    p.iop(u, 12, "+", u)
    p.lsh(u, u, 23)
    p.fop(d, d, "*", u)
