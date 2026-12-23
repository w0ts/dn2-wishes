"""(2026-12-17, load-2.0 cut 3) the audio interrupt's routines at fixed addresses: cpage.HOT.pins puts every hot entry
at its own offset from __hot_start, the link fails when one grows past the next pin (an ASSERT in the linker script),
and cbuild checks after the link that each entry and its routine start at the pin. Here: the generated code holds the
pinned layout, the script carries one ASSERT and one assignment per pin, and the after-link check names what moved."""

from __future__ import annotations

import json
import pathlib

from dnfw.patch import cbuild
from dnfw.waverider import cpage

ROOT = pathlib.Path(__file__).resolve().parent.parent



def _code() -> dict:
    return json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())


def test_every_hot_entry_has_a_pin():
    assert len(cpage.HOT.pins) == len(cpage.HOT.text)
    assert cpage.HOT.pins[0] == 0 and list(cpage.HOT.pins) == sorted(set(cpage.HOT.pins))


def test_the_generated_code_is_the_pinned_layout():
    lay = _code()["layout"]
    assert lay["c_hot_offsets"] == list(cpage.HOT.pins)


def test_pinned_routines_start_at_their_pins():
    code = _code()
    syms, start = code["c_text_symbols"], code["layout"]["c_hot_start"]
    seen = 0
    for p, off in zip(cpage.HOT.text, cpage.HOT.pins):
        if p.startswith("*(.text.") and p[8:-1] in syms:
            assert syms[p[8:-1]] == start + off, p
            seen += 1
    assert seen >= 39, seen                     # (2.0: 39 of the 48; the others are assembly files or not linked)


def test_the_script_asserts_every_pin():
    s = cbuild._linker_script(0x46A40000, cpage.HOT)
    for i, off in enumerate(cpage.HOT.pins):
        assert f"ASSERT(. <= __hot_start + 0x{off:x}," in s and f". = __hot_start + 0x{off:x}; __hot_{i} = .;" in s


def test_after_link_check_names_what_moved():
    hot = cbuild.HotLayout(text=("*(.text.a)", "*(.text.b)"), pins=(0, 0x40))
    good = {"__hot_start": 0x1000, "__hot_0": 0x1000, "__hot_1": 0x1040, "a": 0x1000, "b": 0x1040}
    assert cbuild.hot_pin_error(hot, good) is None
    assert "hot entry 1" in cbuild.hot_pin_error(hot, {**good, "__hot_1": 0x1050})
    assert "b is at 0x1044" in cbuild.hot_pin_error(hot, {**good, "b": 0x1044})


def test_bad_pins_refused():
    for pins in ((0,), (0x10, 0x20), (0, 0x21), (0, 0)):
        hot = cbuild.HotLayout(text=("*(.text.a)", "*(.text.b)"), pins=pins)
        try:
            cbuild._linker_script(0, hot)
        except ValueError:
            continue
        raise AssertionError(pins)


def test_rodata_data_offsets_in_their_window():
    """(2026-12-22, cfcpu2 data packing) .rodata / .data placed at an offset into their 2 KiB window, not re-aligned"""
    s = cbuild._linker_script(0x46A40000, cpage.HOT)
    ro, da = cpage.HOT.rodata_at, cpage.HOT.data_at
    assert ro and da
    assert f".rodata (ALIGN(. - 0x{ro:x}, 0x800) + 0x{ro:x}) : {{" in s
    assert f".data (ALIGN(. - 0x{da:x}, 0x800) + 0x{da:x}) : {{" in s
    plain = cbuild._linker_script(0, cbuild.HotLayout(text=("*(.text.a)",)))
    assert ".rodata : ALIGN(2048) {" in plain and ".data : ALIGN(2048) {" in plain
    for ro, da in ((8, 0), (0, 0x800), (-16, 0)):
        try:
            cbuild._linker_script(0, cbuild.HotLayout(text=("*(.text.a)",), rodata_at=ro, data_at=da))
        except ValueError:
            continue
        raise AssertionError((ro, da))
