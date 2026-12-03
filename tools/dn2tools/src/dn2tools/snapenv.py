"""Build the snapshot's Env and the shell's Session for a channel: identity, the matching symbol file, layouts, regions."""

from __future__ import annotations

import json
import pathlib

from . import collectors as C
from . import layouts as L
from . import whycpu as W
from .session import Session
from .snapshot import Env
from .symtab import SymTable

REPO = pathlib.Path(__file__).resolve().parents[4]


def default_hints() -> list[pathlib.Path]:
    return [REPO / "src" / "dnfw" / "mods", REPO / "scratch" / "flash"]


def build_env(ch, ours: list[pathlib.Path] | None = None, layout_file: str | None = None, layouts_file: str | None = None,
              regions_file: str | None = None, profile_s: float = 0.0, link_samples: int = 5,
              link_gap_s: float = 0.2) -> Env:
    """the symbol file is picked by the unit's code CRC (never otherwise); `layout_file` (a waverider_code.json) is
    used as given, and said so"""
    try:
        ident = ch.identity()
    except Exception as e:  # BUILDINFO may be down: the snapshot's buildinfo collector will say so
        ident, why = None, f"no identity ({type(e).__name__}: {e})"
    else:
        why = ""
    if layout_file:
        code, line = pathlib.Path(layout_file), f"{layout_file} used as given (NOT checked against the unit's CRC)"
    else:
        code, line = W.find_code_json(ident, ours or default_hints())
        line = line or why
    layout = json.loads(code.read_text()).get("layout", {}) if code else {}
    syms = SymTable.build(code, line)
    return Env(ch, syms, L.load(layouts_file), C.load_regions(regions_file), layout, str(code) if code else None, line,
               profile_s, link_samples, link_gap_s)


def session_of(env: Env) -> Session:
    return Session(env.ch, env.syms, env.layouts)
