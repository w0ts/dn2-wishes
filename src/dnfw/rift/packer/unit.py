# SPDX-License-Identifier: AGPL-3.0-or-later
"""A whole unit's text made shorter to run: the passes in their order, then the scheduler."""
from __future__ import annotations

import dataclasses

from . import flow as F
from . import passes as P
from . import plain, sched
from . import text as T
from .text import Mem, Op

NEW = 0x7F000000                                   # numbers for the new named words until `settle` places them
BASE_REG = 1                                       # the index register that stands at the named words all through


@dataclasses.dataclass(frozen=True)
class Plan:
    """what is done to a unit: LEAF a routine without calls goes in place at a call within a loop up to this many operations,
    POOL constants kept in named words at most (each saving LEAST instructions a block or more, at a guess), TRIES orders tried for a block (HOT_TRIES: for one run often), TWICE a loop's body up to this many operations
    is put twice into its loop, ARM an `if` round this many operations or fewer becomes a choice without a jump"""
    leaf: int = 60
    pool: int = 200
    least: float = 12.0
    tries: int = 40
    hot_tries: int = 400
    hot: float = 64.0
    twice: int = 14
    arm: int = 3


def _calls(bs: P.Blocks) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for n, b in bs.items():
        if b.kind == "call":
            out.setdefault(b.to, []).append(n)
    return out


def _inline(bs: P.Blocks, entry: str, most: int) -> P.Blocks:
    """routines called from one place, then small ones called within a loop, in the place of their call"""
    while True:
        one = [(v[0], k) for k, v in _calls(bs).items() if len(v) == 1]
        if not one:
            break
        bs = P.straighten(P.inline(bs, one[:1]), entry)
    body, lps = F.callees(bs), P.loops(bs, entry)
    picks = []
    for n, b in bs.items():
        if b.kind != "call" or any(bs[x].kind == "call" for x in body[b.to]):
            continue
        size = sum(len(bs[x].ops) for x in body[b.to])
        if size <= 8 or size <= most and any(n in lp.body for lp in lps):
            picks.append((n, b.to))
    return P.straighten(P.inline(bs, picks), entry)


def _clean(bs: P.Blocks, entry: str, rg: F.Regions, rounds: int = 2) -> P.Blocks:
    for _ in range(rounds):
        P.rewrite(bs, entry, rg)
        P.drop_dead(bs, rg)
        bs = P.straighten(bs, entry)
    return bs


def shape(bs: P.Blocks, entry: str, rg: F.Regions, plan: Plan) -> tuple[P.Blocks, P.Room]:
    """the passes on the blocks, before registers and places are given out"""
    room = P.Room(NEW, NEW + 4 * 4096)
    bs = P.straighten(bs, entry)
    P.absolute(bs, entry, rg)
    bs = _clean(_inline(bs, entry, plan.leaf), entry, rg)
    P.choose(bs, entry, rg, plan.arm)
    bs = _clean(bs, entry, rg)
    P.keep(bs, entry, rg, room)
    bs = _clean(bs, entry, rg, 3)
    P.choose(bs, entry, rg, plan.arm)
    P.hardware(bs, entry, rg, plan.twice)
    return _clean(P.straighten(bs, entry), entry, rg), room


def place(bs: P.Blocks, entry: str, rg: F.Regions, room: P.Room, slots: list[int], plan: Plan) -> P.Blocks:
    """the constants that fit put into words, and every named word at its place"""
    picks = P.pool(bs, entry, room, plan.least)[:plan.pool]
    fits, over = 0, len(picks) + 1                 # (how many of them there is room for: halved in on)
    new, where = P.pooled(bs, rg, []), P.settle(bs, entry, rg, slots)
    while over - fits > 1:
        n = over - 1 if over == len(picks) + 1 and not fits else (fits + over) // 2
        some = P.pooled(bs, rg, picks[:n])
        try:
            new, where, fits = some, P.settle(some, entry, rg, slots), n
        except P.Full:
            over = n
    for b in new.values():
        b.ops = [o._replace(mem=Mem(None, where[o.mem.k])) if o.mem and o.mem.reg is None and o.mem.k in where else o for o in b.ops]
    return new


def pack(text: str, entry: str, rg: F.Regions, near: bool, plan: Plan = Plan(),
         failed: list | None = None) -> str:
    """the unit's TEXT packed. RG: its address windows. FAILED: takes (block, what is read behind it) of those the
    scheduler found no order for"""
    head, items = T.parse(text)
    slots, base = standing(rg)
    rg = dataclasses.replace(rg, words=(*rg.words, (NEW, NEW + 4 * 4096)))
    bs, room = shape(F.blocks(items), entry, rg, plan)
    bs = P.in_order(place(bs, entry, rg, room, slots, plan), entry)
    P.drop_dead(bs, rg)
    if not P.index_webs(bs, rg, BASE_REG):
        raise ValueError(f"no index register is free for the named words (I{BASE_REG} is theirs)")
    P.counted(bs)
    an, live, often = F.Analysis(bs, entry, rg), F.Live(bs, rg), P.frequency(bs, entry)
    out = {}
    for n, b in bs.items():
        last = set(live.out[n]) | ({F.I12} if b.kind == "ret" else set())
        if b.kind == "call":
            last -= {F.I12}
        tries = plan.hot_tries if often[n] >= plan.hot else plan.tries
        got = sched.schedule(b, frozenset(last), an, (BASE_REG, base), tries, n, often[n] < plan.hot) if b.ops or b.test else []
        if got is None and failed is not None:
            failed.append((b, frozenset(last)))
        out[n] = based(plain.body(b), base) if got is None else got
    out[entry] = [[Op("iconst", ("I", BASE_REG), k=base)], *out[entry]]
    for ln in (ln for lines in out.values() for ln in lines):
        for o in ln:                               # (the form the runner's emulator knows: genie.GenieCG.emit_rts)
            index = isinstance(o.d, tuple) or bool(o.s) and isinstance(o.s[0], tuple)
            assert not (index and o.mem) or o.mem.reg is not None and -64 <= o.mem.k < 64, o
    return T.write(head, plain.items(bs, lambda b: out[b.name]), near)


def standing(rg: F.Regions) -> tuple[list[int], int]:
    """(the named words' places, those a move beside a compute reaches first; where the base register stands for that)"""
    slots = [a for lo, hi in rg.words for a in range(lo, hi, 4)]

    def near(base: int) -> list[int]:
        return [a for a in slots if -32 <= (a - base) // 4 < 32]
    base = max((a + 128 for a in slots), key=lambda b: (len(near(b)), -b))
    first = near(base)
    return first + [a for a in slots if a not in first], base


def based(lines: list[list[Op]], base: int) -> list[list[Op]]:
    """LINES with the named words reached from the base register"""
    def one(o: Op) -> Op:
        if o.mem and o.mem.reg is None and abs(o.mem.k - base) < 1 << 14:
            return o._replace(mem=Mem(BASE_REG, (o.mem.k - base) // 4))
        return o
    return [[one(o) for o in ln] for ln in lines]
