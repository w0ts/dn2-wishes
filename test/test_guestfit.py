"""A Wishes build is a Multitone guest from 1.1.0 (the User, 2026-12-12): the preflight bounds it by stage 1's
staging split (csrc/multitone/s1.h: the unpacked MAIN OS up to MT1_IMG_MAX, the container up to MT1_CONT_MAX) and
by mt1_slot2_room on the ranges the kit's installer sends, not by the 2 MiB USB upgrade buffer, which keeps binding
a flashed OS (Multitone stage 1, stock, upstream's mods). dnfw.multitone.guestfit, dnfw.safety rule 6.

The limits come from the headers; the kit's own copies (scripts/mt_slot.py, scripts/mt_cli.py) must equal them.
Synthetic containers (an aPLib section 3 of a chosen size) go through the kit's real layout and depacker.
"""
from __future__ import annotations

import struct
import sys

import pytest

from dnfw import safety
from dnfw.codec import aplibpack
from dnfw.multitone import guestfit

MIB = 1 << 20
IMAGE = 0x40000400


def test_limits_come_from_the_headers():
    L = guestfit.limits()
    assert L["MT1_IMG_MAX"] == 5 * MIB and L["MT_IMG_MIN"] == MIB       # stage 1 1.3.0 (the User, 2026-12-27)
    assert L["MT1_IMG_AT"] == L["MT_WIN"] and L["MT1_CONT_AT"] == L["MT_WIN"] + L["MT1_IMG_MAX"]
    assert L["MT1_CONT_MAX"] == L["MT_WIN_END"] - L["MT1_CONT_AT"] == 2 * MIB - 64 * 1024
    assert L["MT1_V2_ROOM"] == L["MT1_CONT_MAX"] - 512
    assert (L["MT_CONT_LO"], L["MT_CONT_HI"], L["MT_RANGES"]) == (0x80000, 0x400000, 4)
    assert guestfit.window_errors(L) == []


def test_the_kit_uses_the_headers_limits():
    assert guestfit.kit_drift() == []
    sys.path.insert(0, str(guestfit.ROOT / "scripts"))
    import mt_cli
    assert mt_cli.ROOM == guestfit.limits()["MT1_CONT_MAX"] - 512 == guestfit.kit().V1_ROOM


def test_a_drifted_kit_is_named(monkeypatch):
    monkeypatch.setattr(guestfit.kit(), "IMG_MAX", 0x200000)
    assert any("mt_slot.IMG_MAX" in d for d in guestfit.kit_drift())


def test_a_broken_window_is_named():
    L = dict(guestfit.limits(), MT1_CONT_MAX=guestfit.limits()["MT1_CONT_MAX"] + 0x20000)
    assert any("past the window" in e for e in guestfit.window_errors(L))


def test_defines_evaluate_like_c(tmp_path):
    h = tmp_path / "x.h"
    h.write_text("#define A 0x10u   /* sixteen */\n#define B (A + 4u)\n#define C (B - 512u)\n"
                 "#define F(x) ((x) + 1)\n#define S S\n")
    defs = guestfit.defines((h,))
    assert guestfit.value("B", defs) == 0x14 and guestfit.value("C", defs) == (0x14 - 512) & 0xFFFFFFFF
    assert "F" not in defs
    with pytest.raises(guestfit.LimitsError):
        guestfit.value("S", defs)
    with pytest.raises(guestfit.LimitsError):
        guestfit.value("MISSING", defs)


def container(img_len: int, tail: int = 4096) -> bytes:
    """an ELE3 container: section 3 (an aPLib stream of IMG_LEN bytes, dest MT_IMAGE), then a section 7 of TAIL"""
    img = bytes(range(256)) * (img_len // 256) + bytes(img_len % 256)
    stream = aplibpack.pack(img)
    sec3 = struct.pack(">II", len(stream), sum(stream) & 0xFFFFFFFF) + stream
    head = 0x20 + 2 * 16
    sec3 += bytes(-len(sec3) % 4)
    hdr = b"ELE3" + struct.pack(">I", 52) + b"0059".ljust(11, b"\0") + b"1.12".ljust(9, b"\0")
    hdr += struct.pack(">I", 2)
    hdr += struct.pack(">4I", 3, head, len(sec3), IMAGE) + struct.pack(">4I", 7, head + len(sec3), tail, 0)
    return hdr + sec3 + bytes(tail)


def _bad(checks):
    return [c.name for c in checks if not c.ok]


def test_over_2_mib_but_inside_the_guest_limits_passes():
    f = guestfit.measure_container(container(3 * MIB))
    assert f.img_len == 3 * MIB and not f.error and f.staged > 0 and len(f.ranges) == 2
    assert f.img_len > safety.USB_UPGRADE_BUFFER
    assert _bad(safety.fit_checks(f, guestfit.limits())) == []


def test_over_5_mib_unpacked_fails():
    f = guestfit.measure_container(container(5 * MIB + 1024))
    assert f.img_len is None and f.error and f.staged == 0
    bad = _bad(safety.fit_checks(f, guestfit.limits()))
    assert any("MT1_IMG_MAX" in n for n in bad) and any("mt1_slot2_room" in n for n in bad)


def test_over_4_mib_and_exactly_5_mib_unpacked_pass():
    for n in (4 * MIB + 512 * 1024, 5 * MIB):
        f = guestfit.measure_container(container(n))
        assert f.img_len == n and _bad(safety.fit_checks(f, guestfit.limits())) == [], n


def test_under_the_image_minimum_fails():
    f = guestfit.measure_container(container(MIB - 256))
    assert any("MT1_IMG_MAX" in n for n in _bad(safety.fit_checks(f, guestfit.limits())))


def test_a_container_over_its_span_fails():
    L = guestfit.limits()
    f = guestfit.Fit(L["MT_CONT_HI"] - L["MT_CONT_LO"] + 1, 3 * MIB, ((0, 64, 0),), 64, 3 * MIB + 64)
    assert any("container fits" in n for n in _bad(safety.fit_checks(f, L)))


def test_a_container_over_the_v1_room_passes_as_v2():
    """stage 1 1.3.0: Wishes 2.1.0's container (2,135,334 B) is over a v1 slot's room (2,031,104 B); format v2, what
    the kit installs, stages only its ranges"""
    L = guestfit.limits()
    assert 2_135_334 > L["MT1_CONT_MAX"] - 512
    f = guestfit.Fit(2_135_334, 4_063_904, ((0, 16336, 0), (0x16D4DC, 639050, 0)), 655388, 4_719_644)
    assert _bad(safety.fit_checks(f, L)) == []


# -- which bound a build answers to: its MTFW descriptor (a line other than 0: a guest) --

def usb_image(packets: int) -> bytes:
    """a SysEx stream with PACKETS data packets, as usb_upgrade_bytes counts them (101 decoded bytes each)"""
    return (b"\xf0\x00\x20\x3c\x10\x00\x7e" + bytes(8) + b"\xf7") * packets


OVER_2_MIB = usb_image(safety.USB_UPGRADE_BUFFER // safety.USB_PACKET_BYTES + 12)   # 1,123 B over


@pytest.fixture
def fits(monkeypatch):
    """guestfit.measure as for a build of 3 MiB unpacked, without a real firmware file"""
    f = guestfit.measure_container(container(3 * MIB))
    monkeypatch.setattr(guestfit, "measure", lambda _b: f)
    return f


def _as(monkeypatch, number):
    ident = None if number is None else guestfit.Identity(number, "w0ts", "Wishes")
    monkeypatch.setattr(guestfit, "identity", lambda _b: ident)


def test_a_guest_over_2_mib_passes_with_the_usb_figure_as_information(monkeypatch, fits):
    _as(monkeypatch, 3)
    checks = safety.size_checks(OVER_2_MIB)
    assert _bad(checks) == []
    names = [c.name for c in checks]
    assert names[0].startswith("build is a Multitone guest") and names[-1].startswith("information: the 2 MiB")
    assert "-1,123" in checks[-1].detail


def test_stage_1_keeps_the_2_mib_bound(monkeypatch, fits):
    _as(monkeypatch, 0)                          # registry line 0: Multitone stage 1, flashed
    assert _bad(safety.size_checks(OVER_2_MIB)) == ["image fits the 2 MiB USB upgrade buffer (no bound in the receiver)"]


def test_a_build_without_a_descriptor_keeps_the_2_mib_bound(monkeypatch, fits):
    _as(monkeypatch, None)
    assert len(_bad(safety.size_checks(OVER_2_MIB))) == 1
    assert _bad(safety.size_checks(usb_image(100))) == []


def test_the_caller_can_name_the_target(monkeypatch, fits):
    _as(monkeypatch, None)
    assert _bad(safety.size_checks(OVER_2_MIB, guestfit.GUEST)) == []
    _as(monkeypatch, 3)
    assert len(_bad(safety.size_checks(OVER_2_MIB, guestfit.OS))) == 1
    with pytest.raises(ValueError):
        safety.size_checks(OVER_2_MIB, "flash")
