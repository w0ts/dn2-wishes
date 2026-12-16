"""gate_parallel.py's time-limit kill stops the step's container too (2026-12-14, the 1.1.0 batch gate on the sandbox).

A step that runs past its limit was killed by its process group alone (os.killpg). With --wrap through
scripts/sandbox_bench.sh the step runs in a docker container that dockerd owns: the docker client died, the container
did not, and kept a CPU each for hours (gf-b110-flexlag, -flexlag0, -flexrestart, -sharc_clipinner, measured; rel110
the same). --container names the step's container (`{step}`: the step's id as its folder and log are named), and the
kill stops it as well.
"""

from __future__ import annotations

import importlib.util
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _gp():
    spec = importlib.util.spec_from_file_location("gate_parallel", ROOT / "scripts/gate_parallel.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    return mod


def test_safe_name_is_the_wrappers():
    """the step's id as its copy, its log and the bench wrapper's container are named (gfwrap: tr -c 'A-Za-z0-9_-' _)"""
    gp = _gp()
    assert gp.safe_name("sharc:clipinner") == "sharc_clipinner"
    assert gp.safe_name("sharc:link+rec+mainrec") == "sharc_link_rec_mainrec"
    assert gp.safe_name("flexlag0") == "flexlag0"
    assert gp.container_name("gf-b110-{step}", "sharc:clipinner") == "gf-b110-sharc_clipinner"
    assert gp.container_name("", "flexlag") is None


def test_the_kill_stops_the_process_group_and_the_container(tmp_path):
    gp = _gp()
    calls = tmp_path / "docker.calls"
    fake = tmp_path / "docker"
    fake.write_text(f"#!/bin/sh\necho \"$@\" >> {calls}\n")
    fake.chmod(0o755)
    proc = subprocess.Popen(["sh", "-c", "sleep 60 & sleep 60; wait"], start_new_session=True)
    try:
        said = gp.stop_step(proc, "gf-test-flexlag", docker=str(fake))
        assert proc.wait(timeout=10) != 0                        # the group killed
        assert calls.read_text().split() == ["stop", "-t", "10", "gf-test-flexlag"]
        assert "gf-test-flexlag" in said
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, 9)


def test_no_container_named_no_docker(tmp_path):
    gp = _gp()
    proc = subprocess.Popen(["sleep", "60"], start_new_session=True)
    said = gp.stop_step(proc, None, docker=str(tmp_path / "absent-docker"))
    deadline = time.time() + 10
    while proc.poll() is None and time.time() < deadline:
        time.sleep(0.05)
    assert proc.poll() is not None and "container" not in said


def test_a_failing_stop_is_said(tmp_path):
    """docker missing or refusing: the kill still happened, and the report says the container may still run"""
    gp = _gp()
    proc = subprocess.Popen(["sleep", "60"], start_new_session=True)
    said = gp.stop_step(proc, "gf-test-x", docker=str(tmp_path / "absent-docker"))
    proc.wait(timeout=10)
    assert "gf-test-x" in said and "NOT stopped" in said
