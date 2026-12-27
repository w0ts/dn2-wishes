# SPDX-License-Identifier: AGPL-3.0-or-later
"""Three things RIFT's Prog (perc/dsl.py, vendored) has not and dnfw.perc.dsl's has, as functions on either, in both modes (ours): an
instruction of several parts (`one`), dual-data mode (`dual`) and a hardware loop (`hw_loop`). The forms are the ones the DN2 runs already
(docs/design/dsp-load/dsp-simd.md).

The parts of an instruction. Computes: ("*" | "+" | "-" | "MIN" | "MAX", d, a, b) floats, a multiply first and one of the others beside it
when their operands lie in F0-3 x F4-7 and F8-11, F12-15 (dnfw.perc.mf PROVEN); alone: ("int", d, a) a cut to a whole number, ("flt", d, a),
("fby", d, a, b) a whole number times 2 ^ Rb, ("isub" | "iadd" | "and" | "or" | "xor", d, a, b), ("lsh", d, a, n), ("pass", d, a),
("imul" | "imax", d, a, b); a compare ("comp", a, b) of two floats and, the instruction after it, what it decides: ("ifge" | "iflt", d, a, b)
Fd = Fa - Fb; ("seti", i, a) Ii = Ra.
Moves, one at most: ("ldk", d, k, i) Fd = DM(k, Ii), ("stk", k, i, s), ("ld", d, i) Fd = DM(Ii, 1), ("st", i, s), and
"ld2", "st2" that step two words."""
from __future__ import annotations

import math
import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from ..perc.dsl import PAIR_OFF, PAIR_ON, PAR_I, POISON, SIMD_OFF, SIMD_ON, SIMD_REFUSE, bits, f32, s32

if TYPE_CHECKING:
    Mixed = Any
else:
    Mixed = object                             # what our parts of an engine's compiler stand on: the engine's own class (own.py joins them)

MOVES = ("ldk", "stk", "ld", "st", "ld2", "st2")
_TEXT = {"*": "F{} = F{} * F{}", "+": "F{} = F{} + F{}", "-": "F{} = F{} - F{}", "MIN": "F{} = MIN(F{}, F{})", "MAX": "F{} = MAX(F{}, F{})",
         "int": "R{} = TRUNC F{}", "flt": "F{} = FLOAT R{}", "fby": "F{} = FLOAT R{} BY R{}", "isub": "R{} = R{} - R{}",
         "iadd": "R{} = R{} + R{}", "and": "R{} = R{} AND R{}", "or": "R{} = R{} OR R{}", "xor": "R{} = R{} XOR R{}",
         "imul": "R{} = R{} * R{} (SSI)", "imax": "R{} = MAX(R{}, R{})", "comp": "COMP(F{}, F{})", "ifge": "IF GE F{} = F{} - F{}",
         "iflt": "IF LT F{} = F{} - F{}", "seti": "I{} = R{}", "lsh": "R{} = LSHIFT R{} BY {}", "pass": "R{} = PASS R{}",
         "ldk": "F{} = DM({}, I{})", "stk": "DM({}, I{}) = F{}",
         "ld": "F{} = DM(I{}, M6)", "st": "DM(I{}, M6) = F{}", "ld2": "F{} = DM(I{}, 2)", "st2": "DM(I{}, 2) = F{}"}
_FLOAT: dict[str, Callable[[float, float], float]] = {"*": lambda x, y: x * y, "+": lambda x, y: x + y, "-": lambda x, y: x - y,
                                                      "MIN": min, "MAX": max}
_INT: dict[str, Callable[[int, int], int]] = {"isub": lambda x, y: x - y, "iadd": lambda x, y: x + y, "and": lambda x, y: x & y,
                                              "or": lambda x, y: x | y, "xor": lambda x, y: x ^ y,
                                              "imul": lambda x, y: s32(x) * s32(y), "imax": lambda x, y: max(s32(x), s32(y))}
ALONE = ("lsh", "ifge", "iflt", "seti")       # no move beside it
_IF: dict[str, Callable[[int], bool]] = {"ifge": lambda c: c >= 0, "iflt": lambda c: c < 0}


def _value(p: Any, part: tuple) -> int:
    """run mode: what a compute part gives, as dnfw.perc.dsl's fop, trunc, float0, float_, iop, lsh"""
    kind, a = part[0], part[2]
    if kind in _FLOAT:
        x, y = p.F(a), p.F(part[3])
        return 0xFFFFFFFF if math.isnan(x) or math.isnan(y) else bits(f32(_FLOAT[kind](x, y)))
    if kind == "int":
        x = p.F(a)
        return max(-(1 << 31), min((1 << 31) - 1, math.trunc(x) if math.isfinite(x) else 0)) & 0xFFFFFFFF
    if kind == "flt":
        return bits(f32(float(s32(p.r[a]))))
    if kind == "fby":
        return bits(f32(float(s32(p.r[a])) * 2.0 ** s32(p.r[part[3]])))
    if kind == "lsh":
        n = part[3]
        return (p.r[a] << n if n >= 0 else p.r[a] >> -n) & 0xFFFFFFFF
    if kind == "pass":
        return p.r[a]
    return _INT[kind](p.r[a], p.r[part[3]]) & 0xFFFFFFFF


def _legal(parts: tuple[tuple, ...]) -> None:
    computes = [x for x in parts if x[0] not in MOVES]
    moves = [x for x in parts if x[0] in MOVES]
    assert len(moves) <= 1 and len(computes) <= 2, parts
    if len(computes) == 2:
        (m, _d, ma, mb), (a, _e, aa, ab) = computes
        assert m == "*" and a in ("+", "-", "MIN", "MAX") and ma < 4 <= mb < 8 <= aa < 12 <= ab, parts
        assert not moves or moves[0][0] not in ("ld2", "st2"), f"a step of two words is not proven beside two operations: {parts}"
    for c in computes:
        assert c[0] != "iadd" or c[2] >= 8, f"an integer add takes R8..R15 first: {parts}"
        assert c[0] not in ALONE or len(parts) == 1, f"it stands alone: {parts}"
    for m in moves:
        i = {"ldk": 3, "ld": 2, "ld2": 2, "stk": 2, "st": 1, "st2": 1}[m[0]]
        assert not computes or m[i] in PAR_I, f"a compute's move goes through I0..I3: {parts}"
        assert m[0] not in ("ld2", "st2") or computes, f"an immediate step needs a compute: {parts}"
        assert not computes or m[0] not in ("ldk", "stk") or -32 <= m[2 if m[0] == "ldk" else 1] < 32, parts


def one(p: Any, *parts: tuple) -> None:
    """one instruction (none of PARTS: a NOP): every register is read before one is written"""
    _legal(parts)
    p.e(", ".join(_TEXT[x[0]].format(*x[1:]) for x in parts) + ";" if parts else "NOP;")
    if not p.run:
        return
    new: list[tuple[int, int]] = []
    for x in parts:
        kind = x[0]
        if kind == "comp":
            a, b = p.F(x[1]), p.F(x[2])
            p.compared = (a > b) - (a < b)
        elif kind in _IF:
            if _IF[kind](p.compared):
                new.append((x[1], bits(f32(p.F(x[2]) - p.F(x[3])))))
        elif kind == "seti":
            p.i[x[1]] = p.r[x[2]]
        elif kind == "ldk":
            new.append((x[1], p.mem.get(p.i[x[3]] + 4 * x[2])))
        elif kind == "stk":
            p.mem.put(p.i[x[2]] + 4 * x[1], p.r[x[3]])
        elif kind in ("ld", "ld2"):
            new.append((x[1], p.mem.get(p.i[x[2]])))
            p.i[x[2]] += 4 if kind == "ld" else 8
        elif kind in ("st", "st2"):
            p.mem.put(p.i[x[1]], p.r[x[2]])
            p.i[x[1]] += 4 if kind == "st" else 8
        else:
            new.append((x[1], _value(p, x)))
    assert len({d for d, _ in new}) == len(new), f"two results in one register: {parts}"
    for d, v in new:
        p.r[d] = v


class _Lane:
    """dual-data mode's run mode: a lane's view of the memory (the second lane: the next word)"""

    def __init__(self, mem: Any, off: int) -> None:
        self.mem, self.off = mem, off
        self.reads: set[int] = set()
        self.writes: set[int] = set()

    def get(self, a: int) -> int:
        assert a % 8 == 0, f"a pair not on 8 bytes: {a:#x}"
        self.reads.add(a + self.off)
        return self.mem.get(a + self.off)

    def put(self, a: int, v: int) -> None:
        assert a % 8 == 0, f"a pair not on 8 bytes: {a:#x}"
        self.writes.add(a + self.off)
        self.mem.put(a + self.off, v)


def dual(p: Any, body: Callable[[], None], loops: bool = False, count: int | None = None) -> None:
    """BODY in dual-data mode: every instruction on R0..R15 and on S0..S15, every move a pair of words on 8 bytes. No jump, constant or
    write to an index register in it. LOOPS: a hardware loop may run in it, its count in register COUNT (given to both lanes here); the mode
    is then dnfw.perc.dsl pair()'s, the form stock's own loops have, and no move may go through I1 (it would give both lanes one word).
    Run mode: a lane after the other, held to what the core does in one pass; the second lane's registers start as a NaN"""
    if count is not None:
        p.e(f"S{count} = R{count};")
    p.e(PAIR_ON if loops else SIMD_ON)
    p.e("NOP;")
    if p.run:
        _lanes(p, body, count)
    else:
        at = len(p.lines)
        body()
        for ln in p.lines[at:]:
            t = ln.split("//")[0].strip()
            assert loops and t.startswith("LCNTR = R") or not SIMD_REFUSE.search(t), f"not in dual-data mode: {t}"
            assert not loops or "I1" not in t, f"through I1 both lanes would take one word: {t}"
    p.e(PAIR_OFF if loops else SIMD_OFF)
    p.e("NOP;")


def _lanes(p: Any, body: Callable[[], None], count: int | None) -> None:
    mem, i0, steps = p.mem, list(p.i), p.steps
    second = [POISON] * 16
    if count is not None:
        second[count] = p.r[count]
    views, ends = [], []
    first = p.r
    for off, regs in ((4, second), (0, first)):
        p.mem, p.i, p.r, p.steps = _Lane(mem, off), list(i0), regs, steps
        body()
        views.append(p.mem)
        ends.append((list(p.i), p.steps))
    p.mem = mem
    assert ends[0] == ends[1], "the lanes ran different instructions"
    y, x = views
    clash = x.writes & (y.reads | y.writes) | y.writes & x.reads
    assert not clash, f"the lanes share words: {sorted(hex(a) for a in clash)[:4]}"


def hw_loop(p: Any, count: int, body: Callable[[], None], n: int | None = None) -> None:
    """a hardware loop: BODY as many times as register COUNT says (N: loaded into it here); straight-line, two instructions or more"""
    if n is not None:
        p.iconst(count, n)
    if p.run:
        times = s32(p.r[count])
        assert times > 0, "a count of 0 would run 2^32 times"
        p.e(f"LCNTR = R{count}, DO 0x0 UNTIL LCE;")
        for _ in range(times):
            body()
        return
    end = p.label("hwend")
    p.e(f"LCNTR = R{count}, DO {end}. UNTIL LCE;")
    p.known.clear()
    at = len(p.lines)
    body()
    code = [k for k in range(at, len(p.lines)) if p.lines[k].split("//")[0].strip()]
    assert len(code) >= 2, "a hardware loop of one instruction"
    for k in code:
        assert not re.search(r":$|\bJUMP\b|\bCALL\b|\bDO\b", p.lines[k].split("//")[0].strip()), f"hardware loop body: {p.lines[k]}"
    p.lines[code[-1]:code[-1]] = [f".GLOBAL {end}.;", f"{end}.:"]
    p.known.clear()


def less_if(p: Any, x: int, y: int, d: int, a: int, b: int) -> None:
    """if Rx >= Ry: Rd = Ra - Rb, whole numbers, no jump (stock's own form: `IF GE R1 = R1 - R1`)"""
    p.e(f"COMP(R{x}, R{y});")
    p.e(f"IF GE R{d} = R{a} - R{b};")
    if p.run and s32(p.r[x]) >= s32(p.r[y]):
        p.r[d] = (p.r[a] - p.r[b]) & 0xFFFFFFFF
