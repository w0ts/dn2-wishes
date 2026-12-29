"""STRETCH's gate step (2026-12-27, 2.1.1: scripts/sharc_stretch_step.py as ship_gate.py's `stretch`): the gate asks for every
case the script runs, the step has its measured time and peak, and every case main had before HITS and ONSET keeps its golden
output (scripts/stretch_golden.json), so SMOOTH, BEATS and PADS cannot change unnoticed."""

import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load(name):
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                      # (a NamedTuple looks its module up there)
    spec.loader.exec_module(mod)
    return mod


STEP = load("sharc_stretch_step")
GATE = (ROOT / "scripts/ship_gate.py").read_text()
GOLDEN = json.loads((ROOT / "scripts/stretch_golden.json").read_text())
OLD = ("SMOOTH", "BEATS", "PADS")


def test_the_gate_asks_for_every_case():
    assert int(re.search(r"^STRETCH_CASES = (\d+)$", GATE, re.M).group(1)) == len(STEP.CASES)
    assert '("stretch", "STRETCH' in GATE and 'later("stretch", ' in GATE


def test_the_step_has_its_measured_time_and_peak():
    steps = json.loads((ROOT / "scripts/gate_times.json").read_text())["steps"]
    assert steps["stretch"]["expect_s"] > 0 and steps["stretch"]["mem_gb"] > 0


def test_every_old_algo_case_has_its_golden_output():
    """a case that plays only SMOOTH, BEATS or PADS (or REPITCH) is held to what main played"""
    for name, case in STEP.CASES.items():
        if all(algo in OLD for _at, algo in case.algos):
            assert re.fullmatch(r"[0-9a-f]{64}", GOLDEN.get(name, "")), name


def test_no_golden_case_was_dropped():
    assert set(GOLDEN) <= set(STEP.CASES)


def test_a_missing_golden_file_fails_the_case(monkeypatch, tmp_path):
    monkeypatch.setattr(STEP, "GOLDEN", tmp_path / "none.json")
    try:
        STEP.golden("x2")
    except FileNotFoundError:
        return
    raise AssertionError("a case with no golden file passed unchecked")
