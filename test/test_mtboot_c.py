"""Multitone's boot check of the working project and the +Drive stamps after stock's writes (csrc/mtdata/boot.c),
compiled for the host with the record's C and driven through ctypes, the +Drive a Python dict behind the read and
write callbacks: stock's bank choice mirrored (bank A's header first, then B), a stamp counts only when its tie is
the current bank, every read failure or bad stamp is a normal boot, the slot stamp ties to the slot's first sector."""

from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess
import zlib

import pytest

from test_mtdata_c import STOCK, STOCK_DESC, WISHES, WISHES_DESC, Self, Uses, body, self_of

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "mtdata"
BANK_A, BANK_B, STAMP_WS = 0x40000, 0x48000, 0x4D8001
OK, NOT_LISTED, MUST, TYPES = 0, 1, 2, 3

READ = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8))
WRITE = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8))


class Io(ctypes.Structure):
    _fields_ = [("read", READ), ("write", WRITE)]


@pytest.fixture(scope="module")
def mt(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("mtboot") / "libmtboot.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{SRC}",
                        str(SRC / "record.c"), str(SRC / "stamp.c"), str(SRC / "boot.c"), str(SRC / "slotchk.c"),
                        "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    for name in ("mt_ws_current", "mt_ws_next", "mt_ksec_build", "mt_crc32"):
        getattr(L, name).restype = ctypes.c_uint32
    return L


class Drive:
    """the +Drive: sector -> 512 B; FAIL: sectors whose read fails"""

    def __init__(self, sectors=None, fail=()):
        self.s = dict(sectors or {})
        self.fail = set(fail)
        self.writes = []

        def rd(sector, buf):
            if sector in self.fail:
                return -1
            ctypes.memmove(buf, self.s.get(sector, bytes(512)), 512)
            return 0

        def wr(sector, buf):
            self.s[sector] = ctypes.string_at(buf, 512)
            self.writes.append(sector)
            return 0
        self.io = Io(READ(rd), WRITE(wr))


def header(extra: bytes = b"\x00" * 16, words: int = 12) -> bytes:
    """a bank's first sector as stock 1.12 writes it (0x400bb632): 'COKi', the sum, then its words from +8"""
    body_ = struct.pack(">II", 0x42, words * 4 - 8) + extra
    body_ = body_.ljust(words * 4, b"\x00")
    total = sum((w ^ (k + 1)) for k, w in enumerate(struct.unpack(f">{words}I", body_))) & 0xFFFFFFFF
    return (b"COKi" + struct.pack(">I", total) + body_).ljust(512, b"\xAA")


def uses(mt, types=()):
    u = Uses()
    mt.mt_uses_clear(ctypes.byref(u))
    for t in types:
        mt.mt_uses_type(ctypes.byref(u), t)
    return u


def ksec(mt, me: bytes, types=()) -> bytes:
    out = (ctypes.c_uint8 * 96)()
    n = mt.mt_ksec_build(out, 96, me, ctypes.byref(uses(mt, types)))
    assert n > 0
    return bytes(out[:n])


def ws_stamp(mt, bank: int, me: bytes, types=()) -> bytes:
    k = ksec(mt, me, types)
    sec = (ctypes.c_uint8 * 512)()
    assert mt.mt_ws_claim(sec, bank, k, len(k), None) == 0
    return bytes(sec)


def check(mt, desc: bytes, drive: Drive):
    s, keep = self_of(mt, desc)
    buf, last, bank = (ctypes.c_uint8 * 512)(), (ctypes.c_uint8 * 40)(), ctypes.c_uint32()
    v = mt.mt_boot_check(ctypes.byref(s), ctypes.byref(drive.io), buf, last, ctypes.byref(bank))
    return v, bytes(last), bank.value


def test_stock_header_check(mt):
    h = header()
    assert mt.mt_ws_header_ok(h) == 1
    for at in (0, 4, 8, 13, 20):
        bad = bytearray(h)
        bad[at] ^= 1
        assert mt.mt_ws_header_ok(bytes(bad)) == 0, at
    assert mt.mt_ws_header_ok(header(words=63)) == 0          # the length word past 240: refused as stock refuses it


def test_the_bank_stock_chooses(mt):
    buf = (ctypes.c_uint8 * 512)()
    a, b = header(b"A" * 16), header(b"B" * 16)
    assert mt.mt_ws_current(ctypes.byref(Drive({BANK_A: a, BANK_B: b}).io), buf) == BANK_A   # A first
    zeroed = b"\x00" + a[1:]                                                                  # A's first byte zeroed
    assert mt.mt_ws_current(ctypes.byref(Drive({BANK_A: zeroed, BANK_B: b}).io), buf) == BANK_B
    assert mt.mt_ws_current(ctypes.byref(Drive({}).io), buf) == 0
    assert mt.mt_ws_current(ctypes.byref(Drive({BANK_B: b}, fail={BANK_A}).io), buf) == 0   # a failed read: none
    assert mt.mt_ws_next(BANK_A) == BANK_B and mt.mt_ws_next(BANK_B) == BANK_A and mt.mt_ws_next(0) == BANK_A


def test_unstamped_opens_everywhere(mt):
    d = Drive({BANK_A: header()})
    assert check(mt, WISHES_DESC, d)[0] == OK
    v, last, bank = check(mt, STOCK_DESC, d)
    assert v == OK and bank == BANK_A and last == STOCK


def test_a_stamp_counts_only_on_its_bank(mt):
    stamp_b = ws_stamp(mt, BANK_B, WISHES, (0, 50))
    on = Drive({BANK_A: b"\x00" * 512, BANK_B: header(), STAMP_WS: stamp_b})          # Wishes' power-off wrote B
    v, last, bank = check(mt, STOCK_DESC, on)
    assert (v, last, bank) == (NOT_LISTED, WISHES, BANK_B)
    assert check(mt, WISHES_DESC, on)[0] == OK
    off = Drive({BANK_A: header(), BANK_B: header(), STAMP_WS: stamp_b})               # it never wrote: A current
    assert check(mt, STOCK_DESC, off)[0] == OK


def test_types_and_must(mt):
    other = body(9, (1, 0), "Someone", "Other")
    d = Drive({BANK_A: header(), STAMP_WS: ws_stamp(mt, BANK_A, other, (0,))})
    assert check(mt, WISHES_DESC, d)[0] == NOT_LISTED
    newer_types = Drive({BANK_A: header(), STAMP_WS: ws_stamp(mt, BANK_A, WISHES, (0, 61))})
    assert check(mt, WISHES_DESC, newer_types)[0] == TYPES        # a type this build runs no engine for


@pytest.mark.parametrize("what", ["crc", "magic", "length", "tie", "erased", "zero", "readfail", "bankfail"])
def test_hostile_stamps_boot_normally(mt, what):
    good = bytearray(ws_stamp(mt, BANK_A, WISHES, (0, 50)))
    sectors = {BANK_A: header(), STAMP_WS: bytes(good)}
    fail = set()
    if what == "crc":
        good[20] ^= 1
    elif what == "magic":
        good[0] ^= 1
    elif what == "length":
        good[6:8] = struct.pack(">H", 0xFFFF)
    elif what == "tie":
        good[8:12] = struct.pack(">I", BANK_B)
    elif what == "erased":
        good = bytearray(b"\xFF" * 512)
    elif what == "zero":
        good = bytearray(512)
    elif what == "readfail":
        fail = {STAMP_WS}
    elif what == "bankfail":
        fail = {BANK_A}
    sectors[STAMP_WS] = bytes(good)
    assert check(mt, STOCK_DESC, Drive(sectors, fail))[0] == OK


def test_the_slot_stamp(mt):
    first = bytes(range(256)) * 2
    d = Drive({(5 + 11) * 0x8000: first, 0x50000: b"T" * 512})
    k = ksec(mt, WISHES, (50,))
    buf = (ctypes.c_uint8 * 512)()
    assert mt.mt_slot_stamp(ctypes.byref(d.io), 5, buf, k, len(k)) == 0
    sec = d.s[0x4D8002 + 5]
    assert sec[:4] == b"MTWS" and struct.unpack_from(">I", sec, 8)[0] == zlib.crc32(first)
    p, n = ctypes.c_void_p(), ctypes.c_uint32()
    assert mt.mt_stamp_read(sec, zlib.crc32(first), ctypes.byref(p), ctypes.byref(n)) == 1
    assert ctypes.string_at(p, n.value) == k
    assert mt.mt_slot_stamp(ctypes.byref(d.io), 128, buf, k, len(k)) == 0              # the temp slot, at 0x50000
    assert struct.unpack_from(">I", d.s[0x4D8002 + 128], 8)[0] == zlib.crc32(b"T" * 512)
    assert mt.mt_slot_stamp(ctypes.byref(d.io), 129, buf, k, len(k)) == -1
    assert mt.mt_slot_stamp(ctypes.byref(Drive(fail={16 * 0x8000}).io), 5, buf, k, len(k)) == -1


def test_ksec_is_last_and_uses(mt):
    k = ksec(mt, WISHES, (0, 50))
    t1, n1 = struct.unpack_from(">HH", k, 0)
    assert (t1, n1) == (3, 40) and k[4:44] == WISHES
    t2, n2 = struct.unpack_from(">HH", k, 44)
    assert t2 == 4 and n2 == 16 and len(k) == 48 + 16
