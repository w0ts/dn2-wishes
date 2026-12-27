# SPDX-License-Identifier: AGPL-3.0-or-later
"""Straight-line code for a few samples at once, packed into the SHARC's parallel instructions (ours).

A `Graph` holds the operations of a piece of code, each value once, with the samples they belong to. `schedule` puts them into
instructions: a multiply, an add (or subtract, MIN, MAX, ABS) and one memory move together where their registers allow it
(dnfw.perc.mf: the multiply's operands F0-F3 and F4-F7, the other's F8-F11 and F12-F15), and finds each value a register. It only
orders and places: every value is computed by the operation written, on the operands written (an addition's or a multiply's two
may change places: the same bits), so the result is the same words. The search is a greedy one led by random numbers: `seed` names
the best try found (scripts/rift_pack.py looks for better ones), so the code is the same every time it is generated.

Memory: a place is (I register, words): DM(k, Ii), -32 <= k < 32, beside a compute through I0..I3 only. Two moves of one place
keep their order; places that may be one word though their registers differ (a delay line read and written) are ordered by
`after`."""
from __future__ import annotations

import functools
import math
import random
from collections.abc import Callable
from typing import Any, NamedTuple

from .perc.dsl import bits, f32, flt, s32

LOW, MID, HIGH, TOP = (frozenset(range(a, a + 4)) for a in (0, 4, 8, 12))
PAIR_ALU = frozenset(("add", "sub", "abs", "min", "max"))     # beside a multiply
SWAP = frozenset(("add", "mul", "xor", "and", "iadd"))
SHIFT = frozenset(("shl", "shr"))                             # (with a number: no move beside it)
Ref = tuple[int, int]


class Op(NamedTuple):
    kind: str
    args: tuple[int, ...]
    ref: Any                           # a move's place; a shift's bits; a constant's word
    tag: int                           # its sample


class Graph:
    """values are numbers: the operation that makes them"""

    def __init__(self) -> None:
        self.ops: list[Op] = []
        self.after: dict[int, list[int]] = {}
        self.tag = 0
        self._const: dict[Any, int] = {}
        self._last: dict[Ref, list[int]] = {}          # each place's moves since its last store
        self.spill: list[Ref] = []

    def _add(self, kind: str, args: tuple[int, ...] = (), ref: Any = None) -> int:
        self.ops.append(Op(kind, args, ref, self.tag))
        return len(self.ops) - 1

    def k(self, ref: Ref) -> int:
        """a word nobody writes here (read again whenever it is wanted)"""
        if ref not in self._const:
            self._const[ref] = self._add("k", (), ref)
        return self._const[ref]

    def imm(self, word: int) -> int:
        if ("imm", word) not in self._const:
            self._const["imm", word] = self._add("imm", (), word)
        return self._const["imm", word]

    def ld(self, ref: Ref, after: tuple[int, ...] = ()) -> int:
        at = self._add("ld", (), ref)
        self._order(at, ref, after, False)
        return at

    def st(self, ref: Ref, v: int, after: tuple[int, ...] = ()) -> int:
        at = self._add("st", (v,), ref)
        self._order(at, ref, after, True)
        return at

    def _order(self, at: int, ref: Ref, after: tuple[int, ...], store: bool) -> None:
        seen = self._last.setdefault(ref, [])
        self.after[at] = [*after, *(seen if store else [j for j in seen if self.ops[j].kind == "st"])]
        self._last[ref] = [at] if store else [*seen, at]

    def op(self, kind: str, *args: int) -> int:
        return self._add(kind, args)

    def mul(self, a: int, b: int) -> int:
        return self._add("mul", (a, b))

    def add(self, a: int, b: int) -> int:
        return self._add("add", (a, b))

    def sub(self, a: int, b: int) -> int:
        return self._add("sub", (a, b))

    def min(self, a: int, b: int) -> int:
        return self._add("min", (a, b))

    def max(self, a: int, b: int) -> int:
        return self._add("max", (a, b))

    def abs(self, a: int) -> int:
        return self._add("abs", (a,))

    def sh(self, a: int, n: int) -> int:
        return self._add("shl" if n >= 0 else "shr", (a,), n)

    def le(self, x: int, y: int, then: int, other: int) -> int:
        """THEN where x <= y, else OTHER: COMP(x, y); IF LE d = PASS then (d holds OTHER before)"""
        return self._add("le", (x, y, then, other))

    def recip(self, x: int, two: int, seed: int) -> int:
        """fascia.program _recip_body: the seed less x's bits, three steps of r (2 - x r)"""
        r = self._add("isub", (seed, x))
        for _ in range(3):
            r = self.mul(r, self.sub(two, self.mul(x, r)))
        return r

    def horner(self, x: int, cs: list[int]) -> int:
        acc = cs[-1]
        for c in cs[-2::-1]:
            acc = self.add(self.mul(acc, x), c)
        return acc


class Instr(NamedTuple):
    comp: tuple[tuple, ...]            # (kind, d, a, b or a shift's bits)
    move: tuple | None                 # ("ld", d, i, k) | ("st", s, i, k) | ("imm", d, word)


class _Try:
    def __init__(self, g: Graph, seed: int, limit: int) -> None:
        rng = random.Random(seed)
        self.g, self.rng, self.limit = g, rng, limit
        n = len(g.ops)
        self.uses: list[list[int]] = [[] for _ in range(n)]
        for j, o in enumerate(g.ops):
            for a in o.args:
                self.uses[a].append(j)
        self.left = [len(u) for u in self.uses]
        self._keys(rng.uniform(4.0, 60.0), rng.uniform(0.6, 2.0), rng.choice((0.5, 2.0, 5.0)))
        self.look = rng.choice((8, 12, 18, 28, 45))
        self.room = rng.choice((0, 1, 2, 3))
        self.fix = rng.uniform(0.0, 1.5)
        self.eager = rng.uniform(-6.0, 12.0)
        self.reg: list[int | None] = [None] * 16
        self.at: dict[int, int] = {}
        self.when = [0] * n
        self.done = [False] * n
        self.kept: dict[int, Ref] = {}                 # values put aside
        self.spare = list(g.spill)
        self.todo = sorted((j for j in range(n) if g.ops[j].kind not in ("k", "imm")), key=lambda j: self.key[j])
        self.lost: set[int] = set()                    # loads whose word may be another now
        self.out: list[Instr] = []

    def _keys(self, step: float, weight: float, noise: float) -> None:
        """when each is wanted: its sample's turn, less what hangs on it within the sample"""
        ops, n = self.g.ops, len(self.g.ops)
        high = [0.0] * n
        for j in range(n - 1, -1, -1):
            for a in ops[j].args:
                if ops[a].tag == ops[j].tag or ops[a].kind in ("k", "imm"):
                    high[a] = max(high[a], high[j] + 1)
        self.key = [o.tag * step - weight * high[j] + noise * self.rng.random() for j, o in enumerate(ops)]

    # -- registers
    def next_use(self, v: int) -> float:
        return min((self.key[u] for u in self.uses[v] if not self.done[u]), default=math.inf)

    def again(self, v: int) -> bool:
        """V can be read again"""
        o = self.g.ops[v]
        return o.kind in ("k", "imm") or v in self.kept or (o.kind == "ld" and v not in self.lost)

    def wish(self, v: int) -> list[float]:
        score = [0.0] * 16
        for u in self.uses[v]:
            if self.done[u]:
                continue
            o = self.g.ops[u]
            if o.kind == "mul":
                other = self.at.get(o.args[1] if o.args[0] == v else o.args[0])
                groups = (MID,) if other in LOW else (LOW,) if other in MID else (LOW, MID)
            elif o.kind == "add":
                other = self.at.get(o.args[1] if o.args[0] == v else o.args[0])
                groups = (TOP,) if other in HIGH else (HIGH,) if other in TOP else (HIGH, TOP)
            elif o.kind in PAIR_ALU:
                groups = (HIGH,) if o.args[0] == v else (TOP,)
            else:
                continue
            for q in groups:
                for r in q:
                    score[r] += 1.0
        return score

    def place(self, v: int, spent: dict[int, int], taken: set[int], need: float | None = None) -> int | None:
        free = [r for r in range(16) if r not in taken and (self.reg[r] is None or self.left[self.reg[r]] <= spent.get(self.reg[r], 0))]
        if free:
            score = self.wish(v)
            return max(free, key=lambda r: score[r] + self.fix * self.rng.random())
        old = [r for r in range(16) if r not in taken and self.reg[r] not in spent and self.again(self.reg[r])]
        if not old:
            return None
        r = max(old, key=lambda r: self.next_use(self.reg[r]))
        return r if need is None or self.next_use(self.reg[r]) > need + 1.0 else None

    def put(self, v: int, r: int, now: int) -> None:
        old = self.reg[r]
        if old is not None and self.at.get(old) == r:
            del self.at[old]
        if v in self.at and self.at[v] != r:
            self.reg[self.at[v]] = None
        self.reg[r], self.at[v], self.when[v] = v, r, now

    # -- an instruction
    def ready(self, j: int, taken: frozenset[int] | set[int] = frozenset()) -> bool:
        now, ops = len(self.out), self.g.ops
        return all(a in self.at and self.when[a] <= now for a in ops[j].args) and \
            all(self.done[b] and (ops[b].kind == "st" or not self.left[b] or self.at.get(b, -1) not in (-1, *taken) or b in self.kept)
                for b in self.g.after.get(j, ()))       # (a word still wanted is not written over while it waits in memory)

    def fits(self, m: int, a: int) -> bool:
        ops, at = self.g.ops, self.at
        x, y = (at[v] for v in ops[m].args)
        if not (x in LOW and y in MID or x in MID and y in LOW):
            return False
        rs = [at[v] for v in ops[a].args]
        if ops[a].kind == "abs":
            return rs[0] in HIGH
        return rs[0] in HIGH and rs[1] in TOP or ops[a].kind == "add" and rs[0] in TOP and rs[1] in HIGH

    def choose(self, near: list[int]) -> list[int]:
        ops = self.g.ops
        able = [j for j in near if ops[j].kind not in ("ld", "st") and self.ready(j)]
        muls = [j for j in able if ops[j].kind == "mul"]
        alus = [j for j in able if ops[j].kind in PAIR_ALU]
        best, low = None, math.inf
        for m in muls[:8]:
            for a in alus[:8]:
                if self.key[m] + self.key[a] < low and self.fits(m, a):
                    best, low = [m, a], self.key[m] + self.key[a]
        return best or able[:1]

    def spend(self, js: list[int]) -> dict[int, int]:
        out: dict[int, int] = {}
        for j in js:
            for a in self.g.ops[j].args:
                out[a] = out.get(a, 0) + 1
        return out

    def step(self) -> bool:
        ops = self.g.ops
        near = self.todo[:self.look]
        now = len(self.out)
        js = self.choose(near)
        comp: list[tuple] = []
        spent: dict[int, int] = {}
        taken: set[int] = set()
        made: list[tuple[int, int]] = []
        for pick in ([js, js[:1], js[1:]] if len(js) == 2 else [js]):
            spent, taken, made = self.spend(pick), set(), []
            for j in pick:
                r = self.dest(j, spent, taken)
                if r is None:
                    break
                taken.add(r)
                made.append((j, r))
            if len(made) == len(pick):
                js = pick
                break
        else:
            js, spent, taken, made = [], {}, set(), []
        two = len(js) == 2
        if js and ops[js[0]].kind == "le":
            return self.select(js[0], made[0][1], spent)
        for j, r in made:
            comp.append(self.words(j, r, two))
        rides = not comp or ops[js[0]].kind not in SHIFT
        move, moved = self.move(near, spent, taken, bool(comp)) if rides else (None, None)
        if not comp and move is None:
            return False
        for v, n in spent.items():
            self.left[v] -= n
        for j, r in made:
            self.finish(j)
            self.put(j, r, now + 1)
        if moved:
            self.put(moved[0], moved[1], now + 1)
        self.out.append(Instr(tuple(comp), move))
        return True

    def dest(self, j: int, spent: dict[int, int], taken: set[int]) -> int | None:
        o = self.g.ops[j]
        if o.kind != "le":
            return self.place(j, spent, taken)
        old = o.args[3]                                # (in its place)
        return self.at[old] if self.left[old] == o.args.count(old) else None      # (no one else wants it)

    def select(self, j: int, r: int, spent: dict[int, int]) -> bool:
        x, y, then, _other = (self.at[a] for a in self.g.ops[j].args)
        self.out.append(Instr((("comp", x, y),), None))
        self.out.append(Instr((("ifle", r, then),), None))
        for v, n in spent.items():
            self.left[v] -= n
        self.finish(j)
        self.put(j, r, len(self.out))
        return True

    def finish(self, j: int) -> None:
        self.done[j] = True
        self.todo.remove(j)

    def words(self, j: int, r: int, two: bool) -> tuple:
        o = self.g.ops[j]
        rs = [self.at[a] for a in o.args]
        if two and (o.kind == "mul" and rs[0] in MID or o.kind == "add" and rs[0] in TOP) or \
                o.kind == "iadd" and rs[0] < 8:
            rs = rs[::-1]
        return (o.kind, r, *rs, *((o.ref,) if o.kind in SHIFT else ()))

    def move(self, near: list[int], spent: dict[int, int], taken: set[int], comp: bool) -> tuple[tuple | None, tuple | None]:
        ops = self.g.ops
        wants: list[tuple[float, str, int]] = []
        seen: set[int] = set()
        for j in near:
            o = ops[j]
            if o.kind == "st":
                if self.ready(j, taken) and not (comp and o.ref[0] > 3):
                    wants.append((self.key[j] - self.eager, "st", j))
                    continue
            for v in ((j,) if o.kind == "ld" else o.args):
                if v in self.at or v in seen or v in taken:
                    continue
                q = ops[v]
                if q.kind in ("k", "imm") or v in self.kept or q.kind == "ld" and (self.done[v] or v == j):
                    if q.kind == "ld" and not self.done[v] and not all(self.done[b] for b in self.g.after.get(v, ())):
                        continue
                    if comp and (q.kind == "imm" or (self.kept.get(v) or q.ref)[0] > 3):
                        continue
                    seen.add(v)
                    wants.append((self.key[j], "ld", v))
        for v in [v for v in self.kept if not self.left[v]]:
            self.spare.append(self.kept.pop(v))         # (its place again)
        idle = sum(v is None or self.left[v] <= spent.get(v, 0) for r, v in enumerate(self.reg) if r not in taken)
        if idle < self.room and self.spare:
            old = [v for v in self.reg if v is not None and not self.again(v) and self.left[v] > spent.get(v, 0) and self.when[v] <= len(self.out)]
            if old:
                far = max(old, key=self.next_use)
                wants.append((self.key[near[0]] - 3.0 if idle == 0 else self.next_use(near[0]), "aside", far))
        for need, kind, v in sorted(wants):
            if kind == "st":
                s = ops[v].args[0]
                o = ops[v]
                spent[s] = spent.get(s, 0) + 1
                self.finish(v)
                self.lost.update(self.g.after.get(v, ()))
                return ("st", self.at[s], *o.ref), None
            if kind == "aside":
                ref = self.spare.pop(0)
                self.kept[v] = ref
                return ("st", self.at[v], *ref), None
            r = self.place(v, spent, taken, need)
            if r is None:
                continue
            o = ops[v]
            if o.kind == "ld" and not self.done[v]:
                self.finish(v)
            if o.kind == "imm":
                return ("imm", r, o.ref), (v, r)
            return ("ld", r, *(self.kept.get(v) or o.ref)), (v, r)
        return None, None

    def run(self) -> tuple[Instr, ...] | None:
        while self.todo:
            if len(self.out) >= self.limit or not self.step():
                return None
        return tuple(self.out)


def replay(g: Graph, code: tuple[Instr, ...]) -> None:
    """CODE, read as formulas, stores what G stores, and every load is ordered as G orders it"""
    form: dict[int, Any] = {}
    names: dict[Any, int] = {}

    def name(*x: Any) -> int:
        return names.setdefault(x, len(names))
    age: dict[Ref, int] = {}
    want: dict[Ref, list[int]] = {}
    for j, o in enumerate(g.ops):
        a = [form[v] for v in o.args]
        if o.kind in ("k", "ld"):
            form[j] = name("m", o.ref, 0) if age.get(o.ref, 0) == 0 else want[o.ref][-1]
        elif o.kind == "imm":
            form[j] = name("imm", o.ref)
        elif o.kind == "st":
            age[o.ref] = age.get(o.ref, 0) + 1
            want.setdefault(o.ref, []).append(a[0])
        else:
            form[j] = name(o.kind, *(sorted(a) if o.kind in SWAP else a), o.ref if o.kind in SHIFT else None)
    reg: dict[int, int] = {}
    mem: dict[Ref, int] = {}
    got: dict[Ref, list[int]] = {}
    flags: tuple | None = None
    for c, m in code:
        new: dict[int, int] = {}
        test, flags = flags, None
        for op in c:
            if op[0] == "comp":
                flags = (reg[op[1]], reg[op[2]])
                continue
            if op[0] == "ifle":
                assert test
                new[op[1]] = name("le", *test, reg[op[2]], reg[op[1]], None)
                continue
            shift = op[0] in SHIFT
            a = [reg[r] for r in (op[2:3] if shift else op[2:])]
            assert op[1] not in new
            new[op[1]] = name(op[0], *(sorted(a) if op[0] in SWAP else a), op[3] if shift else None)
        if m:
            if m[0] == "st":
                mem[m[2], m[3]] = reg[m[1]]
                got.setdefault((m[2], m[3]), []).append(reg[m[1]])
            else:
                assert m[1] not in new
                new[m[1]] = name("imm", m[2]) if m[0] == "imm" else mem.get((m[2], m[3]), name("m", (m[2], m[3]), 0))
        reg |= new
    for ref in want:
        assert got.get(ref) == want[ref], f"{ref}: another word is stored"
    assert not set(got) - set(want) - set(g.spill), "a store nobody asked for"


def schedule(g: Graph, seed: int, limit: int = 4000) -> tuple[Instr, ...]:
    code = _Try(g, seed, limit).run()
    assert code is not None, f"seed {seed} finds no schedule"
    replay(g, code)
    return code


def search(g: Graph, seeds: range, going: Callable[[], bool] = lambda: True) -> tuple[int, int] | None:
    """(instructions, seed) of the shortest"""
    best: tuple[int, int] | None = None
    for s in seeds:
        if not going():
            break
        code = _Try(g, s, best[0] if best else 4000).run()
        if code is not None and (best is None or len(code) < best[0]):
            replay(g, code)
            best = len(code), s
    return best


# -- the code ---------------------------------------------------------------------------------------------------------
_INFIX = {"add": "+", "sub": "-", "mul": "*"}
_INT = {"iadd": "+", "isub": "-", "xor": "XOR", "and": "AND", "or": "OR"}


def _nan(x: float) -> bool:
    return x != x


@functools.lru_cache(maxsize=None)
def _text(ins: Instr) -> str:
    parts = []
    for c in ins.comp:
        kind, d = c[0], c[1]
        if kind in _INFIX:
            parts.append(f"F{d} = F{c[2]} {_INFIX[kind]} F{c[3]}")
        elif kind in ("min", "max"):
            parts.append(f"F{d} = {kind.upper()}(F{c[2]}, F{c[3]})")
        elif kind == "abs":
            parts.append(f"F{d} = ABS F{c[2]}")
        elif kind in _INT:
            parts.append(f"R{d} = R{c[2]} {_INT[kind]} R{c[3]}")
        elif kind in SHIFT:
            parts.append(f"R{d} = LSHIFT R{c[2]} BY {c[3]}")
        elif kind == "fby":
            parts.append(f"F{d} = FLOAT R{c[2]} BY R{c[3]}")
        elif kind == "trunc":
            parts.append(f"R{d} = TRUNC F{c[2]}")
        elif kind == "comp":
            parts.append(f"COMP(F{c[1]}, F{c[2]})")
        else:
            assert kind == "ifle", kind
            parts.append(f"IF LE F{d} = PASS F{c[2]}")
    m = ins.move
    if m and m[0] == "st":
        parts.append(f"DM({m[3]}, I{m[2]}) = {'F' if ins.comp else 'R'}{m[1]}")
    elif m and m[0] == "ld":
        parts.append(f"{'F' if ins.comp else 'R'}{m[1]} = DM({m[3]}, I{m[2]})")
    return ", ".join(parts) + ";"


def _value(p: Any, c: tuple) -> int:
    r, kind = p.r, c[0]
    if kind in ("add", "sub", "mul", "min", "max"):
        x, y = flt(r[c[2]]), flt(r[c[3]])
        if _nan(x) or _nan(y):
            return 0xFFFFFFFF
        return bits(f32(x + y if kind == "add" else x - y if kind == "sub" else x * y if kind == "mul" else
                        min(x, y) if kind == "min" else max(x, y)))
    a = r[c[2]]
    if kind == "abs":
        return 0xFFFFFFFF if _nan(flt(a)) else a & 0x7FFFFFFF
    if kind == "shl":
        return (a << c[3]) & 0xFFFFFFFF
    if kind == "shr":
        return a >> -c[3]
    if kind == "trunc":
        x = flt(a)
        v = int(math.trunc(x)) if math.isfinite(x) else 0
        return max(-(1 << 31), min((1 << 31) - 1, v)) & 0xFFFFFFFF
    b = r[c[3]]
    if kind == "fby":
        return bits(f32(float(s32(a)) * 2.0 ** s32(b)))
    return {"iadd": a + b, "isub": a - b, "xor": a ^ b, "and": a & b, "or": a | b}[kind] & 0xFFFFFFFF


def emit(p: Any, code: tuple[Instr, ...]) -> None:
    """CODE on the Prog P (dnfw.rift.genie's), both ways"""
    test = False
    for ins in code:
        m = ins.move
        if m and m[0] == "imm":
            p.iconst(m[1], m[2])
            continue
        p.e(_text(ins))
        if not p.run:
            continue
        new = []
        for c in ins.comp:
            if c[0] == "comp":
                test = flt(p.r[c[1]]) <= flt(p.r[c[2]])
            elif c[0] == "ifle":
                if test:
                    new.append((c[1], p.r[c[2]]))
            else:
                new.append((c[1], _value(p, c)))
        if m and m[0] == "ld":
            new.append((m[1], p.mem.get(p.i[m[2]] + 4 * m[3])))
        elif m:
            p.mem.put(p.i[m[2]] + 4 * m[3], p.r[m[1]])
        for d, v in new:
            p.r[d] = v
