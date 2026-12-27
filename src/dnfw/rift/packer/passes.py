# SPDX-License-Identifier: AGPL-3.0-or-later
"""The rewrites of a unit's blocks (flow.Block): each leaves every word the unit stores outside its own scratch, and what it
reads, as they were."""
from __future__ import annotations

import collections
import dataclasses
from typing import Any

from . import flow as F
from .flow import callees
from .text import Mem, Op

Blocks = dict[str, F.Block]


def next_of(b: F.Block) -> list[str]:
    """the blocks after B inside its routine (a call's return, not its routine)"""
    return [b.next] if b.kind == "call" else b.succ()


def before(bs: Blocks) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {n: [] for n in bs}
    for n, b in bs.items():
        for t in {*b.succ(), *([b.next] if b.kind == "call" else [])}:
            out[t].append(n)
    return out


# -- the shape -------------------------------------------------------------------------------------------------------------
def straighten(bs: Blocks, entry: str) -> Blocks:
    """jumps to jumps shortened, blocks no way leads to left out, a block with one way in joined to the one before it"""
    def end(n: str) -> str:
        seen = set()
        while not bs[n].ops and bs[n].kind in ("fall", "jump") and n not in seen:
            seen.add(n)
            n = bs[n].succ()[0]
        return n
    for b in bs.values():
        b.to, b.next = b.to and end(b.to), b.next and end(b.next)
        if b.kind == "if" and b.to == b.next:
            b.kind, b.to, b.cond, b.test = "fall", "", "", None
    joined = True
    while joined:
        joined = False
        seen, todo = {entry}, [entry]
        while todo:
            b = bs[todo.pop()]
            for t in {*b.succ(), *([b.next] if b.kind == "call" else [])} - seen:
                seen.add(t)
                todo.append(t)
        bs = {n: b for n, b in bs.items() if n in seen}
        ways = before(bs)
        called = {b.to for b in bs.values() if b.kind == "call"}
        back = {b.next for b in bs.values() if b.kind == "call"}
        for n in list(bs):
            while n in bs and bs[n].kind in ("fall", "jump"):
                b = bs[n]
                t = b.succ()[0]
                c = bs[t]
                if t == n or len(ways[t]) != 1 or t in called or t in back or t == entry or c.kind == "loop":
                    break
                bs[n] = F.Block(n, b.ops + c.ops, c.kind, c.to, c.next, c.cond, c.test, c.count, c.count_reg)
                del bs[t]
                for u in {*c.succ(), *([c.next] if c.kind == "call" else [])}:
                    ways[u] = [n if w == t else w for w in ways[u]]
                if c.kind == "call":
                    back.add(c.next)
                joined = True
    return bs


def in_order(bs: Blocks, entry: str) -> Blocks:
    """the blocks so that a way on is the next block where it can be"""
    out: Blocks = {}
    starts = [entry, *bs]
    for s in starts:
        n: str = s
        while n and n not in out:
            b = out[n] = bs[n]
            n = b.next if b.kind in ("fall", "if", "loop", "call") else b.to if b.kind == "jump" else ""
    return out


@dataclasses.dataclass
class Loop:
    head: str
    body: set[str]
    depth: int = 1


def _postorder(bs: Blocks, entry: str) -> list[str]:
    """the routine's blocks, each behind all that come after it"""
    order: list[str] = []
    seen = {entry}
    stack: list[tuple[str, Any]] = [(entry, iter(next_of(bs[entry])))]
    while stack:
        m, it = stack[-1]
        for t in it:
            if t not in seen:
                seen.add(t)
                stack.append((t, iter(next_of(bs[t]))))
                break
        else:
            order.append(m)
            stack.pop()
    return order


def loops(bs: Blocks, entry: str) -> list[Loop]:
    """the natural loops, routine by routine; the inner ones first"""
    out = []
    heads = {entry, *(b.to for b in bs.values() if b.kind == "call")}
    ways: dict[str, list[str]] = {n: [] for n in bs}
    for n, b in bs.items():
        for t in set(next_of(b)):
            ways[t].append(n)
    for e in heads:
        order = _postorder(bs, e)
        rpo = order[::-1]
        dom: dict[str, set[str]] = {n: set(rpo) for n in rpo}
        dom[e] = {e}
        changed = True
        while changed:
            changed = False
            for n in rpo[1:]:
                new = {n}.union(set.intersection(*(dom[w] for w in ways[n] if w in dom)))
                if new != dom[n]:
                    dom[n], changed = new, True
        by_head: dict[str, set[str]] = {}
        for n in rpo:
            for t in next_of(bs[n]):
                if t in dom[n]:
                    body = by_head.setdefault(t, {t})
                    todo = [n]
                    while todo:
                        m = todo.pop()
                        if m not in body:
                            body.add(m)
                            todo += [w for w in ways[m] if w in dom]
        out += [Loop(h, body) for h, body in by_head.items()]
    for lp in out:
        lp.depth = sum(1 for x in out if lp.body <= x.body)
    return sorted(out, key=lambda x: (len(x.body), x.head))


def inline(bs: Blocks, picks: list[tuple[str, str]]) -> Blocks:
    """the routine called at the end of each block of PICKS [(block, routine)] put in its place there"""
    body = callees(bs)
    out = dict(bs)
    for k, (at, rt) in enumerate(picks):
        b = out[at]
        assert b.kind == "call" and b.to == rt
        name = {n: f"{n}_i{k}" for n in body[rt]}
        new: Blocks = {}
        for n in bs:
            if n not in name:
                continue
            c = bs[n]
            d = dataclasses.replace(c, name=name[n], ops=list(c.ops), to=name.get(c.to, c.to), next=name.get(c.next, c.next))
            if c.kind == "ret":
                d.kind, d.next = "fall", b.next
            new[name[n]] = d
        out[at] = dataclasses.replace(b, kind="jump", to=name[rt], next="")
        placed: Blocks = {}
        for n, x in out.items():
            placed[n] = x
            if n == at:
                placed.update(new)
        out = placed
    return out


# -- the values ------------------------------------------------------------------------------------------------------------
def absolute(bs: Blocks, entry: str, rg: F.Regions, far: int = 0) -> None:
    """a word reached through a register whose value is known there: by its address"""
    an = F.Analysis(bs, entry, rg)
    for n, b in bs.items():
        st = an.start(n)
        for k, o in enumerate(b.ops):
            if o.mem and o.mem.reg is not None and not o.mem.post:
                base, c = an.v.split(an.address(st, o.mem))
                if base is None:
                    b.ops[k] = o._replace(mem=Mem(None, c))
            an.step(st, o, n, k)


def rewrite(bs: Blocks, entry: str, rg: F.Regions, pinned: frozenset = frozenset()) -> None:
    """a value a register holds already is taken from there (a load, an operation done before); a store of what the word holds
    is left out"""
    an = F.Analysis(bs, entry, rg)
    for n, b in bs.items():
        st = an.start(n)
        since: dict[Any, int] = {}
        new: list[Op] = []

        def held(v: int, own: Any = None, st: F.State = st, since: dict[Any, int] = since) -> Any:
            """the register that has held V longest (own: when none is older)"""
            rs = [r for r in range(16) if st.reg.get(r) == v]
            if not rs:
                return None
            return min(rs, key=lambda r: (since.get(r, -1), r not in pinned, r != own, r))
        for k, o in enumerate(b.ops):
            s = tuple(held(st.reg[x], x) if not isinstance(x, tuple) else x for x in o.s)
            was = dict(st.reg)
            at = an.address(st, o.mem) if o.mem else None
            old = st.mem.get(at) if at is not None else None
            stored = o.op == "st" and old is not None and old == st.reg[o.s[0]]
            keep = held
            r = None
            if o.d is not None and not isinstance(o.d, tuple) and (o.op == "ld" or o.op in F.PURE) and o.op != "sel":
                probe = st.copy()
                v = an.step(probe, o, n, k)
                r = keep(v) if v is not None else None
            val = an.step(st, o, n, k)
            post = bool(o.mem and o.mem.post and o.mem.k)
            if stored and not post:
                continue
            if isinstance(o.d, tuple) and not post and was.get(o.d) == val:
                continue
            if r is not None and not post:
                if r == o.d:
                    continue
                new.append(Op("ipass", o.d, (r,)))
            elif o.d is not None and not post and val is not None and an.v.what[val][0] == "const" and o.op not in ("const", "iconst"):
                new.append(Op("iconst" if isinstance(o.d, tuple) else "const", o.d, k=an.v.what[val][1]))
            else:
                new.append(o._replace(s=s) if o.op != "sel" else o)
            if o.d is not None and not isinstance(o.d, tuple):
                since[o.d] = k
        if b.test is not None:
            b.test = b.test._replace(s=tuple(held(st.reg[x], x) for x in b.test.s))
        b.ops = new


def drop_dead(bs: Blocks, rg: F.Regions) -> int:
    """operations nothing reads the result of, stores to named words nobody loads again"""
    live = F.Live(bs, rg)
    gone = 0
    for n, b in bs.items():
        now = set(live.out[n]) | F.test_reads(b) | ({F.I12} if b.kind == "ret" else set())
        if b.kind == "call":
            now -= {F.I12}
        keep = []
        for k in range(len(b.ops) - 1, -1, -1):
            o = b.ops[k]
            w = live.word(n, k, o)
            if o.op == "st" and w and w not in now:
                gone += 1
                continue
            if o.op != "st" and not (F.writes(o) & now):
                gone += 1
                continue
            now -= F.writes(o)
            if w and o.op == "st":
                now.discard(w)
            now |= F.reads(o)
            if w and o.op == "ld":
                now.add(w)
            keep.append(o)
        b.ops = keep[::-1]
    return gone


# -- choices without a jump ------------------------------------------------------------------------------------------------
def _simple(b: F.Block, most: int) -> bool:
    return b.kind in ("fall", "jump") and len(b.ops) <= most and all(o.op in F.PURE and o.op != "sel" for o in b.ops)


def choose(bs: Blocks, entry: str, rg: F.Regions, most: int = 3) -> int:
    """`if` around a few operations on registers: the operations always, then their result taken or not (sel d: d stays, or
    becomes s[1], by the test in cond / s[2:]). Only where one register comes out of it"""
    done = 0
    changed = True
    while changed:
        changed = False
        ways = before(bs)
        live = F.Live(bs, rg)
        for n, b in list(bs.items()):
            if n not in bs or b.kind != "if" or b.to == n or b.next == n:
                continue
            for then, other, cond in ((b.next, b.to, F.NOT[b.cond]), (b.to, b.next, b.cond)):
                t = bs[then]
                if then == other or len(ways[then]) != 1 or not _simple(t, most):
                    continue
                if t.succ()[0] == other:
                    ops, meet = _one_arm(b, t, cond, live.into[other]), other
                elif len(ways[other]) == 1 and _simple(bs[other], most) and bs[other].succ()[0] == t.succ()[0] \
                        and t.succ()[0] not in (then, other):
                    meet = t.succ()[0]
                    ops = _two_arms(b, t, bs[other], cond, live.into[meet])
                else:
                    continue
                if ops is None:
                    continue
                b.ops, b.kind, b.next, b.to, b.cond, b.test = b.ops + ops, "fall", meet, "", "", None
                changed = True
                done += 1
                break
            if changed:
                bs2 = straighten(bs, entry)
                bs.clear()
                bs.update(bs2)
                break
    return done


def _renamed(ops: list[Op], free: list[int]) -> tuple[list[Op], dict[int, int]] | None:
    """OPS with their results in registers of FREE -> (them, register -> where its new value is)"""
    at: dict[int, int] = {}
    out = []
    left = list(free)
    for o in ops:
        s = tuple(at.get(x, x) for x in o.s)
        if not isinstance(o.d, int) or not left:
            return None
        at[o.d] = left.pop(0)
        out.append(o._replace(s=s, d=at[o.d]))
    return out, at


def _free(b: F.Block, t: tuple[F.Block, ...], live: frozenset) -> list[int]:
    used = {x for c in t for o in c.ops for x in (*o.s, o.d)} | set(b.test.s if b.test else ()) | set(live)
    return [r for r in range(15, -1, -1) if r not in used]


def _one_arm(b: F.Block, t: F.Block, cond: str, live: frozenset) -> list[Op] | None:
    outs = {o.d for o in t.ops} & live
    got = _renamed(t.ops, _free(b, (t,), live)) if len(outs) == 1 else None
    if got is None or b.test is None:
        return None
    (d,), (ops, at) = outs, got
    return [*ops, Op("sel", d, (d, at[d], *b.test.s), cond=cond, target=b.test.op)]


def _two_arms(b: F.Block, t: F.Block, u: F.Block, cond: str, live: frozenset) -> list[Op] | None:
    """U's operations, then T's chosen over them"""
    a, c = {o.d for o in t.ops} & live, {o.d for o in u.ops} & live
    if a != c or len(a) != 1 or b.test is None:
        return None
    free = _free(b, (t, u), live)
    one = _renamed(t.ops, free)
    if one is None:
        return None
    two = _renamed(u.ops, [r for r in free if r not in one[1].values()])
    if two is None:
        return None
    (d,) = a
    if d in b.test.s:
        return None
    return [*one[0], *two[0], Op("ipass", d, (two[1][d],)), Op("sel", d, (d, one[1][d], *b.test.s), cond=cond, target=b.test.op)]


# -- loops -----------------------------------------------------------------------------------------------------------------
def entrance(bs: Blocks, lp: Loop, name: str) -> str:
    """the block before the loop, whose one way on is its head (made when there is none)"""
    outside = [n for n, b in bs.items() if n not in lp.body and lp.head in {*b.succ(), *([b.next] if b.kind == "call" else [])}]
    if len(outside) == 1 and bs[outside[0]].kind in ("fall", "jump"):
        return outside[0]
    new = F.Block(name, [], "fall", next=lp.head)
    for n in outside:
        b = bs[n]
        if b.next == lp.head:
            b.next = name
        if b.to == lp.head and b.kind != "call":
            b.to = name
    items = list(bs.items())
    bs.clear()
    for n, b in items:
        if n == lp.head:
            bs[name] = new
        bs[n] = b
    return name


def _needed(b: F.Block, out: frozenset) -> list[Op]:
    """the block's operations without those that only feed what is not read any more"""
    now, keep_ = set(out) | F.test_reads(b), []
    for o in reversed(b.ops):
        if o.op == "st" or F.writes(o) & now:
            now = (now - F.writes(o)) | F.reads(o)
            keep_.append(o)
    return keep_[::-1]


def _after(bs: Blocks, b: F.Block, ops: list[Op]) -> None:
    """OPS on the way from B to the block behind it"""
    new = F.Block(f"{b.name}_z", ops, "jump", to=b.next)
    b.next = new.name
    items = list(bs.items())
    bs.clear()
    for n, c in items:
        bs[n] = c
        if n == b.name:
            bs[new.name] = new


def hardware(bs: Blocks, entry: str, rg: F.Regions, small: int = 14) -> int:
    """a loop of one block that counts a register down to 0: the core's own loop, its count in that register (LCNTR = Rn, the
    form the stock's own code has). A SMALL body whose count is known and even: twice in the loop, half as often"""
    done = 0
    for lp in loops(bs, entry):
        b = bs[lp.head]
        if len(lp.body) != 1 or b.kind != "if" or b.to != b.name or b.cond != "NE" or b.test is None or b.test.op != "ipass":
            continue
        an, live = F.Analysis(bs, entry, rg), F.Live(bs, rg)
        st = an.start(b.name)
        first = dict(st.reg)
        for k, o in enumerate(b.ops):
            an.step(st, o, b.name, k)
        left = st.reg[b.test.s[0]]
        same = [r for r in range(16) if st.reg[r] == left and an.v.split(left)[0] == an.v.split(first[r])[0] is not None]
        r = min(same, key=lambda r: r in live.into[b.next], default=None)
        if r is None:
            continue
        step = (an.v.split(first[r])[1] - an.v.split(left)[1]) & 0xFFFFFFFF
        last = max((k for k, o in enumerate(b.ops) if r in F.writes(o)), default=None)
        if last is None or not 0 < step < 1 << 16 or an.v.split(first[r])[1] != 0:
            continue
        body = dataclasses.replace(b, ops=[o for k, o in enumerate(b.ops) if k != last], kind="loop", to="", cond="", test=None)
        zero = [x for x in range(16) if st.reg[x] == left and x in live.into[b.next]]   # (0 when the loop is left)
        body.ops = _needed(body, (live.into[b.next] - {*zero}) | (live.into[b.name] - {r}))
        if any(r in F.reads(o) | F.writes(o) for o in body.ops):
            continue
        pre = entrance(bs, lp, f"{b.name}_pre")
        n = None
        ends = F.Analysis(bs, entry, rg)
        value = ends.out(pre)[0][1].reg.get(r)
        if isinstance(value, int) and ends.v.what[value][0] == "const":
            n, rest = divmod(ends.v.what[value][1], step)
            if rest or not 0 < n < 1 << 16:
                continue
        elif step != 1:
            continue
        size = len(body.ops)
        if n is not None and n % 2 == 0 and size <= small:
            body.ops, n = body.ops * 2, n // 2
        if len(body.ops) < 4 and sum(o.mem is not None for o in body.ops) < 2 or n == 1:   # (two instructions at least)
            continue
        if n is not None:
            bs[pre].ops.append(Op("const", r, k=n))
        body.count_reg = r
        bs[b.name] = body
        if zero:
            _after(bs, body, [Op("const", x, k=0) for x in zero])
        done += 1
    return done


@dataclasses.dataclass
class Room:
    """new named words: numbers of their own (Regions.words holds the span) until `settle` gives every word its place"""
    at: int
    end: int

    def take(self) -> int:
        assert self.at < self.end, "no more new words"
        self.at += 4
        return self.at - 4


SLOW = {"voice": 3.8, "cold": 3.8, "tables": 9.5, "lines": 9.5, "stock": 0.0}   # an access's wait beside L1's (rift-speed-brief.md)


def keep(bs: Blocks, entry: str, rg: F.Regions, room: Room) -> int:
    """what a loop loads (and stores) at one address each time round: in a register the loop leaves free, loaded before it and
    stored after it; its constants likewise. What finds no register, in a new word when it comes from a slower memory"""
    done = 0
    for lp in loops(bs, entry):
        done += _keep(bs, entry, rg, lp, room)
    return done


def _touched(bs: Blocks, rg: F.Regions, lp: Loop) -> tuple[set, set, set, bool]:
    """(the registers the loop or its routines use, those they write, the named words its routines touch, whether those store
    elsewhere)"""
    fx, body = F.effects(bs, rg), callees(bs)
    used: set = set()
    wrote: set = set()
    hidden: set = set()
    others = False
    todo = []
    for n in lp.body:
        b = bs[n]
        for o in b.ops:
            used |= F.reads(o) | F.writes(o)
            wrote |= F.writes(o)
        used |= F.test_reads(b)
        if b.kind == "call":
            wrote |= fx[b.to][0]
            others = others or ("any",) in fx[b.to][1]
            todo.append(b.to)
    seen = set()
    while todo:
        e = todo.pop()
        if e in seen:
            continue
        seen.add(e)
        for m in body[e]:
            for o in bs[m].ops:
                used |= F.reads(o) | F.writes(o)
                if o.mem and o.mem.reg is None:
                    hidden.add(o.mem.k)
            used |= F.test_reads(bs[m])
            if bs[m].kind == "call":
                todo.append(bs[m].to)
    return used | wrote, wrote, hidden, others


def _places(bs: Blocks, entry: str, rg: F.Regions, lp: Loop, wrote: set, hidden: set, others: bool) -> dict[Mem, tuple[float, bool, float]]:
    """the addresses that stay the same all through the loop and that nothing else in it can reach -> (how often they are used,
    whether they are stored to, the wait of an access)"""
    an = F.Analysis(bs, entry, rg)
    seen: dict[Mem, dict] = {}
    stores: list[tuple[Mem | None, int]] = []
    inner = [x for x in loops(bs, entry) if x.body < lp.body]
    for n in lp.body:
        st = an.start(n)
        w = 8.0 ** sum(1 for x in inner if n in x.body)
        for k, o in enumerate(bs[n].ops):
            if o.mem:
                at = an.address(st, o.mem)
                fixed = not o.mem.post and (o.mem.reg is None or ("I", o.mem.reg) not in wrote)
                if fixed:
                    e = seen.setdefault(o.mem, {"n": 0.0, "st": False, "at": set(), "index": False})
                    e["n"] += w
                    e["st"] = e["st"] or o.op == "st"
                    e["at"].add(at)
                    e["index"] = e["index"] or isinstance(o.d, tuple) or bool(o.s and isinstance(o.s[0], tuple))
                if o.op == "st":
                    stores.append((o.mem if fixed else None, at))
            an.step(st, o, n, k)
    out = {}
    regions = {m: {an.v.region[a] for a in e["at"]} for m, e in seen.items()}
    for m, e in seen.items():
        if m.reg is None and rg.named(m.k):
            if m.k not in hidden and not e["index"]:
                out[m] = (e["n"], e["st"], 0.0)
            continue
        if e["index"] or len(regions[m]) != 1 or None in regions[m] or others and regions[m] != {"tables"}:
            continue
        (where,) = regions[m]
        if where not in SLOW and where not in ("arrays", "coeffs"):
            continue
        mine = e["at"]
        # (another store there, or a load another way while this one is stored to)
        if any(q != m and any(an.alias(at, a) for a in mine) and not _apart(q, m) for q, at in stores):
            continue
        if e["st"] and any(q != m and any(an.alias(x, a) for x in f["at"] for a in mine) and not _apart(q, m) for q, f in seen.items()):
            continue
        if e["st"] and _moving(bs, an, lp, wrote, mine):
            continue
        out[m] = (e["n"], e["st"], SLOW.get(where or "", 0.0))
    return out


def _apart(q: Mem | None, m: Mem) -> bool:
    """two words of one steady pointer"""
    return q is not None and q.reg == m.reg and q.k != m.k


def _moving(bs: Blocks, an: F.Analysis, lp: Loop, wrote: set, mine: set) -> bool:
    """is there a load through a pointer the loop moves that may reach one of MINE"""
    for n in lp.body:
        st = an.start(n)
        for k, o in enumerate(bs[n].ops):
            if o.mem and (o.mem.post or o.mem.reg is not None and ("I", o.mem.reg) in wrote):
                at = an.address(st, o.mem)
                if any(an.alias(at, a) for a in mine):
                    return True
            an.step(st, o, n, k)
    return False


def _keep(bs: Blocks, entry: str, rg: F.Regions, lp: Loop, room: Room) -> int:
    used, wrote, hidden, others = _touched(bs, rg, lp)
    live = F.Live(bs, rg)
    through = set().union(*(live.into[n] | live.out[n] for n in lp.body))
    free = [r for r in range(16) if r not in used and r not in through]
    inner = [x for x in loops(bs, entry) if x.body < lp.body]
    consts: collections.Counter = collections.Counter()
    for n in lp.body:
        for o in bs[n].ops:
            if o.op == "const":
                consts[o.k] += 8 ** sum(1 for x in inner if n in x.body)
    words = _places(bs, entry, rg, lp, wrote, hidden, others)
    want: list[tuple[float, int, Any, float]] = [(c * (1 + w), 1, m, w) for m, (c, _s, w) in words.items()]
    want += [(float(c), 0, k, 0.0) for k, c in consts.items()]
    want.sort(key=lambda x: (-x[0], x[1], str(x[2])))
    take: list[tuple[Any, int | None, int | None]] = []
    for score, is_mem, k, wait in want:
        if free:
            take.append((k, free.pop(0), None))
        elif is_mem and wait:
            take.append((k, None, room.take()))
    if not take:
        return 0
    before_loop = bs[entrance(bs, lp, f"{lp.head}_pre")]
    exits = [(n, t) for n in lp.body for t in next_of(bs[n]) if t not in lp.body]
    ends: dict[tuple[str, str], list[Op]] = {}
    tmp = next((r for r in range(15, -1, -1) if r not in through and r not in live.into[lp.head]
                and r not in {x[1] for x in take}), None)
    n_done = 0
    for k, r, word in take:
        if not isinstance(k, Mem):
            assert r is not None
            before_loop.ops.append(Op("const", r, k=k))
            for n in lp.body:
                bs[n].ops = [Op("ipass", o.d, (r,)) if o.op == "const" and o.k == k else o for o in bs[n].ops]
            n_done += 1
            continue
        named = k.reg is None and rg.named(k.k)
        stored = words[k][1]
        if word is not None:
            if tmp is None:
                continue
            new = Mem(None, word)
            before_loop.ops += [Op("ld", tmp, mem=k), Op("st", None, (tmp,), mem=new)]
            for n in lp.body:
                bs[n].ops = [o._replace(mem=new) if o.mem == k else o for o in bs[n].ops]
        else:
            if not named or ("w", k.k) in live.into[lp.head]:
                before_loop.ops.append(Op("ld", r, mem=k))
            for n in lp.body:
                bs[n].ops = [o if o.mem != k else Op("ipass", o.d, (r,)) if o.op == "ld" else Op("ipass", r, o.s) for o in bs[n].ops]
        n_done += 1
        if not stored:
            continue
        for n, t in exits:
            if named and ("w", k.k) not in live.into[t]:
                continue
            src = r
            if word is not None:
                src = next((x for x in range(15, -1, -1) if x not in live.into[t] and x not in {y[1] for y in take}), None)
                if src is None:
                    raise ValueError(f"{lp.head}: no register to store {k} from on the way out")
                ends.setdefault((n, t), []).append(Op("ld", src, mem=Mem(None, word)))
            assert src is not None
            ends.setdefault((n, t), []).append(Op("st", None, (src,), mem=k))
    for (n, t), ops in ends.items():
        name = f"{n}_x{len(bs)}"
        b = bs[n]
        items = list(bs.items())
        new_block = F.Block(name, ops, "jump", to=t)
        if b.next == t:
            b.next = name
        if b.to == t and b.kind != "call":
            b.to = name
        bs.clear()
        for m, c in items:
            bs[m] = c
            if m == n:
                bs[name] = new_block
    return n_done


# -- the named words' places -----------------------------------------------------------------------------------------------
def dominated(bs: Blocks, entry: str, by: str) -> set[str]:
    """the blocks every way to which leads through BY"""
    seen, todo = {entry} - {by}, [entry] if entry != by else []
    while todo:
        b = bs[todo.pop()]
        for t in {*b.succ(), *([b.next] if b.kind == "call" and _returns_without(bs, b, by) else [])} - seen - {by}:
            seen.add(t)
            todo.append(t)
    return set(bs) - seen


def _returns_without(bs: Blocks, b: F.Block, by: str) -> bool:
    return b.to != by


def frequency(bs: Blocks, entry: str) -> dict[str, float]:
    """a guess at how often each block runs: 8 times a loop round it, a routine as often as its callers"""
    lps = loops(bs, entry)
    own = {n: 8.0 ** sum(1 for x in lps if n in x.body) for n in bs}
    body = callees(bs)
    times: dict[str, float] = {e: 0.0 for e in body}
    inside: dict[str, list[str]] = {}
    for e, ns in body.items():
        for n in ns:
            inside.setdefault(n, []).append(e)
    for _ in range(8):
        new = {e: 0.0 for e in body}
        for n, b in bs.items():
            if b.kind == "call":
                new[b.to] += own[n] * (sum(times[e] for e in inside[n]) if n in inside else 1.0)
        times = new
    return {n: own[n] * (sum(times[e] for e in inside[n]) if n in inside else 1.0) for n in bs}


def pool(bs: Blocks, entry: str, room: Room, least: float) -> list[tuple[float, int, str, set[str], int]]:
    """constants worth a named word (its load stands beside other operations; `R = number` is an instruction of its own), set
    once in a block outside every loop that leads to all their uses -> [(what it saves, the constant, that block, the uses'
    blocks, the word)], the best first. LEAST: what one must save"""
    often = frequency(bs, entry)
    inner = set().union(*(lp.body for lp in loops(bs, entry)), *callees(bs).values())
    ways = {n: dominated(bs, entry, n) for n in bs if n not in inner}
    uses: dict[int, collections.defaultdict[str, float]] = collections.defaultdict(lambda: collections.defaultdict(float))
    for n, b in bs.items():
        for o in b.ops:
            if o.op == "const" and o.k:
                uses[o.k][n] += often[n]
    out = []
    for k, ns in uses.items():
        leads = [n for n, d in ways.items() if ns.keys() <= d]
        at = min(leads, key=lambda n: (len(ways[n]), n))
        gain = sum(ns.values()) - 2.0 * often[at]
        if gain >= least:
            out.append((gain, k, at, set(ns), room.take()))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def pooled(bs: Blocks, rg: F.Regions, picks: list[tuple[float, int, str, set[str], int]]) -> Blocks:
    """BS (new blocks) with the constants of PICKS in their words"""
    live = F.Live(bs, rg)
    out = {n: dataclasses.replace(b, ops=list(b.ops)) for n, b in bs.items()}
    for _gain, k, at, ns, word in picks:
        free = next((r for r in range(15, -1, -1) if r not in live.into[at]), None)
        if free is None:
            continue
        for n in ns:
            out[n].ops = [Op("ld", o.d, mem=Mem(None, word)) if o.op == "const" and o.k == k else o for o in out[n].ops]
        out[at].ops = [Op("const", free, k=k), Op("st", None, (free,), mem=Mem(None, word)), *out[at].ops]
    return out


class Full(Exception):
    """more named words at once than there are places"""


def settle(bs: Blocks, entry: str, rg: F.Regions, slots: list[int]) -> dict[int, int]:
    """every named word's place among SLOTS (the best first), one place for words
    never needed at once -> {word: place}"""
    live = F.Live(bs, rg)
    often = frequency(bs, entry)
    weight: collections.defaultdict[Any, float] = collections.defaultdict(float)
    foes: dict[int, set[int]] = collections.defaultdict(set)
    for n, b in bs.items():
        now = {w[1] for w in live.out[n] if isinstance(w, tuple) and w[0] == "w"}

        def meet(new: set) -> None:
            for x in new:
                foes[x] |= new - {x}
        meet(now)
        for k in range(len(b.ops) - 1, -1, -1):
            o = b.ops[k]
            if not o.mem or o.mem.reg is not None or not rg.named(o.mem.k):
                continue
            w = o.mem.k
            weight[w] += often[n]
            if isinstance(o.d, tuple) or o.s and isinstance(o.s[0], tuple):
                weight[w] += 1e9                   # (an index register's move reaches -64..63 words only: these first)
            if o.op == "st":
                for x in now - {w}:
                    foes[w].add(x)
                    foes[x].add(w)
                now.discard(w)
            elif w not in now:
                now.add(w)
                for x in now - {w}:
                    foes[w].add(x)
                    foes[x].add(w)
    out: dict[int, int] = {}
    for w in sorted(weight, key=lambda w: (-weight[w], w)):
        busy = {out[x] for x in foes[w] if x in out}
        place = next((s for s in slots if s not in busy), None)
        if place is None:
            raise Full(f"the named words need more than {len(slots)} places")
        out[w] = place
    return out


def counted(bs: Blocks) -> int:
    """a hardware loop with a move through I4 or I5 counts by itself again (after index_webs). All of a hardware loop's
    instructions take their 48-bit form, and that of a move through I4..I7 selas writes in a way selmap reads otherwise"""
    done = 0
    for b in bs.values():
        if b.kind == "loop" and any(o.mem and o.mem.reg is not None and o.mem.reg > 3 for o in b.ops):
            r = b.count_reg
            assert r is not None and not any(r in F.writes(o) for o in b.ops)
            b.ops = [*b.ops, Op("idec", r, (r,))]
            b.kind, b.to, b.cond, b.test, b.count_reg = "if", b.name, "NE", Op("ipass", None, (r,)), None
            done += 1
    return done


# -- the index registers ---------------------------------------------------------------------------------------------------
def index_webs(bs: Blocks, rg: F.Regions, base: int, last: tuple = (4, 5)) -> bool:
    """the index registers given out again: BASE left free everywhere (the named words' own), and the pointers with the most
    moves in I0..I3, where a move stands beside a compute. A pointer the unit is entered with (the first block's) or leaves with
    keeps its register (Regions.takes, .leaves). False: BASE is one of those, or some place needs more than the others hold
    (nothing done)"""
    live = F.Live(bs, rg)
    regs = [("I", k) for k in range(6)]
    root: dict[tuple, tuple] = {}

    def find(x: tuple) -> tuple:
        root.setdefault(x, x)
        while root[x] != x:
            root[x] = root[root[x]]
            x = root[x]
        return x

    def join(x: tuple, y: tuple) -> None:
        root[find(x)] = find(y)
    spans: dict[tuple, list[tuple]] = {}           # (block, operation's number or -1 / big) places of each web
    at_op: dict[tuple[str, int, str, int], tuple] = {}
    clash: set[tuple[tuple, tuple]] = set()
    weight: collections.defaultdict[Any, float] = collections.defaultdict(float)
    first = next(iter(bs))
    pins = [(("in", first, r), r[1]) for r in regs if r in live.into[first] and rg.taken(r)]
    for n, b in bs.items():
        now: dict[tuple, tuple] = {}
        for r in regs:
            if r in live.into[n]:
                now[r] = ("in", n, r)
                find(now[r])
        ends: list[set] = []
        after = set(live.out[n])
        for o in reversed(b.ops):
            ends.append(set(after))
            after -= F.writes(o)
            after |= {x for x in F.reads(o) if isinstance(x, tuple)}
        ends.reverse()

        def meet(now: dict[tuple, tuple]) -> None:
            vals = list(now.values())
            for i, x in enumerate(vals):
                for y in vals[i + 1:]:
                    clash.add((x, y))
        meet(now)
        for k, o in enumerate(b.ops):
            for r in regs:
                if r in F.reads(o):
                    at_op[(n, k, "r", r[1])] = now[r]
                    weight[now[r]] += 1000 if b.kind == "loop" else 1   # (`counted`: I0..I3 there)
            now = {r: x for r, x in now.items() if r in ends[k] or r in F.writes(o)}
            for r in regs:
                if r in F.writes(o):
                    if o.mem and o.mem.post and o.mem.reg == r[1] and o.d != r:
                        continue                   # (moved on: the same pointer)
                    now[r] = ("def", n, k)
                    find(now[r])
                    at_op[(n, k, "w", r[1])] = now[r]
            meet(now)
        if b.kind == "ret" and n not in live.backs:
            pins += [(now[r], r[1]) for r in regs if r in live.out[n]]
        nexts = {*b.succ(), *([b.next] if b.kind == "call" else []), *(live.backs.get(n, ()) if b.kind == "ret" else ())}
        for t in nexts:
            for r in regs:
                if r in live.into[t] and r in now:
                    join(now[r], ("in", t, r))
                elif r in live.into[t] and b.kind == "call" and t == b.next and r not in live.kills[b.to]:
                    return False
    groups = {find(x) for x in root}
    foes: dict[tuple, set[tuple]] = {g: set() for g in groups}
    for x, y in clash:
        fx, fy = find(x), find(y)
        if fx == fy:
            continue
        foes[fx].add(fy)
        foes[fy].add(fx)
    heavy: collections.defaultdict[Any, float] = collections.defaultdict(float)
    for x, c in weight.items():
        heavy[find(x)] += c
    colour: dict[tuple, int] = {}
    order = [r for r in (0, 1, 2, 3) if r != base] + [r for r in last if r != base]
    for x, k in pins:
        if k == base or colour.setdefault(find(x), k) != k:
            return False
    fixed = set(colour)
    left = set(groups) - fixed
    stack = []
    while left:                                    # (the ones with room to spare last; among the crowded the lightest)
        easy = [g for g in left if len(foes[g] & (left | fixed)) < len(order)]
        g = min(easy or left, key=lambda g: (heavy[g], g))
        stack.append(g)
        left.discard(g)
    for g in reversed(stack):
        free = [r for r in order if r not in {colour.get(f) for f in foes[g]}]
        if not free:
            return False
        colour[g] = free[0]
    del spans
    for n, b in bs.items():
        for k, o in enumerate(b.ops):
            new = o
            s = tuple(("I", colour[find(at_op[(n, k, "r", x[1])])]) if isinstance(x, tuple) and x in regs else x for x in o.s)
            if s != o.s:
                new = new._replace(s=s)
            if o.mem and o.mem.reg is not None and ("I", o.mem.reg) in regs:
                new = new._replace(mem=o.mem._replace(reg=colour[find(at_op[(n, k, "r", o.mem.reg)])]))
            if isinstance(o.d, tuple) and o.d in regs:
                new = new._replace(d=("I", colour[find(at_op[(n, k, "w", o.d[1])])]))
            b.ops[k] = new
    return True
