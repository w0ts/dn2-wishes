# SPDX-License-Identifier: AGPL-3.0-or-later
"""SPALL's samples written again for the same words in fewer instructions (ours; DN2-Rift's spall.program stays as it is).

DN2-Rift runs a sample at a time through routines that keep every value in its word. The clock, the bursts and the random draws of a
block depend on nothing later in the sample, nor do the oscillators' phases. So here a block goes in passes: first the clock's 32
samples in registers, which leave each sample's level (IMP and DUST: its particle) and the oscillators it sounds; then, four samples at
a time in packed code (spall_graphs.py), the phases, the tonal particles, and EDGE with the rings, the mix and the clip."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import fastlib as FL
from . import pack
from . import spall_graphs as SG
from .spall import live as LV
from .spall import program as SP

N, OSCS, BLOCK = SG.N, SG.OSCS, SP.BLOCK
VO = SP.VOICE
IMP, DUST, TONE, CHIP = range(4)                       # live.TYPES' order
SUM, RING, SCAN = range(3)                             # live.ALGS'
HOT_BYTES = 1728                                       # genie.HOT_BYTES (its module reads ours: test_rift_spall_fast.py holds them equal)
OWN = ("chunks", "xp", "ip", "loops")
STATE = ("lp", "ra1", "ra2", "rb1", "rb2")             # EDGE's and the rings' words of the voice


class Ticks:
    """the compiler's render, and what it runs a sample"""
    p: Any
    L: Any

    def _places(self) -> None:
        """our words, after the engine's and its return words in the hot area: X a word a sample, PICK two (the oscillators' places in a row, in bytes), ROWS the
        phases of N samples, then the three windows' middles"""
        word = max(self.L.words_end, self.L.fl.hot_end)
        self.own = {n: word + 4 * i for i, n in enumerate(OWN)}
        word += 4 * len(OWN)
        self.x, self.pick_at, self.rows = word, word + 4 * BLOCK, word + 4 * 3 * BLOCK
        word = self.rows + 4 * N * OSCS
        self.osc = word + 4 * 32
        self.sine = self.osc + 4 * SG.OSC.end
        self.fin = self.sine + 4 * (SG.SINE.end + 32)
        assert self.fin + 4 * SG.FIN.end <= self.L.scratch + HOT_BYTES

    def render(self) -> None:
        """spall.program's, with our samples in the place of its one loop"""
        p = self.p
        self._places()
        loop = p.loop
        seen: list[int] = []

        def ours(counter: int, n: int, _tick: Callable[[], None]) -> None:
            assert (counter, n, seen) == (self.L.C["cnt0"], BLOCK, [])
            seen.append(counter)
            p.loop = loop
            self.samples()
        p.loop = ours
        super().render()
        assert seen

    def read_knobs(self) -> None:
        FL.read_records(self, SP.NK, SP.TAB["KREC"][0])

    def _run(self, name: str) -> None:
        self.p.call("k_" + name, lambda: pack.emit(self.p, SG.code(name)))

    def _words(self, base: int, win: FL.Win, items: dict[str, Any]) -> None:
        """the window's words: a number, ("w", word), a block word's name, or ("v", the voice's word, which)"""
        p = self.p
        next_at: int | None = None
        for name, k in win.at.items():
            if name not in items:
                continue
            for j, x in enumerate(items[name] if isinstance(items[name], list) else [items[name]]):
                if isinstance(x, float):
                    p.fconst(0, x)
                elif isinstance(x, str):
                    p.ld(0, self.L.C[x])
                elif x[0] == "w":
                    p.iconst(0, x[1])
                elif x[0] == "a":
                    p.ld(0, x[1])
                else:
                    p.ldi(0, VO[x[1]] + x[2], 2)
                if next_at != k + j:
                    FL.at(p, 1, base + 4 * (k + j))
                p.stpost(1, 0)
                next_at = k + j + 1

    # -- a block ---------------------------------------------------------------------------------------------------------
    def samples(self) -> None:
        """spall.program's 32 ticks (I2 the voice, before and after)"""
        p, C, own = self.p, self.L.C, self.own
        self._clock()
        self._words(self.osc, SG.OSC, {"inc": [("a", self.L.A["inc"] + 4 * i) for i in range(OSCS)],
                                       "ph": [("v", "ph", i) for i in range(OSCS)], "one": 1.0})
        self._words(self.fin, SG.FIN, {**SG.FINS, **{n: ("v", n, 0) for n in STATE}, "edge": "edge", "ca": "ca", "r2a": "r2a", "ga": "ga",
                                       "coup": "coup", "cb": "cb", "r2b": "r2b", "gb": "gb", "dry": "dry", "mix": "mix", "lev": "lev"})
        for name, addr in (("xp", self.x), ("ip", self.pick_at)):
            p.iconst(0, addr)
            p.st(own[name], 0)
        p.ld(0, C["ty"])
        p.iconst(1, TONE)
        p.if_(0, "GE", 1, lambda: self._words(self.sine, SG.SINE, SG.SINES), kind="i")
        p.loop(own["chunks"], BLOCK // N, self._chunk)
        p.ld(12, C["vba"])
        p.seti(2, 12)
        for base, win, name, words in ((self.osc, SG.OSC, "ph", [("ph", i) for i in range(OSCS)]), (self.fin, SG.FIN, "lp", [(n, 0) for n in STATE])):
            FL.at(p, 1, base + 4 * win[name])
            for word, i in words:
                p.ldpost(0, 1)
                p.sti(VO[word] + i, 2, 0)

    def _chunk(self) -> None:
        """N samples: the phases, the tonal particles, the rest"""
        p, C, own = self.p, self.L.C, self.own
        FL.at(p, 1, self.osc)
        FL.at(p, 2, self.rows)
        self._run("phases")
        p.ld(0, C["ty"])
        p.iconst(1, TONE)
        p.if_(0, "GE", 1, self._tonal, kind="i")
        p.ld(12, own["xp"])
        p.seti(0, 12)
        p.iconst(11, 4 * N)
        p.iop(12, 12, "+", 11)
        p.st(own["xp"], 12)
        p.ld(12, C["outp"])
        p.seti(2, 12)
        p.iop(12, 12, "+", 11)
        p.st(C["outp"], 12)
        FL.at(p, 3, self.fin)
        self._run("finish")

    def _tonal(self) -> None:
        p, own = self.p, self.own
        FL.at(p, 3, self.sine)
        p.ld(12, own["xp"])
        p.seti(4, 12)
        self.icmp(self.ci("ty"), "EQ", CHIP, lambda: self._pairs("chip"),
                  lambda: self.icmp(self.ci("alg"), "EQ", SUM, self._sums,
                                    lambda: self.icmp(self.ci("alg"), "EQ", RING, lambda: self._pairs("ring"), lambda: self._pairs("scan"))))
        p.ld(12, own["ip"])
        p.iconst(11, 8 * N)
        p.iop(12, 12, "+", 11)
        p.st(own["ip"], 12)

    def _sums(self) -> None:
        for j in range(N):
            FL.at(self.p, 0, self.rows + 4 * OSCS * j)
            self._run("tone_sum")
            self.p.ldpost(0, 4)                        # (on to the next sample)

    def _pairs(self, kind: str) -> None:
        """the particles of the one or two oscillators the clock's pass has picked"""
        p = self.p
        p.ld(12, self.own["ip"])
        p.seti(0, 12)
        for j in range(N):
            p.iconst(11, self.rows + 4 * OSCS * j)
            for i in (1,) if kind == "scan" else (1, 2):
                p.ldi(0, 2 * j + i - 1, 0)
                p.iop(12, 11, "+", 0)
                p.seti(i, 12)
            self._run(f"tone_{kind}")
            p.ldpost(0, 4)

    # -- the clock's pass ------------------------------------------------------------------------------------------------
    def _clock(self) -> None:
        """32 samples of the clock, the bursts, the draws and the level: F2 the clock, F3 the burst, F4 the level, F5 its age, F6 its decay,
        F7 1, R8 the random word, F9 the clock's step now, R10 and R11 the oscillators' places, R15 the count"""
        p, C = self.p, self.L.C
        for r, word in ((2, "clock"), (3, "burst"), (4, "env"), (5, "age"), (6, "ek"), (8, "rng")):
            p.ldi(r, VO[word], 2)
        p.fconst(7, 1.0)
        self._oscs()
        self._step()
        FL.at(p, 1, self.x)
        FL.at(p, 4, self.pick_at)

        def imp() -> None:
            p.fconst(0, 0.0)
            p.ifz(5, "EQ", lambda: p.fpass(0, 4), kind="f")
            p.stpost(1, 0)

        def dust() -> None:
            self._draw(0)
            p.fop(0, 0, "*", 4)
            p.stpost(1, 0)

        def tonal() -> None:
            p.stpost(1, 4)
            p.stpost(4, 11)
            p.stpost(4, 10)

        def all_32(particle: Callable[[], None]) -> None:
            def one() -> None:
                p.fop(2, 2, "+", 9)
                p.if_(2, "GE", 7, lambda: self.rt("sp_fire", self._fire))
                particle()
                p.fop(4, 4, "*", 6)
                p.fop(5, 5, "+", 7)
            p.loop_r(15, BLOCK, one)
        p.ld(0, C["ty"])
        p.ifz(0, "EQ", lambda: all_32(imp), lambda: (p.dec(0), p.ifz(0, "EQ", lambda: all_32(dust), lambda: all_32(tonal))))
        for r, word in ((2, "clock"), (3, "burst"), (4, "env"), (5, "age"), (6, "ek"), (8, "rng")):
            p.sti(VO[word], 2, r)

    def _step(self) -> None:
        """F9 = the clock's step: BINC in a burst, else GINC, 0 with DENS at 0 (the clock is under 1 between samples: it stands)"""
        p, C = self.p, self.L.C

        def free() -> None:
            p.ld(9, C["ginc"])
            p.ld(0, self.L.A["eff"] + 4 * SP.CTRL.index("DENS"))
            p.ifz(0, "LE", lambda: p.fconst(9, 0.0), kind="f")
        p.ifz(3, "GT", lambda: p.ld(9, C["binc"]), free, kind="f")

    def _oscs(self) -> None:
        """R11, R10 = the places in a row (bytes) of the oscillator OSC and the one after it"""
        p = self.p
        p.ldi(0, VO["osc"], 2)
        p.trunc(11, 0)
        p.ipass(10, 11)
        p.inc(10)
        p.iconst(12, OSCS)
        p.if_(10, "GE", 12, lambda: p.iconst(10, 0), kind="i")
        p.lsh(11, 11, 2)
        p.lsh(10, 10, 2)

    def _draw(self, d: int) -> None:
        """Fd = the next random number, -1..1"""
        p = self.p
        pack.emit(p, FL.DRAW)
        p.iconst(14, -31)
        p.float_(d, 8, 14)

    def _unit(self, d: int) -> None:
        """Fd = (a draw + 1) 0.5"""
        p = self.p
        self._draw(d)
        p.fop(d, d, "+", 7)
        p.fconst(12, 0.5)
        p.fop(d, d, "*", 12)

    def _fire(self) -> None:
        """the clock at 1: a burst's next event, or the free clock's tick (spall.program clump, free)"""
        p, C = self.p, self.L.C
        p.fop(2, 2, "-", 7)

        def clump() -> None:
            p.fop(3, 3, "-", 7)
            self.rt("sp_event_r", self._event)

        def remember() -> None:
            p.ldi(0, VO["ticks"], 2)
            p.fop(0, 0, "+", 7)

            def again() -> None:
                p.fconst(0, 0.0)
                p.ldi(8, VO["seed"], 2)
            p.if_(0, "GE", 1, again)
            p.sti(VO["ticks"], 2, 0)

        def sound() -> None:
            self.rt("sp_event_r", self._event)
            p.ld(3, C["nclump"])

        def free() -> None:
            p.ld(1, C["mem"])
            p.ifz(1, "GT", remember, kind="f")
            self._unit(0)
            p.ld(1, C["gap"])
            p.if_(0, "GE", 1, sound)
        p.ifz(3, "GT", clump, free, kind="f")
        self._step()

    def _event(self) -> None:
        """live.Voice.event in the clock's registers"""
        p = self.p
        self._unit(4)
        p.fop(4, 4, "*", 12)                           # (F12 0.5)
        p.fop(4, 4, "+", 12)
        p.ld(6, self.L.C["size_k"])
        p.fconst(5, 0.0)
        p.ldi(0, VO["scan"], 2)
        p.sti(VO["osc"], 2, 0)
        p.fop(0, 0, "+", 7)
        p.fconst(1, 6.0)
        p.if_(0, "GE", 1, lambda: p.fconst(0, 0.0))
        p.sti(VO["scan"], 2, 0)
        self._oscs()


assert (LV.TYPES, LV.ALGS) == (("IMP", "DUST", "TONE", "CHIP"), ("SUM", "RING", "SCAN"))
