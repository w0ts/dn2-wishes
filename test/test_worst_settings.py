"""src/dnfw/load/worst_settings.json: the dearest settings of each machine (scripts/worst_settings.py), in the form the guard's asks and the
bench read"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import worst_settings as W  # noqa: E402

DOC = json.loads(W.FILE.read_text())
MACHINES = sorted(DOC["machines"])


def test_the_file_has_its_format_and_machines():
    assert DOC["format"] == W.FORMAT and MACHINES


@pytest.mark.parametrize("name", MACHINES)
def test_an_entry_is_complete(name):
    e = DOC["machines"][name]
    assert e["family"] in W.FAMILIES and e["model"] == W.FAMILIES[e["family"]]["model"]
    assert len(e["code"]) == 64 and len(e["commit"]) >= 7 and e["date"]
    controls, _opts = W.FAMILIES[e["family"]]["controls"](name)
    for key in ("dearest_strike", "dearest_held"):
        rows = e[key]
        assert 1 <= len(rows) <= W.TOP
        by = "strike" if key == "dearest_strike" else "held"
        assert [r[by] for r in rows] == sorted((r[by] for r in rows), reverse=True)
        assert rows[0][by] >= e["default"][by]
    for row in (e["default"], *e["dearest_strike"], *e["dearest_held"]):
        assert isinstance(row["strike"], int) and isinstance(row["held"], int)
        assert [k["knob"] for k in row["knobs"]] == controls
        assert all(0 <= k["value"] <= 127 and 1 <= k["page"] <= 4 and k["enc"] in W.ENC for k in row["knobs"])
    assert e["dn2"] is None or isinstance(e["dn2"], dict)


def test_a_fixed_knob_stays_where_the_entry_says():
    for name in MACHINES:
        for knob, value in W.fixed(name).items():
            for row in DOC["machines"][name]["dearest_strike"] + DOC["machines"][name]["dearest_held"]:
                assert next(k["value"] for k in row["knobs"] if k["knob"] == knob) == value
