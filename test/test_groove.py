# SPDX-License-Identifier: AGPL-3.0-or-later
"""dnfw.groove (GROOVE's arithmetic, 2.2.0) and its agreement with csrc/groove (presets, constants)."""
from __future__ import annotations

import fractions
import pathlib
import re

import pytest

from dnfw import groove as G

ROOT = pathlib.Path(__file__).resolve().parents[1]


def exact(g: G.Groove, pos: int, tps: int) -> fractions.Fraction:
    """the warp's offset without rounding, in time units"""
    w = g.weights[:g.length]
    c = g.length * tps
    q = pos % c
    j, r = divmod(q, tps)
    warped = fractions.Fraction(g.length * (sum(w[:j]) * tps + w[j] * r), sum(w))
    return (warped - q) * G.TIME_A_TICK


def test_straight_is_zero():
    g = G.of_preset(1)
    for tps in G.TPS:
        for pos in range(0, 6 * tps * 4):
            assert G.offset(g, pos, tps, 6, 0) == 0


def test_cycle_keeps_its_length():
    g = G.Groove(5, (10, 50, 24, 96, 1) + (24,) * 11)
    for tps in (3, 6, 48):
        for n in range(4):
            assert G.offset(g, n * 5 * tps, tps, 48, 0) == 0


@pytest.mark.parametrize("preset", range(1, len(G.PRESETS)))
def test_offset_is_the_exact_warp_rounded_toward_zero(preset):
    g = G.of_preset(preset)
    for tps in G.TPS:
        for pos in range(0, g.length * tps * 2):
            x = exact(g, pos, tps)
            want = int(x) if x >= 0 else -int(-x)
            assert G.offset(g, pos, tps, 10_000, 0) == want


def test_swing_62_moves_the_off_16th_late():
    g = G.of_preset(G.PRESETS.index(next(p for p in G.PRESETS if p.name == "S62")))
    # step 1 of a pair at 2 x 62 / 100 = 1.24 steps: 0.24 of a step late, 6 ticks a step
    assert G.offset(g, 6, 6, 6, 0) == round(0.24 * 6 * G.TIME_A_TICK)


def test_never_before_now():
    g = G.Groove(2, (1, 95) + (24,) * 14)
    off = G.offset(g, 6, 6, 2, 0)                   # the step nearly a whole step early, its boundary 2 ticks away
    assert off == -1 * G.TIME_A_TICK
    assert G.offset(g, 6, 6, 2, -300_000) == -1 * G.TIME_A_TICK + 300_000


def test_drift_bounded_and_repeatable():
    for drift in (1, 64, 127):
        amp = 48 * (G.TIME_A_TICK // 4) // G.DRIFT_MAX * drift
        seen = {G.nudge(n, j, 48, drift) for n in range(64) for j in range(16)}
        assert max(abs(x) for x in seen) <= amp
        assert len(seen) > 32
    assert G.nudge(3, 5, 6, 40) == G.nudge(3, 5, 6, 40)


def test_field_round_trip_and_refusals():
    g = G.of_preset(7, drift=12)
    v = g.encode()
    assert len(v) == G.FIELD
    assert G.decode(v) == g
    assert G.decode(v[:-1]) is None
    assert G.decode(bytes([2]) + v[1:]) is None                       # a later version: stock's swing
    assert G.decode(v[:1] + bytes([17]) + v[2:]) is None              # LEN past 16
    bad = bytearray(v)
    bad[4] = 0
    assert G.decode(bytes(bad)) is None                               # a weight of 0


def test_presets_match_the_page():
    src = (ROOT / "csrc/groove/page.c").read_text()
    table = src[src.index("static const struct preset presets[]"):]
    table = table[:table.index("};")]
    rows = re.findall(r'\{"(\w+)", (\d+), \{([\d, ]*)\}\}', table)
    assert len(rows) == len(G.PRESETS)
    for (name, n, ws), p in zip(rows, G.PRESETS):
        assert name == p.name
        assert int(n) == len(p.weights)
        if p.weights:
            assert tuple(int(x) for x in ws.split(",")) == p.weights


def test_constants_match_the_c():
    h = (ROOT / "csrc/groove/groove.h").read_text()

    def c(name: str) -> int:
        return int(re.search(rf"#define {name} (0x[0-9A-Fa-f]+|\d+)u?\b", h).group(1), 0)
    assert c("GR_TAG") == G.TAG
    assert c("GR_FIELD") == G.FIELD
    assert c("GR_W_MAX") == G.W_MAX and c("GR_W_MIN") == G.W_MIN and c("GR_W_STRAIGHT") == G.W_STRAIGHT
    assert c("GR_DRIFT_MAX") == G.DRIFT_MAX and c("GR_TICK_TIME") == G.TIME_A_TICK
    assert "WT_GROOVE 0x0201u" in (ROOT / "csrc/wishes/wish.h").read_text()
