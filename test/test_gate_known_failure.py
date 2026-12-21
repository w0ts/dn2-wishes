"""2026-12-19 (gate speed): a feature step's known failure is reported again from its record while nothing it read has
changed (ship_gate.cached, FAILED_AS). The 1.1.1 gate ran flexlag's known failure twice, 2.9 hours each. Never a pass,
never a blocking failure, and it runs again as soon as one input differs."""

from __future__ import annotations

import ast
import json
import pathlib
import shutil
import sys
import tempfile
import textwrap
import threading

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gate_cache as GC                                         # noqa: E402

SRC = (ROOT / "scripts" / "ship_gate.py").read_text(encoding="utf-8")
WILD = "a read below 0x40000000 by our code"


def _source(name: str) -> str:
    """the source of the function NAME (cached is main's own)"""
    node = next(n for n in ast.walk(ast.parse(SRC)) if isinstance(n, ast.FunctionDef) and n.name == name)
    return textwrap.dedent("\n".join(SRC.splitlines()[node.lineno - 1:node.end_lineno]))


@pytest.fixture
def step():
    """run(body's answer, feature) -> (ok, detail, whether the step ran), on a tree of its own with one input file"""
    out = ROOT / "out"
    out.mkdir(exist_ok=True)                    # (not under /tmp/pytest-*: gate_cache.SKIP leaves that out)
    top = pathlib.Path(tempfile.mkdtemp(prefix="gc_known_", dir=out))
    read, work = top / "tree" / "read.txt", top / "work"
    (work / "logs").mkdir(parents=True)
    read.parent.mkdir()
    read.write_text("one")
    ns = {"gate_cache": GC, "ROOT": top / "tree", "work": work, "logs": work / "logs", "sha": "0" * 64, "reused": {}, "LOWTRAP": {},
          "SCRATCH": {}, "threading": threading, "shutil": shutil, "setup_mods": set(), "repo_modules": set, "own_inputs": lambda own: {},
          "FAILED_AS": next(ast.literal_eval(n.value) for n in ast.parse(SRC).body if isinstance(n, ast.Assign)
                            and getattr(n.targets[0], "id", "") == "FAILED_AS")}
    exec(_source("feature_only") + "\n\n" + _source("cached"), ns)      # noqa: S102 -- the gate's own two functions

    def run(answer, feature=True, wild=None):
        ran = []

        def body(tdir):
            ran.append(1)
            tdir.mkdir(parents=True, exist_ok=True)
            (tdir / "trace-1.jsonl").write_text(json.dumps(["r", str(read)]) + "\n")
            if wild:
                ns["LOWTRAP"][threading.get_ident()] = [wild]
            return answer
        ok, detail = ns["cached"]("a step", [["python", "x"]], body, feature=feature)
        return ok, detail, bool(ran)
    run.read = read
    yield run
    shutil.rmtree(top, ignore_errors=True)


def test_the_same_failure_is_not_run_again(step):
    assert step((False, "late by 5 ms")) == (False, "late by 5 ms", True)
    ok, detail, ran = step((True, "must not run"))
    assert not ok and not ran and detail.startswith("late by 5 ms") and "recorded failure" in detail


def test_it_runs_again_when_an_input_changes_and_a_pass_wins(step):
    step((False, "late"))
    step.read.write_text("two")
    assert step((True, "in time")) == (True, "in time", True)
    ok, detail, ran = step((False, "must not run"))
    assert ok and not ran and detail.startswith("in time")


def test_a_blocking_step_failure_is_never_kept(step):
    step((False, "broken"), feature=False)
    assert step((False, "broken"), feature=False)[2] and step((True, "good"), feature=True)[2]


@pytest.mark.parametrize("detail", ["CODEGUARD FAIL x", "LOWTRAP FAIL y", "the RAM guard: z"])
def test_a_brick_kind_failure_is_never_kept(step, detail):
    step((False, detail))
    assert step((True, "good"))[2]


def test_a_wild_read_in_a_feature_step_blocks_and_is_never_kept(step):
    ok, detail, _ = step((True, "good"), wild="0x10")
    ns: dict = {}
    exec(_source("feature_only"), ns)           # noqa: S102
    assert not ok and WILD in detail and not ns["feature_only"](detail)
    assert step((True, "good"))[2]
