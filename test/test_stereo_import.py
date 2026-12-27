"""Stereo samples into the +Drive library (docs/design/sampling/stereo-import.md): csrc/sampler/lib.c itself, compiled for
this computer with STEREO 0 and 1 (test/stereo_host.c), spoken to as the sample link does. And the switch: what the
committed code was generated with, unless the variable says otherwise. (The project side, the waveforms and the previews need the
instrument's own code: scripts/emu_stereo.py and emu_pools.py, in the emulator.)"""
from __future__ import annotations

import ctypes
import json
import pathlib
import random
import re
import shutil
import struct
import subprocess
import sys

import pytest

from dnfw.sampler import machines as SM
from dnfw.waverider import cpage, pages

ROOT = pathlib.Path(__file__).resolve().parents[1]
KIT = ROOT / "csrc" / "mtdata"
sys.path.insert(0, str(ROOT / "third_party/multitone/conformance"))
from mtkit import sampleid as SID  # noqa: E402

FIXED = ((r"\(\(int \(\*\)\(u32, u32, void \*\)\)0x4012C87Au\)", "host_read"),
         (r"\(\(int \(\*\)\(u32, u32, const void \*\)\)0x4012CA60u\)", "host_write"),
         (r"\(\*\(volatile u32 \*\)0x4461C68Cu\)", "host_ready"), (r"\(\*\(volatile u32 \*\)0x4461C6B0u\)", "host_sectors"))
MONO, ST, FLOAT, CAP = 1, 2, 0, 16384


class Lib:
    """one library on one +Drive, over the sample link's commands"""

    def __init__(self, so: ctypes.CDLL):
        self.c = so
        so.host_adler.restype = so.smp_lib_rx.restype = ctypes.c_uint32

    def rx(self, cmd: int, payload: bytes = b"") -> tuple[int, bytes]:
        rq, rp, st = struct.pack(">HB", 7, cmd) + payload, ctypes.create_string_buffer(2048), ctypes.c_uint8(0)
        n = self.c.smp_lib_rx(cmd, rq, len(rq), rp, 0, ctypes.byref(st))
        return st.value, rp.raw[:n]

    def begin(self, name: str, fmt: int, frames: int) -> int:
        return self.rx(18, struct.pack("<IBBI", frames, fmt, 0, 0x3F800000) + name.encode())[0]

    def write(self, at: int, data: bytes) -> int:
        return self.rx(19, struct.pack("<I", at) + data)[0]

    def end(self, data: bytes) -> int:
        return self.rx(20, struct.pack("<I", self.c.host_adler(data, len(data))))[0]

    def send(self, name: str, fmt: int, frames: int, data: bytes, piece: int = 300) -> int:
        assert self.begin(name, fmt, frames) == 0
        for o in range(0, len(data), piece):
            assert self.write(o, data[o:o + piece]) == 0
        assert self.end(data) == 0
        return ctypes.c_int.in_dll(self.c, "host_id_k").value

    def entry(self, k: int) -> dict:
        e = self.rx(15, struct.pack("<H", k))[1][2:]
        first, frames = struct.unpack_from("<2I", e)
        return {"first": first, "frames": frames, "fmt": e[12], "sectors": struct.unpack_from("<I", e, 20)[0]}

    def disk(self, first: int, n: int) -> bytes:
        b = ctypes.create_string_buffer(512 * n)
        assert self.c.host_read(first, 512 * n, b) == 0
        return b.raw

    def count(self) -> int:
        return struct.unpack_from("<I", self.rx(16)[1], 8)[0]


@pytest.fixture
def lib_of(tmp_path):
    """-> a function: STEREO 0 or 1 -> a fresh library (each its own copy of the code and the +Drive)"""
    if shutil.which("cc") is None:
        pytest.skip("no C compiler here")
    src = (ROOT / "csrc/sampler/lib.c").read_text()
    for pat, name in FIXED:
        src, n = re.subn(pat, name, src)
        assert n == 1, name
    (tmp_path / "lib.c").write_text(src)
    feed = re.search(r"^void mt_sid_feed_le\(.*?^}\n", (KIT / "ids.c").read_text(), re.S | re.M)
    assert feed                                                            # (the one function of ids.c an import calls)
    (tmp_path / "feed.c").write_text('#include "services.h"\n' + feed[0])

    def make(stereo: int) -> Lib:
        d = cpage.page_defines() | {"STEREO": stereo, "SMP_MIRROR": "((unsigned long)host_ram)", "LIB_C": f'"{tmp_path / "lib.c"}"'}
        d = {k: v for k, v in d.items() if not k.startswith("WR_SEC_")}    # (fixed places in the DN2's RAM: its own arrays then)
        so = tmp_path / f"lib{stereo}.so"
        subprocess.run(["cc", "-shared", "-fPIC", "-O1", "-w", "-I", str(ROOT / "csrc/sampler"), "-I", str(KIT),
                        *(f"-D{k}={v}" for k, v in d.items()), "-o", str(so), str(ROOT / "test/stereo_host.c"),
                        str(tmp_path / "feed.c"), str(KIT / "lookup3_dt2.c")], check=True)
        return Lib(ctypes.CDLL(str(so)))
    return make


def noise(n: int, seed: int = 1) -> bytes:
    return random.Random(seed).randbytes(n)


@pytest.mark.parametrize("stereo", [0, 1])
def test_transmits_question(lib_of, stereo):
    """BEGIN of 2 frames, format 2, "STEREO?"; 8 zero bytes: taken by a stereo firmware alone; nothing kept"""
    u = lib_of(stereo)
    assert u.begin("STEREO?", ST, 2) == 0
    assert u.write(0, bytes(8)) == (0 if stereo else 1)
    assert u.rx(20, struct.pack("<I", 0xFFFFFFFF))[0] == 1
    assert u.count() == 0
    u.send("AFTER", MONO, 3, noise(6))                                    # the writer is free again
    assert u.count() == 1


def test_sizes_odd_counts_and_mono_beside_stereo(lib_of):
    u = lib_of(1)
    sent = [("M1", MONO, 777), ("S1", ST, 1), ("S2", ST, 127), ("S3", ST, 128), ("S4", ST, 129), ("M2", MONO, 257),
            ("F1", FLOAT, 129), ("S5", ST, 20001)]
    ends = []
    for k, (name, fmt, frames) in enumerate(sent):
        data = noise(frames * (2 if fmt == MONO else 4), k)
        i = u.send(name, fmt, frames, data)
        e = u.entry(k)                                                    # (the first free entry, each in turn)
        assert (e["frames"], e["fmt"], e["sectors"]) == (frames, fmt, (len(data) + 511) // 512), name
        assert u.disk(e["first"], e["sectors"]) == data.ljust(512 * e["sectors"], b"\0"), name
        ends.append((e["first"], e["first"] + e["sectors"]))
        if fmt != FLOAT:                                                  # the identity: the standard's, its channels
            assert i == k and ctypes.c_uint32.in_dll(u.c, "host_id").value == SID.identity(SID.pcm_be_from_le(data), fmt)[0], name
    assert all(a[1] <= b[0] for a, b in zip(sorted(ends), sorted(ends)[1:], strict=False))
    listed = u.rx(21, struct.pack("<H", 0))[1]
    assert len(listed) == 132 and list(listed[128:]) == [MONO, ST, ST, ST]


def test_a_stereo_sample_takes_its_bytes_and_no_more(lib_of):
    u = lib_of(1)
    assert u.begin("S", ST, 5) == 0
    assert u.write(0, bytes(21)) == 1 and u.write(4, bytes(4)) == 1        # past its end; not in order
    assert u.write(0, bytes(16)) == 0
    assert u.end(bytes(16)) == 1                                           # a frame short: not kept
    assert u.count() == 0
    for fmt in (3, 4, 255):
        assert u.begin("X", fmt, 5) == 1, fmt


def test_delete_gives_its_room_back(lib_of):
    u = lib_of(1)
    a = u.send("A", ST, 1000, noise(4000))
    b = u.send("B", MONO, 1000, noise(2000, 2))
    first = u.entry(a)["first"]
    assert u.rx(22, struct.pack("<H", a))[0] == 0 and u.count() == 1
    c = u.send("C", ST, 1000, noise(4000, 3))
    assert u.entry(c)["first"] == first and u.entry(b)["fmt"] == MONO and u.count() == 2


def test_a_full_library(lib_of):
    u = lib_of(1)
    u.send("FIRST", ST, 3, noise(12))                                      # (the library made)
    u.c.host_fill(CAP)
    assert u.count() == CAP and u.begin("ONE MORE", ST, 3) == u.begin("ONE MORE", MONO, 3) == 2       # "no room"
    assert u.rx(22, struct.pack("<H", 9000))[0] == 0
    assert u.send("IN ITS PLACE", ST, 3, noise(12)) == 9000 and u.count() == CAP


def long_pages(lib, op: int) -> tuple[list[tuple], int, int]:
    """102 PAGE read to its end -> (the entries, the pages, the count)"""
    out, at, n, count = [], 0, 0, 0
    while at != 0xFFFF:
        st, r = lib.rx(102, struct.pack("<BH", op, at))
        assert st == 0 and r[0] == op and len(r) <= 1992        # (r counts from the reply buffer's start, here 0)
        at, count = struct.unpack_from("<HH", r, 1)
        n, i = n + 1, 5
        while i < len(r):
            head = struct.unpack_from("<BB" if op else "<HIBB", r, i)
            i += 2 if op else 8
            out.append((*head, r[i + 1:i + 1 + r[i]].decode()))
            i += 1 + r[i]
    return out, n, count


@pytest.mark.parametrize("stereo", [0, 1])
def test_long_pages_are_the_list(lib_of, stereo):
    """102 PAGE: LIST's samples and FOLDERS' folders, whole names, in far fewer replies"""
    lib = lib_of(stereo)
    assert long_pages(lib, 0) == ([], 1, 0)
    names = [f"SAMPLE {k:03d} " + "X" * (k % 25) for k in range(200)]
    for k, name in enumerate(names):
        lib.send(name, 2 if stereo and k % 3 == 0 else 1, 10 + k, noise((10 + k) * (4 if stereo and k % 3 == 0 else 2)))
    lib.rx(22, struct.pack("<H", 7))
    got, n, count = long_pages(lib, 0)
    want = [(k, lib.entry(k)["frames"], 0, 2 if stereo and k % 3 == 0 else 1, names[k]) for k in range(200) if k != 7]
    assert got == want and count == 199 and n <= 5
    lib.rx(30, b"\xff" + b"DRUMS")
    lib.rx(30, b"\x02" + b"A FOLDER INSIDE WITH A LONG NAM")
    folders, n, _ = long_pages(lib, 1)
    assert n == 1 and folders == [(0, 255, "INCOMING"), (1, 255, "RECORDED"), (2, 255, "DRUMS"), (3, 2, "A FOLDER INSIDE WITH A LONG NAM"[:30])]
    for bad in (b"", b"\x02\0\0", b"\0\0"):
        assert lib.rx(102, bad)[0] == 2


def again(lib):
    """the library read from the +Drive anew, as at power-on"""
    ctypes.c_int.in_dll(lib.c, "smp_lib_state").value = 0
    assert lib.rx(16)[0] == 0


def test_rename_a_sample_and_a_folder(lib_of):
    """103 RENAME: on the +Drive, the sample's frames and sum untouched, a folder's samples and place kept; what is refused"""
    lib = lib_of(1)
    rename = lambda kind, k, name: lib.rx(103, struct.pack("<BH", kind, k) + name)  # noqa: E731
    k = lib.send("OLD NAME THAT IS LONG", ST, 50, noise(200))
    before = lib.rx(15, struct.pack("<H", k))[1]
    lib.rx(30, b"\xff" + b"DRUMS")
    lib.rx(30, b"\xff" + b"BASS")
    lib.rx(30, b"\x02" + b"KICKS")
    assert lib.rx(77, struct.pack("<HB", k, 4))[0] == 0                    # the sample into DRUMS/KICKS
    assert rename(0, k, b"NEW") == (0, b"")
    assert rename(1, 2, b"PERCUSSION") == (0, b"")
    assert rename(1, 4, b"K" * 30) == (0, b"")                             # inside a folder: 30 letters
    for _ in range(2):                                                     # in RAM, then from the +Drive
        assert long_pages(lib, 0)[0] == [(k, 50, 4, ST, "NEW")]
        assert long_pages(lib, 1)[0] == [(0, 255, "INCOMING"), (1, 255, "RECORDED"), (2, 255, "PERCUSSION"), (3, 255, "BASS"), (4, 2, "K" * 30)]
        again(lib)
    after = lib.rx(15, struct.pack("<H", k))[1]
    assert after[:2 + 13] == before[:2 + 13] and after[2 + 16:2 + 24] == before[2 + 16:2 + 24]
    assert rename(0, k, b"S" * 35)[0] == 0 and rename(1, 3, b"T" * 31)[0] == 0      # the longest each
    kept = long_pages(lib, 0)[0], long_pages(lib, 1)[0]
    for bad in ((0, 0xFFFF, b""), (0, k, b""), (0, k + 1, b"NONE"), (0, k, b"S" * 36), (0, 0xFFFF, b"X"),
                (1, 0, b"IN"), (1, 1, b"REC"), (1, 5, b"NONE"), (1, 224, b"X"), (1, 0xFFFF, b"X"), (1, 2, b"T" * 31),
                (1, 4, b"K" * 31), (1, 3, b"T" * 32), (1, 2, b""), (2, 2, b"X")):
        assert rename(*bad)[0] == 1, bad
    assert (long_pages(lib, 0)[0], long_pages(lib, 1)[0]) == kept


def folder(lib, name: str, parent: int = 0xFF) -> int:
    st, r = lib.rx(30, bytes([parent]) + name.encode())
    return r[0] if st == 0 else -1


def test_224_folders_and_what_an_older_build_finds(lib_of):
    lib = lib_of(0)
    assert struct.unpack_from("<I", lib.rx(16)[1], 20)[0] == 224
    k = lib.send("ONE", MONO, 4, noise(8))
    low = [folder(lib, f"F{f}") for f in range(2, 128)]
    assert low == list(range(2, 128))
    before = lib.disk(0x6FF800, 5)
    high = [folder(lib, f"F{f}", 0xFF if f < 200 else 199) for f in range(128, 224)]
    assert high == list(range(128, 224)) and folder(lib, "ONE MORE") == -1
    assert lib.disk(0x6FF800, 5) == before and before[8:12] == struct.pack("<I", 128)     # an older build's header: as it was
    inside = folder(lib, "F199"), folder(lib, "F223", 199)
    assert inside == (199, 223)
    assert lib.rx(77, struct.pack("<HB", k, 223))[0] == 0
    e = lib.rx(15, struct.pack("<H", k))[1][2:]
    assert e[13] == 0 and e[14] == 223                                      # (an older build: INCOMING, and its sectors taken)
    again(lib)
    pages = {f[0]: f for f in long_pages(lib, 1)[0]}
    assert len(pages) == 224 and [pages[f][1] for f in (199, 200, 223)] == [0xFF, 199, 199]
    assert [s[2] for s in long_pages(lib, 0)[0]] == [223]
    assert lib.rx(26, bytes([223]))[0] == 1                                 # it holds a sample
    for f in (5, 0):
        assert lib.rx(77, struct.pack("<HB", k, f))[0] == 0
        assert lib.rx(15, struct.pack("<H", k))[1][2:][13:15] == bytes([f, 0])
    assert lib.rx(26, bytes([223]))[0] == 0 and folder(lib, "NEW") == 223


def test_off_mono_is_as_before_and_the_list_too(lib_of):
    u = lib_of(0)
    k = u.send("M", MONO, 777, noise(1554))
    assert u.entry(k)["sectors"] == 4 and len(u.rx(21, struct.pack("<H", 0))[1]) == 128


def test_the_switch_and_what_the_tree_records(monkeypatch, tmp_path):
    from dnfw import switches
    monkeypatch.delenv("DN2_STEREO", raising=False)
    code = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
    assert pages.stereo_on() is switches.recorded("DN2_STEREO") is ("stereo" in code)
    monkeypatch.setattr(switches, "RECORDS", {"DN2_STEREO": (tmp_path / "code.json", "stereo")})
    assert not pages.stereo_on()                             # nothing generated yet
    for text, on in (("{}", False), ('{"stereo": true}', True)):
        (tmp_path / "code.json").write_text(text)
        assert pages.stereo_on() is on
    for v, on in (("0", False), ("", True), ("1", True)):       # empty: as unset
        monkeypatch.setenv("DN2_STEREO", v)
        assert pages.stereo_on() is on
    assert re.search(r"#define FMT_ST (\d)u", (ROOT / "csrc/sampler/frame.h").read_text())[1] == str(SM.FMT_I16S)
