"""RIFT's scratch split (dnfw.rift.genie Engine.cold, 2026-12-19): every RIFT machine's hot area is the one shared grant in the L1
pool's first run, so MACHINEDRUM, whose lines need the second run whole, loads beside each of them in either order; the cold
words lie in area 0 after the voices, each at its own place."""
from __future__ import annotations

import pytest

from dnfw.rift import genie as GN
from dnfw.waverider import loader as LD
from dnfw.waverider import lou, reloc

COLD = [n for n, e in GN.ENGINES.items() if e.cold]


def test_one_hot_area_for_all():
    hots = {(a.kind, a.size, a.key) for n in GN.ENGINES for a in [GN.unit(n).areas[1]]}
    assert hots == {(GN.A_L1, GN.HOT_BYTES, GN.HOT_KEY)} and COLD == ["SILT", "JUNCTION", "FASCIA"]


@pytest.mark.parametrize("name", list(GN.ENGINES))
@pytest.mark.parametrize("rift_first", (True, False))
def test_machinedrum_loads_beside_it(name, rift_first):
    """the planner's answer for the two areas in L1 (RIFT's unit given here as needs: it need not be in this build's units)"""
    md = LD.unit_index("MD-E")
    rift = 1000
    u = GN.unit(name)
    needs = {md: lou.needs_of(LD.unit_areas(md)[0]),
             rift: lou.needs_of([reloc.Area(a.kind, a.flags, a.align_log, a.size, a.data, a.key) for a in u.areas])}
    spans = {md: lou.span(LD.unit_record(md)[3]), rift: 0x9000}
    plan = lou.plan([rift, md] if rift_first else [md, rift], {}, spans, lou.blocks(), areas=needs)
    assert plan.refused == []
    at = {(o.slot, o.unit): o.place for o in plan.ops if o.kind == lou.AREA_OP}
    slot = {o.unit: o.slot for o in plan.ops if o.kind == lou.LOAD}
    assert at[slot[md], 0] == 0x302000 and at[slot[rift], 1] == 0x31A940


@pytest.mark.parametrize("name", [n for n in COLD if n != "FASCIA"])   # (FASCIA's share places: test_rift_fascia_places.py)
def test_each_word_has_its_own_place(name):
    """no two words or arrays overlap, in the hot area or after the voices (SILT's `eff` is `mir`, on purpose)"""
    e, L = GN.ENGINES[name], GN.layout(name)
    lo, end = GN.area_link(0) + 16 * e.stride, GN.unit(name).areas[0].total() + GN.area_link(0)
    places: dict[int, int] = {}
    for where, size in ((L.C, lambda w: 1), (L.A, lambda w: e.array_words.get(w, 0))):
        for word, a in where.items():
            if a >= GN.area_link(0):               # (the walk's own words are the base's)
                places[a] = max(places.get(a, 0), 4 * size(word))
    runs = sorted((a, a + n) for a, n in places.items())
    assert all(x[1] <= y[0] for x, y in zip(runs, runs[1:]))
    cold = [r for r in runs if r[0] < GN.area_link(1)]
    hot = [r for r in runs if r[0] >= GN.area_link(1)]
    assert len(cold) == len(e.cold) and cold[0][0] == lo and cold[-1][1] <= end
    assert hot[-1][1] <= GN.area_link(1) + GN.HOT_BYTES
