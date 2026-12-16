"""The sample sidecar in C (csrc/mtdata/sidecar.c), compiled for the host, on an in-memory +Drive: its bytes against
the format (the Multitone repository's spec/sample-sidecar.md 4; with MT_KIT=<multitone>/conformance, against the
kit's own builder, mtkit/sidecar.py, too), the header written last, SIDECAR's states (6.1) and bytes (command 16), and
USED IN's search (listed, not listed, unknown: none, stale, PENDING, a broken CRC)."""

from __future__ import annotations

import ctypes
import os
import shutil
import struct
import subprocess
import sys
import zlib

import pytest

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "mtdata"
FIRST = 0x4D8100
LMAX = 64 * 512
CURRENT, NONE, STALE, EMPTY, BAD = 0, 1, 2, 3, 4


class Io(ctypes.Structure):
    _fields_ = [("read", ctypes.c_void_p), ("write", ctypes.c_void_p)]


class Head(ctypes.Structure):
    _fields_ = [(k, ctypes.c_uint32) for k in ("tie", "writer", "flags", "version", "saves", "n", "place")] \
        + [("pid", ctypes.c_char_p)]


RD = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8))


class Drive:
    def __init__(self):
        self.s, self.order = {}, []
        self.rd = RD(self._read)
        self.wr = RD(self._write)
        self.io = Io(ctypes.cast(self.rd, ctypes.c_void_p), ctypes.cast(self.wr, ctypes.c_void_p))

    def _read(self, sector, buf):
        ctypes.memmove(buf, self.s.get(sector, bytes(512)), 512)
        return 0

    def _write(self, sector, buf):
        self.s[sector] = ctypes.string_at(buf, 512)
        self.order.append(sector)
        return 0


def slot_sector(n: int) -> int:
    return (n + 11) * 0x8000 if n < 128 else 0x50000


def slot_head(words: int = 90000) -> bytes:
    return (struct.pack(">II", 0xBEEFBACE, words) + b"MYPROJECT".ljust(16, b"\0")).ljust(512, b"\x11")


def ref_build(tie, place, entries, flags=3, writer=3, version=0x01000000, saves=2, pid=b"PROJECT1") -> bytes:
    """the format as spec/sample-sidecar.md 4 writes it (the same as mtkit/sidecar.py build)"""
    n = len(entries)
    head = struct.pack(">4sHHIIHHI8sIHHB3xI16x", b"MTSP", 1, 64, 64 + 32 * n + 4, tie, writer, flags, version, pid,
                       saves, n, 32, place, 0)
    body = b"".join(struct.pack(">IIBBH20s", *e) for e in entries)
    out = head + body
    return out + struct.pack(">I", zlib.crc32(out))


def entries(n: int):
    return [((0x1000 + 2 * k) | 1, 64 + 2 * (k + 1), 0x21, 1, k, f"S{k:03d}".encode()) for k in range(n)]


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("sidecar") / "libsidecar.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{SRC}",
                        str(SRC / "stamp.c"), str(SRC / "record.c"), str(SRC / "slotchk.c"), str(SRC / "sidecar.c"),
                        "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    L.mt_sp_state.restype = ctypes.c_uint32
    L.mt_sp_cmd.restype = ctypes.c_uint32
    return L


def write(lib, d: Drive, tie, place, es, flags=3, writer=3, version=0x01000000, saves=2, pid=b"PROJECT1"):
    """as a writer does: the header and the entries into a zeroed buffer, then mt_sp_store"""
    sc = ctypes.create_string_buffer(LMAX)
    h = Head(tie, writer, flags, version, saves, len(es), place, pid)
    lib.mt_sp_head_put(sc, ctypes.byref(h))
    for i, e in enumerate(es):
        lib.mt_sp_entry_put(sc, i, *e[:5], e[5])
    return lib.mt_sp_store(ctypes.byref(d.io), sc)


def stored(d: Drive, place: int, length: int) -> bytes:
    first = FIRST + 64 * place
    return b"".join(d.s[first + k] for k in range(1 + (length - 1) // 512))[:length]


@pytest.mark.parametrize("n", [0, 1, 13, 14, 15, 30, 768])
def test_bytes_and_header_last(lib, n):
    d = Drive()
    es = entries(n)
    assert write(lib, d, 0xCAFEF00D, 5, es) == 0
    want = ref_build(0xCAFEF00D, 5, es)
    assert stored(d, 5, len(want)) == want
    nsec = 1 + (len(want) - 1) // 512
    assert d.order == [FIRST + 64 * 5 + k for k in list(range(1, nsec)) + [0]]       # rule 3: the header last
    assert d.s[FIRST + 64 * 5 + nsec - 1][len(want) - 512 * (nsec - 1):] == bytes(512 * nsec - len(want))
    kit = os.environ.get("MT_KIT")
    if kit:
        sys.path.insert(0, kit)
        from mtkit import sidecar as K
        sc = K.Sidecar(tie=0xCAFEF00D, place=5, pid=b"PROJECT1", saves=2, version=0x01000000,
                       entries=tuple(K.Entry(*e) for e in es))
        assert K.build(sc) == want


def test_names_cut_at_20(lib):
    d = Drive()
    es = [(3, 66, 1, 1, 0, b"A" * 25), (5, 68, 1, 1, 1, b"")]
    write(lib, d, 1, 0, es)
    got = stored(d, 0, 64 + 64 + 4)
    assert got[64 + 12:64 + 32] == b"A" * 20 and got[96 + 12:96 + 32] == bytes(20)


def test_refusals(lib):
    d = Drive()
    assert write(lib, d, 1, 129, []) == -1
    assert not d.order


def test_empty_sidecar_of_stock(lib):
    d = Drive()
    assert write(lib, d, 0x1234, 9, [], flags=0, writer=0, version=0x010C0000, saves=1, pid=None) == 0
    assert d.order == [FIRST + 64 * 9]
    assert stored(d, 9, 68) == ref_build(0x1234, 9, [], flags=0, writer=0, version=0x010C0000, saves=1, pid=bytes(8))


def state(lib, d, place):
    buf, n = ctypes.create_string_buffer(512), ctypes.c_uint32()
    return lib.mt_sp_state(ctypes.byref(d.io), place, buf, ctypes.byref(n)), n.value


def test_states(lib):
    d = Drive()
    assert state(lib, d, 5) == (EMPTY, 0)
    d.s[slot_sector(5)] = slot_head()
    assert state(lib, d, 5) == (NONE, 0)
    tie = zlib.crc32(slot_head())
    write(lib, d, tie, 5, entries(20))
    assert state(lib, d, 5) == (CURRENT, 64 + 20 * 32 + 4)
    d.s[slot_sector(5)] = slot_head(90001)                                  # stock wrote the slot alone
    assert state(lib, d, 5) == (STALE, 708)
    bad = bytearray(d.s[FIRST + 64 * 5])
    bad[38:40] = b"\x00\x10"                                                # E 16
    d.s[FIRST + 64 * 5] = bytes(bad)
    assert state(lib, d, 5)[0] == BAD
    d.s[slot_sector(128)] = slot_head()                                     # the temp slot
    write(lib, d, tie, 128, entries(1))
    assert state(lib, d, 128)[0] == CURRENT


@pytest.mark.parametrize("n", [1, 13, 14, 15, 46, 768])
def test_used_in_search(lib, n):
    d = Drive()
    d.s[slot_sector(2)] = slot_head()
    es = entries(n)
    write(lib, d, zlib.crc32(slot_head()), 2, es)
    sc = ctypes.create_string_buffer(LMAX)
    io = ctypes.byref(d.io)
    for e in (es[0], es[-1], es[n // 2]):
        assert lib.mt_sp_lists(io, 2, sc, e[0], e[1]) == 1
    assert lib.mt_sp_lists(io, 2, sc, es[0][0], es[0][1] + 2) == 0
    last = FIRST + 64 * 2 + (64 + 32 * n) // 512                          # the sector holding the CRC
    sec = bytearray(d.s[last])
    sec[(64 + 32 * n) % 512] ^= 1
    d.s[last] = bytes(sec)
    assert lib.mt_sp_lists(io, 2, sc, es[0][0], es[0][1]) == -1         # a broken CRC: unknown, never "listed"


def test_used_in_unknowns(lib):
    d = Drive()
    sc = ctypes.create_string_buffer(LMAX)
    io = ctypes.byref(d.io)
    d.s[slot_sector(4)] = slot_head()
    assert lib.mt_sp_lists(io, 4, sc, 3, 66) == -1                        # none
    write(lib, d, zlib.crc32(slot_head()), 4, entries(3), flags=3 | 0x08)  # PENDING
    assert lib.mt_sp_lists(io, 4, sc, 3, 66) == -1
    assert lib.mt_sp_lists(io, 4, sc, entries(3)[1][0], entries(3)[1][1]) == 1
    d.s[slot_sector(4)] = slot_head(1)
    assert lib.mt_sp_lists(io, 4, sc, entries(3)[1][0], entries(3)[1][1]) == -1     # stale


def cmd(lib, d: Drive, args: bytes):
    out, buf, st = ctypes.create_string_buffer(140), ctypes.create_string_buffer(512), ctypes.c_uint8()
    n = lib.mt_sp_cmd(ctypes.byref(d.io), args, len(args), out, buf, ctypes.byref(st))
    return st.value, out.raw[:n]


def test_sidecar_command(lib):
    d = Drive()
    assert cmd(lib, d, b"\x81\x00\x00") == (1, b"")                       # place 129
    assert cmd(lib, d, b"\x05\x00") == (1, b"")                           # short
    assert cmd(lib, d, b"\x05\x00\x00") == (0, bytes([EMPTY]) + bytes(4))
    d.s[slot_sector(5)] = slot_head()
    assert cmd(lib, d, b"\x05\x00\x00") == (0, bytes([NONE]) + bytes(4))
    es = entries(20)
    write(lib, d, zlib.crc32(slot_head()), 5, es)
    want = ref_build(zlib.crc32(slot_head()), 5, es)
    got = b""
    for off in range(0, len(want), 128):
        st, r = cmd(lib, d, bytes([5]) + struct.pack(">H", off))
        assert st == 0 and r[0] == CURRENT and struct.unpack(">I", r[1:5])[0] == len(want)
        got += r[5:]
    assert got == want
    d.s[slot_sector(5)] = slot_head(7)
    st, r = cmd(lib, d, b"\x05\x00\x00")
    assert r[0] == STALE and r[5:] == want[:128]
