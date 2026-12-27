"""2026-12-24: stereo samples from a track (dnfw.sampler.stereo) in the model, against the mono reader: a pool entry that changes under a
voice, the voices whose right side has no path, the machines with no stereo form, the mask, and the second span.
The DSP's own code against this model: scripts/sharc_pair_step.py, scripts/sharc_stereoplay_step.py."""

from __future__ import annotations

import itertools
import math
import random
import re
import struct

import pytest

from dnfw.engines.analog2.filters import program as A2F
from dnfw.inserts import program as INS
from dnfw.perc.dsl import Prog
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import pair, stereo, stretch
from dnfw.sampler import program as P

SIDES = pair.Sides(mask=0x2F0000, blocks=0x2F0100, dec=0x2F1000)
F32, I16, I16S = 0, SM.FMT_I16, SM.FMT_I16S


def _side(seed, n=9000):
    g = random.Random(seed)
    w = 0.01 + 0.007 * seed
    return [round(32768 * (0.5 * math.sin(w * k) + 0.1 * g.uniform(-1, 1))) / 32768 for k in range(n)]


LEFT, RIGHT, OTHER, OTHER_R = (_side(k) for k in range(1, 5))
STEREO, STEREO2 = list(zip(LEFT, RIGHT, strict=True)), list(zip(OTHER, OTHER_R, strict=True))


def _floats(words):
    return struct.unpack(f"<{len(words)}f", struct.pack(f"<{len(words)}I", *words))


def play(first, second, machines=("ONESHOT", "ONESHOT"), right=True, t=0, at=5, blocks=10, setup=None, note=True):
    """sample FIRST ((frames, format)) from block 1; before block AT its pool entry becomes SECOND's, with a NOTE or without:
    [(left words, right words, the mask)] a block"""
    slices = [[(1000 * k, 1000 * (k + 1), 1000 * k) for k in range(8)]] * 2
    h = SL.Harness(t, samples=[first[0], second[0]], rates=[1.0, 1.0], fmts=[first[1], second[1]], slices=slices)
    h.L.right = SIDES if right else None
    h.defaults()
    if setup:
        setup(h)
    out = []
    for b in range(blocks):
        if b == at:
            for k in range(4):
                h.mem.put(h.L.pool + 8 + 4 * k, h.mem.get(h.L.pool + 24 + 4 * k))
        if right:
            pair.new_block(Prog("run", mem=h.mem, fast=True), h.L)
        h.block(SM.TYPE_OF[machines[b >= at]], 65.0, b == 1 or (note and b == at))
        g = h.mem.get
        out.append(([g(SL.BUF + 4 * k) for k in range(32)], [g(SIDES.blocks + 0x80 * t + 4 * k) for k in range(32)], g(SIDES.mask)))
    return out


SOUNDS = {"stereo": ((STEREO, I16S), (LEFT, I16), (RIGHT, I16)), "stereo 2": ((STEREO2, I16S), (OTHER, I16), (OTHER_R, I16)),
          "mono": ((OTHER, I16),) * 3, "float": ((OTHER, F32),) * 3}


@pytest.mark.parametrize(("a", "b"), [x for x in itertools.product(SOUNDS, repeat=2) if x[0] != x[1]])
def test_an_entry_that_changes_at_a_note(a, b):
    """the old note fades with the format, the frames and the length it started with, on both sides; the new one is added to
    it: every word of each side is the mono reader's on that side's samples"""
    both, left, right = (play(SOUNDS[a][k], SOUNDS[b][k], right=not k) for k in range(3))
    for n, ((l2, r2, bit), (l1, _x, _y), (r1, _z, _w)) in enumerate(zip(both, left, right, strict=True)):
        playing = {n < 5 and a, n >= 5 and b, n == 5 and a}
        assert bit == (n >= 1 and any(s and s.startswith("stereo") for s in playing)), n
        assert l2 == l1, n
        if bit:
            assert r2 == r1, n
    assert any(w & 0x7FFFFFFF for w in both[5][0]) and any(w & 0x7FFFFFFF for w in both[9][0])


@pytest.mark.parametrize(("a", "b"), (("stereo", "mono"), ("mono", "stereo"), ("stereo", "float"), ("stereo", "stereo 2")))
def test_an_entry_that_changes_under_a_held_note(a, b):
    """no note: the voice goes on with what it took at its note"""
    held = play(SOUNDS[a][0], SOUNDS[b][0], note=False)
    same = play(SOUNDS[a][0], SOUNDS[a][0], note=False)
    assert held == same


def _mean(left, right):
    return [0.5 * (x + y) for x, y in zip(left, right, strict=True)]


def _near(a, b):
    return max(abs(x - y) for x, y in zip(_floats(a), b, strict=True)) < 1e-6


def test_stretch_plays_both_sides():
    """2026-12-25: its splices are found on the sides' mean, so its sides' mean is what the means, a float32 sample, give
    (test_sampler_stretch: the sides themselves)"""
    got, ref = (play(s, s, ("STRETCH",) * 2, right=r) for s, r in (((STEREO, I16S), True), ((_mean(LEFT, RIGHT), F32), False)))
    for n, ((left, right, bit), (mean, _r, _m)) in enumerate(zip(got, ref, strict=True)):
        assert bit == (n >= 1)
        if bit:
            assert _near(mean, _mean(_floats(left), _floats(right))), n
    assert got[3][0] != got[3][1]


def test_stretch_over_a_stereo_fade():
    """its first block over a ONESHOT note's last: each side is that side's fade and its own"""
    s = SOUNDS["stereo"]
    both = play(s[0], (STEREO2, I16S), ("ONESHOT", "STRETCH"))
    fade = play(s[0], (STEREO2, I16S), ("ONESHOT", "ONESHOT"))
    over = play(s[0], (STEREO2, I16S), ("STRETCH", "ONESHOT"))
    alone = play((STEREO2, I16S), (STEREO2, I16S), ("STRETCH", "STRETCH"), at=1, note=False)[1]
    new = play((STEREO2, I16S), (STEREO2, I16S), at=1, note=False)[1]
    for side in (0, 1):                          # (fade = the old note's last block + ONESHOT's first)
        want = [f - o + a for f, o, a in zip(*(_floats(x[side]) for x in (fade[5], new, alone)), strict=True)]
        assert _near(both[5][side], want)
    assert [x[2] for x in both] == [x[2] for x in over] == [0] + [1] * 9


def test_a_mono_stretch_over_a_stereo_fade():
    s = SOUNDS["stereo"]
    both = play(s[0], (OTHER, I16), ("ONESHOT", "STRETCH"))
    left, right = (play(s[k], (OTHER, I16), ("ONESHOT", "STRETCH"), right=False) for k in (1, 2))
    assert [x[0] for x in both] == [x[0] for x in left]
    assert [x[2] for x in both] == [0] + [1] * 5 + [0] * 4
    assert [x[1] for x in both[1:6]] == [x[0] for x in right[1:6]]


def _put16(h, base, t, value):
    a = base + 4 * (t >> 1)
    w = h.mem.get(a)
    h.mem.put(a, w & 0xFFFF | value << 16 if t & 1 else w & 0xFFFF0000 | value)


def _slot(h, track, filt=1, insert=0):
    _put16(h, A2F.ROUTE, h.t, track)
    _put16(h, A2F.FTYPE, h.t, filt)
    if track < 16:
        h.mem.put(INS.PRE_TAB + 4 * track, insert)


# (the filter types of dnfw.engines.analog2.filters are 7..11)
MONO = [dict(track=3, insert=1), dict(track=16), dict(track=0xFFFF), *(dict(track=3, filt=f) for f in range(7, 12))]
TWO = [dict(track=3), dict(track=15), dict(track=0), *(dict(track=3, filt=f) for f in (0, 2, 6, 12))]


@pytest.mark.parametrize("t", (0, 5, 15))
@pytest.mark.parametrize("words", [*MONO, *TWO])
def test_a_voice_with_no_right_path_plays_the_mean(words, t):
    s = (STEREO, I16S)
    got = play(s, s, t=t, setup=lambda h: _slot(h, **words))
    free = play(s, s, t=t, setup=lambda h: _slot(h, 3))
    if words in TWO:
        assert got == free and [x[2] for x in got] == [0] + [1 << t] * 9
        return
    assert not any(x[2] for x in got)
    for b, ((out, _r, _m), (left, right, _k)) in enumerate(zip(got[1:], free[1:], strict=True)):
        x, l2, r2 = map(_floats, (out, left, right))
        assert any(x), b
        assert all(abs(o - 0.5 * (p + q)) < 1e-6 for o, p, q in zip(x, l2, r2, strict=True)), b


def test_another_tracks_insert_does_not_matter():
    def setup(h):
        _slot(h, 3)
        for k in range(16):
            h.mem.put(INS.PRE_TAB + 4 * k, k != 3)
            if k != h.t:
                _put16(h, A2F.FTYPE, k, 8)
    s = (STEREO, I16S)
    assert all(x[2] for x in play(s, s, setup=setup)[1:])


def test_two_equal_sides_with_no_right_path_are_the_mono_sample():
    s = (list(zip(LEFT, LEFT, strict=True)), I16S)
    got = play(s, s, setup=lambda h: _slot(h, 3, insert=1))
    mono = play((LEFT, I16), (LEFT, I16), right=False)
    assert [x[0] for x in got] == [x[0] for x in mono]


def test_the_mono_note_costs_a_mono_note_over_a_stereo_fade():
    """(2026-12-24, the DN2: 16 of them were a block of 638,000 cycles)"""
    def steps(first, second):
        seen = []
        real = P.run_voice

        def spy(*args, **kw):
            p, mem = real(*args, **kw)
            seen.append(p.steps)
            return p, mem
        P.run_voice = spy
        try:
            play(first, second)
        finally:
            P.run_voice = real
        return seen
    s, m = SOUNDS["stereo"][0], SOUNDS["mono"][0]
    mono, over, two = max(steps(m, m)), max(steps(s, m)), max(steps(s, s))
    assert over < 1.3 * mono and over < 1.1 * two


@pytest.fixture
def switched(monkeypatch):
    monkeypatch.setenv("DN2_CHAIN", "1")
    monkeypatch.setenv("DN2_STEREO", "1")


@pytest.mark.parametrize("env", ({}, {"DN2_CHAIN": "1"}, {"DN2_STEREO": "1"}))
def test_off_without_both_switches(monkeypatch, env):
    for name in ("DN2_CHAIN", "DN2_STEREO"):
        monkeypatch.setenv(name, "0")            # (unset, a switch is what the tree records)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    from dnfw.sampler import dt2lamp as DT
    L = SL.layout()                              # (2.1) STRETCH's code is in the dt2 lamp's unit
    assert L.right is None and set(P.program_spans(L, 0x1000)) == {"smp", DT.SPAN if DT.on() else stretch.SPAN}


def test_the_second_span(switched):
    """the switched program's spans (2.1, the dt2 lamp: smp.asm and the lamp's unit): every jump's target is a label of one
    of them, once; and the way between them is the absolute 48-bit JUMP"""
    L = SL.layout()
    texts = P.program_spans(L, 0x1000)
    from dnfw.sampler import dt2lamp as DT
    assert set(texts) == ({"smp", DT.SPAN} if DT.on() else {"smp", stereo.SPAN, stretch.SPAN})
    labels = [m for t in texts.values() for m in re.findall(r"^(\w+)\.:", t, re.M)]
    assert len(labels) == len(set(labels))
    assert {m for t in texts.values() for m in re.findall(r"// -> (\w+)\.", t)} <= set(labels)
    assert f"DM({L.right.mask:#x}) = R0;" in texts["smp"]


def test_the_pool_rule_takes_a_stereo_entry_with_the_switches(switched, monkeypatch):
    data = SL.pool_bytes([STEREO], SM.POOL_DDR, fmts=[I16S])

    def word(a):
        return struct.unpack_from("<I", data, a - SM.POOL_DDR)[0]
    assert SL.slot_plays(word, SM.POOL_DDR, 0)
    monkeypatch.setenv("DN2_CHAIN", "0")
    assert not SL.slot_plays(word, SM.POOL_DDR, 0)
