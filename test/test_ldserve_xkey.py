"""(2.0 stage 2) wr_ld's genie word -> key (ldserve x_key) against its reference dnfw.waverider.lou.key_of, and the later
part's guard: a later part of a genie (MACHINEDRUM's render unit) gets its key only while a slot LIVE holds a part of
the same genie. x_key's instructions are run here by a small interpreter (test/ldserve_run.py); the code on the SHARC runner: scripts/sharc_loader_step.py. Needs the MD ROM (ldserve imports the layout)."""
from __future__ import annotations

import unittest

from dnfw.waverider import ldserve, lou

from .ldserve_run import run, x2

def run_x_key(word: int, ddr: dict[int, int], start: str = "x_key", regs: dict[str, int] | None = None) -> int:
    """x_key with R9 = WORD (or the subroutine START with REGS), DDR the slots' words (byte address -> word) -> R15
    (x_live: R10)"""
    r = run(x2(ldserve._x_key), start, {"R9": word, **(regs or {})}, dict(ddr))
    return r["R15"] if start == "x_key" else r["R10"]


def slots_ddr(held: dict[int, tuple[int, int]]) -> dict[int, int]:
    """slot -> (state, key) as wr_ld's slot words: word 0 the state, 5 the key, 7 its part + 1 while LIVE (part 0 here)"""
    out = {}
    for s, (state, key) in held.items():
        out[lou.slot_ddr(s)] = state
        out[lou.slot_ddr(s) + 20] = key
        out[lou.slot_ddr(s) + 28] = 1 if state == lou.S_LIVE else 0
    return out


class XKeyTest(unittest.TestCase):
    WORDS = sorted({*range(0, 0x500), *(p << 12 | g for p in range(1, 6) for g in (0x105, 0x205, 0x23A, 0x407, 0x480)),
                    0x10000 | 0x205, 0xFFFFFFFF})

    def test_part_0_words_key_as_the_reference(self) -> None:
        for w in self.WORDS:
            if lou.part_of(w) == 0:
                self.assertEqual(run_x_key(w, {}), lou.key_of(w) or 0, hex(w))

    def test_a_later_part_needs_a_live_part_of_its_genie(self) -> None:
        md1 = lou.genie_word(lou.MACH_ID + 5, 1)
        self.assertEqual(run_x_key(md1, {}), 0)
        self.assertEqual(run_x_key(md1, slots_ddr({3: (lou.S_LOADING, 5)})), 0)
        self.assertEqual(run_x_key(md1, slots_ddr({3: (lou.S_LIVE, 58)})), 0)
        self.assertEqual(run_x_key(md1, slots_ddr({31: (lou.S_LIVE, 5)})), 5)
        self.assertEqual(run_x_key(md1, slots_ddr({0: (lou.S_LIVE, 5)})), 5)

    def test_later_parts_key_as_the_reference_when_their_genie_is_live(self) -> None:
        for w in self.WORDS:
            if lou.part_of(w):
                k = lou.key_of(w)
                got = run_x_key(w, slots_ddr({7: (lou.S_LIVE, k or 0x7FF)}))
                self.assertEqual(got, k or 0, hex(w))

    def test_x_live_holds_a_first_part_while_a_later_one_is_live(self) -> None:
        """(x_inuse) unloading MD-E (part 0: word 7 = 1) while MD-R (part 1: word 7 = 2) is LIVE: in use"""
        md = {0: 1, 4: 2}
        ddr = {}
        for s_, w7 in md.items():
            ddr[lou.slot_ddr(s_)] = lou.S_LIVE
            ddr[lou.slot_ddr(s_) + 20] = 5
            ddr[lou.slot_ddr(s_) + 28] = w7
        self.assertEqual(run_x_key(0, ddr, "x_live", {"R15": 5, "R10": 1}), 1)    # MD-E's UNLOAD: refused
        self.assertEqual(run_x_key(0, ddr, "x_live", {"R15": 5, "R10": 2}), 0)    # MD-R's: goes
        del ddr[lou.slot_ddr(4) + 28]
        self.assertEqual(run_x_key(0, ddr, "x_live", {"R15": 5, "R10": 1}), 0)    # MD-R gone: MD-E goes
        self.assertEqual(run_x_key(0, ddr, "x_live", {"R15": 58, "R10": 0}), 0)   # another key

    def test_machine_words(self) -> None:
        self.assertEqual(lou.key_of(lou.genie_word(lou.MACH_ID + 58)), 58)
        self.assertEqual(lou.key_of(lou.genie_word(lou.MACH_ID + 5, 1)), 5)
        self.assertIsNone(lou.key_of(lou.MACH_ID))
        self.assertIsNone(lou.key_of(49))           # (TRX-SD's word before stage 2: its genie slot's machine index)


if __name__ == "__main__":
    unittest.main()
