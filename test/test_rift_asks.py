"""dnfw.rift.asks: what a struck RIFT voice asks the frame guard for, in the DN2's cycles"""
from dnfw.rift import asks as A
from dnfw.rift import walk as W
from dnfw.rift.junction import machines as JM


def records(**kw) -> dict[str, int]:
    """a JUNCTION's record values with no part on, but KW's"""
    return {"TYPE": 0, "QUAL": 127, "JUNC": 0, "O4": 64, "O2": 64, **kw}


def test_no_ask_is_under_what_the_dn2_takes():
    for ty, (runner, factor) in A.MACHINES.items():
        assert A.floor_of(ty) >= runner * factor and A.floor_of(ty) % 1000 == 0
    dearest = {"KICK": 47_500, "SNARE": 73_800, "HAT": 67_900, "CLAP": 84_800, "CYMBAL": 109_400, "TOM": 55_800}     # (the runner)
    for first, name, factor, _row in A.DRUMS:
        assert A.floor_of(A.DRUM_MACHINE, records(TYPE=first, QUAL=0, JUNC=50, O4=127, O2=127)) >= dearest[name] * factor
    assert A.floor_of(A.DRUM_MACHINE, records(TYPE=96, QUAL=0, JUNC=50)) >= 99_671 * 1.37                           # (CYMBAL's dearest without its layer)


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
    """free there [M, the DN2, test build g]: the walk starts at 227,000, the limit is 361,000 at least; 10,000 in reserve"""
    from dnfw.rift import bench as RB
    from dnfw.rift import fascia_room as FR
    from dnfw.rift import genie as GN
    free = 361_000 - 227_000 - 10_000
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
