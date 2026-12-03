"""Moving the parameter table: the site lists, and what the copy must preserve.

The relocation is built to degrade gracefully -- a base it failed to find keeps
reading a table that is still there and still correct -- which is exactly why
its completeness has to be asserted somewhere that fails loudly. The emulator
answers the behavioural half (`scripts/emu_table_watch.py` watches the old
range for reads); this answers the arithmetic half, against the real image.
"""

import pathlib
import struct

import pytest

from dnfw.cli.files import read_image
from dnfw.firmware.load import load
from dnfw.patch import paramtable

ROOT = pathlib.Path(__file__).resolve().parent.parent
STOCK_112 = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip"   # (2026-11-14: the table is 1.12's)
MAIN_OS, BASE = 3, 0x40000400
UNIQUE = 40                                  # a record's field +40: a key (unique per record)


@pytest.fixture(scope="module")
def stock():
    if not STOCK_112.exists():
        pytest.skip("Digitone II 1.12 is not in 00_Resources")
    return load(read_image(STOCK_112)).container.find(MAIN_OS).unpack()


def test_the_site_counts_are_what_was_measured(stock):
    assert len(paramtable.base_sites(stock, BASE)) == sum(paramtable.EXPECTED_BASES.values())
    assert len(paramtable.bound_sites(stock, BASE)) == paramtable.EXPECTED_BOUNDS


def test_the_companion_table_has_no_base_to_move(stock):
    """Its initialiser is unrolled: every entry's address is its own literal.

    Six literals mention entry 0, which is what a search for one base finds and
    what this project recorded for a day. There are 902, covering every entry
    from 0 to 320 with no gaps -- so patching the six moves the accessor and
    leaves the initialiser writing where the table used to be.
    """
    found = paramtable.runtime_literals(stock, BASE)
    assert len(found) == paramtable.EXPECTED_RUNTIME
    covered = {(struct.unpack_from(">I", stock, va - BASE)[0] - paramtable.RUNTIME)
               // paramtable.RUNTIME_STRIDE for va in found}
    assert covered == set(range(paramtable.RUNTIME_ENTRIES))


def test_every_site_holds_what_it_is_asserted_to_hold(stock):
    for site in paramtable.base_sites(stock, BASE) + paramtable.bound_sites(stock, BASE):
        assert struct.unpack_from(">I", stock, site.va - BASE)[0] == site.was


def test_relocating_changes_only_those_sites(stock):
    buf = bytearray(stock)
    sites = paramtable.relocate(buf, BASE, table_va=0x46900000, added=10)
    changed = {i for i in range(len(stock)) if stock[i] != buf[i]}
    covered = {site.va - BASE + k for site in sites for k in range(site.width)}
    assert changed <= covered


def test_the_bound_grows_by_exactly_the_records_added(stock):
    buf = bytearray(stock)
    for site in paramtable.relocate(buf, BASE, table_va=0x46900000, added=10):
        if site.what.startswith("bound"):
            assert site.now - site.was == 10


def test_the_three_excluded_sites_are_not_this_bound(stock):
    """Each steps `d2` by 20 up to 320 -- sixteen iterations of something else.

    The counter is stepped a few instructions before the compare rather than
    immediately before it, so the window is what identifies them.
    """
    for va in paramtable.NOT_THE_BOUND:
        at = va - BASE
        assert stock[at:at + 2] == b"\x0c\x82"                        # cmpil #,%d2
        assert b"\x06\x82\x00\x00\x00\x14" in stock[at - 20:at]       # addil #20,%d2


def test_the_unidentified_id_stays_unique(stock):
    """Field +40 is a key: 320 distinct values, no duplicates, no -1."""
    used = {struct.unpack_from(">I", stock, paramtable.TABLE - BASE
                               + paramtable.RECORD * i + UNIQUE)[0]
            for i in range(paramtable.COUNT)}
    assert len(used) == paramtable.COUNT


def test_the_slot_filing_loop_keeps_its_bound(stock):
    """`param_set_tables_build` files by value slot into 101-entry tables.

    Raising its bound registers LFO4's slots 101-108 thirty-two bytes past the
    end of three of them, and the byte after the first is the filter table the
    same routine zeroes two calls earlier. It boots and it draws.
    """
    va = 0x400DC954
    assert va in paramtable.NOT_THIS_TIME
    at = va - BASE
    assert stock[at:at + 6] == b"\x0c\x82\x00\x00\x01\x41"          # cmpil #321,%d2
    assert stock[at - 4:at] == b"\x45\xea\x00\x3c"                  # lea %a2@(60),%a2
    assert all(site.va - 2 != va for site in paramtable.bound_sites(stock, BASE))


def test_the_three_slot_tables_are_101_entries_and_adjacent(stock):
    """404 bytes each, and the filter table begins at the end of the first."""
    zeroed = {0x42C65B3C: 0x194, 0x42C657AC: 0x194, 0x42C659A8: 0x194,
              0x42C65CD0: 0x48}
    for base_va, size in zeroed.items():
        pea = b"\x48\x78" + struct.pack(">H", size) + b"\x48\x79" + struct.pack(">I", base_va)
        assert pea in stock, f"{base_va:#010x} is not zeroed with {size} bytes"
    assert 0x42C65B3C + 0x194 == 0x42C65CD0
    assert 0x42C659A8 + 0x194 == 0x42C65B3C


def test_the_scans_stop_at_the_firmware_s_own_image(stock):
    """A build's content is longer than stock: the appended area follows.

    `lfo4_comp_stub` compares against `LFO4_ENTRY0`, which is 321, and
    assembles to the very `cmpil #321` this module hunts for. Two of those in
    the appended area turned a 53-site list into a 55-site one. Scanning past
    the firmware's last byte finds this project's own constants.
    """
    tail = bytes(stock) + b"\x00" * 64 + b"\x0c\x80\x00\x00\x01\x41" * 2
    assert len(paramtable.bound_sites(tail, BASE)) == paramtable.EXPECTED_BOUNDS
    assert len(paramtable.base_sites(tail, BASE)) == sum(paramtable.EXPECTED_BASES.values())
    assert paramtable.STOCK_END == BASE + len(stock)


def test_live_base_is_where_the_builds_accessors_read(stock):
    """emu_fine_swap / emu_encoder_trace read records out of RAM where the build's accessors do (2026-11-16):
    stock's base on stock, lfo4's 0x468fffcc once relocated, and a build reading two tables refused."""
    assert paramtable.live_base(stock, stock, BASE) == 0x401F83A4
    buf = bytearray(stock)
    paramtable.relocate(buf, BASE, table_va=0x46900000, added=10)
    assert paramtable.live_base(stock, bytes(buf), BASE) == 0x46900000 - 60 + 8 == 0x468FFFCC
    half = bytearray(stock)
    site = paramtable.base_sites(stock, BASE)[0]
    struct.pack_into(">I", half, site.va - BASE, site.was + 0x46900000 - paramtable.TABLE)
    with pytest.raises(paramtable.TableError):
        paramtable.live_base(stock, bytes(half), BASE)
