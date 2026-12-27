# SPDX-License-Identifier: AGPL-3.0-or-later
"""CHORUS's dearest block in fewer cycles (ours; DN2-Rift's chorus.program stays as it is): the first note after a gap clears the track's
line, 4,100 words of DDR. DN2-Rift stores them one at a time in a counted loop; here two words a store, two stores a pass of a hardware loop."""
from __future__ import annotations

from .chorus import program as HP
from .dual import Mixed, dual, hw_loop, one

LINE_WORDS = HP.CH.N + 4


class Fast(Mixed):
    """HG's (chorus.program)"""

    def zero_words(self, words: int) -> None:
        """WORDS words from R12's address on, which lies on 8 bytes: 0"""
        p = self.p
        assert words % 4 == 0
        p.seti(3, 12)
        p.iconst(10, words // 4)

        def four() -> None:
            one(p, ("pass", 1, 1), ("st2", 3, 0))
            one(p, ("pass", 1, 1), ("st2", 3, 0))

        def both() -> None:
            one(p, ("xor", 0, 0, 0))           # (0 in the second lane too)
            hw_loop(p, 10, four)
        dual(p, both, loops=True, count=10)

    def line_clear(self) -> None:
        """the track's line zero (I4 on its room's word RB_WORD)"""
        p = self.p
        p.e("R12 = I4;")
        if p.run:
            p.r[12] = p.i[4]
        p.iconst(11, HP.LINE_OFF - 4 * HP.RB_WORD)
        p.iop(12, 12, "+", 11)
        self.zero_words(LINE_WORDS)

    def track_init(self) -> None:
        """the track's room afresh (I2: its state, the line right after it), then the chorus's start values"""
        p, S = self.p, HP.CH.S
        p.e("R12 = I2;")
        if p.run:
            p.r[12] = p.i[2]
        assert HP.LINE_OFF == 4 * HP.CH.STATE_WORDS
        self.zero_words(HP.CH.STATE_WORDS + LINE_WORDS)
        p.fconst(0, -1.0)
        p.sti(S["c"], 2, 0)
        p.sti(S["x1"], 2, 0)
        p.ld(0, self.L.ch.C["P0"])
        p.fconst(1, -7.75 * (48000.0 / HP.CH.MNM_RATE))
        p.fop(0, 0, "*", 1)
        p.sti(S["base"], 2, 0)
        p.iconst(0, HP.TRACK_MAGIC)
        p.sti(S["kind"], 2, 0)
