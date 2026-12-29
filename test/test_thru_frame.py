# SPDX-License-Identifier: AGPL-3.0-or-later
"""(2.2) THRU's ColdFire module (csrc/thru/th_frame.c) on the host: test/thru_frame_host.c, built with the header
dnfw.thru.lamp writes for the host, holds MIX's cut of the source, the layering both ways, the refusals and one voice."""
from __future__ import annotations

import pathlib
import shutil
import subprocess

import pytest

from dnfw.thru import lamp as TL

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    assert cc, "no host C compiler"
    work = tmp_path_factory.mktemp("thru")
    (work / "th_frame_gen.h").write_text(TL.cf_header(host=True), encoding="utf-8")
    out = work / "thru_frame_host"
    r = subprocess.run([cc, "-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I", str(work), "-I",
                        str(ROOT / "csrc" / "thru"), str(ROOT / "test" / "thru_frame_host.c"), "-o", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return out


def test_the_module_on_frames(exe):
    r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and " fails 0" in r.stdout, r.stdout[-3000:] + r.stderr[-1000:]
