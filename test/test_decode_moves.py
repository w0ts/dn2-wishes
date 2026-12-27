"""sharc_waverider_m5's decode step on the compute-and-move forms: selmap's two misreadings undone, a wrong word still seen"""
from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
M5 = pytest.importorskip("sharc_waverider_m5")


@pytest.mark.parametrize("word, selmap, source", (
    (0x607FF8021110, "r1=pass r1 , r0=pm (-0x1,i0)", "R1 = PASS R1, R0 = DM(I0, -1);"),
    (0x66FE10021000, "r0=pass r0 , pm (0x2,i3)=r0", "R0 = PASS R0, DM(I3, 2) = R0;"),
    (0x56FE02021550, "r5=pass r5 , r4=dm (i3,m7)", "R5 = PASS R5, F4 = DM(I3, M3);"),
    (0x503E01821440, "r4=pass r4 , r3=dm (i0,m4)", "R4 = PASS R4, R3 = DM(I0, M0);"),
    (0x51BE830011B1, "r1=r11+r1 , dm (i0,m6)=r6", "R1 = R11 + R1, DM(I0, M6) = F6;"),          # read right: left alone
    (0x603EAD0CD990, "r9=trunc f9 , r10=dm (0x15,i0)", "R9 = TRUNC F9, R10 = DM(21, I0);")))
def test_selmaps_text_of_a_move_is_the_source_once_its_misreading_is_undone(word, selmap, source):
    assert M5.norm(M5.selmap_move(word, selmap)) == M5.norm(source)


def _3a(**f):
    return SimpleNamespace(type_name="3a", fields={"u": 1, "i": 3, "m": 3, "g": 0, "d": 0, **f})


def _4a(**f):
    return SimpleNamespace(type_name="4a", fields={"i[2:0]": 0, "g": 0, "d": 0, "u": 1, "data[5:5]": 1, "data[4:0]": 31, **f})


def test_digikits_fields_must_be_the_source_lines():
    load, step = "R5 = PASS R5, F4 = DM(I3, M3);", "R1 = PASS R1, R0 = DM(I0, -1);"
    assert M5.move_disagrees(_3a(), load) is None and M5.move_disagrees(_4a(), step) is None
    for wrong in ({"m": 7}, {"i": 2}, {"g": 1}, {"u": 0}, {"d": 1}):
        assert M5.move_disagrees(_3a(**wrong), load)
    for wrong in ({"i[2:0]": 1}, {"g": 1}, {"u": 0}, {"d": 1}, {"data[4:0]": 30}):
        assert M5.move_disagrees(_4a(**wrong), step)
