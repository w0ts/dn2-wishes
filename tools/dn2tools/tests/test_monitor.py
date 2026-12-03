"""The debug monitor's wire format (command 80, csrc/devtest/monitor.c, dumps.c): golden bytes, the dump block's parser, and
the firmware's numbers read from its source so the host and the unit cannot drift. The firmware itself runs in
scripts/emu_monitor.py (a ColdFire core; needs unicorn)."""

from __future__ import annotations

import pathlib
import re
import struct

import pytest

from dn2tools import protocol as P

CSRC = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "devtest"
HDR = (CSRC / "monitor.h").read_text()
MON = (CSRC / "monitor.c").read_text()
DUMPS = (CSRC / "dumps.c").read_text()


def define(name: str) -> int:
    m = re.search(rf"#define {name}\s+(0x[0-9A-Fa-f]+|\d+)u?\b", HDR)
    assert m, name
    return int(m.group(1), 0)


def test_golden_requests():
    assert P.args_mon_info() == b"\x00"
    assert P.args_mon_peek([(0x4058F8D4, 4)]) == bytes.fromhex("0100" "01" "4058f8d4" "04")
    assert P.args_mon_peek([(0x42000000, 148), (0x80000000, 1)][:1], sensitive=True) == bytes.fromhex("0101" "01" "42000000" "94")
    assert P.args_mon_poke(0x42800000, b"\xaa\xbb") == bytes.fromhex("02" "02" "00" "42800000" "aabb")
    assert P.args_mon_call(0x40200000, (5, 7)) == bytes.fromhex("03" "02" "40200000" "00000005" "00000007")
    assert P.args_mon_callres() == b"\x04"
    assert P.args_mon_dump(1, 0, 2, True) == bytes.fromhex("05" "01" "00" "02" "01")
    assert P.args_mon_dsp(1, 1, 0x2C49D0, 3) == bytes.fromhex("06" "01" "01" "002c49d0" "03")
    assert P.args_mon_log(7) == bytes.fromhex("07" "00000007")


def test_the_host_refuses_what_the_firmware_refuses():
    with pytest.raises(ValueError):
        P.args_mon_peek([(0, 149)])
    with pytest.raises(ValueError):
        P.args_mon_peek([(0, 1)] * 9)
    with pytest.raises(ValueError):
        P.args_mon_peek([(0, 148), (0, 148)])           # 2 x 150 + 1 > 151: one reply cannot hold it
    with pytest.raises(ValueError):
        P.args_mon_poke(0, bytes(17))
    with pytest.raises(ValueError):
        P.args_mon_call(0, (1, 2, 3, 4, 5))


def test_the_firmware_agrees_with_the_host():
    assert define("PEEK_MAX") == P.MON_PEEK_MAX and define("PEEK_RANGES") == P.MON_PEEK_RANGES
    assert define("POKE_MAX") == P.MON_POKE_MAX and define("DUMP_CHUNK") == P.MON_DUMP_CHUNK
    assert define("ENTRY") == P.DUMP_ENTRY
    assert 1 + 2 + P.MON_PEEK_MAX <= 156                                   # a reply's data bytes (devtest: 160 with the header)
    assert 10 + P.MON_DUMP_CHUNK <= 156
    assert define("TR_POKE") == 10 and P.TRACE_KINDS[10] == "POKE" and P.TRACE_KINDS[13] == "MONREF"
    names = re.findall(r'\{"(\w+)", dump_\w+\}', DUMPS)
    assert [P.DUMP_IDS[n] for n in names] == list(range(len(names)))      # the directory's order is the ids
    assert "else if (cmd == 80)" in (CSRC / "devtest.c").read_text()
    assert "cmd == 80" in (CSRC.parent / "sampler" / "link.c").read_text()
    for n, name in enumerate(("INFO", "PEEK", "POKE", "CALL", "CALLRES", "DUMP", "DSP", "LOG")):
        assert getattr(P, f"MON_{name}") == n
        assert re.search(rf"sub == {n}\b", MON), name


def test_the_arming_rules_are_in_the_source():
    """POKE, CALL and SELECT all need the arm state's bit 1 (armed) and bit 0 (destructive), checked before the range / region"""
    for fn, later in (("do_poke", "wr_class"), ("do_call", "call_ok"), ("do_select", "M->sel_id = id")):
        body = MON[MON.index(f"static u32 {fn}("):]
        body = body[:body.index("\n}\n")]
        assert body.index("dt_state_bits") < body.index(later), fn
        assert "bits & 2u" in body and "bits & 1u" in body, fn


def dump_blob(fields: list[tuple[str, int, int, int, int, int, bytes]]) -> bytes:
    table = b"".join(n.encode().ljust(8, b"\0") + struct.pack(">BBHIH", t, w, c, a, s) for n, t, w, c, a, s, _ in fields)
    vals = b"".join(v for *_, v in fields)
    return b"DMP1" + struct.pack(">BBBBHH", 1, 0, len(fields), 0, len(table), len(vals)) + table + vals


def test_parse_dump():
    blob = dump_blob([("mtype", 1, 1, 3, 0x42000000 + 282, 1163, bytes([1, 255, 3])),
                      ("tick", 0x80, 4, 1, 0, 0, struct.pack(">I", 100)),
                      ("name", 0x83, 1, 16, 0, 8, b"DIR\0\0\0\0\0STATE\0\0\0")])
    d = P.parse_dump(blob)
    assert d.get("mtype").values == [1, -1, 3]                          # signed
    assert d.get("mtype").addresses() == [0x4200011A, 0x4200011A + 1163, 0x4200011A + 2326]
    assert d.get("tick").computed and d.get("tick").addresses() == []
    assert d.get("name").values == ["DIR", "STATE"]
    assert d.as_dict()["tick"]["values"] == [100]
    with pytest.raises(ValueError):
        P.parse_dump(blob[:-1])
    with pytest.raises(ValueError):
        P.parse_dump(b"XXXX" + blob[4:])
