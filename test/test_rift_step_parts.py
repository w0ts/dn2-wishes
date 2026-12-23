"""scripts/sharc_rift_step.py's parts in the gate: every case in one part, every part in gate_sharc and in gate_times."""
from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import gate_sharc
import sharc_rift_step as S

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_each_case_has_one_part_and_no_part_is_empty():
    src = (ROOT / "scripts/sharc_rift_step.py").read_text()
    names = re.findall(r'^\s+\(f?"([a-z][^"]*)", \d+, ', src, re.M) + re.findall(r'^\s+\("([a-z][^"]*)", \d+,$', src, re.M)
    assert len(names) > 40
    guard = [("guard: 4 strata beside", 0, None, "STRATA"), ("guard: 16 strata turned", 0, None, "STRATA"), ("guard: 4 fascia", 0, None, "FASCIA"),
             ("guard: 16 organ", 0, None, "ORGAN"), ("contour", 0, None, {0: "CONTOUR"}), ("silt", 0, None, {0: "SILT", 1: "CONTOUR"})]
    assert sorted([*map(S.part_of, guard), "rift-frame"]) == sorted(S.PARTS)       # (sharc_rift_frame.cases: all in rift-frame)
    assert len(names) == len(set(names))


def test_a_tail_must_reach_its_level_in_time_and_stay():
    silt = [0, 0, 0, 2.5e-6, 1.8e-5, 5.5e-5, 9e-5, 1.4e-4, 1.9e-4, 2.6e-4, 3.2e-4, 3.8e-4]      # (its own slow start, in the runner)
    assert not S.tail_fault(silt, "SILT")
    assert "not heard" in S.tail_fault([0, 0, *silt[:-2]], "SILT")                              # two blocks late
    assert "not heard" in S.tail_fault(silt[:8] + [0.0] * 4, "SILT")                            # put to rest while it swells
    assert "silent in block 11" in S.tail_fault(silt[:-1] + [0.0], "SILT")
    loud = [0, 0, 0.02, 0.3, 0.2, 0.2, 0.1, 0.1]
    assert not S.tail_fault(loud, "CONTOUR")
    assert "silent in block 7" in S.tail_fault(loud[:-1] + [1e-5], "CONTOUR")
    assert "not heard" in S.tail_fault([0] * 8, "CONTOUR")


def test_the_gate_runs_each_part_with_a_time():
    assert [p for g in gate_sharc.parts() for p in g if p.startswith("rift")] == list(S.PARTS)
    times = json.loads((ROOT / "scripts/gate_times.json").read_text())["steps"]
    assert all(times[f"sharc:{p}"]["expect_s"] > 0 and times[f"sharc:{p}"]["mem_gb"] > 0 for p in S.PARTS)


def test_a_left_out_block_must_fade():
    played, none = [{0}, {0}, set(), {0}], [set()] * 4
    good = [{0: (0.1, 0.2)}, {0: (0.2, 0.32)}, {0: (0.31, 0.0)}, {0: (0.01, 0.3)}]
    assert S.step_faults(played, none, good, {(3, 0): 0.32}, range(1)) == []
    assert S.step_faults(played, none, [*good[:2], {0: (0.0, 0.0)}, good[3]], {(3, 0): 0.32}, range(1)) == [(2, 0, "left out with a step")]
    assert S.step_faults(played, none, [*good[:3], {0: (0.32, 0.3)}], {(3, 0): 0.32}, range(1)) == [(3, 0, "back with a step")]
    assert S.came_back(played, none) == [(0, 2, 3)]
    assert S.came_back(played, [*none[:3], {0}]) == []
