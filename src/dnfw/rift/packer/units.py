# SPDX-License-Identifier: AGPL-3.0-or-later
"""The genie units that are packed: genie.unit gives their text through here. Packing FASCIA takes a minute or two, so its result
is kept beside this file (kept/<slug>.asm) under a key made of the text that goes in, the plan and the packer's own source: a unit
that is not the one kept is packed again on the spot. `python -m dnfw.rift.packer.units` (PYTHONPATH=src) writes the kept ones."""
from __future__ import annotations

import functools
import hashlib
import pathlib

from . import flow as F
from .unit import Plan, pack

HERE = pathlib.Path(__file__).resolve().parent
# FASCIA's loops of more than 6 operations are not put twice: its code must not outgrow the program's own (MOST), or its voices'
# state has no room beside it in the L2 pool and goes to DDR (measured on the runner: a default block 6 % cheaper instead of a quarter)
MOST = {"FASCIA": 41_702, "CONTOUR": 4_656}        # bytes of the units before they were packed
PLANS: dict[str, Plan] = {"FASCIA": Plan(tries=100, hot_tries=2500, twice=6), "CONTOUR": Plan(tries=300, hot_tries=5000)}
STEADY = (0x200000, 0x30000000)                    # stock's words and the walk's: nobody but the unit writes them in its block
READ_PAST = {"FASCIA": 1}                          # a loop that loads ahead reads this many words behind the coefficients (unused)


def windows(name: str) -> F.Regions:
    """the unit's address windows at the link addresses (flow.Regions; audit.py holds its text to them). The walk hands it no register and
    reads none after it (walk.py, the genie's contract)"""
    from .. import genie as GN
    e, L = GN.ENGINES[name], GN.layout(name)
    a0, hot, tables = (GN.area_link(j) for j in range(3))
    first = min(a for a in L.A.values() if a >= hot)
    past = L.rets + 4 * READ_PAST.get(name, 0)
    late = L.T if name == "FASCIA" else past       # (its coefficients and late words, behind the arrays)
    spans = [(first, late, "arrays"), (late, past, "coeffs"), (a0, a0 + GN.VOICES * e.stride, "voice"),
             (a0 + GN.VOICES * e.stride, a0 + GN.VOICES * e.stride + max(e.cold_bytes, 4), "cold"),
             (tables, tables + len(GN.tables_of(name)), "tables"), (*STEADY, "stock")]
    if e.ddr:
        spans.append((GN.area_link(3), GN.area_link(3) + GN.VOICES * e.ddr, "lines"))
    return F.Regions(((hot, first), (past, L.rets_end if name == "FASCIA" else L.fl.rets_end)),
                     tuple(s for s in spans if s[0] < s[1]), (STEADY,), takes=frozenset())


@functools.lru_cache(maxsize=1)
def _source() -> bytes:
    return b"".join(p.read_bytes() for p in sorted(HERE.glob("*.py")) if p.name not in ("audit.py", "execute.py"))


def key(name: str, text: str) -> str:
    return hashlib.sha256(_source() + repr((name, PLANS[name])).encode() + text.encode()).hexdigest()


def kept(name: str) -> pathlib.Path:
    return HERE / "kept" / f"{name.lower()}.asm"


@functools.lru_cache(maxsize=8)
def packed(name: str, text: str, entry: str, near: bool) -> str:
    """the unit's TEXT (at the link addresses) packed"""
    head = f"// key {key(name, text)}\n"
    if kept(name).exists():
        was = kept(name).read_text(encoding="utf-8")
        if was.startswith(head):
            return was[len(head):]
    return pack(text, entry, windows(name), near, PLANS[name])


def main() -> int:
    from .. import genie as GN
    for name in PLANS:
        text = GN.emit(name).text
        out = packed(name, text, GN.entry_label(name), GN.ENGINES[name].near_jumps)
        kept(name).parent.mkdir(exist_ok=True)
        kept(name).write_text(f"// key {key(name, text)}\n{out}", encoding="utf-8", newline="\n")
        print(f"{name}: {sum(ln.startswith('      ') for ln in out.splitlines())} instructions, before "
              f"{sum(ln.startswith('      ') for ln in text.splitlines())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
