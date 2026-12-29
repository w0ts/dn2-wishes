"""dnfw.switches: what a tree's generated code was made with, and that everything made from it follows"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

from dnfw import switches

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", sorted(switches.RECORDS))
def test_the_variable_wins_and_the_record_stands_without_it(monkeypatch, tmp_path, name):
    key = switches.RECORDS[name][1]
    record = tmp_path / "code.json"
    monkeypatch.setattr(switches, "RECORDS", {name: (record, key)})
    monkeypatch.delenv(name, raising=False)
    assert not switches.on(name)
    for made in (False, True):
        record.write_text(json.dumps({key: made} if made else {}))
        for value, want in (("", made), ("0", False), ("1", True)):
            monkeypatch.setenv(name, value)
            assert switches.on(name) is want and switches.recorded(name) is made


def test_an_ordinary_build_has_every_switch_on():
    """on by default since 2026-12-25 (2.1): the committed tree says so, no variable needed"""
    assert {name: switches.recorded(name) for name in switches.RECORDS} == {"DN2_CHAIN": True, "DN2_PARK": True, "DN2_STEREO": True}


@pytest.mark.parametrize("chain, stereo, version, more", (("", "", (1, 1), ["wr_a2f_half", "vcright", "f2right", "percexp2", "f2l1", "poolctl", "vcl1", "wr_sm_dt2_back", "smpvoice", "smpsc", "smpdec", "smptab", "pretab", "stjob", "smpdir", "inslbuf"]), ("0", "0", (1, 0), []),
                                                          ("", "0", (1, 0), ["wr_a2f_half"]), ("0", "", (1, 0), [])))
def test_the_lamp_abi_is_what_the_tree_has(chain, stereo, version, more):
    """a base made without a switch lacks imports of lamp ABI 1.1, so it says 1.0 and refuses a lamp that needs them"""
    code = "import json; from dnfw.waverider import imports as I, lamp as L; print(json.dumps([L.abi(), I.NAMES[59:]]))"
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, "DN2_CHAIN": chain, "DN2_STEREO": stereo, "PYTHONPATH": str(ROOT / "src")})
    assert r.returncode == 0, r.stderr[-1500:]
    assert json.loads(r.stdout) == [list(version), more]


def test_the_graphics_place_and_the_gate_with_it():
    """the gate, the pages and the scripts take one address, whatever the switch (2026-12-27, ROOM211: the MD graphics in cold RAM
    below the C span, which ends at modulation's state, with or without stereo samples)"""
    code = ("import sys; sys.path[:0] = ['src', 'scripts']\nimport ship_gate as G\nfrom dnfw.waverider import pages as P\n"
            "import emu_kitcmd as K\nprint(hex(P.MDUI_LOAD), P.MDUI_LOAD in G.DATA_ONLY, len(G.DATA_ONLY), P.MDUI_LOAD + P.MDUI_ROOM <= K.C_LO, K.C_LO == P.C_LOAD, hex(K.C_HI))")
    for value, at in (("0", "0x46960000"), ("1", "0x46960000")):
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={**os.environ, "DN2_STEREO": value}, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1500:]
        assert r.stdout.split() == [at, "True", "2", "True", "True", "0x46af8000"]


def test_a_build_with_another_setting_than_the_code_is_refused(monkeypatch):
    from dnfw.mods import waverider as W
    monkeypatch.setenv("DN2_STEREO", "0" if switches.recorded("DN2_STEREO") else "1")
    with pytest.raises(W.ModError, match="DN2_STEREO disagree"):
        W._md_ui()
