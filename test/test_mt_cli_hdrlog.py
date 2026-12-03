"""mt_cli's decoder of the slot-header recorder (csrc/multitone/hlrec.h, 2026-11-30): the sector built here as
hl_record writes it, then parsed and printed; and the read through LOG with a fake link."""
from __future__ import annotations

import importlib.util
import pathlib
import struct
import sys
import zlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("mt_cli", ROOT / "scripts" / "mt_cli.py")
mt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mt)


def entry(seq, cmd=8, slot=3, hseq=0x101, who=1, number=0, booted=0, flags=0, build=0x09A66287, frames=4500,
          tag=0x1235, count=1) -> bytes:
    return struct.pack(">IBBHBBBBIIHH", seq, cmd, slot, hseq, who, number, booted, flags, build, frames, tag, count)


def sector(entries: list[bytes], nxt: int, lost: int = 0) -> bytes:
    """hl_record's sector: header, the ring (entry k at k & 15), zeros, the CRC"""
    s = bytearray(512)
    s[:16] = b"MTHL" + struct.pack(">III", 0x00010200, nxt, lost)
    for e in entries:
        k = struct.unpack(">I", e[:4])[0]
        s[16 + (k % 16) * 24:16 + (k % 16) * 24 + 24] = e
    s[508:] = struct.pack(">I", zlib.crc32(bytes(s[:508])))
    return bytes(s)


def test_an_empty_or_broken_sector_is_not_valid():
    assert mt.hdrlog_parse(bytes(512)) == {"valid": False, "next": 0, "lost": 0, "entries": []}
    good = sector([entry(0)], 1)
    bad = good[:20] + bytes([good[20] ^ 1]) + good[21:]
    assert not mt.hdrlog_parse(bad)["valid"]
    assert mt.hdrlog_lines(mt.hdrlog_parse(bad)) == ["no recorder sector (never written, or erased): nothing "
                                                     "recorded yet"]


def test_a_few_entries_oldest_first_with_their_fields():
    es = [entry(0, cmd=8, slot=3, hseq=0x101), entry(1, cmd=4, slot=3, hseq=0x1F0, count=2),
          entry(2, cmd=6, slot=3, hseq=0x1F2, flags=1, who=2, number=3, booted=4, count=3)]
    log = mt.hdrlog_parse(sector(es, 3, lost=2))
    assert log["valid"] and log["next"] == 3 and log["lost"] == 2
    assert [e["op"] for e in log["entries"]] == ["BEGIN2", "END", "FORGET"]
    f = log["entries"][2]
    assert (f["slot"], f["req_seq"], f["who"], f["number"], f["booted"], f["was_valid"]) == \
        (3, 0x1F2, "Wishes (guest)", 3, 4, True)
    assert (f["build"], f["frames"], f["seconds"], f["boot_tag"], f["in_boot"]) == (0x09A66287, 4500, 3.0, 0x1235, 3)
    lines = mt.hdrlog_lines(log)
    assert lines[0].startswith("3 entries recorded, 3 kept; 2 not stored")
    assert "FORGET" in lines[3] and "booted from slot 4" in lines[3] and "header valid before" in lines[3]


def test_the_ring_keeps_the_last_16_and_wraps():
    es = [entry(k, cmd=0x46, slot=k % 62 + 1, hseq=0) for k in range(20)]      # 20 written: 0..3 overwritten
    log = mt.hdrlog_parse(sector(es, 20))
    assert [e["seq"] for e in log["entries"]] == list(range(4, 20))
    assert log["entries"][0]["op"] == "REMOVE"


def test_an_unknown_command_and_a_stale_slot_in_the_ring():
    es = [entry(0, cmd=0x33), entry(1)]
    s = bytearray(sector(es, 2))
    s[16 + 24:16 + 28] = struct.pack(">I", 99)                                  # entry 1's slot says 99
    s[508:] = struct.pack(">I", zlib.crc32(bytes(s[:508])))
    log = mt.hdrlog_parse(bytes(s))
    assert [(e["seq"], e["op"]) for e in log["entries"]] == [(0, "cmd 0x33")]


def test_a_sector_of_the_wrong_size_is_refused():
    with pytest.raises(ValueError):
        mt.hdrlog_parse(bytes(128))


class FakeLink:
    def __init__(self, sec: bytes, status: int = 0):
        self.sec, self.status, self.parts = sec, status, []

    def request(self, cmd, args=b"", timeout=3.0, tries=1):
        assert cmd == mt.LOG
        part = struct.unpack(">I", args)[0]
        self.parts.append(part)
        return self.status, self.sec[128 * part:128 * part + 128] if not self.status else b""


def test_read_hdrlog_asks_the_four_quarters(monkeypatch):
    sec = sector([entry(0)], 1)
    monkeypatch.setattr(mt, "info", lambda lk: {"caps": 31})
    lk = FakeLink(sec)
    assert mt.read_hdrlog(lk) == sec and lk.parts == [0, 1, 2, 3]


def test_read_hdrlog_on_an_older_receiver(monkeypatch):
    monkeypatch.setattr(mt, "info", lambda lk: {"caps": 15})
    with pytest.raises(SystemExit, match="no slot-header recorder"):
        mt.read_hdrlog(FakeLink(bytes(512)))
    monkeypatch.setattr(mt, "info", lambda lk: {})                              # (no capabilities word: protocol 5)
    with pytest.raises(SystemExit, match="no LOG command"):
        mt.read_hdrlog(FakeLink(bytes(512), status=2))
