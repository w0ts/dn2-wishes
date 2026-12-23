"""(the DN2 round of 2026-12-14, finding C) The DN2 round's readouts run on a Mac with no MD ROM: tools/dn2lou.py state and
tools/dn2lamps.py status, each in a fresh interpreter with MD_OS_BIN pointing at nothing, a fake DSP peek and a fake link.
Neither may import dnfw.md.core (its tables are checked against the ROM at import) nor dnfw.waverider.dsp."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

DRIVER = r"""
import importlib, json, struct, sys, types
root = sys.argv[1]
sys.path[:0] = [root + "/tools", root + "/src", root + "/tools/dn2tools/src"]


class FakeDsp:
    def words(self, a, n):
        return [0] * n


class FakeLink:
    def call(self, cmd, rq):
        if cmd != 84:
            raise RuntimeError("not asked here")
        if rq[0] == 0:                       # op 0: key, ABI, one lamp, one unit, the library's bytes, format 2
            return struct.pack("<IIBBI", 0x1234, 0, 1, 1, 2048) + bytes([2, 1]) + struct.pack("<I", 0x00010004)
        if rq[0] == 1:                       # op 1: lamp 0, in, one genie in
            r = bytearray(48)
            struct.pack_into("<HBBB", r, 0, 7, 0, 1, 1)
            r[24:26] = b"MD"
            return bytes(r)
        if rq[0] == 3:                       # op 3: TRX-SD, a machine on 58, LIVE
            return bytes([1, 1, 0, 1]) + bytes([0, 2, 0, 0, 2, 58]) + b"TRX-SD".ljust(12, b"\0")
        raise RuntimeError("op")


probe = types.ModuleType("dn2storeprobe")
probe.Dsp = FakeDsp
sys.modules["dn2storeprobe"] = probe
diag = types.ModuleType("dn2diag")
diag.diag = lambda link: {"skipped": 0, "load": 0, "load_peak": 0, "wipes": 0}
sys.modules["dn2diag"] = diag
lamps = importlib.import_module("dn2lamps")
lamps.open_link = lambda name: (FakeLink(), lambda: None)
lamps.status(FakeLink())
rc = importlib.import_module("dn2lou").main(["state"])
bad = sorted(m for m in sys.modules if m in ("dnfw.md.core", "dnfw.waverider.dsp", "dnfw.mnm.core"))
print("RESULT " + json.dumps({"rc": rc, "bad": bad}))
"""


def test_the_round_readouts_need_no_md_rom(tmp_path):
    drv = tmp_path / "drv.py"
    drv.write_text(DRIVER)
    env = {**os.environ, "MD_OS_BIN": str(tmp_path / "no-md-rom.bin"), "PYTHONPATH": str(ROOT / "src")}
    r = subprocess.run([sys.executable, "-I", str(drv), str(ROOT)], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    res = json.loads(r.stdout.split("RESULT ")[-1])
    assert res == {"rc": 0, "bad": []}
    assert "machine type  58  TRX-SD" in r.stdout and "LIVE" in r.stdout          # op 3's line, as the round reads it
    assert "no MD ROM" in r.stdout and "frame guard: LIMIT" in r.stdout
