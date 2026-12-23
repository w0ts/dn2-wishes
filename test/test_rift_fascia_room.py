"""FASCIA's own admission (dnfw.rift.fascia_room): what it expects of a block, and what it does when there is no time for it. The
model's clock stands at 0, so a test moves the marks the guard would have written."""
from __future__ import annotations

import random

import numpy as np
import pytest

from dnfw.perc import guard as BG
from dnfw.rift import bench as B
from dnfw.rift import fascia_room as FR
from dnfw.rift import genie as GN
from dnfw.rift import walk as W
from dnfw.rift.fascia import machines as FM
from dnfw.rift.fascia import program as P
from dnfw.rift.perc import guard as G
from dnfw.waverider import lou

NAME = "FASCIA"
LIMIT = 401_040


class Bench:
    def __init__(self, places=None):
        self.g = B.GenieDsp(NAME, places=places)
        self.expected = None
        get = self.g.mem.get

        def seen(a: int, *k):
            if a == G.LIMIT:                                     # (it asks for the limit once it knows what it expects)
                self.expected = get(self.g.L.C["tmp6"])
            return get(a, *k)
        self.g.mem.get = seen

    def word(self, name: str) -> int:
        return self.g.mem.get(self.g.L.state + 4 * P.VOICE[name])

    def own(self, back: int) -> int:
        return self.g.mem.get(self.g.L.state + GN.ENGINES[NAME].stride - 4 * back)

    def block(self, kn, trig=False, into=0, took=0):
        """INTO: the cycles gone in the frame before this voice; TOOK: what its block will have cost"""
        self.g.base[G.MARK0], self.g.base[BG.START] = -into & 0xFFFFFFFF, -took & 0xFFFFFFFF
        self.g.mem.put(BG.FRESH, 0)
        f = B.Frame()
        f.slot(0, P.TYPE, B.rides(NAME), B.words(NAME, kn), 48.0, trig, 127)
        return self.g.block(f, [0])[0]


def named(kn) -> dict[str, int]:
    return {c: B.seen(NAME, B.words(NAME, kn))[c] for c in FM.CONTROLS}


@pytest.mark.parametrize("seed", range(3))
def test_it_expects_the_sum_of_its_settings(seed):
    r = random.Random(seed)
    for _ in range(12):
        kn = [r.randrange(128) for _ in FM.CONTROLS]
        g = Bench()
        g.block(kn, True, took=1000)
        assert g.expected == FR.cost_of(named(kn), "strike") and g.own(FR.LAST) == 0
        g.block(kn, took=90_000)
        assert g.expected == FR.cost_of(named(kn), "going")      # (a strike's cost says nothing of the next block's)
        g.block(kn, took=80_000)
        assert g.expected == 90_000 + (90_000 >> 4)              # the same panel: the last block's and a sixteenth


@pytest.mark.parametrize("state, far", ((0x200C9200, False), (lou.DDR_POOL[0][0], True), (lou.DDR_POOL[0][1] - 0x10000, True)))
def test_it_expects_more_with_its_state_in_ddr(state, far):
    kn = B.panel(NAME)
    g = Bench({0: state, 1: 0x31A940, 2: 0x81700000})
    g.block(kn, True)
    assert g.expected == FR.cost_of(named(kn), "strike", far)
    g.block(kn, took=10_000)
    assert g.expected == FR.cost_of(named(kn), "going", far)
    assert not far or g.expected == FR.cost_of(named(kn), "going") * 21 // 16


def test_a_knob_moved_under_the_voice_counts_at_once():
    low = B.panel(NAME)
    high = B.panel(NAME, WATR=100, SHIFT=100, ATK=60, FORM=90)
    g = Bench()
    g.block(low, True)
    for took in (50_000, 50_000):
        g.block(low, took=took)
    g.block(high, took=120_000)
    assert g.expected == FR.cost_of(named(high), "going") > 2 * 50_000
    g.block(low, took=118_000)                                   # back: the stages fade out, so at least the last cost
    assert g.expected == 120_000 + (120_000 >> 4)


def test_a_dear_turn_late_in_the_frame_is_left_out_and_a_cheap_one_plays():
    low, high = B.panel(NAME), B.panel(NAME, WATR=100, SHIFT=100, ATK=60, FORM=90)
    into = LIMIT - 60_000
    g = Bench()
    g.block(low, True)
    g.block(low, took=48_000)
    assert g.block(low, into=into, took=48_000).any() and g.word("dz") == 0
    g.block(high, into=into, took=1000)
    assert g.word("dz") == 1


def test_a_note_waits_for_room_then_is_struck():
    kn = B.panel(NAME)
    g, late = Bench(), Bench()
    first = [g.block(kn, k == 0) for k in range(3)]
    for k in range(3):
        assert not late.block(kn, k == 0, into=LIMIT - 40_000).any() and late.word("pending") == 1 and late.word("on") == 0
    assert all(np.array_equal(late.block(kn), x) for x in first)     # the same note, three blocks on


def test_a_note_waits_no_longer_than_an_owed_one():
    kn = B.panel(NAME)
    g = Bench()
    for k in range(FR.WAIT + 1):
        assert g.word("pending") == (k > 0)
        g.block(kn, k == 0, into=LIMIT)
    assert g.word("pending") == 0 and not g.block(kn).any()


def test_a_sounding_voice_fades_goes_on_and_rests_after_two():
    kn = B.panel(NAME)
    g = Bench()
    last = [g.block(kn, k == 0) for k in range(4)][-1][-1]
    out = g.block(kn, into=LIMIT)
    want = np.float32(last) * (1 - np.arange(1, 33, dtype=np.float32) / 32)
    assert np.array_equal(out, want.astype(np.float32)) and out[-1] == 0 and g.word("on") == 1
    assert g.block(kn).any() and g.word("dz") == 0                # it goes on
    g.block(kn, into=LIMIT)
    assert W.STEAL_AT == 2 and g.word("on") == 1
    g.block(kn, into=LIMIT)
    assert g.word("on") == 0 and not g.block(kn).any()


def test_a_new_note_on_a_sounding_voice_without_room():
    """the old voice's fade is the left-out block's, then the note is struck"""
    kn = B.panel(NAME)
    g = Bench()
    for k in range(4):
        g.block(kn, k == 0)
    assert g.block(kn, True, into=LIMIT).any() and g.word("on") == 0 and g.word("pending") == 1
    assert g.block(kn).any() and g.word("on") == 1 and g.word("pending") == 0


def test_the_guard_keeps_no_cost_of_it():
    g = Bench()
    g.block(B.panel(NAME), True)
    assert g.g.mem.get(BG.FRESH) == 1
    rest = Bench()
    rest.block(B.panel(NAME))
    assert rest.g.mem.get(BG.FRESH) == 0                         # a voice at rest: its own few cycles
