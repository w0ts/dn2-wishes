# SPDX-License-Identifier: AGPL-3.0-or-later
"""ORGAN's voice written again for the same bits in fewer cycles (ours; DN2-Rift's organ.program stays as it is).

DN2-Rift works each sample through every stage, a jump over each stage that is off, each value in a word of memory. Here a stage runs over
the whole block in a loop of its own (organ_loops.py what each computes, organ_plan.py its instructions, modulo.py the check that the two
agree) and is asked for once a block. That gives the same bits because no stage reads what a later one keeps, and the three noises (the
pipes', the click's, the edge's) are drawn from states of their own.

A table has its first sample again after its last (`tables`): a pass has no index to wrap."""
from __future__ import annotations

import functools
import struct
from typing import Any

from . import organ_loops as O
from . import modulo as K
from .dual import Mixed, hw_loop, one
from .fascia.program import fi, recip
from .knobs_fast import read, record
from .organ import program as OP
from .organ.program import VOICE, VOICE_WORDS, exp2f, k, kd, sin_turns, sqrtf
from .organ_plan import PLAN

LV = OP.LV
STEPS = LV.ORG_N
TABLE = STEPS + 1                              # words of a table here
STOPS, OCTAVES = 5, 3                          # five stops, three tables each
GAIN_AT = STOPS * OCTAVES * TABLE
RAMP_AT = GAIN_AT + STOPS
TOP = float(OP.F(LV.NYQ * OP.F(0.9)))          # a filter's highest frequency
# a loop's constants (organ_loops): a number, or the word that holds it, or a word of the voice
NUMBERS: dict[str, float | int] = {
    **dict(zip(O.SINE, (float(x) for x in OP.SIN_C[::-1]))), "turn": float(LV.TWO_PI), "half": 0.5, "mhalf": -0.5, "one": 1.0, "two": 2.0,
    "zero": 0.0, "m31": -31, "k08": 0.08, "i127": float(OP.F(OP.F(1.0) / OP.F(127.0))), "trim": float(LV.TRIM), "fall": 0.9992,
    "low": float(LV.CHIFF_FLOOR), "kcoef": float(LV.KC_COEF), "k32": 0.03125, "k12": 0.12, "k15": 0.15, "sign": 0x80000000,
    "level": 0x7FFFFFFF, "k9": float(LV.BOUND_K), "ir": float(LV.BOUND_IR), "r": float(LV.BOUND_R), "seed": 0x7EF311C7,
    "top": float(STEPS), "four": 4}
WORDS = {"chk": "chiffk", "airk": "air", "base": "mtab", "other": "mtab2", "lv": "lvl", "wt": "sh"}
KEPT = ("dep",)


def tables() -> bytes:
    """RIFT's fifteen tables, each with its first sample again at its end; its gains and its ramp"""
    ws = struct.unpack(f"<{OP.TABLE_WORDS}I", OP.tables_bytes())
    out: list[int] = []
    for at in range(0, OP.TAB_WORDS, STEPS):
        out += [*ws[at:at + STEPS], ws[at]]
    return struct.pack(f"<{RAMP_AT + O.BLOCK}I", *out, *ws[OP.TAB_WORDS:])


@functools.cache
def body_of(loop: str) -> list[tuple[tuple, ...]]:
    """LOOP over a block, its records through I1, two words a step"""
    body = K.stepped(K.lines(PLAN[loop], O.BLOCK, O.place(loop)), 1, 2)
    return K.stepped(body, 2, 1) if loop in O.ASIDE else body


class Fast(Mixed):
    """OG's (organ.program) with its samples a stage at a time"""
    p: Any
    L: Any

    # -- the memory: the block's records after RIFT's words (Engine.words_after), a loop's constants in its sum's place ------------------
    @property
    def records(self) -> int:
        return self.L.words_end

    def at(self, i: int, address: int) -> None:
        self.p.iconst(12, address)
        self.p.seti(i, 12)

    def flagged(self, word: str, fn: Any, *args: Any) -> None:
        self.p.ld(0, self.L.C[word])
        self.p.ifz(0, "NE", lambda: fn(*args))

    # -- the loops -------------------------------------------------------------------------------------------------------------
    def constant(self, r: int, name: str) -> None:
        p = self.p
        if name in NUMBERS:
            x = NUMBERS[name]
            p.fconst(r, x) if isinstance(x, float) else p.iconst(r, x)
        elif name in KEPT:
            self.ld(r, self.V(name))
        else:
            p.ld(r, self.L.C[WORDS.get(name, name)])

    def stage(self, loop: str, record: str = "y") -> None:
        """LOOP over the block's samples, from their RECORD's word on; I0 as organ_loops place says"""
        p, plan = self.p, PLAN[loop]
        order = O.SPECS[loop]().consts
        away = [n for n in order if n not in plan.homes]
        if away or loop == "glide":
            assert len(order) < O.BLOCK
            self.at(3, self.L.A["yb"])
        for name in away:
            self.constant(0, name)
            p.sti(order.index(name), 3, 0)
        if loop == "glide":                    # (its count of samples, a float)
            p.fconst(0, 0.0)
            p.sti(len(order), 3, 0)
        self.at(1, self.records + 4 * O.RECORD.index(record))
        for name, r in plan.homes.items():
            self.constant(r, name)
        body = body_of(loop)
        p.iconst(O.COUNT, K.loop_count(body, plan.every))
        K.loop(p, body, plan.every, O.COUNT)

    def pipe(self, crossed: bool, record: str) -> None:
        """a rank's or a mixture pipe's samples (words inc, lvl, mtab; sh of mtab2's); I0: 15 words before its phase. Uses I2 and I3"""
        loop = "cross" if crossed else "plain"
        self.rt(f"o_{loop}_{record}", lambda: self.stage(loop, record))
        self.at(2, self.L.A["mir"])

    # -- the knobs ---------------------------------------------------------------------------------------------------------------
    def read_knobs(self) -> None:
        p, C = self.p, self.L.C

        def whole(j: int) -> None:
            if j == 0:                         # STOP: the option, (5 k) >> 7, at most 4
                p.lsh(1, 0, 2)
                p.ipass(8, 0)
                p.iop(1, 8, "+", 1)
                p.lsh(1, 1, -7)
                p.iconst(12, STOPS - 1)
                p.iop(1, 1, "MIN", 12)
                p.st(C["stop"], 1)
                p.iconst(8, 0)
            if j >= 16:                        # R8: 0 while pages 3 and 4 are a v0.4 sound's (live.LEGACY)
                p.iconst(1, LV.LEGACY[j - 16])
                one(p, ("xor", 1, 0, 1))
                p.iop(8, 8, "OR", 1)
        read(p, self.L.t_word, record(LV.RIDES), lambda j: p.st(C[f"e{j}"], 0), whole)

        def legacy() -> None:
            p.fconst(4, 0.0)
            for j in range(16, OP.NK):
                p.st(C[f"e{j}"], 4)
        p.ifz(8, "EQ", legacy)

    # -- a block -------------------------------------------------------------------------------------------------------------------
    def strike(self) -> None:
        """on the copy: a strike writes most of the voice's words"""
        self.mirror(True)
        super().strike()

    def copied(self) -> None:
        """the voice's copy, unless a strike made it"""
        p = self.p
        p.e("R8 = I2;")
        if p.run:
            p.r[8] = p.i[2]
        p.iconst(9, self.L.A["mir"])
        p.if_(8, "NE", 9, lambda: self.mirror(True), kind="i")

    def mirror(self, into: bool) -> None:
        """the voice into its copy in L1 and I2 there, or back and I2 the voice"""
        p = self.p
        self.vbase()                           # I2 = the voice; R12 its address
        p.seti(4 if into else 1, 12)
        self.at(1 if into else 4, self.L.A["mir"])

        def word() -> None:
            p.ldpost(0, 4)
            p.stpost(1, 0)
        hw_loop(p, 13, word, VOICE_WORDS)
        if into:
            self.at(2, self.L.A["mir"])

    def table(self, word: str, r: int) -> None:
        """WORD = the address of table Rr"""
        p = self.p
        p.iconst(12, 4 * TABLE)
        p.mul_ssi(0, r, 12)
        p.iconst(12, self.L.tables)
        p.iop(0, 12, "+", 0)
        p.st(self.L.C[word], 0)

    def samples(self) -> None:
        """a rank's samples (I0: the copy + its index): its table and, over 0.001 of it, the next one"""
        p, C = self.p, self.L.C
        p.ld(8, C["stop"])
        p.iop(9, 8, "+", 8)
        p.iop(8, 9, "+", 8)
        p.ld(1, C["lo"])
        p.iop(8, 8, "+", 1)
        self.table("mtab", 8)

        def crossed() -> None:
            p.ld(8, C["mtab"])
            p.iconst(12, 4 * TABLE)
            p.iop(8, 8, "+", 12)
            p.st(C["mtab2"], 8)
            self.pipe(True, "y")
        self.cmp(self.c("sh"), "GT", k(0.001), crossed, lambda: self.pipe(False, "y"))

    def post_setup(self, dt: Any) -> None:
        """(the mixture's tables, where they lie here: the stop's middle one; MCHR's, the TRUMPET's, on a TRUMPET the FLUTE's)"""
        super().post_setup(dt)
        p, C = self.p, self.L.C
        p.ld(8, C["stop"])
        p.iop(9, 8, "+", 8)
        p.iop(8, 9, "+", 8)
        p.inc(8)
        self.table("mtab", 8)
        p.ld(0, C["stop"])
        p.iconst(12, STOPS - 1)
        p.iconst(8, OCTAVES * (STOPS - 1) + 1)
        p.if_(0, "GE", 12, lambda: p.iconst(8, 1), kind="i")
        self.table("mtab2", 8)

    def clamped(self) -> None:
        """tan(pi hz / FS) for a filter: hz in 10 .. 0.9 of half the rate (a NaN: 10)"""
        c = self.c

        def out() -> None:
            self.cmp(c("hz"), "GT", k(10.0), lambda: self.set(c("hz"), k(TOP)), lambda: self.set(c("hz"), k(10.0)))
        self.cmp(c("hz"), "GT", k(10.0), lambda: self.cmp(c("hz"), "LT", k(TOP), None, out), out)
        self.set(c("tmp0"), (k(3.14159265) * c("hz")) * k(LV.DT))
        self.tanf("gt", "tmp0")

    def swell(self, dt: Any) -> None:
        """the block's words before the ranks (organ.program render, its first part)"""
        p, C, c, V = self.p, self.L.C, self.c, self.V

        def e(j: int) -> Any:
            return c(f"e{j}")
        self.set(c("speech"), k(0.01) * exp2f(e(9) * kd(3.9, 127.0)))
        self.set(c("chiffk"), e(8) * kd(1.0, 127.0))
        self.set(c("air"), e(11) * kd(0.06, 127.0))
        self.set(c("windk"), e(12) * kd(1.0, 127.0))
        self.set(c("trem"), e(13) * kd(1.0, 127.0))
        self.set(c("trem_hz"), k(3.0) * exp2f(e(14) * kd(1.6, 127.0)))
        self.set(c("celeste"), e(15) * kd(14.0, 127.0))
        self.fz(c("tot"))
        self.fz(c("onset"))
        p.iconst(0, 0)
        p.st(C["nr"], 0)
        self.set(V("wind_v"), V("wind_v") + ((OP.bi() - V("wind_v")) * dt) * k(3.0))
        self.set(V("wind"), V("wind") + ((V("wind_v") - V("wind")) * dt) * k(1.5))
        self.set(V("trem_ph"), V("trem_ph") + c("trem_hz") * dt)
        self.wrap(V("trem_ph"))
        self.set(c("tr"), c("trem") * sin_turns(V("trem_ph")))
        self.set(c("wob"), V("wind") * c("windk"))
        self.blocks_v05(dt)

    def level(self) -> None:
        """after the ranks: the level, the chiff's filter, the onset's mean"""
        p, C, c, V = self.p, self.L.C, self.c, self.V
        self.cmp(c("tot"), "GT", k(1.0), lambda: self.set(c("tot"), k(0.55) * recip(sqrtf(c("tot")))), lambda: self.set(c("tot"), k(0.55)))
        p.ld(0, C["stop"])
        p.lsh(0, 0, 2)
        p.iconst(12, self.L.tables + 4 * GAIN_AT)
        p.iop(0, 12, "+", 0)
        p.seti(1, 0)
        p.ldi(1, 0, 1)
        p.ld(0, C["tot"])
        p.fop(0, 0, "*", 1)
        p.st(C["tot"], 0)
        self.set(c("hz"), V("f") * k(3.0))
        self.cmp(c("hz"), "LT", k(9000.0), None, lambda: self.set(c("hz"), k(9000.0)))
        self.clamped()
        self.set(c("a1"), recip(k(1.0) + c("gt") * (c("gt") + kd(1.0, 5.0))))
        self.set(c("a2"), c("gt") * c("a1"))
        self.set(c("a3"), c("gt") * c("a2"))
        p.ld(0, C["nr"])
        p.ifz(0, "NE", lambda: self.set(c("ons"), c("onset") * recip(fi(self.ci("nr")))), lambda: self.fz(c("ons")))
        self.set(c("ka"), k(0.3) + k(0.7) * c("ons"))

    def render(self) -> None:
        p, L, V = self.p, self.L, self.V
        dt = k(OP.F(OP.F(LV.SUB) * LV.DT))
        self.copied()
        self.swell(dt)
        self.at(4, self.records)
        p.fconst(5, 0.0)

        def zero() -> None:
            p.stpost(4, 5)
            p.stpost(4, 5)
        hw_loop(p, 13, zero, O.BLOCK)
        for kk in range(8):
            self.rank_call(kk)
        self.level()
        self.post_setup(dt)
        self.stages()
        self.out()
        self.set(V("t"), V("t") + dt)
        p.ld(8, L.C["bad"])
        p.iconst(9, 0x7F800000)
        p.if_(8, "GE", 9, self.blown, kind="i")
        self.mirror(False)

    def blown(self) -> None:
        """an endless number or none: silence, the voice off, its state cleared (live._check)"""
        self.zeros()
        for name in ("on", "fading", "magic"):
            self.iset(self.V(name), 0)

    def stages(self) -> None:
        """organ.program's sample, a stage at a time in its order"""
        voice = self.L.A["mir"] + 4 * O.WINDOW
        self.at(0, voice)
        for loop in ("hiss", "breath", "chiff"):
            if loop in O.ASIDE:
                self.at(2, self.records + 8 * O.BLOCK)
            self.stage(loop, "x")
        self.at(2, self.L.A["mir"])
        self.stage("shape")
        self.flagged("fxon", self.added, voice)
        for word, loop in (("fgl", "glide"), ("fhon", "octave"), ("fb", "dark"), ("feon", "edge"), ("frot", "rotor")):
            self.flagged(word, self.stage, loop)
        self.flagged("fade", self.fading)

    def added(self, voice: int) -> None:
        """the percussion, the key click and the mixture, beside the pipes"""
        p = self.p
        self.flagged("fpon", self.struck)
        self.flagged("fkon", self.stage, "click", "x")
        for j in range(2):
            self.flagged(f"fm{j}", self.mixture, j)
        self.at(0, voice)
        self.at(1, self.records)
        p.fconst(1, 0.45)
        one(p, ("ldk", 4, 1, 1))

        def total() -> None:
            one(p, ("*", 12, 1, 4), ("ldk", 8, 0, 1))
            one(p, ("+", 0, 8, 12), ("ldk", 4, 3, 1))
            one(p, ("pass", 2, 2), ("st2", 1, 0))
        hw_loop(p, 13, total, O.BLOCK)

    def struck(self) -> None:
        self.stage("wave", "x")
        self.stage("percussion", "x")

    def mixture(self, j: int) -> None:
        p, C = self.p, self.L.C
        for word, own in (("inc", f"minc{j}"), ("lvl", f"mlv{j}"), ("sh", "mf")):
            p.ld(0, C[own])
            p.st(C[word], 0)
        self.at(0, self.L.A["mir"] + 4 * (VOICE[f"mph{j}"] - VOICE["ph"]))
        self.cmp(self.c("mf"), "GT", k(0.0), lambda: self.pipe(True, "x"), lambda: self.pipe(False, "x"))

    def fading(self) -> None:
        """a voice struck again: its last block times the ramp"""
        p = self.p
        self.at(1, self.records)
        self.at(4, self.L.tables + 4 * RAMP_AT)

        def step() -> None:
            p.ldpost(4, 4)
            one(p, ("ldk", 0, 0, 1))
            one(p, ("*", 0, 0, 4))
            one(p, ("pass", 2, 2), ("st2", 1, 0))
        hw_loop(p, 13, step, O.BLOCK)

    def out(self) -> None:
        """the block into the slot's buffer; one over the bound: folded, and out again. Word `bad`: the largest level's bits"""
        p = self.p
        self.rt("o_out", self.given)
        p.fconst(9, float(LV.BOUND_K))

        def over() -> None:
            self.stage("bound")
            self.rt("o_out", self.given)
        p.if_(8, "GT", 9, over, kind="i")

    def given(self) -> None:
        """the records' first words -> the buffer; R8 and word `bad` = the largest of them less their signs"""
        p = self.p
        self._slot_word(OP.BUFFERS)
        p.ldi(12, 0, 1)
        p.seti(3, 12)
        self.at(1, self.records)
        p.iconst(4, 0x7FFFFFFF)
        p.iconst(8, 0)
        one(p, ("pass", 2, 2), ("ld2", 0, 1))

        def sample() -> None:
            one(p, ("and", 9, 0, 4), ("st", 3, 0))
            one(p, ("imax", 8, 8, 9), ("ld2", 0, 1))
        hw_loop(p, 13, sample, O.BLOCK)
        p.st(self.L.C["bad"], 8)
