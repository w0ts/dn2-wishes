"""Multitone's project stamp on Wishes' side (csrc/wishes/stampw.c, item.c's settings SAVE), compiled for the host
with the record's C (csrc/wishes, csrc/mtdata): every settings save stamps the kernel's section (PID, MADE, LAST,
USES), a second save with nothing changed keeps the link, another firmware's section is kept, a record this build
must not edit is left alone. The descriptor is the one dnfw.multitone.mtfw makes for a build."""

from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess

import pytest

from dnfw.multitone import identity as I
from dnfw.multitone import mtfw
from test_wishes_c import HARNESS, HOST_H, ROOT, SRC, cell_bytes, settle, spell, wide_parts, xxh32

KIT0, SETTINGS = 0x10000000, 0x20000000
MT = ROOT / "csrc" / "mtdata"
W_V2, W_LOCKED = 0x40, 0x10
RUN = frozenset([*range(0, 7), *range(8, 14), *range(17, 21), *range(50, 57)])

MEM = r"""
static unsigned char kits[129u * 23921u], settings_mem[738];
u8 host_mt_desc[2048];
u32 host_mt_desc_bytes = 0;
const unsigned char *host_mem(unsigned a)
{
    static unsigned char z[1200];
    if (a >= 0x10000000u && a < 0x10000000u + sizeof kits) return kits + (a - 0x10000000u);
    if (a >= 0x20000000u && a < 0x20000000u + sizeof settings_mem) return settings_mem + (a - 0x20000000u);
    return z;
}
unsigned char *host_kits(void) { return kits; }
"""
EXTRA_H = """
extern const unsigned char *host_mem(unsigned a);
#define WISH_MEM(a) host_mem(a)
#define WISH_KIT0 0x10000000u
#undef WISH_LIVE_TYPE
#define WISH_LIVE_TYPE(live) host_mem((live) + 0xDEu)[0]           /* the kits' bytes, not HARNESS's table of types */
"""


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("stampw")
    (d / "host.h").write_text(HOST_H + EXTRA_H)
    (d / "harness.c").write_text(HARNESS + MEM)
    out = d / "libstampw.so"
    srcs = [SRC / "table.c", SRC / "tlv.c", SRC / "store.c", SRC / "wide.c", SRC / "item.c", SRC / "stampw.c",
            MT / "record.c", MT / "stamp.c", MT / "wtype.c"]
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-DWISH_HOST",
                        "-include", str(d / "host.h"), f"-I{SRC}", *map(str, srcs), str(d / "harness.c"), "-o",
                        str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    L.wish_find.restype = ctypes.c_void_p
    L.host_kits.restype = ctypes.POINTER(ctypes.c_uint8)
    L.host_disk.restype = ctypes.POINTER(ctypes.c_uint8)
    return L


def set_desc(lib, version="0.72.1"):
    blob = mtfw.descriptor(version, RUN).pack()
    buf = (ctypes.c_uint8 * 2048).in_dll(lib, "host_mt_desc")
    for k, b in enumerate(blob):
        buf[k] = b
    ctypes.c_uint32.in_dll(lib, "host_mt_desc_bytes").value = len(blob)


@pytest.fixture()
def w(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    for name in ("wish_stamps", "wish_stamp_skips"):
        ctypes.c_uint32.in_dll(lib, name).value = 0
    set_desc(lib)
    kits = lib.host_kits()
    for k in range(129 * 23921):
        kits[k] = 0
    for n, t, ty in ((0, 0, 1), (0, 1, 50), (3, 5, 55)):            # WAVETONE, JUNO, PLAITS
        kits[23921 * n + 52 + 1163 * t + 0xDE] = ty
    return lib


def settings_save(lib) -> bytearray:
    stored = bytearray(1024)
    lib.wish_settings_save((ctypes.c_uint8 * 1024).from_buffer(stored), ctypes.c_uint32(SETTINGS))
    return stored


def entry(lib):
    p = lib.wish_find(ctypes.c_uint32(SETTINGS))
    if not p:
        return None
    b = ctypes.string_at(p, 12 + 488)
    h0, h1, n, flags = struct.unpack_from("<IIHB", b)
    return n, flags, b[12:12 + n]


def sections(rec: bytes) -> dict[int, dict[int, bytes]]:
    out, k = {}, 0
    while k < len(rec):
        t, n = struct.unpack_from(">HH", rec, k)
        inner, j = {}, k + 4
        while j < k + 4 + n:
            tt, nn = struct.unpack_from(">HH", rec, j)
            inner[tt] = rec[j + 4:j + 4 + nn]
            j += 4 + nn
        out[t] = inner
        k += 4 + n
    return out


def wishes_body(version="0.72.1") -> bytes:
    return mtfw.descriptor(version, RUN).identity.pack()


def test_the_first_save_stamps_the_project(w):
    stored = settings_save(w)
    n, flags, rec = entry(w)
    assert flags & W_V2 and stored[544:546] == b"W\x02"
    k = sections(rec)[1]
    assert set(k) == {1, 2, 3, 4} and len(k[1]) == 8
    assert k[2] == k[3] == wishes_body()
    types = int.from_bytes(k[4][:16], "big")
    assert {t for t in range(128) if types >> (127 - t) & 1} == {0, 1, 50, 55}
    assert u32(w, "wish_stamps") == 1


def test_a_wide_sound_is_not_in_uses_as_a_type_of_ours(w):
    """(2026-12-18) kit 1's track 2 (type 50) from a wide stored byte: 50 is this build's "unknown machine", not JUNO's"""
    stored = bytearray(359)
    stored[244] = 0xC1
    w.wish_load(ctypes.c_uint32(KIT0 + 52 + 1163), (ctypes.c_uint8 * 359).from_buffer(stored))
    settings_save(w)
    types = int.from_bytes(sections(entry(w)[2])[1][4][:16], "big")
    assert {t for t in range(128) if types >> (127 - t) & 1} == {0, 1, 55}


def test_the_wide_machines_are_listed(w):
    """(2026-12-18) WUSES: the machines on a slot (no USES bit for 64..) and those no lamp has, by their records"""
    w.host_no_lamps()
    w.host_lamp(0x2005, 300)
    w.host_kits()[52 + 1163 * 3 + 0xDE] = 64
    stored, _rec, cell = wide_parts(7, 2)
    h0 = int.from_bytes(stored[44:46], "big") << 16 | int.from_bytes(stored[52:54], "big")
    ctypes.memmove(ctypes.addressof(w.host_disk().contents) + 512 * (h0 % 92160), cell, 512)
    w.host_kits()[52 + 1163 * 4 + 0xDE] = 50
    w.wish_load(ctypes.c_uint32(KIT0 + 52 + 1163 * 4), (ctypes.c_uint8 * 359).from_buffer(stored))
    settle(w, 2)
    settings_save(w)
    k = sections(entry(w)[2])[1]
    body = wishes_body()
    assert k[5] == body[:2] + body[4:8] + struct.pack(">H4H", 2, 7, 2, 0x2005, 300)
    types = int.from_bytes(k[4][:16], "big")
    assert {t for t in range(128) if types >> (127 - t) & 1} == {0, 1, 50, 55}
    w.host_no_lamps()
    assert w.wish_wide_runs(0x2005, 300) and not w.wish_wide_runs(7, 2)


def u32(lib, name):
    return ctypes.c_uint32.in_dll(lib, name).value


def test_a_second_save_with_nothing_changed_keeps_the_link(w):
    a = settings_save(w)
    b = settings_save(w)
    assert a[544:558] == b[544:558]


def test_pid_and_made_are_kept_and_last_follows(w):
    first = sections(entry(w)[2] if settings_save(w) else b"")[1]
    set_desc(w, "0.73")
    settings_save(w)
    k = sections(entry(w)[2])[1]
    assert k[1] == first[1] and k[2] == first[2] and k[3] == wishes_body("0.73")


def test_our_settings_fields_and_a_foreign_section_are_kept(w):
    settings_save(w)
    p = ctypes.c_void_p(w.wish_find(ctypes.c_uint32(SETTINGS)))
    assert w.wish_rec_put(p, 3, 0x10, b"ours", 4) > 0
    assert w.wish_rec_put(p, 9, 0x01, b"theirs", 6) > 0
    settings_save(w)
    s = sections(entry(w)[2])
    assert s[3] == {0x10: b"ours"} and s[9] == {0x01: b"theirs"}
    uses = s[1][4][16:]
    assert struct.unpack(f">{len(uses) // 2}H", uses) == (3, 9)


def test_a_locked_settings_record_is_not_stamped(w):
    rec = spell({0x8009: spell({1: b"must"}), 3: spell({0x10: b"r"})})
    h0 = xxh32(rec, 0x57495348)
    disk = w.host_disk()
    cell = cell_bytes(rec)
    for k in range(512):
        disk[512 * (h0 % 92160) + k] = cell[k]
    h1 = xxh32(rec, 0x4E324D58)
    seed = 0x5702 ^ h0 ^ (((h1 << 7) | (h1 >> 25)) & 0xFFFFFFFF) ^ (len(rec) << 16)
    x = xxh32(b"", seed & 0xFFFFFFFF)
    link = b"W\x02" + h0.to_bytes(4, "big") + h1.to_bytes(4, "big") + len(rec).to_bytes(2, "big")
    stored = bytearray(1024)
    stored[544:558] = link + ((x ^ (x >> 16)) & 0xFFFF).to_bytes(2, "big")
    w.wish_settings_load(ctypes.c_uint32(SETTINGS), (ctypes.c_uint8 * 1024).from_buffer(stored))
    settle(w, 2)
    assert entry(w)[1] & W_LOCKED
    out = settings_save(w)
    assert out[544:558] == stored[544:558] and u32(w, "wish_stamps") == 0   # carried, never edited


def test_a_descriptor_that_does_not_check_stamps_nothing(w):
    ctypes.c_uint32.in_dll(w, "host_mt_desc_bytes").value = 10
    stored = settings_save(w)
    assert entry(w) is None and stored[544:558] == bytes(14) and u32(w, "wish_stamp_skips") == 1


def test_the_descriptor_is_the_registrys(w):
    d = I.parse(mtfw.descriptor("0.72.1", RUN).pack())
    assert (d.identity.number, d.identity.brand, d.identity.name) == (3, "w0ts", "Wishes")
    assert d.own_types == (50, 62) and any(o.takes(d.identity) for o in d.opens)
