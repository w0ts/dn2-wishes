# SPDX-License-Identifier: AGPL-3.0-or-later
"""A stage's inner loop from its arithmetic (docs/design/dsp-load/voice-chain.md, section 12).

`Spec`: one sample of a stage, its operations in stock's order (the results must be stock's bit for bit). `search`: the order
and the registers that pack it into the fewest SHARC instructions (one multiply + one add/subtract + one move each, the
operands in their register groups: dnfw.perc.mf); run offline by scripts/voicechain_schedule.py, its results are in
schedules.py. `replay` reads a schedule's text back as formulas and compares them with the spec's: a schedule that does
not compute the spec cannot be used, whatever the search did.

The loop runs in dual-data mode, so every word in memory is a pair (left, right): I2 reads the block, I3 writes it, M4 = 2;
constants and spilled values lie at DM(slot(k), I0). A value: ("x", n) the nth sample read, ("k", name) a constant,
("v", name) what the last sample left, or an operation (op, a, b).
"""

from __future__ import annotations

import random
import re
from collections.abc import Callable
from typing import NamedTuple

Value = tuple
ALU = ("add", "sub", "abs", "clip", "int", "flt", "and", "t0", "rn", "rn4")
ALONE = ("clip", "int", "flt", "and", "t0", "rn", "rn4")     # never beside a multiply
MORE = {"t0": ("t1",), "rn": ("ro",), "rn4": ("ro4", "rm4", "rp4")}      # operations with a line of their own: their other results
# `TABLE Ri -> Ra, Rb`: a = the table's word i, b = the next, each side at its own i: out of dual-data mode and back. I4 = the
# table, I5 = its second word; Ri, M2, M3 are used up
_TABLE = ("BIT CLR MODE1 0x200000;", "M3 = R{i};", "R{b} = S{i};", "M2 = R{b};", "R{a} = DM(M3, I4);", "R{b} = DM(M2, I4);",
          "S{a} = R{b};", "R{b} = DM(M3, I5);", "R{i} = DM(M2, I5);", "S{b} = R{i};", "BIT SET MODE1 0x200000;", "NOP;")
_TABLE_LINE = re.compile(r"TABLE R(\d+) -> R(\d+), R(\d+)$")
# `RING Ri -> Ra, Rb`: each side's Ri into its own delay, then the next word of its two reads from it (a the new, b the old one): out of
# dual-data mode and back. I4, I5 = the left's and the right's next new word; M0, M2 = from it to the old one, M1, M3 = to the place
# written. Inside a hardware loop only: elsewhere selas packs `DM(M0, I4)` into a form that moves the index
_RING = ("BIT CLR MODE1 0x200000;", "NOP;", "DM(M1, I4) = R{i};", "DM(M3, I5) = S{i};", "R{b} = DM(M0, I4);", "S{b} = DM(M2, I5);",
         "R{a} = DM(I4, M6);", "S{a} = DM(I5, M6);", "BIT SET MODE1 0x200000;", "NOP;")
_RING_LINE = re.compile(r"RING R(\d+) -> R(\d+), R(\d+)$")
# `RING4 Ri -> Ra, Rb, Rc, Rd`: the same, and the word before each of the two read again (c the new, d the old one)
_RING4 = ("BIT CLR MODE1 0x200000;", "NOP;", "DM(M1, I4) = R{i};", "DM(M3, I5) = S{i};", "R{b} = DM(M0, I4);", "S{b} = DM(M2, I5);",
          "R{a} = DM(I4, M7);", "S{a} = DM(I5, M7);", "R{d} = DM(M0, I4);", "S{d} = DM(M2, I5);", "R{c} = DM(I4, M4);",
          "S{c} = DM(I5, M4);", "BIT SET MODE1 0x200000;", "NOP;")
_RING4_LINE = re.compile(r"RING4 R(\d+) -> R(\d+), R(\d+), R(\d+), R(\d+)$")


def expand(line: str) -> list[str]:
    """a schedule's line as instructions"""
    for form, text in ((_TABLE_LINE, _TABLE), (_RING_LINE, _RING), (_RING4_LINE, _RING4)):
        if m := form.match(line.rstrip(";")):
            return [t.format(**dict(zip("iabcd", m.groups()))) for t in text]
    return [line]


def length(s: Schedule) -> int:
    """instructions a sample"""
    return sum(len(expand(line)) for line in s.lines)


PARK = "park"


def slot(k: int) -> int:
    """the kth pair of the frame, in words from I0 (a move beside a multiply and an add reaches -32..31)"""
    assert k < 32
    return 2 * k - 32


def reads_first(s: Schedule) -> tuple[str, ...]:
    """the values S's loop reads from the frame before it writes them there: what must lie there when it starts"""
    seen: set[int] = set()
    out: list[str] = []
    for line in s.lines:
        for at in re.findall(r"= DM\((-?\d+), I0\)", line):
            if int(at) not in seen:
                seen.add(int(at))
                out.append(s.slots[(int(at) - slot(0)) // 2])
        seen |= {int(at) for at in re.findall(r"DM\((-?\d+), I0\) =", line)}
    return tuple(out)


class Spec:
    """one iteration: x() reads, out() writes, k() a constant, v() a carried value, to() its next one"""

    def __init__(self, name: str) -> None:
        self.name = name
        self.ops: list[Value] = []
        self.loads: list[Value] = []
        self.stores: list[Value] = []
        self.next: dict[str, Value] = {}
        self.consts: list[str] = []

    def x(self) -> Value:
        self.loads.append(("x", len(self.loads)))
        return self.loads[-1]

    def k(self, name: str) -> Value:
        if name not in self.consts:
            self.consts.append(name)
        return ("k", name)

    def v(self, name: str) -> Value:
        return ("v", name)

    def _op(self, *val) -> Value:
        if val not in self.ops:
            self.ops.append(val)
        return val

    def mul(self, a: Value, b: Value) -> Value:
        return self._op("mul", a, b)

    def add(self, a: Value, b: Value) -> Value:
        return self._op("add", a, b)

    def sub(self, a: Value, b: Value) -> Value:
        return self._op("sub", a, b)

    def abs(self, a: Value) -> Value:
        return self._op("abs", a)

    def clip(self, a: Value, b: Value) -> Value:
        return self._op("clip", a, b)

    def table(self, i: Value) -> tuple[Value, Value]:
        """the table's words at the integer I and after it"""
        return self._op("t0", i), ("t1", i)

    def both(self, a: Value, b: Value) -> Value:
        """the bits set in both"""
        return self._op("and", a, b)

    def ring(self, a: Value) -> tuple[Value, Value]:
        """A into the delay; the next word of its new read and of its old one"""
        return self._op("rn", a), ("ro", a)

    def ring4(self, a: Value) -> tuple[Value, ...]:
        """ring(), and the word before each of the two, read after A was written"""
        return self._op("rn4", a), *((k, a) for k in MORE["rn4"])

    def whole(self, a: Value) -> Value:
        """a cut to a whole number"""
        return self._op("flt", self._op("int", a))

    def split(self, a: Value) -> tuple[Value, Value]:
        """a as an integer (cut) and what is left of it"""
        i = self._op("int", a)
        return i, self.sub(a, self._op("flt", i))

    def out(self, a: Value) -> None:
        self.stores.append(a)

    def to(self, name: str, val: Value) -> None:
        assert name not in self.next
        self.next[name] = val


class Schedule(NamedTuple):
    lines: tuple[str, ...]          # the loop's body
    regs: dict[str, int]            # a constant's or carried value's register at the top of the loop
    slots: tuple[str, ...]          # what lies at DM(slot(k), I0): every constant and carried value, then PARK places the loop uses


def canon(val: Value) -> Value:
    """the same value whatever the order of a commutative operation's operands"""
    if val[0] in ("x", "k", "v"):
        return val
    args = [canon(a) for a in val[1:]]
    return (val[0], *(sorted(args, key=repr) if val[0] in ("add", "mul") else args))


# -- the check -------------------------------------------------------------------------------------------------------

_R = r"[RF](\d+)"
_FORMS = tuple((re.compile(p + "$"), op) for p, op in (
    (rf"{_R} = {_R} \* {_R}", "mul"), (rf"{_R} = {_R} \+ {_R}", "add"), (rf"{_R} = {_R} - {_R}", "sub"),
    (rf"{_R} = ABS {_R}", "abs"), (rf"{_R} = TRUNC {_R}", "int"), (rf"{_R} = FLOAT {_R}", "flt"), (rf"{_R} = CLIP {_R} BY {_R}", "clip"),
    (rf"{_R} = {_R} AND {_R}", "and"), (rf"{_R} = PASS {_R}", "same")))
_LOAD, _STORE = re.compile(rf"{_R} = DM\((.*)\)$"), re.compile(rf"DM\((.*)\) = {_R}$")


def replay(spec: Spec, s: Schedule) -> None:
    """S's text, read as formulas, is SPEC: what it stores, in order, and every carried value where the next sample finds it"""
    regs: dict[int, Value] = {}
    mem: dict[int, Value] = {slot(k): (("v" if n in spec.next else "k"), n) for k, n in enumerate(s.slots) if n != PARK}
    for n, r in s.regs.items():
        assert r not in regs, "two values in one register"
        regs[r] = ("v" if n in spec.next else "k", n)
    at0 = dict(mem)
    reads, wrote, rung = 0, [], 0
    for line in s.lines:
        new: dict[int, Value] = {}
        put: dict[int, Value] = {}
        if m := _TABLE_LINE.match(line.rstrip(";")):
            i, a, b = (int(g) for g in m.groups())
            assert len({i, a, b}) == 3
            regs |= {a: ("t0", regs[i]), b: ("t1", regs[i])}
            del regs[i]
            continue
        if m := _RING_LINE.match(line.rstrip(";")) or _RING4_LINE.match(line.rstrip(";")):
            i, *to = (int(g) for g in m.groups())
            assert len(set(to)) == len(to)
            first = "rn" if len(to) == 2 else "rn4"
            regs |= {r: (k, regs[i]) for r, k in zip(to, (first, *MORE[first]), strict=True)}
            rung += 1
            continue
        for part in re.split(r", (?=[RF]\d+ =|DM\()", line.rstrip(";")):
            if m := _LOAD.match(part):
                if m[2] == "I2, M4":
                    val: Value = ("x", reads)
                    reads += 1
                else:
                    val = mem[int(m[2].split(",")[0])]
                    assert m[2].endswith(", I0")
                dst = int(m[1])
            elif m := _STORE.match(part):
                if m[1] == "I3, M4":
                    wrote.append(regs[int(m[2])])
                else:
                    assert m[1].endswith(", I0")
                    put[int(m[1].split(",")[0])] = regs[int(m[2])]
                continue
            else:
                hit = next(((op, f) for rx, op in _FORMS if (f := rx.match(part))), None)
                assert hit, f"unknown part: {part}"
                op, f = hit
                dst, val = int(f[1]), (op, *(regs[int(g)] for g in f.groups()[1:]))
                val = val[1] if op == "same" else val
            assert dst not in new, f"two results in one register: {line}"
            new[dst] = val
        regs |= new
        mem |= put
    want = [canon(v) for v in spec.stores]
    assert [canon(v) for v in wrote] == want, f"{spec.name}: the schedule stores something else"
    assert reads == len(spec.loads), f"{spec.name}: {reads} samples read"
    assert rung == sum(op[0] in ("rn", "rn4") for op in spec.ops), f"{spec.name}: the delay is written {rung} times"
    for n, val in spec.next.items():
        got = regs.get(s.regs[n]) if n in s.regs else mem[slot(s.slots.index(n))]
        assert got is not None and canon(got) == canon(val), f"{spec.name}: {n} is not carried"
    for n, r in s.regs.items():
        assert n in spec.next or regs[r] == ("k", n), f"{spec.name}: constant {n} lost"
    for a, val in at0.items():
        if val[0] == "k":
            assert mem[a] == val, f"{spec.name}: constant at {a} overwritten"


# -- the search ------------------------------------------------------------------------------------------------------

LOW, MID, HIGH, TOP = (frozenset(range(a, a + 4)) for a in (0, 4, 8, 12))


class _Try:
    """one random greedy schedule"""

    def __init__(self, spec: Spec, rng: random.Random, limit: int, lag: int) -> None:
        self.spec, self.rng, self.limit, self.lag = spec, rng, limit, lag
        carried = list(spec.next)
        self.slots = tuple(spec.consts + carried)
        self.left: dict[Value, int] = {}                # uses still to come
        for op in spec.ops:
            for a in op[1:]:
                self.left[a] = self.left.get(a, 0) + 1
        for v in spec.stores:
            self.left[v] = self.left.get(v, 0) + 1
        self.uses: dict[Value, list[tuple[Value, int]]] = {}
        for op in spec.ops:
            for k, a in enumerate(op[1:]):
                self.uses.setdefault(a, []).append((op, k))
        self.goal: dict[Value, str] = {}
        for n, val in spec.next.items():
            assert val not in self.goal, "one value for two carried ones"
            self.goal[val] = n
        # what stays in a register for the whole loop: how many, which
        keep = rng.randint(0, min(14, len(self.slots)))
        weight = {n: (4 if n in spec.next else 1) * rng.random() + 0.3 * self.left.get(self.leaf(n), 0) for n in self.slots}
        self.home: dict[str, int] = {}
        self.reg: dict[int, Value] = {}
        self.at: dict[Value, int] = {}
        for n in sorted(self.slots, key=lambda n: -weight[n])[:keep]:
            r = self.pick(self.leaf(n), set(range(16)) - set(self.reg))
            self.home[n] = r
            self.reg[r] = self.leaf(n)
            self.at[self.leaf(n)] = r
        self.spilled = [n for n in carried if n not in self.home]
        self.saves = {spec.next[n]: n for n in self.spilled}
        for v in self.saves:
            self.left[v] = self.left.get(v, 0) + 1
        self.mem = {self.leaf(n): slot(self.slots.index(n)) for n in self.slots}      # what can be read again
        self.room = rng.choice((1, 2, 3))
        self.lines: list[str] = []
        self.todo = list(spec.ops)
        self.nx, self.ns = 0, 0
        self.when: dict[Value, int] = {}
        depth: dict[Value, int] = {}

        def height(v: Value) -> int:
            if v not in depth:
                depth[v] = 1 + max((height(op) for op, _k in self.uses.get(v, ())), default=0)
            return depth[v]
        self.rank = {v: height(v) + 1.5 * rng.random() for v in [*spec.ops, *spec.loads, *(self.leaf(n) for n in self.slots)]}

    def leaf(self, n: str) -> Value:
        return ("v" if n in self.spec.next else "k", n)

    def want(self, v: Value) -> dict[int, float]:
        """how good each register is for V: the groups its uses need when they share an instruction"""
        score = dict.fromkeys(range(16), 0.0)
        for op, k in self.uses.get(v, ()):
            if op not in self.todo_set():
                continue
            if op[0] == "mul":
                other = self.at.get(op[2 - k])
                groups = (MID,) if other in LOW else (LOW,) if other in MID else (LOW, MID)
            elif op[0] == "add":
                other = self.at.get(op[2 - k])
                groups = (TOP,) if other in HIGH else (HIGH,) if other in TOP else (HIGH, TOP)
            elif op[0] in ALONE:
                continue
            else:
                groups = (HIGH,) if k == 0 else (TOP,)
            for g in groups:
                for r in g:
                    score[r] += 1
        return score

    def todo_set(self) -> set:
        return set(self.todo) if hasattr(self, "todo") else set(self.spec.ops)

    def pick(self, v: Value, free: set[int]) -> int:
        score = self.want(v)
        return max(sorted(free), key=lambda r: score[r] + 0.6 * self.rng.random())

    def ready(self, v: Value) -> bool:
        return v in self.at and len(self.lines) >= self.when.get(v, 0)

    def dest(self, val: Value, spent: dict[Value, int], taken: set[int]) -> int | None:
        """a register for VAL, written at the end of this instruction (SPENT: the uses this instruction makes)"""
        name = self.goal.get(val)
        if name in self.home:
            r = self.home[name]
            old = self.reg.get(r)
            if r in taken or (old is not None and self.left.get(old, 0) > spent.get(old, 0)):
                return None
            return r
        homes = set(self.home.values())
        free = {r for r in range(16) if r not in taken and r not in homes
                and (r not in self.reg or self.left.get(self.reg[r], 0) <= spent.get(self.reg[r], 0))}
        if free:
            return self.pick(val, free)
        again = [r for r in range(16) if r not in taken and r not in homes and self.reg[r] in self.mem
                 and self.at.get(self.reg[r]) == r and self.reg[r] not in spent and not self.soon(self.reg[r])]
        return min(again, key=lambda r: self.rank[self.reg[r]] + self.rng.random()) if again else None

    def soon(self, v: Value) -> bool:
        """an operation waits for nothing but its turn, and uses V"""
        return any(op in self.todo and all(a in self.at for a in op[1:]) for op, _k in self.uses.get(v, ()))

    def free(self) -> int:
        homes = set(self.home.values())
        return sum(r not in homes and (r not in self.reg or self.left.get(self.reg[r], 0) <= 0) for r in range(16))

    def run(self) -> Schedule | None:
        spec, rng = self.spec, self.rng
        idle = 0
        while self.todo or self.ns < len(spec.stores) or self.saves:
            if len(self.lines) >= self.limit:
                return None
            spent: dict[Value, int] = {}
            taken: set[int] = set()
            parts: list[tuple[str, Value | None, int]] = []
            able = sorted((op for op in self.todo if all(self.ready(a) for a in op[1:])
                           and (op[0] != "t0" or self.left[op[1]] == 1)), key=lambda o: -self.rank[o])
            muls, alus = [o for o in able if o[0] == "mul"], [o for o in able if o[0] in ALU]
            chosen = self.choose(muls, alus)
            if chosen and chosen[0][0] in MORE:
                if self.alone(chosen[0]):
                    continue
                if chosen[0][0] == "t0":
                    return None
                chosen = self.choose(muls, [o for o in alus if o[0] not in MORE])     # its results have no place yet
            for op in chosen:
                for a in op[1:]:
                    spent[a] = spent.get(a, 0) + 1
            done = []
            for op in chosen:
                r = self.dest(op, spent, taken)
                if r is None:
                    if len(chosen) == 2:
                        continue
                    break
                taken.add(r)
                done.append((op, r))
            if len(done) < len(chosen):             # an operation without a place reads nothing either
                spent = {}
                for op, _r in done:
                    for a in op[1:]:
                        spent[a] = spent.get(a, 0) + 1
                if any(self.reg.get(r) is not None and self.left.get(self.reg[r], 0) > spent.get(self.reg[r], 0) for _o, r in done):
                    done, spent, taken = [], {}, set()
            text = [self.text(op, r, len(done) == 2) for op, r in done]
            move = self.move(spent, taken)
            if move:
                parts.append(move)
                text.append(move[0])
            if not text:
                idle += 1
                if idle > 2 or not self.lag:
                    return None
                text = ["NOP"]
            else:
                idle = 0
            now = len(self.lines)
            self.lines.append(", ".join(text) + ";")
            for v, n in spent.items():
                self.left[v] -= n
            for op, r in done:
                self.todo.remove(op)
                self.put(op, r, now + 1 + self.lag)
            for _t, val, r in parts:
                if val is not None:
                    self.put(val, r, now + 1)
        del rng
        if any(n in self.home and self.reg.get(self.home[n]) != v for n, v in spec.next.items()):
            return None
        return Schedule(tuple(self.lines), dict(self.home), self.slots)

    def alone(self, op: Value) -> bool:
        """the table's or the delay's own line and its results (the table uses its index up: it is that one's last use)"""
        i = op[1]
        ri, table = self.at[i], op[0] == "t0"
        taken = {ri} if table else set()
        to: list[tuple[Value, int]] = []
        for val in (op, *((k, i) for k in MORE[op[0]])):
            r = self.dest(val, {i: 1}, taken)
            if r is None:
                return False
            taken = taken | {r}
            to.append((val, r))
        name = {"t0": "TABLE", "rn": "RING", "rn4": "RING4"}[op[0]]
        self.lines.append(f"{name} R{ri} -> {', '.join(f'R{r}' for _v, r in to)};")
        self.left[i] -= 1
        self.todo.remove(op)
        if table:
            del self.reg[ri]
            del self.at[i]
        for val, r in to:
            self.put(val, r, len(self.lines))
        return True

    def put(self, val: Value, r: int, when: int) -> None:
        old = self.reg.get(r)
        if old is not None and self.at.get(old) == r:
            del self.at[old]
        self.reg[r] = val
        self.at[val] = r
        self.when[val] = when

    def choose(self, muls: list[Value], alus: list[Value]) -> list[Value]:
        """a multiply and an ALU operation whose operands lie in their groups, else the most urgent one"""
        best: list[Value] = []
        top = -1.0
        for m in muls[:6]:
            ra, rb = self.at[m[1]], self.at[m[2]]
            if not (ra in LOW and rb in MID or ra in MID and rb in LOW):
                continue
            for a in alus[:8]:
                if a[0] in ALONE:
                    continue
                rs = [self.at[q] for q in a[1:]]
                fits = rs[0] in HIGH if a[0] == "abs" else (rs[0] in HIGH and rs[1] in TOP
                                                            or a[0] == "add" and rs[0] in TOP and rs[1] in HIGH)
                if fits and self.rank[m] + self.rank[a] > top:
                    best, top = [m, a], self.rank[m] + self.rank[a]
        if best:
            return best
        one = sorted([*muls[:1], *alus[:1]], key=lambda o: -self.rank[o])
        return one[:1]

    def text(self, op: Value, r: int, both: bool) -> str:
        kind, rs = op[0], [self.at[a] for a in op[1:]]
        if both and (kind == "mul" and rs[0] in MID or kind == "add" and rs[0] in TOP):
            rs = rs[::-1]
        return {"mul": "F{0} = F{1} * F{2}", "add": "F{0} = F{1} + F{2}", "sub": "F{0} = F{1} - F{2}",
                "abs": "F{0} = ABS F{1}", "clip": "F{0} = CLIP F{1} BY F{2}",
                "int": "R{0} = TRUNC F{1}", "flt": "F{0} = FLOAT R{1}", "and": "R{0} = R{1} AND R{2}"}[kind].format(r, *rs)

    def move(self, spent: dict[Value, int], taken: set[int]) -> tuple[str, Value | None, int] | None:
        """the instruction's one move: a store that is ready, or the most urgent load"""
        spec = self.spec
        wants: list[tuple[float, str, Value]] = []
        if self.ns < len(spec.stores) and self.ready(spec.stores[self.ns]):
            wants.append((4 + 6 * self.rng.random(), "out", spec.stores[self.ns]))
        for v, n in self.saves.items():
            old = self.leaf(n)
            if self.ready(v) and (old in self.at or self.left.get(old, 0) == 0):
                wants.append((4 + 6 * self.rng.random(), "save", v))
        if self.nx < len(spec.loads):
            wants.append((self.rank[spec.loads[self.nx]], "x", spec.loads[self.nx]))
        if self.free() < self.room and len(self.slots) < 24:
            park = [v for v in self.at if v[0] not in ("k", "v", "x") and v not in self.mem and v not in self.goal
                    and self.ready(v) and self.left.get(v, 0) > spent.get(v, 0) and not self.soon(v)]
            if park:
                wants.append((6 + 6 * self.rng.random(), "park", min(park, key=lambda v: self.rank.get(v, 0.0))))
        for v in self.mem:
            if v not in self.at and self.left.get(v, 0) > 0:
                near = min((sum(a not in self.at for a in op[1:]) for op, _k in self.uses[v] if op in self.todo), default=3)
                wants.append((self.rank.get(v, 0.0) - 2.5 * (near - 1), "k", v))
        for _w, kind, v in sorted(wants, key=lambda t: -t[0]):
            if kind == "park":
                self.slots = (*self.slots, PARK)
                self.mem[v] = slot(len(self.slots) - 1)
                return f"DM({self.mem[v]}, I0) = R{self.at[v]}", None, 0
            if kind in ("out", "save"):
                spent[v] = spent.get(v, 0) + 1
                if kind == "out":
                    self.ns += 1
                    return f"DM(I3, M4) = R{self.at[v]}", None, 0
                name = self.saves.pop(v)
                del self.mem[self.leaf(name)]
                return f"DM({slot(self.slots.index(name))}, I0) = R{self.at[v]}", None, 0
            r = self.dest(v, spent, taken)
            if r is None:
                continue
            if kind == "x":
                self.nx += 1
                return f"R{r} = DM(I2, M4)", v, r
            return f"R{r} = DM({self.mem[v]}, I0)", v, r
        return None


def floor(spec: Spec) -> int:
    """no schedule is shorter"""
    muls = sum(op[0] == "mul" for op in spec.ops)
    return max(muls, len(spec.ops) - muls, len(spec.loads) + len(spec.stores))


def search(spec: Spec, seed: int, going: Callable[[], bool], limit: int = 90, lag: int = 0) -> Schedule | None:
    """the shortest of many random tries, while GOING(). LAG: instructions to leave between a result and its use"""
    rng, best = random.Random(seed), None
    while going():
        s = _Try(spec, rng, limit, lag).run()
        if s is not None:
            replay(spec, s)
            best, limit = s, len(s.lines) - 1
            if limit < floor(spec):
                break
    return best
