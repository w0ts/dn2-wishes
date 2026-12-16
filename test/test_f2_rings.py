"""FILTER 2's comb rings are zero from the DSP image's load at power-on, as stock's boot clears filter 1's, and nothing
of FILTER 2's clears them again (2026-12-10, the User's DN2: the slot was left dry 10.7 ms while its ring was cleared
when its voice took a comb type, then the comb cut in: a click on each voice's first comb note). The runner's part:
scripts/sharc_f2stock_step.py slot 13 (a comb taken runs at once, never a dry block)."""
import pathlib

from dnfw.filter2 import design as D
from dnfw.filter2 import stock as ST
from dnfw.waverider import dsp

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_the_rings_are_loaded_zero_at_power_on():
    if "f2" not in dsp.objects():
        return
    spans = [(at, data) for what, at, data in dsp.ddr_spans() if what.startswith("FILTER 2's comb rings")]
    assert len(spans) == 1
    at, data = spans[0]
    assert at == D.RING_DDR == D.DDR_LO and len(data) == 16 * D.RING_STRIDE == 16 * 4 * D.RING_WORDS
    assert not any(data)
    assert D.RING_DDR + len(data) <= D.STOCK_DDR                    # the rings only: the states are zeroed on a new TYPE


def test_no_ring_clear_left_in_filter2():
    text = (ROOT / "src/dnfw/filter2/stock.py").read_text()
    assert "_comb_clear" not in text and "CLR_STEPS" not in text
    assert not hasattr(D, "CLR") and not hasattr(D, "CLR_CHUNK")
    assert not hasattr(ST, "_comb_clear")
