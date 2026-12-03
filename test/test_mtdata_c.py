"""Multitone's shared data in C (csrc/mtdata: the record, the envelope, the stamp, the compatibility check), compiled
for the host and driven through ctypes, against Python models of the Multitone repository's spec/envelope.md and
spec/identity.md, and against Wishes' own record code (csrc/wishes) for the spellings both must share."""

from __future__ import annotations

import ctypes
import random
import shutil
import struct
import subprocess
import zlib

import pytest

from test_wishes_c import _build, link_bytes, xxh32

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "mtdata"
REC_MAX = 488
MUST = 0x8000


@pytest.fixture(scope="module")
def mt(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("mtdata") / "libmtdata.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{SRC}",
                        str(SRC / "record.c"), str(SRC / "stamp.c"), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    for name in ("mt_xxh32", "mt_crc32", "mt_link_check"):
        getattr(L, name).restype = ctypes.c_uint32
    return L


@pytest.fixture(scope="module")
def wishes(tmp_path_factory):
    """Wishes' own record code (csrc/wishes), for the spellings both must share"""
    r, out = _build(tmp_path_factory, "wishes_for_mtdata")
    if r.returncode:
        pytest.fail(r.stderr)
    return ctypes.CDLL(str(out))


# -- Python models of the spec ---------------------------------------------------------------------------------

def tlv(fields: dict[int, bytes]) -> bytes:
    return b"".join(struct.pack(">HH", t, len(v)) + v for t, v in sorted(fields.items()))


def parse(rec: bytes) -> dict[int, bytes]:
    out, k = {}, 0
    while k < len(rec):
        t, n = struct.unpack_from(">HH", rec, k)
        out[t] = rec[k + 4:k + 4 + n]
        k += 4 + n
    return out


def spell(sections: dict[int, dict[int, bytes]]) -> tuple[bytes, int]:
    """spec/envelope.md 3: section 3 alone (unflagged) -> version 1, its fields; otherwise version 2"""
    live = {n: f for n, f in sections.items() if f}
    if set(live) <= {3}:
        return tlv(live.get(3, {})), 1
    return tlv({n: tlv(f) for n, f in live.items()}), 2


class Rec:
    """a record buffer in C memory, as a firmware holds it"""

    def __init__(self, lib, data: bytes = b"", version: int = 1):
        self.lib = lib
        self.buf = (ctypes.c_uint8 * 512)(*data)
        self.len = len(data)
        self.ver = ctypes.c_uint32(version)

    def bytes(self) -> bytes:
        return bytes(self.buf[:self.len])

    def put(self, number: int, tag: int, value: bytes, max_: int = REC_MAX) -> int:
        r = self.lib.mt_field_put(self.buf, self.len, ctypes.byref(self.ver), number, tag, value, len(value), max_)
        if r >= 0:
            self.len = r
        return r

    def get(self, number: int, tag: int):
        at, n = ctypes.c_uint32(), ctypes.c_uint32()
        if not self.lib.mt_field_find(self.buf, self.len, self.ver.value, number, tag, ctypes.byref(at),
                                      ctypes.byref(n)):
            return None
        return bytes(self.buf[at.value:at.value + n.value])


# -- the hash, the fields, the link ------------------------------------------------------------------------------

def test_xxh32_is_the_reference(mt):
    assert mt.mt_xxh32(b"", 0, 0) == 0x02CC5D05
    rnd = random.Random(1)
    data = bytes(rnd.randrange(256) for _ in range(300))
    for n in range(0, 300, 7):
        for seed in (0, 0x57495348, 0x4E324D58):
            assert mt.mt_xxh32(data, n, ctypes.c_uint32(seed)) == xxh32(data[:n], seed)


def test_crc32_is_zlibs(mt):
    for n in (0, 1, 12, 511, 512):
        b = bytes(range(256)) * 2
        assert mt.mt_crc32(b, n) == zlib.crc32(b[:n])


def test_a_version_1_link_is_wishes_link_byte_for_byte(mt):
    rec = tlv({0x10: b"routes", 0x11: b"env2"})
    lane = link_bytes(rec)                               # Wishes' lane: stored byte -> value (test_wishes_c)
    want = bytes(lane[k] for k in sorted(lane))
    h0, h1 = xxh32(rec, 0x57495348), xxh32(rec, 0x4E324D58)
    b = (ctypes.c_uint8 * 14)()

    class Link(ctypes.Structure):
        _fields_ = [("h0", ctypes.c_uint32), ("h1", ctypes.c_uint32), ("len", ctypes.c_uint32),
                    ("version", ctypes.c_uint32)]
    mt.mt_link_encode(b, ctypes.byref(Link(h0, h1, len(rec), 1)))
    assert bytes(b) == want
    k = Link()
    assert mt.mt_link_decode(b, ctypes.byref(k)) == 1 and (k.h0, k.h1, k.len) == (h0, h1, len(rec))


def test_a_version_2_link_differs_and_decodes(mt):
    class Link(ctypes.Structure):
        _fields_ = [("h0", ctypes.c_uint32), ("h1", ctypes.c_uint32), ("len", ctypes.c_uint32),
                    ("version", ctypes.c_uint32)]
    b1, b2 = (ctypes.c_uint8 * 14)(), (ctypes.c_uint8 * 14)()
    mt.mt_link_encode(b1, ctypes.byref(Link(1, 2, 30, 1)))
    mt.mt_link_encode(b2, ctypes.byref(Link(1, 2, 30, 2)))
    assert bytes(b1)[1] == 1 and bytes(b2)[1] == 2 and bytes(b1)[12:] != bytes(b2)[12:]
    k = Link()
    assert mt.mt_link_decode(b2, ctypes.byref(k)) == 2
    bad = bytearray(b2)
    bad[1] = 3
    assert mt.mt_link_decode(bytes(bad), ctypes.byref(k)) == 0   # a later version: no link
    assert mt.mt_link_decode(bytes(14), ctypes.byref(k)) == 0    # stock's zeros


def test_tlv_put_matches_wishes(mt, wishes):
    """the same edits through mt_tlv_put and Wishes' wish_tlv_put give the same bytes"""
    rnd = random.Random(2)
    a, b = (ctypes.c_uint8 * 512)(), (ctypes.c_uint8 * 512)()
    la = lb = 0
    for _ in range(400):
        tag = rnd.choice([0x10, 0x11, 0x12, 0x8001, 0x4002, 0x20])
        v = bytes(rnd.randrange(256) for _ in range(rnd.choice([0, 0, 3, 40, 200])))
        ra = mt.mt_tlv_put(a, la, tag, v, len(v), REC_MAX)
        rb = wishes.wish_tlv_put(b, lb, tag, v, len(v))
        assert ra == rb
        if ra >= 0:
            la = lb = ra
        assert bytes(a[:la]) == bytes(b[:lb])


# -- sections ----------------------------------------------------------------------------------------------------

def test_wishes_fields_stay_version_1(mt):
    r = Rec(mt)
    assert r.put(3, 0x10, b"abc") >= 0 and r.put(3, 0x11, b"de") >= 0
    assert r.ver.value == 1 and r.bytes() == tlv({0x10: b"abc", 0x11: b"de"})


def test_another_section_makes_version_2_and_back(mt):
    r = Rec(mt, tlv({0x10: b"abc"}), 1)
    assert r.put(1, 0x0003, b"L" * 40) >= 0
    want, ver = spell({1: {0x0003: b"L" * 40}, 3: {0x10: b"abc"}})
    assert (r.bytes(), r.ver.value) == (want, ver) == (want, 2)
    assert r.get(3, 0x10) == b"abc" and r.get(1, 0x0003) == b"L" * 40
    assert r.put(1, 0x0003, b"") >= 0                  # the kernel's section emptied: version 1 again
    assert (r.bytes(), r.ver.value) == (tlv({0x10: b"abc"}), 1)


def test_a_foreign_section_is_kept_byte_for_byte(mt):
    foreign = struct.pack(">HH", 0x0002, 9) + tlv({0x8077: b"zzzzz"})
    env = foreign + struct.pack(">HH", 3, 7) + tlv({0x10: b"abc"})
    r = Rec(mt, env, 2)
    assert r.put(3, 0x11, b"new") >= 0
    assert r.bytes().startswith(foreign) and r.ver.value == 2
    assert r.put(3, 0x10, b"") >= 0 and r.put(3, 0x11, b"") >= 0
    assert r.bytes() == foreign and r.ver.value == 2   # Wishes' section gone, the other one stays


def test_against_a_model_many_random_edits(mt):
    rnd = random.Random(3)
    r, model = Rec(mt), {}
    for _ in range(2000):
        number = rnd.choice([1, 2, 3, 3, 3, 9])
        tag = rnd.choice([0x1, 0x2, 0x10, 0x11, 0x8005])
        v = bytes(rnd.randrange(256) for _ in range(rnd.choice([0, 0, 1, 8, 40, 120])))
        trial = {n: dict(f) for n, f in model.items()}
        trial.setdefault(number, {})
        if v:
            trial[number][tag] = v
        else:
            trial[number].pop(tag, None)
        want, ver = spell(trial)
        got = r.put(number, tag, v)
        if len(want) > REC_MAX:
            assert got == -1
            continue
        assert got == len(want), (number, tag, len(v))
        assert (r.bytes(), r.ver.value) == (want, ver)
        model = {n: f for n, f in trial.items() if f}


def test_a_put_that_does_not_fit_changes_nothing(mt):
    r = Rec(mt, tlv({0x10: b"x" * 470}), 1)
    before = r.bytes()
    assert r.put(1, 0x3, b"L" * 40) == -1 and r.bytes() == before and r.ver.value == 1


KNOWN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint32, ctypes.c_uint32)


def test_locked_by_an_unknown_must(mt):
    known = KNOWN(lambda number, tag: int(number in (1, 3) and not (tag & MUST)))
    plain = struct.pack(">HH", 2, 8) + tlv({0x1: b"abcd"}) + struct.pack(">HH", 3, 5) + tlv({0x10: b"a"})
    assert mt.mt_rec_locked(plain, len(plain), 2, known) == 0
    must_sec = struct.pack(">HH", 0x8002, 8) + tlv({0x1: b"abcd"})
    assert mt.mt_rec_locked(must_sec, len(must_sec), 2, known) == 1
    must_field = struct.pack(">HH", 3, 5) + tlv({0x8010: b"a"})
    assert mt.mt_rec_locked(must_field, len(must_field), 2, known) == 1
    assert mt.mt_rec_locked(tlv({0x8010: b"a"}), 5, 1, known) == 1


# -- identity, the stamp, the check ----------------------------------------------------------------------------

def body(number: int, version: tuple[int, ...], brand: str, name: str) -> bytes:
    v = list(version) + [0] * (4 - len(version))
    return struct.pack(">HHBBBB16s16s", number, 0, *v, brand.encode(), name.encode())


def descriptor(me: bytes, opens: list[tuple[str, str, tuple, tuple]], types: set[int], own=(50, 62)) -> bytes:
    bits = 0
    for t in types:
        bits |= 1 << (127 - t)
    def ver(v):
        v = list(v) + [0] * (4 - len(v))
        return v[0] << 24 | v[1] << 16 | v[2] << 8 | v[3]
    blob = (me + struct.pack(">BBH16sHH", own[0], own[1], 0, bits.to_bytes(16, "big"), len(opens), 0)
            + b"".join(struct.pack(">16s16sII8x", b.encode(), n.encode(), ver(lo), ver(hi)) for b, n, lo, hi in opens))
    size = 8 + len(blob) + 4
    head = b"MTFW" + struct.pack(">HH", 1, size) + blob
    return head + struct.pack(">I", zlib.crc32(head))


class Self(ctypes.Structure):
    _fields_ = [("id", ctypes.c_void_p), ("opens", ctypes.c_void_p), ("n_opens", ctypes.c_uint32),
                ("types_run", ctypes.c_void_p), ("number", ctypes.c_uint32)]


class Uses(ctypes.Structure):
    _fields_ = [("types", ctypes.c_uint8 * 16), ("sec", ctypes.c_uint16 * 32), ("n", ctypes.c_uint32)]


WISHES = body(3, (0, 72, 1), "w0ts", "Wishes")
STOCK = body(0, (1, 12), "Elektron", "DN2")
WISHES_TYPES = {*range(0, 7), *range(8, 14), *range(17, 21), *range(50, 57)}
WISHES_DESC = descriptor(WISHES, [("Elektron", "DN2", (1, 0), (1, 12)), ("w0ts", "Wishes", (0, 1), (0, 72, 1))],
                         WISHES_TYPES)
STOCK_DESC = descriptor(STOCK, [("Elektron", "DN2", (1, 0), (1, 12))], set(range(5)), own=(0, 4))


def self_of(mt, desc: bytes):
    keep = ctypes.create_string_buffer(desc, len(desc))
    s = Self()
    assert mt.mt_desc_self(keep, len(desc), ctypes.byref(s)) == 0
    return s, keep


def stamp(mt, rec: Rec, me: bytes, types=(), records=(), seed=b"S" * 8) -> int:
    u = Uses()
    mt.mt_uses_clear(ctypes.byref(u))
    for t in types:
        mt.mt_uses_type(ctypes.byref(u), t)
    for data, ver in records:
        mt.mt_uses_record(ctypes.byref(u), data, len(data), ver)
    r = mt.mt_stamp(rec.buf, rec.len, ctypes.byref(rec.ver), REC_MAX, me, ctypes.byref(u), seed)
    if r >= 0:
        rec.len = r
    return r


def kernel_section(rec: Rec) -> bytes:
    return parse(rec.bytes()).get(1, b"") if rec.ver.value == 2 else b""


def verdict(mt, desc: bytes, ksec: bytes):
    s, keep = self_of(mt, desc)
    last = (ctypes.c_uint8 * 40)()
    return mt.mt_compatible(ctypes.byref(s), ksec, len(ksec), last), bytes(last)


def test_the_descriptor_check(mt):
    s, keep = self_of(mt, WISHES_DESC)
    assert s.number == 3 and s.n_opens == 2
    bad = bytearray(WISHES_DESC)
    bad[20] ^= 1
    assert mt.mt_desc_self(bytes(bad), len(bad), ctypes.byref(Self())) == -1


def test_the_stamp_first_and_later_saves(mt):
    r = Rec(mt, tlv({0x10: b"wishes"}), 1)
    assert stamp(mt, r, WISHES, types=(0, 50), seed=b"PIDPIDPI") > 0
    k = parse(kernel_section(r))
    assert k[1] == b"PIDPIDPI" and k[2] == WISHES and k[3] == WISHES
    assert k[4][:16] == bytes([0x80, 0, 0, 0, 0, 0, 0x20]) + bytes(9)        # types 0 and 50
    assert r.get(3, 0x10) == b"wishes"
    first = r.bytes()
    assert stamp(mt, r, WISHES, types=(0, 50), seed=b"OTHEROTH") == len(first)
    assert r.bytes() == first                          # nothing changed: the same bytes, the same link
    stamp(mt, r, STOCK, types=(0,), seed=b"OTHEROTH")
    k = parse(kernel_section(r))
    assert k[1] == b"PIDPIDPI" and k[2] == WISHES and k[3] == STOCK


def test_uses_lists_sections_and_must(mt):
    r = Rec(mt)
    foreign = struct.pack(">HH", 0x0002, 9) + tlv({0x8077: b"zzzzz"})
    stamp(mt, r, WISHES, records=[(tlv({0x10: b"a"}), 1), (foreign, 2)])
    uses = parse(kernel_section(r))[4]
    assert struct.unpack(f">{(len(uses) - 16) // 2}H", uses[16:]) == (0x8002, 0x0003)


def test_compatible(mt):
    r = Rec(mt)
    stamp(mt, r, WISHES, types=(0, 50))
    ks = kernel_section(r)
    assert verdict(mt, WISHES_DESC, ks)[0] == 0                       # Wishes opens its own
    v, last = verdict(mt, STOCK_DESC, ks)
    assert v == 1 and last == WISHES                                   # stock: not in its list (it names Wishes)
    assert verdict(mt, WISHES_DESC, b"")[0] == 0                       # no stamp: Elektron . DN2 . 1.12
    assert verdict(mt, STOCK_DESC, b"")[0] == 0
    r2 = Rec(mt)
    stamp(mt, r2, STOCK, types=(0, 60))
    assert verdict(mt, WISHES_DESC, kernel_section(r2))[0] == 3        # a type Wishes runs no engine for
    r3 = Rec(mt)
    stamp(mt, r3, STOCK, records=[(struct.pack(">HH", 0x8009, 5) + tlv({0x1: b"a"}), 2)])
    assert verdict(mt, WISHES_DESC, kernel_section(r3))[0] == 2        # a MUST section of an unknown firmware
    newer = body(3, (0, 99), "w0ts", "Wishes")
    r4 = Rec(mt)
    stamp(mt, r4, newer)
    assert verdict(mt, WISHES_DESC, kernel_section(r4))[0] == 1        # a later Wishes than this one


def test_the_stamp_sector(mt):
    r = Rec(mt)
    stamp(mt, r, WISHES, types=(1,))
    ks = kernel_section(r)
    sec = (ctypes.c_uint8 * 512)()
    assert mt.mt_stamp_sector(sec, 0x12345678, ks, len(ks)) == 0
    raw = bytes(sec)
    assert raw[:4] == b"MTWS" and struct.unpack_from(">I", raw, 12 + len(ks))[0] == zlib.crc32(raw[:12 + len(ks)])
    p, n = ctypes.c_void_p(), ctypes.c_uint32()
    assert mt.mt_stamp_read(sec, 0x12345678, ctypes.byref(p), ctypes.byref(n)) == 1
    assert ctypes.string_at(p, n.value) == ks
    assert mt.mt_stamp_read(sec, 0x12345679, ctypes.byref(p), ctypes.byref(n)) == 0   # the place written since
    bad = bytearray(raw)
    bad[20] ^= 1
    assert mt.mt_stamp_read(bytes(bad), 0x12345678, ctypes.byref(p), ctypes.byref(n)) == 0
