# SPDX-License-Identifier: AGPL-3.0-or-later
"""STRATA's voice written again for the same bits in fewer cycles (ours; DN2-Rift's strata.program stays as it is).

DN2-Rift walks the twelve partials one at a time, for the pitch, the level and at every sample, with each value in a word of memory.
Here every such loop runs two partials at once (dual-data mode: partial j and j + 6 are the two lanes) in instructions packed offline
(strata_loops.py what they compute, strata_plan.py the schedules, modulo.py the check that the two agree). The operations of a value and
their order are RIFT's: IEEE's bits are the same. Three things keep it so: the partials are still summed one after the other; a partner's
last sample is fetched for the next sample once all twelve are done; and the noise is drawn in RIFT's order.

The voice in area 0 has a layout of its own (strata_loops STATE), read and written there: only what the samples need (the phases, the
levels, the last samples) is brought to the hot area, not the whole voice twice a block (GenieCG.render asks `whole`)."""
from __future__ import annotations

import functools
from collections.abc import Callable

from . import modulo as K
from . import strata_loops as S
from .dual import dual, hw_loop, less_if, one
from .knobs_fast import Knob, read
from .strata_plan import PLAN
from .strata_words import Words

N = 12
HOT, HOT_B, HOT_S = 0, 3, 1                    # the index registers of the hot area's three windows (strata_loops _hot)
# DN2-Rift's words this code has no other use for: the hot arrays' address, the partners' (each a word's address)
BASE = "rp"
PARTNER = ("a", "d", "dd", "ev", "hz", "krp", "kep", "life", "m_a", "m_b", "s", "te")
TERM_1, TERM_2 = (S.CONST_A + 2 * (len(S.TICK) + n) for n in range(2))       # BED's two factors


@functools.cache
def body_of(loop: str) -> list[tuple[tuple, ...]]:
    return K.lines(PLAN[loop], S.PASSES[loop], S.place(loop))


class Fast(Words):
    """TG's (strata.program) with its loops packed"""
    whole = True                               # the voice is used where it lies (genie GenieCG.render)

    set_at = S.state("mr0")                    # the offsets' first set

    # -- small parts -------------------------------------------------------------------------------------------------
    def point(self, i: int, word: str, words: int) -> None:
        """I(i) = the address in WORD + WORDS words"""
        p = self.p
        p.ld(12, self.L.C[word])
        p.iconst(11, 4 * words)
        p.iop(12, 11, "+", 12)
        p.seti(i, 12)

    def windows(self, *regs: int) -> None:
        for i in regs:
            self.point(i, BASE, {HOT: 1, HOT_B: 3, HOT_S: 5}[i] * S.WINDOW)

    def put(self, at: int, r: int) -> None:
        """the pair of hot words AT = Rr twice"""
        for w in (at, at + 1):
            i, k = S._hot(w)
            self.p.sti(k, i, r)

    def fixed(self, at: int, x: float | int) -> None:
        self.p.fconst(0, x) if isinstance(x, float) else self.p.iconst(0, x)
        self.put(at, 0)

    def worked(self, at: int, word: str) -> None:
        self.p.ld(0, self.L.C[word])
        self.put(at, 0)

    def homes(self, loop: str) -> None:
        where = S.place(loop)
        for cell, r in PLAN[loop].homes.items():
            i, k = where(cell, 1)
            self.p.ldi(r, k, i)

    def both(self, loop: str) -> None:
        """LOOP, its passes laid over each other, in dual-data mode"""
        def body() -> None:
            self.homes(loop)
            K.emit(self.p, body_of(loop))
        dual(self.p, body)

    def over(self, loop: str) -> None:
        """a loop of the setup over the six pairs: I2 = its part of the voice"""
        self.point(2, "vba", S.state(S.STATE_FROM[loop]) + S.WINDOW)
        self.both(loop)

    def voice_i2(self) -> None:
        self.p.ld(12, self.L.C["vba"])
        self.p.seti(2, 12)

    def draw(self, x: int, t: int, *rides: tuple) -> None:
        """Rx = the next xorshift32; RIDES: moves done on the way (three at most)"""
        for n, sh in enumerate((13, -17, 5)):
            one(self.p, ("lsh", t, x, sh))
            one(self.p, ("xor", x, x, t), *rides[n:n + 1])

    # -- the knobs -------------------------------------------------------------------------------------------------------
    def read_knobs(self) -> None:
        p, L = self.p, self.L
        recs = self.program._krec()
        knobs = [Knob(recs[4 * j], recs[4 * j + 1], recs[4 * j + 3]) for j in range(self.program.NK)]
        read(p, L.t_word, knobs, lambda j: p.st(L.A["eff"] + 4 * j, 0))

    # -- a new note --------------------------------------------------------------------------------------------------------
    def twelve(self) -> None:
        """twelve numbers of the note's noise (R0, -1..1; R3 = -31) into the array at I1, in the partials' order"""
        for j in range(N):
            self.draw(0, 1, *([("stk", 2 * ((j - 1) % 6) + (j - 1) // 6, 1, 2)] if j else []))
            one(self.p, ("fby", 2, 0, 3))
        self.p.sti(N - 1, 1, 2)

    def note_on(self) -> None:
        p, C, L, P = self.p, self.L.C, self.L, self.program
        V = self.V
        self.hot_base()
        self.new_note()
        self.iset(V("on"), 1)
        self.to_int("si", self.e("SEED"))
        p.ld(0, C["si"])
        p.lsh(0, 0, 2)
        p.iconst(12, L.tab("SEEDW"))
        p.iop(0, 12, "+", 0)
        p.seti(0, 0)
        p.ldi(0, 0, 0)                         # R0: the note's noise until its last number
        p.iconst(3, -31)
        for name in ("off", "mr0", "mr1", "mr2", "mr3"):
            self.point(1, "vba", S.state(name))
            self.rt("st_twelve", self.twelve)
        self.partners()
        self.point(1, "vba", S.state("birth"))
        self.rt("st_twelve", self.twelve)
        self.st(self.Vi("eseed"), 0)
        self.births()
        self.numbers()
        self.clean()
        for j in range(8):
            self.fz(V("ap", j))
        self.fz(V("t"))
        self.fz(V("flow"))
        self.set(V("se"), P.k(1.0))
        self.read_vel()

    def partners(self) -> None:
        """each partial's partner, c = j + 1 + int(u 11) less 12 when past the last: the address of c's last sample in the hot area"""
        p, C, P = self.p, self.L.C, self.program
        self.point(4, "vba", S.state("ptr"))
        p.ld(8, C[BASE])
        p.iconst(12, 4 * S.lane("s"))
        p.iop(8, 8, "+", 12)                   # s's first word
        p.iconst(4, -24)
        p.fconst(5, float(P.N - 1))
        p.iconst(6, N)
        p.iconst(7, N // 2)
        p.iconst(9, 1)                         # j + 1
        p.iconst(10, 11)

        def partner() -> None:
            self.draw(0, 1)
            one(p, ("lsh", 1, 0, -8))
            one(p, ("fby", 1, 1, 4))
            one(p, ("*", 1, 1, 5))
            one(p, ("int", 1, 1))
            one(p, ("iadd", 11, 9, 1))
            less_if(p, 11, 6, 11, 11, 6)
            one(p, ("iadd", 12, 11, 11))       # its word: 2 c, or 2 c - 11 in the other lane
            less_if(p, 11, 7, 12, 12, 10)
            one(p, ("lsh", 12, 12, 2))
            one(p, ("iadd", 12, 8, 12))
            p.stpost(4, 12)
            p.inc(9)
        hw_loop(p, 13, partner, N)

    def births(self) -> None:
        """birth = (its number + 1) / 2; the first partial's 0, as its offsets are here (RIFT's loops leave them out)"""
        p = self.p
        self.point(1, "vba", S.state("birth"))
        p.fconst(12, 1.0)
        p.fconst(5, 0.5)
        p.ldi(8, 0, 1)
        one(p, ("+", 2, 8, 12), ("ldk", 8, 1, 1))
        for j in range(N):
            one(p, ("*", 3, 2, 5), ("+", 2, 8, 12), *([("ldk", 8, j + 2, 1)] if j + 2 < N else []))
            p.sti(j, 1, 3)
        self.voice_i2()
        p.fconst(1, 0.0)
        for name in ("birth", "off", "mr0", "mr1", "mr2", "mr3"):
            p.sti(S.state(name), 2, 1)

    def numbers(self) -> None:
        """what depends on a partial's place only: its number, the walk's growth with it, its log2 and its EROD word (tables)"""
        p, L, P = self.p, self.L, self.program
        assert P.TAB["JK"][0] == P.TAB["LOG2K"][0] + N
        p.iconst(12, L.tab("LOG2K"))
        p.seti(4, 12)
        p.fconst(1, 0.0)
        p.fconst(4, 1.0)
        p.fconst(5, float(P.F(P.F(1.0) / P.F(6.0))))
        for half in range(2):
            self.point(1, "vba", S.state("l2k") + half)

            def partial() -> None:
                p.ldi(3, N, 4)                 # jk
                p.ldpost(2, 4)                 # l2k
                one(p, ("*", 6, 1, 5), ("stk", S.state("kf") - S.state("l2k"), 1, 1))
                p.sti(S.state("jk") - S.state("l2k"), 1, 3)
                one(p, ("+", 6, 6, 4))
                one(p, ("+", 1, 1, 4), ("stk", S.state("kg") - S.state("l2k"), 1, 6))
                one(p, ("pass", 3, 3), ("st2", 1, 2))
            hw_loop(p, 13, partial, 6)

    def clean(self) -> None:
        """the phases, levels, last samples and walks from 0, the decays from 1"""
        p = self.p
        order = S.STATE
        at = order.index("ph")
        assert order[at:at + 3] == ("ph", "amp", "s")
        p.fconst(1, 0.0)
        p.fconst(2, 1.0)
        for name, r, words in (("ph", 1, 3 * N), ("walk", 1, N), ("lvl", 2, N)):
            self.point(1, "vba", S.state(name))

            def two(r: int = r) -> None:
                p.stpost(1, r)
                p.stpost(1, r)
            hw_loop(p, 13, two, words // 2)

    # -- a block ----------------------------------------------------------------------------------------------------------
    def hot_base(self) -> None:
        """BASE = the hot arrays' address: on 8 bytes, as a pair must lie (the area is placed on 4)"""
        p = self.p
        p.iconst(12, self.L.copy + 7)
        p.iconst(13, -8)
        p.iop(12, 12, "AND", 13)
        p.st(self.L.C[BASE], 12)

    def render(self) -> None:
        P = self.program
        assert 4 * S.WORDS + 4 <= self.L.fl.hot_end - self.L.copy
        self.hot_base()
        self.material()
        self.pitch_words()
        self.level_words()
        self.windows(HOT, HOT_B)
        self.ratios()
        self.walks()
        self.windows(HOT_S)
        self.shape_constants()
        self.over("pitch")
        self.cmp(self.e("DETH"), "LT", P.k(127.0), self.falling)
        self.both("form")
        self.over("level")
        self.voice_i2()
        self.cmp(self.e("EROD"), "GT", P.k(0.0), self.eroding)
        self.peaks()
        self.icmp(self.ci("fend"), "NE", 0, self.ended, self.sounding)

    def ended(self) -> None:
        self.iset(self.V("on"), 0)
        self.zeros()

    def eroding(self) -> None:
        p = self.p
        for name, x in (("start", 0x2545F491), ("ones", 0xFFFFFFFF), ("thr0", -1.0), ("p24", 2.0 ** -24), ("b40", 2.0 ** 40)):
            self.fixed(S.const(name), x)
        self.worked(S.const("ckey"), "ckey")
        self.worked(S.const("thr"), "thr")
        i, k = S._hot(S.const("thr0"))         # (-1 in the first partial's lane alone)
        p.sti(k + 1, i, 0)
        self.over("erode")
        self.voice_i2()

    def falling(self) -> None:
        for name, x in (("k035", 0.35), ("seed", 0x7EF311C7), ("two", 2.0), ("fs", self.program.FS), ("ln", self.program.LN_60DB),
                        ("nl2e", -float(self.program.OP.LV.LOG2E)), ("huge", 2.0 ** 60)):
            self.fixed(S.const(name), x)
        for name in ("tilt", "t60s", "atk"):
            self.worked(S.const(name), name)
        self.over("fall")

    def ratios(self) -> None:
        """each partial's log2 ratio from the two materials' rows (DDR), MRPH's and FLOW's offsets"""
        p, C, P = self.p, self.L.C, self.program
        for name, k in (("fr", 0), ("spread", 1)):
            p.ld(0, C[name])
            i, at = S._hot(S.CONST_A + k)
            p.sti(at, i, 0)
        p.ld(12, C["mrow"])
        p.seti(1, 12)
        self.homes("ratios")
        K.emit(p, body_of("ratios"))
        self.worked(S.const("mg"), "mg")

        def morph() -> None:
            self.fixed(S.CONST_A, float(P.LV.MRPH_DEPTH))
            for i, word in ((1, "maof"), (2, "mbof")):
                p.ld(12, C["vba"])
                p.ld(11, C[word])
                p.iop(12, 11, "+", 12)
                p.seti(i, 12)
            self.both("morph")
            self.voice_i2()
        self.icmp(self.ci("moving"), "NE", 0, morph)

    def walks(self) -> None:
        """the pitch's noise: a number a partial (the first partial's walk is used nowhere: 0)"""
        p = self.p
        self.ld(0, self.Vi("rng"))
        for j in range(N):
            rides = []
            if j > 1:
                i, k = S._hot(S.lane("noise", (j - 1) % 6) + (j - 1) // 6)
                rides = [("stk", k, i, 2)]
            self.draw(0, 1, *rides)
            one(p, ("flt", 2, 0))
        i, k = S._hot(S.lane("noise", 5) + 1)
        p.sti(k, i, 2)
        self.st(self.Vi("rng"), 0)
        p.fconst(2, 0.0)
        i, k = S._hot(S.lane("noise"))
        p.sti(k, i, 2)

    def shape_constants(self) -> None:
        P = self.program
        LV, F = P.LV, float
        for name, x in zip(S.EXP2, P.OP.EXP2_C[:0:-1]):
            self.fixed(S.const(name), F(x))
        for name, x in (("one", 1.0), ("zero", 0.0), ("incmax", F(LV.INC_MAX)), ("ib", F(LV.INV_BLOCK)), ("p31", 2.0 ** -31),
                        ("step", F(LV.WALK_STEP)), ("wk", F(LV.WALK_K)), ("dt", F(LV.DT)), ("nw0", 0.0), ("shift0", 0.0), ("m2885", -2.885),
                        ("m126", -126.0), ("b26", 2.0 ** 26)):
            self.fixed(S.const(name), x)
        for name in ("sprd", "iatk", "ow", "wsc", "f0", "shift", "nw", "nmass", "dens", "fo", "fw1", "fw2"):
            self.worked(S.const(name), name)
            if name in ("shift", "nw"):        # (its first pair: 0 in the first partial's lane)
                i, k = S._hot(S.const(name + "0") + 1)
                self.p.sti(k, i, 0)
        self.ld(0, self.V("t"))
        self.put(S.const("t"), 0)

    def peaks(self) -> None:
        """the loudest target, the sum of all (BED); decayed away, every partial born and past its attack: the voice ends"""
        p, C, P = self.p, self.L.C, self.program
        spots = [S._hot(S.lane("tgt", j % 6) + j // 6) for j in range(N)]
        for op, word in (("MAX", "amax"), ("+", "asum")):
            p.fconst(1, 0.0)
            p.ldi(2, spots[0][1], spots[0][0])
            for n in range(N):
                one(p, (op, 1, 1, 2), *([("ldk", 2, spots[n + 1][1], spots[n + 1][0])] if n + 1 < N else []))
            p.st(C[word], 1)
        p.iconst(0, 0)
        p.st(C["fend"], 0)
        self.set(self.c("tend"), self.c("sprd") + self.c("atk"))
        level = P.k(P.LV.END_LEVEL)
        self.cmp(self.e("DETH"), "LT", P.k(127.0), lambda: self.cmp(self.V("t"), "GT", self.c("tend"), lambda: self.cmp(
            self.c("amax"), "LT", level, lambda: (p.iconst(0, 1), p.st(C["fend"], 0)))))

    def sounding(self) -> None:
        p, C, P = self.p, self.L.C, self.program
        c, k = self.c, P.k
        self.fz(c("ia"))
        self.cmp(c("amax"), "LT", k(P.LV.END_LEVEL), None, lambda: self.set(c("ia"), P.recip(c("amax"))))
        self.sample_words()
        self.worked(S.const("ia"), "ia")
        self.over("ramps")
        p.iconst(0, 0)
        for word in ("fco", "fri", "fbe"):
            p.ld(1, C[word])
            p.iop(0, 0, "OR", 1)
        p.ifz(0, "NE", self.coupled, self.plain)
        self.keep()
        self.voice_i2()
        self.icmp(self.ci("fbe"), "NE", 0, self.bed)
        self.icmp(self.ci("fbl"), "NE", 0, self.blurring)
        self.output()
        self.clocks()

    # -- the samples ----------------------------------------------------------------------------------------------------------
    def tick_constants(self, coupled: bool) -> None:
        P = self.program
        values = [float(x) for x in P.OP.SIN_C[::-1]] + [float(P.OP.LV.TWO_PI), 0.5, -0.5]
        for n, x in enumerate(values):
            self.fixed(S.CONST_A + 2 * n, x)
        if coupled:
            for name, word in (("coh", "cohe"), ("rdry", "rdry"), ("rwet", "rwet")):
                self.worked(S.CONST_A + 2 * S.TICK.index(name), word)
            self.fixed(TERM_1, 1.5)
            self.set(self.c("x"), P.k(0.15) * self.c("asum"))
            self.worked(TERM_2, "x")

    def part(self, j: int) -> tuple:
        """a move: F2 = partial J's part of the sum"""
        i, k = S._hot(S.lane("p", j % 6) + j // 6)
        return ("ldk", 2, k, i)

    def add(self, j: int) -> None:
        """F8 = the sum with partial J's part, F2 the next one's"""
        one(self.p, ("+", 8, 8, 2), *([self.part(j + 1)] if j + 1 < N else []))

    def plain(self) -> None:
        """no partial hears another: the twelve, then their sum in order (from 0)"""
        p = self.p
        self.tick_constants(False)
        self.point(4, BASE, S.SAMPLES)

        def sample() -> None:
            self.both("plain")
            one(p, self.part(0))
            p.fconst(8, 0.0)
            for j in range(N):
                self.add(j)
            p.stpost(4, 8)
        hw_loop(p, 15, sample, self.program.BLOCK)

    def coupled(self) -> None:
        """COHE, RING or BED: each partial's partner's last sample is fetched for the next one"""
        p = self.p
        self.point(4, "vba", S.state("ptr"))
        for word in PARTNER:
            p.ldpost(0, 4)
            p.st(self.L.C[word], 0)
        self.fetch(S.lane("trel") - S.lane("s"), "rel")
        self.fetch(0, "g")
        self.wrap()
        self.tick_constants(True)
        self.point(4, BASE, S.SAMPLES)

        def sample() -> None:
            self.both("coupled")
            self.term()
            one(p, self.part(0))
            p.fconst(8, 0.0)
            self.fetch(0, "g", True)
            self.wrap()
            p.stpost(4, 8)
        hw_loop(p, 15, sample, self.program.BLOCK)

    def point_at(self, i: int, j: int) -> None:
        """I(i) = the address of partial J's partner's last sample"""
        p, L = self.p, self.L
        k = (L.C[PARTNER[j]] - L.base5) // 4
        assert -64 <= k <= 63
        p.e(f"I{i} = DM({k}, I5);")
        if p.run:
            p.i[i] = p.mem.get(p.i[5] + 4 * k)

    def fetch(self, k: int, into: str, summing: bool = False) -> None:
        """INTO = each partner's word K words from its last sample. A pointer is read some instructions before it is used (I1 and I2 take
        turns). SUMMING: the partials' sum and BED's term are done on the way"""
        p = self.p
        spots = [S._hot(S.lane(into, j % 6) + j // 6) for j in range(N)]
        term = [("*", 7, 9, 7), ("+", 1, 1, 7)] if summing else []
        self.point_at(1, 0)
        for j in range(N):
            if j < N - 1:
                self.point_at(2 - j % 2, j + 1)
            if summing:
                self.add(j)
            one(p, *term[:1], ("ldk", 4, k, 1 + j % 2))
            one(p, *term[1:], ("stk", spots[j][1], spots[j][0], 4))
            if term:
                p.sti(S.BED_TERM - S.SAMPLES, 4, 1)
            term = []

    def wrap(self) -> None:
        """s's first pair again after its last, the lanes changed over: RING's neighbours of the last pair"""
        for lane in (0, 1):
            i, k = S._hot(S.lane("s") + 1 - lane)
            self.p.ldi(4, k, i)
            i, k = S._hot(S.lane("wrap") + lane)
            self.p.sti(k, i, 4)

    def term(self) -> None:
        """what BED's noise multiplies at this sample, (1.5 s0) amp0 + (0.15 asum) s1: F1 the first product, F9 and F7 the second's factors
        (`fetch` ends it)"""
        def word(r: int, at: int) -> tuple:
            i, k = S._hot(at)
            return ("ldk", r, k, i)
        p = self.p
        one(p, word(1, S.lane("s")))
        one(p, word(5, TERM_1))
        one(p, ("*", 1, 5, 1), word(6, S.lane("amp")))
        one(p, ("*", 1, 1, 6), word(7, S.lane("s", 1)))
        one(p, word(9, TERM_2))

    def keep(self) -> None:
        """the phases, levels and last samples back into the voice"""
        p = self.p
        mid = S.state("ph") + S.WINDOW
        self.point(2, "vba", mid)

        def body() -> None:
            for name in ("ph", "amp", "s"):
                for j in range(S.PAIRS):
                    i, k = S._hot(S.lane(name, j))
                    p.ldi(j, k, i)
                for j in range(S.PAIRS):
                    p.sti(S.state(name, j) - mid, 2, j)
        dual(p, body)

    # -- after the sum -----------------------------------------------------------------------------------------------------------
    def bed(self) -> None:
        """y + (bed noise) term, a number of the voice's noise a sample"""
        p = self.p
        self.ld(0, self.Vi("rng"))
        self.point(1, BASE, S.SAMPLES)
        self.point(2, BASE, S.BED_TERM)
        p.iconst(3, -31)
        p.ld(4, self.L.C["bed"])

        def sample() -> None:
            self.draw(0, 1, ("ld", 5, 2), ("ldk", 6, 0, 1))
            one(p, ("fby", 2, 0, 3))
            one(p, ("*", 2, 4, 2))
            one(p, ("*", 2, 2, 5))
            one(p, ("+", 6, 6, 2))
            one(p, ("st", 1, 6))
        hw_loop(p, 15, sample, self.program.BLOCK)
        self.voice_i2()
        self.st(self.Vi("rng"), 0)

    def packed(self, loop: str) -> Callable[[], None]:
        """LOOP over the block with its samples through one index register (its count in R15)"""
        i, words = {"blur": (1, 1), "out": (2, 2)}[loop]
        body, every = K.stepped(body_of(loop), i, words), PLAN[loop].every
        self.p.iconst(S.COUNT, K.loop_count(body, every))

        def run() -> None:
            self.homes(loop)
            K.loop(self.p, body, every, S.COUNT)
        return run

    def blurring(self) -> None:
        p, C = self.p, self.L.C
        self.point(1, BASE, S.SAMPLES)
        self.point(HOT_B, BASE, S.BLUR_AT)
        at = {n: k for k, n in enumerate(S.BLUR)}
        for j in range(8):
            self.ld(0, self.V("ap", j))
            p.sti(at[f"ap{j}"], HOT_B, 0)
        for name in S.BLUR[8:]:
            p.fconst(0, 0.0) if name == "zero" else p.ld(0, C[name])
            p.sti(at[name], HOT_B, 0)
        self.packed("blur")()
        for j in range(8):
            p.ldi(0, at[f"ap{j}"], HOT_B)
            self.st(self.V("ap", j), 0)

    def output(self) -> None:
        """LEV, DRV, the clip, into the slot's buffer"""
        p, P = self.p, self.program
        self.windows(HOT_S)
        edge = float(P.np.nextafter(P.F(3.0), P.F(0.0)))
        for name, x in (("k27", 27.0), ("k9", 9.0), ("k3", 3.0), ("km3", -3.0), ("seed", 0x7EF311C7), ("two", 2.0), ("one", 1.0),
                        ("mone", -1.0), ("edge", edge), ("big", 2.0 ** 23)):
            self.fixed(self.out_at(name), x)
        self.worked(self.out_at("lev"), "lev")

        def drive() -> None:
            self.windows(HOT_S)
            self.worked(self.out_at("push"), "gdr")
            self.worked(self.out_at("back"), "dnorm")
            self.rt("st_out", self.out)
            self.windows(HOT_S)
            self.fixed(self.out_at("lev"), 1.0)
        self.icmp(self.ci("fdr"), "NE", 0, drive)
        self.windows(HOT_S)
        self.fixed(self.out_at("push"), float(P.F(1.1)))
        self.fixed(self.out_at("back"), float(P.LV.OUT_GAIN))
        self.rt("st_out", self.out)
        self._slot_word(P.BUFFERS)
        p.ldi(12, 0, 1)
        p.seti(1, 12)
        self.point(4, BASE, S.SAMPLES)

        def two() -> None:
            p.ldpost(0, 4)
            p.ldpost(13, 4)
            p.stpost(1, 0)
            p.stpost(1, 13)
        hw_loop(p, 15, two, P.BLOCK // 2)
        self.voice_i2()

    @staticmethod
    def out_at(name: str) -> int:
        return S.CONST_B + 2 * S.OUT.index(name)

    def out(self) -> None:
        p = self.p
        self.point(2, BASE, S.SAMPLES)
        self.point(HOT_B, BASE, S.CONST_B)
        run = self.packed("out")
        dual(p, run, loops=True, count=S.COUNT)
