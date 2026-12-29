"""ship_gate.py's Wishes profile runs wsguard as one step per part (2.2.0, the gate-cut plan C: no step over 30 min), the
same parts as the stage-1 profile (gate_stage1.py) and emu_wsguard.py's own lists, every one a brick-risk step."""
import importlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

SG = importlib.import_module("ship_gate")     # (scripts/ is not a package: its path first)
S1 = importlib.import_module("gate_stage1")
W = importlib.import_module("emu_wsguard")


def test_the_parts_are_the_scripts_and_stage_ones():
    assert SG.WSG_PARTS == S1.WSG_PARTS == W.PARTS
    assert SG.WSG_H_CASES == S1.WSG_H_CASES == W.H_CASES
    assert list(SG.WSG_STEPS) == [(n, tuple(sel)) for n, sel in S1.wsguard_parts()]


def test_every_part_is_a_brick_risk_step_and_the_one_step_is_gone():
    ids = dict(SG.EMU)
    assert "wsguard" not in ids
    assert all(sid in ids and sid in SG.BRICK_EMU for sid in SG.WSG_IDS)
    assert len(SG.WSG_IDS) == len(SG.WSG_PARTS) - 1 + len(SG.WSG_H_CASES)


def test_only_wsguard_names_every_part():
    assert SG.resolve_only("wsguard") == set(SG.WSG_IDS)
    assert SG.resolve_only("wsguard:k") == {"wsguard:k"}


def test_no_part_is_expected_over_30_minutes():
    steps = json.loads((ROOT / "scripts/gate_times.json").read_text())["steps"]
    assert {sid: steps[sid]["expect_s"] for sid in SG.WSG_IDS if steps[sid]["expect_s"] > 1800} == {}
