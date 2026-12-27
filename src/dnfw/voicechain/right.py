# SPDX-License-Identifier: AGPL-3.0-or-later
"""The right side of a stereo voice (docs/design/dsp-load/voice-chain.md): before the lanes run, its settings follow the
left's (`sync`); after stock's pan, its amp, ramps and pan
(`tail`). The right shares every setting and envelope with the left and keeps its own audio history.

A reset: when a note starts on a voice that still sounds (its start byte and its amp's on word both set, 0x1c9336), stock
clears every stage's history but the overdrive's, before the chain; the rate reduction's too when its routing byte
changes (0x1c91c5), a filter's when its type does. The right side takes the left's whole state on the same conditions: read
here, not guessed from the left's values (a silent left's history is 0 before and after a reset).
"""

from __future__ import annotations

from collections.abc import Callable

from ..filter2.stock import _ccall
from ..perc.dsl import Prog
from . import design as D, ramps as RA


BYTES = (*D.AMP_BYTES, D.FADE_FLAG, D.SRR_ROUTE)        # the tables of a byte a voice the right side follows, in `_bytes`' order


def _bytes(p: Prog) -> None:
    """R3, R4, R5, R6 = the voice's byte in each of BYTES (as driver._byte, the word and the shift worked out once)"""
    p.e("R0 = FEXT R7 BY 0:2;", "the byte in its word")
    p.e("R2 = R7 - R0;")
    p.e(f"R1 = {D.FADE_FLAG:#x};")
    p.e("R2 = R1 + R2;")
    p.e("I4 = R2;")
    p.e("R0 = LSHIFT R0 BY 3;")
    p.e("R0 = -R0;")
    for r, table in enumerate(BYTES, 3):
        p.e(f"R{r} = DM({(table - D.FADE_FLAG) // 4}, I4);")
        p.e(f"R{r} = LSHIFT R{r} BY R0;")
        p.e(f"R{r} = FEXT R{r} BY 0:8;")


def _copy(p: Prog, runs: tuple[tuple[int, int], ...]) -> None:
    """RUNS of words (offset, words) from the left's state (I0) to the right's (I2). Uses R0"""
    for off, words in runs:
        for k in range(off // 4, off // 4 + words):
            p.e(f"R0 = DM({k}, I0);")
            p.e(f"DM({k}, I2) = R0;")


# what a right side takes from the left when it starts: a stage's history (its settings its loop reads from the left's state), and the
# DC blocker's coefficients, which never change
START: dict[D.Key, tuple[tuple[int, int], ...]] = {
    "DC": ((0x54, 5),), "SRR": ((0x04, 4),), "BW": ((0x18, 2),),
    1: ((0x0C, 2),), 2: ((0x28, 2),), 3: ((0x14, 1), (0x24, 4)), 4: ((0x00, 1), (0x34, 2), (0x44, 1)), 5: ((0x24, 2),)}


COMB_READ = 13                                  # the word of a comb's state: the place it last read from


def _start(p: Prog, key: D.Key, lane_word: int) -> None:
    """one stage's history from the left's. R1 not 0: turned stereo or reset; R4 0: a comb ran on this side in the last block.
    Uses R0 R2, I0 I2"""
    p.e(f"I0 = DM({lane_word}, I1);", f"{key}: the left's state")
    p.e(f"I2 = DM({D.VOICES * D.LANE_WORDS + lane_word}, I1);", "the right's")
    if key == 4:
        p.e(f"R2 = DM({COMB_READ}, I2);")
    _copy(p, START[key])
    if key == 4:                                # its delay holds an old sound then, so it starts empty, as stock clears it
        kept = p.label("kept")
        p.e("R1 = PASS R1;")
        p.jump("EQ", kept)
        for off, value in D.COMB_CLEAR:
            p.e(f"R0 = {value:#x};")
            p.e(f"DM({off // 4}, I2) = R0;")
        p.place(kept)
        new = p.label("new")                    # that clear (a note, COMB - to COMB +) leaves the place it last read from: this side's own
        p.e("R4 = PASS R4;")
        p.jump("NE", new)
        p.e(f"DM({COMB_READ}, I2) = R2;")
        p.place(new)


def _by_type(p: Prog, body: Callable[[int], None]) -> None:
    """BODY(t) for the voice's filter type (R3), t = 4 for both combs"""
    done = p.label("typed")
    for t in range(1, 6):
        nxt, hit = p.label("t"), p.label("hit")
        for n in ((4, 6) if t == 4 else (t,)):
            p.e(f"R0 = {n:#x};")
            p.e("COMP(R3, R0);")
            p.jump("EQ", hit)
        p.jump("", nxt)
        p.place(hit)
        body(t)
        p.jump("", done)
        p.place(nxt)
    p.place(done)


def _type(p: Prog) -> None:
    p.e("R0 = LSHIFT R7 BY 2;")
    p.e(f"R2 = {D.FILTER_TYPES:#x};")
    p.e("R2 = R2 + R0;")
    p.e("I4 = R2;")
    p.e("R3 = DM(0, I4);", "the filter's type")


def memory(p: Prog, at: D.Right) -> None:
    """I5 = the voice's right-side memory"""
    p.e(f"R0 = {D.R_BYTES:#x};")
    p.e("R0 = R7 * R0 (SSI);")
    p.e(f"R2 = {at.memory:#x};")
    p.e("R0 = R0 + R2;")
    p.e("I5 = R0;")


def _reset(p: Prog) -> None:
    """R10 not 0: the voice was mono in the last block; R1: that, or stock reset the voice in this block"""
    was, still = p.label("was"), p.label("still")
    p.e("R10 = R10 - R10;")
    p.e(f"R0 = DM({D.R_TYPE // 4}, I5);")
    p.e("R0 = PASS R0;")
    p.jump("NE", was)
    p.e("R10 = 0x1;")
    p.place(was)
    p.e("R1 = R10;")
    p.e(f"R0 = DM({D.R_ARGS // 4}, I5);", "a note starts")
    p.e("R0 = PASS R0;")
    p.jump("EQ", still)
    p.e(f"R0 = DM({(D.R_AMP + D.FADE_ON - D.AMP.state) // 4}, I5);", "on a voice that still sounds")
    p.e("R1 = R1 OR R0;")
    p.place(still)


def sync(p: Prog, at: D.Right) -> None:
    """before the left's lane: the right's settings (I1 the left's lane, R7 the voice)"""
    memory(p, at)
    # the amp: its state before stock's amp runs on the left, its two arguments and the fade flag (cleared by the tail)
    p.e(f"R0 = {D.AMP.stride:#x};")
    p.e("R0 = R7 * R0 (SSI);")
    p.e(f"R2 = {D.AMP.state:#x};")
    p.e("R0 = R0 + R2;")
    p.e("I0 = R0;")
    p.e("R0 = I5;")
    p.e(f"R2 = {D.R_AMP:#x};")
    p.e("R0 = R0 + R2;")
    p.e("I2 = R0;")
    _copy(p, ((0, D.AMP.stride // 4),))
    _bytes(p)
    for k in range(3):
        p.e(f"DM({D.R_ARGS // 4 + k}, I5) = R{3 + k};")
    _reset(p)
    _type(p)
    p.e(f"R0 = DM({D.R_SRR // 4}, I5);")
    p.e(f"DM({D.R_SRR // 4}, I5) = R6;")
    p.e("R6 = R6 XOR R0;")
    p.e("R6 = R6 OR R1;", "rate reduction starts again")
    p.e(f"R0 = DM({D.R_TYPE // 4}, I5);")
    p.e(f"DM({D.R_TYPE // 4}, I5) = R3;")
    p.e("R10 = R0 XOR R3;")
    p.e("R4 = 0x2;")
    p.e("R4 = R0 OR R4;")
    p.e("R2 = 0x6;")
    p.e("R4 = R4 - R2;", "0: a comb ran on this side in the last block")
    p.e("R10 = R10 OR R1;", "the filter: another type, or all")
    same, on, typed = p.label("same"), p.label("on"), p.label("typed")
    p.e("R0 = R6 OR R10;")
    p.jump("EQ", same)
    p.e("R6 = PASS R6;")
    p.jump("EQ", on)
    _start(p, "SRR", D.SRR)
    p.place(on)
    p.e("R1 = PASS R1;")
    p.jump("EQ", typed)
    _start(p, "DC", D.DC)
    _start(p, "BW", D.BW)
    p.place(typed)
    p.e("R10 = PASS R10;")
    p.jump("EQ", same)
    _by_type(p, lambda t: _start(p, t, D.FILTER0 + t))
    p.place(same)


def _row(p: Prog, table: int, stride: int) -> None:
    """I0 = the voice's row of TABLE"""
    p.e(f"R0 = {stride:#x};")
    p.e("R0 = R7 * R0 (SSI);")
    p.e(f"R2 = {table:#x};")
    p.e("R0 = R0 + R2;")
    p.e("I0 = R0;")


def tail(p: Prog, at: D.Right) -> None:
    """wr_vt, after stock's pan: each stereo voice's right block through the amp (on the left's state as it was before its
    own amp), the volume ramp and the fade, then x the pan's right gain into the voice's right output"""
    voice, nxt, out = "wr_vt_voice", "wr_vt_next", "wr_vt_out"
    p.place("wr_vt")
    p.e(f"R0 = DM({at.mask:#x});")
    p.e("R0 = PASS R0;")
    p.jump("EQ", out)
    p.e("R7 = R7 - R7;")
    p.e(f"R9 = {D.BLOCK:#x};")
    p.place(voice)
    p.e(f"R0 = DM({at.mask:#x});")
    p.e("R2 = -R7;")
    p.e("R0 = LSHIFT R0 BY R2;")
    p.e("R0 = FEXT R0 BY 0:1;")
    p.e("R0 = PASS R0;")
    p.jump("EQ", nxt)
    memory(p, at)
    p.e("R0 = LSHIFT R7 BY 7;")
    p.e(f"R14 = {at.blocks:#x};")
    p.e("R14 = R14 + R0;", "the right block")
    p.e("R0 = I5;")
    p.e(f"R4 = {D.R_AMP:#x};")
    p.e("R4 = R0 + R4;")
    p.e(f"R2 = DM({D.R_ARGS // 4}, I5);")
    p.e(f"R1 = DM({D.R_ARGS // 4 + 1}, I5);")
    p.e("R8 = R14;")
    p.e("R12 = R14;")
    # as 0x1c99bf: the length, the second byte, the first
    _ccall(p, D.AMP.fn, pushes=(9, 1, 2), reserve=True)

    def ends() -> None:
        p.e("I4 = R14;")
        p.e("I2 = R14;")
    _row(p, D.VOL, D.RAMP_STRIDE)
    p.e("R12 = DM(2, I0);")
    p.e("R0 = DM(0, I0);")
    ends()
    RA.ramp(p)
    p.e(f"R0 = DM({D.R_ARGS // 4 + 2}, I5);")
    p.e("R0 = PASS R0;")
    flat = p.label("flat")
    p.jump("EQ", flat)
    _row(p, D.FADE_ON, D.FADE_ON_STRIDE)
    p.e("R0 = DM(0, I0);")
    p.e("R0 = PASS R0;")
    p.jump("EQ", flat)
    p.e("R0 = 0x3f800000;")
    p.e(f"R12 = {D.FADE_STEP:#x};")
    ends()
    RA.ramp(p)
    p.place(flat)
    _row(p, D.PAN_R, D.RAMP_STRIDE)
    p.e(f"R0 = DM({D.OUT_FRAME}, I6);")
    p.e("I4 = R0;")
    p.e(f"R2 = DM({D.OUT_WORD}, I4);")
    p.e("R0 = LSHIFT R7 BY 3;")
    p.e("R2 = R2 + R0;")
    p.e("I4 = R2;")
    p.e("R2 = DM(1, I4);", "the voice's right output")
    p.e("I2 = R2;")
    p.e("I4 = R14;")
    p.e("R12 = DM(2, I0);")
    p.e("R0 = DM(0, I0);")
    RA.ramp(p)
    p.place(nxt)
    p.e("R7 = R7 + 1;")
    p.e(f"R0 = {D.VOICES:#x};")
    p.e("COMP(R7, R0);")
    p.jump("LT", voice)
    # the chain loads its return address into I12 before its pan (0x1c9ad8): the amp's call wrote over it
    p.e("I12 = DM(M7, I6);")
    p.place(out)
    for ln in D.TAIL_DISPLACED:
        p.e(ln, "the instructions the JUMP took the place of")
    p.jump_abs("", D.TAIL_BACK_SW, "the chain's end")
