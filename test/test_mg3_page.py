"""csrc/msel/mgenie.c mg3_page, compiled on the host as written there: the stock descriptor (8 record ids) a class 3 or
wide machine's page gives stock's grid. A place past the description's knobs is an empty entry (record 0), never knob 0's
record again (2026-12-21, the DN2: digikit's four-knob PLUCK showed DECA, knob 0, on E..H and the next row)."""
from __future__ import annotations

import ctypes
import pathlib
import re
import shutil
import subprocess

import pytest

from dnfw.lampise import dkmodule as DK
from dnfw.lampise import pack as P
from dnfw.waverider import lampdesc as LDS

ROOT = pathlib.Path(__file__).resolve().parent.parent
MGENIE = ROOT / "csrc" / "msel" / "mgenie.c"

# the host's side of what mg3_page reads: the active track's type, its description, its names (the build's wr_gen.h and
# lamps.c give these on the DN2)
# (u32 holds a pointer on the DN2's 32-bit ColdFire: a pointer-wide word on the host; the DN2's ".data" section placement
# means nothing here)
HOST = r"""
typedef unsigned long u32;
typedef unsigned char u8;
#define MG3_N 10
static u8 host_desc[1024];
static int host_type = 64;
static char mg3_full[MG3_N][12];
static char mg3_names[MG3_N + 32][8];
static int act_type(void) { return host_type; }
static int mg3_ix(int t) { return t >= 64 ? MG3_N + t - 64 : -1; }
static const u8 *mg_desc3(int t) { return t == host_type ? host_desc : 0; }
void host_put(const u8 *d, int n) { for (int k = 0; k < n && k < (int)sizeof host_desc; k++) host_desc[k] = d[k]; }
"""


def _source() -> str:
    """mgenie.c from MG3_PAGES to mg3_page's end: its descriptor store, the title and mg3_page itself"""
    s = MGENIE.read_text()
    a = s.index("#define MG3_PAGES")
    m = re.search(r"\nu32 mg3_page\(int page\)\n\{.*?\n\}\n", s[a:], re.S)
    assert m, "mgenie.c: no mg3_page"
    return s[a:a + m.end()].replace('__attribute__((section(".data")))', "")


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    out = tmp_path_factory.mktemp("mg3page")
    src = out / "mg3_page_host.c"
    src.write_text(HOST + _source())
    so = out / "libmg3.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(so)],
                       check=False, capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[-4000:])
    lb = ctypes.CDLL(str(so))
    lb.mg3_page.argtypes, lb.mg3_page.restype = [ctypes.c_int], ctypes.c_ulong
    lb.host_put.argtypes = [ctypes.c_char_p, ctypes.c_int]
    return lb


def ids(lib, page: int) -> list[int]:
    """the 8 record ids of PAGE's descriptor (words 2..9 of the 11 mg3_page fills)"""
    at = lib.mg3_page(page)
    assert at > 1, f"page {page}: {at}"
    return list((ctypes.c_ulong * 11).from_address(at))[2:10]


def put(lib, d: LDS.MachineDesc3) -> None:
    b = LDS.pack_machine3(d)
    lib.host_put(b, len(b))


@pytest.mark.parametrize("mid", P.DIGIKIT_LAMP)
def test_a_digikit_machines_unused_places_are_empty(lib, mid):
    """digikit's PD, ANALOG, BD and PLUCK (4 knobs, 1 page): A..D their records, E..H record 0 (empty), not A's again"""
    d = P.desc3(DK.read(DK.vendored(mid)))
    put(lib, d)
    n = len(d.knobs)
    assert n % 8, f"{mid}: {n} knobs fill their pages (the case this test is about is gone)"
    got = ids(lib, d.pages - 1)
    want = [k.record for k in d.knobs[8 * (d.pages - 1):]]
    assert got == want + [0] * (8 - len(want)), f"{mid}: {got}"


@pytest.mark.parametrize("n", (1, 4, 7, 9, 15, 33, 39))
def test_every_place_past_the_knobs_is_empty(lib, n):
    """a wide machine of N knobs: each page's place s shows knob 8 p + s, and record 0 past the N"""
    from dnfw.engines.machines import WIDE_FIRST, WIDE_RECORD_MAP
    recs = [WIDE_RECORD_MAP[s][1] for s in range(25, 25 + n)]
    d = LDS.MachineDesc3(WIDE_FIRST, "EMPTY", "EMP", tuple(LDS.Knob3(f"K{k}", 0, r) for k, r in enumerate(recs)))
    put(lib, d)
    seen = [r for p in range(d.pages) for r in ids(lib, p)]
    assert seen == recs + [0] * (8 * d.pages - n)
    assert lib.mg3_page(d.pages) == 1                   # past its pages: the reader's empty page


def test_a_full_machine_keeps_every_record(lib):
    """TERRAIN (40 knobs, 5 pages): every place its own knob's record, none empty"""
    d = P.desc3(DK.read(DK.vendored(P.TERRAIN_LAMP[0])))
    put(lib, d)
    assert len(d.knobs) == 40
    assert [r for p in range(5) for r in ids(lib, p)] == [k.record for k in d.knobs]
