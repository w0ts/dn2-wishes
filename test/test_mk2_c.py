"""dn2mk2's Monomachine sounds as ours (csrc/wishes/mk2.c mk2_type), compiled for the host with the build's own tables."""
import ctypes
import json
import pathlib
import shutil
import subprocess
import zipfile

import pytest

from dnfw.mnm import machines as MM
from dnfw.perc import program as PP
from dnfw.waverider import pages
from dnfw.wishes import pst

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "wishes"
VALUES, J, TJ = 0x14, MM.MONO_ENGINE_K, MM.MONO_TUNE_J
ENGN, TUNE = pages.MNM_RECS[J][1], pages.MNM_RECS[TJ][1]
THEIRS = {6: "SID 6581", 7: "DPRO-WAVE", 14: "DPRO-DDRW", 15: "DPRO-DENS", 16: "VO-6"}


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("mk2")
    places = MM.CF_HOST_PLACES[MM.MONO_NAME]
    words = [pages.mnm_default_words(P.DEFAULTS, P)[J] for P in MM.MONO_PLACES]
    slots = [r[1] for r in pages.MNM_RECS]
    rows = ", ".join(f"[{p}] = {{[{J}] = {w}}}" for p, w in zip(places, words))
    (d / "h.c").write_text(f"""
#define MK2_HOST
#define MNM_MONO_N {len(places)}
#define MNM_MONO_TYPE {MM.MONO_TYPE}
#define MNM_MONO_J {J}
#define MNM_MONO_TUNE_J {TJ}
static const unsigned char mnm_slot[] = {{{", ".join(map(str, slots))}}};
static const unsigned char mnm_host_at[] = {{0}};
static const unsigned char mnm_host_place[] = {{{", ".join(map(str, places))}}};
static const unsigned short mnm_default[{max(places) + 1}][{len(slots)}] = {{{rows}}};
#include "mk2.c"
unsigned mt_ro_bits[4];
int mt_ro_has(const mt_u32 *s, mt_u32 n) {{ return s[n >> 5] >> (n & 31) & 1; }}
""")
    out = d / "mk2.so"
    subprocess.run([cc, "-shared", "-fPIC", "-O1", "-Wall", "-Wextra", "-Werror", "-DWISH_HOST", "-DWIDE_FIRST=64u",
                    "-DWIDE_N=32u", f"-I{SRC}", str(d / "h.c"), "-o", str(out)], check=True)
    return ctypes.CDLL(str(out))


def load(lib, stored_type, engn, tune=0, s34=0x3200, s45=0x7F00):
    live = (ctypes.c_uint16 * 600)(*range(600))
    for slot, word in ((ENGN, engn), (TUNE, tune), (34, s34), (45, s45)):
        live[VALUES // 2 + slot] = word
    before = list(live)
    stored = (ctypes.c_uint8 * 359)()
    stored[244] = stored_type
    t = lib.mk2_type(stored_type, live, stored)
    moved = {i - VALUES // 2 for i, (a, b) in enumerate(zip(before, live)) if a != b}
    return t, live[VALUES // 2 + ENGN], live[VALUES // 2 + TUNE], moved, bytes(stored)


def words(stored, *slots):
    return tuple(int.from_bytes(stored[44 + 2 * k:46 + 2 * k], "big") for k in slots)       # (slot k: stored bytes 44 + 2k)


@pytest.mark.parametrize("theirs", THEIRS)
def test_each_machine_becomes_its_engine(lib, theirs):
    t, engn, tune, moved, stored = load(lib, theirs, 0x3200)
    assert t == MM.MONO_TYPE
    assert MM.MONO_ENGINES[sum(engn >> 8 >= v for v in PP.MONO_THRESHOLDS)] == THEIRS[theirs]
    assert tune >> 8 == 64                                   # the middle stays the middle
    assert moved <= {ENGN, TUNE, 45}
    assert stored[244] == theirs                             # the stored sound is only read


def test_tune_keeps_its_ends_and_its_order(lib):
    got = [load(lib, 7, v << 8)[2] >> 8 for v in range(101)]
    assert got[0] == 0 and got[100] == 127 and got == sorted(got)


def test_what_dn2mk2_saves(lib):
    """its own files (test/data/mk2): every machine is found"""
    for name, raw in json.loads((ROOT / "test/data/mk2/sounds.json").read_text())["sounds"].items():
        b = bytes.fromhex(raw)
        engn, tune, s34, s45 = words(b, ENGN, TUNE, 34, 45)
        t, e, tn, _m, _s = load(lib, b[244], engn, tune, s34, s45)
        assert t == MM.MONO_TYPE and MM.MONO_ENGINES[sum(e >> 8 >= v for v in PP.MONO_THRESHOLDS)] == THEIRS[b[244]], name
        assert tn >> 8 == ((engn >> 8) * 127 + 50) // 100, name


def test_a_converted_sid_is_not_converted_again(lib):
    _t, engn, tune, moved, _s = load(lib, 6, 0)              # TUNE all the way down
    assert tune == 0 and 45 in moved
    assert load(lib, 6, engn, tune, s45=0)[3] == set()


def test_our_presets_stay_with_tune_all_the_way_down(lib):
    """the User: "find a way to not messup ddrw preset loading for wishes": every shipped MONOMACHINE preset"""
    files = sorted((ROOT / "presets/MNM").glob("*.dn2pst"))
    assert len(files) == 15
    for f in files:
        with zipfile.ZipFile(f) as z:
            b = pst.body_of(z.read(next(n for n in z.namelist() if n not in ("manifest.json", pst.ENTRY))))[pst.PREFIX:]
        engn, tune, s34, s45 = words(b, ENGN, TUNE, 34, 45)
        assert b[244] == MM.MONO_TYPE and load(lib, 6, engn, 0, s34, s45)[3] == set(), f.name
        assert load(lib, 6, engn, tune, s34, s45)[3] == set(), f.name


def test_ours_stay(lib):
    for engn in range(0, 0x8000, 0x100):                     # as MACHINE SEL starts it, on any ENGN, TUNE at 0
        assert load(lib, 6, engn, 0, s34=0, s45=0)[3] == set()
    assert load(lib, 6, 0x3200, 0x4000)[3] == set()          # TUNE anywhere else
    for t in (5, 8, 9, 10, 11, 12, 13):
        got = load(lib, t, 0x3200)
        assert got[0] == t and got[3] == set()
