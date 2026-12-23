"""FASCIA as a genie unit (dnfw.rift.genie): its run mode on the genie's areas is DN2-Rift's run_voice and live.Voice bit for
bit (DN2-Rift's own cases: audition patches, random panels with p-locks and steals, every exciter, stages switched mid-note,
the idle rule, a runaway loop bounded and faded), what DN2-Rift's walk does around a voice done by the genie."""
from __future__ import annotations

import random
import re
import struct

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import fascia_room as FR
from dnfw.rift import genie as GN
from dnfw.rift.fascia import live as LV
from dnfw.rift.fascia import machines as FM
from dnfw.rift.fascia import model as MD
from dnfw.rift.fascia import program as P

NAME = "FASCIA"


def C(name: str, opt: str) -> int:
    n = FM.CHOICES[name]
    return int((n.index(opt) + 0.5) * 128 / len(n))


# (scripts/fascia_audition.py's, DN2-Rift)
PATCHES = {
    "tubular_bell": dict(BODA=C("BODA", "CHIME"), MATL=110, DAMP=22, HARD=112, POS=6, TUNE=52),
    "plasticine": dict(BODA=C("BODA", "STRING"), BODB=C("BODB", "MEMB"), COUP=50, MATL=0, DAMP=92, HARD=28, BEND=38, LPG=100,
                       CHAR=14, POS=35, GEOM=58),
    "glass_harmonica": dict(TYPA=C("TYPA", "BOW"), DEC=112, BODA=C("BODA", "GLASS"), MATL=105, DAMP=30, HARD=50, MIX=0),
    "gong_morph": dict(BODA=C("BODA", "PLATE"), MATL=120, DAMP=10, HARD=40, MORPH=70, TUNE=30, POS=40),
    "tzfm_clank": dict(TYPA=C("TYPA", "TZFM"), TZFM=110, SIDE=70, BODA=C("BODA", "PLATE"), MATL=110, DAMP=55, DEC=15, CHAR=20),
    "snare_wires": dict(BODA=C("BODA", "MEMB"), BODB=C("BODB", "PLATE"), BUZZ=80, TYPB=C("TYPB", "BLOW"), MIX=25, HARD=115,
                        DAMP=80, TUNE=72, CLIK=60, CTYP=C("CTYP", "NOISE")),
    "col_legno_strings": dict(BODA=C("BODA", "STRING"), BODB=C("BODB", "STRING"), COUP=60, HARD=127, CLIK=110,
                              CTYP=C("CTYP", "SNAP"), BUZZ=35, DAMP=70, MATL=70, POS=4, VARY=110),
    "blown_tube": dict(TYPA=C("TYPA", "BLOW"), MIX=0, DEC=110, BODA=C("BODA", "TUBE"), MATL=80, DAMP=40, HARD=60, DUST=40, ATK=50),
    "trade_bar_bell": dict(BODA=C("BODA", "BAR"), BODB=C("BODB", "BELL"), XMOD=C("XMOD", "TRADE"), COUP=90, FDBK=40, MATL=100,
                           DAMP=25, HARD=100),
}


def same(kn, events, blocks, **kw) -> float:
    first, peak = B.compare(NAME, kn if callable(kn) else lambda k: kn, events, blocks, **kw)
    assert first is None, first
    return peak


@pytest.mark.parametrize("name", list(PATCHES))
def test_audition_patch(name):
    assert same(B.panel(NAME, **PATCHES[name]), {1: 60.0, 24: 48.0}, 36, slot=13, vel=110) > 0.001


@pytest.mark.parametrize("seed", (11, 101, 202, 303))
def test_random_panels_plocks_and_steals(seed):
    r = random.Random(seed)
    now = {c: r.randrange(128) for c in FM.CONTROLS}
    panels, k = [], 0
    while len(panels) < 100:
        panels += [B.panel(NAME, **now)] * r.randrange(8, 30)
        now.update({c: r.randrange(128) for c in r.sample(FM.CONTROLS, r.randrange(1, 4))})
    ev = {}
    while k < 90:
        ev[k] = r.uniform(30, 90)
        k += r.randrange(6, 40)
    same(lambda b: panels[b], ev, 100, slot=r.randrange(16), vel=r.randrange(20, 128))


@pytest.mark.parametrize("a,b,hard", (("DUST", "PULSE", 10), ("PULSE", "DUST", 0), ("STRIKE", "TZFM", 20), ("DUST", "BOW", 31)))
def test_every_exciter(a, b, hard):
    same(B.panel(NAME, TYPA=C("TYPA", a), TYPB=C("TYPB", b), HARD=hard, MIX=64, TZFM=60, DUST=90, BEND=80, DEC=60),
         {0: 57.0, 20: 64.0}, 34, slot=3)


@pytest.mark.parametrize("ctl,a,b,at", [("SHIFT", 64, 90, 8), ("CHAR", 0, 100, 8), ("FOLD", 100, 0, 8), ("LPG", 60, 0, 1),
                                        ("FORM", 20, 80, 8), ("WATR", 100, 20, 1), ("XMOD", 0, 120, 8), ("COUP", 0, 90, 2),
                                        ("RING", 0, 90, 8), ("FDBK", 80, 0, 4)])
def test_a_stage_switched_mid_note(ctl, a, b, at):
    same(lambda k: B.panel(NAME, **{"BODA": 40, "XMOD": 120 if ctl == "COUP" else 0, ctl: a if k < at else b}), {0: 60.0}, 20)


def test_the_idle_rule_rests_the_voice():
    kn = B.panel(NAME, BODA=0, DAMP=127, MATL=0, HARD=127, MIX=0, DEC=0, LPG=0)
    same(kn, {0: 60.0}, 140)
    g = B.GenieDsp(NAME)
    for k in range(140):
        f = B.Frame()
        f.slot(0, P.TYPE, B.rides(NAME), B.words(NAME, kn), 60.0, k == 0)
        out = g.block(f, [0])[0]
    assert not out.any() and g.steps < 250, g.steps


def test_a_runaway_loop_is_bounded_and_faded_at_its_note_off():
    kn = B.panel(NAME, BEND=127, COUP=127, POS=64, FDBK=32)
    v = B.live_voice(NAME, 0)
    ws = B.words(NAME, kn)
    d = B.seen(NAME, ws)
    ref = LV.Voice(seed=1)
    ref.note_on(60.0, LV.u(127))
    sat = next(k for k in range(1000) if ref.block(d) is not None and ref.sat)
    assert v is not None
    same(kn, {0: 60.0}, sat + 130, offs=(sat + 30,), chain=0.5)


def test_a_wrong_program_is_caught(monkeypatch):
    seen = B.seen
    monkeypatch.setattr(B, "seen", lambda n, w: {**seen(n, w), "TUNE": seen(n, w)["TUNE"] + 1})
    assert B.compare(NAME, lambda k: B.panel(NAME), {1: 60.0}, 8)[0] is not None


def test_the_unit():
    u, e = GN.unit(NAME), GN.ENGINES[NAME]
    L = GN.layout(NAME)
    assert e.stride == P.STRIDE == 3968 and u.areas[0].total() == 16 * 3968 + e.cold_bytes == 16 * 3968 + 256
    assert u.areas[1].key == GN.HOT_KEY and L.hot_end - L.scratch <= GN.HOT_BYTES
    n = len(P.tables_bytes())
    sine = np.frombuffer(u.areas[2].data[n:n + 4 * len(LV.SIN_T)], "<f4")
    assert len(u.areas[2].data) == n + 4 * (len(LV.SIN_T) + len(FR.part_words())) and np.array_equal(sine, LV.SIN_T) and L.sin == L.tables + n
    assert MD.TYPES == P.TYPES


def test_no_routine_reads_r12_its_return_address_went_through():
    """FASCIA's routines keep their return address by way of R12 (GenieCG.emit_rts): each one's first use of R12 writes it, and so
    does the first one after its return"""
    lines = [ln.split("//")[0].strip() for ln in GN.unit(NAME).text.splitlines()]
    lines = [ln for ln in lines if ln]

    def first_use(at: int) -> str:
        return next(ln for ln in lines[at:] if re.search(r"\b[RF]12\b", ln))
    starts = [i for i, ln in enumerate(lines) if ln == "R12 = I12;"]
    backs = [i for i, ln in enumerate(lines) if re.fullmatch(r"wr_ufsc_rret_?\w*\.?:", ln)]
    assert len(starts) >= 8 and len(backs) >= len(starts), (len(starts), len(backs))
    for at in [i + 2 for i in starts] + backs:
        use = first_use(at)
        assert re.match(r"R12 = R12 - R12;|[RF]12 = (?!.*\b[RF]12\b)", use), (lines[at:at + 4], use)   # (R12 - R12: zero)


def test_the_constants_fill():
    L = GN.layout(NAME)
    assert len(L.pool) == len(P.POOL) and all(L.scratch <= a < L.scratch_end for a in L.pool)
    assert struct.unpack("<f", struct.pack("<I", next(iter(L.pool.values()))))[0] == 1.0
