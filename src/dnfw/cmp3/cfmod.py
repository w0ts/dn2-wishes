"""CMP3's ColdFire module (csrc/cmp3/module.c; kind 3, the hook cflamp.HOOK_CMP3): built for one base (its CF base key),
linked against that base's symbols (a keyed module, dnfw.waverider.cflamp.build).

It rides in the wish-fx lamp (tools/dn2lamps.py pack_fx): LAMPS STATUS op 5 (the DN2's cache check,
cflamp.probe_module) passed on the DN2 on 2026-12-28, which the User made the condition ("Pool only, CMP3 waits").
(2.2.0, POOL22) A lamp carries one kind 3 entry, so module.c is one source of wish-fx's module, with the send FX pages
(dnfw.waverider.cfparts PARTS "wish-fx"): build and part are that module's. scripts/emu_cmp3_pages.py checks it on the
Compressor page."""

from __future__ import annotations

import pathlib

from . import design as D

SRC = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "cmp3" / "module.c"
ENTRY = "cmp3_mod"
SHIP = True                                     # (op 5 passed on the DN2, 2026-12-28): tools/dn2lamps.py packs it into wish-fx


def _hz_table(f) -> str:
    return "{" + ", ".join(str(int(round(f(v)))) for v in range(128)) + "}"


def defines() -> dict[str, str]:
    from ..waverider import pages as PG
    return {"CMP3_DEF": "{" + ", ".join(str(b) for b in D.record_defaults()) + "}",
            "CMP3_REC_BYTES": f"{D.REC_BYTES}u", "CMP3_PAR_WORDS": f"{len(D.PAR_NAMES)}u",
            "REC_BASE": f"{PG.REC_BASE_STOCK:#x}u",
            "CMP3_XLO_HZ": _hz_table(D.xlo_hz), "CMP3_XHI_HZ": _hz_table(D.xhi_hz)}


def build(spec: dict | None = None):
    """wish-fx's module (CMP3's pages in it) for the base of SPEC (default: this tree's) -> (cflamp.Module, its link)"""
    from ..waverider import cfparts
    return cfparts.build("wish-fx", spec)


def part(spec: dict | None = None) -> bytes:
    """that module as the lamp's kind 3 entry's data (cflamp.pack)"""
    from ..waverider import cfparts
    return cfparts.packed("wish-fx", spec)
