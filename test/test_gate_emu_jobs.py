"""2026-12-27 (the gate-cut plan, D): ship_gate.py --jobs N runs the Wishes profile's emulator steps side by side. The
pieces: run_pool (the scheduler run_parts had: a worker count, a memory bound, longest first, a failure or STOP starts
nothing new), emu_units (steps that make the same new file run one after another) and trace_clashes (a file one step
wrote and a step of another group touched fails the run)."""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile
import threading
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import ship_gate as G                                           # noqa: E402


@pytest.fixture
def tmp_path():
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="emu_jobs_", dir=out))
    yield d
    shutil.rmtree(d, ignore_errors=True)


def pool(keys, jobs, mem_gb=0.0, secs=None, peaks=None, fail=(), stop=None):
    """run_pool over sleeping stand-ins -> (started, {key: (start, end)}, most running at once)"""
    spans, lock, now = {}, threading.Lock(), {"n": 0, "most": 0}

    def work(k):
        with lock:
            now["n"] += 1
            now["most"] = max(now["most"], now["n"])
        t = time.monotonic()
        time.sleep((secs or {}).get(k, 0.2))
        with lock:
            now["n"] -= 1
        spans[k] = (t, time.monotonic())
        return k in fail

    started = G.run_pool(list(keys), work, jobs, mem_gb, peak=lambda k: (peaks or {}).get(k, 1.0),
                         expect=lambda k: (secs or {}).get(k, 0.2), stop=stop)
    return started, spans, now["most"]


def test_at_most_jobs_at_once_longest_first():
    secs = {"a": 0.2, "b": 0.6, "c": 0.4, "d": 0.2}
    started, spans, most = pool("abcd", 2, secs=secs)
    assert started == set("abcd") and most == 2
    assert spans["b"][0] <= spans["c"][0] <= spans["a"][0]


def test_the_memory_bound_holds_the_peaks():
    _s, _sp, most = pool("abcd", 4, mem_gb=2.0, peaks={k: 1.0 for k in "abcd"})
    assert most == 2
    _s, _sp, most = pool("ab", 4, mem_gb=1.0, peaks={"a": 3.0, "b": 3.0})
    assert most == 1                                            # one always runs, even over the bound


def test_a_failure_starts_nothing_new():
    started, _sp, _m = pool("abc", 1, secs={"a": 0.3, "b": 0.2, "c": 0.1}, fail={"a"})
    assert started == {"a"}


def test_stop_starts_nothing_new():
    flag = {"stop": False}

    def stop():
        return flag["stop"]
    threading.Timer(0.1, lambda: flag.update(stop=True)).start()
    started, _sp, _m = pool("abcd", 1, secs={k: 0.3 for k in "abcd"}, stop=stop)
    assert started == {"a"}


def test_steps_that_make_the_same_new_file_are_one_group(tmp_path):
    work = tmp_path
    (work / "build").mkdir()
    there = work / "build" / "section_3_MAIN_OS.bin"
    there.write_bytes(b"x")
    steps = [("a", [["py", "x.py", there, work / "a.json"], [("ENV", "1")]]),
             ("b", [["py", "y.py", there, "--work", work / "shared"]]),
             ("c", [["py", "z.py", there, work / "c.json"]]),
             ("d", [["py", "w.py", "--json", str(work / "shared" / "d.json")]])]
    assert G.emu_units(steps, work) == [["a"], ["b", "d"], ["c"]]


def trace(tdir: pathlib.Path, items) -> None:
    tdir.mkdir(parents=True, exist_ok=True)
    (tdir / "trace-1.jsonl").write_text("".join(json.dumps(x) + "\n" for x in items))


def test_a_file_written_by_one_and_touched_by_another_group_is_a_clash(tmp_path):
    logs, scratch = str(tmp_path / "logs"), str(tmp_path / "gs-")
    trace(tmp_path / "ta", [["w", "/x/out.json"], ["r", "/x/in.bin"], ["w", logs + "/a.log"], ["w", scratch + "1/t"]])
    trace(tmp_path / "tb", [["r", "/x/out.json"], ["r", "/x/in.bin"], ["w", logs + "/b.log"], ["w", scratch + "2/t"]])
    trace(tmp_path / "tc", [["mv", ["/x/c.tmp", "/x/in.bin"]]])
    touched = {s: G.trace_touches(tmp_path / f"t{s}", [logs], scratch) for s in "abc"}
    assert touched["a"] == ({"/x/out.json"}, {"/x/in.bin"})
    clash = G.trace_clashes([["a"], ["b"], ["c"]], touched)
    assert ("a", "b", "/x/out.json") in clash and ("a", "c", "/x/in.bin") in clash
    assert G.trace_clashes([["a", "b"]], {"a": touched["a"], "b": touched["b"]}) == []   # one group: in order
    assert G.trace_clashes([["a"], ["b"]], {"a": ({"/p"}, set()), "b": (set(), {"/q"})}) == []
