# SPDX-License-Identifier: AGPL-3.0-or-later
"""LIGATURE's blocks in packed code (ligature.program's k_*), for dnfw.rift.ligature_fast: each a text that starts at its label
and ends with a jump to NEXT. Values as DN2-Rift's; what differs: an input is read where its source left it, times its amount
there, and a block's state stays in registers for its 32 samples.

At a kernel's label the scratch holds x1, x2 (its settings), ka, kb (its inputs' amounts), pa, pb (their addresses), ac, bc (are
they connected), ybuf (its samples), bwp (its words). In a loop: I0 the constants (ligature_maths), I1 input A, I4 input B, I2 the
output, I3 the block's words, R7 the samples left. (I0 and I3 are never post-modified.)"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..perc.dsl import imm
from . import ligature_maths as M
from .fascia.program import fi, recip
from .junction_edges import SEED, newton
from .ligature import live as LV
from .ligature import program as LP
from .ligature_maths import K, lit
from .organ.program import exp2f

k = LP.k
NEXT = "JUMP NEXT"
Text = list[Any]


def w(name: str) -> str:
    """a word of the block's own (ligature.program BW)"""
    return f"DM({LP.BOFF[name]}, I3)"


class Kernels:
    """over ligature.program LG: s(name) a word of the scratch by I5"""
    s: Callable[[str], str]
    c: Any
    set: Any

    def head(self, *regs: str) -> Text:
        """the pointers, then REGS: "F4 = ka" (a scratch word), "F8 = .ph" (the block's), "F13 = #one" (a constant)"""
        s = self.s
        out = [f"I0 = {imm(self.pool_at())}", f"I1 = {s('pa')}", f"I4 = {s('pb')}", f"I2 = {s('ybuf')}", f"I3 = {s('bwp')}"]
        for r in regs:
            d, v = r.split(" = ")
            out.append(f"{d} = " + (w(v[1:]) if v[0] == "." else K(v[1:]) if v[0] == "#" else s(v)))
        return [*out, f"R7 = {LP.BLOCK:#x}"]

    def pool_at(self) -> int:
        raise NotImplementedError

    def row(self, name: str) -> int:
        """the address of 32 words of L1: ain, bin (room for a constant's 32 samples), tg (TRIG's), nz (the noise)"""
        raise NotImplementedError

    def by_inputs(self, tag: str) -> Text:
        """to TAG B when B is connected, TAG A when only A is, else on"""
        return [f"R0 = {self.s('bc')}", "R0 = PASS R0", f"R0 = {self.s('ac')}", f"IF NE JUMP {tag}B", "R0 = PASS R0",
                f"IF NE JUMP {tag}A"]

    @staticmethod
    def put(reg: str, loop: str) -> Text:
        return [f"R7 = R7 - 1, DM(I2, M6) = {reg}", f"IF NE JUMP {loop}"]

    # -- oscillators -------------------------------------------------------------------------------------------------
    def phase(self) -> Text:
        """k_phase. F8 ph, F13 1.0, F6 c1, F4 ka, F5 8.0, F3 kb, F2 the last B"""
        def setup() -> None:
            c = self.c
            self.wn("d", c("x1"), 16)
            self.tlook("tmp0", "d", "RATIO")
            self.set(c("c1"), ((c("hz") * c("tmp0")) * exp2f(((c("x2") * k(127.0 / 64.0)) - k(1.0)) * k(1.0 / 12.0))) * k(LV.DT))
        one, rare1 = M.wrap("P1", 8, 9, 10, 13, below=False)
        two, rare2 = M.wrap("P2", 8, 9, 10, 13)
        three, rare3 = M.wrap("P3", 8, 9, 10, 13)
        inc = ["F0 = F0 * F4", "F0 = F0 * F5", "F0 = F13 + F0", "F12 = F6 * F0, F0 = DM(I1, M6)", "F8 = F8 + F12"]
        out = ["F9 = F8 + F8", "F9 = F9 - F13"]
        end = [f"{w('ph')} = F8", NEXT]
        return ["PHASE:", setup, *self.head("F8 = .ph", "F13 = #one", "F6 = c1", "F4 = ka", "F5 = #eight"),
                *self.by_inputs("PHASE"),
                "PHASE0:", "F8 = F8 + F6", *one, *out, *self.put("F9", "PHASE0"), *end, *rare1,
                "PHASEA:", "F0 = DM(I1, M6)", "PHASEL:", *inc, *two, *out, *self.put("F9", "PHASEL"), *end, *rare2,
                "PHASEB:", f"F3 = {self.s('kb')}", f"F2 = {w('prevb')}", "F0 = DM(I1, M6)", "PHASEM:", *inc, *three,
                *self.sync("PH", "F8"), *out, *self.put("F9", "PHASEM"), f"{w('prevb')} = F2", *end, *rare3]

    @staticmethod
    def sync(tag: str, ph: str) -> Text:
        """B rising through 0 starts the phase again. F3 kb, F2 the last B; F1"""
        return ["F1 = DM(I4, M6)", "F1 = F1 * F3", "F1 = PASS F1", f"IF LE JUMP SY{tag}", "F2 = PASS F2", f"IF GT JUMP SY{tag}",
                f"{ph.replace('F', 'R')} = 0x0", f"SY{tag}:", "F2 = PASS F1"]

    def wave(self) -> Text:
        """k_wave. F8 ph, F9 pp, F13 1.0, F4 ka, F3 kb, F5 0.5, F6 inc, F2 kw; R11 which inputs (-1 A alone, 0 none, 1 the rest);
        the shape's code at I12"""
        c, s = self.c, self.s

        def setup() -> None:
            p = self.p
            self.set(c("kw"), k(0.5) + ((c("x2") * k(127.0 / 64.0)) - k(1.0)) * k(0.5))
            self.clamp(c("kw"), 0.03, 0.97)
            self.set(c("rk"), k(0.5) * recip(c("kw")))
            self.set(c("rk1"), k(0.5) * recip(k(1.0) - c("kw")))
            self.set(c("s3"), c("x1") * k(3.0))
            self.ev(c("s3"), 0)
            p.trunc(0, 0)
            p.iconst(12, 2)
            p.iop(0, 0, "MIN", 12)
            p.st(self.L.C["seg"], 0)
            self.set(c("fr"), c("s3") - fi(self.ci("seg")))
            self.set(c("inc"), c("hz") * k(LV.DT))
        own, rare1 = M.wrap("W1", 8, 10, 12, 13, below=False)
        pm, rare2 = M.wrap("W2", 9, 10, 12, 13)
        ad, rare3 = M.wrap("W3", 9, 10, 12, 13)
        return ["WAVE:", setup, *self.head("F8 = .ph", "F13 = #one", "F6 = inc", "F4 = ka", "F5 = #half", "F3 = kb", "F2 = kw"),
                "R0 = 0x0", "R1 = 0x1", "R12 = -0x1", f"R11 = {s('ac')}", "R11 = PASS R11", "IF NE R11 = PASS R12",
                f"R10 = {s('bc')}", "R10 = PASS R10", "IF NE R11 = PASS R1",
                *self.shape_entry(),
                "WAVEL:", "R11 = PASS R11", "F0 = DM(I1, M6)", "IF LT JUMP WAVEA", "IF GT JUMP WAVEB",
                "F8 = F8 + F6", *own, "F9 = PASS F8", "WAVEP:", "COMP(F9, F2)", "IF GE JUMP WAVEH", f"F10 = {s('rk')}",
                "F9 = F9 * F10", "JUMP (M14, I12)",
                "WAVEH:", "F9 = F9 - F2", f"F10 = {s('rk1')}", "F9 = F9 * F10", "F9 = F5 + F9", "JUMP (M14, I12)",
                *self.shapes(),
                "WAVEX:", f"{w('ph')} = F8", NEXT,
                "WAVEA:", "F0 = F0 * F4", "F0 = F0 * F5", "F9 = F0 + F5", *pm, "JUMP WAVEP",
                "WAVEB:", f"R10 = {s('ac')}", "R10 = PASS R10", "IF NE JUMP WAVEC", "F8 = F8 + F6", "F10 = F8 - F13",
                "IF GE JUMP WAVED", "WAVEE:", "F9 = PASS F8", "JUMP WAVEF",
                "WAVEC:", "F0 = F0 * F4", "F0 = F0 * F5", "F9 = F0 + F5",
                "WAVEF:", "F1 = DM(I4, M6)", "F1 = F1 * F3", "F1 = F1 * F5", "F9 = F9 + F1", *ad, "JUMP WAVEP",
                "WAVED:", "F8 = PASS F10", "F10 = F8 - F13", "IF LT JUMP WAVEE", *M.floor_sub(8, 10, 12, 13), "JUMP WAVEE",
                *rare1, *rare2, *rare3]

    def shape_entry(self) -> Text:
        """I12 = the code of the block's shape: SEG, and the next one blended in when FR is over 0"""
        s = self.s
        out: Text = [f"R1 = {s('seg')}", "R10 = 0x1", f"F12 = {s('fr')}", "COMP(R1, R10)", "IF LT JUMP WS0", "IF EQ JUMP WS1",
                     "R9 = &WSAWB", "R10 = &WSAW", "JUMP WSF", "WS0:", "R9 = &WSINB", "R10 = &WSIN", "JUMP WSF",
                     "WS1:", "R9 = &WTRIB", "R10 = &WTRI", "WSF:", "F12 = PASS F12", "IF LE R9 = PASS R10", f"{s('tmp1')} = R9",
                     f"I12 = {s('tmp1')}"]
        return out

    def shapes(self) -> Text:
        """live.shape_k of F9, and the blend v + (v2 - v) fr; each on to the next sample. F0, F1, F10, F12, F14, F15"""
        s = self.s
        sine = ["F15 = PASS F9", f"{s('tmp0')} = F13", *M.sint_unit(), "F0 = PASS F15", f"F13 = {s('tmp0')}"]

        def tri(d: int) -> Text:
            return [f"F10 = {K('four')}", f"F{d} = F9 * F10, F12 = {K('q')}", f"COMP(F9, F12), F14 = {K('two')}",
                    f"IF LT JUMP TRI{d}", f"F14 = F14 - F{d}", f"R12 = {lit(0.75)}", f"F{d} = F{d} - F10", "COMP(F9, F12)",
                    f"IF LT F{d} = PASS F14", f"TRI{d}:"]

        def saw(d: int) -> Text:
            return [f"F{d} = F9 + F9", f"F{d} = F{d} - F13"]
        pulse = [f"R1 = {lit(-1.0)}", "COMP(F9, F5)", "IF LT F1 = PASS F13"]
        blend = ["F1 = F1 - F0", f"F12 = {s('fr')}", "F1 = F1 * F12", "F0 = F0 + F1"]
        go = [*self.put("F0", "WAVEL"), "JUMP WAVEX"]
        return ["WSINB:", *sine, *tri(1), *blend, *go, "WSIN:", *sine, *go,
                "WTRIB:", *tri(0), *saw(1), *blend, *go, "WTRI:", *[x.replace("TRI0", "TRIS") for x in tri(0)], *go,
                "WSAWB:", *saw(0), *pulse, *blend, *go, "WSAW:", *saw(0), *go]

    def cycle(self) -> Text:
        """k_cycle. F8 ph, F13 1.0, F6 rk1, F5 kw, F11 rk, R9 the step; F4 ka, F3 kb, F2 the last B"""
        def setup() -> None:
            c = self.c
            self.set(c("c1"), (k(0.02) * exp2f(c("x1") * k(17.0))) * k(LV.DT))
            self.set(c("kw"), c("x2"))
            self.clamp(c("kw"), 0.01, 0.99)
            self.set(c("rk"), recip(c("kw")))
            self.set(c("rk1"), recip(k(1.0) - c("kw")))
        s = self.s
        one, rare1 = M.wrap("C1", 8, 10, 12, 13, below=False)
        two, rare2 = M.wrap("C2", 8, 10, 12, 13, below=False)
        ramp = ["F10 = F13 - F8", "F10 = F10 * F6", "COMP(F8, F5)", "IF LT F10 = F8 * F11", "F10 = F10 + F10", "F10 = F10 - F13"]
        step = [f"F12 = {K('five')}", "F0 = F0 * F4", "F15 = F0 * F12", *M.exp2("CY"), "F15 = F9 * F15", f"F13 = {K('one')}"]
        return ["CYCLE:", setup, *self.head("F8 = .ph", "F13 = #one", "F6 = rk1", "F5 = kw", "F11 = rk", "F9 = c1", "F4 = ka",
                                            "F3 = kb", "F2 = .prevb"),
                *self.by_inputs("CYCLE"),
                "CYCLE0:", "F8 = F8 + F9", *one, *ramp, *self.put("F10", "CYCLE0"), f"{w('ph')} = F8", NEXT, *rare1,
                "CYCLEB:", "CYCLEA:", "F0 = DM(I1, M6)", "F15 = PASS F9", f"R0 = {s('ac')}", "R0 = PASS R0", "IF EQ JUMP CYCLES",
                "F0 = DM(-1, I1)", *step, "CYCLES:", "F8 = F8 + F15", *two, f"R0 = {s('bc')}", "R0 = PASS R0", "IF EQ JUMP CYCLEN",
                *self.sync("CY", "F8"), "CYCLEN:", *ramp, *self.put("F10", "CYCLEA"), f"R0 = {s('bc')}", "R0 = PASS R0",
                "IF EQ JUMP CYCLEE", f"{w('prevb')} = F2", "CYCLEE:", f"{w('ph')} = F8", NEXT, *rare2, *M.exp2_rare("CY")]

    # -- envelopes ---------------------------------------------------------------------------------------------------
    def times(self) -> None:
        """kr, kf: a sample's share of the way up and down, at most 1 (they are over 0: live.clampf's lower end never met)"""
        c = self.c
        for d, x in (("kr", "x1"), ("kf", "x2")):
            self.wk(d, self.wtime(c(x)))

    def slope(self) -> Text:
        """k_slope, SLOPE. F8 y, R5 st, F13 1.0, F14 1.25, F6 kr, F11 kf, F9 the gate, F10 0.5"""
        s = self.s
        att = ["F0 = F14 - F8", "F0 = F0 * F6", "F8 = F8 + F0", "F0 = F8 - F13"]
        fall = ["F0 = F8 * F11", "F8 = F8 - F0"]
        # A not connected: the gate for the whole block, so the state changes at its start and at the top only
        own = [f"F9 = DM({LP.VOICE['gate']}, I2)", f"R1 = DM({LP.VOICE['trig']}, I2)", f"I2 = {s('ybuf')}", "COMP(F9, F10)",
               "IF LE JUMP SLOPET", "COMP(F2, F10)", "IF LE R5 = PASS R12", "SLOPET:", "R1 = PASS R1", "IF NE R5 = PASS R12",
               f"{w('prev')} = F9", "COMP(R5, R12)", "IF EQ JUMP SLOPEU", "IF LT JUMP SLOPED", "SLOPEV:", "COMP(F9, F10)",
               "IF LE JUMP SLOPED",
               "SLOPEH:", *self.put("F8", "SLOPEH"), "R5 = 0x2", "JUMP SLOPEE",
               "SLOPED:", "R5 = 0x0", "SLOPEF:", *fall, *self.put("F8", "SLOPEF"), "JUMP SLOPEE",
               "SLOPEU:", *att, "IF GE JUMP SLOPEP", *self.put("F8", "SLOPEU"), "JUMP SLOPEE",
               "SLOPEP:", "F8 = PASS F13", "R5 = 0x2", "R7 = R7 - 1, DM(I2, M6) = F8", "IF NE JUMP SLOPEV"]
        by_a = ["SLOPEA:", f"F4 = {s('ka')}", "SLOPEL:", f"R0 = {s('bc')}", "R0 = PASS R0", "IF NE JUMP SLOPEM", "SLOPEG:",
                "F9 = DM(I1, M6)", "F9 = F9 * F4", "COMP(F9, F10)", "IF LE JUMP SLOPEN",
                "COMP(F2, F10)", "IF LE R5 = PASS R12", "SLOPEN:", "F2 = PASS F9", "COMP(R5, R12)", "IF LT JUMP SLOPE0",
                "IF GT JUMP SLOPE2", *att, "IF GE JUMP SLOPE1", *self.put("F8", "SLOPEL"), "JUMP SLOPEZ",
                "SLOPE1:", "F8 = PASS F13", "R5 = 0x2", "SLOPES:", *self.put("F8", "SLOPEL"), "JUMP SLOPEZ",
                "SLOPE2:", "COMP(F9, F10)", "IF GT JUMP SLOPES", "R5 = 0x0", "SLOPE0:", *fall, *self.put("F8", "SLOPEL"),
                "SLOPEZ:", f"{w('prev')} = F2"]
        gate = [f"I2 = {s('vba')}", f"R1 = DM({LP.VOICE['trig']}, I2)", "R1 = PASS R1", "IF NE R5 = PASS R12",
                f"F0 = DM({LP.VOICE['gate']}, I2)", f"R1 = {imm(self.row('ain'))}", "I1 = R1", "I2 = R1", "R1 = 0x20",
                "SLOPEK:", "R1 = R1 - 1, DM(I2, M6) = F0", "IF NE JUMP SLOPEK", f"I2 = {s('ybuf')}", f"F4 = {K('one')}", "JUMP SLOPEL"]
        return ["SLOPE:", self.times,
                *self.head("F8 = .y", "R5 = .st", "F2 = .prev", "F13 = #one", "F6 = kr", "F11 = kf", "F10 = #half"),
                f"R14 = {lit(1.25)}", "R12 = 0x1", f"R0 = {s('ac')}", "R0 = PASS R0", "IF NE JUMP SLOPEA",
                f"R0 = {s('bc')}", "R0 = PASS R0", "IF NE JUMP SLOPEB",
                f"I2 = {s('vba')}", *own, "SLOPEE:", f"{w('y')} = F8", f"{w('st')} = R5", NEXT, *by_a, "JUMP SLOPEE",
                "SLOPEB:", *gate, "SLOPEM:", *self.moved_times("SM", "F10 = " + K("half")), "R12 = 0x1", f"R14 = {lit(1.25)}",
                f"F13 = {K('one')}", "JUMP SLOPEG", *M.exp2_rare("SM")]

    def moved_times(self, tag: str, last: str) -> Text:
        """(no factory patch) F6, F11 = the times' shares x exp2f(-B 4), at most 1. F0, F1, F12..F15, R9; LAST: put back"""
        s = self.s
        return ["F15 = DM(I4, M6)", f"F12 = {s('kb')}", "F15 = F15 * F12", f"F12 = {K('zero')}", "F15 = F12 - F15",
                f"F12 = {K('four')}", "F15 = F15 * F12", *M.exp2(tag), f"F1 = {K('one')}", f"F6 = {s('kr')}", "F6 = F6 * F15",
                "F6 = MIN(F6, F1)", f"F11 = {s('kf')}", "F11 = F11 * F15", "F11 = MIN(F11, F1)", last]

    def slew(self) -> Text:
        """k_slope, SLEW. F8 y, F6 kr, F11 kf, F4 ka"""
        return ["SLEW:", self.times,
                *self.head("F8 = .y", "F6 = kr", "F11 = kf", "F4 = ka", "R5 = bc"), "F0 = DM(I1, M6)",
                "SLEWL:", "R5 = PASS R5", "F0 = F0 * F4", "IF NE JUMP SLEWM", "SLEWG:", "F9 = F0 - F8", "F10 = F9 * F11", "COMP(F0, F8)", "IF GT F10 = F9 * F6",
                "F8 = F8 + F10, F0 = DM(I1, M6)", *self.put("F8", "SLEWL"), f"{w('y')} = F8", NEXT,
                "SLEWM:", *self.moved_times("SW", "F0 = DM(-1, I1)"), "F0 = F0 * F4", "JUMP SLEWG", *M.exp2_rare("SW")]

    # -- filters -----------------------------------------------------------------------------------------------------
    def filters(self) -> Text:
        """k_filt. F8 s1, F12 s2, F5 R2 + g, F6 d, F3 g, F4 ka, F15 R2, F14 8.0"""
        c, s = self.c, self.s

        def setup() -> None:
            self.set(c("c1"), k(20.0) * exp2f(c("x1") * k(10.0)))
            self.set(c("R2"), k(2.0) * ((k(2.0) - k(1.96) * c("x2")) * k(0.5)))

        def fixed() -> None:
            self.set(c("fc"), c("c1"))
            self.clamp(c("fc"), 20.0, 18000.0)
            self.set(c("tx"), (k(3.14159265) * c("fc")) * k(LV.DT))
            self.tanf("g", "tx")
            self.set(c("d"), recip((k(1.0) + c("R2") * c("g")) + c("g") * c("g")))
        regs = ("F8 = .s1", "F12 = .s2", "F4 = ka", "F15 = R2", "F14 = #eight")
        out: Text = ["FILT:", setup, f"R0 = {s('bc')}", "R0 = PASS R0", "IF NE JUMP FILTB", fixed,
                     *self.head(*regs, "F3 = g", "F6 = d"), "F5 = F15 + F3", *self.which("FA"),
                     "FILTB:", *self.head(*regs), "M4 = 0x4", *self.which("FB")]
        for ty in ("LP", "BP", "HP"):
            out += self.svf(f"FA{ty}", ty, False) + self.svf(f"FB{ty}", ty, True)
        return [*out, "FILTE:", f"{w('s1')} = F8", f"{w('s2')} = F12", NEXT, *self.sweep()]

    def which(self, tag: str) -> Text:
        """to TAG LP, BP or HP; F0 the first of A"""
        return [f"R0 = {self.s('ty')}", f"R1 = {LV.BP:#x}", "COMP(R0, R1)", "F0 = DM(I1, M6)", f"IF EQ JUMP {tag}BP",
                f"R0 = {self.s('ty')}", f"R1 = {LV.LP:#x}", "COMP(R0, R1)", "F0 = DM(-1, I1)", f"IF EQ JUMP {tag}LP",
                f"JUMP {tag}HP"]

    @staticmethod
    def svf(tag: str, ty: str, moved: bool) -> Text:
        """a loop of the filter with one of its outputs. MOVED: B moves the cutoff, worked out every 4 samples"""
        turn = ["R1 = 0x3", "R1 = R7 AND R1", f"R9 = &{tag}U", "IF EQ JUMP FILTU", f"{tag}U:"] if moved else []
        out = {"LP": ("F10", []), "BP": ("F2", ["F2 = F9 * F15"]), "HP": ("F0", [])}[ty]
        return [f"{tag}:", *turn, "F0 = F0 * F4", "F1 = F5 * F8", "F0 = F0 - F1", "F0 = F0 - F12", "F0 = F0 * F6", "F1 = F3 * F0",
                "F9 = F1 + F8", "F8 = F1 + F9", "F1 = F3 * F9", "F10 = F1 + F12", "F12 = F1 + F10", *out[1],
                f"F11 = ABS {out[0]}", "COMP(F11, F14)", f"IF GE JUMP {tag}X",
                f"{tag}O:", f"DM(I2, M6) = {out[0]}", "R7 = R7 - 1, F0 = DM(I1, M6)", f"IF NE JUMP {tag}", "JUMP FILTE",
                f"{tag}X:", "R8 = 0x0", "R12 = 0x0", f"{out[0].replace('F', 'R')} = 0x0", f"JUMP {tag}O"]

    def sweep(self) -> Text:
        """the coefficients for 4 samples from B's, then back to R9: the block's words g2 and d2 (every register but the loop's)"""
        s = self.s
        return ["FILTU:", f"{s('tmp0')} = F8", f"{s('tmp1')} = F12", f"{s('dd')} = F0", f"{s('gg')} = R9", "F15 = DM(I4, M4)",
                f"F12 = {s('kb')}", "F15 = F15 * F12", f"F12 = {K('five')}", "F15 = F15 * F12", *M.exp2("FU"), f"F12 = {s('c1')}",
                "F15 = F12 * F15", f"R12 = {lit(20.0)}", "F15 = MAX(F15, F12)", f"R12 = {lit(18000.0)}", "F15 = MIN(F15, F12)",
                f"R12 = {lit(3.14159265)}", "F15 = F12 * F15", f"R12 = {lit(LV.DT)}", "F15 = F15 * F12", *M.tan_low(),
                "F3 = PASS F15", f"{w('g2')} = F3", f"F15 = {s('R2')}", f"F11 = {K('one')}", "F8 = F15 * F3", "F8 = F11 + F8",
                "F12 = F3 * F3", "F8 = F8 + F12", f"R14 = {SEED}", "R14 = R14 - R8", f"F12 = {K('two')}",
                *newton(8, 14, 13, 12), "F6 = PASS F14", f"{w('d2')} = F6", "F5 = F15 + F3", f"F14 = {K('eight')}",
                f"F8 = {s('tmp0')}", f"F12 = {s('tmp1')}", f"F0 = {s('dd')}", f"I12 = {s('gg')}", "JUMP (M14, I12)", *M.exp2_rare("FU")]

    # -- modes -------------------------------------------------------------------------------------------------------
    def modes(self) -> Text:
        """k_modes (SKIN, BAR): six modes' coefficients, then mode by mode over the 32 samples (their sum in L1), then the sum out"""
        c, s = self.c, self.s

        def setup() -> None:
            self.fz(c("d"))
            self.icmp(c("bc"), "NE", 0, lambda: self.set(c("d"), c("tmp0") * c("kb")))
            self.set(c("base"), c("hz") * exp2f(c("d")))
            self.set(c("dark"), k(1.0) - c("x2"))
            self.set(c("T0"), k(0.002) * exp2f(c("x1") * k(12.0)))
            self.set(c("tmp0"), (-c("dark")) * k(1.2))
            self.set(c("tmp1"), (-c("dark")) * k(1.5))
        ain, tot, mc = (imm(self.row(n)) for n in ("ain", "bin", "mc"))
        out: Text = ["MODES:", f"I4 = {s('pb')}", "F0 = DM(0, I4)", f"{s('tmp0')} = F0", setup, *self.head("F4 = ka", "R0 = ty"),
                     f"R1 = {ain}", "I4 = R1", "R1 = 0x0", "MODEA:", "F0 = DM(I1, M6)", "F0 = F0 * F4", "DM(I4, M6) = F0",
                     "R7 = R7 - 1", "IF NE JUMP MODEA", "R7 = 0x20", "MODEZ:", "DM(I4, M6) = R1", "R7 = R7 - 1", "IF NE JUMP MODEZ",
                     f"R1 = {mc}", "I4 = R1", f"R0 = {s('ty')}", f"R1 = {LV.BAR:#x}", "COMP(R0, R1)", "IF EQ JUMP BAR"]
        for ty, name in ((LV.SKIN, "SKIN"), (LV.BAR, "BAR")):
            out += [f"{name}:"]
            for m in range(LV.NM):
                out += [f"R8 = {lit(LV.MODES[ty][m])}", f"R9 = {lit(LV.L2REL[ty][m])}", f"R10 = {lit(LV.L2K[m])}",
                        f"R0 = &{name}{m}", f"{s('gg')} = R0", "JUMP MODEC", f"{name}{m}:"]
            out += ["JUMP MODER"]
        return [*out, *self.mode_words(), *self.ring(tot, ain, mc)]

    def mode_words(self) -> Text:
        """one mode's three words by I4: F8 its ratio, F9 and F10 its powers. Back to the address in gg"""
        s = self.s
        keep = [f"{s('dd')} = F8", f"{s('kk')} = F10"]
        return ["MODEC:", *keep, f"F15 = {s('tmp0')}", "F15 = F15 * F9", *M.exp2("M1"), f"F12 = {s('T0')}", "F11 = F12 * F15",
                f"R9 = {SEED}", "R9 = R9 - R11", f"F12 = {K('two')}", *newton(11, 9, 13, 12),
                f"R12 = {lit(-6.9078)}", f"R13 = {lit(LV.DT)}", "F12 = F12 * F13", "F15 = F12 * F9", f"R12 = {lit(float(M.LOG2E))}",
                "F15 = F15 * F12", *M.exp2("M2"), "F11 = PASS F15",                             # F11 rm
                f"F15 = {s('tmp1')}", f"F10 = {s('kk')}", "F15 = F15 * F10", *M.exp2("M3"), f"F12 = {K('half')}", "F10 = F15 * F12",
                f"F8 = {s('dd')}", f"F9 = {s('base')}", "F8 = F9 * F8", f"R12 = {lit(LV.DT)}", "F8 = F8 * F12",      # F10 gm, F8 xm
                f"R12 = {lit(0.45)}", "COMP(F8, F12)", "IF GT JUMP MODE0", "F8 = PASS F8", "IF LE JUMP MODE0",
                f"F12 = {K('q')}", "F15 = F8 + F12", *M.sint_unit(), "F9 = F11 + F11", "F9 = F9 * F15", "DM(I4, M6) = F9",
                "F9 = F11 * F11", f"F12 = {K('zero')}", "F9 = F12 - F9", "DM(I4, M6) = F9", "F15 = PASS F8", *M.sint_unit(),
                "F9 = F15 * F10", "DM(I4, M6) = F9", f"I12 = {s('gg')}", "JUMP (M14, I12)",
                "MODE0:", "R9 = 0x0", "DM(I4, M6) = R9", "DM(I4, M6) = R9", "DM(I4, M6) = R9", f"I12 = {s('gg')}", "JUMP (M14, I12)",
                *M.exp2_rare("M1"), *M.exp2_rare("M2"), *M.exp2_rare("M3")]

    def ring(self, tot: str, ain: str, mc: str) -> Text:
        """each mode over A's 32 samples: F2, F3 its last two (they change places each sample), F4, F5, F6 its words"""
        s = self.s

        def two(new: int, old: int) -> Text:
            """y = (c0 z0 + c1 z1) + c2 a into z1's register; the sum + y"""
            return [f"F8 = F{new} * F4, F11 = DM(0, I2)", f"F12 = F{old} * F5, F0 = DM(I1, M6)", "F13 = F0 * F6, F8 = F8 + F12",
                    f"F{old} = F8 + F13", f"F11 = F11 + F{old}"]
        z0 = LP.BOFF["z0"]
        return ["MODER:", f"R1 = {mc}", "I4 = R1", f"R10 = {LV.NM:#x}", "MODEM:", f"R1 = {ain}", "I1 = R1", f"R1 = {tot}", "I2 = R1",
                f"F2 = DM({z0}, I3)", f"F3 = DM({z0 + 1}, I3)", "F4 = DM(I4, M6)", "F5 = DM(I4, M6)", "F6 = DM(I4, M6)",
                f"R7 = {LP.BLOCK // 2:#x}", "MODEL:", *two(2, 3), "DM(I2, M6) = F11", *two(3, 2), *self.put("F11", "MODEL"),
                f"DM({z0}, I3) = F2", f"DM({z0 + 1}, I3) = F3", "R0 = 0x8", f"R9 = {s('bwp')}",
                "R9 = R9 + R0", f"{s('bwp')} = R9", "I3 = R9", "R10 = R10 - 1", "IF NE JUMP MODEM",
                # the sum out; past +-16 anywhere: silence, and the modes start again
                f"R1 = {tot}", "I1 = R1", f"I2 = {s('ybuf')}", "R7 = 0x20", f"R12 = {lit(16.0)}", "R3 = 0x0",
                "MODEO:", "F0 = DM(I1, M6)", "F1 = ABS F0", "COMP(F1, F12)", "IF GE R3 = PASS R7", *self.put("F0", "MODEO"),
                "R3 = PASS R3", "IF EQ JUMP NEXT", f"R9 = {s('bwp')}", f"R0 = {imm(8 * LV.NM - 4 * z0)}", "R9 = R9 - R0", "I4 = R9",
                "R0 = 0x0", f"R7 = {2 * LV.NM:#x}", "MODEQ:", "DM(I4, M6) = R0", "R7 = R7 - 1", "IF NE JUMP MODEQ",
                f"I2 = {s('ybuf')}", "R7 = 0x20", "MODEY:", *self.put("R0", "MODEY"), NEXT]

    # -- arithmetic --------------------------------------------------------------------------------------------------
    def arith(self) -> Text:
        """k_arith. F4 ka, F5 kb, F12 o, F6 gn"""
        c, s = self.c, self.s

        def setup() -> None:
            self.set(c("tmp0"), ((c("x1") * k(127.0 / 64.0)) - k(1.0)) * k(2.0))
            self.set(c("tmp1"), c("x2") * k(127.0 / 64.0))
        both = ["F1 = DM(I4, M6)", "F8 = F1 * F5, F0 = DM(I1, M6)"]
        end = ["F0 = F0 * F6"]
        return ["ARITH:", setup, *self.head("F4 = ka", "F5 = kb", "F12 = tmp0", "F6 = tmp1", "R0 = ty"),
                f"R1 = {LV.MULT:#x}", "COMP(R0, R1)", "IF EQ JUMP MULT", f"R1 = {LV.ADD:#x}", "COMP(R0, R1)", "IF EQ JUMP ADD",
                f"F3 = {s('x1')}",
                "MIX:", *both, "F0 = F0 * F4", "F8 = F8 - F0", "F8 = F8 * F3", "F0 = F0 + F8", *end, *self.put("F0", "MIX"), NEXT,
                "ADD:", *both, "F0 = F0 * F4", "F0 = F0 + F8", "F0 = F0 + F12", *end, *self.put("F0", "ADD"), NEXT,
                "MULT:", f"R0 = {s('bc')}", "R0 = PASS R0", f"F9 = {K('one')}", "IF EQ JUMP MULT1",
                "MULTB:", *both, "F1 = F0 * F4, F9 = F8 + F12", "F0 = F1 * F9", *end, *self.put("F0", "MULTB"), NEXT,
                "MULT1:", "F9 = F9 + F12, F0 = DM(I1, M6)", "MULTA:", "F0 = F0 * F4", "F0 = F0 * F9", "F8 = F0 * F6, F0 = DM(I1, M6)",
                *self.put("F8", "MULTA"), NEXT]

    def crease(self) -> Text:
        """k_crease. F4 ka, F5 kb, F12 o, F6 sh"""
        def setup() -> None:
            c = self.c
            self.set(c("tmp0"), c("x1") * k(127.0 / 64.0))
            self.set(c("tmp1"), (c("x2") * k(127.0 / 64.0)) - k(1.0))
        return ["CREASE:", setup, *self.head("F4 = ka", "F5 = kb", "F12 = tmp1", "F6 = tmp0", "F13 = #zero"),
                "CREASEL:", "F1 = DM(I4, M6)", "F8 = F1 * F5, F0 = DM(I1, M6)", "F0 = F0 * F4", "F8 = F0 + F8", "F8 = F8 + F12",
                "F9 = F8 - F6", "COMP(F8, F13)", "IF LT F9 = F8 + F6", *self.put("F9", "CREASEL"), NEXT]

    def drive(self) -> None:
        """dr, o (FOLD's and SAT's)"""
        c = self.c
        self.set(c("dr"), k(1.0) + c("x1") * k(15.0))
        self.set(c("tmp1"), (c("x2") * k(127.0 / 64.0)) - k(1.0))

    def fold(self) -> Text:
        """k_fold. F4 ka, F5 dr, F6 o, F3 kb, R2 is B connected, F11 1.0, F10 0.25"""
        return ["FOLD:", self.drive, *self.head("F4 = ka", "F5 = dr", "F6 = tmp1", "F3 = kb", "R2 = bc", "F11 = #one", "F10 = #q"),
                "FOLDL:", "R2 = PASS R2, F0 = DM(I1, M6)", "F0 = F0 * F4", "F0 = F0 * F5", "IF EQ JUMP FOLD1", "F1 = DM(I4, M6)",
                "F1 = F1 * F3", "F1 = F11 + F1", "F0 = F0 * F1", "FOLD1:", "F0 = F0 + F6", "F15 = F0 * F10", *M.sint(),
                *self.put("F15", "FOLDL"), NEXT]

    def saturate(self) -> Text:
        """k_sat. The registers of ligature_maths SAT; F3 ka; F4 dr"""
        s = self.s
        line, rare = M.sat("SK")
        return ["SATK:", self.drive, *self.head("F3 = ka", "F4 = dr"), f"{s('cnt0')} = R7", *M.SAT_WORDS,
                "SATL:", f"R1 = {s('bc')}", "R1 = PASS R1, F0 = DM(I1, M6)", "F0 = F0 * F3", "F0 = F0 * F4", "IF NE JUMP SATB",
                "SATN:", f"F12 = {s('tmp1')}", "F0 = F0 + F12", f"R12 = {lit(0.8)}", "F0 = F0 * F12", *line, "DM(I2, M6) = F0",
                f"R0 = {s('cnt0')}", "R0 = R0 - 1", f"{s('cnt0')} = R0", "IF NE JUMP SATL", NEXT, *rare,
                "SATB:", "F15 = DM(I4, M6)", f"F12 = {s('kb')}", "F15 = F15 * F12", f"F12 = {K('two')}", "F15 = F15 * F12",
                *M.exp2("SB"), "F0 = F0 * F15", f"R14 = {lit(3.0)}", "JUMP SATN", *M.exp2_rare("SB")]

    # -- logic -------------------------------------------------------------------------------------------------------
    def logic(self) -> Text:
        """k_logic. F4 ka, F5 kb, F12 thr, F9 x1, F10 -x1; FLIP: R3 st, F2 the last A, F6 the last B"""
        def setup() -> None:
            c = self.c
            self.set(c("thr"), (c("x2") * k(127.0 / 64.0)) - k(1.0))
            self.set(c("tmp1"), -c("x1"))
        s = self.s
        both = ["F1 = DM(I4, M6)", "F8 = F1 * F5, F0 = DM(I1, M6)", "F0 = F0 * F4"]
        return ["LOGIC:", setup, *self.head("F4 = ka", "F5 = kb", "F12 = thr", "F9 = x1", "F10 = tmp1", "R0 = ty"),
                f"R1 = {LV.COMP:#x}", "COMP(R0, R1)", "IF EQ JUMP COMPK", f"R1 = {LV.XOR:#x}", "COMP(R0, R1)", "IF NE JUMP FLIP",
                "XOR:", *both, "R1 = 0x0", "R2 = 0x1", "COMP(F0, F12)", "IF GT R1 = PASS R2", "COMP(F8, F12)", "IF GT R1 = R1 XOR R2",
                "F11 = PASS F10", "R1 = PASS R1", "IF NE F11 = PASS F9", *self.put("F11", "XOR"), NEXT,
                "COMPK:", *both, "F8 = F8 + F12", "F11 = PASS F9", "COMP(F0, F8)", "IF LE F11 = PASS F10", *self.put("F11", "COMPK"), NEXT,
                "FLIP:", f"R3 = {w('st')}", f"F2 = {w('prev')}", f"F6 = {w('prevb')}", "R14 = 0x1",
                "FLIPL:", *both, "COMP(F0, F12)", "IF LE JUMP FLIPN", "COMP(F2, F12)", "IF GT JUMP FLIPN", "R3 = R3 XOR R14",
                "FLIPN:", "F2 = PASS F0", f"R1 = {s('bc')}", "R1 = PASS R1", "IF EQ JUMP FLIPO", "COMP(F8, F12)", "IF LE JUMP FLIPM",
                "COMP(F6, F12)", "IF GT JUMP FLIPM", "R3 = 0x0", "FLIPM:", "F6 = PASS F8",
                "FLIPO:", "F11 = PASS F10", "COMP(R3, R14)", "IF EQ F11 = PASS F9", *self.put("F11", "FLIPL"),
                f"{w('st')} = R3", f"{w('prev')} = F2", f"{w('prevb')} = F6", NEXT]

    def hold(self) -> Text:
        """k_hold. F8 y, F9 hold, F6 kh, F4 ka, F5 kb, F2 the last B"""
        c, s = self.c, self.s

        def setup() -> None:
            self.set(c("kh"), k(1.0))
            self.cmp(c("x2"), "GT", k(0.0), lambda: self.wk("kh", self.wtime(c("x2") * k(0.8))))
            self.set(c("tmp0"), k(2.0) + c("x1") * k(30.0))
            self.set(c("tmp1"), recip(c("tmp0")))
        return ["HOLD:", setup, *self.head("F8 = .y", "F9 = .hold", "F6 = kh", "F4 = ka", "F5 = kb", "F2 = .prevb", "R3 = bc"),
                "R3 = PASS R3", "IF NE JUMP HOLDL", f"R1 = {imm(self.row('tg'))}", "I4 = R1", f"F5 = {K('one')}",
                f"F2 = {K('zero')}",
                "HOLDL:", "F1 = DM(I4, M6)", "F1 = F1 * F5, F0 = DM(I1, M6)", "F1 = PASS F1", "IF LE JUMP HOLDN", "F2 = PASS F2",
                "IF LE JUMP TAKE", "HOLDN:", "F2 = PASS F1", "F10 = F9 - F8", "F10 = F10 * F6", "F8 = F8 + F10",
                *self.put("F8", "HOLDL"), f"{w('y')} = F8", f"{w('hold')} = F9", "R3 = PASS R3", "IF EQ JUMP NEXT",
                f"{w('prevb')} = F2", NEXT,
                "TAKE:", "F9 = F0 * F4", f"F10 = {s('x1')}", "F10 = PASS F10", "IF LE JUMP HOLDN", f"F12 = {K('half')}",
                "F9 = F9 * F12", "F9 = F9 + F12", f"F10 = {s('tmp0')}", "F9 = F9 * F10", "F9 = F9 + F12", "R13 = TRUNC F9",
                "R14 = 0x0", "F14 = FLOAT R13 BY R14", f"F13 = {K('one')}", "COMP(F9, F14)", "IF LT F14 = F14 - F13",
                f"F10 = {s('tmp1')}", "F9 = F14 * F10", "F9 = F9 + F9", "F9 = F9 - F13", "JUMP HOLDN"]

    def impulse(self) -> Text:
        """k_impulse. F8 y, R5 st, F9 ph, F6 inc, F11 up, F12 dn, F13 1.0, F14 -1.0, F4 ka, F2 the last A"""
        c, s = self.c, self.s

        def setup() -> None:
            self.set(c("d"), (k(0.02) * exp2f((-c("x1")) * k(9.0))) * k(48000.0))
            self.set(c("dd"), k(1.0) - c("x2"))
            self.clamp(c("dd"), 0.01, 1.0)

        def moved() -> None:
            self.set(c("bb"), c("tmp0") * c("kb"))
            self.clamp(c("bb"), -1.0, 1.0)
            self.set(c("d"), c("d") * exp2f((-c("bb")) * k(3.0)))

        def times() -> None:
            self.cmp(c("d"), "LE", k(2.0), lambda: self.set(c("d"), k(2.0)))
            self.set(c("tmp1"), c("dd") * c("d"))
            self.cmp(c("tmp1"), "LE", k(1.0), lambda: self.set(c("tmp1"), k(1.0)))
            self.set(c("up"), k(2.0) * recip(c("tmp1")))

            def down() -> None:
                self.set(c("tmp1"), (k(1.0) - c("dd")) * c("d"))
                self.cmp(c("tmp1"), "LE", k(1.0), lambda: self.set(c("tmp1"), k(1.0)))
                self.set(c("dn"), k(2.0) * recip(c("tmp1")))
            self.cmp(c("dd"), "GE", k(1.0), lambda: self.set(c("dn"), k(2.0)), down)
            self.set(c("inc"), c("hz") * k(LV.DT))
        return ["IMPULSE:", setup, f"R0 = {s('bc')}", "R0 = PASS R0", "IF EQ JUMP IMPT", f"I4 = {s('pb')}", "F0 = DM(0, I4)",
                f"{s('tmp0')} = F0", moved, "IMPT:", times,
                *self.head("F8 = .y", "R5 = .st", "F9 = .ph", "F6 = inc", "F11 = up", "F12 = dn", "F13 = #one", "F4 = ka",
                           "F2 = .prev", "R3 = ac"),
                f"R14 = {lit(-1.0)}", "R1 = 0x2", "COMP(R5, R1)", "IF GT JUMP IMPR", "F0 = ABS F8", "COMP(F0, F13)", "IF LE JUMP IMPL",
                "IMPR:", "R5 = 0x0", "F8 = PASS F14",
                "IMPL:", "R3 = PASS R3", "IF NE JUMP IMPA", "F9 = F9 + F6", "COMP(F9, F13)", "IF GE JUMP IMPO",
                "IMPS:", "R5 = PASS R5", "IF EQ JUMP IMPW", "R1 = 0x1", "COMP(R5, R1)", "IF GT JUMP IMPD",
                "F8 = F8 + F11", "COMP(F8, F13)", "IF GE JUMP IMPP", "IMPW:", *self.put("F8", "IMPL"),
                f"{w('y')} = F8", f"{w('st')} = R5", "R3 = PASS R3", "IF NE JUMP IMPQ", f"{w('ph')} = F9", NEXT,
                "IMPQ:", f"{w('prev')} = F2", NEXT,
                "IMPO:", *M.floor_sub(9, 10, 0, 13), "IMPF:", "R5 = 0x1", "JUMP IMPS",
                "IMPA:", "F0 = DM(I1, M6)", "F0 = F0 * F4", "F0 = PASS F0", "F1 = PASS F2", "F2 = PASS F0", "IF LE JUMP IMPS",
                "F1 = PASS F1", "IF LE JUMP IMPF", "JUMP IMPS",
                "IMPP:", "F8 = PASS F13", "R5 = 0x2", "JUMP IMPW",
                "IMPD:", "F8 = F8 - F12", "COMP(F8, F14)", "IF GT JUMP IMPW", "F8 = PASS F14", "R5 = 0x0", "JUMP IMPW"]

    def rungler(self) -> Text:
        """k_rung. R5 st, F2 the last A (or of TRIG's row), F4 ka, F3 kb, F9 the sample out; R6 the length less 3"""
        c, s = self.c, self.s

        def setup() -> None:
            self.wn("d", c("x2"), 6)
        rg = f"DM({LP.VOICE['rng2']}, I0)"
        out = ["R12 = PASS R6", "R12 = R12 XOR R13", "R12 = R12 + 1",       # (less R6: not, plus one)
               "R0 = LSHIFT R5 BY R12", "R1 = 0x7", "R0 = R0 AND R1", "R12 = 0x0", "F9 = FLOAT R0 BY R12",
               f"R12 = {lit(2.0 / 7.0)}", "F9 = F9 * F12", f"R12 = {lit(1.0)}", "F9 = F9 - F12"]
        return ["RUNGLER:", setup, *self.head("R5 = .st", "F2 = .prev", "F4 = ka", "F3 = kb", "R6 = d", "R8 = ac"),
                "R13 = -0x1", "R8 = PASS R8", "IF NE JUMP RUNGO", f"R1 = {imm(self.row('tg'))}", "I1 = R1", f"F4 = {K('one')}",
                f"F2 = {K('zero')}", "RUNGO:", *out,
                "RUNGL:", "F0 = DM(I1, M6)", "F0 = F0 * F4", "F1 = DM(I4, M6)", "F0 = PASS F0", "IF LE JUMP RUNGN", "F2 = PASS F2",
                "IF LE JUMP RUNGS", "RUNGN:", "F2 = PASS F0", *self.put("F9", "RUNGL"), f"{w('st')} = R5", "R8 = PASS R8",
                "IF EQ JUMP NEXT", f"{w('prev')} = F2", NEXT,
                # a step: the last bit again, or a new one (B's sign, or drawn)
                "RUNGS:", "R12 = R6 XOR R13", "R12 = R12 - 1", "R10 = LSHIFT R5 BY R12", "R11 = 0x1", "R10 = R10 AND R11",
                f"R0 = {s('bc')}", "R0 = PASS R0", f"I0 = {s('vba')}", "R0 = 0x0", "IF EQ JUMP RUNGR", "F1 = F1 * F3", "F1 = PASS F1",
                "IF GT R0 = PASS R11", "JUMP RUNGD",
                "RUNGR:", *M.u01(rg), f"R12 = {lit(0.5)}", "COMP(F15, F12)", "IF LT R0 = PASS R11",
                "RUNGD:", *M.u01(rg), f"R12 = {lit(0.999)}", "F15 = F15 * F12", f"F12 = {s('x1')}", "COMP(F15, F12)",
                "IF LT R0 = PASS R10", "R5 = LSHIFT R5 BY 1", "R5 = R5 OR R0", "R12 = 0x3", "R12 = R12 + R6", "R1 = LSHIFT R11 BY R12",
                "R1 = R1 - 1", "R5 = R5 AND R1", f"I0 = {imm(self.pool_at())}", *out, "F0 = DM(-1, I1)", "F0 = F0 * F4",
                "JUMP RUNGN"]

    def kernels(self) -> tuple[tuple[tuple[int, ...], str, Callable[[], Text]], ...]:
        """(the types, the label, the text)"""
        return (((LV.PHASE,), "PHASE", self.phase), ((LV.WAVE,), "WAVE", self.wave), ((LV.SLOPE,), "SLOPE", self.slope),
                ((LV.SLEW,), "SLEW", self.slew), ((LV.CYCLE,), "CYCLE", self.cycle), ((LV.LP, LV.BP, LV.HP), "FILT", self.filters),
                ((LV.ADD, LV.MULT, LV.MIX), "ARITH", self.arith), ((LV.FOLD,), "FOLD", self.fold),
                ((LV.COMP, LV.XOR, LV.FLIP), "LOGIC", self.logic), ((LV.HOLD,), "HOLD", self.hold),
                ((LV.SKIN, LV.BAR), "MODES", self.modes), ((LV.SAT,), "SATK", self.saturate), ((LV.RUNGLER,), "RUNGLER", self.rungler),
                ((LV.IMPULSE,), "IMPULSE", self.impulse), ((LV.CREASE,), "CREASE", self.crease))
