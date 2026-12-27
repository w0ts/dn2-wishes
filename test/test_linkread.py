"""Link 8, reading back (docs/design/sampling/sampler.md "Reading back (backup)"): the host side
(tools/dn2readback.py, dn2samples' commands) against a Python DN2 that answers as
csrc/sampler/linkread.c, pools.c and lib.c do; and what the C must keep (numbers, bounds)."""
from __future__ import annotations

import json
import pathlib
import struct
import sys
import wave
import zlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scripts"))

import dn2readback as R          # noqa: E402
import emu_linkread as E         # noqa: E402

DDR = 0x84000000
END = 0x3A00000


class FakeDN2:
    """READ, POOL (LIST, PUT), ENTRY as the firmware answers them; a status raises, as Link.call"""

    def __init__(self):
        self.disk: dict[int, bytes] = {}
        self.lists: dict[int, tuple[int, int, int, int]] = {}    # p -> (sector, sectors, flags, seq)
        self.entries: dict[int, bytes] = {}
        self.busy = False
        self.put = None
        self.calls = 0

    def sec(self, s):
        return self.disk.get(s, bytes(512))

    def call(self, cmd, payload=b"", timeout=2.0, tries=3):
        self.calls += 1
        st, r = self.answer(cmd, payload)
        if st:
            raise ValueError(f"command {cmd}: status {st}")
        return r

    def answer(self, cmd, p):
        if cmd == R.READ:
            s, q = struct.unpack_from("<IB", p)
            head = struct.pack("<IB", s, q)
            if q > 3 or s < 0x600000 or s >= END:
                return 1, head
            if self.busy:
                return 4, head
            return 0, head + self.sec(s)[128 * q:128 * q + 128]
        if cmd == R.POOL:
            return self.pool(p)
        if cmd == R.LIB_ENTRY:
            k = struct.unpack_from("<H", p)[0]
            if k not in self.entries:
                return 1, p[:2]
            return 0, p[:2] + self.entries[k]
        return 2, b""

    def pool(self, p):
        op = p[0]
        if op == R.POOL_LIST:
            proj = p[1]
            o = bytearray(48)
            o[0] = proj
            if proj in self.lists:
                s, n, fl, seq = self.lists[proj]
                o[1], o[2] = 3, fl
                struct.pack_into("<III", o, 4, s, n, seq)
            struct.pack_into("<iIII", o, 20, 4, 0, 0, 0x600000)
            struct.pack_into("<III", o, 36, 100, DDR, 0x1000)
            return 0, bytes([0]) + bytes(o)
        if op == R.PUT_BEGIN:
            proj, n, crc = struct.unpack_from("<BII", p, 1)
            self.put = [proj, n, crc, bytearray()]
            return 0, b"\x01"
        if op == R.PUT_WRITE:
            at = struct.unpack_from("<I", p, 1)[0]
            if at != len(self.put[3]):
                return 1, b"\x02" + struct.pack("<I", len(self.put[3]))
            self.put[3] += p[5:]
            return 0, b"\x02" + struct.pack("<I", len(self.put[3]))
        if op == R.PUT_END:
            proj, n, crc, data = self.put
            if len(data) != n or zlib.crc32(bytes(data)) != crc:
                return 1, b"\x03" + bytes(5)
            base = 0x6D0100 + 256 * (2 * proj + 1)
            for k in range(n // 512):
                self.disk[base + k] = bytes(data[512 * k:512 * k + 512])
            self.lists[proj] = (base, n // 512, struct.unpack_from(">I", data, 20)[0], 9)
            return 0, b"\x03" + struct.pack("<IB", 9, 1)
        return 1, bytes([op])

    def place(self, sector, data):
        data = data + bytes((-len(data)) % 512)
        for k in range(len(data) // 512):
            self.disk[sector + k] = data[512 * k:512 * k + 512]


def a_pool(dev, names, frames_list, at_off=0x1000):
    """an image directory naming samples placed at 64-byte steps (not sector-aligned), their frames"""
    d = bytearray(0x1000)
    struct.pack_into("<II", d, 0, 0x31504D53, len(names))
    off, out = at_off, []
    for k, (nm, fr) in enumerate(zip(names, frames_list)):
        struct.pack_into("<IIfI", d, 8 + 16 * k, DDR + off, len(fr) // 2, 0.5, 1)
        d[0x808 + 8 * k:0x808 + 8 * k + len(nm)] = nm.encode()
        img_sector = 0x600001 + off // 512
        old = b"".join(dev.sec(img_sector + j) for j in range((off % 512 + len(fr) + 511) // 512))
        new = old[:off % 512] + fr + old[off % 512 + len(fr):]
        dev.place(img_sector, new)
        out.append(fr)
        off += len(fr) + (-len(fr)) % 64 + 64
    return bytes(d), out


def test_read_sector_joins_four_quarters_and_bounds_refuse():
    dev = FakeDN2()
    dev.disk[0x600010] = bytes(range(256)) * 2
    assert R.read_sector(dev, 0x600010) == bytes(range(256)) * 2
    with pytest.raises(ValueError):
        R.read_sector(dev, 0x5FFFFF)
    dev.busy = True
    with pytest.raises(ValueError, match="status 4"):
        R.read_sector(dev, 0x600010)


def test_pool_info_parses_the_48_bytes():
    dev = FakeDN2()
    dev.lists[7] = (0x6D0100 + 256 * 14, 218, 3, 5)
    i = R.pool_info(dev, 7)
    assert (i["sector"], i["sectors"], i["list_flags"], i["seq"], i["owner"]) == (0x6D0100 + 256 * 14, 218, 3, 5, 4)
    assert i["pool_ddr"] == DDR and i["image_sector"] == 0x600000 and "its own list" in R.flags_text(i["flags"])
    with pytest.raises(ValueError):
        R.parse_pool_info(b"\0" * 10)


def test_wav_bytes_reads_back_with_the_wave_module(tmp_path):
    frames = struct.pack("<4h", 1, -2, 300, -32768)
    p = tmp_path / "x.wav"
    p.write_bytes(R.wav_bytes(frames, R.FMT_I16, 0.5))
    with wave.open(str(p)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 24000)
        assert w.readframes(4) == frames
    p.write_bytes(R.wav_bytes(frames[:len(frames) // 4 * 4], R.FMT_I16S, 0.5))       # left and right: two channels
    with wave.open(str(p), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (2, 2, 24000)
        assert w.readframes(w.getnframes()) == frames[:len(frames) // 4 * 4]
    f32 = R.wav_bytes(struct.pack("<2f", 0.5, -0.25), R.FMT_F32, 1.0)
    assert f32[20:22] == b"\x03\x00" and struct.unpack_from("<I", f32, 24)[0] == 48000


def test_lib_get_reads_the_entry_and_checks_its_sum(tmp_path):
    dev = FakeDN2()
    data = bytes((k * 7) & 0xFF for k in range(3000))
    dev.place(0x700105, data)
    e = bytearray(64)
    struct.pack_into("<IIf", e, 0, 0x700105, 1500, 1.0)
    e[12], e[13] = 1, 0
    struct.pack_into("<II", e, 16, zlib.adler32(data), 6)
    e[24:28] = b"KICK"
    dev.entries[3] = bytes(e)
    info = R.lib_get(dev, 3, tmp_path / "k.wav")
    assert info["name"] == "KICK" and info["frames"] == 1500
    with wave.open(str(tmp_path / "k.wav")) as w:
        assert w.readframes(1500) == data
    struct.pack_into("<I", e, 16, 1)
    dev.entries[4] = bytes(e)
    with pytest.raises(ValueError, match="do not match"):
        R.lib_get(dev, 4, tmp_path / "bad.wav")


def test_pool_get_writes_the_list_and_every_sample(tmp_path):
    dev = FakeDN2()
    frs = [bytes((k * 3 + j) & 0xFF for j in range(2 * n)) for k, n in enumerate((700, 333, 1201))]
    d, frs = a_pool(dev, ["KICK", "SN/ARE", "HAT"], frs)
    meta = bytearray(0x2000)
    struct.pack_into("<I", meta, 0, R.META_MAGIC)
    at = R.META_SLOTS_AT + R.META_SLOT_BYTES * 2 + 4
    meta[at:at + 12] = b"OPEN HAT 909"
    lst = E.list_bytes(7, 3, 1, 1, bytes(512), d, bytes(meta))
    dev.place(0x6D0100 + 256 * 14, lst)
    dev.lists[7] = (0x6D0100 + 256 * 14, len(lst) // 512, 1, 3)
    m = R.pool_get(dev, 7, tmp_path / "p7")
    assert (tmp_path / "p7" / "list.bin").read_bytes() == lst
    assert [s["name"] for s in m["samples"]] == ["KICK", "SN/ARE", "OPEN HAT 909"]
    for s, fr in zip(m["samples"], frs):
        with wave.open(str(tmp_path / "p7" / s["file"])) as w:
            assert w.getframerate() == 24000 and w.readframes(len(fr) // 2) == fr
    assert json.loads((tmp_path / "p7" / "pool.json").read_text())["project"] == 7
    assert "/" not in m["samples"][1]["file"]


def test_pool_put_sends_the_list_in_order_and_reports_its_copy():
    dev = FakeDN2()
    lst = E.list_bytes(7, 3, 1, 0, bytes(512), bytes(0x1000))
    assert len(lst) == 512 * 10
    assert R.pool_put(dev, 9, lst) == (9, 1)
    assert dev.lists[9][1] == 10 and b"".join(dev.sec(dev.lists[9][0] + k) for k in range(10)) == lst


def test_list_bytes_spans_as_pools_c():
    for fl, n in ((0, 10), (1, 26), (2, 218), (3, 218)):
        b = E.list_bytes(1, 1, 1, fl, bytes(512), bytes(0x1000))
        assert len(b) == 512 * n
        h = struct.unpack(">12I", b[:48])
        assert h[11] == E.csum(b[:44]) ^ 0x504C4B31 and h[7] == E.csum(bytes(0x1000))


def test_the_c_side_keeps_its_numbers_and_bounds():
    link = (ROOT / "csrc/sampler/link.c").read_text()
    lr = (ROOT / "csrc/sampler/linkread.c").read_text()
    pools = (ROOT / "csrc/sampler/pools.c").read_text()
    lib = (ROOT / "csrc/sampler/lib.c").read_text()
    assert "#define PROTO 10" in link                    # link 10 (up085): TAILS 81, FTAILS 82, PEEK 83; 9 (2026-12-01): MOVE 77, MOVE FOLDER 78
    assert "cmd == 11 || cmd == 14" in link and "(cmd >= 15 && cmd <= 23)" in link
    # READ: our region's first sector, up to the device's end, lib.c's bounds
    assert "#define LR_FLOOR 0x600000u" in lr and "sector < BLK_SECTORS" in lr
    assert "BLK_WRITE" not in lr                         # READ and POOL write only through pools.c's pl_wr
    # PUT: into the older copy, its header last, the owner and the legacy list refused
    assert "put_c = LINFO[p].valid ? 1 - LINFO[p].copy : 0;" in pools
    assert "p >= PL_LEGACY" in pools and "p == smp_pl_owner" in pools
    assert pools.index("pl_wr(s + o / 512u, 512u, PUT_S)") < pools.index("pl_wr(list_sector(p, put_c), 512u, h)")
    assert "cmd == 15" in lib


def test_the_gate_runs_the_linkread_step():
    gate = (ROOT / "scripts/ship_gate.py").read_text()
    assert '("linkread", "reading back over the sample link' in gate and "link16:{syms}:linkread" in gate
    times = json.loads((ROOT / "scripts/gate_times.json").read_text())
    assert "linkread" in times["steps"]
