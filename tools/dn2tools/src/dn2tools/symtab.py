"""Names for addresses, both ways, for the shell and the snapshot: `sym NAME|ADDR`, `peek NAME`.

Sources: the build's waverider_code.json (its `layout` words and `c_text_symbols`), only when its code CRC is the
unit's (whycpu.find_code_json), and the stock names this repository measured (symbols.STOCK_NAMES).
"""

from __future__ import annotations

import bisect
import json
import pathlib
import re
from dataclasses import dataclass, field

from . import symbols as S


class UnknownSymbol(ValueError):
    pass


@dataclass(frozen=True)
class SymTable:
    names: dict[str, int] = field(default_factory=dict)
    source: str = "no symbols"
    _addrs: tuple[tuple[int, str], ...] = ()

    @classmethod
    def build(cls, code_json: pathlib.Path | None, source: str) -> "SymTable":
        names: dict[str, int] = {n: a for a, (n, _w) in S.STOCK_NAMES.items()}
        if code_json is not None:
            d = json.loads(pathlib.Path(code_json).read_text())
            names.update({n: a for n, a in d.get("layout", {}).items() if isinstance(a, int)})
            names.update({n: a for n, a in d.get("c_text_symbols", {}).items() if isinstance(a, int)})
        return cls(names, source, tuple(sorted((a, n) for n, a in names.items())))

    def resolve(self, text: str) -> int:
        """'0x4058f8d4', '1234', 'skl_pushes', 'skl_pushes+4' -> the address"""
        m = re.fullmatch(r"\s*([A-Za-z_][\w.]*)\s*(?:([+-])\s*(0x[0-9a-fA-F]+|\d+))?\s*", text)
        if m and not re.fullmatch(r"0[xX][0-9a-fA-F]+", m.group(1)):
            if m.group(1) not in self.names:
                raise UnknownSymbol(f"no symbol {m.group(1)!r} ({self.source}); `sym PART` lists matches")
            off = int(m.group(3), 0) if m.group(3) else 0
            return self.names[m.group(1)] + (-off if m.group(2) == "-" else off)
        try:
            return int(text, 0)
        except ValueError as e:
            raise UnknownSymbol(f"not an address or a symbol: {text!r}") from e

    def name_of(self, addr: int, reach: int = 0x1000) -> str | None:
        """the nearest name at or below ADDR within REACH bytes: 'name' or 'name+0x10'"""
        k = bisect.bisect_right(self._addrs, (addr, "\U0010ffff")) - 1
        if k < 0 or addr - self._addrs[k][0] > reach:
            return None
        a, n = self._addrs[k]
        return n if a == addr else f"{n}+{addr - a:#x}"

    def search(self, part: str, limit: int = 40) -> list[tuple[str, int]]:
        hits = sorted((a, n) for n, a in self.names.items() if part.lower() in n.lower())
        return [(n, a) for a, n in hits[:limit]]
