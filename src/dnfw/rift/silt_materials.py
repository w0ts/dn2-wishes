# SPDX-License-Identifier: AGPL-3.0-or-later
"""SILT's four materials, four samples at a time (ours; silt_fast.py says how): what each of silt.program's s_fiber, s_silt, s_skin and
s_fluid does to a sample. Both random streams give each draw to the same use: a stage that draws a number only when something happens
(a crackle, a grain, a drip) goes sample by sample."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import pack
from . import silt_graphs as SG
from .fastlib import DRAW, FLOAT_31, NEG0, RECIP_SEED
from .silt import live as LV
from .silt import program as SP
from .silt_strips import Strips

N = SG.N
VO = SP.VOICE
FIBER, SILT, SKIN, FLUID = range(4)                    # live.CHOICES' order
OTHER = {"h1": "drate", "h2": "av_dec", "h3": "stress"}           # in the noise's window: what SKIN and FLUID need, in FIBER's words


class Materials(Strips):
    p: Any
    L: Any
    WD: dict[str, int]

    def by_material(self, fiber: Any, silt: Any, strip: Any) -> None:
        """(STRIP: SKIN's and FLUID's; what they do not share: by_strip)"""
        at = self._o("mat")
        self.icmp(at, "EQ", FIBER, fiber, lambda: self.icmp(at, "EQ", SILT, silt, strip))

    def by_strip(self, skin: Any, fluid: Any) -> None:
        self.icmp(self._o("mat"), "EQ", SKIN, skin, fluid)

    # -- the block's words -----------------------------------------------------------------------------------------------
    def fill_material(self) -> None:
        self.by_material(self.fill_fiber, self.fill_silt, self.fill_strip)

    def _part(self, d: str, into: str) -> None:
        """a delay: its whole samples in its place, and its part of one"""
        p, C = self.p, self.L.C
        p.ld(1, C[d])
        p.trunc(2, 1)
        p.iconst(12, 0)
        p.float_(3, 2, 12)
        p.fop(4, 1, "-", 3)
        p.st(C[d], 2)
        self._keep(into, 4)

    def _before(self, ireg: int, w: str, d: str, first: int) -> None:
        """R0 = the line's word before the first one read (FIRST: the line's first word)"""
        p, C = self.p, self.L.C
        p.ld(9, self.WD[w])
        p.ld(2, C[d])
        p.iop(9, 9, "-", 2)
        p.dec(9)
        p.iconst(12, LV.NBR)
        p.ifz(9, "LT", lambda: p.iop(9, 12, "+", 9))
        p.lsh(8, 9, 2)
        p.ld(12, C["lnb"])
        p.iop(8, 8, "+", 12)
        if first:
            p.iconst(12, 4 * first)
            p.iop(8, 8, "+", 12)
        p.seti(ireg, 8)
        p.ldi(0, 0, ireg)

    @property
    def nut(self) -> int:
        """the nut line's first word (genie Engine.moved)"""
        from . import genie as GN
        return dict(GN.ENGINES["SILT"].moved).get(LV.NBR, LV.NBR)

    def fill_fiber(self) -> None:
        p, c, k, WD, W1 = self.p, self.c, SP.k, self.WD, SG.W1
        self._part("db", "bk")
        self._part("dn", "bj")
        self._fill(self.w1, W1, {
            "frb": ("a", WD["bk"]), "frn": ("a", WD["bj"]), "lpc": "lpc", "nl": c("lossm") * k(-1.0), "slope": "slope", "offset": "offset", "one": 1.0,
            "two": 2.0, "ntwo": -2.0, "seed": ("w", RECIP_SEED), "c06": 0.06, "p4": k(0.4) + c("pr"), "fapc": "fapc", "c60": 60.0, "lp": ("v", "lp"),
            "ax": ("v", "f_ax"), "ay": ("v", "f_ay")})
        cK = SP.Mv("a", self.w1 + 4 * W1["cK"])        # the contact: 1, or it grows with the bow's speed
        self.icmp(self.ci("ckone"), "NE", 0, lambda: self.set(cK, k(1.0)), lambda: self.set(cK, k(0.0)))
        for w, d, first, name in (("wb", "db", 0, "cb"), ("wk", "dn", self.nut, "cn")):
            self._before(1, w, d, first)
            p.st(self.w1 + 4 * W1[name], 0)

        def hpc() -> None:                             # the four high passes: not BOW, GLISS, SWELL
            p.iconst(0, 0)
            self._keep("hpch", 0)
        p.iconst(0, 1)
        self._keep("hpch", 0)
        for gest in (0, 6, 8):
            self.icmp(self.V("L4", 1), "EQ", gest, hpc)

    def fill_silt(self) -> None:
        c, k, A, V = self.c, SP.k, self.L.A, self.V
        half = k(0.5)
        self.set(c("c06"), c("cohe") * k(2.0))
        self.set(c("pp4"), k(0.4) + c("press"))
        self.set(c("avadd"), (c("cohe") * (k(0.25) + half * c("stress"))) * (half + half * c("rosin")))
        self.p.ld(0, self.L.C["nm"])
        self._keep("nm", 0)
        items: dict[str, Any] = {
            "rs1": ("v", "rs1"), "m31": ("w", FLOAT_31), "half": 0.5, "c6": 6.0, "imp40": c("imp") * k(40.0), "c30": 30.0, "dg": c("dens") + k(0.2),
            "prate": c("prate") * k(1.0 / 48000.0), "zero": 0.0, "k08": 0.08, "bow": ("v", "bow"), "tgt": "tgt", "ar": "ar", "scr": "scr",
            "avdec": "av_dec", "aval": ("v", "aval"), "c06": 0.6, "c04": 0.4, "nz0": ("w", NEG0), "pk1": k(1.0) - c("part") * half,
            "hp": ("v", "hp"), "bowp": ("v", "bow"), "m05": k(1.0) - half * c("morph"), "gm": c("grain") * k(2.0) + c("morph") * k(3.0),
            "sa": c("scrap") * k(0.12) + c("air") * k(0.06), "pa": ("v", "p_a")}
        for m in range(6):
            items |= {f"re{m}": ("v", "md", 2 * m), f"im{m}": ("v", "md", 2 * m + 1), f"c{m}": ("a", A["mc"] + 4 * m), f"s{m}": ("a", A["ms"] + 4 * m),
                      f"wp{m}": ("a", A["wpos"] + 4 * m)}
        for m in range(2, 6):
            items[f"pk{m}"] = SP.Mv("a", self.wm + 4 * SG.SILT[f"pk{m - 1}"]) * SP.Mv("a", self.wm + 4 * SG.SILT["pk1"])
        self._fill(self.wm, SG.SILT, items)
        self.ld(0, V("burst"))
        self._keep("burst", 0)

    def fill_strip(self) -> None:
        """SKIN's or FLUID's window: what they share, then each its own"""
        p, C, c, k, K = self.p, self.L.C, self.c, SP.k, SG.SKIN
        assert all(SG.FLUID[n] == K[n] for n in (*SG.KEEP, *SG.STRIP))
        self._fill(self.wm, K, {"lp": ("v", "sk_lp"), "dx": ("v", "sk_dx"), "dy": ("v", "sk_dy"), "E": ("v", "sk_E"),
                                **{f"a{q}{x}": ("v", "sk_ap", 2 * q + i) for q in range(4) for i, x in enumerate("xy")},
                                "k995": 0.995, "half": 0.5, "slope": "slope", "offset": "offset", "one": 1.0, "two": 2.0, "seed": ("w", RECIP_SEED),
                                "ntwo": -2.0, "zero": 0.0, "six": 6.0, "c16": 1.6, "c25": 2.5, "up": 0.01, "down": 0.0006, "air": "air"})

        def skin() -> None:
            top = float(SG.FL.TANH_TOP)
            self._fill(self.wm, K, {
                "s1": ("v", "sk_s1"), "s2": ("v", "sk_s2"), "Es": ("v", "sk_Es"), "a": "a_lp", "apc": "apc", "gn": "gsk", "k08": 0.8,
                "ethr": k(0.2) + k(0.5) * c("press"), "nlk": "nlk", "inlk": "inlk", "c03": 0.03, "b1": "b1", "b2": "b2c", "b3": "b3", "c22": 2.2,
                "c02": 0.02, "esk": k(0.00015) + k(0.0006) * (k(1.0) - c("mass")), "top": top, "ntop": -top,
                **{n: float(x) for n, x in SG.TANH.items()}})
            p.ld(0, C["skd"])
            self._keep("skd", 0)
            p.ld(0, C["Lsk"])

        def fluid() -> None:
            self._fill(self.wm, SG.FLUID, {"hp": ("v", "hp"), "a": "fl_a", "apc": "fl_apc", "gn": "gfl", "c06n": 0.6, "c12": 1.2, "c35": 0.35,
                                           "ethr": k(0.15) + k(0.4) * c("press"), "c01": 0.1, "c08": 0.08})
            p.ld(0, C["fl_L"])
        self.by_strip(skin, fluid)
        p.st(C["db"], 0)                               # (the whole samples, where the samples find them)
        self._part("db", "bk")
        p.st(self.wm + 4 * K["fr"], 4)
        self._before(1, "wb", "db", 0)
        p.st(self.wm + 4 * K["cb"], 0)

    def fill_noise(self) -> None:
        """the noise's words; SILT draws its own"""
        c, k = self.c, SP.k
        same: dict[str, Any] = {"rs1": ("v", "rs1"), "m31": ("w", FLOAT_31), "ar": "ar", "tgt": "tgt", "bow0": ("v", "bow"), "scr": "scr",
                                "nz0": ("w", NEG0), "pz": 0.0}

        def fiber() -> None:
            self._fill(self.fs, SG.FS, {**same, "b06": c("breakup") * k(0.6), "one": 1.0, "a_hp": "a_hp", "air": "air", "c25": 0.25, "c3": 0.3,
                                        "hp": ("v", "hp"), **{f"{h}{i}": ("v", f"{h}{i}") for h in ("h", "hx") for i in range(1, 5)}})

        def strip() -> None:                           # (the break's place: the noise itself)
            self._fill(self.fs, SG.FS, {**same, "b06": 1.0, "one": ("w", NEG0), "hp": ("v", "hp"), **OTHER})
            self.icmp(self._o("mat"), "EQ", FLUID, self.fill_bubbles)
        self.by_material(fiber, lambda: self._fill(self.wp, SG.SILT_P, {"c3": 0.3, "c01": 0.01, "air": "air"}), strip)
        p = self.p
        p.fconst(0, 0.0)                               # where the players' sums start (no players: -0, which adds nothing)
        p.ld(1, self.L.C["nsec"])
        p.ifz(1, "EQ", lambda: p.iconst(0, NEG0))
        p.st(self.fs + 4 * SG.FS["sz"], 0)
        self.icmp(self._o("mat"), "EQ", SILT, lambda: self._sums_start())

    def _noise_word(self, name: str) -> int:
        return self.fs + 4 * SG.FS[name]

    def _sums_start(self) -> None:
        p = self.p
        p.ld(0, self.fs + 4 * SG.FS["sz"])
        p.st(self.wp + 4 * SG.SILT_P["sz"], 0)

    def fill_bubbles(self) -> None:
        p, V, c, k = self.p, self.V, self.c, SP.k
        self._fill(self.hs, SG.BUB, {"dt": 1.0 / 48000.0, "rise": (k(1.0) - c("visc")) * k(3.0), "c03": 0.03, "dec": c("drp_dec")})
        self.ld(0, V("aval"))
        self._keep("aval", 0)
        p.iconst(8, 1)                                 # drips fall while the gate is on, and for 2 s

        def late() -> None:
            p.iconst(8, 0)
            self.cmp(c("tn"), "LT", k(2.0), lambda: p.iconst(8, 1))
        self.icmp(V("gate"), "EQ", 0, late)
        self._keep("gated", 8)

    def put_back_material(self) -> None:
        """(I2 the voice)"""
        p, WD = self.p, self.WD

        def words(**names: str) -> None:
            for name, word in names.items():
                p.ld(0, WD[name])
                p.sti(VO[word], 2, 0)
        noise = {"rs1": "rs1", "bow0": "bow"}

        def fiber() -> None:
            words(wk="wk", gcnt="g_cnt", hold="g_hold")
            self._back(self.w1, SG.W1, {"lp": "lp", "ax": "f_ax", "ay": "f_ay"})
            self._back(self.fs, SG.FS, {**noise, "hp": "hp", **{f"{h}{i}": f"{h}{i}" for h in ("h", "hx") for i in range(1, 5)}})

        def silt() -> None:
            self._back(self.wm, SG.SILT, {"rs1": "rs1", "bow": "bow", "aval": "aval", "hp": "hp", **{f"re{m}": ("md", 2 * m) for m in range(6)},
                                          **{f"im{m}": ("md", 2 * m + 1) for m in range(6)}})
            words(burst="burst")

        def strip() -> None:
            self._back(self.wm, SG.SKIN, {"lp": "sk_lp", "dx": "sk_dx", "dy": "sk_dy", "E": "sk_E",
                                          **{f"a{q}{x}": ("sk_ap", 2 * q + i) for q in range(4) for i, x in enumerate("xy")}})

            def skin() -> None:
                self._back(self.wm, SG.SKIN, {"s1": "sk_s1", "s2": "sk_s2", "Es": "sk_Es"})
                self._back(self.fs, SG.FS, {**noise, "hp": "hp"})

            def fluid() -> None:
                self._back(self.wm, SG.FLUID, {"hp": "hp"})
                self._back(self.fs, SG.FS, noise)
                words(aval="aval")
            self.by_strip(skin, fluid)
        self.by_material(fiber, silt, strip)

    # -- N samples -------------------------------------------------------------------------------------------------------
    def material(self) -> None:
        """the noise, each material's part of it, the pulse, its line (SILT: _silt)"""
        def fiber() -> None:
            self.icmp(self._o("ghold"), "GT", 1, self._held)
            self.cmp(self.c("crk"), "GT", SP.k(0.0), self._crackles, self._cloud)

        def skin() -> None:
            self.cmp(SP.Mv("a", self._noise_word("h3")), "GT", SP.k(0.3), self._catches, self._cloud)

        def others() -> None:
            self._noise()
            self.icmp(self._o("mat"), "EQ", FIBER, fiber, lambda: self.by_strip(skin, self._drips))
            self._pulse(False)
            self.icmp(self._o("mat"), "EQ", FIBER, self._fiber, lambda: self.by_strip(lambda: self._strip(True), lambda: self._strip(False)))
        self.icmp(self._o("mat"), "EQ", SILT, self._silt, others)

    def _noise(self) -> None:
        self._at(1, self.fs)
        self._at(2, self.w2)
        self._at(3, self.w1)

        def swarm() -> None:
            self._at(0, self.cl)
            self._at(1, self.w1)
            self._at(3, self.fs)
            self._stepped("noise1", (1, 2))
        self.icmp(self._o("swarm"), "EQ", 1, swarm, lambda: self._run("noise0"))

    def _held(self) -> None:
        """the grit held for `ghold` samples: gs = (held 1.4) scr"""
        p, WD = self.p, self.WD
        self._at(1, self.w1 + 4 * SG.W1["gs"])
        self._at(2, self.w2 + 4 * SG.W2["nz"])
        p.ld(3, WD["gcnt"])
        p.ld(4, WD["ghold"])
        p.ld(5, WD["hold"])
        p.fconst(6, 1.4)
        p.ld(7, self.fs + 4 * SG.FS["scr"])

        def one() -> None:
            p.ldpost(0, 2)
            p.dec(3)
            p.ifz(3, "LE", lambda: (p.fpass(5, 0), p.ipass(3, 4)))
            p.fop(2, 5, "*", 6)
            p.fop(2, 2, "*", 7)
            p.stpost(1, 2)
        p.loop_r(8, N, one)
        self._keep("gcnt", 3)
        self._keep("hold", 5)

    def _draw(self, d: int) -> None:
        """R8: a random stream's word, on by one; Fd its number in -1..1. Uses R13, R14"""
        pack.emit(self.p, DRAW)
        self.p.iconst(14, -31)
        self.p.float_(d, 8, 14)

    def _unit(self, d: int) -> None:
        """Fd = a draw in 0..1"""
        p = self.p
        self._draw(d)
        p.fconst(12, 0.5)
        p.fop(d, d, "*", 12)
        p.fop(d, d, "+", 12)

    def _second(self, one: Callable[[], None], after: Callable[[], None] = lambda: None) -> None:
        """ONE for each sample with the second random stream in R8, F5 the bow, F4 the noise: what is added to the material's drive in F1 (into
        P2); then the ensemble's cloud, which draws from the same stream. ONE leaves F6, F7"""
        p, C = self.p, self.L.C
        where = self.cl + 4 * SG.CLOUD["rs2"]
        ens = self._o("swarm")
        p.ld(9, self.WD["vb"])
        p.seti(4, 9)
        self.icmp(ens, "EQ", 2, lambda: p.ld(8, where), lambda: p.ldi(8, VO["rs2"], 4))
        self._at(1, self.w1 + 4 * SG.W1["p2"])
        self._at(2, self.w1 + 4 * SG.W1["bow"])
        self._at(4, self.w2 + 4 * SG.W2["nz"])

        def body() -> None:
            p.ldpost(5, 2)
            p.ldpost(4, 4)
            p.iconst(1, NEG0)
            one()
            p.stpost(1, 1)
            self.icmp(ens, "EQ", 2, lambda: self.rt("s_cloud", self._cloud_one))
        p.loop(C["cnt2"], N, body)
        after()
        p.ld(9, self.WD["vb"])
        p.seti(4, 9)
        self.icmp(ens, "EQ", 2, lambda: p.st(where, 8), lambda: p.sti(VO["rs2"], 4, 8))

    def _crackles(self) -> None:
        """FIBER: a crackle now and then while the bow moves: u < crk^2 0.004: a draw x 0.35 crk"""
        p = self.p
        p.ld(7, self.L.C["crk"])
        p.fop(6, 7, "*", 7)
        p.fconst(12, 0.004)
        p.fop(6, 6, "*", 12)

        def crackle() -> None:
            self._draw(0)
            p.fconst(12, 0.35)
            p.fop(0, 0, "*", 12)
            p.fop(1, 0, "*", 7)

        def bowed() -> None:
            self._unit(0)
            p.if_(0, "LT", 6, crackle)

        def one() -> None:
            p.fconst(2, 0.0)
            p.if_(5, "NE", 2, bowed)
        self._second(one)

    def _catches(self) -> None:
        """SKIN: u < stress^3 0.002: the noise x 0.2 stress"""
        p = self.p
        p.ld(7, self._noise_word("h3"))
        p.fop(6, 7, "*", 7)
        p.fop(6, 6, "*", 7)
        p.fconst(12, 0.002)
        p.fop(6, 6, "*", 12)

        def catch() -> None:
            p.fconst(12, 0.2)
            p.fop(1, 4, "*", 12)
            p.fop(1, 1, "*", 7)

        def one() -> None:
            self._unit(0)
            p.if_(0, "LT", 6, catch)
        self._second(one)

    def _gather(self) -> None:
        """the cloud's burst F1: more of it when the draw F0 says so (F5 the bow), then its decay (silt_graphs._gather)"""
        p = self.p
        p.iconst(12, 0x7FFFFFFF)
        p.iop(2, 5, "AND", 12)
        self._times(2, "c8")
        p.ld(3, self._cl("more"))
        p.fop(2, 2, "+", 3)
        self._times(2, "prate")

        def more() -> None:
            p.ld(3, self._cl("badd"))
            p.fop(1, 1, "+", 3)
            p.ld(3, self._cl("c15"))
            p.fop(1, 1, "MIN", 3)
        p.if_(0, "LT", 2, more)
        self._times(1, "bdec")

    def _cl(self, name: str) -> int:
        return self.cl + 4 * SG.CLOUD[name]

    def _times(self, d: int, *names: str) -> None:
        for n in names:
            self.p.ld(3, self._cl(n))
            self.p.fop(d, d, "*", 3)

    def _cloud_one(self) -> None:
        """a sample of the ensemble's cloud (silt.program cloud_of): F5 the bow, F4 the noise, R8 the second stream, I1 after P2's word"""
        p = self.p
        self._unit(0)
        p.ld(1, self._cl("b"))
        self._gather()
        p.st(self._cl("b"), 1)
        p.ld(0, self._cl("hp"))
        p.fop(4, 4, "-", 0)
        self._times(4, "hk")
        p.fop(0, 0, "+", 4)
        p.st(self._cl("hp"), 0)
        p.fop(0, 0, "*", 1)
        self._times(0, "c12", "g3", "dm", "c133")
        p.sti((self.w2 + 4 * SG.W2["cv"] - self.w1 - 4 * SG.W1["p2"]) // 4 - 1, 1, 0)

    def _cloud(self) -> None:
        def ensemble() -> None:
            self._at(1, self.cl)
            self._at(2, self.w2)
            self._at(3, self.w1)
            self._run("cloud")
        self.icmp(self._o("swarm"), "EQ", 2, ensemble)

    def _pulse(self, silt: bool) -> None:
        """the strike's pulse into P1 (FIBER: x 0.9): psc sin(pi (i + 0.5) rpn), and noise in its first 24 samples; 0 after its end.
        SILT's noise is not drawn yet: into P2 what it is multiplied by"""
        p, WD = self.p, self.WD
        at = self.w1 + 4 * SG.W1["p1"]
        to_p2 = SG.W1["p2"] - SG.W1["p1"] - 1          # (from I1 once it is past P1's word)

        def one() -> None:
            def snap() -> None:
                if silt:
                    p.sti(to_p2, 1, 4)
                    return
                p.ldi(1, 0, 2)
                p.fop(1, 1, "*", 4)
                p.fop(1, 1, "*", 5)
                p.fop(1, 1, "*", 6)
                p.fop(0, 0, "+", 1)

            def on() -> None:
                p.ldi(0, 0, 1)
                if not silt:
                    p.if_(8, "LT", 10, snap, kind="i")
                if not silt:
                    p.fop(0, 0, "*", 7)
            p.fconst(0, 0.0)
            p.if_(8, "LT", 9, on, kind="i")
            p.stpost(1, 0)

            def after() -> None:
                if silt:
                    p.if_(8, "LT", 10, snap, kind="i")
                p.inc(8)
            p.if_(8, "LT", 9, after, kind="i")
            p.ldpost(1, 2)

        def pulse() -> None:
            p.iconst(12, 0)
            p.float_(1, 0, 12)
            p.fconst(2, 0.5)
            p.fop(1, 1, "+", 2)
            self._sine(1, "rpn", "psc", at)
            self._at(1, at)
            self._at(2, self.w2 + 4 * SG.W2["nz"])
            p.ld(8, WD["pi"])
            p.ld(9, WD["pn"])
            p.ld(4, WD["snap"])
            p.fconst(5, 0.4)
            p.ld(6, WD["pa"])
            if not silt:
                p.fconst(7, 0.9)
                p.ld(10, WD["mat"])
                p.ifz(10, "NE", lambda: p.fconst(7, 1.0))
            p.iconst(10, 24)
            p.loop_r(11, N, one)
            self._keep("pi", 8)
        p.ld(0, WD["pi"])
        p.ld(1, WD["pn"])
        p.if_(0, "LT", 1, pulse, kind="i")

    # -- FIBER -----------------------------------------------------------------------------------------------------------
    def _fiber(self) -> None:
        p, C, WD = self.p, self.L.C, self.WD
        self._at(3, self.w1)

        def load() -> None:                            # R4, R5 the write places, R6, R7 the read ones, R9, R10 the lines
            p.ld(4, WD["wb"])
            p.ld(5, WD["wk"])
            p.ld(2, C["db"])
            self._behind(6, 4, 2, LV.NBR)
            p.ld(2, C["dn"])
            self._behind(7, 5, 2, LV.NBR)
            p.ld(9, C["lnb"])
            p.iconst(10, 4 * self.nut)
            p.iop(10, 10, "+", 9)

        def point() -> None:
            for i, r, base in ((0, 4, 9), (1, 6, 9), (2, 7, 10), (4, 5, 10)):
                self._word_at(i, r, base)

        def kernel() -> None:
            self.cmp(self._o("stiff"), "GT", SP.k(0.0), lambda: self._run("fib11"), lambda: self._run("fib10"))

        def on(n: int) -> None:
            for w in ("wb", "wk"):
                self._on(w, n)

        def straight() -> None:
            point()
            self._run("fib40")
            on(N)

        def each() -> None:                            # a line ends within these, or it is stiff: one at a time
            def one() -> None:
                self._slot(SG.ONE1, SG.W1, ("p1", "p2", "gs", "bf", "bow"), self.w1, True)
                load()
                point()
                self._at(3, self.w1)
                kernel()
                on(1)
                self._slot(SG.ONE1, SG.W1, ("p1", "p2"), self.w1, False)
            self._each(one)
        load()
        p.iop(1, 4, "MAX", 5)
        p.iop(1, 1, "MAX", 6)
        p.iop(1, 1, "MAX", 7)
        p.iconst(12, LV.NBR - N)
        p.ld(0, WD["stiff"])
        p.fconst(2, 0.0)
        p.if_(0, "GT", 2, lambda: p.iconst(1, LV.NBR))
        p.if_(1, "LE", 12, straight, each, kind="i")
        self.cmp(self._o("sq"), "GT", SP.k(0.01), self._squeal)
        self._at(1, self.fs)
        self._at(2, self.w2)
        self._at(3, self.w1)

        def after(hp4: int) -> None:
            def one(s: int) -> None:
                self._at(0, self.cl)
                self._at(1, self.w1)
                self._at(3, self.fs)
                self._stepped(f"after{hp4}{s}", (1, 2))
            self.icmp(self._o("swarm"), "EQ", 1, lambda: one(1), lambda: one(0) if hp4 else self._run("after00"))
        p.ld(0, WD["hpch"])
        p.ifz(0, "NE", lambda: after(1), lambda: after(0))

    def _squeal(self) -> None:
        """y = a0 (1 - sq) + (sq 0.8) (a0 + ah), ah the bridge's line half a string back"""
        p, C, WD = self.p, self.L.C, self.WD
        p.ld(1, C["half"])
        p.trunc(2, 1)
        p.iconst(12, 0)
        p.float_(3, 2, 12)
        p.fop(7, 1, "-", 3)                            # its part
        p.ld(9, WD["wb"])
        p.iconst(12, N - 1)
        p.iop(2, 12, "+", 2)
        p.iop(9, 9, "-", 2)                            # the first sample's word
        p.iconst(12, LV.NBR)
        p.ifz(9, "LT", lambda: p.iop(9, 9, "+", 12))
        p.ld(11, C["lnb"])
        p.ld(4, WD["sq"])
        p.fconst(5, 1.0)
        p.fop(5, 5, "-", 4)
        p.fconst(6, 0.8)
        p.fop(6, 4, "*", 6)
        self._at(1, self.w1 + 4 * SG.W1["p2"])
        self._at(2, self.w1 + 4 * SG.W1["p2"])
        p.ipass(10, 9)
        p.dec(10)
        p.iconst(12, LV.NBR)
        p.ifz(10, "LT", lambda: p.iop(10, 10, "+", 12))
        self._word_at(4, 10, 11)
        p.ldi(3, 0, 4)                                 # the word before

        def one() -> None:
            self._word_at(4, 9, 11)
            p.ldi(0, 0, 4)
            p.fop(1, 3, "-", 0)
            p.fpass(3, 0)
            p.fop(1, 1, "*", 7)
            p.fop(0, 0, "+", 1)                        # ah
            p.ldpost(1, 2)
            p.fop(2, 1, "*", 5)
            p.fop(0, 1, "+", 0)
            p.fop(0, 6, "*", 0)
            p.fop(0, 2, "+", 0)
            p.stpost(1, 0)
            p.inc(9)
            self._wrap(9, LV.NBR)
        p.loop_r(10, N, one)

    # -- SILT ------------------------------------------------------------------------------------------------------------
    def _silt(self) -> None:
        p = self.p
        for array in ("p1", "p2"):                     # no pulse
            self._same(self.w1 + 4 * SG.W1[array], N, 0)
        self._pulse(True)
        self._at(1, self.w1 + 4 * SG.W1["p1"])
        self._at(2, self.ex)
        self._at(3, self.wm)
        self._at(4, self.w2 + 4 * SG.W2["nz"])

        def none() -> None:
            p.iconst(0, NEG0)
            for m in range(6):
                p.sti(*((SG.W1["gs"] - SG.W1["p1"] + 8 * m, 1) if m < 2 else (8 * (m - 2), 2)), 0)

        def hits() -> None:
            self._run("hits")
            p.ld(9, self.WD["nm"])
            p.iconst(8, 6)
            p.iop(8, 8, "-", 9)
            p.ifz(8, "GT", self._fewer)

        def one() -> None:
            self._run("grain")
            p.ldi(0, SG.SILT["u"], 3)
            p.ldi(1, SG.SILT["thr"], 3)
            p.if_(0, "LT", 1, self._grain)
            p.ldi(0, 0, 1)
            p.fconst(1, 0.0)
            p.if_(0, "NE", 1, hits, none)
            self.icmp(self._o("swarm"), "EQ", 1, self._swarm_one)
            for i in (1, 2, 4):
                p.ldpost(0, i)                         # (on to the next sample)
        p.loop(self.L.C["cnt2"], N, one)
        self._same(self.w2 + 4 * SG.W2["sacc"], N, 0)
        self._at(3, self.w2)
        for m, at in ((0, self.w1 + 4 * SG.W1["gs"]), (2, self.ex), (4, self.ex + 4 * 16)):
            self._at(1, self.wm + 4 * SG.SILT[f"re{m}"])
            self._at(2, at)
            self._run("modes")
        self._at(1, self.w1)
        self._at(2, self.w2)
        self._at(3, self.wm)
        self._at(4, self.wp)

        def swarm() -> None:
            self._at(0, self.cl)
            self._stepped("grit1", (1, 2))

        def others() -> None:
            self._run("grit0")
            self._cloud()
        self.icmp(self._o("swarm"), "EQ", 1, swarm, others)

    def _fewer(self) -> None:
        """only R9 of six modes were to be struck (two at least), R8 are not: -0 for those, and the random word as it was before their draws"""
        p = self.p
        assert N <= SG.HIT_X
        p.ld(10, self.L.C["cnt2"])                     # the first one's word: ex + 32 (nm - 2) + 4 (N - cnt2)
        p.lsh(10, 10, 2)
        p.lsh(9, 9, 5)
        p.iop(9, 9, "-", 10)
        p.iconst(12, self.ex - 64 + 4 * N)
        p.iop(9, 9, "+", 12)
        p.seti(0, 9)
        p.ldi(0, SG.HIT_X, 0)
        p.sti(SG.SILT["rs1"], 3, 0)
        p.iconst(0, NEG0)
        p.iconst(11, 32)

        def one() -> None:
            p.seti(0, 9)
            p.sti(0, 0, 0)
            p.iop(9, 9, "+", 11)
        p.loop_r(8, None, one)

    def _grain(self) -> None:
        """a grain falls: P1 what it gives, and the pulse's; the density's follower up"""
        p, C, WD, at = self.p, self.L.C, self.WD, SG.SILT
        p.ldi(8, at["rs1"], 3)
        self._unit(1)
        p.sti(at["rs1"], 3, 8)
        p.fconst(2, 0.7)
        p.fop(1, 1, "*", 2)
        p.fconst(2, 0.3)
        p.fop(1, 2, "+", 1)
        p.ld(2, C["c06"])
        p.ld(3, WD["burst"])
        p.fop(2, 2, "*", 3)
        p.fconst(3, 1.0)
        p.fop(2, 3, "+", 2)
        p.fop(1, 1, "*", 2)
        p.fconst(2, 0.012)
        p.fop(1, 1, "*", 2)
        for word in ("pp4", "sgn_p"):
            p.ld(2, C[word])
            p.fop(1, 1, "*", 2)
        p.ldi(2, at["pd"], 3)
        p.fop(1, 1, "+", 2)
        p.sti(0, 1, 1)
        p.ldi(2, at["av0"], 3)
        p.ld(3, C["avadd"])
        p.fop(2, 2, "+", 3)
        p.fconst(3, 1.5)
        p.fop(2, 2, "MIN", 3)
        p.ldi(3, at["avdec"], 3)
        p.fop(2, 2, "*", 3)
        p.sti(at["aval"], 3, 2)
        p.sti(SG.W1["p2"] - SG.W1["p1"], 1, 2)

    def _swarm_one(self) -> None:
        """SWARM's burst for this sample, into cv (its high pass: silt_after)"""
        p, WD = self.p, self.WD
        p.ldi(8, SG.SILT["rs1"], 3)
        self._unit(0)
        p.sti(SG.SILT["rs1"], 3, 8)
        p.ldi(5, SG.SILT["bow"], 3)
        p.ld(1, WD["burst"])
        self._gather()
        self._keep("burst", 1)
        p.sti(SG.W2["cv"] - SG.W2["nz"], 4, 1)
