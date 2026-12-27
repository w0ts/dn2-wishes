# SPDX-License-Identifier: AGPL-3.0-or-later
"""What flow.Analysis takes for granted about a unit's memory, held against the unit as it runs: each move goes to the address
or the region the analysis names there, a move it knows nothing of never reaches a named word, and no store reaches a word of
stock's or the walk's that is taken to stay."""
from __future__ import annotations

from collections.abc import Callable

from . import execute, plain
from . import flow as F
from . import text as T


def machine(text: str, entry: str, rg: F.Regions, clock: Callable[[], int] = lambda: 0) -> tuple[execute.Machine, list[str]]:
    """the unit's TEXT ready to run -> (it, the faults found so far)"""
    bs = F.blocks(T.parse(text)[1])
    an = F.Analysis(bs, entry, rg)
    claims: dict[int, tuple[int | None, str | None, T.Op]] = {}
    steady: set[int] = set()
    for n, b in bs.items():
        if n not in an.entry:                      # (no way leads there)
            continue
        st = an.start(n)
        for k, o in enumerate(b.ops):
            if o.mem:
                at = an.address(st, o.mem)
                base, c = an.v.split(at)
                claims[id(o)] = (c if base is None else None, an.v.region[at], o)
                if base is None and o.op == "ld" and c not in an.stored and any(lo <= c < hi for lo, hi in rg.steady):
                    steady.add(c)
            an.step(st, o, n, k)
    faults: list[str] = []

    def watch(o: T.Op, a: int) -> None:
        if id(o) not in claims:
            faults.append(f"{T.show(o)}: in a block the analysis did not reach")
            return
        address, region, _ = claims[id(o)]
        is_at = rg.of(a)
        if address is not None and a != address:
            faults.append(f"{T.show(o)}: at {a:#x}, taken for {address:#x}")
        if address is None and (is_at == "words" or region is not None and is_at != region):
            faults.append(f"{T.show(o)}: at {a:#x} ({is_at}), taken for {region}")
        if address is None and o.op == "st" and a in steady:
            faults.append(f"{T.show(o)}: stores to {a:#x}, taken to stay")
    return execute.Machine(plain.items(bs), entry, clock, watch), faults
