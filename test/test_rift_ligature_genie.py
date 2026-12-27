"""LIGATURE as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and
live.SlotVoice bit for bit (every factory patch, its settings moving, extreme panels, a patch change, a release to rest and
a note after it), with the factory patches only (the user's wirings need RIFT's PATCH screen)."""
from __future__ import annotations

import random

import pytest

from dnfw.rift import bench as B
from dnfw.rift import desc as D
from dnfw.rift import genie as GN
from dnfw.rift.ligature import live as L
from dnfw.rift.ligature import program as P

NAME = "LIGATURE"


def knob(patch: int) -> int:
    ks = [k for k in range(128) if (k * L.NP) >> 7 == patch]
    return ks[len(ks) // 2]


@pytest.mark.parametrize("patch", range(L.NP))
def test_every_patch_with_its_settings_moving(patch):
    base = B.panel(NAME, PATCH=knob(patch))
    first, peak = B.compare(NAME, lambda k: base[:8] + [(base[j] + k * (j + 3)) % 128 for j in range(8, 32)],
                            {1: 36.0 + patch, 16: 60.5, 30: 72.0}, 40, vel=100, offs=(10, 25))
    assert first is None and peak > 0.01, (first, peak)


@pytest.mark.parametrize("seed", range(5))
def test_extreme_panels(seed):
    r0 = random.Random(seed)
    patch = knob(r0.randrange(L.NP))

    def kn(k):
        r = random.Random(seed * 1000 + k // 7)
        return [patch] + [r.choice([0, 127, r.randrange(128)]) for _ in range(31)]
    first, _peak = B.compare(NAME, kn, {1: 30.0 + 7 * seed, 20: 90.0}, 36, slot=13, offs=(14,))
    assert first is None, first


def test_a_patch_change_mid_note():
    first, _ = B.compare(NAME, lambda k: B.panel(NAME, PATCH=knob((k // 8) % L.NP)), {1: 48.0}, 60, offs=(40,))
    assert first is None, first


def test_a_released_voice_rests_and_wakes():
    first, peak = B.compare(NAME, lambda k: B.panel(NAME, PATCH=knob(8)), {1: 48.0, 500: 50.0}, 506, offs=(3,))
    assert first is None and peak > 0.01, first


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen
    monkeypatch.setattr(B, "seen", lambda n, w: {**seen(n, w), "TUNE": seen(n, w)["TUNE"] + 1})
    assert B.compare(NAME, lambda k: B.panel(NAME), {1: 60.0}, 8)[0] is not None


def test_the_unit():
    u, e = GN.unit(NAME), GN.ENGINES[NAME]
    L_ = GN.layout(NAME)
    assert 4 * P.VOICE_WORDS == 3248 and e.stride == 3264 and GN.rest_word(NAME) == 815
    assert u.areas[0].total() == 16 * 3264 and u.areas[2].data == P.tables_bytes()
    assert int.from_bytes(u.areas[2].data[:4], "little") != P.LV.WMAGIC and L_.wire == L_.tables    # (never wired)
    assert L_.fl.hot_end - L_.scratch <= GN.HOT_BYTES
    used = {t for k in range(L.NP) for (t, *_r) in L.patch_rows(k)[0]}
    assert not used & {L.TICK, L.CDIV, L.DUST, L.CHAOS, L.CRUSH, L.VCA, L.ENV, L.LISSA}    # Engine.unused
    assert "wr_ulig_rt_l_tick" not in u.text                             # (ligature_fast has no code for them)


def test_patch_is_a_list_of_the_factory_patches():
    k = D.describe("ligature").knobs[0]
    assert k.choices == tuple(n for n, *_r in L.PATCHES) and len(k.choices) == L.NP
