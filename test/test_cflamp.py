"""ColdFire lamps (kind 3, layer B): dnfw.waverider.cflamp's record, its checks, the pool's first fit and the two-link
relocation list (the reference csrc/sampler/lamps.c's kind 3 mirrors)."""
from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from dnfw.waverider import cflamp as C

ROOT = Path(__file__).resolve().parent.parent

KEY = 0x5EED1234
POOL = (C.POOL, C.POOL + C.POOL_BYTES)


def _module(words=64, bss=16, hooks=((0, 0), (3, 8)), key=KEY) -> C.Module:
    """a module of WORDS words whose words 2 and 10 hold its own addresses (LINK + 4, LINK + its bss start) and word 5 a
    base address (0x4006538E: never moved)"""
    img = bytearray(4 * words)
    struct.pack_into(">I", img, 8, C.LINK + 4)
    struct.pack_into(">I", img, 20, 0x4006538E)
    struct.pack_into(">I", img, 40, C.LINK + 4 * words)
    return C.Module(bytes(img), bss, (8, 40), tuple(hooks), key, 4 * words - 16)


def test_a_module_round_trips_and_is_placed_with_its_own_words_moved():
    m = _module()
    why, back = C.check(C.pack(m), KEY, 8)
    assert why == 0 and back == m
    at = C.POOL + 0x100
    b = C.placed(m, at)
    assert struct.unpack_from(">I", b, 8)[0] == at + 4 and struct.unpack_from(">I", b, 40)[0] == at + 256
    assert struct.unpack_from(">I", b, 20)[0] == 0x4006538E and b[-16:] == bytes(16) and len(b) == 256 + 16


def _set(r: bytes, at: int, fmt: str, v: int) -> bytes:
    out = bytearray(r)
    struct.pack_into(fmt, out, at, v)
    return bytes(out)


HOSTILE = [
    ("magic", lambda r: _set(r, 0, "<I", C.MAGIC ^ 1), C.W_CF),
    ("version", lambda r: _set(r, 4, "<H", 2), C.W_CF),
    ("link", lambda r: _set(r, 8, "<I", C.LINK + 16), C.W_CF),
    ("image not on words", lambda r: _set(r, 12, "<I", 255), C.W_CF),
    ("length", lambda r: r + bytes(4), C.W_CF),
    ("no hook", lambda r: _set(r, 24, "<I", 0), C.W_CF),
    ("another base", lambda r: _set(r, 28, "<I", KEY ^ 1), C.W_CF_KEY),
    ("an odd constant span", lambda r: _set(r, 32, "<I", 3), C.W_CF),
    ("a constant span past the image", lambda r: _set(r, 32, "<I", 260), C.W_CF),
    ("an ABI module (key 0, no CF ABI yet)", lambda r: _set(r, 28, "<I", 0), C.W_CF_KEY),
    ("a hook past the table", lambda r: _set(r, 36, "<H", 8), C.W_CF),
    ("two hooks of one id", lambda r: _set(r, 44, "<H", 0), C.W_CF),
    ("an odd entry", lambda r: _set(r, 40, "<I", 1), C.W_CF),
    ("an entry past the image", lambda r: _set(r, 40, "<I", 256), C.W_CF),
    ("a relocation past the image", lambda r: _set(r, 52 + 256 + 4, "<I", 254), C.W_CF),
    ("relocations out of order", lambda r: _set(r, 52 + 256 + 4, "<I", 6), C.W_CF),
    ("a relocated word outside the module", lambda r: _set(r, 52 + 8, ">I", 0x4006538E), C.W_CF),
    ("a relocated word past its bss", lambda r: _set(r, 52 + 8, ">I", C.LINK + 256 + 20), C.W_CF),
]


@pytest.mark.parametrize("what, change, want", HOSTILE)
def test_hostile_records_are_refused(what, change, want):
    assert C.check(change(C.pack(_module())), KEY, 8)[0] == want, what


def test_the_pool_refuses_what_does_not_fit_and_a_hook_taken():
    big = _module(words=C.POOL_BYTES // 4 - 8, bss=16, hooks=((1, 0),))     # fits the pool alone, not beside the first
    recs = [C.pack(_module()), C.pack(_module(hooks=((3, 0),))), C.pack(big), C.pack(_module(hooks=((5, 0),)))]
    whys, table, mem = C.load(recs, KEY, 8, POOL)
    assert whys == [0, C.W_CF_DUP, C.W_CF_ROOM, 0]
    assert sorted(mem) == [C.POOL, C.POOL + 0x110] and table == {0: C.POOL, 3: C.POOL + 8, 5: C.POOL + 0x110}


def test_relocations_from_two_links():
    a, b = bytearray(64), bytearray(64)
    for x, v in ((4, C.LINK + 8), (20, C.LINK + 60)):
        struct.pack_into(">I", a, x, v)
        struct.pack_into(">I", b, x, v + 0x10000)
    struct.pack_into(">I", a, 40, 0x40113E70)
    struct.pack_into(">I", b, 40, 0x40113E70)
    assert C.relocations(bytes(a), bytes(b), 0x10000) == [4, 20]
    struct.pack_into(">H", b, 50, 7)                 # any other difference
    with pytest.raises(ValueError):
        C.relocations(bytes(a), bytes(b), 0x10000)


# -- csrc/sampler/cfmods.c cf_take = cflamp.load (test/lamps3_host.c, built with the build's own constants) ----------------
@pytest.fixture(scope="module")
def cf_c(tmp_path_factory):
    from dnfw.waverider import cpage
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    out = tmp_path_factory.mktemp("cfmods") / "libcfmods.so"
    d = [f"-D{k}={v}" for k, v in cpage.page_defines().items()]
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", *d,
                        str(ROOT / "test" / "lamps3_host.c"), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[-4000:])
    lib = ctypes.CDLL(str(out))
    lib.host_cf_reset.argtypes = [ctypes.c_uint32]
    lib.host_cf_take.argtypes = [ctypes.c_char_p, ctypes.c_uint32]
    lib.host_cf_take.restype = lib.host_cf_hook.restype = lib.host_cf_used.restype = ctypes.c_uint32
    lib.host_cf_hook.argtypes = [ctypes.c_uint32]
    lib.host_cf_pool.restype = ctypes.POINTER(ctypes.c_ubyte)
    lib.host_cf_chain_n.restype = lib.host_cf_chain_id.restype = lib.host_cf_chain_fn.restype = ctypes.c_uint32
    lib.host_cf_chain_id.argtypes = lib.host_cf_chain_fn.argtypes = [ctypes.c_uint32]
    return lib


def _c_load(lib, records):
    lib.host_cf_reset(KEY)
    whys = [lib.host_cf_take(r, len(r)) for r in records]
    table = {h: lib.host_cf_hook(h) for h in range(C.HOOK_N) if lib.host_cf_hook(h)}
    return whys, table, bytes(lib.host_cf_pool()[:lib.host_cf_used()])


def test_cf_take_is_cflamp_load(cf_c):
    """every hostile record above, then the pool's cases: cf_take's whys, hooks and bytes are cflamp.load's, byte for
    byte (the host's pool starts as 0xA5: every byte of a module's span is written)"""
    good = C.pack(_module())
    hostile = [change(good) for _w, change, _want in HOSTILE]
    big = _module(words=C.POOL_BYTES // 4 - 8, bss=16, hooks=((1, 0),))
    sets = [[good], hostile + [good], [good, C.pack(_module(hooks=((3, 0),))), C.pack(big),
                                       C.pack(_module(hooks=((5, 0),)))], [good[:31]]]
    for recs in sets:
        whys, table, mem = C.load(recs, KEY, C.HOOK_N, POOL)
        cw, ct, cm = _c_load(cf_c, recs)
        assert cw == whys and ct == table
        want = bytearray(b"\xa5" * len(cm))
        for at, b in mem.items():
            want[at - C.POOL:at - C.POOL + len(b)] = b
        assert cm == bytes(want)


# -- (lamp ABI 1.2) a lamp with a ColdFire part: lamp.library (the reference lamps.c cf_part is held to on the emulator) ---
def test_a_refused_coldfire_part_refuses_the_lamp_whole():
    from dnfw.waverider import lamp as L, loader as LD
    base = 0x1234ABCD
    unit = [LD.UNIT_MAGIC, 232, LD.POOL_DM + LD.POOL_BYTES - 0x1000, 1, 0, 9, 0, 0, 9]

    def lamp(lid, part, with_unit=False):
        es = ((L.unit_entry(unit, 0),) if with_unit else ()) + (L.Entry(L.KIND_CF, 0, part),)
        return L.pack(L.Lamp(id=lid, name=lid, base_key=base, entries=es))
    good = C.pack(_module())
    files = [(lamp("A", good), 0), (lamp("B", C.pack(_module(key=KEY ^ 1)), True), 0),
             (lamp("C", C.pack(_module(hooks=((0, 4), (3, 8))))), 0),
             (lamp("D", C.pack(_module(hooks=((7, 0),))), True), 0), (lamp("E", good), 0)]
    cf = L.CfPool(key=KEY)
    lib, st = L.library(files, base, L.room(0), cf=cf)
    # (2.2.0, POOL22) E carries A's record byte for byte: taken, its module in already (cf_same); C's differs: W_CF_DUP
    assert [s.state for s in st] == [L.LS_OK, L.LS_CF, L.LS_CF, L.LS_OK, L.LS_OK]
    assert [(s.cf, s.cf_in, s.cf_why) for s in st] == [(1, 1, 0), (1, 0, C.W_CF_KEY), (1, 0, C.W_CF_DUP), (1, 1, 0),
                                                       (1, 1, 0)]
    assert st[1].refused_mask == 2 and st[1].accepted == 0 and st[3].accepted == 1
    assert struct.unpack_from("<I", lib, 8)[0] == 1          # one unit in the library: D's, not B's
    assert cf.table == {0: C.POOL, 3: C.POOL + 8, 7: C.POOL + 0x110} and cf.used == 0x220


# -- (2.2.0, POOL22) shared hooks: every lamp its own value texts (cflamp.SHARED, cfmods.c cf_ask's chain) ------------------
def test_a_shared_hook_is_taken_by_every_module_in_load_order():
    """two modules taking HOOK_WIDE_TEXT both go in (no W_CF_DUP), each on the chain in load order; an exclusive hook
    taken twice is still W_CF_DUP; the hook word of a shared hook stays the stub's"""
    w = C.HOOK_WIDE_TEXT
    a, b = C.pack(_module(hooks=((w, 0), (3, 8)))), C.pack(_module(hooks=((w, 4),)))
    dup = C.pack(_module(hooks=((w, 0), (3, 0))))
    chain: list = []
    whys, table, mem = C.load([a, b, dup], KEY, C.HOOK_N, POOL, chain)
    assert whys == [0, 0, C.W_CF_DUP]
    span = C.span(_module())
    assert w not in table and table == {3: C.POOL + 8}
    assert chain == [(w, C.POOL), (w, C.POOL + span + 4)] and C.ask(chain, w) == [C.POOL, C.POOL + span + 4]


def test_the_chain_full_is_no_room():
    w = C.HOOK_WIDE_TEXT
    recs = [C.pack(_module(words=48, bss=0, hooks=((w, 2 * i),))) for i in range(C.CHAIN_MAX + 1)]   # (each its own)
    whys, _table, _mem = C.load(recs, KEY, C.HOOK_N, POOL)
    assert whys == [0] * C.CHAIN_MAX + [C.W_CF_ROOM]


def test_cf_take_chains_shared_hooks_as_cflamp(cf_c):
    """cfmods.c's chain is cflamp.load's, taker for taker"""
    w = C.HOOK_WIDE_TEXT
    recs = [C.pack(_module(hooks=((w, 0), (3, 8)))), C.pack(_module(hooks=((w, 4),))),
            C.pack(_module(hooks=((w, 0), (3, 0)))), *[C.pack(_module(words=48, bss=0, hooks=((w, 2 * i),)))
                                                         for i in range(C.CHAIN_MAX)]]
    chain: list = []
    whys, table, _mem = C.load(recs, KEY, C.HOOK_N, POOL, chain)
    cw, ct, _cm = _c_load(cf_c, recs)
    got = [(cf_c.host_cf_chain_id(j), cf_c.host_cf_chain_fn(j)) for j in range(cf_c.host_cf_chain_n())]
    assert cw == whys and ct == table and got == chain and len(chain) == C.CHAIN_MAX


# -- (2.2.0, POOL22) a record already in, byte for byte: RIFT's page, one module in every RIFT lamp (cfmods.c cf_same) -----
def test_the_same_record_twice_is_taken_once():
    """the second copy of a record is taken (why 0) with nothing more of the pool; a record that differs and takes the
    same hook is W_CF_DUP as ever"""
    a = C.pack(_module(hooks=((3, 8),)))
    other = C.pack(_module(hooks=((3, 4),)))
    whys, table, mem = C.load([a, a, other], KEY, C.HOOK_N, POOL)
    assert whys == [0, 0, C.W_CF_DUP] and len(mem) == 1 and table == {3: C.POOL + 8}


def test_cf_same_as_cflamp(cf_c):
    """cfmods.c cf_same (in lamps.c's order: cf_same, then cf_check) is cflamp.load's, record for record"""
    a, other = C.pack(_module(hooks=((3, 8),))), C.pack(_module(hooks=((3, 4),)))
    recs = [a, a, other, a]
    whys, table, _mem = C.load(recs, KEY, C.HOOK_N, POOL)
    cw, ct, _cm = _c_load(cf_c, recs)
    assert cw == whys == [0, 0, C.W_CF_DUP, 0] and ct == table and cf_c.host_cf_used() == C.span(_module())
