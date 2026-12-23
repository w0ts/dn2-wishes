"""gate_parallel.py: what our running steps may still grow to, and when the DSP memory map is checked (2026-12-19).

With --wrap through scripts/sandbox_bench.sh a step's processes belong to dockerd, not to our child, so its resident
memory read 0.0 GB for every step (measured, 1.1.1's results.tsv): its whole expected peak was subtracted from the
memory available, which it had already lowered. And the DSP memory map ran at the end of the full run only: 1.1.1's
clearing failed there, hours after the SHARC parts' records were complete.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GB = 1 << 30


@pytest.fixture(scope="module")
def gp() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location("gate_parallel_room", ROOT / "scripts/gate_parallel.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    return mod


def _job(gp, mem_gb: float, now_gb: float = 0.0, step: str = "x", rc: int | None = None):
    job = gp.Job({"id": step, "mem_gb": mem_gb})
    job.now, job.rc = int(now_gb * GB), rc
    return job


def test_a_step_at_its_peak_is_not_counted_twice(gp):
    assert gp.still_to_grow([_job(gp, 8.0, 8.0)]) == 0
    assert gp.still_to_grow([_job(gp, 8.0, 9.5)]) == 0                            # past it: nothing given back
    assert gp.still_to_grow([_job(gp, 8.0, 3.0), _job(gp, 4.0, 0.0)]) == 9 * GB
    assert gp.still_to_grow([]) == 0


def _docker(tmp_path: pathlib.Path, body: str) -> str:
    fake = tmp_path / "docker"
    fake.write_text(f"#!/bin/sh\n{body}\n")
    fake.chmod(0o755)
    return str(fake)


def test_the_containers_first_process(gp, tmp_path):
    calls = tmp_path / "calls"
    d = _docker(tmp_path, f'echo "$@" >> {calls}; echo 4711')
    assert gp.container_pid("gf-r-flex", docker=d) == 4711
    assert calls.read_text().strip() == "inspect -f {{.State.Pid}} gf-r-flex"


@pytest.mark.parametrize("body", ["echo 0", "exit 1", "echo nonsense"])
def test_a_container_not_there_yet_has_none(gp, tmp_path, body):
    """0: created, not started; a failure: not created yet. Asked again on the next round"""
    assert gp.container_pid("gf-r-flex", docker=_docker(tmp_path, body)) is None


def test_no_docker_no_container(gp, tmp_path):
    assert gp.container_pid("gf-r-flex", docker=str(tmp_path / "absent")) is None
    assert gp.container_pid(None) is None


def test_a_steps_memory_is_its_clients_and_its_containers(gp):
    kids, rss = {10: [11], 500: [501]}, {10: 1, 11: 2, 500: 30, 501: 400, 900: 5000}
    job = _job(gp, 1.0)
    job.proc = types.SimpleNamespace(pid=10)
    assert gp.job_rss(job, kids, rss) == 3
    job.container_pid = 500
    assert gp.job_rss(job, kids, rss) == 433


def test_the_memory_map_is_checked_when_the_last_sharc_part_passed(gp):
    steps = [{"id": i} for i in ("sharc:a", "sharc:b", "flex")]
    a, b = _job(gp, 1, step="sharc:a", rc=0), _job(gp, 1, step="sharc:b", rc=3)
    assert not gp.memmap_due(steps, [a])
    assert gp.memmap_due(steps, [a, b])                                          # flex may still run
    assert not gp.memmap_due(steps, [a, _job(gp, 1, step="sharc:b", rc=1)])      # a part failed: its record may be missing
    assert not gp.memmap_due([{"id": "flex"}], [])                               # no part in this run
