"""FASCIA's own admission (ours): a block's cost runs from a third of the everyday sound's to four times it, by the panel, and a
knob, an LFO, a p-lock or the matrix may move the panel under a sounding voice. The walk's guard knows one floor a machine and
the voice's last cost. So the guard lets FASCIA in whenever a light voice fits (it sets perc.guard's FRESH, as a PLAITS start
does: no cost is kept), and here, once the block's panel is read and before anything is worked out, the voice asks itself:

  what it will cost   a strike, or a block whose panel is not the last one's: the sum of its settings' parts (COSTS), at least
                      its last cost; the same panel going on: its last cost and a sixteenth.
  no time for it      sounding: it fades from its last sample over this block, its state kept, and goes on in the next; twice in a row
                      (walk.STEAL_AT) it rests until its next note. A note not struck yet waits, WAIT blocks at most.

DN2-Rift's deadline (fascia.program DEADLINE) stays under it, as the last net."""
from __future__ import annotations

from typing import Any

from ..perc import guard as BG
from . import walk as W
from .fascia import program as FP
from .perc import guard as G

WAIT = BG.OWED_LIFE                        # blocks a note may wait (perc.guard's owed notes)
LAST, WAS = 2, 3                           # our words from the stride's end (1: the quiet rest's): the last cost; the parts' sum
# The parts of a block's cost, cycles: least squares over 592 panels, every choice, the stages on and off (host model 2026-12-19,
# x 1.10 for the SHARC runner's count), BASE raised by 9,900 and 13,200: a strike's real cost was then at most 1.087 of its sum
# (over it in 17 of the 592), a going block's at most 1.145 (in 49). By option, in the panel's order (machines.CHOICES)
# On the DN2 [M, 2026-12-25, 2.1.0-rc2 7ba91f19, an empty project, FASCIA alone at its defaults, note 72 velocity 100, its own words]: a strike
# takes 71,960 to 73,210 (the host model: 66,954), a going block 46,600 to 47,500 (the model: 49,881). (The earlier 98,300 of 2026-12-19 and
# 117,524 of BENCH 7 were the D peak over the idle: re-strikes and the track's chain in them.) A strike's ask is the DN2's x 1.15 (the User's
# margin): its base and its parts are scaled apart (STRIKE_DN2), as the sum's parts grow slower than the cost: by the host model x the DN2's
# 1.086 x 1.15 over 168 panels (the default, the worst settings of src/dnfw/load/worst_settings.json, the LOUD panel, 160 drawn), the least
# default ask that covers every one: 83,590 at the defaults, 309,400 at the dearest strike (267,000 needed). One factor would ask 123,500 at the
# defaults for the same cover. The 2026-12-19 strikes are covered too: bowed 233,000 for 199,400, every stage on 288,200 for 243,700.
# A going block's parts stay the runner's: a held voice asks its last cost and a sixteenth (50,500 at the defaults); the parts count only when
# the panel moves under it, and lower ones would leave the dear panels' going blocks short (the dearest held: 181,000 for the model's 183,052)
STRIKE_DN2 = (0.33, 1.57)                  # the strike's (base, parts) x


def _on_dn2(strike: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(round(v * STRIKE_DN2[1]) for v in strike)


_PARTS = {
    "TYPA": {"strike": (7200, 0, 900, 9000, 7400, 7300), "going": (8700, 0, 600, 11400, 9400, 6900)},
    "TYPB": {"strike": (9300, 0, 3300, 10400, 8100, 8800), "going": (10700, 0, 4200, 13700, 11200, 11000)},
    "BODA": {"strike": (23800, 22600, 2800, 1600, 24700, 23600, 22000, 0, 21000),
             "going": (7400, 5800, 1100, 4300, 9500, 9700, 9300, 0, 8000)},
    "BODB": {"strike": (48400, 46800, 25000, 24600, 46600, 45800, 47100, 22700, 44500, 0),
             "going": (40400, 29400, 20900, 21800, 28700, 30600, 28900, 18900, 28300, 0)},
    # a bowed or blown exciter, by body A
    "DRIVEN": {"strike": (19400, 21600, 13900, 14800, 19700, 20200, 22200, 16700, 21700),
               "going": (22500, 24300, 17700, 11600, 20700, 21000, 23000, 17400, 21900)}}
COSTS = {key: {"strike": _on_dn2(by["strike"]), "going": by["going"]} for key, by in _PARTS.items()}
RUNNER_BASE = {"strike": 40_400, "going": 18_800}
BASE = {"strike": round(RUNNER_BASE["strike"] * STRIKE_DN2[0]), "going": RUNNER_BASE["going"]}
_ON = {"SHIFT": (20100, 19700), "WATR": (20400, 18400), "RING": (5200, 5500), "FORM": (5700, 6100), "FOLD": (2100, 1400), "CHAR": (2400, 1600),
      "CLIK": (6400, 3800), "BUZZ": (3700, 4200), "ATK": (9700, 14100), "TZFM": (6200, 6900), "LPG": (900, 1100), "MORPH": (500, 5200),
      "DUST": (1100, 2200), "COUP": (2000, 10900)}             # a knob off its rest (0; SHIFT's is 64): (strike, going)
ON = {knob: (round(strike * STRIKE_DN2[1]), going) for knob, (strike, going) in _ON.items()}
REST = {"SHIFT": 64}
AT = ("strike", "going")
# The state in DDR, where the planner puts it beside MACHINEDRUM: x 1.3125 (the SHARC runner, 2026-12-19: the heaviest strike 283,790
# cycles for 218,013 in L2, the everyday one 87,311 for 72,829)
DDR_TOP = 0x81                             # an address's top byte there (lou.DDR_POOL; L2's is 0x20)
FAR_SHIFTS = (-2, -4)


def part_words() -> list[int]:
    """area 2's words after the sine (genie.tables_of): COSTS"""
    return [v for by in COSTS.values() for at in AT for v in by[at]]


def part_at(key: str, at: str) -> int:
    """the word of COSTS[KEY][AT]'s first option in part_words"""
    n = 0
    for k, by in COSTS.items():
        for a in AT:
            if (k, a) == (key, at):
                return n
            n += len(by[a])
    raise KeyError((key, at))


def cost_of(panel: dict[str, int], at: str, far: bool = False) -> int:
    """what a block with this panel (its knobs by name) is expected to cost; FAR: the voice's state in DDR (parts)"""
    return _far(_sum_of(panel, at, BASE, COSTS, ON), far)


def runner_cost_of(panel: dict[str, int], at: str, far: bool = False) -> int:
    """the same sum in the SHARC runner's cycles: the parts with no DN2 factor (sharc_rift_step holds a block to it)"""
    return _far(_sum_of(panel, at, RUNNER_BASE, _PARTS, _ON), far)


def _far(c: int, far: bool) -> int:
    return c + sum(c >> -k for k in FAR_SHIFTS) if far else c


def _sum_of(panel: dict[str, int], at: str, base: dict[str, int], costs: dict, on: dict) -> int:
    pick = {c: min(panel[c] * len(costs[c][at]) >> 7, len(costs[c][at]) - 1) for c in ("TYPA", "TYPB", "BODA", "BODB")}
    driven = any(FP.TYPES[pick[c]] in ("BOW", "BLOW") for c in ("TYPA", "TYPB"))
    return base[at] + sum(costs[c][at][k] for c, k in pick.items()) + driven * costs["DRIVEN"][at][pick["BODA"]] + \
        sum(v[AT.index(at)] for c, v in on.items() if panel[c] != REST.get(c, 0))


class Room:
    """FP's, with voice() ours"""
    p: Any
    L: Any
    voice_bytes: int

    def own(self, back: int) -> FP.Mv:
        return FP.Mv("i", 2, self.voice_bytes // 4 - back)

    def clock(self, since: int) -> None:
        """R8 = the cycles since the mark word SINCE (the model's clock stands at 0: a test moves the mark)"""
        p = self.p
        p.e("R8 = EMUCLK;")
        if p.run:
            p.setR(8, 0)
        p.ld(9, since)
        p.iop(8, 8, "-", 9)

    def voice(self, t: int | None = None) -> None:
        """fascia.program voice, with the question before a block that sounds and its cost after it"""
        p, C, V = self.p, self.L.C, self.V
        self.read_note()
        p.ld(0, FP.OFF_WORD)                       # the track's note-off: a bounded voice fades
        p.iconst(1, 1)
        p.ld(9, C["t"])
        FP.PP._shift_by(p, 1, 9)
        p.iop(0, 0, "AND", 1)
        p.ifz(0, "NE", lambda: self.iset(V("off"), 1))
        for f in ("on", "pending", "fading"):      # exactly 1, or 0
            self.ld(0, V(f))
            p.iconst(1, 1)
            p.if_(0, "NE", 1, lambda f=f: (p.iconst(0, 0), self.st(V(f), 0)), kind="i")

        def note_on() -> None:                     # (a sounding voice fades first)
            p.ld(0, C["nn"])
            self.st(V("pnote"), 0)
            p.ld(0, C["vv"])
            self.st(V("pvel"), 0)
            self.iset(V("pending"), 1)
            self.iset(V("dz"), 0)
            self.ld(0, V("on"))
            self.st(V("fading"), 0)
        p.ld(0, C["trig"])
        p.ifz(0, "NE", note_on)
        self.ld(0, V("on"))
        self.ld(1, V("pending"))
        p.iop(0, 0, "OR", 1)
        p.ifz(0, "NE", self.asked, self.zeros)

    def asked(self) -> None:
        p = self.p
        self.read_frame()
        self.expect()
        self.clock(G.MARK0)
        p.ld(9, self.L.C["tmp6"])
        p.iop(8, 8, "+", 9)
        p.ld(9, G.LIMIT)
        p.if_(8, "GT", 9, self.no_time, self.plays, kind="i")
        p.iconst(0, 1)
        p.st(BG.FRESH, 0)

    def plays(self) -> None:
        p, V = self.p, self.V

        def fade() -> None:
            self.rt("run", lambda: self.run_block())
            self.iset(V("fading"), 0)
            self.iset(V("on"), 0)
            self.out(fade=True)

        def normal() -> None:
            self.icmp(V("pending"), "EQ", 1, self.strike)
            self.iflag(V("on"), lambda: (self.rt("run", lambda: self.run_block()), self.out()), self.zeros)
        self.ld(0, V("fading"))
        self.ld(1, V("on"))
        p.iop(0, 0, "AND", 1)
        p.ifz(0, "NE", fade, normal)
        self.clock(BG.START)
        self.ld(0, self.own(WAS))                  # (a strike's cost says nothing of the next block's)
        p.ifz(0, "EQ", lambda: p.iconst(8, 0))
        self.st(self.own(LAST), 8)

    def no_time(self) -> None:
        """this block is left out"""
        p, V = self.p, self.V
        self._buf(4)
        self.ld(0, V("on"))

        def fade() -> None:                        # its last sample down to 0: x (1 - (j + 1) / 32)
            self.ld(5, V("zl"))
            p.fconst(6, 1.0)
            p.fconst(7, 1.0 / FP.BLOCK)

            def s() -> None:
                p.fop(6, 6, "-", 7)
                p.fop(4, 5, "*", 6)
                p.stpost(4, 4)
            p.loop_r(10, FP.BLOCK, s, one=11)
            self.fz(V("zl"))

        def silent() -> None:
            p.fconst(5, 0.0)
            p.loop_r(10, FP.BLOCK, lambda: p.stpost(4, 5), one=11)
        p.ifz(0, "NE", fade, silent)
        self.ld(8, V("dz"))
        p.iconst(12, 1)
        p.iop(8, 12, "+", 8)
        self.st(V("dz"), 8)

        def rests() -> None:
            self.iset(V("on"), 0)
            self.iset(V("pending"), 0)

        def waits() -> None:                       # (the voice before it has faded just now)
            self.iset(V("on"), 0)
            self.iset(V("fading"), 0)
            self.icmp(V("dz"), "GT", WAIT, rests)
        self.icmp(V("pending"), "EQ", 1, waits, lambda: self.icmp(V("dz"), "GE", W.STEAL_AT, rests))

    # -- what the block will cost --------------------------------------------------------------------------------------
    def parts(self, at: str) -> None:
        """tmp6 = cost_of the block's panel"""
        p, C = self.p, self.L.C
        assert {FP.TYPES.index("BLOW"), FP.TYPES.index("BOW")} == {1, 2}

        def add(key: str, r: int) -> None:         # R8 += COSTS[KEY][AT][Rr]
            p.lsh(12, r, 2)
            p.iconst(13, self.L.parts + 4 * part_at(key, at))
            p.iop(12, 13, "+", 12)
            p.seti(1, 12)
            p.ldi(0, 0, 1)
            p.iop(8, 8, "+", 0)
        p.iconst(8, BASE[at])
        p.iconst(11, 0)                            # 1: a bowed or blown exciter
        for key in ("TYPA", "TYPB"):
            self.ichoice(9, f"Q_{key}", len(COSTS[key][at]))
            add(key, 9)
            p.iconst(12, 3)
            p.if_(9, "LT", 12, lambda: p.ifz(9, "NE", lambda: p.iconst(11, 1)), kind="i")
        self.ichoice(9, "Q_BODB", len(COSTS["BODB"][at]))
        add("BODB", 9)
        self.ichoice(9, "Q_BODA", len(COSTS["BODA"][at]))
        add("BODA", 9)
        p.ifz(11, "NE", lambda: add("DRIVEN", 9))
        for c, cost in ON.items():
            p.ld(0, C[f"Q_{c}"])
            p.iconst(12, REST.get(c, 0))

            def on(v: int = cost[AT.index(at)]) -> None:
                p.iconst(12, v)
                p.iop(8, 8, "+", 12)
            p.if_(0, "NE", 12, on, kind="i")
        p.st(C["tmp6"], 8)
        p.iconst(0, self.L.state)
        p.lsh(0, 0, -24)
        p.iconst(12, DDR_TOP)

        def far() -> None:
            for k in FAR_SHIFTS:
                p.ld(9, C["tmp6"])
                p.lsh(9, 9, k)
                p.iop(8, 8, "+", 9)
            p.st(C["tmp6"], 8)
        p.if_(0, "EQ", 12, far, kind="i")

    def expect(self) -> None:
        """tmp6 = the block's expected cost (cycles); our word WAS = the parts' sum of a block going on, 0 for a strike"""
        p, C, V = self.p, self.L.C, self.V

        def struck() -> None:
            self.parts("strike")
            self.iset(self.own(WAS), 0)

        def going() -> None:
            self.parts("going")
            self.ld(9, self.own(LAST))
            p.lsh(10, 9, -4)
            p.iop(9, 9, "+", 10)                   # the last cost and a sixteenth
            p.ld(8, C["tmp6"])
            self.ld(10, self.own(WAS))
            self.st(self.own(WAS), 8)

            def moved() -> None:
                p.iop(9, 9, "MAX", 8)
            p.if_(8, "NE", 10, moved, lambda: p.ifz(9, "EQ", moved), kind="i")
            p.st(C["tmp6"], 9)
        self.ld(0, V("fading"))
        self.ld(1, V("on"))
        p.iop(0, 0, "AND", 1)
        p.ifz(0, "NE", going, lambda: self.icmp(V("pending"), "EQ", 1, struck, going))
