"""dnfw.waverider.loader.base_word on the machine lookup (2.0 stage 4, the md lamp): the word a patch on type t's lookup
word replaces is type t's own (lookup16() starts with its [-1] guard word, so type t sits at LOOKUP16_DM + 4t). A read one
word off returns a neighbour's slot; unloaded() would then write the wrong slot back into type t."""
from __future__ import annotations

import struct
import unittest

from dnfw.waverider import dsp
from dnfw.waverider import loader as LD


def _slot(t: int) -> int:
    return struct.unpack_from("<I", dsp.lookup16(), 4 + 4 * t)[0]


class BaseWordLookupTest(unittest.TestCase):
    def test_every_type_reads_its_own_word(self) -> None:
        for t in range(dsp.MACHINE_TYPES):
            self.assertEqual(LD.base_word(LD.lookup_dm(t)), _slot(t), t)

    def test_the_guard_word_is_zero(self) -> None:
        self.assertEqual(LD.base_word(dsp.LOOKUP16_DM - 4), 0)

    def test_neighbours_differ_somewhere(self) -> None:
        """the first test can tell an off-by-one read only if two neighbouring types map to different slots"""
        self.assertTrue(any(_slot(t) != _slot(t + 1) for t in range(dsp.MACHINE_TYPES - 1)))

    def test_patched_lookup_words_restore_their_own_type(self) -> None:
        """each lookup patch of every unit (a machine genie's type word) is put back to that type's built slot"""
        lk = {LD.lookup_dm(t): t for t in range(dsp.MACHINE_TYPES)}
        for k in range(len(LD.all_units())):
            for addr, _mask, _value in LD.patches(k):
                if addr in lk:
                    self.assertEqual(LD.base_word(addr), _slot(lk[addr]), (LD.all_units()[k], lk[addr]))


if __name__ == "__main__":
    unittest.main()
