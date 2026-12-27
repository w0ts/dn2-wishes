# SPDX-License-Identifier: AGPL-3.0-or-later
"""A block's operations put into instructions: up to a multiply, an ALU operation and a move of memory in each (the core's
multifunction forms, as dnfw.perc.dsl's par). Every value gets its register again on the way: a multiply beside an ALU operation
takes F0..F3 and F4..F7, the ALU F8..F11 and F12..F15. A search: many orders drawn at random, the shortest kept (the same seed:
the same text)."""
from __future__ import annotations

import dataclasses
import random
from typing import Any

from . import flow as F
from .text import Mem, Op

RIDES = (0, 1, 2, 3)                              # the index registers a move beside a compute goes through (perc.dsl PAR_I)
PAIRED = {"fadd", "fsub", "fmin", "fmax", "float"}  # the ALU operations seen beside a multiply
SWAPS = {"fadd", "fmul", "iadd", "iand", "ior", "ssi", "ssf"}
MULS = {"fmul", "ssi", "ssf"}
ALONE = {"const", "iconst", "shift", "toi", "fromi", "clock"}
SHIFTS = {"lshift", "ashift"}
SHORT = {"fadd", "fsub", "fmul", "iadd", "isub", "iand", "ior"}   # Fn = Fn op Fm in 2 bytes, into any other register in 4
LOW, HIGH = set(range(4)), set(range(4, 8))
LEFT, RIGHT = set(range(8, 12)), set(range(12, 16))
UPPER = LEFT | RIGHT
BARE = {"iinc", "idec"}                           # never beside a move: the low 32 bits of `R7 = R7 - 1, R1 = DM(I2, M6)` read as
                                                  # one of the unit's own addresses at FASCIA's place in the library (reloc.code_relocs)
CLOCK_REG = 8                                     # `R8 = EMUCLK;`: the runner's guard cases feed the clock there


@dataclasses.dataclass
class Node:
    op: Op
    kind: str                                      # mul | alu | mem | shift | alone | sel | test
    src: tuple[int, ...] = ()
    base: int | None = None                        # the index register's value
    out: int | None = None
    moved: int | None = None                       # the index register's value after a post-modify
    before: set[int] = dataclasses.field(default_factory=set)
    after: set[int] = dataclasses.field(default_factory=set)
    height: int = 0


@dataclasses.dataclass
class Val:
    index: bool                                    # an index register's
    reg: int | None                                # where it comes in (None: made here)
    node: int | None = None
    users: list[int] = dataclasses.field(default_factory=list)
    homes: list[int] = dataclasses.field(default_factory=list)
    stays: bool = False                            # in its register at the end too
    end: int | None = None                         # an index register's: where it, or what it is moved on to, must end


class Graph:
    """the block's values and what must come before what"""

    def __init__(self, b: F.Block, live_out: frozenset, an: F.Analysis | None, fuse: bool):
        self.b = b
        self.nodes: list[Node] = []
        self.vals: list[Val] = []
        env: dict[Any, int] = {}
        first: dict[Any, int] = {}

        def val(x: Any) -> int:
            if x not in env:
                env[x] = first[x] = self._val(isinstance(x, tuple), x[1] if isinstance(x, tuple) else x)
            return env[x]
        st = an.start(b.name) if an else None
        moves: list[tuple[int, int, bool]] = []    # (node, address, a store)
        last_alu: list[int] = []
        for k, o in enumerate(b.ops):
            at = an.address(st, o.mem) if an and st and o.mem else None
            if an and st:
                an.step(st, o, b.name, k)
            if o.op in ("ipass", "fpass"):
                env[o.d] = val(o.s[0])
                continue
            node = Node(o, self.kind(o), tuple(val(x) for x in o.s))
            i = len(self.nodes)
            self.nodes.append(node)
            for v in node.src:
                self._use(v, i)
            if o.mem and o.mem.reg is not None:
                node.base = val(("I", o.mem.reg))
                if o.mem.post and o.mem.k:         # (the other readers of the old address come first)
                    for u in self.vals[node.base].users:
                        self._order(u, i)
                    node.moved = self._val(True, None, i)
                    self._use(node.base, i)
                    env[("I", o.mem.reg)] = node.moved
                else:
                    self._use(node.base, i)
            if o.mem:
                assert at is not None and an is not None
                for j, a, store in moves:
                    if (store or o.op == "st") and an.alias(at, a):
                        self._order(j, i)
                moves.append((i, at, o.op == "st"))
            if o.d is not None:
                node.out = env[o.d] = self._val(isinstance(o.d, tuple), None, i)
            if node.kind in ("alu", "sel"):
                last_alu.append(i)
        self.clock = any(o.op == "clock" for o in b.ops)
        self.fused: int | None = None
        if b.test is not None:
            t = b.test
            srcs = tuple(val(x) for x in t.s)
            d = self.vals[srcs[0]].node
            if fuse and t.op == "ipass" and d is not None and self._flags(self.nodes[d].op, b.cond):
                self.fused = d
                for j in last_alu:
                    self._order(j, d)
                ok = self._acyclic()
                if not ok:
                    raise ValueError("no fuse")
            else:
                i = len(self.nodes)
                self.nodes.append(Node(t, "test", srcs))
                for v in srcs:
                    self._use(v, i)
                for j in last_alu:
                    self._order(j, i)
        if b.count_reg is not None:
            self.vals[val(b.count_reg)].stays = True   # (read by the loop's own setup, before the block)
        for x in sorted(live_out, key=repr):       # (a set's own order changes from run to run)
            if isinstance(x, tuple) and x[0] == "w" or x == F.I12 and x not in env:
                continue
            v = val(x)
            r = x[1] if isinstance(x, tuple) else x
            if first.get(x) == v:
                self.vals[v].stays = True
            else:
                self.vals[v].homes.append(r)
                self.vals[v].end = r
        for n in reversed(self.nodes):             # (made in the order of the block: the last move first)
            if n.moved is not None and n.base is not None and self.vals[n.base].end is None:
                self.vals[n.base].end = self.vals[n.moved].end
        self._heights()

    @staticmethod
    def kind(o: Op) -> str:
        if o.op in ("ld", "st"):
            return "alone" if isinstance(o.d, tuple) or (o.s and isinstance(o.s[0], tuple)) else "mem"
        if o.op == "sel":
            return "sel"
        if o.op in MULS:
            return "mul"
        if o.op in SHIFTS:
            return "shift"
        if o.op in ALONE:
            return "alone"
        assert o.op in F.ALU, o
        return "alu"

    @staticmethod
    def _flags(o: Op, cond: str) -> bool:
        return o.op in F.CLEAR_AV or (o.op in F.FLAGS_I and cond in ("EQ", "NE"))

    def _val(self, index: bool, reg: int | None, node: int | None = None) -> int:
        self.vals.append(Val(index, reg, node))
        return len(self.vals) - 1

    def _use(self, v: int, i: int) -> None:
        if i not in self.vals[v].users:
            self.vals[v].users.append(i)
        d = self.vals[v].node
        if d is not None:
            self._order(d, i)

    def _order(self, a: int, b: int) -> None:
        if a != b:
            self.nodes[b].before.add(a)
            self.nodes[a].after.add(b)

    def _acyclic(self) -> bool:
        left = {i: len(n.before) for i, n in enumerate(self.nodes)}
        todo = [i for i, c in left.items() if not c]
        done = 0
        while todo:
            i = todo.pop()
            done += 1
            for j in self.nodes[i].after:
                left[j] -= 1
                if not left[j]:
                    todo.append(j)
        return done == len(self.nodes)

    def _heights(self) -> None:
        memo: dict[int, int] = {}
        order: list[int] = []
        left = {i: len(n.after) for i, n in enumerate(self.nodes)}
        todo = [i for i, c in left.items() if not c]
        while todo:
            i = todo.pop()
            order.append(i)
            for j in self.nodes[i].before:
                left[j] -= 1
                if not left[j]:
                    todo.append(j)
        for i in order:
            memo[i] = 1 + max((memo[j] for j in self.nodes[i].after), default=0)
            self.nodes[i].height = memo[i]


class Fail(Exception):
    pass


class Try:
    """one order of the graph's nodes, drawn with RND"""

    def __init__(self, g: Graph, rnd: random.Random, base: tuple[int, int] | None, best: int, taken: set[int]):
        """BASE: (the index register that stands at the named words, its address); BEST: give up at this length;
        TAKEN: registers nobody here may use (a loop's own: none)"""
        self.g, self.rnd, self.base = g, rnd, base
        self.best = best
        self.where: dict[int, int] = {}            # value -> its register
        self.r: list[int | None] = [None] * 16     # register -> the value in it
        self.i: list[int | None] = [None] * 16
        self.taken = taken
        self.lines: list[list[Op]] = []
        self.left = [len(v.users) for v in g.vals]
        self.pending: list[tuple[int, int]] = []   # (register, the value it must end with)
        for v, x in enumerate(g.vals):
            if x.reg is not None:
                (self.i if x.index else self.r)[x.reg] = v
                self.where[v] = x.reg
            if x.stays:
                self.left[v] += 1 << 20
            for h in x.homes:
                self.left[v] += 1
                self.pending.append((h, v))
        if base is not None:
            self.i[base[0]] = -1
        self.a = rnd.choice((1.0, 1.0, 0.5, 0.2, 0.0))
        self.c = rnd.choice((0.0, 0.05, 0.3, 1.0))
        self.noise = rnd.choice((0.0, 0.5, 1.5, 4.0))
        self.tight = rnd.choice((1, 2, 3, 5))
        self.window = rnd.choice((3, 6, 12, 24, 48, 1 << 20))   # how far ahead of the first node left one may be taken
        self.near = rnd.choice((0.0, 0.5, 1.5))
        self.made: dict[int, int] = {}             # value -> the line that made it

    # -- registers --------------------------------------------------------------------------------------------------------
    def _drop(self, v: int) -> None:
        self.left[v] -= 1
        if self.left[v] == 0:
            x = self.g.vals[v]
            bank = self.i if x.index else self.r
            if bank[self.where[v]] == v:
                bank[self.where[v]] = None

    def _wish(self, v: int) -> list[float]:
        score = [0.0] * 16
        g = self.g
        for u in g.vals[v].users:
            n = g.nodes[u]
            if n.kind == "mul" and n.op.op == "fmul" and n.src[0] != n.src[1]:
                o = n.src[1] if n.src[0] == v else n.src[0]
                p = self.where.get(o)
                for s in (HIGH if p is not None and p < 4 else LOW if p is not None and p < 8 else () if p is not None else LOW | HIGH):
                    score[s] += 1
            elif n.op.op in PAIRED and n.src[0] != n.src[1]:
                if n.op.op == "fadd":
                    o = n.src[1] if n.src[0] == v else n.src[0]
                    p = self.where.get(o)
                    want = RIGHT if p in LEFT else LEFT if p in RIGHT else () if p is not None else UPPER
                else:
                    want = LEFT if n.src[0] == v else RIGHT
                for s in want:
                    score[s] += 1
            elif n.op.op == "iadd":
                o = n.src[1] if n.src[0] == v else n.src[0]
                if self.where.get(o, 0) < 8:
                    for s in UPPER:
                        score[s] += 3
            elif n.kind == "sel" and v in n.src[:2]:
                for s in g.vals[n.out].homes if n.out is not None else ():
                    score[s] += 1.5
        for h, w in self.pending:
            if w != v:
                score[h] -= 1.2
        return score

    def _place(self, v: int, free_from: list[int | None]) -> int:
        """a register for the new value V"""
        x = self.g.vals[v]
        if x.index:
            if x.end is not None:
                if free_from[x.end] is not None or len(x.homes) > 1:
                    raise Fail
                return x.end
            busy = {h for h, w in self.pending if self.g.vals[w].index}
            for i in (*RIDES, 4, 5):
                if free_from[i] is None and i not in busy:
                    return i
            raise Fail
        if x.node is not None and self.g.nodes[x.node].op.op == "clock":
            if free_from[CLOCK_REG] is not None:
                raise Fail
            return CLOCK_REG
        for h in x.homes:
            if free_from[h] is None:
                return h
        score = self._wish(v)
        if self.g.clock:
            score[CLOCK_REG] -= 3.0
        if x.node is not None and self.g.nodes[x.node].op.op in SHORT:   # (into its own first operand: half the bytes)
            src = self.g.nodes[x.node].src
            for v2 in src if self.g.nodes[x.node].op.op in F.COMMUTES else src[:1]:
                if (at2 := self.where.get(v2)) is not None and at2 < 16 and free_from[at2] is None:
                    score[at2] += self.near
        best, at = -99.0, None
        for r in range(16):
            if free_from[r] is None and r not in self.taken:
                s = score[r] + self.rnd.random() * 0.9
                if s > best:
                    best, at = s, r
        if at is None:
            raise Fail
        return at

    # -- a line -----------------------------------------------------------------------------------------------------------
    def _mem(self, n: Node) -> tuple[Mem, bool]:
        """(the move's address as written, may it stand beside a compute)"""
        m = n.op.mem
        assert m is not None
        if m.reg is None:
            if self.base is None:
                return m, False
            k = (m.k - self.base[1]) // 4
            if -(1 << 12) <= k < 1 << 12:
                return Mem(self.base[0], k), self.base[0] in RIDES and -32 <= k < 32
            return m, False
        assert n.base is not None
        i = self.where[n.base]
        return Mem(i, m.k, m.post), i in RIDES and (m.post or -32 <= m.k < 32)

    def _sides(self, n: Node, dual: bool) -> tuple[int, ...] | None:
        """the source registers in their order, or None when this instruction cannot take them"""
        s = tuple(self.where[v] for v in n.src)
        o = n.op.op
        ways = [s, s[::-1]] if len(s) == 2 and o in SWAPS else [s]
        for w in ways:
            if o == "iadd" and w[0] < 8:
                continue
            if dual and n.kind == "mul" and not (o == "fmul" and w[0] in LOW and w[1] in HIGH):
                continue
            if dual and n.kind == "alu" and not (o in PAIRED and w[0] in LEFT and w[1] in RIGHT):
                continue
            return w
        return None

    def run(self) -> list[list[Op]]:
        g = self.g
        waits = [len(n.before) for n in g.nodes]
        ready = [i for i, c in enumerate(waits) if not c]
        done = 0
        todo = len(g.nodes)
        self.jit = [self.rnd.random() * self.noise for _ in g.nodes]
        while done < todo or self.pending:
            if len(self.lines) + 1 >= self.best:
                raise Fail
            picked = self._line(ready)
            if not picked:
                if not self._shuffle(ready):
                    raise Fail
                continue
            for i in picked:
                if i < 0:
                    continue
                done += 1
                ready.remove(i)
                for j in g.nodes[i].after:
                    waits[j] -= 1
                    if not waits[j]:
                        ready.append(j)
        return self.lines

    def _rank(self, i: int, free: int) -> float:
        n = self.g.nodes[i]
        s = self.a * n.height - self.c * i + self.jit[i]
        ends = sum(1 for v in {*n.src} if self.left[v] == 1 and not self.g.vals[v].index)
        makes = 1 if n.out is not None and not self.g.vals[n.out].index else 0
        if free <= self.tight:
            s += 20 * (ends - makes)
        if n.op.op == "const" and self.a:
            s -= 1.0
        for v in n.src:                            # (made by the line before: the core may wait for it)
            if self.made.get(v) == len(self.lines) - 1:
                s -= 0.3
        return s

    def _line(self, ready: list[int]) -> list[int]:
        free = sum(1 for r in range(16) if self.r[r] is None)
        far = min(ready, default=0) + self.window
        order = sorted((i for i in ready if i <= far), key=lambda i: -self._rank(i, free))
        for lead in order:
            got = self._with(lead, order)
            if got:
                return got
        return self._home()

    def _home(self) -> list[int]:
        """a value brought to the register it must end in; -1: a line without a node"""
        if self.tested:
            raise Fail
        for k, (h, v) in enumerate(self.pending):
            if v in self.where and self.where[v] != h and not self.g.vals[v].index and self.r[h] is None and self._made(v):
                self.lines.append([Op("ipass", h, (self.where[v],))])
                old = self.where[v]
                self.pending.pop(k)
                if self.r[old] == v:
                    self.r[old] = None
                self.r[h] = v
                self.where[v] = h
                self.left[v] += 1 << 20
                return [-1]
        return []

    def _made(self, v: int) -> bool:
        return v in self.where

    def _shuffle(self, ready: list[int]) -> bool:
        """nothing fits: the operand of an integer add up to R8..R15, or a value out of another's last register"""
        free = [r for r in range(16) if self.r[r] is None and r not in self.taken]
        if not free:
            return False
        for i in ready:
            n = self.g.nodes[i]
            if n.op.op == "iadd" and all(self.where[v] < 8 for v in n.src):
                up = [r for r in free if r >= 8]
                if up:
                    self._shift(min(n.src, key=lambda v: self.left[v]), up[0])
                    return True
        for h, v in self.pending:
            w = self.r[h]
            if w is not None and w != v and w >= 0 and (self.g.vals[w].stays is False):
                self._shift(w, free[0])
                return True
        return False

    def _shift(self, v: int, to: int) -> None:
        if self.tested:
            raise Fail
        self.lines.append([Op("ipass", to, (self.where[v],))])
        if self.left[v] < 1 << 20:                 # (one that must end where it stands stays there too)
            self.r[self.where[v]] = None
        self.where[v] = to
        self.r[to] = v

    tested = False

    def _with(self, lead: int, order: list[int]) -> list[int]:
        """LEAD and what fits beside it, carried out -> the nodes ([]: it does not fit now)"""
        g = self.g
        n = g.nodes[lead]
        if n.kind == "sel":
            return self._sel(lead, order)
        if n.kind == "test" and any(True for h, v in self.pending if not g.vals[v].index and self.where.get(v) != h):
            return []
        picks = {n.kind: lead}
        room = sum(1 for r in self.r if r is None) - self.tight + 1
        if n.kind != "mem" and self._sides(n, False) is None:
            return []
        if n.kind != "alone":
            rides = n.kind != "mem" or self._mem(n)[1]
            if n.op.op in BARE:
                rides, picks["mem"] = False, lead
            for i in order:
                if i == lead or not rides and "mem" in picks:
                    continue
                m = g.nodes[i]
                if m.op.op in BARE or m.kind in picks or m.kind in ("alone", "sel") or m.out is not None and room <= 0:
                    continue
                if m.kind == "test" and any(True for h, v in self.pending if not g.vals[v].index and self.where.get(v) != h):
                    continue
                if m.kind == "mem":
                    if self._mem(m)[1] and self._fits([*picks.values(), i]):
                        picks["mem"] = i
                    continue
                others = [k for k in picks if k != "mem"]
                if not others:
                    if self._sides(m, False) is not None and self._fits([*picks.values(), i]):
                        picks[m.kind] = i
                    continue
                if {m.kind, *others} == {"mul", "alu"} and self._sides(m, True) is not None \
                        and self._sides(g.nodes[picks[others[0]]], True) is not None and self._fits([*picks.values(), i]):
                    picks[m.kind] = i
        nodes = list(dict.fromkeys(picks.values()))
        if not self._fits(nodes):
            return []
        dual = "mul" in picks and "alu" in picks and len(nodes) > 1
        line = []
        nodes.sort(key=lambda i: ("mul", "alu", "test", "shift", "alone", "mem").index(g.nodes[i].kind))
        for i in nodes:
            m = g.nodes[i]
            if m.kind == "mem" or m.op.mem is not None:
                at, _ = self._mem(m)
                src = tuple(("I", self.where[v]) if g.vals[v].index else self.where[v] for v in m.src)
                line.append(m.op._replace(mem=at, s=src))
            else:
                s = self._sides(m, dual)
                assert s is not None
                line.append(m.op._replace(s=tuple(("I", x) if g.vals[v].index else x for x, v in zip(s, m.src))
                                          if m.op.op == "fromi" else s))
                if m.kind == "test" and m.op.op in ("ipass", "fpass"):
                    line[-1] = line[-1]._replace(d=s[0])
        self._finish(nodes, line)
        return nodes

    def _fits(self, nodes: list[int]) -> bool:
        """are there registers for what they make"""
        g = self.g
        ends: dict[int, int] = {}
        for i in nodes:
            at = g.nodes[i].base
            for v in {*g.nodes[i].src, *([at] if at is not None else [])}:
                ends[v] = ends.get(v, 0) + 1
        free = sum(1 for r in range(16) if self.r[r] is None and r not in self.taken)
        free += sum(1 for v, c in ends.items() if self.left[v] == c and not g.vals[v].index)
        need = 0
        for i in nodes:
            made = g.nodes[i].out
            if made is None:
                continue
            if not g.vals[made].index:
                need += 1
                continue
            end = g.vals[made].end
            gone = {self.where[w] for w, c in ends.items() if self.left[w] == c and g.vals[w].index}
            if end is not None and self.i[end] is not None and end not in gone:
                return False
            if end is None and not any(self.i[k] is None or k in gone for k in range(6)):
                return False
        return need <= free

    def _finish(self, nodes: list[int], line: list[Op]) -> None:
        g = self.g
        for i in nodes:
            n = g.nodes[i]
            for v in {*n.src, *([n.base] if n.base is not None else [])}:
                self._drop(v)
        for at, i in enumerate(nodes):
            n = g.nodes[i]
            if n.moved is not None:
                assert n.base is not None
                r = self.where[n.base]
                if self.i[r] is not None:
                    raise Fail
                self.i[r] = n.moved
                self.where[n.moved] = r
                self._settle(n.moved, r)
            if n.out is not None:
                bank = self.i if g.vals[n.out].index else self.r
                r = self._place(n.out, bank)
                bank[r] = n.out
                self.where[n.out] = r
                line[at] = line[at]._replace(d=("I", r) if g.vals[n.out].index else r)
                self.made[n.out] = len(self.lines)
                self._settle(n.out, r)
        if any(g.nodes[i].kind == "test" or i == g.fused for i in nodes):
            self.tested = True
        self.lines.append(line)

    def _settle(self, v: int, r: int) -> None:
        """V stands in R: if it must end there it stays"""
        if (r, v) in self.pending:
            self.pending.remove((r, v))
            self.left[v] += 1 << 20
        elif self.g.vals[v].index and self.g.vals[v].homes:
            raise Fail
        if self.left[v] == 0:                      # (nobody reads it: an index register moved on for nothing)
            (self.i if self.g.vals[v].index else self.r)[r] = None

    def _sel(self, i: int, order: list[int]) -> list[int]:
        """the test, then the pass under its condition onto whichever of the two values ends here"""
        g = self.g
        n = g.nodes[i]
        old, new, tests = n.src[0], n.src[1], n.src[2:]
        cond = n.op.cond
        assert n.out is not None
        homes = g.vals[n.out].homes

        def ends(v: int) -> bool:
            return self.left[v] == 1 and v not in tests
        ways = [(old, new, cond), (new, old, F.NOT[cond])]
        ways = [w for w in ways if ends(w[0]) and w[0] != w[1]]
        ways.sort(key=lambda w: self.where[w[0]] not in homes)
        test = Op(n.op.target, self.where[tests[0]] if n.op.target in ("ipass", "fpass") else None, tuple(self.where[v] for v in tests))
        if not ways:
            free = [r for r in range(16) if self.r[r] is None and r not in self.taken]
            if not free or old == new:
                return []
            r = next((h for h in homes if h in free), None)
            if r is None:
                sc = self._wish(n.out)
                r = max(free, key=lambda x: sc[x] + self.rnd.random() * 0.5)
            self.lines.append([Op("ipass", r, (self.where[old],))])
            src = self.where[new]
        else:
            r, src, cond = self.where[ways[0][0]], self.where[ways[0][1]], ways[0][2]
        line = [test]
        extra = []
        for j in order:                            # a store or a load beside the test
            m = g.nodes[j]
            if m.kind == "mem" and self._mem(m)[1] and m.out is None:
                at, _ = self._mem(m)
                line.append(m.op._replace(mem=at, s=tuple(self.where[v] for v in m.src)))
                extra.append(j)
                break
        self.lines += [line, [Op("ipass", r, (src,), cond=cond)]]
        for j in [i, *extra]:
            m = g.nodes[j]
            for v in {*m.src, *([m.base] if m.base is not None else [])}:
                self._drop(v)
            if m.moved is not None and m.base is not None:
                q = self.where[m.base]
                if self.i[q] is not None:
                    raise Fail
                self.i[q] = m.moved
                self.where[m.moved] = q
                self._settle(m.moved, q)
        self.r[r] = n.out
        self.where[n.out] = r
        self.made[n.out] = len(self.lines) - 1
        self._settle(n.out, r)
        return [i, *extra]


def stalls(lines: list[list[Op]]) -> int:
    """a guess at where the core waits: a float result read by the next instruction, an index register used within four of its
    load, a word loaded within four of its store. Only to choose between orders of one length"""
    n = 0
    for k, ln in enumerate(lines):
        for o in ln:
            if k and any(p.d in o.s and p.op in ("fadd", "fsub", "fmul", "fmin", "fmax", "float") for p in lines[k - 1] if p.d is not None):
                n += 1
            if o.mem is not None:
                for j in range(max(0, k - 4), k):
                    if any(p.d == ("I", o.mem.reg) for p in lines[j]) and o.mem.reg is not None:
                        n += 4 - (k - j) + 1
                    if o.op == "ld" and any(p.op == "st" and p.mem == o.mem and not p.mem.post for p in lines[j]):
                        n += 1
    return n


def _short(o: Op) -> bool:
    return o.op in SHORT and bool(o.s) and o.d == o.s[0]


def swapped(lines: list[list[Op]]) -> list[list[Op]]:
    """a lone operation whose result goes to its second operand's register: the operands the other way round, when that is short"""
    def turn(o: Op) -> Op:
        ok = o.op in SHORT and o.op in F.COMMUTES and len(o.s) == 2 and o.d == o.s[1] != o.s[0]
        return o._replace(s=o.s[::-1]) if ok and (o.op != "iadd" or o.s[1] >= 8) else o
    return [[turn(ln[0])] if len(ln) == 1 else ln for ln in lines]


def size(lines: list[list[Op]]) -> int:
    """the bytes of the text outside a hardware loop (selas's choice of form, as measured on FASCIA's unit)"""
    def one(ln: list[Op]) -> int:
        o = ln[0]
        if len(ln) > 1 or o.op in ("sel", *SHIFTS) or o.mem and (o.mem.reg is None or not o.mem.post and abs(o.mem.k) > 64):
            return 6
        if o.op == "const":
            return 4 if -0x8000 <= (o.k or 0) < 0x8000 else 6
        return 2 if _short(o) or o.op in ("ipass", "fpass", "fcomp", "icomp") or o.mem and o.mem.post else 4
    return sum(map(one, lines))


def schedule(b: F.Block, live_out: frozenset, an: F.Analysis, base: tuple[int, int] | None, tries: int, seed: str,
             small: bool = False) -> list[list[Op]] | None:
    """the shortest text found for the block (None: no try came to its end); of two as long, SMALL: the one of fewer bytes"""
    rnd = random.Random(seed)
    graphs = []
    for fuse in (True, False) if b.test is not None else (False,):
        try:
            graphs.append(Graph(b, live_out, an, fuse))
        except ValueError:
            continue
    best: list[list[Op]] | None = None
    score = (1 << 20, 0)
    for k in range(tries):
        g = graphs[k % len(graphs)] if k < 2 * len(graphs) else rnd.choice(graphs)
        try:
            lines = swapped(Try(g, rnd, base, score[0] + 1 if best else 1 << 20, set()).run())
        except Fail:
            continue
        s = (len(lines), size(lines) if small else stalls(lines))
        if s < score:
            best, score = lines, s
    return best
