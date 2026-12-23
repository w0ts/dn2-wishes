"""LAMPS STATUS op 3 (csrc/sampler/lampgen.c, docs/design/dsp-load/plugins.md 3.4), compiled for the host and driven through
ctypes: the genie records lamps.c notes at power-on (lg_note, lg_desc) and op 3's reply (lg_reply), held to
dnfw.waverider.lamp (genies_reply, the reference); the records lamps.c makes are the emulator's check (link16 `lamps`)."""

from __future__ import annotations

import ctypes
import pathlib
import shutil
import subprocess

import pytest

from dnfw.waverider import lamp as L
from dnfw.waverider import lampdesc as LDS

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "sampler" / "lampgen.c"
POOL = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_uint32)
REPLY_ROOM = 156                                # link.c rp (160) less the reply's head


@pytest.fixture(scope="module")
def C(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("lampgen") / "liblampgen.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(SRC), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    lib = ctypes.CDLL(str(out))
    lib.lg_note.argtypes = [ctypes.c_char_p] + [ctypes.c_uint32] * 6
    lib.lg_desc.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
    lib.lg_reply.restype = ctypes.c_uint32
    lib.lg_reply.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, POOL, ctypes.c_char_p,
                             ctypes.c_uint32]
    return lib


TRX = LDS.MachineDesc(type=58, name="TRX-SD", short="TSD", labels=("TUN", "DEC", "HOLD", "LEV", "NOIS", "BASE", "CHAR", "PD"),
                      defaults=(64,) * 8)


def genies() -> list[tuple[int, L.GenieStatus, bytes | None, int]]:
    """(lamp, its record as the reference has it, the description lamps.c's second pass reads or None, its why)"""
    rect, flng = LDS.pack(LDS.RECT), LDS.pack(LDS.FLNG)
    return [
        (0, L.GenieStatus(0, TRX.genie(), L.GS_IN, 0, 0), LDS.pack_machine(TRX), 0),
        (1, L.GenieStatus(0, 0x100 + LDS.RECT.type, L.GS_IN, 0, 1), rect, 0),
        (1, L.GenieStatus(2, 0x100 + 15, L.GS_IN, 0, 2), flng, L.W_DESC_DUP),      # in, its description refused
        (1, L.GenieStatus(4, 0x103, L.GS_OUT, L.W_RELOC, L.POOL_NONE), None, 0),   # refused, no description
        (2, L.GenieStatus(1, 0x105, L.GS_OUT, L.W_ROOM, L.POOL_NONE), b"XDSC" + rect[4:], 0),   # no WDSC: no kind
    ]


def records(C) -> bytes:
    tab = b""
    for lamp, g, d, why in genies():
        rec = ctypes.create_string_buffer(L.GEN_BYTES)
        C.lg_note(rec, lamp, g.entry, g.genie, g.state, g.why, g.unit)
        if d is not None:
            C.lg_desc(rec, d, why)
        tab += rec.raw
    return tab


def reference(lamp: int) -> list[L.GenieStatus]:
    out = []
    for i, g, d, why in genies():
        if i != lamp:
            continue
        if d is not None and d[:4] == b"WDSC":
            g.kind, g.type, g.name = d[4], d[5], L._desc_name(d)
            if why and g.state == L.GS_IN:
                g.state, g.why = L.GS_NODESC, why
        out.append(g)
    return out


def reply(C, tab: bytes, lamp: int, first: int, pool) -> bytes:
    rp = ctypes.create_string_buffer(256)
    cb = POOL(pool)
    n = C.lg_reply(tab, len(tab) // L.GEN_BYTES, lamp, first, cb, rp, 4)
    assert n - 4 <= REPLY_ROOM
    return rp.raw[4:n]


def pool_of(k: int) -> int:
    return {0: 2, 1: 1, 2: 3}.get(k, 0)


@pytest.mark.parametrize("lamp", [0, 1, 2, 3])
def test_op3_reply_is_the_references(C, lamp):
    tab = records(C)
    assert reply(C, tab, lamp, 0, pool_of) == L.genies_reply(reference(lamp), 0, pool_of)


def test_kind_type_name_and_why_read_back(C):
    total, first, recs = L.parse_genies_reply(reply(C, records(C), 1, 0, pool_of))
    assert (total, first) == (3, 0)
    assert [(r["entry"], r["kind"], r["state"], r["why"], r["pool"], r["type"], r["name"]) for r in recs] == [
        (0, 1, L.GS_IN, 0, 1, LDS.RECT.type, LDS.RECT.name),
        (2, 1, L.GS_NODESC, L.W_DESC_DUP, 3, LDS.FLNG.type, "FLNG"),
        (4, 0, L.GS_OUT, L.W_RELOC, L.POOL_NONE, 0x03, ""),
    ]
    _t, _f, (trx,) = L.parse_genies_reply(reply(C, records(C), 0, 0, pool_of))
    assert (trx["kind"], trx["type"], trx["name"], trx["pool"]) == (2, 58, "TRX-SD", 2)


def test_a_long_lamp_is_read_in_parts_of_eight(C):
    tab = b""
    for j in range(20):
        rec = ctypes.create_string_buffer(L.GEN_BYTES)
        C.lg_note(rec, 7, j, 0x100 + j, L.GS_IN, 0, j)
        tab += rec.raw
    got = []
    for first in (0, 8, 16, 24):
        total, f, recs = L.parse_genies_reply(reply(C, tab, 7, first, pool_of))
        assert (total, f, len(recs)) == (20, first, min(8, max(0, 20 - first)))
        got += [r["entry"] for r in recs]
    assert got == list(range(20))


def test_a_wide_machines_description_gives_its_name(C):
    from test_lampdesc3 import desc
    b = LDS.pack_wide(desc(8, type=LDS.WIDE_FIRST), 0x2005, 300)
    rec = ctypes.create_string_buffer(L.GEN_BYTES)
    C.lg_note(rec, 0, 0, LDS.WIDE_GENIE | 1, L.GS_IN, 0, 0)
    C.lg_desc(rec, b, 0)
    assert rec.raw[2] == 4 and rec.raw[12:18] == b"FASCIA" and L._desc_name(b) == "FASCIA"


def test_the_first_description_stays(C):
    rec = ctypes.create_string_buffer(L.GEN_BYTES)
    C.lg_note(rec, 0, 0, 0x100 + LDS.RECT.type, L.GS_IN, 0, 0)
    C.lg_desc(rec, LDS.pack(LDS.RECT), 0)
    C.lg_desc(rec, LDS.pack_machine(TRX), L.W_DESC)
    assert (rec.raw[2], rec.raw[3], rec.raw[12:16]) == (1, L.GS_IN, b"RECT")


def test_a_filter_unit_has_its_name_with_no_description(C):
    """(2026-12-18) the filter units carry no description: op 3 names them itself, as M.SEL does (msel.FILTER_NAMES)"""
    from dnfw.waverider import lou, msel
    want = {lou.FILT_KEY + y: msel.FILTER_NAMES[y] for y in range(7, 12)} | {lou.F2_KEY: "FILTER 2"}
    others = [lou.FILT_KEY + 6, lou.FILT_KEY + 12, lou.F2_KEY + 1, lou.INS_KEY + 7, lou.MACH_ID + 8, 0]
    tab, ref = b"", []
    for j, g in enumerate([*want, *others]):
        rec = ctypes.create_string_buffer(L.GEN_BYTES)
        C.lg_note(rec, 3, j, g, L.GS_IN, 0, j)
        assert rec.raw[12:24].rstrip(b"\0").decode() == L.filter_name(g) == want.get(g, "")
        tab += rec.raw
        ref.append(L.GenieStatus(j, g, L.GS_IN, 0, j, name=L.filter_name(g)))
    for first in (0, 8):
        assert reply(C, tab, 3, first, pool_of) == L.genies_reply(ref, first, pool_of)
