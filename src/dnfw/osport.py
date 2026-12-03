"""Stock addresses of OS 1.11 placed in another OS, for upstream's generators that name them (v0.70 merge).

Upstream's in-key generators (`scripts/upstream_inkey/`, w-winter's arpscale and degreetranspose) are
written against a `dnfw.osport` this tree did not have. This is that interface, built on
`scripts/port_os112.py`'s map, measured from the two stock images (nothing remembered):

- `addr(os, va)`: the 1.11 address VA in OS ("1.11": VA itself); code/rodata moves by its region's
  delta only where the code there is the same (port_os112's `Map.code`), BSS moves +0x1000;
- `site(os, va, want, stock, base)`: the 1.11 site VA with its 1.11 bytes WANT -> (its address in OS,
  the bytes STOCK holds there), refused unless those bytes are WANT up to absolute operands that
  themselves translate;
- `render(source, names, os, overrides)`: each `{NAME}` in SOURCE replaced by NAMES[NAME] (OVERRIDES
  first), a stock address placed in OS.

Every refusal is `NotPorted`. The 1.11 and 1.12 images: `00_Resources/00_Firmware/` of this checkout
(Digitone_II_OS1.11_dist.zip, Digitone_II_OS1.12_dist.zip), or DNFW_OS111 / DNFW_OS112.
"""

from __future__ import annotations

import builtins
import functools
import importlib.util
import os as _os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


class NotPorted(Exception):
    """a 1.11 address or site that the map cannot place in the other OS"""


@functools.lru_cache(maxsize=None)
def _port():
    spec = importlib.util.spec_from_file_location("port_os112", ROOT / "scripts" / "port_os112.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@functools.lru_cache(maxsize=None)
def _map(os: str):
    if os != "1.12":
        raise NotPorted(f"no map from 1.11 to {os}")
    fw = ROOT / "00_Resources" / "00_Firmware"
    a = _os.environ.get("DNFW_OS111") or str(fw / "Digitone_II_OS1.11_dist.zip")
    b = _os.environ.get("DNFW_OS112") or str(fw / "Digitone_II_OS1.12_dist.zip")
    P = _port()
    return P.Map(P.section3(a), P.section3(b))


def addr(os: str, va: int) -> int:
    """the 1.11 stock address VA in OS"""
    if os == "1.11":
        return va
    P = _port()
    cls, to = P.classify(_map(os), va)
    if to is None:
        raise NotPorted(f"{va:#010x} is not the same code in {os} ({cls})")
    return to


def site(os: str, va: int, want: bytes, stock: bytes, base: int) -> tuple[int, bytes]:
    """the 1.11 site VA (its 1.11 bytes WANT) -> (its address in OS, STOCK's bytes there)"""
    n = len(want)
    if os == "1.11":
        have = stock[va - base:va - base + n]
        if have != want:
            raise NotPorted(f"{va:#010x}: {have.hex()} is not {want.hex()}")
        return va, want
    m = _map(os)
    if m.a[va - base:va - base + n] != want:
        raise NotPorted(f"{va:#010x}: the 1.11 image does not hold {want.hex()}")
    found = [va + d for d in m._code_delta(va) if m.same(va, va + d, max(n, 1))
             and m.same(va, va + d, max(n, 12))]
    if len(found) != 1:
        raise NotPorted(f"{va:#010x} ({want.hex()}): {len(found)} places in {os}")
    to = found[0]
    if stock[to - base:to - base + n] != m.b[to - base:to - base + n]:
        raise NotPorted(f"{to:#010x}: the image given is not stock {os}")
    return to, bytes(stock[to - base:to - base + n])


class _Names(dict):
    """the names a template reads: OVERRIDES first, an int that is a stock address placed in OS, OS itself"""

    def __init__(self, names: dict, os: str, over: dict):
        super().__init__()
        self.names, self.os, self.over = names, os, over

    def __missing__(self, key):
        if key == "OS":
            v = self.os
        elif key in self.over:
            v = self.over[key]
        elif key in self.names:
            v = self.names[key]
            if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                v = addr(self.os, v)
        elif hasattr(builtins, key):
            return getattr(builtins, key)
        else:
            raise NotPorted(f"{{{key}}}: no such name")
        self[key] = v
        return v


def render(source: str, names: dict, os: str, overrides: dict | None = None) -> str:
    """SOURCE, an f-string template over NAMES (`{FLAG:#x}`, `{LOAD_SITE + 6:#x}`, `{scale_lookup("x", OS)}`),
    filled in with each name it reads OVERRIDES[name], else NAMES[name], a stock address placed in OS
    (`addr`), and OS the OS. Upstream's own templates only, never input."""
    return eval("f" + repr(source), {"__builtins__": builtins}, _Names(names, os, overrides or {}))
