"""2026-12-24: the sample reader's two inner loops, packed.

`TICK` is one 96 kHz tick of the reader (fastread's and pair's: the interpolator's row, its six taps, the MAC's floor to whole
16-bit steps, the advance), `DECIM_MONO` and `DECIM_PAIR` one output sample of the 2:1 decimator with LEV. Each is the arithmetic
program._tick, program.advance and program._decimate do, every sum in their order, so every word is theirs; only which instruction does what
when is new: a multiply rides on an add, a memory move on both, and a tick's or a sample's last operations run beside the next one's
first ones (stage 1). The orders and registers were searched for (a constraint solver, offline): 18 instructions a tick (29 stereo,
38 mono before; 17 is proven impossible for a loop of this kind that takes the row in the tick itself), 11 an output sample (17 and 21 before). What proves them is the model: the same text is
run here and held to the old loops' words (test_sampler_packed), and the assembled code to the model (scripts/sharc_pair_step.py).

A row is one instruction: its parts, each with its stage. `TAP`, `ROW`, `W`, `H`, `OUT` stand for the index registers (Regs); `[k]` is k
frames from where the register points then, `+` the access that moves it on. The I register's new address (`I1 = `) and the step (`M4 = `)
are written some instructions before they are used: a write just before an access waits on the DSP's pipeline [not measured]."""

from __future__ import annotations

import functools
import math
import re
from collections.abc import Callable, Iterable
from typing import NamedTuple

from ..perc import mf
from ..perc.dsl import Prog, bits, flt, s32

Row = tuple[tuple[int, str], ...]

# in: F10 the fraction, F14 the rate, R8 the taps' step a frame (words, by the direction), I1 the row of the first tick, TAP the
# first tick's last tap; F9 256.0, R5 a row's bytes, R13 the table, F4 32768.0, R15 -15, F0 2^-15. Out: F10, TAP after the ticks, F1
# the last tick's sample
TICK: tuple[Row, ...] = (
    ((1, "F11 = F2 * F4"), (0, "F10 = F10 + F14"), (0, "F6 = DM(TAP[-3])")),     # (the tick before: x 32768) | the advance
    ((0, "R7 = TRUNC F10"), (0, "F1 = DM(TAP[-4])")),                            # its whole frames
    ((0, "R12 = R7 * R8 (SSI)"), (0, "F3 = DM(TAP[-5])")),
    ((0, "F12 = FLOAT R7"), (0, "M4 = R12")),
    ((1, "R11 = TRUNC F11"), (0, "F7 = DM(ROW+)")),
    ((0, "F12 = F3 * F7"), (0, "F10 = F10 - F12"), (0, "F7 = DM(ROW+)")),        # t0 c0 | the new fraction
    ((0, "F11 = F1 * F7"), (1, "F1 = FLOAT R11 BY R15"), (0, "F3 = DM(ROW+)")),
    ((0, "F7 = F10 * F9"),),                                                     # the next tick's row
    ((0, "F12 = F3 * F6"), (0, "F11 = F11 + F12"), (0, "F3 = DM(ROW+)")),
    ((0, "R7 = TRUNC F7"), (0, "F6 = DM(TAP[-2])")),
    ((0, "F11 = F3 * F6"), (0, "F12 = F11 + F12"), (0, "F3 = DM(TAP[-1])")),
    ((0, "R7 = R7 * R5 (SSI)"), (0, "F6 = DM(ROW+)")),
    ((0, "F11 = F3 * F6"), (0, "F12 = F11 + F12"), (0, "F3 = DM(TAP+)")),
    ((0, "R6 = R13 + R7"), (0, "F7 = DM(ROW+)")),
    ((0, "F12 = F3 * F7"), (0, "F11 = F11 + F12")),
    ((1, "F7 = F2 - F1"), (0, "I1 = R6")),
    ((1, "IF LT F1 = F1 - F0"),),                                                # the floor: a step down where the cut went up
    ((0, "F2 = F11 + F12"), (1, "DM(OUT+) = F1")),
)
ROW_OF = ("F7 = F10 * F9", "R7 = TRUNC F7", "R7 = R7 * R5 (SSI)", "R6 = R13 + R7", "I1 = R6")      # the first tick's row

# in: F1 F5 F4 F0 = c0..c3, F2 = LEV / 2, F9 = h1 once row 5 is past; W at e4, H at h4
DECIM_PAIR: tuple[Row, ...] = (
    ((1, "F13 = F0 * F7"), (1, "F8 = F8 - F13"), (0, "F3 = DM(W[6])")),
    ((0, "F9 = F3 * F4"), (1, "F8 = F8 - F14"), (0, "F7 = DM(W[8])")),
    ((0, "F14 = F7 * F0"), (0, "F3 = DM(W[4])")),
    ((1, "F8 = F8 - F12"), (0, "F11 = DM(W+)")),
    ((0, "F10 = F3 * F5"), (0, "F12 = F9 + F14"), (0, "F7 = DM(W[0])")),
    ((1, "F9 = F8 - F13"), (0, "F3 = DM(H[2])")),
    ((0, "F12 = F1 * F7"), (0, "F8 = F10 + F12"), (0, "F7 = DM(H+)")),
    ((0, "F14 = F3 * F5"), (1, "F6 = F9 + F15"), (1, "DM(H[2]) = F9")),
    ((1, "F8 = F2 * F6"), (0, "F12 = F8 + F12"), (0, "F3 = DM(H[0])")),
    ((0, "F13 = F9 * F1"), (0, "F15 = DM(W[-1])")),
    ((0, "F12 = F3 * F4"), (0, "F8 = F11 + F12"), (1, "DM(OUT+) = F8")),
)
PAIR_H1 = (5, 9)                                # after this row of the first pass: this register is h1

# in: F1 F5 F0 F3 = c0..c3, F4 = 0.5, F8 = LEV, F7 = h1 once row 5 is past
DECIM_MONO: tuple[Row, ...] = (
    ((1, "F12 = F10 * F5"), (0, "F7 = DM(W[8])")),
    ((0, "F11 = F3 * F7"), (1, "F10 = F11 - F14"), (0, "F7 = DM(W[6])")),
    ((0, "F15 = F0 * F7"), (1, "F10 = F10 - F12"), (0, "F2 = DM(W[4])")),
    ((1, "F12 = F3 * F6"), (1, "F10 = F10 - F13"), (0, "F7 = DM(H[1])")),
    ((0, "F15 = F2 * F5"), (0, "F11 = F11 + F15"), (0, "F6 = DM(W[2])")),
    ((0, "F13 = F0 * F7"), (1, "F7 = F10 - F12"), (0, "F10 = DM(H[2])")),
    ((0, "F11 = F1 * F6"), (0, "F12 = F11 + F15"), (0, "F6 = DM(H+)")),
    ((1, "F2 = F7 + F9"), (0, "F15 = DM(W+)")),
    ((1, "F9 = F2 * F4"), (0, "F11 = F11 + F12"), (1, "DM(H[2]) = F7")),
    ((1, "F12 = F9 * F8"), (0, "F9 = DM(W[-1])")),
    ((0, "F14 = F1 * F7"), (0, "F11 = F11 + F15"), (1, "DM(OUT+) = F12")),
)
MONO_H1 = (5, 7)

# two int16 frames (one word, the earlier in its low half) as floats, each / 32768. in: R5 0x10000, R6 0xffff0000, R7 -31, R4 the first
# word, F9 what lies at DST (a word before the frames: written back as it is). out: F9 the last frame, not stored yet
FRAMES = (("R0 = R4 * R5 (SSI)", "DM(DST+) = F9"), ("R8 = R4 AND R6", "R4 = DM(SRC+)"), ("F0 = FLOAT R0 BY R7",),
          ("F9 = FLOAT R8 BY R7", "DM(DST+) = F0"))
# a block's fade in place, two samples (or pairs). in: F10 = F4 the first gain, F13 its step, F0 the first sample
RAMP = (("F1 = F0 * F4", "F10 = F10 + F13", "F0 = DM(W+)"), ("R4 = PASS R10", "DM(OUT+) = F1")) * 2
# W's samples added to OUT's, two. in: F0 the first of W, F12 the first of OUT
SUM = (("F9 = F0 + F12", "F0 = DM(W+)"), ("DM(OUT+) = F9",), ("F12 = DM(OUT[0])",)) * 2


class Regs(NamedTuple):
    """where a loop's names lie: name -> (its index register, what moves it on, words a frame)"""
    at: dict[str, tuple[str, str, int]]


_NAME = re.compile(r"DM\(([A-Z]+)(\+|\[-?\d+\])\)")


def _address(part: str, regs: Regs) -> str:
    """PART with its name written out"""
    def sub(m: re.Match) -> str:
        i, by, words = regs.at[m[1]]
        return f"DM({i}, {by})" if m[2] == "+" else f"DM({words * int(m[2][1:-1])}, {i})"
    return _NAME.sub(sub, part)


def rows(loop: Iterable[Row], stages: tuple[int, ...], regs: Regs) -> list[tuple[str, ...]]:
    """LOOP's instructions with only the parts of STAGES"""
    return [tuple(_address(t, regs) for s, t in row if s in stages) for row in loop]


# -- one instruction ----------------------------------------------------------------------------------------------------

_R = r"[RF](\d+)"
_NAN = 0xFFFFFFFF


def _bits(x: float) -> int:
    """X rounded to a float32 (past its range: an infinity, as the core: the first pass of `ticks` works on rubbish)"""
    try:
        return bits(x)
    except OverflowError:
        return 0x7F800000 if x > 0 else 0xFF800000


def _float2(op: Callable[[float, float], float]) -> Callable[[int, int], int]:
    def do(a: int, b: int) -> int:
        x, y = flt(a), flt(b)
        return _NAN if math.isnan(x) or math.isnan(y) else _bits(op(x, y))
    return do


def _trunc(a: int) -> int:
    x = flt(a)
    v = math.trunc(x) if math.isfinite(x) else 0
    return max(-(1 << 31), min((1 << 31) - 1, v)) & _NAN


_ADD, _SUB = _float2(lambda x, y: x + y), _float2(lambda x, y: x - y)
_COMPUTE: tuple[tuple[re.Pattern, Callable[..., int]], ...] = tuple((re.compile(p + "$"), f) for p, f in (
    (r"F(\d+) = F(\d+) \* F(\d+)", _float2(lambda x, y: x * y)),
    (r"F(\d+) = F(\d+) \+ F(\d+)", _ADD),
    (r"F(\d+) = F(\d+) - F(\d+)", _SUB),
    (r"R(\d+) = PASS R(\d+)", lambda a: a),
    (r"R(\d+) = R(\d+) AND R(\d+)", lambda a, b: a & b),
    (r"R(\d+) = TRUNC F(\d+)", _trunc),
    (r"F(\d+) = FLOAT R(\d+)", lambda a: _bits(float(s32(a)))),
    (r"F(\d+) = FLOAT R(\d+) BY R(\d+)", lambda a, b: _bits(float(s32(a)) * 2.0 ** s32(b))),
    (r"R(\d+) = R(\d+) \* R(\d+) \(SSI\)", lambda a, b: s32(a) * s32(b) & _NAN),
    (r"R(\d+) = R(\d+) \+ R(\d+)", lambda a, b: a + b & _NAN)))
_IF_LT = re.compile(r"IF LT F(\d+) = F(\d+) - F(\d+)$")
_LOAD, _STORE = re.compile(rf"{_R} = DM\((.+), (.+)\)$"), re.compile(rf"DM\((.+), (.+)\) = {_R}$")
_LOW_M = re.compile(rf"^{_R} = DM\(I\d, M[0-3]\)$|^DM\(I\d, M[0-3]\) = {_R}$")
_UREG = re.compile(r"([IM])(\d) = R(\d+)$")


def _place(p: Prog, a: str, b: str) -> tuple[int, int]:
    """DM(A, B): the index register and the words from it; the register moved on when A is the register. Returns (byte address, i)"""
    if a[0] == "I":
        i, at = int(a[1:]), p.i[int(a[1:])]
        p.i[i] = at + 4 * p.m[int(b[1:])]
        return at, i
    i = int(b[1:])
    return p.i[i] + 4 * int(a), i


@functools.lru_cache(maxsize=None)
def _allowed(line: str) -> None:
    """AssertionError when LINE pairs what the DSP cannot (two multiplies, operands outside their groups): the assembler's check too"""
    if mf.classify(line):
        mf.check_line(line)


def _full(parts: tuple[str, ...]) -> tuple[str, ...]:
    """PARTS, an access alone through M0..M3 with a PASS beside it: selas packs it into 16 bits otherwise, a form stock uses with
    M4..M7 only and the disassemblers read in two ways (csrc/waverider/sharc/reader_m5.asm). Stock has the 48-bit one with each"""
    if len(parts) == 1 and (m := _LOW_M.search(parts[0])):
        d = (int(m[2] or m[1]) + 1) % 16
        return (f"R{d} = PASS R{d}", *parts)
    return parts


def issue(p: Prog, parts: Iterable[str]) -> None:
    """one instruction of these parts: every operand read before any result is written"""
    parts = _full(tuple(parts))
    if not parts:
        return
    last = p._alu
    line = ", ".join(parts) + ";"
    _allowed(line)
    p.e(line)
    if not p.run:
        return
    new: dict[int, int] = {}
    puts: list[tuple[int, int]] = []
    flag = None
    for part in parts:
        if m := _IF_LT.match(part):
            assert last is not None and len(parts) == 1, "IF LT: right after the ALU operation it asks about, alone"
            if last >> 31 and last & 0x7FFFFFFF:
                new[int(m[1])] = _SUB(p.r[int(m[2])], p.r[int(m[3])])
        elif m := _UREG.match(part):
            v = p.r[int(m[3])]
            if m[1] == "I":
                p.i[int(m[2])] = v
            else:
                p.m[int(m[2])] = s32(v)
            if p._trace is not None:
                p._trace.append(f"{part} {v:#x}")                 # (a pair: both sides must give the same)
        elif m := _STORE.match(part):
            v = p.r[int(m[3])]
            puts.append((_place(p, m[1], m[2])[0], v))
        elif m := _LOAD.match(part):
            post = m[2][0] == "I"
            i = int((m[2] if post else m[3])[1:])
            v = p._post(i) if post else 0
            at, _i = _place(p, m[2], m[3])
            new[int(m[1])] = v if post else p.mem.get(at)
        else:
            hit = next(((g, f) for rx, f in _COMPUTE if (g := rx.match(part))), None)
            assert hit, f"not an instruction this module runs: {part}"
            g, f = hit
            d = int(g[1])
            assert d not in new, f"two results in one register: {parts}"
            new[d] = f(*(p.r[int(k)] for k in g.groups()[1:]))
            if " - " in part:
                flag = new[d]
    for at, v in puts:
        p.mem.put(at, v)
    for d, v in new.items():
        p.r[d] = v
    p._alu = flag


def step(p: Prog, m: int, words: int) -> None:
    """Mm = WORDS (M0..M4: PERC saves and restores them, perc.program.SAVE_REGS)"""
    assert 0 <= m <= 4
    p.e(f"M{m} = {words:#x};")
    p.m[m] = words


def run(p: Prog, instructions: Iterable[tuple[str, ...]]) -> None:
    for parts in instructions:
        issue(p, parts)


# -- the loops ----------------------------------------------------------------------------------------------------------

def ticks(p: Prog, regs: Regs, cnt: int = 2) -> None:
    """R<cnt> ticks (TICK's registers set, I1 not): the first row, the loop, the last tick's end. The loop's first pass also ends a
    tick that is none: ONE WORD (a pair) of rubbish goes to OUT before the first tick's"""
    for t in ROW_OF:
        issue(p, (t,))
    p.loop_hw(None, lambda: run(p, rows(TICK, (0, 1), regs)), cnt=cnt)
    run(p, rows(TICK, (1,), regs))


def samples(p: Prog, loop: tuple[Row, ...], h1: tuple[int, int], regs: Regs, cnt: int, n: int | None = None) -> None:
    """N output samples of the decimator LOOP (its registers set): the first one's start, then the loop. Its last pass ends the last
    sample and starts one more, which only reads (to one frame past W's last) and leaves nothing.
    N None: the count is in R<cnt> already (a pair() region loads no constant)"""
    i, _by, words = regs.at["H"]
    for k, parts in enumerate(rows(loop, (0,), regs)):
        issue(p, parts)
        if k == h1[0]:
            issue(p, (f"F{h1[1]} = DM({3 * words}, {i})",))       # (the pass before would have left it there)
    p.loop_hw(n, lambda: run(p, rows(loop, (0, 1), regs)), cnt=cnt)


def _twos(p: Prog, body: tuple[tuple[str, ...], ...], first: tuple[str, ...], regs: Regs, cnt: int) -> None:
    """BODY R<cnt> times, after its FIRST loads"""
    for t in first:
        issue(p, (_address(t, regs),))
    p.loop_hw(None, lambda: run(p, (tuple(_address(t, regs) for t in row) for row in body)), cnt=cnt)


def frames(p: Prog, regs: Regs, cnt: int) -> None:
    """R<cnt> words of int16 frames from SRC (to one word past them) to DST + 1 word (FRAMES' registers set, R4 and F9 not)"""
    _twos(p, FRAMES, ("F9 = DM(DST[0])", "R4 = DM(SRC+)"), regs, cnt)
    issue(p, (_address("DM(DST+) = F9", regs),))


def ramp(p: Prog, regs: Regs, cnt: int) -> None:
    """2 R<cnt> samples at W by the gain, to OUT (RAMP's registers set, F0 not). F10 = the gain after the last"""
    _twos(p, RAMP, ("F0 = DM(W+)",), regs, cnt)


def add(p: Prog, regs: Regs, cnt: int) -> None:
    """2 R<cnt> samples at W added to OUT's"""
    _twos(p, SUM, ("F0 = DM(W+)", "F12 = DM(OUT[0])"), regs, cnt)
