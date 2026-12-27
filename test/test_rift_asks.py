"""dnfw.rift.asks: what a struck RIFT voice asks the frame guard for, in the DN2's cycles"""
import pathlib
import sys

from dnfw.rift import asks as A
from dnfw.rift import walk as W
from dnfw.rift.junction import machines as JM

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sharc_rift_step as RS  # the fresh project's numbers (FRESH_START, FRESH_TAIL)


def records(**kw) -> dict[str, int]:
    """a JUNCTION's record values with no part on, but KW's"""
    return {"TYPE": 0, "QUAL": 127, "JUNC": 0, "O4": 64, "O2": 64, **kw}


def _record() -> dict:
    import json
    import pathlib
    return json.loads((pathlib.Path(__file__).resolve().parents[1] / "src/dnfw/load/worst_settings.json").read_text())["machines"]


def test_each_ask_covers_its_worst_setting_on_the_dn2_with_the_margin():
    """the asks name their entry of the worst settings' record: an entry found dearer there makes its ask too small"""
    worst = _record()
    for ty, (model, factor, entry) in A.MACHINES.items():
        assert model >= worst[entry]["dearest_strike"][0]["strike"] and factor >= 1, entry
        assert A.floor_of(ty) >= model * factor * A.MARGIN and A.floor_of(ty) % 1000 == 0
    assert A.MARGIN == 1.15


def test_each_drum_asks_its_worst_settings_on_the_dn2_with_the_margin():
    from dnfw.rift import bench as RB
    worst = _record()
    for _first, name, factor, _row in A.DRUMS:
        assert factor >= 1
        for row in worst[f"JUNCTION {name}"]["dearest_strike"]:
            knobs = [k["value"] for k in row["knobs"]]
            records = {c: w >> 8 for c, w in zip(JM.CONTROLS, RB.words("JUNCTION", knobs))}
            assert A.drum_of(records)[1] == name
            assert A.floor_of(A.DRUM_MACHINE, records) >= row["strike"] * factor * A.MARGIN, (name, row["strike"])


def test_a_drum_asks_from_its_first_type_record_to_the_next_ones():
    starts = [d[0] for d in A.DRUMS]
    assert starts == sorted(starts) and starts[0] == 0 and JM.SLOTS["TYPE"][2:4] == (0, 120)
    for (first, _name, _factor, row), after in zip(A.DRUMS, [*starts[1:], 121]):
        assert {A.floor_of(A.DRUM_MACHINE, records(TYPE=r)) for r in range(first, after)} == {1000 * row[0]}


def test_a_part_is_on_where_the_genie_reads_it_so():
    from dnfw.rift import bench as RB
    for knob, option in (("QUAL", "NORM"), ("JUNC", "TRANS")):
        _rec, _slot, _low, top = JM.SLOTS[knob]
        first, last = next(x[1:] for x in A.PARTS if x[0] == knob)
        at = JM.CONTROLS.index(knob)
        words = RB.words("JUNCTION", RB.panel("JUNCTION"))
        for r in range(top + 1):
            read = RB.seen("JUNCTION", [*words[:at], r << 8, *words[at + 1:]])[knob]
            assert (JM.CHOICES[knob][JM.option(knob, read)] == option) == (first <= r <= last), (knob, r)


def test_every_machine_at_its_default_panel_fits_a_fresh_project():
    """free there [M, the DN2, 2.1.0-rc2, an empty project, 2026-12-25]: the walk starts at 49,000 at most, the limit is 384,000 at least
    (sharc_rift_step FRESH_START, FRESH_TAIL); 10,000 in reserve"""
    from dnfw.rift import bench as RB
    from dnfw.rift import fascia_room as FR
    from dnfw.rift import genie as GN
    free = RS.FRAME - RS.FRESH_TAIL - RS.FRAME // 8 - RS.FRESH_START - 10_000
    for name, e in GN.ENGINES.items():
        if name not in ("FASCIA", "JUNCTION"):
            assert A.floor_of(e.program.TYPE) <= free, name
    assert FR.cost_of(RB.seen("FASCIA", RB.words("FASCIA", RB.panel("FASCIA"))), "strike") <= free
    default = {c: w >> 8 for c, w in zip(JM.CONTROLS, RB.words("JUNCTION", RB.panel("JUNCTION")))}
    for first, _name, _factor, row in A.DRUMS:
        assert A.floor_of(A.DRUM_MACHINE, {**default, "TYPE": first}) == 1000 * row[0] <= free


def test_the_walk_asks_by_this_table():
    assert W.FLOORS is A.FLOORS and W.DRUMS is A.DRUMS and W.PARTS is A.PARTS and W.FLOOR == A.FLOOR
    assert A.FLOORS[A.DRUM_MACHINE] == 1000 * max(sum(row) for *_, row in A.DRUMS)
    assert A.floor_of(42) == A.floor_of(43) == A.FLOOR                      # SPALL, CONTACT
