# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 of a stereo voice, left and right at once (docs/design/dsp-load/voice-chain.md, "FILTER 2 in stereo"). In a build
with the stereo samples (dnfw.filter2.sides): only a caller that gives program.unit_program and cap_program a `Right` gets any of this.

Once a block, when a slot is ON, `before` tests the right sides' mask. No stereo voice: the mono pass, as it is. Else `voices` runs
the stereo slots, takes them out of the mono pass's ON bits and goes on to it, so a mono slot's instructions never change.

A stereo slot's settings are made once, by the mono pass's own code on the left's state (stock's setups, the envelope, the
cutoff). Then its input, base-width band, filter and mix run on one block of pairs (l0 r0 l1 r1 ...) in dual-data mode, the band
and the filters by the voice chain's loops (dnfw.voicechain.pairs). The right side keeps only its histories (`REC_BYTES` a voice)
and a comb's delay. An ANALOG type's loop is its model's own on two lanes (dnfw.filter2.analogs); a2f's slot work runs once a side.

The right's histories follow the left's: they are the left's when the voice turns stereo, takes another TYPE or starts a note (stock's
reset), and its own from there on. `valid` holds the voices whose right side ran whenever their left did; a build that lets
another code run FILTER 2 in between must zero it (the rule of the design's section 14).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from ..engines.analog2.filters import models as M, program as AP
from ..perc.dsl import Prog
from ..voicechain import design as VD, pairs as PR
from . import analogs as AN, design as D, program as P, stock as ST

C = D.C


class Right(NamedTuple):
    """where the right sides live. VOICE: the voice chain's (its mask, right blocks and pair memory: free again once the chain
    has run)"""
    voice: VD.Right
    dry: int                    # L1, DRY_BYTES, on 8 bytes: the block before FILTER 2, as pairs; the two lanes' words after it
    states: int                 # 16 x REC_BYTES
    inputs: int                 # 16 x 128 bytes: PAR's input, the right render as it entered the chain
    analog: int                 # 16 x design.A2_SLOT_BYTES: the ANALOG types' states
    rings: int                  # 16 x design.RING_STRIDE: the combs' delays


# a voice's record: the filter's state words 0..17 (only its history is used, and a comb's delay's address), the band's words 6
# and 7. The settings are read from the left's state (voicechain.design.SETTINGS_AT)
REC_BYTES, STATE_WORDS, BAND = 0x80, 18, 0x30   # BAND + 4 x 6 = the first word after the filter's
assert BAND + 4 * 6 == 4 * STATE_WORDS
LANES = 0x120                                   # the lanes' words, from `dry`
DRY_BYTES = LANES + 2 * VD.LANE_BYTES
AHEAD = 3                                       # the mix loop's samples under way; it reads 1 pair before `dry`, writes 3 before X
LOOP_OF = {1: 1, 2: 3, 3: 2, 4: 4, 5: 5, 6: 4}  # FILTER 2 TYPE -> the DSP type number of pairs.LOOPS
# cycles a stereo slot is expected to take on the unit (_admit): ESTIMATES, set above the runner's instruction ratios to the mono pass
# (0.8 to 1.05 for TYPE 1..6, 1.1 to 1.2 for the ANALOG types): nothing of this has run on a DN2
BOUNDS = (D.F2_BOUND_STOCK * 3 // 2, D.F2_BOUND_ANALOG * 7 // 4)
# words of FILTER 2's own L1 nothing uses (design.STATE: words 1..5 of a slot are spare): slots 0 and 1
W = {n: D.STATE + 4 * (1 + k % 5) + D.SLOT_BYTES * (k // 5) for k, n in enumerate(
    ("valid", "todo", "new", "again", "gain"))}
STOCK_SUB = "f2sty"                             # _stock's one copy (filter2.twos runs it too)
VOICES, MONO, END = "wr_f2_st", "wr_f2_st_mono", "wr_f2_st_end"


def _clean(p: Prog) -> None:
    """what the DSL remembers of the registers is void (hand-written code ran)"""
    p.known.clear()
    p.ibias.clear()
    p._mg = p._mv = p._last_mv = None


def before(p: Prog, at: Right, mono: Callable[[], None]) -> None:
    """a slot is ON: the stereo voices first (VOICES, out of line), then MONO for the others"""
    p.e(f"R0 = DM({at.voice.mask:#x});", "the voices with a right side")
    p.e("R0 = PASS R0;")
    p.jump("NE", VOICES)
    p.e(f"DM({W['valid']:#x}) = R0;", "none: no right side's history is good any more")
    p.place(MONO)
    mono()
    p.place(END)


def voices(p: Prog, X: M.Ctx, slots: int, slot_sw: int, at: Right, half_sw: int) -> None:
    """every ON slot with a right side"""
    p.place(VOICES)
    _clean(p)
    p.ld(0, at.voice.mask)
    p.ld(2, W["valid"])
    p.iop(2, 2, "AND", 0)
    p.st(W["valid"], 2)
    p.ld(1, C["mask"])
    p.iop(0, 0, "AND", 1)
    p.st(W["todo"], 0)
    p.iop(1, 1, "XOR", 0)
    p.st(C["mask"], 1)                          # (its PAR bits stay)
    p.iconst(0, 0)
    p.st(C["s"], 0)
    _moves(p, at, save=True)
    again = p.label("voice")
    p.place(again)
    p.ld(0, W["todo"])
    p.iconst(12, 1)
    p.iop(2, 0, "AND", 12)
    p.lsh(0, 0, -1)
    p.st(W["todo"], 0)

    def on() -> None:
        P._slot(p, slots)
        p.iconst(12, D.N_TYPES - 1)
        p.if_(5, "LE", 12, lambda: p.ifz(5, "NE", lambda: P._admit(p, lambda: _voice(p, X, slot_sw, at, half_sw), BOUNDS)), kind="i")
    p.ifz(2, "NE", on)
    p.ld(8, C["s"])
    p.iconst(9, 1)
    p.iop(8, 8, "+", 9)
    p.st(C["s"], 8)
    p.ld(0, W["todo"])
    p.e("R0 = PASS R0;")
    p.jump("NE", again)
    _moves(p, at, save=False)
    p.ld(1, C["mask"])
    p.iconst(12, 0xFFFF)
    p.iop(1, 1, "AND", 12)
    p.e("R1 = PASS R1;")
    p.jump("NE", MONO)
    p.jump("", END)


def _moves(p: Prog, at: Right, save: bool) -> None:
    """M0..M3, the caller's: the combs and lowpass 4 use them (pairs.OLD_M)"""
    _frame(p, at)
    for m, k in enumerate(PR.OLD_M):
        for ln in ((f"R0 = M{m};", f"DM({k}, I0) = R0;") if save else (f"R0 = DM({k}, I0);", f"M{m} = R0;")):
            p.e(ln)
    _clean(p)


def _frame(p: Prog, at: Right) -> None:
    p.e(f"I0 = {at.voice.work + PR.FRAME + PR.MID:#x};")


def _voice(p: Prog, X: M.Ctx, slot_sw: int, at: Right, half_sw: int) -> None:
    _clean(p)
    _follow(p)
    ST.floats(p)
    P._band_setup(p)
    P._gains_of(p)

    def elektron(then: Callable[[], None], else_: Callable[[], None] | None = None) -> None:
        p.ld(5, C["typ"])
        p.iconst(12, 7)
        p.if_(5, "LT", 12, then, else_, kind="i")

    def ready() -> None:
        ST.settings(p)
        _clean(p)
        _history(p, at)
    elektron(ready)
    _band_history(p, at)
    _lanes(p, at)
    _input(p, at)
    _band(p, at, post=False)
    elektron(lambda: p.call(STOCK_SUB, lambda: _stock(p, at)), lambda: _analog(p, X, slot_sw, at, half_sw))
    _band(p, at, post=True)
    _mix(p, at)
    _ends(p, at, at.voice.blocks)
    PR._deal(p, at.voice)
    _clean(p)
    p.ld(0, C["s"])
    p.iconst(1, 1)
    p.e("R1 = LSHIFT R1 BY R0;")
    p.ld(0, W["valid"])
    p.iop(0, 0, "OR", 1)
    p.st(W["valid"], 0)


def _shifted(p: Prog, d: int, addr: int) -> None:
    """Rd = bit s of the word at ADDR"""
    p.ld(0, addr)
    p.ld(1, C["s"])
    p.iconst(12, 0)
    p.iop(1, 12, "-", 1)
    AP.lshr(p, d, 0, 1)
    p.iconst(12, 1)
    p.iop(d, d, "AND", 12)


def _follow(p: Prog) -> None:
    """W[new]: the right side did not run when the left last did, or another TYPE; W[again]: that, or a note a block ago (stock's
    reset). Before the settings: they take the TYPE"""
    _shifted(p, 2, W["valid"])
    p.iop(2, 2, "XOR", 12)
    p.ld(8, C["sp"])
    p.seti(2, 8)
    p.ldi(9, D.TTAG, 2)
    p.ld(12, C["typ"])
    p.if_(9, "NE", 12, lambda: p.iconst(2, 1), kind="i")
    p.st(W["new"], 2)
    p.ipass(8, 2)
    _shifted(p, 2, C["tn"])
    p.iop(2, 2, "OR", 8)
    p.st(W["again"], 2)


def _at(p: Prog, d: int, base: int, log2: int) -> None:
    """Rd = BASE + (s << LOG2)"""
    p.ld(0, C["s"])
    p.lsh(0, 0, log2)
    p.iconst(12, base)
    p.iop(d, 12, "+", 0)


def _ends(p: Prog, at: Right, right: int, left: int | None = None) -> None:
    """the job's two blocks (pairs._gather, _deal): the slot's in LEFT and RIGHT (LEFT None: its own block)"""
    _clean(p)
    if left is None:
        p.ld(8, C["bufb"])
    else:
        _at(p, 8, left, 7)
    _at(p, 9, right, 7)
    _blocks(p, at)


def _blocks(p: Prog, at: Right) -> None:
    """... = R8, R9"""
    _frame(p, at)
    p.e(f"DM({PR.BLOCK_A}, I0) = R8;")
    p.e(f"DM({PR.BLOCK_B}, I0) = R9;")


def _band_history(p: Prog, at: Right) -> None:
    """W[again]: the right band's two words are the left's"""
    p.ld(2, W["again"])

    def copy() -> None:
        p.ld(8, C["bw"])
        p.seti(2, 8)
        _at(p, 8, at.states + BAND, 7)
        p.seti(3, 8)
        for k in (6, 7):
            p.ldi(0, k, 2)
            p.sti(k, 3, 0)
    p.ifz(2, "NE", copy)


def _history(p: Prog, at: Right) -> None:
    """W[again]: the right filter's words are the left's. A comb keeps its own delay and is cleared as stock clears it: a note leaves
    the place it last read from, so that word is the left's only when the right side is W[new]"""
    def copy() -> None:
        p.ld(8, C["st"])
        p.seti(2, 8)
        _at(p, 8, at.states, 7)
        p.seti(3, 8)

        def word() -> None:
            p.raw("      R0 = DM(I2, M6);")
            p.raw("      DM(I3, M6) = R0;")
        p.loop_hw(STATE_WORDS, word)

    def comb() -> None:
        p.ld(2, W["new"])
        p.ifz(2, "NE", copy)
        _at(p, 8, at.states, 7)
        p.seti(3, 8)
        assert D.RING_STRIDE == (1 << 15) + (1 << 9)     # (2026-12-25) design.side_ring: RINGS + SIDE_SHIFT + s x RING_STRIDE
        p.ld(0, C["s"])
        p.lsh(12, 0, 9)
        p.lsh(0, 0, 15)
        p.iop(0, 12, "+", 0)
        p.iconst(12, D.SIDE_SHIFT)
        p.iop(0, 12, "+", 0)
        p.iconst(12, at.rings)
        p.iop(0, 12, "+", 0)
        p.sti(VD.COMB_RING_WORD // 4, 3, 0)
        for off, value in VD.COMB_CLEAR:
            p.iconst(0, value)
            p.sti(off // 4, 3, 0)

    def by_type() -> None:
        p.ld(5, C["typ"])
        p.iconst(12, 2)
        p.iop(5, 5, "OR", 12)                   # 4 | 2 = 6 | 2 = 6: both combs
        p.iconst(12, 6)
        p.if_(5, "EQ", 12, comb, copy, kind="i")
    p.ld(2, W["again"])
    p.ifz(2, "NE", by_type)


def _lanes(p: Prog, at: Right) -> None:
    """the two lanes' words: each side's band and filter states (one place for every type; an ANALOG type's are unread), and the
    settings, both sides' in the left's"""
    a = at.dry + LANES
    p.iconst(8, a)
    p.seti(1, 8)
    p.iconst(8, a + VD.LANE_BYTES)
    p.seti(3, 8)
    kinds = sorted(set(LOOP_OF.values()))
    p.ld(0, C["bw"])
    p.sti(VD.BW, 1, 0)
    p.sti(VD.SETTINGS_AT["BW"], 3, 0)
    p.ld(0, C["st"])
    for t in kinds:
        p.sti(VD.FILTER0 + t, 1, 0)
        p.sti(VD.SETTINGS_AT[t], 3, 0)
    p.iconst(12, D.LEG_XF)
    p.iop(0, 12, "+", 0)
    for i in (1, 3):
        p.sti(VD.XF, i, 0)
    _at(p, 8, at.states, 7)
    for t in kinds:
        p.sti(VD.FILTER0 + t, 3, 8)
    p.iconst(12, BAND)
    p.iop(8, 8, "+", 12)
    p.sti(VD.BW, 3, 8)


def _loop(p: Prog, at: Right, key: VD.Key) -> None:
    lanes = at.dry + LANES
    _frame(p, at)
    p.e(f"I1 = {lanes:#x};")
    p.e(f"R0 = {lanes + VD.LANE_BYTES:#x};")
    p.e("I5 = R0;")
    p.e(f"DM({PR.LANE_B}, I0) = R0;")
    if key == "BW":
        PR._bw(p, at.voice)
    else:
        PR.LOOPS[int(key)](p, at.voice)
    p.e(f"I5 = {D.BASE:#x};", "FILTER 2's own words again")
    _clean(p)


def _band(p: Prog, at: Right, post: bool) -> None:
    """the base-width band when BW.RT says here (program._band_render)"""
    p.ld(0, C["w0"])
    p.lsh(0, 0, -30)
    p.iconst(12, 1)
    p.iop(0, 0, "AND", 12)
    p.ifz(0, "NE" if post else "EQ", lambda: p.call("f2sbw", lambda: _loop(p, at, "BW")))


def _x(at: Right) -> int:
    return at.voice.work + PR.BLOCK


def _both(p: Prog, *regs: int) -> None:
    for r in regs:
        p.e(f"S{r} = R{r};", "both sides")


def _scale(p: Prog, at: Right, source: int) -> None:
    """X = SOURCE x W[gain], pairs"""
    p.ld(0, W["gain"])
    _both(p, 0)
    p.e(f"R1 = {source:#x};")
    p.e("I2 = R1;")
    p.e(f"R1 = {_x(at):#x};")
    p.e("I3 = R1;")
    p.e("M4 = 0x2;")
    p.e(f"R10 = {VD.BLOCK:#x};")
    PR._simd(p, True)
    p.e("R4 = DM(I2, M4);")

    def pair() -> None:
        p.raw("      F8 = F0 * F4, R4 = DM(I2, M4);")
        p.raw("      DM(I3, M4) = R8;")
    p.loop_hw(None, pair, cnt=10)
    PR._simd(p, False)
    _clean(p)


def _input(p: Prog, at: Right) -> None:
    """`dry` = the block; X = it, or PAR's input, times the type's gain and DRIV's (program._input)"""
    _ends(p, at, at.voice.blocks)
    PR._gather(p, at.voice._replace(work=at.dry - PR.BLOCK), None)
    _clean(p)
    P._bit(p, 11, 16)
    p.ld(1, C["w1"])
    P._drive(p)

    def gain(name: str) -> None:
        p.ld(12, C[name])
        p.fop(4, 4, "*", 12)
        p.st(W["gain"], 4)

    def par() -> None:
        gain("gip")
        _ends(p, at, at.inputs, D.F2_IN)
        PR._gather(p, at.voice, None)
        _scale(p, at, _x(at))

    def ser() -> None:
        gain("gis")
        _scale(p, at, at.dry)
    p.ifz(11, "NE", par, ser)


def _stock(p: Prog, at: Right) -> None:
    """TYPE 1..6: the voice chain's loops on X"""
    done = p.label("filtered")
    p.ld(5, C["typ"])
    for key in sorted(set(LOOP_OF.values())):
        nxt = p.label("notit")
        hit = p.label("it")
        types = [t for t, k in LOOP_OF.items() if k == key]
        for t in types[:-1]:
            p.e(f"R0 = {t:#x};")
            p.e("COMP(R5, R0);")
            p.jump("EQ", hit)
        p.e(f"R0 = {types[-1]:#x};")
        p.e("COMP(R5, R0);")
        p.jump("NE", nxt)
        p.place(hit)
        _loop(p, at, key)
        p.jump("", done)
        p.place(nxt)
    p.place(done)


def _analog(p: Prog, X: M.Ctx, slot_sw: int, at: Right, half_sw: int) -> None:
    """TYPE 7..11: a2f's slot work on each side's own state, then both sides through the model at once (dnfw.filter2.analogs)"""
    P._analog_ready(p)
    _analog_history(p, at)
    AN.lane(p, X, slot_sw, D.A2_STATE, 0)
    AN.lane(p, X, slot_sw, at.analog, 4)
    AN.run(p, X, half_sw, _x(at))
    _clean(p)


def _analog_history(p: Prog, at: Right) -> None:
    """W[new]: the right ANALOG state is the left's"""
    p.ld(2, W["new"])

    def copy() -> None:                         # (its reset at a note is its own: slot_work's)
        _at(p, 8, D.A2_STATE, 6)
        p.seti(2, 8)
        _at(p, 8, at.analog, 6)
        p.seti(3, 8)

        def word() -> None:
            p.raw("      R0 = DM(I2, M6);")
            p.raw("      DM(I3, M6) = R0;")
        p.loop_hw(AP.SLOT_WORDS, word)
    p.ifz(2, "NE", copy)
    _clean(p)


# the mix, a sample in five instructions, `AHEAD` samples under way: program._mix's operations in its order (F0 the output gain,
# F1 MIX; R12 and R13 the dry sample, read twice). A word that is not finite leaves as 0.0
MIX = ("F3 = F2 - F2, R12 = DM(I3, M4);", "COMP(F3, F3), R4 = DM(I2, M4);", "IF NE R2 = R2 XOR R2;",
       "F8 = F0 * F4, F5 = F8 - F12, DM(I1, M4) = R2;", "F9 = F1 * F5, F2 = F9 + F13, R13 = DM(I0, M4);")


def _mix(p: Prog, at: Right) -> None:
    """X = dry + m (OUT_GAIN X - dry), pairs, in place"""
    _clean(p)
    P._mix_of(p)
    p.e("R1 = R4;")
    p.ld(0, C["gout"])
    _both(p, 0, 1)
    for i, addr in ((2, _x(at)), (3, at.dry - 8), (0, at.dry - 8), (1, _x(at) - 8 * AHEAD)):
        p.e(f"R2 = {addr:#x};")
        p.e(f"I{i} = R2;")
    p.e("M4 = 0x2;")
    p.e(f"R10 = {VD.BLOCK + AHEAD:#x};")
    PR._simd(p, True)

    def pair() -> None:
        for ln in MIX:
            p.raw(f"      {ln}")
    p.loop_hw(None, pair, cnt=10)
    PR._simd(p, False)
    _clean(p)


def capture(p: Prog, at: Right) -> None:
    """wr_f2cap, after the left's copies: each PAR slot's right render into `inputs` (in our chain: no register to keep)"""
    p.ld(8, at.voice.mask)
    p.ld(1, C["mask"])
    p.lsh(1, 1, -16)
    p.iop(8, 8, "AND", 1)

    def copies() -> None:
        voice, nxt = p.label("capv"), p.label("capn")
        p.e(f"R9 = {at.voice.blocks:#x};")
        p.e(f"R10 = {at.inputs:#x};")
        p.e(f"R11 = {4 * VD.BLOCK:#x};")
        p.e("M4 = 0x2;")
        p.place(voice)
        p.e("R0 = FEXT R8 BY 0:1;")
        p.e("R0 = PASS R0;")
        p.jump("EQ", nxt)
        p.e("I2 = R9;")
        p.e("I3 = R10;")
        PR._simd(p, True)

        def pair() -> None:
            p.raw("      R4 = DM(I2, M4);")
            p.raw("      DM(I3, M4) = R4;")
        p.loop_hw(VD.BLOCK // 2, pair)
        PR._simd(p, False)
        p.place(nxt)
        p.e("R9 = R9 + R11;")
        p.e("R10 = R10 + R11;")
        p.e("R8 = LSHIFT R8 BY -1;")
        p.e("R8 = PASS R8;")
        p.jump("NE", voice)
        _clean(p)
    p.ifz(8, "NE", copies)
