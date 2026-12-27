"""2.0 load on use (dnfw.waverider.lou, plugins.md 10.3): the request's format, the planner (csrc/sampler/lou.c's reference),
the pool's blocks, the DDR pages' room."""
from __future__ import annotations

import unittest

from dnfw.sampler import machines as SM
from dnfw.waverider import lou


class RequestTest(unittest.TestCase):
    def test_pack_unpack_round_trip(self) -> None:
        ops = [lou.Op(lou.UNLOAD, 3, 1), lou.Op(lou.LOAD, 0, 2, 0x20099000)]
        words = lou.pack(7, ops)
        self.assertEqual(len(words), lou.HDR_WORDS + 2 * len(ops))
        self.assertEqual(lou.unpack(words), (7, ops))

    def test_a_changed_word_refuses_the_page(self) -> None:
        words = lou.pack(9, [lou.Op(lou.LOAD, 1, 0, 0x20099000)])
        for k in range(len(words)):
            bad = list(words)
            bad[k] ^= 1 << 4
            self.assertIsNone(lou.unpack(bad), k)

    def test_too_many_ops_or_too_few_words(self) -> None:
        words = lou.pack(2, [])
        self.assertEqual(lou.unpack(words), (2, []))
        self.assertIsNone(lou.unpack(words[:3]))
        bad = list(words)
        bad[2] = lou.OPS_MAX + 1
        self.assertIsNone(lou.unpack(bad))

    def test_one_page_fits_one_link_packet(self) -> None:
        self.assertLessEqual(lou.HDR_WORDS + 2 * lou.OPS_MAX, SM.RX_WORDS)


class PlanTest(unittest.TestCase):
    POOL = [(0x1000, 0x2000), (0x8000, 0x8400)]

    def test_loads_in_wanted_order_first_fit(self) -> None:
        pl = lou.plan([5, 6], {}, {5: 0x300, 6: 0x200}, self.POOL)
        self.assertEqual(pl.ops, [lou.Op(lou.LOAD, 0, 5, 0x1000), lou.Op(lou.LOAD, 1, 6, 0x1300)])
        self.assertEqual(pl.refused, [])

    def test_back_places_from_the_last_block_the_tables_room_still_last(self) -> None:
        """(2.1) the dt2 lamp's code (BACK) goes from the last block back, so the first blocks stay for the lamps' states;
        the tables' room TAB is still the last place tried after the blocks (csrc/sampler/lou.c first_fit)"""
        pl = lou.plan([5, 6], {}, {5: 0x300, 6: 0x200}, self.POOL, back=frozenset({5}))
        self.assertEqual(pl.ops, [lou.Op(lou.LOAD, 0, 5, 0x8000), lou.Op(lou.LOAD, 1, 6, 0x1000)])
        self.assertEqual(lou.backward([*self.POOL, lou.TAB]), [self.POOL[1], self.POOL[0], lou.TAB])

    def test_the_sample_type_is_placed_back(self) -> None:
        on = bool(lou.ALIAS)
        self.assertEqual(lou.back_of({3: lou.ALIAS_KEY, 4: 5}), frozenset({3} if on else ()))

    def test_unloads_first_and_reuses_the_room_not_the_slot(self) -> None:
        """the unloaded unit's room is taken by the next LOAD; its slot is not (an UNLOAD the DSP refuses leaves it held:
        a LOAD into it would then be refused too, and the ColdFire could not tell the slot's unit)"""
        slots = {0: lou.Slot(5, 0x1000, 0x1000)}
        pl = lou.plan([6], slots, {5: 0x1000, 6: 0x800}, self.POOL)
        self.assertEqual(pl.ops, [lou.Op(lou.UNLOAD, 0, 5), lou.Op(lou.LOAD, 1, 6, 0x1000)])

    def test_a_held_unit_is_kept(self) -> None:
        slots = {2: lou.Slot(5, 0x1000, 0x300)}
        pl = lou.plan([5], slots, {5: 0x300}, self.POOL)
        self.assertEqual(pl.ops, [])

    def test_pool_full_refuses_and_leaves_the_rest(self) -> None:
        pl = lou.plan([5, 6, 7], {}, {5: 0x1000, 6: 0x800, 7: 0x400}, self.POOL)
        self.assertEqual(pl.refused, [6])
        self.assertEqual([o.unit for o in pl.ops], [5, 7])
        self.assertEqual(pl.ops[1].place, 0x8000)

    def test_a_kept_slot_is_never_unloaded(self) -> None:
        """the DSP refused its UNLOAD (a voice still plays it): its room stays taken until it is free"""
        slots = {0: lou.Slot(5, 0x1000, 0x1000)}
        pl = lou.plan([6], slots, {5: 0x1000, 6: 0x800}, self.POOL, keep=frozenset({0}))
        self.assertEqual(pl.ops, [])
        self.assertEqual(pl.refused, [6])

    def test_no_place_crosses_a_block(self) -> None:
        self.assertIsNone(lou.first_fit([], 0x1100, self.POOL[:1]))
        self.assertEqual(lou.first_fit([(0x1000, 0x1e00)], 0x300, self.POOL), 0x8000)

    def test_places_on_place_align(self) -> None:
        self.assertEqual(lou.first_fit([(0x1000, 0x1020)], 0x20, self.POOL), 0x1100)

    def test_every_slot_taken_refuses(self) -> None:
        slots = {k: lou.Slot(100 + k, 0x1000, 0) for k in range(lou.SLOTS)}
        pl = lou.plan([*range(100, 100 + lou.SLOTS), 7], slots, {7: 0x20}, self.POOL)
        self.assertEqual(pl.refused, [7])


class SilentVoicesLetGoTest(unittest.TestCase):
    """finding D (the DN2 round of 2026-12-14) and the User's decision "silent voices let go": a genie is in use only while
    a voice SOUNDS it; POOL FULL once per refusal; a refused UNLOAD asked again after a growing wait, alone; a waiting unit
    placed once the slot is really free"""
    POOL = [(0x1000, 0x2000), (0x8000, 0x8400)]
    Q = 2048                                    # PERC's MNM_REST_AT (dnfw.perc.program; test_ldserve_rests holds it)

    def test_in_use_only_while_a_voice_sounds_the_genie(self) -> None:
        types = [58, 5, 58] + [0] * 13
        self.assertTrue(lou.in_use(58, types, [self.Q] + [0] * 15, self.Q))      # slot 2 still sounding
        self.assertTrue(lou.in_use(58, types, [0] + [self.Q] * 15, self.Q))      # slot 0 still sounding
        self.assertFalse(lou.in_use(58, types, [self.Q] * 16, self.Q))           # both rest: it lets go
        self.assertFalse(lou.in_use(58, types, [self.Q, 0, self.Q + 900] + [0] * 13, self.Q))
        self.assertFalse(lou.in_use(57, types, [0] * 16, self.Q))                # no slot on its type

    def test_a_wide_machine_is_held_by_its_sound_not_by_the_rests(self) -> None:
        """a RIFT or wide type has no rest count of its own: the slot's last block says it (2026-12-18)"""
        types = [95, 64] + [0] * 14
        loud, still = 0.25, 2.0 ** -17
        self.assertTrue(lou.walk_in_use(95, types, [loud] + [0.0] * 15))
        self.assertFalse(lou.walk_in_use(95, types, [still, loud] + [0.0] * 14))  # slot 1's sound is 64's
        self.assertTrue(lou.walk_in_use(64, types, [still, loud] + [0.0] * 14))
        self.assertFalse(lou.walk_in_use(41, types, [loud] * 16))                 # no slot on its type

    def test_a_silent_voice_with_the_type_in_its_word_does_not_hold(self) -> None:
        """the round's case: track 1 back on FM TONE, one voice of TRX-SD silent with 58 still in its word"""
        types = [58] + [2] * 15
        self.assertFalse(lou.in_use(58, types, [self.Q] + [0] * 15, self.Q))
        self.assertTrue(lou.in_use(58, types, [self.Q - 1] + [0] * 15, self.Q))

    def test_pool_full_once_per_refusal(self) -> None:
        n = lou.Notices()
        n, say = n.after_plan({6}, [6])
        self.assertTrue(say)
        for placed_between in (False, True, False, False):
            # (the old toggle: a plan placed it into a slot's room being unloaded, the next refused it again)
            n, say = n.after_plan({6}, [] if placed_between else [6])
            self.assertFalse(say)
        n, say = n.after_plan(set(), [])                # no longer wanted
        n, say = n.after_plan({6}, [6])                 # a new refusal
        self.assertTrue(say)
        n, say = n.after_plan({6, 7}, [6, 7])           # another unit refused: said
        self.assertTrue(say)

    def test_a_refused_unload_waits_longer_each_time_up_to_a_second(self) -> None:
        waits = [lou.next_wait(0)]
        for _ in range(8):
            waits.append(lou.next_wait(waits[-1]))
        self.assertEqual(waits[:5], [lou.KEEP, 2 * lou.KEEP, 4 * lou.KEEP, 8 * lou.KEEP, 16 * lou.KEEP])
        self.assertEqual(waits[-1], lou.KEEP_MAX)
        asked = 0
        t = 0
        for w in waits:                                 # requests in the first second while the voice sounds
            if t < lou.KEEP_MAX:
                asked += 1
            t += w
        self.assertLessEqual(asked, 5)                  # (the round: ~16 a second)

    def test_no_load_into_a_retried_slots_room(self) -> None:
        """the UNLOAD asked again alone: the waiting unit is not asked for until the DSP says the slot is free"""
        slots = {0: lou.Slot(5, 0x1000, 0x1000)}
        first = lou.plan([6], slots, {5: 0x1000, 6: 0x800}, self.POOL)
        self.assertEqual(first.ops, [lou.Op(lou.UNLOAD, 0, 5), lou.Op(lou.LOAD, 1, 6, 0x1000)])
        again = lou.plan([6], slots, {5: 0x1000, 6: 0x800}, self.POOL, retry=frozenset({0}))
        self.assertEqual(again.ops, [lou.Op(lou.UNLOAD, 0, 5)])
        self.assertEqual(again.refused, [6])

    def test_the_waiting_unit_placed_once_the_slot_is_free(self) -> None:
        freed = lou.plan([6], {}, {5: 0x1000, 6: 0x800}, self.POOL)
        self.assertEqual(freed.ops, [lou.Op(lou.LOAD, 0, 6, 0x1000)])
        self.assertEqual(freed.refused, [])

    def test_nothing_asked_while_nothing_changed(self) -> None:
        """within the wait (KEEP) the slot is kept: no op at all, the unit refused, nothing said again"""
        slots = {0: lou.Slot(5, 0x1000, 0x1000)}
        kept = lou.plan([6], slots, {5: 0x1000, 6: 0x800}, self.POOL, keep=frozenset({0}), retry=frozenset({0}))
        self.assertEqual(kept.ops, [])
        n, say = lou.Notices(frozenset({6})).after_plan({6}, kept.refused)
        self.assertFalse(say)


class GeniePartsTest(unittest.TestCase):
    """(2.0 stage 2) a genie of several units (MACHINEDRUM: events part 0, render part 1): whole or not at all, parts in
    order, unloaded last part first"""
    POOL = [(0x1000, 0x2000), (0x8000, 0x8400)]
    G = {5: (5, 6), 6: (5, 6)}

    def test_parts_load_in_part_order_in_one_request(self) -> None:
        pl = lou.plan([6, 5], {}, {5: 0x300, 6: 0x200}, self.POOL, genies=self.G)
        self.assertEqual(pl.ops, [lou.Op(lou.LOAD, 0, 5, 0x1000), lou.Op(lou.LOAD, 1, 6, 0x1300)])

    def test_a_part_that_does_not_fit_refuses_the_genie_whole(self) -> None:
        pl = lou.plan([5, 6, 7], {}, {5: 0x300, 6: 0x1000, 7: 0x200}, self.POOL, genies=self.G)
        self.assertEqual(pl.refused, [5, 6])
        self.assertEqual(pl.ops, [lou.Op(lou.LOAD, 0, 7, 0x1000)])

    def test_a_held_part_stays_and_only_the_missing_one_is_asked(self) -> None:
        pl = lou.plan([5, 6], {4: lou.Slot(5, 0x1000, 0x300)}, {5: 0x300, 6: 0x200}, self.POOL, genies=self.G)
        self.assertEqual(pl.ops, [lou.Op(lou.LOAD, 0, 6, 0x1300)])

    def test_unloaded_last_part_first_each_alone(self) -> None:
        slots = {0: lou.Slot(5, 0x1000, 0x300), 1: lou.Slot(6, 0x1300, 0x200)}
        pl = lou.plan([], slots, {5: 0x300, 6: 0x200}, self.POOL, genies=self.G)
        self.assertEqual(pl.ops, [lou.Op(lou.UNLOAD, 1, 6)])
        pl = lou.plan([], {0: slots[0]}, {5: 0x300, 6: 0x200}, self.POOL, genies=self.G)
        self.assertEqual(pl.ops, [lou.Op(lou.UNLOAD, 0, 5)])

    def test_a_refused_later_part_keeps_its_first_part(self) -> None:
        slots = {0: lou.Slot(5, 0x1000, 0x300), 1: lou.Slot(6, 0x1300, 0x200)}
        pl = lou.plan([], slots, {5: 0x300, 6: 0x200}, self.POOL, keep=frozenset({1}), genies=self.G)
        self.assertEqual(pl.ops, [])


class KeyTest(unittest.TestCase):
    def test_pages(self) -> None:
        self.assertEqual(lou.key_of(lou.INS_KEY + 14), 0x10E)
        self.assertEqual(lou.key_of(lou.genie_word(lou.MACH_ID + 58)), 58)
        self.assertEqual(lou.key_of(lou.genie_word(lou.MACH_ID + 5, 1)), 5)
        self.assertEqual(lou.key_of(lou.FILT_KEY + 7), 0x407)
        self.assertEqual(lou.key_of(lou.F2_KEY), 0x480)
        self.assertEqual(lou.key_of(lou.genie_word(lou.MACH_ID + 95)), 95)     # (2026-12-18) the runtime slots' 64..95
        for w in (0, 49, 0x300, lou.MACH_ID, 0x4205, 0x1000):
            self.assertIsNone(lou.key_of(w), hex(w))

    def test_machine_keys_are_below_ins_key(self) -> None:
        self.assertLess(max(lou.key_of(lou.MACH_ID + t) for t in range(1, lou.MACH_SPAN)), lou.INS_KEY)


class LayoutTest(unittest.TestCase):
    def test_the_unit_index_holds_max_units_and_the_tables(self) -> None:
        from dnfw.waverider import loader as LD
        self.assertGreater(lou.UIDX_WORDS, LD.MAX_UNITS)          # (stock's tables' unit is one past the library's)

    def test_the_pages_fit_before_ready(self) -> None:
        self.assertLessEqual(lou.UIDX_OFF + 4 * lou.UIDX_WORDS, SM.TABLE_READY)
        self.assertGreaterEqual(lou.REQ_OFF, SM.TABLE_AREA)
        self.assertEqual(lou.SAVED_MAX, 16)

    def test_spans_round_to_bursts(self) -> None:
        self.assertEqual(lou.span(1), 32)
        self.assertEqual(lou.span(8), 32)
        self.assertEqual(lou.span(9), 64)

    def test_grow_is_at_most_4_5_kb(self) -> None:
        """the main session's rule (2026-12-14: 2 KB; 2026-12-15: 4 KB, for the areas; 2.1, 2026-12-25: 0x1200 for the dt2
        site + type alias): the loader takes at most 0x1200 bytes of the pool's first block"""
        self.assertLessEqual(lou.GROW, 0x1200)
        self.assertEqual(lou.GROW % lou.PLACE_ALIGN, 0)


if __name__ == "__main__":
    unittest.main()
