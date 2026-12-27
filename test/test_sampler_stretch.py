"""2026-12-25: STRETCH with a search (dnfw.sampler.stretch, docs/design/sampling/stretch-capicola.md section 11) in the model: its length,
its pitch, its splices against a full search in numpy, what it reads of the pool, a stereo sample's shared splices, 16 voices at once.
The DSP's own code against this model: scripts/sharc_pair_step.py."""

from __future__ import annotations

import math
import random
import re

import numpy as np
import pytest

from dnfw.perc import machines as PM
from dnfw.perc import program as PP
from dnfw.perc.dsl import Prog, bits, flt
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import pair, stretch
from dnfw.sampler import program as P

STRETCH = SM.TYPE_OF["STRETCH"]
F32, I16, I16S = 0, SM.FMT_I16, SM.FMT_I16S
BAR = 24000                                      # output samples: 1 bar at 480 BPM
REV, REV_LOOP, FWD_LOOP, FWD = 0, 40, 80, 127    # PLAY
SIDES = pair.Sides(mask=0x2F0000, blocks=0x2F0100, dec=0x2F1000)
SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0)              # frames a sample: four times slower .. four times faster


def sine(n, f=440.0, a=0.5):
    return [a * math.sin(2 * math.pi * f * k / 48000) for k in range(n)]


def music(n, seed=1):
    """three notes, their overtones, a little noise"""
    g = random.Random(seed)
    x = np.zeros(n)
    k = np.arange(n) / 48000
    for f in (110.0, 164.8, 277.2):
        for h in range(1, 6):
            x += 0.12 / h * np.sin(2 * math.pi * f * h * k + g.uniform(0, 6))
    return [float(v) + 0.004 * g.uniform(-1, 1) for v in x]


def tempo(h, bpm):
    """the frame's tempo word, its neighbour (a track's TUNE) kept"""
    a = (PM.FRAME + P.TEMPO_OFFSET) & ~3
    h.mem.put(a, h.mem.get(a) & 0xFFFF0000 | round(bpm * 120))


class Player:
    """a STRETCH voice; every read of the pool's frames outside the sample is kept in STRAY"""

    def __init__(self, x, fmt=F32, play=FWD, strt=0, length=127, bpm=480.0, t=0):
        self.h = h = SL.Harness(t, samples=[x], rates=[1.0], fmts=[fmt])
        size = 2 if fmt == I16 else 4
        base = h.mem.get(h.L.pool + 8)
        self.stray = []

        def read(a, _was=h.words):
            if h.L.pool + SM.DATA_OFFSET <= a < h.L.pool + SM.REC_OFFSET and not base & ~3 <= a < base + size * len(x):
                self.stray.append(a)
            return _was.get(a, 0)
        h.mem.read = read
        h.L.right = SIDES if fmt == I16S else None
        h.defaults()
        h.set(SM.PLAY_REC, play)
        h.set(SM.STRT_REC, strt)
        h.set(SM.LEN_REC, length)
        h.set(SM.BARS_REC, 0)
        tempo(h, bpm)
        self.v = h.L.state + P.STATE_STRIDE * t

    def word(self, w):
        return self.h.mem.get(self.v + 4 * P.V[w])

    def int(self, w):
        x = self.word(w)
        return x - (1 << 32) if x >> 31 else x

    def block(self, trig=False, note=60.0):
        if self.h.L.right:
            pair.new_block(Prog("run", mem=self.h.mem, fast=True), self.h.L)
        out = self.h.block(STRETCH, note, trig)
        if self.h.L.right and self.h.mem.get(SIDES.mask) >> self.h.t & 1:
            self.right = [flt(self.h.mem.get(SIDES.blocks + 0x80 * self.h.t + 4 * k)) for k in range(32)]
        else:
            self.right = None
        return out

    def run(self, blocks, note=60.0):
        out = []
        for b in range(blocks):
            out += self.block(b == 0, note)
        return out


def level(x, lo=1100):
    """each 256 samples' RMS from LO"""
    a = np.array(x[lo:len(x) // 256 * 256])
    a = a[:len(a) // 256 * 256].reshape(-1, 256)
    return np.sqrt((a * a).mean(1))


@pytest.mark.parametrize("speed", SPEEDS)
@pytest.mark.parametrize("play", (FWD, REV))
def test_a_note_lasts_its_bars_and_keeps_its_pitch_and_level(speed, play):
    p = Player(sine(int(speed * BAR), 375.0), play=play)
    out = p.run(BAR // 32 + 100)
    heard = [k for k, v in enumerate(out) if abs(v) > 0.02]
    # the end may come up to the reach early (the head ahead of the grid), and is never late by more than two blocks
    assert BAR - 2200 < heard[-1] < BAR + 100, (speed, play, heard[-1])
    x = np.array(out[2048:18432]) * np.hanning(16384)
    peak = int(np.argmax(np.abs(np.fft.rfft(x)))) * 48000 / 16384
    assert abs(peak - 375) <= 3
    r = level(out[:heard[-1] - 256])
    assert r.max() / r.min() < 1.06, "the crossfades of a sine join in phase"
    assert not p.stray


@pytest.mark.parametrize("fmt", (F32, I16))
def test_at_the_own_speed_it_is_the_sample(fmt):
    x = music(BAR)
    x = [round(v * 32768) / 32768 for v in x]
    out = Player(x, fmt).run(BAR // 32)
    want = np.array(x)
    got = np.array(out)
    g = float(got[64:20000] @ want[64:20000] / (want[64:20000] @ want[64:20000]))
    assert np.abs(got[64:BAR - 128] - g * want[64:BAR - 128]).max() < 1e-6
    assert 0.5 < g < 2


def splices(p, blocks, note=60.0):
    """[(the head, the jump, the grid less the head)] of each splice, in frames of the play direction (FWD, whole sample)"""
    out = []
    for b in range(blocks):
        before = p.int("pos"), flt(p.word("gp0")), p.int("ph0"), p.int("jj"), p.word("seg")
        p.block(b == 0, note)
        if b > 1 and p.int("ph0") == 32 and before[4] == 1:
            out.append((before[0], before[3], before[1]))
        if not p.word("on") and b > 2:
            break
    return out


def score(x, u, lags):
    t = x[u:u + 1024]
    out = []
    for lag in lags:
        z = x[u + lag:u + lag + 1024]
        n = float(t @ z)
        out.append(n * abs(n) / (float(t @ t) * float(z @ z) + 1e-9))
    return np.array(out)


@pytest.mark.parametrize("speed", SPEEDS)
def test_its_splices_are_as_good_as_a_full_searchs(speed):
    """the likeness (n |n| / (Et Ez), 1 at best) of what it joins, against the best of every frame of the same range less the same loss.
    0.08 on the mean and 0.25 on each: what the shortcut (every 16th frame, the best place refined) gave up in stretch_compare's renders"""
    x = music(int(speed * 2 * BAR), 3)
    p = Player(x, bpm=240.0)
    got = splices(p, 2 * BAR // 32)
    assert len(got) >= (0 if speed == 1.0 else 15), len(got)
    a = np.array(x)
    lost = []
    for u, jump, gap in got:
        if jump == 0 or u + 1024 + gap + 768 + 1024 > len(x):
            continue
        lo, hi = max(int(gap) - 768, -u), int(gap) + 768
        assert lo - 40 <= jump <= hi + 40, "inside the reach"
        lags = np.arange(lo, hi + 1)
        loss = 0.1 * np.abs(lags - gap) / 768
        lost.append(float((score(a, u, lags) - loss).max() - (score(a, u, [jump])[0] - 0.1 * abs(jump - gap) / 768)))
    if speed != 1.0:
        assert len(lost) >= 10 and np.mean(lost) < 0.08 and max(lost) < 0.25, (np.mean(lost), max(lost))


@pytest.mark.parametrize("speed", (0.25, 0.5, 2.0, 4.0))
def test_a_grain_is_its_length_and_the_head_stays_by_the_grid(speed):
    p = Player(music(int(speed * 2 * BAR)), bpm=240.0)
    longest = 0
    for b in range(2 * BAR // 32 - 100):
        p.block(b == 0)
        longest = max(longest, p.int("ph0"))
        assert abs(flt(p.word("gp0"))) <= 768 + abs(speed - 1) * 2048 + 64
    assert longest == 2048, "the search is never late for one voice"


@pytest.mark.parametrize("speed", (0.5, 4.0))
def test_a_note_starts_on_its_own_frames_alone(speed):
    """no crossfade from other material: the first grain is the sample from its start"""
    n = int(speed * BAR)
    x = [0.0] * (n // 2) + [0.9] * (n - n // 2)                         # the sample's end is loud, its start silent
    assert max(map(abs, Player(x).run(20))) == 0
    x = music(n)
    got = np.array(Player(x).run(60))
    g = float(got[64:1900] @ np.array(x[64:1900]) / np.sum(np.square(x[64:1900])))
    assert np.abs(got[64:1900] - g * np.array(x[64:1900])).max() < 1e-6


@pytest.mark.parametrize("fmt", (F32, I16, I16S))
@pytest.mark.parametrize("play", (REV, REV_LOOP, FWD_LOOP, FWD))
@pytest.mark.parametrize("sizes", ((1, 3, 40, 1023), (2047, 2048, 2049), (3000, 4097)))
def test_no_read_outside_the_sample(sizes, play, fmt):
    g = random.Random(play * 8 + fmt + sizes[0] * 1024)
    for n in sizes:
        x = [g.uniform(-0.5, 0.5) for _ in range(n)]
        x = list(zip(x, reversed(x), strict=True)) if fmt == I16S else x
        for strt, length, bpm, note in ((0, 127, 480.0, 60.0), (126, 1, 120.0, 84.0), (1, 126, 500.0, 40.0)):
            p = Player(x, fmt, play, strt, length, bpm)
            out = p.run(150, note)
            assert not p.stray, (n, strt, length, [hex(a) for a in p.stray[:3]])
            assert all(math.isfinite(v) and abs(v) < 2 for v in out)


@pytest.mark.parametrize("play", (REV, REV_LOOP, FWD_LOOP, FWD))
def test_the_knobs_and_the_tempo_move_while_it_plays(play):
    g = random.Random(play)
    p = Player(music(9000), I16, play)
    for b in range(1500):
        if b % 37 == 5:
            p.h.set(SM.STRT_REC, g.randrange(128))
            p.h.set(SM.LEN_REC, g.randrange(128))
        if b % 53 == 9:
            p.h.set(SM.PLAY_REC, g.choice((REV, REV_LOOP, FWD_LOOP, FWD)))
        if b % 11 == 3:
            tempo(p.h, g.uniform(40, 540))
        out = p.block(b % 400 == 0, g.uniform(24, 100))
        assert all(math.isfinite(v) and abs(v) < 2.5 for v in out)
    assert not p.stray


def test_a_moving_tempo_moves_the_grid_not_the_pitch():
    p = Player(sine(60000), bpm=480.0)
    out = []
    for b in range(900):
        tempo(p.h, 480 - 240 * b / 900)
        out += p.block(b == 0)
    r = level(out)
    assert r.max() / r.min() < 1.08
    zc = sum(1 for a, b in zip(out[2048:], out[2049:]) if (a < 0) != (b < 0))
    assert abs(zc / (len(out) - 2048) * 24000 - 440) < 5


@pytest.mark.parametrize("play", (REV_LOOP, FWD_LOOP))
@pytest.mark.parametrize("speed", (0.25, 0.5, 2.0, 4.0))
def test_a_loop_goes_round_without_a_gap(play, speed):
    n = int(speed * BAR) // 480 * 480                                    # whole periods of 100 Hz
    p = Player(sine(n, 100.0), play=play)
    r = level(p.run(3 * BAR // 32))
    assert p.word("on") and r.max() / r.min() < 1.15 and not p.stray


def test_a_retrigger_forgets_the_old_notes_search():
    x = music(2 * BAR)
    a, b = Player(x), Player(x)
    for k in range(20 + 9):                                              # (a search has begun: ASK is 8 blocks in)
        a.block(k in (0, 20 + 8))
    for k in range(5):
        b.block(k == 4)
    for k in range(200):
        assert a.block() == b.block(), k


STEREO = list(zip(music(2 * BAR, 5), music(2 * BAR, 6), strict=True))


def _q(v):
    return round(v * 32768) / 32768


@pytest.mark.parametrize("play", (FWD, REV))
def test_equal_sides_are_the_mono_sample(play):
    x = [_q(v) for v in music(2 * BAR)]
    s, m = Player(list(zip(x, x, strict=True)), I16S, play), Player(x, I16, play)
    for b in range(400):
        out, want = s.block(b == 0), m.block(b == 0)
        assert (s.right or out) == out
        assert max(abs(a - c) for a, c in zip(out, want)) < 1e-6
    assert s.word("on")


def test_a_stereo_sample_keeps_its_sides_and_shares_its_splices():
    s = Player([(_q(a), _q(b)) for a, b in STEREO], I16S)
    mid = Player([0.5 * (_q(a) + _q(b)) for a, b in STEREO])
    for b in range(500):
        left, want = s.block(b == 0), mid.block(b == 0)
        assert s.int("pos") == mid.int("pos") and s.int("ph0") == mid.int("ph0")
        if b > 1:
            assert s.right is not None and s.right != left
            assert max(abs(0.5 * (a + c) - w) for a, c, w in zip(left, s.right, want)) < 1e-6


def _sixteen(x, starts, blocks):
    """16 voices in one memory; [(steps, stages run, the grains' clocks)] a block"""
    h = SL.Harness(0, samples=[x], rates=[1.0], fmts=[I16])
    hs = [h]
    for t in range(1, 16):
        o = SL.Harness.__new__(SL.Harness)
        o.__dict__.update(h.__dict__)
        o.t = t
        hs.append(o)
    for o in hs:
        o.defaults()
        o.set(SM.PLAY_REC, FWD_LOOP)
        o.set(SM.BARS_REC, 0)
    tempo(h, 240)
    out = []
    for b in range(blocks):
        stretch.new_block(Prog("run", mem=h.mem, fast=True))
        steps, ran, clocks = 0, 0, []
        for t in range(16):
            a = PM.FRAME + 148 + 2 * t
            w = h.mem.get(a & ~3)
            h.mem.put(a & ~3, (w & 0xFFFF) | (STRETCH << 16) if a & 2 else (w & 0xFFFF0000) | STRETCH)
            h.mem.put(PP.NOTE_CELLS + 4 * t, bits(60.0))
            trig = 1 << (16 + t) if starts[t] == b else 0
            h.mem.put(PP.TRIG_WORD, trig)
            h.mem.put(PP.MNM_SCRATCH + PP.TRIG_EFF_OFF, trig)
            h.mem.put(PP.BUFFERS + 4 * t, SL.BUF)
            was = h.mem.get(stretch.JOB["ran"])
            p, _ = P.run_voice(h.L, None, t, STRETCH, mem=h.mem)
            steps += p.steps
            ran += h.mem.get(stretch.JOB["ran"]) - was
            clocks.append(h.mem.get(h.L.state + P.STATE_STRIDE * t + 4 * P.V["ph0"]))
        out.append((steps, ran, clocks))
    return out


@pytest.mark.parametrize("apart", (0, 3))
def test_sixteen_voices_that_splice_together_search_in_turn_and_in_time(apart):
    rows = _sixteen(music(BAR), [apart * k for k in range(16)], 200)
    assert max(ran for _s, ran, _c in rows) == 1, "one stage a block, whatever the voices"
    assert max(max(c) for _s, _r, c in rows) == 2048, "every splice comes at its grain's end"


def test_its_code_is_one_span_and_its_room_is_its_own():
    from dnfw.sampler import dt2lamp as DT
    text = P.program_spans(SL.layout(), 0xB80000)
    span = DT.SPAN if DT.on() else stretch.SPAN          # (2.1) STRETCH's code is in the dt2 lamp's unit
    assert {"smp", span} <= set(text)
    code = text[span]
    assert code.count(".SECTION/PM seg_pmco;") == 1
    for m in re.findall(r"JUMP 0x0;\s+// -> (\S+)\.", code):
        assert any(f"{m}.:" in t for t in text.values()), m


# -- ALGO -------------------------------------------------------------------------------------------------------------------------
def turned(x, fmt=F32, algo="SMOOTH", **k):
    p = Player(x, fmt, **k)
    p.h.set_word(SM.ALGO_REC, SM.algo_word(algo))
    return p


def hits(n, every, seed=3):
    """a decaying burst every EVERY frames"""
    g = random.Random(seed)
    x = np.zeros(n)
    for at in range(0, n, every):
        m = min(4000, n - at)
        x[at:at + m] += [0.6 * math.exp(-j / 500) * g.uniform(-1, 1) for j in range(m)]
    return [float(v) for v in x]


@pytest.mark.parametrize("word", (0, 0x4000, 60 << 8 | SM.OCT_TAG, 1 << 8 | SM.OCT_TAG, 1 << 8, 7 << 8 | SM.ALGO_MARK, SM.algo_word("SMOOTH")))
def test_a_word_that_is_not_algos_own_is_smooth(word):
    """an older project's, SLICE's OCT left in the slot, a later version's"""
    x = hits(BAR * 2, 5000)
    a, b = Player(x), Player(x)
    b.h.set_word(SM.ALGO_REC, word)
    assert a.run(300) == b.run(300)


@pytest.mark.parametrize("play", (FWD, FWD_LOOP))
@pytest.mark.parametrize("speed", (0.5, 0.75, 1.5))
def test_beats_plays_each_attack_once_at_its_time(speed, play):
    """the source's frame a head is at, block by block: every attack passed once, at the tempo's time"""
    n, every = 48000, 6000
    p = turned(hits(n, every), algo="BEATS", play=play, bpm=480 * speed * BAR / n)
    passed, heads = [], []
    for b in range(int(n / speed) // 32 - 80):
        p.block(b == 0)
        heads.append((p.int("pos") + flt(p.word("frac")), p.word("dg")))
    for at in range(every, n - every, every):
        times = [32 * (k + 1) - (u - at) for k, (u, _old) in enumerate(heads) if u - 32 < at <= u]
        assert len(times) == 1, (at, times)
        passed.append(times[0] - at / speed)
    assert max(map(abs, passed)) < 60, passed    # (the finder takes an attack up to 24 frames early)


@pytest.mark.parametrize("algo", ("BEATS", "PADS"))
def test_algo_at_the_own_speed_is_the_sample(algo):
    x = music(BAR)
    assert turned(x, algo=algo).run(BAR // 32 - 80) == Player(x).run(BAR // 32 - 80)


@pytest.mark.parametrize("algo", ("BEATS", "PADS"))
@pytest.mark.parametrize("speed", (0.25, 0.5, 2.0, 4.0))
def test_algo_keeps_a_sines_level_and_length(algo, speed):
    p = turned(sine(int(speed * BAR), 375.0), algo=algo)
    out = p.run(BAR // 32 + 100)
    heard = [k for k, v in enumerate(out) if abs(v) > 0.02]
    assert BAR - 2700 < heard[-1] < BAR + 100
    r = level(out[:heard[-1] - 256])
    assert r.max() / r.min() < 1.06 and not p.stray


@pytest.mark.parametrize("speed", (0.5, 2.0))
def test_pads_grains_are_2560_and_fade_over_2048(speed):
    p = turned(music(int(speed * 2 * BAR)), algo="PADS", bpm=240.0)
    clocks, fading = [], []
    for b in range(2 * BAR // 32 - 200):
        p.block(b == 0)
        clocks.append(p.int("ph0"))
        fading.append(p.int("ph0") if p.word("dg") else 0)
    assert max(clocks) == 2560 and max(fading) == 2048 - 32


@pytest.mark.parametrize("algo", ("BEATS", "PADS"))
@pytest.mark.parametrize("fmt", (I16, I16S))
@pytest.mark.parametrize("play", (REV, REV_LOOP, FWD_LOOP, FWD))
def test_algo_reads_nothing_outside_the_sample(play, fmt, algo):
    g = random.Random(play * 8 + fmt)
    for n in (1, 3, 40, 1023, 2047, 2049, 4097, 9000):
        x = [g.uniform(-0.5, 0.5) * (1 if k % 3000 < 300 else 0.05) for k in range(n)]
        x = list(zip(x, reversed(x), strict=True)) if fmt == I16S else x
        for strt, length, bpm, note in ((0, 127, 480.0, 60.0), (126, 1, 120.0, 84.0), (1, 126, 500.0, 40.0)):
            p = turned(x, fmt, algo, play=play, strt=strt, length=length, bpm=bpm)
            out = p.run(200, note)
            assert not p.stray, (n, strt, length, [hex(a) for a in p.stray[:3]])
            assert all(math.isfinite(v) and abs(v) < 2 for v in out)


@pytest.mark.parametrize("speed", (0.5, 1.5, 2.0))
@pytest.mark.parametrize("fmt", (I16, I16S))
def test_algo_turned_under_a_note_makes_no_click(fmt, speed):
    """a low sine's largest step from one sample to the next, ALGO turned every 7 to 40 blocks, in and out of its fades
    (BEATS' finder, begun under a note, once took the wave's own swell for an attack and landed on it in 32 samples)"""
    n = int(speed * 4 * BAR)
    x = sine(n, 90.0)
    x = list(zip(x, sine(n, 60.0), strict=True)) if fmt == I16S else x
    g = random.Random(9)
    p = Player(x, fmt, bpm=120.0)
    out, turn = [], 5
    for b in range(4 * BAR // 32 - 100):
        if b == turn:
            p.h.set_word(SM.ALGO_REC, SM.algo_word(g.choice(SM.ALGOS)))
            turn += g.randrange(7, 40)
        out += p.block(b == 0)
    a = np.array(out[64:])
    step = 2 * math.pi * 90 / 48000 * 0.5        # the sine's own steepest
    g0 = np.abs(a).max() / 0.5
    assert np.abs(np.diff(a)).max() < 1.25 * step * g0, np.abs(np.diff(a)).max() / (step * g0)
    assert not p.stray


@pytest.mark.parametrize("algo", ("BEATS", "PADS"))
def test_a_retrigger_in_a_fade_forgets_the_old_notes_state(algo):
    x = hits(2 * BAR, 5000)
    for at in (75, 77, 90, 141, 150, 160):       # in and round fades and landings of the old note
        a, b = turned(x, algo=algo, bpm=240.0), turned(x, algo=algo, bpm=240.0)
        for k in range(at + 1):
            a.block(k in (0, at))
        b.block()
        b.block(True)
        for k in range(300):
            assert a.block() == b.block(), (at, k)


@pytest.mark.parametrize("algo", ("BEATS", "PADS"))
def test_algo_a_stereo_sample_shares_its_splices(algo):
    x = [(_q(a), _q(0.5 * b)) for a, b in zip(hits(2 * BAR, 5000), music(2 * BAR, 6), strict=True)]
    s = turned(x, I16S, algo, bpm=180.0)
    mid = turned([0.5 * (a + b) for a, b in x], algo=algo, bpm=180.0)
    for b in range(900):
        left, want = s.block(b == 0), mid.block(b == 0)
        assert s.int("pos") == mid.int("pos") and s.int("ph0") == mid.int("ph0")
        if s.right:
            assert max(abs(0.5 * (a + c) - w) for a, c, w in zip(left, s.right, want)) < 1e-6
