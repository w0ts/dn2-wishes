# SPDX-License-Identifier: AGPL-3.0-or-later
"""SILT's SKIN and FLUID, N samples at a time (ours; silt_fast.py says how): their line with its all-passes, and FLUID's drips and
bubbles. A drip draws numbers only when it falls, so those samples go one by one."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import silt_graphs as SG
from .fastlib import NEG0
from .silt import live as LV
from .silt import program as SP

N = SG.N
VO = SP.VOICE
BUBBLES = 4
BUB_ON = 1e-4                                          # a bubble sounds over it


class Strips:
    p: Any
    L: Any
    WD: dict[str, int]

    # -- SKIN and FLUID ---------------------------------------------------------------------------------------------------
    def _strip(self, skin: bool) -> None:
        p, C, WD = self.p, self.L.C, self.WD
        kind = "skin" if skin else "fluid"

        def load() -> None:                            # R4 the write place, R6 the read one, R7 the poked one, R9 the line
            p.ld(4, WD["wb"])
            p.ld(2, C["db"])
            self._behind(6, 4, 2, LV.NBR)
            p.ipass(7, 4)
            if skin:
                p.ld(2, WD["skd"])
                self._behind(7, 4, 2, LV.NBR)
            p.ld(9, C["lnb"])

        def point() -> None:
            self._word_at(1, 6, 9)
            self._word_at(2, 4, 9)
            if skin:
                self._word_at(4, 7, 9)

        def arrays() -> None:
            p.ld(9, C["kk"])
            p.iconst(12, self.w1)
            p.iop(12, 9, "+", 12)
            p.seti(0, 12)

        def straight() -> None:
            point()
            self._stepped(kind + "1", (1, 2, 4) if skin else (1, 2), self.w1)
            self._on("wb", N)

        def each() -> None:                            # the line ends within these
            def one() -> None:
                load()
                point()
                arrays()
                self._run(f"{kind}1")
                self._on("wb", 1)
            self._each(one)
        self._at(3, self.wm)
        load()
        p.iop(1, 4, "MAX", 6)
        p.iop(1, 1, "MAX", 7)
        p.iconst(12, LV.NBR - N)
        p.if_(1, "LE", 12, straight, each, kind="i")

        self._at(0, self.cl)
        self._at(1, self.w1)
        self._at(2, self.w2)
        ens = self._o("swarm")
        if skin:
            self._at(3, self._noise_word("hp"))
            self.icmp(ens, "EQ", 1, lambda: self._run("swarm"))
        else:
            self.icmp(ens, "EQ", 1, lambda: self._stepped("mist1", (1, 2)), lambda: self._stepped("mist0", (1, 2)))

    # -- FLUID's drips and bubbles ---------------------------------------------------------------------------------------
    def _drips(self) -> None:
        """the drips of these samples (their place in P2: 0.15 of its level), and the bubbles they make, into GS"""
        p, WD = self.p, self.WD
        self._same(self.w1 + 4 * SG.W1["gs"], N, 0)
        p.iconst(0, 0)
        self._keep("done", 0)

        def test() -> None:
            self._unit(0)
            p.ld(2, WD["aval"])                         # u < (drate (1 + 4 aval)) / 48000
            p.fconst(3, 4.0)
            p.fop(2, 2, "*", 3)
            p.fconst(3, 1.0)
            p.fop(2, 3, "+", 2)
            p.ld(3, self._noise_word("h1"))
            p.fop(2, 3, "*", 2)
            p.fconst(3, 1.0 / 48000.0)
            p.fop(2, 2, "*", 3)
            p.if_(0, "LT", 2, self._drip)

        def one() -> None:
            self.icmp(self._o("gated"), "NE", 0, lambda: (p.iconst(1, NEG0), test()), lambda: p.iconst(1, NEG0))
            p.ld(2, WD["aval"])
            p.ld(3, self._noise_word("h2"))
            p.fop(2, 2, "*", 3)
            self._keep("aval", 2)
        self._second(one)
        p.iconst(0, N)
        self._keep("upto", 0)
        self.rt("s_bubs", self._bubbles_one)

    def _drip(self) -> None:
        """a drip (silt.program s_fluid's), with the vendored draws on the voice's own word; F1 = what the line gets"""
        p, C, WD, V, c, k = self.p, self.L.C, self.WD, self.V, self.c, SP.k

        def back_to(i: int, at: int, less: int) -> None:       # (this sample: LESS, less what the loop has to go)
            p.iconst(9, less)
            p.ld(8, C["cnt2"])
            p.iop(9, 9, "-", 8)
            p.lsh(9, 9, 2)
            p.iconst(12, at)
            p.iop(12, 9, "+", 12)
            p.seti(i, 12)
        p.ld(9, WD["vb"])
        p.seti(2, 9)
        p.sti(VO["rs2"], 2, 8)
        p.iconst(9, N)
        p.ld(8, C["cnt2"])
        p.iop(9, 9, "-", 8)
        self._keep("upto", 9)
        self.rt("s_bubs", self._bubbles_one)
        p.ld(0, WD["upto"])
        self._keep("done", 0)
        p.ld(9, WD["vb"])
        p.seti(2, 9)
        self.ev(SP.u2() * k(3.999), 0)
        p.trunc(0, 0)
        self._keep("bj", 0)
        self.set(c("uu"), SP.u2())
        self.powf("pw", c("uu"), k(0.5) + c("pos") * k(1.5))
        self.ev(c("pw") * (k(1.0) + c("part") * k(6.0)), 0)
        p.trunc(0, 0)
        p.inc(0)
        p.iconst(12, 0)
        p.float_(0, 0, 12)
        p.st(C["khf"], 0)
        self.set(c("bf"), (c("fl_f") * c("khf")) * (k(1.0) + k(0.004) * SP.bi2()))
        self.set(c("ba"), ((k(0.3) + k(0.7) * SP.u2()) * (k(0.3) + c("press"))) * k(0.5))
        self._bubble_at(3, "bj")
        for name, word in ((0, "bf"), (1, "ba")):
            p.ld(0, C[word])
            p.sti(4 * name, 3, 0)
        p.fconst(0, 0.0)
        p.sti(12, 3, 0)
        self.set(self._o("aval"), SP.mn(k(1.5), self._o("aval") + c("cohe") * k(0.5)))
        self.set(self._o("drip"), c("ba") * k(0.15))
        self.ld(8, V("rs2"))
        self._keep("bk", 8)
        back_to(1, self.w1 + 4 * SG.W1["p2"], N)
        back_to(2, self.w1 + 4 * SG.W1["bow"], N)
        back_to(4, self.w2 + 4 * SG.W2["nz"], N)
        p.ldpost(5, 2)
        p.ldpost(4, 4)
        p.ld(8, WD["bk"])
        p.ld(1, WD["drip"])

    def _bubble_at(self, i: int, word: str) -> None:
        """I = the bubble's words in the voice: f, a, p, r, four apart"""
        assert [VO[n] - VO["bub_f"] for n in ("bub_a", "bub_p", "bub_r")] == [4, 8, 12]
        p = self.p
        p.ld(9, self.WD[word])
        p.lsh(9, 9, 2)
        p.ld(12, self.WD["vb"])
        p.iop(9, 9, "+", 12)
        p.iconst(12, 4 * VO["bub_f"])
        p.iop(9, 9, "+", 12)
        p.seti(i, 9)

    def _bubbles_one(self) -> None:
        """the four bubbles from sample `done` to `upto`, one sample at a time"""
        for b in range(BUBBLES):
            self.p.iconst(0, b)
            self._keep("bj", 0)
            self.rt("s_bub", self._bubble_one)

    def _bubble_one(self) -> None:
        """bubble `bj` from sample `done` to `upto`"""
        p, WD = self.p, self.WD

        def sample() -> None:
            self._bubble_at(1, "bj")
            p.ldi(0, 4, 1)
            p.fconst(1, BUB_ON)

            def on() -> None:
                p.ld(9, self.L.C["kk"])
                p.iconst(12, self.w1)
                p.iop(9, 9, "+", 12)
                p.seti(0, 9)
                self._at(2, self.hs)
                self._run("bub1")
            p.if_(0, "GT", 1, on)
            p.ld(9, self.L.C["kk"])
            p.iconst(12, 4)
            p.iop(9, 9, "+", 12)
            p.st(self.L.C["kk"], 9)
        p.ld(9, WD["done"])
        p.lsh(8, 9, 2)
        p.st(self.L.C["kk"], 8)
        p.ld(8, WD["upto"])
        p.iop(8, 8, "-", 9)

        def sounds() -> None:
            p.st(WD["bk"], 8)
            self._bubble_at(1, "bj")
            p.ldi(0, 4, 1)
            p.fconst(1, BUB_ON)
            p.if_(0, "GT", 1, lambda: self._down(WD["bk"], sample))
        p.ifz(8, "GT", sounds)

    def _down(self, counter: int, body: Callable[[], None]) -> None:
        """BODY as often as the word COUNTER (over 0) says (fascia.program ivloop)"""
        p = self.p
        top = p.label("down")
        p.place(top)
        while True:
            body()
            p.ld(0, counter)
            p.iconst(12, 1)
            p.iop(0, 0, "-", 12)
            p.st(counter, 0)
            if not p.run:
                return p.jump("NE", top)
            if p.r[0] == 0:
                return None
