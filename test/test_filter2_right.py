# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 of a stereo voice (dnfw.filter2.right): no build has it unless it asks; its mix loop is the mono mix's arithmetic."""

from __future__ import annotations

import math
import re

import pytest

from dnfw.filter2 import design as D, program as P, right as RT
from dnfw.perc import mf
from dnfw.voicechain import design as VD, pairs as PR

SLOT, OUT, PING, HALF = 0xBC0000, 0xBC1000, 0xBC2000, 0x1C0000
VOICE = VD.Right(mask=0x304000, lanes=0, memory=0, blocks=0x304100, rings=0, work=0x304900, match=0)
AT = RT.Right(voice=VOICE, dry=(D.DATA_END + 0x1F) & ~0x1F, states=0x82C82A00, inputs=0x82C83200, analog=0x82C83A00, rings=0x84800000)


def test_only_a_build_that_asks_gets_the_right_sides():
    mono, stereo = P.unit_program(SLOT, OUT), P.unit_program(SLOT, OUT, right=AT, half_sw=HALF)
    assert RT.VOICES not in mono and f"{RT.VOICES}.:" in stereo
    assert "0x200000" not in mono, "dual-data mode in the mono pass"
    assert len(P.cap_program(PING, right=AT)) > len(P.cap_program(PING))


def test_its_own_words_are_free_ones():
    """the kept words lie in words 1..5 of a slot's state, each its own; the pairs' memory after FILTER 2's L1 words"""
    at = [(a - D.STATE) % D.SLOT_BYTES // 4 for a in RT.W.values()]
    assert len(set(RT.W.values())) == len(RT.W) and all(1 <= k <= 5 for k in at)
    assert AT.dry % 8 == 0 and AT.dry + RT.DRY_BYTES <= D.RUN_END
    assert RT.LANES >= 8 * (VD.BLOCK + RT.AHEAD)


@pytest.mark.parametrize("line", RT.MIX)
def test_the_mix_is_code_a_build_may_carry(line):
    if mf.classify(line):
        mf.check_line(line)


def mix(lines: tuple[str, ...], x: list[float], dry: list[float], gain: float, m: float) -> list[float]:
    """one side's run of the loop: an instruction's reads are all before its writes"""
    n, pad = len(x), RT.AHEAD
    out = [math.nan] * (n + 2 * pad)
    mem = {"I2": [*x, *[0.0] * pad], "I3": [0.0, *dry, *[0.0] * pad], "I0": [0.0, *dry, *[0.0] * pad]}
    at = {"I0": 0, "I1": 0, "I2": 0, "I3": 0}
    reg = {k: 0.0 for k in range(16)} | {0: gain, 1: m}
    unequal = False
    for _ in range(n + pad):
        for line in lines:
            was, flag = dict(reg), unequal
            now: dict[int, float] = {}
            for part in re.split(r", (?![^(]*\))", line.rstrip(";")):
                if part.startswith("COMP"):
                    flag = was[3] != was[3]     # (a NaN is unequal to itself)
                elif part.startswith("IF NE"):
                    now |= {2: 0.0} if unequal else {}
                elif got := re.fullmatch(r"R(\d+) = DM\((I\d), M4\)", part):
                    now[int(got[1])] = mem[got[2]][at[got[2]]]
                    at[got[2]] += 1
                elif got := re.fullmatch(r"DM\(I1, M4\) = R(\d+)", part):
                    out[at["I1"]] = was[int(got[1])]
                    at["I1"] += 1
                else:
                    got = re.fullmatch(r"F(\d+) = F(\d+) ([-+*]) F(\d+)", part)
                    assert got, part
                    a, b = was[int(got[2])], was[int(got[4])]
                    now[int(got[1])] = {"-": a - b, "+": a + b, "*": a * b}[got[3]]
            reg, unequal = reg | now, flag
    return out[pad:pad + n]


X = [0.1 * k - 1.3 for k in range(VD.BLOCK)]
X[9:11] = [math.inf, math.nan]
DRY = [math.sin(k) for k in range(VD.BLOCK)]


def test_the_mix_loop_is_the_mono_mix():
    want = [d + 0.3 * (0.7 * v - d) for v, d in zip(X, DRY, strict=True)]
    assert mix(RT.MIX, X, DRY, 0.7, 0.3) == [w if math.isfinite(w) else 0.0 for w in want]


def test_a_changed_mix_is_seen():
    good = mix(RT.MIX, X, DRY, 0.7, 0.3)
    for k in range(len(RT.MIX)):
        assert mix(RT.MIX[:k] + RT.MIX[k + 1:], X, DRY, 0.7, 0.3) != good, RT.MIX[k]


def test_every_type_with_a_loop_has_one():
    assert set(RT.LOOP_OF.values()) <= set(PR.LOOPS)
    assert set(RT.LOOP_OF) == set(range(1, 7))
