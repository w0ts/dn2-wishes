"""2026-12-24: `compute, Fd = DM(Ii, 2)` as selas leaves it and as the SHARC reads it (sharc_waverider_m3.fix_post_imm): the word's U bit,
from stock 1.12's own `F1 = F0 + F1, DM(I2, 2) = R12` (sw 0x1c2061)."""

from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sharc_waverider_m3 as M3  # noqa: E402

STOCK = bytes.fromhex("64fe16081101")
AS_SELAS = bytes.fromhex("64be16081101")          # the same without U: an offset, I2 never moves


def test_the_index_moves_as_in_stocks_word():
    assert M3.fix_post_imm(AS_SELAS, [0], ["F1 = F0 + F1, DM(I2, 2) = R12;"]) == STOCK


def test_an_offset_is_left_alone():
    assert M3.fix_post_imm(AS_SELAS, [0], ["F1 = F0 + F1, DM(2, I2) = R12;"]) == AS_SELAS


@pytest.mark.parametrize("word, text", ((AS_SELAS, "F1 = F0 + F1, DM(I3, 2) = R12;"), (AS_SELAS, "F1 = F0 + F1, DM(I2, 3) = R12;"),
                                        (bytes.fromhex("900800020001"), "R0 = DM(I0, 2);")))
def test_another_word_is_refused(word, text):
    with pytest.raises(SystemExit):
        M3.fix_post_imm(word, [0], [text])
