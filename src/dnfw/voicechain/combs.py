# SPDX-License-Identifier: AGPL-3.0-or-later
"""The comb filters of two lanes (DSP types 4 and 6), both at once (docs/design/dsp-load/voice-chain.md, section 15).

Each side keeps its own delay (32 KB in DDR: the left's is stock's), its own place in it and its own read places: the right side
starts at 0 when its voice turns stereo, so the two never have to agree. The arithmetic runs in dual-data mode; the delays
are read and written a side at a time (kernel._RING), with one index register a side and the distances to the other two places in
M registers.

The block is cut where a place reaches the end of its delay, so the loop has no wrap to test. What stock decides every
sample is the same all along such a piece: whether the delay holds sound yet at the place read (`mask`). The loop reads each word
of the delay once, as the second word of one sample, and keeps it as the first one of the next. That is not stock's when the
second word is the place written in the same sample (a delay of 1, or an old place left there by a clear): such a piece runs a
second loop (`comb_near`), which reads both words anew.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import design as D, pairs as PR
from .kernel import Schedule, expand
from .schedules import SCHEDULES

WORDS = D.COMB_RING_BYTES // 4
MASK, WRAP = WORDS - 1, 0x46000000              # 8192.0
# its state, in words
S, GAIN, DELAY, READ, POS, RING, FRESH = 0, (4, 10), 15, 13, 14, 16, 17      # GAIN: the block's first, the one to reach
K = 2
MORE = ("new", "old", "pos", "ring", "fresh", "left")         # in the frame beside the loop's own; `left` the samples still to do


def _places(p: Prog, f: PR._Loop) -> None:
    """in dual-data mode: the new read place = the write place - the delay, the old one = where the last block ended; each as a
    whole number and what is left of it"""
    f.load(4, "pos")
    p.e("F4 = FLOAT R4;")
    f.load(5, "new")
    p.e("F4 = F4 - F5;")
    p.e("R2 = 0x0;")
    p.e(f"R3 = {WRAP:#x};")
    p.e("COMP(F4, F2);")
    p.e("IF LT F4 = F4 + F3;")
    f.load(7, "one")
    for name, part, rest in (("new", "fn", "gn"), ("old", "fo", "go")):
        if name == "old":
            f.load(4, "old")
        p.e("R5 = TRUNC F4;")
        p.e("F6 = FLOAT R5;")
        p.e("F6 = F4 - F6;")
        f.store(name, 5)
        f.store(part, 6)
        p.e("F6 = F7 - F6;")
        f.store(rest, 6)


def _piece(p: Prog, f: PR._Loop) -> None:
    """in dual-data mode: R8 = how many samples each side can go; the mask; R5 R6 R7 R9 the addresses of the four words of the
    first sample (new, new + 1, old, old + 1), R10 the second new word's next, R3 the old one's distance from it, R4 the write's; R11 not
    0: a place reads the word that is written in the same sample"""
    for r, name in ((0, "new"), (1, "old"), (2, "pos")):
        f.load(r, name)
    p.e(f"R15 = {MASK:#x};")
    p.e("R14 = 0x1;")
    p.e("R13 = 0x0;")
    for r, a in ((3, 0), (4, 1)):
        p.e(f"R{r} = R{a} + R14;")
        p.e(f"R{r} = R{r} AND R15;", "the second word")
    p.e("R8 = R15 - R0;")
    p.e("R9 = R15 - R1;")
    p.e("R8 = MIN(R8, R9);")
    p.e("R8 = MAX(R8, R14);", "to the end of the delay (its last word alone)")
    p.e("R9 = R15 - R2;")
    p.e("R9 = R9 + R14;")
    p.e("R8 = MIN(R8, R9);")
    p.e("R11 = R13 - R14;")
    p.e("R10 = PASS R11;")
    for r in (0, 3):
        p.e(f"COMP(R2, R{r});")
        p.e("IF LE R10 = PASS R13;", "nothing written there")
    f.load(12, "fresh")
    p.e("R12 = PASS R12;")
    p.e("IF EQ R10 = PASS R11;", "(since the last clear)")
    f.store("mask", 10)
    p.e("R11 = PASS R13;")
    for r in (3, 4):
        p.e(f"COMP(R{r}, R2);")
        p.e("IF EQ R11 = PASS R14;", "it reads the word it writes")
    f.load(12, "ring")
    p.e("R9 = R4;")
    p.e("R4 = R2 - R3;")
    p.e("R4 = R4 - R14;")
    p.e("R2 = R9 - R3;")
    for to, a in ((5, 0), (6, 3), (7, 1), (9, 9)):
        p.e(f"R{to} = LSHIFT R{a} BY 2;")
        p.e(f"R{to} = R12 + R{to};")
    p.e("R3 = R2;")
    p.e("R14 = 0x4;")
    p.e("R10 = R6 + R14;")


def _read(p: Prog, f: PR._Loop) -> None:
    """a side at a time: R8 = S8 = the piece's length; the four words in R5 R6 R7 R9; I4 I5, M0..M3 for the loop"""
    p.e("R12 = S8;")
    p.e("R8 = MIN(R8, R12);")
    f.load(12, "left")
    p.e("R8 = MIN(R8, R12);")
    p.e("R12 = R12 - R8;")
    f.store("left", 12)
    p.e("S8 = R8;")
    p.e("R12 = S11;")
    p.e("R11 = R11 OR R12;")
    p.e("S11 = R11;")
    for r in (5, 6, 7, 9):
        p.e(f"I4 = R{r};")
        p.e(f"I5 = S{r};")
        p.e(f"R{r} = DM(0, I4);")
        p.e("R0 = DM(0, I5);")
        p.e(f"S{r} = R0;")
    p.e("I4 = R10;")
    p.e("I5 = S10;")
    for m, source in (("M0", "R3"), ("M2", "S3"), ("M1", "R4"), ("M3", "S4")):
        p.e(f"{m} = {source};")


def _after(p: Prog, f: PR._Loop) -> None:
    """in dual-data mode: the places after the piece (R8 its length)"""
    p.e(f"R15 = {MASK:#x};")
    for name in ("new", "old"):
        f.load(0, name)
        p.e("R0 = R8 + R0;")
        p.e("R0 = R0 AND R15;")
        f.store(name, 0)
    f.load(0, "pos")
    f.load(1, "fresh")
    p.e("R0 = R8 + R0;")
    p.e("R2 = 0x0;")
    p.e("COMP(R15, R0);")
    p.e("IF LT R1 = PASS R2;", "the delay is full")
    p.e("R0 = R0 AND R15;")
    f.store("pos", 0)
    f.store("fresh", 1)


def _loop(p: Prog, f: PR._Loop, s: Schedule) -> None:
    """in dual-data mode: R8 samples"""
    count = next(r for r in range(16) if r not in s.regs.values())
    if count != 8:
        p.e(f"R{count} = R8;")
    for n, r in s.regs.items():
        f.load(r, n)
    end = p.label("hwend")
    p.e(f"LCNTR = R{count}, DO {end}. UNTIL LCE;")
    body = [ln for line in s.lines for ln in expand(line)]
    for ln in body[:-1]:
        p.raw(f"      {ln}")
    p.lines += [f".GLOBAL {end}.;", f"{end}.:"]
    p.raw(f"      {body[-1]}")
    for n in ("s", "g", "xf"):
        if n in s.regs:
            f.store(n, s.regs[n])


def _run(p: Prog, f: PR._Loop) -> None:
    """in dual-data mode: the piece, by the loop it needs"""
    near, done = p.label("near"), p.label("ran")
    for second, to in ((6, "bn"), (9, "bo")):
        f.store(to, second)
    p.e("R11 = PASS R11;")
    p.jump("NE", near)
    for first, rest, to in ((5, "gn", "pn"), (7, "go", "po")):
        f.load(0, rest)
        p.e(f"F0 = F0 * F{first};")
        f.store(to, 0)
    _loop(p, f, SCHEDULES["comb"])
    p.jump("", done)
    p.place(near)
    f.store("pn", 5)
    f.store("po", 7)
    _loop(p, f, SCHEDULES["comb_near"])
    p.place(done)


def comb(p: Prog, at: D.Right) -> None:
    # one frame for both loops: the same constants and carried values first (test_voicechain_kernel.py), then what one of them parks
    longest = max(("comb", "comb_near"), key=lambda n: len(SCHEDULES[n].slots))
    f = PR._Loop(p, longest, MORE)
    own, (was, to) = D.FILTER0 + 4, GAIN
    history = {"s": (6, S), "old": (7, READ), "pos": (8, POS), "fresh": (10, FRESH)}
    PR._states(p, own, D.SETTINGS_AT[4])
    for r, word in ((1, K), (2, to), (3, was), (4, DELAY)):
        PR._both(p, r, word, history=False)
    for r, word in (*history.values(), (9, RING)):
        PR._both(p, r, word)
    PR._simd(p, True)
    p.e(f"R5 = {PR.PER_SAMPLE:#x};")
    p.e("F11 = F2 - F3;")
    p.e("F11 = F5 * F11;")
    p.e(f"R12 = {PR.ONE:#x};")
    p.e("R13 = 0x0;")
    p.e(f"R14 = {D.BLOCK:#x};")
    for name, r in {"k": 1, "g": 3, "new": 4, "dxf": 5, "ring": 9, "dg": 11, "one": 12, "xf": 13, "left": 14,
                    **{n: r for n, (r, _w) in history.items()}}.items():
        f.store(name, r)
    PR._simd(p, False)
    for r, word in ((3, was - 1), (2, was), (11, was + 1)):
        PR._back(p, r, word, history=False)
    PR._simd(p, True)
    _places(p, f)
    PR._simd(p, False)
    PR._ends(p, at)
    again = p.label("piece")
    p.place(again)
    PR._simd(p, True)
    _piece(p, f)
    PR._simd(p, False)
    _read(p, f)
    PR._simd(p, True)
    _after(p, f)
    _run(p, f)
    PR._simd(p, False)
    f.load(0, "left")
    p.e("R0 = PASS R0;")
    p.jump("NE", again)
    p.e(f"I5 = DM({PR.LANE_B}, I0);")
    PR._simd(p, True)
    f.load(0, "new")
    f.load(1, "fn")
    p.e("F7 = FLOAT R0;")
    p.e("F7 = F7 + F1;")
    for name in ("s", "pos", "fresh"):
        f.load(history[name][0], name)
    PR._simd(p, False)
    PR._states(p, own, None)
    for r, word in history.values():
        PR._back(p, r, word)
