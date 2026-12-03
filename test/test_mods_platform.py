"""The platform: one loader and one appended area, shared by lfowaves and bootscreen (and lfo4, removed 2026-11-29)."""

import itertools
import pathlib

import pytest

from dnfw.mods import ModError, check_compatible, platform
from dnfw.patch import area

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = platform.BASE
STOCK_SYX = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip"  # the shipping build targets 1.12 (docs/design/system/os112-port.md)
STOCK_111 = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip"  # (PR #2: 1.11 kept working beside 1.12)
STOCK_112 = STOCK_SYX

pytestmark = pytest.mark.skipif(not STOCK_SYX.exists(), reason="no stock 1.12 image")


@pytest.fixture(scope="module")
def firmware():
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    return load(read_image(STOCK_SYX))


@pytest.fixture(scope="module")
def stock(firmware):
    return firmware.container.find(3).unpack()


def _apply(firmware, order):
    from dnfw.cli.mods import _staged
    from dnfw.mods import bootscreen, lfowaves
    mark = [bootscreen.image_from_pixels({(x, x // 2) for x in range(128)})]
    run = {"lfowaves": lfowaves.apply,
           "bootscreen": lambda f: bootscreen.apply(f, mark)}
    payloads = {}
    for mid in order:
        payloads.update(run[mid](_staged(firmware, payloads)).payloads)
    return payloads[3]


def test_split_join_round_trip(stock):
    chunks = [(b"BOOT", b"abc"), (area.CODE, area.CodeChunk(0x46700000, b"\x4e\x75").pack())]
    out = platform.join(stock, chunks)
    base, back = platform.split(out)
    assert base == platform.join(stock, [])[:len(stock)]
    assert [c for c, _ in back] == [b"BOOT", area.CODE]
    assert platform.add(out, []) == out


def test_refuses_an_unknown_tail(stock):
    with pytest.raises(ModError, match="not the platform loader"):
        platform.split(stock + bytes(16))


def test_refuses_overlapping_code_chunks(stock):
    a = area.CodeChunk(0x46800000, bytes(8), bss=8).pack()
    b = area.CodeChunk(0x46800008, bytes(8)).pack()
    with pytest.raises(ModError, match="overlap at run time"):
        platform.join(stock, [(area.CODE, a), (area.CODE, b)])


def test_refuses_data_past_the_window(stock):
    with pytest.raises(ModError, match="past the data window"):
        platform.join(stock, [(b"ANIM", bytes(platform.DATA_LIMIT - platform.RUNTIME_VA))])


def test_data_chunks_go_first(stock):
    code = area.CodeChunk(0x46800000, bytes(64)).pack()
    _, back = platform.split(platform.join(stock, [(area.CODE, code), (b"BOOT", b"x")]))
    assert [c for c, _ in back] == [b"BOOT", area.CODE]


def test_an_edit_in_a_displaced_site_lands_on_the_copy(stock):
    site = 0x400372DA
    replay = bytes(stock[site - BASE:site - BASE + 10])
    code = area.CodeChunk(0x46780000, bytes(16) + replay).pack()
    chunks = [(area.CODE, code), platform.displace(site, 10, 0x46780010)]
    content = bytearray(stock)
    platform.write(content, chunks, site + 9, b"\x41", b"\x4b")
    assert content == stock
    moved = area.CodeChunk.unpack(chunks[0][1]).image
    assert moved[16 + 9] == 0x4B and moved[16:25] == replay[:9]
    with pytest.raises(ModError, match="straddles"):
        platform.write(content, chunks, site + 8, b"\x01\x41\x55", b"\x01\x4b\x55")


def test_the_two_combine_in_either_order(firmware):
    results = set()
    for order in itertools.permutations(["lfowaves", "bootscreen"]):
        base, chunks = platform.split(_apply(firmware, list(order)))
        results.add((base, frozenset(chunks)))
    assert len(results) == 1


def test_the_two_do_not_overlap(firmware):
    from dnfw.mods import bootscreen, lfowaves
    named = [(m.ID, list(m.extents(firmware)) + m.ram()) for m in (lfowaves, bootscreen)]
    assert check_compatible(named) == []


@pytest.mark.parametrize("order", [["lfowaves"], ["bootscreen"], ["lfowaves", "bootscreen"]])
def test_changes_nothing_outside_the_declared_extents(firmware, stock, order):
    from dnfw.mods import bootscreen, lfowaves
    mods = {"lfowaves": lfowaves, "bootscreen": bootscreen}
    out = _apply(firmware, order)
    allowed = [x for m in order for x in mods[m].extents(firmware)]
    for i, (a, b) in enumerate(zip(stock, out)):
        if a != b:
            assert any(x.start <= i < x.end for x in allowed), hex(BASE + i)


@pytest.mark.skipif(not STOCK_111.exists(), reason="no stock 1.11 image")
def test_each_stock_gets_its_own_platform(stock):
    """1.11 keeps upstream's platform (lfowaves, bootscreen; lfo4 until 2026-11-29); 1.12 gets the
    port's. Stock, grown with the loader, and grown with an unknown tail.
    (Integration: the `stock` fixture is 1.12 here, so 1.11 is loaded on its own.)"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    stock_111 = load(read_image(STOCK_111)).container.find(3).unpack()
    for image, spec in ((stock_111, platform.SPEC_111), (stock, platform.SPEC)):
        assert len(image) == spec["stock_length"]
        assert platform.spec_for(image) is spec
        grown = platform.join(image, [(b"BOOT", b"abcd")])
        assert platform.spec_for(grown) is spec
        assert platform.split(grown)[0][:len(image)] == platform.join(image, [])[:len(image)]
        assert platform.spec_for(image + bytes(4096 + 16)) is spec

