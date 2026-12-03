"""dn2test why-cpu: the symbol file is picked by the unit's CRC and never otherwise; the short answer from a
simulated profile run; the CLI end to end on the simulator."""

from __future__ import annotations

import json
import pathlib
import zlib

from dn2tools import profile as PR
from dn2tools import protocol as P
from dn2tools import symbols as S
from dn2tools import whycpu as W
from dn2tools.channel import TestChannel
from dn2tools.cli import dn2test
from dn2tools.project import Project
from dn2tools.sim import DirectUnit

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"
PROJECT = Project.load(SRC / "dn2tools" / "data" / "project.json")
CODE = bytes(range(256)) * 4


def code_json(path: pathlib.Path, code: bytes = CODE) -> pathlib.Path:
    path.write_text(json.dumps({"c_chunk": {"load": 0x46AC0000, "code": code.hex()},
                                "layout": {"c_text_end": 0x46AC1800, "wr_page": 0x4670C010},
                                "c_text_symbols": {"prof_tick": 0x46AC0100}}))
    return path


def ident(code: bytes = CODE) -> P.BuildId:
    return P.BuildId("0.76.1", 0x46AC0000, len(code), zlib.crc32(code) & 0xFFFFFFFF, True, 0, 0)


def test_the_code_json_is_picked_by_crc(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    good = code_json(tmp_path / "a" / "waverider_code.json")
    code_json(tmp_path / "b" / "waverider_code.json", bytes(reversed(CODE)))
    found, line = W.find_code_json(ident(), [tmp_path / "b", tmp_path / "a"])
    assert found == good and line.startswith("MATCH")


def test_a_mismatching_file_is_never_used(tmp_path):
    other = code_json(tmp_path / "waverider_code.json", bytes(reversed(CODE)))
    found, line = W.find_code_json(ident(), [other])
    assert found is None and "NO MATCH" in line and "named by chunk" in line


def test_no_identity_and_no_files_say_so(tmp_path):
    assert W.find_code_json(None, [tmp_path])[0] is None
    found, line = W.find_code_json(ident(), [tmp_path])
    assert found is None and "no waverider_code.json found" in line


def test_summary_of_a_simulated_run():
    ch = TestChannel(DirectUnit(PROJECT, []))
    r = PR.run(ch, 3.0, 997, "auto", "why-cpu", log=lambda *_a: None)
    res = PR.analyse(r, S.Symbols.build({k: v[0] for k, v in S.STOCK_NAMES.items()}))
    s = W.summary(res, ident(), 123, "MATCH: x")
    assert s["ok"] and s["samples"] == res["samples"]
    assert abs(s["busy_pct"] + s["idle_pct"] - 100.0) < 0.2
    assert s["meter_c_pct_before"] == 12.3 and s["code_crc"] == f"{ident().crc:08x}"
    assert len(s["top_functions"]) <= W.TOP
    assert s["build"] in W.verdict(s) or "busy" in W.verdict(s)
    assert "why-cpu:" in W.text(s)


def test_an_empty_run_is_reported_not_hidden():
    s = W.summary({"samples": 0}, None, None, "no symbols")
    assert not s["ok"] and "no samples" in W.text(s)


def test_cli_on_the_simulator(tmp_path, capsys):
    out = tmp_path / "out"
    rc = dn2test.main(["why-cpu", "--sim", "--seconds", "2", "--out", str(out), "--ours", str(tmp_path)])
    assert rc == 0
    s = json.loads((out / "why-cpu.json").read_text())
    assert s["ok"] and (out / "why-cpu.txt").exists() and (out / "why-cpu.raw.json").exists()
    assert "why-cpu:" in capsys.readouterr().out
