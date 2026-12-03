"""csrc/usbfs/usbfs.c's PATCH table is the full-speed edit of stock 1.12's UAC2 configuration (0x402fc3c3, 0x148 bytes) and nothing else
(docs/design/system/usb-fs-audio.md section 4 and 14): each byte's high-speed value is stock's own, each full-speed value is the listed one.
Needs DT2_SECTIONS (stock's section_3_MAIN_OS.bin)."""
import os
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = 0x40000400
EDITS = {0xA3: 0x88, 0xA4: 0x01, 0xB2: 0x03, 0xE1: 0x88, 0xE2: 0x01, 0x130: 0x40, 0x131: 0x00, 0x13E: 0x40, 0x13F: 0x00}


def table() -> dict[int, tuple[int, int]]:
    text = (ROOT / "csrc/usbfs/usbfs.c").read_text()
    rows = re.findall(r"\{0x([0-9A-F]{3}), 0x([0-9a-f]{2}), 0x([0-9a-f]{2})\}", text)
    return {int(a, 16): (int(f, 16), int(h, 16)) for a, f, h in rows}


def test_patch_table_is_the_listed_edit():
    assert {a: f for a, (f, _h) in table().items()} == EDITS


def test_high_speed_values_are_stock_s():
    p = pathlib.Path(os.environ.get("DT2_SECTIONS", "")) / "section_3_MAIN_OS.bin"
    if not p.exists():
        pytest.skip("DT2_SECTIONS: stock 1.12's section 3 not available")
    cfg = p.read_bytes()[0x402FC3C3 - BASE:0x402FC3C3 - BASE + 0x148]
    for at, (fs, hs) in table().items():
        assert cfg[at] == hs and fs != hs
