"""CONTACT and CHORUS as genie units (dnfw.rift.genie Engine.fx): their run mode on the genie's areas is DN2-Rift's
run_voice and live model bit for bit (each source, every knob, random panels), one voice a track, the loop rule without
RIFT's routing (two or more FX tracks taking each other), never stolen, and the quiet rest an FX voice has: a closed AMP
ends it, a pause of its source does not."""
from __future__ import annotations

import random

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift import walk as W
from dnfw.rift.perc import program as PP
from dnfw.rift.sampler import machines as SM

NAMES = ("CONTACT", "CHORUS")
QUIET = PP.MNM_QUIET_BLOCKS


def sound(scale: float = 1.0, seed: int = 3):
    """a source at the track blocks' scale (a voice's +-1 is about 11.6 there), another block each time"""
    def at(k: int):
        r = np.random.default_rng(1000 * seed + k)
        n = np.arange(32) + 32 * k
        return tuple((scale * (8.0 * np.sin(2 * np.pi * f * n / 48000.0) + r.normal(0, 1.0, 32))).astype(np.float32)
                     for f in (220.0, 330.0))
    return at


def test_the_addresses_are_our_bases():
    from dnfw.sampler import machines as OURS
    from dnfw.waverider import dsp, loader
    assert (SM.IN_BUF, SM.TRK_BUF, SM.TRK_STRIDE) == (OURS.IN_BUF, OURS.TRK_BUF, OURS.TRK_STRIDE)
    assert W.BLOCKS == GN.ENGINES["CONTACT"].program.BLOCKS == GN.ENGINES["CHORUS"].program.BLOCKS
    assert W.END == 0x26FD10 and W.FX_END <= loader.LDS and dsp.COUNT_DM


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("src", (0, 1, 2, 3, 12, 18))
def test_each_source(name, src):
    first, peak, _ = B.compare_fx(name, lambda k: B.panel(name, SRC=B.src_knob(src)), (1, 7), 16, sound())
    assert first is None and peak > 0.02, (first, peak)


@pytest.mark.parametrize("name", NAMES)
def test_its_own_track_and_gain_off_are_silent_and_read_nothing(name):
    nan = np.full(32, np.nan, np.float32)
    for kw in (dict(SRC=B.src_knob(3 + 5)), dict(GAIN=0)):
        first, peak, _ = B.compare_fx(name, lambda k: B.panel(name, **kw), (1,), 8, lambda k: (nan, nan))
        assert first is None and peak == 0.0


@pytest.mark.parametrize("kw", [dict(DEL=127, DEP=127, SPD=127, MIX=127, FB=127, LP=127), dict(DEL=0, DEP=0, MIX=64),
                                dict(FB=127, LP=0, GAIN=127, MIX=127), dict(TRIG=127, SPD=100, DEP=127, MIX=127)])
def test_chorus_panels_long_enough_to_fill_the_line(kw):
    first, peak, _ = B.compare_fx("CHORUS", lambda k: B.panel("CHORUS", **kw), (1, 60, 101), 150, sound())
    assert first is None and peak > 0.1, (first, peak)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("seed", range(4))
def test_random_panels(name, seed):
    N = len(GN.ENGINES[name].machines.CONTROLS)

    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(N)]
    first, _peak, _ = B.compare_fx(name, kn, (1, 14), 30, sound(seed=seed), slot=13, track=2)
    assert first is None, first


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen

    def off_by_one(name, words):
        d = seen(name, words)
        return {**d, "GAIN": d["GAIN"] - 1}
    monkeypatch.setattr(B, "seen", off_by_one)
    assert B.compare_fx("CONTACT", lambda k: B.panel("CONTACT"), (1,), 6, sound())[0] is not None


# -- several FX tracks in one memory ----------------------------------------------------------------------------------
class Desk:
    """FX voices of one engine on slots, each slot its track; TRK_BUF holds what each track put out the block before
    (x GAIN_BACK: an open chain with gain)"""

    def __init__(self, name: str, tracks: dict[int, int], back: float = 1.0):
        self.name, self.tracks, self.back = name, tracks, back
        self.g = B.GenieDsp(name)

    def block(self, panels: dict[int, list[int]], trig=(), off=(), inp=None, chain=None):
        f = B.Frame()
        for s, t in self.tracks.items():
            f.slot(s, GN.ENGINES[self.name].program.TYPE, B.rides(self.name), B.words(self.name, panels[s]), 60.0, s in trig,
                   127, t)
        if off:
            f.half(36, sum(1 << s for s in off))
        B.source(self.g, 0, *(inp if inp is not None else (np.zeros(32), np.zeros(32))))
        out = self.g.block(f, list(self.tracks))
        for s, t in self.tracks.items():
            x = out[s] * self.back
            B.source(self.g, 3 + t, x, x)
            if chain is not None:                          # the level the track's chain leaves in the slot's buffer
                for j, w in enumerate(np.full(32, chain, np.float32).view(np.uint32)):
                    self.g.mem.put(B.BUF0 + 128 * s + 4 * j, int(w))
        return out

    def on(self, slot: int) -> int:
        return self.g.mem.get(self.g.L.state + GN.ENGINES[self.name].stride * slot)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("n", (2, 3, 5))
def test_a_ring_of_fx_tracks_never_feeds_back(name, n):
    """track k reads track k + 1, the last one the first: all silent once each has seen the ring; opened at one end
    (it reads the input), the ring is a chain and is heard to its other end"""
    d = Desk(name, {s: s + 1 for s in range(n)}, back=4.0)
    ring = {s: B.panel(name, SRC=B.src_knob(3 + (s + 1) % n + 1), GAIN=127) for s in range(n)}
    x = np.full(32, 5.0, np.float32)
    for b in range(40):
        out = d.block(ring, trig=range(n) if b == 1 else ())
        assert all(np.isfinite(v).all() and np.abs(v).max() < 1000.0 for v in out.values())
        for t in range(1, n + 1):                         # something to run away with
            if b == 0:
                B.source(d.g, 3 + t, x, x)
    assert max(float(np.abs(v).max()) for v in out.values()) == 0.0
    last = {**ring, n - 1: B.panel(name, SRC=0, GAIN=96)}
    peak = {s: 0.0 for s in range(n)}
    for b in range(60):
        for s, v in d.block(last, inp=sound()(b)).items():
            peak[s] = max(peak[s], float(np.abs(v).max()))
    assert min(peak.values()) > 0.1, peak


def closure(srcs: dict[int, int]) -> list[int]:
    """UP[16]: every track each track's block depends on, from {track: the track it reads}"""
    up = [0] * 16
    for t in srcs:
        at, seen = t, set()
        while at in srcs and at not in seen:
            seen.add(at)
            at = srcs[at]
            up[t] |= 1 << at
    return up


@pytest.mark.parametrize("seed", range(6))
def test_the_loop_rule_is_rifts_closure(seed):
    """random graphs of CONTACT tracks: each voice's UP word is RIFT's closure's, and its block RIFT's model's"""
    r = random.Random(seed)
    name, slots = "CONTACT", {s: t for s, t in enumerate(r.sample(range(16), 8))}
    d = Desk(name, slots)
    srcs = {t: r.choice([*slots.values(), r.randrange(16)]) for t in slots.values()}
    panels = {s: B.panel(name, SRC=B.src_knob(3 + srcs[t])) for s, t in slots.items()}
    ext = [sound(seed=20 + t)(0) for t in range(16)]
    for b in range(4):
        for t in range(16):
            B.source(d.g, 3 + t, *ext[t])
        out = d.block(panels, trig=slots if b == 1 else ())
    up = closure(srcs)
    for s, t in slots.items():
        want = GN.ENGINES[name].live.block(B.seen(name, B.words(name, panels[s])), *ext[srcs[t]], t, deps=up)
        got = d.g.mem.get(W.FX_UP + 4 * srcs[t]) is not None and out[s]
        assert np.array_equal(np.asarray(got).view(np.uint32), want.view(np.uint32)), (s, t, srcs)


@pytest.mark.parametrize("name", NAMES)
def test_one_voice_a_track(name):
    """two slots of one track: the newer note's slot plays on, the other is silent and off; never two copies at once"""
    d = Desk(name, {2: 7, 9: 7})
    p = {2: B.panel(name), 9: B.panel(name)}
    for b in range(12):
        out = d.block(p, trig=((2,) if b == 1 else (9,) if b == 6 else ()), inp=sound()(b))
        heard = [s for s, v in out.items() if np.abs(v).max() > 0]
        assert len(heard) <= 1 and (b < 1 or len(heard) == 1), (b, heard)
        if b >= 7:
            assert heard == [9] and not d.on(2)


@pytest.mark.parametrize("name", NAMES)
def test_never_stolen(name):
    d = Desk(name, {0: 0})
    for b in range(6):
        if b == 4:
            d.g.mem.put(W.STOLEN, 1)
        out = d.block({0: B.panel(name)}, trig=(0,) if b == 1 else (), inp=sound()(b))
    assert np.abs(out[0]).max() > 0.01 and d.on(0) and d.g.mem.get(W.STOLEN) == 0


@pytest.mark.parametrize("name", NAMES)
def test_a_closed_amp_ends_a_released_voice_and_a_pause_of_the_source_does_not(name):
    def play(inp, chain, off=4, blocks=3 * QUIET, closes=False):
        """CLOSES: stock's AMP envelope is closed from the note-off on (else open throughout)"""
        d, ons, steps = Desk(name, {3: 3}), [], []
        for b in range(blocks):
            level = np.float32(0.0 if closes and b > off else -1.0)
            d.g.mem.put(GN.AMP_LEVEL + GN.AMP_STRIDE * 3, int(level.view(np.uint32)))
            d.block({3: B.panel(name)}, trig=(3,) if b == 1 else (), off=(3,) if b == off else (), inp=inp(b), chain=chain)
            ons.append(int(bool(d.on(3))))
            steps.append(d.g.steps)
        return ons, steps
    def quiet(_b):
        return np.zeros(32), np.zeros(32)
    ons, steps = play(sound(), 0.0, closes=True)
    assert 4 + QUIET <= ons.index(0, 1) <= 6 + QUIET and not any(ons[6 + QUIET:])
    assert max(steps[10 + QUIET:]) < 400 and max(steps[10 + QUIET:]) < min(steps[2:5]) / 2
    assert all(play(sound(), 0.0, off=None)[0][1:])         # held
    assert all(play(sound(), 0.5)[0][1:])                   # its tail sounds
    assert all(play(sound(), 0.0)[0][1:])                   # let go with a long release, its track turned down
    assert all(play(quiet, 0.0)[0][1:])                     # the source pauses: the track is silent, the voice goes on


def test_the_units():
    for name in NAMES:
        u, e = GN.unit(name), GN.ENGINES[name]
        refs = GN.text_refs(u.text, u.areas)
        assert refs and u.areas[0].total() == 512 and u.areas[1].key == GN.HOT_KEY and len(u.areas) == (4 if e.ddr else 3)
        assert GN.rest_word(name) == 7 and e.program.VOICE_WORDS == 4
    ch = GN.unit("CHORUS")
    assert ch.areas[3].total() == 16 * GN.ENGINES["CHORUS"].program.STATE_STRIDE == 278528
    assert ch.areas[2].data == GN.ENGINES["CHORUS"].program.tables_bytes()
    from dnfw.rift.chorus import ddr
    assert ddr.tables_bytes() == ch.areas[2].data           # the LP table of RIFT's own build, bit for bit
