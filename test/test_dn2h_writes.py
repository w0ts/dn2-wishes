"""The emulated +Drive's checks accept a write into DN2H only as the identity engine's design writes it (2026-12-14,
scripts/emu_waverider_menu.py dn2h_*; the 1.1.0 batch gate's link16 lib/nest/recstore and pools failed on the engine's
own writes).
"""

from __future__ import annotations

import importlib
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "third_party/multitone/conformance"))
M = importlib.import_module("emu_waverider_menu")
sampleid = importlib.import_module("mtkit.sampleid")

DATA_AT = 0x710000
PCM = bytes((n * 37) & 0xFF for n in range(2 * 700))


def _entry(first: int, frames: int, total: int, fmt: int = 1) -> bytes:
    e = bytearray(64)
    struct.pack_into("<II", e, 0, first, frames)
    e[12] = fmt
    struct.pack_into("<I", e, 16, total)
    return bytes(e)


def _library(k: int, pcm_le: bytes, total: int = 0x1234) -> tuple[dict, bytes]:
    """a +Drive with library entry K (its frames at DATA_AT) -> (disk, the entry)"""
    e = _entry(DATA_AT, len(pcm_le) // 2, total)
    disk = {DATA_AT + q: pcm_le[512 * q:512 * q + 512].ljust(512, b"\0") for q in range((len(pcm_le) + 511) // 512)}
    s, j = ((M.DN2H_LIB_INDEX + k // 8, k % 8) if k < 2048
            else (M.DN2H_LIB_X_IDX + (k - 2048) // 8, (k - 2048) % 8))
    sec = bytearray(512)
    sec[64 * j:64 * j + 64] = e
    disk[s] = bytes(sec)
    return disk, e


def _sector(words: dict[int, int]) -> bytes:
    w = [0] * 128
    for i, v in words.items():
        w[i] = v
    return struct.pack(">128I", *w)


def _write_pair(io, disk, k, hash_, tie_):
    first = M.dn2h_span()[0]
    hs, ts = first + k // 128, first + 128 + k // 128
    M.dn2h_watch(io, disk, hs, _sector({k % 128: hash_}))
    disk[hs] = _sector({k % 128: hash_})
    M.dn2h_watch(io, disk, ts, _sector({k % 128: tie_}))
    disk[ts] = _sector({k % 128: tie_})
    return hs, ts


def _right() -> int:
    return sampleid.identity(sampleid.pcm_be_from_le(PCM), 1)[0]


def test_the_span_is_the_registry_s():
    assert M.dn2h_span() == (0x5EF100, 0x5EF200)


def test_a_held_record_with_its_frames_identity_is_the_engine_s():
    for k in (3, 130, 2049):                     # the first index, its second sector, the extension
        disk, e = _library(k, PCM)
        io: dict = {}
        hs, ts = _write_pair(io, disk, k, _right(), M.dn2h_tie(e))
        assert M.dn2h_report(io)["problems"] == [], k
        assert M.dn2h_own(io, hs) and M.dn2h_own(io, ts)
        assert not M.dn2h_own(io, hs + 1) and not M.dn2h_own(io, 0x5EF300)


def test_a_held_record_with_another_hash_is_not():
    disk, e = _library(5, PCM)
    io: dict = {}
    hs, ts = _write_pair(io, disk, 5, 0x0BADBEEF | 1, M.dn2h_tie(e))
    assert M.dn2h_report(io)["problems"] and not M.dn2h_own(io, hs) and not M.dn2h_own(io, ts)


def test_a_record_not_held_is_no_identity():
    """a stale record (its tie not the entry's now) is read as none by the engine: no claim to check"""
    disk, e = _library(5, PCM)
    io: dict = {}
    hs, _ = _write_pair(io, disk, 5, 0x0BADBEEF | 1, M.dn2h_tie(e) ^ 1)
    assert M.dn2h_report(io)["problems"] == [] and M.dn2h_own(io, hs)


def test_a_hash_without_bit_0_is_not():
    disk, _ = _library(5, PCM)
    io: dict = {}
    first = M.dn2h_span()[0]
    M.dn2h_watch(io, disk, first, _sector({5: 0x0BADBEEE}))
    assert M.dn2h_report(io)["problems"] and not M.dn2h_own(io, first)


def test_hash_and_tie_in_one_write():
    """a write that carries both: the tie is judged against the hash of the same write"""
    disk, e = _library(1, PCM)
    io: dict = {}
    data = b"".join(_sector({1: _right()}) if s == 0 else _sector({1: M.dn2h_tie(e)}) if s == 128 else bytes(512)
                    for s in range(256))
    M.dn2h_watch(io, disk, M.dn2h_span()[0], data)
    assert M.dn2h_report(io)["problems"] == [] and M.dn2h_report(io)["writes"] == 256


def test_no_write_no_claim():
    assert not M.dn2h_own({}, M.dn2h_span()[0])
