"""2.0 genie memory (plugins.md 10.9): the planner places a unit's areas from their pools on LOAD, gives them back on
UNLOAD, and refuses the genie (POOL FULL) when one does not fit (dnfw.waverider.lou.plan, csrc/sampler/lou.c's reference)."""
from __future__ import annotations

from dnfw.waverider import lou
from dnfw.waverider import reloc as RL

POOL = [(0x1000, 0x2000), (0x8000, 0x8400)]
DDR = lou.DDR_POOL[0][0]


def need(j: int, kind: int, total: int, flags: int = 0, align: int = 0x20, key: int = 0) -> lou.Need:
    return lou.Need(j, kind, flags, total, align, key)


SH = RL.F_SHARED | RL.F_NOZERO | RL.F_FALLBACK


def test_a_units_l2_area_follows_its_code_and_its_op_comes_first():
    pl = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (need(0, RL.A_L2, 0x200),)})
    assert pl.ops == [lou.Op(lou.AREA_OP, 0, 0, 0x1300), lou.Op(lou.LOAD, 0, 5, 0x1000)]
    assert pl.refused == []


def test_a_ddr_area_comes_from_the_ddr_pool():
    pl = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (need(1, RL.A_DDR, 0xC0000, align=0x1000),)})
    assert pl.ops[0] == lou.Op(lou.AREA_OP, 0, 1, DDR)


def test_an_area_that_does_not_fit_refuses_the_genie_and_the_next_one_still_loads():
    pl = lou.plan([5, 6], {}, {5: 0x300, 6: 0x200}, POOL, areas={5: (need(0, RL.A_L2, 0x1000),)})
    assert pl.refused == [5]
    assert pl.ops == [lou.Op(lou.LOAD, 0, 6, 0x1000)]


def test_an_l2_area_with_ddr_fallback_goes_to_ddr_when_l2_is_full():
    big = need(0, RL.A_L2, 0x1000, flags=RL.F_FALLBACK)
    pl = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (big,)})
    assert pl.ops == [lou.Op(lou.AREA_OP, 0, 0, DDR), lou.Op(lou.LOAD, 0, 5, 0x1000)]


def test_an_l1_area_past_the_first_run_takes_the_p_i_lines_place_while_it_is_free():
    """(2026-12-18, the DSP room's option 3) memory only MACHINEDRUM's lamp uses is another lamp's while it is not loaded;
    while it is, its lines (96 KB, one place) keep the other out, and the other way round"""
    lines = lou.L1_POOL[1]
    two_kb, all_lines = need(0, RL.A_L1, 0x800), need(0, RL.A_L1, lines[1] - lines[0])
    alone = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (two_kb,)})
    assert alone.ops[0] == lou.Op(lou.AREA_OP, 0, 0, lines[0])
    spans = {5: 0x300, 6: 0x200}
    for first, second in ((all_lines, two_kb), (two_kb, all_lines)):
        pl = lou.plan([5, 6], {}, spans, POOL, areas={5: (first,), 6: (second,)})
        assert pl.ops[0] == lou.Op(lou.AREA_OP, 0, 0, lines[0]) and pl.refused == [6]


def test_an_l1_area_takes_the_l1_pool_and_falls_back_to_l2_when_it_has_no_room(monkeypatch):
    monkeypatch.setattr(lou, "L1_POOL", lou.L1_POOL[:1])        # (the first run alone, as MACHINEDRUM's lamp leaves it)
    l1 = lou.L1_POOL[0][0]
    small = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (need(0, RL.A_L1, 0x100, flags=RL.F_FALLBACK),)})
    assert small.ops[0] == lou.Op(lou.AREA_OP, 0, 0, l1)
    big = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (need(0, RL.A_L1, 0x800, flags=RL.F_FALLBACK),)})
    assert big.ops[0] == lou.Op(lou.AREA_OP, 0, 0, 0x1300)      # 2 KB: no L1 room (1,728 B), so L2 beside its code
    alone = lou.plan([5], {}, {5: 0x300}, POOL, areas={5: (need(0, RL.A_L1, 0x800),)})
    assert (alone.ops, alone.refused) == ([], [5])             # no fallback: refused


def test_the_l1_pool_is_the_free_run_after_the_inserts_l1_data():
    assert lou.L1_POOL == ((0x31A940, 0x31B000), (0x302000, 0x31A000))   # (2026-12-18: the P-I lines' place, last)


def test_held_areas_are_taken_and_given_back_on_unload():
    slots = {0: lou.Slot(5, 0x1000, 0x300, areas=((0, 0x1300, 0xD00, 0),))}
    kept = lou.plan([5, 6], slots, {5: 0x300, 6: 0x200}, POOL)
    assert kept.ops == [lou.Op(lou.LOAD, 1, 6, 0x8000)]       # block A is full: code and area
    freed = lou.plan([6], slots, {5: 0x300, 6: 0x200}, POOL)
    assert freed.ops == [lou.Op(lou.UNLOAD, 0, 5), lou.Op(lou.LOAD, 1, 6, 0x1000)]


def test_all_parts_with_their_areas_or_none():
    genies = {5: (5, 6), 6: (5, 6)}
    areas = {6: (need(0, RL.A_L2, 0xC00),)}                     # 0x600 of code + 0xC00: past block A
    pl = lou.plan([5], {}, {5: 0x300, 6: 0x300}, POOL, genies=genies, areas=areas)
    assert (pl.ops, pl.refused) == ([], [5, 6])
    ok = lou.plan([5], {}, {5: 0x300, 6: 0x300}, POOL, genies=genies, areas={6: (need(0, RL.A_L2, 0x100),)})
    assert ok.ops == [lou.Op(lou.LOAD, 0, 5, 0x1000), lou.Op(lou.AREA_OP, 1, 0, 0x1600), lou.Op(lou.LOAD, 1, 6, 0x1300)]


def test_a_genie_whose_ops_pass_the_page_waits_unrefused():
    areas = {k: tuple(need(j, RL.A_DDR, 0x1000) for j in range(4)) for k in range(13)}
    pl = lou.plan(list(range(13)), {}, {k: 0x100 for k in range(13)}, [(0x1000, 0x3000)], areas=areas)
    assert len(pl.ops) == 60 and pl.refused == []                # 12 genies of 5 ops; the 13th waits


def test_needs_of_skips_const_areas_and_keeps_area_indices():
    got = lou.needs_of([RL.Area(RL.A_CONST, 0, 2, 4, b"abcd"), RL.Area(RL.A_L2, RL.F_PERVOICE, 5, 100)])
    assert got == (lou.Need(1, RL.A_L2, RL.F_PERVOICE, 16 * 128, 32),)


def test_shared_areas_of_one_key_take_one_grant():
    """(the main session, 2026-12-15) every genie naming key 7 gets the first one's L1 place; a smaller one fits it"""
    areas = {5: (need(0, RL.A_L1, 0x6C0, SH, key=7),), 6: (need(0, RL.A_L1, 0x400, SH, key=7),)}
    pl = lou.plan([5, 6], {}, {5: 0x300, 6: 0x200}, POOL, areas=areas)
    l1 = lou.L1_POOL[0][0]
    assert pl.ops == [lou.Op(lou.AREA_OP, 0, 0, l1), lou.Op(lou.LOAD, 0, 5, 0x1000),
                      lou.Op(lou.AREA_OP, 1, 0, l1), lou.Op(lou.LOAD, 1, 6, 0x1300)]
    assert pl.refused == []


def test_a_held_grant_is_reused_and_a_larger_one_refused():
    l1 = lou.L1_POOL[0][0]
    slots = {0: lou.Slot(5, 0x1000, 0x300, areas=((0, l1, 0x400, 7),))}
    small = lou.plan([5, 6], slots, {5: 0x300, 6: 0x200}, POOL, areas={6: (need(0, RL.A_L1, 0x400, SH, key=7),)})
    assert small.ops == [lou.Op(lou.AREA_OP, 1, 0, l1), lou.Op(lou.LOAD, 1, 6, 0x1300)]
    big = lou.plan([5, 6], slots, {5: 0x300, 6: 0x200}, POOL, areas={6: (need(0, RL.A_L1, 0x500, SH, key=7),)})
    assert big.ops == [] and big.refused == [6]


def test_a_grant_is_free_once_its_last_holder_unloads():
    l1 = lou.L1_POOL[0][0]
    slots = {0: lou.Slot(5, 0x1000, 0x300, areas=((0, l1, 0x400, 7),))}
    areas = {6: (need(0, RL.A_L1, 0x500, SH, key=7),)}
    pl = lou.plan([6], slots, {5: 0x300, 6: 0x200}, POOL, areas=areas)
    # its holder's UNLOAD in this request: the new holder waits for the answer (the DSP may refuse the UNLOAD, and
    # once done the 0x400 B room is gone: test/lou_host.c), refused for nothing
    assert pl.ops == [lou.Op(lou.UNLOAD, 0, 5)] and pl.refused == []
    after = lou.plan([6], {}, {5: 0x300, 6: 0x200}, POOL, areas=areas)
    assert after.ops == [lou.Op(lou.AREA_OP, 0, 0, l1), lou.Op(lou.LOAD, 0, 6, 0x1000)]


def test_a_holder_larger_than_what_stays_waits_while_a_larger_holder_leaves():
    l1 = lou.L1_POOL[0][0]
    slots = {0: lou.Slot(5, 0x1000, 0x300, areas=((0, l1, 0x400, 7),)),
             1: lou.Slot(7, 0x1300, 0x100, areas=((0, l1, 0x100, 7),))}
    spans = {5: 0x300, 6: 0x200, 7: 0x100}
    mid = lou.plan([6, 7], slots, spans, POOL, areas={6: (need(0, RL.A_L1, 0x200, SH, key=7),)})
    assert mid.ops == [lou.Op(lou.UNLOAD, 0, 5)] and mid.refused == []      # 0x200 B > the 0x100 B that stays
    fits = lou.plan([6, 7], slots, spans, POOL, areas={6: (need(0, RL.A_L1, 0x100, SH, key=7),)})
    assert fits.ops[1:] == [lou.Op(lou.AREA_OP, 2, 0, l1), lou.Op(lou.LOAD, 2, 6, 0x1000)]   # (slot 0's code room: gone)


def test_another_key_or_an_unshared_area_never_lands_on_a_grant():
    l1 = lou.L1_POOL[0][0]
    slots = {0: lou.Slot(5, 0x1000, 0x300, areas=((0, l1, 0x400, 7),))}
    pl = lou.plan([5, 6], slots, {5: 0x300, 6: 0x200}, POOL, areas={6: (need(0, RL.A_L1, 0x200, SH, key=8),)})
    assert pl.ops == [lou.Op(lou.AREA_OP, 1, 0, l1 + 0x400), lou.Op(lou.LOAD, 1, 6, 0x1300)]
