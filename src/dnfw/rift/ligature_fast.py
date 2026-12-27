# SPDX-License-Identifier: AGPL-3.0-or-later
"""LIGATURE's block written again for the same bits in fewer cycles (ours; DN2-Rift's ligature.program stays as it is).
test_rift_ligature_fast.py holds it to DN2-Rift's, words and voice.

What differs from DN2-Rift's, besides registers for words in memory:
- a block reads its inputs where they are (another block's 32 samples, the noise, TRIG's row) times their amounts, not copies; a
  constant (GATE, VEL, PITCH, an LFO) is still 32 words
- the kernels: ligature_kernels
- the noise row is worked out only for a wiring that has NOISE (its generator goes on either way)
- the knobs: knobs_packed"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..perc.dsl import imm
from . import knobs_packed as KF
from . import ligature_maths as M
from .fascia import program as FP_
from .fascia.program import Mv, mn
from .junction_edges import lit
from .ligature import live as LV
from .ligature import program as LP
from .ligature_kernels import Kernels
from .organ.program import exp2f, sin_turns
from .packed import run
from .perc import program as PP

k = LP.k
VOICE, NB, ROW, BLOCK = LP.VOICE, LP.NB, LP.ROW, LP.BLOCK
KREC = KF.records(LP._krec())
SOURCES = ((LV.S_PITCH, "spitch"), (LV.S_GATE, ""), (LV.S_VEL, ""), (LV.S_LFO1, "slfo1"), (LV.S_LFO2, "slfo2"))
OF_VOICE = {LV.S_GATE: "gate", LV.S_VEL: "vel"}


class Faster(Kernels):
    """ligature.program LG's, over it"""
    p: Any
    L: Any
    pool_filled = False

    # -- places ------------------------------------------------------------------------------------------------------
    def c(self, name: str) -> Mv:
        assert not (self.pool_filled and name in M.POOL_NAMES), f"{name}: its word is a constant's now"
        return Mv("a", self.L.C[name])

    def s(self, name: str) -> str:
        """a word of the hot scratch, by I5"""
        return f"DM({(self.c(NAMES.get(name, name)).a - self.L.base5) // 4}, I5)"

    def pool_at(self) -> int:
        return self.L.C[M.POOL_AT[0]]

    def row(self, name: str) -> int:
        return self.L.A[name]

    def read_knobs(self) -> None:
        L = self.L
        assert KF.room(KREC) <= 2 * BLOCK
        KF.read(self.p, L.t_word, KREC, L.A["eff"], L.A["ain"])

    def reset(self) -> None:
        """live.Voice.reset: the blocks' words and samples 0"""
        n = NB * LP.BSTRIDE + NB * BLOCK
        assert n % 8 == 0
        run(self.p, [f"R12 = DM({imm(self.L.C['vba'])})", f"R13 = {4 * VOICE['blk']:#x}", "R12 = R12 + R13", "I4 = R12", "R5 = 0x0",
                     f"R7 = {n // 8:#x}", "CLEAR:", *["DM(I4, M6) = R5"] * 8, "R7 = R7 - 1", "IF NE JUMP CLEAR"])

    # -- a block of the voice ----------------------------------------------------------------------------------------
    def render(self) -> None:
        self.wiring()
        self.sources()
        self.pool_filled = True
        try:
            run(self.p, [*M.fill(self.pool_at()), *self.rows(), *self.each_block()])
            self.level()
        finally:
            self.pool_filled = False
        self.rest()

    def wiring(self) -> None:
        """PATCH's rows (prow); a new patch starts clean"""
        p, C, V = self.p, self.L.C, self.V
        self.ev(self.a("eff", 0), 0)
        p.trunc(0, 0)
        p.iconst(12, 0)
        p.iop(0, 0, "MAX", 12)
        p.iconst(12, 127)
        p.iop(0, 0, "MIN", 12)
        p.st(C["kraw"], 0)
        self.wired()                           # (genie.GenieCG: the factory's)
        p.ld(0, C["pk"])
        self.ld(1, V("lastp"))
        p.if_(0, "NE", 1, lambda: (self.icmp(V("lastp"), "GE", 0, self.reset), p.ld(0, C["pk"]), self.st(V("lastp"), 0)), kind="i")
        p.ld(0, C["prow"])
        p.st(C[NAMES["row"]], 0)

    def sources(self) -> None:
        """the note's frequency, the sources a cord can come from, the clock"""
        p, C, V, c = self.p, self.L.C, self.V, self.c
        self.set(c("tune"), (self.a("eff", 1) - k(64.0)) * k(24.0 / 63.0))
        self.set(c("fine"), (self.a("eff", 2) - k(64.0)) * k(50.0 / 63.0))
        self.set(c("tmp0"), (V("note") + c("tune")) + c("fine") * k(0.01))
        self.set(c("hz"), mn(k(440.0) * exp2f((c("tmp0") - k(69.0)) * k(1.0 / 12.0)), k(12000.0)))
        self.set(c("spitch"), ((V("note") + c("tune")) - k(60.0)) * k(1.0 / 48.0))
        self.set(c("slfo1"), sin_turns(V("lfo0")))
        self.set(c("slfo2"), sin_turns(V("lfo1")))
        p.iconst(10, 0)
        PP.half(p, 4, LP.TEMPO_OFF, 10)
        p.iconst(12, 0)
        p.float_(4, 4, 12)
        p.st(C["bpw"], 4)
        self.set(c("bp"), c("bpw") * k(1.0 / 120.0))
        self.cmp(c("bp"), "LE", k(20.0), lambda: self.set(c("bp"), k(20.0)))
        self.set(V("pos"), V("pos") + ((k(LV.DT) * c("bp")) * k(1.0 / 15.0)) * k(float(BLOCK)))
        self.cmp(V("pos"), "GE", k(65536.0), lambda: self.set(V("pos"), V("pos") - k(65536.0)))

    def rows(self) -> list[Any]:
        """TRIG's 32 samples (1 at the first of a note's block), and the noise's: its generator 32 steps on"""
        rng = f"DM({VOICE['rng']}, I2)"
        step = ["R1 = LSHIFT R0 BY 13", "R0 = R0 XOR R1", "R1 = LSHIFT R0 BY -17", "R0 = R0 XOR R1", "R1 = LSHIFT R0 BY 5",
                "R0 = R0 XOR R1"]
        wanted = [f"R9 = {self.s('row')}", "I4 = R9", f"R7 = {NB:#x}", f"R1 = {LV.S_NOISE:#x}", f"M4 = {ROW - 1:#x}",
                  "R0 = DM(I4, M6)", "HAS:", "R0 = DM(I4, M6)", "COMP(R0, R1), R2 = DM(0, I0)", "IF EQ JUMP NOISE",
                  "R0 = DM(I4, M4)", "COMP(R0, R1)", "IF EQ JUMP NOISE", "R7 = R7 - 1", "IF NE JUMP HAS"]
        return [f"R1 = {imm(self.row('tg'))}", "I1 = R1", "R0 = 0x0", f"R7 = {BLOCK // 4:#x}", "TRIGR:", *["DM(I1, M6) = R0"] * 4,
                "R7 = R7 - 1", "IF NE JUMP TRIGR", f"R0 = DM({VOICE['trig']}, I2)", "R0 = PASS R0", "IF EQ JUMP NOTRIG",
                f"R1 = {imm(self.row('tg'))}", "I1 = R1", f"R0 = {lit(1.0)}", "DM(0, I1) = R0", "NOTRIG:",
                *wanted, f"R0 = {rng}", f"R7 = {BLOCK // 4:#x}", "STEPS:", *step * 4, "R7 = R7 - 1", "IF NE JUMP STEPS",
                f"{rng} = R0", "JUMP ROWS",
                "NOISE:", f"R0 = {rng}", f"R1 = {imm(self.row('nz'))}", "I1 = R1", f"R7 = {BLOCK:#x}", "R12 = -0x18",
                f"R13 = {lit(1.0)}", "NOISEL:", *step, "R2 = LSHIFT R0 BY -8", "F2 = FLOAT R2 BY R12", "F2 = F2 + F2", "F2 = F2 - F13",
                "R7 = R7 - 1, DM(I1, M6) = F2", "IF NE JUMP NOISEL", f"{rng} = R0", "ROWS:"]

    def each_block(self) -> list[Any]:
        """the wiring's 12 blocks in turn: a block's row, its settings, its inputs, its kernel. The words: row (its row's address),
        kx (its knobs'), bwp, ybuf (its words' and its samples'), left, bm (BMOVE, its bit first)"""
        s = self.s
        kernels = self.kernels()
        types = sorted((ty, label) for tys, label, _t in kernels for ty in tys)
        assert VOICE["buf"] > VOICE["blk"]
        return [f"R12 = {s('vba')}", f"R13 = {4 * VOICE['blk']:#x}", "R9 = R12 + R13", f"{s('bwp0')} = R9",
                f"R13 = {4 * VOICE['buf']:#x}", "R9 = R12 + R13", f"{s('ybuf')} = R9", f"{s('buf0')} = R9",
                f"R9 = {imm(self.row('eff') + 4 * 8)}", f"{s('kx')} = R9", f"R9 = {NB:#x}", f"{s('left')} = R9",
                f"R12 = {s('row')}", "I4 = R12", f"R0 = DM({NB * ROW + 1}, I4)", f"{s('bm')} = R0",
                "BLOCK:", f"R12 = {s('row')}", "I4 = R12", "R0 = DM(I4, M6)", "R0 = PASS R0", f"{s('ty')} = R0", "IF EQ JUMP NEXT",
                *self.settings(), *self.input("sa", "pa", "A", "ain"), *self.input("sb", "pb", "B", "bin"), *self.moves(),
                f"R0 = {s('ty')}", *self.dispatch_to(types), NEXT_,
                *[x for _tys, _label, text in kernels for x in text()],
                "NEXT:", f"I2 = {s('vba')}", f"R9 = {s('row')}", f"R12 = {4 * ROW:#x}", "R9 = R9 + R12", f"{s('row')} = R9",
                f"R9 = {s('kx')}", "R12 = 0x8", "R9 = R9 + R12", f"{s('kx')} = R9",
                f"R9 = {s('bwp0')}", f"R12 = {4 * LP.BSTRIDE:#x}", "R9 = R9 + R12", f"{s('bwp0')} = R9",
                f"R9 = {s('ybuf')}", f"R12 = {4 * BLOCK:#x}", "R9 = R9 + R12", f"{s('ybuf')} = R9",
                f"R0 = {s('bm')}", "R0 = LSHIFT R0 BY -1", f"{s('bm')} = R0",
                f"R0 = {s('left')}", "R0 = R0 - 1", f"{s('left')} = R0", "IF NE JUMP BLOCK"]

    def settings(self) -> list[str]:
        """(I4 after the row's type) x1, x2 = the row's settings and the knobs' offsets, 0 to 1; sa, sb, ka, kb"""
        s = self.s
        out = [f"R9 = {s('bwp0')}", f"{s('bwp')} = R9", "R0 = DM(I4, M6)", f"{s('sa')} = R0", "R0 = DM(I4, M6)", f"{s('sb')} = R0",
               "R0 = DM(I4, M6)", f"{s('ka')} = R0", "R0 = DM(I4, M6)", f"{s('kb')} = R0", f"R9 = {s('kx')}", "I1 = R9",
               f"R12 = {lit(64.0)}", f"R13 = {lit(float(LV.INV127))}", f"R10 = {lit(1.0)}", "R11 = 0x0"]
        for x in ("x1", "x2"):
            out += ["F0 = DM(I1, M6)", "F8 = DM(I4, M6)", "F0 = F0 - F12", "F8 = F8 + F0", "F8 = F8 * F13", "F8 = MAX(F8, F11)",
                    "F8 = MIN(F8, F10)", f"{s(x)} = F8"]
        return out

    def input(self, sname: str, pname: str, tag: str, room: str) -> list[str]:
        """the address of source SNAME's 32 samples (a constant's: ROOM), and whether there is one"""
        s = self.s
        c = {"A": "ac", "B": "bc"}[tag]
        out = [f"R0 = {s(sname)}", "R1 = 0x0", "R2 = 0x1", "R0 = PASS R0", "IF NE R1 = PASS R2", f"{s(c)} = R1", "R3 = 0x0",
               f"IF EQ JUMP CONST{tag}",
               f"R1 = {NB:#x}", "COMP(R0, R1)", f"IF GT JUMP OTHER{tag}", "R8 = R0 - 1", "R8 = LSHIFT R8 BY 7", f"R1 = {s('buf0')}",
               "R9 = R8 + R1", f"JUMP HAVE{tag}",
               f"OTHER{tag}:", f"R9 = {imm(self.row('nz'))}", f"R1 = {LV.S_NOISE:#x}", "COMP(R0, R1)", f"IF EQ JUMP HAVE{tag}",
               f"R9 = {imm(self.row('tg'))}", f"R1 = {LV.S_TRIG:#x}", "COMP(R0, R1)", f"IF EQ JUMP HAVE{tag}"]
        for ty, name in SOURCES:
            at = f"DM({VOICE[OF_VOICE[ty]]}, I2)" if ty in OF_VOICE else s(name)
            out += [f"R2 = {at}", f"R1 = {ty:#x}", "COMP(R0, R1)", "IF EQ R3 = PASS R2"]
        return [*out, f"CONST{tag}:", f"R9 = {imm(self.row(room))}", "I1 = R9", f"R7 = {BLOCK // 4:#x}", f"FILL{tag}:",
                *["DM(I1, M6) = R3"] * 4, "R7 = R7 - 1", f"IF NE JUMP FILL{tag}", f"HAVE{tag}:", f"{s(pname)} = R9"]

    def moves(self) -> list[str]:
        """BMOVE's bit: B's first sample moves setting 2 and the block sees no B"""
        s = self.s
        return [f"R0 = {s('bm')}", "R1 = 0x1", "R0 = R0 AND R1", "IF EQ JUMP STAYS", f"R0 = {s('bc')}", "R0 = PASS R0", "IF EQ JUMP GONE",
                f"I1 = {s('pb')}", "F0 = DM(0, I1)", f"F4 = {s('kb')}", "F0 = F0 * F4", f"F8 = {s('x2')}", "F8 = F8 + F0", "R11 = 0x0",
                f"R10 = {lit(1.0)}", "F8 = MAX(F8, F11)", "F8 = MIN(F8, F10)", f"{s('x2')} = F8",
                "GONE:", "R0 = 0x0", f"{s('bc')} = R0", f"{s('kb')} = R0", "STAYS:"]

    def dispatch_to(self, types: Sequence[tuple[int, str]]) -> list[str]:
        """to the label of type R0 (halved each time), or on"""
        out: list[str] = []

        def half(part: Sequence[tuple[int, str]], tag: str) -> None:
            if len(part) <= 2:
                for ty, label in part:
                    out.extend([f"R1 = {ty:#x}", "COMP(R0, R1)", f"IF EQ JUMP {label}"])
                out.append(NEXT_)
                return
            m = len(part) // 2
            out.extend([f"R1 = {part[m][0]:#x}", "COMP(R0, R1)", f"IF GE JUMP TY{tag}H"])
            half(part[:m], tag + "L")
            out.append(f"TY{tag}H:")
            half(part[m:], tag + "H")
        half(types, "")
        return out

    # -- the voice's level -------------------------------------------------------------------------------------------
    def level(self) -> None:
        """the OUT block's samples -> the slot's buffer; peak, bad (a sample past +-16: silence from there)"""
        c, V, s = self.c, self.V, self.s
        inv = k(LV.INV127)
        self.set(c("vs"), self.a("eff", 5) * inv)
        self.set(c("tmp0"), (self.a("eff", 7) * inv) * ((k(1.0) - c("vs")) + c("vs") * V("vel")))
        self.set(c("dr"), k(1.0) + (self.a("eff", 6) * inv) * k(7.0))
        self._slot_word(FP_.BUFFERS)
        line, rare = M.sat("LV")
        run(self.p, ["R0 = DM(0, I1)", "I4 = R0", f"R12 = {s('row')}", "I1 = R12", "R9 = DM(0, I1)", "R9 = LSHIFT R9 BY 7",
                     f"R12 = {s('buf0')}", "R9 = R9 + R12", "I1 = R9", *M.SAT_WORDS, f"R4 = {s('dr')}", f"R3 = {s('tmp0')}",
                     "R15 = 0x0", "R0 = 0x0", f"{s('bad')} = R0", f"R0 = {BLOCK:#x}", f"{s('cnt0')} = R0",
                     "LEVEL:", "F0 = DM(I1, M6)", "F1 = ABS F0", f"R12 = {lit(16.0)}", "COMP(F1, F12)", "IF GE JUMP WILD",
                     "F0 = F0 * F4", *line, "F0 = F0 * F3", f"R12 = {lit(float(LV.TRIM))}", "F0 = F0 * F12", "DM(I4, M6) = F0",
                     "F0 = ABS F0", "F15 = MAX(F15, F0)", f"R0 = {s('cnt0')}", "R0 = R0 - 1", f"{s('cnt0')} = R0", "IF NE JUMP LEVEL",
                     "JUMP LEVELS", *rare, "WILD:", "R0 = 0x1", f"{s('bad')} = R0", "LEVELS:", f"{s('tmp1')} = F15"])

    def rest(self) -> None:
        """a wild voice ends in silence; a shut one after REST_BLOCKS quiet blocks"""
        c, V, p = self.c, self.V, self.p

        def blown() -> None:
            self.iset(V("on"), 0)
            self.reset()
            self.iset(V("trig"), 0)
            self.zeros()

        def louder() -> None:
            self.ld(0, V("quiet"))
            p.inc(0)
            self.st(V("quiet"), 0)

        def shut() -> None:
            self.cmp(c("tmp1"), "LT", k(LV.REST_AMP), louder, lambda: self.iset(V("quiet"), 0))
            self.icmp(V("quiet"), "GE", LV.REST_BLOCKS, lambda: self.iset(V("on"), 0))

        def fine() -> None:
            self.iset(V("trig"), 0)
            self.cmp(V("gate"), "EQ", k(0.0), shut)
        self.icmp(c("bad"), "NE", 0, blown, fine)


NEXT_ = "JUMP NEXT"
# the block's words in the hot scratch, by the DN2-Rift names they take the places of
NAMES = {"row": "dp", "bwp0": "bwp", "bwp": "saddr", "buf0": "sval", "kx": "kx1", "left": "cnt2", "bm": "kx2", "pa": "sp", "pb": "yp"}
assert not (set(NAMES.values()) & M.POOL_NAMES) and len(set(NAMES.values())) == len(NAMES)
