"""2026-11-25 (gate speed): a step's independent harness runs side by side (scripts/ship_gate.py run_parts, the
safeboot step's parts). The step's verdict needs every part's PASS; one after another (jobs 1) or side by side, under
a worker count and a memory bound; a failed part starts no new one; a wild read seen in a part is the step's; every
part traced into the step's trace folder."""

from __future__ import annotations

import pathlib
import re
import shutil
import sys
import tempfile
import threading

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import ship_gate as G                                           # noqa: E402


@pytest.fixture
def tmp_path():
    """a folder outside /tmp/pytest-* (as test_gate_cache_scratch.py)"""
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="run_parts_", dir=out))
    yield d
    shutil.rmtree(d, ignore_errors=True)


def part(tmp: pathlib.Path, name: str, secs: float = 0.3, verdict: str = "PASS: 0 failure(s)", rc: int = 0,
         extra: str = ""):
    """a stand-in harness: logs when it ran (start, end) into TMP/NAME.t, prints EXTRA and VERDICT, exits RC"""
    code = (f"import time,sys; t=time.time(); time.sleep({secs}); print({extra!r}); print({verdict!r}); "
            f"open({str(tmp / (name + '.t'))!r}, 'w').write(f'{{t}} {{time.time()}}'); sys.exit({rc})")
    return (name, [sys.executable, "-c", code], None)


def spans(tmp: pathlib.Path, names):
    return {n: tuple(map(float, (tmp / f"{n}.t").read_text().split())) for n in names if (tmp / f"{n}.t").exists()}


def most_at_once(sp) -> int:
    ev = sorted([(s, 1) for s, _ in sp.values()] + [(e, -1) for _, e in sp.values()])
    n = best = 0
    for _, d in ev:
        n += d
        best = max(best, n)
    return best


def test_serial_runs_in_order_and_stops_at_a_failure(tmp_path):
    parts = [part(tmp_path, "p1"), part(tmp_path, "p2", verdict="FAIL: 1 failure(s)", rc=1), part(tmp_path, "p3")]
    res = G.run_parts(parts, tmp_path, None, jobs=1)
    assert res[0][0] == 0 and G.last_line_pass(res[0][1])
    assert res[1][0] == 1 and not G.last_line_pass(res[1][1])
    assert res[2] is None and not (tmp_path / "p3.t").exists()
    sp = spans(tmp_path, ["p1", "p2"])
    assert sp["p1"][1] <= sp["p2"][0]


def test_parallel_all_pass_in_parts_order_under_the_worker_count(tmp_path):
    names = [f"p{k}" for k in range(6)]
    parts = [part(tmp_path, n, secs=0.6) for n in names]
    res = G.run_parts(parts, tmp_path, None, jobs=3)
    assert all(r is not None and r[0] == 0 and G.last_line_pass(r[1]) for r in res)
    assert [pathlib.Path(tmp_path / f"{n}.log").exists() for n in names] == [True] * 6
    sp = spans(tmp_path, names)
    assert len(sp) == 6 and 2 <= most_at_once(sp) <= 3


def test_parallel_memory_bound(tmp_path):
    names = [f"p{k}" for k in range(4)]
    parts = [part(tmp_path, n, secs=0.6) for n in names]
    times = {n: {"expect_s": 1, "mem_gb": 3.0} for n in names}
    G.run_parts(parts, tmp_path, None, jobs=4, mem_gb=6.5, times=times)
    assert most_at_once(spans(tmp_path, names)) == 2          # 3 + 3 fit in 6.5, a third does not


def test_parallel_one_part_always_runs_even_over_the_bound(tmp_path):
    parts = [part(tmp_path, "big")]
    res = G.run_parts(parts, tmp_path, None, jobs=2, mem_gb=1.0, times={"big": {"expect_s": 1, "mem_gb": 5.0}})
    assert res[0][0] == 0


def test_parallel_longest_first_and_no_new_start_after_a_failure(tmp_path):
    parts = [part(tmp_path, "short1", secs=0.2), part(tmp_path, "long", secs=0.2, verdict="FAIL: 2", rc=1),
             part(tmp_path, "short2", secs=0.8)]
    times = {"long": {"expect_s": 100}, "short1": {"expect_s": 1}, "short2": {"expect_s": 2}}
    res = G.run_parts(parts, tmp_path, None, jobs=1 + 1, mem_gb=0, times=times)
    assert res[1][0] == 1
    # long and short2 (the two longest) start first; short1 waits for a free worker, and long has failed by then
    assert res[0] is None and not (tmp_path / "short1.t").exists()


def test_a_wild_read_in_a_part_is_the_calling_threads(tmp_path):
    G.LOWTRAP.clear()
    parts = [part(tmp_path, "clean"), part(tmp_path, "wild", extra="LOWTRAP FAIL: a read at 0x00001234")]
    G.run_parts(parts, tmp_path, None, jobs=2)
    mine = G.LOWTRAP.pop(threading.get_ident(), [])
    assert any("wild" in t and "LOWTRAP FAIL" in t for t in mine)
    assert not G.LOWTRAP                                       # nothing left under the workers' threads


def test_every_part_is_traced_into_the_steps_folder(tmp_path):
    trace = tmp_path / "trace"
    parts = [part(tmp_path, "t1"), part(tmp_path, "t2")]
    res = G.run_parts(parts, tmp_path, trace, jobs=2)
    assert all(r[0] == 0 for r in res)
    assert len(list(trace.glob("trace-*.jsonl"))) >= 2           # one per process
    assert len(G.SCRATCH) >= 1 and len({G.SCRATCH[str(trace)]}) == 1
    shutil.rmtree(G.SCRATCH.pop(str(trace)), ignore_errors=True)


def test_safeboot_parts_are_emu_safeboots_parts():
    """the gate runs every part emu_safeboot.py has, each once, in its order"""
    src = (ROOT / "scripts/emu_safeboot.py").read_text()
    table = re.search(r'\{("a": part_a.*?)\}\[p\]', src, re.S).group(1)
    have = set(re.findall(r'"(\w+)": (?:part_\w+|lambda)', table))
    # every part once; s2 as its three cases s2a, s2b, s2c (part_s2's ONLY 0, 1, 2), never s2 itself as well
    assert have == set(G.SAFEBOOT_PARTS) | {"s2"} and len(set(G.SAFEBOOT_PARTS)) == len(G.SAFEBOOT_PARTS)
    assert "s2" not in G.SAFEBOOT_PARTS
    assert [int(k) for k in re.findall(r'"s2[abc]": lambda b, limit: part_s2\(b, limit, (\d)\)', table)] == [0, 1, 2]
    assert "cases if only is None else [cases[only]]" in src
    gate = (ROOT / "scripts/ship_gate.py").read_text()
    assert '"--parts", p] for p in SAFEBOOT_PARTS' in gate


def test_last_line_pass():
    assert G.last_line_pass("x\nPASS: 0 failure(s)\n")
    assert not G.last_line_pass("PASS\nFAIL: 1")
    assert not G.last_line_pass("")
