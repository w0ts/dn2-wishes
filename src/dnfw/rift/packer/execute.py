# SPDX-License-Identifier: AGPL-3.0-or-later
"""A unit's text run on the host, instruction by instruction, on the same memory dnfw.rift.bench gives the run mode: what the DSP
would be sent, not the program that wrote it. The semantics are dnfw.rift.perc.dsl's (float32 to nearest, a NaN operand gives all
ones, words at byte addresses). Counts the instructions carried out and the memory reached."""
from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from ..perc.dsl import bits, f32, flt, s32
from . import text as T

RETURN = 0xC0DE0000                               # a return address: this + the label's number
LEAVE = 0xC0DEFFFF                                # the walk's, in walk.RET_WORD


def _fop(f: Callable[[float, float], float]) -> Callable[[int, int], int]:
    def g(a: int, b: int) -> int:
        x, y = flt(a), flt(b)
        if math.isnan(x) or math.isnan(y):
            return 0xFFFFFFFF
        return bits(f32(f(x, y)))
    return g


def _trunc(a: int) -> int:
    x = flt(a)
    v = math.trunc(x) if math.isfinite(x) else 0
    return max(-(1 << 31), min((1 << 31) - 1, v)) & 0xFFFFFFFF


def _shift(a: int, n: int) -> int:
    n = s32(n)
    if abs(n) > 31:
        return 0
    return (a << n if n >= 0 else a >> -n) & 0xFFFFFFFF


def _ashift(a: int, n: int) -> int:
    n = s32(n)
    return (s32(a) << n if n >= 0 else s32(a) >> min(-n, 31)) & 0xFFFFFFFF


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


M = 0xFFFFFFFF
DO: dict[str, Callable] = {
    "fadd": _fop(lambda x, y: x + y), "fsub": _fop(lambda x, y: x - y), "fmul": _fop(lambda x, y: x * y),
    "fmin": _fop(min), "fmax": _fop(max), "fpass": lambda a: a, "ipass": lambda a: a,
    "iadd": lambda a, b: (a + b) & M, "isub": lambda a, b: (a - b) & M, "iand": lambda a, b: a & b, "ior": lambda a, b: a | b, "ixor": lambda a, b: a ^ b,
    "imin": lambda a, b: min(s32(a), s32(b)) & M, "imax": lambda a, b: max(s32(a), s32(b)) & M,
    "iinc": lambda a: (a + 1) & M, "idec": lambda a: (a - 1) & M, "trunc": _trunc,
    "float": lambda a, b: bits(f32(float(s32(a)) * 2.0 ** s32(b))),
    "lshift": _shift, "ashift": _ashift, "ssi": lambda a, b: s32(a) * s32(b) & M, "ssf": lambda a, b: ((s32(a) * s32(b)) << 1) >> 32 & M,
}
FLAG_I = {"ipass", "iadd", "isub", "iand", "ior", "ixor", "imin", "imax", "iinc", "idec"}
FLAG_F = {"fpass", "fadd", "fsub", "fmin", "fmax"}
TEST = {"EQ": "== 0", "NE": "!= 0", "LT": "< 0", "GE": ">= 0", "LE": "<= 0", "GT": "> 0"}


class Machine:
    """a unit's text, ready to run: run(mem) carries out one block; COUNT the instructions, REACH (address, write) is told every
    word moved"""

    def __init__(self, text: str | list, entry: str, clock: Callable[[], int] = lambda: 0,
                 watch: Callable[[T.Op, int], None] | None = None):
        """TEXT: a unit's, or its items (text.parse). WATCH (operation, address): told of every move of memory"""
        self.items = T.parse(text)[1] if isinstance(text, str) else text
        self.watch = watch
        self.watched: list[T.Op] = []
        self.labels = [it.name for it in self.items if isinstance(it, T.Label)]
        self.number = {n: k for k, n in enumerate(self.labels)}
        self.entry, self.clock = entry, clock
        self.visits: dict[int, int] = {}
        self.registers: tuple[list[int], list[int]] = [], []
        self._blocks()

    def _blocks(self) -> None:
        """basic blocks: [(instructions, function)]; a function gives the next block's number"""
        self.at: dict[str, int] = {}
        self.code: list[list[Any]] = [[]]
        ends = {}                                  # a hardware loop's end label -> its body's first block
        last = False
        for it in self.items:
            if isinstance(it, T.Label):
                if self.code[-1]:
                    self.code.append([])
                self.at[it.name] = len(self.code) - 1
                last = it.name in ends
                continue
            self.code[-1].append(it)
            if it[0].op == "do":
                ends[it[0].target] = len(self.code)          # (its body starts at the next block)
            if last or it[0].op in ("jump", "ret", "do"):
                self.code.append([])
                last = False
        if not self.code[-1]:
            self.code.pop()
        self.loop_end: dict[int, int] = {self.at[lab]: first for lab, first in ends.items()}
        # the end label stands on the loop's last instruction, which ends a block of its own there
        env: dict[str, Any] = {**{f"f_{k}": v for k, v in DO.items()}, "s32": s32, "flt": flt, "sign": _sign, "clock": lambda: self.clock(),
               "seen": lambda k, a: self._seen(k, a)}
        src = ["def make(R, I, L, get, put, S):"]
        for n, lines in enumerate(self.code):
            src.append(f"  def b{n}():")
            src += [f"    {s}" for ln in lines for s in self._line(ln, n)]
            if n in self.loop_end:
                src += ["    L[-1] -= 1", f"    if L[-1]: return {self.loop_end[n]}", "    L.pop()"]
            if not lines or lines[-1][0].op != "ret":
                src.append(f"    return {n + 1}")
        src.append(f"  return [{', '.join(f'b{n}' for n in range(len(self.code)))}]")
        for n in self.loop_end:
            assert len(self.code[n]) == 1, "a hardware loop's end label stands on its last instruction"
        exec(compile("\n".join(src), "<unit>", "exec"), env)          # (our own generated text)
        self.make: Any = env["make"]

    def _seen(self, k: int, a: int) -> int:
        assert self.watch is not None
        self.watch(self.watched[k], a & M)
        return a

    def _line(self, ops: list, n: int) -> list[str]:
        def reg(x: Any) -> str:
            return f"I[{x[1]}]" if isinstance(x, tuple) else f"R[{x}]"

        def where(o: T.Op) -> str:
            m = o.mem
            assert m is not None
            at = str(m.k) if m.reg is None else f"I[{m.reg}]" + ("" if m.post else f" + {4 * m.k}")
            if self.watch is None:
                return at
            self.watched.append(o)
            return f"seen({len(self.watched) - 1}, {at})"
        reads, writes, flags = [], [], []
        for k, o in enumerate(ops):
            v = f"v{k}"
            if o.op == "jump":
                to = self.at[o.target]
                return [f"if S[0] {TEST[o.cond]}: return {to}" if o.cond else f"return {to}"]
            if o.op == "ret":
                return ["return -1 - I[12]"]
            if o.op == "do":
                return [f"L.append({o.k if o.k is not None else reg(o.s[0])})"]
            if o.op == "ret_addr":
                return [f"I[12] = {RETURN + self.number[o.target]}"]
            if o.op in ("const", "iconst"):
                reads.append(f"{v} = {o.k}")
            elif o.op == "clock":
                reads.append(f"{v} = clock() & {M}")
            elif o.op in ("toi", "fromi"):
                reads.append(f"{v} = {reg(o.s[0])}")
            elif o.op == "ld":
                reads.append(f"{v} = get({where(o)})")
            elif o.op == "st":
                reads.append(f"{v} = {reg(o.s[0])}")
                writes.append(f"put({where(o)}, {v})")
            elif o.op in ("fcomp", "icomp"):
                a, b = (reg(x) for x in o.s)
                kind = "flt" if o.op == "fcomp" else "s32"
                flags.append(f"S[0] = sign({kind}({a}) - {kind}({b}))" if kind == "s32" else
                             f"S[0] = ({kind}({a}) > {kind}({b})) - ({kind}({a}) < {kind}({b}))")
            elif o.op == "shift":
                reads.append(f"{v} = f_lshift({reg(o.s[0])}, {o.k})")
            else:
                reads.append(f"{v} = f_{o.op}({', '.join(reg(x) for x in o.s)})")
                if o.op in FLAG_I or o.op in FLAG_F:
                    writes.append((f"if S[0] {TEST[o.cond]}: " if o.cond else "") + f"S[0] = sign({'s32' if o.op in FLAG_I else 'flt'}({v}))")
            if o.mem is not None and o.mem.post and o.mem.k:
                writes.append(f"I[{o.mem.reg}] += {4 * o.mem.k}")
            if o.d is not None:
                writes.append(f"{reg(o.d)} = {v}" if not o.cond else f"if S[0] {TEST[o.cond]}: {reg(o.d)} = {v}")
        if any(o.cond for o in ops):               # (the condition is of the flags before the instruction)
            writes = sorted(writes, key=lambda w: "S[0] = " in w)
        return reads + flags + writes

    def run(self, mem: Any, ret_word: int, regs: list[int] | None = None, index: list[int] | None = None) -> int:
        """one block on MEM (dnfw.rift.perc.dsl Mem), entered with REGS and INDEX (I0 on) -> the instructions carried out"""
        mem.put(ret_word, LEAVE)
        R, I, S = regs or [0xFFFFFFFF] * 16, [*(index or []), *[0] * 16][:16], [0]
        self.registers = R, I                      # (as the unit leaves them)
        fns = self.make(R, I, [], mem.get, mem.put, S)
        size = [len(c) for c in self.code]
        at = {RETURN + k: self.at[n] for n, k in self.number.items()}
        b, count, visits = self.at[self.entry], 0, self.visits
        while True:
            count += size[b]
            visits[b] = visits.get(b, 0) + 1
            b = fns[b]()
            if b < 0:
                to = -1 - b
                if to == LEAVE:
                    return count
                b = at[to]
