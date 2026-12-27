# SPDX-License-Identifier: AGPL-3.0-or-later
"""Two lanes' stages before the amp, both at once in dual-data mode (docs/design/dsp-load/voice-chain.md, sections 12 and 14): the
loops are kernel.py's schedules of stages.py's arithmetic, this is what stands around them.

Lane A is a voice's own; lane B a stereo voice's right side, another mono voice's, or A again (a voice alone). Each lane has
its settings and its history: a right side's settings are the left's, its history its own (design.SETTINGS_AT).

The two mono blocks are gathered into one block of pairs (a0 b0 a1 b1 ...) in L1, the stages run in place on it, and it is
dealt back. The combs' loop is in combs.py, bit and rate reduction's in rates.py. Stock's functions run, a lane at a time on the
mono blocks, where the two lanes differ: two filters, or bit or rate reduction on in one of them only.

The work memory: SAVE this job's words, FRAME a pair a constant or carried value (kernel.Schedule.slots), BLOCK the pairs and
one more (a loop may read one sample past the end). Registers from one stage to the next: I0 the frame, I1 lane A's words, I5 lane
B's (stock's functions keep them); nothing else.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import NamedTuple

from ..filter2.stock import _ccall
from ..perc.dsl import Prog
from . import design as D, match as M
from .kernel import expand, reads_first, slot
from .schedules import SCHEDULES

SAVE, FRAME, BLOCK, WORK_BYTES = 0x00, 0x30, 0xF0, 0x200
MID = 0x80                                      # I0 stands this many bytes into the frame (kernel.slot)
SIMD_ON, SIMD_OFF = "BIT SET MODE1 0x200000;", "BIT CLR MODE1 0x200000;"
ONE, TWO, EIGHTH, HALF, FOUR, PER_SAMPLE = 0x3F800000, 0x40000000, 0x3E000000, 0x3F000000, 0x40800000, 0x3D000000
# the job's words, in words from I0 (OLD_M: a caller keeps M0..M3, the combs and lowpass 4 use them)
JOB, NEXT, LANE_A, LANE_B, BLOCK_A, BLOCK_B, TYPE_A, TYPE_B, *OLD_M = (k - (FRAME + MID - SAVE) // 4 for k in range(12))
AT_BLOCK = (BLOCK - FRAME - MID) // 4
LANES = ((LANE_A, BLOCK_A, TYPE_A), (LANE_B, BLOCK_B, TYPE_B))


class Val(NamedTuple):
    """a value a loop starts from: word WORD of the stage's state, a setting or (HISTORY) what the lane's last block left;
    TIMES a constant, NEG its sign turned"""
    word: int
    history: bool = False
    times: int | None = None
    neg: bool = False


def _simd(p: Prog, on: bool) -> None:
    p.e(SIMD_ON if on else SIMD_OFF)
    p.e("NOP;")


def _states(p: Prog, own: int, settings: int | None) -> None:
    """I2 lane A's state, I3 lane B's history, I4 lane B's settings (None: its own state's)"""
    p.e(f"I2 = DM({own}, I1);")
    p.e(f"I3 = DM({own}, I5);")
    if settings is not None:
        p.e(f"I4 = DM({settings}, I5);")


def _both(p: Prog, r: int, word: int, history: bool = True) -> None:
    """R{r} and its twin = the state's word WORD in each lane (dual-data off)"""
    p.e(f"R{r} = DM({word}, I2);")
    p.e(f"S{r} = DM({word}, I{3 if history else 4});")


def _back(p: Prog, r: int, word: int, history: bool = True) -> None:
    p.e(f"DM({word}, I2) = R{r};")
    p.e(f"DM({word}, I{3 if history else 4}) = S{r};")


class _Loop:
    """a schedule, and where its values lie: a register for the whole loop (`regs`) or a pair of the frame (`mem`)"""

    def __init__(self, p: Prog, name: str, extra: tuple[str, ...] = ()) -> None:
        self.p, self.s = p, SCHEDULES[name]
        self.slots = (*self.s.slots, *extra)
        assert 8 * len(self.slots) <= BLOCK - FRAME
        self.regs, self.mem = self.s.regs, reads_first(self.s)
        self.spare = [r for r in range(16) if r not in self.regs.values()]

    def at(self, name: str) -> int:
        return slot(self.slots.index(name))

    def load(self, r: int, name: str) -> None:
        self.p.e(f"R{r} = DM({self.at(name)}, I0);", name)

    def store(self, name: str, r: int) -> None:
        self.p.e(f"DM({self.at(name)}, I0) = R{r};", name)

    def put(self, name: str, r: int) -> None:
        """the value in Rr (dual-data on) to where the loop reads it"""
        if name in self.regs:
            assert self.regs[name] == r, f"{name} is made in R{r}, the loop has it in R{self.regs[name]}"
        if name in self.mem:
            self.p.e(f"DM({self.at(name)}, I0) = R{r};", name)

    def const(self, name: str, bits: int, r: int) -> None:
        r = self.regs.get(name, r)
        self.p.e(f"R{r} = {bits:#x};")
        self.put(name, r)

    def read(self, vals: dict[str, Val]) -> dict[str, int]:
        """dual-data off: VALS, each in its loop's register or a spare one (then one whose own value comes later) -> name: register"""
        now = {self.regs[n] for n in vals if n in self.regs}
        spare = iter([*self.spare, *(r for r in self.regs.values() if r not in now)])
        at = {n: self.regs[n] if n in self.regs else next(spare) for n in vals}
        for n, v in vals.items():
            _both(self.p, at[n], v.word, v.history)
        return at

    def settle(self, vals: dict[str, Val], at: dict[str, int]) -> None:
        """dual-data on: the values scaled, and those the loop reads from the frame put there"""
        for n in sorted(vals, key=lambda n: vals[n].times is not None):     # (the plain ones first: their registers are free then)
            v, r = vals[n], at[n]
            if v.times is not None:
                k = next(q for q in range(16) if q not in at.values())
                self.p.e(f"R{k} = {v.times:#x};")
                self.p.e(f"F{r} = F{r} * F{k};")
            if v.neg:
                self.p.e(f"F{r} = -F{r};")
            self.put(n, r)

    def run(self) -> None:
        """the loop, dual-data on already, I2 I3 the block's and M4 = 2 (`_ends`); then dual-data off"""
        p = self.p
        end = p.label("hwend")
        p.e(f"LCNTR = {D.BLOCK:#x}, DO {end}. UNTIL LCE;")
        body = [ln for line in self.s.lines for ln in expand(line)]
        for ln in body[:-1]:
            p.raw(f"      {ln}")
        p.lines += [f".GLOBAL {end}.;", f"{end}.:"]
        p.raw(f"      {body[-1]}")
        _simd(p, False)

    def keep(self, own: int, words: dict[str, int]) -> None:
        """the carried values the next block starts from, each lane's to its own state (dual-data off)"""
        p = self.p
        p.e(f"I2 = DM({own}, I1);")
        p.e(f"I3 = DM({own}, I5);")
        for n, word in words.items():
            if n in self.regs:
                _back(p, self.regs[n], word)
                continue
            for side, i in ((0, 2), (1, 3)):
                p.e(f"R0 = DM({self.at(n) + side}, I0);")
                p.e(f"DM({word}, I{i}) = R0;", n)


def _ends(p: Prog, at: D.Right) -> None:
    """I2 I3 the block of pairs, to read and to write, a pair a step"""
    for i in (2, 3):
        p.e(f"I{i} = {at.work + BLOCK:#x};")
    p.e("M4 = 0x2;")


def _plain(p: Prog, at: D.Right, name: str, own: int, settings: int, vals: dict[str, Val], keep: Iterable[str],
           consts: dict[str, int] | None = None, first: Callable[[_Loop], None] | None = None) -> None:
    """a stage whose loop starts from its state as it is: at most 16 of its values at a time through the registers"""
    f = _Loop(p, name)
    _states(p, own, settings)
    apart = {n: v for n, v in vals.items() if n not in f.regs} if len(vals) > 16 else {}
    if apart:
        where = f.read(apart)
        _simd(p, True)
        f.settle(apart, where)
        for n, bits in (consts or {}).items():
            f.const(n, bits, f.spare[0])
        _simd(p, False)
    rest = {n: v for n, v in vals.items() if n not in apart}
    where = f.read(rest)
    _ends(p, at)
    _simd(p, True)
    f.settle(rest, where)
    if not apart:
        for n, bits in (consts or {}).items():
            f.const(n, bits, f.spare[0])
    if first:
        first(f)
    f.run()
    f.keep(own, {n: vals[n].word for n in keep})


def _gather(p: Prog, at: D.Right, gain: int | None) -> None:
    """the block of pairs = the two mono blocks (x GAIN)"""
    p.e(f"I2 = DM({BLOCK_A}, I0);")
    p.e(f"I3 = DM({BLOCK_B}, I0);")
    p.e(f"I4 = {at.work + BLOCK:#x};")
    if gain is not None:
        p.e(f"R0 = {gain:#x};")

    def body() -> None:
        if gain is None:
            for ln in ("R4 = DM(I2, M6);", "R5 = DM(I3, M6);", "DM(I4, M6) = R4;", "DM(I4, M6) = R5;"):
                p.raw(f"      {ln}")
        else:
            for ln in ("R4 = DM(I2, M6);", "F8 = F0 * F4, R5 = DM(I3, M6);", "F12 = F0 * F5, DM(I4, M6) = R8;", "DM(I4, M6) = R12;"):
                p.raw(f"      {ln}")
    p.loop_hw(D.BLOCK, body, cnt=10)


def _deal(p: Prog, at: D.Right) -> None:
    """the two mono blocks = the block of pairs"""
    p.e(f"I2 = DM({BLOCK_A}, I0);")
    p.e(f"I3 = DM({BLOCK_B}, I0);")
    p.e(f"I4 = {at.work + BLOCK:#x};")

    def body() -> None:
        for ln in ("R4 = DM(I4, M6);", "R5 = DM(I4, M6);", "DM(I2, M6) = R4;", "DM(I3, M6) = R5;"):
            p.raw(f"      {ln}")
    p.loop_hw(D.BLOCK, body, cnt=10)


# -- the stages ------------------------------------------------------------------------------------------------------

def _dc(p: Prog, at: D.Right) -> None:
    """(its three coefficients never change: a right side's own state has them)"""
    f = _Loop(p, "dc")
    _states(p, D.DC, None)
    where = f.read({"c0": Val(21, True), "c1": Val(22, True), "c2": Val(23, True)})
    x, x1, y1 = [r for r in f.spare if r not in where.values()][:3]
    _both(p, x1, 24)
    _both(p, y1, 25)
    last = AT_BLOCK + 2 * (D.BLOCK - 1)
    for side in (0, 1):
        p.e(f"R{x} = DM({last + side}, I0);", "the last sample in")
        p.e(f"DM(24, I{2 + side}) = R{x};")
    _ends(p, at)
    _simd(p, True)
    c0, c1, c2 = (where[n] for n in ("c0", "c1", "c2"))
    t, b, u = (f.regs[n] for n in ("t", "b", "u"))
    f.put("c2", c2)
    p.e(f"R{x} = DM(I2, M4);")
    p.e(f"F{x1} = F{x1} * F{c1};")
    p.e(f"F{t} = F{x} * F{c0};")
    p.e(f"F{t} = F{x1} + F{t};")
    p.e(f"F{b} = F{x} * F{c1};")
    p.e(f"F{u} = F{y1} * F{c2};")
    f.run()
    p.e(f"I2 = DM({D.DC}, I1);")
    p.e(f"I3 = DM({D.DC}, I5);")
    for side in (0, 1):
        p.e(f"R0 = DM({last + side}, I0);", "the last sample out")
        p.e(f"DM(25, I{2 + side}) = R0;")


def _over(p: Prog, at: D.Right, name: str = "over") -> None:
    """its two ramps are the block's own (0x1cdb70..0x1cdbaa); it has no history (a right side's words are the left's).
    NAME over_after: with the gains stock puts round it after a filter"""
    f = _Loop(p, name)
    after = name == "over_after"
    p.e(f"I2 = DM({D.OVER}, I1);")
    p.e(f"I4 = DM({D.SETTINGS_AT['OVER']}, I5);")
    # a value the loop has in a register is made there (but the drive: its register takes the second sample's), the others in spare ones
    spare = iter(f.spare)
    m, two, one, dg, dm, y = (f.regs[n] if n in f.regs else next(spare) for n in ("m", "two", "one", "dg", "dm", "y"))
    drive, least, mix, g, t = (next(spare) for _ in range(5))
    per, zero = least, t                        # (LEAST is used up when PER is loaded)
    for r, word in ((drive, 0), (least, 1), (mix, 2), (g, 5), (m, 12)):
        _both(p, r, word, history=False)
    _simd(p, True)
    p.e(f"F{drive} = MAX(F{drive}, F{least});")
    for r, k in ((one, ONE), (per, PER_SAMPLE), (zero, 0)):
        p.e(f"R{r} = {k:#x};")
    p.e(f"F{drive} = MIN(F{drive}, F{one});", "the drive to reach")
    p.e(f"F{mix} = MAX(F{mix}, F{zero});")
    p.e(f"F{mix} = MIN(F{mix}, F{one});", "the mix to reach")
    for step, to, was in ((dg, drive, g), (dm, mix, m)):
        p.e(f"F{step} = F{to} - F{was};")
        p.e(f"F{step} = F{per} * F{step};")
    for n, r in (("dg", dg), ("dm", dm), ("one", one)):
        f.put(n, r)
    _simd(p, False)
    for r, word in ((g, 4), (drive, 5), (dg, 6), (m, 11), (mix, 12), (dm, 13)):
        _back(p, r, word, history=False)
    _ends(p, at)
    _simd(p, True)
    x = f.regs.get("x1", drive)                 # the first sample's half
    p.e(f"R{two} = {TWO:#x};")
    f.put("two", two)
    f.put("m", m)
    p.e(f"R{x} = DM(I2, M4);")
    if after:
        f.const("down", D.OVER_DOWN, t)
        up = f.regs.get("up", t)
        f.const("up", D.OVER_UP, up)
        p.e(f"F{x} = F{x} * F{up};")
    f.put("x1", x)
    p.e(f"F{y} = F{x} * F{g};")
    p.e(f"F{y} = CLIP F{y} BY F{one};")
    for _ in range(2):
        p.e(f"F{t} = ABS F{y};")
        p.e(f"F{t} = F{two} - F{t};")
        p.e(f"F{y} = F{y} * F{t};")
    f.put("y", y)
    ramp = f.regs.get("g", g)
    p.e(f"F{ramp} = F{g} + F{dg};")
    f.put("g", ramp)
    f.run()


def _bw(p: Prog, at: D.Right) -> None:
    vals = {f"c{k}": Val(k) for k in (2, 3, 4, 5)} | {"a": Val(6, True), "b": Val(7, True)}

    def first(f: _Loop) -> None:
        r = f.regs.get("f", f.spare[0])
        p.e(f"F{r} = F{f.regs['a']} * F{f.regs['c5']};")
        f.put("f", r)
    _plain(p, at, "bw", D.BW, D.SETTINGS_AT["BW"], vals, ("a", "b"), first=first)


def _multimode(p: Prog, at: D.Right) -> None:
    vals = {n: Val(w) for n, w in (("f", 5), ("g", 6), ("k", 7), ("dry", 12), ("ddry", 14), ("lp", 26), ("dlp", 28), ("bp", 33),
                                   ("dbp", 35), ("hp", 40), ("dhp", 42))}
    vals |= {"z1": Val(3, True), "z2": Val(4, True)}
    _plain(p, at, "multimode", D.FILTER0 + 1, D.SETTINGS_AT[1], vals, ("z1", "z2"))


def _equalizer(p: Prog, at: D.Right) -> None:
    vals: dict[str, Val] = {}
    for k in range(9):
        times = {0: FOUR, 3: FOUR, 8: HALF}.get(k)
        vals |= {f"c{k}": Val(12 + 7 * k, times=times), f"dc{k}": Val(14 + 7 * k, times=times)}
    vals |= {"p": Val(10, True), "q": Val(11, True)}
    _plain(p, at, "equalizer", D.FILTER0 + 2, D.SETTINGS_AT[2], vals, ("p", "q"), {"eighth": EIGHTH, "four": FOUR})


def _legacy(p: Prog, at: D.Right) -> None:
    vals: dict[str, Val] = {}
    for k in range(6):
        vals |= {f"c{k}": Val(11 + 7 * k, neg=k == 3), f"dc{k}": Val(13 + 7 * k, neg=k == 3)}
    vals |= {"y": Val(9, True), "w": Val(10, True)}
    f = _Loop(p, "legacy")
    p.e(f"I2 = DM({D.XF}, I1);", "the crossfade's words")
    p.e(f"I4 = DM({D.XF}, I5);")
    fade = {n: Val(w) for n, w in (("a", 0), ("da", 2), ("b", 7), ("db", 9))}
    where = f.read(fade)
    _simd(p, True)
    f.settle(fade, where)
    _simd(p, False)
    assert not set(fade) & set(f.regs)
    _plain(p, at, "legacy", D.FILTER0 + D.LEGACY, D.SETTINGS_AT[D.LEGACY], vals, ("y", "w"))


# lowpass 4's ramps: the name, the word that says where it goes and what that is multiplied by, its words (was, at, step)
LP4_RAMPS = (("a", 0, None, 24), ("g", 1, None, 17), ("q", 2, 0x3E800000, 31), ("c", 3, None, 38), ("d", 4, None, 45),
             ("b", 14, 0xBE000000, 52))
LP4_TABLE, LP4_LAST = 0x26B3A8, 0x447FC000      # its table, its last index (1023.0)
LP4_STATE = (("u", 5), ("p0", 9), ("p1", 10), ("p2", 11), ("p3", 12))


def _lowpass4(p: Prog, at: D.Right) -> None:
    f = _Loop(p, "lowpass4")
    own = D.FILTER0 + 3
    _states(p, own, D.SETTINGS_AT[3])
    for three in (LP4_RAMPS[:3], LP4_RAMPS[3:]):
        for k, (_n, to, _times, was) in enumerate(three):
            _both(p, k, to, history=False)
            _both(p, 4 + k, was + 1, history=False)
        _simd(p, True)
        p.e(f"R12 = {PER_SAMPLE:#x};")
        for k, (name, _to, times, _was) in enumerate(three):
            if times is not None:
                p.e(f"R13 = {times:#x};")
                p.e(f"F{k} = F{k} * F13;")
            p.e(f"F{8 + k} = F{k} - F{4 + k};")
            p.e(f"F{8 + k} = F12 * F{8 + k};")
            p.e(f"DM({f.at('d' + name)}, I0) = R{8 + k};")
            p.e(f"DM({f.at(name)}, I0) = R{4 + k};")
        _simd(p, False)
        for k, (_n, _to, _times, was) in enumerate(three):
            for j, r in enumerate((4 + k, k, 8 + k)):
                _back(p, r, was + j, history=False)
    for k, (_n, word) in enumerate(LP4_STATE):
        _both(p, k, word)
    _ends(p, at)
    p.e(f"I4 = {LP4_TABLE:#x};")
    p.e(f"I5 = {LP4_TABLE + 4:#x};")
    _simd(p, True)
    for k, (name, _w) in enumerate(LP4_STATE):
        f.put(name, k)
    for name, bits in (("one", ONE), ("four", FOUR), ("half", HALF), ("last", LP4_LAST)):
        f.const(name, bits, 0)
    for name, r in f.regs.items():
        p.e(f"R{r} = DM({f.at(name)}, I0);", name)
    f.run()
    p.e(f"I5 = DM({LANE_B}, I0);", "(the table line's)")
    f.keep(own, dict(LP4_STATE))


def _comb(p: Prog, at: D.Right) -> None:
    from .combs import comb
    comb(p, at)


LOOPS: dict[int, Callable[[Prog, D.Right], None]] = {
    1: _multimode, 2: _equalizer, 3: _lowpass4, 4: _comb, 5: _legacy}


# -- a job -----------------------------------------------------------------------------------------------------------

def _frame(p: Prog, at: D.Right) -> None:
    p.e(f"I0 = {at.work + FRAME + MID:#x};")


def _when(p: Prog, bit: int, is_set: bool, body: Callable[[], None]) -> None:
    """BODY when the job's bit BIT is set (or is not)"""
    skip = p.label("skip")
    p.e(f"R0 = DM({JOB}, I0);")
    p.e(f"R0 = FEXT R0 BY {bit}:1;")
    p.e("R0 = PASS R0;")
    p.jump("EQ" if is_set else "NE", skip)
    body()
    p.place(skip)


def _stock(p: Prog, fn: int, word: int) -> None:
    """stock's function on each lane's mono block, where its amount (its state's first word) is over 0 (at 0 it copies the
    block onto itself); once for a voice alone"""
    for side, (_lane, block, _type) in enumerate(LANES):
        def one(side=side, block=block) -> None:
            off = p.label("off")
            p.e(f"I4 = DM({word}, I{(1, 5)[side]});")
            p.e("R4 = I4;")
            p.e("R0 = DM(0, I4);")
            p.e("R1 = R1 - R1;")
            p.e("COMP(F0, F1);")
            p.jump("LE", off)
            p.e(f"R8 = DM({block}, I0);")
            p.e("R12 = R8;")
            p.e(f"R9 = {D.BLOCK:#x};")
            _ccall(p, fn, pushes=(9,), reserve=True)
            p.place(off)
        if side:
            _when(p, M.ALONE, False, one)
        else:
            one()


def _on(p: Prog, own: int, settings: int, both: Callable[[], None], one: Callable[[], None], none: Callable[[], None]) -> None:
    """BOTH when the stage's amount (its state's first word) is over 0 in both lanes, ONE when in one of them, else NONE"""
    single, off, done = p.label("single"), p.label("off"), p.label("done")
    p.e(f"I2 = DM({own}, I1);")
    p.e(f"I4 = DM({settings}, I5);")
    p.e("R4 = DM(0, I2);")
    p.e("R8 = DM(0, I4);")
    p.e("R1 = R1 - R1;")
    p.e("F0 = MAX(F4, F8);")
    p.e("COMP(F0, F1);")
    p.jump("LE", off)
    p.e("F0 = MIN(F4, F8);")
    p.e("COMP(F0, F1);")
    p.jump("LE", single)
    both()
    p.jump("", done)
    p.place(single)
    one()
    p.jump("", done)
    p.place(off)
    none()
    p.place(done)


def _rate(p: Prog, at: D.Right) -> None:
    """rate reduction, when it is on in a lane"""
    from .rates import rate

    def one() -> None:
        _deal(p, at)
        _stock(p, D.STAGES["SRR"].fn, D.SRR)
        _gather(p, at, None)
    _on(p, D.SRR, D.SETTINGS_AT["SRR"], lambda: rate(p, at), one, lambda: None)


def _bits(p: Prog, at: D.Right) -> None:
    """the block of pairs = the two mono blocks x stock's gain, through bit reduction where it is on"""
    from .rates import bits

    def both() -> None:
        _gather(p, at, None)
        bits(p, at)

    def one() -> None:
        _stock(p, D.STAGES["BR"].fn, D.BR)
        _gather(p, at, D.GAIN_IN)
    _on(p, D.BR, D.SETTINGS_AT["BR"], both, one, lambda: _gather(p, at, D.GAIN_IN))


def _filter(p: Prog, at: D.Right) -> None:
    """both lanes' filter; two different ones: stock's, one lane after the other"""
    from .driver import filter_by_type
    done, apart, side, comb = p.label("filtered"), p.label("apart"), p.label("side"), p.label("comb")
    other = p.label("other")
    p.e(f"R5 = DM({TYPE_A}, I0);")
    p.e(f"R8 = DM({TYPE_B}, I0);")
    p.e("COMP(R5, R8);")
    p.jump("NE", apart)
    for t in (1, 2, 3, 4, 5):
        nxt = p.label(f"pf{t}")
        if t == 4:                              # COMB + (6) is COMB -'s function and state
            p.e("R0 = 0x6;")
            p.e("COMP(R5, R0);")
            p.jump("EQ", comb)
        p.e(f"R0 = {t:#x};")
        p.e("COMP(R5, R0);")
        p.jump("NE", nxt)
        if t == 4:
            p.place(comb)
        LOOPS[t](p, at)
        p.jump("", done)
        p.place(nxt)
    for t in (0, M.NO_FILTER):
        p.e(f"R0 = {t:#x};")
        p.e("COMP(R5, R0);")
        p.jump("EQ", done)
    p.place(apart)
    p.e("R0 = R5 XOR R8;", "COMB - and COMB +: the one pair of numbers with 4 in both and 2 in one")
    p.e("R1 = 0x2;")
    p.e("COMP(R0, R1);")
    p.jump("NE", other)
    p.e("R0 = R5 AND R8;")
    p.e("R1 = 0x4;")
    p.e("COMP(R0, R1);")
    p.jump("EQ", comb)
    p.place(other)
    _deal(p, at)
    p.e("R7 = R7 - R7;", "the lane (a stage keeps R5 R7 R9 R14)")
    p.e(f"R9 = {D.BLOCK:#x};")
    p.e(f"R14 = DM({BLOCK_A}, I0);")
    p.e(f"R5 = DM({TYPE_A}, I0);")
    p.place(side)
    filter_by_type(p)
    _frame(p, at)                               # (LEGACY's crossfade uses I0)
    last = p.label("last")
    p.e("R7 = PASS R7;")
    p.jump("NE", last)
    p.e("R7 = 0x1;")
    p.e(f"I1 = DM({LANE_B}, I0);")
    p.e(f"R14 = DM({BLOCK_B}, I0);")
    p.e(f"R5 = DM({TYPE_B}, I0);")
    p.e(f"R0 = DM({JOB}, I0);")
    p.e(f"R0 = FEXT R0 BY {M.ALONE}:1;")
    p.e("R0 = PASS R0;")
    p.jump("EQ", side)
    p.place(last)
    p.e(f"I1 = DM({LANE_A}, I0);")
    _gather(p, at, None)
    p.place(done)


def _begin(p: Prog, at: D.Right, lanes_at: int) -> None:
    """the job R4's words, I0 I1 I5; a stereo voice's right side brought up to date"""
    from . import right as RT
    mono = p.label("mono")
    p.e(f"DM({JOB}, I0) = R4;")
    p.e(f"R0 = FEXT R4 BY {M.TYPE}:3;")
    p.e(f"DM({TYPE_A}, I0) = R0;")
    p.e(f"R0 = FEXT R4 BY {M.TYPE_2}:3;")
    p.e(f"DM({TYPE_B}, I0) = R0;")
    p.e("R7 = FEXT R4 BY 0:4;")
    p.e(f"R8 = FEXT R4 BY {M.SECOND}:4;")
    p.e(f"R5 = {D.LANE_BYTES:#x};")
    p.e(f"R6 = {lanes_at:#x};")
    p.e(f"R3 = {D.BUFFERS:#x};")
    for voice, lane, block in ((7, LANE_A, BLOCK_A), (8, LANE_B, BLOCK_B)):
        p.e(f"R0 = R{voice} * R5 (SSI);")
        p.e("R0 = R6 + R0;")
        p.e(f"DM({lane}, I0) = R0;")
        p.e(f"I{(1, 5)[voice == 8]} = R0;")
        p.e(f"R2 = LSHIFT R{voice} BY 2;")
        p.e("R2 = R3 + R2;")
        p.e("I4 = R2;")
        p.e("R2 = DM(0, I4);")
        p.e(f"DM({block}, I0) = R2;")
    p.e(f"R0 = FEXT R4 BY {M.STEREO}:1;")
    p.e("R0 = PASS R0;")
    p.jump("EQ", mono)
    p.e("R0 = I1;", "stereo: the right side's words and block")
    p.e(f"R2 = {at.lanes - lanes_at:#x};")
    p.e("R0 = R2 + R0;")
    p.e(f"DM({LANE_B}, I0) = R0;")
    p.e("R0 = LSHIFT R7 BY 7;")
    p.e(f"R2 = {at.blocks:#x};")
    p.e("R0 = R2 + R0;")
    p.e(f"DM({BLOCK_B}, I0) = R0;")
    RT.sync(p, at)
    _frame(p, at)
    p.e(f"I5 = DM({LANE_B}, I0);")
    p.place(mono)


def lanes(p: Prog, at: D.Right) -> None:
    """every stage before the amp on the job's two lanes, in stock's order"""
    def before(key: str, body: Callable[[], None]) -> None:
        _when(p, M.NOT_BEFORE + M.ROUTED[key], False, body)

    def after(key: str, body: Callable[[], None]) -> None:
        _when(p, M.AFTER + M.ROUTED[key], True, body)

    _bits(p, at)
    before("OVER", lambda: _over(p, at))
    _dc(p, at)
    before("SRR", lambda: _rate(p, at))
    before("BW", lambda: _bw(p, at))
    _filter(p, at)
    after("OVER", lambda: _over(p, at, "over_after"))
    after("SRR", lambda: _rate(p, at))
    after("BW", lambda: _bw(p, at))
    _deal(p, at)


def chain(p: Prog, at: D.Right, lanes_at: int) -> None:
    """every voice's stages before the amp: the block's jobs, then each"""
    job, done = p.label("job"), p.label("jobs")
    M.jobs(p, at)
    _frame(p, at)
    for m, k in enumerate(OLD_M):
        p.e(f"R0 = M{m};")
        p.e(f"DM({k}, I0) = R0;")
    p.e(f"R0 = {at.match + M.JOBS:#x};")
    p.place(job)
    p.e("I4 = R0;")
    p.e("R4 = DM(I4, M6);")
    p.e("R0 = I4;")
    p.e(f"DM({NEXT}, I0) = R0;")
    p.e("R4 = PASS R4;")
    p.jump("EQ", done)
    _begin(p, at, lanes_at)
    lanes(p, at)
    p.e(f"R0 = DM({NEXT}, I0);")
    p.jump("", job)
    p.place(done)
    for m, k in enumerate(OLD_M):
        p.e(f"R0 = DM({k}, I0);")
        p.e(f"M{m} = R0;")
    p.e(f"R9 = {D.BLOCK:#x};")
    p.e("R11 = R11 - R11;")
    p.e(f"R13 = {D.VOICES:#x};")
