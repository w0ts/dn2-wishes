"""FASCIA's dearest loops written again for the same bits in fewer cycles (ours; DN2-Rift's fascia.program stays as it is). Each
does the operations of the routine it stands for, on the same operands and in the same order a value (a + b as b + a and a * b as
b * a at most: IEEE's are the same bits); only where a value waits differs: in a register or one of the block's arrays, not in a
scratch word or the voice's words in L2. test_rift_fascia_genie.py and the SHARC step hold the voice to DN2-Rift's model.

WATR (live.Water): DN2-Rift runs all 14 filters and 12 followers a sample at a time, each filter's five words read from the voice
and two written back at every sample. Here each filter runs over the whole block with its words in registers."""
from __future__ import annotations

from typing import Any

from .fascia import program as FP

# a filter's registers (fascia.program _svf_tick): ic1 F0, ic2 F12, a1 F4, a2 F5, a3 F6; the next input F8, v1 F9, v2 F11
COEFFS = (("a1", 4), ("a2", 5), ("a3", 6))
COUNT, ONE = 7, 3                                  # its loop's
IC2 = 3                                            # ic2 into and out of its routine (whose return address goes through R12)


def _tick(p: Any, out: int) -> None:
    """one sample of the filter: OUT 1 stores v1 (the band), 2 v2 (the low), through I2; 0 nothing. The input is read through I1,
    a sample ahead"""
    P = p.par
    P(("-", 1, 8, 12), ("ld", 8, 1))               # v3 = x - ic2; the next x
    P(("*", 9, 0, 4))                              # a1 ic1
    P(("*", 13, 1, 5))                             # a2 v3
    P(("*", 10, 0, 5), ("+", 9, 9, 13))            # a2 ic1; v1
    P(("*", 14, 1, 6), ("+", 10, 10, 12))          # a3 v3; ic2 + a2 ic1
    P(("+", 11, 10, 14))                           # v2
    P(("+", 15, 9, 9), *([("st", 2, 9)] if out == 1 else []))
    P(("-", 0, 15, 0))                             # ic1 = 2 v1 - ic1
    P(("+", 15, 11, 11), *([("st", 2, 11)] if out == 2 else []))
    P(("-", 12, 15, 12))                           # ic2 = 2 v2 - ic2


class Water:
    """FP's, with water's sample loop by filter"""
    p: Any
    L: Any

    def _at(self, ireg: int, arr: str) -> None:
        self.p.iconst(12, self.L.A[arr])
        self.p.seti(ireg, 12)

    def _filter(self, rec: dict, out: int, source: str, into: str) -> None:
        """the filter of words REC over SOURCE, its v1 or v2 (OUT) into the array INTO"""
        self._at(1, source)
        self._at(2, into)
        self._words(rec)
        self.rt(f"wfil{out}", lambda: self._run(lambda: _tick(self.p, out)))
        self._back(rec)

    def _words(self, rec: dict) -> None:
        for f, r in (("ic1", 0), ("ic2", IC2), *COEFFS):
            self.ld(r, rec[f])

    def _back(self, rec: dict) -> None:
        self.st(rec["ic1"], 0)
        self.st(rec["ic2"], IC2)

    def _run(self, tick: Any) -> None:
        self.p.fpass(12, IC2)
        self.p.ldpost(8, 1)
        self.p.loop_par(COUNT, FP.BLOCK // 2, lambda: (tick(), tick()), one=ONE)
        self.p.fpass(IC2, 12)

    def water(self, parw: Any) -> None:
        """RIFT's water, its first loop (the filters) by _bands"""
        loops, plain = [], self.jloop

        def jloop(body: Any, **kw: Any) -> None:
            loops.append(body)
            if len(loops) == 1:
                self._bands()
            else:
                plain(body, **kw)
        self.jloop = jloop
        try:
            super().water(parw)
        finally:
            del self.jloop
        assert len(loops) == 3                     # (the filters, the levels' sums, the mix)

    def _bands(self) -> None:
        """XB = Z through both low passes; BZ = Z - XB; E = the bands' sum. OA is free by now (RING was its last reader): the
        band's analysis, then its gate, wait there"""
        p = self.p
        WAT, WBAND, VOICE, SVF1 = FP.WAT, FP.WBAND, FP.VOICE, FP.SVF1

        def wb(f: str) -> FP.Mv:
            return FP.Mv("i", 3, WBAND[f])

        for n, source in ((1, "Z"), (2, "XB")):
            self._filter({f: FP.Mv("i", 0, WAT[f"l{n}{f}"]) for f in SVF1}, 2, source, "XB")
        self._at(1, "Z")
        self._at(4, "XB")
        self._at(2, "BZ")

        def skin() -> None:
            p.ldpost(1, 4)
            p.ldpost(0, 1)
            p.fop(0, 0, "-", 1)
            p.stpost(2, 0)
        p.loop_r(10, FP.BLOCK // 2, lambda: (skin(), skin()), one=11)
        self.fill("E", FP.NEG0)

        def band() -> None:
            self._filter({f: wb(f"a{f}") for f in SVF1}, 1, "BZ", "OA")
            for r, f in ((8, "e"), (9, "es")):
                self.ld(r, wb(f))
            self.rt("wgate", self._gate)
            self.st(wb("e"), 8)
            self.st(wb("es"), 9)
            carrier = {f: wb(f"c{f}") for f in SVF1}

            def unused() -> None:                  # (over 0.4 of the rate: its filters run, it adds +0)
                self._filter(carrier, 1, "BZ", "OA")
                self._at(1, "E")
                self._at(2, "E")
                p.fconst(6, 0.0)
                p.loop_r(10, FP.BLOCK, lambda: (p.ldpost(5, 1), p.fop(5, 5, "+", 6), p.stpost(2, 5)), one=11)

            def used() -> None:
                self._at(1, "BZ")
                self._at(4, "OA")
                self._at(2, "E")
                self._words(carrier)
                p.fconst(2, FP.kf("KK_CAR"))
                self.rt("wcar", lambda: self._run(self._carried))
                self._back(carrier)
            self.cmp(wb("use"), "EQ", 0.0, unused, used)
        self.bloop(VOICE["WA"] + WAT["bands"], 6, WBAND.n, band)
        self.ptr(2, "vbase")

    def _carried(self) -> None:
        """E += (the carrier's band x its gain) x the gate"""
        p = self.p
        _tick(p, 0)
        p.fop(9, 2, "*", 9)                        # car
        p.ldpost(13, 4)                            # the gate
        p.fop(9, 9, "*", 13)
        p.ldi(13, 0, 2)
        p.fop(13, 13, "+", 9)
        p.stpost(2, 13)

    def _gate(self) -> None:
        """OA: the analysis band -> its gate, min((e / (es + 1e-6))^2, 6): e F8 and es F9, the fast and the slow follower of its
        magnitude"""
        p, kf = self.p, FP.kf
        self._at(1, "OA")
        self._at(2, "OA")
        for r, v in ((1, kf("KK_AN")), (3, 2.0), (4, kf("KA1")), (5, kf("KR1")), (6, kf("KA2")), (7, kf("KR2"))):
            p.fconst(r, v)
        p.iconst(2, 0x7FFFFFFF)
        p.iconst(11, 0x7EF311C7)

        def one() -> None:
            p.ldpost(0, 1)
            p.fop(0, 1, "*", 0)
            p.iop(0, 0, "AND", 2)                  # the magnitude
            for e, up, down in ((8, 4, 5), (9, 6, 7)):
                p.fpass(13, down)
                p.if_(0, "GT", e, lambda up=up: p.fpass(13, up))
                p.fop(e, e, "-", 0)
                p.fop(e, e, "*", 13)
                p.fop(e, 0, "+", e)
            p.fconst(12, 1e-6)
            p.fop(15, 9, "+", 12)
            p.iop(14, 11, "-", 15)                 # 1 / F15 (fascia.program _recip_body)
            for _ in range(3):
                p.fop(13, 15, "*", 14)
                p.fop(13, 3, "-", 13)
                p.fop(14, 14, "*", 13)
            p.fop(14, 8, "*", 14)
            p.fop(14, 14, "*", 14)
            p.fconst(12, 6.0)
            p.fop(14, 14, "MIN", 12)
            p.stpost(2, 14)
        p.loop_r(10, FP.BLOCK, one, one=12)


class Driven:
    """run_driven (a bowed or blown body A: every sample the modes' velocity, the force from it, then every mode). DN2-Rift goes
    through the modes twice a sample, each step by itself. Here a sample's loop over the modes forms the next sample's velocity
    sum too (the same products in the same order), and its loads and stores ride on its operations"""
    p: Any
    L: Any

    def run_driven(self) -> None:
        p, C = self.p, self.L.C
        c, bd, ci, J = self.c, self.bd, self.ci, self.J
        Kc = FP.Kc
        sides = (("fa", "EA", "c_ga", "P0", "D0"), ("fb", "EB", "c_gb", "P1", "D1"))

        def exw(which: str, n: str) -> FP.Mv:
            return FP.Mv("i", 2, FP.VOICE[which] + FP.EXC[n])

        for f, e, g, _pa, _da in sides:            # the forces' constants
            def consts(f=f, e=e, g=g):
                self.set(c(f"{f}_s"), Kc(1.5) + Kc(6.0) * (Kc(1.0) - c("c_hard")))
                self.set(c(f"{f}_g"), (Kc(4.0) * c(g)) * (Kc(0.5) + Kc(1.5) * c("c_hard")))
                self.icmp(exw(e, "kind"), "EQ", FP.TYPES.index("BLOW"), lambda: self.set(c(f"{f}_g"), Kc(0.03) * c(g)))
            self.iflag(ci(f), consts)
        p.iconst(0, 0)                             # the modes' weights: 0 none, 1 og, 2 og ramping from og_prev
        p.st(C["ramp"], 0)

        def ogw():
            p.iconst(0, 1)
            p.st(C["ramp"], 0)
            self.iflag(ci("ramp_og"), lambda: self.iflag(bd("ogokp"), lambda: (p.iconst(0, 2), p.st(C["ramp"], 0))))
        self.iflag(bd("ogok"), ogw)
        p.ldi(0, FP.BODY["n"], 0)                  # n, the modes' first record and coefficients
        p.iconst(1, 1)
        p.iop(0, 0, "MAX", 1)
        p.iconst(1, FP.NMAX)
        p.iop(0, 0, "MIN", 1)
        p.st(C["nn"], 0)
        self._mstart()
        self._first_sum()

        def j():
            p.ld(0, C["S"])                        # v = 40 sum(phi d)
            p.fconst(1, 40.0)
            p.fop(0, 0, "*", 1)
            p.st(C["vv"], 0)
            self.fz(c("tmp4"))
            for f, e, _g, pa, da in sides:
                self.iflag(ci(f), lambda f=f, e=e, pa=pa, da=da: self._force(f, lambda n: exw(e, n), pa, da))
                if f == "fa":
                    self.iflag(ci("fa"), lambda: self.set(c("tmp4"), c("tmp3")))
                else:
                    self.iflag(ci("fb"), lambda: self.iflag(ci("fa"), lambda: self.set(c("tmp4"), c("tmp4") + c("tmp3")),
                                                            lambda: self.set(c("tmp4"), c("tmp3"))))
            self.iflag(ci("hasx"), lambda: self.set(c("tmp4"), c("tmp4") + J("X")))
            p.ld(6, C["jj"])                       # r_j (the ramp's)
            p.lsh(6, 6, 2)
            p.iconst(12, self.L.A["RJ"])
            p.iop(6, 12, "+", 6)
            p.seti(1, 6)
            p.ldi(6, 0, 1)
            p.ld(5, C["tmp4"])                     # f_j
            p.ld(13, C["ramp"])
            p.iconst(12, 1)
            p.if_(13, "EQ", 12, lambda: self._modes(1), lambda: p.ifz(13, "EQ", lambda: self._modes(0), lambda: self._modes(2)),
                  kind="i")
            p.st(C["S"], 4)
            p.fpass(0, 8)
            self.st(J("OA"), 0)
        self.jloop(j, need_j=True)
        self.iset(ci("best"), self.L.A["OA"])
        self.done_body()

    def _first_sum(self) -> None:
        """S = the first sample's sum(phi d), from -0 (the later ones': _modes)"""
        p, C = self.p, self.L.C
        p.ld(10, C["u0"])
        p.ld(11, C["u1"])
        p.ld(9, C["nn"])
        p.iconst(0, FP.NEG0)

        def one():
            p.seti(3, 10)
            p.seti(1, 11)
            p.ldi(1, FP.TMODE.index("phi"), 1)
            p.ldi(2, FP.MODE["d"], 3)
            p.fop(1, 1, "*", 2)
            p.fop(0, 0, "+", 1)
            p.iconst(12, 4 * FP.MW)
            p.iop(10, 12, "+", 10)
            p.iconst(12, 4 * FP.TW)
            p.iop(11, 12, "+", 11)
        p.loop_r(9, None, one, one=12)
        p.st(C["S"], 0)

    def _force(self, f: str, exw: Any, pa: str, da: str) -> None:
        """tmp3 = exciter F's force at this sample (fascia.program run_driven's, as it is)"""
        p, C, c, J = self.p, self.L.C, self.c, self.J
        Kc, kf, E = FP.Kc, FP.kf, FP
        self.fz(c("tmp3"))

        def inside():
            def bow():
                self.set(c("tmp0"), J(da) - c("vv"))                         # dv
                self.set(c("tmp1"), E.ab(c("tmp0") * c(f"{f}_s")) + Kc(0.75))  # y
                self.set(c("tmp1"), c("tmp1") * c("tmp1"))
                self.set(c("tmp1"), E.mn(E.mx(c("tmp1") * c("tmp1"), kf("BOW_LO")), kf("BOW_HI")))
                self.set(c("tmp1"), E.mn(E.mx(Kc(0.25) * E.recip(c("tmp1")), 0.0025), 0.245))
                self.set(c("tmp3"), ((c("tmp0") * c("tmp1")) * J(pa)) * c(f"{f}_g"))

            def blow():
                self.set(c("tmp0"), J(pa) - c("vv") * Kc(0.6))               # dp
                self.set(c("tmp3"), (c("tmp0") * E.mx(0.0, Kc(1.0) - E.ab(c("tmp0")) * Kc(0.9))) * c(f"{f}_g"))
            self.icmp(exw("kind"), "EQ", FP.TYPES.index("BOW"), bow, blow)
        self.ld(0, exw("np"))
        p.ld(1, C["jj"])
        p.if_(1, "LT", 0, inside, kind="i")

    def _modes(self, og: int) -> None:
        """every mode's step with the force F5: d = ((d - m d) - k y) + b f, y = y + d; F8 = the sum of y (by its weight OG), F4
        the next sample's sum(phi d), both from -0. I3 the mode, I1 its coefficients; the next mode's y, d and m are read a step
        ahead (past the last mode: words nobody uses)"""
        p, C, P = self.p, self.L.C, self.p.par
        Y, D, OG, MW = FP.MODE["y"], FP.MODE["d"], FP.MODE["og"], FP.MW
        assert FP.TMODE == ("m", "k", "b", "phi", "ogp")
        p.ld(10, C["u0"])
        p.ld(11, C["u1"])
        p.seti(3, 10)
        p.seti(1, 11)
        p.ld(9, C["nn"])
        p.iconst(8, FP.NEG0)
        p.iconst(4, FP.NEG0)
        p.iconst(11, 4 * MW)
        p.ldi(0, Y, 3)
        p.ldi(1, D, 3)
        p.ldpost(2, 1)

        def mode():
            P(("*", 7, 2, 1), ("ld", 2, 1))                    # m d; k
            P(("-", 1, 1, 7), *([("ldk", 13, OG, 3)] if og else []))
            P(("*", 7, 2, 0), ("ld", 2, 1))                    # k y; b
            P(("-", 1, 1, 7))
            P(("*", 7, 2, 5), ("ld", 2, 1))                    # b f; phi
            P(("+", 1, 1, 7))
            p.iop(10, 10, "+", 11)
            p.seti(3, 10)                                      # (the next mode: this one is MW words back)
            P(("+", 0, 0, 1), ("ld", 3, 1))                    # y; ogp
            P(("*", 7, 2, 1), ("ld", 2, 1))                    # phi d; the next m
            P(("+", 4, 4, 7), ("stk", Y - MW, 3, 0))
            if og == 2:                                        # ogp + (og - ogp) r_j
                P(("-", 13, 13, 3))
                P(("*", 13, 13, 6))
                P(("+", 13, 3, 13))
            if og:
                P(("*", 0, 0, 13), ("stk", D - MW, 3, 1))
                P(("+", 8, 8, 0), ("ldk", 1, D, 3))
                p.ldi(0, Y, 3)
            else:
                P(("+", 8, 8, 0), ("stk", D - MW, 3, 1))
                p.ldi(0, Y, 3)
                p.ldi(1, D, 3)
        p.loop_r(9, None, mode, one=12)
