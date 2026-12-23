"""A sound INIT (csrc/wishes/init.c), compiled for the host with the record's table: stock's initialiser runs first and once,
with its arguments; the record goes; what belongs to the machine or the track stays only when the INIT keeps the machine.
The hooks in stock's code are the emulator's (scripts/emu_clears.py)."""

from __future__ import annotations

import ctypes
import re
import shutil
import subprocess

import pytest

from .test_wishes_c import HARNESS, HOST_H, SRC, UNKNOWN, load_sound, save_sound, set_type, settle, type_of, wide_sound
from .test_wishes_c import SOURCES as TABLE

SOURCES = [*TABLE, SRC / "init.c"]
BODY = """
u32 host_body[6];
void wish_sound_body(u32 sound, u32 name, u32 type, u32 filter)
{
    host_body[0]++;
    host_body[1] = sound; host_body[2] = name; host_body[3] = type; host_body[4] = filter;
    host_body[5] = wish_find(sound) != 0;       /* the record still there while stock writes */
    host_set_type(sound, type);
}
"""
SOUND, OTHER, NONE = 0x4210D0C0, 0x4210D0C0 + 1163, 0xFFFFFFFF
ROUTES, VOICES_WAS = 0x0010, 0x0017


def kept_tags() -> set[int]:
    """INIT_KEEPS' tags, by their numbers in wish.h"""
    names = re.search(r"INIT_KEEPS\[\] = \{([^}]*)\}", (SRC / "init.c").read_text()).group(1)
    head = (SRC / "wish.h").read_text()
    return {int(re.search(rf"#define {n.strip()} (0x\w+?)u", head).group(1), 16) for n in names.split(",")}


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("wishinit")
    (d / "host.h").write_text(HOST_H)
    (d / "harness.c").write_text(HARNESS + BODY)
    out = d / "libwishinit.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-DWISH_HOST",
                        "-include", str(d / "host.h"), f"-I{SRC}", *map(str, SOURCES), str(d / "harness.c"), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    so = ctypes.CDLL(str(out))
    so.wish_find.restype = ctypes.c_void_p
    so.host_disk.restype = ctypes.POINTER(ctypes.c_uint8)
    return so


@pytest.fixture()
def w(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    set_type(lib, SOUND, 5)
    set_type(lib, OTHER, 5)
    ctypes.memset(ctypes.addressof((ctypes.c_uint32 * 6).in_dll(lib, "host_body")), 0, 24)
    return lib


def put(lib, sound, tag, data):
    assert lib.wish_put(sound, tag, data, len(data)) == 0


def get(lib, sound, tag):
    out = ctypes.create_string_buffer(256)
    n = lib.wish_get(sound, tag, out, 256)
    return out.raw[:n] if n > 0 else None


def body(lib):
    return list((ctypes.c_uint32 * 6).in_dll(lib, "host_body"))


def fill(lib, sound):
    for tag in sorted({ROUTES, *kept_tags()}):
        put(lib, sound, tag, bytes([tag & 0xFF, 1]))


def test_an_init_that_keeps_the_machine_keeps_what_belongs_to_it(w):
    fill(w, SOUND)
    w.wish_sound_init(SOUND, NONE, 5, 2)
    assert body(w) == [1, SOUND, NONE, 5, 2, 1]
    assert get(w, SOUND, ROUTES) is None
    assert VOICES_WAS in kept_tags()
    for tag in kept_tags():
        assert get(w, SOUND, tag) == bytes([tag & 0xFF, 1])


@pytest.mark.parametrize("kind", [NONE, 7])
def test_a_fresh_sound_or_another_machine_keeps_nothing(w, kind):
    fill(w, SOUND)
    w.wish_sound_init(SOUND, NONE, kind, 2)
    assert body(w)[0] == 1
    assert not w.wish_find(SOUND)


def test_the_next_sound_is_left_alone(w):
    fill(w, SOUND)
    fill(w, OTHER)
    w.wish_sound_init(SOUND, NONE, NONE, NONE)
    assert get(w, OTHER, ROUTES) == bytes([ROUTES, 1])


def test_a_sound_without_a_record_gets_none(w):
    w.wish_sound_init(SOUND, NONE, 5, 2)
    assert body(w)[0] == 1
    assert not w.wish_find(SOUND)


# -- a lamp's machine (2.0: wide.c) -----------------------------------------------------------------------------------------
LAMP, GENIE = (0x3F7F, 1), 0x0019


def a_wide_sound(w):
    """a stored sound on LAMP's machine with routes, loaded -> its stored bytes"""
    stored, _rec = wide_sound(w, *LAMP)
    load_sound(w, SOUND, stored)
    settle(w, 2)
    put(w, SOUND, ROUTES, b"routes")
    put(w, SOUND, GENIE, b"names")
    return stored


def test_an_init_keeps_a_lamps_machine_whose_lamp_is_not_in(w):
    stored = a_wide_sound(w)
    assert type_of(w, SOUND) == UNKNOWN
    w.wish_sound_init(SOUND, NONE, UNKNOWN, 2)
    assert get(w, SOUND, ROUTES) is None and get(w, SOUND, GENIE) == b"names"
    put(w, SOUND, GENIE, b"")
    assert save_sound(w, SOUND) == stored                       # its number and nothing else: the bytes it had at first
    w.host_lamp(*LAMP)
    w.wish_wide_poll()
    assert save_sound(w, SOUND) == stored


def test_an_init_keeps_a_lamps_machine_that_plays(w):
    w.host_lamp(0x2000, 3)
    w.host_lamp(*LAMP)
    stored = a_wide_sound(w)
    w.wish_wide_poll()
    set_type(w, SOUND, 65)
    w.wish_sound_init(SOUND, NONE, 65, 2)
    assert get(w, SOUND, ROUTES) is None and get(w, SOUND, GENIE) == b"names"
    put(w, SOUND, GENIE, b"")
    assert save_sound(w, SOUND) == stored


def test_an_init_before_the_record_is_read_keeps_the_machines_byte(w):
    stored, _rec = wide_sound(w, *LAMP)
    load_sound(w, SOUND, stored)
    w.wish_sound_init(SOUND, NONE, UNKNOWN, 2)
    assert save_sound(w, SOUND)[244] == stored[244]


@pytest.mark.parametrize("kind", [NONE, 7])
def test_another_machine_leaves_nothing_of_the_lamps(w, kind):
    a_wide_sound(w)
    w.wish_sound_init(SOUND, NONE, kind, 2)
    assert not w.wish_find(SOUND)
