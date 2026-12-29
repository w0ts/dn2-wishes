"""Voice points (2.1.1, the User 2026-12-27; docs/design/ui/ready-page.md): the card's prices and sources
(dnfw.load.points), the worst-case sum the READY page shows, and the no-glitch page's rules and card
(scripts/gen_voices.py) as the tables give them."""
import importlib.util
import json
import pathlib

import pytest

from dnfw.load import points as P

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _gen():
    spec = importlib.util.spec_from_file_location("gen_voices", ROOT / "scripts" / "gen_voices.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_a_point_is_the_room_over_16():
    t = json.loads((ROOT / "src/dnfw/load/table.json").read_text())
    assert P.point() == t["avail"] / 16


@pytest.mark.parametrize("n, pts", [(16, 1.0), (8, 2.0), (4, 4.0), (10, 1.6)])
def test_a_starred_voice_is_16_over_its_max(n, pts):
    assert P.voice_points(n) == pytest.approx(pts)


def test_the_rules_rounding_covers_every_extra():
    P.check()
    for p in P.extras():
        assert p.rule >= p.hi, p
        assert p.source in (P.DN2, P.MODEL, f"{P.DN2} / {P.MODEL}")
        assert p.lo <= p.hi


def test_where_the_dn2_measured_more_the_card_takes_it():
    fx = json.loads((ROOT / "src/dnfw/load/fx_costs.json").read_text())
    chor = next(r["cycles"] for r in fx["insert"]["rows"] if r["name"] == "CHOR")
    ins = next(p for p in P.extras() if p.what.startswith("the FX insert"))
    assert ins.dearest == "CHOR" and ins.hi == pytest.approx(chor / P.point())


def test_a_check_refuses_an_extra_over_half_a_point(monkeypatch):
    bad = P.Price("x", "voice", 0.1, 0.6, "X", P.MODEL, P.HALF)
    monkeypatch.setattr(P, "extras", lambda: [bad])
    with pytest.raises(ValueError):
        P.check()


def test_machine_prices_never_exceed_the_dn2_count():
    for _name, v in P.machine_prices():
        assert 0 < v <= 1.0


def T(v, n):
    return P.Track("t", v, n)


@pytest.mark.parametrize("tracks, once, total, out", [
    ([T(1.0, 16)], 0.0, 16.0, 0),                                  # 16 starless voices: exactly full
    ([T(2.0, 4), T(0.5, 16)], 1.0, 4 * 2.0 + 12 * 0.5 + 1.0, 0),    # the dearest first, 16 voices in all
    ([T(2.0, 16)], 0.0, 32.0, 8),                                   # one track at DYN takes all 16
    ([T(1.5, 2), T(1.0, 16)], 0.0, 17.0, 1),                        # 1 over: one of the cheapest voices covers it
    ([T(1.0, 3)], 0.5, 3.5, 0),                                     # fewer than 16 voices possible
])
def test_the_worst_case_sum(tracks, once, total, out):
    assert P.worst(tracks, once) == pytest.approx(total)
    assert P.left_out(tracks, once) == out


@pytest.mark.parametrize("v, shown", [(14.0, "14.0"), (14.01, "14.1"), (16.0, "16.0"), (15.99, "16.0")])
def test_the_page_rounds_up(v, shown):
    assert P.shown(v) == shown


def test_the_examples_read_as_their_sums():
    for e in P.examples():
        w = P.worst(list(e.tracks), e.once)
        assert (P.left_out(list(e.tracks), e.once) == 0) == (w <= P.TOTAL)


def test_the_page_holds_the_rules_and_the_card():
    g = _gen()
    page = (ROOT / "site/glitches.md").read_text()
    assert g.page(page) == page, "site/glitches.md is stale: run scripts/gen_voices.py"
    for name in ("rules", "points"):
        assert f"<!-- voices:{name} -->" in page
    assert "MAX 8: 2 points" in page and "READY 14.7 / 16" in page
