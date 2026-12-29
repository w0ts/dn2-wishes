# SPDX-License-Identifier: AGPL-3.0-or-later
"""(2.2) THRU's genie (dnfw.thru.genie): its run-mode model against the sources themselves (a slot plays its source's
block x GAIN x MIX at the level a FLEX take plays it; refused sources are silent; one voice a track; the stereo rule), its
SRC list, and its emitted text. The runner's bit-for-bit check is the gate step `thru` (scripts/thru_genie_check.py)."""
from __future__ import annotations

import math

import pytest

from dnfw import srcsel as S
from dnfw.perc.dsl import bits, flt
from dnfw.thru import genie as G
from dnfw.thru import words as W

A0, A1, A2, OUTBUF = 0x20070000, 0x81C00000, 0x31A940, 0x2C0000


def _sources(b: int) -> dict[int, int]:
    out = {}
    for k, (at, _g) in enumerate(S.TAPS):
        for c in range(2):
            for n in range(W.BLOCK):
                out[at + S.RIGHT * c + 4 * n] = bits(0.02 * math.sin((32 * b + n) * (0.003 + 0.001 * k) + c) * (1 + k % 3))
    return out


def _tap(srcs: dict[int, int], name: str) -> list[float]:
    at, g = S.TAPS[S.CHOICES.index(name) - 1]
    return [flt(srcs[at + S.RIGHT * c + 4 * n]) * g for c in range(2) for n in range(W.BLOCK)]


def _words(slots: dict, trig: int, mono: tuple[int, ...] = ()) -> dict[int, int]:
    w = W.frame_words(slots, trig)
    halves = [0xFFFF if t in mono else t for t in range(16)]
    for k in range(8):
        w[W.A2_ROUTE + 4 * k] = halves[2 * k] | halves[2 * k + 1] << 16
    w.update({W.PRE_TAB + 4 * t: 0 for t in range(16)})
    w.update({W.A2_FTYPE + 4 * k: 0 for k in range(8)})
    w.update({W.VC_BLOCKS + 4 * k: 0 for k in range(16 * W.BLOCK)})
    w[W.VC_MASK] = 0
    return w


def _src(name: str) -> int:
    return W.middle(W.SRC_NAMES.index(name), len(W.SRC_NAMES))


def _run(slots: dict, blocks: int, trigs: dict[int, int], mono: tuple[int, ...] = ()):
    m = G.Model(A0, A1, OUTBUF, A2)
    rows = []
    for b in range(blocks):
        srcs = _sources(b)
        m.poke({**_words(slots, trigs.get(b, 0), mono), **srcs, W.BLOCKS: b + 1})
        outs = {t: m.call(t, int(b == 0)) for t in sorted(slots)}
        rows.append((srcs, {t: [flt(x) for x in o + r] for t, (o, r) in outs.items()}, m.mem.get(W.VC_MASK)))
    return rows


def _close(a: list[float], b: list[float]) -> bool:
    return all(abs(x - y) <= 1e-6 + 1e-5 * abs(y) for x, y in zip(a, b))


def test_src_list_is_the_selectors_and_main_is_refused() -> None:
    assert W.SRC_NAMES == S.CHOICES and len(W.SRC_NAMES) == 24
    assert W.REFUSED_BITS == sum(1 << b for b in (S.MAIN_BIT, S.CHO_BIT, S.DEL_BIT, S.REV_BIT))
    assert not W.REFUSED_BITS & (1 << S.IN_BIT | 1 << S.USB_BIT | S.TRACK_BITS)
    from dnfw.waverider import imports as IM
    assert IM.CONSTANTS["thru"] == {W.REFUSED_BITS}          # (the unit loads it: declared a constant, not an address)
    assert [W.KNOBS[n][2] for n in S.CUST_LABELS] == [0, 0, 0, 0]
    assert [W.TOPS[n] for n in S.CUST_LABELS] == list(S.CUST_TOPS) == [63, 63, 63, 15]
    assert W.PAGE[-4:] == S.CUST_LABELS


def test_the_description_is_what_the_cust_picker_finds() -> None:
    from dnfw.thru import lamp as TL
    ks = {k.label: k for k in TL.desc3().knobs}
    assert tuple(ks["SRC"].choices) == S.CHOICES
    assert all(ks[n].top == top and not ks[n].choices for n, top in zip(S.CUST_LABELS, S.CUST_TOPS))


def test_a_track_through_at_a_takes_level() -> None:
    rows = _run({1: dict(SRC=_src("T3"))}, 4, {0: 1 << 1})
    for srcs, outs, mask in rows[1:]:                # (block 0 ramps up from 0)
        assert _close(outs[1], _tap(srcs, "T3"))
        assert mask == 1 << 1
    assert S.TAPS[2][1] == pytest.approx(3.18875, abs=1e-4)      # a track at a FLEX take's level


def test_gain_and_mix_scale_it() -> None:
    gi = W.GAIN_DB.index(-6)
    rows = _run({1: dict(SRC=_src("T3"), GAIN=W.middle(gi, len(W.GAIN_DB)), MIX=64)}, 3, {0: 1 << 1})
    srcs, outs, _m = rows[2]
    g = W.gain_of(gi) * 64 / 127
    assert _close(outs[1], [x * g for x in _tap(srcs, "T3")])


def test_mono_sums_left_and_right() -> None:
    rows = _run({1: dict(SRC=_src("IN"))}, 3, {0: 1 << 1}, mono=(1,))
    srcs, outs, mask = rows[2]
    t = _tap(srcs, "IN")
    assert _close(outs[1][:32], [(t[n] + t[32 + n]) * 0.5 for n in range(32)])
    assert mask == 0


@pytest.mark.parametrize("slots,silent", [
    ({2: dict(SRC=_src("T3"))}, 2),                  # its own track
    ({2: dict(SRC=_src("OFF"))}, 2),
    ({2: dict(SRC=_src("T5")), 4: dict(SRC=_src("T1"))}, 2),   # T5 = track 4, THRU itself
])
def test_refused_sources_are_silent(slots: dict, silent: int) -> None:
    rows = _run(slots, 4, {0: sum(1 << t for t in slots)})
    for _s, outs, _m in rows[2:]:
        assert all(x == 0 for x in outs[silent])


def test_one_voice_a_track() -> None:
    rows = _run({1: dict(SRC=_src("T4")), 9: dict(SRC=_src("T4"), track=1)}, 8, {0: 1 << 1, 4: 1 << 9})
    srcs, outs, _m = rows[3]
    assert _close(outs[1], _tap(srcs, "T4")) and all(x == 0 for x in outs[9])
    srcs, outs, _m = rows[7]
    assert _close(outs[9], _tap(srcs, "T4")) and all(x == 0 for x in outs[1])


def test_it_emits() -> None:
    b = G.build({0: 0x90000000, 1: 0x91000000, 2: 0x92000000})
    assert G.ENTRY in b.text and "th_" in b.text
    assert b.sizes == {0: W.area0_bytes(), 1: W.CONST_BYTES, 2: S.MIX_BYTES}
    assert G.areas(b)[2] == S.mix_area()
