"""Finding D (the DN2 round of 2026-12-14; the User's "silent voices let go"): wr_ld's UNLOAD check (ldserve x_inuse) holds a
machine genie only while a voice slot SOUNDS it: its type last block (PERC's TYPES_OFF) the genie's and its rest count
(PERC's RESTS_OFF, mnm_ages) under MNM_REST_AT. Needs the MD ROM (dnfw.perc.program imports the machines). The
code's behaviour on the SHARC runner: scripts/sharc_loader_step.py's `rests` case."""
from __future__ import annotations

import unittest

from dnfw.perc import program as PP
from dnfw.waverider import ldserve, lou


class XInuseRestsTest(unittest.TestCase):
    def test_the_rest_word_is_the_same_slots(self) -> None:
        """I0 (x_at's) is at slot u's TYPES_OFF word; rests_back reaches slot u's RESTS_OFF word"""
        for u in range(16):
            at = PP.TYPES_OFF + 4 * u
            self.assertEqual(at + 4 * ldserve.rests_back(), PP.RESTS_OFF + 4 * u)

    def test_x_inuse_reads_the_rests_against_perc_s_limit(self) -> None:
        text = [line[1] for line in ldserve._x_inuse()]
        self.assertIn(f"R9 = DM({ldserve.rests_back()}, I0);", text)
        self.assertIn(f"R10 = {PP.MNM_REST_AT:#x};", text)
        k = text.index(f"R9 = DM({ldserve.rests_back()}, I0);")
        self.assertEqual(text[k + 2:k + 4], ["COMP(R9, R10);", "IF LT JUMP {t};"])

    def test_the_host_tests_limit_is_perc_s(self) -> None:
        self.assertEqual(PP.MNM_REST_AT, 2048)       # (test_lou's SilentVoicesLetGoTest.Q, which runs with no ROM)
        self.assertTrue(lou.in_use(58, [58], [PP.MNM_REST_AT - 1], PP.MNM_REST_AT))
        self.assertFalse(lou.in_use(58, [58], [PP.MNM_REST_AT], PP.MNM_REST_AT))


if __name__ == "__main__":
    unittest.main()
