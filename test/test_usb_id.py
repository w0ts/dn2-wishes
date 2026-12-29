"""USB TRANSFER's USB ID is written once on each side, and the three sides agree (docs/design/system/usb-transfer-mode.md
section 2): the firmware (csrc/usbfs/usbxfer.c XF_VID / XF_PID), the web manager (Multitone site/manager/fastlink.js DEVICE)
and the Wishes app (app/crates/wishmidi/src/fastusb.rs FAST_VID / FAST_PID). The pid.codes ID, once granted, changes the
vendor ID in all three; a side left behind fails here."""
from __future__ import annotations

import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def firmware() -> tuple[int, int]:
    s = (ROOT / "csrc/usbfs/usbxfer.c").read_text()
    vid, pid = (int(re.search(rf"#define {n} (0x[0-9A-Fa-f]+)u", s).group(1), 16) for n in ("XF_VID", "XF_PID"))
    dev = re.search(r"static const u8 DEVICE\[18\] = \{([^}]*)\}", s).group(1)
    assert "XF_VID & 0xFFu, XF_VID >> 8, XF_PID & 0xFFu, XF_PID >> 8" in " ".join(dev.split()), "DEVICE must take the ID from XF_VID / XF_PID"
    return vid, pid


def page() -> tuple[int, int] | None:
    p = ROOT / "third_party/multitone/site/manager/fastlink.js"
    if not p.exists():
        return None
    m = re.search(r"export const DEVICE = \{ vendorId: (0x[0-9A-Fa-f]+), productId: (0x[0-9A-Fa-f]+) \};", p.read_text())
    assert m, "fastlink.js: DEVICE not found"
    assert len(re.findall(r"vendorId: 0x", p.read_text())) == 1, "fastlink.js writes the vendor ID more than once"
    return int(m.group(1), 16), int(m.group(2), 16)


def app() -> tuple[int, int]:
    s = (ROOT / "app/crates/wishmidi/src/fastusb.rs").read_text()
    return tuple(int(re.search(rf"pub const {n}: u16 = (0x[0-9A-Fa-f]+);", s).group(1), 16) for n in ("FAST_VID", "FAST_PID"))


def test_the_three_sides_agree():
    fw, web, ap = firmware(), page(), app()
    if web is None:
        pytest.skip("the Multitone submodule is not checked out")
    assert fw == web == ap, f"firmware {fw[0]:04x}:{fw[1]:04x}, page {web[0]:04x}:{web[1]:04x}, app {ap[0]:04x}:{ap[1]:04x}"


def test_the_id_is_the_prototype_or_the_requested_pid_codes_one():
    # 0x1935:0x5758 until pid.codes grants 0x1209:0x5758 (the User's go first: worktree pidcodes/PULL_REQUEST.txt)
    assert firmware() in ((0x1935, 0x5758), (0x1209, 0x5758))
