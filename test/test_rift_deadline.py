"""RIFT's machines with a deadline of their own (SILT, JUNCTION, FASCIA) read our frame guard's words (dnfw.rift.perc.guard)."""
from dnfw.md.core import BLOCKS_WORD
from dnfw.perc import guard as OURS
from dnfw.rift import walk as W
from dnfw.rift.chorus import program as CH
from dnfw.rift.contact import program as CT
from dnfw.rift.perc import guard as G


def test_the_shim_names_our_guards_words():
    assert (G.MARK0, G.LIMIT, G.HARD) == (OURS.MARK0, OURS.LIMIT, OURS.LIMIT)
    assert G.TRIG_KEPT                         # a strike with no time left is our guard's (it keeps no note)


def test_the_block_count_is_our_word():
    assert CH.BLOCKS == CT.BLOCKS == G.BLOCKS == W.BLOCKS == BLOCKS_WORD


def test_the_walks_words_follow_each_other():
    assert W.END == W.FX_OWN_CONTACT and W.FX_END == W.DL_AT
    assert W.KILLS == W.DL_AT + 0x40 and W.SILT_CLEAN == W.KILLS + 4 and W.LAST_STRIKE == W.SILT_CLEAN + 4 and W.DL_END <= 0x26FF00
