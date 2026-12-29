"""The envelope followers (csrc/follow/fol.c, docs/design/modulation/followers.md), compiled for the host with the wishes
record's C and driven through ctypes against dnfw.follow: the sound's field read into each track's two followers, the
frame's one-pole against the model, every voice's row from its track."""

from __future__ import annotations

import ctypes
import pathlib
import random
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_wishes_c import HARNESS as WISH_HARNESS, HOST_H, SOURCES as WISH_SOURCES

from dnfw import follow

ROOT = pathlib.Path(__file__).resolve().parent.parent
FOL = ROOT / "csrc" / "follow" / "fol.c"
KIT = 0x10000                           # a kit's address as the host plays it (never dereferenced)

HARNESS = WISH_HARNESS + r"""
u32 mx_host_vtrack[16];
u32 mx_host_kit;
unsigned host_pre_calls;
void mod_eval_pre(void) { host_pre_calls++; }   /* csrc/modulation/cascade.c's pass: counted */
"""


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("follow")
    (d / "host.h").write_text(HOST_H)
    (d / "harness.c").write_text(HARNESS)
    out = d / "libfollow.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-DWISH_HOST", "-DMX_HOST", "-include", str(d / "host.h"), f"-I{WISH_SOURCES[0].parent}",
                        *map(str, WISH_SOURCES), str(FOL), str(d / "harness.c"), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    L.fol_coef.restype = ctypes.c_uint32
    L.fol_mask_of.restype = ctypes.c_uint32
    L.fol_mask_of.argtypes = (ctypes.c_uint32, ctypes.c_uint32)
    return L


@pytest.fixture()
def m(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    ctypes.c_uint32.in_dll(lib, "mx_host_kit").value = KIT
    vt = (ctypes.c_uint32 * 16).in_dll(lib, "mx_host_vtrack")
    for v in range(16):
        vt[v] = v
    taps = (ctypes.c_uint16 * follow.TAPS).in_dll(lib, "fol_tap")
    for k in range(follow.TAPS):
        taps[k] = 0
    (ctypes.c_int32 * (16 * 2)).in_dll(lib, "fol_out")[:] = [0] * 32
    return lib


def put(lib, t: int, value: bytes) -> int:
    return lib.wish_put(ctypes.c_uint32(KIT + 52 + 1163 * t), ctypes.c_uint32(follow.TAG), value, len(value))


def cfg(lib) -> list[tuple[int, int, int, int]]:
    raw = (ctypes.c_uint8 * (16 * 2 * 4)).in_dll(lib, "fol_cfg")
    return [tuple(raw[4 * i:4 * i + 4]) for i in range(32)]


def poll(lib) -> None:
    ctypes.c_uint32.in_dll(lib, "wish_edits").value += 1
    lib.fol_poll()


def test_coef_is_the_model():
    assert [follow.coef(k) for k in (0, 12, 127)] == [65536, 32768, 42]
    assert all(follow.coef(k + 1) <= follow.coef(k) for k in range(127))


def test_coef_is_the_cs(lib):
    assert [lib.fol_coef(k) for k in range(140)] == [follow.coef(k) for k in range(140)]


def masks(lib) -> list[int]:
    return list((ctypes.c_uint32 * 32).in_dll(lib, "fol_mask"))


def set_taps(lib, tv: list[int]) -> None:
    """the taps as fol_lvl_in leaves them, and each follower's level from them (through a packet whose units give TV)"""
    taps = (ctypes.c_uint16 * follow.TAPS).in_dll(lib, "fol_tap")
    u = units_for(tv)
    lib.fol_lvl_in((ctypes.c_uint16 * 25)(*u))
    assert list(taps) == tv


def units_for(tv: list[int]) -> list[int]:
    """a levels packet whose taps are TV (even values, USB 0)"""
    u = [0] * 25
    for k in range(16):
        u[k] = tv[k] >> 1
    u[19], u[21] = tv[16] >> 1, tv[17] >> 1
    u[18], u[16], u[17] = tv[19] >> 1, tv[20] >> 1, tv[21] >> 1
    return u


def test_no_field_is_off(m):
    poll(m)
    assert all(c == (0, 0, 0, 0) for c in cfg(m))
    assert masks(m) == [0] * 32
    assert ctypes.c_uint32.in_dll(m, "fol_layouts").value >= 1


def test_field_is_read_per_track(m):
    f1, f2 = follow.Follower(3, 10, 40, 5), follow.Follower(follow.CUST, 0, 127, 0, 0x2A0003)
    assert put(m, 2, follow.encode(f1, f2)) == 0
    poll(m)
    c = cfg(m)
    assert c[4] == (3, 10, 40, 5) and c[5] == (follow.CUST, 0, 127, 0)
    assert masks(m)[4] == 1 << 2 and masks(m)[5] == 0x2A0003
    assert all(x == (0, 0, 0, 0) for i, x in enumerate(c) if i not in (4, 5))


def test_choices_are_the_selectors_taps():
    """SRC as dnfw.srcsel: 1..18 T1..IN tap src - 1, CUST the mask, past it (USB, CHO, DEL, REV) tap src - 2"""
    assert follow.CHOICES[follow.CUST] == "CUST" and len(follow.CHOICES) == 24 and follow.TAPS == 22
    assert [follow.mask_of(follow.Follower(s)) for s in (0, 1, 16, 17, 18, 20, 23)] == \
        [0, 1, 1 << 15, 1 << 16, 1 << 17, 1 << 18, 1 << 21]
    assert follow.mask_of(follow.Follower(follow.CUST, cust=0xFFFFFFFF)) == follow.MASK


def test_masks_are_the_cs(m):
    for src in range(26):
        for cust in (0, 0x155555, 0x3FFFFF, 0xFFFFFFFF):
            assert m.fol_mask_of(src, cust) == follow.mask_of(follow.Follower(src, cust=cust)), (src, cust)


def test_what_it_does_not_play_is_off(m):
    good = follow.encode(follow.Follower(3, 10, 10, 10), follow.Follower(3, 10, 10, 10))
    put(m, 0, bytes([2]) + good[1:])                                # a later version
    put(m, 1, good[:9])                                             # short (the 9 bytes of an older layout)
    bad = bytes([1, 24, 200, 10, 10, 0, 0, 0, 5, 1, 128, 127, 0, 0, 0])     # SRC past REV, knobs past 127
    put(m, 2, bad)
    poll(m)
    c = cfg(m)
    assert c[0] == c[1] == c[2] == c[3] == (0, 0, 0, 0)
    assert c[4] == (0, 0, 10, 10) and c[5] == (5, 1, 0, 127)
    assert masks(m)[4] == 0 and masks(m)[5] == 1 << 4
    assert follow.decode(bad) == (follow.Follower(0, 0, 10, 10), follow.Follower(5, 1, 0, 127))


def test_frame_is_the_model(m):
    rnd = random.Random(7)
    fs = {}
    for t in range(16):
        pair = []
        for _ in range(2):
            src = rnd.randrange(24)
            pair.append(follow.Follower(src, rnd.randrange(128), rnd.randrange(128), rnd.randrange(64),
                                        rnd.randrange(1 << 22) if src == follow.CUST else 0))
        put(m, t, follow.encode(*pair))
        fs[t] = tuple(pair)
    poll(m)
    out = (ctypes.c_int32 * 32).in_dll(m, "fol_out")
    level = {(t, k): 0 for t in range(16) for k in range(2)}
    tv = [0] * follow.TAPS
    for frame in range(400):
        if frame % 4 == 0:
            tv = [2 * rnd.randrange(0x4000) if (frame // 50) % 2 == 0 and k != 18 else 0 for k in range(follow.TAPS)]
            set_taps(m, tv)
        m.fol_frame()
        for t in range(16):
            for k in range(2):
                level[(t, k)], want = follow.step(fs[t][k], level[(t, k)], follow.level_of(fs[t][k], tv))
                assert out[16 * k + t] == want, (frame, t, k)


def test_rows_follow_each_voices_track(m):
    put(m, 5, follow.encode(follow.Follower(1), follow.Follower(2)))
    poll(m)
    tv = [0] * follow.TAPS
    tv[0], tv[1] = 0x7FFE, 0x4000
    set_taps(m, tv)
    vt = (ctypes.c_uint32 * 16).in_dll(m, "mx_host_vtrack")
    for v in range(16):
        vt[v] = 5 if v in (3, 9) else 0
    m.fol_frame()
    rows = (ctypes.c_int32 * (16 * 8)).in_dll(m, "fol_rows")
    for v in range(16):
        want = (0x7FFE << 16, 0x4000 << 16) if v in (3, 9) else (0, 0)
        assert (rows[8 * v], rows[8 * v + 1]) == want


def test_cust_takes_the_largest_of_its_taps(m):
    put(m, 0, follow.encode(follow.Follower(follow.CUST, cust=1 << 3 | 1 << 17 | 1 << 21), follow.Follower(22)))
    poll(m)
    tv = [0] * follow.TAPS
    tv[3], tv[17], tv[21], tv[5], tv[20] = 0x1000, 0x3000, 0x2000, 0x7FFE, 0x0400
    set_taps(m, tv)
    m.fol_frame()
    out = (ctypes.c_int32 * 32).in_dll(m, "fol_out")
    assert out[0] == 0x3000 << 16                                   # IN's, not T6's (not in the mask)
    assert out[16] == 0x0400 << 16                                  # DEL (choice 22, tap 20)


def test_the_pre_pass_runs_the_cascades_pass_then_the_followers(m):
    pre = ctypes.c_uint32.in_dll(m, "host_pre_calls")
    frames = ctypes.c_uint32.in_dll(m, "fol_frames")
    p0, f0 = pre.value, frames.value
    m.fol_pre()
    assert (pre.value - p0, frames.value - f0) == (1, 1)


def test_an_off_follower_rests_at_zero(m):
    put(m, 0, follow.encode(follow.Follower(1), follow.Follower(1)))
    poll(m)
    set_taps(m, [0x7FFE] * 18 + [0] + [0x7FFE] * 3)
    put(m, 0, follow.encode(follow.Follower(), follow.Follower()))
    poll(m)                                                         # (OFF: its level cleared, no packet needed)
    m.fol_frame()
    assert list((ctypes.c_int32 * 32).in_dll(m, "fol_out")) == [0] * 32


def test_levels_packet_into_the_taps(m):
    """a levels packet's units (1.0 = 0x4000): T1..T16 units 0..15, MAIN the largest of 19, 20, 22, 23, IN unit 21,
    USB none, CHO DEL REV units 18, 16, 17"""
    u = [0x100 * k for k in range(25)]
    u[3], u[20], u[21] = 0x4000, 0x0123, 0x5000
    m.fol_lvl_in((ctypes.c_uint16 * 25)(*u))
    taps = list((ctypes.c_uint16 * follow.TAPS).in_dll(m, "fol_tap"))
    assert taps == follow.taps_of(u)
    assert taps[3] == 0x7FFF and taps[0] == 0 and taps[1] == 0x200
    assert taps[16] == 2 * max(u[19], u[20], u[22], u[23]) and taps[17] == 0x7FFF
    assert taps[18:] == [0, 2 * u[18], 2 * u[16], 2 * u[17]]


def test_return_units_are_the_selectors_return_taps():
    """units 16..18: the return blocks from LV_RET_B by LV_RET_STRIDE (program.py) = srcsel's DEL, REV, CHO"""
    from dnfw import srcsel
    from dnfw.sampler import program
    blocks = [program.LV_RET_B + program.LV_RET_STRIDE * k for k in range(3)]
    assert blocks == [srcsel.RET_DELAY, srcsel.RET_REVERB, srcsel.RET_CHORUS]


def test_a_follower_with_a_source_asks_the_levels(m):
    want = ctypes.c_uint32.in_dll(m, "fol_want")
    poll(m)
    assert want.value == 0
    put(m, 9, follow.encode(follow.Follower(), follow.Follower(18)))
    poll(m)
    assert want.value == 1
    put(m, 9, follow.encode(follow.Follower(), follow.Follower(follow.CUST)))     # CUST with no tap: nothing to ask
    poll(m)
    assert want.value == 0


def test_constants_match_the_c():
    h = (ROOT / "csrc" / "follow" / "fol.h").read_text()
    for name, want in (("FOL_TAG", follow.TAG), ("FOL_VERSION", follow.VERSION), ("FOL_FIELD", follow.FIELD),
                       ("FOL_TAPS", follow.TAPS), ("FOL_CHOICES", len(follow.CHOICES)),
                       ("FOL_CUST", follow.CUST), ("FOL_EACH", follow.EACH), ("FOL_MASK", follow.MASK),
                       ("FOL_KNOB_MAX", follow.KNOB_MAX)):
        got = re.search(rf"#define {name} (0x[0-9A-Fa-f]+|\d+)u", h)
        assert got and int(got.group(1), 0) == want, name
    w = (ROOT / "csrc" / "wishes" / "wish.h").read_text()
    assert re.search(r"#define WT_FOL 0x001Du", w)
    c = (ROOT / "csrc" / "follow" / "fol.c").read_text()
    assert ", ".join(map(str, follow.C12)) in c


def test_the_matrix_knows_the_followers():
    mx = (ROOT / "csrc" / "matrix" / "matrix.c").read_text()
    assert "#define MX_SRCS 7" in mx and "#define MX_FOL 5u" in mx
    rh = (ROOT / "csrc" / "matrix" / "routes.h").read_text()
    assert "#define MXR_SRCS 7u" in rh and "#define MXR_FOL 5u" in rh
    assert tuple(follow.SOURCE_BYTES) == (5, 6)
