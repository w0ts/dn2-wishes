"""2.0 stage 3 items 3 and 6: the kind 2 insert description (dnfw.waverider.lampdesc)"""
from __future__ import annotations

import pytest

from dnfw.inserts import design as D
from dnfw.waverider import lampdesc as LDS
from dnfw.waverider import msel as M


@pytest.mark.parametrize("d", LDS.GENIES, ids=lambda d: d.name)
def test_each_genie_description_round_trips_at_its_type(d):
    b = LDS.pack(d)
    assert len(b) == LDS.BYTES == 72 and b[:4] == b"WDSC"
    assert LDS.parse(b) == d
    assert M.FX_NAMES[d.type] == d.name and d.genie() == 0x100 + d.type     # (GATER: "GATR", 4 characters)
    e = LDS.entry(d)
    assert (e.kind, e.genie, e.data) == (LDS.KIND_DESC, 0x100 + d.type, b)


def test_the_descriptions_are_the_base_genies():
    assert tuple(d.type for d in LDS.GENIES) == D.GENIE


def test_presence_descriptions_carry_the_base_name_and_icon_only():
    """(stage 4, the User's "presence only") a moved voice insert's description: msel's name and icon, nothing else"""
    assert set(D.GENIE) - set(D.GDESC) == set(LDS.PRESENCE) & set(D.GENIE)
    for y in set(D.GENIE) - set(D.GDESC):
        d = LDS.PRESENCE[y]
        rows = M.FX_ICONS[y]
        assert d.icon == tuple(int("".join("1" if c == "#" else "0" for c in r), 2) for r in rows)
        assert d.labels == ("",) * 6 and d.defaults == (0,) * 6 and d.route_mask == d.switch_mask == 0


def test_flng_page_order_over_its_fields():
    """(item 6, the User's order) FLNG's page DLY DPTH RATE FDBK; field 0 (a swap's amount) is DPTH, field 1 DLY"""
    f = LDS.FLNG
    by_field = {f.place_map[k]: f.labels[k] for k in range(LDS.PLACES) if f.labels[k]}
    assert f.labels[:4] == ("DLY", "DPTH", "RATE", "FDBK") and by_field == {0: "DPTH", 1: "DLY", 2: "RATE", 3: "FDBK"}
    assert f.defaults[:4] == (127, 127, 45, 64) and LDS.pack(f)[66:] == bytes((1, 0, 2, 3, 4, 5))
    assert LDS.pack(LDS.RECT)[66:] == bytes(LDS.IDENTITY) and LDS.FILT.swap_mix_always


@pytest.mark.parametrize("change", [
    {"name": "RECTX"}, {"name": ""}, {"labels": ("A",) * 5}, {"labels": ("TOOLONG",) + ("A",) * 5},
    {"defaults": (128,) + (0,) * 5}, {"swap_hold": (0,) + (LDS.HOLD_DEFAULT,) * 5}, {"route_mask": 0x40},
    {"type": 0}, {"icon": (0x80, 0, 0, 0, 0)}, {"icon": (0,) * 4}, {"place_map": (0, 0, 2, 3, 4, 5)},
    {"place_map": (0, 1, 2, 3, 4)}, {"place_map": (1, 2, 3, 4, 5, 6)}])
def test_a_bad_description_is_refused(change):
    fields = dict(type=14, name="RECT", labels=("A",) * 6, defaults=(0,) * 6, route_mask=0, switch_mask=0)
    with pytest.raises(ValueError):
        LDS.InsertDesc(**{**fields, **change})


def test_parse_refuses_what_lamps_c_refuses():
    good = LDS.pack(LDS.RECT)
    for bad in (good[:-1], b"XDSC" + good[4:], good[:4] + b"\x02" + good[5:], good[:60] + b"\x02" + good[61:],
                good[:66] + b"\x01" + good[67:], good[:71] + b"\x06", good[:9] + b"\0Z" + good[11:]):
        with pytest.raises(ValueError):
            LDS.parse(bad)
