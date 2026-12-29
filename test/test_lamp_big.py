"""(2.2, Voyce) big lamps in dnfw.waverider.lamp, the reference lamps.c's big reader is held to (scripts/emu_lamps_big.py):
a file past FILE_MAX up to BIG_MAX, its last entry the one unit that runs past the first 128 KB, two of them a power-on."""
from __future__ import annotations

import random
import struct

from dnfw.waverider import lamp as L
from dnfw.waverider import loader as LD
from dnfw.waverider import reloc

KEY = 0x43A7EFF1
ROOM = L.BIG_MAX
LIB_AT = 0x84000100 - 4 * LD.LIB_HDR
RNG = random.Random(7)


def record(mach: int, place_off: int, code: list[int], data: bytes = b"") -> list[int]:
    ars = [reloc.Area(reloc.A_CONST, 0, 2, len(data), data)] if data else []
    return ([LD.UNIT_MAGIC, mach, LD.POOL_DM + place_off, len(code), 0, sum(code) & 0xFFFFFFFF, 0, reloc.word7(ars)]
            + code + reloc.areas_words(ars))


def lamp(name: str, *recs: list[int]) -> bytes:
    ents = tuple(L.unit_entry(r, genie=g) for g, r in enumerate(recs))
    return L.pack(L.Lamp(id=name[:8], name=name, base_key=KEY, entries=ents))


def library(files):
    return L.library(files, KEY, ROOM, lib_at=LIB_AT)


def states(st) -> list[int]:
    return [s.state for s in st]


def test_a_big_lamp_goes_in_whole():
    big = record(4, 0x40, [5, 6], RNG.randbytes(600 << 10))
    f = lamp("BIG", record(3, 0, [1, 2]), big)
    assert L.FILE_MAX < len(f) <= L.BIG_MAX
    lib, st = library([(f, 0)])
    assert states(st) == [L.LS_OK] and st[0].accepted == 2
    words = list(struct.unpack(f"<{len(lib) // 4}I", lib))
    assert words[-len(big):] == big                     # the big unit's record whole, past the first 128 KB too


def test_its_unit_must_be_the_last_entry():
    big = record(4, 0x40, [5], RNG.randbytes(200 << 10))
    _lib, st = library([(lamp("LAY", big, record(3, 0, [1])), 0)])
    assert states(st) == [L.LS_BIG]


def test_two_big_lamps_a_power_on_the_third_refused_and_a_bad_one_not_counted():
    bigs = [lamp(f"B{k}", record(10 + k, 0x40 * k, [k + 1], RNG.randbytes(150 << 10))) for k in range(3)]
    crc = bytearray(lamp("CRC", record(20, 0x200, [9], RNG.randbytes(150 << 10))))
    crc[L.FILE_MAX + 99] ^= 1
    _lib, st = library([(bytes(crc), 0), *((b, 0) for b in bigs)])
    assert states(st) == [L.LS_CRC, L.LS_OK, L.LS_OK, L.LS_BIG]


def test_past_the_store_is_too_big_and_an_unreadable_big_lamp_is_a_read_failure():
    huge = lamp("HUGE", record(4, 0x40, [5], bytes(L.BIG_MAX)))
    _lib, st = library([(huge, 0)])
    assert states(st) == [L.LS_BIG]
    ok = lamp("BIG", record(4, 0x40, [5], RNG.randbytes(200 << 10)))
    _lib, st = L.library([(ok, 0)], KEY, ROOM, frozenset({0}), lib_at=LIB_AT)
    assert states(st) == [L.LS_READ]


def test_a_unit_whose_own_words_pass_the_first_128_kb_is_refused():
    code = [1] * (L.FILE_MAX // 4 - 30)                 # its code ends where piece 0 does (header and entry 120 B), its areas' table past it
    f = lamp("LONG", record(4, 0x40, code, RNG.randbytes(64 << 10)))
    _lib, st = library([(f, 0)])
    assert st[0].accepted == 0 and st[0].genie_list[0].why == L.W_RECORD, (states(st), st[0])
