"""Shim (ours): DN2-Rift dnfw.perc.guard, what its engines with a deadline read (SILT, JUNCTION, FASCIA): our frame guard's
words (dnfw.perc.guard MARK0, LIMIT; test_rift_deadline holds them equal) and the RIFT walk's."""
from .. import walk as _W

MARK0 = 0x2DE13C                           # EMUCLK as the block's handler calls our routine
LIMIT = 0x2DE000                           # cycles after MARK0 by which our voices must be done
HARD = LIMIT                               # (a voice ends at max(HARD, LIMIT): ours has the one limit)
SILT_CLEAN = _W.SILT_CLEAN
KILLS = _W.KILLS
AT = _W.DL_AT
BLOCKS = _W.BLOCKS
KEEP_OFF, RECENT_OFF, WHOLE_OFF = 0x80, 0xC0, 0x1C0   # (fascia.program.Layout checks them; words of DN2-Rift's walk, none used)
TRIG_KEPT = True                           # a strike with no time left is the guard's matter (dnfw.rift.walk FLOORS)


def count_kill(p) -> None:
    """KILLS += 1: a voice ended by its deadline. Clobbers R12, R13"""
    p.ld(13, KILLS)
    p.iconst(12, 1)
    p.iop(13, 13, "+", 12)
    p.st(KILLS, 13)
