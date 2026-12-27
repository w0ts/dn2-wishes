# SPDX-License-Identifier: AGPL-3.0-or-later
"""SPALL's per-sample arithmetic as graphs (dnfw.rift.pack): every operation is spall.program's, on the same operands in the same order.
A sine's folding is a MIN and a MAX (the same value on each side of a quarter turn), and the soft clip works out its middle always
and then takes 1 or -1 where x is past 3: the same words (test_rift_spall_fast.py). The I registers of each graph are named in its
docstring."""
from __future__ import annotations

import functools
from collections.abc import Callable

from .fastlib import RECIP_SEED, Win, spill, word
from .organ import live as OL
from .organ.program import SIN_C
from .pack import Graph, Instr, schedule
from .spall import live as LV

N = 4
OSCS = 6
# the oscillators (I1), and a row of their phases a sample (I2)
OSC = Win(-32, ("inc", OSCS), ("ph", OSCS), "one")
# a sine's words and the particle's (I3)
SINE = Win(0, "half", "nhalf", "tp", *(f"c{i}" for i in range(len(SIN_C))), "inv3", "gain", "zero", "one", ("spill", 6))
SINES = {"half": 0.5, "nhalf": -0.5, "tp": float(OL.TWO_PI), **{f"c{i}": x for i, x in enumerate(SIN_C)}, "inv3": float(LV.INV3),
         "gain": float(LV.TONE_GAIN), "zero": 0.0, "one": 1.0}
# EDGE, the rings and the mix (I3)
FIN = Win(-32, "lp", "ra1", "ra2", "rb1", "rb2", "edge", "ca", "r2a", "ga", "coup", "cb", "r2b", "gb", "dry", "mix", "lev", "c27", "c9", "two",
          "seed", "c3", "m3", "one", "mone", "out", ("spill", 10))
FINS = {"c27": 27.0, "c9": 9.0, "two": 2.0, "seed": ("w", RECIP_SEED), "c3": 3.0, "m3": -3.0, "one": 1.0, "mone": -1.0, "out": float(LV.OUT_GAIN)}


def phases() -> Graph:
    """the six oscillators N samples on: ph + inc, less 1 from 1 on. I1 OSC, I2 the rows"""
    g = Graph()
    c = functools.partial(word, g, OSC, 1)
    for i in range(OSCS):
        ph = g.ld(OSC.ref(1, "ph", i))
        for j in range(N):
            g.tag = i
            v = g.add(ph, g.k(OSC.ref(1, "inc", i)))
            ph = g.le(c("one"), v, g.sub(v, c("one")), v)
            g.st((2, OSCS * j + i), ph)
        g.st(OSC.ref(1, "ph", i), ph)
    return g


def _sine(g: Graph, ph: int, c: Callable[[str], int]) -> int:
    """sin(2 pi ph), ph in 0..1 (organ.program _o_sint)"""
    r = g.sub(ph, g.op("fby", g.op("trunc", g.add(ph, c("half"))), g.imm(0)))
    r = g.max(g.min(r, g.sub(c("half"), r)), g.sub(c("nhalf"), r))
    x = g.mul(r, c("tp"))
    x2 = g.mul(x, x)
    return g.add(x, g.mul(g.mul(x, x2), g.horner(x2, [c(f"c{i}") for i in range(len(SIN_C))])))


def particle(alg: str) -> Graph:
    """a sample of a tonal particle: (its sound x the gain) x its level, in the level's place (I4). SUM: I0 the sample's row; else I1 and
    I2 the phases of its two oscillators. I3 SINE"""
    g = Graph()
    c = functools.partial(word, g, SINE, 3)
    spill(g, 3, SINE, "spill")
    env = g.ld((4, 0))
    if alg == "sum":
        s = c("zero")
        for i in range(OSCS):
            g.tag = i // 2
            s = g.add(s, _sine(g, g.ld((0, i)), c))
        s = g.mul(s, c("inv3"))
    elif alg == "scan":
        s = _sine(g, g.ld((1, 0)), c)
    else:
        two = [_sine(g, g.ld((i, 0)), c) for i in (1, 2)]
        if alg == "chip":
            two = [g.le(c("zero"), v, c("one"), g.sub(c("zero"), c("one"))) for v in two]
        s = g.mul(*two)
    g.st((4, 0), g.mul(g.mul(s, c("gain")), env))
    return g


def finish() -> Graph:
    """N samples of EDGE's low pass, ring A, ring B, the mix, LEV and the soft clip. I0 the particles, I2 the output, I3 FIN"""
    g = Graph()
    c = functools.partial(word, g, FIN, 3)
    spill(g, 3, FIN, "spill")
    lp, a1, a2, b1, b2 = (g.ld(FIN.ref(3, n)) for n in ("lp", "ra1", "ra2", "rb1", "rb2"))
    for j in range(N):
        g.tag = j
        lp = g.add(lp, g.mul(c("edge"), g.sub(g.ld((0, j)), lp)))
        v = g.sub(g.add(lp, g.mul(c("ca"), a1)), g.mul(c("r2a"), a2))
        a2, a1 = a1, v
        ya = g.mul(v, c("ga"))
        v = g.sub(g.add(g.add(lp, g.mul(c("coup"), ya)), g.mul(c("cb"), b1)), g.mul(c("r2b"), b2))
        b2, b1 = b1, v
        y = g.add(g.mul(c("dry"), lp), g.mul(c("mix"), g.add(ya, g.mul(v, c("gb")))))
        y = g.mul(y, c("lev"))
        x2 = g.mul(y, y)
        mid = g.mul(g.mul(y, g.add(c("c27"), x2)), g.recip(g.add(c("c27"), g.mul(c("c9"), x2)), c("two"), c("seed")))
        out = g.le(c("c3"), y, c("one"), g.le(y, c("m3"), c("mone"), mid))
        g.st((2, j), g.mul(out, c("out")))
    for n, v in (("lp", lp), ("ra1", a1), ("ra2", a2), ("rb1", b1), ("rb2", b2)):
        g.st(FIN.ref(3, n), v)
    return g


ALL: dict[str, Callable[[], Graph]] = {
    "phases": phases, "finish": finish, **{f"tone_{a}": functools.partial(particle, a) for a in ("sum", "ring", "scan", "chip")}}
SEEDS: dict[str, int] = {"tone_chip": 414, "tone_sum": 2023, "finish": 7916, "phases": 3, "tone_ring": 390, "tone_scan": 1}


def code(name: str) -> tuple[Instr, ...]:
    return schedule(ALL[name](), SEEDS[name])
