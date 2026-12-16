"""csrc/usbfs/usbfs.c's PATCH table is the full-speed edit of stock 1.12's UAC2 configuration (0x402fc3c3, 0x148 bytes) and nothing else
(docs/design/system/usb-fs-audio.md section 4 and 14): each byte's high-speed value is stock's own, each full-speed value is the listed one.
(2026-12-05) Its third column, USB CUE's 4 channels at high speed (docs/design/sampling/cue-usb.md section 12), is stock's but for
terminal 5's and AS_GENERAL's channels (2 -> 4) and iso IN 0x83's max packet (56 -> 112).
Needs DT2_SECTIONS (stock's section_3_MAIN_OS.bin)."""
import os
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = 0x40000400
EDITS = {0xA3: 0x88, 0xA4: 0x01, 0xB2: 0x03, 0xE1: 0x88, 0xE2: 0x01, 0x130: 0x40, 0x131: 0x00, 0x13E: 0x40, 0x13F: 0x00}
EDITS4 = {0x44: 0x04, 0xD1: 0x04, 0xE1: 0x70}


def table() -> dict[int, tuple[int, int, int]]:
    """-> {offset: (high speed, full speed, 4 channels)}"""
    text = (ROOT / "csrc/usbfs/usbfs.c").read_text()
    rows = re.findall(r"\{0x([0-9A-F]{3}), \{0x([0-9a-f]{2}), 0x([0-9a-f]{2}), 0x([0-9a-f]{2})\}\}", text)
    assert len(rows) == 11
    return {int(a, 16): (int(h, 16), int(f, 16), int(c, 16)) for a, h, f, c in rows}


def test_patch_table_is_the_listed_edit():
    assert {a: f for a, (h, f, _c) in table().items() if f != h} == EDITS


def test_four_channel_column_is_the_listed_edit():
    assert {a: c for a, (h, _f, c) in table().items() if c != h} == EDITS4


def test_high_speed_values_are_stock_s():
    p = pathlib.Path(os.environ.get("DT2_SECTIONS", "")) / "section_3_MAIN_OS.bin"
    if not p.exists():
        pytest.skip("DT2_SECTIONS: stock 1.12's section 3 not available")
    cfg = p.read_bytes()[0x402FC3C3 - BASE:0x402FC3C3 - BASE + 0x148]
    for at, (hs, _fs, _c4) in table().items():
        assert cfg[at] == hs
