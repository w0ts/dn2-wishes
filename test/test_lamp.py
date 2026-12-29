"""2.0 lamp files (dnfw.waverider.lamp, the reference csrc/sampler/lamps.c is held to by the emulator's `lamps` step): the file
format, and what a set of lamps makes at power-on: the DSP library and each lamp's state."""
from __future__ import annotations

import struct
import zlib

import pytest

from dnfw.waverider import lamp as L
from dnfw.waverider import loader as LD
from dnfw.waverider import reloc as RL

KEY = 0x43A7EFF1
ROOM = 1 << 16
LIB_AT = 0x84000100 - 4 * LD.LIB_HDR       # a library whose body starts on 32 B in DDR (the build's own needs the MD ROM)


def library(files, *a, **k):
    """lamp.library with the library at LIB_AT"""
    return L.library(files, *a, lib_at=LIB_AT, **k)


def record(mach: int, place_off: int, code: list[int], patches: tuple = ()) -> list[int]:
    hdr = [LD.UNIT_MAGIC, mach, LD.POOL_DM + place_off, len(code), len(patches), sum(code) & 0xFFFFFFFF, 0, 0]
    return hdr + code + [x for p in patches for x in p]


def lamp(name: str, *recs: list[int], key: int = KEY, libs: tuple = ()) -> bytes:
    ents = tuple(L.unit_entry(r, genie=g) for g, r in enumerate(recs))
    return L.pack(L.Lamp(id=name[:8], name=name, base_key=key, entries=ents, libs=libs))


def test_the_header_reads_back():
    f = lamp("ONE", record(3, 0, [1, 2, 3]))
    magic, fmt, hdr = struct.unpack_from("<IHH", f)
    assert (magic, fmt, hdr) == (L.MAGIC, 1, 64) and f[:4] == b"WLMP"
    hint, libs, ents = struct.unpack_from("<BBH", f, 32)
    key, cf, total, crc_body, crc_head = struct.unpack_from("<5I", f, 36)
    assert (libs, ents, key, cf, total) == (0, 1, KEY, 0, len(f))
    assert crc_head == zlib.crc32(f[:52]) and crc_body == zlib.crc32(f[64:])
    kind, _z, genie, ver, _z2, off, ln, crc, _z3 = struct.unpack_from("<BBHHHIIII", f, 64)
    assert (kind, genie, ver, ln) == (L.KIND_UNIT, 0, RL.UNIT_ENTRY_VERSION, 4 * 11) and zlib.crc32(f[off:off + ln]) == crc


def test_one_good_lamp_makes_the_library():
    r = record(3, 0x100, [5, 6, 7, 8])
    lib, st = library([(lamp("A", r), 0)], KEY, ROOM)
    words = list(struct.unpack(f"<{len(lib) // 4}I", lib))
    # (format 3, load on use) the record as the lamp has it: at its link place, wr_ld places it in L2 when a slot needs it
    assert words[:5] == [LD.LIB_MAGIC, LD.VERSION, 1, len(r), sum(r) & 0xFFFFFFFF] and words[5:] == r
    assert (st[0].state, st[0].genies, st[0].accepted, st[0].refused_mask) == (L.LS_OK, 1, 1, 0)


def test_no_lamp_is_an_empty_library():
    lib, st = library([], KEY, ROOM)
    assert lib == struct.pack("<5I", LD.LIB_MAGIC, LD.VERSION, 0, 0, 0) and st == []


@pytest.mark.parametrize("bad, state", [
    (lambda f: f[:70] + bytes([f[70] ^ 1]) + f[71:], L.LS_CRC),               # a body byte
    (lambda f: f[:21] + b"X" + f[22:], L.LS_CRC),                              # a header byte
    (lambda f: b"WLMQ" + f[4:], L.LS_FORM),
    (lambda f: f[:40], L.LS_FORM),
    (lambda f: f + bytes(4), L.LS_FORM),                                       # total no longer the file's length
    (lambda f: f + bytes(L.BIG_MAX), L.LS_BIG),                                # (2.2: past a big lamp's limit)
])
def test_a_broken_file_is_refused_whole(bad, state):
    good = record(3, 0, [1, 2])
    lib, st = library([(bad(lamp("A", good)), 0), (lamp("B", record(4, 0x40, [9])), 0)], KEY, ROOM)
    assert st[0].state == state and st[1].state == L.LS_OK
    assert struct.unpack_from("<3I", lib, 8)[0] == 1                           # B's unit alone


def test_another_base_and_a_missing_lib_are_refused():
    lib, st = library([(lamp("A", record(3, 0, [1]), key=KEY ^ 1), 0),
                         (lamp("B", record(4, 0, [1]), libs=(("DSPMATH", 1, 0),)), 0)], KEY, ROOM)
    assert [s.state for s in st] == [L.LS_BASE, L.LS_LIB] and struct.unpack_from("<I", lib, 8)[0] == 0


def test_conflicts_go_to_the_earlier_lamp_in_lamp_order():
    """one machine, one unit: the earlier lamp's (item 4: a place is no conflict, every unit is placed by the ColdFire)"""
    a = lamp("A", record(3, 0x000, [1, 1]), record(7, 0x400, [2]))
    b = lamp("B", record(3, 0x800, [3]), record(8, 0x400, [4]), record(9, 0x900, [5]))
    _, st = library([(a, 0), (b, 0)], KEY, ROOM)               # A first (index order): B's machine 3 loses
    assert (st[0].state, st[1].state, st[1].refused_mask, st[1].accepted) == (L.LS_OK, L.LS_PART, 0b001, 2)
    _, st = library([(a, 2), (b, 1)], KEY, ROOM)               # LAMP ORDER puts B first: A's genie 0 loses
    assert (st[1].state, st[0].state, st[0].refused_mask) == (L.LS_OK, L.LS_PART, 0b001)


def test_one_id_one_lamp_in_the_earlier_in_lamp_order_wins():
    a, b = lamp("A", record(3, 0x000, [1])), lamp("A", record(4, 0x400, [2]))     # one id, nothing else in common
    lib, st = library([(a, 0), (b, 0)], KEY, ROOM)
    assert [s.state for s in st] == [L.LS_OK, L.LS_DUP] and struct.unpack_from("<I", lib, 8)[0] == 1
    _, st = library([(a, 2), (b, 1)], KEY, ROOM)
    assert [s.state for s in st] == [L.LS_DUP, L.LS_OK]
    _, st = library([(lamp("A", record(3, 0x000, [1]), key=KEY ^ 1), 0), (b, 0)], KEY, ROOM)
    assert [s.state for s in st] == [L.LS_BASE, L.LS_OK]                      # a refused lamp does not hold its id


def test_a_lamp_the_drive_will_not_read_is_refused_alone():
    a, b = lamp("A", record(3, 0x000, [1])), lamp("A", record(3, 0x000, [2]))     # one id, one machine, one place
    lib, st = library([(a, 0), (b, 0)], KEY, ROOM, frozenset({0}))
    assert [s.state for s in st] == [L.LS_READ, L.LS_OK]                      # nothing of A taken, its id not held
    assert lib == library([(b, 0)], KEY, ROOM)[0]


@pytest.mark.parametrize("rec", [
    [LD.UNIT_MAGIC ^ 1, 3, LD.POOL_DM, 1, 0, 1, 0, 0, 1],                      # magic
    [LD.UNIT_MAGIC, 3, LD.POOL_DM, 1, 0, 2, 0, 0, 1],                          # code sum
    [LD.UNIT_MAGIC, 3, LD.POOL_DM - 4, 1, 0, 1, 0, 0, 1],                      # below the pool
    [LD.UNIT_MAGIC, 3, LD.POOL_DM + LD.POOL_BYTES - 4, 2, 0, 3, 0, 0, 1, 2],   # past its end
    [LD.UNIT_MAGIC, 3, LD.POOL_DM + 2, 1, 0, 1, 0, 0, 1],                      # not word aligned
    [LD.UNIT_MAGIC, 3, LD.POOL_DM, 1, 1, 1, 0, 0, 1],                          # a patch promised, none there
    [LD.UNIT_MAGIC, 3, LD.POOL_DM, 1, LD.MAX_PATCHES + 1, 1, 0, 0, 1] + [0] * 3 * (LD.MAX_PATCHES + 1),
])
def test_a_bad_unit_record_is_one_refused_genie(rec):
    _, st = library([(lamp("A", rec, record(4, 0x40, [9])), 0)], KEY, ROOM)
    assert (st[0].state, st[0].refused_mask, st[0].accepted) == (L.LS_PART, 1, 1)


def test_room_and_unit_count_are_limits():
    big = record(3, 0, list(range(1, 101)))
    _, st = library([(lamp("A", big), 0)], KEY, 4 * len(big) - 4)
    assert st[0].state == L.LS_PART
    many = [lamp(f"L{k}", record(k, 4 * k, [k + 1])) for k in range(LD.MAX_UNITS + 1)]
    lib, st = library([(f, 0) for f in many], KEY, ROOM)
    assert struct.unpack_from("<I", lib, 8)[0] == LD.MAX_UNITS and st[-1].state == L.LS_PART


def test_pack_refuses_what_lamps_c_would():
    with pytest.raises(ValueError):
        L.pack(L.Lamp(id="X", name="X", base_key=KEY, entries=()))
    with pytest.raises(ValueError):
        L.pack(L.Lamp(id="X", name="NAME LONGER THAN 12", base_key=KEY, entries=(L.unit_entry([1], 0),)))


def test_the_lamp_abi_record_only_grows():
    """versions rise; a 0.x entry names its base key (each once), a 1.x entry none; the tree agrees with the last entry"""
    vs = L.abi_versions()
    assert vs and all(b[0] > a[0] for a, b in zip(vs, vs[1:]))
    keys = [k for v, k in vs if v[0] < 1]
    assert None not in keys and len(set(keys)) == len(keys)
    assert all(k is None for v, k in vs if v[0] >= 1)
    assert L.abi() == vs[-1][0] and L.abi()[0] == 1
    assert L.abi_problems(L.base_key() ^ 1) == []                 # from 1.0 on the base key is no part of the ABI


def test_the_dsp_service_table_is_the_records_and_only_grows():
    """(2.0 stage 3 item 2) the base's DSP services (dnfw.inserts.design.ABI_DSP) are the record's last entry's list; a
    list that changes an entry, or a base list the record does not have, is refused"""
    from dnfw.inserts import design as D
    assert L.abi_problems(0, D.ABI_DSP) == []
    bad = L.abi_problems(0, D.ABI_DSP + ("new",))      # a service added without a new version
    assert len(bad) == 1 and "append a version" in bad[0]
    svs = [s for s in L.abi_services() if s is not None]
    assert svs and all(b[:len(a)] == a for a, b in zip(svs, svs[1:]))


# -- (ABI 1.0, plugins.md 12) the 1.x entries: append-only lists, the tree held to the last one --------------------------

def _abi1():
    import copy
    import json
    from dnfw.waverider import abi1
    es = json.loads(L.ABI_RECORD.read_text())["versions"]
    return abi1, copy.deepcopy(es), abi1.tree_lists()


def test_abi1_the_tree_is_the_last_entry():
    abi1, es, tree = _abi1()
    assert abi1.problems(es, tree, L._pool_words()) == []


def test_abi1_a_new_field_or_import_needs_an_entry():
    abi1, es, tree = _abi1()
    tree["blocks"]["perc"]["fields"].append([0x17C, "w"])
    assert any("fields" in b and "lacks" in b for b in abi1.problems(es, tree))
    _abi1_, es, tree = _abi1()
    tree["imports"].append({"name": "wr_new", "kind": "code", "about": ""})
    assert any("imports" in b for b in abi1.problems(es, tree))


def test_abi1_a_field_no_longer_used_is_a_break():
    """a field the record lists that the units no longer use: it moved (a major), or the list was not narrow"""
    abi1, es, tree = _abi1()
    tree["blocks"]["fdn8"]["fields"] = tree["blocks"]["fdn8"]["fields"][1:]
    assert any("no longer used" in b for b in abi1.problems(es, tree))


def test_abi1_a_pinned_pool_word_must_stay():
    abi1, es, tree = _abi1()
    k, v = es[-1]["pool"][0]
    words = list(L._pool_words())
    words[k + len(words) // 2] ^= 1
    assert any("pool word" in b for b in abi1.problems(es, tree, words))


def test_abi1_entries_extend_within_a_major():
    abi1, es, tree = _abi1()
    one = es[-1]
    nxt = {**one, "version": "1.1", "imports": one["imports"] + [{"name": "wr_x", "kind": "code", "about": ""}]}
    assert abi1.extends(one, nxt) == []
    bad = {**one, "version": "1.1", "imports": one["imports"][1:]}
    assert abi1.extends(one, bad)
    moved = {**one, "version": "1.1", "pool": [[k, v ^ 1] for k, v in one["pool"]]}
    assert abi1.extends(one, moved)
    assert abi1.problems(es + [bad]) and abi1.problems(es + [{**bad, "version": "2.0"}]) == []


def test_abi1_a_minor_may_raise_the_relocation_limit_only():
    """(lamp ABI 1.2) reloc_max may rise within a major (every lamp of the minor before still fits); lowering it, or any
    other format changed, is a major"""
    abi1, es, _tree = _abi1()
    one = es[-1]
    up = {**one, "version": "9.9", "formats": {**one["formats"], "reloc_max": one["formats"]["reloc_max"] * 4}}
    assert abi1.extends(one, up) == []
    down = {**one, "version": "9.9", "formats": {**one["formats"], "reloc_max": one["formats"]["reloc_max"] - 1}}
    assert any("lowers the format limit reloc_max" in b for b in abi1.extends(one, down))
    other = {**one, "version": "9.9", "formats": {**one["formats"], "max_patches": one["formats"]["max_patches"] + 1}}
    assert any("changes the formats" in b for b in abi1.extends(one, other))


def test_abi_1_2_raised_the_relocation_limit_to_4096():
    """the record's 1.1 -> 1.2 step (the User, 2026-12-27): reloc_max 1,024 -> 4,096, everything else 1.1's"""
    abi1, es, _tree = _abi1()
    v = {e["version"]: e for e in es}
    assert v["1.1"]["formats"]["reloc_max"] == 1024 and v["1.2"]["formats"]["reloc_max"] == RL.RELOC_MAX == 4096
    assert abi1.extends(v["1.1"], v["1.2"]) == []


# -- (2.0 stage 3 item 3) kind 2: an insert genie's description (dnfw.waverider.lampdesc, lamps.c desc_take) --------------

def desc_lamp(name: str, *descs, key: int = KEY) -> bytes:
    from dnfw.waverider import lampdesc as LDS
    ents = (L.unit_entry(record(3, 0, [1, 2, 3]), genie=0),) + tuple(
        L.Entry(L.KIND_DESC, 0x100 + 14, d) if isinstance(d, bytes) else LDS.entry(d) for d in descs)
    return L.pack(L.Lamp(id=name[:8], name=name, base_key=key, entries=ents))


def test_a_description_is_taken_and_is_no_genie():
    from dnfw.waverider import lampdesc as LDS
    got: list[bytes] = []
    _lib, st = library([(desc_lamp("A", LDS.RECT), 0)], KEY, ROOM, descs=got)
    assert (st[0].state, st[0].genies, st[0].accepted, st[0].refused_mask) == (L.LS_OK, 1, 1, 0)
    assert got == [LDS.pack(LDS.RECT)]


def test_a_bad_or_second_description_is_refused_alone():
    """a description that does not parse, of a type that is no genie, or of a type an earlier one has: its entry refused
    (the mask), the lamp partly in; the unit stays in"""
    import dataclasses

    from dnfw.waverider import lampdesc as LDS
    good = LDS.pack(LDS.RECT)
    from dnfw.inserts import design as D
    built = next((y for y in range(1, len(D.NAMES)) if y not in D.GENIE), len(D.NAMES))   # no genie (stage 4: past the last)
    for bad in (b"XDSC" + good[4:], good[:5] + bytes([built]) + good[6:]):     # its magic; a type built in
        got: list[bytes] = []
        _lib, st = library([(desc_lamp("A", bad), 0)], KEY, ROOM, descs=got)
        assert (st[0].state, st[0].accepted, st[0].refused_mask, got) == (L.LS_PART, 1, 1 << 1, []), bad[:8]
    second = dataclasses.replace(LDS.RECT, name="RCT2")
    got = []
    _lib, st = library([(desc_lamp("A", LDS.RECT), 0), (desc_lamp("B", second), 1)], KEY, ROOM, descs=got)
    assert [s.state for s in st] == [L.LS_OK, L.LS_PART] and got == [good]


def test_the_rect_lamp_carries_its_unit_and_description():
    """tools/dn2lamps.py pack-rect: RECT's description beside its unit, the test lamp's knob B labelled DRV2"""
    import importlib.util
    import pathlib

    from dnfw.waverider import lampdesc as LDS
    spec = importlib.util.spec_from_file_location("dn2lamps", pathlib.Path(__file__).resolve().parents[1] / "tools/dn2lamps.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for test_label, b in ((False, "DRIV"), (True, "DRV2")):
        f = m.pack_rect(test_label)
        got: list[bytes] = []
        _lib, st = library([(f, 0)], L.base_key(), ROOM, descs=got)
        assert st[0].state == L.LS_OK and len(got) == 1
        assert LDS.parse(got[0]).labels[1] == b and LDS.parse(got[0]).name == "RECT"


def test_op3_names_a_genie_only_under_its_descriptions_genie_word():
    """(the DN2 round of 2026-12-14, finding A) op 3 gives a unit its kind, type and name from the description with the
    same genie word: genie_entries pairs them; a unit under another word (genie 0, as dn2lamps packed them) reads kind 0,
    no name, and unpaired() names that description"""
    from dnfw.waverider import lampdesc as LDS
    rec = record(3, 0, [1, 2, 3])
    bad = L.Lamp(id="A", name="A", base_key=KEY, entries=(L.unit_entry(rec, genie=0), LDS.entry(LDS.RECT)))
    good = L.Lamp(id="A", name="A", base_key=KEY, entries=L.genie_entries(rec, LDS.entry(LDS.RECT)))
    assert L.unpaired(bad) == [LDS.RECT.genie()] and L.unpaired(good) == []
    with pytest.raises(ValueError):
        L.genie_entries(rec, L.unit_entry(rec, genie=1))
    for lp, want in ((bad, (0, 0, "")), (good, (1, 14, "RECT"))):
        _lib, st = library([(L.pack(lp), 0)], KEY, ROOM, descs=[])
        g = st[0].genie_list
        assert len(g) == 1 and (g[0].kind, g[0].type_byte(), g[0].name) == want
        _t, _f, recs = L.parse_genies_reply(L.genies_reply(g, 0, lambda _u: 0))
        assert (recs[0]["kind"], recs[0]["type"], recs[0]["name"]) == want


def test_the_round_lamps_name_every_genie():
    """tools/dn2lamps.py's lamps (the DN2 round's trxsd, fx2 = pack-wishes --genies RECT,FLNG, poolfill): every genie
    with its description's kind, type and name in op 3 (finding A: all read kind 0, type 0, no name)"""
    import importlib.util
    import pathlib

    spec = importlib.util.spec_from_file_location("dn2lamps", pathlib.Path(__file__).resolve().parents[1] / "tools/dn2lamps.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    want = {"trxsd": [(2, 58, "TRX-SD")], "fx2": [(1, 14, "RECT"), (1, 15, "FLNG")], "poolfill": [(1, 16, "FILT")]}
    files = {"trxsd": m.pack_trxsd(), "fx2": m.pack_genies(("RECT", "FLNG"), m.INS_NAME), "poolfill": m.pack_poolfill()}
    for name, f in files.items():
        _lib, st = library([(f, 0)], L.base_key(), ROOM, descs=[])
        assert [(g.kind, g.type_byte(), g.name) for g in st[0].genie_list] == want[name], name


def test_the_wishes_lamp_holds_the_seven_engines():
    """(2.0 stage 4) tools/dn2lamps.py pack-wishes: the lamp "wishes", each engine one genie of one unit under its presence
    description (class 2, its type, MACHINE SEL's name), all taken; within LAMP_FILE_MAX"""
    import importlib.util
    import pathlib

    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import syngenie as SG
    spec = importlib.util.spec_from_file_location("dn2lamps", pathlib.Path(__file__).resolve().parents[1] / "tools/dn2lamps.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for lid in SG.LAMPS:                        # (and the dn2mk2 lamp: upstream's FM+, three genies)
        f = m.pack_wishes((), lid)
        assert len(f) <= L.FILE_MAX and f[8:16].rstrip(b"\0") == lid.encode()
        _lib, st = library([(f, 0)], L.base_key(), ROOM, descs=[])
        got = [(g.kind, g.type_byte(), g.name) for g in st[0].genie_list]
        assert got == [(2, SG.ENGINES[n], LDS.syn_presence(SG.ENGINES[n]).name) for n in SG.LAMPS[lid]]


# -- (2.0 stage 3 item 4) every unit's relocations checked by the ColdFire (dnfw.waverider.reloc); (load on use) kept in the
# library, wr_ld moves the unit to its L2 place when a slot needs it ----------------------------------------------------

def jump48(sw: int) -> bytes:
    """a 48-bit absolute JUMP in memory order (each parcel little-endian): LD.jump_word's parcels swapped"""
    be = LD.jump_word(sw)
    return bytes(be[i ^ 1] for i in range(6))


def moving(place_off: int, tab_dm: int = 0x20100000) -> list[int]:
    """a unit at POOL_DM + PLACE_OFF: code = a JUMP to its own word 2 (sw link + 4), a NOP pad; one patch writing a JUMP to
    its first sw into the table at TAB_DM (its three address bytes: lane 2 of one word, lanes 0 and 1 of the next);
    relocations: the code's JUMP (offset 0) and the table's (at TAB_DM)"""
    sw = RL.VISA_SW + place_off // 2
    code = jump48(sw + 4) + bytes(10)
    cw = list(struct.unpack("<4I", code))
    j = jump48(sw)                                            # its bytes 2..5 land in two table words
    pats = [(tab_dm, 0xFF00FFFF, j[2] << 16), (tab_dm + 4, 0xFFFF0000, j[4] | j[5] << 8)]
    hdr = [LD.UNIT_MAGIC, 5, LD.POOL_DM + place_off, 4, len(pats), sum(cw) & 0xFFFFFFFF, 2, 0]
    return hdr + cw + [x for p in pats for x in p] + [0, tab_dm]


def kept(lib: bytes, k: int = 0) -> tuple[int, bytes]:
    """the K-th unit record of library LIB (format 3: zero words before each, its relocations kept) -> its byte offset in
    LIB and its bytes"""
    at, seen = 4 * LD.LIB_HDR, -1
    while True:
        if struct.unpack_from("<I", lib, at)[0] != LD.UNIT_MAGIC:
            at += 4
            continue
        n, p, _s, r, w7 = struct.unpack_from("<5I", lib, at + 12)
        size = 4 * (LD.UNIT_HDR + n + 3 * p + r + (w7 >> 8))   # (10.9) its areas after its relocations
        seen += 1
        if seen == k:
            return at, lib[at:at + size]
        at += size


def test_units_are_kept_whole_each_on_32_bytes_in_ddr():
    """(format 3, load on use) every record as its lamp has it, relocations included, its header on MDMA1's 32 B in DDR
    (zero words before it); the body's sum over those zeros too"""
    a = lamp("A", record(3, 0x8000, [1] * 3))                 # 11 words: B's record needs 5 zero words before it
    b, c = moving(0x4000), record(5 + 1, 0, [7])
    lib, st = library([(a, 0), (lamp("B", b), 0), (lamp("C", c), 0)], KEY, ROOM)
    assert [s.state for s in st] == [L.LS_OK] * 3
    offs = [kept(lib, k)[0] for k in range(3)]
    assert all((LIB_AT + o) % LD.PAD_ALIGN == 0 for o in offs) and offs[1] - offs[0] == 4 * (11 + 5)
    assert kept(lib, 1)[1] == struct.pack(f"<{len(b)}I", *b)
    words = struct.unpack(f"<{len(lib) // 4}I", lib)
    assert words[3] == len(words) - LD.LIB_HDR and words[4] == sum(words[LD.LIB_HDR:]) & 0xFFFFFFFF
    assert all(w == 0 for w in words[LD.LIB_HDR + 11:offs[1] // 4])


def test_the_room_counts_the_zero_words():
    a = lamp("A", record(3, 0, [1] * 3))                       # 44 bytes, then 20 bytes of zeros before the next
    b = record(4, 0, [2] * 3)
    _, st = library([(a, 0), (lamp("B", b), 0)], KEY, 44 + 20 + 4 * len(b) - 4)
    assert [s.state for s in st] == [L.LS_OK, L.LS_PART]
    _, st = library([(a, 0), (lamp("B", b), 0)], KEY, 44 + 20 + 4 * len(b))
    assert [s.state for s in st] == [L.LS_OK, L.LS_OK]


@pytest.mark.parametrize("why, edit", [
    ("version 1 (item 3's lamps: no relocations)", None),
    ("a relocation past the code", lambda r: r[:-2] + [14, r[-1]]),
    ("an odd code offset", lambda r: r[:-2] + [1, r[-1]]),
    ("one relocation twice", lambda r: r[:6] + [3] + r[7:-2] + [0, 0, r[-1]]),
    ("relocations not rising", lambda r: r[:-2] + [r[-1], r[-2]]),
    ("two relocations under 6 bytes apart", lambda r: r[:6] + [3] + r[7:-2] + [0, 4, r[-1]]),
    ("a table byte no patch writes", lambda r: r[:-1] + [r[-1] + 4]),
    ("an address outside the unit at its link place", lambda r: r[:8] + [r[8] ^ 0x10000] + r[9:]),
    ("more than RELOC_MAX", lambda r: r[:6] + [RL.RELOC_MAX + 1] + r[7:-2] + [0] * (RL.RELOC_MAX + 1)),
])
def test_a_hostile_relocation_refuses_its_unit(why, edit):
    good = moving(0x4000)
    if edit is None:
        f = L.pack(L.Lamp(id="A", name="A", base_key=KEY, entries=(
            L.Entry(L.KIND_UNIT, 0, struct.pack(f"<{len(good)}I", *good), 1), L.unit_entry(record(4, 0, [9]), 1))))
    else:
        bad = edit(list(good))
        bad[5] = sum(bad[8:12]) & 0xFFFFFFFF                    # the code sum fixed up: only the relocation is wrong
        f = lamp("A", bad, record(4, 0, [9]))
    _lib, st = library([(f, 0)], KEY, ROOM)
    assert (st[0].state, st[0].refused_mask, st[0].accepted) == (L.LS_PART, 1, 1), why


def test_every_unit_enters_exactly_its_own_steps():
    """(2.0 stage 4, the wishes and dn2mk2 lamps) unit_steps(k) is exactly the steps unit k has an entry for (its unit_entries),
    one patched table entry each (site_dms), in that order: an engine enters render, trig and init (the Monomachine-style
    host stays the base's), so a check that walks every unit's steps (scripts/reloc_proof.py) walks these, never STEPS"""
    from dnfw.waverider import syngenie as SG
    for k, name in enumerate(LD.all_units()):
        steps = LD.unit_steps(k)
        assert set(LD.unit_entries(k)) == set(steps) and len(LD.site_dms(k)) == len(steps), name
        if name in SG.UNITS:
            assert "host" not in steps and steps, (name, steps)


def test_every_unit_moves_by_its_relocations_alone():
    """(item 4, the build's own units: needs the MD ROM) placed at its link place a unit is its library record; placed
    elsewhere only its relocations' bytes change, its code's by the move, and its patches JUMP to its moved entries
    (scripts/reloc_proof.py proves the list complete against selas)"""
    for k in range(len(LD.all_units())):
        lw = LD.lamp_record(k)
        lamp_bytes = struct.pack(f"<{len(lw)}I", *lw)
        rec = LD.unit_record(k)
        assert RL.place_record(lamp_bytes, LD.unit_place(k), LD.UNIT_HDR) == struct.pack(f"<{len(rec)}I", *rec)
        move = 5 * RL.PLACE_ALIGN
        moved = RL.place_record(lamp_bytes, LD.unit_place(k) + move, LD.UNIT_HDR)
        n = rec[3]
        code0, code1 = lamp_bytes[32:32 + 4 * n], moved[32:32 + 4 * n]
        offs = [x for x in LD.relocs(k) if x < 4 * n]
        touched = {o + f for o in offs for f in RL.FIELD}
        assert all(code0[i] == code1[i] for i in range(4 * n) if i not in touched)
        assert all(RL.field_get(code1, o) == RL.field_get(code0, o) + move // 2 for o in offs)
        ents = LD.unit_entries(k)
        steps = LD.unit_steps(k)                              # (2.0 stage 4: an engine patches only its own steps)
        mem = {}
        for j in range(rec[4]):
            a, m, v = struct.unpack_from("<3I", moved, 4 * (LD.UNIT_HDR + n) + 12 * j)
            mem.update({a + i: v >> 8 * i & 0xFF for i in range(4) if not (m >> 8 * i) & 0xFF})
        assert [mem[x + 4] | mem[x + 5] << 8 | mem[x + 2] << 16 for x in LD.site_dms(k)] == [
            ents[s] + move // 2 for s in steps]


# -- LAMPS STATUS op 3 (lamps.c, lampgen.c; plugins.md 3.4): each genie's record, its why -------------------------------

def test_each_genie_is_recorded_with_its_why_and_unit():
    a = lamp("A", record(3, 0x000, [1, 1]), record(7, 0x400, [2]))
    b = lamp("B", record(3, 0x800, [3]), [LD.UNIT_MAGIC ^ 1, 9, LD.POOL_DM, 1, 0, 1, 0, 0, 1], record(8, 0x400, [4]))
    _, st = library([(a, 0), (b, 0)], KEY, ROOM)
    got = [[(g.entry, g.state, g.why, g.unit) for g in s.genie_list] for s in st]
    assert got == [[(0, L.GS_IN, 0, 0), (1, L.GS_IN, 0, 1)],
                   [(0, L.GS_OUT, L.W_DUP, L.POOL_NONE), (1, L.GS_OUT, L.W_RECORD, L.POOL_NONE), (2, L.GS_IN, 0, 2)]]
    p = L.genies_reply(st[1].genie_list, 0, lambda k: 2)
    total, first, recs = L.parse_genies_reply(p)
    assert (total, first, [r["pool"] for r in recs], [r["kind"] for r in recs]) == (3, 0, [0xFF, 0xFF, 2], [0, 0, 0])


def test_no_room_is_its_own_why_and_records_stop_at_gen_max():
    big = record(3, 0, list(range(1, 101)))
    _, st = library([(lamp("A", big), 0)], KEY, 4 * len(big) - 4)
    assert [(g.state, g.why) for g in st[0].genie_list] == [(L.GS_OUT, L.W_ROOM)]
    many = [lamp(f"L{k}", *[record(100 * k + j, 0, [1]) for j in range(5)]) for k in range(L.GEN_MAX // 5 + 2)]
    _, st = library([(f, 0) for f in many], KEY, 1 << 20)
    assert sum(len(s.genie_list) for s in st) == L.GEN_MAX and len(st[-1].genie_list) == 0


def test_a_genie_without_room_is_in_no_list():
    """(2026-12-19) a description is taken only when every unit of its genie is in: before, a machine whose unit had no room
    stayed in MACHINE SEL and played nothing. A genie's second unit (its part in the genie word's high bits) counts too, and
    it may follow the description in the file. The description has the unit's why; op 3 still names the genie"""
    from dnfw.waverider import lampdesc as LDS
    rec = record(3, 0, [1, 2, 3])
    d = LDS.entry(LDS.RECT)
    one = L.pack(L.Lamp(id="A", name="A", base_key=KEY, entries=L.genie_entries(rec, d)))
    part = L.unit_entry(record(4, 0x100, list(range(1, 201))), genie=d.genie | 0x1000)
    two = L.pack(L.Lamp(id="B", name="B", base_key=KEY, entries=(*L.genie_entries(rec, d), part)))
    for f, room, outs in ((one, 4 * len(rec) - 4, [L.GS_OUT]), (two, 4 * len(rec) + 64, [L.GS_NODESC, L.GS_OUT])):
        got: list[bytes] = []
        _lib, st = library([(f, 0)], KEY, room, descs=got)
        gs = st[0].genie_list
        assert got == [] and st[0].state == L.LS_PART and st[0].refused_mask >> 1 & 1
        assert [(g.state, g.why, g.name) for g in gs] == [(s, L.W_ROOM, "RECT") for s in outs]
        _lib, st = library([(f, 0)], KEY, ROOM, descs=got)
        assert st[0].state == L.LS_OK and len(got) == 1


def test_the_stores_room_is_its_own_ddr_store():
    """(2026-12-20, plugins.md 3.7) the library has its own 2 MB store below bank B's page, whatever the tables' length;
    the recordings' area ends there"""
    from dnfw.sampler import machines as SM
    for tables in (0, 92_640, 300_000):
        assert L.room(tables) == SM.LIB_STORE - 4 * LD.LIB_HDR == (2 << 20) - 20
    assert SM.LIB_AREA + SM.LIB_STORE == SM.BANK_AREA and SM.REC_OFFSET + SM.REC_BYTES == SM.LIB_AREA
    assert LD.lib_ddr() == SM.POOL_DDR + SM.LIB_AREA and LD.lib_ddr() % LD.PAD_ALIGN == 0
