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
    spans = [(at, data) for what, at, data in dsp.ddr_spans() if what.startswith("FILTER 2's comb ring")]
    assert len(spans) == 2                                          # slots 0..14, slot 15's (2026-12-25)
    (at, data), (at15, data15) = spans
    assert at == D.RING_DDR == D.DDR_LO and len(data) == D.STOCK_DDR - D.RING_DDR and at15 == D.RING15 and len(data15) == D.RING_BYTES
    assert not any(data) and not any(data15)
    assert D.RING_DDR + len(data) <= D.STOCK_DDR and D.DDR_HI <= D.RING15    # the rings only: the states are zeroed on a new TYPE
    for s in range(16):                                             # every slot's ring inside a span, none on another's
        assert any(a <= D.ring(s) and D.ring(s) + D.RING_BYTES <= a + len(d) for a, d in spans)
    assert all(D.ring(s) + D.RING_BYTES <= D.ring(s + 1) for s in range(14))


def test_no_two_rings_start_in_one_cache_set():
    """2026-12-25 (voice-chain.md section 25): every comb delay, the chain's and FILTER 2's, both sides, starts in a set of its own"""
    from dnfw.filter2 import sides as S
    from dnfw.voicechain import design as VD, live as VC
    starts = [VD.left_ring(VC.right(), v) for v in range(16)] + [VD.right_ring(VC.right(), v) for v in range(16)]
    starts += [D.ring(s) for s in range(16)] + [D.side_ring(S.RINGS, s) for s in range(16)]
    assert len({(a >> 6) & 127 for a in starts}) == 64


def test_no_ring_clear_left_in_filter2():
    text = (ROOT / "src/dnfw/filter2/stock.py").read_text()
    assert "_comb_clear" not in text and "CLR_STEPS" not in text
    assert not hasattr(D, "CLR") and not hasattr(D, "CLR_CHUNK")
    assert not hasattr(ST, "_comb_clear")
