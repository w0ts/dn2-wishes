# SPDX-License-Identifier: AGPL-3.0-or-later
"""What FILTER 2 has of the voice chain in an ordinary build (dnfw.filter2.sides): the switches, and where its memory is."""
import json
import os
import pathlib
import subprocess
import sys

import pytest

from dnfw.filter2 import design as D, program as P, right as R, sides as S, twos as T
from dnfw.voicechain import live as VC

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASK = """
import json
from dnfw.filter2 import sides as S
from dnfw.waverider import imports as IM, lou
print(json.dumps({"right": S.right(), "twos": S.twos(), "end": S.data_end(), "pool": lou.DDR_POOL, "zeros": [(a, len(b), any(b)) for _w, a, b in S.ddr_spans()],
                  "imports": [(b.name, b.anchor, b.extent) for b in IM.BLOCKS if b.name in ("vcright", "f2right")]}))
"""


def ask(chain: str, stereo: str) -> dict:
    env = {**os.environ, "DN2_CHAIN": chain, "DN2_STEREO": stereo, "PYTHONPATH": str(ROOT / "src")}
    return json.loads(subprocess.run([sys.executable, "-c", ASK], env=env, check=True, capture_output=True, text=True).stdout)


@pytest.mark.parametrize("chain, stereo, end", (("0", "0", 0x82000000), ("0", "1", 0x82000000), ("1", "0", VC.DDR_LOW)))
def test_without_both_switches_there_is_no_right_side(chain, stereo, end):
    got = ask(chain, stereo)
    assert got["right"] is None and got["zeros"] == [] and got["pool"][0][1] == end
    # two mono voices at once need the voice chain only
    assert (got["twos"], got["end"]) == (([VC.WORK, S.DRY], S.DRY + T.BYTES) if chain == "1" else (None, D.DATA_END))
    assert "f2right" not in [n for n, _a, _e in got["imports"]]


def test_with_both_the_unit_gets_its_memory():
    got = ask("1", "1")
    voice, *places = got["right"]
    assert R.Right(VC.right(), *places) == R.Right(VC.right(), S.DRY, S.STATES, S.INPUTS, S.ANALOG, S.RINGS) and voice == list(VC.right())
    assert got["twos"] == [VC.WORK, S.DRY] and got["end"] == S.DRY + max(T.BYTES, R.DRY_BYTES) <= D.RUN_END
    assert got["zeros"] == [[S.DDR, S.DDR_BYTES, False]]                # the delays and the rest are zeros at power-on
    assert got["pool"] == [[0x81600000, S.DDR]]                         # the lamps' areas end below them
    assert got["imports"] == [["vcright", VC.BLOCKS, VC.END - VC.BLOCKS], ["f2right", S.DDR, S.DDR_BYTES]]


def test_the_memory_does_not_overlap():
    spans = [(S.STATES, 16 * R.REC_BYTES), (S.INPUTS, 16 * 4 * D.BLOCK), (S.ANALOG, 16 * D.A2_SLOT_BYTES), (S.RINGS, D.side_ring(0, 15) + D.RING_BYTES),
             (VC.DDR_LOW, VC.RING_BYTES)]
    for (a, n), (b, _m) in zip(spans, spans[1:]):
        assert a + n <= b
    assert S.DRY % 8 == 0 and S.DRY >= D.DATA_END and S.STATES % 0x80 == S.INPUTS % 0x80 == S.ANALOG % 0x40 == 0


def test_the_kept_word_is_zero_at_power_on():
    """right.W's words are in FILTER 2's own slots, a loaded span of zeros (dsp.l1b2_spans)"""
    assert all(D.STATE <= a < D.STATE + 16 * D.SLOT_BYTES for a in R.W.values())
    assert not {(a - D.STATE) % D.SLOT_BYTES // 4 for a in R.W.values()} & {D.HOLD, D.ELVL, D.ESTG, D.ECNT, D.TTAG}


def test_without_a_right_side_the_programs_are_todays():
    assert P.cap_program(0x1234) == P.cap_program(0x1234, right=None)
    assert "wr_f2_st" not in P.unit_program(0x1234, 0x5678)
