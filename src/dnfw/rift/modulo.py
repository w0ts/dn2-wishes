# SPDX-License-Identifier: AGPL-3.0-or-later
"""A loop's pass from its arithmetic, packed into few SHARC instructions, the next pass starting before the one before it has ended (ours).

`Spec`: one pass: cells read, operations in the order that gives the results' bits, cells written. scripts/rift_schedule.py finds, offline
(a constraint solver), when each operation of a pass runs and in which register its result waits, so that a pass can start every
`Schedule.every` instructions; its results are kept as text in a module. `lines` lays the passes over each other, `replay` reads what comes
out back as formulas and holds it to the spec, so a schedule that computes something else cannot be used, and `emit` writes it on a Prog,
in both of its modes.

An instruction is a tuple of parts, dnfw.rift.dual's.
In dual-data mode a cell is two words, one a lane, on an even word address."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple

from .dual import hw_loop, one

LOW, MID, HIGH, TOP = (frozenset(range(a, a + 4)) for a in (0, 4, 8, 12))
SIGNS = {"mul": "*", "add": "+", "sub": "-", "min": "MIN", "max": "MAX"}
NAMES = {v: k for k, v in SIGNS.items()}
COMMUTE = ("mul", "add", "min", "max", "iadd", "and", "or", "xor", "imul", "imax")
# a compare and what it decides, two instructions, the result in the first operand's register: wrap(x, top) x - top when x >= top; floor(x, low)
# 0 when x < low
JUDGED = {"wrap": "ifge", "floor": "iflt"}
BARE = ("lsh", "ptr")                                               # no memory move beside it
MOVES = ("ldk", "stk", "ld", "ld2")

Place = Callable[[str, int], tuple[int, int]]                       # (a cell, the pass) -> (its index register, words from it)


class Op(NamedTuple):
    """a node of a pass: its kind, the nodes it reads, a cell's name or a shift's count. "ptr": an address in index register WHAT; "at": the
    word WHAT words from such an address"""
    kind: str
    args: tuple[int, ...] = ()
    what: Any = None


class Spec:
    """one pass. CONSTS: the cells that are the same in every pass; they may stay in a register. SAME: cells written that lie in one place
    in every pass (a filter's memory). AHEAD: (a cell read, the cell the next pass writes in its place).
    STEP: the cell whose load (its store, when it is not read) moves its index register on (a loop that is not unrolled). SPARE: registers left alone"""

    def __init__(self, name: str, consts: tuple[str, ...] = (), same: tuple[str, ...] = (), ahead: tuple[tuple[str, str], ...] = (),
                 step: str = "", spare: tuple[int, ...] = ()) -> None:
        self.name, self.consts, self.same, self.ahead, self.step, self.spare = name, consts, same, ahead, step, spare
        self.nodes: list[Op] = []
        self.stores: dict[str, int] = {}

    def _node(self, op: Op) -> int:
        if op not in self.nodes:
            self.nodes.append(op)
        return self.nodes.index(op)

    def cell(self, name: str) -> int:
        return self._node(Op("cell", (), name))

    def op(self, kind: str, *args: int) -> int:
        return self._node(Op(kind, args))

    def mul(self, a: int, b: int) -> int:
        return self.op("mul", a, b)

    def add(self, a: int, b: int) -> int:
        return self.op("add", a, b)

    def sub(self, a: int, b: int) -> int:
        return self.op("sub", a, b)

    def min(self, a: int, b: int) -> int:
        return self.op("min", a, b)

    def max(self, a: int, b: int) -> int:
        return self.op("max", a, b)

    def whole(self, a: int) -> int:
        """a cut to a whole number, a float"""
        return self.op("flt", self.op("int", a))

    def pointer(self, i: int, a: int) -> int:
        return self._node(Op("ptr", (a,), i))

    def at(self, pointer: int, k: int) -> int:
        return self._node(Op("at", (pointer,), k))

    def shift(self, a: int, n: int) -> int:
        return self._node(Op("lsh", (a,), n))

    def store(self, name: str, a: int) -> None:
        assert name not in self.stores and name not in self.consts
        self.stores[name] = a


class Schedule(NamedTuple):
    every: int                                     # instructions from one pass's start to the next's
    lines: tuple[tuple[int, tuple], ...]           # (when in its pass, a part), a move's place a cell's name: ("ldk", d, cell), ("stk", cell, s)
    homes: dict[str, int]                          # the constants that stay in a register: their registers


def cells(spec: Spec) -> tuple[str, ...]:
    """every cell a pass names"""
    return tuple(dict.fromkeys([*(n.what for n in spec.nodes if n.kind == "cell"), *spec.stores]))


def length(s: Schedule, passes: int) -> int:
    return (passes - 1) * s.every + max(t for t, _ in s.lines) + 1


def lines(s: Schedule, passes: int, place: Place) -> list[tuple[tuple, ...]]:
    """PASSES passes, laid over each other"""
    out: list[list[tuple]] = [[] for _ in range(length(s, passes))]
    for j in range(passes):
        for t, part in s.lines:
            if part[0] == "ldk" and len(part) == 3:      # (four: through a pointer of its own)
                i, k = place(part[2], j)
                part = ("ldk", part[1], k, i)
            elif part[0] == "stk":
                i, k = place(part[1], j)
                part = ("stk", k, i, part[2])
            out[j * s.every + t].append(part)
    order = {"*": 0, "ldk": 2, "stk": 2}
    return [tuple(sorted(line, key=lambda p: order.get(p[0], 1))) for line in out]


# -- the check -------------------------------------------------------------------------------------------------------
def _form(kind: str, args: list, what: Any = None) -> tuple:
    return (kind, *(sorted(args, key=repr) if kind in COMMUTE else args), what)


def _key(part: tuple) -> tuple[str, tuple[int, ...], Any]:
    """a compute part -> its kind, the registers it reads, a shift's count"""
    if part[0] == "lsh":
        return "lsh", (part[2],), part[3]
    return NAMES.get(part[0], part[0]), tuple(part[2:]), None


def _legal(line: tuple[tuple, ...]) -> None:
    computes = [p for p in line if p[0] not in MOVES]
    assert len(line) - len(computes) <= 1 and len(computes) <= 2, line
    if len(computes) == 2:
        (m, _d, ma, mb), (a, _e, aa, ab) = computes
        assert m == "*" and a in ("+", "-", "MIN", "MAX") and ma in LOW and mb in MID and aa in HIGH and ab in TOP, line
    for p in computes:
        assert p[0] != "iadd" or p[2] >= 8, line
        assert p[0] not in (*JUDGED.values(), "seti") or len(line) == 1, line
        assert p[0] not in BARE or len(line) == 1, line


def replay(spec: Spec, s: Schedule, passes: int, place: Place) -> None:
    """PASSES passes, read as formulas, are SPEC's, one after the other: every cell written"""
    # what the passes, one after the other, leave in memory
    want: dict[tuple[int, int], Any] = {}
    seen: dict[tuple, int] = {}                    # a formula -> its number (formulas share their parts: compared by number)

    def number(form: tuple) -> int:
        return seen.setdefault(form, len(seen))
    for j in range(passes):
        got: list[int] = []
        for n in spec.nodes:
            if n.kind == "cell":
                at = place(n.what, j)
                got.append(want.get(at, number(("at", at))))
            else:
                got.append(number(_form(n.kind, [got[a] for a in n.args], n.what)))
        want |= {place(c, j): got[a] for c, a in spec.stores.items()}
    regs: dict[int, int] = {r: number(("at", place(c, 0))) for c, r in s.homes.items()}
    first = dict(regs)
    mem: dict[tuple[int, int], int] = {}
    pointers: dict[int, int] = {}
    compared: tuple[int, int] | None = None        # what the last instruction compared
    for line in lines(s, passes, place):
        _legal(line)
        held, compared = compared, None
        new: dict[int, int] = {}
        put: dict[tuple[int, int], int] = {}
        for part in line:
            if part[0] == "comp":
                compared = regs[part[1]], regs[part[2]]
                continue
            if part[0] == "seti":
                pointers[part[1]] = number(_form("ptr", [regs[part[2]]], part[1]))
                continue
            if part[0] in JUDGED.values():
                x, y = held or (-1, -1)
                kind = next(k for k, v in JUDGED.items() if v == part[0])
                d = part[1]
                assert regs[d] == x and tuple(part[2:]) == (d, d if kind == "floor" else part[3]), line
                assert kind != "wrap" or regs[part[3]] == y, line
                v = number(_form(kind, [x, y]))
            elif part[0] == "ldk" and part[3] in pointers:
                d, v = part[1], number(_form("at", [pointers[part[3]]], part[2]))
            elif part[0] == "ldk":
                at = (part[3], part[2])
                d, v = part[1], mem.get(at, number(("at", at)))
            elif part[0] == "stk":
                put[part[2], part[1]] = regs[part[3]]
                continue
            else:
                kind, rs, what = _key(part)
                d, v = part[1], number(_form(kind, [regs[r] for r in rs], what))
            assert d not in new, line
            new[d] = v
        regs |= new
        mem |= put
    assert mem == want, f"{spec.name}: other words are written"
    assert all(regs[r] == v for r, v in first.items()), f"{spec.name}: a constant is lost"


# -- on a Prog -------------------------------------------------------------------------------------------------------
def emit(p: Any, body: list[tuple[tuple, ...]]) -> None:
    """BODY's instructions on P, in both of its modes"""
    for line in body:
        one(p, *line)


def stepped(body: list[tuple[tuple, ...]], i: int, words: int) -> list[tuple[tuple, ...]]:
    """BODY with index register I moved on WORDS words by each load of the word it stands on, or by each store when BODY has no load through
    it: the same places"""
    out, at = [], 0
    loads = any(part[0] == "ldk" and part[3] == i for line in body for part in line)
    for line in body:
        new, go = [], 0
        for part in line:
            if part[0] == "ldk" and part[3] == i and part[2] != at:      # (a record's other word)
                part = ("ldk", part[1], part[2] - at, i)
                assert -32 <= part[2] < 32
            elif part[0] == "ldk" and part[3] == i:
                part, go = ("ld2" if words == 2 else "ld", part[1], i), words
            elif part[0] == "stk" and part[2] == i and not loads:
                assert part[1] == at, (part, at)
                part, go = ("st2" if words == 2 else "st", i, part[3]), words
            elif part[0] == "stk" and part[2] == i:
                part = ("stk", part[1] - at, i, part[3])
                assert -32 <= part[1] < 32
            new.append(part)
        if go == 2 and len(new) == 1:              # (a step of two words needs a compute: one that changes nothing)
            idle = (new[0][1 if loads else 2] + 1) % 16
            new.insert(0, ("pass", idle, idle))
        out.append(tuple(new))
        at += go
    return out


def loop(p: Any, body: list[tuple[tuple, ...]], every: int, count: int) -> None:
    """BODY, its repeated part as a hardware loop; register COUNT holds the loop's count (loop_count) until it starts"""
    a, n = _repeat(body, every)
    emit(p, body[:a])
    hw_loop(p, count, lambda: emit(p, body[a:a + every]))
    emit(p, body[a + n * every:])


def loop_count(body: list[tuple[tuple, ...]], every: int) -> int:
    return _repeat(body, every)[1]


def _repeat(body: list[tuple[tuple, ...]], every: int) -> tuple[int, int]:
    """(where BODY starts to repeat itself every EVERY instructions, how many times)"""
    best = (0, 1)
    for a in range(len(body)):
        n = 1
        while a + (n + 1) * every <= len(body) and body[a + n * every:a + (n + 1) * every] == body[a:a + every]:
            n += 1
        if n > best[1]:
            best = (a, n)
    assert best[1] > 1
    return best
