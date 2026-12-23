"""(ABI 1.0, step E) our lamps packed as ABI lamps (dnfw.waverider.abipack, tools/dn2lamps.py), and the packer's
completeness check: no unit goes out with a reference its import words leave out (the left-out import word)."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest
from dnfw.waverider import abipack as AP
from dnfw.waverider import abirec as A
from dnfw.waverider import imports as IM
from dnfw.waverider import lamp as L
from dnfw.waverider import loader as LD

ROOT = Path(__file__).resolve().parent.parent       # (test/conftest.py puts src on the path)

KEY = 0x12345678
# every lamp of the release the Mac can pack (digikit and terrain need selas: the bench; scripts/abi_entry.py --check-release)
PACKERS = {"wishes": lambda T: T.pack_wishes(), "dn2mk2": lambda T: T.pack_wishes((), "dn2mk2"), "md": lambda T: T.pack_md(),
           "wish-ins": lambda T: T.pack_ins(), "wish-fx": lambda T: T.pack_fx(), "rift": lambda T: T.pack_rift(),
           "rift2": lambda T: T.pack_rift("rift2"), "widetest": lambda T: T.pack_widetest()}


@pytest.fixture(scope="module")
def T():
    sys.path.insert(0, str(ROOT / "tools"))
    import dn2lamps
    return dn2lamps


@pytest.mark.parametrize("lid", sorted(PACKERS))
def test_each_lamp_is_an_abi_lamp_and_every_genie_goes_in(T, lid):
    f = PACKERS[lid](T)
    assert struct.unpack_from("<H", f, 4)[0] == L.FORMAT_ABI and struct.unpack_from("<I", f, 36)[0] == 0
    assert struct.unpack_from("<I", f, 40)[0] == L.abi()[0] << 16 | L.abi()[1]
    _lib, st = L.library([(f, 0)], KEY, L.room(), lib_at=0x81000000)
    assert st[0].state == L.LS_OK, (lid, L.STATE_TEXT.get(st[0].state), [g.why for g in st[0].genie_list])
    ents = struct.unpack_from("<H", f, 34)[0]
    for j in range(ents):
        kind, _z, _g, ver, ni, *_r = struct.unpack_from("<BBHHHIIII", f, L.HDR + L.ENTRY * j)
        if kind == L.KIND_UNIT:
            assert ver == 3, lid


def test_the_abi_library_is_the_keyed_librarys_code(T):
    """each unit resolved at this build carries the keyed record's code, word for word (its sites and imports this build's)"""
    tables = A.build_tables()
    for k, name in enumerate(LD.all_units()):
        rec = LD.lamp_record(k)
        e = AP.unit_entry(rec, rec[1], IM.unit_refs(LD.span_name(name)))
        ws = list(struct.unpack(f"<{len(e.data) // 4}I", e.data))
        back = A.resolve(ws[:len(ws) - e.imports], ws[len(ws) - e.imports:], *tables)
        assert back is not None and back[8:8 + rec[3]] == rec[8:8 + rec[3]], name


def test_a_left_out_import_word_is_refused_by_the_packer():
    k = LD.unit_index("TRX-SD")
    rec = LD.lamp_record(k)
    refs = IM.unit_refs(LD.span_name("TRX-SD"))
    ar, ws = A.link_imports(A.name_sites(rec), refs)
    assert A.incomplete(ar, ws, refs) == []
    with pytest.raises(L.IncompleteImports, match="has no import word"):
        L.abi_unit_entry(ar, ws[1:], rec[1], refs)                          # one word left out
    with pytest.raises(L.IncompleteImports, match="names no reference"):
        L.abi_unit_entry(ar, ws + [IM.word(0, 4 * ar[3] - 6)], rec[1], refs)  # one word too many
    with pytest.raises(L.IncompleteImports, match="given twice"):
        L.abi_unit_entry(ar, ws + ws[:1], rec[1], refs)
    bad = list(ar)                                                          # a field that does not hold its link
    b = bytearray(struct.pack(f"<{ar[3]}I", *ar[8:8 + ar[3]]))
    b[refs[0].at + 4] ^= 1
    bad[8:8 + ar[3]] = struct.unpack(f"<{ar[3]}I", bytes(b))
    with pytest.raises(L.IncompleteImports, match="not its link"):
        L.abi_unit_entry(bad, ws, rec[1], refs)


def test_a_unit_of_no_known_code_is_not_packed():
    rec = list(LD.lamp_record(LD.unit_index("TRX-SD")))
    rec[8] ^= 1
    rec[5] = sum(rec[8:8 + rec[3]]) & 0xFFFFFFFF
    lamp = L.Lamp(id="x", name="X", base_key=KEY, entries=(L.unit_entry(rec, rec[1]),))
    with pytest.raises(AP.AbiPackError, match="no unit of this build"):
        AP.abify(lamp)


def _trx_abi():
    rec = LD.lamp_record(LD.unit_index("TRX-SD"))
    refs = IM.unit_refs(LD.span_name("TRX-SD"))
    ar, ws = A.link_imports(A.name_sites(rec), refs)
    return rec, refs, ar, ws


def test_check_lamp_passes_our_lamp_and_names_a_left_out_word(T):
    assert AP.check_lamp(T.pack_md())[0] == []
    rec, _refs, ar, ws = _trx_abi()
    holed = L.pack(L.Lamp(id="holed", name="HOLED", base_key=0, abi=L.abi(), entries=(L.raw_abi_entry(ar, ws[1:], rec[1]),)))
    _lib, st = L.library([(holed, 0)], KEY, L.room(), lib_at=0x81000000)
    assert st[0].state == L.LS_OK                   # (the ColdFire cannot see it: it follows the words it is given)
    bad, _notes = AP.check_lamp(holed)
    assert len(bad) == 1 and "has no import word" in bad[0]


def test_check_lamp_refuses_a_keyed_lamp_and_wants_a_source_for_an_unknown_unit(T, monkeypatch):
    keyed = L.pack(L.Lamp(id="k", name="K", base_key=L.base_key(), entries=(L.unit_entry(*_trx_abi()[:1], 0x3A),)))
    assert "not an ABI lamp" in AP.check_lamp(keyed)[0][0]
    rec, refs, ar, ws = _trx_abi()
    f = L.pack(L.Lamp(id="t", name="T", base_key=0, abi=L.abi(), entries=(L.abi_unit_entry(ar, ws, rec[1], refs),)))
    monkeypatch.setattr(AP, "build_sources", lambda: {})          # as for another tool's lamp: no unit of ours
    bad, _n = AP.check_lamp(f)
    assert len(bad) == 1 and "no source for its code" in bad[0]
    code, srefs = AP.source_refs(IM.SHARC / f"{LD.span_name('TRX-SD')}.json")   # its object and assembly as the source
    assert code == tuple(rec[8:8 + rec[3]]) and [(r.index, r.at) for r in srefs] == [(r.index, r.at) for r in refs]
    assert AP.check_lamp(f, {code: srefs})[0] == []
