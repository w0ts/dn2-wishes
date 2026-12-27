"""sharc_stockout_step.park_declared: what may differ from stock where a voice slept (DN2_PARK), and what may not"""
from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
SO = pytest.importorskip("sharc_stockout_step")

ROUTES = (0, 1, 2, 3, 7, 5, 6, 4, *range(8, 16))        # slot 4 plays into track 7, slot 7 into track 4
MASKS = [0, 0, 0x10, 0x10, 0, 0, 0]             # slot 4 sleeps after blocks 2 and 3, block 4 wakes it
ONE, TWO, NAN = 0x3F800000, 0x40000000, 0x7FC00000


@pytest.mark.parametrize("key, block, word, stock, build, allowed", (
    ("track buffers", 3, 4 * 32, 0x80000000, 0, True),      # asleep: +0.0 for -0.0
    ("track buffers", 3, 4 * 32, 0, 0x80000000, True),
    ("track buffers", 3, 4 * 32, ONE, 0, False),            # asleep: nothing else
    ("track buffers", 3, 5 * 32, 0x80000000, 0, False),     # another slot
    ("track buffers", 4, 4 * 32, ONE, TWO, False),          # the block that wakes it still renders as asleep
    ("track buffers", 5, 4 * 32, ONE, TWO, True),
    ("track buffers", 5, 4 * 32, ONE, NAN, False),
    ("track buffers", 6, 3 * 32 + 31, ONE, TWO, False),     # a voice that never slept
    ("tracks A", 5, 7 * 64 + 63, ONE, TWO, True),
    ("tracks A", 5, 4 * 64, ONE, TWO, False),
    ("tracks B", 5, 5 * 64, ONE, TWO, False),
    ("tracks A", 4, 7 * 64, ONE, TWO, False),
    ("main", 4, 0, ONE, TWO, False),
    ("main", 5, 0, ONE, TWO, True),
    ("main", 5, 0, ONE, NAN, False),
    ("TDM", 3, 7, 1, 2, False),
    ("TDM", 6, 7, 1, 2, True),
    ("records", 5, 18, 1, 2, True)))
def test_only_a_voice_that_slept_may_differ(key, block, word, stock, build, allowed):
    assert SO.park_declared(key, block, word, stock, build, MASKS, ROUTES) is allowed


def test_nothing_is_allowed_when_nothing_slept():
    assert not any(SO.park_declared(k, 5, 0, ONE, TWO, [0] * 7, ROUTES) for k in SO.OUTPUTS)
