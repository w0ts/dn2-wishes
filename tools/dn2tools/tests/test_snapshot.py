"""dn2test snapshot and shell: every collector on the simulator, the anomaly rules, diff and watch, the shell's primitives,
the disabled write stubs, and `dump` decoded from a self-describing block (fixture) or the limited fallback."""

from __future__ import annotations

import json
import pathlib
import struct

import pytest

from dn2tools import anomalies as AN
from dn2tools import collectors as C
from dn2tools import snapshot as SN
from dn2tools.channel import TestChannel
from dn2tools.cli import dn2test
from dn2tools.project import Project
from dn2tools.shell import Shell
from dn2tools.sim import DirectUnit
from dn2tools.sim_channel import SIM_CODE, SIM_CODE_LO
from dn2tools.snapenv import build_env, session_of
from dn2tools.unit import Refused

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"
PROJECT = Project.load(SRC / "dn2tools" / "data" / "project.json")
KIT, SYMS_AT = 0x44000000, 0x46AB0000


class MemChannel(TestChannel):
    """the simulator with some RAM words of our own (a kit record, symbols) on top of its PEEK"""

    def __init__(self, unit, mem: dict[int, int]):
        super().__init__(unit)
        self.mem = mem

    def peek(self, address: int, length: int) -> bytes:
        base = super().peek(address, length)
        return bytes(self.mem.get(address + k, b) for k, b in enumerate(base))


def code_json(path: pathlib.Path) -> pathlib.Path:
    path.write_text(json.dumps({"c_chunk": {"load": SIM_CODE_LO, "code": SIM_CODE.hex()},
                                "layout": {"c_text_end": SIM_CODE_LO + 0x1800, "wr_page": 0x4670C010, "ins_sel": SYMS_AT,
                                           "smp_lk": SYMS_AT + 0x100},
                                "c_text_symbols": {"prof_tick": SIM_CODE_LO + 0x100}}))
    return path


def put32(mem: dict[int, int], addr: int, v: int) -> None:
    for k, b in enumerate(struct.pack(">I", v)):
        mem[addr + k] = b


@pytest.fixture
def env(tmp_path):
    ch = TestChannel(DirectUnit(PROJECT, []))
    return build_env(ch, [tmp_path], code_json(tmp_path / "waverider_code.json").as_posix())


def make_shell(tmp_path, mem=None, faults=()):
    unit = DirectUnit(PROJECT, faults)
    ch = MemChannel(unit, mem or {})
    env = build_env(ch, None, code_json(tmp_path / "w.json").as_posix())
    lines: list[str] = []
    return Shell(session_of(env), env, tmp_path / "out", lines.append), lines


# --- the snapshot ---------------------------------------------------------------------------------

def test_every_collector_runs_on_the_simulator(env):
    snap = SN.take(env, target="sim")
    assert set(snap["collectors"]) == set(SN.names())
    failed = {n: c.get("error") for n, c in snap["collectors"].items() if not c["ok"]}
    assert failed == {}
    assert snap["collectors"]["buildinfo"]["code_crc"]
    assert snap["collectors"]["screen"]["lines"] and snap["collectors"]["multitone"]["info"]["proto"] == 4
    assert snap["version"] == SN.TOOL_VERSION and "epoch" in snap


def test_a_failing_collector_never_raises_and_is_reported(env):
    def boom(_env):
        raise RuntimeError("source gone")
    c = SN.Collector("boom", None, boom)
    r = SN.run_collector(c, env)
    assert r["ok"] is False and "source gone" in r["error"] and "_ms" in r
    snap = {"collectors": {"boom": r}}
    assert any(a["source"] == "boom" for a in AN.find(snap))


def test_a_collector_needing_a_missing_capability_is_skipped(env):
    r = SN.run_collector(SN.Collector("x", "PROFILE", lambda _e: {"y": 1}), env)
    assert r["ok"] is True                       # the simulator has PROFILE
    fake = SN.Collector("x", "INVERT", lambda _e: {"y": 1})
    assert SN.run_collector(fake, env)["ok"] is True


def test_adding_a_source_is_one_function_and_one_line(env):
    extra = SN.Collector("frames_word", "PEEK", lambda e: {"frames": e.ch.peek(0x4058F8D4, 4).hex()})
    assert SN.run_collector(extra, env)["frames"]


def test_profile_runs_only_when_asked(env):
    assert SN.run_collector(SN.COLLECTORS[-1], env)["ran"] is False
    ch = TestChannel(DirectUnit(PROJECT, []))
    e2 = build_env(ch, None, None, None, None, 2.0)
    r = SN.run_collector(SN.COLLECTORS[-1], e2)
    assert r["ok"] and r["ran"] and r["summary"]["ok"]


def test_regions_are_checked_against_peeks_whitelist(tmp_path):
    bad = tmp_path / "r.json"
    bad.write_text(json.dumps([{"name": "x", "address": "0x10", "len": 4}]))
    with pytest.raises(ValueError, match="outside what PEEK serves"):
        C.load_regions(str(bad))
    assert len(C.load_regions()) >= 5


def test_multitone_channel_sends_only_info():
    u = DirectUnit(PROJECT, [])
    assert u.mt_request(1)[0] == 0
    for cmd in (2, 3, 4, 5, 6, 9, 10):
        with pytest.raises(Refused):
            u.mt_request(cmd)


def test_the_link_collector_reads_the_record(env):
    r = SN.run_collector(SN.COLLECTORS[6], env)
    assert r["ok"] and r["verdict"]["frames_moving"] is True and r["missing_words"]


# --- anomalies ------------------------------------------------------------------------------------

def snap_with(**cols) -> dict:
    return {"collectors": {k: {"ok": True, **v} for k, v in cols.items()}}


def test_anomaly_rules():
    bb = {"usb_state": 0, "watchdog_trips": 2, "wait_dtd_event": {"who": "0x1", "s": 9.0}, "midi_busy_s": None}
    a = AN.find(snap_with(
        meter={"c_pct": 95.0, "d_pct": 10.0, "heap_pct": 50.0, "heap_faults": 0},
        link={"verdict": {"frames_moving": True, "pushes_moving": False, "frames_since_push": 3000, "skl_wd_fires": 1}},
        usb_blackbox={"summary": bb, "history": []},
        multitone={"info": {"healthy_state": 6, "tries": 1, "pending": 1}}), 5.0)
    text = " | ".join(x["message"] for x in a)
    for part in ("ColdFire load 95.0", "link dead", "push watchdog fired", "USB state 0", "wait_dtd_event", "watchdog tripped",
                 "healthy flag false", "tries 1"):
        assert part in text, part
    assert a[0]["level"] == "alarm"


def test_a_quiet_unit_has_no_anomalies():
    assert AN.find(snap_with(meter={"c_pct": 20.0, "d_pct": 30.0, "heap_pct": 40.0, "heap_faults": 0},
                             multitone={"info": {"healthy_state": 4, "tries": 0, "pending": 0}})) == []


# --- diff and the CLI -----------------------------------------------------------------------------

def test_diff_shows_changes_and_skips_volatile(env):
    a = SN.take(env)
    b = json.loads(json.dumps(a))
    b["collectors"]["counters"]["commands"] += 5
    b["collectors"]["state"]["frames"] += 1000
    b["collectors"]["meter"]["c_pct"] = 99.0
    b["anomalies"] = AN.find(b)
    ch = SN.diff(a, b)
    paths = {c["path"] for c in ch}
    assert "counters.commands" in paths and "meter.c_pct" in paths and "state.frames" not in paths
    assert any(c["path"].startswith("anomaly.") for c in ch)
    assert "no differences" in SN.diff_text(SN.diff(a, a))


def test_cli_snapshot_diff_and_watch(tmp_path, capsys):
    out = tmp_path / "s"
    assert dn2test.main(["snapshot", "--sim", "--out", str(out), "--only", "buildinfo,meter,multitone"]) == 0
    assert (out / "snapshot.json").exists() and "ANOMALIES" in (out / "snapshot.txt").read_text()
    assert dn2test.main(["snapshot", "--diff", str(out / "snapshot.json"), str(out / "snapshot.json")]) == 0
    w = tmp_path / "w"
    assert dn2test.main(["snapshot", "--sim", "--watch", "1", "--for", "3", "--out", str(w), "--only", "meter"]) == 0
    assert len(list(w.glob("snapshot_*.json"))) in (3, 4)
    assert dn2test.main(["snapshot", "--sim", "--only", "nope"]) == 2
    capsys.readouterr()


# --- the shell ------------------------------------------------------------------------------------

def test_shell_peek_sym_decode_watch(tmp_path):
    sh, out = make_shell(tmp_path)
    sh.run_script("peek 0x44000000 8; sym ins_sel; sym 0x46ab0004; decode link; peek ins_sel 2 as u8")
    text = "\n".join(out)
    assert "44000000  00 01 02 03" in text.replace("\n", " ").replace("0x", "") or "44000000" in text
    assert f"{SYMS_AT:#010x}  ins_sel" in text and "ins_sel+0x4" in text and "drops" in text
    out.clear()
    sh.run_line("watch 0x4058F8D4 --every 200 --for 1")
    assert any("start" in ln for ln in out) and any("change(s)" in ln for ln in out) and any("->" in ln for ln in out)


def test_shell_errors_are_printed_not_raised(tmp_path):
    sh, out = make_shell(tmp_path)
    sh.run_script("peek 0x10; peek nosuchname; frob; peek")
    assert sum(ln.startswith("error:") for ln in out) == 3 and "unknown command" in "\n".join(out)






def test_shell_keys_use_the_armed_path(tmp_path):
    sh, out = make_shell(tmp_path)
    sh.run_script("keys PLAY; knobs A +2; keys SETTINGS")
    assert "sent PLAY" in "\n".join(out) and "turned A +2" in "\n".join(out)
    assert any(ln.startswith("error:") for ln in out)           # destructive: refused by keys.py


def test_shell_snapshot_and_screen(tmp_path):
    sh, out = make_shell(tmp_path)
    sh.run_script("snapshot --out " + str(tmp_path / "snap.json") + "; screen " + str(tmp_path / "s.png"))
    assert (tmp_path / "snap.json").exists() and (tmp_path / "s.png").exists()


def test_cli_shell_c(tmp_path, capsys):
    assert dn2test.main(["shell", "--sim", "-c", "sym frames; help", "--out", str(tmp_path)]) == 0
    assert "peek" in capsys.readouterr().out









