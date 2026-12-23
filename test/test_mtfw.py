"""Wishes' place in Multitone's registry: the pinned copies (src/dnfw/multitone) are the Multitone repository's, the
registry is consistent, and the descriptor a build carries (dnfw.multitone.mtfw) passes the kit's check against
Wishes' line."""

from __future__ import annotations

import importlib
import os
import pathlib
import sys

import pytest

from dnfw.multitone import identity as I
from dnfw.multitone import mtfw
from dnfw.multitone import registry as R

PIN = pathlib.Path(mtfw.__file__).resolve().parent
# the Multitone checkout whose registry this build pins: the submodule, or MULTITONE_REPO
REPO = pathlib.Path(os.environ.get("MULTITONE_REPO") or PIN.parents[2] / "third_party" / "multitone")
RUN = frozenset([*range(0, 7), *range(8, 14), *range(17, 21), *range(36, 45), 47, *range(51, 59)])


def test_the_pinned_registry_is_consistent():
    assert R.check(mtfw.registry()) == []


@pytest.mark.parametrize("ours, theirs", [
    ("registry/firmwares.txt", "registry/firmwares.txt"),
    ("registry/formats.txt", "registry/formats.txt"),
    ("registry/lamps.txt", "registry/lamps.txt"),
    ("registry.py", "conformance/mtkit/registry.py"),
])
def test_the_pinned_copies_are_the_multitone_repositorys(ours, theirs):
    if not (REPO / "registry").is_dir():
        pytest.skip("third_party/multitone is empty (git submodule update --init --recursive third_party/multitone)")
    assert (PIN / ours).read_bytes() == (REPO / theirs).read_bytes(), ours


def test_the_kits_reader_reads_the_descriptor():
    """identity.py is the kit's plus the date's writer: the kit's own reader takes what it writes, dated or not"""
    if not (REPO / "conformance" / "mtkit").is_dir():
        pytest.skip("third_party/multitone is empty (git submodule update --init --recursive third_party/multitone)")
    sys.path.insert(0, str(REPO / "conformance"))
    try:
        kit = importlib.import_module("mtkit.identity")
    finally:
        sys.path.pop(0)
    for date in ("", "2026-12-18"):
        d = mtfw.descriptor("2.0.0", RUN, date)
        k = kit.parse(d.pack())
        assert (k.identity.number, k.identity.text(), k.own_types, k.types_run) == \
            (d.identity.number, d.identity.text(), d.own_types, d.types_run)
        assert len(k.opens) == len(d.opens) and len(k.ranges) == len(d.ranges)


def test_the_descriptor_against_the_line():
    reg = mtfw.registry()
    d = mtfw.descriptor("0.72.1", RUN)
    line = reg.firmware(mtfw.WISHES)
    assert (d.identity.brand, d.identity.name) == (line.brand, line.name)
    assert d.own_types == line.types[0]
    for r in d.ranges:
        for sectors in R.DEVICE_SIZES:
            lo, hi = R.Value(r.first_base, r.first).at(sectors), R.Value(r.last_base, r.last).at(sectors)
            assert any(a <= lo and hi <= b for a, b, _ in R.writable(reg, mtfw.WISHES, sectors)), r


def test_every_machine_a_lamp_fills_is_declared():
    """a project with RIFT's machines is this build's own (2026-12-19: it was asked about, MADE WITH WISHES 2.0). Types no engine
    has are not declared: a project with one is another firmware's"""
    from dnfw.engines.machines import FIXED_LAMP_TYPES, GENIE_TYPES, LAMP_TYPES, RIFT_TYPES
    from dnfw.waverider import syngenie
    run = mtfw.types_run()
    assert run == RUN
    assert {*GENIE_TYPES, *RIFT_TYPES, *LAMP_TYPES} == FIXED_LAMP_TYPES
    assert FIXED_LAMP_TYPES | set(syngenie.TYPES) <= run
    assert not run & {45, 46, 48, 49, 50, *range(59, 128)}
    assert I.parse(mtfw.descriptor("2.0.0", date="2026-12-18").pack()).types_run == run


def test_the_version_drops_a_test_suffix():
    assert mtfw.version("0.71.1-lp7\n") == "0.71.1"
    assert I.version_text(mtfw.descriptor("0.71.1-lp7", RUN).identity.version) == "0.71.1"


def test_stage_1s_stock_descriptor_against_line_0():
    """stage 1's stock 1.12, the reference member (the shared-data plan's section 14): registry line 0, STOK"""
    reg = mtfw.registry()
    d = mtfw.stock_descriptor()
    line = reg.firmware(mtfw.STOCK)
    assert (d.identity.number, d.identity.brand, d.identity.name) == (0, line.brand, line.name) == (0, "Elektron", "DN2")
    assert I.version_text(d.identity.version) == "1.12"
    assert d.own_types == line.types[0] == (0, 4) and d.types_run == frozenset(range(5))
    assert d.opens == (I.Opens("Elektron", "DN2", I.pack_version("1.0"), I.pack_version("1.12")),)
    assert sorted(r.format for r in d.ranges) == sorted(line.formats)
    for r in d.ranges:
        for sectors in R.DEVICE_SIZES:
            lo, hi = R.Value(r.first_base, r.first).at(sectors), R.Value(r.last_base, r.last).at(sectors)
            assert any(a <= lo and hi <= b for a, b, _ in R.writable(reg, mtfw.STOCK, sectors)), r
    assert I.parse(d.pack()) == d
