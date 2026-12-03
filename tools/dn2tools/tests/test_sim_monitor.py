"""The simulator's model of command 80 (sim_monitor.py) holds the firmware's rules, and its tables are the firmware's
(read from csrc/devtest/monitor.c / monitor.h): so `dn2test shell` driven in the simulator behaves as it will on the unit."""

from __future__ import annotations

import pathlib
import re
import struct

import pytest

from dn2tools import protocol as P
from dn2tools import sim_monitor as SM
from dn2tools.channel import TestChannel
from dn2tools.project import Project
from dn2tools.sim import DirectUnit
from dn2tools.unit import NoTestChannel, StatusError

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"
REPO = pathlib.Path(__file__).resolve().parents[3]
PROJECT = Project.load(SRC / "dn2tools" / "data" / "project.json")
MON = (REPO / "csrc/devtest/monitor.c").read_text()
HDR = (REPO / "csrc/devtest/monitor.h").read_text()


def chan(faults=()):
    return TestChannel(DirectUnit(PROJECT, faults))


def status(fn, *a, **k):
    try:
        fn(*a, **k)
    except StatusError as e:
        return e.status
    return 0


def num(text: str, name: str) -> int:
    m = re.search(rf"#define {name}\s+(0x[0-9A-Fa-f]+)u?\b", text)
    assert m, name
    return int(m.group(1), 16)


def test_the_regions_and_the_never_list_are_the_firmwares():
    for k, v in (("P0", SM.P0), ("KIT0", SM.KIT0), ("KITS_END", SM.KITS_END), ("PRJ_LO", SM.PRJ_LO), ("PRJ_HI", SM.PRJ_HI)):
        assert num(MON, k) == v, k
    assert num(HDR, "STOCK_HI") == SM.STOCK_HI and num(HDR, "BSS_HI") == SM.BSS_HI
    names = re.findall(r'\{(\d), (?:0|F_\w+(?: \| F_\w+)*),\s+"(\w+)"', MON)
    assert [(int(i), n) for i, n in names] == [(r[0], r[2]) for r in SM.REGIONS]
    never_names = re.findall(r'\{"(\w+)",\s+(?:0x|BSS_HI|SCRATCH_LO|SDRAM_HI|SRAM_HI|STOCK)', MON)
    assert len(never_names) == len(SM.NEVERS) - 1                     # the sim's list also holds its own chunk, a dynamic entry in the firmware
    assert num(MON, "P0") + 128 * 122478 == num(MON, "KIT0") and num(MON, "KIT0") + 128 * 23921 == num(MON, "KITS_END")


def test_no_region_overlaps_the_never_list_and_none_overlaps_another():
    for _, _, name, ranges in SM.REGIONS:
        for lo, hi in ranges:
            assert not any(SM.overlaps(lo, hi - lo, a, b) for a, b in SM.NEVERS), name
    flat = [(lo, hi, n) for _, _, n, rs in SM.REGIONS for lo, hi in rs]
    for i, (lo, hi, n) in enumerate(flat):
        for lo2, hi2, n2 in flat[i + 1:]:
            assert not SM.overlaps(lo, hi - lo, lo2, hi2), (n, n2)


def test_poke_needs_arming_a_region_and_the_address_inside_it():
    ch = chan()
    u = ch.unit
    assert [g.name for g in ch.mon_info().regions] == ["SCRATCH", "STOCKRAM", "SRAM", "KITS", "PATTERNS", "PROJECT"]
    assert status(ch.select_region, "SRAM") == P.UNARMED
    ch.arm(destructive=False)
    assert status(ch.select_region, "SRAM") == P.REFUSED
    ch.disarm()
    ch.arm(destructive=True)
    with pytest.raises(ValueError):
        ch.poke(0x80000100, b"\x01")                                   # no region: the host refuses
    assert u.call(P.MONITOR, P.args_mon_poke(0x80000100, b"\x01"), ok=(P.NOREGION,)) == b""
    g = ch.select_region("SRAM")
    assert g.ranges == [(0x80000000, 0x80010000)] and not g.saved
    ch.poke(0x80000100, b"\x55")
    assert ch.peek_any(0x80000100, 1) == b"\x55"
    with pytest.raises(ValueError):
        ch.poke(0x42800000, b"\x01")                                   # inside STOCKRAM, not the selected SRAM
    assert u.call(P.MONITOR, P.args_mon_poke(0x42800000, b"\x01"), ok=(P.RANGE,)) == b""
    assert ch.select_region("KITS").saved and ch.select_region("STOCKRAM").flags == 6


def test_never_writable_is_refused_with_every_region_selected():
    ch = chan()
    ch.arm(destructive=True)
    probes = [0x0, 0x02010000, 0x40000180, 0x40100000, 0x402FBFFC, SM.CHUNK_LO, SM.BSS_HI, SM.MON_RAM, SM.SDRAM[1] - 4,
              0x4E6E7100, 0x80010000, 0xFC0CC020, 0xFC07000C, 0xFFFFFFFC, 0xFFFFFFFE]
    for _, _, name, _ in SM.REGIONS:
        ch.select_region(name)
        for a in probes:
            before = ch.unit.sim.channel.mon.read(a, 2)
            assert ch.unit.call(P.MONITOR, P.args_mon_poke(a, b"\xEE\xEE"), ok=(P.REFUSED,)) == b"", (name, hex(a))
            assert ch.unit.sim.channel.mon.read(a, 2) == before


def test_the_selection_ends_with_the_arm_and_with_time():
    ch = chan()
    u = ch.unit
    ch.arm(destructive=True)
    ch.select_region("STOCKRAM")
    ch.disarm()
    ch.arm(destructive=True)
    assert u.call(P.MONITOR, P.args_mon_poke(0x42800000, b"\x01"), ok=(P.NOREGION,)) == b""
    ch.select_region("STOCKRAM")
    u.wait(59)
    ch.poke(0x42800000, b"\x01")
    u.wait(59)
    ch.poke(0x42800000, b"\x02")
    u.wait(61)
    assert u.call(P.MONITOR, P.args_mon_poke(0x42800000, b"\x03"), ok=(P.NOREGION,)) == b""


def test_peek_classes_call_dump_dsp_and_log():
    ch = chan()
    assert ch.peek_any(0x40000000, 300) == bytes((0x40000000 + k + ((0x40000000 + k) >> 8)) & 0xFF for k in range(300))
    assert status(ch.peek_any, 0xFC05C038, 4) == P.RANGE and len(ch.peek_any(0xFC05C038, 4, sensitive=True)) == 4
    assert status(ch.peek_any, 0xFC0CC020, 4, sensitive=True) == P.RANGE and status(ch.peek_any, 0x30000000, 4) == P.RANGE
    assert len(ch.peek_many([(0x40000000 + 8 * k, 4) for k in range(8)])) == 8
    assert status(ch.call, SM.FUNCS_BASE) == P.UNARMED
    ch.arm(destructive=True)
    assert ch.call(SM.FUNCS_BASE).d0 == 42 and ch.call(SM.FUNCS_BASE + 0x10, 5, 7).d0 == 12
    assert ch.call(SM.FUNCS_BASE + 0x20).a0 == 0x41000000
    assert status(ch.call, 0x41000000) == P.RANGE and status(ch.call, SM.FUNCS_BASE + 1) == P.RANGE
    d = ch.dump(0)
    assert d.get("name").values == list(SM.DUMPS)
    st = ch.dump("STATE")
    assert st.get("mtype").values == list(range(1, 17)) and st.get("mtype").addresses()[1] == SM.KIT_PTR + 52 + 1163 + 0xDE
    assert st.get("tick").computed and ch.dump("TASKS").get("tcb").count == 14
    assert ch.dump("STACK", 5).get("btkind").values == [0, 1]
    assert ch.dsp_peek(0x2C49D0, 3) == [struct.unpack(">I", bytes(SM.MonitorSim().dsp_byte(0x2C49D0 + k) for k in range(4)))[0],
                                        *[struct.unpack(">I", bytes(SM.MonitorSim().dsp_byte(0x2C49D0 + 4 * j + k) for k in range(4)))[0] for j in (1, 2)]]
    st = ch.dsp_stack(14)
    assert st["regs"]["i7"] == 0x2C00F0 and len(st["stack"]) == 14 and st["regs"]["pcstkp"] == 2 and st["code"]
    _, log = ch.mon_log(0)
    assert [e.kind_text for e in log].count("CALL") == 3 and all(e.address for e in log)
    kinds = [e.kind for e in ch.trace(0)[1]]
    assert {"CALL", "CALLEND"} <= set(kinds)


def test_faults_and_remote_control():
    with pytest.raises(NoTestChannel):
        chan(("no_mon",)).mon_info()
    ch = chan(("no_dsp",))
    assert not ch.mon_info().dsp and status(ch.dsp_peek, 0x1000) == P.ARGS
    ch = chan()
    ch.unit.sim.channel.remote = False
    assert ch.unit.call(P.MONITOR, P.args_mon_info(), ok=(P.OFF,)) == b""
