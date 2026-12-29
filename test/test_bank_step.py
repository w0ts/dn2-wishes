"""Bank step in the preset list (csrc/presets/bankstep.c, hooks.S bks_left_hook / bks_right_hook): FUNC + LEFT / RIGHT
steps stock's bank filter A..H, wrapping; SEL BANK's own mode and plain arrows stay stock's (the User, 2026-12-22).
The behaviour is checked on the emulator by scripts/emu_bank_step.py (gate step `bankstep`); these check the sites."""

from __future__ import annotations

import json
import pathlib
import re

from dnfw.waverider import coldfire as CF

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODE = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
HOOKS_S = (ROOT / "csrc/presets/hooks.S").read_text()
SITES = {CF.BKS_LEFT_SITE: (CF.BKS_LEFT_STOCK, "bks_left_hook"), CF.BKS_RIGHT_SITE: (CF.BKS_RIGHT_STOCK, "bks_right_hook")}


def _body(label: str) -> list[str]:
    m = re.search(rf"^{label}:\n(.*?)(?=^\s+\.globl|\Z)", HOOKS_S, re.M | re.S)
    assert m, label
    return [" ".join(line.split("|")[0].split()) for line in m.group(1).splitlines() if line.split("|")[0].strip()]


def test_the_sites_are_stocks_left_and_right_cases():
    # move.b 1434(%a2),%d3 ; beq.w the base handler 0x400b03fe
    for va, (stock, _h) in SITES.items():
        assert stock[:4] == bytes.fromhex("162a059a") and stock[4:6] == bytes.fromhex("6700")
        assert va + 6 + int.from_bytes(stock[6:8], "big") == 0x400B03FE


def test_each_site_enters_its_hook():
    syms = CODE["c_text_symbols"]
    for va, (stock, hook) in SITES.items():
        found = [e for e in CODE["edits"] if e["va"] == va]
        assert len(found) == 1, hex(va)
        assert found[0]["stock"] == stock.hex()
        assert found[0]["new"] == f"4ef9{syms[hook]:08x}4e71"


def test_sel_banks_mode_and_plain_arrows_go_on_as_stock():
    left, right = _body("bks_left_hook"), _body("bks_right_hook")
    assert left[:2] == ["move.b 1434(%a2), %d3", "bne.s 1f"] and "1: jmp 0x400B033C" in left        # the mode: stock's case
    assert right[:2] == ["move.b 1434(%a2), %d3", "bne.s 3f"] and right[-1] == "3: jmp 0x400B0368"
    assert left[2] == "pea -1" and right[2] == "pea 1"
    assert right[right.index("jsr bks_key") + 1:] == ["lea 12(%sp), %sp", "tst.l %d0", "beq.s 4f", "moveq #1, %d3",
                                                       "jmp 0x400B058E", "4: jmp 0x400B03FE", "3: jmp 0x400B0368"]


def test_the_step_wraps_and_skips_all():
    c = (ROOT / "csrc/presets/bankstep.c").read_text()
    assert "return dir > 0 ? 0 : BANKS - 1;" in c and "return (cur + dir + BANKS) % BANKS;" in c and "#define BANKS      8" in c
    nxt = lambda cur, d: (0 if d > 0 else 7) if not 0 <= cur < 8 else (cur + d + 8) % 8   # noqa: E731  (the C, as Python)
    assert [nxt(-1, 1), nxt(-1, -1), nxt(0, -1), nxt(7, 1), nxt(0, 1), nxt(2, -1)] == [0, 7, 7, 0, 1, 1]
    assert "lc_msg_local(note, NOTE_100MS);" in c                              # our message box, never stock's SAY


def _state(lay: dict, name: str) -> bool:
    """(2026-12-27, cfcold) NAME is run-time state: the renderer's .data or BSS, or the cold half's"""
    at = lay[name]
    return (lay["c_data_start"] <= at < lay["c_bss_end"]
            or lay.get("c_cold_rodata_end", 0) <= at < lay.get("c_cold_bss_end", 0))


def test_the_checks_find_the_state():
    lay = CODE["layout"]
    assert _state(lay, "bks_steps")                       # written at run time: .data or BSS, either half


def test_no_other_edit_touches_the_sites():
    spans = [(va, va + len(stock)) for va, (stock, _h) in SITES.items()]
    for e in CODE["edits"]:
        if e["va"] in SITES:
            continue
        lo, hi = e["va"], e["va"] + len(e["new"]) // 2
        assert all(hi <= a or lo >= b for a, b in spans), hex(e["va"])
