"""v1.08 (kittito's fork, T20 + T25, docs/t20-retrigger.md there): the fast PCM reader. A forward mono int16 sample voice at
phase 0 whose step is exactly 1, 1/2, 1/4 or 1/8, with its whole read inside its window, makes the block's 64 oversampled
ticks in one pass (coefficient rows copied once, PCM words reused across phases). Anything else takes the old tick path.
Held bit for bit to the old path, voice, decimator and block, including a retrigger's second fade pass (his T25 test,
adapted). The control: a reader that rounds one tick differently is seen.

Wishes 2.0 (2026-12-19): beside the sample voices' block path (dnfw.sampler.fastread, test_sampler_fast) it keeps the steps where
it is the faster of the two, 1/2, 1/4 and 1/8; at step 1 the block path makes the ticks. The old path is program.per_sample."""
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


def _pair(monkeypatch, rate, blocks=9, hits=(1, 5), name="ONESHOT", fast_fn=None):
    rng = random.Random(25)
    pcm = [rng.randint(-32768, 32767) / 32768 for _ in range(4096)]
    fast = SL.Harness(0, [pcm], [rate], [SM.FMT_I16])
    slow = SL.Harness(0, [pcm], [rate], [SM.FMT_I16])
    for h in fast, slow:
        h.defaults()
    batches, blocks_of_ours, diffs = [], [], []
    real, ticks = fast_fn or P._batch_i16, FRD.ticks

    def observe(p, L, *where):
        real(p, L, *where)
        if p.r[8]:
            batches.append(1)

    def ours(p, L):
        blocks_of_ours.append(1)
        ticks(p, L)
    for b in range(blocks):
        with monkeypatch.context() as m:
            m.setattr(P, "_batch_i16", observe)
            m.setattr(FRD, "ticks", ours)
            fast.block(SM.TYPE_OF[name], 60.0, b in hits)
        with monkeypatch.context() as m:
            m.setattr(P, "FAST", False)
            m.setattr(P, "_batch_i16", lambda p, L, *where: p.iconst(8, 0))
            slow.block(SM.TYPE_OF[name], 60.0, b in hits)
        diffs.append(_state(fast) != _state(slow))
    return fast, slow, batches, blocks_of_ours, diffs


@pytest.mark.parametrize("rate", [0.25, 0.5, 1.0])     # (steps 1/8, 1/4, 1/2: the sample's frames a 96 kHz tick)
def test_v108_fast_reader_is_the_old_path_bit_for_bit(monkeypatch, rate):
    fast, slow, batches, ours, diffs = _pair(monkeypatch, rate)
    assert not any(diffs)
    assert len(batches) >= 8 and not ours              # every block from the note on, and the retrigger's two passes: this reader
    assert fast.steps < slow.steps


def test_at_step_1_the_block_path_makes_the_ticks(monkeypatch):
    fast, slow, batches, ours, diffs = _pair(monkeypatch, 2.0)
    assert not any(diffs)
    assert len(ours) >= 8 and not batches
    assert fast.steps < slow.steps


def test_v108_other_pitches_never_batch(monkeypatch):
    fast, slow, batches, ours, diffs = _pair(monkeypatch, 1.0594630943592953)
    assert ours and not batches and not any(diffs)


def test_v108_the_comparison_sees_a_wrong_tick(monkeypatch):
    """the control: a reader that floors one phase's tick one step lower in the scratch"""
    real = P._batch_i16

    def wrong(p, L, ticks):
        real(p, L, ticks)
        if p.r[8]:
            a = ticks + 4 * 7
            p.mem.put(a, (p.mem.get(a) ^ 0x00010000))
    _, _, batches, _ours, diffs = _pair(monkeypatch, 1.0, fast_fn=wrong)
    assert batches and any(diffs)
