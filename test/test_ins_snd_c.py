"""The inserts travel with the sound (csrc/inserts/snd.c, 2026-12-22), compiled for the host with the wishes record's C
(test_wishes_c.py's harness): a sound's WT_INS field is taken by its track when the sound changes (no field: both OFF),
the track's edits are written into its sound once they settle (and into the kit a kit change leaves), an old project's
inserts go once into every kit's sound that has no field, and a save (ins_field) gets the track as it is."""

from __future__ import annotations

import ctypes
import shutil
import subprocess

import pytest

from test_wishes_c import HARNESS, HOST_H, ROOT, SOURCES, SRC

WT_INS = 0x001C
KIT0, KIT_BYTES = 0x4210D08C, 23921
SETTLE = 150

STUBS = r"""
u32 ins_edits = 0;
volatile u32 smp_pj_loads = 0, smp_pj_news = 0, smp_pj_begins = 0, smp_pj_ends = 0, trc_hold = 0;
u8 host_ins[16][16];
u32 host_sets = 0;
void ins_track_set(int t, const u8 *f) { memcpy(host_ins[t], f, 16); host_sets++; }
void ins_track_get(int t, u8 *f) { memcpy(f, host_ins[t], 16); }
"""


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("inssnd")
    (d / "host.h").write_text(HOST_H)
    (d / "harness.c").write_text(HARNESS + STUBS)
    out = d / "libinssnd.so"
    srcs = [*SOURCES, ROOT / "csrc" / "inserts" / "snd.c"]
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-DWISH_HOST",
                        "-include", str(d / "host.h"), f"-I{SRC}", *map(str, srcs), str(d / "harness.c"), "-o",
                        str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    L.wish_find.restype = ctypes.c_void_p
    return L


def var(lib, name):
    return ctypes.c_uint32.in_dll(lib, name)


def kit_addr(k):
    return KIT0 + KIT_BYTES * k


def snd(t, k=0):
    return kit_addr(k) + 52 + 1163 * t


@pytest.fixture()
def w(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    var(lib, "host_frames").value = 1000
    var(lib, "host_wide_kit").value = kit_addr(0)
    var(lib, "smp_pj_loads").value += 1           # (a project of its own: the poll forgets what it saw)
    ctypes.memset(ctypes.addressof((ctypes.c_uint8 * 256).in_dll(lib, "host_ins")), 0, 256)
    lib.ins_snd_poll()
    return lib


def live(lib, t):
    return bytes((ctypes.c_uint8 * 256).in_dll(lib, "host_ins")[16 * t:16 * t + 16])


def set_live(lib, t, f: bytes):
    a = (ctypes.c_uint8 * 256).in_dll(lib, "host_ins")
    for k, b in enumerate(f):
        a[16 * t + k] = b
    var(lib, "ins_edits").value += 1


def field(lib, s):
    buf = (ctypes.c_uint8 * 32)()
    n = lib.wish_get(s, WT_INS, buf, 32)
    return bytes(buf[:n]) if n >= 0 else None


def put(lib, s, f: bytes | None):
    v = b"" if f is None else bytes([1]) + f
    buf = (ctypes.c_uint8 * 32)(*v)
    assert lib.wish_put(s, WT_INS, buf, len(v)) == 0


def frames(lib, n):
    var(lib, "host_frames").value += n


DIST = bytes([10, 90, 70, 64, 64, 64, 64, 64]) + bytes(8)
TAPE = bytes([2, 100, 70, 64, 64, 64, 64, 64]) + bytes(8)
FUZZ = bytes([1, 80, 33, 64, 64, 64, 64, 64]) + bytes(8)
OFF = bytes(16)


def test_a_sound_with_the_field_sets_its_track(w):
    put(w, snd(3), DIST)
    w.ins_snd_poll()
    assert live(w, 3) == DIST and live(w, 4) == OFF


def test_a_sound_without_the_field_sets_both_slots_off(w):
    put(w, snd(3), DIST)
    w.ins_snd_poll()
    put(w, snd(3), None)                          # a stock preset copied over it: its record has no field
    w.ins_snd_poll()
    assert live(w, 3) == OFF


def test_no_change_no_set(w):
    put(w, snd(3), DIST)
    w.ins_snd_poll()
    n = var(w, "host_sets").value
    for _ in range(5):
        frames(w, 100)
        w.ins_snd_poll()
    assert var(w, "host_sets").value == n and live(w, 3) == DIST


def test_an_edit_is_written_once_the_knobs_settle(w):
    set_live(w, 5, FUZZ)
    w.ins_snd_poll()
    frames(w, SETTLE - 10)
    w.ins_snd_poll()
    assert field(w, snd(5)) is None               # still turning
    frames(w, 20)
    w.ins_snd_poll()
    assert field(w, snd(5)) == bytes([1]) + FUZZ
    assert live(w, 5) == FUZZ
    set_live(w, 5, OFF)                           # turned OFF: the field goes (a stock sound byte for byte)
    w.ins_snd_poll()
    frames(w, SETTLE + 1)
    w.ins_snd_poll()
    assert field(w, snd(5)) is None and live(w, 5) == OFF


def test_a_load_wins_over_an_edit_not_written_yet(w):
    set_live(w, 2, FUZZ)
    w.ins_snd_poll()
    put(w, snd(2), TAPE)                          # a preset loaded before the edit settled
    frames(w, SETTLE + 1)
    w.ins_snd_poll()
    assert live(w, 2) == TAPE and field(w, snd(2)) == bytes([1]) + TAPE


def test_a_kit_change_writes_the_kit_left_and_takes_the_new_one(w):
    put(w, snd(1, 7), TAPE)
    set_live(w, 1, FUZZ)
    w.ins_snd_poll()                              # (not settled)
    var(w, "host_wide_kit").value = kit_addr(7)
    w.ins_snd_poll()
    assert field(w, snd(1, 0)) == bytes([1]) + FUZZ
    assert live(w, 1) == TAPE
    var(w, "host_wide_kit").value = kit_addr(0)
    w.ins_snd_poll()
    assert live(w, 1) == FUZZ


def test_another_project_is_taken_whole(w):
    put(w, snd(0), DIST)
    w.ins_snd_poll()
    set_live(w, 0, FUZZ)
    w.ins_snd_poll()
    var(w, "smp_pj_begins").value += 1            # a LOAD under way: nothing
    frames(w, SETTLE + 1)
    w.ins_snd_poll()
    assert field(w, snd(0)) == bytes([1]) + DIST
    var(w, "smp_pj_ends").value += 1
    var(w, "smp_pj_loads").value += 1             # the LOAD done: the edit dropped, the sound's field taken
    w.ins_snd_poll()
    assert live(w, 0) == DIST and field(w, snd(0)) == bytes([1]) + DIST


def test_an_old_project_is_imported_once_into_every_kit(w):
    put(w, snd(4, 9), TAPE)                       # a sound with its own field keeps it
    rec = bytearray(256)
    rec[16 * 4:16 * 4 + 16] = DIST
    buf = (ctypes.c_uint8 * 256)(*rec)
    w.ins_snd_import(buf)
    w.ins_snd_poll()
    assert field(w, snd(4, 0)) == bytes([1]) + DIST and field(w, snd(4, 128)) == bytes([1]) + DIST
    assert field(w, snd(4, 9)) == bytes([1]) + TAPE
    assert field(w, snd(5, 0)) is None            # an OFF track: nothing
    assert live(w, 4) == DIST
    assert var(w, "ins_snd_imported").value == 128


def test_a_save_gets_the_track_as_it_is(w):
    put(w, snd(6), DIST)
    w.ins_snd_poll()
    sets = var(w, "host_sets").value
    buf = (ctypes.c_uint8 * 17)()
    assert w.ins_field(snd(6), buf) == -1         # the field is the track already
    set_live(w, 6, FUZZ)
    assert w.ins_field(snd(6), buf) == 17 and bytes(buf) == bytes([1]) + FUZZ
    put(w, snd(6), FUZZ)                          # (table.c save_link writes it: ins_keep)
    set_live(w, 6, OFF)
    assert w.ins_field(snd(6), buf) == 0          # both OFF: no field
    put(w, snd(6), None)
    w.ins_snd_poll()
    assert live(w, 6) == OFF and var(w, "host_sets").value == sets   # the saves' fields are the track's: not set again
    put(w, snd(6), TAPE)                          # the sound changed, the poll has not looked: leave it
    assert w.ins_field(snd(6), buf) == -1
    assert w.ins_field(snd(6, 3), buf) == -1      # not a track of the kit that plays


def test_an_edit_right_after_a_save_is_kept(w):
    """(2026-12-26, the User's DN2: TAPE's MIX 127 read back 0) a save (table.c save_link) writes the track as it is into
    its sound's record; an edit made before the next poll looks (the UI pass applies a host's SET before ins_snd_poll) is
    the track's, not undone by the field the save wrote"""
    put(w, snd(6), DIST)
    w.ins_snd_poll()
    set_live(w, 6, TAPE)                          # edited, not settled yet
    w.ins_snd_poll()
    buf = (ctypes.c_uint8 * 17)()
    n = w.ins_field(snd(6), buf)                  # stock saves the sound: save_link writes what ins_field gives
    assert n == 17
    assert w.wish_put(snd(6), WT_INS, buf, n) == 0
    newer = bytes([2, 127]) + TAPE[2:]
    set_live(w, 6, newer)                         # MIX 127, applied in the same UI pass before ins_snd_poll
    w.ins_snd_poll()
    assert live(w, 6) == newer
    frames(w, SETTLE + 1)
    w.ins_snd_poll()
    assert live(w, 6) == newer and field(w, snd(6)) == bytes([1]) + newer
