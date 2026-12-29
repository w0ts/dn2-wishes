"""The READY page's arithmetic (dnfw.load.ready, csrc/meter/ready.c's mirror) and the calibration's one place."""

from __future__ import annotations

import dataclasses

import pytest

from dnfw.load import c_header
from dnfw.load import points as P
from dnfw.load import ready as RD

NONE = (0, 0, 0, 0, 0)


def project(parts, kinds=None, stars=None, voices=None, f2_type=None, f2_on=0, once=0, sends=(False, False, False),
            ins=None) -> RD.Project:
    n = len(parts)

    def pad(xs, v):
        return tuple(xs) + (v,) * (16 - n)
    return RD.Project(parts=pad(parts, NONE), kinds=pad(kinds or [1] * n, 0), stars=pad(stars or [0] * n, 0),
                      voices=pad(voices or [16] * n, 16), once=once, ins=pad(ins or [(0, 0)] * n, (0, 0)),
                      f2_type=pad(f2_type or [0] * n, 0), f2_on=f2_on, sends=sends)


def test_tenths_round_up_and_sixteen_points_is_the_room():
    assert RD.tenths(RD.avail()) == 160
    assert RD.tenths(RD.avail() + 1) == 161
    assert RD.tenths(0) == 0


def test_a_type_priced_voice_is_capped_by_its_count_and_ours_is_floored():
    point = RD.avail() // 16
    assert RD.voice((10 * point, 0, 0, 0, 0), 1, 0) == point          # stock's: at most 1 point (it plays 16)
    assert RD.voice((point // 2, 0, 0, 0, 0), 2, 0) == point          # ours: at least 1 point
    assert RD.voice((0, 0, 0, 0, 0), 2, 4) == RD.avail() // 4         # a star of 4: 4 points
    assert RD.voice((0, 0, 0, 0, 0), 2, RD.UNKNOWN) == RD.avail() // P.unknown_count()


def test_one_dear_track_over_the_room_says_how_many_voices_go_and_gains_filter2(monkeypatch):
    monkeypatch.setitem(P.CALIB, "f2", 100)                          # (the sums below in the model's cycles)
    monkeypatch.setitem(P.CALIB, "type", 100)
    point = RD.avail() // 16
    f2 = point // 2
    once = RD.pct(P._table()["f2_on"], "once")           # FILTER 2 ON: its fixed part, in load_fx
    pr = project([(point, 0, 0, 0, f2)], f2_type=[7], f2_on=1, once=once)
    got = RD.page(pr)
    assert got["total"] == 16 * (point + f2) + once
    assert got["tenths"] > 160 and got["left"] == 6                   # 16 x 1.5 points: 8 over, 1.5 a voice: 6 voices
    first = RD.unpack(got["gains"][0])
    assert first["kind"] in (RD.G_F2, RD.G_VOICES) and first["tenths"] > 0
    f2_gain = next(RD.unpack(g) for g in got["gains"] if g and RD.unpack(g)["kind"] == RD.G_F2)
    assert (f2_gain["track"], f2_gain["a"]) == (0, 7)
    assert f2_gain["tenths"] == got["tenths"] - RD.tenths(16 * point)   # its fixed part goes with the last track's


def test_voices_gain_is_the_most_that_fits():
    point = RD.avail() // 16
    pr = project([(2 * point, 0, 0, 0, 0)], kinds=[2])
    g = next(RD.unpack(x) for x in RD.page(pr)["gains"] if x and RD.unpack(x)["kind"] == RD.G_VOICES)
    assert (g["a"], g["b"]) == (0, 8)                                 # DYN -> 8: 16 points


def test_ready_project_has_no_left_out_and_gains_are_largest_first():
    point = RD.avail() // 16
    pr = project([(point // 2, 0, 1000, 500, 0)] * 4, voices=[4] * 4)
    got = RD.page(pr)
    assert got["tenths"] <= 160 and got["left"] == 0
    ds = [g & RD.GAIN_MAX for g in got["gains"] if g]
    assert ds == sorted(ds, reverse=True) and got["shown"] == len(ds)


def test_the_calibration_is_one_place_for_the_card_and_the_firmware(monkeypatch):
    head = c_header()
    for k, v in P.CALIB.items():
        assert f"#define READY_PCT_{k.upper()} {v}u" in head
    assert f"#define READY_UNKNOWN_N {P.unknown_count()}" in head
    model = P._table()["type"]["0"]
    monkeypatch.setitem(P.CALIB, "type", 50)                        # the model at half: the DN2's price takes over
    assert P.machine("FM TONE") == pytest.approx(max(model / 2, P.dn2_tables()["type"][0]) / P.point())
    monkeypatch.setitem(P.CALIB, "type", 200)
    assert P.machine("FM TONE") == pytest.approx(min(2 * model / P.point(), 1.0))
    assert RD.voice((1000, 0, 0, 0, 0), 1, 0) == 2000
    monkeypatch.setitem(P.CALIB, "machine", 300)                    # ours (kind 2) have their own
    assert RD.voice((1000, 0, 0, 0, 0), 2, 1) == RD.avail() and RD.voice((5000, 0, 0, 0, 0), 1, 0) == 10000


def test_calib_refuses_what_the_firmware_cannot_take(monkeypatch):
    monkeypatch.setitem(P.CALIB, "f2", 0)
    with pytest.raises(ValueError):
        P.c_lines()


def test_project_is_immutable():
    pr = project([NONE])
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(pr, "once", 1)


def test_each_item_costs_the_higher_of_the_model_and_the_dn2(monkeypatch):
    """(2.2.0, the coordinator's ruling B) every part of a voice: max(model x CALIB, DN2); a part the voice has not
    (model 0) costs nothing whatever the DN2 table says; the machine's count still caps a type-priced machine"""
    for k in ("type", "filter", "insert"):
        monkeypatch.setitem(P.CALIB, k, 100)
    monkeypatch.setitem(P.CALIB, "f2", 50)
    point = RD.avail() // 16
    assert RD.voice((1000, 2000, 3000, 4000, 5000), 1, 0, (0, 2500, 2000, 5000, 1000)) == 1000 + 2500 + 3000 + 5000 + 2500
    assert RD.voice((1000, 0, 0, 0, 0), 1, 0, (0, 9999, 9999, 9999, 9999)) == 1000
    assert RD.voice((1000, 0, 0, 0, 0), 1, 0, (10 * point, 0, 0, 0, 0)) == point     # the count's cap
    assert RD.voice((1000, 0, 0, 0, 0), 1, 4, (10 * point, 0, 0, 0, 0)) == RD.avail() // 4


def test_dn2_parts_look_up_each_item():
    d, tab = P.dn2_tables(), P._table()
    swarmer_ota_chor_f2svf = RD.dn2_parts((3, 9, 4, 0, 0, 0, 7))
    assert swarmer_ota_chor_f2svf == (d["type"][3], d["filter"][9], d["ins"][4], 0, d["f2"][7])
    assert RD.dn2_parts((3, 0, 7, 7, 0, 0, 0))[2:4] == (0, 0)        # FDN8 is a bus insert: never a voice's part
    sub = RD.dn2_parts((0, 0, 0, 9, 9, 0, 0))[3]                     # two SUB swaps: each its own higher, added
    assert sub == 2 * max(RD.pct(tab["ins"]["9"], "insert"), d["abc"][9])
    assert RD.dn2_parts((-1, 0, 0, 0, 0, 0, 0))[0] == 0 and RD.dn2_parts((60, 0, 0, 0, 0, 0, 0))[0] == 0


def test_bus_inserts_add_their_dn2_price_over_the_model_once_each():
    d, tab = P.dn2_tables(), P._table()
    extra = max(d["bus"][7] - RD.pct(tab["bus"]["7"], "once"), 0)
    assert extra > 0                                                 # FDN8: 24,063 on the DN2, 13,473 in the model
    assert RD.bus_extra(((7, 0), (0, 7))) == 2 * extra and RD.bus_extra(((1, 0),)) == 0
    pr = project([(1000, 0, 0, 0, 0)], ins=[(7, 0)], once=500)
    assert RD.page(pr)["once"] == 500 + extra


def test_dn2_tables_hold_what_the_dn2_measured():
    d = P.dn2_tables()
    assert d["type"][38] == 76024 and d["type"][3] == 10673         # SILT S, SWARMER (2026-12-28 [M])
    assert d["f2"][9] == 4667 and d["filter"][11] == 6042
    assert all(len(d[k]) == n for k, n in (("type", P.DN2_TYPES), ("filter", 16), ("f2", 12), ("bus", 16)))
    head = c_header()
    assert "static const unsigned int ready_dn2_type[48] =" in head and "ready_dn2_bus[16]" in head
