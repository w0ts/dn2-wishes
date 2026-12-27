# SPDX-License-Identifier: AGPL-3.0-or-later
"""SILT's per-sample arithmetic as graphs (dnfw.rift.pack), four samples each where the dearest panel
goes and in what every voice runs, one elsewhere and where a delay line's end is near (silt_fast.py): every
operation is silt.program's, on the same operands in the same order. Where that program multiplies by -1 and adds, this
subtracts; where it doubles, this adds a value to itself; where it skips an addition, this adds -0; where it takes one of two
rates by a comparison, this takes the larger of both results: the same words (test_rift_silt_genie.py).

The I registers of each graph are named in its docstring."""
from __future__ import annotations

import functools
from collections.abc import Callable

from .fascia import live as FL
from .fastlib import Win, place, spill, word, xs
from .organ.program import SIN_C
from .pack import Graph, Instr, Ref, schedule
from .silt import live as LV

N = 4                                                  # (an array has eight places in its window; four are used)

# the material's window: its arrays (P1 the pulse, then the excitation; P2 the crackle, then the sound), then what it keeps
W1 = Win(-32, ("bow", N), ("o1", N), ("p1", N), ("o2", N), ("p2", N), ("o3", N), ("gs", N), ("o4", N), ("bf", N), ("o5", N), ("s1", 2),
         "frb", "frn", "lpc", "nl", "slope", "offset", "one", "two", "ntwo", "seed", "c06", "p4", "fapc", "c60",
         "lp", "cb", "cn", "ax", "ay", "cK", ("s2", 2))
W1_SPILL = ("s1", "s2", "o2", "o3")
ONE1 = {"p1": W1["s1"], "p2": W1["s1"] + 1, "gs": W1["s2"], "bf": W1["s2"] + 1, "bow": W1["o1"]}   # the one-sample graphs' arrays
# the players' window
W2 = Win(-32, ("nz", N), "ck", ("o6", 3), ("pn", 8), ("sacc", 8), ("ad", 8), ("cv", 8), "lpc", "k996", "k995", "ar", "sl11", "offset", "one", "two",
         "ntwo", "seed", "c05", "c60", "ym", "ma", "mb", "zero", "da", "db", ("spill", 6))
ONE2 = {n: W2["spill"] + j for j, n in enumerate(("pn", "ad", "sacc"))}
# the tail's
TN, TD = [f"n{i}" for i in range(4)], [f"d{i}" for i in range(4)]
MODE = ("b0", "b1", "c", "s", "g")
W3 = Win(-32, "fa1", "fa2", "fa3", "fm06", "form", "c18", "c4", "up", "down", "ta", "ra", "c06", "top", "ntop", *TN, *TD, "one",
         "two", "seed", "bodyk", "c15", "fm1", "fm2", "env", "amp", "sum", *(f"{m}{k}" for k in range(4) for m in MODE), ("spill", 8), ("more", 4))
# a player's record (I2)
REC = {n: j for j, n in enumerate(("fr", "sbt", "slp", "sbow", "sdx", "sdy", "pc", "sw", "scnt", "del", "lb", "isk", "ad2", "x"))}
# FIBER's noise and what follows the lines (I1)
FS = Win(0, "rs1", "m31", "ar", "tgt", "bow0", "b06", "scr", "one", "nz0", "a_hp", "air", "c25", "c3", "hp", "h1", "h2", "h3", "h4", "hx1",
         "hx2", "hx3", "hx4", "sz", "pz")
# the cloud's (CLOUD: the ensemble's by I1, SWARM's by I0)
CLOUD = Win(0, "rs2", "m31", "half", "c8", "more", "prate", "badd", "c15", "bdec", "hk", "c12", "g3", "dm", "c133", "b", "hp")
# SKIN's and FLUID's strip (I3)
KEEP = ("lp", *(f"a{q}{i}" for q in range(4) for i in "xy"), "dx", "dy", "E", "cb")           # its words of the voice, and the line's last
STRIP = ("fr", "a", "apc", "gn", "k995", "half", "slope", "offset", "one", "two", "seed", "ntwo", "zero", "six", "ethr", "c16", "c25", "up",
         "down", "air")                                                                       # SKIN's and FLUID's words in the same places
SKIN = Win(-32, *KEEP, "s1", "s2", "Es", *STRIP, "k08", "nlk", "inlk", "c03", "b1", "b2", "b3", "c22", "c02", "esk", "top", "ntop",
           *TN, *TD, ("spill", 4))
FLUID = Win(-32, *KEEP, "hp", ("free", 2), *STRIP, "c06n", "c12", "c35", "c01", "c08", ("spill", 8))
# SILT's grains and modes (I3): MD a mode's words (I1)
MD = ("re", "im", "c", "s")
SILT = Win(-32, *(f"{m}{k}" for k in range(6) for m in MD), "rs1", "m31", "half", "c6", "imp40", "c30", "dg", "prate", "zero", "k08", "bow",
           "tgt", "ar", "scr", "avdec", "aval", "av0", "u", "thr", "pd", "c06", "c04", "nz0", *(f"pk{k}" for k in range(1, 6)),
           *(f"wp{k}" for k in range(6)), "hp", "bowp", "m05", "gm", "sa", "pa")
SILT_P = Win(0, "c3", "c01", "sz", "air")
# half a sine (I2)
HS = Win(0, "f0", "rate", "scale", "pi", "one", "itp", "half", "p1", "p2", "tp", *(f"c{i}" for i in range(len(SIN_C))), "nhalf")
BUB = Win(-4, "dt", "rise", "c03", "dec", *HS.at)                                          # (and what a bubble needs)


def _bow_table(g: Graph, dv: int, slope: int, offset: int, one: int, two: int, seed: int) -> int:
    t = g.add(g.abs(g.mul(dv, slope)), offset)
    t = g.mul(t, t)
    t = g.mul(t, t)
    return g.le(t, one, one, g.recip(t, two, seed))


class Lines:
    """the moves of a delay line read RD and written WR, the read at least NEAR samples behind the write and at least 4 from
    its other end"""

    def __init__(self, g: Graph, rd: int, wr: int, near: int) -> None:
        self.g, self.i, self.o, self.near = g, rd, wr, near
        self.lds: list[int] = []
        self.sts: list[int] = []

    def read(self, j: int) -> int:
        v = self.g.ld((self.i, j), tuple(self.sts[:max(0, j - self.near + 1)]))
        self.lds.append(v)
        return v

    def write(self, j: int, v: int) -> None:
        self.sts.append(self.g.st((self.o, j), v, tuple(self.lds[:max(0, j - 3)])))


def _gather(g: Graph, c: Callable[[str], int], x: int, bow: int, b: int) -> int:
    """the cloud's burst: more of it when the noise X says so, then its decay"""
    u = g.add(g.mul(g.op("fby", x, c("m31")), c("half")), c("half"))
    level = g.mul(c("prate"), g.add(g.mul(g.abs(bow), c("c8")), c("more")))
    return g.mul(g.le(level, u, b, g.min(g.add(b, c("badd")), c("c15"))), c("bdec"))


def noise(swarm: bool) -> Graph:
    """nz, the grit gs = nz scr, the break bf = 1 + b06 nz, the bow; the players' sums start; SWARM: its cloud's burst, into cv.
    I0 CLOUD, I1 FS, I2 W2, I3 W1; SWARM: a sample, I1 W1, I3 FS (FS stays, and I3 is never moved)"""
    n = 1 if swarm else N
    g = Graph()
    fs, ar = (3, 1) if swarm else (1, 3)
    c = functools.partial(word, g, FS, fs)
    if n > 1:
        spill(g, 2, W2, "spill")
    x, bow = g.ld(FS.ref(fs, "rs1")), g.ld(FS.ref(fs, "bow0"))
    b = g.ld(CLOUD.ref(0, "b")) if swarm else 0
    for j in range(n):
        g.tag = j
        x = xs(g, x)
        nz = g.op("fby", x, c("m31"))
        g.st(W2.ref(2, "nz", j), nz)
        gs = g.mul(nz, c("scr"))
        g.st(W1.ref(ar, "gs", j), gs)
        g.st(W2.ref(2, "pn", j), gs)
        g.st(W1.ref(ar, "bf", j), g.add(c("one"), g.mul(c("b06"), nz)))
        bow = g.add(bow, g.mul(g.sub(c("tgt"), bow), c("ar")))
        g.st(W1.ref(ar, "bow", j), bow)
        g.st(W2.ref(2, "sacc", j), c("sz"))
        g.st(W1.ref(ar, "p2", j), c("nz0"))
        g.st(W1.ref(ar, "p1", j), c("pz"))
        if swarm:
            x = xs(g, x)
            b = _gather(g, lambda name: g.k(CLOUD.ref(0, name)), x, bow, b)
            g.st(W2.ref(2, "cv", j), b)
    if swarm:
        g.st(CLOUD.ref(0, "b"), b)
    g.st(FS.ref(fs, "rs1"), x)
    g.st(FS.ref(fs, "bow0"), bow)
    return g


def fiber(n: int, stiff: bool) -> Graph:
    """FIBER's two lines and the bow. I3 W1; I1 the bridge's line read, I0 written; I2 the nut's read, I4 written. The
    contact grows with the bow's speed where cK is 0, and is 1 where cK is"""
    g = Graph()
    c = functools.partial(word, g, W1, 3)

    def arr(name: str, j: int) -> Ref:
        return W1.ref(3, name, j) if n > 1 else (3, ONE1[name])

    if n > 1:
        spill(g, 3, W1, *W1_SPILL)
    br, nk = Lines(g, 1, 0, 1), Lines(g, 2, 4, 1)
    lp, cb, cn = (g.ld(W1.ref(3, s)) for s in ("lp", "cb", "cn"))
    ax, ay = (g.ld(W1.ref(3, "ax")), g.ld(W1.ref(3, "ay"))) if stiff else (0, 0)
    for j in range(n):
        g.tag = j
        r0 = br.read(j)
        a0 = g.add(r0, g.mul(g.sub(cb, r0), c("frb")))
        q0 = nk.read(j)
        a1 = g.add(q0, g.mul(g.sub(cn, q0), c("frn")))
        cb, cn = r0, q0
        lp = g.add(lp, g.mul(g.sub(a0, lp), c("lpc")))
        if stiff:
            fy = g.sub(g.add(g.mul(c("fapc"), lp), ax), g.mul(c("fapc"), ay))
            ax, ay = lp, fy
            brr = g.mul(fy, c("nl"))
        else:
            brr = g.mul(lp, c("nl"))
        bow = g.ld(arr("bow", j))
        dv = g.sub(bow, g.sub(brr, a1))
        t = g.mul(_bow_table(g, dv, c("slope"), c("offset"), c("one"), c("two"), c("seed")), g.ld(arr("bf", j)))
        grit = g.mul(g.mul(g.mul(g.ld(arr("gs", j)), g.sub(c("one"), t)), c("c06")), c("p4"))
        nv = g.add(g.mul(dv, t), grit)
        nv = g.mul(nv, g.max(g.min(g.mul(g.abs(bow), c("c60")), c("one")), c("cK")))
        nv = g.add(g.add(nv, g.ld(arr("p2", j))), g.ld(arr("p1", j)))
        g.st(arr("p1", j), nv)
        g.st(arr("p2", j), a0)
        nk.write(j, g.min(g.max(g.add(brr, nv), c("ntwo")), c("two")))
        br.write(j, g.min(g.max(g.sub(nv, a1), c("ntwo")), c("two")))
    for name, v in (("lp", lp), ("cb", cb), ("cn", cn), *((("ax", ax), ("ay", ay)) if stiff else ())):
        g.st(W1.ref(3, name), v)
    return g


def swarm_cloud(g: Graph, j: int, nz: int, hp: int) -> int:
    """SWARM's cloud from its burst (cv), into cv; its high pass goes on from HP -> hp"""
    c = functools.partial(word, g, CLOUD, 0)
    hp = g.add(hp, g.mul(g.sub(nz, hp), c("hk")))
    g.st(W2.ref(2, "cv", j), g.mul(g.mul(g.mul(hp, g.ld(W2.ref(2, "cv", j))), c("c12")), c("g3")))
    return hp


def cloud() -> Graph:
    """the ensemble's cloud, into cv. I1 CLOUD, I2 W2, I3 W1"""
    g = Graph()
    c = functools.partial(word, g, CLOUD, 1)
    spill(g, 2, W2, "spill")
    x, b, hp = (g.ld(CLOUD.ref(1, s)) for s in ("rs2", "b", "hp"))
    for j in range(N):
        g.tag = j
        x = xs(g, x)
        b = _gather(g, c, x, g.ld(W1.ref(3, "bow", j)), b)
        hp = g.add(hp, g.mul(g.sub(g.ld(W2.ref(2, "nz", j)), hp), c("hk")))
        v = g.mul(g.mul(g.mul(hp, b), c("c12")), c("g3"))
        g.st(W2.ref(2, "cv", j), g.mul(g.mul(v, c("dm")), c("c133")))
    for name, v in (("rs2", x), ("b", b), ("hp", hp)):
        g.st(CLOUD.ref(1, name), v)
    return g


def drive(sound: bool) -> Graph:
    """what drives the players: (the sound or the excitation x da) x db. I2 W2, I3 W1"""
    g = Graph()
    for j in range(N):
        g.tag = j
        v = g.ld(W1.ref(3, "p2" if sound else "p1", j))
        g.st(W2.ref(2, "pn", j), g.mul(g.mul(v, g.k(W2.ref(2, "da"))), g.k(W2.ref(2, "db"))))
    return g


def fiber_after(hp4: bool, swarm: bool) -> Graph:
    """FIBER's four high passes (HP4) and the air; SWARM's cloud, whose high pass is the air's. I0 CLOUD, I1 FS, I2 W2, I3 W1; HP4 or
    SWARM: a sample, I1 W1, I3 FS"""
    g = Graph()
    n = 1 if hp4 or swarm else N
    fs, ar = (3, 1) if n == 1 else (1, 3)
    c = functools.partial(word, g, FS, fs)
    if n > 1:
        spill(g, 2, W2, "spill")
    hp = g.ld(FS.ref(fs, "hp"))
    h = [g.ld(FS.ref(fs, f"h{i}")) for i in range(1, 5)] if hp4 else []
    hx = [g.ld(FS.ref(fs, f"hx{i}")) for i in range(1, 5)] if hp4 else []
    for j in range(n):
        g.tag = j
        y = g.ld(W1.ref(ar, "p2", j))
        for i in range(len(h)):
            h[i] = g.mul(c("a_hp"), g.sub(g.add(h[i], y), hx[i]))
            hx[i], y = y, h[i]
        nz = g.ld(W2.ref(2, "nz", j))
        hn = g.sub(nz, hp)
        hp = g.add(hp, g.mul(hn, c("c25")))
        air = g.mul(g.mul(g.mul(hn, c("air")), g.abs(g.ld(W1.ref(ar, "bow", j)))), c("c3"))
        g.st(W1.ref(ar, "p2", j), g.add(y, air))
        if swarm:
            hp = swarm_cloud(g, j, nz, hp)
    g.st(FS.ref(fs, "hp"), hp)
    for i in range(len(h)):
        g.st(FS.ref(fs, f"h{i + 1}"), h[i])
        g.st(FS.ref(fs, f"hx{i + 1}"), hx[i])
    return g


def _sine_of(g: Graph, x: int, c: Callable[[str], int]) -> int:
    """sin(x), x >= 0 (organ.program _o_sinf)"""
    turn = g.op("fby", g.op("trunc", g.add(g.mul(x, c("itp")), c("half"))), g.imm(0))
    x = g.sub(g.sub(x, g.mul(turn, c("p1"))), g.mul(turn, c("p2")))
    t = g.mul(x, c("itp"))
    t = g.max(g.min(t, g.sub(c("half"), t)), g.sub(c("nhalf"), t))
    x = g.mul(t, c("tp"))
    x2 = g.mul(x, x)
    return g.add(x, g.mul(g.mul(x, x2), g.horner(x2, [c(f"c{i}") for i in range(len(SIN_C))])))


def _tanh(g: Graph, x: int, c: Callable[[str], int]) -> int:
    """tanh of a clipped x (fascia.program _tanh)"""
    x2 = g.mul(x, x)
    num = g.mul(x, g.horner(x2, [c(n) for n in TN]))
    return g.mul(num, g.recip(g.horner(x2, [c(n) for n in TD]), c("two"), c("seed")))


def half_sine() -> Graph:
    """scale sin((pi (f0 + j)) rate) (organ.program _o_sinf). I1 the N words, I2 HS; its spill is behind the record of I2"""
    g = Graph()
    c = functools.partial(word, g, HS, 2)
    f = c("f0")
    for j in range(N):
        g.tag = j
        g.st((1, j), g.mul(c("scale"), _sine_of(g, g.mul(g.mul(c("pi"), f), c("rate")), c)))
        if j < N - 1:
            f = g.add(f, c("one"))
    return g


def bubble() -> Graph:
    """a sample of one of FLUID's bubbles, added to the drips (gs). I0 the arrays, I1 its words in the voice (f, a, p, r: 4 words apart), I2 HS and
    what a bubble needs after it"""
    g = Graph()
    c = functools.partial(word, g, BUB, 2)
    f, a, ph, t = (g.ld((1, 4 * i)) for i in range(4))
    t = g.add(t, c("dt"))
    now = g.mul(f, g.add(c("one"), g.mul(c("rise"), g.min(t, c("c03")))))
    ph = g.add(ph, g.mul(now, c("dt")))
    ph = g.sub(ph, g.op("fby", g.op("trunc", ph), g.imm(0)))
    v = _sine_of(g, g.mul(c("tp"), ph), c)
    g.st(W1.ref(0, "gs"), g.add(g.ld(W1.ref(0, "gs")), g.mul(a, v)))
    a = g.mul(a, c("dec"))
    for i, v in ((1, a), (2, ph), (3, t)):
        g.st((1, 4 * i), v)
    return g


def strip(skin: bool) -> Graph:
    """SKIN's or FLUID's line, its four all-passes, the bow (where it is not 0), a sample. I0 the arrays: in P1 the pulse, P2 what
    is added to the drive, GS the grit (FLUID: the drips), BF the noise (SKIN); out P1 the excitation, P2 the sound. I1 the line read, I2 written,
    I4 where the pulse pokes SKIN's (no pulse: the word itself again), I3 SKIN or FLUID"""
    g = Graph()
    K = SKIN if skin else FLUID
    c = functools.partial(word, g, K, 3)
    spill(g, 3, K, "spill")
    v = {name: g.ld(K.ref(3, name)) for name in (*KEEP, *(("s1", "s2", "Es") if skin else ()))}
    lds: list[int] = []
    sts: list[int] = []
    pv, bow = g.ld(W1.ref(0, "p1")), g.ld(W1.ref(0, "bow"))
    r0 = g.ld((1, 0), tuple(sts))
    lds.append(r0)
    a = g.add(r0, g.mul(g.sub(v["cb"], r0), c("fr")))
    v["cb"] = r0
    v["lp"] = g.add(v["lp"], g.mul(g.sub(a, v["lp"]), c("a")))
    x = v["lp"]
    for q in range(4):
        y = g.sub(g.add(g.mul(c("apc"), x), v[f"a{q}x"]), g.mul(c("apc"), v[f"a{q}y"]))
        v[f"a{q}x"], v[f"a{q}y"], x = x, y, y
    x = g.mul(x, c("gn"))
    if skin:
        x = g.min(g.max(g.mul(x, c("nlk")), c("ntop")), c("top"))
        x = g.mul(_tanh(g, x, c), c("inlk"))
    v["dy"] = g.add(g.sub(x, v["dx"]), g.mul(c("k995"), v["dy"]))
    v["dx"], x = x, v["dy"]
    drive = g.mul(pv, c("k08" if skin else "c06n"))
    dv = g.sub(bow, g.mul(x, c("half")))
    t = _bow_table(g, dv, c("slope"), c("offset"), c("one"), c("two"), c("seed"))
    reg = g.recip(g.add(c("one"), g.mul(c("six"), g.max(c("zero"), g.sub(v["E"], c("ethr"))))), c("two"), c("seed"))
    more = g.mul(g.mul(dv, t), c("c16" if skin else "c12"))
    if skin:
        more = g.add(more, g.mul(g.mul(g.ld(W1.ref(0, "gs")), g.sub(c("one"), t)), c("c03")))
    driven = g.add(drive, g.mul(more, reg))
    drive = g.le(g.abs(bow), c("zero"), drive, driven)
    drive = g.add(drive, g.ld(W1.ref(0, "p2")))
    if skin:
        jv = g.ld((4, 0), tuple(sts))
        sts.append(g.st((4, 0), g.sub(jv, g.mul(pv, c("k08"))), tuple(lds)))
    sts.append(g.st((2, 0), g.min(g.max(g.add(x, drive), c("ntwo")), c("two")), tuple(lds)))
    if skin:
        v3 = g.sub(a, v["s2"])
        v1 = g.add(g.mul(c("b1"), v["s1"]), g.mul(c("b2"), v3))
        v2 = g.add(g.add(v["s2"], g.mul(c("b2"), v["s1"])), g.mul(c("b3"), v3))
        v["s1"], v["s2"] = g.sub(g.add(v1, v1), v["s1"]), g.sub(g.add(v2, v2), v["s2"])
        y = g.add(g.mul(v2, c("c22")), g.mul(g.mul(g.mul(g.ld(W1.ref(0, "bf")), c("air")), c("c02")), g.add(g.abs(bow), g.abs(pv))))
        ee = g.mul(g.abs(y), c("c25"))
    else:
        drs = g.ld(W1.ref(0, "gs"))
        y = g.add(g.mul(a, c("c16")), g.mul(drs, c("c35")))
        drive = g.add(drive, g.mul(drs, c("c01")))
        ee = g.mul(g.abs(a), c("c25"))
    g.st(W1.ref(0, "p1"), drive)
    g.st(W1.ref(0, "p2"), y)
    d = g.sub(ee, v["E"])
    v["E"] = g.min(g.max(g.add(v["E"], g.mul(d, c("up"))), g.add(v["E"], g.mul(d, c("down")))), c("one"))
    if skin:
        v["Es"] = g.add(v["Es"], g.mul(g.sub(v["E"], v["Es"]), c("esk")))
    for name, x in v.items():
        g.st(K.ref(3, name), x)
    return g


def grain() -> Graph:
    """SILT's sample before its grain and its modes: the noise, the pulse's own (P2: its snap, or 0), whether a grain falls (u < thr), its decay, the bow. I1 the arrays from
    P1's word on, I3 SILT, I4 the players' from NZ's word on"""
    g = Graph()
    c = functools.partial(word, g, SILT, 3)

    def at(name: str) -> Ref:
        return 1, W1[name] - W1["p1"]

    x, bow, aval = (g.ld(SILT.ref(3, s)) for s in ("rs1", "bow", "aval"))
    x = xs(g, x)
    nz = g.op("fby", x, c("m31"))
    pv = g.add(g.ld(at("p1")), g.mul(g.mul(g.mul(nz, g.ld(at("p2"))), c("c04")), c("pa")))
    x = xs(g, x)
    g.st(SILT.ref(3, "rs1"), x)
    g.st(SILT.ref(3, "u"), g.add(g.mul(g.op("fby", x, c("m31")), c("half")), c("half")))
    more = g.mul(g.mul(aval, c("c30")), c("dg"))
    g.st(SILT.ref(3, "thr"), g.mul(c("prate"), g.add(g.add(g.mul(g.abs(bow), c("c6")), c("imp40")), more)))
    pd = g.mul(pv, c("k08"))
    g.st(SILT.ref(3, "pd"), pd)
    g.st(at("p1"), g.add(c("zero"), pd))
    g.st(SILT.ref(3, "av0"), aval)
    aval = g.mul(aval, c("avdec"))
    g.st(SILT.ref(3, "aval"), aval)
    g.st(at("p2"), aval)
    bow = g.add(bow, g.mul(g.sub(c("tgt"), bow), c("ar")))
    g.st(SILT.ref(3, "bow"), bow)
    g.st(at("bow"), bow)
    g.st((4, 0), nz)
    g.st((4, W2["pn"] - W2["nz"]), g.mul(nz, c("scr")))
    return g


HIT_X = 4


def hits() -> Graph:
    """what a sample gives each of SILT's modes: ((d (0.4 + 0.6 u)) pk) wp, a new u each, all six (where there are fewer:
    Materials._fewer). I1 the arrays from P1's word on (modes 0 and 1: GS, BF), I2 the other modes' (8 words each: HIT_X on from a
    sample's word, the random word before that mode's draw), I3 SILT"""
    g = Graph()
    c = functools.partial(word, g, SILT, 3)
    x, d = g.ld(SILT.ref(3, "rs1")), g.ld((1, 0))
    for m in range(6):
        at = (1, W1["gs"] - W1["p1"] + 8 * m) if m < 2 else (2, 8 * (m - 2))
        if m >= 2:
            g.st((2, 8 * (m - 2) + HIT_X), x)
        x = xs(g, x)
        u = g.add(g.mul(g.op("fby", x, c("m31")), c("half")), c("half"))
        e = g.mul(d, g.add(c("c04"), g.mul(u, c("c06"))))
        if m:
            e = g.mul(e, c(f"pk{m}"))                     # (the first one's is 1)
        g.st(at, g.mul(e, c(f"wp{m}")))
    g.st(SILT.ref(3, "rs1"), x)
    return g


def modes() -> Graph:
    """two of SILT's modes, into the players' sums' place. I1 their words, I2 what hits them, I3 W2"""
    g = Graph()
    spill(g, 3, W2, "spill")
    st = [(g.ld((1, 4 * m)), g.ld((1, 4 * m + 1))) for m in range(2)]
    for j in range(N):
        g.tag = j
        acc = g.ld(W2.ref(3, "sacc", j))
        for m in range(2):
            c, s = g.k((1, 4 * m + 2)), g.k((1, 4 * m + 3))
            re, im = st[m]
            st[m] = (g.add(g.sub(g.mul(c, re), g.mul(s, im)), g.ld((2, 8 * m + j))), g.add(g.mul(s, re), g.mul(c, im)))
            acc = g.add(acc, st[m][1])
        g.st(W2.ref(3, "sacc", j), acc)
    for m in range(2):
        g.st((1, 4 * m), st[m][0])
        g.st((1, 4 * m + 1), st[m][1])
    return g


def silt_after(swarm: bool) -> Graph:
    """SILT's sound from its modes, the grit and the air; SWARM's cloud (as fiber_after's), a sample. I0 CLOUD, I1 the arrays, I2 W2,
    I3 SILT, I4 SILT_P"""
    g = Graph()
    c = functools.partial(word, g, SILT, 3)
    k = functools.partial(word, g, SILT_P, 4)
    n = 1 if swarm else N
    if n > 1:
        spill(g, 2, W2, "spill")
    hp, bow = g.ld(SILT.ref(3, "hp")), g.ld(SILT.ref(3, "bowp"))
    for j in range(n):
        g.tag = j
        nz, aval = g.ld(W2.ref(2, "nz", j)), g.ld(W1.ref(1, "p2", j))
        y = g.mul(g.mul(g.ld(W2.ref(2, "sacc", j)), c("half")), c("m05"))
        g.st(W2.ref(2, "sacc", j), k("sz"))
        y = g.add(y, g.mul(g.mul(nz, g.ld(W1.ref(1, "p1", j))), c("gm")))
        hp = g.add(hp, g.mul(g.sub(nz, hp), k("c3")))
        v = g.mul(g.mul(hp, g.abs(bow)), c("sa"))
        v = g.add(v, g.mul(g.mul(g.mul(nz, aval), k("air")), k("c01")))
        g.st(W1.ref(1, "p2", j), g.add(y, v))
        bow = g.ld(W1.ref(1, "bow", j))
        if swarm:
            hp = swarm_cloud(g, j, nz, hp)
    g.st(SILT.ref(3, "hp"), hp)
    g.st(SILT.ref(3, "bowp"), bow)
    return g


def mist(swarm: bool) -> Graph:
    """FLUID's air, over its bow and its drips; SWARM's cloud, whose high pass is the air's. I0 CLOUD, I1 the arrays, I2 W2, I3 FLUID"""
    g = Graph()
    c = functools.partial(word, g, FLUID, 3)
    hp = g.ld(FLUID.ref(3, "hp"))
    nz = g.ld(W2.ref(2, "nz"))
    hp = g.add(hp, g.mul(g.sub(nz, hp), c("c08")))
    level = g.add(g.abs(g.ld(W1.ref(1, "bow"))), g.ld(W1.ref(1, "gs")))
    y = g.ld(W1.ref(1, "p2"))
    g.st(W1.ref(1, "p2"), g.add(y, g.mul(g.mul(g.mul(hp, level), c("air")), c("c01"))))
    if swarm:
        hp = swarm_cloud(g, 0, nz, hp)
    g.st(FLUID.ref(3, "hp"), hp)
    return g


def swarm_after() -> Graph:
    """SWARM's cloud alone. I0 CLOUD, I2 W2, I3 the word of its high pass"""
    g = Graph()
    hp = g.ld((3, 0))
    for j in range(N):
        g.tag = j
        hp = swarm_cloud(g, j, g.ld(W2.ref(2, "nz", j)), hp)
    g.st((3, 0), hp)
    return g


def player(n: int, bowed: bool, inverted: bool, two: bool = False) -> Graph:
    """a player's line: a filament or a bowed string (its contact grows with the bow's speed where ck is 0, and is 1 where
    ck is). I0 its line read, I1 written, I2 its record, I3 W2. TWO: a second word to add, the record's"""
    g = Graph()
    c = functools.partial(word, g, W2, 3)
    r = functools.partial(place, REC, 2)

    def arr(name: str, j: int) -> Ref:
        return W2.ref(3, name, j) if n > 1 else (3, ONE2[name])

    if n > 1:
        spill(g, 3, W2, "spill")
    line = Lines(g, 0, 1, 2)
    slp, pc = g.ld(r("slp")), g.ld(r("pc"))
    bow = g.ld(r("sbow")) if bowed else 0
    dx, dy = (g.ld(r("sdx")), g.ld(r("sdy"))) if not inverted else (0, 0)
    for j in range(n):
        g.tag = j
        b0 = line.read(j)
        a = g.add(b0, g.mul(g.sub(pc, b0), g.k(r("fr"))))
        pc = b0
        slp = g.add(slp, g.mul(g.sub(a, slp), c("lpc")))
        v = g.mul(slp, c("k996"))
        if not inverted:
            dy = g.add(g.sub(v, dx), g.mul(dy, c("k995")))
            dx, v = v, dy
        if bowed:
            bow = g.add(bow, g.mul(g.sub(g.k(r("sbt")), bow), c("ar")))
            dv = g.add(bow, v) if inverted else g.sub(bow, v)
            t = _bow_table(g, dv, c("sl11"), c("offset"), c("one"), c("two"), c("seed"))
            grit = g.mul(g.mul(g.ld(arr("pn", j)), g.sub(c("one"), t)), c("c05"))
            nv = g.add(g.mul(dv, t), grit)
            nv = g.mul(nv, g.max(g.min(g.mul(g.abs(bow), c("c60")), c("one")), c("ck")))
        else:
            nv = g.ld(arr("pn", j))
        if two:
            nv = g.add(nv, g.k(r("ad2")))
        nv = g.add(nv, g.ld(arr("ad", j)))
        nv = g.sub(nv, v) if inverted else g.add(v, nv)
        line.write(j, g.min(g.max(nv, c("ntwo")), c("two")))
        g.st(arr("sacc", j), g.add(g.ld(arr("sacc", j)), a))
    g.st(r("slp"), slp)
    g.st(r("pc"), pc)
    if bowed:
        g.st(r("sbow"), bow)
    if not inverted:
        g.st(r("sdx"), dx)
        g.st(r("sdy"), dy)
    return g


def mix() -> Graph:
    """the players and the cloud into the sound: (y ym + (sum ma) mb) + cv; the body's sums start. I2 W2, I3 W1"""
    g = Graph()
    c = functools.partial(word, g, W2, 2)
    for j in range(N):
        g.tag = j
        y = g.add(g.mul(g.ld(W1.ref(3, "p2", j)), c("ym")), g.mul(g.mul(g.ld(W2.ref(2, "sacc", j)), c("ma")), c("mb")))
        g.st(W1.ref(3, "p2", j), g.add(y, g.ld(W2.ref(2, "cv", j))))
        g.st(W2.ref(2, "sacc", j), c("zero"))
    return g


def body() -> Graph:
    """two of the body's four resonators; their sum goes on in the players' sums' place. I1 their ten words, I2 W2, I3 W1"""
    g = Graph()
    spill(g, 2, W2, "spill")
    st = [(g.ld((1, 5 * m)), g.ld((1, 5 * m + 1))) for m in range(2)]
    for j in range(N):
        g.tag = j
        y, bo = g.ld(W1.ref(3, "p2", j)), g.ld(W2.ref(2, "sacc", j))
        for m in range(2):
            c, s, gain = (g.k((1, 5 * m + i)) for i in (2, 3, 4))
            b0, b1 = st[m]
            st[m] = (g.add(g.sub(g.mul(c, b0), g.mul(s, b1)), g.mul(y, gain)), g.add(g.mul(s, b0), g.mul(c, b1)))
            bo = g.add(bo, st[m][1])
        g.st(W2.ref(2, "sacc", j), bo)
    for m in range(2):
        g.st((1, 5 * m), st[m][0])
        g.st((1, 5 * m + 1), st[m][1])
    return g


def tail() -> Graph:
    """FORM's filter, the follower, the AMP, the soft clip, the output. I0 the output, I1 W2, I2 W3, I3 W1"""
    g = Graph()
    c = functools.partial(word, g, W3, 2)
    spill(g, 2, W3, "spill")
    fm1, fm2, env, amp, total = (g.ld(W3.ref(2, s)) for s in ("fm1", "fm2", "env", "amp", "sum"))
    for j in range(N):
        g.tag = j
        y = g.add(g.ld(W1.ref(3, "p2", j)), g.mul(g.mul(c("bodyk"), g.ld(W2.ref(1, "sacc", j))), c("c15")))
        v3 = g.sub(y, fm2)
        v1 = g.add(g.mul(c("fa1"), fm1), g.mul(c("fa2"), v3))
        v2 = g.add(g.add(fm2, g.mul(c("fa2"), fm1)), g.mul(c("fa3"), v3))
        fm1, fm2 = g.sub(g.add(v1, v1), fm1), g.sub(g.add(v2, v2), fm2)
        y = g.add(g.mul(y, c("fm06")), g.mul(g.mul(v1, c("form")), c("c18")))
        ee = g.min(g.mul(g.abs(g.ld(W1.ref(3, "p1", j))), c("c4")), c("one"))
        d = g.sub(ee, env)
        env = g.max(g.add(env, g.mul(d, c("up"))), g.add(env, g.mul(d, c("down"))))
        amp = g.add(amp, g.mul(g.sub(c("ta"), amp), c("ra")))
        x = g.min(g.max(g.mul(y, c("c06")), c("ntop")), c("top"))
        out = g.mul(_tanh(g, x, c), amp)
        g.st((0, j), out)
        total = g.add(total, out)
    for name, v in (("fm1", fm1), ("fm2", fm2), ("env", env), ("amp", amp), ("sum", total)):
        g.st(W3.ref(2, name), v)
    return g


ALL: dict[str, Callable[[], Graph]] = {
    "grain": grain, "modes": modes, "bub1": bubble, "swarm": swarm_after, "hits": hits,
    **{f"mist{int(s)}": functools.partial(mist, s) for s in (False, True)},
    **{f"grit{int(s)}": functools.partial(silt_after, s) for s in (False, True)},
    "skin1": functools.partial(strip, True), "fluid1": functools.partial(strip, False),
    "sine": half_sine, "mix": mix, "body": body, "tail": tail, "cloud": cloud,
    **{f"noise{int(s)}": functools.partial(noise, s) for s in (False, True)},
    **{f"drive{int(s)}": functools.partial(drive, s) for s in (False, True)},
    **{f"after{int(h)}{int(s)}": functools.partial(fiber_after, h, s) for h in (False, True) for s in (False, True)},
    "fib40": functools.partial(fiber, N, False), "fib10": functools.partial(fiber, 1, False), "fib11": functools.partial(fiber, 1, True),
    **{f"ply{n}{'b' if b else 'f'}{int(i)}": functools.partial(player, n, b, i, n == 1) for n in (N, 1) for b in (True, False)
       for i in (False, True)},
}

# the seed of each graph's shortest schedule found (scripts/rift_pack.py)
SEEDS: dict[str, int] = {"grain": 1, "modes": 67, "bub1": 49, "swarm": 215, "sine": 80, "mix": 43, "body": 244, "tail": 197,
                         "noise0": 3, "drive0": 0, "drive1": 0, "after00": 173, "ply1f0": 0, "ply1f1": 4, "ply4f0": 49,
                         "ply4f1": 316, "fib40": 58, "fib10": 526, "fib11": 300, "cloud": 67, "noise1": 0, "after01": 2,
                         "after11": 0, "grit0": 39, "grit1": 169, "mist0": 0, "mist1": 14, "skin1": 580, "fluid1": 140,
                         "ply1b0": 1170, "ply1b1": 25, "ply4b0": 650, "ply4b1": 1008, "after10": 7, "hits": 129}

TANH = dict(zip((*TN, *TD), (*FL.TANH_N, *FL.TANH_D), strict=True))
SINE = {"pi": LV.PI, "one": 1.0, "itp": 0.159154943, "half": 0.5, "p1": 6.28125, "p2": 1.93530718e-3, "tp": LV.TWO_PI,
        **{f"c{i}": x for i, x in enumerate(SIN_C)}, "nhalf": -0.5}


@functools.cache
def code(name: str) -> tuple[Instr, ...]:
    return schedule(ALL[name](), SEEDS[name])
