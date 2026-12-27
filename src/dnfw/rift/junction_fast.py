# SPDX-License-Identifier: AGPL-3.0-or-later
"""JUNCTION's block written again for the same bits in fewer cycles (ours; DN2-Rift's junction.program stays as it is). Each value
comes from the same operations on the same operands in the same order (a + b as b + a and a x b as b x a at most: IEEE's are the
same bits); only where it waits differs. test_rift_junction_fast.py holds it to DN2-Rift's, words and voice.

What differs from DN2-Rift's, besides registers for words in memory:
- a branch's 15 words lie together (junction_edges.REC), not in 15 arrays of 12: they are in reach of one pointer
- a branch's code is chosen when it changes, not at every sample (junction_edges)
- a hit's words are worked out where the voice keeps them, in L1, not in `ar` (L2) first
- the 32 knobs are read when a note is struck: nothing else reads them
- the voice's words a sounding block leaves alone are not written back to L2
- 1 / ilen once a block; the loudest sample only once the voice may end (after 4,800 samples)"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..perc.dsl import imm
from . import knobs_packed as KF
from .fascia.program import Mv, ab, mn, mx, recip
from .junction import live as LV
from .junction import program as JP
from .junction_edges import REC, RECORDS, STRIDE, lit
from .organ.program import exp2f, sin_turns
from .packed import run

k = JP.k
VOICE, MET, TB, EM, NM = JP.VOICE, JP.MET, JP.TB, JP.EM, JP.NM
N, V = VOICE["n"], VOICE["v"]
SH, INJ, PV = (VOICE[a] - V for a in ("sh", "inj", "pv"))
assert (SH, INJ, PV) == (NM, 2 * NM, 3 * NM)
# where a hit's rows leave each of DN2-Rift's targets (junction.tables.TARGETS): a word of the branch's record, a node's array
EDGE_AT = {"rate": "rate", "loss": "damp", "th": "th", "tr": "tr", "jit": "jit", "drop": "drop", "pj": "pj", "hy": "tl"}
NODE_AT = {"leak": "sh", "inj": "inj", "pv": "pv"}
LIVELY = VOICE["sh"]                       # the voice's first words, the ones a block changes (its scalars and v)
COPIED = JP.VOICE_WORDS + JP.MET_COPY      # the voice's and METAL's words, one after the other in L2 and in L1
assert COPIED % 4 == 0
# the block's words in the hot scratch, by the DN2-Rift names they take the places of (free while a block renders)
WORD = {"entry": "tgt", "first": "tot", "off": "kind", "offd": "mask", "rilen": "rp", "special": "kq", "after": "amt", "fade": "qq"}


def tables_order() -> list[str]:
    from .junction import tables as T
    return list(T.TARGETS[:8])


class Faster:
    """junction.program JG's, over it"""
    p: Any
    L: Any

    # -- places ------------------------------------------------------------------------------------------------------
    def s(self, name: str) -> str:
        """a word of the hot scratch, by I5"""
        at = (self.L.C[WORD.get(name, name)] - self.L.base5) // 4
        assert -64 <= at < 64
        return f"DM({at}, I5)"

    def m(self, name: str, j: int = 0) -> str:
        return f"DM({imm(self.M(name, j).a)})"

    def _rec(self, name: str, isint: bool = False) -> Mv:
        """the branch I4 stands on (over): its word NAME"""
        return Mv("i", 4, REC[name], isint=isint)

    def _at(self, ireg: int, word: int) -> str:
        """I(ireg) = the voice's word WORD (its copy in L1)"""
        return f"I{ireg} = {imm(self.L.vl1 + 4 * word)}"

    def ar(self, tgt: str, j: int = 0) -> Mv:
        if tgt in NODE_AT:
            return Mv("i", 2, VOICE[NODE_AT[tgt]] + j)
        return Mv("i", 2, RECORDS + STRIDE * j + REC[EDGE_AT[tgt]])

    def _over(self, at: int, step: int, count: Any, body: Callable[[], None]) -> None:
        """BODY() with I4 at the voice's word AT, then STEP words on, COUNT times (a constant, or a voice's word). BODY leaves I4
        and the word cnt2 alone"""
        n = self.s("cnt2")
        run(self.p, [f"M4 = {step:#x}", self._at(4, at), f"R0 = {count:#x}" if isinstance(count, int) else f"R0 = DM({count.off}, I2)",
                     "OVER:", f"{n} = R0", body, "R0 = DM(I4, M4)", f"R0 = {n}", "R0 = R0 - 1", "IF NE JUMP OVER"])

    def over(self, body: Callable[[], None]) -> None:
        """BODY() with I4 at each of the hit's branches in turn"""
        self._over(RECORDS, STRIDE, self.Vi("E"), body)

    def nodes(self, name: str, count: Any, body: Callable[[], None]) -> None:
        self._over(VOICE[name], 1, count, body)

    # -- a block -----------------------------------------------------------------------------------------------------
    def read_knobs(self) -> None:
        """only for a note: a hit takes them, a block does not. The voice's copy in L1 is not made yet: room for the read"""
        p, L = self.p, self.L
        krec = KF.records(JP._krec())
        assert KF.room(krec) <= JP.VOICE_WORDS
        p.ld(0, L.C["trig"])
        p.ifz(0, "NE", lambda: KF.read(p, L.t_word, krec, L.A["eff"], L.vl1))

    def _copy(self, words: int) -> list[Any]:
        """WORDS words (a multiple of 4) from I4 on to I1 on"""
        return [f"R7 = {words // 4:#x}", "COPY:", "R0 = DM(I4, M6)", "R1 = DM(I4, M6)", "R2 = DM(I4, M6)", "R3 = DM(I4, M6)",
                "DM(I1, M6) = R0", "DM(I1, M6) = R1", "DM(I1, M6) = R2", "R7 = R7 - 1, DM(I1, M6) = R3", "IF NE JUMP COPY"]

    def vcopy(self, src_word: Any, dst_word: Any) -> None:
        """into L1: every word. Back: what a block changes (its scalars and v, a branch's j, cond, cc and ss, METAL's); what a hit
        changed went back before its first sample (settle)"""
        p, L = self.p, self.L
        l1 = imm(L.vl1)
        if src_word is not None:
            p.ld(12, src_word)
            run(p, ["I4 = R12", f"I1 = {l1}", *self._copy(COPIED)])
            return
        p.ld(12, dst_word)
        run(p, ["I1 = R12", f"I4 = {l1}", *self._copy(LIVELY - 2), "R0 = DM(I4, M6)", "DM(I1, M6) = R0", "R0 = DM(I4, M6)",
                "DM(I1, M6) = R0"])
        assert (LIVELY - 2) % 4 == 0 and [REC[n] - REC["j"] for n in ("cond", "cc", "ss")] == [1, 2, 3]
        there = (RECORDS + REC["j"]) * 4
        run(p, [f"R13 = {there:#x}", "R13 = R12 + R13", "I1 = R13", self._at(4, RECORDS + REC["j"]), f"M4 = {STRIDE - 3:#x}",
                f"R7 = DM({VOICE['E']}, I2)", "R7 = PASS R7", "IF EQ JUMP NONE",    # (a slot whose first note the clock left out)
                "FOUR:", "R0 = DM(I4, M6)", "R1 = DM(I4, M6)", "R2 = DM(I4, M6)", "R3 = DM(I4, M4)", "DM(I1, M6) = R0",
                "DM(I1, M6) = R1", "DM(I1, M6) = R2", "R7 = R7 - 1, DM(I1, M4) = R3", "IF NE JUMP FOUR",
                "NONE:",
                f"R13 = {4 * JP.VOICE_WORDS:#x}", "R13 = R12 + R13", "I1 = R13", self._at(4, JP.VOICE_WORDS),
                f"R7 = {JP.MET_COPY // 2:#x}",
                "METAL:", "R0 = DM(I4, M6)", "R1 = DM(I4, M6)", "DM(I1, M6) = R0", "R7 = R7 - 1, DM(I1, M6) = R1", "IF NE JUMP METAL"])
        assert JP.MET_COPY % 2 == 0

    def settle(self) -> None:
        """a hit's words: the voice back to L2 before its branches' records hold the block's own words"""
        p = self.p
        p.ld(12, self.L.C["vl2"])
        run(p, ["I1 = R12", f"I4 = {imm(self.L.vl1)}", *self._copy(COPIED)])

    def coefs(self) -> None:
        """live.Voice._coefs"""
        c, V, Vi, p = self.c, self.V, self.Vi, self.p
        run(p, ["R8 = 0x0", self._at(4, VOICE["v"]), f"R7 = DM({VOICE['N']}, I2)", "R12 = 0x0",
                "VS:", "F0 = DM(I4, M6)", "F0 = F0 * F0", "F8 = F8 + F0", "R7 = R7 - 1", "IF NE JUMP VS",
                self._at(4, RECORDS + REC["j"]), f"M4 = {STRIDE:#x}", f"R7 = DM({VOICE['E']}, I2)",
                "JS:", "F0 = DM(I4, M4)", "F0 = F0 * F0", "F8 = F8 + F0", "R7 = R7 - 1", "IF NE JUMP JS",
                f"{self.s('en')} = R8"])
        self.set(c("ratio"), k(1.0))
        self.ld(0, Vi("n"))
        self.ld(1, Vi("ilen"))
        p.if_(0, "LE", 1, lambda: self.set(V("e0"), c("en") + k(1.0e-12)),
              lambda: self.set(c("ratio"), mn(c("en") * recip(V("e0")), k(4.0))), kind="i")
        self.iset(self.M("fixc", isint=True), 1)
        r = self._rec

        def one() -> None:
            self.cmp(r("drop"), "NE", k(0.0), lambda: self.iset(self.M("fixc", isint=True), 0))
            self.set(c("tt"), (r("rate") * (k(1.0) + r("drop") * c("ratio"))) * k(LV.DT))
            self.icmp(self.M("hlf", isint=True), "NE", 0, lambda: self.set(c("tt"), c("tt") * k(2.0)))
            self.set(r("ss"), sin_turns(c("tt")))
            self.set(r("cc"), sin_turns(c("tt") + k(0.25)))
        self.over(one)

    # -- a hit -------------------------------------------------------------------------------------------------------
    def trig_derive(self) -> None:
        """live.Hit, up to its last lines (hit_derived)"""
        p, C, L = self.p, self.L.C, self.L
        c, ci = self.c, self.ci
        self.ld(0, self.e(0))
        p.trunc(0, 0)
        p.iconst(12, 4 * JP.TYPE_WORDS)
        p.mul_ssi(0, 0, 12)
        p.iconst(12, L.tables + 4 * JP.KREC_WORDS)
        p.iop(0, 12, "+", 0)
        p.st(C["tb"], 0)
        self._table()
        self.opt(4)
        p.ld(0, C["o"])
        p.st(C["pm"], 0)
        self.set(c("semis"), self.e(1) - k(64.0))
        self.icmp(ci("pm"), "NE", 1, lambda: self.set(c("semis"), c("semis") + (c("nn") - k(60.0))))
        rate = self._rec("rate")

        def harm() -> None:
            self.set(c("r0"), self.ar("rate", 0))
            self.set(c("ir0"), recip(c("r0")))

            def one() -> None:
                self.ev(rate * c("ir0") + k(0.5), 0)
                p.trunc(0, 0)
                p.iconst(1, 1)
                p.iop(0, 0, "MAX", 1)
                p.iconst(12, 0)
                p.float_(0, 0, 12)
                p.st(C["x"], 0)
                self.set(rate, c("r0") * c("x"))
            self.over(one)

        def inharm() -> None:
            self.fz(c("fi"))
            self.over(lambda: (self.set(rate, rate * exp2f(k(0.12) * c("fi"))), self.set(c("fi"), c("fi") + k(1.0))))
        self.icmp(ci("pm"), "EQ", 2, harm, lambda: self.icmp(ci("pm"), "EQ", 3, inharm))
        self.set(c("tune"), exp2f(c("semis") * k(1.0 / 12.0)))
        self.set(c("pn"), self.e(2) * k(LV.INV127) - k(LV.PCT["PNCH"]))
        self.set(c("g_inj"), exp2f(k(2.0) * c("pn")))
        self.set(self.P("ilen"), self.P("ilen") * exp2f(k(-2.0) * c("pn")))
        self.set(c("dec"), exp2f(k(3.0) * ((self.e(3) - k(64.0)) * k(1.0 / 64.0))))
        run(p, [f"F4 = {self.s('tune')}", f"F5 = {self.s('dec')}", self._at(4, RECORDS), f"M4 = {STRIDE:#x}", f"R7 = DM({VOICE['E']}, I2)",
                "SCALE:", f"F0 = DM({REC['rate']}, I4)", "F0 = F0 * F4", f"DM({REC['rate']}, I4) = F0",
                f"F0 = DM({REC['damp']}, I4)", "F0 = F0 * F5", f"DM({REC['damp']}, I4) = F0",
                "R0 = DM(I4, M4)", "R7 = R7 - 1", "IF NE JUMP SCALE",
                self._at(4, VOICE["sh"]), f"R7 = {NM:#x}",
                "LEAK:", "F0 = DM(0, I4)", "F0 = F0 * F5", "DM(I4, M6) = F0", "R7 = R7 - 1", "IF NE JUMP LEAK"])
        self.rt("j_rows", self.rows)
        self.rt("j_page4", self.page4)

    def _table(self) -> None:
        """the type's words into the voice: E, N, each branch's nodes and numbers, the nodes', the hit's five"""
        p, C, L = self.p, self.L.C, self.L
        self.opt(0)                            # TOPO
        p.ld(0, C["o"])
        p.iconst(12, 4 * JP.TOPO_W)
        p.mul_ssi(0, 0, 12)
        p.ld(12, C["tb"])
        p.iop(12, 12, "+", 0)
        p.iconst(13, 4 * TB["topo"])
        p.iop(12, 12, "+", 13)
        p.st(C["src"], 12)
        self.opt(6)                            # QUAL: NORM 0 (the first word), ECO 1 (the second)
        gain, ps = VOICE["gain"], [self.s_ps(j) for j in range(5)]
        column = ["R0 = DM(I4, M6)", "R7 = R7 - 1, DM(I1, M4) = R0"]

        def col(name: str, src: int) -> list[Any]:
            return [f"R13 = {4 * src:#x}", "R13 = R12 + R13", "I4 = R13", self._at(1, RECORDS + REC[name]), "R7 = PASS R6",
                    f"COL{name}:", *column, f"IF NE JUMP COL{name}"]

        def where(name: str, src: int) -> list[Any]:
            return [f"R13 = {4 * src:#x}", "R13 = R11 + R13", "I4 = R13", self._at(1, RECORDS + REC[name]), "R7 = PASS R6",
                    f"AT{name}:", "R0 = DM(I4, M6)", "R0 = LSHIFT R0 BY 2", "R0 = R10 + R0", "R7 = R7 - 1, DM(I1, M4) = R0",
                    f"IF NE JUMP AT{name}"]
        base = {n: TB["base"] + EM * j for j, n in enumerate(JP.BASE_ORDER)}
        dst = {"rate": "rate", "loss": "damp", "th": "th", "tr": "tr", "jit": "jit", "drop": "drop", "pj": "pj", "diode": "diode"}
        run(p, [f"R11 = DM({imm(C['src'])})", "I4 = R11", f"R1 = {self.s('o')}", "R1 = PASS R1", "R6 = DM(0, I4)", "R2 = DM(1, I4)",
                "IF NE R6 = PASS R2", f"DM({VOICE['E']}, I2) = R6", f"M4 = {STRIDE:#x}", f"R10 = {imm(L.vl1 + 4 * V)}",
                *where("a", 2), *where("b", 2 + EM),
                f"R12 = {self.s('tb')}", "I4 = R12", f"R0 = DM({TB['n']}, I4)", f"DM({VOICE['N']}, I2) = R0",
                f"R0 = DM({TB['pf']}, I4)", f"{ps[0]} = R0", f"R0 = DM({TB['sat']}, I4)", f"{ps[1]} = R0",
                f"R0 = DM({TB['ilen']}, I4)", f"{ps[2]} = R0", f"R0 = DM({TB['gain']}, I4)", f"DM({gain}, I2) = R0",
                "R0 = 0x0", f"{ps[3]} = R0", f"{ps[4]} = R0",
                *[x for n in JP.BASE_ORDER for x in col(dst[n], base[n])],
                f"R0 = {lit(0.5)}", self._at(1, RECORDS + REC["tl"]), "R7 = PASS R6",
                "HALVES:", "R7 = R7 - 1, DM(I1, M4) = R0", "IF NE JUMP HALVES",
                f"R13 = {4 * TB['node']:#x}", "R13 = R12 + R13", "I4 = R13", self._at(1, VOICE["sh"]), *self._copy(3 * NM)])

    def s_ps(self, j: int) -> str:
        return f"DM({(self.L.A['ps'] + 4 * j - self.L.base5) // 4}, I5)"

    def rows(self) -> None:
        """live._apply, row by row: k the knob, amt the row's; f by its kind; then its elements. F8 f, R4 the kind, R3 the mask"""
        L, p = self.L, self.p
        exp2: Any = lambda: self.call_at("o_exp2", 0)
        places = 0
        for j, tgt in enumerate(tables_order()):
            places |= REC[EDGE_AT[tgt]] << 4 * j
        all_, some = [], []
        for name, op in (("MUL", "F1 = F0 * F8"), ("ADD", "F1 = F0 + F8"), ("PUT", "F1 = PASS F8")):
            all_ += [f"{name}:", "R3 = PASS R3", f"IF NE JUMP {name}S",
                     f"{name}A:", "F0 = DM(0, I1)", op, "R7 = R7 - 1, DM(I1, M4) = F1", f"IF NE JUMP {name}A", "JUMP ROWEND"]
            some += [f"{name}S:", "R2 = R3 AND R9, F0 = DM(0, I1)", "R3 = LSHIFT R3 BY -1", op.replace("F1", "IF NE F0", 1),
                     "R7 = R7 - 1, DM(I1, M4) = F0", f"IF NE JUMP {name}S", "JUMP ROWEND"]
        c1 = self.s("cnt1")
        run(p, [f"R12 = {self.s('tb')}", f"R13 = {4 * TB['nrows']:#x}", "R13 = R12 + R13", "I4 = R13", "R0 = DM(I4, M6)",
                "ROW:", f"{c1} = R0",
                "R0 = DM(I4, M6)", "R0 = LSHIFT R0 BY 2", f"R12 = {imm(L.A['eff'])}", "R12 = R12 + R0", "I3 = R12", "F0 = DM(0, I3)",
                "R2 = DM(I4, M6)", "R3 = DM(I4, M6)", "R4 = DM(I4, M6)", "F5 = DM(I4, M6)",
                "R4 = PASS R4", "IF NE JUMP Q",
                f"F1 = {lit(64.0)}", "F0 = F0 - F1", f"F1 = {lit(1.0 / 64.0)}", "F0 = F0 * F1", "JUMP POWER",
                "Q:", f"F1 = {lit(LV.INV127)}", "F0 = F0 * F1", "R1 = 0x3", "COMP(R4, R1)", "IF GE JUMP LINEAR",
                f"F1 = {lit(1.0)}", "R6 = 0x1", "COMP(R4, R6)", "IF EQ JUMP LESS", f"F1 = {lit(LV.PCT['PROBE'])}",
                "LESS:", "F0 = F0 - F1",
                "POWER:", "F0 = F5 * F0", exp2, "F8 = PASS F0", "JUMP HAVE",
                "LINEAR:", "F8 = F5 * F0", "IF GT JUMP NOTQ", f"F1 = {lit(1.0)}", "F8 = F1 + F8", "JUMP HAVE",
                "NOTQ:", "R1 = 0x5", "COMP(R4, R1)", "IF NE JUMP HAVE", f"F1 = {lit(0.5)}", "F8 = F1 - F8",
                "HAVE:", "R9 = 0x1", "R1 = 0x8", "COMP(R2, R1)", "IF GE JUMP OTHERS",
                "R2 = LSHIFT R2 BY 2", "R1 = 0x0", "R1 = R1 - R2", f"R0 = {imm(places)}", "R0 = LSHIFT R0 BY R1", "R1 = 0xf",
                "R0 = R0 AND R1", "R0 = LSHIFT R0 BY 2", f"R12 = {imm(L.vl1 + 4 * RECORDS)}", "R12 = R12 + R0", "I1 = R12",
                f"M4 = {STRIDE:#x}", f"R7 = DM({VOICE['E']}, I2)", "JUMP APPLY",
                "OTHERS:", "R1 = 0xb", "COMP(R2, R1)", "IF GE JUMP SCALAR",
                "R2 = LSHIFT R2 BY 5", f"R12 = {imm(L.vl1 + 4 * VOICE['sh'] - 32 * 8)}", "R12 = R12 + R2", "I1 = R12", "M4 = 0x1",
                f"R7 = {NM:#x}",
                "APPLY:", "R1 = 0x4", "COMP(R4, R1)", "IF EQ JUMP ADD", "IF GT JUMP PUT",
                *all_, *some,
                "SCALAR:", "R2 = LSHIFT R2 BY 2", f"R12 = {imm(L.A['ps'] - 44)}", "R12 = R12 + R2", "I1 = R12", "F0 = DM(0, I1)",
                "R1 = 0x4", "COMP(R4, R1)", "F1 = F0 * F8", "IF EQ F1 = F0 + F8", "DM(0, I1) = F1",
                "ROWEND:", f"R0 = {c1}", "R0 = R0 - 1", "IF NE JUMP ROW"])
        assert 4 * NM == 32 and L.A["ps"] - 44 >= L.scratch <= L.vl1 + 4 * VOICE["sh"] - 32 * 8

    def page4(self) -> None:
        """page 4's choices: INJ, JUNC, PICK, RAIL, BEHV"""
        p, C = self.p, self.L.C
        c, ci, Vi, ar = self.c, self.ci, self.Vi, self.ar
        r = self._rec
        here = Mv("i", 4, 0)
        self.opt(1)

        def inj_pat() -> None:
            self.fz(c("tot"))
            self.nodes("inj", Vi("N"), lambda: self.set(c("tot"), c("tot") + ab(here)))
            run(p, [f"R0 = {self.s('o')}", "R0 = R0 - 1", "R0 = LSHIFT R0 BY 5", f"R12 = {self.s('tb')}", "R12 = R12 + R0",
                    f"R13 = {4 * TB['pat']:#x}", "R12 = R12 + R13", "I4 = R12", self._at(1, VOICE["inj"]), f"F4 = {self.s('tot')}",
                    f"R7 = {NM:#x}", "PAT:", "F0 = DM(I4, M6)", "F0 = F0 * F4", "R7 = R7 - 1, DM(I1, M6) = F0", "IF NE JUMP PAT"])
        p.ld(0, C["o"])
        p.ifz(0, "NE", inj_pat)
        self.setw("trans", 0)                  # JUNC
        self.opt(2)

        def put(name: str, x: float) -> None:
            self.over(lambda: self.set(r(name), k(x)))

        def mixed() -> None:
            self.setw("ix", 0)
            self.over(lambda: (p.ld(0, C["ix"]), p.iconst(1, 1), p.iop(1, 0, "AND", 1), self.st(r("diode"), 1), p.inc(0),
                               p.st(C["ix"], 0)))
        self.icmp(ci("o"), "EQ", 1, lambda: (self.over(lambda: self.iset(r("diode", True), 1)), put("tl", 0.9)),
                  lambda: self.icmp(ci("o"), "EQ", 2, lambda: self.setw("trans", 1), lambda: self.icmp(
                      ci("o"), "EQ", 3, lambda: put("tl", 0.2), lambda: self.icmp(ci("o"), "EQ", 4, mixed))))
        p.ld(0, C["trans"])
        self.st(Vi("trans"), 0)
        self.opt(3)
        p.ld(0, C["o"])
        p.ifz(0, "NE", self._pick)
        self.opt(5)                            # RAIL
        self.icmp(ci("o"), "EQ", 1, lambda: self.set(self.P("sat"), self.P("sat") * k(3.0)),
                  lambda: self.icmp(ci("o"), "EQ", 2, lambda: self.over(lambda: self.set(r("drop"), r("drop") * k(2.0)))))
        self.opt(7)                            # BEHV

        def coll() -> None:
            for j in range(1, NM, 2):
                self.set(ar("inj", j), k(0.0) - ar("inj", j))
        self.icmp(ci("o"), "EQ", 1, lambda: self.over(lambda: (
            self.set(r("tr"), r("tr") * k(0.25)), self.set(r("damp"), r("damp") * k(1.5)))), lambda: self.icmp(
                ci("o"), "EQ", 2, lambda: self.over(lambda: (
                    self.set(r("tr"), r("tr") * k(2.0)), self.set(r("jit"), r("jit") + k(0.5)))), lambda: self.icmp(
                        ci("o"), "EQ", 3, coll, lambda: self.icmp(ci("o"), "EQ", 4, lambda: put("tl", 0.05)))))

    def _pick(self) -> None:
        """page 4's PICK (not AUTO)"""
        p, C = self.p, self.L.C
        c, ci, Vi, ar = self.c, self.ci, self.Vi, self.ar
        here, r = Mv("i", 4, 0), self._rec
        self.fz(c("sv"))
        self.nodes("pv", Vi("N"), lambda: self.set(c("sv"), c("sv") + ab(here)))
        self.over(lambda: self.set(c("sv"), c("sv") + ab(r("pj"))))
        self.set(c("amt"), c("sv") + k(0.05))
        self.nodes("pv", NM, lambda: self.fz(here))
        self.over(lambda: self.fz(r("pj")))

        def index(count: str, half: bool, step: int, at: int) -> None:
            """I4 = the voice's word AT + STEP x (its word COUNT, halved or less one)"""
            self.ld(0, Vi(count))
            if half:
                p.lsh(0, 0, -1)
            else:
                p.e("R0 = R0 - 1;")
                if p.run:
                    p.setR(0, p.r[0] - 1)
            p.iconst(12, 4 * step)
            p.mul_ssi(0, 0, 12)
            p.iconst(12, self.L.vl1 + 4 * at)
            p.iop(12, 12, "+", 0)
            p.seti(4, 12)

        def diff() -> None:
            self.set(ar("pv", 0), c("amt") * k(0.5))
            index("N", True, 1, VOICE["pv"])
            self.set(here, k(0.0) - c("amt") * k(0.5))

        def edge() -> None:
            index("E", False, STRIDE, RECORDS)
            self.set(r("pj"), c("amt"))

        def bus() -> None:
            self.ld(0, Vi("N"))
            p.iconst(12, 0)
            p.float_(0, 0, 12)
            p.st(C["x"], 0)
            self.set(c("y"), c("amt") * recip(c("x")))
            self.nodes("pv", Vi("N"), lambda: self.set(here, c("y")))
        self.icmp(ci("o"), "EQ", 1, lambda: self.set(ar("pv", 0), c("amt")), lambda: self.icmp(
            ci("o"), "EQ", 2, lambda: self.set(ar("pj", 0), c("amt")), lambda: self.icmp(
                ci("o"), "EQ", 3, diff, lambda: self.icmp(
                    ci("o"), "EQ", 4, lambda: (self.set(self.P("pf"), self.P("pf") + k(4.0) * c("amt")),
                                               self.set(ar("pv", 0), c("amt") * k(0.25))),
                    lambda: self.icmp(ci("o"), "EQ", 5, edge, bus)))))

    def hit_derived(self) -> None:
        """live.Hit's last lines, each word where it stays"""
        p, C = self.p, self.L.C
        c, V, Vi, M = self.c, self.V, self.Vi, self.M
        self.ld(0, self.e(0))
        p.trunc(0, 0)
        self.st(M("ti", isint=True), 0)
        p.iconst(2, 0)
        for ty in LV.HALF_TYPES:
            p.iconst(1, JP.TYPES.index(ty))
            p.if_(0, "EQ", 1, lambda: p.iconst(2, 1), kind="i")
        self.st(M("hlf", isint=True), 2)

        def halved(body: Callable[[], Any]) -> None:
            self.icmp(M("hlf", isint=True), "NE", 0, body)
        r = self._rec

        def edge() -> None:
            self.set(r("damp"), JP.decay(r("damp")))
            self.set(r("th"), mx(r("th"), k(0.0)))
            self.set(r("tl"), r("th") * r("tl"))
            self.set(r("tr"), mn(mx(r("tr"), k(0.0)), k(0.5)))
            halved(lambda: (self.set(r("damp"), r("damp") * r("damp")), self.set(r("tr"), (k(2.0) - r("tr")) * r("tr"))))
        self.over(edge)
        sh, inj = Mv("i", 4, 0), Mv("i", 4, INJ - SH)

        def node() -> None:
            self.set(sh, JP.decay(sh))
            halved(lambda: self.set(sh, sh * sh))
            self.set(inj, (inj * c("g_inj")) * c("vv"))
        self.nodes("sh", Vi("N"), node)
        il = self.P("ilen")

        def mid() -> None:
            self.ld(0, il)
            p.trunc(0, 0)
        self.cmp(il, "LT", k(2.0), lambda: p.iconst(0, 2), lambda: self.cmp(il, "GT", k(480.0), lambda: p.iconst(0, 480), mid))
        self.st(Vi("ilen"), 0)
        p.iconst(12, 0)
        p.float_(0, 0, 12)
        p.st(C["y"], 0)
        self.set(V("w_inj"), k(2.0) * recip(c("y")))
        halved(lambda: self.set(V("w_inj"), V("w_inj") * k(2.0)))
        self.set(V("pf"), self.P("pf"))
        self.set(V("sat"), mx(self.P("sat"), k(0.25)))
        self.set(V("n_sat"), recip(V("sat")))

    def hit_state(self) -> None:
        """Voice.trig: MEM keeps a share of the last charge, BIAS, the state from zero (every trig, cached or not)"""
        p, V, Vi = self.p, self.V, self.Vi
        j = RECORDS + REC["j"]

        def kept(tag: str, at: int, step: int, count: int, room: int) -> list[Any]:
            """COUNT's words x keep, the rest of the ROOM 0"""
            return [self._at(4, at), f"M4 = {step:#x}", f"R7 = DM({count}, I2)", f"R6 = {room:#x}", "R6 = R6 - R7",
                    f"{tag}K:", "F0 = DM(0, I4)", "F0 = F0 * F4", "DM(I4, M4) = F0", "R7 = R7 - 1", f"IF NE JUMP {tag}K",
                    "R6 = PASS R6", f"IF EQ JUMP {tag}E",
                    f"{tag}Z:", "DM(I4, M4) = R5", "R6 = R6 - 1", f"IF NE JUMP {tag}Z", f"{tag}E:"]
        run(p, [f"F4 = {self.s_ps(4)}", "R5 = 0x0", *kept("V", VOICE["v"], 1, VOICE["N"], NM), *kept("J", j, STRIDE, VOICE["E"], EM),
                self._at(4, j + 1), f"M4 = {STRIDE - 2:#x}", f"R0 = {lit(1.0)}", f"R7 = {EM:#x}",
                "REST:", "DM(I4, M6) = R5", "DM(I4, M6) = R0", "DM(I4, M4) = R5", "R7 = R7 - 1", "IF NE JUMP REST"])
        assert (REC["cond"], REC["cc"], REC["ss"]) == (REC["j"] + 1, REC["j"] + 2, REC["j"] + 3)
        self.cmp(self.P("bias"), "NE", k(0.0), lambda: self.set(V("v", 0), V("v", 0) + self.P("bias")))
        self.iset(V("on"), 1)
        self.iset(Vi("n"), 0)
        self.iset(self.M("fixc", isint=True), 0)
        self.fz(V("e0"))

    # -- a block's 32 samples ----------------------------------------------------------------------------------------
    def render(self) -> None:
        from .junction_render import render
        render(self)
