"""STRATA as a genie unit (dnfw.rift.genie): its run mode on the genie's areas, a block rendered on the voice's copy in
the hot area, is DN2-Rift's run_voice and live.Voice bit for bit (every material, each page's effects, a voice decaying to
its end, random panels, every knob moving), and a wrong program is caught."""
from __future__ import annotations

import random

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN

NAME = "STRATA"
N = len(GN.ENGINES[NAME].machines.CONTROLS)
LOUD = dict(SIZE=90, DENS=127, MASS=127, COHE=100, TURB=100, EROD=90, LEV=127, MRPH=70, BLUR=100, FORM=100, WARP=20, BED=110,
            RING=90, FLOW=80, SETL=110, SEED=33, DRV=110, VELS=100)


@pytest.mark.parametrize("scan", (0, 25, 50, 76, 101, 127))
def test_each_material_with_everything_on(scan):
    first, peak = B.compare(NAME, lambda k: B.panel(NAME, **{**LOUD, "SCAN": scan}), {1: 52.0, 11: 40.0}, 18, vel=90)
    assert first is None and peak > 0.02, (first, peak)


@pytest.mark.parametrize("kw", [dict(), dict(COHE=90), dict(RING=90), dict(BLUR=100, BED=90), dict(EROD=110, DRV=90),
                                dict(WARP=110, SETL=10, SHFT=100, TUNE=40)])
def test_each_effect_alone(kw):
    first, peak = B.compare(NAME, lambda k: B.panel(NAME, **kw), {1: 60.0}, 12)
    assert first is None and peak > 0.01, (first, peak)


def test_a_short_death_ends_the_voice():
    kw = dict(DETH=0, SPRD=0, BRTH=0)
    first, peak = B.compare(NAME, lambda k: B.panel(NAME, **kw), {1: 72.0}, 420)
    assert first is None and peak > 0.01, (first, peak)
    g = B.GenieDsp(NAME)
    for k in range(420):
        f = B.Frame()
        f.slot(3, GN.ENGINES[NAME].program.TYPE, B.rides(NAME), B.words(NAME, B.panel(NAME, **kw)), 72.0, k == 1)
        g.block(f, [3])
    assert g.mem.get(g.L.state + 3 * GN.ENGINES[NAME].stride) == 0 and g.steps < 500      # its `on` word; nearly free


@pytest.mark.parametrize("seed", range(4))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(N)]
    first, _peak = B.compare(NAME, kn, {1: 40.0 + 9 * seed, 14: 72.0}, 22)
    assert first is None, first


def test_every_knob_moving_on_slot_13():
    base = B.panel(NAME)
    first, peak = B.compare(NAME, lambda k: [(base[j] + 7 * k * (j + 1)) % 128 for j in range(N)],
                            {1: 60.0, 10: 62.0}, 22, slot=13)
    assert first is None and peak > 0.01, (first, peak)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen

    def off_by_one(name, words):                            # live.Voice alone hears TUNE one step higher
        d = seen(name, words)
        return {**d, "TUNE": d["TUNE"] + 1}
    monkeypatch.setattr(B, "seen", off_by_one)
    first, _peak = B.compare(NAME, lambda k: B.panel(NAME), {1: 60.0}, 10)
    assert first is not None


def test_the_voice_is_whole_in_its_state():
    """295 words and the rest's in 1,184 bytes (a multiply finds the slot), and the copy inside the hot area"""
    from dnfw.rift.strata import program as TP
    e = GN.ENGINES[NAME]
    assert 4 * TP.VOICE_WORDS == 1180 and e.stride == 1184 and GN.rest_word(NAME) == 295 and GN.stride_align(e.stride) == 5
    u = GN.unit(NAME)
    refs = GN.text_refs(u.text, u.areas)
    assert refs and all(GN.area_of(v, u.areas) for v in refs)
    L = GN.layout(NAME)
    hot = [GN.area_of(v, u.areas)[1] for v in refs if GN.area_of(v, u.areas)[0] == 1]
    assert max(hot) + 4 <= L.fl.hot_end - L.scratch <= GN.HOT_BYTES and L.copy + e.stride == L.fl.hot_end
    assert u.areas[0].total() == 16 * 1184 and u.areas[1].key == GN.HOT_KEY and "wr_rift_u_strata.:" in u.text
