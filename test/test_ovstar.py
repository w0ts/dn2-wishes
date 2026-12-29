"""The SYN and FILTER overviews' star (2026-12-26, docs/design/ui/overview-star.md): dnfw.load.ovstar's table, the model's
rule (dnfw.overviews.star_of, csrc/load/load.c load_ovs) and its picture."""

import re

from dnfw import load as LD
from dnfw import overviews as O
from dnfw.load import ovstar as OS
from dnfw.load import voices as V

T = LD.load()
# (2.1, the User 2026-12-26) the steady star is the DN2's count under 16 at the init sound (dnfw.load.voices), main
# 8cdf310f's numbers: FM+ STAT, PAR, DYN; FASCIA 2, SILT 9, JUNCTION 6 (SOPHIE: 16 held on sophiefast 10505b4a)
STEADY_21 = {18, 19, 20, 36, 38, 40}
# (2.2.0, 2026-12-28, the coordinator's ruling B: a machine row is the fewest any measured sound played) the 12-25 worst
# kits on 2.1.0 and the bench kit add ORGAN 12, LIGATURE 13, CONTOUR 12 and STRATA 14
STEADY_22 = STEADY_21 | {37, 39, 41, 47}


def test_steady_list_is_the_design_notes():
    assert OS.steady(T) == V.steady() == STEADY_22


def test_contact_spall_chorus_have_no_steady_star_and_plaits_is_priced_at_its_default():
    p = OS.init_prices(T)
    assert not {42, 43, 44} & OS.steady(T)
    assert p[55] == T["plaits"][0]                     # PLAITS at its MODL default, not its dearest model (the blink)


def test_stock_machines_never_priced():
    assert not set(OS.init_prices(T)) & set(OS.STOCK)


def test_header_tables_match_the_model():
    h = LD.c_header(T)
    d = [int(x) for x in re.search(r"load_ovs_def\[64\] = \{([^}]*)\}", h).group(1).split(",")]
    own = [int(x) for x in re.search(r"load_ovs_own\[64\] = \{([^}]*)\}", h).group(1).split(",")]
    assert {ty for ty, v in enumerate(d) if v} == OS.steady(T)
    assert own[42] == OS.cap(T) == 18_540 and own[43] == 3_943 and own[36] == OS.U16 and own[55] == 0
    assert own[37] == min(OS.init_prices(T)[37], OS.U16)            # ORGAN: under 16 now, its price kept


def test_cap_follows_the_dn2_count():
    # (2.1, the User 2026-12-26: "Cap prices at the DN2 count") load_ovs blinks when 16 x c > avail - load_fx; at the
    # init sound alone extras and load_fx are 0: the cap is avail // 16, the dearest whose 16 voices fit
    top = OS.cap(T)
    assert top == T["avail"] // 16 and 16 * top <= T["avail"] < 16 * (top + 1)
    own, prices, counts = OS.own_prices(T), OS.init_prices(T), V.by_type()
    capped = {ty for ty in own if own[ty] != min(prices[ty], OS.U16)}
    assert capped == {42, 44}                                  # SPALL, CHORUS (ORGAN, LIGATURE, CONTOUR, STRATA: starred)
    for ty, c in own.items():
        if counts[ty] == V.FULL:
            assert c <= top and O.star_of(ty, 0, 0, 0) == O.NO_STAR       # 16 on the DN2: never blinks alone
        else:
            assert c == min(prices[ty], OS.U16)                # under 16: its price kept (the steady star anyway)
    OS.check_counts(T)


def test_capped_machines_still_add_what_they_run_beside():
    f, top = T["filter"]["10"], OS.cap(T)
    assert O.star_of(42, 0, f, 0) == O.BLINKING                # SPALL with a filter of ours: over the room
    assert O.star_of(44, 0, T["f2"][7], T["f2_on"]) == O.BLINKING     # CHORUS with FILTER 2 on
    assert O.star_of(37, 0, 0, 0) == O.STEADY                  # ORGAN: 12 on the DN2 (2026-12-28)
    assert O.star_of(44, 0, 0, T["avail"] - 16 * top + 1) == O.BLINKING   # CHORUS beside the send FX
    assert O.star_of(19, 0, 0, 0) == O.STEADY                  # FM+ PAR: 8 on the DN2, unchanged


def test_check_counts_stops_a_table_that_disagrees(monkeypatch):
    import pytest
    real = OS.init_prices(T)
    # PLAITS (16 on the DN2, priced at its MODL default by load.c's table) over the cap: the build stops
    monkeypatch.setattr(OS, "init_prices", lambda t=None: {**real, 55: OS.cap(T) + 1})
    with pytest.raises(ValueError, match="disagree"):
        OS.check_counts(T)
    monkeypatch.setattr(OS, "init_prices", lambda t=None: {**real, 19: OS.cap(T) + 1})
    OS.check_counts(T)                                         # FM+ PAR: 8 on the DN2, its price may be anything


def test_star_of_rule():
    lim = T["avail"] // 16
    assert O.star_of(0, 0, 0, 0) == O.NO_STAR                  # FM TONE
    assert O.star_of(4, 0, 0, 0) == O.NO_STAR                  # MIDI
    assert O.star_of(38, 0, 0, 0) == O.STEADY                  # SILT (9 on the DN2), whatever the settings
    assert O.star_of(19, 0, 0, 0) == O.STEADY                  # FM+ PAR: 8 on the DN2
    assert O.star_of(54, lim, 0, 0) == O.NO_STAR               # TB-303: 16 x lim fits
    assert O.star_of(54, lim + 1, 0, 0) == O.BLINKING
    assert O.star_of(54, lim, 0, 16) == O.BLINKING             # the send FX take the room
    assert O.star_of(43, 0, 0, 0) == O.NO_STAR                 # CONTACT alone
    assert O.star_of(43, 0, lim, 0) == O.BLINKING              # CONTACT with heavy inserts
    assert O.star_of(70, 0, 0, 0, wide_star=True) == O.STEADY
    assert O.star_of(70, 99_999, 0, 0) == O.NO_STAR


def test_picture_star_after_the_number():
    cells = [[(O.DOT, ""), (O.DOT, "")] for _ in range(16)]
    stars = [O.NO_STAR] * 16
    stars[13], stars[10] = O.STEADY, O.BLINKING
    plain = O.render("MACHINES", "", cells, 0)
    on = O.render("MACHINES", "", cells, 0, True, stars)
    off = O.render("MACHINES", "", cells, 0, False, stars)
    changed = {(x, y) for y in range(64) for x in range(128) if on[y][x] != plain[y][x]}
    assert changed and all(x in range(16 * 5 + 12, 16 * 5 + 15) or x in range(16 * 2 + 12, 16 * 2 + 15) for x, _ in changed)
    assert all(10 + 27 <= y <= 10 + 27 + 4 for _, y in changed)
    gone = {(x, y) for y in range(64) for x in range(128) if off[y][x] != plain[y][x]}
    assert gone and all(x in range(16 * 5 + 12, 16 * 5 + 15) for x, _ in gone)   # the blinking one off, the steady one on


def test_star_unlit_on_the_active_track():
    cells = [[(O.DOT, ""), (O.DOT, "")] for _ in range(16)]
    stars = [O.STEADY] + [O.NO_STAR] * 15
    lit = O.render("MACHINES", "", cells, 0, True, stars)
    plain = O.render("MACHINES", "", cells, 0)
    assert any(plain[y][x] == 1 and lit[y][x] == 0 for y in range(10, 15) for x in range(12, 15))
