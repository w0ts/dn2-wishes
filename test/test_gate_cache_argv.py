"""2026-12-15: a step's --out file is what it writes, never one of its inputs (scripts/gate_cache.py argv_inputs).

The 1.1.0 full gate counted each SHARC part's out/memmap/part_X.json as an input: the passes made in gate_parallel's
copies of the tree (where that file did not exist yet) never matched in the merged tree, and 46 passed parts ran
again one after another. The negative control: a script named on the same command line still counts."""

from __future__ import annotations

import hashlib
import importlib.util
import pathlib
import shutil
import tempfile

import pytest


def _load_gate_cache():
    """scripts/gate_cache.py by its path (scripts/ is not a package)"""
    path = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "gate_cache.py"
    spec = importlib.util.spec_from_file_location("gate_cache", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GC = _load_gate_cache()


@pytest.fixture
def tree():
    root = pathlib.Path(tempfile.mkdtemp(prefix="gc_argv_"))
    (root / "scripts").mkdir()
    (root / "out" / "memmap").mkdir(parents=True)
    (root / "work").mkdir()
    (root / "scripts" / "step.py").write_text("print('step')\n")
    (root / "out" / "memmap" / "part_x.json").write_text("{}\n")
    yield root.resolve()
    shutil.rmtree(root)


def _cmd(root: pathlib.Path) -> list[str]:
    return ["python", "scripts/step.py", "--out", str(root / "out" / "memmap" / "part_x.json"), "--tag", "x"]


def test_the_out_file_is_not_an_input(tree):
    got = GC.argv_inputs([_cmd(tree)], tree, tree / "work")
    assert str(tree / "out" / "memmap" / "part_x.json") not in got


def test_the_script_is_still_an_input(tree):
    got = GC.argv_inputs([_cmd(tree)], tree, tree / "work")
    want = "f:" + hashlib.sha256((tree / "scripts" / "step.py").read_bytes()).hexdigest()
    assert got == {str(tree / "scripts" / "step.py"): want}


def test_same_inputs_whether_the_out_file_exists_or_not(tree):
    with_file = GC.argv_inputs([_cmd(tree)], tree, tree / "work")
    (tree / "out" / "memmap" / "part_x.json").unlink()
    assert GC.argv_inputs([_cmd(tree)], tree, tree / "work") == with_file


def test_a_json_read_by_another_option_still_counts(tree):
    (tree / "cfg.json").write_text("{}\n")
    got = GC.argv_inputs([["python", "scripts/step.py", "--config", str(tree / "cfg.json")]], tree, tree / "work")
    assert str(tree / "cfg.json") in got
