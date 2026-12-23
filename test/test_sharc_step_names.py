"""sharc_waverider_m5.py --steps: a name nothing runs stops the runner (2026-12-19).

An unknown name was skipped in silence and the run ended PASS with nothing checked.
"""

from __future__ import annotations

import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gate_sharc  # noqa: E402
import sharc_step_names as N  # noqa: E402

SOURCE = (ROOT / "scripts/sharc_waverider_m5.py").read_text(encoding="utf-8")
DEFAULT = gate_sharc.default_steps()


def test_a_name_nothing_runs_is_found():
    assert N.unknown({"stockout", "stokout", "scratch-9"}, DEFAULT, SOURCE) == ["scratch-9", "stokout"]


def test_the_default_steps_and_those_run_by_hand_are_known():
    assert N.unknown(set(DEFAULT), DEFAULT, SOURCE) == []
    assert N.unknown({"poly16", "mnm", "drum", "rift"}, DEFAULT, SOURCE) == []


def test_every_default_step_has_code_that_runs_it():
    """the list itself: a name added to it alone would be accepted and would check nothing"""
    assert N.without_code(DEFAULT, SOURCE) == []
    assert N.without_code([*DEFAULT, "newstep"], SOURCE) == ["newstep"]


def test_the_runner_asks_before_it_starts():
    body = SOURCE[SOURCE.index("def main("):]
    assert 0 < body.index("sharc_step_names.unknown(") < body.index("OUT.mkdir(")


@pytest.mark.parametrize("family", [f for f in N.FAMILIES if any(s.split("-")[0] == f for s in DEFAULT)])
def test_a_family_is_run_by_the_runner(family):
    """a family no longer in the runner must leave FAMILIES: it would accept names nothing runs"""
    assert re.search(rf'"{family}-?["a-z]', SOURCE)
