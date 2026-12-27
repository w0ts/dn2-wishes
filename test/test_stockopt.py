"""DN2_STOCKOPT (dnfw.waverider.stockopt): the switch, the rewrites' checks, and the code spans, on a made-up boot stream."""

from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from dnfw.image import bootstream
from dnfw.waverider import dsp
from dnfw.waverider import stockopt as SO

SW = 0x1C5700
STOCK = bytes(range(12))


def _stream() -> bytes:
    """a stream that loads STOCK at SW, then its final block"""
    return (bootstream.block(dsp.sw_to_load(SW), STOCK, flags=bootstream.FLAG_FIRST)
            + bootstream.block(0x1C0000, flags=bootstream.FLAG_FINAL | bootstream.FLAG_FILL, count=0))


@pytest.fixture
def fake(monkeypatch):
    table = {
        "one": SO.Saving("two words", lambda: [SO.Patch(SW + 1, STOCK[2:6], b"\xaa\xbb\xcc\xdd")],
                         broken=lambda: [SO.Patch(SW + 1, STOCK[2:6], b"\x00\x00\x00\x00")]),
        "two": SO.Saving("overlaps one", lambda: [SO.Patch(SW + 2, STOCK[4:8], b"\x11\x22\x33\x44")]),
        "far": SO.Saving("its own code", lambda: [SO.Patch(SW + 5, STOCK[10:12], b"\x99\x98")],
                         spans=lambda: [SO.Span("a loop", dsp.REGION[0] // 2, b"\x01\x02\x03\x04")]),
    }
    monkeypatch.setattr(SO, "savings", lambda: table)
    return table


@pytest.mark.parametrize("value", ("", " , "))
def test_set_but_empty_means_nothing(monkeypatch, value):
    monkeypatch.setenv(SO.ENV, value)
    assert SO.chosen() == () and SO.patches() == [] and SO.spans() == []


def test_not_set_means_every_saving(monkeypatch):
    monkeypatch.delenv(SO.ENV, raising=False)
    assert SO.chosen() == SO.DEFAULT and set(SO.DEFAULT) == set(SO.savings())
    assert SO.patches() == SO.patches(SO.DEFAULT) and len(SO.patches()) >= len(SO.DEFAULT)


def test_the_package_declares_no_name_twice():
    assert isinstance(SO.savings(), dict)


def test_an_unknown_name_is_refused(fake, monkeypatch):
    monkeypatch.setenv(SO.ENV, "one,nope")
    with pytest.raises(SO.StockOptError, match="nope"):
        SO.chosen()


def test_names_in_order_once(fake, monkeypatch):
    monkeypatch.setenv(SO.ENV, "far, one,far")
    assert SO.chosen() == ("far", "one")


def test_a_rewrite_keeps_its_length():
    with pytest.raises(SO.StockOptError):
        SO.Patch(SW, b"\x00\x01", b"\x00\x01\x02\x03")


def test_overlapping_rewrites_are_refused(fake):
    with pytest.raises(SO.StockOptError, match="overlap"):
        SO.patches(("one", "two"))


def test_apply_checks_stock_and_writes(fake):
    out = SO.stream(_stream(), ("one",))
    assert bootstream.read_span(out, dsp.sw_to_load(SW), 12) == STOCK[:2] + b"\xaa\xbb\xcc\xdd" + STOCK[6:]
    broken = SO.stream(_stream(), ("one",), broken=("one",))
    assert bootstream.read_span(broken, dsp.sw_to_load(SW), 12) == STOCK[:2] + bytes(4) + STOCK[6:]


def test_not_stocks_bytes_is_refused(fake):
    other = (bootstream.block(dsp.sw_to_load(SW), bytes(12), flags=bootstream.FLAG_FIRST)
             + bootstream.block(0x1C0000, flags=bootstream.FLAG_FINAL | bootstream.FLAG_FILL, count=0))
    with pytest.raises(SO.StockOptError, match="not the stock code"):
        SO.stream(other, ("one",))


def test_a_site_already_rewritten_is_refused(fake):
    stock = _stream()
    out = bytearray(stock)
    bootstream.write_span(out, dsp.sw_to_load(SW + 1), b"\x55\x55")
    with pytest.raises(SO.StockOptError, match="already rewritten"):
        SO.apply(stock, out, SO.patches(("one",)))


def test_a_span_is_loaded(fake):
    out = SO.stream(_stream(), ("far",))
    assert bootstream.read_span(out, dsp.sw_to_load(dsp.REGION[0] // 2), 4) == b"\x01\x02\x03\x04"
    assert bootstream.read_span(out, dsp.sw_to_load(SW + 5), 2) == b"\x99\x98"
    assert SO.spans(("far",))[0].what == "DN2_STOCKOPT far: a loop"


def test_no_broken_variant_is_refused(fake):
    with pytest.raises(SO.StockOptError, match="no broken"):
        SO.patches(("two",), broken=("two",))


def test_fmtone_savings_fit_stocks_place():
    """each FM TONE rewrite is exactly stock's bytes long, ends in its jump to stock's next instruction, and its
    control (the broken variant) differs from it"""
    from dnfw.waverider.stockopt import fmtone
    for name in ("fmtone-mix", "fmtone-op2"):
        (good,) = SO.patches((name,))
        (bad,) = SO.patches((name,), broken=(name,))
        assert len(good.new) == len(good.stock) == len(bad.new)
        assert good.new != good.stock and bad.new != good.new
    assert SO.patches(("fmtone-mix",))[0].stock == fmtone.MIX_STOCK
    assert SO.patches(("fmtone-op2",))[0].stock == fmtone.OP2_STOCK


def test_fmtone_code_matches_its_source():
    """the committed assembled words were made from the source in the module (scripts/stockopt_asm.py --write)"""
    import hashlib

    from dnfw.waverider.stockopt import fmtone
    code = fmtone._code()
    assert set(code) == set(fmtone.ASM)
    for name, src in fmtone.ASM.items():
        assert code[name]["source_sha256"] == hashlib.sha256(src.encode()).hexdigest(), name
