"""CONTOUR as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and live.Voice
bit for bit (every surface, MORPH and FOLD on, random panels, every knob moving, two notes), and a wrong program is
caught. The unit's assembly names its areas only through their link windows (data relocations)."""
from __future__ import annotations

import random

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN


@pytest.mark.parametrize("s", range(8))
def test_each_surface_morphed_folded(s):
    first, peak = B.compare("CONTOUR", lambda k: B.panel("CONTOUR", SURF=16 * s + 3, MORPH=70, FOLD=40, GRIT=20, FM=50,
                                                              FDBK=40, WARP=60, DRFT=90, ROT=33),
                                    {1: 52.0, 15: 40.0}, 26)
    assert first is None and peak > 0.02, (first, peak)


@pytest.mark.parametrize("seed", range(3))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(16)]
    first, _peak = B.compare("CONTOUR", kn, {1: 40.0 + 9 * seed, 14: 72.0, 22: 60.5}, 30)
    assert first is None, first


def test_every_knob_moving_on_slot_13():
    base = B.panel("CONTOUR")
    first, peak = B.compare("CONTOUR", lambda k: [(base[j] + 7 * k * (j + 1)) % 128 for j in range(16)],
                                    {1: 60.0, 10: 62.0, 20: 50.0}, 30, slot=13)
    assert first is None and peak > 0.01, (first, peak)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen

    def off_by_one(name, words):                              # live.Voice alone hears LEV one step lower
        d = seen(name, words)
        return {**d, "LEV": d["LEV"] - 1}
    monkeypatch.setattr(B, "seen", off_by_one)
    first, _peak = B.compare("CONTOUR", lambda k: B.panel("CONTOUR"), {1: 48.0}, 12)
    assert first is not None


def test_the_unit_names_its_areas_only_in_their_windows():
    u = GN.unit("CONTOUR")
    refs = GN.text_refs(u.text, u.areas)
    assert refs and all(GN.area_of(v, u.areas) for v in refs)
    L = GN.layout("CONTOUR")
    hot = [GN.area_of(v, u.areas)[1] for v in refs if GN.area_of(v, u.areas)[0] == 1]
    assert max(hot) + 4 <= L.fl.rets_end - L.scratch <= GN.HOT_BYTES
    assert u.areas[1].key == GN.HOT_KEY and u.areas[1].size == GN.HOT_BYTES
    assert u.areas[2].data and len(u.areas[2].data) == u.areas[2].size
    assert "wr_rift_u_contour.:" in u.text
