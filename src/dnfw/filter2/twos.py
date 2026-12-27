# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 of two mono voices at once (docs/design/dsp-load/voice-chain.md, section 22). In a build with the voice chain
(dnfw.filter2.sides): only a caller that gives program.unit_program a `Twos` gets any of this.

Before the mono pass, `scan` looks at every ON slot once, in the slots' order. A slot of TYPE 1..6 waits for the next one with
the same loop (right.LOOP_OF: both combs share one) and the same BW.RT, a slot of TYPE 7..11 for one with the same model (an SVF in
LP24 for another in LP24); the two then run together and leave the mono pass's ON bits. What is left (a slot without a partner, a slot whose hold still runs, a pair the frame's deadline does not let
in) is the mono pass's, as it is: it admits each of those slots by its own, smaller, bound.

A pair's settings are made by the mono pass's own code, a voice after the other. Then the input, the base-width band, the filter
and the mix run on one block of pairs (a0 b0 a1 b1 ...) in dual-data mode, by the voice chain's loops, as filter2.right runs a stereo
voice's two sides. Each lane has its own settings and histories here, so nothing is copied: a voice may change its partner every
block.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from ..engines.analog2.filters import models as M
from ..perc import guard as G
from ..perc.dsl import Prog
from ..voicechain import design as VD, pairs as PR
from . import analogs as AN, design as D, program as P, right as RT, stock as ST

C = D.C


class Twos(NamedTuple):
    """where a pair is worked on; both may be a Right's (its voice.work, its dry), used one after the other"""
    work: int                   # L1, voicechain.pairs.WORK_BYTES, on 8 bytes
    dry: int                    # L1, BYTES, on 8 bytes


# from `dry`: what filter2.right keeps there (the dry block, the two lanes' words), then two words a lane (a0 b0), then the scan's own
LANE_PAIRS = ("gain", "mix", "source", "block", "slot")
AT = {n: RT.DRY_BYTES + 8 * k for k, n in enumerate(LANE_PAIRS)}
_SCAN = RT.DRY_BYTES + 8 * len(LANE_PAIRS)
SIDE, PARALLEL, SCAN = _SCAN, _SCAN + 4, _SCAN + 8      # the lane being set up, whether a lane is in PAR, the slot looked at
WAITING = _SCAN + 12                            # by class (2 x the loop's number + BW.RT): 1 + the slot that waits, 0 none
LP24 = 6                                        # the SVF in LP24 (twice through its loop). Any other ANALOG type's number is its TYPE
CLASSES = 2 * (AN.FIRST + AN.NO_MODEL)
assert max(RT.LOOP_OF.values()) < LP24 < AN.FIRST
BYTES = WAITING + 4 * CLASSES
assert RT.DRY_BYTES % 8 == 0
# cycles a pair is expected to take on the unit: an ESTIMATE (as right.BOUNDS), under twice the mono slot's: nothing of this has run on a DN2
PAIR = "wr_f2_two"                              # (no instruction of its own: the step counts the pairs here)
BOUND, BOUND_ANALOG = D.F2_BOUND_STOCK * 7 // 4, D.F2_BOUND_ANALOG * 7 // 4


def _right(at: Twos) -> RT.Right:
    """AT as filter2.right's own code wants it (only the two work memories are read)"""
    voice = VD.Right(mask=0, lanes=0, memory=0, blocks=0, rings=0, work=at.work, match=0)
    return RT.Right(voice=voice, dry=at.dry, states=0, inputs=0, analog=0, rings=0)


def scan(p: Prog, at: Twos, slots: int, mono: Callable[[], None], X: M.Ctx, slot_sw: int, half_sw: int) -> None:
    """the pairs, then MONO when a slot is still ON. X, SLOT_SW, HALF_SW: a2f's, for the ANALOG types (filter2.analogs)"""
    if p.run:
        mono()                                  # (the run-mode model has no stock types)
        return
    r = _right(at)
    RT._clean(p)
    RT._moves(p, r, save=True)
    p.iconst(0, 0)
    for k in range(2, CLASSES):
        p.st(at.dry + WAITING + 4 * k, 0)
    p.st(at.dry + SCAN, 0)
    again, nxt = p.label("two"), p.label("twon")
    p.place(again)
    _look(p, at, slots, nxt)
    _pair(p, at, r, slots, X, slot_sw, half_sw)
    p.place(nxt)
    p.ld(8, at.dry + SCAN)
    p.iconst(9, 1)
    p.iop(8, 8, "+", 9)
    p.st(at.dry + SCAN, 8)
    p.iconst(9, 16)
    p.e("COMP(R8, R9);")
    p.jump("LT", again)
    RT._moves(p, r, save=False)
    p.ld(1, C["mask"])
    p.iconst(12, 0xFFFF)
    p.iop(1, 1, "AND", 12)
    p.ifz(1, "NE", mono)


def _look(p: Prog, at: Twos, slots: int, nxt: str) -> None:
    """slot SCAN: to NXT unless it makes a pair that the deadline lets in; then its two slots are in AT[slot]"""
    p.ld(8, at.dry + SCAN)
    p.ld(1, C["mask"])
    p.iconst(9, 0)
    p.iop(9, 9, "-", 8)
    p.e("R1 = LSHIFT R1 BY R9;")
    p.e("R1 = FEXT R1 BY 0:1;")
    p.e("R1 = PASS R1;")
    p.jump("EQ", nxt)                           # not ON
    p.lsh(9, 8, 4)
    p.iconst(12, slots)
    p.iop(9, 9, "+", 12)
    p.seti(1, 9)
    p.ldi(5, 1, 1)
    p.ldi(4, 0, 1)
    p.lsh(5, 5, -28)                            # R5: the TYPE
    p.e("R5 = PASS R5;")
    p.jump("EQ", nxt)
    p.iconst(12, D.N_TYPES - 1)
    p.e("COMP(R5, R12);")
    p.jump("GT", nxt)
    _class(p)
    p.lsh(9, 8, 4)                              # its hold: STATE + 48 s
    p.lsh(10, 8, 5)
    p.iop(9, 9, "+", 10)
    p.iconst(12, D.STATE + 4 * D.HOLD)
    p.iop(9, 9, "+", 12)
    p.seti(2, 9)
    p.ldi(0, 0, 2)
    p.e("R0 = PASS R0;")
    p.jump("NE", nxt)
    p.lsh(5, 5, 2)
    p.iconst(12, at.dry + WAITING)
    p.iop(9, 12, "+", 5)
    p.seti(3, 9)
    p.iconst(10, 1)
    p.iop(9, 8, "+", 10)
    p.ldi(4, 0, 3)                              # R4: who waits
    p.sti(0, 3, 9)
    p.e("R4 = PASS R4;")
    p.jump("EQ", nxt)                           # nobody: this slot does now
    p.iconst(0, 0)
    p.sti(0, 3, 0)
    p.e("R4 = R4 - R10;")
    p.st(at.dry + AT["slot"], 4)
    p.st(at.dry + AT["slot"] + 4, 8)
    _fits(p, nxt)


def _class(p: Prog) -> None:
    """R5 = 2 x the loop of TYPE R5 + BW.RT (bit 30 of the slot's w0, R4)"""
    p.iconst(12, AN.FIRST)
    p.if_(5, "LT", 12, lambda: _stock_loop(p), lambda: _analog_loop(p), kind="i")
    p.lsh(5, 5, 1)
    p.e("R4 = FEXT R4 BY 30:1;")
    p.iop(5, 5, "OR", 4)


def _analog_loop(p: Prog) -> None:
    """R5 = the loop of TYPE R5 (7..11): itself, or LP24 when w0 (R4) says an SVF in LP24"""
    lo, hi = AN.LP24_KNOBS

    def svf() -> None:
        p.e("R0 = FEXT R4 BY 22:7;")            # MODE's knob
        p.iconst(9, lo)
        p.iconst(10, hi)
        p.if_(0, "GE", 9, lambda: p.if_(0, "LE", 10, lambda: p.iconst(5, LP24), kind="i"), kind="i")
    p.if_(5, "EQ", 12, svf, kind="i")


def _stock_loop(p: Prog) -> None:
    """R5 = the loop of TYPE R5 (1..6). Two types a loop: the combs; LOWPASS 4 and the EQUALIZER have each other's numbers"""
    kinds = 0
    for t, key in RT.LOOP_OF.items():
        kinds |= key << 4 * t
    p.iconst(0, kinds)
    p.lsh(5, 5, 2)
    p.iconst(9, 0)
    p.iop(9, 9, "-", 5)
    p.e("R5 = LSHIFT R0 BY R9;")
    p.e("R5 = FEXT R5 BY 0:4;")


def _fits(p: Prog, nxt: str) -> None:
    """to NXT when the pair is not expected to end before the frame's deadline (program._admit's test). R5: 4 x its class"""
    fit = p.label("twofit")
    p.ld(10, G.INS_DEADLINE)
    p.e("R10 = PASS R10;")
    p.jump("EQ", fit)
    p.e("R8 = EMUCLK;")
    p.e("R6 = PASS R8;")
    P._add_back(p)
    p.e("R8 = PASS R6;")
    p.ld(12, G.MARK0)
    p.e("R8 = R8 - R12;")
    p.iconst(7, BOUND)
    p.iconst(6, BOUND_ANALOG)
    p.iconst(12, 4 * 2 * LP24)
    p.e("COMP(R5, R12);")
    p.e("IF GE R7 = PASS R6;", "an ANALOG type's")
    p.e("R8 = R8 + R7;")
    p.e("COMP(R8, R10);")
    p.jump("GT", nxt)
    p.place(fit)


def _pair(p: Prog, at: Twos, r: RT.Right, slots: int, X: M.Ctx, slot_sw: int, half_sw: int) -> None:
    p.place(PAIR)
    p.iconst(0, 0)
    p.st(at.dry + SIDE, 0)
    p.st(at.dry + PARALLEL, 0)
    lane = p.label("twolane")
    p.place(lane)
    _lane(p, at, slots, X, slot_sw)
    p.ld(8, at.dry + SIDE)
    p.iconst(9, 4)
    p.iop(8, 8, "+", 9)
    p.st(at.dry + SIDE, 8)
    p.e("COMP(R8, R9);")
    p.jump("EQ", lane)
    _input(p, at, r)
    RT._band(p, r, post=False)
    p.ld(5, C["typ"])                           # (lane B's: lane A's has the same loop)
    p.iconst(12, AN.FIRST)
    p.if_(5, "LT", 12, lambda: p.call(RT.STOCK_SUB, lambda: RT._stock(p, r)), lambda: AN.run(p, X, half_sw, RT._x(r)), kind="i")
    RT._clean(p)
    RT._band(p, r, post=True)
    _mix(p, at, r)
    _ends(p, at, "block")
    PR._deal(p, r.voice)
    RT._clean(p)
    p.iconst(1, 1)                              # both done: not the mono pass's
    p.ld(2, C["mask"])
    for side in (0, 4):
        p.ld(0, at.dry + AT["slot"] + side)
        p.e("R0 = LSHIFT R1 BY R0;")
        p.e("R2 = R2 XOR R0;")
    p.st(C["mask"], 2)


def _lane(p: Prog, at: Twos, slots: int, X: M.Ctx, slot_sw: int) -> None:
    """lane SIDE (0, 4): its slot's settings, by the mono pass's code; its lane's words and its pairs' words"""
    RT._clean(p)
    p.ld(8, at.dry + SIDE)
    p.iconst(9, at.dry + AT["slot"])
    p.iop(8, 8, "+", 9)
    p.seti(1, 8)
    p.ldi(0, 0, 1)
    p.st(C["s"], 0)
    P._slot(p, slots)
    ST.floats(p)
    P._band_setup(p)
    P._gains_of(p)

    def analog() -> None:
        P._analog_ready(p)
        AN.lane(p, X, slot_sw, D.A2_STATE, None, at.dry + SIDE)
    p.ld(5, C["typ"])
    p.iconst(12, AN.FIRST)
    p.if_(5, "LT", 12, lambda: ST.settings(p), analog, kind="i")
    RT._clean(p)
    p.ld(8, at.dry + SIDE)                      # I1: the lane's words (VD.LANE_BYTES a lane)
    p.iconst(12, at.dry + RT.LANES)
    p.ifz(8, "NE", lambda: p.iconst(12, at.dry + RT.LANES + VD.LANE_BYTES))
    p.seti(1, 12)
    p.ld(0, C["bw"])
    p.sti(VD.BW, 1, 0)
    p.sti(VD.SETTINGS_AT["BW"], 1, 0)
    p.ld(0, C["st"])                            # (an ANALOG type's: unread)
    for key in sorted(set(RT.LOOP_OF.values())):
        p.sti(VD.FILTER0 + key, 1, 0)
        p.sti(VD.SETTINGS_AT[key], 1, 0)
    p.iconst(12, D.LEG_XF)
    p.iop(0, 12, "+", 0)
    p.sti(VD.XF, 1, 0)
    p.ld(8, at.dry + SIDE)                      # I3: this lane's word of each pair
    p.iconst(12, at.dry)
    p.iop(8, 8, "+", 12)
    p.seti(3, 8)

    def keep(name: str, reg: int) -> None:
        p.sti(AT[name] // 4, 3, reg)
    P._mix_of(p)
    keep("mix", 4)
    p.ld(1, C["w1"])
    P._drive(p)                                 # F4: 1 + DRIV (as program._input)
    p.ld(10, C["bufb"])
    keep("block", 10)
    P._bit(p, 11, 16)

    def par() -> None:
        p.st(at.dry + PARALLEL, 11)
        P._ptr(p, 10, D.F2_IN, 7)
        p.ld(12, C["gip"])
    p.ld(12, C["gis"])
    p.ifz(11, "NE", par)
    p.fop(4, 4, "*", 12)
    keep("source", 10)
    keep("gain", 4)


def _ends(p: Prog, at: Twos, name: str) -> None:
    """the job's two blocks (pairs._gather, _deal) = the lanes' words NAME"""
    RT._clean(p)
    p.ld(8, at.dry + AT[name])
    p.ld(9, at.dry + AT[name] + 4)
    RT._blocks(p, _right(at))


def _input(p: Prog, at: Twos, r: RT.Right) -> None:
    """`dry` = the two blocks; X = them, or where a lane is in PAR its render, times each lane's gain"""
    _ends(p, at, "block")
    PR._gather(p, r.voice._replace(work=at.dry - PR.BLOCK), None)
    RT._clean(p)
    p.iconst(2, at.dry)

    def renders() -> None:
        _ends(p, at, "source")
        PR._gather(p, r.voice, None)
        RT._clean(p)
        p.iconst(2, RT._x(r))
    p.ld(0, at.dry + PARALLEL)
    p.ifz(0, "NE", renders)
    p.seti(2, 2)
    p.iconst(8, RT._x(r))
    p.seti(3, 8)
    p.e("M4 = 0x2;")
    p.e(f"R10 = {VD.BLOCK:#x};")
    PR._simd(p, True)
    p.e(f"R0 = DM({at.dry + AT['gain']:#x});")
    p.e("R4 = DM(I2, M4);")

    def pair() -> None:
        p.raw("      F8 = F0 * F4, R4 = DM(I2, M4);")
        p.raw("      DM(I3, M4) = R8;")
    p.loop_hw(None, pair, cnt=10)
    PR._simd(p, False)
    RT._clean(p)


def _mix(p: Prog, at: Twos, r: RT.Right) -> None:
    """X = dry + m (OUT_GAIN X - dry), each lane its own m (right.MIX; the output gain is the lanes' one TYPE's)"""
    RT._clean(p)
    p.ld(0, C["gout"])
    RT._both(p, 0)
    for i, addr in ((2, RT._x(r)), (3, at.dry - 8), (0, at.dry - 8), (1, RT._x(r) - 8 * RT.AHEAD)):
        p.e(f"R2 = {addr:#x};")
        p.e(f"I{i} = R2;")
    p.e("M4 = 0x2;")
    p.e(f"R10 = {VD.BLOCK + RT.AHEAD:#x};")
    PR._simd(p, True)
    p.e(f"R1 = DM({at.dry + AT['mix']:#x});")

    def pair() -> None:
        for ln in RT.MIX:
            p.raw(f"      {ln}")
    p.loop_hw(None, pair, cnt=10)
    PR._simd(p, False)
    RT._clean(p)
