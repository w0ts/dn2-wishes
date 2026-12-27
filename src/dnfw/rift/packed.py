# SPDX-License-Identifier: AGPL-3.0-or-later
"""Hand-packed SHARC code beside RIFT's two-backend DSL (dnfw.rift.perc.dsl): the instruction's own text is the program.

`run(p, lines)`: emit mode writes LINES to the assembly, run mode executes the same text on P's registers and memory, so what the
model computes is what the text says. A line is
    "name:"                      a label (local to this call)
    "JUMP name", "IF LE JUMP name"
    "F8 = F0 * F4, F5 = MIN(F11, F13), F6 = DM(-14, I0)"     one instruction: at most one multiply, one ALU operation (or a dual
                                 add / subtract) and one move; every part reads the registers as they were before it
    "IF GT F0 = PASS F1"         a condition on a single compute
    "R9 = &name", "JUMP (M14, I12)"   a label's address less one in a register, and the jump to the one in I12 (M14 is 1)
    a function                   the DSL's own code there (a leaf, a rare path), called in both modes
Checked in run mode: a condition reads the flags of the last ALU operation (multiplies, shifts and moves leave them), a NaN never
reaches a compare or a flag that is read, and CLIP is never by zero (its zero has the operand's sign). dnfw.perc.mf checks the
packed forms again when the text is assembled."""
from __future__ import annotations

import functools
import math
import re
import struct
from collections.abc import Callable, Sequence
from typing import Any

from ..perc import mf

Line = str | Callable[[], None]
_PF, _PI = struct.Struct("<f"), struct.Struct("<I")
NAN = 0xFFFFFFFF
MASK = 0xFFFFFFFF


def f(b: int) -> float:
    return _PF.unpack(_PI.pack(b))[0]


def b(x: float) -> int:
    try:
        return _PI.unpack(_PF.pack(x))[0]
    except OverflowError:                      # past float32's range: +-infinity
        return _PI.unpack(_PF.pack(math.copysign(math.inf, x)))[0]


def _s(v: int) -> int:
    return v - (1 << 32) if v >> 31 else v


def _clip(x: float, y: float) -> float:
    assert y != 0, "CLIP by zero"
    return x if abs(x) < abs(y) else math.copysign(abs(y), x)


_FLOAT2 = {"+": lambda x, y: x + y, "-": lambda x, y: x - y, "*": lambda x, y: x * y, "MIN": min, "MAX": max, "CLIP": _clip}
_INT2 = {"+": lambda x, y: x + y, "-": lambda x, y: x - y, "AND": lambda x, y: x & y, "OR": lambda x, y: x | y,
         "XOR": lambda x, y: x ^ y, "MIN": lambda x, y: min(_s(x), _s(y)), "MAX": lambda x, y: max(_s(x), _s(y)),
         "SSI": lambda x, y: _s(x) * _s(y)}
_COND = {"EQ": lambda s: s == 0, "NE": lambda s: s != 0, "LT": lambda s: s < 0, "LE": lambda s: s <= 0, "GT": lambda s: s > 0,
         "GE": lambda s: s >= 0}
_EQ_ONLY = ("+", "-")                          # an integer add's or subtract's overflow is in the other conditions
_R = r"([RF])(\d+)"
_FORMS: tuple[tuple[re.Pattern, str], ...] = tuple((re.compile(t + "$"), kind) for t, kind in (
    (rf"{_R} = {_R} (\+|-|\*|AND|OR|XOR) {_R}", "infix"), (rf"{_R} = (MIN|MAX)\({_R}, {_R}\)", "call"),
    (rf"{_R} = CLIP {_R} BY {_R}", "clip"), (rf"{_R} = (PASS|ABS|TRUNC) {_R}", "unary"), (rf"{_R} = FLOAT {_R} BY {_R}", "float"),
    (rf"{_R} = {_R} (\+|-) 1", "step"), (rf"{_R} = LSHIFT {_R} BY (-?\d+)", "shift"),
    (rf"{_R} = LSHIFT {_R} BY {_R}", "shiftby"), (rf"COMP\({_R}, {_R}\)", "comp"),
    (rf"{_R} = {_R} \* {_R} \(SSI\)", "ssi")))
_ADDR = r"DM\((?:(-?\w+), I(\d)|I(\d), M(\d)|(-?0x[0-9a-f]+))\)"      # (DM(M6, I0): I0 plus M6, I0 left alone)
_LOAD, _STORE = re.compile(rf"([RFI])(\d+) = {_ADDR}$"), re.compile(rf"{_ADDR} = {_R}$")
_SETI, _IMM = re.compile(r"([IM])(\d) = (?:R(\d+)|(-?0x[0-9a-f]+))$"), re.compile(r"[RF](\d+) = (-?0x[0-9a-f]+)$")
_JUMP, _IF = re.compile(r"(?:IF (\w\w) )?JUMP (\w+)$"), re.compile(r"IF (\w\w) (.*)$")
_CODE, _BACK = re.compile(r"([RI])(\d+) = &(\w+)$"), "JUMP (M14, I12)"
NEAR = re.compile(r"DM\((?:I[0-3], M[4-7]|M[4-7], I[0-3]|-?\d+, I[0-3])\)")     # a move beside a compute (dnfw.perc.mf _MOVE)
CODE0 = 0x00C00000                         # run mode: line k's address


class _State:
    """what the DSL's Prog has no word for: the M registers and the flags"""

    def __init__(self) -> None:
        self.m = {5: 0, 6: 1, 7: -1}
        self.i12 = 0
        self.sign: float = math.nan
        self.eq_only = False


def _state(p: Any) -> _State:
    if not hasattr(p, "packed_state"):
        p.packed_state = _State()
    return p.packed_state


Part = tuple[bool, Callable[[Any, _State], Callable[[], None]]]     # (an ALU operation?, read -> its write)


def _write(d: int, value: int, sign: float | None, eq_only: bool) -> Callable[[Any, _State], None]:
    def done(p: Any, st: _State) -> None:
        p.r[d] = value & MASK
        if sign is not None:
            st.sign, st.eq_only = sign, eq_only
    return done


def _float_op(op: str, d: int, x: int, y: int) -> Callable:
    fn, alu = _FLOAT2[op], op != "*"

    def read(p: Any) -> Callable:
        u, v = f(p.r[x]), f(p.r[y])
        if math.isnan(u) or math.isnan(v):
            return _write(d, NAN, math.nan if alu else None, False)
        out = b(fn(u, v))
        return _write(d, out, f(out) if alu else None, False)
    return read


def _int_op(op: str, d: int, x: int, y: int) -> Callable:
    fn = _INT2[op]

    def read(p: Any) -> Callable:
        out = fn(p.r[x], p.r[y]) & MASK
        return _write(d, out, None if op == "SSI" else _s(out), op in _EQ_ONLY)
    return read


def _comp(kind: str, x: int, y: int) -> Callable:
    def read(p: Any) -> Callable:
        u, v = (f(p.r[x]), f(p.r[y])) if kind == "F" else (_s(p.r[x]), _s(p.r[y]))
        sign = math.nan if math.isnan(u) or math.isnan(v) else float((u > v) - (u < v))

        def done(_p: Any, st: _State) -> None:
            st.sign, st.eq_only = sign, False
        return done
    return read


def _unary(op: str, d: int, kind: str, x: int) -> Callable:
    def read(p: Any) -> Callable:
        v = p.r[x]
        if op == "TRUNC":
            u = f(v)
            n = int(u) if math.isfinite(u) else 0
            out = max(-(1 << 31), min((1 << 31) - 1, n)) & MASK
            return _write(d, out, _s(out), False)
        out = v & 0x7FFFFFFF if op == "ABS" else v
        return _write(d, out, f(out) if kind == "F" else _s(out), False)
    return read


def _float_by(d: int, x: int, y: int) -> Callable:
    def read(p: Any) -> Callable:
        out = b(float(_s(p.r[x])) * 2.0 ** _s(p.r[y]))
        return _write(d, out, f(out), False)
    return read


def _step(d: int, x: int, by: int) -> Callable:
    def read(p: Any) -> Callable:
        out = (p.r[x] + by) & MASK
        return _write(d, out, _s(out), True)
    return read


def _shift(d: int, x: int, n: int) -> Callable:
    def read(p: Any) -> Callable:
        return _write(d, p.r[x] << n if n >= 0 else p.r[x] >> -n, None, False)
    return read


def _shift_by(d: int, x: int, by: int) -> Callable:
    def read(p: Any) -> Callable:
        n = _s(p.r[by])
        assert -32 < n < 32, "a shift past the word"
        return _write(d, p.r[x] << n if n >= 0 else p.r[x] >> -n, None, False)
    return read


def _group_check(text: str, kind: str, regs: Sequence[int]) -> None:
    """an integer add takes R8..R15 first (docs/waverider-m5-dsp.md, G5)"""
    assert kind != "+" or 8 <= regs[0] <= 15, f"integer adds take R8..R15 first: {text}"


def _compute(text: str) -> Callable | None:
    for form, kind in _FORMS:
        m = form.match(text)
        if not m:
            continue
        g = m.groups()
        if kind == "infix":
            assert g[0] == g[2] == g[5], f"mixed registers: {text}"
            regs = (int(g[1]), int(g[3]), int(g[6]))
            if g[0] == "F":
                return _float_op(g[4], *regs)
            _group_check(text, g[4], regs[1:])
            return _int_op(g[4], *regs)
        if kind == "call":
            return (_float_op if g[0] == "F" else _int_op)(g[2], int(g[1]), int(g[4]), int(g[6]))
        if kind == "clip":
            return _float_op("CLIP", int(g[1]), int(g[3]), int(g[5]))
        if kind == "unary":
            return _unary(g[2], int(g[1]), g[3], int(g[4]))
        if kind == "float":
            return _float_by(int(g[1]), int(g[3]), int(g[5]))
        if kind == "step":
            return _step(int(g[1]), int(g[3]), 1 if g[4] == "+" else -1)
        if kind == "shift":
            return _shift(int(g[1]), int(g[3]), int(g[4]))
        if kind == "shiftby":
            return _shift_by(int(g[1]), int(g[3]), int(g[5]))
        if kind == "ssi":
            return _int_op("SSI", int(g[1]), int(g[3]), int(g[5]))
        return _comp(g[0], int(g[1]), int(g[3]))
    return None


def _address(g: Sequence[str | None]) -> Callable[[Any, _State], tuple[int, tuple[int, int] | None]]:
    k, i, ip, m, absolute = g
    if absolute is not None:
        at = int(absolute, 16) & MASK
        return lambda p, st: (at, None)
    if ip is not None and m is not None:
        assert ip in "124", "I0 and I3 are never post-modified: their lengths may not be 0 on the DSP (fascia.program)"
        reg, mod = int(ip), int(m)
        return lambda p, st: (p.i[reg], (reg, p.i[reg] + 4 * st.m[mod]))
    assert k is not None and i is not None
    if k.startswith("M"):
        mod, reg = int(k[1:]), int(i)
        return lambda p, st: (p.i[reg] + 4 * st.m[mod], None)
    off, base = 4 * int(k), int(i)
    return lambda p, st: (p.i[base] + off, None)


def _move(text: str) -> Callable | None:
    if m := _LOAD.match(text):
        bank, d, at = m[1], int(m[2]), _address(m.groups()[2:])
        assert bank != "I" or d >= 8 or m[5] is None, f"no post-modified load of an I register through its own DAG: {text}"
        assert bank != "I" or d in (0, 1, 2, 3, 4, 12), text

        def load(p: Any, st: _State) -> Callable:
            a, step = at(p, st)
            v = p.mem.get(a)

            def done(p: Any, st: _State) -> None:
                if bank == "I" and d == 12:
                    st.i12 = v
                elif bank == "I":
                    p.i[d] = v
                else:
                    p.r[d] = v
                if step:
                    p.i[step[0]] = step[1]
            return done
        return load
    if m := _STORE.match(text):
        s, to = int(m[7]), _address(m.groups()[:5])

        def store(p: Any, st: _State) -> Callable:
            a, step = to(p, st)
            v = p.r[s]

            def done(p: Any, _st: _State) -> None:
                p.mem.put(a, v)
                if step:
                    p.i[step[0]] = step[1]
            return done
        return store
    if m := _SETI.match(text):
        bank, k, r, v0 = m[1], int(m[2]), m[3], m[4]

        def seti(p: Any, _st: _State) -> Callable:
            v = p.r[int(r)] if r is not None else int(v0, 16)

            def done(p: Any, st: _State) -> None:
                if bank == "I":
                    p.i[k] = v & MASK
                else:
                    st.m[k] = _s(v & MASK)
            return done
        return seti
    if m := _IMM.match(text):
        d, v = int(m[1]), int(m[2], 16)
        return lambda p, st: _write(d, v, None, False)
    return None


_SPLIT = re.compile(r", (?=[RFIM]\d+ = |DM\()")


@functools.cache
def _instruction(text: str) -> Callable[[Any, _State], None]:
    """TEXT (no condition) as a function on the Prog: every part reads, then every part writes"""
    parts = []
    computes = 0
    dests: set[str] = set()
    for part in _SPLIT.split(text):
        c = _compute(part)
        if c is not None:
            computes += 1
            parts.append(lambda p, st, c=c: c(p))
        else:
            mv = _move(part)
            assert mv is not None, f"not an instruction: {part!r} in {text!r}"
            parts.append(mv)
        if m := re.match(r"[RF](\d+) = ", part):
            assert m[1] not in dests, f"two results in one register: {text}"
            dests.add(m[1])
    assert computes <= 3 and len(parts) - computes <= 1, f"too much for one instruction: {text}"
    if computes and len(parts) > computes:
        move = _SPLIT.split(text)[-1]
        m = NEAR.search(move)
        assert m and all(-32 <= int(k) < 32 for k in re.findall(r"DM\((-?\d+)", move)), f"not a move beside a compute: {text}"
    if computes > 1:
        mf.check_line(text + ";")
    if len(parts) == 1:
        one = parts[0]
        return lambda p, st: one(p, st)(p, st)

    def step(p: Any, st: _State) -> None:
        for done in [part(p, st) for part in parts]:
            done(p, st)
    return step


def _test(cond: str, st: _State, text: str) -> bool:
    assert not math.isnan(st.sign), f"a condition on a NaN or on no flags: {text}"
    assert not st.eq_only or cond in ("EQ", "NE"), f"{cond} after an integer add or subtract: {text}"
    return _COND[cond](st.sign)


def _emit(p: Any, lines: Sequence[Line]) -> None:
    names: dict[str, str] = {}

    def label(n: str) -> str:
        if n not in names:
            names[n] = p.label(n)
        return names[n]
    for k, ln in enumerate(lines):
        if callable(ln):
            ln()
        elif ln.endswith(":"):
            p.place(label(ln[:-1]))
        elif m := _CODE.match(ln):
            p.e(f"{m[1]}{m[2]} = 0x0;", f"return address - 1: {label(m[3])}. - 1")
        elif m := _IMM.match(ln):
            p.e(f"R{m[1]} = {m[2]};")
        elif m := _JUMP.match(ln):
            p.jump(m[1] or "", label(m[2]))
        else:
            p.e(ln + ";")
        p.known.clear()


def run(p: Any, lines: Sequence[Line]) -> None:
    if not p.run:
        _emit(p, lines)
        return
    st = _state(p)
    at = {ln[:-1]: k for k, ln in enumerate(lines) if isinstance(ln, str) and ln.endswith(":")}
    assert len(at) == sum(isinstance(ln, str) and ln.endswith(":") for ln in lines), "a label twice"
    k = 0
    while k < len(lines):
        ln = lines[k]
        k += 1
        if callable(ln):
            ln()
            st.sign = math.nan
            continue
        if ln.endswith(":"):
            continue
        p.steps += 1
        if ln == _BACK:
            k = st.i12 - CODE0
            assert isinstance(lines[k], str) and lines[k].endswith(":"), "a jump to no label"
            continue
        if m := _CODE.match(ln):
            assert m[1] == "R"
            p.r[int(m[2])] = CODE0 + at[m[3]]
            continue
        if m := _JUMP.match(ln):
            if m[1] is None or _test(m[1], st, ln):
                k = at[m[2]]
        elif ln.startswith("IF ") and (m := _IF.match(ln)):
            if _test(m[1], st, ln):
                _instruction(m[2])(p, st)
        else:
            _instruction(ln)(p, st)
