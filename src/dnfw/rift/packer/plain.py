# SPDX-License-Identifier: AGPL-3.0-or-later
"""Blocks as instructions again, one operation each (sched packs them; this is what the passes are checked with)."""
from __future__ import annotations

from collections.abc import Callable

from . import flow as F
from .text import Label, Op


def choice(o: Op) -> list[list[Op]]:
    """a `sel` as its two instructions: the test, then the pass under its condition (its old value is in its register)"""
    d, old, new = o.d, o.s[0], o.s[1]
    assert old == d and new != d, o
    return [[Op(o.target, o.s[2] if o.target in ("ipass", "fpass") else None, o.s[2:])], [Op("ipass", d, (new,), cond=o.cond)]]


def body(b: F.Block) -> list[list[Op]]:
    out = [x for o in b.ops for x in (choice(o) if o.op == "sel" else [[o]])]
    if b.test is not None:
        t = b.test
        out.append([t if t.op in ("fcomp", "icomp") else t._replace(d=t.s[0])])
    return out


def items(bs: dict[str, F.Block], lines: Callable[[F.Block], list[list[Op]]] = body) -> list:
    """the unit's labels and instructions; LINES(block) gives a block's own"""
    out: list = []
    names = list(bs)
    n_end = 0
    for k, (n, b) in enumerate(bs.items()):
        after = names[k + 1] if k + 1 < len(names) else ""
        code = lines(b)
        if b.kind == "loop":
            n_end += 1
            end = f"{n}_e{n_end}"
            out.append([Op("do", None, () if b.count is not None else (b.count_reg,), k=b.count, target=end)])
            assert len(code) > 1, n
            out += [Label(n), *code[:-1], Label(end), code[-1]]
        else:
            out += [Label(n), *code]
        if b.kind == "jump" and b.to != after:
            out.append([Op("jump", target=b.to)])
        if b.kind == "if":
            if b.to == after:
                out.append([Op("jump", cond=F.NOT[b.cond], target=b.next)])
                continue
            out.append([Op("jump", cond=b.cond, target=b.to)])
        if b.kind == "call":
            out += [[Op("ret_addr", F.I12, target=b.next)], [Op("jump", target=b.to)]]
        elif b.kind == "ret":
            out.append([Op("ret", None, (F.I12,))])
        elif b.kind in ("fall", "if", "loop") and b.next != after:
            out.append([Op("jump", target=b.next)])
    return out
