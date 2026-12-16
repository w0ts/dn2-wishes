"""The sample identity in C (csrc/mtdata/lookup3_dt2.c), compiled for the host, against the Digitakt II's own values:
each hash below was computed by DT2 OS 1.17's file-hash routine 0x4015b1e8 in the emulator
(scripts/dt2_sample_identity.py, 2026-12-10; the same vectors as the Multitone repository's
conformance/tests/sample-identity-vectors.json). Mono, stereo, odd lengths, PCM tails 0..13 bytes, 32 KiB reads,
streaming in pieces of any size (64 KiB chunks included)."""

from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess

import pytest

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "mtdata"
STATE = 0x43FA243A

# name, channels, PCM bytes, pattern seed, loop (start, end, type) or None (raw: 64 zero bytes, PCM, 16 zero
# bytes), the DT2's hash, size
VECTORS = [
    ("mono 1 frame", 1, 2, 1, (0, 0, 0x7F), 0x024D4BC7, 66),
    ("mono 1000 frames", 1, 2000, 2, (0, 0, 0x7F), 0xD392FE4F, 2064),
    ("stereo 3 frames", 2, 12, 3, (0, 0, 0x7F), 0xC14ECDCB, 76),
    ("stereo 4801 frames", 2, 19204, 4, (0, 0, 0x7F), 0xC09022CB, 19268),
    ("mono 0 frames", 1, 0, 5, (0, 0, 0x7F), 0x2605736F, 64),
    ("mono 16384 frames", 1, 32768, 6, (0, 0, 0x7F), 0x7F83490B, 32832),
    ("mono 16344 frames: the file is 32768 B", 1, 32688, 7, (0, 0, 0x7F), 0xC04D7539, 32752),
    ("stereo 50000 frames", 2, 200000, 8, (0, 0, 0x7F), 0x1D9DDF99, 200064),
    ("mono 100 frames, loop 10..90 forward", 1, 200, 9, (10, 90, 0), 0xB847AB91, 264),
    ("mono 100 frames, loop 0..99 forward", 1, 200, 9, (0, 99, 0), 0x638DBD0F, 264),
    ("mono 100 frames, no loop", 1, 200, 9, (0, 0, 0x7F), 0xAAE157A9, 264),
] + [(f"raw, PCM tail {k} B", 1, k, 10 + k, None, h, 64 + k) for k, h in enumerate((
    0x894B474F, 0x7B8B5531, 0xC995E099, 0x18D2EB67, 0x96AC8E51, 0xF2C6499B, 0xFF8190CB,
    0xC78217FF, 0xAF8F6845, 0x01BD71E9, 0x2DD59B0B, 0x5C8F4F43, 0x9BD96889, 0x85EFE96F))]


class L3(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint32), ("c", ctypes.c_uint32), ("held", ctypes.c_uint32),
                ("hold", ctypes.c_uint8 * 12)]


def pattern(n: int, seed: int) -> bytes:
    return bytes(((i * 151 + seed) ^ (i >> 8)) & 0xFF for i in range(n))


def header(ch: int, n: int, loop: tuple[int, int, int]) -> bytes:
    return struct.pack(">BBHIIIIB3x40x", 0, ch - 1, 0, n, 48000, *loop)


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("lookup3") / "liblookup3.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{SRC}",
                        str(SRC / "lookup3_dt2.c"), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    for name in ("mt_l3", "mt_l3_value", "mt_sid_end", "mt_sid_identity"):
        getattr(L, name).restype = ctypes.c_uint32
    for name in ("mt_sid_header", "mt_sid_begin"):
        getattr(L, name).restype = ctypes.c_int
    return L


def message(v) -> bytes:
    _, ch, n, seed, loop, _, _ = v
    pcm = pattern(n, seed)
    return (bytes(64) if loop is None else header(ch, n, loop)) + pcm + bytes(16)


@pytest.mark.parametrize("v", VECTORS, ids=[v[0] for v in VECTORS])
def test_one_shot_equals_the_dt2(lib, v):
    msg = message(v)
    assert lib.mt_l3(msg, len(msg)) | 1 == v[5]


@pytest.mark.parametrize("piece", [1, 3, 12, 13, 512, 65536])
def test_streaming_in_pieces(lib, piece):
    for v in VECTORS:
        msg = message(v)
        s = L3()
        lib.mt_l3_init(ctypes.byref(s))
        for k in range(0, len(msg), piece):
            chunk = msg[k:k + piece]
            lib.mt_l3_update(ctypes.byref(s), chunk, len(chunk))
        assert lib.mt_l3_value(ctypes.byref(s)) | 1 == v[5], v[0]


@pytest.mark.parametrize("v", [v for v in VECTORS if v[4] is not None], ids=[v[0] for v in VECTORS if v[4]])
def test_begin_feed_end(lib, v):
    _, ch, n, seed, loop, h, size = v
    pcm = pattern(n, seed)
    s = L3()
    assert lib.mt_sid_begin(ctypes.byref(s), ch, n, *loop) == 0
    for k in range(0, n, 65536):
        lib.mt_sid_feed(ctypes.byref(s), pcm[k:k + 65536], len(pcm[k:k + 65536]))
    assert lib.mt_sid_end(ctypes.byref(s)) == h
    if loop == (0, 0, 0x7F):
        got = ctypes.c_uint32()
        assert lib.mt_sid_identity(pcm, n, ch, ctypes.byref(got)) == h
        assert got.value == size


def test_header_bytes_and_refusals(lib):
    h = ctypes.create_string_buffer(64)
    assert lib.mt_sid_header(h, 2, 400, 7, 99, 0) == 0
    assert h.raw == header(2, 400, (7, 99, 0))
    for ch, n in ((0, 2), (3, 6), (1, 3), (2, 6)):
        assert lib.mt_sid_header(h, ch, n, 0, 0, 0x7F) == -1
    assert lib.mt_sid_identity(b"\0\0\0", 3, 1, None) == 0


def test_empty_message_is_c_unmixed(lib):
    assert lib.mt_l3(b"", 0) == STATE
