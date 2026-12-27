"""(2.1) the sample engines' lamp (dnfw.sampler.dt2lamp, unit DT2) loaded beside FASCIA, the RIFT machine with the largest state
(66,552 B, an L2 area that falls back to DDR): on the DN2's planner (lou.plan, as lou.c places: DT2 from the last block back) FASCIA's
state stays in L2 in either track order. The SHARC runner's image places every unit at once, largest first, and leaves it no L2 room:
its guard cases "the dt2 lamp in" (scripts/sharc_rift_step.py) check the frame holds with the state in DDR."""
from __future__ import annotations

import pytest

from dnfw.sampler import dt2lamp as DT
from dnfw.waverider import loader as LD
from dnfw.waverider import lou, reloc

pytestmark = pytest.mark.skipif(not DT.on(), reason="the sample engines are built in: no dt2 lamp in this build")


def _plan(order: list[int]) -> lou.Plan:
    units = range(len(LD.all_units()))
    spans = {k: lou.span(LD.unit_record(k)[3]) for k in order}
    areas = {k: lou.needs_of(LD.unit_areas(k)[0]) for k in order}
    keys = {k: lou.key_of(LD.genie_id(k)) for k in units}
    return lou.plan(order, {}, spans, lou.blocks(), areas=areas, back=lou.back_of(keys))


@pytest.mark.parametrize("dt2_first", (True, False))
def test_fascias_state_stays_in_l2_beside_the_sample_engines(dt2_first):
    fascia, dt2 = LD.unit_index("FASCIA"), LD.unit_index(DT.UNIT)
    plan = _plan([dt2, fascia] if dt2_first else [fascia, dt2])
    assert plan.refused == []
    slot = {o.unit: o.slot for o in plan.ops if o.kind == lou.LOAD}
    needs = {n.j: n for n in lou.needs_of(LD.unit_areas(fascia)[0])}
    state = [o.place for o in plan.ops if o.kind == lou.AREA_OP and o.slot == slot[fascia] and needs[o.unit].kind == reloc.A_L2]
    assert len(state) == 1 and needs[0].total >= 66_552
    assert any(lo <= state[0] < hi for lo, hi in lou.blocks()), hex(state[0])
    assert not any(lo <= state[0] < hi for lo, hi in lou.DDR_POOL)
