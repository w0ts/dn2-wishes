"""A small interpreter of the few instruction forms ldr2's integer subroutines use (dnfw.waverider.ldserve's lines), for the
host tests of x_key, x_inuse and x_room; an instruction it does not know fails the test. The same code on the SHARC runner:
scripts/sharc_loader_step.py."""
from __future__ import annotations

import functools
import re
from collections.abc import Callable

from dnfw.waverider import ldserve

M32 = 0xFFFFFFFF
ANSWERS = [("x_rts", "RTS;", None), ("x_yes", "R10 = 0x1;", None), (None, "RTS;", None), ("x_no", "R10 = 0x0;", None),
           (None, "RTS;", None)]            # x_inrange's, which the others return through


def s32(v: int) -> int:
    v &= M32
    return v - (1 << 32) if v >> 31 else v


Act = Callable[[dict[str, int], dict[int, int], list[bool]], None]     # (registers, memory, [AZ, AN])
CONDS: dict[str, Callable[[bool, bool], bool]] = {
    "": lambda z, n: True, "EQ": lambda z, n: z, "NE": lambda z, n: not z, "LT": lambda z, n: n, "GE": lambda z, n: not n,
    "LE": lambda z, n: n or z, "GT": lambda z, n: not n and not z}
COMPUTES: tuple[tuple[str, Callable[..., Callable[[dict[str, int]], int]]], ...] = (
    (r"(R\d+) AND (R\d+)", lambda a, b: lambda r: r[a] & r[b]), (r"(R\d+) OR (R\d+)", lambda a, b: lambda r: r[a] | r[b]),
    (r"(R\d+) \+ (R\d+)", lambda a, b: lambda r: r[a] + r[b]), (r"(R\d+) - (R\d+)", lambda a, b: lambda r: r[a] - r[b]),
    (r"(R\d+) \+ 1", lambda a: lambda r: r[a] + 1), (r"(R\d+) - 1", lambda a: lambda r: r[a] - 1),
    (r"-(R\d+)", lambda a: lambda r: -r[a]), (r"NOT (R\d+)", lambda a: lambda r: ~r[a]),
    (r"PASS (R\d+)", lambda a: lambda r: r[a]),
    (r"MIN\((R\d+), (R\d+)\)", lambda a, b: lambda r: min(s32(r[a]), s32(r[b]))))


def _compute(src: str) -> Callable[[dict[str, int]], int] | None:
    for form, make in COMPUTES:
        if (m := re.fullmatch(form, src)):
            return make(*m.groups())
    return None


def _store(text: str) -> Act | None:
    def to(reg: str, at: Callable[[dict[str, int]], int], moved: str = "") -> Act:
        def act(r, mem, _f) -> None:
            mem[at(r)] = r[reg]
            if moved:
                r[moved] += 4
        return act
    if (m := re.fullmatch(r"DM\((-?\d+), (I\d)\) = (R\d+);", text)):
        k, i = 4 * int(m[1]), m[2]
        return to(m[3], lambda r: r[i] + k)
    if (m := re.fullmatch(r"DM\((I\d), M6\) = (R\d+);", text)):
        i = m[1]
        return to(m[2], lambda r: r[i], i)
    if (m := re.fullmatch(r"DM\((0x[0-9a-f]+)\) = (R\d+);", text)):
        a = int(m[1], 16)
        return to(m[2], lambda _r: a)
    return None


def _set(dst: str, src: str) -> Act:
    """a load, a move, a shift (none sets a flag) or a compute (AZ, AN)"""
    if (m := re.fullmatch(r"LSHIFT (R\d+) BY (-?\d+|R\d+)", src)):
        a, by = m[1], m[2]

        def shift(r, _mem, _f) -> None:
            n = s32(r[by]) if by.startswith("R") else int(by)
            x = r[a] & M32
            r[dst] = (0 if abs(n) >= 32 else x << n if n >= 0 else x >> -n) & M32
        return shift
    if (f := _compute(src)):
        def compute(r, _mem, flags) -> None:
            v = f(r) & M32
            r[dst], flags[0], flags[1] = v, v == 0, bool(v >> 31)
        return compute
    if (m := re.fullmatch(r"DM\((I\d), M6\)", src)):
        i = m[1]

        def post(r, mem, _f) -> None:
            r[dst] = mem.get(r[i], 0) & M32
            r[i] += 4
        return post
    if (m := re.fullmatch(r"DM\((-?\d+), (I\d)\)", src)):
        k, i = 4 * int(m[1]), m[2]
        return lambda r, mem, _f: r.__setitem__(dst, mem.get(r[i] + k, 0) & M32)
    if (m := re.fullmatch(r"DM\((0x[0-9a-f]+)\)", src)):
        a = int(m[1], 16)
        return lambda r, mem, _f: r.__setitem__(dst, mem.get(a, 0) & M32)
    if re.fullmatch(r"0x[0-9a-f]+|\d+", src) or src == "EMUCLK":       # (no clock here: the tests do not look at cycles)
        v = 0 if src == "EMUCLK" else int(src, 0) & M32
        return lambda r, _mem, _f: r.__setitem__(dst, v)
    assert re.fullmatch(r"[RI]\d+", src), f"an instruction this test does not run: {dst} = {src}"
    return lambda r, _mem, _f: r.__setitem__(dst, r[src] & M32)


@functools.cache
def _decode(text: str) -> Act:
    if (act := _store(text)):
        return act
    if (m := re.fullmatch(r"COMP\((R\d+), (R\d+)\);", text)):
        a, b = m[1], m[2]

        def comp(r, _mem, flags) -> None:
            d = s32(r[a]) - s32(r[b])
            flags[0], flags[1] = d == 0, d < 0
        return comp
    if (m := re.fullmatch(r"COMPU\((R\d+), (R\d+)\);", text)):
        a, b = m[1], m[2]

        def compu(r, _mem, flags) -> None:
            flags[0], flags[1] = r[a] & M32 == r[b] & M32, r[a] & M32 < r[b] & M32
        return compu
    if (m := re.fullmatch(r"IF (LT|GE) (R\d+) = (R\d+ \+ R\d+);", text)):      # a compute under a condition
        f, dst, holds = _compute(m[3]), m[2], CONDS[m[1]]

        def when(r, _mem, flags) -> None:
            if holds(*flags):
                r[dst] = f(r) & M32
        return when
    m = re.fullmatch(r"([RI]\d+) = (.+);", text)
    assert m, f"an instruction this test does not run: {text}"
    return _set(m[1], m[2])


def run(lines: list, start: str, regs: dict[str, int], mem: dict[int, int], steps_max: int = 20000,
        calls: dict | None = None) -> dict[str, int]:
    """LINES (ldserve's) from label START with REGS, MEM byte address -> word (written in place) -> the registers at its
    RTS, and "steps", the instructions it ran. CALLS: address -> a function of the registers (a CALL by address: the cache
    steps); a CALL into ldr2's jump table runs the subroutine of LINES"""
    from dnfw.waverider import loader as LD
    table = {ldserve.x2_sw() + 3 * k: n for k, n in enumerate(ldserve.X2)}
    labels = {lab: k for k, (lab, _t, _j) in enumerate(lines) if lab}
    r = {**{f"R{n}": 0 for n in range(9, 16)}, **{f"I{n}": 0 for n in range(5)}, **regs}
    r["I3"] = LD.I3_BASE
    flags = [False, False]
    pc, steps, stack = labels[start], 0, []
    while True:
        steps += 1
        assert steps < steps_max, f"{start} does not return"
        _lab, text, target = lines[pc]
        pc += 1
        if text == "RTS;":
            if not stack:
                return {**r, "steps": steps}
            pc = stack.pop()
        elif text.startswith("CALL"):
            at = None if target is not None else int(re.fullmatch(r"CALL (0x[0-9a-f]+);", text)[1], 16)
            if calls and at in calls:
                calls[at](r)
            else:
                stack.append(pc)
                pc = labels[target or table[at]]
        elif target is not None or text.startswith("JUMP"):
            if CONDS[text.split(" JUMP")[0][3:] if text.startswith("IF ") else ""](*flags):
                pc = labels[target]
        else:
            _decode(text)(r, mem, flags)


def x2(*parts) -> list:
    """the lines of PARTS (ldserve's or ldareas' functions) and x_inrange's answers"""
    return [line for part in parts for line in part()] + ANSWERS


__all__ = ["ANSWERS", "ldserve", "run", "s32", "x2"]
