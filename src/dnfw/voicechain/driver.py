# SPDX-License-Identifier: AGPL-3.0-or-later
"""wr_vc: the voice chain from the machines' output to the amp (design.py): one lane at a time by stock's functions, below, or
two at a time by our loops (pairs.py).

Stock runs each stage over the 16 voices, then the next stage. This runs one voice through every stage, then the next
voice: no stage reads another voice's block or state, so each voice's words are the same. The stages are still
Elektron's functions, called as the chain calls them.

Registers: the chain saved every register a caller keeps (its frame) and restores them at its end, so all are free here but
those its next instructions read: R9 (the block's length), R11 (0), R13 (16, the amp loop's count) and I9 (the engine).
A stage keeps R3 R5 R6 R7 R9 R10 R11 R13 R14 R15 and I0..I3 I5 (the C ABI, as stock's own loops rely on).
R6 the lane's words, R7 the voice, R14 its block, I1 = R6.
"""

from __future__ import annotations

from ..filter2.stock import _ccall
from ..perc.dsl import Prog
from . import design as D, pairs as PR, ramps as RA, right as RT


def _byte(p: Prog, d: int, table: int) -> None:
    """Rd = the voice's byte in TABLE (the word it is in, shifted: selas drops a (BW) load's width without a word).
    Uses R0 R12, I4"""
    p.e("R0 = 0x3;")
    p.e("R0 = R7 AND R0;", "the byte in its word")
    p.e(f"R{d} = R7 - R0;")
    p.e(f"R12 = {table:#x};")
    p.e(f"R{d} = R{d} + R12;")
    p.e(f"I4 = R{d};")
    p.e("R0 = LSHIFT R0 BY 3;")
    p.e("R0 = -R0;")
    p.e(f"R{d} = DM(0, I4);")
    p.e(f"R{d} = LSHIFT R{d} BY R0;")
    p.e(f"R{d} = FEXT R{d} BY 0:8;")


def _stage(p: Prog, fn: int, word: int, name: str) -> None:
    """one of stock's stages in place on the lane's block"""
    p.e(f"R4 = DM({word}, I1);", f"{name}: the lane's state")
    p.e("R8 = R14;")
    p.e("R12 = R14;")
    _ccall(p, fn, pushes=(9,), reserve=True)


def _gain(p: Prog, k: int) -> None:
    """the lane's block x K"""
    p.e(f"R0 = {k:#x};")
    p.e("I4 = R14;")
    p.e("I2 = R14;")

    def body() -> None:
        p.raw("      R2 = DM(I4, M6);")
        p.raw("      F2 = F2 * F0;")
        p.raw("      DM(I2, M6) = R2;")
    p.loop_hw(D.BLOCK, body)


def _routed(p: Prog, table: int, when: int, body) -> None:
    """BODY when the voice's routing byte is WHEN"""
    skip = p.label("route")
    _byte(p, 2, table)
    p.e(f"R0 = {when:#x};")
    p.e("COMP(R2, R0);")
    p.jump("NE", skip)
    body()
    p.place(skip)


def _legacy(p: Prog) -> None:
    """LEGACY LP/HP: its filter into the scratch block, then stock's crossfade (0x1c9c0f..0x1c9c44, a length of 32)"""
    p.e(f"R12 = DM({D.LEG_SCRATCH:#x});", "the filters' scratch block")
    p.e(f"R4 = DM({D.FILTER0 + D.LEGACY}, I1);", "LEGACY: the lane's state")
    p.e("R8 = R14;")
    _ccall(p, D.FILTERS[D.LEGACY].fn, pushes=(9,), reserve=True)
    p.e(f"R0 = DM({D.XF}, I1);")
    p.e("I0 = R0;", "the crossfade's words")
    p.e(f"R0 = DM({D.LEG_SCRATCH:#x});")
    p.e("I2 = R0;")
    p.e("I3 = R14;")
    p.e("I4 = R14;")
    for ln in ("R12 = DM(2, I0);", "R0 = DM(9, I0);", "R2 = DM(0, I0);", "R8 = DM(7, I0);", "F1 = F0 + F8;",
               "R4 = DM(I2, M6);", "F4 = F2 * F4, R3 = DM(I3, M6);", "F8 = F8 * F3;"):
        p.raw(f"      {ln}")

    def body() -> None:
        for ln in ("F8 = F4 + F8, R4 = DM(I3, M6);", "F2 = F12 + F2, DM(I4, M6) = R8;", "F8 = F1 * F4, R4 = DM(I2, M6);",
                   "F4 = F2 * F4;", "F1 = F0 + F1;"):
            p.raw(f"      {ln}")
    p.loop_hw(D.BLOCK - 1, body, cnt=10)            # (stock counts in R6: here the lane's words)
    p.raw("      F2 = F4 + F8;")
    p.raw("      DM(I4, M6) = R2;")


def _filter(p: Prog) -> None:
    """the lane's filter"""
    p.e("R0 = LSHIFT R7 BY 2;")
    p.e(f"R2 = {D.FILTER_TYPES:#x};")
    p.e("R2 = R2 + R0;")
    p.e("I4 = R2;")
    p.e("R5 = DM(0, I4);", "the filter's type")
    filter_by_type(p)


def filter_by_type(p: Prog) -> None:
    """the filter R5 (the DSP's type number) on the lane I1's block R14; any other number: none (stock's `COMP; IF GE JUMP`, and
    type 0)"""
    done = p.label("fdone")
    for t, f in D.FILTERS.items():
        nxt = p.label(f"f{t}")
        p.e(f"R0 = {t:#x};")
        p.e("COMP(R5, R0);")
        p.jump("NE", nxt)
        if t == D.LEGACY:
            _legacy(p)
        else:
            _stage(p, f.fn, D.FILTER0 + t, f"filter type {t}")
        p.jump("", done)
        p.place(nxt)
    p.place(done)


def _over_post(p: Prog) -> None:
    _gain(p, D.OVER_UP)
    _stage(p, D.STAGES["OVER"].fn, D.OVER, "overdrive")
    _gain(p, D.OVER_DOWN)


def _lane(p: Prog) -> None:
    """every stage on one lane, in stock's order"""
    st = D.STAGES
    _stage(p, st["BR"].fn, D.BR, "bit reduction")
    _gain(p, D.GAIN_IN)
    _routed(p, D.OVER_ROUTE, 0, lambda: _stage(p, st["OVER"].fn, D.OVER, "overdrive"))
    _stage(p, st["DC"].fn, D.DC, "DC blocker")
    _routed(p, D.SRR_ROUTE, 0, lambda: _stage(p, st["SRR"].fn, D.SRR, "rate reduction"))
    _routed(p, D.BW_ROUTE, 0, lambda: _stage(p, st["BW"].fn, D.BW, "base-width"))
    _filter(p)
    _routed(p, D.OVER_ROUTE, 1, lambda: _over_post(p))
    _routed(p, D.SRR_ROUTE, 1, lambda: _stage(p, st["SRR"].fn, D.SRR, "rate reduction"))
    _routed(p, D.BW_ROUTE, 1, lambda: _stage(p, st["BW"].fn, D.BW, "base-width"))


def _voices(p: Prog, lanes_at: int) -> None:
    """the 16 voices' lanes, one after the other, by stock's functions"""
    voice = "wr_vc_voice"
    p.e(f"R6 = {lanes_at:#x};")
    p.e("R7 = R7 - R7;")
    p.place(voice)
    p.e("I1 = R6;")
    p.e("R0 = LSHIFT R7 BY 2;")
    p.e(f"R2 = {D.BUFFERS:#x};")
    p.e("R2 = R2 + R0;")
    p.e("I4 = R2;")
    p.e("R14 = DM(0, I4);", "the voice's block")
    _lane(p)
    p.e(f"R0 = {D.LANE_BYTES:#x};")
    p.e("R6 = R6 + R0;")
    p.e("R7 = R7 + 1;")
    p.e(f"R0 = {D.VOICES:#x};")
    p.e("COMP(R7, R0);")
    p.jump("LT", voice)


def _rings(p: Prog, right: D.Right) -> None:
    """the 16 combs' pointers to their delays (word 16 of each comb state) D.COMB_SPACING apart, every block (stock's boot set them
    0x8000 apart, before our first block; nothing of stock's sets them again): the same words each time, so no flag. Uses R0 R2 R12,
    I4 M4 (the chain sets M4 before it reads it). (An immediate step, `DM(I4, 0x12)` beside a compute, wrote one place 14 times in the
    runner: the step goes in M4)"""
    comb = D.FILTERS[4]
    assert comb.stride % 4 == 0
    p.e(f"R0 = {D.LEFT_RING0:#x};", "the combs' delays, COMB_SPACING apart")
    p.e(f"R2 = {D.COMB_SPACING:#x};")
    p.e(f"I4 = {comb.state + D.COMB_RING_WORD:#x};")
    p.e(f"M4 = {comb.stride // 4:#x};")
    p.e(f"R12 = {(D.VOICES - 2) // 2:#x};")

    def body() -> None:
        for _ in range(2):
            p.raw("      R0 = R0 + R2, DM(I4, M4) = R0;")
    p.loop_hw(None, body)
    p.e("DM(0, I4) = R0;", "voice 14's")
    p.e(f"R0 = {right.left15:#x};")
    p.e(f"DM({comb.state + comb.stride * (D.VOICES - 1) + D.COMB_RING_WORD:#x}) = R0;", "voice 15's, a place of ours")


AFTER = 36                      # NOPs at the end: the DSP fetches past the last branch (scripts/gate_hwrules.py)


def program(lanes_at: int, right: D.Right | None = None, pan: bool = False) -> str:
    """wr_vc's text, its jump targets left for scripts/sharc_resolve_jumps.py; LANES_AT: design.lane_table()'s address.
    RIGHT None: every voice by stock's functions. Else two lanes at a time (pairs.py): RIGHT says where its memory and the
    right sides are (their lanes right after the left ones); a voice whose bit is set in its mask has a right side, the
    others are paired with each other, and wr_vt, after stock's pan, brings each right side to the voice's right output.
    PAN: wr_vp too, the pan in place of stock's (ramps.py; a JUMP at ramps.PAN_SW, 6 bytes)"""
    p = Prog("emit", prefix="vc")
    p.lines += [".SECTION/PM seg_pmco;", ""]
    p.place("wr_vc")
    stock = "wr_vc_stock"
    p.e(f"R0 = {D.BLOCK:#x};")
    p.e("COMP(R9, R0);")
    p.jump("NE", stock)                         # another length (none seen): stock's own chain
    if right is not None and right.left15:      # (2026-12-25) on our path only: stock's own keeps every register it had
        _rings(p, right)
    if right is None:
        _voices(p, lanes_at)
    else:
        assert right.lanes == lanes_at + D.VOICES * D.LANE_BYTES
        PR.chain(p, right, lanes_at)
    p.jump_abs("", D.GIVE_SW, "the chain, before its amp (R9 R11 R13 I9 as it left them)")
    p.place(stock)
    for ln in D.TAKE_DISPLACED:
        p.e(ln, "the instructions the JUMP took the place of")
    p.jump_abs("", D.TAKE_BACK_SW, "stock's chain")
    if right is not None:
        RT.tail(p, right)
    if pan:
        RA.pan(p)
    for _ in range(AFTER):
        p.e("NOP;")
    p.lines += [".wr_vc..end:", "      .type wr_vc.,STT_FUNC;"]
    return p.text()
