"""The working project's stamp kept across a restart (csrc/mtdata/boot.c, 2026-12-10), compiled for the host with the
record's C and driven through ctypes, the +Drive a Python dict behind the read and write callbacks.

Measured on the DN2: Wishes -> RIFT by PICK + RESTART (no power-off write). Wishes' session had claimed the bank its
power-off would write (A) over the one stamp that said who wrote the current bank (B), so RIFT found no stamp for B
and opened Wishes' project as stock's own (mt112_state 1, verdict 0, bank 0x48000). Now every claim carries the
current bank's stamp in the sector's second half, and the boot check reads it there when the first half's tie is not
the current bank."""

from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess
import zlib

import pytest

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "mtdata"
BANK_A, BANK_B, STAMP_WS, HALF = 0x40000, 0x48000, 0x4D8001, 256
OK, NOT_LISTED = 0, 1

READ = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8))
WRITE = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8))


class Io(ctypes.Structure):
    _fields_ = [("read", READ), ("write", WRITE)]


class Self(ctypes.Structure):
    _fields_ = [("id", ctypes.c_void_p), ("opens", ctypes.c_void_p), ("n_opens", ctypes.c_uint32),
                ("types_run", ctypes.c_void_p), ("number", ctypes.c_uint32)]


class Uses(ctypes.Structure):
    _fields_ = [("types", ctypes.c_uint8 * 16), ("sec", ctypes.c_uint16 * 32), ("n", ctypes.c_uint32)]


def body(number: int, version: tuple[int, ...], brand: str, name: str) -> bytes:
    v = list(version) + [0] * (4 - len(version))
    return struct.pack(">HHBBBB16s16s", number, 0, *v, brand.encode(), name.encode())


def descriptor(me: bytes, opens: list[tuple[str, str, tuple, tuple]], types: set[int], own: tuple[int, int]) -> bytes:
    bits = sum(1 << (127 - t) for t in types)

    def ver(v: tuple) -> int:
        v = list(v) + [0] * (4 - len(v))
        return v[0] << 24 | v[1] << 16 | v[2] << 8 | v[3]
    blob = (me + struct.pack(">BBH16sHH", own[0], own[1], 0, bits.to_bytes(16, "big"), len(opens), 0)
            + b"".join(struct.pack(">16s16sII8x", b.encode(), n.encode(), ver(lo), ver(hi)) for b, n, lo, hi in opens))
    head = b"MTFW" + struct.pack(">HH", 1, 8 + len(blob) + 4) + blob
    return head + struct.pack(">I", zlib.crc32(head))


STOCK_OPEN = ("Elektron", "DN2", (1, 0), (1, 12))
WISHES = body(3, (1, 0, 1), "w0ts", "Wishes")
RIFT = body(4, (0, 54), "w0ts", "RIFT")
WISHES_DESC = descriptor(WISHES, [STOCK_OPEN, ("w0ts", "Wishes", (0, 1), (1, 0, 1))],
                         {*range(5), *range(50, 63)}, (50, 62))
RIFT_DESC = descriptor(RIFT, [STOCK_OPEN, ("w0ts", "RIFT", (0, 1), (0, 54))], {*range(5), *range(35, 48)}, (35, 49))


@pytest.fixture(scope="module")
def mt(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("mtkeep") / "libmtkeep.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{SRC}",
                        str(SRC / "record.c"), str(SRC / "stamp.c"), str(SRC / "boot.c"), str(SRC / "slotchk.c"),
                        "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    lib = ctypes.CDLL(str(out))
    for name in ("mt_ws_current", "mt_ws_next", "mt_ksec_build"):
        getattr(lib, name).restype = ctypes.c_uint32
    return lib


class Drive:
    def __init__(self, sectors: dict | None = None):
        self.s = dict(sectors or {})

        def rd(sector, buf):
            ctypes.memmove(buf, self.s.get(sector, bytes(512)), 512)
            return 0

        def wr(sector, buf):
            self.s[sector] = ctypes.string_at(buf, 512)
            return 0
        self.io = Io(READ(rd), WRITE(wr))


def header() -> bytes:
    """a bank's first sector as stock 1.12 writes it: 'COKi', the sum, then its words from +8"""
    words = 12
    body_ = struct.pack(">II", 0x42, words * 4 - 8).ljust(words * 4, b"\x00")
    total = sum((w ^ (k + 1)) for k, w in enumerate(struct.unpack(f">{words}I", body_))) & 0xFFFFFFFF
    return (b"COKi" + struct.pack(">I", total) + body_).ljust(512, b"\xAA")


class Session:
    """one firmware's session, as boot112.c runs it: the boot check (with mt_ws_keep), then its claim (ws_refresh)"""

    def __init__(self, mt, desc: bytes, me: bytes, types: tuple[int, ...]):
        self.mt, self.me, self.types = mt, me, types
        self._desc = ctypes.create_string_buffer(desc, len(desc))
        self.s = Self()
        assert mt.mt_desc_self(self._desc, len(desc), ctypes.byref(self.s)) == 0
        self.keep = (ctypes.c_uint8 * HALF)()

    def boot(self, drive: Drive) -> tuple[int, int]:
        buf, last, bank = (ctypes.c_uint8 * 512)(), (ctypes.c_uint8 * 40)(), ctypes.c_uint32()
        v = self.mt.mt_boot_check(ctypes.byref(self.s), ctypes.byref(drive.io), buf, last, ctypes.byref(bank))
        self.mt.mt_ws_keep(buf, bank.value, self.keep)
        self.bank = bank.value
        return v, bank.value

    def ksec(self) -> bytes:
        u = Uses()
        self.mt.mt_uses_clear(ctypes.byref(u))
        for t in self.types:
            self.mt.mt_uses_type(ctypes.byref(u), t)
        out = (ctypes.c_uint8 * 96)()
        n = self.mt.mt_ksec_build(out, 96, self.me, ctypes.byref(u))
        assert n > 0
        return bytes(out[:n])

    def claim(self, drive: Drive) -> None:
        k = self.ksec()
        sec = (ctypes.c_uint8 * 512)()
        assert self.mt.mt_ws_claim(sec, self.mt.mt_ws_next(self.bank), k, len(k), self.keep) == 0
        drive.s[STAMP_WS] = bytes(sec)


def power_off(drive: Drive, written: int) -> None:
    """stock's power-off write: WRITTEN becomes the current bank (the other one's first byte zeroed)"""
    other = BANK_B if written == BANK_A else BANK_A
    drive.s[written] = header()
    drive.s[other] = b"\x00" + drive.s.get(other, bytes(512))[1:]


def wishes(mt):
    return Session(mt, WISHES_DESC, WISHES, (0, 50))


def rift(mt):
    return Session(mt, RIFT_DESC, RIFT, (0, 35))


def written_by_wishes(mt) -> Drive:
    """Wishes' session claimed A and its power-off wrote A"""
    d = Drive({BANK_B: header()})
    w = wishes(mt)
    assert w.boot(d) == (OK, BANK_B)
    w.claim(d)
    power_off(d, BANK_A)
    return d


def test_a_power_off_write_holds_as_before(mt):
    d = written_by_wishes(mt)
    assert rift(mt).boot(d) == (NOT_LISTED, BANK_A)


def test_the_measured_case_wishes_restart_rift_is_held(mt):
    """Wishes' project in A; Wishes boots again (a restart), claims B, restarts with no power-off write: RIFT must hold
    A (before: the claim's tie B was the only stamp, A read as stock's own and opened)"""
    d = written_by_wishes(mt)
    w = wishes(mt)
    assert w.boot(d) == (OK, BANK_A)
    w.claim(d)
    sec = d.s[STAMP_WS]
    assert struct.unpack_from(">I", sec, 8)[0] == BANK_B                  # the claim, first half, as every reader reads
    assert sec[HALF:HALF + 4] == b"MTWS" and struct.unpack_from(">I", sec, HALF + 8)[0] == BANK_A
    assert rift(mt).boot(d) == (NOT_LISTED, BANK_A)
    assert wishes(mt).boot(d) == (OK, BANK_A)                            # its own project, still its own


def test_restarts_in_a_row_keep_it(mt):
    """Wishes' A; RIFT held (it claims nothing while held), Wishes again, RIFT again: every RIFT boot is held"""
    d = written_by_wishes(mt)
    for _ in range(3):
        r = rift(mt)
        assert r.boot(d) == (NOT_LISTED, BANK_A)
        w = wishes(mt)
        assert w.boot(d) == (OK, BANK_A)
        w.claim(d)
    assert rift(mt).boot(d) == (NOT_LISTED, BANK_A)


def test_a_released_hold_carries_the_other_firmwares_stamp(mt):
    """RIFT held Wishes' A, the user answered NEW: RIFT claims B and carries Wishes' A; a restart back to Wishes opens
    A as its own, and RIFT after another restart is held again"""
    d = written_by_wishes(mt)
    r = rift(mt)
    assert r.boot(d) == (NOT_LISTED, BANK_A)
    r.claim(d)
    sec = d.s[STAMP_WS]
    assert sec[12 + 4:12 + 4 + 40] == RIFT and sec[HALF + 16:HALF + 16 + 40] == WISHES
    assert wishes(mt).boot(d) == (OK, BANK_A)
    assert rift(mt).boot(d) == (NOT_LISTED, BANK_A)
    power_off(d, BANK_B)                                                 # RIFT's session wrote B after all
    assert rift(mt).boot(d) == (OK, BANK_B)
    assert wishes(mt).boot(d) == (NOT_LISTED, BANK_B)


def test_the_first_half_wins_when_it_ties_the_current_bank(mt):
    d = written_by_wishes(mt)
    r = rift(mt)
    r.boot(d)
    r.claim(d)                                                           # RIFT claims B, Wishes' A kept
    power_off(d, BANK_B)
    r2 = rift(mt)
    assert r2.boot(d) == (OK, BANK_B)
    r2.claim(d)                                                          # RIFT claims A, carries its own B
    sec = d.s[STAMP_WS]
    assert struct.unpack_from(">I", sec, 8)[0] == BANK_A and sec[HALF + 16:HALF + 16 + 40] == RIFT
    assert struct.unpack_from(">I", sec, HALF + 8)[0] == BANK_B           # Wishes' old stamp of A dropped


def test_an_old_writer_zeroes_the_second_half(mt):
    """a firmware built before this writes the whole sector (mt_stamp_sector): its claim alone, as before"""
    d = written_by_wishes(mt)
    w = wishes(mt)
    w.boot(d)
    k = w.ksec()
    sec = (ctypes.c_uint8 * 512)()
    assert mt.mt_stamp_sector(sec, BANK_B, k, len(k)) == 0
    d.s[STAMP_WS] = bytes(sec)
    assert bytes(sec)[HALF:] == bytes(HALF)
    assert rift(mt).boot(d) == (OK, BANK_A)                              # unstamped, as every build before this


@pytest.mark.parametrize("what", ["crc", "length", "tie", "magic"])
def test_a_hostile_second_half_is_not_read(mt, what):
    d = written_by_wishes(mt)
    w = wishes(mt)
    w.boot(d)
    w.claim(d)
    sec = bytearray(d.s[STAMP_WS])
    if what == "crc":
        sec[HALF + 20] ^= 1
    elif what == "length":
        sec[HALF + 6:HALF + 8] = struct.pack(">H", HALF - 15)            # its CRC would lie past the half
    elif what == "tie":
        sec[HALF + 8:HALF + 12] = struct.pack(">I", BANK_B)
    elif what == "magic":
        sec[HALF] ^= 1
    d.s[STAMP_WS] = bytes(sec)
    assert rift(mt).boot(d) == (OK, BANK_A)                              # unstamped, as before


def test_keep_takes_only_the_banks_stamp(mt):
    d = written_by_wishes(mt)
    keep = (ctypes.c_uint8 * HALF)(*([0xEE] * HALF))
    assert mt.mt_ws_keep(d.s[STAMP_WS], BANK_B, keep) == 0 and bytes(keep) == bytes(HALF)
    assert mt.mt_ws_keep(d.s[STAMP_WS], 0, keep) == 0
    assert mt.mt_ws_keep(d.s[STAMP_WS], BANK_A, keep) == 1 and bytes(keep) == d.s[STAMP_WS][:HALF]


def test_a_claim_with_no_room_keeps_nothing(mt):
    d = written_by_wishes(mt)
    w = wishes(mt)
    w.boot(d)
    big = bytes(250)
    sec = (ctypes.c_uint8 * 512)()
    assert mt.mt_ws_claim(sec, BANK_B, big, len(big), w.keep) == 0
    assert bytes(sec)[12 + 250 + 4:] == bytes(512 - 266) and WISHES not in bytes(sec)   # (the claim runs past the half)
    assert mt.mt_ws_claim(sec, BANK_B, w.ksec(), len(w.ksec()), None) == 0
    assert bytes(sec)[HALF:] == bytes(HALF)
