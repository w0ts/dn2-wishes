"""DN2_STOCKOPT wave-osc (dnfw.waverider.stockopt.wave_osc): its listing is laid out word after word inside stock's span,
its branches land where they say, the control differs in one word, and its stock bytes are section 7's. Its output is
proven by scripts/stockopt_proof.py, not here."""

from __future__ import annotations

import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from dnfw.waverider.stockopt import wave_osc as W  # noqa: E402

OSC1_END = 0x1C45BF                         # one past osc1's last word (its 16-bit RFRAME at 0x1c45be)


def _at(text: str) -> int:
    (at,) = [a for a, _, t in W.LISTING if t.startswith(text)]
    return at


def test_the_listing_is_contiguous_and_fits_stocks_span():
    at = W.AT
    for a, w, _ in W.LISTING:
        assert a == at and len(w) in (4, 8, 12)
        at += len(w) // 4
    assert at <= OSC1_END
    assert len(W.assemble()) == len(W.STOCK) == 2 * (at - W.AT)


def test_the_loop_ends_on_its_last_word():
    do_at = _at("LCNTR = R12, DO")
    (word,) = [int(w, 16) for a, w, _ in W.LISTING if a == do_at]
    assert word >> 32 == 0x0D0C                                         # LCNTR = R12 (ureg 12), DO (PC, rel) UNTIL LCE
    last = do_at + (word & 0xFFFFFF)
    after = _at("F10 = FLOAT R10")
    (prev,) = [a for a, w, _ in W.LISTING if a + len(w) // 4 == after]
    assert last == prev


def test_the_no_sample_jump_lands_on_the_zero_path():
    (word,) = [int(w, 16) for a, w, _ in W.LISTING if a == W.AT + 2]
    assert word >> 32 == 0x070E                                         # JUMP (PC, rel) IF SV (DB)
    target = W.AT + 2 + (word & 0xFFFFFF)
    assert target == _at("R0 = osc1 w14")                              # the zero path's first word


def test_the_zero_path_returns_and_call_2s_sequence_fills_its_span():
    texts = [t for _, _, t in W.LISTING]
    assert texts[-3:] == ["JUMP (M14, I12) (DB)", "R2 = osc2 w17   (delay slot)", "RFRAME"]
    assert texts.count("RFRAME") == 2                                  # both paths return to 0x1c6d90
    sizes = [len(w) // 4 for w, _ in W.SKIP2_LISTING]
    assert sum(sizes) == len(W.SKIP2_STOCK) // 2 == W.AFTER2 - W.SKIP2   # the whole sequence, ending at 0x1c6d9f
    assert W.SKIP2_LISTING[1][0] == "0f1c001c6d9e"                    # I12 = stock's call 2's return address


def test_the_broken_variant_differs_in_one_word():
    new, bad = W.assemble(), W.assemble(broken=True)
    differing = [i for i in range(0, len(new), 2) if new[i:i + 2] != bad[i:i + 2]]
    assert len(differing) == 1
    assert W.BROKEN_AT in {a for a, _, _ in W.LISTING}


def test_the_saving_is_registered():
    from dnfw.waverider import stockopt as SO
    s = SO.savings()["wave-osc"]
    fn, call1, skip2 = s.patches()
    assert (fn.sw, fn.stock, fn.new) == (W.AT, W.STOCK, W.assemble())
    assert call1.sw == W.CALL1 and call1.new == W._word(0x1804001C43CA, 6)
    assert skip2.sw == W.SKIP2 and len(skip2.new) == len(skip2.stock) == 30
    assert s.broken()[0].new == W.assemble(broken=True)


@pytest.mark.skipif(not os.environ.get("DT2_SECTIONS"), reason="DT2_SECTIONS (stock 1.12's sections) not set")
def test_stock_bytes_are_section_7s():
    from dnfw.image import bootstream
    from dnfw.waverider import stockopt as SO
    data = (pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_7_BLOB.bin").read_bytes()
    for p in SO.savings()["wave-osc"].patches():
        assert bootstream.read_span(data, SO.load_address(p.sw), len(p.stock)) == p.stock
