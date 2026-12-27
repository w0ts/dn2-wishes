"""Which projects use each sample of the +Drive library (csrc/sampler/usedin.c, link command 104): the file itself, compiled
for this computer (test/usedin_host.c), with the kit's own reader of the sidecars, on a +Drive in memory."""
from __future__ import annotations

import ctypes
import re
import shutil
import struct
import subprocess
import zlib

import pytest

from dnfw.waverider import cpage
from test.test_sidecar_c import (
    FIRST,
    ROOT,
    SRC,
    Drive,
    ref_build,
    slot_head,
    slot_sector,
)

MONO, ST, FLOAT, CAP = 1, 2, 0, 16384
LIBRARY, NOHASH, NOTPCM16, PENDING = 0x20, 0x08, 0x10, 0x08


class Dn2:
    def __init__(self, so):
        self.c, self.d = so, Drive()
        so.smp_uin_rx.restype = ctypes.c_uint32
        so.host_start()

    def sample(self, k, frames=100, fmt=MONO, hash_=None):
        self.c.host_sample(k, frames, fmt, 7000 + k)
        if hash_:
            self.c.smp_id_lib_put(k, ctypes.c_uint32(hash_))

    def project(self, s, entries, *, flags=7, tie=None, name=b"P"):
        """slot S: a project, its sidecar listing ENTRIES (hash, size, flags)"""
        head = bytearray(slot_head(90000 + s))
        head[8:9] = name
        self.d.s[slot_sector(s)] = bytes(head)
        rows = [(h, size, f, 1, i, b"N") for i, (h, size, f) in enumerate(entries)]
        b = ref_build(zlib.crc32(bytes(head)) if tie is None else tie, s, rows, flags=flags)
        b = b.ljust((len(b) + 511) // 512 * 512, b"\0")
        for i in range(0, len(b), 512):
            self.d.s[FIRST + 64 * s + i // 512] = b[i:i + 512]

    def run(self, seconds):
        self.c.host_run(ctypes.byref(self.d.io), int(1500 * seconds))

    def rx(self, payload):
        rq, rp, st = struct.pack(">HB", 7, 104) + payload, ctypes.create_string_buffer(2048), ctypes.c_uint8(0)
        n = self.c.smp_uin_rx(rq, len(rq), rp, 0, ctypes.byref(st))
        assert n <= 1992
        return st.value, rp.raw[:n]

    def read(self):
        """-> the projects known, {sample: its projects}, the samples not known"""
        bits = lambda b: {8 * i + j for i, x in enumerate(b) for j in range(8) if x >> j & 1}
        used, lost, at = {}, set(), 0
        while at != 0xFFFF:
            st, r = self.rx(struct.pack("<BH", 0, at))
            assert st == 0 and r[0] == 0
            at, known, o = struct.unpack_from("<H", r, 1)[0], bits(r[3:19]), 19
            while o < len(r):
                k = struct.unpack_from("<H", r, o)[0]
                if k & 0x8000:
                    lost.add(k & 0x7FFF)
                    o += 2
                else:
                    used[k] = bits(r[o + 2:o + 18])
                    o += 18
        return known, used, lost


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """the file compiled once for each setting of STEREO"""
    if shutil.which("cc") is None:
        pytest.skip("no C compiler here")
    d = tmp_path_factory.mktemp("usedin")
    src, n = re.subn(r"\(\*\(volatile u32 \*\)0x4058F8D4u\)", "host_frames", (ROOT / "csrc/sampler/usedin.c").read_text())
    assert n == 1
    (d / "usedin.c").write_text(src)
    cc = ["cc", "-fPIC", "-O1", "-w", "-I", str(ROOT / "csrc/sampler"), "-I", str(SRC)]
    kit = [d / f"{n}.o" for n in ("sidecar", "slotchk", "stamp", "record")]
    for o in kit:                                                          # (without the page renderer's defines: as test_sidecar_c)
        subprocess.run([*cc, "-c", str(SRC / f"{o.stem}.c"), "-o", str(o)], check=True)
    for stereo in (0, 1):
        defs = cpage.page_defines() | {"STEREO": stereo, "SMP_MIRROR": "((unsigned long)host_ram)", "USEDIN_C": f'"{d / "usedin.c"}"'}
        subprocess.run([*cc, "-shared", *(f"-D{k}={v}" for k, v in defs.items()), "-o", str(d / f"usedin{stereo}.so"),
                        str(ROOT / "test/usedin_host.c"), *map(str, kit)], check=True)
    return d


@pytest.fixture
def dn2_of(built, tmp_path):
    """-> a function: STEREO 0 or 1 -> a fresh DN2 (its own copy of the code and its RAM)"""
    return lambda stereo: Dn2(ctypes.CDLL(shutil.copy(built / f"usedin{stereo}.so", tmp_path / f"u{stereo}.so")))


def test_every_sample_with_its_projects(dn2_of):
    x = dn2_of(0)
    for k in (0, 31, 32, 9000, CAP - 1):
        x.sample(k, 100 + k, MONO, 2 * k + 101)
    x.sample(5, 50)                                                        # no identity yet
    x.project(0, [(101, 64 + 200, 0x21), (2 * 31 + 101, 64 + 2 * 131, 0x21)])
    x.project(127, [(101, 64 + 200, 0x21), (2 * (CAP - 1) + 101, 64 + 2 * (99 + CAP), 0x21), (2 * 32 + 101, 9999, 0x21)])
    x.project(9, [(101, 64 + 200, 0x21)], tie=1)                            # saved since by a firmware that writes no sidecar
    x.project(10, [(101, 64 + 200, 0x21)], flags=PENDING | 7)
    x.project(11, [(0, 164, LIBRARY | NOHASH | NOTPCM16 | 1)])              # a library sample in it that has no identity
    x.project(12, [(0, 164, NOHASH | NOTPCM16 | 1)])                        # a float32 one of its own: no matter
    assert x.read() == (set(), {}, {0, 5, 31, 32, 9000, CAP - 1})           # before the sweep: nothing is known
    x.run(10)
    known, used, lost = x.read()
    assert known == set(range(128)) - {9, 10, 11}                           # (an empty slot: known, it uses none)
    assert used == {0: {0, 127}, 31: {0}, CAP - 1: {127}}                   # (32: the hash with another size is not it)
    assert lost == {5}


def test_a_save_a_copy_and_an_erase(dn2_of):
    x = dn2_of(0)
    x.sample(3, 100, MONO, 77)
    x.project(4, [(77, 264, 0x21)])
    x.run(10)
    assert x.read()[1] == {3: {4}}
    x.project(4, [], name=b"Q")                                             # saved without it
    x.c.host_saved(4)
    x.run(1)
    assert x.read()[1] == {} and 4 in x.read()[0]
    x.project(60, [(77, 264, 0x21)])                                        # copied into a slot, by a host too: seen by its sector
    x.run(70)
    assert x.read()[1] == {3: {60}}
    x.d.s[slot_sector(60)] = bytes(512)                                     # erased
    x.run(70)
    assert x.read()[1] == {} and x.read()[0] == set(range(128))


def test_a_new_sample_is_not_known_until_looked_for_and_a_replaced_one_neither(dn2_of):
    x = dn2_of(0)
    x.sample(3, 100, MONO, 77)
    x.project(4, [(77, 264, 0x21), (79, 264, 0x21)])
    x.run(10)
    x.sample(8, 100)
    st = x.rx(struct.pack("<BHII", 1, 8, 7008, 79))[0]                        # the host's identity for it
    assert st == 0 and x.read()[2] == {8}
    x.run(50)
    assert x.read()[1:] == ({3: {4}, 8: {4}}, set())
    x.c.host_sample(8, 100, MONO, 1)                                        # another sample in its place: the old identity is not its
    assert x.read()[2] == {8}
    assert x.rx(struct.pack("<BHII", 1, 8, 2, 79))[0] == 1                    # an identity for other frames
    assert x.rx(struct.pack("<BHII", 1, 9, 0, 79))[0] == 1                    # no sample there
    assert x.rx(struct.pack("<BHII", 1, 8, 1, 78))[0] == 1                    # not an identity
    assert x.rx(struct.pack("<BH", 0, CAP))[0] == 1 and x.rx(b"\2\0\0")[0] == 1


def test_a_stereo_sample_by_its_size(dn2_of):
    x = dn2_of(1)
    x.sample(3, 100, ST, 77)
    x.sample(4, 200, MONO, 77)
    x.sample(6, 100, MONO, 77)
    x.project(4, [(77, 64 + 400, 0x21)])
    x.run(10)
    assert x.read()[1] == {3: {4}, 4: {4}}


def test_a_full_library(dn2_of):
    x = dn2_of(0)
    for k in range(CAP):
        x.sample(k, 100, MONO, 2 * k + 1)
    x.project(0, [(2 * k + 1, 264, 0x21) for k in range(0, 768 * 20, 20)])
    x.run(10)
    _known, used, lost = x.read()
    assert used == {k: {0} for k in range(0, 768 * 20, 20)} and not lost


def test_nothing_while_the_library_is_busy_or_an_erase_runs(dn2_of):
    x = dn2_of(0)
    for name in ("host_busy", "smp_er_lock"):
        v = ctypes.c_int.in_dll(x.c, name)
        v.value = 1
        x.run(5)
        assert x.read()[0] == set()
        v.value = 0
