"""SILT as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and live.SlotVoice bit
for bit (DN2-Rift's own cases: every material, gesture family and ensemble mode, note-offs, moving knobs, a material
change, a release to rest and a note after it), and its lines are cleared once a voice, in the voice's own words."""
from __future__ import annotations

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift import walk as W
from dnfw.rift.silt import live as L
from dnfw.rift.silt import program as P

NAME = "SILT"
CASES = {
    "fiber": dict(MAT="FIBER", VOICES=0),
    "fiber_strands": dict(MAT="FIBER", VOICES=90, SPREAD=40),
    "fiber_mass_deep": dict(MAT="FIBER", MODE="MASS", QUAL="DEEP", SPREAD=70, VOICES=127),
    "fiber_mass8_cloud": dict(MAT="FIBER", MODE="MASS-8", QUAL="NORMAL", SPREAD=70, VOICES=127, DENS=70),
    "fiber_scrape_stress": dict(MAT="FIBER", GEST="SCRAPE", PRESS=110, SCRAP=80, INST=90, GRAIN=100, DENS=60, PART=90),
    "fiber_spicc_soft": dict(MAT="FIBER", GEST="SPICC", MODE="MASS", SHAPE="SOFT"),
    "fiber_legno_free": dict(MAT="FIBER", GEST="LEGNO", MODE="MASS", LOOP="FREE", ROUGH=70),
    "fiber_gliss_wide_exp": dict(MAT="FIBER", GEST="GLISS", MODE="MASS", DIST="WIDE", GLISS=0, SHAPE="EXP"),
    "fiber_gliss_asym": dict(MAT="FIBER", GEST="GLISS", MODE="MASS", DIST="ASYM", GLISS=127),
    "fiber_swell_scale": dict(MAT="FIBER", GEST="SWELL", MODE="MASS", TUNE="SCALE", SPREAD=100),
    "fiber_quake_chaotic": dict(MAT="FIBER", GEST="QUAKE", SHAPE="CHAOTIC", TUNE="MICRO", MORPH=60),
    "fiber_fract_morph": dict(MAT="FIBER", GEST="FRACT", MODE="MASS", MORPH=50),
    "fiber_stacc_loop": dict(MAT="FIBER", GEST="STACC", LOOP="1/16"),
    "skin_stacc": dict(MAT="SKIN", GEST="STACC", SNAP=104, VISC=28, PRESS=70, TENS=40, VOICES=0, DENS=60),
    "skin_bow": dict(MAT="SKIN", GEST="BOW", VOICES=60, PART=90),
    "silt_swarm_fract": dict(MAT="SILT", MODE="SWARM", GEST="FRACT", DENS=64, COHE=100),
    "fluid_bow": dict(MAT="FLUID", GEST="BOW", DENS=56, VISC=26),
    "fluid_stacc_mass": dict(MAT="FLUID", GEST="STACC", DENS=100, MODE="MASS"),
}


def panel(**kw) -> list[int]:
    """RIFT's defaults but KW's, page 4 by its options' names"""
    return B.panel(NAME, **{c: (L.option_knob(L.CHOICES[c].index(v), len(L.CHOICES[c])) if isinstance(v, str) else v)
                            for c, v in kw.items()})


@pytest.mark.parametrize("name", list(CASES))
def test_program_is_live(name):
    kn = panel(**CASES[name])
    first, peak = B.compare(NAME, lambda k: kn, {26: 48.0, 40: 55.0}, 60, slot=13, vel=100, offs=(34, 52))
    assert first is None and peak > 0.001, (first, peak)


def test_moving_knobs_then_another_material():
    A, S = panel(MAT="FIBER", MODE="MASS"), panel(MAT="SKIN", GEST="STACC")

    def kn(k):
        x = list(A)
        x[8], x[21], x[23] = (k * 3) % 128, (k * 5) % 128, (k * 7) % 128
        return x if k < 50 else S
    first, _ = B.compare(NAME, kn, {26: 48.0, 50: 60.0, 80: 50.0}, 92, offs=(44, 78))
    assert first is None, first


def test_a_released_voice_rests_and_wakes():
    kn = panel(MAT="FIBER", VOICES=0)
    first, peak = B.compare(NAME, lambda k: kn, {26: 48.0, 900: 52.0}, 906, offs=(40,), chain=0.5)
    assert first is None and peak > 0.005, (first, peak)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen
    monkeypatch.setattr(B, "seen", lambda n, w: {**seen(n, w), "PRESS": seen(n, w)["PRESS"] + 1})
    assert B.compare(NAME, lambda k: B.panel(NAME), {1: 60.0}, 32)[0] is not None


def _first_heard(g, note_at: int, blocks: int, trig: bool = True) -> int | None:
    for k in range(blocks):
        f = B.Frame()
        f.slot(3, P.TYPE, B.rides(NAME), B.words(NAME, panel(MAT="FLUID", GEST="BOW", DENS=56, VISC=26)), 50.0,
               trig and k == note_at)
        if g.block(f, [3])[3].any():
            return k
    return None


def test_the_lines_are_cleared_once_a_voice_then_kept():
    """a fresh voice's first note waits 24 blocks for its lines; after another machine on the slot (the magic gone) the next
    note sounds at once; a lamp loaded again (area 0 zeroed) clears again"""
    g = B.GenieDsp(NAME)
    e = GN.ENGINES[NAME]
    voice = g.L.state + 3 * e.stride
    assert _first_heard(g, 0, 40) == 24
    g.mem.put(voice + 4 * P.VOICE["magic"], 0)
    g.mem.put(W.SILT_CLEAN, 0)                         # (the word alone decides nothing)
    assert _first_heard(g, 0, 4) == 0
    for j in range(e.stride // 4):
        g.mem.put(voice + 4 * j, 0)
    g.mem.put(W.SILT_CLEAN, 0xFFFFFFFF)
    assert _first_heard(g, 0, 40) == 24


def test_an_idle_slot_reads_no_knobs():
    g = B.GenieDsp(NAME)
    assert _first_heard(g, 0, 40, trig=False) is None
    assert g.steps < 200, g.steps


def test_the_unit():
    u, e = GN.unit(NAME), GN.ENGINES[NAME]
    L_ = GN.layout(NAME)
    assert e.stride == 896 and u.areas[0].total() == 16 * 896 + e.cold_bytes == 16 * 896 + 640 and u.areas[2].data == P.tables_bytes()
    assert u.areas[1].key == GN.HOT_KEY and L_.fl.hot_end - L_.scratch <= u.areas[1].size == GN.HOT_BYTES
    assert u.areas[3].kind == GN.A_DDR and u.areas[3].size == P.LINE_STRIDE
    assert np.frombuffer(u.areas[2].data, "<u4").size == P.TABLE_WORDS
