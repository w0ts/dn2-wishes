"""v1.08 (kittito's fork, T20 + T25): a forward mono int16 sample voice at phase 0 whose step is exactly 1, 1/2, 1/4 or 1/8 had a
reader of its own. Since 2026-12-24 the sample voices' block path (dnfw.sampler.fastread, test_sampler_fast), packed, is the faster at each of
these steps and makes them all. Held here at these steps to the old path (program.per_sample), voice, decimator and block, bit for bit, including
a retrigger's second fade pass (his T25 test, adapted). The control: a reader that rounds one tick differently is seen."""
from __future__ import annotations

import random

import pytest

from dnfw.sampler import fastread as FRD
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import program as P


def _state(h):
    return tuple(h.mem.get(base + k) for base, size in
                 ((h.L.state, P.STATE_STRIDE), (h.L.dec, P.DEC_STRIDE), (SL.BUF, 128)) for k in range(0, size, 4))


def _pair(monkeypatch, rate, blocks=9, hits=(1, 5), name="ONESHOT", ticks=None):
    rng = random.Random(25)
    pcm = [rng.randint(-32768, 32767) / 32768 for _ in range(4096)]
    fast = SL.Harness(0, [pcm], [rate], [SM.FMT_I16])
    slow = SL.Harness(0, [pcm], [rate], [SM.FMT_I16])
    for h in fast, slow:
        h.defaults()
    ours, diffs = [], []
    real = ticks or FRD.ticks

    def observe(p, L):
        ours.append(1)
        real(p, L)
    for b in range(blocks):
        with monkeypatch.context() as m:
            m.setattr(FRD, "ticks", observe)
            fast.block(SM.TYPE_OF[name], 60.0, b in hits)
        with monkeypatch.context() as m:
            m.setattr(P, "FAST", False)
            slow.block(SM.TYPE_OF[name], 60.0, b in hits)
        diffs.append(_state(fast) != _state(slow))
    return fast, slow, ours, diffs


@pytest.mark.parametrize("rate", [0.25, 0.5, 1.0, 2.0, 1.0594630943592953])     # (steps 1/8, 1/4, 1/2, 1 and a semitone up)
def test_the_block_path_is_the_old_path_bit_for_bit(monkeypatch, rate):
    fast, slow, ours, diffs = _pair(monkeypatch, rate)
    assert not any(diffs)
    assert len(ours) == 9                              # every block from the note on, and the retrigger's two passes
    assert 3 * fast.steps < slow.steps


def test_the_comparison_sees_a_wrong_tick(monkeypatch):
    """the control: a reader that floors one tick one step lower in the scratch"""
    real = FRD.ticks

    def wrong(p, L):
        real(p, L)
        a = L.fast + FRD.W_OFF + 4 * (8 + 7)
        p.mem.put(a, p.mem.get(a) ^ 0x00010000)
    _, _, ours, diffs = _pair(monkeypatch, 1.0, ticks=wrong)
    assert ours and any(diffs)
