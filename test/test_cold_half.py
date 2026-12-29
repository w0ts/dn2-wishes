"""The C link's cold half (2026-12-27, cfcold layer A; docs/design/system/cf-pool.md): cbuild's two regions, cpage.COLD,
the committed cold chunk, the RAM it and the lamps' pool take."""
from __future__ import annotations

import re

import pytest

from dnfw.mods import waverider
from dnfw.patch import cbuild
from dnfw.waverider import cpage, pages

LAY = waverider.SPEC["layout"]


def test_the_regions_lie_in_the_free_cold_ram():
    assert pages.CF_POOL == pages.C_COLD_LOAD + pages.C_COLD_ROOM
    assert 0x467B8684 <= pages.C_COLD_LOAD and pages.CF_POOL + pages.CF_POOL_BYTES <= pages.MDUI_LOAD
    assert pages.MDUI_LOAD + pages.MDUI_ROOM <= pages.C_LOAD


def test_the_linker_script_excludes_the_cold_objects_from_the_resident_rules():
    hot = cbuild.HotLayout(text=("*(.text.a)",), pins=(0,), cold=("*_x_y.o",), cold_base=0x46800000)
    ls = cbuild._linker_script(0x46A40000, hot)
    assert ls.count("EXCLUDE_FILE(*_x_y.o)") == 8                 # .text, .rodata, .data, .bss: both patterns each
    assert ".ctext 0x46800000 :" in ls and "*_x_y.o(.bss .bss.*)" in ls
    assert ls.index("KEEP(*(.text.entry))") < ls.index(".ctext")  # the hot entries are placed first: they win
    assert "EXCLUDE_FILE" not in cbuild._linker_script(0x46A40000, cbuild.HotLayout(text=("*(.text.a)",), pins=(0,)))


def test_a_cold_object_may_not_carry_hot_data():
    hot = cbuild.HotLayout(text=(), pins=(), data=("*_x_y.o(.data .data.*)",), cold=("*_x_y.o",), cold_base=0x46800000)
    with pytest.raises(ValueError, match="hot data"):
        cbuild._linker_script(0x46A40000, hot)
    with pytest.raises(ValueError, match="16 bytes"):
        cbuild._linker_script(0x46A40000, cbuild.HotLayout(text=(), pins=(), cold=("*_x_y.o",), cold_base=0x46800008))


def test_cold_names_objects_and_no_assembly_or_hot_file():
    hot_files = {p.split("(")[0] for p in (*cpage.HOT.text, *cpage.HOT.rodata, *cpage.HOT.data) if not p.startswith("*(")}
    for p in cpage.COLD:
        assert re.fullmatch(r"\*_[a-z0-9]+_[a-z0-9_]+\.o", p), p
        assert p not in hot_files, p
        assert not p.endswith("_hooks.o"), p                       # stock jumps into the hooks, from any context
    assert len(set(cpage.COLD)) == len(cpage.COLD)


def test_the_committed_build_has_its_cold_chunk():
    cc = waverider.SPEC["c_cold_chunk"]
    image = bytes.fromhex(cc["code"])
    assert cc["load"] == LAY["c_cold_load"] == pages.C_COLD_LOAD
    assert len(image) % 4 == 0 and cc["bss"] % 4 == 0 and len(image) + cc["bss"] <= pages.C_COLD_ROOM
    assert cc["load"] < LAY["c_cold_text_end"] <= LAY["c_cold_rodata_end"] <= LAY["c_cold_image_end"]
    assert LAY["c_cold_image_end"] == cc["load"] + len(image)
    assert LAY["c_cold_bss_end"] == LAY["c_cold_image_end"] + cc["bss"]
    assert waverider.chunk_bss(cc["load"]) == cc["bss"]
    assert waverider.c_code_ranges() == [(LAY["c_load"], LAY["c_text_end"]), (LAY["c_cold_load"], LAY["c_cold_text_end"])]


def test_the_loader_places_the_cold_chunk_before_the_renderer():
    loads = [load for load, _code, _what in waverider._chunks()]
    assert loads.index(pages.C_COLD_LOAD) < loads.index(pages.C_LOAD)


def test_the_ram_of_both_halves_and_the_pool_is_declared():
    ext = {(e.start, e.length) for e in waverider.ram()}
    cc = waverider.SPEC["c_cold_chunk"]
    assert (cc["load"], len(cc["code"]) // 2 + cc["bss"]) in ext
    assert (pages.CF_POOL, pages.CF_POOL_BYTES) in ext


def test_no_hot_entry_lies_in_the_cold_half():
    syms = waverider.SPEC["c_text_symbols"]
    for p in cpage.HOT.text:
        m = re.fullmatch(r"\*\(\.text\.(\w+)\)", p)
        if m and m.group(1) in syms:
            assert not pages.C_COLD_LOAD <= syms[m.group(1)] < pages.C_COLD_LOAD + pages.C_COLD_ROOM, m.group(1)
