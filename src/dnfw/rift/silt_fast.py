# SPDX-License-Identifier: AGPL-3.0-or-later
"""SILT's samples written again for the same words in fewer instructions (ours; DN2-Rift's silt.program stays as it is).

DN2-Rift runs a sample at a time: the material, the players, the tail, every value read from its word and written back. Here
four samples go through each stage before the next stage starts, in packed code (silt_graphs.py) that keeps its values in
registers: the noise and what else is worked out ahead, the material (silt_materials.py), each player, the tail. The voice
asks the clock every eight samples as before (silt.program deadline), so a voice that is stopped has its state, its output and its
fade as before.

The code's size counts too: it needs one unbroken run of L2 in the lamp file. So only what the dearest panel runs (SILT's material, the
players, the ensemble's cloud, the tail) and FIBER's plain string go four samples at a time; SKIN, FLUID, SWARM's cloud, a stiff string
and the high passes go one at a time through the same stages (`_stepped`), and SKIN and FLUID share their windows and their pulse. All of
it four at a time takes 18 KB more and saves the dearest panel nothing; two at a time throughout is 3 KB smaller and 7 % dearer there.

Each stage's words lie in 64-word windows round an I register, in the hot area's words that only the samples used (`placed`,
`_places`): it stays as large. A window is filled at the block's start and the voice's words are put back at its end."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import fastlib as FL
from . import pack
from . import silt_graphs as SG
from .fastlib import FLOAT_31, NEG0, RECIP_SEED
from .perc.dsl import imm
from .silt import live as LV
from .silt import program as SP
from .silt_materials import Materials

N = SG.N
VO = SP.VOICE
PLAYERS = 4                                            # at most (live.QN_MASS, QN_SOLO)

# the hot words by when they are last read (`placed`): BUSY during the samples; LATE to fill the material's window and those after it;
# EARLY to fill the players' and the tail's; the others only by DN2-Rift's own samples
BUSY = ("cnt0 cnt1 cnt2 crk ckone dead db dn fadeo lnb m2 nsec outp pth pw0 kk px press vba vcur c06 pp4 sgn_p avadd").split()
LATE = ("slope offset lossm p4 fapc tgt ar scr a_hp air lpc Lsk a_lp apc gsk nlk inlk b1 b2c b3 mass fl_L fl_a fl_apc gfl drate imp breakup "
        "av_dec prate_fs bdec hk g3 skd stress ens prate").split()
EARLY = ("sl11 ym mixf voices cK fa1 fa2 fa3 fm06 form ta ra bodyk rp sA snap ghold imp_sub stk stiff rpn psc att rel nm").split()
OWN = ("vb rec wb wk pi pn gcnt hold rp sA rpn psc snap pa hpch ghold imps stk sq spl swarm stiff mat bk bj").split()
SHARED = {"burst": "hold", "nm": "ghold", "skd": "hpch", "upto": "gcnt", "done": "hold", "aval": "sq", "gated": "ghold", "drip": "stiff"}
FIRST, WORDS = 30, 155                                 # the hot words' first (after the routines' and the leaves'), and how many
CLOUD_AT = FIRST + len(BUSY) + len(OWN)
ARRAYS = CLOUD_AT + 16


def placed(L: Any) -> dict[str, int]:
    """the Layout's words with the hot ones in our order: the same places, the busy ones within I5's reach"""
    hot = {n: a for n, a in L.C.items() if L.scratch + 4 * FIRST <= a < L.scratch + 4 * (FIRST + WORDS)}
    late, early = ([n for n in names if n in hot] for names in (LATE, EARLY))
    rest = sorted(set(hot) - {*BUSY, *late, *early})
    own, rest = rest[:len(OWN) + 16], rest[len(OWN) + 16:]
    assert len(hot) == WORDS and {*BUSY} <= {*hot} and len(late) <= 40, (len(hot), len(late))
    late += rest[:40 - len(late)]
    rest = rest[40 - len([n for n in LATE if n in hot]):]
    order = [*BUSY, *own, *late, *early, *rest]
    assert len(order) == len(set(order)) == WORDS
    return {**L.C, **{n: L.scratch + 4 * (FIRST + k) for k, n in enumerate(order)}}


class Samples(Materials):
    """SG's samples()"""

    def __init__(self, p: Any, L: Any) -> None:
        L.C = placed(L)
        super().__init__(p, L)

    # -- where things are ------------------------------------------------------------------------------------------------
    def _places(self) -> None:
        """the windows' middles (their I registers' values) and our single words"""
        A = self.L.A

        def at(word: int) -> int:
            return self.L.scratch + 4 * word
        assert ARRAYS + 40 <= FIRST + WORDS and A["mir"] == at(FIRST + WORDS) and A["pl"] == A["mir"] + 4 * 132 and \
            A["bc"] == A["pl"] + 4 * 88
        own = FIRST + len(BUSY)
        self.WD = {n: at(own + k) for k, n in enumerate(OWN)}
        self.WD |= {n: self.WD[m] for n, m in SHARED.items()}
        self.cl = at(CLOUD_AT)
        self.w1 = at(ARRAYS + 32)                      # the arrays, then FIBER's words
        self.wm = at(ARRAYS + 40 + 32)                 # another material's
        self.w2 = at(ARRAYS + 104 + 32)                # the players'
        self.w3 = at(ARRAYS + 168 + 32)                # the tail's
        self.ex = at(ARRAYS + 232)                     # what hits SILT's modes 2..5; else the noise's
        self.fs, self.hs = self.ex, self.ex + 4 * 32
        self.recs = self.ex + 4 * 48                   # the players' records
        self.wp = self.w3 + 4 * SG.W3["more"]          # SILT's more
        assert self.w3 + 4 * (SG.W3["g3"] + 1) <= A["pl"] <= self.recs - 4 * 26 and \
            self.recs + 4 * PLAYERS * len(SG.REC) <= self.L.words_end

    def _fill(self, base: int, win: SG.Win, items: dict[str, Any]) -> None:
        """the window's words: a number, ("w", word), a block word's name, ("v", a voice's word, which), ("a", address) or an expression"""
        p = self.p
        next_at: int | None = None
        held: Any = None
        for name, k in win.at.items():
            if name not in items:
                continue
            x = items[name]
            known = isinstance(x, (float, str, tuple))
            if not known or x != held:
                if isinstance(x, float):
                    p.fconst(0, x)
                elif isinstance(x, str):
                    p.ld(0, self.L.C[x])
                elif not known:
                    self.ev(SP.w(x), 0)
                elif x[0] == "w":
                    p.iconst(0, x[1])
                elif x[0] == "v":
                    p.ldi(0, VO[x[1]] + (x[2] if len(x) > 2 else 0), 2)
                else:
                    p.ld(0, x[1])
                held = x if known else None
            if next_at != k:
                self._at(1, base + 4 * k)
            p.stpost(1, 0)
            next_at = k + 1
        assert items.keys() <= win.at.keys(), items.keys() - win.at.keys()

    def _same(self, at: int, n: int, word: int) -> None:
        p = self.p
        self._at(1, at)
        p.iconst(0, word)
        for _ in range(n):
            p.stpost(1, 0)

    def _at(self, ireg: int, addr: int) -> None:
        """I<ireg> = ADDR, in one instruction"""
        p = self.p
        p.e(f"I{ireg} = {imm(addr)};")
        if p.run:
            p.i[ireg] = addr

    def _run(self, name: str) -> None:
        self.p.call("k_" + name, lambda: pack.emit(self.p, SG.code(name)))

    def _stepped(self, name: str, moving: tuple[int, ...], arrays: int | None = None) -> None:
        """a one-sample graph for each of the N samples, its MOVING I registers a word on after each; ARRAYS: I0 is set to
        its word of them (I0 and I3 are never moved: the program's rule)"""
        p, count = self.p, self.WD["bk"]

        def one() -> None:
            if arrays is not None:
                p.ld(9, count)
                p.lsh(9, 9, 2)
                p.iconst(12, arrays + 4 * N)
                p.iop(12, 12, "-", 9)
                p.seti(0, 12)
            self._run(name)
            for i in moving:
                p.ldpost(0, i)
        p.loop(count, N, one)

    def _keep(self, word: str, r: int) -> None:
        self.p.st(self.WD[word], r)

    def _o(self, name: str) -> Any:
        return SP.Mv("a", self.WD[name])

    # -- a block ---------------------------------------------------------------------------------------------------------
    def read_knobs(self) -> None:
        FL.read_records(self, SP.NK, SP.TAB["KREC"][0])

    def players_copy(self, out: bool) -> None:
        """(the players' words go to their records: _records)"""

    def samples(self) -> None:
        from . import genie as GN
        p, C = self.p, self.L.C
        self._places()
        self._ready()
        cold, p.cold = p.cold, None                    # (I0 is a line's from here on)
        p.iconst(0, 0)
        p.st(C["dead"], 0)
        p.iconst(0, SP.BLOCK)
        p.st(C["cnt0"], 0)
        p.loop(C["cnt1"], SP.BLOCK // N, self._part_of)
        p.ld(12, self.WD["vb"])
        p.seti(2, 12)
        p.cold = cold
        GN.cold_window("SILT", p, self.L, 12)
        self._put_back()
        self._ends()

    def _ends(self) -> None:
        """what follows the samples (silt.program samples): the deadline's count, a voice gone wild, the rest"""
        p, V, FP_ = self.p, self.V, SP.FP_
        assert SP.DEADLINE and FP_.DEAD_RESUME

        def met() -> None:
            self.ld(8, V("dz"))
            p.iconst(12, 1)
            p.iop(8, 12, "+", 8)
            self.st(V("dz"), 8)
            self.icmp(V("dz"), "GE", FP_.DEAD_RUN, lambda: (self.iset(V("rest"), 1), self.iset(V("clear_at"), 0)))
        self.icmp(self.ci("dead"), "NE", 0, met, lambda: self.iset(V("dz"), 0))

        def blown() -> None:
            self.zeros()
            self.fresh()
            self.iset(V("clear_at"), 0)
            self.clean_out()
        p.ld(0, self.w3 + 4 * SG.W3["sum"])            # (a word past any number stays one in the sum)
        p.iconst(1, 0x7F800000)
        p.iop(2, 0, "AND", 1)
        p.if_(2, "EQ", 1, blown, kind="i")
        self.icmp(V("gate"), "EQ", 0,
                  lambda: self.cmp(V("amp"), "LT", SP.k(LV.REST_AMP), lambda: self.iset(V("rest"), 1)))

    def _part_of(self) -> None:
        p, C = self.p, self.L.C
        self.clock()
        p.ld(0, C["dead"])
        p.ifz(0, "EQ", self._alive, self._fading)
        p.ld(13, C["outp"])
        p.iconst(12, 4 * N)
        p.iop(13, 12, "+", 13)
        p.st(C["outp"], 13)
        p.ld(8, C["cnt0"])
        p.iconst(12, N)
        p.iop(8, 8, "-", 12)
        p.st(C["cnt0"], 8)

    def clock(self) -> None:
        """(emitted only: the model has no clock)"""
        if not self.p.run:
            self.deadline()

    def _fading(self) -> None:
        """the rest of a stopped block: the last sample out, halved each sample"""
        p, C = self.p, self.L.C
        p.ld(12, C["outp"])
        p.seti(1, 12)
        p.ld(0, C["dl"])
        p.fconst(1, 0.5)
        p.loop_r(8, N, lambda: (p.fop(0, 0, "*", 1), p.stpost(1, 0)))
        p.st(C["dl"], 0)

    # -- the block's words -----------------------------------------------------------------------------------------------
    def _ready(self) -> None:
        p, C, V, c, k = self.p, self.L.C, self.V, self.c, SP.k
        self.icmp(V("gate"), "NE", 0, lambda: (self.set(c("ta"), k(1.0)), self.set(c("ra"), k(0.01))),
                  lambda: (self.fz(c("ta")), self.set(c("ra"), k(0.0004))))
        self.set(c("fm06"), k(1.0) - c("form") * k(0.6))
        self._slot_word_at(SP.BUFFERS)
        p.ldi(0, 0, 1)
        p.st(C["outp"], 0)
        for name, word in (("vb", "vba"), ("rp", "rp"), ("sA", "sA"), ("snap", "snap"), ("ghold", "ghold"), ("imps", "imp_sub"),
                           ("stk", "stk"), ("stiff", "stiff")):
            p.ld(0, C[word])
            self._keep(name, 0)
        for name, word in (("mat", "L4"), ("wb", "wb"), ("wk", "wk"), ("pi", "p_i"), ("pn", "p_n"), ("gcnt", "g_cnt"),
                           ("hold", "g_hold"), ("pa", "p_a"), ("sq", "sq")):
            self.ld(0, V(word))
            self._keep(name, 0)
        self.fill_pulse()
        self.fill_players()
        self.fill_tail()
        self.fill_material()
        self._records()
        self.fill_noise()
        self.fill_sine()
        self.fill_cloud()
        self.icmp(self.ci("ckone"), "NE", 0, lambda: p.fconst(0, 1.0), lambda: p.fconst(0, 0.0))
        p.st(self.w2 + 4 * SG.W2["ck"], 0)

    def _slot_word_at(self, base: int) -> None:
        """I1 = BASE + 4 the slot"""
        p = self.p
        p.ld(9, self.L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, base)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)

    def fill_pulse(self) -> None:
        """a strike's pulse: its rate and level (silt.program pconst)"""
        p, C, V, c, k = self.p, self.L.C, self.V, self.c, SP.k

        def pulse() -> None:
            self.ld(0, V("p_n"))
            p.iconst(12, 0)
            p.float_(0, 0, 12)
            p.st(C["pn"], 0)
            self.set(self._o("rpn"), SP.recip(c("pn")))
            self.set(self._o("psc"), V("p_a") * SP.sqrt(k(8.0) * self._o("rpn")))
        self.ld(0, V("p_i"))
        self.ld(1, V("p_n"))
        p.if_(0, "LT", 1, pulse, kind="i")

    def _records(self) -> None:
        """each player's record (SG.REC), its rows and its words of the voice; its line's word before the first read one"""
        p, C = self.p, self.L.C

        def row(name: str) -> int:
            return 8 * SP.PLA.index(name)

        def one() -> None:
            p.seti(3, 11)
            p.seti(4, 10)
            p.ldi(1, row("sper"), 4)
            p.trunc(2, 1)
            p.iconst(12, 0)
            p.float_(3, 2, 12)
            p.fop(4, 1, "-", 3)
            p.stpost(1, 4)                             # fr
            p.ldi(0, row("sbt"), 4)
            p.ldi(7, row("lb"), 4)
            p.ldi(9, row("isk"), 4)
            p.stpost(1, 0)
            for w in ("slp", "sbow", "sdx", "sdy"):
                p.ldi(0, VO[w], 3)
                p.stpost(1, 0)
            p.ldi(5, VO["sw"], 3)
            p.iop(8, 5, "-", 2)
            p.dec(8)
            p.iconst(12, LV.NSL)
            p.ifz(8, "LT", lambda: p.iop(8, 8, "+", 12))
            p.lsh(8, 8, 2)
            p.iop(8, 8, "+", 7)
            p.seti(4, 8)
            p.ldi(0, 0, 4)
            p.stpost(1, 0)                             # pc
            p.stpost(1, 5)                             # sw
            p.ldi(0, VO["scnt"], 3)
            p.stpost(1, 0)
            p.stpost(1, 2)                             # del
            p.stpost(1, 7)                             # lb
            p.stpost(1, 9)                             # isk
            p.iconst(0, NEG0)
            p.stpost(1, 0)                             # ad2
            p.stpost(1, 0)
            p.iconst(12, 4)
            p.iop(11, 11, "+", 12)
            p.iop(10, 10, "+", 12)

        def some() -> None:
            p.st(C["cnt2"], 0)
            self._at(1, self.recs)
            p.ld(11, C["vba"])
            p.iconst(10, self.L.A["pl"])
            self.ivloop("cnt2", one)
        p.ld(0, C["nsec"])
        p.ifz(0, "NE", some)

    def fill_players(self) -> None:
        """the players' window, but its arrays"""
        p, C, W2 = self.p, self.L.C, SG.W2
        self._fill(self.w2, W2, {"lpc": "lpc", "k996": 0.996, "k995": 0.995, "ar": "ar", "sl11": "sl11", "offset": "offset", "one": 1.0,
                                 "two": 2.0, "ntwo": -2.0, "seed": ("w", RECIP_SEED), "c05": 0.05, "c60": 60.0, "zero": 0.0})

        def levels(ym: Any, ma: Any, mb: Any, da: Any, db: Any) -> None:
            self._fill(self.w2, W2, {"ym": ym, "ma": ma, "mb": mb, "da": da, "db": db})

        def some() -> None:
            self.icmp(self.V("L4", 2), "NE", 0, lambda: levels("ym", 1.6, "mixf", 0.3, 1.0), lambda: levels(1.0, 0.6, "voices", 0.03, "cK"))
        p.ld(0, C["nsec"])
        p.ifz(0, "NE", some, lambda: self._fill(self.w2, W2, {"ym": 1.0, "ma": 1.0, "mb": 1.0}))
        self._same(self.w2 + 4 * W2["ad"], N, NEG0)
        self._same(self.w2 + 4 * W2["cv"], N, NEG0)

    def fill_tail(self) -> None:
        A, W3 = self.L.A, SG.W3
        top = float(SG.FL.TANH_TOP)
        items: dict[str, Any] = {**{n: n for n in ("fa1", "fa2", "fa3", "fm06", "form", "ta", "ra", "bodyk")}, "c18": 1.8, "c4": 4.0, "up": 0.02,
                                 "down": 0.0015, "c06": 0.6, "top": top, "ntop": -top, **{n: float(x) for n, x in SG.TANH.items()}, "one": 1.0,
                                 "two": 2.0, "seed": ("w", RECIP_SEED), "c15": 1.5, "fm1": ("v", "fm1"), "fm2": ("v", "fm2"),
                                 "env": ("v", "env_e"), "amp": ("v", "amp"), "sum": 0.0}
        for m in range(4):
            items |= {f"b0{m}": ("v", "body", 2 * m), f"b1{m}": ("v", "body", 2 * m + 1), f"c{m}": ("a", A["bc"] + 4 * m),
                      f"s{m}": ("a", A["bs"] + 4 * m), f"g{m}": float(LV.BGN[m])}
        self._fill(self.w3, W3, items)

    def fill_sine(self) -> None:
        """half a sine's words, for a pulse, a strike or a bubble"""
        p, WD = self.p, self.WD

        def fill() -> None:
            self._fill(self.hs, SG.HS, {n: float(x) for n, x in SG.SINE.items()})
        p.ld(0, WD["stk"])
        p.ld(8, WD["pi"])
        p.ld(9, WD["pn"])
        p.if_(8, "LT", 9, lambda: p.iconst(0, 1), kind="i")
        p.ld(8, WD["mat"])
        p.iconst(9, 3)
        p.if_(8, "EQ", 9, lambda: p.iconst(0, 1), kind="i")
        p.ifz(0, "NE", fill)

    def fill_cloud(self) -> None:
        """swarm: 0 no cloud, 1 SWARM's, 2 the ensemble's; the cloud's window"""
        V, c, k = self.V, self.c, SP.k

        def flag(v: int) -> None:
            self.p.iconst(0, v)
            self._keep("swarm", 0)

        def fill(more: float, **state: str) -> None:
            self._fill(self.cl, SG.CLOUD, {
                "m31": ("w", FLOAT_31), "half": 0.5, "c8": 8.0, "more": more, "prate": c("prate") * k(1.0 / 48000.0),
                "badd": k(0.5) * (k(0.3) + c("cohe")), "c15": 1.5, "bdec": k(0.9995) - (k(1.0) - c("cohe")) * k(0.002),
                "hk": k(0.05) + k(0.4) * c("part"), "c12": 0.12, "g3": k(0.3) + c("grain"), "dm": c("dens") - k(0.25), "c133": 1.0 / 0.75,
                **{n: ("v", v) for n, v in state.items()}})
        flag(0)
        self.icmp(V("L4", 2), "EQ", 3, lambda: (fill(0.2, b="burst"), flag(1)))
        self.icmp(c("ens"), "NE", 0, lambda: self.cmp(c("dens"), "GT", k(0.25), lambda: (fill(0.1, rs2="rs2", b="cl_b", hp="cl_hp"), flag(2))))

    def _back(self, base: int, win: SG.Win, words: dict[str, Any]) -> None:
        """the window's words to the voice's (I2): a name, or (a name, which)"""
        self._at(1, base)
        for name, v in words.items():
            self.p.ldi(0, win[name], 1)
            self.p.sti(VO[v[0]] + v[1] if isinstance(v, tuple) else VO[v], 2, 0)

    def _put_back(self) -> None:
        """the voice's words the samples changed (I2 the voice)"""
        p, WD, C = self.p, self.WD, self.L.C
        self._back(self.w3, SG.W3, {"fm1": "fm1", "fm2": "fm2", "env": "env_e", "amp": "amp",
                                    **{f"b{i}{m}": ("body", 2 * m + i) for m in range(4) for i in range(2)}})
        for name, word in (("wb", "wb"), ("pi", "p_i")):
            p.ld(0, WD[name])
            p.sti(VO[word], 2, 0)
        self.icmp(self._o("swarm"), "EQ", 2, lambda: self._back(self.cl, SG.CLOUD, {"b": "cl_b", "hp": "cl_hp", "rs2": "rs2"}))
        self.icmp(self._o("swarm"), "EQ", 1, lambda: self._back(self.cl, SG.CLOUD, {"b": "burst"}))
        self.put_back_material()

        def one() -> None:
            p.seti(3, 11)
            p.seti(4, 10)
            for w in ("slp", "sbow", "sdx", "sdy", "sw", "scnt"):
                p.ldi(0, SG.REC[w], 3)
                p.sti(VO[w], 4, 0)
            p.iconst(12, 4 * len(SG.REC))
            p.iop(11, 11, "+", 12)
            p.iconst(12, 4)
            p.iop(10, 10, "+", 12)

        def some() -> None:
            p.st(C["cnt2"], 0)
            p.iconst(11, self.recs)
            p.ld(10, C["vba"])
            self.ivloop("cnt2", one)
        p.ld(0, C["nsec"])
        p.ifz(0, "NE", some)

    # -- N samples -------------------------------------------------------------------------------------------------------
    def _alive(self) -> None:
        self.material()
        self._players()
        self._tail()

    def _sine(self, first: int, rate: str, scale: str, into: int) -> None:
        """into: scale sin(pi (F<first> + j) rate), N words; uses R0, R12, I1, I2"""
        p, WD = self.p, self.WD
        self._at(2, self.hs)
        p.sti(SG.HS["f0"], 2, first)
        for word, name in (("rate", rate), ("scale", scale)):
            p.ld(0, WD[name])
            p.sti(SG.HS[word], 2, 0)
        self._at(1, into)
        self._run("sine")

    def _wrap(self, r: int, n: int) -> None:
        """R<r> (0..2n - 1) inside the line of N words. Uses R12"""
        p = self.p
        p.iconst(12, n)
        p.if_(r, "GE", 12, lambda: p.iop(r, r, "-", 12), kind="i")

    def _behind(self, r: int, w: int, d: int, n: int) -> None:
        """R<r> = the word R<d> behind R<w> in a line of N. Uses R12"""
        p = self.p
        p.iop(r, w, "-", d)
        p.iconst(12, n)
        p.ifz(r, "LT", lambda: p.iop(r, 12, "+", r))

    def _word_at(self, ireg: int, r: int, base: int) -> None:
        """I = R<base> + 4 R<r>. Uses R8"""
        p = self.p
        p.lsh(8, r, 2)
        p.iop(8, 8, "+", base)
        p.seti(ireg, 8)

    def _on(self, word: str, n: int) -> None:
        """a write place of the bridge's or the nut's line, N words on"""
        p = self.p
        p.ld(8, self.WD[word])
        p.iconst(12, n)
        p.iop(8, 8, "+", 12)
        self._wrap(8, LV.NBR)
        self._keep(word, 8)

    def _each(self, one: Callable[[], None]) -> None:
        """ONE for each of the N samples, `kk` its number x 4"""
        p, C = self.p, self.L.C
        p.iconst(0, 0)
        p.st(C["kk"], 0)

        def body() -> None:
            one()
            p.ld(9, C["kk"])
            p.iconst(12, 4)
            p.iop(9, 9, "+", 12)
            p.st(C["kk"], 9)
        p.loop(self.WD["bk"], N, body)

    def _slot(self, slots: dict[str, int], win: SG.Win, names: tuple[str, ...], base: int, into: bool) -> None:
        """this sample's words of the arrays NAMES to the one-sample graph's places (INTO), or back"""
        p = self.p
        p.ld(9, self.L.C["kk"])
        p.iconst(12, base)
        p.seti(3, 12)
        p.iop(12, 9, "+", 12)
        p.seti(4, 12)
        for n in names:
            a, b = (win[n], 4), (slots[n], 3)
            (k0, i0), (k1, i1) = (a, b) if into else (b, a)
            p.ldi(0, k0, i0)
            p.sti(k1, i1, 0)

    # -- the players -----------------------------------------------------------------------------------------------------
    def _players(self) -> None:
        p, C = self.p, self.L.C
        p.ld(0, C["nsec"])
        p.ifz(0, "NE", self._some_players)

    def _some_players(self) -> None:
        p, C, WD = self.p, self.L.C, self.WD
        self._at(2, self.w2)
        self._at(3, self.w1)
        p.ld(0, C["pth"])
        p.iconst(12, 1)
        p.if_(0, "NE", 12, lambda: p.ifz(0, "EQ", lambda: self._run("drive1"), lambda: self._run("drive0")), kind="i")
        p.iconst(0, 0)
        self._keep("spl", 0)

        def split() -> None:                           # the split strike: a block's first six samples, a bowed player
            p.ld(0, C["cnt0"])
            p.iconst(1, SP.BLOCK - 6)
            p.if_(0, "GT", 1, lambda: (p.iconst(0, 1), self._keep("spl", 0)), kind="i")
        self.icmp(self.ci("pth"), "EQ", 1, lambda: self.cmp(self._o("imps"), "GT", SP.k(0.0), split))
        p.ld(0, C["nsec"])
        p.st(C["cnt2"], 0)
        p.iconst(0, self.recs)
        self._keep("rec", 0)

        def one() -> None:
            p.ld(0, WD["stk"])
            p.ld(1, WD["spl"])
            p.iop(0, 0, "OR", 1)
            p.ifz(0, "NE", self._struck)
            self._player()
            p.ld(9, WD["rec"])
            p.iconst(12, 4 * len(SG.REC))
            p.iop(9, 9, "+", 12)
            self._keep("rec", 9)
        self.ivloop("cnt2", one)

    def _struck(self) -> None:
        """the player's strike (or -0) into ad: sA sin(pi n rp), n its count from 1 on"""
        p, C, WD = self.p, self.L.C, self.WD
        at = self.w2 + 4 * SG.W2["ad"]
        p.ld(12, WD["rec"])
        p.seti(2, 12)
        p.ldi(8, SG.REC["scnt"], 2)
        p.ld(9, C["pw0"])
        p.ld(0, WD["stk"])
        p.ifz(0, "EQ", lambda: p.ipass(8, 9))          # (only split: the count stands)

        def none() -> None:
            self._at(1, at)
            p.iconst(0, NEG0)
            for _ in range(N):
                p.stpost(1, 0)

        def some() -> None:
            p.inc(8)
            p.iconst(12, 0)
            p.float_(1, 8, 12)
            self._sine(1, "rp", "sA", at)
            p.ld(12, WD["rec"])
            p.seti(2, 12)
            p.ldi(8, SG.REC["scnt"], 2)
            p.ld(9, C["pw0"])
            self._at(1, at)
            p.iconst(1, NEG0)
            p.iconst(4, 0)

            def ends() -> None:
                p.fpass(0, 1)

            def tick() -> None:
                p.inc(8)
                p.if_(8, "LE", 4, ends, kind="i")

            def one() -> None:
                p.ldi(0, 0, 1)
                p.if_(8, "LT", 9, tick, ends, kind="i")
                p.stpost(1, 0)
            p.loop_r(10, N, one)
            p.sti(SG.REC["scnt"], 2, 8)
        p.if_(8, "LT", 9, some, none, kind="i")

    def _player(self) -> None:
        """the player whose record `rec` names"""
        p, WD, REC = self.p, self.WD, SG.REC

        def load() -> None:                            # R4 its write place, R6 its read one, R9 its line
            p.ld(12, WD["rec"])
            p.seti(2, 12)
            p.ldi(4, REC["sw"], 2)
            p.ldi(2, REC["del"], 2)
            self._behind(6, 4, 2, LV.NSL)
            p.ldi(9, REC["lb"], 2)

        def point() -> None:
            self._word_at(0, 6, 9)
            self._word_at(1, 4, 9)

        def kernel(n: int) -> None:
            def way(inv: int) -> None:
                self.icmp(self.ci("pth"), "EQ", 1, lambda: self._run(f"ply{n}b{inv}"), lambda: self._run(f"ply{n}f{inv}"))
            self.icmp(self.ci("m2"), "NE", 0, lambda: way(1), lambda: way(0))

        def on(n: int) -> None:
            p.ldi(8, REC["sw"], 2)
            p.iconst(12, n)
            p.iop(8, 8, "+", 12)
            self._wrap(8, LV.NSL)
            p.sti(REC["sw"], 2, 8)

        def straight() -> None:
            point()
            self._at(3, self.w2)
            kernel(N)
            on(N)

        def each() -> None:
            def one() -> None:
                self._slot(SG.ONE2, SG.W2, ("pn", "ad", "sacc"), self.w2, True)
                load()
                self._split_one()
                point()
                self._at(3, self.w2)
                kernel(1)
                on(1)
                self._slot(SG.ONE2, SG.W2, ("sacc",), self.w2, False)
            self._each(one)
        load()
        p.iop(1, 4, "MAX", 6)
        p.iconst(12, LV.NSL - N)
        p.ld(0, WD["spl"])                              # (a split strike: one at a time, for its second word to add)
        p.ifz(0, "NE", lambda: p.iconst(1, LV.NSL))
        p.if_(1, "LE", 12, straight, each, kind="i")

    def _split_one(self) -> None:
        """ad2 = isk (1 - si / 6) for the block's first six samples, then -0. Leaves R4, R6, R9, I2"""
        p, C = self.p, self.L.C

        def split() -> None:
            p.ld(10, C["kk"])                          # (its number in the block)
            p.lsh(10, 10, -2)
            p.iconst(12, SP.BLOCK)
            p.iop(10, 10, "+", 12)
            p.ld(12, C["cnt0"])
            p.iop(10, 10, "-", 12)
            p.iconst(0, NEG0)
            p.iconst(12, 6)

            def early() -> None:
                p.iconst(12, 0)
                p.float_(1, 10, 12)
                p.fconst(0, 1.0 / 6.0)
                p.fop(1, 1, "*", 0)
                p.fconst(0, 1.0)
                p.fop(1, 0, "-", 1)
                p.ldi(0, SG.REC["isk"], 2)
                p.fop(0, 0, "*", 1)
            p.if_(10, "LT", 12, early, kind="i")
            p.sti(SG.REC["ad2"], 2, 0)
        p.ld(0, self.WD["spl"])
        p.ifz(0, "NE", split)

    # -- the tail --------------------------------------------------------------------------------------------------------
    def _tail(self) -> None:
        p, C = self.p, self.L.C
        self._at(2, self.w2)
        self._at(3, self.w1)
        self._run("mix")
        for m in (0, 2):
            self._at(1, self.w3 + 4 * SG.W3[f"b0{m}"])
            self._run("body")
        p.ld(12, C["outp"])
        p.seti(0, 12)
        self._at(1, self.w2)
        self._at(2, self.w3)
        self._run("tail")
        p.ld(0, C["fadeo"])
        p.ifz(0, "NE", self._faded)

    def _faded(self) -> None:
        """x (1 - (si + 1) / 32)"""
        p, C = self.p, self.L.C
        p.iconst(8, SP.BLOCK + 1)
        p.ld(9, C["cnt0"])
        p.iop(8, 8, "-", 9)
        p.iconst(12, 0)
        p.float_(1, 8, 12)
        p.ld(12, C["outp"])
        p.seti(1, 12)
        p.fconst(3, 1.0 / SP.BLOCK)
        p.fconst(4, 1.0)

        def one() -> None:
            p.fop(2, 1, "*", 3)
            p.fop(2, 4, "-", 2)
            p.ldi(0, 0, 1)
            p.fop(0, 0, "*", 2)
            p.stpost(1, 0)
            p.fop(1, 1, "+", 4)
        p.loop_r(8, N, one)


assert PLAYERS * len(SG.REC) == 56
