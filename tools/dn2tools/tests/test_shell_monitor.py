"""The shell's monitor commands, driven through the simulator's model of command 80 (sim_monitor.py): the write side with its
controls (a refused poke changes nothing), the DUMP read layer, the ring, the log, and the snapshot's monitor collectors."""

from __future__ import annotations

import json
import struct

import pytest
from test_framering import FakeUnit as RingMem
from test_framering import header_bytes, put_ring, slot_map

from dn2tools import framering as FR
from dn2tools import sim_monitor as SM
from dn2tools import snapshot as SN
from dn2tools.channel import TestChannel
from dn2tools.project import Project
from dn2tools.shell import Shell
from dn2tools.sim import DirectUnit
from dn2tools.snapenv import build_env, session_of
from test_snapshot import MemChannel, PROJECT, code_json

SCRATCH = SM.SCRATCH_LO
KITS = SM.KIT0


def shell(tmp_path, faults=(), mem=None):
    unit = DirectUnit(PROJECT, faults)
    ch = MemChannel(unit, mem or {})
    env = build_env(ch, None, code_json(tmp_path / "w.json").as_posix())
    out: list[str] = []
    return Shell(session_of(env), env, tmp_path / "out", out.append), out, ch


def _sub(tmp_path, name):
    d = tmp_path / name
    d.mkdir()
    return d


def mem_at(ch: TestChannel, addr: int, n: int = 4) -> bytes:
    return ch.peek_any(addr, n)


def text(out) -> str:
    return "\n".join(out)


def test_reads_work_without_arming(tmp_path):
    sh, out, _ = shell(tmp_path)
    sh.run_script("info; regions; peek_any 0x40000000 300; peek_many 0x40000000:4 0x80000000:4")
    t = text(out)
    assert "monitor proto 1" in t and "KITS" in t and "SAVED" in t and "40000000" in t and "80000000" in t


def test_poke_is_refused_unarmed_and_changes_nothing(tmp_path):
    sh, out, ch = shell(tmp_path)
    before = mem_at(ch, SCRATCH)
    sh.run_script(f"poke {SCRATCH:#x} 0x11223344; select SCRATCH")
    assert text(out).count("not armed with the destructive flag") == 2 and mem_at(ch, SCRATCH) == before
    assert ch.trace()[1] == [] or all(e.kind not in ("POKE", "SELECT") for e in ch.trace()[1])      # nothing was even sent


def test_armed_but_not_destructive_is_refused(tmp_path):
    sh, out, ch = shell(tmp_path)
    before = mem_at(ch, SCRATCH)
    sh.run_script(f"arm; poke {SCRATCH:#x} 1")
    assert "armed (keys only)" in text(out) and "arm destructive" in text(out) and mem_at(ch, SCRATCH) == before


def test_destructive_poke_needs_a_region_and_stays_inside_it(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_script("arm destructive")
    assert "DESTRUCTIVE MODE ON" in text(out)
    before = mem_at(ch, SCRATCH)
    out.clear()
    sh.run_line(f"poke {SCRATCH:#x} 0x11223344")                           # no region selected: refused here
    assert "needs a region" in text(out) and mem_at(ch, SCRATCH) == before
    out.clear()
    sh.run_script("select SCRATCH; poke " + f"{SCRATCH:#x} 0x11223344")
    assert "region SCRATCH selected" in text(out) and f"{SCRATCH:#010x} [SCRATCH]: " in text(out)
    assert mem_at(ch, SCRATCH) == bytes.fromhex("11223344") != before
    out.clear()
    outside = 0x40001000
    snap_before = mem_at(ch, outside)
    pokes = sum(e.kind == "POKE" for e in ch.trace(0)[1])
    sh.run_line(f"poke {outside:#x} 1")                                     # outside the region: refused before sending
    assert "outside the selected region SCRATCH" in text(out) and mem_at(ch, outside) == snap_before
    assert sum(e.kind == "POKE" for e in ch.trace(0)[1]) == pokes           # nothing was sent


def test_poke_widths_and_bytes_and_bad_values(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_script(f"arm destructive; select SCRATCH; poke {SCRATCH:#x} 0xAB u8; poke {SCRATCH + 2:#x} 0x1234 u16; poke {SCRATCH + 8:#x} bytes:0a0b0c")
    assert mem_at(ch, SCRATCH, 1) == b"\xAB" and mem_at(ch, SCRATCH + 2, 2) == b"\x12\x34" and mem_at(ch, SCRATCH + 8, 3) == b"\x0a\x0b\x0c"
    out.clear()
    sh.run_line(f"poke {SCRATCH:#x} 300 u8")
    assert "does not fit" in text(out) and mem_at(ch, SCRATCH, 1) == b"\xAB"


def test_a_saved_region_warns_about_the_next_save(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_script(f"arm destructive; select KITS; poke {KITS:#x} 5")
    t = text(out)
    assert t.count("WARNING: region KITS is SAVED data: the next SAVE may write what is poked here to the +Drive") == 2
    out.clear()
    sh.run_script(f"select SCRATCH; poke {SCRATCH:#x} 5")
    assert "SAVED" not in text(out)                                         # control: a plain region does not warn


def test_never_writable_is_refused_by_the_unit_and_changes_nothing(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_script("arm destructive; select SRAM")
    before = mem_at(ch, 0x8000FFFC)
    out.clear()
    sh.run_line("poke 0x80010000 1")                                        # one past the SRAM: outside the region
    assert out[0].startswith("error:") and mem_at(ch, 0x8000FFFC) == before
    sh.run_script("poke 0x8000FFFC 0x01020304")                             # control: the region's own last word works
    assert mem_at(ch, 0x8000FFFC) == bytes.fromhex("01020304")


def test_disarm_ends_the_selection(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_script(f"arm destructive; select SCRATCH; poke {SCRATCH:#x} 7; disarm")
    assert "destructive mode OFF" in text(out)
    out.clear()
    sh.run_line(f"poke {SCRATCH:#x} 9")
    assert out[0].startswith("error:") and mem_at(ch, SCRATCH) == bytes.fromhex("00000007")


def test_call_runs_a_stock_function_when_armed(tmp_path):
    sh, out, _ = shell(tmp_path)
    sh.run_line(f"call {SM.FUNCS_BASE + 0x10:#x} 3 4")
    assert out[-1].startswith("error:") and "arm destructive" in out[-1]
    out.clear()
    sh.run_script(f"arm destructive; call {SM.FUNCS_BASE + 0x10:#x} 3 4; call {SM.FUNCS_BASE:#x}")
    assert "returned d0=0x7" in text(out) and "returned d0=0x2a" in text(out)


def test_log_and_trace_show_the_actions(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_script(f"arm destructive; select SCRATCH; poke {SCRATCH:#x} 1; log")
    t = text(out)
    assert "POKE" in t and f"{SCRATCH:#010x}" in t
    assert {"POKE", "SELECT"} <= {e.kind for e in ch.trace(0)[1]}


def test_dump_uses_the_units_own_table_and_shows_addresses(tmp_path):
    sh, out, _ = shell(tmp_path)
    sh.run_script("dump; dump dir; dump link; dump tasks; dump stack 3")
    t = text(out)
    assert "device DUMP STATE" in t and "LIMITED" not in t and "0x4058f8d4" in t and "mtype" in t
    assert "device DUMP DIR" in t and "device DUMP STACK 3" in t and "btpc" in t
    saved = json.loads((tmp_path / "out" / "dump_state.json").read_text())
    assert saved["addresses"]["mtype"]["addresses"][1] == SM.KIT_PTR + 52 + 0xDE + 1163    # per element: peek/watch it next
    assert (tmp_path / "out" / "dump_stack_3.json").exists()


def test_a_dumped_address_can_be_peeked_next(tmp_path):
    sh, out, ch = shell(tmp_path)
    sh.run_line("dump")
    saved = json.loads((tmp_path / "out" / "dump_state.json").read_text())
    addr = saved["addresses"]["mtype"]["addresses"][2]
    want = saved["addresses"]["mtype"]["values"][2]
    assert ch.peek_any(addr, 1)[0] == want


def test_fault_reports_none_in_the_simulator(tmp_path):
    sh, out, _ = shell(tmp_path)
    sh.run_line("fault")
    assert "no fault recorded" in text(out)


def test_dsp_commands(tmp_path):
    sh, out, ch = shell(tmp_path)
    ch.unit.sim.channel.mon.dsp_mem.update({0x1000 + k: b for k, b in enumerate(bytes(range(16)))})
    sh.run_script("dsp regs; dsp stack 7; dsp peek 0x1000 2")
    t = text(out)
    assert "pcstkp" in t and "heuristic" in t and "error" not in t
    sh2, out2, _ = shell(_sub(tmp_path, "b"), faults=["no_dsp"])
    sh2.run_line("dsp regs")
    assert out2[0].startswith("error:")


def test_a_build_without_the_monitor_refuses_cleanly_and_dump_is_limited(tmp_path):
    mem: dict[int, int] = {}
    for k, b in enumerate(struct.pack(">I", 0x44000000)):
        mem[0x800052A0 + k] = b
    for t in range(16):
        mem[0x44000000 + 52 + 1163 * t + 0xDE] = 55 if t == 2 else 0
    sh, out, ch = shell(tmp_path, ["no_mon"], mem)
    sh.run_script(f"info; poke {SCRATCH:#x} 1; peek_any 0x40000000 8; dsp regs; ring 3; dump")
    t = text(out)
    assert t.count("no debug monitor") == 4 and "LIMITED fallback" in t and "mtype3" in t and "PLAITS" in t


def test_ring_is_decoded(tmp_path):
    rm = RingMem()
    put_ring(rm, [(1000 + 10 * k, header_bytes(slot_on=(k % 4,)), slot_map()) for k in range(5)])
    mem = {FR.FR_RAM + i: b for i, b in enumerate(rm.mem)}
    sh, out, _ = shell(tmp_path, mem=mem)
    sh.run_line("ring 3")
    t = text(out)
    assert "frame ring: 5 records" in t and "showing 3" in t and "#5" in t
    sh2, out2, _ = shell(_sub(tmp_path, "n"))
    sh2.run_line("ring")
    assert "no ring at" in out2[0]


def test_snapshot_monitor_collectors_are_reads_only(tmp_path):
    ch = TestChannel(DirectUnit(PROJECT, []))
    env = build_env(ch, None, code_json(tmp_path / "w.json").as_posix())
    snap = SN.take(env, ["monitor", "dump_state", "dump_link", "dump_tasks", "fault", "ring"])
    bad = {n: c.get("error") for n, c in snap["collectors"].items() if not c["ok"]}
    assert bad == {}
    assert snap["collectors"]["monitor"]["caps"] and snap["collectors"]["fault"]["present"] is False
    assert snap["collectors"]["dump_state"]["fields"]["mtype"]["addresses"]
    assert all(e.kind not in ("POKE", "CALL", "SELECT") for e in ch.trace(0)[1])
    assert not ch.arm_status().armed


def test_snapshot_on_a_build_without_the_monitor_skips_them(tmp_path):
    ch = TestChannel(DirectUnit(PROJECT, ["no_mon"]))
    env = build_env(ch, None, code_json(tmp_path / "w.json").as_posix())
    snap = SN.take(env, ["monitor", "dump_state", "fault"])
    assert all(c.get("skipped") for c in snap["collectors"].values())


def test_a_recorded_fault_is_an_alarm():
    from dn2tools import anomalies as AN
    a = AN.find({"collectors": {"fault": {"ok": True, "present": True, "bad": 0, "fields": {}}}})
    assert a and a[0]["level"] == "alarm" and a[0]["source"] == "fault"
    assert AN.find({"collectors": {"fault": {"ok": True, "present": False, "bad": 0, "fields": {}}}}) == []
