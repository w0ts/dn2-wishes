"""2026-12-14 (opt16-smp): the sample reader's block path (dnfw.sampler.fastread) is the per-sample path, bit for bit.

Each case plays the same notes and knobs twice in the model, with the block path (program.FAST) and without, and
compares every block's output words and, after each block, every word of the voice's state and decimator. The
cases cover the five machines on the DT2 reader, both formats, the four play modes, loops, pitches from far below a
sample's own rate to past the block path's RATE_MAX, retriggers (the old note's fade and the sum), notes reaching
their ends, and the first block's fade in; and that the block path is taken (most blocks of a held note)."""

from __future__ import annotations

import math
import random
import struct

import pytest

from dnfw.sampler import fastread as FRD
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import program as P

READER = ("ONESHOT", "REPITCH", "GRID", "SLICE", "WERP")


def _words(h, t=0):
    L = h.L
    st = [h.mem.get(L.state + P.STATE_STRIDE * t + 4 * k) for k in range(P.STATE_STRIDE // 4)]
    dec = [h.mem.get(L.dec + P.DEC_STRIDE * t + 4 * k) for k in range(P.DEC_WORDS)]
    return st, dec


def _bits(xs):
    return [struct.unpack("<I", struct.pack("<f", x))[0] if not math.isnan(x) else -1 for x in xs]


def _case(seed: int):
    g = random.Random(seed)
    name = g.choice(READER)
    fmt = g.choice((0, 1))
    n = g.choice((3000, 9000, 20000))
    samples = [[math.sin(0.013 * k * (1 + g.random())) * 0.8 + 0.1 * g.uniform(-1, 1) for k in range(n)]]
    rate = g.choice((0.25, 0.5, 1.0))
    slices = [[(n * k // 8, n * (k + 1) // 8, n * k // 8) for k in range(8)]]
    recs = {SM.TUNE_REC: g.choice((60, 60, 48, 72, 84, 96, 108, 124, 4)), SM.PLAY_REC: g.choice((0, 40, 80, 127)),
            SM.SAMP_REC: 1, SM.LEV_REC: g.choice((100, 64, 127)), SM.STRT_REC: g.choice((0, 0, 10, 60)),
            SM.LEN_REC: g.choice((127, 127, 100, 30, 5)), SM.LOOP_REC: g.choice((0, 20, 90)),
            SM.SLEN_REC: g.choice((0, 2, 5))}
    notes = [g.choice((24.0, 48.0, 60.0, 67.0, 84.0, 96.0)) for _ in range(3)]
    trigs = sorted(g.sample(range(1, 30), g.choice((1, 2, 3))))
    return name, fmt, samples, rate, slices, recs, notes, trigs


def _run(case, fast: bool, blocks: int = 34):
    name, fmt, samples, rate, slices, recs, notes, trigs = case
    P.FAST = fast
    try:
        h = SL.Harness(0, samples=samples, rates=[rate], fmts=[fmt], slices=slices)
        h.defaults()
        for r, v in recs.items():
            h.set(r, v)
        a = SL.PM.FRAME + P.TEMPO_OFFSET
        w = h.mem.get(a & ~3)
        h.mem.put(a & ~3, (w & 0xFFFF0000) | 130 * 120)
        out, states = [], []
        k = 0
        for b in range(blocks):
            trig = b in trigs
            if trig:
                k += 1
            out.append(_bits(h.block(SM.TYPE_OF[name], notes[min(k, 2)], trig)))
            states.append(_words(h))
        return out, states
    finally:
        P.FAST = True


@pytest.mark.parametrize("seed", range(48))
def test_the_block_path_is_the_per_sample_path(seed):
    case = _case(seed)
    fast, slow = _run(case, True), _run(case, False)
    for b, (x, y) in enumerate(zip(fast[0], slow[0])):
        assert x == y, f"{case[0]} block {b}: output differs"
    for b, (x, y) in enumerate(zip(fast[1], slow[1])):
        assert x == y, f"{case[0]} block {b}: voice state differs"


def _loop_case(seed: int):
    """ONESHOT, PLAY FWD LOOP, in a sample of a few hundred frames: a block goes round the loop up to many times, and starts before it"""
    g = random.Random(1000 + seed)
    n = g.choice((97, 200, 331, 700))
    samples = [[0.9 * math.sin(0.05 * k * k / n) + 0.05 * g.uniform(-1, 1) for k in range(n)]]
    recs = {SM.TUNE_REC: g.choice((60, 57, 67, 72, 84)), SM.PLAY_REC: 80, SM.SAMP_REC: 1, SM.LEV_REC: 100,
            SM.STRT_REC: g.choice((0, 0, 7, 31)), SM.LEN_REC: g.choice((12, 40, 90, 127)), SM.LOOP_REC: g.choice((0, 13, 25, 61)),
            SM.SLEN_REC: 0}
    return "ONESHOT", seed % 2, samples, g.choice((0.5, 1.0, 1.37)), None, recs, [60.0, 67.0, 55.0], [1, 9]


@pytest.mark.parametrize("seed", range(24))
def test_a_block_round_a_loop_is_the_per_sample_path(seed):
    case = _loop_case(seed)
    fast, slow = _run(case, True, 20), _run(case, False, 20)
    assert any(any(x) for x in slow[0][2:]), "the loop is silent: nothing is compared"
    assert fast == slow


def test_loops_take_the_block_path():
    """a loop's end, however often a block passes it, and the frames before the loop: no block of a voice in a loop of 16 frames or
    more runs sample by sample"""
    total = 0
    for seed in range(24):
        real, slow = FRD.per_sample_ticks, []

        def spy(p, L, slow=slow, real=real):
            slow.append((p.mem.get(L.C["c"]), p.mem.get(L.C["b"])))
            real(p, L)
        FRD.per_sample_ticks = spy
        try:
            taken = _taken(_loop_case(seed), 20)
        finally:
            FRD.per_sample_ticks = real
        assert all(c - b < 16 for c, b in slow), (seed, slow[:3])
        total += len(taken)
    assert total >= 300


def _taken(case, blocks):
    """the blocks whose ticks ran a block at a time (fastread.ticks), one entry a pass"""
    taken = []
    real = FRD.ticks
    now = [0]

    def spy(p, L):
        taken.append(now[0])
        real(p, L)
    FRD.ticks = spy
    name, fmt, samples, rate, slices, recs, notes, trigs = case
    try:
        P.FAST = True
        h = SL.Harness(0, samples=samples, rates=[rate], fmts=[fmt], slices=slices)
        h.defaults()
        for r, v in recs.items():
            h.set(r, v)
        k = 0
        for b in range(blocks):
            now[0] = b
            trig = b in trigs
            if trig:
                k += 1
            h.block(SM.TYPE_OF[name], notes[min(k, 2)], trig)
    finally:
        FRD.ticks = real
    return taken


_HELD = ("ONESHOT", 1, [[0.5 * math.sin(0.01 * k) for k in range(40000)]], 0.5, None,
         {SM.TUNE_REC: 60, SM.PLAY_REC: 127, SM.SAMP_REC: 1, SM.LEV_REC: 100, SM.STRT_REC: 0,
          SM.LEN_REC: 127, SM.LOOP_REC: 0, SM.SLEN_REC: 0}, [60.0, 67.0, 72.0], [1, 6])


def _at(rate, notes):
    """_HELD as an int16 sample at RATE, its notes NOTES"""
    name, _fmt, samples, _rate, slices, recs, _notes, trigs = _HELD
    return name, SM.FMT_I16, samples, rate, slices, recs, notes, trigs


def test_a_held_note_takes_the_block_path():
    """a held note's blocks never run sample by sample, whatever its step (1/2, 1/4 and 1/8 were upstream's reader's: test_pcmfast)"""
    for rate, note in ((1.0, 60.0), (0.5, 60.0), (0.25, 60.0), (2.0, 60.0), (1.0, 67.0), (1.0, 55.0)):
        assert len(_taken(_at(rate, [note] * 3), 20)) >= 15, (rate, note)
    name, _fmt, *rest = _at(1.0, [60.0] * 3)
    assert len(_taken((name, SM.FMT_F32, *rest), 20)) >= 15


def test_first_block_and_retrigger_take_the_block_path():
    """stage 2: the note's first block (its fade in) and a retrigger's two passes (the old note's fade, the new
    one's first block and sum) run their ticks a block at a time too: the worst frame (16 notes struck at once)
    is not left on the per-sample path"""
    taken = _taken(_at(0.5, [60.0, 67.0, 72.0]), 10)
    assert taken.count(1) == 1                # the first note's first block
    assert taken.count(6) == 2


def _top(step, blocks: int = 12) -> int:
    """the end of the highest word of the shared scratch (from L.fast) that a held note reading STEP frames a tick writes; the block path made it"""
    case = _at(2 * step, [60.0] * 3)             # (a sample's rate is per output sample: two ticks)
    top = [0]
    real = FRD.ticks

    def spy(p, L):
        taken[0] += 1
        real(p, L)
    taken = [0]
    FRD.ticks = spy
    try:
        name, fmt, samples, rate, slices, recs, notes, _trigs = case
        h = SL.Harness(0, samples=samples, rates=[rate], fmts=[fmt], slices=slices)
        h.defaults()
        for r, v in recs.items():
            h.set(r, v)
        put = h.mem.put

        def watch(a, v):
            if h.L.fast <= a < h.L.fast + 0x1000:
                top[0] = max(top[0], a + 4 - h.L.fast)
            put(a, v)
        h.mem.put = watch
        for b in range(blocks):
            h.block(SM.TYPE_OF[name], notes[0], b == 1)
    finally:
        FRD.ticks = real
    assert taken[0] >= 5, (step, taken[0])
    return top[0]


def test_the_frames_end_before_the_wave_banks_cursor(monkeypatch):
    """the highest steps the block path takes fill BUF up to BYTES, never past it: DPRO-DDRW and DPRO-DENS keep their wave bank's cursor in
    the scratch's last four words (mnm.core DG_AT). The control: opt16-smp's first limit (720 frames) writes over it"""
    from dnfw.mnm import core as MC
    assert FRD.BYTES <= MC.DG_AT < MC.RENDER_BYTES
    assert FRD.BYTES - 0x80 < _top(FRD.RATE_MAX - 0.01) <= MC.DG_AT
    monkeypatch.setattr(FRD, "RATE_MAX", (720 - 16 - 2) / 64.0)
    assert _top(FRD.RATE_MAX - 0.01) > MC.DG_AT
