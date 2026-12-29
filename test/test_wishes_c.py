"""The wishes record's C (csrc/wishes, docs/design/system/wishes-record.md), compiled for the host and driven through ctypes:
the table against a model under every way a sound moves, the record's spelling and hash, the link in the stored
sound's lane, and the +Drive cells over a fake +Drive (a power cut, a torn cell, ERASE's lock, a full queue).

What only the firmware can show (the four hooks at stock's routines, the cells on a real eMMC) is the emulator's and
the unit's; test_wishes.py checks the target build and its stubs' bytes."""

from __future__ import annotations

import ctypes
import pathlib
import random
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "wishes"
SOURCES = [SRC / "table.c", SRC / "tlv.c", SRC / "store.c", SRC / "wide.c", ROOT / "csrc" / "mtdata" / "record.c",
           ROOT / "csrc" / "mtdata" / "stamp.c", ROOT / "csrc" / "mtdata" / "wtype.c"]

CELL0, CELLS = 0x5D8000, 92160   # v0.69.2 (csrc/include/dmove.h)
SOUND = 1163
W_DIRTY, W_DISK, W_WANT, W_MISSING, W_LOCKED = 1, 2, 4, 8, 16
LANE = {4: 36, 8: 44, 12: 52, 16: 60, 20: 68, 24: 76, 28: 84}     # lane id -> stored byte

HOST_H = r"""
extern int host_blk_read(unsigned s, unsigned n, void *p);
extern int host_blk_write(unsigned s, unsigned n, const void *p);
extern unsigned host_ready, host_sectors, host_frames;
#define WISH_BLK_READ(s, n, p) host_blk_read(s, n, p)
#define WISH_BLK_WRITE(s, n, p) host_blk_write(s, n, p)
#define WISH_BLK_READY host_ready
#define WISH_BLK_SECTORS host_sectors
#define WISH_FRAMES host_frames
extern unsigned char host_live_type(unsigned live);
#define WISH_LIVE_TYPE(live) host_live_type(live)
#define WIDE_FIRST 64u
#define WIDE_N 32u
extern void host_set_type(unsigned live, unsigned t), host_to_voices(unsigned live, unsigned t);
extern unsigned host_wide_kit;
#define KIT host_wide_kit
#define SET_TYPE(live, t) host_set_type(live, t)
#define TO_VOICES(live, t) host_to_voices(live, t)
"""

HARNESS = r"""
#include <string.h>
#include "wish.h"
u8 wish_host_area[WISH_O_END] __attribute__((aligned(16)));
int smp_er_lock = 0;
volatile u32 ins_wr_head = 0;
unsigned host_ready = 1, host_sectors = 0x800000, host_frames = 0;
unsigned host_reads = 0, host_writes = 0, host_fail = 0;
u32 host_shift_moves = 0;
void mt_prog_item(u32 saved) { (void)saved; }   /* item.c: Multitone's bar on a guest boot (guestbar.c): none here */
static u8 disk[92160u * 512u];
/* a live sound's machine type, by its address (a number here): what stock's setter writes and its memcpy carries */
static u8 live_types[1u << 20];
u8 host_live_type(u32 live) { return live_types[live & 0xFFFFFu]; }
void host_set_type(u32 live, u32 t) { live_types[live & 0xFFFFFu] = (u8)t; }
/* csrc/sampler/lamps.c's slots: the wide machines that are in, in the order their lamps were read (host_lamps) */
u32 smp_wide[WIDE_N], smp_wide_n = 0, smp_wide_gen = 0;
u32 smp_wide_word(u32 t) { return t - WIDE_FIRST < smp_wide_n ? smp_wide[t - WIDE_FIRST] : 0u; }
u32 smp_wide_slot(u32 word)
{
    for (u32 k = 0; k < smp_wide_n; k++)
        if (smp_wide[k] == word)
            return WIDE_FIRST + k;
    return 0;
}
void host_lamp(u32 owner, u32 machine) { smp_wide[smp_wide_n++] = WIDE_WORD(owner, machine); smp_wide_gen++; }
void host_no_lamps(void) { smp_wide_n = 0; smp_wide_gen++; }
unsigned host_wide_kit = 0, host_voiced = 0, host_said = 0;     /* the kit that plays; tracks put in their voices; messages */
void host_to_voices(unsigned live, unsigned t) { (void)live; host_voiced |= 1u << t; }
void lc_msg_local(const char *text, u32 d) { (void)text; (void)d; host_said++; }
int host_blk_read(unsigned s, unsigned n, void *p)
{
    if (host_fail) return -1;
    host_reads++;
    if (n != 512u || s < 0x5D8000u || s >= 0x5D8000u + 92160u) { memset(p, 0, n); return 0; }
    memcpy(p, disk + 512u * (s - 0x5D8000u), 512u);
    return 0;
}
int host_blk_write(unsigned s, unsigned n, const void *p)
{
    if (host_fail) return -1;
    host_writes++;
    if (n != 512u || s < 0x5D8000u || s >= 0x5D8000u + 92160u) return -2;
    memcpy(disk + 512u * (s - 0x5D8000u), p, 512u);
    return 0;
}
u8 *host_disk(void) { return disk; }
void host_reboot(void)              /* RAM is lost; the +Drive stays */
{
    wish_ready = 0;
    wish_pend_head = wish_pend_tail = 0;
    wish_busy = 0;
    wish_q_head = wish_q_tail = 0;
    wish_wants = 0;
    wish_init();
}
void host_erase(void) { memset(disk, 0, sizeof disk); }
void host_zero(void)                /* every counter, between tests */
{
    wish_reentered = wish_full = 0;
    wish_loads = wish_links_in = wish_saves = wish_links_out = wish_copies = wish_carries = wish_clears = 0;
    wish_cells_written = wish_cells_found = wish_cells_read = wish_resolved = wish_missing = 0;
    wish_pend_lost = wish_io_fails = 0;
    wish_queued = wish_q_max = 0;
    wish_save_busy = wish_save_lost = wish_save_stale = 0;
    wish_wide_in = wish_wide_out = wish_wide_lost = wish_wide_set = wish_wide_fresh = 0;
    smp_wide_n = 0;
    host_wide_kit = 0;
    wish_wide_poll();                   /* (what it has said before is said) */
    host_voiced = host_said = 0;
    memset(live_types, 0, sizeof live_types);
    host_reads = host_writes = 0;
    ins_wr_head = 0;
}
"""


def _build(tmp_path_factory, name, extra=()):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp(name)
    (d / "host.h").write_text(HOST_H)
    (d / "harness.c").write_text(HARNESS)
    out = d / "libwishes.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-DWISH_HOST", *extra, "-include", str(d / "host.h"), f"-I{SRC}",
                        *map(str, SOURCES), str(d / "harness.c"), "-o", str(out)],
                       capture_output=True, text=True)
    return r, out


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    r, out = _build(tmp_path_factory, "wishes")
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    L.wish_find.restype = ctypes.c_void_p
    L.wish_add.restype = ctypes.c_void_p
    L.host_disk.restype = ctypes.POINTER(ctypes.c_uint8)
    for name in ("wish_xxh32",):
        getattr(L, name).restype = ctypes.c_uint32
    return L


@pytest.fixture()
def w(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    for name in ("smp_er_lock", "host_fail"):
        ctypes.c_int.in_dll(lib, name).value = 0
    for name in ("wish_put_wait", "wish_got_state"):
        ctypes.c_uint32.in_dll(lib, name).value = 0
    ctypes.c_uint.in_dll(lib, "host_frames").value = 0
    return lib


def u32(lib, name):
    return ctypes.c_uint32.in_dll(lib, name).value


def entry(lib, sound):
    """-> (h0, h1, len, flags, rec) or None"""
    p = lib.wish_find(ctypes.c_uint32(sound))
    if not p:
        return None
    b = ctypes.string_at(p, 12 + 488)
    import struct
    h0, h1, n, flags = struct.unpack_from("<IIHB", b)
    return h0, h1, n, flags, b[12:12 + n]


def put(lib, sound, tag, value: bytes) -> int:
    return lib.wish_put(ctypes.c_uint32(sound), ctypes.c_uint32(tag), value, len(value))


def get(lib, sound, tag):
    out = ctypes.create_string_buffer(488)
    n = lib.wish_get(ctypes.c_uint32(sound), ctypes.c_uint32(tag), out, 488)
    return None if n < 0 else out.raw[:n]


def save(lib, sound, stored: bytearray | None = None) -> bytearray:
    stored = stored if stored is not None else bytearray(359)
    buf = (ctypes.c_uint8 * 359).from_buffer(stored)
    lib.wish_save(buf, ctypes.c_uint32(sound))
    return stored


def load(lib, sound, stored: bytearray) -> None:
    buf = (ctypes.c_uint8 * 359).from_buffer(stored)
    lib.wish_load(ctypes.c_uint32(sound), buf)


def set_type(lib, sound, t):
    lib.host_set_type(ctypes.c_uint32(sound), ctypes.c_uint32(t))


def type_of(lib, sound):
    return lib.host_live_type(ctypes.c_uint32(sound)) & 0xFF


UNKNOWN, TYPE_AT = 50, 244                                       # wish.h WT_UNKNOWN, WISH_TYPE_STORED


def load_sound(lib, sound, stored):
    """stock's LOAD with our two hooks: the link (wish_load), then the machine's byte (hooks.S wish_type_load_stub)"""
    load(lib, sound, stored)
    b = stored[TYPE_AT]
    set_type(lib, sound, lib.wish_wide_now(ctypes.c_uint32(sound)) if 0x80 <= b < 0xFF else b if b == 0xFF or b <= 62 else 0)


def save_sound(lib, sound) -> bytearray:
    """stock's SAVE with our two hooks: wish_save, then the machine's byte (hooks.S wish_type_save_stub). The buffer
    starts with a wide byte of some other sound: stock's caller may hand over one it used before"""
    stored = bytearray(359)
    stored[TYPE_AT] = 0x91
    save(lib, sound, stored)
    t = type_of(lib, sound)
    if t != UNKNOWN and not 64 <= t < 128:
        stored[TYPE_AT] = t
    elif not stored[TYPE_AT] & 0x80:
        stored[TYPE_AT] = UNKNOWN                                   # (a runtime type is never stored)
    return stored


def copy_sound(lib, dst, src, n=SOUND):
    """stock's memcpy of N bytes through our stub: the live types move with the bytes"""
    types = [(dst + at, type_of(lib, src + at)) for at in range(n)]
    lib.wish_on_memcpy(dst, src, n)
    for at, t in types:
        set_type(lib, at, t)


def settle(lib, passes=64):
    f = ctypes.c_uint.in_dll(lib, "host_frames")
    for _ in range(passes):
        f.value += 800
        lib.wish_poll()


# -- the hash ------------------------------------------------------------------------------------------------

def xxh32(data: bytes, seed: int) -> int:
    P1, P2, P3, P4, P5 = 2654435761, 2246822519, 3266489917, 668265263, 374761393
    M = 0xFFFFFFFF

    def rotl(x, r):
        return ((x << r) | (x >> (32 - r))) & M

    def rnd(v, lane):
        return rotl((v + lane * P2) & M, 13) * P1 & M
    n, i = len(data), 0
    if n >= 16:
        v = [(seed + P1 + P2) & M, (seed + P2) & M, seed, (seed - P1) & M]
        while i + 16 <= n:
            for k in range(4):
                v[k] = rnd(v[k], int.from_bytes(data[i + 4 * k:i + 4 * k + 4], "little"))
            i += 16
        h = (rotl(v[0], 1) + rotl(v[1], 7) + rotl(v[2], 12) + rotl(v[3], 18)) & M
    else:
        h = (seed + P5) & M
    h = (h + n) & M
    while i + 4 <= n:
        h = rotl((h + int.from_bytes(data[i:i + 4], "little") * P3) & M, 17) * P4 & M
        i += 4
    while i < n:
        h = rotl((h + data[i] * P5) & M, 11) * P1 & M
        i += 1
    h ^= h >> 15
    h = h * P2 & M
    h ^= h >> 13
    h = h * P3 & M
    return h ^ (h >> 16)


def link_bytes(rec: bytes) -> dict[int, int]:
    """-> stored byte -> value: the link csrc/wishes/table.c writes for REC (scripts/emu_wishes.py uses it too)"""
    h0, h1 = xxh32(rec, 0x57495348), xxh32(rec, 0x4E324D58)
    seed = 0x5701 ^ h0 ^ (((h1 << 7) | (h1 >> 25)) & 0xFFFFFFFF) ^ (len(rec) << 16)
    x = xxh32(b"", seed & 0xFFFFFFFF)
    words = {36: 0x5701, 44: h0 >> 16, 52: h0 & 0xFFFF, 60: h1 >> 16, 68: h1 & 0xFFFF, 76: len(rec),
             84: (x ^ (x >> 16)) & 0xFFFF}
    return {at + k: (v >> (8 - 8 * k)) & 0xFF for at, v in words.items() for k in (0, 1)}


def cell_bytes(rec: bytes) -> bytes:
    """-> the cell csrc/wishes/store.c writes for REC"""
    h0, h1 = xxh32(rec, 0x57495348), xxh32(rec, 0x4E324D58)
    c = bytearray(512)
    c[:8] = b"DN2W\x01\x01" + len(rec).to_bytes(2, "big")
    c[8:16] = h0.to_bytes(4, "big") + h1.to_bytes(4, "big")
    c[20:20 + len(rec)] = rec
    a, b = 1, 0
    for x in c[:508]:
        a += x
        b += a
    c[508:] = ((((b << 16) ^ a) & 0xFFFFFFFF) ^ 0x57495348).to_bytes(4, "big")
    return bytes(c)


def test_xxh32_known_values(lib):
    assert lib.wish_xxh32(b"", 0, 0) == 0x02CC5D05            # the published empty-input value
    assert xxh32(b"", 0) == 0x02CC5D05
    assert lib.wish_xxh32(b"a", 1, 0) == xxh32(b"a", 0) == 0x550D7456


def test_xxh32_matches_the_reference_at_every_length_and_alignment(lib):
    rnd = random.Random(1)
    for n in range(0, 140):
        for off in range(4):
            data = bytes(rnd.randrange(256) for _ in range(n + off))
            seed = rnd.randrange(1 << 32)
            buf = ctypes.create_string_buffer(data, len(data))
            got = lib.wish_xxh32(ctypes.byref(buf, off), n, ctypes.c_uint32(seed))
            assert got == xxh32(data[off:], seed), (n, off)


# -- the record's spelling -----------------------------------------------------------------------------------

def spell(fields: dict[int, bytes]) -> bytes:
    return b"".join(t.to_bytes(2, "big") + len(v).to_bytes(2, "big") + v for t, v in sorted(fields.items()))


def test_fields_are_spelled_one_way_whatever_the_order_of_edits(w):
    rnd = random.Random(2)
    model: dict[int, bytes] = {}
    for _ in range(600):
        tag = rnd.choice([1, 2, 3, 0x10, 0x4005, 0x7FFF, 0x0100])
        v = bytes(rnd.randrange(256) for _ in range(rnd.choice([0, 0, 1, 2, 5, 16, 40])))
        before = entry(w, 0x1000)
        r = put(w, 0x1000, tag, v)
        new = dict(model)
        if v:
            new[tag] = v
        else:
            new.pop(tag, None)
        if len(spell(new)) > 488:
            assert r == -4
            # nothing changed but the dirty mark
            assert entry(w, 0x1000)[4] == (before[4] if before else b"")
            continue
        assert r == 0
        model = new
        e = entry(w, 0x1000)
        assert e is not None and e[4] == spell(model)
        assert w.wish_tlv_valid(e[4], len(e[4])) == 1
        for t in (1, 2, 3, 0x10, 0x4005, 0x7FFF, 0x0100):
            assert get(w, 0x1000, t) == model.get(t)


def test_a_record_that_does_not_fit_is_refused_whole(w):
    assert put(w, 0x2000, 5, bytes(484)) == 0                  # 4 + 484 = 488: full
    assert put(w, 0x2000, 6, b"x") == -4
    assert put(w, 0x2000, 5, bytes(485)) == -4
    assert get(w, 0x2000, 5) == bytes(484)


def test_invalid_spellings_are_refused(w):
    good = spell({1: b"ab", 2: b""})
    assert w.wish_tlv_valid(good, len(good)) == 1
    for bad in (spell({2: b"a"}) + spell({1: b"b"}),         # out of order
                spell({1: b"a"}) + spell({1: b"b"}),         # repeated
                good[:-1] + b"\x00\x05",                       # runs past the end
                good + b"\x00"):                               # a partial header
        assert w.wish_tlv_valid(bad, len(bad)) == 0


def test_fields_tied_to_the_machine_are_dropped_and_the_rest_kept(w):
    rec = bytearray(spell({0x0001: b"keep", 0x4002: b"drop", 0x8003: b"must", 0xC004: b"both"}))
    rec += bytes(488 - len(rec))
    buf = (ctypes.c_uint8 * 488).from_buffer(rec)
    n = w.wish_tlv_drop_machine(buf, len(spell({0x0001: b"keep", 0x4002: b"drop", 0x8003: b"must", 0xC004: b"both"})))
    assert bytes(rec[:n]) == spell({0x0001: b"keep", 0x8003: b"must"})


# -- the link in the stored sound -----------------------------------------------------------------------------

def link_of(stored: bytes):
    h0, h1, n = ctypes.c_uint32(), ctypes.c_uint32(), ctypes.c_uint32()
    return h0, h1, n


def read_link(lib, stored: bytes):
    h0, h1, n = ctypes.c_uint32(), ctypes.c_uint32(), ctypes.c_uint32()
    buf = (ctypes.c_uint8 * 359).from_buffer_copy(stored)
    ok = lib.wish_link_read(buf, ctypes.byref(h0), ctypes.byref(h1), ctypes.byref(n))
    return (h0.value, h1.value, n.value) if ok else None


def test_the_link_lives_in_the_lane_and_nowhere_else(w):
    rnd = random.Random(3)
    for _ in range(200):
        stored = bytearray(rnd.randrange(256) for _ in range(359))
        before = bytes(stored)
        h0, h1, n = rnd.randrange(1 << 32), rnd.randrange(1 << 32), rnd.randrange(1, 489)
        w.wish_link_write((ctypes.c_uint8 * 359).from_buffer(stored), ctypes.c_uint32(h0), ctypes.c_uint32(h1), n, 1)
        lane = {b for at in LANE.values() for b in (at, at + 1)}
        assert all(stored[k] == before[k] for k in range(359) if k not in lane)
        assert stored[36] == 0x57 and stored[37] == 1
        assert stored[92] == before[92] and stored[93] == before[93]      # id 32: a stock unit's sink, left alone
        assert read_link(w, stored) == (h0, h1, n)


def test_a_lane_that_is_not_our_link_is_no_link(w):
    rnd = random.Random(4)
    assert read_link(w, bytes(359)) is None                    # every stock-saved sound
    stored = bytearray(359)
    w.wish_link_write((ctypes.c_uint8 * 359).from_buffer(stored), 1, 2, 30, 1)
    for at in [b for a in LANE.values() for b in (a, a + 1)]:   # any one byte changed: refused
        for flip in (1, 0x80):
            bad = bytearray(stored)
            bad[at] ^= flip
            assert read_link(w, bad) is None, (at, flip)
    # Overtone 1.2 writes its words at 36, 44, .. 92 (docs/research/others/overtone-map.md 1b): random words are never a link
    hits = 0
    for _ in range(20000):
        other = bytearray(359)
        for a in list(LANE.values()) + [92]:
            other[a], other[a + 1] = rnd.randrange(256), rnd.randrange(256)
        other[36] = 0x57 if rnd.random() < 0.5 else other[36]
        other[37] = 1 if rnd.random() < 0.5 else other[37]
        hits += read_link(w, other) is not None
    assert hits == 0


# -- the table under every way a sound moves -------------------------------------------------------------------

def test_copies_carries_and_clears_against_a_model(w):
    rnd = random.Random(5)
    base = 0x41000000
    slots = [base + SOUND * k for k in range(40)]
    model: dict[int, bytes] = {}
    for step in range(3000):
        op = rnd.random()
        if op < 0.3:
            s = rnd.choice(slots)
            v = bytes([step & 255, step >> 8 & 255])
            assert put(w, s, 1, v) == 0
            model[s] = v
        elif op < 0.5:
            d, s = rnd.sample(slots, 2)
            w.wish_on_memcpy(d, s, SOUND)
            if s in model:
                model[d] = model[s]
            else:
                model.pop(d, None)
        elif op < 0.7:
            k = rnd.randrange(1, 6)
            a, b = rnd.randrange(0, 40 - k + 1), rnd.randrange(0, 40 - k + 1)
            if abs(a - b) < k:
                continue                    # memcpy of overlapping blocks is not a thing stock does
            src, dst = slots[a], slots[b]
            w.wish_on_memcpy(dst, src, SOUND * k)
            moved = {dst + (s - src): v for s, v in model.items() if src <= s < src + SOUND * k}
            model = {s: v for s, v in model.items() if not dst <= s < dst + SOUND * k}
            model.update(moved)
        elif op < 0.8:
            k = rnd.randrange(1, 4)
            a = rnd.randrange(0, 40 - k + 1)
            w.wish_on_memset(slots[a], 0, SOUND * k)
            model = {s: v for s, v in model.items() if not slots[a] <= s < slots[a] + SOUND * k}
        elif op < 0.9:
            s = rnd.choice(slots)
            w.wish_drop(s)
            model.pop(s, None)
        else:                               # an unrelated copy that ends inside a sound changes nothing
            s = rnd.choice(slots)
            w.wish_on_memcpy(s + 20, 0x50000000, SOUND)
        for s in slots:
            assert get(w, s, 1) == model.get(s), (step, hex(s))
        assert u32(w, "wish_n") == len(model)
    assert u32(w, "wish_full") == 0


def test_a_block_holding_hundreds_of_records_carries_every_one(w):
    base = 0x43000000
    for k in range(300):
        assert put(w, base + SOUND * k, 1, k.to_bytes(2, "big")) == 0
    w.wish_on_memcpy(base + 0x1000000, base, SOUND * 300)
    assert all(get(w, base + 0x1000000 + SOUND * k, 1) == k.to_bytes(2, "big") for k in range(300))
    assert u32(w, "wish_full") == 0 and u32(w, "wish_n") == 600


def test_a_copy_between_untracked_blocks_leaves_the_index_unwalked(w):
    """2026-11-14 (the preset-transfer freeze study): wish_carry called shift(i, 0) on every stock memcpy of a
    sound or more, walking the index from i to wish_n for nothing. A copy that carries and clears nothing must
    leave the index as it was and move no key."""
    base = 0x43000000
    for k in range(300):
        assert put(w, base + SOUND * k, 1, k.to_bytes(2, "big")) == 0
    keys = (ctypes.c_uint32 * 300).in_dll(w, "wish_host_area")      # KEYS: the area's first u32s
    before = [keys[k] for k in range(300)]
    ctypes.c_uint32.in_dll(w, "host_shift_moves").value = 0
    w.wish_on_memcpy(0x41000000, 0x40000000, 0x10000)      # both blocks below every tracked sound
    assert u32(w, "host_shift_moves") == 0
    assert [keys[k] for k in range(300)] == before and u32(w, "wish_n") == 300
    assert all(get(w, base + SOUND * k, 1) == k.to_bytes(2, "big") for k in range(300))


def test_a_copy_inside_one_block_moves_overlapping_sounds_whole(w):
    base = 0x42000000
    for k in range(4):
        assert put(w, base + SOUND * k, 1, bytes([k + 1])) == 0
    w.wish_on_memcpy(base + SOUND, base, SOUND * 3)     # an overlapping move by one sound (a memmove)
    assert [get(w, base + SOUND * k, 1) for k in range(4)] == [b"\x01", b"\x01", b"\x02", b"\x03"]


OTHERS = 8192 - 2467                                               # the entries any address may take (WISH_HOME_MAX)


def test_the_table_full_is_counted_and_nothing_is_corrupted(w):
    for k in range(OTHERS):
        assert put(w, 0x10000 + 4 * k, 1, b"x") == 0
    assert put(w, 0x9000000, 1, b"y") == -1
    assert u32(w, "wish_full") >= 1
    assert get(w, 0x10000, 1) == b"x" and get(w, 0x10000 + 4 * (OTHERS - 1), 1) == b"x"
    w.wish_on_memset(0x10000, 0, 4 * 8192)
    assert u32(w, "wish_n") == 0
    assert put(w, 0x9000000, 1, b"y") == 0


def test_a_mutator_that_finds_the_lock_taken_does_nothing_and_counts(w):
    """wish_add / wish_drop (the loader's and the editors' own calls) still give up and count"""
    put(w, 0x3000, 1, b"a")
    ctypes.c_uint8.in_dll(w, "wish_busy").value = 0x80
    w.wish_drop(ctypes.c_uint32(0x3000))
    assert not w.wish_add(ctypes.c_uint32(0x5000))
    ctypes.c_uint8.in_dll(w, "wish_busy").value = 0
    assert get(w, 0x3000, 1) == b"a" and get(w, 0x5000, 1) is None and u32(w, "wish_reentered") == 2


# (2026-11-21) a copy, carry or clear that finds the lock taken is queued and done by the holder before it lets go
# (table.c op_locked, wish_give). Before, it was dropped: a kit sound copied then had no record (no W_ATT either, so
# the attenuverter converted it a second time, csrc/matrix/atten.c)

def held(w):
    ctypes.c_uint8.in_dll(w, "wish_busy").value = 0x80          # another caller holds the lock (wish_take)


def test_a_copy_that_finds_the_lock_taken_is_done_by_the_holder(w):
    put(w, 0x3000, 1, b"a")
    held(w)
    w.wish_on_memcpy(0x3000 + SOUND, 0x3000, SOUND)
    assert get(w, 0x3000 + SOUND, 1) is None and u32(w, "wish_queued") == 1     # waiting: the holder is mid-edit
    w.wish_give()                                                               # the holder lets go
    assert get(w, 0x3000 + SOUND, 1) == b"a"
    assert u32(w, "wish_reentered") == 0 and ctypes.c_uint8.in_dll(w, "wish_busy").value == 0
    assert u32(w, "wish_q_head") == u32(w, "wish_q_tail")


def test_queued_ops_run_in_the_order_they_came(w):
    put(w, 0x3000, 1, b"a")
    put(w, 0x9000, 1, b"z")
    held(w)
    w.wish_on_memcpy(0x9000, 0x3000, SOUND)                    # z's place gets a's record ...
    w.wish_on_memset(0x9000, 0, SOUND)                         # ... then is overwritten: nothing
    w.wish_on_memcpy(0x6000, 0x3000, SOUND)
    w.wish_on_memcpy(0x20000, 0x3000 - 0x100, 4 * SOUND)       # a block holding a's sound: carried
    w.wish_give()
    assert get(w, 0x9000, 1) is None and get(w, 0x6000, 1) == b"a" and get(w, 0x20100, 1) == b"a"
    assert u32(w, "wish_queued") == 4 and u32(w, "wish_reentered") == 0


def test_a_full_queue_drops_and_counts_the_rest(w):
    put(w, 0x3000, 1, b"a")
    held(w)
    for k in range(17):
        w.wish_on_memcpy(0x100000 + 0x1000 * k, 0x3000, SOUND)
    w.wish_give()
    got = [get(w, 0x100000 + 0x1000 * k, 1) for k in range(17)]
    assert got[:16] == [b"a"] * 16 and got[16] is None
    assert u32(w, "wish_reentered") == 1 and u32(w, "wish_q_max") == 16


def test_a_copy_without_contention_is_done_at_once(w):
    put(w, 0x3000, 1, b"a")
    w.wish_on_memcpy(0x3000 + SOUND, 0x3000, SOUND)
    assert get(w, 0x3000 + SOUND, 1) == b"a" and u32(w, "wish_queued") == 0


def test_negative_control_the_build_before_drops_the_copy(tmp_path_factory):
    """the same scenario on the table as it was (-DWISH_NO_QUEUE): the copy is lost, so the check above can fail"""
    r, out = _build(tmp_path_factory, "wishes-noqueue", ("-DWISH_NO_QUEUE",))
    assert r.returncode == 0, r.stderr
    L = ctypes.CDLL(str(out))
    L.wish_find.restype = ctypes.c_void_p
    L.wish_add.restype = ctypes.c_void_p
    L.host_erase()
    L.host_reboot()
    L.host_zero()
    put(L, 0x3000, 1, b"a")
    held(L)
    L.wish_on_memcpy(0x3000 + SOUND, 0x3000, SOUND)
    L.wish_give()
    assert get(L, 0x3000 + SOUND, 1) is None and u32(L, "wish_reentered") == 1


# (2026-12-17, lanezero, docs/design/system/wishes-lock.md) a save or a load that finds the lock taken. The holder is a
# caller the save interrupted and cannot run until it returns: the save links from the table as it stands when no
# change is under way (wish_wseq even), queues what it would have changed for the holder (Q_SETTLE), and a load is
# queued (Q_LOAD). Before, both gave up: the stored sound's lane empty, the loaded sound without its record.

def test_a_save_that_finds_the_lock_taken_links_as_a_free_save(w):
    put(w, 0x6000, 7, b"routes")
    free = save(w, 0x6000)                                       # clean and on its way to the +Drive now
    held(w)
    busy = save(w, 0x6000)
    w.wish_give()
    assert busy == free and read_link(w, busy) is not None
    assert u32(w, "wish_save_busy") == 1 and u32(w, "wish_save_lost") == 0


def test_a_busy_save_of_an_edited_record_is_settled_by_the_holder(w):
    put(w, 0x6200, 7, b"routes")
    held(w)
    stored = save(w, 0x6200)                                     # edited, never hashed: hashed here, not filed
    e = entry(w, 0x6200)
    assert e[3] & W_DIRTY and u32(w, "wish_queued") == 1
    h0, h1, n = read_link(w, stored)
    assert (h0, h1) == (xxh32(e[4], 0x57495348), xxh32(e[4], 0x4E324D58)) and n == len(e[4])
    w.wish_give()                                                # the holder: hashed, filed for the +Drive
    e = entry(w, 0x6200)
    assert (e[0], e[1]) == (h0, h1) and e[3] & W_DISK and not e[3] & W_DIRTY
    settle(w)
    disk = w.host_disk()
    assert bytes(disk[512 * (h0 % CELLS):512 * (h0 % CELLS) + 512]) == cell_bytes(e[4])
    assert u32(w, "wish_save_stale") == 0


def test_a_record_edited_again_before_the_holder_settles_is_counted_stale(w):
    put(w, 0x6300, 7, b"routes")
    held(w)
    save(w, 0x6300)
    put(w, 0x6300, 7, b"other")                                  # (wish_put edits without the lock)
    w.wish_give()
    assert u32(w, "wish_save_stale") == 1


def test_a_save_while_the_index_is_mid_change_is_not_linked_and_counted(w):
    put(w, 0x6400, 7, b"routes")
    save(w, 0x6400)
    held(w)
    seq = ctypes.c_uint32.in_dll(w, "wish_wseq")
    seq.value |= 1                                               # a holder inside add / remove_run / a carry
    stored = save(w, 0x6400)
    seq.value += 1
    w.wish_give()
    assert read_link(w, stored) is None and u32(w, "wish_save_lost") == 1


def test_a_sound_without_a_record_saved_while_busy_has_no_link_and_loses_nothing(w):
    held(w)
    stored = save(w, 0x6500)
    w.wish_give()
    assert read_link(w, stored) is None and u32(w, "wish_save_lost") == 0


def test_every_held_change_is_bracketed(w):
    """the index changes (add, drop, copy, carry, clear, load, save) leave wish_wseq even, each moving it by 2"""
    seq = ctypes.c_uint32.in_dll(w, "wish_wseq")
    s0 = seq.value
    put(w, 0x7000, 7, b"a")                                      # wish_add
    w.wish_on_memcpy(0x7000 + SOUND, 0x7000, SOUND)              # copy
    w.wish_on_memcpy(0x20000, 0x7000 - 0x100, 4 * SOUND)         # carry
    w.wish_on_memset(0x7000 + SOUND, 0, SOUND)                   # clear
    stored = save(w, 0x7000)                                     # save
    load(w, 0x9000, stored)                                      # load
    w.wish_drop(ctypes.c_uint32(0x9000))                         # drop
    assert seq.value % 2 == 0 and seq.value - s0 == 2 * 7


def test_a_load_that_finds_the_lock_taken_is_done_by_the_holder(w):
    put(w, 0x6600, 7, b"routes")
    stored = save(w, 0x6600)
    held(w)
    load(w, 0x6800, stored)
    assert entry(w, 0x6800) is None and u32(w, "wish_queued") == 1   # waiting: the holder is mid-edit
    w.wish_give()
    assert get(w, 0x6800, 7) == b"routes"


def test_negative_control_the_build_before_stores_an_empty_lane(tmp_path_factory):
    """the same busy save on the table as it was (-DWISH_NO_BUSY_SAVE): no link, so the checks above can fail"""
    r, out = _build(tmp_path_factory, "wishes-nobusysave", ("-DWISH_NO_BUSY_SAVE",))
    assert r.returncode == 0, r.stderr
    L = ctypes.CDLL(str(out))
    L.wish_find.restype = ctypes.c_void_p
    L.wish_add.restype = ctypes.c_void_p
    L.host_erase()
    L.host_reboot()
    L.host_zero()
    put(L, 0x6000, 7, b"routes")
    save(L, 0x6000)
    held(L)
    busy = save(L, 0x6000)
    L.wish_give()
    assert read_link(L, busy) is None and u32(L, "wish_reentered") == 1


# -- load, save, the +Drive -----------------------------------------------------------------------------------

def test_a_stock_saved_sound_loads_with_no_record(w):
    put(w, 0x5000, 1, b"old")
    load(w, 0x5000, bytearray(359))             # a stock save left the lane at zeros
    assert entry(w, 0x5000) is None


def test_the_reference_spellings_are_the_cs(w):
    for fields in ({7: b"routes"}, {1: b"", 0x8001: bytes(range(200)), 3: b"x"}):
        sound = 0x6800 + len(fields)
        for t, v in fields.items():
            put(w, sound, t, v)
        stored = save(w, sound)
        rec = entry(w, sound)[4]
        assert rec == spell({t: v for t, v in fields.items() if v})
        assert all(stored[k] == v for k, v in link_bytes(rec).items())
        settle(w)
        h0 = read_link(w, stored)[0]
        disk = w.host_disk()
        assert bytes(disk[512 * (h0 % CELLS):512 * (h0 % CELLS) + 512]) == cell_bytes(rec)


def test_save_links_and_the_cell_reaches_the_drive_after_settling(w):
    put(w, 0x6000, 7, b"routes")
    stored = save(w, 0x6000)
    h0, h1, n = read_link(w, stored)
    assert n == len(spell({7: b"routes"}))
    e = entry(w, 0x6000)
    assert (e[0], e[1]) == (h0, h1) and e[3] & W_DISK and not e[3] & W_DIRTY
    assert (h0, h1) == (xxh32(e[4], 0x57495348), xxh32(e[4], 0x4E324D58))
    w.wish_poll()
    assert u32(w, "wish_cells_written") == 0                    # not before SETTLE
    settle(w)
    assert u32(w, "wish_cells_written") == 1
    disk = w.host_disk()
    cell = bytes(disk[512 * (h0 % CELLS):512 * (h0 % CELLS) + 512])
    assert cell[:4] == b"DN2W" and cell[20:20 + n] == e[4]


def test_a_project_write_flushes_at_once(w):
    put(w, 0x6100, 7, b"x")
    save(w, 0x6100)
    w.wish_poll()                                               # notes the slot head
    ctypes.c_uint32.in_dll(w, "ins_wr_head").value += 1
    w.wish_poll()
    assert u32(w, "wish_cells_written") == 1


def test_power_off_and_on_the_record_comes_back_from_its_link(w):
    put(w, 0x7000, 3, b"lfo1->freq")
    stored = save(w, 0x7000)
    settle(w)
    w.host_reboot()
    load(w, 0x7123, stored)
    e = entry(w, 0x7123)
    assert e[3] & W_WANT and get(w, 0x7123, 3) is None            # plays stock until read
    assert put(w, 0x7123, 3, b"no") == -2                         # and cannot be edited before
    settle(w, 2)
    assert get(w, 0x7123, 3) == b"lfo1->freq" and u32(w, "wish_resolved") == 1
    assert entry(w, 0x7123)[3] == W_DISK


def test_a_second_load_of_a_known_record_needs_no_read(w):
    put(w, 0x7200, 3, b"r")
    stored = save(w, 0x7200)
    reads = u32(w, "host_reads")
    load(w, 0x8000, stored)
    assert get(w, 0x8000, 3) == b"r" and u32(w, "host_reads") == reads


def test_the_same_record_twice_is_one_cell(w):
    for s in (0x9000, 0x9100):
        put(w, s, 3, b"same")
        save(w, s)
    settle(w)
    assert u32(w, "wish_cells_written") == 1


def test_power_cut_before_the_cell_keeps_the_link_and_plays_stock(w):
    put(w, 0xA000, 3, b"lost")
    stored = save(w, 0xA000)
    w.host_reboot()                                             # before SETTLE: the cell never written
    load(w, 0xA000, stored)
    settle(w, 2)
    e = entry(w, 0xA000)
    assert e[3] & W_MISSING and get(w, 0xA000, 3) is None and u32(w, "wish_missing") == 1
    resaved = save(w, 0xA000)                                  # the link stays: the record may arrive later
    assert read_link(w, resaved) == read_link(w, stored)
    settle(w)
    assert u32(w, "wish_cells_written") == 0


def test_a_torn_cell_reads_as_empty_and_is_written_over(w):
    put(w, 0xB000, 3, b"torn")
    stored = save(w, 0xB000)
    h0 = read_link(w, stored)[0]
    disk = w.host_disk()
    at = 512 * (h0 % CELLS)
    for k, b in enumerate(b"DN2W\x01\x01\x00\x08"):             # half a cell: a header, no check
        disk[at + k] = b
    settle(w)
    assert u32(w, "wish_cells_written") == 1
    w.host_reboot()
    load(w, 0xB000, stored)
    settle(w, 2)
    assert get(w, 0xB000, 3) == b"torn"


def test_records_that_share_a_home_cell_both_come_back(w):
    rnd = random.Random(6)
    stored = []
    for k in range(300):
        put(w, 0xC000 + k, 3, bytes([k & 255, k >> 8, rnd.randrange(256)]))
        stored.append(save(w, 0xC000 + k))
    # crowd one stretch: every cell around the first record's home cell already taken by a foreign cell
    h0 = read_link(w, stored[0])[0]
    disk = w.host_disk()
    for i in range(5):
        at = 512 * ((h0 + i) % CELLS)
        foreign = bytearray(512)
        foreign[:8] = b"DN2W\x01\x01\x00\x00"
        foreign[8:16] = (i + 77).to_bytes(4, "big") * 2
        a, b = 1, 0
        for x in foreign[:508]:
            a += x
            b += a
        foreign[508:] = (((b << 16 ^ a) & 0xFFFFFFFF) ^ 0x57495348).to_bytes(4, "big")
        for k, x in enumerate(foreign):
            disk[at + k] = x
    settle(w, 200)
    assert u32(w, "wish_cells_written") == 300
    w.host_reboot()
    for k, st in enumerate(stored):
        load(w, 0xD000 + k, st)
    settle(w, 200)
    assert all(get(w, 0xD000 + k, 3) is not None for k in range(300))


def test_erase_mod_data_stops_every_write(w):
    put(w, 0xE000, 3, b"e")
    save(w, 0xE000)
    ctypes.c_int.in_dll(w, "smp_er_lock").value = 1
    settle(w)
    assert u32(w, "host_writes") == 0


def test_a_failing_drive_keeps_the_cell_queued(w):
    put(w, 0xE100, 3, b"f")
    save(w, 0xE100)
    ctypes.c_int.in_dll(w, "host_fail").value = 1
    settle(w, 4)
    assert u32(w, "wish_cells_written") == 0 and u32(w, "wish_io_fails") > 0
    ctypes.c_int.in_dll(w, "host_fail").value = 0
    settle(w)
    assert u32(w, "wish_cells_written") == 1


def test_a_full_queue_counts_what_it_could_not_keep(w):
    ctypes.c_uint.in_dll(w, "host_ready").value = 0             # the +Drive not up: nothing drains
    try:
        for k in range(514):
            put(w, 0xF000 + k, 3, k.to_bytes(2, "big"))
            save(w, 0xF000 + k)
        assert u32(w, "wish_pend_lost") == 2
        assert sum(1 for k in range(514) if entry(w, 0xF000 + k)[3] & W_DISK) == 512
    finally:
        ctypes.c_uint.in_dll(w, "host_ready").value = 1
    settle(w, 400)                                              # ... and queued again once there is room
    assert u32(w, "wish_cells_written") == 514
    assert all(entry(w, 0xF000 + k)[3] & W_DISK for k in range(514))


def test_a_field_this_build_must_understand_and_does_not_locks_the_record(w):
    put(w, 0x11000, 0x8001, b"future")                           # as a later build would have written it
    stored = save(w, 0x11000)
    settle(w)
    w.host_reboot()
    load(w, 0x11000, stored)
    settle(w, 2)
    assert entry(w, 0x11000)[3] & W_LOCKED
    assert put(w, 0x11000, 1, b"edit") == -3
    assert read_link(w, save(w, 0x11000)) == read_link(w, stored)    # carried and saved unchanged


def test_an_unknown_field_survives_an_edit_by_this_build(w):
    put(w, 0x12000, 0x0123, b"later feature")
    stored = save(w, 0x12000)
    settle(w)
    w.host_reboot()
    load(w, 0x12000, stored)
    settle(w, 2)
    assert put(w, 0x12000, 1, b"mine") == 0
    assert get(w, 0x12000, 0x0123) == b"later feature"
    assert read_link(w, save(w, 0x12000)) != read_link(w, stored)


# -- 2026-12-10: tag 0x0015 was MOD SETUP's marks' and FILTER 2's (tlv.c wish_old_marks) ---------------------------

OLD15, SETUP = 0x0015, 0x0018                  # WT_FLT2 (and the marks before 2026-12-10), WT_MX_SETUP
F2_DEF = bytes([0, 0, 0, 0, 64, 127, 0, 0, 127, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, 2])   # f2.c DEF


def marks_field(rnd: random.Random, k: int) -> bytes:
    """K marks as setup.c mark_put writes them: {list << 2 | place} below 24, each once; slot not 0; any depth"""
    out = b""
    for e in rnd.sample(range(24), k):
        out += bytes([e, rnd.randrange(1, 256)]) + rnd.randrange(-32768, 32513).to_bytes(2, "big", signed=True)
    return out


def f2_field(rnd: random.Random) -> bytes:
    """a FILTER 2 field as f2.c writes it (20 bytes; each knob within its top; FREQ's low byte 0 as f2_set_knob)"""
    v = bytearray(rnd.randrange(128) for _ in range(19)) + bytes([2])
    v[0], v[3], v[9], v[15] = rnd.randrange(12), rnd.randrange(101), 0, rnd.randrange(2)
    return bytes(v)


def f2_field_old(rnd: random.Random, n: int) -> bytes:
    """a 10- or 16-byte field of the builds before 2026-11-26: MODL 0..5, MODE 0..4, then knobs, FREQ low byte 0"""
    v = bytearray(rnd.randrange(128) for _ in range(n))
    v[0], v[1], v[9] = rnd.randrange(6), rnd.randrange(5), 0
    if n == 16:
        v[15] = rnd.randrange(2)
    return bytes(v)


def old_marks(lib, v: bytes) -> int:
    return lib.wish_old_marks(v, len(v))


def test_a_0x0015_field_is_read_as_what_its_bytes_are(w):
    rnd = random.Random(15)
    for _ in range(3000):
        assert old_marks(w, marks_field(rnd, rnd.randrange(1, 25))) == 1
        assert old_marks(w, f2_field(rnd)) == 0
        assert old_marks(w, f2_field_old(rnd, rnd.choice((10, 16)))) == 0
    assert old_marks(w, F2_DEF) == 0
    assert old_marks(w, b"") == 0 and old_marks(w, bytes(4)) == 0          # slot 0: never written by setup.c
    assert old_marks(w, bytes([3, 9, 0, 0, 3, 9, 0, 0])) == 0             # one place named twice: not marks


def test_old_marks_at_0x0015_are_found_and_moved_whole(w):
    rnd = random.Random(16)
    m = marks_field(rnd, 7)
    put(w, 0x14000, OLD15, m)                                           # as a build before 2026-12-10 saved it
    out = ctypes.create_string_buffer(96)
    assert w.wish_marks_get(ctypes.c_uint32(0x14000), out, 96) == len(m) and out.raw[:len(m)] == m
    assert w.wish_marks_out(ctypes.c_uint32(0x14000)) == 0
    assert get(w, 0x14000, SETUP) == m and get(w, 0x14000, OLD15) is None


def test_filter_2_at_0x0015_is_never_marks_and_never_moved(w):
    rnd = random.Random(17)
    f = f2_field(rnd)
    put(w, 0x15000, OLD15, f)
    out = ctypes.create_string_buffer(96)
    assert w.wish_marks_get(ctypes.c_uint32(0x15000), out, 96) == -1
    assert w.wish_marks_out(ctypes.c_uint32(0x15000)) == 0
    assert get(w, 0x15000, OLD15) == f and get(w, 0x15000, SETUP) is None


def test_new_marks_win_over_stale_ones_at_0x0015(w):
    rnd = random.Random(18)
    old, new = marks_field(rnd, 3), marks_field(rnd, 2)
    put(w, 0x16000, OLD15, old)
    put(w, 0x16000, SETUP, new)
    out = ctypes.create_string_buffer(96)
    assert w.wish_marks_get(ctypes.c_uint32(0x16000), out, 96) == len(new) and out.raw[:len(new)] == new
    assert w.wish_marks_out(ctypes.c_uint32(0x16000)) == 0
    assert get(w, 0x16000, SETUP) == new and get(w, 0x16000, OLD15) is None


def test_a_move_that_does_not_fit_removes_nothing(w):
    rnd = random.Random(19)
    m = marks_field(rnd, 24)                                            # 96 bytes
    put(w, 0x17000, OLD15, m)
    assert put(w, 0x17000, 0x0100, bytes(488 - 4 - 96 - 4 - 50)) == 0   # room left: 50 bytes, the move needs 100
    assert w.wish_marks_out(ctypes.c_uint32(0x17000)) < 0
    assert get(w, 0x17000, OLD15) == m and get(w, 0x17000, SETUP) is None


def test_removing_the_last_field_removes_the_link(w):
    put(w, 0x13000, 1, b"a")
    save(w, 0x13000)
    put(w, 0x13000, 1, b"")
    stored = save(w, 0x13000)
    assert read_link(w, stored) is None and entry(w, 0x13000) is None


# -- travel: PUT and GET over our SysEx channel (link.c 12, 13) ------------------------------------------------

def rx(lib, cmd: int, args: bytes) -> tuple[int, bytes]:
    """-> (status, reply data): wish_rx as link.c's smp_rx calls it (the request: seq, cmd, arguments)"""
    rq = b"\x12\x34" + bytes([cmd]) + args
    rp = ctypes.create_string_buffer(160)
    st = ctypes.cast(ctypes.byref(rp, 3), ctypes.POINTER(ctypes.c_uint8))
    r = lib.wish_rx(cmd, rq, len(rq), rp, 4, st)
    return rp.raw[3], rp.raw[4:r]


def get_all(lib, h0: int, h1: int) -> tuple[int, bytes]:
    """-> (status, record): GET chunk by chunk from offset 0"""
    out, off = b"", 0
    while True:
        st, d = rx(lib, 13, h0.to_bytes(4, "big") + h1.to_bytes(4, "big") + off.to_bytes(2, "big"))
        if st:
            return st, out
        n = int.from_bytes(d[:2], "big")
        assert int.from_bytes(d[2:4], "big") == off
        out += d[4:]
        off += len(d) - 4
        if off >= n:
            return 0, out


def test_a_record_put_reaches_the_sound_waiting_for_it_and_its_cell(w):
    rec = spell({0x10: bytes(range(200)), 0x11: b"\x08\x7f\x20\x60\x18\x01\x01\x00"})
    put(w, 0xC000, 0x10, bytes(range(200)))
    put(w, 0xC000, 0x11, b"\x08\x7f\x20\x60\x18\x01\x01\x00")
    stored = save(w, 0xC000)                                   # another unit's preset: its link, no cell here
    w.host_erase()
    w.host_reboot()
    load(w, 0xC000, stored)
    settle(w, 2)
    assert entry(w, 0xC000)[3] & W_MISSING
    st, d = rx(w, 12, len(rec).to_bytes(2, "big") + rec)
    assert st == 0 and d == xxh32(rec, 0x57495348).to_bytes(4, "big") + xxh32(rec, 0x4E324D58).to_bytes(4, "big")
    assert rx(w, 12, len(rec).to_bytes(2, "big") + rec)[0] == 5       # one at a time, until the UI loop files it
    settle(w)
    assert get(w, 0xC000, 0x10) == bytes(range(200)) and entry(w, 0xC000)[3] == W_DISK
    assert u32(w, "wish_cells_written") == 1 and u32(w, "wish_put_wait") == 0
    w.host_reboot()                                            # and it stays: the cell is on the +Drive
    load(w, 0xC100, stored)
    settle(w, 2)
    assert get(w, 0xC100, 0x10) == bytes(range(200))


def test_a_put_that_is_not_a_record_is_refused(w):
    for bad in (b"", b"\x00\x05abc", (489).to_bytes(2, "big") + bytes(489), b"\x00\x03\x00\x10\x00"):
        assert rx(w, 12, bad)[0] == 1
    rec = spell({0x20: b"x", 0x10: b"y"})[::-1]                  # tags out of order: no record of ours
    assert rx(w, 12, len(rec).to_bytes(2, "big") + rec)[0] == 1 and u32(w, "wish_put_wait") == 0


def test_get_answers_from_ram_in_chunks(w):
    put(w, 0xD000, 0x10, bytes(range(256)) + bytes(200))
    stored = save(w, 0xD000)
    h0, h1, n = read_link(w, stored)
    st, rec = get_all(w, h0, h1)
    assert st == 0 and rec == entry(w, 0xD000)[4] and len(rec) == n and u32(w, "host_reads") == 0


def test_get_reads_the_cell_when_no_sound_holds_it(w):
    put(w, 0xE000, 0x10, b"from the drive")
    stored = save(w, 0xE000)
    settle(w)
    w.host_reboot()                                            # RAM lost, the cell kept
    h0, h1, _ = read_link(w, stored)
    assert get_all(w, h0, h1)[0] == 5                          # asked: the UI loop reads it
    settle(w, 1)
    st, rec = get_all(w, h0, h1)
    assert st == 0 and rec == spell({0x10: b"from the drive"})


def test_get_of_a_record_this_drive_has_not_says_so(w):
    assert get_all(w, 0x1234, 0x5678)[0] == 5
    settle(w, 1)
    assert get_all(w, 0x1234, 0x5678)[0] == 3


def test_the_hosts_link_and_hash_are_the_firmwares(w):
    from dnfw.wishes import record as R
    for fields in ({0x10: b"routes"}, {0x10: bytes(300), 0x11: bytes(range(8))}):
        rec = spell(fields)
        s = 0xF000
        for t, v in fields.items():
            put(w, s, t, v)
        stored = bytes(save(w, s))
        assert R.write_link(bytes(359), rec) == stored and R.read_link(stored).matches(rec)
        w.wish_drop(ctypes.c_uint32(s))


def test_the_hosts_client_puts_and_gets_through_the_channels_framing(w):
    """dnfw.wishes.travel's Unit over the SysEx bytes, wish_rx answering as link.c's smp_rx frames it"""
    from dnfw.wishes import record as R
    from dnfw.wishes import travel as T

    def exchange(msg: bytes) -> bytes:
        rq = T.unpack7(msg[6:-1])
        rp = ctypes.create_string_buffer(160)
        rp.raw = rq[:2] + bytes([rq[2] | 0x80, 0]) + bytes(156)
        st = ctypes.cast(ctypes.byref(rp, 3), ctypes.POINTER(ctypes.c_uint8))
        r = w.wish_rx(rq[2], rq, len(rq), rp, 4, st)
        return T.HEADER + T.pack7(rp.raw[:r]) + b"\xF7"

    unit = T.Unit(exchange, wait=lambda s: settle(w, 1))
    rec = spell({0x10: bytes(range(250)), 0x11: bytes(8)})
    assert unit.put(rec) == R.hash_of(rec)
    settle(w)
    w.host_reboot()                                            # only the cell left: GET reads it
    link = R.Link(*R.hash_of(rec), len(rec))
    assert unit.get(link) == rec
    assert unit.get(R.Link(1, 2, 10)) is None


# -- Multitone's shared record (2026-11-25; the Multitone repository's spec/envelope.md) ---------------------------

W_V2 = 0x40


def envelope(sections: dict[int, bytes]) -> bytes:
    """top-level tags = firmware numbers (with their flag bits), values = each firmware's fields"""
    return spell(sections)


def lane_link(rec: bytes, version: int) -> bytearray:
    """a stored sound whose lane holds a link of VERSION to REC"""
    h0, h1 = xxh32(rec, 0x57495348), xxh32(rec, 0x4E324D58)
    head = 0x5700 | version
    seed = head ^ h0 ^ (((h1 << 7) | (h1 >> 25)) & 0xFFFFFFFF) ^ (len(rec) << 16)
    x = xxh32(b"", seed & 0xFFFFFFFF)
    words = {36: head, 44: h0 >> 16, 52: h0 & 0xFFFF, 60: h1 >> 16, 68: h1 & 0xFFFF, 76: len(rec),
             84: (x ^ (x >> 16)) & 0xFFFF}
    stored = bytearray(359)
    for at, v in words.items():
        stored[at], stored[at + 1] = v >> 8, v & 0xFF
    return stored


def file_cell(lib, rec: bytes) -> None:
    """REC's cell on the fake +Drive, where store.c files it"""
    h0 = xxh32(rec, 0x57495348)
    disk = lib.host_disk()
    cell = cell_bytes(rec)
    for k in range(512):
        disk[512 * (h0 % CELLS) + k] = cell[k]


def rec_put(lib, sound, number, tag, value: bytes) -> int:
    return lib.wish_rec_put(ctypes.c_void_p(lib.wish_find(ctypes.c_uint32(sound))), number, tag, value, len(value))


def test_our_fields_alone_stay_a_version_1_link(w):
    put(w, 0xA000, 0x10, b"routes")
    stored = save(w, 0xA000)
    assert stored[36:38] == b"W\x01" and not entry(w, 0xA000)[3] & W_V2


def test_another_section_makes_a_version_2_link_and_ours_still_reads(w):
    put(w, 0xA100, 0x10, b"routes")
    assert rec_put(w, 0xA100, 1, 0x0003, b"L" * 40) > 0
    put(w, 0xA100, 0x11, b"env")                                   # an edit of ours: dirty, so re-hashed at save
    stored = save(w, 0xA100)
    e = entry(w, 0xA100)
    assert stored[36:38] == b"W\x02" and e[3] & W_V2
    assert e[4] == envelope({1: spell({3: b"L" * 40}), 3: spell({0x10: b"routes", 0x11: b"env"})})
    assert get(w, 0xA100, 0x10) == b"routes" and get(w, 0xA100, 0x11) == b"env"
    settle(w)
    w.host_reboot()
    load(w, 0xA1A0, stored)
    settle(w, 2)
    e2 = entry(w, 0xA1A0)
    assert e2[3] & W_V2 and not e2[3] & W_LOCKED and e2[4] == e[4]
    assert get(w, 0xA1A0, 0x11) == b"env"


def test_the_other_section_gone_goes_back_to_version_1(w):
    put(w, 0xA200, 0x10, b"r")
    rec_put(w, 0xA200, 1, 0x0003, b"L" * 40)
    rec_put(w, 0xA200, 1, 0x0003, b"")
    put(w, 0xA200, 0x11, b"e")
    stored = save(w, 0xA200)
    assert stored[36:38] == b"W\x01" and entry(w, 0xA200)[4] == spell({0x10: b"r", 0x11: b"e"})


def test_a_foreign_section_is_kept_through_our_edits(w):
    foreign = spell({0x0001: b"other firmware"})
    rec = envelope({2: foreign, 3: spell({0x10: b"r"})})
    file_cell(w, rec)
    load(w, 0xA300, lane_link(rec, 2))
    settle(w, 2)
    assert get(w, 0xA300, 0x10) == b"r"
    assert put(w, 0xA300, 0x10, b"") == 0 and put(w, 0xA300, 0x12, b"lfo4") == 0
    save(w, 0xA300)
    assert entry(w, 0xA300)[4] == envelope({2: foreign, 3: spell({0x12: b"lfo4"})})


def test_a_foreign_must_section_locks_the_record(w):
    rec = envelope({0x8002: spell({0x0001: b"must"}), 3: spell({0x10: b"r"})})
    file_cell(w, rec)
    stored = lane_link(rec, 2)
    load(w, 0xA400, stored)
    settle(w, 2)
    e = entry(w, 0xA400)
    assert e[3] & W_LOCKED and e[3] & W_V2
    assert put(w, 0xA400, 0x10, b"x") == -3                        # never edited around what it must not
    out = save(w, 0xA400, bytearray(stored))
    assert out[36:38] == b"W\x02" and read_link(w, out) == read_link(w, stored)   # saved with its link unchanged


def test_a_later_link_version_is_no_link(w):
    rec = spell({0x10: b"r"})
    stored = lane_link(rec, 3)
    assert read_link(w, stored) is None


# -- wide machine types (2026-12-18; docs/design/dsp-load/wide-types-adoption.md) -------------------------------------
# A stored byte 0x80..0xFE names a machine by its owner, WTYPE in the record the rest. This build plays none of them: the
# sound is live on WT_UNKNOWN ("?", silent) and is saved as it was loaded, byte, link and record.

def wide_parts(owner, machine, more=None) -> tuple[bytearray, bytes, bytes]:
    """a wide sound as another firmware stores it -> (359 bytes, zeros but its link and its machine byte; its record; the
    record's cell on the +Drive) (scripts/emu_widetype.py uses it too)"""
    rec = envelope({1: spell({0x4006: ((owner & 0x7F) << 9 | machine).to_bytes(2, "big")}), **(more or {})})
    stored = lane_link(rec, 2)
    stored[TYPE_AT] = 0x80 | owner >> 7
    cell = bytearray(cell_bytes(rec))
    cell[19] = 2                                                    # the spelling: an envelope
    a, b = 1, 0
    for x in cell[:508]:
        a += x
        b += a
    cell[508:] = ((((b << 16) ^ a) & 0xFFFFFFFF) ^ 0x57495348).to_bytes(4, "big")
    return stored, rec, bytes(cell)


def wide_sound(lib, owner, machine, more=None):
    """-> (the stored sound, its record), the record on the +Drive"""
    stored, rec, cell = wide_parts(owner, machine, more)
    at = 512 * (xxh32(rec, 0x57495348) % CELLS)
    ctypes.memmove(ctypes.addressof(lib.host_disk().contents) + at, cell, 512)
    return stored, rec


WIDE = [(0, 0), (7, 3), (0x1FFF, 511), (0x2000, 0), (0x2001, 63), (0x3F7F, 511)]


@pytest.mark.parametrize("read", [False, True])
def test_a_wide_sound_is_saved_as_it_was_loaded(w, read):
    for k, (owner, machine) in enumerate(WIDE):
        live = 0xB0000 + 0x800 * k
        stored, rec = wide_sound(w, owner, machine, {3: spell({0x10: b"routes" + bytes([k])})})
        load_sound(w, live, stored)
        assert type_of(w, live) == UNKNOWN and w.wish_wide(ctypes.c_uint32(live)) == stored[TYPE_AT]
        if read:
            settle(w, 2)
            assert entry(w, live)[4] == rec and not entry(w, live)[3] & W_LOCKED
        assert save_sound(w, live) == stored                        # (before its record is read from the +Drive, too)
    assert u32(w, "wish_wide_in") == u32(w, "wish_wide_out") == len(WIDE) and u32(w, "wish_wide_lost") == 0


def test_a_wide_sound_without_its_link_keeps_its_byte(w):
    stored = bytearray(359)
    stored[TYPE_AT] = 0xC1
    load_sound(w, 0xB0000, stored)
    assert type_of(w, 0xB0000) == UNKNOWN and save_sound(w, 0xB0000) == stored
    copy_sound(w, 0xB0800, 0xB0000)
    settle(w)                                                       # nothing to read, nothing to file
    assert save_sound(w, 0xB0800) == stored and u32(w, "wish_cells_written") == 0
    put(w, 0xB0800, 0x10, b"routes")                                # a record of its own, then none again
    assert read_link(w, save_sound(w, 0xB0800)) is not None
    put(w, 0xB0800, 0x10, b"")
    assert save_sound(w, 0xB0800) == save_sound(w, 0xB0800) == stored    # (its entry stays, with no record)


def test_a_wide_sound_edited_keeps_its_machine(w):
    stored, _rec = wide_sound(w, 0x2001, 5)
    load_sound(w, 0xB0000, stored)
    settle(w, 2)
    put(w, 0xB0000, 0x10, b"routes")
    out = save_sound(w, 0xB0000)
    assert out[TYPE_AT] == stored[TYPE_AT] and read_link(w, out) != read_link(w, stored)
    want = envelope({1: spell({0x4006: (1 << 9 | 5).to_bytes(2, "big")}), 3: spell({0x10: b"routes"})})
    assert entry(w, 0xB0000)[4] == want
    settle(w)
    w.host_reboot()
    load_sound(w, 0xB0800, out)
    settle(w, 2)
    assert entry(w, 0xB0800)[4] == want and save_sound(w, 0xB0800) == out


def test_copies_of_wide_sounds_carry_their_bytes(w):
    """two sounds with the same record and other owners (the byte is not the record's): the hash cache gives the record,
    never the other sound's byte; a copy over a narrow sound, a kit moved whole, a clear"""
    rec_owner = (0x2001, 0x2081)                                    # the same low 7 bits, so the same WTYPE and record
    a, rec = wide_sound(w, rec_owner[0], 9)
    b, rec_b = wide_sound(w, rec_owner[1], 9)
    assert rec == rec_b and a[TYPE_AT] != b[TYPE_AT] and read_link(w, a) == read_link(w, b)
    load_sound(w, 0xB0000, a)
    settle(w, 2)
    load_sound(w, 0xB0000 + SOUND, b)                               # (from the cache)
    assert save_sound(w, 0xB0000) == a and save_sound(w, 0xB0000 + SOUND) == b
    narrow = bytearray(a)
    narrow[TYPE_AT] = 5                                             # the record again, the machine a narrow one
    load_sound(w, 0xB0000 + 2 * SOUND, narrow)
    assert w.wish_wide(ctypes.c_uint32(0xB0000 + 2 * SOUND)) == 0 and save_sound(w, 0xB0000 + 2 * SOUND) == narrow
    copy_sound(w, 0xC0000, 0xB0000 - 52, 52 + 3 * SOUND)            # the kit
    assert [save_sound(w, 0xC0000 + 52 + k * SOUND) for k in range(3)] == [a, b, narrow]
    copy_sound(w, 0xC0000 + 52, 0xC0000 + 52 + 2 * SOUND)           # narrow over wide
    copy_sound(w, 0xC0000 + 52 + 2 * SOUND, 0xC0000 + 52 + SOUND)   # wide over narrow
    assert save_sound(w, 0xC0000 + 52) == narrow and save_sound(w, 0xC0000 + 52 + 2 * SOUND) == b


def test_another_machine_chosen_on_a_wide_sound_and_the_first_one_back(w):
    stored, _rec = wide_sound(w, 0x2010, 2)
    load_sound(w, 0xB0000, stored)
    settle(w, 2)
    set_type(w, 0xB0000, 6)                                         # MACHINE SEL: MONOMACHINE
    out = save_sound(w, 0xB0000)
    assert out[TYPE_AT] == 6 and w.wish_wide(ctypes.c_uint32(0xB0000)) == 0
    set_type(w, 0xB0000, UNKNOWN)                                   # NO, or the track swap undone
    assert save_sound(w, 0xB0000) == stored
    load_sound(w, 0xB0800, out)                                     # saved on 6 and loaded: the other machine is gone
    put(w, 0xB0800, 0x10, b"routes")
    again = save_sound(w, 0xB0800)
    assert again[TYPE_AT] == 6 and entry(w, 0xB0800)[4] == spell({0x10: b"routes"})   # ... its WTYPE with it


def test_a_wide_sounds_record_put_by_a_host_reaches_it(w):
    """a preset moved from another DN2: its link here, its record by PUT (command 12), then its machine is named"""
    stored, rec = wide_sound(w, 0x2001, 5, {3: spell({0x10: b"routes"})})
    w.host_erase()                                                  # (its record is not on this +Drive)
    load_sound(w, 0xB0000, stored)
    settle(w, 2)
    assert entry(w, 0xB0000)[3] & W_MISSING and save_sound(w, 0xB0000) == stored
    assert rx(w, 12, len(rec).to_bytes(2, "big") + rec)[0] == 0
    settle(w)
    assert entry(w, 0xB0000)[3:] == (W_DISK | W_V2, rec) and save_sound(w, 0xB0000) == stored
    w.host_reboot()
    load_sound(w, 0xB0800, stored)
    settle(w, 2)
    assert entry(w, 0xB0800)[4] == rec and save_sound(w, 0xB0800) == stored


def test_our_retired_number_is_no_wide_sound(w):
    stored = bytearray(359)
    stored[TYPE_AT] = UNKNOWN                                       # a project from before JUNO went
    load_sound(w, 0xB0000, stored)
    assert save_sound(w, 0xB0000) == stored and entry(w, 0xB0000) is None
    none = bytearray(359)
    none[TYPE_AT] = 0xFF                                            # stock's own "no machine"
    load_sound(w, 0xB0000, none)
    assert save_sound(w, 0xB0000) == none and u32(w, "wish_wide_in") == 0


def test_wide_sounds_while_the_lock_is_taken(w):
    stored, _rec = wide_sound(w, 0x2011, 7)
    load_sound(w, 0xB0000, stored)
    settle(w, 2)
    held(w)
    assert save_sound(w, 0xB0000) == stored                         # from the table, whole
    bare = bytearray(359)
    bare[TYPE_AT] = 0xC5
    load_sound(w, 0xB0800, stored)                                  # queued for the holder
    load_sound(w, 0xB1000, stored)
    load_sound(w, 0xB1000, bare)                                    # ... and another over it
    assert save_sound(w, 0xB0800) == stored and save_sound(w, 0xB1000) == bare   # saved before the holder took them in
    w.wish_give()
    assert save_sound(w, 0xB0800) == stored and save_sound(w, 0xB1000) == bare
    assert u32(w, "wish_wide_lost") == 0 and u32(w, "wish_save_lost") == 0
    held(w)
    assert save_sound(w, 0xB1000) == bare                           # an entry with no record, the lock taken: no link
    seq = ctypes.c_uint32.in_dll(w, "wish_wseq")
    seq.value |= 1                                                  # the holder mid-change: nothing can be read
    out = save_sound(w, 0xB0800)
    seq.value += 1
    w.wish_give()
    assert out[TYPE_AT] == UNKNOWN and u32(w, "wish_wide_lost") == 1 == u32(w, "wish_save_lost")


KIT0, KIT_BYTES, PAT0, PAT_BYTES = 0x4210D08C, 23921, 0x4121998C, 122478
SONG0, SONG_BYTES, POOL0, SETTINGS = 0x423FE67D, 3694, 0x4240DBCB, 0x42432A61


def project_objects():
    """every live object of a project that may have a record (wish.h WISH_HOME_MAX)"""
    sounds = [KIT0 + KIT_BYTES * n + 52 + SOUND * t for n in range(129) for t in range(16)]
    return (sounds + [POOL0 + SOUND * k for k in range(128)] + [KIT0 + KIT_BYTES * n for n in range(129)]
            + [PAT0 + PAT_BYTES * n for n in range(128)] + [SONG0 + SONG_BYTES * n for n in range(17)] + [SETTINGS])


def fill_table(w):
    """clipboards, undo and tasks' copies until the table refuses them"""
    k = 0
    while put(w, 0x100000 + 64 * k, 1, b"x") == 0:
        k += 1
    return k


def test_a_table_full_of_other_copies_never_costs_the_project_a_record(w):
    """(2026-12-18) the number of a wide machine is in its sound's record: the table keeps room for all the project's"""
    home = project_objects()
    assert len(set(home)) == 2467 and all(PAT0 <= a < SETTINGS + 738 for a in home)
    assert PAT0 + 128 * PAT_BYTES == KIT0 and SONG0 + 17 * SONG_BYTES == POOL0
    for a in home[:100]:
        put(w, a, 1, b"h")
    assert fill_table(w) == OTHERS
    bare = bytearray(359)
    bare[TYPE_AT] = 0xC5
    full = u32(w, "wish_full")
    for a in home[100:]:
        load_sound(w, a, bare)
    assert u32(w, "wish_full") == full and u32(w, "wish_n") == 8192
    assert save_sound(w, home[100]) == bare == save_sound(w, home[2000]) and u32(w, "wish_wide_lost") == 0
    w.wish_on_memcpy(KIT0, KIT0 + KIT_BYTES, KIT_BYTES)            # a kit over a kit, the table full: carried whole
    assert u32(w, "wish_full") == full and all(get(w, KIT0 + 52 + SOUND * t, 1) == b"h" for t in range(16))
    w.wish_on_memcpy(0x9000000, KIT0, KIT_BYTES)                   # ... to a clipboard: refused, counted
    assert u32(w, "wish_full") > full


def test_negative_control_the_build_before_turns_a_wide_sound_into_type_50(tmp_path_factory):
    r, out = _build(tmp_path_factory, "wishes_no_room", ["-DWISH_NO_ROOM"])
    assert r.returncode == 0, r.stderr
    w = ctypes.CDLL(str(out))
    w.wish_find.restype = w.wish_add.restype = ctypes.c_void_p
    w.host_reboot()
    assert fill_table(w) == 8192
    bare = bytearray(359)
    bare[TYPE_AT] = 0xC5
    load_sound(w, KIT0 + 52, bare)
    assert type_of(w, KIT0 + 52) == UNKNOWN and save_sound(w, KIT0 + 52)[TYPE_AT] == UNKNOWN


# -- wide machines whose lamp is in: a runtime type, 64.. (csrc/wishes/wide.c; csrc/sampler/lamps.c gives them) ------------

S0 = KIT0 + 52                                                      # kit 1's track 1
S1, WT_GENIE = S0 + 1163, 0x0019                                   # ... track 2; wish.h WT_GENIE (21 bytes)


def lamps(w, *machines):
    w.host_no_lamps()
    for owner, machine in machines:
        w.host_lamp(ctypes.c_uint32(owner), ctypes.c_uint32(machine))


def play(w, kit):
    ctypes.c_uint32.in_dll(w, "host_wide_kit").value = kit


def wtype(rec: bytes) -> bytes:
    """WTYPE in a record that is an envelope"""
    k = 0
    while k < len(rec):
        t, n = int.from_bytes(rec[k:k + 2], "big"), int.from_bytes(rec[k + 2:k + 4], "big")
        if t == 1:
            j = k + 4
            while j < k + 4 + n:
                tt, nn = int.from_bytes(rec[j:j + 2], "big"), int.from_bytes(rec[j + 2:j + 4], "big")
                if tt == 0x4006:
                    return rec[j + 4:j + 4 + nn]
                j += 4 + nn
        k += 4 + n
    return b""


def test_a_wide_sound_plays_on_its_lamps_slot_and_is_saved_by_its_number(w):
    lamps(w, (0x3F7F, 1), (0x2005, 300))
    a, rec = wide_sound(w, 0x2005, 300, {3: spell({0x10: b"routes"})})
    play(w, KIT0)
    load_sound(w, S0, a)
    assert type_of(w, S0) == UNKNOWN                                # its record is still on the +Drive
    settle(w, 3)
    assert type_of(w, S0) == 65 and entry(w, S0)[4] == rec
    assert ctypes.c_uint32.in_dll(w, "host_voiced").value == 1      # in the kit that plays: its voices told
    assert save_sound(w, S0) == a                                   # the same bytes: the number, never 65
    load_sound(w, S0 + SOUND, a)
    assert type_of(w, S0 + SOUND) == 65                             # its record in RAM now: at once
    w.wish_on_memcpy(S0 + 2 * SOUND, S0, SOUND)
    set_type(w, S0 + 2 * SOUND, 65)                                 # (stock's copy of the sound's bytes)
    assert save_sound(w, S0 + 2 * SOUND) == a
    settle(w)
    w.host_reboot()                                                 # the lamps in another order: another slot
    lamps(w, (0x2005, 300), (0x3F7F, 1))
    load_sound(w, S0, a)
    settle(w, 3)
    assert type_of(w, S0) == 64 and save_sound(w, S0) == a
    assert u32(w, "wish_wide_lost") == 0 and ctypes.c_uint32.in_dll(w, "host_said").value == 0


def test_a_wide_sound_loaded_before_the_lamps_are_read_is_put_on_its_slot(w):
    a, _rec = wide_sound(w, 0x2005, 300)
    pool = POOL0 + 5 * SOUND
    for at in (S0, pool, 0x9000000):
        load_sound(w, at, a)
    settle(w, 3)
    assert [type_of(w, at) for at in (S0, pool)] == [UNKNOWN] * 2
    lamps(w, (0x2005, 300))
    settle(w, 3)
    assert [type_of(w, at) for at in (S0, pool)] == [64, 64]
    assert type_of(w, 0x9000000) == UNKNOWN                         # a clipboard's bytes are never written
    assert save_sound(w, 0x9000000) == a                            # ... and it keeps its number all the same
    assert ctypes.c_uint32.in_dll(w, "host_voiced").value == 0      # not the kit that plays


def test_no_lamp_for_it_stays_unknown(w):
    lamps(w, (0x2005, 301))
    a, _rec = wide_sound(w, 0x2005, 300)
    load_sound(w, S0, a)
    settle(w, 3)
    assert type_of(w, S0) == UNKNOWN and save_sound(w, S0) == a


def test_a_machine_picked_in_machine_sel_is_saved_by_its_number(w):
    lamps(w, (0x2005, 300), (0x2006, 2))
    set_type(w, S0, 64)                                             # a sound with no record, on the first one
    out = save_sound(w, S0)
    want, rec, _cell = wide_parts(0x2005, 300)
    assert out == want and entry(w, S0)[4] == rec
    put(w, S0, 0x10, b"routes")
    set_type(w, S0, 65)
    out = save_sound(w, S0)
    assert out[TYPE_AT] == 0x80 | 0x2006 >> 7 and wtype(entry(w, S0)[4]) == ((0x2006 & 0x7F) << 9 | 2).to_bytes(2, "big")
    set_type(w, S0, 6)                                              # a machine of ours again: no number left
    out = save_sound(w, S0)
    assert out[TYPE_AT] == 6
    load_sound(w, S0, out)
    put(w, S0, 0x11, b"env")
    save_sound(w, S0)
    assert wtype(entry(w, S0)[4]) == b""


def missing_record_sound(lib, sound):
    """a sound whose record this +Drive does not have (its cell never written: a power cut, another unit's preset),
    loaded and looked for -> its stored bytes (2.1.0's known issue "MACHINE NOT SAVED")"""
    put(lib, sound, 0x10, b"routes")
    stored = save(lib, sound)
    lib.host_reboot()                                               # before the cell was written
    load_sound(lib, sound, stored)
    settle(lib, 2)
    assert entry(lib, sound)[3] & W_MISSING and u32(lib, "wish_missing") == 1
    return stored


@pytest.mark.parametrize("by", ["save", "ui pass"])
def test_a_machine_picked_on_a_sound_whose_record_is_missing_is_saved(w, by):
    """2.2.0: the machine picked wins over a link no cell answers; until 2.1 the save said MACHINE NOT SAVED and stored 50"""
    stored = missing_record_sound(w, S0)
    lamps(w, (0x2005, 300))
    play(w, KIT0)
    set_type(w, S0, 64)                                             # MACHINE SEL: the lamp's machine
    if by == "ui pass":
        settle(w, 16)                                               # (keep_one: the number in before any save)
    out = save_sound(w, S0)
    settle(w, 16)
    assert out[TYPE_AT] == 0x80 | 0x2005 >> 7 and wtype(entry(w, S0)[4]) == ((0x2005 & 0x7F) << 9 | 300).to_bytes(2, "big")
    assert read_link(w, out) is not None and read_link(w, out) != read_link(w, stored)   # a record of its own, linked
    assert u32(w, "wish_wide_lost") == 0 and u32(w, "wish_wide_fresh") == 1
    assert ctypes.c_uint32.in_dll(w, "host_said").value == 0        # no MACHINE NOT SAVED
    missed = u32(w, "wish_missing")
    w.host_reboot()                                                 # and it comes back from its own cell
    lamps(w, (0x2005, 300))
    load_sound(w, S0, out)
    settle(w, 3)
    assert type_of(w, S0) == 64 and u32(w, "wish_missing") == missed


def test_a_record_still_being_read_is_waited_for_not_replaced(w):
    """a link not looked for yet (W_WANT without W_MISSING): its record may still come, so nothing replaces it"""
    put(w, S0, 0x10, b"routes")
    stored = save(w, S0)
    settle(w)                                                       # its cell on the +Drive
    w.host_reboot()
    lamps(w, (0x2005, 300))
    play(w, KIT0)
    load_sound(w, S0, stored)
    set_type(w, S0, 64)
    e = entry(w, S0)
    assert e[3] & W_WANT and not e[3] & W_MISSING
    assert u32(w, "wish_wide_fresh") == 0
    settle(w, 16)                                                   # read, then the number put into it
    assert get(w, S0, 0x10) == b"routes" and wtype(entry(w, S0)[4]) == ((0x2005 & 0x7F) << 9 | 300).to_bytes(2, "big")
    assert u32(w, "wish_wide_fresh") == 0


def test_negative_control_the_build_before_says_machine_not_saved(tmp_path_factory):
    r, out = _build(tmp_path_factory, "wishes_no_fresh", ["-DWISH_NO_FRESH"])
    assert r.returncode == 0, r.stderr
    w = ctypes.CDLL(str(out))
    w.wish_find.restype = w.wish_add.restype = ctypes.c_void_p
    w.host_erase()
    w.host_reboot()
    w.host_zero()
    missing_record_sound(w, S0)
    lamps(w, (0x2005, 300))
    play(w, KIT0)
    set_type(w, S0, 64)
    settle(w, 16)
    out = save_sound(w, S0)
    settle(w, 2)
    assert out[TYPE_AT] == UNKNOWN and u32(w, "wish_wide_lost") >= 1
    assert ctypes.c_uint32.in_dll(w, "host_said").value == 1        # MACHINE NOT SAVED, as on 2.1.0


@pytest.mark.parametrize("busy", [False, True])
def test_a_slot_no_machine_has_is_stored_as_the_unknown_one_and_said(w, busy):
    set_type(w, S0, 90)
    if busy:
        held(w)
    out = save_sound(w, S0)
    if busy:
        w.wish_give()
    assert out[TYPE_AT] == UNKNOWN and u32(w, "wish_wide_lost") == 1


def test_the_playing_kits_machines_have_their_numbers_before_any_save(w):
    """a save that finds the lock taken may change nothing: the UI loop has put the number in the record already"""
    lamps(w, (0x2005, 300))
    play(w, KIT0)
    set_type(w, S0 + 7 * SOUND, 64)
    settle(w, 16)
    held(w)
    out = save_sound(w, S0 + 7 * SOUND)
    set_type(w, S0 + 8 * SOUND, 64)                                 # picked just now: it has none yet
    lost = save_sound(w, S0 + 8 * SOUND)
    w.wish_give()
    assert out == wide_parts(0x2005, 300)[0]
    assert lost[TYPE_AT] == UNKNOWN and u32(w, "wish_wide_lost") == 1
    settle(w, 16)
    assert ctypes.c_uint32.in_dll(w, "host_said").value == 1        # said on the screen, once
    assert save_sound(w, S0 + 8 * SOUND) == wide_parts(0x2005, 300)[0]


def test_a_full_record_gives_its_names_up_for_the_number(w):
    """a record with no room for WTYPE's 4 bytes: the names (WT_GENIE, 21 bytes) go, the number stays; with no names to
    give up the save says it could not keep the machine (wish_wide_lost: the message)"""
    lamps(w, (0x2005, 300))
    for at, names in ((S0, True), (S1, False)):
        if names:
            assert put(w, at, WT_GENIE, b"g" * 21) == 0
        n = next(n for n in range(480, 0, -1) if put(w, at, 0x10, b"r" * n) == 0)     # as many bytes as it takes
        assert n > 300
        set_type(w, at, 64)
        out = save_sound(w, at)
        assert get(w, at, 0x10) == b"r" * n and get(w, at, WT_GENIE) is None
        assert out[TYPE_AT] == (0x80 | 0x2005 >> 7 if names else UNKNOWN)
        assert u32(w, "wish_wide_lost") == (0 if names else 1)


def test_a_slot_with_no_machine_is_never_stored(w):
    set_type(w, S0, 70)
    assert save_sound(w, S0)[TYPE_AT] == UNKNOWN


def test_many_waiting_sounds_are_put_a_few_a_pass(w):
    a, _rec = wide_sound(w, 0x2005, 300)
    lamps(w, (0x2005, 300))
    sounds = project_objects()[:500]
    for at in sounds:
        load_sound(w, at, a)
    settle(w, 1 + (500 + 63) // 64 + 500)
    assert {type_of(w, at) for at in sounds} == {64} and u32(w, "wish_wide_set") == 500


def test_a_wide_sounds_cell_is_a_sounds(w):
    bare = bytearray(359)
    bare[TYPE_AT] = 0xC5
    load_sound(w, 0xB0000, bare)
    put(w, 0xB0000, 0x10, b"routes")
    save_sound(w, 0xB0000)
    settle(w)
    h0 = entry(w, 0xB0000)[0]
    disk = w.host_disk()
    assert bytes(disk[512 * (h0 % CELLS):512 * (h0 % CELLS) + 512]) == cell_bytes(spell({0x10: b"routes"}))
