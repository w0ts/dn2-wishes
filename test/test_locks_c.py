"""The sound locks' machines (csrc/sampler/locks.c, docs/design/dsp-load/dsp-room-2026-12-17.md 11) on the host:
test/locks_host.c holds its sliced look against a whole look at both patterns."""

from __future__ import annotations

import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    assert cc, "no host C compiler"
    out = tmp_path_factory.mktemp("locks") / "locks_host"
    r = subprocess.run([cc, "-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(ROOT / "test" / "locks_host.c"),
                        "-o", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return out


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_sliced_look_is_the_whole_look(exe, seed):
    r = subprocess.run([str(exe), str(seed), "20000"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and " fails 0" in r.stdout, r.stdout[-3000:] + r.stderr[-1000:]
