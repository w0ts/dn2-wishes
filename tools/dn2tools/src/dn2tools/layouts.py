"""Named struct / field layouts for decoding PEEKed memory: a small table, extensible.

data/layouts.json holds the built-in ones; `--layouts FILE` (or the shell's `layouts load FILE`) adds more:

    {"NAME": {"at": "symbol-or-0xADDR", "fields": [["field", offset, "u8|u16|u32|i32"], ...]},
     "NAME": {"symbols": [["symbol", "u32"], ...]}}          words that live at separate symbols

A "frame ring" or a voice cell joins by one entry here (nothing else changes); their offsets are not guessed.
"""

from __future__ import annotations

import json
import pathlib
import struct
from collections.abc import Callable
from dataclasses import dataclass
from importlib import resources

FMT = {"i8": ("b", 1), "u8": ("B", 1), "u16": ("H", 2), "u32": ("I", 4), "i32": ("i", 4)}


@dataclass(frozen=True)
class Layout:
    name: str
    at: str | None
    fields: tuple[tuple[str, int, str], ...] = ()
    symbols: tuple[tuple[str, str], ...] = ()

    @property
    def size(self) -> int:
        return max((o + FMT[f][1] for _n, o, f in self.fields), default=0)


def parse(table: dict) -> dict[str, Layout]:
    out: dict[str, Layout] = {}
    for name, d in table.items():
        if not isinstance(d, dict) or not ("fields" in d or "symbols" in d):
            raise ValueError(f"layout {name!r}: needs 'fields' (with 'at') or 'symbols'")
        fields = tuple((str(n), int(o), str(f)) for n, o, f in d.get("fields", []))
        syms = tuple((str(n), str(f)) for n, f in d.get("symbols", []))
        for fmt in [f for _n, _o, f in fields] + [f for _s, f in syms]:
            if fmt not in FMT:
                raise ValueError(f"layout {name!r}: unknown format {fmt!r} (one of {', '.join(FMT)})")
        if fields and not d.get("at"):
            raise ValueError(f"layout {name!r}: fields need 'at'")
        out[name] = Layout(name, d.get("at"), fields, syms)
    return out


def load(extra: str | pathlib.Path | None = None) -> dict[str, Layout]:
    table = json.loads((resources.files("dn2tools") / "data" / "layouts.json").read_text())
    if extra:
        table.update(json.loads(pathlib.Path(extra).read_text()))
    return parse(table)


def decode_at(lay: Layout, read: Callable[[int, int], bytes], resolve: Callable[[str], int],
              base: int | None = None) -> list[tuple[str, int, int]]:
    """read the layout with READ(address, length); BASE overrides 'at' -> [(field, address, value)]"""
    out: list[tuple[str, int, int]] = []
    if lay.fields:
        at = resolve(lay.at) if base is None else base
        raw = read(at, lay.size)
        for n, o, f in lay.fields:
            c, w = FMT[f]
            out.append((n, at + o, struct.unpack(">" + c, raw[o:o + w])[0]))
    for n, f in lay.symbols:
        c, w = FMT[f]
        a = resolve(n)
        out.append((n, a, struct.unpack(">" + c, read(a, w))[0]))
    return out


def decode(lay: Layout, read: Callable[[int, int], bytes], resolve: Callable[[str], int],
           base: int | None = None) -> dict[str, int]:
    return {n: v for n, _a, v in decode_at(lay, read, resolve, base)}
