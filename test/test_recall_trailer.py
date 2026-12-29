"""The recall trailer's bytes (docs/design/system/recall-records.md section 4): csrc/recall/mtrl.c, compiled for the host,
against dnfw.recall.trailer, which the host tools read it with. Every cut and every changed byte is refused by both; a
damaged trailer whose checks were made right again never makes the C read outside it (a second program, under the address
sanitizer, from blocks of exactly its size)."""

from __future__ import annotations

import ctypes
import pathlib
import random
import shutil
import struct
import subprocess
import zlib

import pytest

from dnfw.recall import trailer as T

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = [ROOT / "csrc" / "recall" / "mtrl.c", ROOT / "csrc" / "mtdata" / "record.c"]
OK, NONE, FOREIGN, NEWER, DAMAGED, OTHER_IMAGE = range(6)
REASON = {"none": NONE, "foreign": FOREIGN, "newer": NEWER, "damaged": DAMAGED, "another image": OTHER_IMAGE}

SWEEP = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "mtrl.h"
/* every byte of the trailer in FILE changed (three ways) and every cut, its lengths and checks made right again where
 * asked, read from a block of exactly its size: whatever comes out, nothing outside it is read */
static void be(mt_u8 *p, mt_u32 v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }
static void le(mt_u8 *p, mt_u32 v) { p[3] = v >> 24; p[2] = v >> 16; p[1] = v >> 8; p[0] = v; }
static unsigned used, refused;
static void read_all(const mt_u8 *src, mt_u32 n, int right)
{
    mt_u8 *t = malloc(n ? n : 1u);
    struct mrl_sec s;
    const mt_u8 *d;
    mt_u32 at = 0, k, b;
    memcpy(t, src, n);
    if (right && n >= MRL_HEAD) {
        le(t + 4, n - 8u);
        be(t + 16, n - MRL_HEAD);
        be(t + 24, mrl_crc(0, t + MRL_HEAD, n - MRL_HEAD));
    }
    if (mrl_check(t, n, 0x12345678u) != MRL_OK) {
        refused++;
        free(t);
        return;
    }
    used++;
    while (mrl_next(t, &at, &s)) {
        if (s.number == 1u)
            mrl_records(&s, &d, &b, &k);
        else if (mrl_parts_ok(&s))
            for (k = 0; k < 9u; k++)
                mrl_part_find(&s, k, &d, &b);
    }
    mrl_find(t, 0xFFFFu, &s);
    free(t);
}
int main(int argc, char **argv)
{
    static const mt_u8 X[3] = {0x01, 0x80, 0xFF};
    mt_u8 *t;
    long n;
    FILE *f = argc == 2 ? fopen(argv[1], "rb") : 0;
    if (!f) return 2;
    fseek(f, 0, SEEK_END);
    n = ftell(f);
    rewind(f);
    t = malloc(n);
    if (fread(t, 1, n, f) != (size_t)n) return 2;
    fclose(f);
    for (int right = 0; right < 2; right++) {
        for (long k = 0; k <= n; k++)
            read_all(t, k, right);
        for (long k = 0; k < n; k++)
            for (int x = 0; x < 3; x++) {
                t[k] ^= X[x];
                read_all(t, n, right);
                t[k] ^= X[x];
            }
        printf("%u %u\n", used, refused);
        used = refused = 0;
    }
    free(t);
    return 0;
}
"""


def _cc() -> str:
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    return cc


def _compile(args: list[str]) -> None:
    r = subprocess.run([_cc(), "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{ROOT / 'csrc' / 'recall'}", *args],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    out = tmp_path_factory.mktemp("mtrl") / "libmtrl.so"
    _compile(["-shared", "-fPIC", "-O1", *map(str, SOURCES), "-o", str(out)])
    L = ctypes.CDLL(str(out))
    for name in ("mrl_crc", "mrl_frame", "mrl_end", "mrl_body_crc"):
        getattr(L, name).restype = ctypes.c_uint32
    return L


class Writer(ctypes.Structure):
    _fields_ = [("p", ctypes.c_void_p), *((n, ctypes.c_uint32) for n in ("cap", "at", "sec", "part", "last")),
                ("n", ctypes.c_uint16), ("full", ctypes.c_uint8)]


def a_record(seed: int, n: int = 20) -> bytes:
    r = random.Random(seed)
    return struct.pack(">HH", 0x10, n) + r.randbytes(n) + struct.pack(">HH", 0x15, 4) + r.randbytes(4)


FRAME = struct.pack("<I", T.LZ4_FRAME) + b"\x60\x40\x82" + struct.pack("<I", 5 | 0x80000000) + b"image" + bytes(4)
RECORDS = [T.Record(1, 1, a_record(1)), T.Record(2, 1, a_record(2, 60)),
           T.Record(5, 2, struct.pack(">HH", 3, 32) + a_record(3))]
SAMPLES = [T.Sample(0, (0x84001000, 1200, 0x3F800000, 1), 0x1234, 0xABCDEF01, "KICK", "Kick long name"),
           T.Sample(130, (0x84100000, 900, 0x3F800000, 1 | 2 << 8 | 1 << 16), 7, 0, "REC", "", 3, ((0, 450, 0), (450, 900, 1)))]
PARTS = {T.INSERTS: bytes(range(256)), T.SEND2: bytes(range(16)), T.TUNING: bytes(196), T.PERFORM: bytes(201),
         T.FOLDERS: b"DRUMS".ljust(32, b"\0"), T.SAMPLES: T.write_samples(SAMPLES), T.CMP3: bytes(range(T.CMP3_BYTES))}
UNKNOWN = T.Section(7, b"another firmware's bytes", T.MUST)


def full() -> bytes:
    return T.build([T.kernel_section(b"\x00\x02stamp", RECORDS), T.parts_section(T.WISHES, PARTS), UNKNOWN], FRAME)


def c_check(lib, data: bytes, frame: bytes = FRAME) -> int:
    return lib.mrl_check(data, len(data), ctypes.c_uint32(zlib.crc32(frame)))


def py_check(data: bytes, frame: bytes = FRAME) -> int:
    try:
        T.parse(data, frame)
    except T.TrailerError as e:
        return REASON[e.reason]
    return OK


def test_the_c_writer_spells_what_the_host_does(lib):
    cap = 8192
    buf = ctypes.create_string_buffer(cap)
    w = Writer()
    lib.mrl_begin(ctypes.byref(w), buf, cap)
    lib.mrl_section(ctypes.byref(w), 1, 0)
    lib.mrl_u16(ctypes.byref(w), 7)
    lib.mrl_bytes(ctypes.byref(w), b"\x00\x02stamp", 7)
    lib.mrl_u16(ctypes.byref(w), len(RECORDS))
    for r in RECORDS:
        lib.mrl_record(ctypes.byref(w), r.kind, r.spelling, *(ctypes.c_uint32(h) for h in r.hash), r.data, len(r.data))
    lib.mrl_section(ctypes.byref(w), 3, 0)
    for tag, v in sorted(PARTS.items()):
        lib.mrl_part(ctypes.byref(w), tag)
        lib.mrl_bytes(ctypes.byref(w), v, len(v))
    lib.mrl_section(ctypes.byref(w), 7, T.MUST)
    lib.mrl_bytes(ctypes.byref(w), UNKNOWN.data, len(UNKNOWN.data))
    n = lib.mrl_end(ctypes.byref(w))
    lib.mrl_tie(buf, ctypes.c_uint32(zlib.crc32(FRAME)))
    assert buf.raw[:n] == full()
    assert lib.mrl_body_crc(buf) == zlib.crc32(full()[T.HEAD:])


@pytest.mark.parametrize("cap", [0, 27, 28, 40, 100, len(full()) - 1])
def test_what_does_not_fit_is_no_trailer(lib, cap):
    guard = b"\xA5" * 64
    buf = ctypes.create_string_buffer(bytes(cap) + guard, cap + len(guard))
    w = Writer()
    lib.mrl_begin(ctypes.byref(w), buf, cap)
    lib.mrl_section(ctypes.byref(w), 1, 0)
    lib.mrl_bytes(ctypes.byref(w), bytes(len(full()) - T.HEAD - T.SECTION_HEAD), len(full()) - T.HEAD - T.SECTION_HEAD)
    assert lib.mrl_end(ctypes.byref(w)) == 0
    assert buf.raw[cap:] == guard


def test_sections_out_of_order_are_no_trailer(lib):
    buf = ctypes.create_string_buffer(256)
    w = Writer()
    lib.mrl_begin(ctypes.byref(w), buf, 256)
    lib.mrl_section(ctypes.byref(w), 3, 0)
    lib.mrl_section(ctypes.byref(w), 1, 0)
    assert lib.mrl_end(ctypes.byref(w)) == 0


def test_a_whole_trailer_reads_back():
    t = T.parse(full(), FRAME)
    assert t.stamp == b"\x00\x02stamp" and list(t.records) == RECORDS
    assert T.wishes(t) == PARTS
    assert T.read_samples(T.wishes(t)[T.SAMPLES]) == SAMPLES and T.read_folders(T.wishes(t)[T.FOLDERS]) == ["DRUMS"]
    assert t.section(7) == UNKNOWN                          # a section nobody here knows: kept byte for byte
    assert T.build(list(t.sections), FRAME) == full()
    assert T.split(FRAME + full()) == (FRAME, full())


def test_both_readers_agree_on_every_cut_and_every_changed_byte(lib):
    data = full()
    assert c_check(lib, data) == py_check(data) == OK
    assert c_check(lib, b"") == py_check(b"") == NONE
    for k in range(len(data)):
        assert c_check(lib, data[:k]) == py_check(data[:k]) != OK
    for k in range(len(data)):
        for x in (0x01, 0x80, 0xFF):
            bad = data[:k] + bytes([data[k] ^ x]) + data[k + 1:]
            assert c_check(lib, bad) == py_check(bad) != OK, (k, x)


def test_other_ends(lib):
    data = full()
    assert c_check(lib, data + b"\0") == py_check(data + b"\0") == DAMAGED
    assert c_check(lib, data, FRAME + b"x") == py_check(data, FRAME + b"x") == OTHER_IMAGE
    rtst = struct.pack("<II", T.LZ4_SKIP, 24) + b"RTST" + bytes(20)      # the plugin test's frame: not ours
    assert c_check(lib, rtst) == py_check(rtst) == FOREIGN
    body = data[T.HEAD:]
    newer = data[:12] + bytes([2]) + data[13:]
    assert c_check(lib, newer) == py_check(newer) == NEWER
    none = T.build([], FRAME)
    assert c_check(lib, none) == py_check(none) == DAMAGED and body


def test_the_frame_in_front(lib):
    for n in range(len(FRAME)):
        assert lib.mrl_frame(FRAME[:n], n) == T.frame_bytes(FRAME[:n]) == 0
    both = FRAME + full()
    assert lib.mrl_frame(both, len(both)) == T.frame_bytes(both) == len(FRAME)


def test_the_mark(lib):
    m = ctypes.create_string_buffer(16)
    lib.mrl_mark_make(m, T.FOLLOWS, ctypes.c_uint32(0x89ABCDEF))
    assert m.raw == T.mark(T.FOLLOWS, 0x89ABCDEF)
    flags, crc = ctypes.c_uint32(), ctypes.c_uint32()
    assert lib.mrl_mark_read(m, ctypes.byref(flags), ctypes.byref(crc)) == 1
    assert (flags.value, crc.value) == (T.FOLLOWS, 0x89ABCDEF)
    for k in range(16):
        bad = m.raw[:k] + bytes([m.raw[k] ^ 4]) + m.raw[k + 1:]
        assert lib.mrl_mark_read(bad, ctypes.byref(flags), ctypes.byref(crc)) == 0
    image = bytearray(T.IMAGE_BYTES)
    assert T.read_mark(bytes(image)) is None
    image[T.MARK_AT:T.MARK_AT + 16] = m.raw
    assert T.read_mark(bytes(image)) == (T.FOLLOWS, 0x89ABCDEF)


def test_nothing_outside_a_damaged_trailer_is_read(tmp_path):
    (tmp_path / "sweep.c").write_text(SWEEP)
    exe = tmp_path / "sweep"
    _compile(["-g", "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all", str(tmp_path / "sweep.c"),
              *map(str, SOURCES), "-o", str(exe)])
    data = bytearray(full())
    struct.pack_into(">I", data, 20, 0x12345678)            # the image's CRC the program asks for
    (tmp_path / "trailer").write_bytes(data)
    r = subprocess.run([str(exe), str(tmp_path / "trailer")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    plain, right = (tuple(map(int, x.split())) for x in r.stdout.splitlines())
    assert plain[0] == 1                                    # only the uncut, unchanged one
    assert right[0] > 100 and right[1] > 10                 # checks made right: the structure decides
