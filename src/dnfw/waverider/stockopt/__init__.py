"""DN2_STOCKOPT: faster code for Elektron's stock machines on the SHARC, its output equal to stock's word for word
(docs/research/sharc/stockopt-brief.md; CLAUDE.md, "Elektron's own DSP code").

The build switch is the environment variable `DN2_STOCKOPT`, a comma-separated list of saving names
(`DN2_STOCKOPT=fmtone-mix,swarm-osc`). Unset: every saving of `DEFAULT` (2026-12-25, for 2.1). Set but empty (`DN2_STOCKOPT=`): no
saving, and section 7 is byte-identical to the build without this module. An unknown name is refused, never ignored.

Each saving lives in its own module of this package and declares `SAVINGS = {name: Saving(...)}`; the package finds them
itself, so a new saving adds a module and touches nothing shared. A saving is a list of in-place rewrites of stock code:
`Patch(sw, stock, new)`, the bytes in load (memory) order, `new` exactly as long as `stock`. The build checks every site
against stock's bytes before it writes it, and that no two rewrites overlap. `broken` is the same saving deliberately wrong
(scripts/stockopt_proof.py's control: its output must differ from stock's, so a pass is known to run the new code).
"""

from __future__ import annotations

import importlib
import os
import pkgutil
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

ENV = "DN2_STOCKOPT"
DEFAULT = ("fmtone-mix", "fmtone-op2", "swarm-osc", "wave-osc", "drum-fold")      # an ordinary build's


class StockOptError(ValueError):
    pass


@dataclass(frozen=True)
class Patch:
    sw: int                 # the first short word rewritten (L1 code 0x1c...., or L2 code 0xb8....)
    stock: bytes            # stock's bytes there, load order
    new: bytes              # the rewrite, as long as STOCK

    def __post_init__(self) -> None:
        if len(self.new) != len(self.stock) or not self.stock or len(self.stock) % 2:
            raise StockOptError(f"sw {self.sw:#x}: {len(self.new)} new bytes for {len(self.stock)} stock bytes")

    @property
    def end(self) -> int:
        return self.sw + len(self.stock) // 2


@dataclass(frozen=True)
class Span:
    """new code (or tables) of a saving, loaded where stock loads nothing: L1 block 1's region (dnfw.waverider.dsp.REGION, as
    sw = DM byte / 2) or L2 (sw 0xb8...., in dsp's L2 window). The build refuses one that is not free (stock's blocks, the
    region's bounds, every area of ours: dsp.regions)"""
    what: str
    sw: int
    code: bytes             # load order, an even number of bytes

    def __post_init__(self) -> None:
        if not self.code or len(self.code) % 2:
            raise StockOptError(f"{self.what}: {len(self.code)} bytes is not whole short words")


@dataclass(frozen=True)
class Saving:
    what: str                                       # one line: what it changes
    patches: Callable[[], list[Patch]]
    broken: Callable[[], list[Patch]] | None = None
    spans: Callable[[], list[Span]] | None = None   # its own code, if it does not fit in stock's place
    # 2026-12-25: where scripts/stockopt_proof.py compares the machine state with stock's (stock addresses outside every
    # rewrite that both images reach at the same point; default: each rewrite's end), and what may differ there:
    # {name: reason} (scripts/stockopt_exits.py names: a register, "MRF", "mem below I7", "mem")
    exits: Callable[[], tuple[int, ...]] | None = None
    declared: Mapping[str, str] = field(default_factory=dict)


def savings() -> dict[str, Saving]:
    """every saving of the package's modules, by name"""
    out: dict[str, Saving] = {}
    for mod in sorted(m.name for m in pkgutil.iter_modules(__path__)):
        for name, saving in getattr(importlib.import_module(f"{__name__}.{mod}"), "SAVINGS", {}).items():
            if name in out:
                raise StockOptError(f"saving {name} is declared twice")
            out[name] = saving
    return out


def chosen(value: str | None = None) -> tuple[str, ...]:
    """the names DN2_STOCKOPT (or VALUE) asks for, in the order given (DEFAULT when it is not set); an unknown name is refused"""
    text = os.environ.get(ENV, ",".join(DEFAULT)) if value is None else value
    names = tuple(dict.fromkeys(x.strip() for x in text.split(",") if x.strip()))
    if names:
        known = savings()
        unknown = [n for n in names if n not in known]
        if unknown:
            raise StockOptError(f"{ENV}: no saving named {', '.join(unknown)} (known: {', '.join(sorted(known)) or 'none'})")
    return names


def patches(names: tuple[str, ...] | None = None, *, broken: tuple[str, ...] = ()) -> list[Patch]:
    """the rewrites of NAMES (default: DN2_STOCKOPT's), sorted, checked not to overlap; the names in BROKEN take their
    deliberately wrong variant (the proof's control)"""
    names = chosen() if names is None else names
    known = savings()
    out: list[Patch] = []
    for n in names:
        s = known.get(n)
        if s is None:
            raise StockOptError(f"no saving named {n}")
        if n in broken and s.broken is None:
            raise StockOptError(f"saving {n} has no broken variant")
        out += (s.broken if n in broken else s.patches)()
    out.sort(key=lambda p: p.sw)
    for a, b in zip(out, out[1:]):
        if b.sw < a.end:
            raise StockOptError(f"rewrites at sw {a.sw:#x} and {b.sw:#x} overlap")
    return out


def spans(names: tuple[str, ...] | None = None) -> list[Span]:
    """the code spans of NAMES (default: DN2_STOCKOPT's), named after their saving"""
    names = chosen() if names is None else names
    known = savings()
    out: list[Span] = []
    for n in names:
        s = known[n]
        out += [Span(f"DN2_STOCKOPT {n}: {x.what}", x.sw, x.code) for x in (s.spans() if s.spans else [])]
    return out


def exits(names: tuple[str, ...]) -> tuple[int, ...]:
    """the addresses where the proof compares the state of NAMES' rewrites with stock's, each outside every rewrite"""
    known = savings()
    out: set[int] = set()
    for n in names:
        s = known[n]
        out |= set(s.exits()) if s.exits else {p.end for p in s.patches()}
    rewrites = patches(names)
    inside = sorted(x for x in out if any(p.sw <= x < p.end for p in rewrites))
    if inside:
        raise StockOptError(f"exits {', '.join(hex(x) for x in inside)} are inside a rewrite: stock never runs there")
    return tuple(sorted(out))


def load_address(sw: int) -> int:
    """a code short word's load address in the boot stream (dnfw.waverider.dsp's mapping)"""
    from .. import dsp                          # noqa: PLC0415 (dsp imports this package)
    return dsp.l2_sw_to_load(sw) if sw >= dsp.L2_SW else dsp.sw_to_load(sw)


def apply(stock: bytes, out: bytearray, rewrites: list[Patch]) -> None:
    """write REWRITES into OUT (a stream built on STOCK), each site first checked against STOCK's bytes and against OUT's
    (so a site the build has already rewritten for something else is refused)"""
    from ...image import bootstream              # noqa: PLC0415
    for p in rewrites:
        at = load_address(p.sw)
        if bootstream.read_span(stock, at, len(p.stock)) != p.stock:
            raise StockOptError(f"sw {p.sw:#x} is not the stock code this rewrite expects")
        if bootstream.read_span(bytes(out), at, len(p.stock)) != p.stock:
            raise StockOptError(f"sw {p.sw:#x} is already rewritten by the build")
        bootstream.write_span(out, at, p.new)


def stream(stock: bytes, names: tuple[str, ...], *, broken: tuple[str, ...] = ()) -> bytes:
    """stock section 7 with NAMES' rewrites and code spans and nothing else (scripts/stockopt_proof.py runs it against stock;
    the build checks the spans' room, dsp.section7)"""
    from ...image import bootstream              # noqa: PLC0415
    added = spans(names)
    out = bytearray(bootstream.insert_before_final(stock, b"".join(bootstream.block(load_address(x.sw), x.code)
                                                                   for x in added)) if added else stock)
    apply(stock, out, patches(names, broken=broken))
    return bytes(out)
