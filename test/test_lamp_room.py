"""READY's lamp room (2.2.0, LIMIT22; dnfw.load.points room_bytes, csrc/meter/ready.c room_poll): the sum over this
build's library, its constants as lou.c's, its line. The firmware's figures against it: the gate step `ready`."""
from __future__ import annotations

from dnfw.load import points as P
from dnfw.waverider import loader as LD
from dnfw.waverider import lou
from dnfw.waverider import reloc as RL

HEAVY = ("MD-E", "MD-R", "SILT", "FASCIA", "DT2", "ANALOG2", "JUNO-SYN", "PLAITS", "JUNCTION", "STRATA", "LIGATURE",
         "DRUM", "ORGAN", "SPALL", "SOPHIE", "CONTOUR", "TB303", "FDN8", "XDLY", "JUNO", "FILTER2", "SVF", "DIOD", "OTA",
         "LADR", "MS20", "TAPE", "CHOR", "WIDE", "FOLD", "HARM")


def test_the_constants_are_lou_and_reloc_s():
    assert (P._AW_WORDS_MASK, P._AW_FALLBACK, P._AW_KIND_SHIFT, P._A_L2, P._SPAN_ALIGN) == (
        lou.AW_WORDS_MASK, lou.AW_FALLBACK, lou.AW_KIND_SHIFT, RL.A_L2, lou.SPAN_ALIGN)
    assert P.ROOM_POINT * P.ROOM_BUDGET == 400 * 1024


def test_a_unit_s_room_is_its_span_and_its_l2_areas_with_no_fallback():
    for k, name in enumerate(LD.all_units()):
        areas = lou.needs_of(LD.unit_areas(k)[0])
        hard = sum(a.total for a in areas if a.kind == RL.A_L2 and not a.flags & RL.F_FALLBACK)
        assert P.room_bytes(P.library_units([name])) == lou.span(LD.unit_record(k)[3]) + hard, name


def test_a_shared_area_counts_once():
    """ANALOG2 and JUNO-SYN share one 32 KB L2 area (F_SHARED): together, their code and the area once"""
    a, j = (P.room_bytes(P.library_units([n])) for n in ("ANALOG2", "JUNO-SYN"))
    both = P.room_bytes(P.library_units(["ANALOG2", "JUNO-SYN"]))
    shared = max(x.total for n in ("ANALOG2", "JUNO-SYN") for x in lou.needs_of(LD.unit_areas(LD.unit_index(n))[0])
                 if x.key)
    assert both == a + j - shared


def test_the_heaviest_project_is_past_the_budget_and_its_line_says_so():
    """the 31 heaviest units 16 tracks can want (LIMIT22's measured edge: refusals from 417,056 B)"""
    nbytes = P.room_bytes(P.library_units(HEAVY))
    assert len(HEAVY) == lou.LAMP_SLOTS and P.room_points(nbytes) > P.ROOM_BUDGET
    assert P.room_line(len(HEAVY), nbytes, lou.LAMP_SLOTS).endswith("!")


def test_the_line():
    assert P.room_line(0, 0) == "LAMPS 0/31 ROOM 0/100"
    assert P.room_line(24, 61 * 4096) == "LAMPS 24/31 ROOM 61/100"
    assert P.room_line(24, 100 * 4096 + 1) == "LAMPS 24/31 ROOM 101/100!"
    assert P.room_line(32, 4096) == "LAMPS 32/31 ROOM 1/100!"


def test_the_card_names_every_genie_once():
    rows = dict(P.genie_points())
    assert rows["MD-E/MD-R"] == P.room_points(P.room_bytes(P.library_units(["MD-E", "MD-R"])))
    assert sum("/" in n for n in rows) == 1 and all(v >= 1 for v in rows.values())
    assert "#define READY_ROOM_BUDGET 100" in "\n".join(P.c_lines())
