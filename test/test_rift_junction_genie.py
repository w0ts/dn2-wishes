"""JUNCTION as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and live.Voice bit
for bit (DN2-Rift's own cases: every drum, random panels struck again, the layers, HAT's pages, the hit cache, two slots of
different drums), its voice and METAL's words worked on in the hot area."""
from __future__ import annotations

import random

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift.junction import live as L
from dnfw.rift.junction import program as P

NAME = "JUNCTION"


def panel(ty: str, **kw) -> list[int]:
    return [int(x) for x in L.knobs(ty, **kw)]


def same(kn, events, blocks, **kw) -> float:
    first, peak = B.compare(NAME, kn if callable(kn) else lambda k: kn, events, blocks, **kw)
    assert first is None, first
    return peak


@pytest.mark.parametrize("ty", L.TYPES)
def test_every_drum_is_live(ty):
    assert 0.3 < same(panel(ty), {1: 60.0, 30: 48.0, 38: 48.0}, 48, slot=13) <= 0.9


@pytest.mark.parametrize("seed", range(10))
def test_random_panels_struck_again_then_moved(seed):
    r = random.Random(51 + seed)
    ty = r.choice(L.TYPES)
    kn = [r.randint(0, 127) for _ in range(32)]
    kn[0] = L.TYPES.index(ty) * 128 // 6 + 5
    kn2 = list(kn)
    kn2[r.randint(1, 31)] = r.randint(0, 127)
    note = r.choice([36.0, 60.0, 84.0])
    same(lambda k: kn if k < 22 else kn2, {1: note, 8: note, 15: note, 22: note, 30: note}, 36, vel=r.randint(20, 127))


@pytest.mark.parametrize("ty,kw", [("SNARE", dict(WIRE=127, DEC=127)), ("CLAP", dict(REBD=100, CLMP=56, TUNE=13)),
                                   ("CYMBAL", dict(RING=127, TUNE=127, DEC=127)), ("HAT", dict(PULS=120, CHAOS=127, MORPH=0))])
def test_the_layers_are_their_model(ty, kw):
    same(panel(ty, **kw), {1: 60.0, 20: 60.0}, 40, vel=110)


@pytest.mark.parametrize("ty", L.TYPES)
def test_every_junction_kind(ty):
    for j in (64, 100):
        same(panel(ty, JUNC=j, LAYER=127, DIFF=127), {1: 60.0, 12: 55.0}, 20, vel=110)


def test_a_hats_network_rests_under_its_metal():
    same(panel("HAT", OPEN=20), {1: 60.0, 260: 64.0}, 280)


def test_two_slots_of_different_drums():
    g, kn = B.GenieDsp(NAME), {0: panel("KICK"), 9: panel("HAT")}
    v = {s: B.live_voice(NAME, s) for s in kn}
    for k in range(30):
        f = B.Frame()
        trig = k in (1, 8, 15)
        ws = {s: B.words(NAME, kn[s]) for s in kn}
        for s in kn:
            f.slot(s, P.TYPE, B.rides(NAME), ws[s], 60.0 + s, trig, 100)
        got = g.block(f, list(kn))
        for s in kn:
            want = v[s](B.seen(NAME, ws[s]), 60.0 + s, trig, 100, False)
            assert np.array_equal(got[s].view(np.uint32), np.asarray(want, np.float32).view(np.uint32)), (k, s)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen
    monkeypatch.setattr(B, "seen", lambda n, w: {**seen(n, w), "TUNE": seen(n, w)["TUNE"] + 1})
    assert B.compare(NAME, lambda k: panel("TOM"), {1: 60.0}, 8)[0] is not None


def test_the_unit():
    u, e = GN.unit(NAME), GN.ENGINES[NAME]
    L_ = GN.layout(NAME)
    assert e.stride == 1408 and u.areas[0].total() == 16 * 1408 + e.cold_bytes == 16 * 1408 + 768 and u.areas[2].data == P.tables_bytes()
    assert 4 * (P.VOICE_WORDS + P.MET_WORDS) == 1388       # (the quiet rest's word: 351)
    metal = L_.vl1 + 4 * P.VOICE_WORDS                     # METAL's words after the voice's copy
    assert metal + 4 * P.MET_WORDS <= L_.fl.scratch_end and L_.fl.hot_end - L_.scratch <= GN.HOT_BYTES
