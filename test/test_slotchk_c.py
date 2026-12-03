"""Multitone's check of a slot project before it loads (csrc/mtdata/slotchk.c), compiled for the host: the slot's
sectors, the stamp's tie to its header, the verdict (empty, unstamped, compatible, not listed, foreign types, a stamp
whose tie or CRC is wrong), the question's first line, and the read-only set."""

from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess
import zlib

import pytest

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "mtdata"
OK, NOT_LISTED, MUST, TYPES = 0, 1, 2, 3


class Self(ctypes.Structure):
    _fields_ = [("id", ctypes.c_void_p), ("opens", ctypes.c_void_p), ("n_opens", ctypes.c_uint32),
                ("types_run", ctypes.c_void_p), ("number", ctypes.c_uint32)]


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("slotchk") / "libslotchk.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{SRC}",
                        str(SRC / "record.c"), str(SRC / "stamp.c"), str(SRC / "slotchk.c"), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    for name in ("mt_slot_sector", "mt_slot_tie"):
        getattr(L, name).restype = ctypes.c_uint32
    return L


def ident(number: int, version: str, brand: str, name: str) -> bytes:
    parts = [int(x) for x in version.split(".")] + [0, 0, 0]
    v = parts[0] << 24 | parts[1] << 16 | parts[2] << 8 | parts[3]
    return struct.pack(">HHI", number, 0, v) + brand.encode().ljust(16, b"\0") + name.encode().ljust(16, b"\0")


def opens(brand: str, name: str, lo: str, hi: str) -> bytes:
    def pv(t):
        p = [int(x) for x in t.split(".")] + [0, 0, 0]
        return p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]
    return brand.encode().ljust(16, b"\0") + name.encode().ljust(16, b"\0") + struct.pack(">II", pv(lo), pv(hi)) \
        + bytes(8)


WISHES = ident(3, "0.72", "w0ts", "Wishes")
OTHER = ident(9, "2.1.3", "Someone", "Otherfirmware")
TYPES_RUN = bytes([0xFF] * 8 + [0] * 8)                 # types 0..63


def me(keep: list) -> Self:
    lst = opens("Elektron", "DN2", "1.0", "1.12") + opens("w0ts", "Wishes", "0.1", "0.72")
    bufs = [ctypes.create_string_buffer(WISHES, len(WISHES)), ctypes.create_string_buffer(lst, len(lst)),
            ctypes.create_string_buffer(TYPES_RUN, 16)]
    keep += bufs
    return Self(ctypes.cast(bufs[0], ctypes.c_void_p), ctypes.cast(bufs[1], ctypes.c_void_p), 2,
                ctypes.cast(bufs[2], ctypes.c_void_p), 3)


def head(name: bytes = b"MYPROJECT") -> bytes:
    return (struct.pack(">II", 0xBEEFBACE, 90000) + name.ljust(16, b"\0")).ljust(512, b"\x11")


def kernel_section(last: bytes, types: tuple[int, ...] = (0, 1)) -> bytes:
    t = bytearray(16)
    for x in types:
        t[x >> 3] |= 0x80 >> (x & 7)
    fields = {1: bytes(8), 2: last, 3: last, 4: bytes(t)}
    return b"".join(struct.pack(">HH", k, len(v)) + v for k, v in sorted(fields.items()))


def stamp(ksec: bytes, tie: int, bad_crc: bool = False) -> bytes:
    body = struct.pack(">IHHI", 0x4D545753, 1, len(ksec), tie) + ksec
    crc = zlib.crc32(body) ^ (1 if bad_crc else 0)
    return (body + struct.pack(">I", crc)).ljust(512, b"\0")


def verdict(lib, h, s):
    keep: list = []
    m = me(keep)
    last = ctypes.create_string_buffer(40)
    hb = ctypes.create_string_buffer(h, 512) if h is not None else None
    sb = ctypes.create_string_buffer(s, 512) if s is not None else None
    r = lib.mt_slot_verdict(ctypes.byref(m), hb, sb, last)
    return r, last.raw


def test_sectors(lib):
    assert lib.mt_slot_sector(0) == 0x58000
    assert lib.mt_slot_sector(127) == 0x450000            # the last slot ends at 0x457FFF, stock's store end
    assert lib.mt_slot_sector(128) == 0x50000
    assert lib.mt_slot_sector(129) == 0


def test_tie_is_the_header_crc(lib):
    h = head()
    assert lib.mt_slot_tie(ctypes.create_string_buffer(h, 512)) == zlib.crc32(h)


def test_empty_and_unread_slots_load(lib):
    assert verdict(lib, None, None)[0] == OK
    assert verdict(lib, bytes(512), stamp(kernel_section(OTHER), 0))[0] == OK


def test_unstamped_project_is_stock_and_opens(lib):
    assert verdict(lib, head(), None)[0] == OK
    assert verdict(lib, head(), bytes(512))[0] == OK


def test_compatible_and_not(lib):
    h = head()
    assert verdict(lib, h, stamp(kernel_section(WISHES), zlib.crc32(h)))[0] == OK
    r, last = verdict(lib, h, stamp(kernel_section(OTHER), zlib.crc32(h)))
    assert r == NOT_LISTED and last == OTHER
    assert verdict(lib, h, stamp(kernel_section(WISHES, (0, 70)), zlib.crc32(h)))[0] == TYPES


def test_a_stamp_not_tied_or_broken_counts_as_unstamped(lib):
    h = head()
    assert verdict(lib, h, stamp(kernel_section(OTHER), zlib.crc32(h) ^ 1))[0] == OK     # stock wrote it since
    assert verdict(lib, h, stamp(kernel_section(OTHER), zlib.crc32(h), bad_crc=True))[0] == OK


def line(lib, last: bytes) -> str:
    out = ctypes.create_string_buffer(22)
    lib.mt_slot_line(ctypes.create_string_buffer(last, 40), out)
    return out.value.decode()


def test_question_line(lib):
    assert line(lib, WISHES) == "MADE WITH WISHES 0.72"
    s = line(lib, OTHER)
    assert len(s) <= 21 and s.startswith("MADE WITH OTHER") and s.endswith(" 2.1.3")


def test_read_only_set(lib):
    s = (ctypes.c_uint32 * 5)()
    for n in (0, 31, 32, 127, 128, 200):
        lib.mt_ro_mark(s, n)
    assert [n for n in range(130) if lib.mt_ro_has(s, n)] == [0, 31, 32, 127]
