# SPDX-License-Identifier: AGPL-3.0-or-later
"""(2.2) the shared source selector (dnfw.srcsel): its run-mode model against numpy, the SRC choices' masks, its emitted
text (the runner's bit-for-bit check is LOOP's gate step `loop`, whose sources go through it)"""
from __future__ import annotations

import random
import re

import numpy as np
import pytest

from dnfw import srcsel as S
from dnfw.perc.dsl import Mem, Prog, bits, flt

OUT = 0x2007F000


def _blocks(seed: int) -> dict[int, np.ndarray]:
    rng = np.random.default_rng(seed)
    return {k: rng.uniform(-0.5, 0.5, (2, S.BLOCK)).astype(np.float32) for k in range(len(S.TAPS))}


def _run(mask: int, gain: float, blocks: dict[int, np.ndarray], junk: bool = True) -> tuple[np.ndarray, Prog]:
    p = Prog("run", mem=Mem())
    for k, (at, _g) in enumerate(S.TAPS):
        for c in range(2):
            for n in range(S.BLOCK):
                p.mem.put(at + S.RIGHT * c + 4 * n, bits(float(blocks[k][c, n])))
    if junk:                                       # what OUT held before: mix must not read it for its first tap
        for n in range(2 * S.BLOCK):
            p.mem.put(OUT + 4 * n, bits(123.0))
    p.r[4], p.r[5], p.r[14], p.r[15] = mask, bits(gain), 0x1234, 0x5678
    S.mix(p, OUT)
    got = np.array([[flt(p.mem.get(OUT + S.RIGHT * c + 4 * n)) for n in range(S.BLOCK)] for c in range(2)], np.float32)
    return got, p


@pytest.mark.parametrize("mask", [0, 1, 1 << 5, 1 << 15, 1 << S.MAIN_BIT, 1 << S.IN_BIT, 1 << S.USB_BIT, 1 << S.CHO_BIT,
                                  1 << S.DEL_BIT, 1 << S.REV_BIT, 0b1010_0000_0000_0101,
                                  S.USED_BITS, S.USED_BITS | 0xFFC00000, 0xFFC00000, 0x3C0001])
def test_mix_matches_numpy(mask: int) -> None:
    blocks = _blocks(mask & 0xFFFF)
    gain = 0.125
    got, p = _run(mask, gain, blocks)
    want = S.reference(mask & S.USED_BITS, gain, blocks)
    assert np.array_equal(got.view(np.uint32), want.view(np.uint32))
    assert p.r[4] == mask & 0xFFFFFFFF and p.r[5] == bits(gain) and (p.r[14], p.r[15]) == (0x1234, 0x5678)


def test_mix_random_masks() -> None:
    rnd = random.Random(7)
    for k in range(40):
        mask, gain = rnd.getrandbits(22), rnd.choice((1.0, 0.125, 0.7, 2.5))
        blocks = _blocks(k)
        got, _p = _run(mask, gain, blocks)
        want = S.reference(mask, gain, blocks)
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), (mask, gain)


def test_no_tap_is_zeros() -> None:
    got, _p = _run(0, 1.0, _blocks(1))
    assert not got.view(np.uint32).any()


def test_cost_grows_with_the_taps() -> None:
    """run-mode instruction steps: one tap, the last track, every tap (the worst case)"""
    b = _blocks(2)
    one, last, every = (_run(m, 1.0, b)[1].steps for m in (1, 1 << 15, S.USED_BITS))
    assert one < last < every
    assert every < 26 * one          # 2.2 measured: 269 steps for T1, 6,716 for all 22 taps (an added tap reads OUT too)


@pytest.mark.parametrize("i", range(len(S.CHOICES)))
def test_choice_masks(i: int) -> None:
    p = Prog("run", mem=Mem())
    p.r[6], p.r[7] = i, 0x30003
    S.mask_of_choice(p, 4, 6, 7)
    assert p.r[4] == S.choice_mask(i, 0x30003)
    assert S.CHOICES[i] == ("OFF" if i == 0 else "CUST" if i == S.CUST else f"T{i}" if i <= 16
                            else ("MAIN", "IN", "CUST", "USB", "CHO", "DEL", "REV")[i - 17])
    if 1 <= i <= 18:
        assert S.choice_mask(i) == 1 << (i - 1)
    if i > S.CUST:                   # (2.2, RAM22's taps, after CUST: the saved choices 0..19 keep their numbers)
        assert S.choice_mask(i) == 1 << (i - 2) and S.TAPS[i - 2] is not None


def test_emit_labels_pair() -> None:
    p = Prog("emit", prefix="ss")
    p.r[4] = 0
    S.mix(p, OUT)
    text = "\n".join(p.lines)
    placed = set(re.findall(r"^(\S+)\.:$", text, re.M))
    jumped = set(re.findall(r"// -> (\S+)\.$", text, re.M))
    assert jumped and jumped <= placed
    assert "LSHIFT" in text and "BY R" not in text     # mix shifts by immediates only


@pytest.mark.parametrize("mask", [0, 1, 0x3FFFF, 0x3FFFFF, 0b10_1010_1010_1010_1010, 1 << S.IN_BIT, 0x3F << 6,
                                  1 << S.USB_BIT, 1 << S.REV_BIT, 0b1010 << 18])
def test_cust_knobs_round_trip(mask: int) -> None:
    """the four CST knobs carry bits 0..21; the DSL decode keeps each to its own bits (a knob past its top changes
    nothing above)"""
    vals = S.cust_split(mask)
    assert all(0 <= v <= top for v, top in zip(vals, S.CUST_TOPS)) and S.cust_join(vals) == mask
    p = Prog("run", mem=Mem())
    p.r[4], p.r[5], p.r[6], p.r[8] = vals[0] | 0x40, vals[1] | 0x40, vals[2], vals[3] | 0x30
    S.cust_of_knobs(p, 7, (4, 5, 6, 8))
    assert p.r[7] == mask


def test_taps_after_the_tracks() -> None:
    """bits 18..21 (2.2, RAM22): the addresses the runner proved (dsp-room-2026-12-17.md section 13), no tap overlapping
    another; bits 0..17 as before"""
    assert len(S.TAPS) == 22 and S.USED_BITS == (1 << 22) - 1
    assert S.TAPS[S.USB_BIT] == (0x268638, S.G_MAIN) and S.TAPS[S.IN_BIT] == (0x268538, S.G_MAIN)
    assert [S.TAPS[b] for b in (S.CHO_BIT, S.DEL_BIT, S.REV_BIT)] == [(0x25B668, S.G_TRK), (0x25B068, S.G_TRK), (0x25B368, S.G_TRK)]
    spans = sorted((at, at + 2 * S.RIGHT) for at, _g in S.TAPS)
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
