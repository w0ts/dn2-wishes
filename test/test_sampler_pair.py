"""2026-12-24: a stereo sample's two sides (dnfw.sampler.pair) against the mono reader, in the model.

The mono reader is the reference: a stereo sample whose sides are the same mono sample must give that sample's block on both, and
one with two different sides must give, on each, the block of a mono sample made of that side: every output word, over the reader's
machines, play modes, loops, pitches, retriggers, note starts and ends. The one allowed difference: backward, a tick whose taps
wrap adds them in the other order (one 16-bit step at most, before the decimator)."""

from __future__ import annotations

import math
import random
import struct

import pytest

from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import pair
from dnfw.sampler import program as P

SIDES = pair.Sides(mask=0x2F0000, blocks=0x2F0100, dec=0x2F1000)
READER = ("ONESHOT", "REPITCH", "GRID", "SLICE", "WERP")


def _f(words):
    return struct.unpack(f"<{len(words)}f", struct.pack(f"<{len(words)}I", *words))


class Voice:
    """one track's voice; STEREO: with the right sides' memory"""

    def __init__(self, samples, fmts, rate, slices, recs, stereo):
        self.h = SL.Harness(0, samples=samples, rates=[rate] * len(samples), fmts=fmts, slices=slices)
        self.h.L.right = SIDES if stereo else None
        self.h.defaults()
        for r, v in recs.items():
            self.h.set(r, v)
        at = SL.PM.FRAME + P.TEMPO_OFFSET          # (its other half is a control: TUNE)
        self.h.mem.put(at, self.h.mem.get(at) & 0xFFFF0000 | 130 * 120)

    def block(self, name, note, trig):
        """(left words, right words, had a right side)"""
        self.h.mem.put(SIDES.mask, 0)
        self.h.block(SM.TYPE_OF[name], note, trig)
        g = self.h.mem.get
        return [g(SL.BUF + 4 * k) for k in range(32)], [g(SIDES.blocks + 4 * k) for k in range(32)], g(SIDES.mask)


def _case(seed):
    g = random.Random(seed)
    n = g.choice((3000, 9000, 20000))
    a, b = ([math.sin(w * k) * 0.8 + 0.1 * g.uniform(-1, 1) for k in range(n)] for w in (0.013, 0.031))
    recs = {SM.TUNE_REC: g.choice((60, 60, 48, 72, 84, 96, 108, 4)), SM.PLAY_REC: g.choice((0, 40, 80, 127)),
            SM.LEV_REC: g.choice((100, 64, 127)), SM.STRT_REC: g.choice((0, 0, 10, 60)),
            SM.LEN_REC: g.choice((127, 127, 100, 30, 5)), SM.LOOP_REC: g.choice((0, 20, 90)), SM.SLEN_REC: g.choice((0, 2, 5))}
    return dict(name=g.choice(READER), a=a, b=b, rate=g.choice((0.25, 0.5, 1.0)), recs=recs,
                slices=[(n * k // 8, n * (k + 1) // 8, n * k // 8) for k in range(8)],
                notes=[g.choice((24.0, 48.0, 60.0, 67.0, 84.0, 96.0)) for _ in range(4)],
                trigs=sorted(g.sample(range(1, 30), g.choice((1, 2, 3)))))


def _play(c, sample, fmt, stereo, blocks=34):
    v = Voice([sample], [fmt], c["rate"], [c["slices"]], c["recs"], stereo)
    out, k = [], 0
    for b in range(blocks):
        k += b in c["trigs"]
        out.append(v.block(c["name"], c["notes"][k], b in c["trigs"]))
    return out


def _same(x, y, backward):
    if x == y:
        return True
    return backward and all(abs(p - q) < 4 / 32768 for p, q in zip(_f(x), _f(y), strict=True))


@pytest.mark.parametrize("seed", range(40))
def test_each_side_is_the_mono_reader(seed):
    c = _case(seed)
    back = c["recs"][SM.PLAY_REC] < 64
    both = _play(c, list(zip(c["a"], c["b"], strict=True)), SM.FMT_I16S, True)
    left, right = (_play(c, s, SM.FMT_I16, False) for s in (c["a"], c["b"]))
    heard = 0
    for b, ((l2, r2, bit), (l1, _x, _m), (r1, _y, _n)) in enumerate(zip(both, left, right, strict=True)):
        if bit:
            heard += any(w & 0x7FFFFFFF for w in l1)
            assert _same(l2, l1, back), f"{c['name']} block {b}: left"
            assert _same(r2, r1, back), f"{c['name']} block {b}: right"
        else:                                   # a block without a right side is silent
            assert not any(w & 0x7FFFFFFF for w in l2 + l1), f"{c['name']} block {b}: sounds without a right side"
    assert heard or not any(w & 0x7FFFFFFF for bl in left for w in bl[0])


@pytest.mark.parametrize("seed", range(12))
def test_a_mono_sample_is_unchanged(seed):
    """the stereo reader in the program, a mono sample playing: every word as without it, no right side"""
    c = _case(seed)
    x, y = (_play(c, c["a"], SM.FMT_I16, s) for s in (True, False))
    assert [b[0] for b in x] == [b[0] for b in y]
    assert not any(b[2] for b in x)


@pytest.mark.parametrize("order", ((1, 2), (2, 1)))
def test_a_retrigger_between_mono_and_stereo(order):
    """the old note's fade and the new note on both sides: each side the mono reader's sum"""
    g = random.Random(3)
    s1, s2 = ([0.5 * math.sin(w * k) + 0.1 * g.uniform(-1, 1) for k in range(9000)] for w in (0.02, 0.05))
    recs = {SM.PLAY_REC: 127, SM.TUNE_REC: 60}

    def play(samples, fmts, stereo):
        v = Voice(samples, fmts, 1.0, None, recs, stereo)
        out = []
        for b in range(14):
            v.h.set(SM.SAMP_REC, order[0] if b < 7 else order[1])
            out.append(v.block("ONESHOT", 65.0, b in (1, 7)))
        return out
    mixed = play([s1, list(zip(s2, s2, strict=True))], [SM.FMT_I16, SM.FMT_I16S], True)
    mono = play([s1, s2], [SM.FMT_I16] * 2, False)
    for b, ((l2, r2, bit), (l1, _r, _m)) in enumerate(zip(mixed, mono, strict=True)):
        assert l2 == l1, b
        if bit:
            assert r2 == l1, b
    assert mixed[7][2], "the block the two notes share has two sides"


@pytest.mark.parametrize("side", (0, 1))
def test_a_blown_side_silences_the_voice(side):
    """one non-finite sample on either side: both blocks zero, the voice ended (program.out_guard)"""
    s = [0.4 * math.sin(0.03 * k) for k in range(9000)]
    v = Voice([list(zip(s, s, strict=True))], [SM.FMT_I16S], 1.0, None, {SM.PLAY_REC: 127, SM.TUNE_REC: 60}, True)
    v.block("ONESHOT", 60.0, True)
    assert v.block("ONESHOT", 60.0, False)[2]
    v.h.mem.put((SIDES.dec if side else v.h.L.dec) + 4, 0x7F800000)       # an infinity in that side's decimator
    left, right, _bit = v.block("ONESHOT", 60.0, False)
    assert not any(left) and not any(right)
    assert not v.h.mem.get(v.h.L.state + 4 * P.V["on"])


def _steps(c, sample, fmt, stereo):
    v = Voice([sample], [fmt], c["rate"], [c["slices"]], c["recs"], stereo)
    v.block(c["name"], c["notes"][0], True)
    for _ in range(3):
        v.block(c["name"], c["notes"][0], False)
    before = v.h.steps
    v.block(c["name"], c["notes"][0], False)
    return v.h.steps - before


def test_a_stereo_voice_costs_less_than_two_mono_ones():
    c = dict(_case(0), name="ONESHOT", rate=1.0, notes=[67.0], recs={SM.PLAY_REC: 127, SM.TUNE_REC: 60})
    mono = _steps(c, c["a"], SM.FMT_I16, False)
    stereo = _steps(c, list(zip(c["a"], c["b"], strict=True)), SM.FMT_I16S, True)
    print("instructions a held block: mono", mono, "stereo", stereo)
    assert stereo < 1.4 * mono
