"""ORGAN as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and live.Voice bit
for bit (every stop, pages 3 and 4, a v0.4 sound's words, random panels, every knob moving, the steal's fade), and a
wrong program is caught. ORGAN strikes a block after its trig: a note-off in between still counts (the quiet rest)."""
from __future__ import annotations

import random

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN

NAME = "ORGAN"
N = len(GN.ENGINES[NAME].machines.CONTROLS)
LOUD = dict(R16=127, R8=127, R4=127, R223=127, R2=127, R135=127, R1=127, CHIFF=127, AIR=127, WIND=90, TREM=100, CELESTE=90)


@pytest.mark.parametrize("stop", range(5))
def test_each_stop_every_rank(stop):
    first, peak = B.compare(NAME, lambda k: B.panel(NAME, STOP=26 * stop + 10, **LOUD), {1: 52.0, 14: 40.0}, 24, vel=90)
    assert first is None and peak > 0.02, (first, peak)


@pytest.mark.parametrize("kw", [dict(PERC=110, PDEC=30, MTUN=80, KCLK=100, MCHR=70, MIXT=100, ROTR=100, RSPD=90),
                                dict(BRTH=110, TURB=90, BREK=100, BDEP=80, PRES=90, BLOM=70, EDGE=90, PVEL=80),
                                dict(zip(GN.ENGINES[NAME].machines.CONTROLS[16:], (64, 64, 0, 64, 64, 64, 64, 64, 64, 50, 50,
                                                                                   50, 50, 0, 0, 0)))])
def test_pages_3_and_4_and_an_old_sound(kw):
    first, peak = B.compare(NAME, lambda k: B.panel(NAME, **kw), {1: 60.0, 12: 67.0}, 26, vel=70)
    assert first is None and peak > 0.01, (first, peak)


@pytest.mark.parametrize("seed", range(4))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(N)]
    first, _peak = B.compare(NAME, kn, {1: 40.0 + 9 * seed, 14: 72.0, 22: 60.5}, 28)
    assert first is None, first


def test_every_knob_moving_on_slot_13():
    base = B.panel(NAME)
    first, peak = B.compare(NAME, lambda k: [(base[j] + 7 * k * (j + 1)) % 128 for j in range(N)],
                            {1: 60.0, 10: 62.0, 20: 50.0}, 28, slot=13)
    assert first is None and peak > 0.01, (first, peak)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen

    def off_by_one(name, words):                            # live.Voice alone hears the 8 foot rank one step lower
        d = seen(name, words)
        return {**d, "R8": d["R8"] - 1}
    monkeypatch.setattr(B, "seen", off_by_one)
    first, _peak = B.compare(NAME, lambda k: B.panel(NAME), {1: 60.0}, 12)
    assert first is not None


def test_the_voice_is_whole_in_its_state():
    from dnfw.rift.organ import program as OP
    e = GN.ENGINES[NAME]
    assert 4 * OP.VOICE_WORDS == 264 and e.stride == 272 and GN.rest_word(NAME) == 67 and GN.stride_align(e.stride) == 4
    u = GN.unit(NAME)
    refs = GN.text_refs(u.text, u.areas)
    assert refs and all(GN.area_of(v, u.areas) for v in refs)
    L = GN.layout(NAME)
    hot = [GN.area_of(v, u.areas)[1] for v in refs if GN.area_of(v, u.areas)[0] == 1]
    assert max(hot) + 4 <= L.fl.hot_end - L.scratch <= GN.HOT_BYTES
    assert u.areas[0].total() == 16 * 272 and u.areas[1].key == GN.HOT_KEY and "wr_rift_u_organ.:" in u.text
