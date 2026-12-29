"""2.0 genie memory (docs/design/dsp-load/plugins.md 10.9): a unit's areas (L2 state, DDR work, L1 scratch, const tables)
and its data relocations, as dnfw.waverider.reloc and lamp.library (csrc/sampler/lamps.c's reference) take them."""
from __future__ import annotations

import struct

import pytest

from dnfw.waverider import lamp as L
from dnfw.waverider import loader as LD
from dnfw.waverider import reloc as RL
from .test_lamp import KEY, ROOM, jump48, library, record

TAB = bytes(range(1, 11))                                   # a const area's 10 bytes (padded to 12 in the record)
AREAS = [RL.Area(RL.A_L2, RL.F_PERVOICE | RL.F_FALLBACK, 5, 100), RL.Area(RL.A_CONST, 0, 2, len(TAB), TAB)]


def data48(v: int) -> bytes:
    """a 48-bit instruction holding V in its low 32 bits (bytes 4, 5, 2, 3: reloc.FIELD32)"""
    b = bytearray(6)
    b[0], b[1] = 0x0F, 0x00
    for k, at in enumerate(RL.FIELD32):
        b[at] = (v >> 8 * k) & 0xFF
    return bytes(b)


def unit(areas=AREAS, refs=((0, 0x10), (1, 4)), place_off: int = 0, extra=None) -> list[int]:
    """code: a JUMP to its own word 2 (a code relocation at 0), then one data reference a pair of REFS (area j, offset)
    at 6, 12, ...; padded to whole words"""
    sw = RL.VISA_SW + place_off // 2
    code = jump48(sw + 4) + b"".join(data48(RL.area_link(j) + off) for j, off in refs)
    code += bytes(-len(code) % 4)
    cw = list(struct.unpack(f"<{len(code) // 4}I", code))
    rel = [0] + [RL.DATA_BIT | j << RL.AREA_SHIFT | 6 * (k + 1) for k, (j, _o) in enumerate(refs)]
    tail = RL.areas_words(list(areas)) if extra is None else extra
    hdr = [LD.UNIT_MAGIC, 5, LD.POOL_DM + place_off, len(cw), 0, sum(cw) & 0xFFFFFFFF, len(rel),
           len(areas) | len(tail) << 8]
    return hdr + cw + rel + tail


def blob(words: list[int]) -> bytes:
    return struct.pack(f"<{len(words)}I", *words)


def taken(words: list[int]) -> bool:
    f = L.pack(L.Lamp(id="A", name="A", base_key=KEY, entries=(L.unit_entry(words, genie=0),
                                                                 L.unit_entry(record(4, 0x400, [9]), genie=1))))
    _lib, st = library([(f, 0)], KEY, ROOM)
    return st[0].refused_mask == 0


def test_areas_read_back_and_their_room():
    got = RL.parse_areas(blob(unit()), LD.UNIT_HDR)
    assert got == AREAS
    assert (got[0].stride(), got[0].total(), got[1].total()) == (128, 16 * 128, 12)


def test_a_unit_with_areas_is_taken_and_one_without_is_unchanged():
    assert taken(unit())
    assert taken(unit(areas=[], refs=()))


def test_its_data_references_move_by_their_areas_places():
    r = blob(unit())
    l2, const = 0x20098400, 0x84001000
    out = RL.place_record(r, LD.POOL_DM, LD.UNIT_HDR, area_at=[l2, const])
    code = out[4 * LD.UNIT_HDR:]
    field = [sum(code[x + at] << 8 * k for k, at in enumerate(RL.FIELD32)) for x in (6, 12)]
    assert field == [l2 + 0x10, const + 4]
    assert struct.unpack_from("<2I", out, 24) == (0, 0)          # no relocations, no areas in the placed record
    assert out[4 * LD.UNIT_HDR:4 * LD.UNIT_HDR + 6] == r[4 * LD.UNIT_HDR:4 * LD.UNIT_HDR + 6]   # placed where it links


def _with(**kw) -> list[int]:
    a = AREAS[0]
    return unit(areas=[RL.Area(kw.get("kind", a.kind), kw.get("flags", a.flags), kw.get("align", a.align_log),
                               kw.get("size", a.size), key=kw.get("key", 0)), AREAS[1]])


SH = RL.F_SHARED | RL.F_NOZERO
SHARED2 = [RL.Area(RL.A_L1, SH | RL.F_FALLBACK, 2, 64, key=7), RL.Area(RL.A_L2, SH, 2, 64, key=7)]


@pytest.mark.parametrize("why, words", [
    ("an unknown kind", _with(kind=5)),
    ("a fallback on a DDR area", _with(kind=RL.A_DDR)),
    ("an unknown flag", _with(flags=16)),
    ("a shared area without a key", _with(flags=SH)),
    ("a key without F_SHARED", _with(flags=RL.F_NOZERO, key=7)),
    ("a shared area that is cleared (no F_NOZERO)", _with(flags=RL.F_SHARED, key=7)),
    ("one key twice in a unit", unit(areas=SHARED2, refs=())),
    ("an alignment under a word", _with(align=1)),
    ("an alignment over 4 KB", _with(align=13)),
    ("an empty area", _with(size=0)),
    ("larger than its link window", _with(flags=RL.F_PERVOICE, size=1 << 20 | 4)),
    ("a reference past its area", unit(refs=((0, 16 * 128), (1, 4)))),
    ("a reference past a const area's bytes", unit(refs=((0, 0), (1, 12)))),
    ("a reference to an area it has not", unit(refs=((0, 0), (2, 0)))),
    ("five areas", unit(areas=AREAS * 2 + AREAS[:1], refs=())),
    ("the words after the relocations miscounted", unit(extra=RL.areas_words(AREAS) + [0])),
    ("a const area's bytes missing", unit(extra=RL.areas_words(AREAS)[:-1])),
])
def test_a_bad_area_or_data_reference_refuses_its_unit(why, words):
    if "miscounted" in why:
        words[7] = len(AREAS) | (len(RL.areas_words(AREAS))) << 8   # W says one word fewer than there are
    assert RL.place_record(blob(words), LD.POOL_DM, LD.UNIT_HDR) is None, why
    assert not taken(words), why


def test_a_shared_area_is_taken_and_reads_back_with_its_key():
    a = RL.Area(RL.A_L1, SH | RL.F_FALLBACK, 2, 1728, key=0x1234)
    w = unit(areas=[a, AREAS[1]])
    assert taken(w)
    assert RL.parse_areas(blob(w), LD.UNIT_HDR)[0] == a


def test_a_data_reference_under_6_bytes_after_a_code_one_is_refused():
    w = unit()
    rel_at = LD.UNIT_HDR + w[3]
    w[rel_at + 1] = RL.DATA_BIT | 4                         # area 0 at offset 4: inside the JUMP at 0
    assert RL.place_record(blob(w), LD.POOL_DM, LD.UNIT_HDR) is None
    assert not taken(w)


def test_lamp_record_areas_builds_the_record_lamps_takes(monkeypatch):
    """loader.lamp_record_areas (RIFT_UNITS): unit_record's header and code, the code's relocations and the data ones
    rising together, word 7 and the areas after them: the same words as the hand-made unit, and lamps takes them"""
    want = unit()
    n = want[3]
    monkeypatch.setattr(LD, "unit_record", lambda k: [*want[:6], 0, 0, *want[8:8 + n]])
    monkeypatch.setattr(LD, "relocs", lambda k: [0])
    got = LD.lamp_record_areas(0, AREAS, [(1, 12), (0, 6)])
    assert got == want and taken(got)
    with pytest.raises(AssertionError):
        LD.lamp_record_areas(0, AREAS, [(2, 6)])               # no area 2
    with pytest.raises(AssertionError):
        LD.lamp_record_areas(0, [RL.Area(RL.A_L1, RL.F_SHARED, 2, 64, key=7)], [])   # shared without NOZERO


@pytest.mark.parametrize("areas", ([], AREAS))
def test_the_lamp_builder_refuses_a_genie_with_too_many_relocations(monkeypatch, areas):
    """RELOC_MAX relocations are taken, one more stops the packing (dn2lamps.py packs through loader.lamp_record), both for a unit
    with areas and for one without"""
    monkeypatch.setattr(LD, "unit_record", lambda k: [LD.UNIT_MAGIC, 5, LD.POOL_DM, 2, 0, 0, 0, 0, 0, 0])
    monkeypatch.setattr(LD, "unit_areas", lambda k: (areas, []))
    monkeypatch.setattr(LD, "relocs", lambda k: [6 * j for j in range(RL.RELOC_MAX)])
    assert LD.lamp_record(0)[6] == RL.RELOC_MAX
    monkeypatch.setattr(LD, "relocs", lambda k: [6 * j for j in range(RL.RELOC_MAX + 1)])
    with pytest.raises(ValueError, match=f"{RL.RELOC_MAX + 1} relocations, the loader takes {RL.RELOC_MAX}"):
        LD.lamp_record(0)
