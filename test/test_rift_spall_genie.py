"""SPALL as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and live.Voice bit
for bit (RIFT's own cases, its test_spall_program: every particle type with every oscillator algorithm, clumps, memory,
single events, random panels, every knob moving), its noise starts from the slot, and a wrong program is caught."""
from __future__ import annotations

import random

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN


@pytest.mark.parametrize("ty", range(4))
@pytest.mark.parametrize("alg", range(3))
def test_each_type_and_algorithm(ty, alg):
    first, peak = B.compare("SPALL", lambda k: B.panel("SPALL", TYPE=32 * ty + 5, ALG=43 * alg + 5, DENS=100, SIZE=70,
                                                       CLMP=60, GAP=30), {1: 52.0}, 24)
    assert first is None and peak > 0.01, (first, peak)


@pytest.mark.parametrize("kw,events", [(dict(MEM=40, DENS=110, TYPE=70), {1: 60.0, 20: 48.0}),
                                       (dict(DENS=0, RING=110, MIX=127), {1: 60.0, 9: 67.0})])
def test_memory_repeats_and_single_events(kw, events):
    first, peak = B.compare("SPALL", lambda k: B.panel("SPALL", **kw), events, 30)
    assert first is None and peak > 0.01, (first, peak)


@pytest.mark.parametrize("seed", range(4))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(16)]
    first, _peak = B.compare("SPALL", kn, {1: 40.0 + 9 * seed, 14: 72.0, 22: 60.5}, 28)
    assert first is None, first


def test_every_knob_moving_on_slot_13():
    base = B.panel("SPALL")
    first, peak = B.compare("SPALL", lambda k: [(base[j] + 7 * k * (j + 1)) % 128 for j in range(16)],
                            {1: 60.0, 10: 62.0, 20: 50.0}, 28, slot=13)
    assert first is None and peak > 0.01, (first, peak)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen

    def off_by_one(name, words):                            # live.Voice alone hears TUNE one step higher
        d = seen(name, words)
        return {**d, "TUNE": d["TUNE"] + 1}
    monkeypatch.setattr(B, "seen", off_by_one)
    first, _peak = B.compare("SPALL", lambda k: B.panel("SPALL", TYPE=70), {1: 60.0}, 20)
    assert first is not None


def test_the_voice_is_whole_in_its_state():
    """25 words in 128 bytes, the stride's shift in the code, and the areas named only in their windows"""
    from dnfw.rift.spall import program as SP
    assert 4 * SP.VOICE_WORDS == 100 and GN.rest_word("SPALL") == 31 and GN.ENGINES["SPALL"].stride == 128
    u = GN.unit("SPALL")
    refs = GN.text_refs(u.text, u.areas)
    assert refs and all(GN.area_of(v, u.areas) for v in refs)
    L = GN.layout("SPALL")
    hot = [GN.area_of(v, u.areas)[1] for v in refs if GN.area_of(v, u.areas)[0] == 1]
    assert L.fl.rets_end - L.scratch <= max(hot) + 4 <= GN.HOT_BYTES         # (spall_fast.py's words follow the return words)
    assert u.areas[0].total() == 2048 and u.areas[1].key == GN.HOT_KEY
    assert "wr_rift_u_spall.:" in u.text
