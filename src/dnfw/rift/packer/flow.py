# SPDX-License-Identifier: AGPL-3.0-or-later
"""A unit's text as basic blocks, and what is known at each point: which value every register and every named word holds
(Values), which registers and words are read again later (live).

A value is a number for an expression: two places that hold the same number hold the same bits. A load, or a register whose
content depends on the way control came, is a value of its own that belongs to its block; when control enters the block again,
every place still holding the old one is forgotten.

What memory a pointer reaches is known by its region: the area (or the array space, the coefficients, the named words) its base
address lies in. A pointer that starts in one region is taken to stay in it, as the generators' code does; execute.Audit holds
every access of the original text to that."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterable
from typing import Any

from .text import Label, Mem, Op

M32 = 0xFFFFFFFF
FLAGS_I = {"ipass", "iadd", "isub", "iand", "ior", "ixor", "imin", "imax", "iinc", "idec"}
FLAGS_F = {"fpass", "fadd", "fsub", "fmin", "fmax"}
ALU = FLAGS_I | FLAGS_F | {"fcomp", "icomp", "trunc", "float"}
CLEAR_AV = {"ipass", "iand", "ior", "ixor", "imin", "imax"}
COMMUTES = {"fadd", "fmul", "iadd", "iand", "ior", "ixor", "ssi", "ssf", "imin", "imax"}
PURE = (ALU - {"fcomp", "icomp"}) | {"fmul", "ssi", "ssf", "shift", "lshift", "ashift", "const", "sel"}
NOT = {"EQ": "NE", "NE": "EQ", "LT": "GE", "GE": "LT", "LE": "GT", "GT": "LE"}
I12 = ("I", 12)


@dataclasses.dataclass
class Block:
    """OPS in order (each reads what the ones before wrote); then the way on:
    fall (to NEXT) | jump (to TO) | if (TEST COND: to TO, else NEXT) | call (of TO, back at NEXT) | ret | loop (a hardware
    loop's one block: COUNT times, then NEXT)"""
    name: str
    ops: list[Op]
    kind: str = "fall"
    to: str = ""
    next: str = ""
    cond: str = ""
    test: Op | None = None                         # fcomp / icomp of two registers, or ipass / fpass of one
    count: int | None = None                       # (a loop's: a number, or the register COUNT_REG holds it)
    count_reg: int | None = None

    def succ(self) -> list[str]:
        return {"fall": [self.next], "jump": [self.to], "if": [self.to, self.next], "call": [self.to], "ret": [],
                "loop": [self.name, self.next]}[self.kind]


@dataclasses.dataclass
class Regions:
    """the address windows of a unit: WORDS the named words' [lo, hi) spans (reached only by their own addresses), SPANS
    [(lo, hi, name)] the others. TAKES: the registers the unit is entered with (None: every one that may be read before it is
    written); LEAVES: those its caller reads after its return. Index registers among them keep their numbers there"""
    words: tuple[tuple[int, int], ...]
    spans: tuple[tuple[int, int, str], ...]
    steady: tuple[tuple[int, int], ...]            # stock's and the walk's words: only this unit's own stores change them
    takes: frozenset | None = None
    leaves: frozenset = frozenset()

    def taken(self, x: Any) -> bool:
        return self.takes is None or x in self.takes or x in self.leaves

    def named(self, a: int) -> bool:
        return any(lo <= a < hi for lo, hi in self.words)

    def of(self, a: int) -> str | None:
        if self.named(a):
            return "words"
        return next((n for lo, hi, n in self.spans if lo <= a < hi), None)


def _sequence(line: list[Op]) -> list[Op]:
    """an instruction's operations one after the other: each before the one that writes a register it reads"""
    left, out = list(line), []
    while left:
        for o in left:
            writes = {o.d} | ({("I", o.mem.reg)} if o.mem and o.mem.post else set())
            if not any(p is not o and (writes - {None}) & reads(p) for p in left):
                break
        else:
            raise ValueError(f"an instruction whose operations have no order: {line}")
        left.remove(o)
        out.append(o)
    return out


def reads(o: Op) -> set:
    return {*o.s, *([("I", o.mem.reg)] if o.mem and o.mem.reg is not None else [])}


def writes(o: Op) -> set:
    return {x for x in (o.d, ("I", o.mem.reg) if o.mem and o.mem.post and o.mem.k else None) if x is not None}


def blocks(items: list) -> dict[str, Block]:
    """the unit's items (text.parse) -> its blocks by name, in order"""
    out: dict[str, Block] = {}
    cur: Block | None = None
    after: Block | None = None                     # the block that falls into the next one
    back = ""
    n = 0

    def begin(name: str) -> Block:
        nonlocal cur, after
        b = Block(name, [])
        if after is not None:
            after.next = name
            after = None
        elif cur is not None:
            cur.next = name
        out[name] = cur = b
        return b
    for it in items:
        if isinstance(it, Label):
            begin(it.name)
            continue
        if cur is None:
            n += 1
            begin(f"b_{n}")
        assert cur is not None
        o = it[0]
        if o.op == "ret_addr":
            back = o.target
        elif o.op == "jump" and not o.cond:
            cur.kind, cur.to = ("call" if back else "jump"), o.target
            cur.next, back = back, ""
            cur = None
        elif o.op == "jump":
            cur.kind, cur.to, cur.cond = "if", o.target, o.cond
            _take_test(cur)
            after, cur = cur, None
        elif o.op == "ret":
            cur.kind, cur = "ret", None
        else:
            assert not back, "an operation between a return address and its jump"
            cur.ops += _sequence(it)
    return out


def _take_test(b: Block) -> None:
    """the conditional jump's flags as a test of its own: a compare, or a value against 0"""
    k = max(i for i, o in enumerate(b.ops) if o.op in ALU)
    o = b.ops[k]
    if o.op in ("fcomp", "icomp"):
        assert not any(writes(p) & set(o.s) for p in b.ops[k + 1:])
        b.test = b.ops.pop(k)
        return
    assert (o.op in FLAGS_I and (o.op in CLEAR_AV or b.cond in ("EQ", "NE"))) or o.op == "fpass", f"{b.name}: flags of {o.op}"
    assert not any(o.d in writes(p) for p in b.ops[k + 1:]), b.name
    b.test = Op("fpass" if o.op == "fpass" else "ipass", None, (o.d,))
    if o.op in ("ipass", "fpass") and o.d == o.s[0]:
        b.ops.pop(k)


def test_reads(b: Block) -> set:
    return set(b.test.s) if b.test else ({b.count_reg} if b.count_reg is not None else set())


def callees(bs: dict[str, Block]) -> dict[str, list[str]]:
    """routine entry -> its blocks (reached without following calls)"""
    entries = {b.to for b in bs.values() if b.kind == "call"}
    out = {}
    for e in entries:
        seen, todo = [], [e]
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.append(n)
            b = bs[n]
            todo += [b.next] if b.kind == "call" else b.succ()
        out[e] = seen
    return out


def effects(bs: dict[str, Block], rg: Regions) -> dict[str, tuple[set, set]]:
    """routine -> (the registers it or its callees may write, the regions or named words they may store to)"""
    body = callees(bs)
    out: dict[str, tuple[set, set]] = {e: ({I12}, set()) for e in body}
    changed = True
    while changed:
        changed = False
        for e, names in body.items():
            regs, mem = set(out[e][0]), set(out[e][1])
            for n in names:
                b = bs[n]
                for o in b.ops:
                    regs |= writes(o)
                    if o.op == "st" and o.mem:
                        mem.add(("w", o.mem.k) if o.mem.reg is None and rg.named(o.mem.k) else ("any",))
                if b.kind == "call":
                    regs |= out[b.to][0]
                    mem |= out[b.to][1]
            if (regs, mem) != out[e]:
                out[e], changed = (regs, mem), True
    return out


class Values:
    """the values' numbers. Vn = a base expression + a number (addresses keep their distance)"""

    def __init__(self, rg: Regions):
        self.rg = rg
        self.ids: dict[tuple, int] = {}
        self.what: list[tuple] = []
        self.owner: list[frozenset] = []
        self.region: list[str | None] = []

    def make(self, key: tuple, owner: Iterable[str] = (), region: str | None = None) -> int:
        k = self.ids.get(key)
        if k is None:
            k = self.ids[key] = len(self.what)
            self.what.append(key)
            self.owner.append(frozenset(owner))
            self.region.append(region)
        return k

    def const(self, c: int) -> int:
        c &= M32
        return self.make(("const", c), (), self.rg.of(c))

    def split(self, v: int) -> tuple[int | None, int]:
        """v = (base, number)"""
        w = self.what[v]
        if w[0] == "const":
            return None, w[1]
        if w[0] == "sum":
            return w[1], w[2]
        return v, 0

    def add(self, base: int | None, c: int, region: str | None = None) -> int:
        c &= M32
        if base is None:
            return self.const(c)
        if c == 0:
            return base
        at = self.rg.of(c) or region or self.region[base]
        return self.make(("sum", base, c), self.owner[base], at)

    def op(self, name: str, args: tuple[int, ...], k: int | None = None, cond: str = "") -> int:
        ws = [self.what[a] for a in args]
        if name in ("ipass", "fpass"):
            return args[0]
        if name == "isub" and args[0] == args[1]:
            return self.const(0)
        if name == "iadd":
            (b0, c0), (b1, c1) = self.split(args[0]), self.split(args[1])
            if b0 is None or b1 is None:
                both = args[0] if b1 is None else args[1]
                other = args[1] if b1 is None else args[0]
                return self.add(b0 if b1 is None else b1, c0 + c1, self.region[both] or self.region[other])
            lo, hi = sorted((b0, b1))
            base = self.make(("iadd", lo, hi), self.owner[lo] | self.owner[hi], self.region[lo] or self.region[hi])
            return self.add(base, c0 + c1, self.region[args[0]] or self.region[args[1]])
        if name in ("iinc", "idec"):
            b, c = self.split(args[0])
            return self.add(b, c + (1 if name == "iinc" else -1), self.region[args[0]])
        if name == "isub" and ws[1][0] == "const":
            b, c = self.split(args[0])
            return self.add(b, c - ws[1][1], self.region[args[0]])
        if name == "shift" and ws[0][0] == "const":
            assert k is not None
            return self.const(ws[0][1] << k if k >= 0 else ws[0][1] >> -k)
        if name in COMMUTES:
            args = tuple(sorted(args))
        own = frozenset().union(*(self.owner[a] for a in args)) if args else frozenset()
        return self.make((name, *args, k, cond), own)


class State:
    """what the places hold: REG register -> value, MEM an address (a value) -> value. A meeting of two ways keeps what both
    agree on; of a pointer, the region if that agrees"""

    def __init__(self) -> None:
        self.reg: dict[Any, Any] = {}
        self.mem: dict[int, Any] = {}

    def copy(self) -> State:
        s = State()
        s.reg, s.mem = dict(self.reg), dict(self.mem)
        return s


class Analysis:
    """the forward pass over the whole unit: ENTRY[block] the state there"""

    def __init__(self, bs: dict[str, Block], entry: str, rg: Regions):
        self.bs, self.rg, self.v = bs, rg, Values(rg)
        self.fx = effects(bs, rg)
        self.stored = {o.mem.k for b in bs.values() for o in b.ops if o.op == "st" and o.mem and o.mem.reg is None}
        self.entry: dict[str, State] = {entry: State()}
        order = {n: k for k, n in enumerate(bs)}
        todo = {entry}
        rounds = 0
        while todo:
            rounds += 1
            assert rounds < 400 * len(bs), "the values do not settle"
            n = min(todo, key=order.__getitem__)
            todo.discard(n)
            for to, st in self.out(n):
                old = self.entry.get(to)
                new = st if old is None else self.meet(old, st)
                if old is None or new.reg != old.reg or new.mem != old.mem:
                    self.entry[to] = new
                    todo.add(to)

    def _region(self, x: Any) -> str | None:
        return x[1] if isinstance(x, tuple) else self.v.region[x]

    def meet(self, a: State, b: State) -> State:
        s = State()
        for mine, x, y in ((s.reg, a.reg, b.reg), (s.mem, a.mem, b.mem)):
            for k in x.keys() & y.keys():
                if x[k] == y[k]:
                    mine[k] = x[k]
                else:
                    r = self._region(x[k])
                    if r is not None and r == self._region(y[k]):
                        mine[k] = ("unk", r)
        return s

    def start(self, n: str) -> State:
        """the state inside block N before its first operation: its own old values forgotten, every register a value"""
        st, v = self.entry[n].copy(), self.v

        def stale(x: Any) -> bool:
            return not isinstance(x, tuple) and n in v.owner[x]
        st.reg = {k: x for k, x in st.reg.items() if not stale(x)}
        st.mem = {k: x for k, x in st.mem.items() if not stale(x) and n not in v.owner[k]}
        for r in (*range(16), *(("I", i) for i in range(8)), I12):
            x = st.reg.get(r)
            if x is None or isinstance(x, tuple):
                region = x[1] if x else None
                st.reg[r] = v.make(("in", n, r, region), (n,), region)
        return st

    def address(self, st: State, m: Mem) -> int:
        v = self.v
        if m.reg is None:
            return v.const(m.k)
        b, c = v.split(st.reg[("I", m.reg)])
        return v.add(b, c + (0 if m.post else 4 * m.k), v.region[st.reg[("I", m.reg)]])

    def alias(self, a: int, b: int) -> bool:
        """may the words at A and B be one?"""
        v = self.v
        (ba, ca), (bb, cb) = v.split(a), v.split(b)
        if ba == bb:
            return ca == cb
        ra, rb = v.region[a], v.region[b]
        if "words" in (ra, rb):
            return False                           # (a named word is reached by its address only)
        return ra is None or rb is None or ra == rb

    def step(self, st: State, o: Op, n: str, k: int) -> int | None:
        """carry out O (block N's operation K) on ST -> the value it makes (a store's: the one stored)"""
        v = self.v
        val: int | None = None
        if o.op == "ld":
            assert o.mem is not None
            at = self.address(st, o.mem)
            got = st.mem.get(at)
            if got is None or isinstance(got, tuple):
                region = got[1] if got else None
                b, c = v.split(at)
                if b is None and c not in self.stored and any(lo <= c < hi for lo, hi in self.rg.steady):
                    got = v.make(("cell", c))
                else:
                    got = v.make(("ld", n, k, region), (n,), region)
                st.mem[at] = got
            val = got
        elif o.op == "st":
            assert o.mem is not None
            at, val = self.address(st, o.mem), st.reg[o.s[0]]
            for x in [x for x in st.mem if self.alias(at, x)]:
                del st.mem[x]
            st.mem[at] = val
        elif o.op == "clock":
            val = v.make(("clock", n, k), (n,))
        elif o.op in ("const", "iconst"):
            assert o.k is not None
            val = v.const(o.k)
        elif o.op in ("toi", "fromi"):
            val = st.reg[o.s[0]]
        else:
            val = v.op(o.op + o.target, tuple(st.reg[x] for x in o.s), o.k, o.cond)
        if o.mem and o.mem.post and o.mem.k:
            r = ("I", o.mem.reg)
            b, c = v.split(st.reg[r])
            st.reg[r] = v.add(b, c + 4 * o.mem.k, v.region[st.reg[r]])
        if o.d is not None:
            st.reg[o.d] = val
        return val

    def out(self, n: str) -> list[tuple[str, State]]:
        b, st = self.bs[n], self.start(n)
        for k, o in enumerate(b.ops):
            self.step(st, o, n, k)
        if b.kind != "call":
            return [(t, st.copy()) for t in b.succ()]
        into = st.copy()
        regs, mem = self.fx[b.to]
        for r in regs:
            st.reg.pop(r, None)
        if ("any",) in mem:
            st.mem = {a: x for a, x in st.mem.items() if self.v.region[a] == "words"}
        for m in mem:
            if m[0] == "w":
                st.mem.pop(self.v.const(m[1]), None)
        return [(b.to, into), (b.next, st)]


# -- what is read again -----------------------------------------------------------------------------------------------------
class Live:
    """IN[block], OUT[block]: the registers and the named words ("w", address) read later on. LAST: read when the unit is left"""

    def __init__(self, bs: dict[str, Block], rg: Regions, last: Iterable = (), addr: dict | None = None):
        """ADDR (block, k) -> a named word's address for an access through a register (Rewrite makes them)"""
        self.bs, self.rg, self.last, self.addr = bs, rg, frozenset(last) | rg.leaves, addr or {}
        body = callees(bs)
        self.gen = {n: self._block(b) for n, b in bs.items()}
        self.kills = self._must(body)
        self.into: dict[str, frozenset] = {n: frozenset() for n in bs}
        self.out: dict[str, frozenset] = {n: frozenset() for n in bs}
        backs: dict[str, set[str]] = {}            # a return block -> where control goes on
        for n, b in bs.items():
            if b.kind == "call":
                for x in body[b.to]:
                    if bs[x].kind == "ret":
                        backs.setdefault(x, set()).add(b.next)
        self.backs = backs
        changed = True
        while changed:
            changed = False
            for n in reversed(list(bs)):
                b = bs[n]
                if b.kind == "ret":
                    o = frozenset().union(*(self.into[x] for x in backs[n])) if n in backs else self.last
                elif b.kind == "call":
                    o = self.into[b.to] | (self.into[b.next] - self.kills[b.to])
                else:
                    o = frozenset().union(*(self.into[x] for x in b.succ()))
                use, kill = self.gen[n]
                i = use | (o - kill)
                if o != self.out[n] or i != self.into[n]:
                    self.out[n], self.into[n], changed = o, i, True

    def word(self, n: str, k: int, o: Op) -> tuple | None:
        if o.mem is None:
            return None
        a = o.mem.k if o.mem.reg is None else self.addr.get((n, k))
        return ("w", a) if a is not None and self.rg.named(a) else None

    def _block(self, b: Block) -> tuple[frozenset, frozenset]:
        use: set = set()
        kill: set = set()
        for k, o in enumerate(b.ops):
            use |= reads(o) - kill
            w = self.word(b.name, k, o)
            if w and o.op == "ld" and w not in kill:
                use.add(w)
            kill |= writes(o)
            if w and o.op == "st":
                kill.add(w)
        use |= test_reads(b) - kill
        if b.kind == "ret":
            use |= {I12} - kill
        if b.kind == "call":
            kill = kill | {I12}
        return frozenset(use), frozenset(kill)

    def _must(self, body: dict[str, list[str]]) -> dict[str, frozenset]:
        """routine -> the registers and words written on every way through it"""
        every = frozenset({x for b in self.bs.values() for k, o in enumerate(b.ops)
                           for x in (*writes(o), self.word(b.name, k, o) if o.op == "st" else None) if x} | {I12})
        got = {e: every for e in body}
        changed = True
        while changed:
            changed = False
            for e, names in body.items():
                into = {n: every for n in names}
                into[e] = frozenset()
                again = True
                res = every
                while again:
                    again, res = False, every
                    for n in names:
                        b = self.bs[n]
                        have = into[n] | self.gen[n][1]
                        if b.kind == "call":
                            have |= got[b.to]
                        if b.kind == "ret":
                            res &= have
                        for t in [b.next] if b.kind == "call" else b.succ():
                            new = into[t] & have
                            if new != into[t]:
                                into[t], again = new, True
                if res != got[e]:
                    got[e], changed = res, True
        return got
