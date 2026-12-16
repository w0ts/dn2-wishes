"""2026-12-13: scripts/gate_overbridge.py's copy of the image for objdump goes in a temporary folder of its own,
never in the tree. It was written beside --json or in the working directory; ship_gate's overbridge_control runs it
without --json from the tree's root, and ob_stock.bin there changed the root's listing, an input of the coupled
steps (their passes were not reused in the 1.1.0 release gate)."""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import gate_overbridge as GO                                     # noqa: E402

OBJDUMP = "   40000000:\t4e71 \tnop\n   40000002:\t4e75 \trts\n"


def _fake_objdump(seen: list):
    def run(cmd, **_kw):
        f = pathlib.Path(cmd[-1])
        seen.append((f, f.read_bytes()))
        return subprocess.CompletedProcess(cmd, 0, OBJDUMP, "")
    return run


def test_disassemble_writes_nothing_where_it_runs(tmp_path, monkeypatch):
    seen: list = []
    monkeypatch.setattr(GO.subprocess, "run", _fake_objdump(seen))
    monkeypatch.chdir(tmp_path)
    code = GO.disassemble(b"\x4e\x71\x4e\x75")
    assert code == {0x40000000: (2, "nop", ""), 0x40000002: (2, "rts", "")}
    (f, data), = seen
    assert data == b"\x4e\x71\x4e\x75"                  # objdump read the image
    assert not f.exists()                               # and its copy is gone
    assert not f.resolve().is_relative_to(tmp_path.resolve())
    assert not f.resolve().is_relative_to(GO.HERE.parent.resolve())
    assert os.listdir(tmp_path) == []


def test_the_step_with_and_without_json_leaves_no_copy(tmp_path, monkeypatch):
    """main as ship_gate runs it: the step with --json (the work folder), the control without (the cwd)"""
    seen: list = []
    monkeypatch.setattr(GO.subprocess, "run", _fake_objdump(seen))
    monkeypatch.setattr(GO, "_coldfire", lambda: types.SimpleNamespace(declared_sites=list, OBRING_SITES=()))
    stock, build, js = tmp_path / "stock.bin", tmp_path / "build.bin", tmp_path / "work" / "ob.json"
    js.parent.mkdir()
    stock.write_bytes(b"\x4e\x71" * 8)
    build.write_bytes(b"\x4e\x71" * 8)
    run_dir = tmp_path / "cwd"
    run_dir.mkdir()
    monkeypatch.chdir(run_dir)
    for extra in (["--json", str(js)], ["--control", "0x40000000"]):
        monkeypatch.setattr(sys, "argv", ["gate_overbridge.py", str(stock), str(build), *extra])
        GO.main()
    assert len(seen) == 2
    assert os.listdir(run_dir) == [] and os.listdir(js.parent) == ["ob.json"]
