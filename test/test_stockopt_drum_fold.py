"""DN2_STOCKOPT drum-fold (dnfw.waverider.stockopt.drum_fold): its listing is laid out word after word inside stock's
span, its branches land where they say, the control differs in one word, and its stock bytes are section 7's. Its
output is proven by scripts/stockopt_proof.py, not here."""

from __future__ import annotations

import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from dnfw.waverider.stockopt import drum_fold as W  # noqa: E402


def _word(text: str) -> tuple[int, int]:
    (row,) = [(a, int(w, 16)) for a, w, t in W.LISTING if t.startswith(text)]
    return row


def _rel(text: str) -> int:
    at, word = _word(text)
    return at + (word & 0xFFFFFF if word & 0x800000 == 0 else (word & 0xFFFFFF) - (1 << 24))


def test_the_listing_is_contiguous_and_ends_before_stocks_mix_loop():
    at = W.AT
    for a, w, _ in W.LISTING:
        assert a == at and len(w) in (4, 8, 12)
        at += len(w) // 4
    assert at <= W.MIX
    assert len(W.assemble()) == len(W.STOCK) == 2 * (at - W.AT)


def test_the_branches_land_where_they_say():
    assert _rel("JUMP 0x1c8a25") == W.MIX
    do_at, do = _word("LCNTR")
    assert do >> 32 == 0x0D00                                            # LCNTR = R0, DO (PC, rel) UNTIL LCE
    last = do_at + (do & 0xFFFFFF)                                       # the loop's last word, its store
    assert [t for a, _, t in W.LISTING if a == last][0].startswith("F9 = F7 + F9, DM(I2, M2) = R13")
    assert [t for a, _, t in W.LISTING if a > last][0] == "BIT CLR MODE1 0x200000"
    assert _rel("JUMP do") == do_at
    assert [t for a, _, t in W.LISTING if a == _rel("IF EQ JUMP tail")] == ["R0 = M1"]
    done = [t for a, _, t in W.LISTING if a == _rel("IF NE JUMP done")]
    assert done == [t for a, _, t in W.LISTING if a == _rel("IF SZ JUMP done")] and done[0].startswith("ureg")


def test_the_count_zero_jump_goes_to_the_mix_loop():
    p = W._patches(W.assemble())[0]
    assert p.sw == W.JZ_AT and p.new == W._word(0x070E04000000 | (W.MIX - W.JZ_AT), 6)


def test_the_broken_variant_differs_in_one_word():
    new, bad = W.assemble(), W.assemble(broken=True)
    differing = [i for i in range(0, len(new), 2) if new[i:i + 2] != bad[i:i + 2]]
    assert 1 <= len(differing) <= 2 and W.BROKEN_AT in {a for a, _, _ in W.LISTING}


def test_the_saving_is_registered():
    from dnfw.waverider import stockopt as SO
    s = SO.savings()["drum-fold"]
    jz, fn = s.patches()
    assert (fn.sw, fn.stock, fn.new) == (W.AT, W.STOCK, W.assemble())
    assert s.broken()[1].new == W.assemble(broken=True)


@pytest.mark.skipif(not os.environ.get("DT2_SECTIONS"), reason="DT2_SECTIONS (stock 1.12's sections) not set")
def test_stock_bytes_are_section_7s():
    from dnfw.image import bootstream
    from dnfw.waverider import stockopt as SO
    data = (pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_7_BLOB.bin").read_bytes()
    for p in SO.savings()["drum-fold"].patches():
        assert bootstream.read_span(data, SO.load_address(p.sw), len(p.stock)) == p.stock
