# SPDX-License-Identifier: AGPL-3.0-or-later
"""STRATA's work once a block, for strata_fast.py: RIFT's own expressions (strata.program render), in its order, without its loops."""
from __future__ import annotations

from typing import Any

from .dual import Mixed, one
from .fascia.program import Mv, ab, recip


class Words(Mixed):
    """what the knobs and the clocks give, a word each (strata.program WORDS)"""
    p: Any
    L: Any

    def row(self, table: str, bytes_: int) -> None:
        """R12 = the address of TABLE's row i0, BYTES a row"""
        p = self.p
        p.ld(0, self.L.C["i0"])
        p.iconst(12, bytes_)
        p.mul_ssi(0, 0, 12)
        p.iconst(12, self.L.tab(table))
        p.iop(12, 12, "+", 0)

    def to_float(self, d: str, word: str) -> None:
        self.p.ld(0, self.L.C[word])
        one(self.p, ("flt", 1, 0))
        self.p.st(self.L.C[d], 1)

    def material(self) -> None:
        """SCAN: the two materials and what lies between them"""
        p, C, c, q, P = self.p, self.L.C, self.c, self.q, self.program
        k, LV = P.k, P.LV
        self.set(c("pos"), q("SCAN") * k(LV.NMAT - 1))
        self.to_int("i0", c("pos"))
        p.ld(0, C["i0"])
        p.iconst(12, LV.NMAT - 2)
        p.iop(0, 0, "MIN", 12)
        p.st(C["i0"], 0)
        self.to_float("fi", "i0")
        self.set(c("fr"), c("pos") - c("fi"))
        self.row("TILT", 4)
        p.seti(0, 12)
        self.set(c("tilt"), Mv("i", 0, 0) + (Mv("i", 0, 1) - Mv("i", 0, 0)) * c("fr"))
        self.row("MAT", 4 * P.N)
        p.st(C["mrow"], 12)
        self.set(c("spread"), k(0.5) + q("SIZE") * k(1.1))

    def flowing(self) -> None:
        p, c, q, V, P = self.p, self.c, self.q, self.V, self.program
        k = P.k
        p.iconst(0, 1)
        p.st(self.L.C["moving"], 0)
        self.set(c("rate"), (P.exp2f(q("FLOW") * k(6.0)) - k(1.0)) * k(0.05))
        self.set(V("flow"), V("flow") + c("rate") * k(P.LV.BDT))
        self.cmp(V("flow"), "GE", k(4.0), lambda: self.set(V("flow"), V("flow") - k(4.0)))

    def offsets(self) -> None:
        """MRPH and FLOW: the two sets of offsets (their words from the voice's start, in bytes) and what lies between them"""
        p, C, c, V, P = self.p, self.L.C, self.c, self.V, self.program
        k = P.k
        self.set(c("mp"), self.q("MRPH") * k(3.0) + V("flow"))
        self.cmp(c("mp"), "GE", k(4.0), lambda: self.set(c("mp"), c("mp") - k(4.0)))
        self.to_int("ma", c("mp"))
        self.to_float("fi", "ma")
        self.set(c("mg"), c("mp") - c("fi"))
        p.ld(0, C["ma"])
        p.iconst(12, 1)
        p.iop(1, 12, "+", 0)
        p.iconst(12, 3)
        p.iop(1, 1, "AND", 12)
        for word, r in (("maof", 0), ("mbof", 1)):
            p.iconst(12, 4 * P.N)
            p.mul_ssi(r, r, 12)
            p.iconst(12, 4 * self.set_at)
            p.iop(r, 12, "+", r)
            p.st(C[word], r)

    def pitch_words(self) -> None:
        p, C, c, q, e, V, P = self.p, self.L.C, self.c, self.q, self.e, self.V, self.program
        k = P.k
        p.iconst(0, 0)
        p.st(C["moving"], 0)
        self.cmp(e("MRPH"), "GT", k(0.0), lambda: (p.iconst(0, 1), p.st(C["moving"], 0)))
        self.cmp(e("FLOW"), "GT", k(0.0), self.flowing)
        self.icmp(self.ci("moving"), "NE", 0, self.offsets)
        self.set(c("w"), self.bip("WARP"))

        def down() -> None:                        # (one of the two is 0: strata_loops pitch adds both)
            self.set(c("nw"), k(0.0) - c("w"))
            self.fz(c("ow"))

        def up() -> None:
            self.fz(c("nw"))
            self.set(c("ow"), k(0.12) * c("w"))
        self.cmp(c("w"), "LT", k(0.0), down, up)
        self.set(c("turb"), q("TURB") * q("TURB"))
        self.set(c("setl"), self.bip("SETL"))
        self.set(c("scat"), c("turb"))
        self.cmp(c("setl"), "LT", k(0.0),
                 lambda: self.set(c("scat"), c("turb") + (k(0.0) - c("setl")) * (k(0.6) * V("se"))),
                 lambda: self.cmp(c("setl"), "GT", k(0.0),
                                  lambda: self.set(c("scat"), c("turb") + c("setl") * (k(0.6) * (k(1.0) - V("se"))))))
        self.set(c("wsc"), k(0.06) * c("scat"))
        self.set(c("f0"), P.note_hz(c("nn") + self.bip("TUNE") * k(24.0)))
        self.set(c("shift"), self.bip("SHFT") * k(300.0))

    def level_words(self) -> None:
        c, q, e, V, P = self.c, self.q, self.e, self.V, self.program
        k = P.k
        self.set(c("vb"), ((V("vel") - k(0.5)) * self.bip("VELS")) * k(2.0))
        self.set(c("mass"), (k(2.2) - k(2.4) * q("MASS")) - c("vb"))
        self.cmp(c("mass"), "LT", k(-0.5), lambda: self.set(c("mass"), k(-0.5)))
        self.set(c("nmass"), k(0.0) - c("mass"))
        self.set(c("dens"), k(1.0) + q("DENS") * k(P.N - 1))
        self.set(c("w"), self.bip("FORM"))
        self.set(c("fo"), k(1.5) + c("w") * k(1.5))
        self.set(c("fw"), ab(c("w")) * k(0.8))
        self.set(c("fw1"), k(1.0) - c("fw"))
        self.set(c("fw2"), c("fw") * k(2.5))
        self.set(c("atk"), k(0.002) + k(3.0) * (q("BRTH") * q("BRTH")))
        self.set(c("iatk"), recip(c("atk")))
        self.set(c("sprd"), (q("SPRD") * q("SPRD")) * k(3.0))
        self.cmp(e("DETH"), "LT", k(127.0), lambda: self.set(c("t60s"), k(0.08) * P.exp2f(q("DETH") * k(8.2288))))
        self.cmp(e("EROD"), "GT", k(0.0), self.cell)

    def cell(self) -> None:
        """EROD: the threshold and this cell of time's key"""
        p, C, c, V, P = self.p, self.L.C, self.c, self.V, self.program
        k = P.k
        self.set(c("ero"), self.q("EROD"))
        self.set(c("thr"), c("ero") * k(0.85))
        self.to_int("cell", V("t") * (k(4.0) + k(60.0) * c("ero")))
        p.ld(0, C["cell"])
        p.iconst(12, 63)
        p.iop(0, 0, "AND", 12)
        p.lsh(0, 0, 2)
        p.iconst(12, self.L.tab("CELLK"))
        p.iop(0, 12, "+", 0)
        p.seti(0, 0)
        p.ldi(1, 0, 0)
        self.ld(0, self.Vi("eseed"))
        one(p, ("xor", 1, 0, 1))
        p.st(C["ckey"], 1)

    def sample_words(self) -> None:
        """the samples' constants, and which of the effects are on"""
        c, q, P = self.c, self.q, self.program
        k = P.k
        self.set(c("cohe"), ((q("COHE") * q("COHE")) * k(2.2)) * k(0.159))
        self.flag("fco", c("cohe"))
        self.set(c("ring"), q("RING"))
        self.flag("fri", c("ring"))
        self.set(c("rdry"), k(1.0) - c("ring"))
        self.set(c("rwet"), c("ring") * k(1.6))
        self.set(c("bed"), q("BED") * q("BED"))
        self.flag("fbe", c("bed"))
        self.set(c("blur"), q("BLUR") * k(0.85))
        self.flag("fbl", c("blur"))

        def blur() -> None:
            for j, m in enumerate((0.8, -0.3, 0.8, -0.5)):
                self.set(c(f"bc{j}"), c("blur") * k(m))
            self.set(c("bdry"), k(1.0) - c("blur") * k(0.6))
            self.set(c("bwet"), c("blur") * k(0.9))
        self.icmp(self.ci("fbl"), "NE", 0, blur)
        self.set(c("lev"), q("LEV") * k(0.7))
        self.set(c("drv"), q("DRV"))
        self.flag("fdr", c("drv"))

        def drive() -> None:
            self.set(c("gdr"), k(1.0) + k(8.0) * c("drv"))
            self.sat(c("sg"), c("gdr"))
            self.set(c("dnorm"), k(0.8) * recip(c("sg")))
        self.icmp(self.ci("fdr"), "NE", 0, drive)

    def clocks(self) -> None:
        c, V, P = self.c, self.V, self.program
        k, LV = P.k, P.LV
        self.set(V("t"), V("t") + k(LV.BDT))

        def settle() -> None:
            self.set(c("tau"), k(0.3) + k(2.0) * ab(c("setl")))
            self.set(V("se"), V("se") * P.t60((c("tau") * k(0.14476)) * k(LV.INV_BLOCK)))
        self.cmp(c("setl"), "NE", k(0.0), settle)
