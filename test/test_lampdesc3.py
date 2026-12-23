"""(plugins.md 10.9 #6) class 3 descriptions: a machine genie with a record map (dnfw.waverider.lampdesc MachineDesc3), as
csrc/sampler/lamps.c takes them (dnfw.waverider.lamp _desc_why, its reference) and lampgen.c names them for LAMPS STATUS
op 3 (lg_desc, compiled for the host)."""

from __future__ import annotations

import ctypes
import pathlib
import shutil
import struct
import subprocess

import pytest

from dnfw.waverider import lamp as L
from dnfw.waverider import lampdesc as D

ROOT = pathlib.Path(__file__).resolve().parent.parent

FASCIA = (("TYPA", 0, 239), ("TYPB", 0, 243), ("HARD", 64, 241), ("DUST", 0, 227), ("TZFM", 0, 228), ("BEND", 64, 229),
          ("MIX", 64, 230), ("DEC", 64, 253), ("BODA", 0, 240), ("BODB", 0, 244), ("TUNE", 64, 245), ("GEOM", 64, 261),
          ("MATL", 64, 231), ("POS", 64, 232), ("COUP", 64, 233), ("DAMP", 64, 254), ("MRPH", 64, 252),
          ("FORM", 64, 255), ("SHFT", 64, 258), ("RING", 0, 234), ("SIDE", 0, 210), ("FOLD", 0, 209), ("LPG", 64, 256),
          ("CHAR", 0, 260), ("ATK", 0, 235), ("CLIK", 0, 257), ("CTYP", 0, 250), ("XMOD", 0, 246), ("FDBK", 0, 236),
          ("BUZZ", 0, 262), ("WATR", 0, 208), ("VARY", 64, 237))      # RIFT's FASCIA, its 32 records (the RIFT agent)


def desc(n: int = 32, type: int = 58, **kw) -> D.MachineDesc3:
    """FASCIA's first N knobs; on a wide machine's type each on the wide record of its slot (lampdesc.knobs_on_wide)"""
    knobs = tuple(D.Knob3(*k) for k in FASCIA[:n])
    return D.MachineDesc3(type=type, name=kw.get("name", "FASCIA"), short=kw.get("short", "FSC"),
                          knobs=D.knobs_on_wide(knobs) if type == D.WIDE_FIRST else knobs, icon=(1, 2, 62, 65, 127))


def wide40(n: int = 40) -> D.MachineDesc3:
    """(2026-12-20, docs/design/dsp-load/wide-40.md) a wide machine with a knob on each of its 40 records, slot order"""
    knobs = tuple(D.Knob3(f"S{s}", 64, D.WIDE_RECORD_MAP[s][1]) for s in range(25, 25 + n))
    return D.MachineDesc3(D.WIDE_FIRST, "WIDE40", "W40", knobs, (1, 2, 62, 65, 127))


TYPA = ("SAW", "SQR", "TRI", "SIN", "NOIS", "CLANG")                # (sample choice names, 7 characters at most)
STOP = ("FLUTE", "REEDY", "STRING", "DIAPASN", "MIXTURE")


def chosen(n: int = 32) -> D.MachineDesc3:
    """FASCIA with a top on knob 2 and choice names on knobs 0 and 3"""
    ks = [D.Knob3(*k) for k in FASCIA[:n]]
    ks[0] = D.Knob3("TYPA", 0, 239, 120, TYPA)
    if n > 3:
        ks[2] = D.Knob3("HARD", 64, 241, 100)
        ks[3] = D.Knob3("STOP", 0, 227, 0, STOP)
    return D.MachineDesc3(58, "FASCIA", "FSC", tuple(ks), (1, 2, 62, 65, 127))


def test_it_packs_to_24_plus_10_bytes_a_knob_and_parses_back():
    for n in (1, 8, 9, 16, 24, 32):
        d = desc(n)
        b = D.pack_machine3(d)
        assert len(b) == D.HDR3 + D.KNOB3 * n
        assert b[:8] == D.MAGIC.to_bytes(4, "little") + bytes([3, 58, (n + 7) // 8, n])
        assert b[8:15] == b"FASCIA\0" and b[15:19] == b"FSC\0" and b[19:24] == bytes((1, 2, 62, 65, 127))
        assert b[24:34] == b"TYPA\0" + bytes([0]) + (239).to_bytes(2, "little") + bytes([0, 0])
        assert D.parse_machine3(b) == d and d.pages == (n + 7) // 8


def test_tops_and_choice_names_follow_the_knobs_in_knob_order():
    d = chosen()
    b = D.pack_machine3(d)
    assert len(b) == D.HDR3 + D.KNOB3 * 32 + D.CNAME3 * (len(TYPA) + len(STOP))
    assert b[24 + 8:24 + 10] == bytes([120, len(TYPA)]) and b[44 + 8:44 + 10] == bytes([100, 0])
    names = b[D.HDR3 + D.KNOB3 * 32:]
    assert names[:8] == b"SAW\0\0\0\0\0" and names[8 * len(TYPA):8 * len(TYPA) + 8] == b"FLUTE\0\0\0"
    assert names[-8:] == b"MIXTURE\0"
    assert D.parse_machine3(b) == d
    assert D.parse_machine3(D.pack_machine3(chosen(1))) == chosen(1)


def test_a_choice_name_is_k_times_c_shifted_by_7():
    kn = chosen().knobs[0]                                            # 6 names
    assert [kn.name_of(k) for k in (0, 21, 22, 64, 106, 107, 127)] == ["SAW", "SAW", "SQR", "SIN", "NOIS", "CLANG", "CLANG"]
    assert [kn.name_of(k) for k in range(128)].count("SAW") == 22     # (k * 6) >> 7 == 0 for k 0..21


def test_the_largest_description_is_936_bytes():
    ks = [D.Knob3(k.label, k.default, k.record, 0, tuple(f"N{j}{i}" for i in range(2 if j < 32 else 0)))
          for j, k in enumerate(wide40().knobs)]
    d = D.MachineDesc3(D.WIDE_FIRST, "WIDE40", "W40", tuple(ks))
    assert len(D.pack_machine3(d)) == D.BYTES3_MAX == 936


def test_forty_knobs_on_five_pages():
    for n in (33, 39, 40):
        d = wide40(n)
        b = D.pack_machine3(d)
        assert b[6:8] == bytes([5, n]) and d.pages == 5 and len(b) == D.HDR3 + D.KNOB3 * n
        assert D.parse_machine3(b) == d
    with pytest.raises(ValueError):
        D.MachineDesc3(D.WIDE_FIRST, "W", "W", wide40().knobs + (D.Knob3("X", 0, 239),))


def test_a_wide_machine_names_its_own_forty_records():
    assert D.WIDE_RECORDS == frozenset((238, 241, 245, *range(252, 259), *range(260, 263), *range(208, 212), *range(227, 238),
                                        206, 207, 212, 214, 216, 223, 264, 265, 270, 271, 272, 295))
    assert sorted(D.WIDE_RECORD_SLOT.values()) == list(range(25, 65))
    for rec in (239, 240, 242, 243, 244, 246, 247, 248, 249, 250, 251, 259):   # WaveTone's records of a narrow range
        with pytest.raises(ValueError):
            D.MachineDesc3(D.WIDE_FIRST, "W", "W", (D.Knob3("A", 0, rec),))
        assert D.RECORD_SLOT[D.wide_record(rec)] == D.RECORD_SLOT[rec]
    with pytest.raises(ValueError):                                   # and a RIFT type keeps WaveTone's and FM Tone's
        D.MachineDesc3(58, "W", "W", (D.Knob3("A", 0, 295),))
    assert [k.record for k in D.knobs_on_wide(desc(8).knobs)] == [264, 207, 241, 227, 228, 229, 230, 253]


@pytest.mark.parametrize("bad", [
    dict(knobs=()), dict(knobs=tuple(D.Knob3(*k) for k in FASCIA) + tuple(D.Knob3(f"X{j}", 0, r) for j, r in
                                                                          enumerate((238, 242, 247, 248, 249, 251, 259, 211, 238)))),
    dict(knobs=(D.Knob3("TOOLONG", 0, 239),)), dict(knobs=(D.Knob3("", 0, 239),)), dict(knobs=(D.Knob3("A", 128, 239),)),
    dict(knobs=(D.Knob3("A", 0, 207),)), dict(knobs=(D.Knob3("A", 0, 212),)), dict(knobs=(D.Knob3("A", 0, 263),)),
    dict(knobs=(D.Knob3("A", 0, 239), D.Knob3("B", 0, 239))), dict(name="SEVENCH"), dict(short="FOUR"),
    dict(knobs=(D.Knob3("A", 0, 239, 128),)), dict(knobs=(D.Knob3("A", 0, 239, 0, ("ONE",)),)),
    dict(knobs=(D.Knob3("A", 0, 239, 0, tuple(f"C{j}" for j in range(33))),)),
    dict(knobs=(D.Knob3("A", 0, 239, 0, ("EIGHTCH8", "B")),)), dict(knobs=(D.Knob3("A", 0, 239, 0, ("", "B")),)),
    dict(knobs=tuple(D.Knob3(lab, 0, rec, 0, tuple(f"C{j}" for j in range(3))) for lab, _d, rec in FASCIA[:22])),
])
def test_what_lamps_c_refuses_does_not_build(bad):
    kw = dict(type=58, name="FASCIA", short="FSC", knobs=(D.Knob3("A", 0, 239),))
    with pytest.raises(ValueError):
        D.MachineDesc3(**{**kw, **bad})


def test_the_records_are_wavetones_and_fm_tones():
    assert D.MACHINE_RECORDS == frozenset((*range(208, 212), *range(227, 263)))
    assert {r for _l, _d, r in FASCIA} <= D.MACHINE_RECORDS


def _bytes_with(b: bytes, at: int, v: int) -> bytes:
    return b[:at] + bytes([v]) + b[at + 1:]


def test_lamps_c_takes_one_and_refuses_the_malformed():
    good = D.pack_machine3(desc())
    assert L._desc_why(good, []) == 0
    assert L._desc_why(good[:-10], []) == L.W_DESC                    # its size not 24 + 10 n
    assert L._desc_why(_bytes_with(good, 6, 3), []) == L.W_DESC        # pages not ceil(n / 8)
    assert L._desc_why(_bytes_with(good, 7, 41), []) == L.W_DESC       # knobs past 40
    assert L._desc_why(_bytes_with(good, 5, 59), []) == L.W_DESC       # a type no genie is kept for
    assert L._desc_why(good[:24 + 6] + (300).to_bytes(2, "little") + good[32:], []) == L.W_DESC   # a record no track has
    assert L._desc_why(good + bytes(8), []) == L.W_DESC                # longer than its knobs
    names = D.pack_machine3(chosen())
    assert L._desc_why(names, []) == 0
    assert L._desc_why(names[:-8], []) == L.W_DESC                    # a choice name short
    assert L._desc_why(names[:-1] + b"X", []) == L.W_DESC             # a name without its zero
    assert L._desc_why(_bytes_with(names, 24 + 9, 1), []) == L.W_DESC  # one choice (a plain knob, then)
    assert L._desc_why(_bytes_with(names, 24 + 8, 128), []) == L.W_DESC   # a top past 127


def test_a_machine_type_has_one_description_class_2_or_3():
    two = D.pack_machine(D.TRXSD)                                     # TRX-SD on 58
    three = D.pack_machine3(desc())
    descs: list[bytes] = []
    assert L._desc_why(two, descs) == 0 and L._desc_why(three, descs) == L.W_DESC_DUP
    descs = []
    assert L._desc_why(three, descs) == 0 and L._desc_why(two, descs) == L.W_DESC_DUP
    assert L._desc_why(three, descs) == L.W_DESC_DUP


def test_a_library_takes_desc3_max_of_class_3_at_most():
    descs = [bytes([0x57, 0x44, 0x53, 0x43, 3, 100 + k]) for k in range(L.DESC3_MAX)]
    assert L._desc_why(D.pack_machine3(desc()), descs) == L.W_DESC


def test_the_class_3_pool_is_bounded():
    b = D.pack_machine3(desc())                                       # 344 bytes
    full = [bytes([0x57, 0x44, 0x53, 0x43, 3, 100]) + bytes(L.DESC3_POOL - len(b) - 6)]
    assert L._desc_why(b, list(full)) == 0
    assert L._desc_why(b, [full[0] + b"\0"]) == L.W_DESC

def test_the_cpage_record_masks_match_the_list():
    lo = sum(1 << (r - 208) for r in D.MACHINE_RECORDS if r < 240)
    hi = sum(1 << (r - 240) for r in D.MACHINE_RECORDS if r >= 240)
    assert lo == 0xFFF8000F and hi == (1 << 23) - 1
    assert D.BYTES3_MAX == L.DESC3_BYTES == 936
    from dnfw.waverider import cpage
    defs = cpage.page_defines()
    for k in range(3):
        want = sum(1 << (r - 206 - 32 * k) for r in D.WIDE_RECORDS if 206 + 32 * k <= r < 238 + 32 * k)
        assert int(str(defs[f"MACH_WREC{k}"]).rstrip("u"), 16) == want
    assert str(defs["MACH_DESC3_KNOBS"]) == "40u"


@pytest.fixture(scope="module")
def lampgen(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    out = tmp_path_factory.mktemp("lampgen3") / "liblampgen.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        str(ROOT / "csrc" / "sampler" / "lampgen.c"), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    lib = ctypes.CDLL(str(out))
    lib.lg_note.argtypes = [ctypes.c_char_p] + [ctypes.c_uint32] * 6
    lib.lg_desc.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
    return lib


def test_lamps_status_names_a_class_3_genie(lampgen):
    d = desc()
    rec = ctypes.create_string_buffer(L.GEN_BYTES)
    lampgen.lg_note(rec, 0, 0, d.genie(), L.GS_IN, 0, 0)
    b = D.pack_machine3(d)
    lampgen.lg_desc(rec, b, 0)
    assert rec.raw[2] == 3 and rec.raw[5] == 58 and rec.raw[12:18] == b"FASCIA"
    assert L._desc_name(b) == "FASCIA"


@pytest.fixture(scope="module")
def lamps_c(tmp_path_factory):
    """csrc/sampler/lamps.c's description intake (test/lamps3_host.c), built with the build's own constants, but with
    every type 32..62 kept for machine genies (MACH_GENIE_HI; the tests set FIXED_LAMP_TYPES the same), so that the count and
    pool limits can be reached"""
    from dnfw.waverider import cpage
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    out = tmp_path_factory.mktemp("lamps3") / "liblamps3.so"
    defs = [f"-D{k}={v}" for k, v in {**cpage.page_defines(), "MACH_GENIE_HI": ALL_KEPT_HI}.items()]
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", *defs,
                        str(ROOT / "test" / "lamps3_host.c"), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[-4000:])
    lib = ctypes.CDLL(str(out))
    lib.host_take.argtypes = [ctypes.c_char_p, ctypes.c_uint32]
    lib.host_why.restype = ctypes.c_uint32
    lib.host_d3.restype = ctypes.c_void_p
    lib.host_slot.restype = ctypes.c_uint32
    return lib


ALL_KEPT_HI = "0x7fffffffu"                 # types 32..62


@pytest.fixture
def all_kept(monkeypatch):
    from dnfw.engines import machines as M
    monkeypatch.setattr(M, "FIXED_LAMP_TYPES", frozenset(range(32, 63)))


def _c_takes(lib, seq: list[bytes]) -> list[int]:
    lib.host_reset()
    return [lib.host_take(b, len(b)) for b in seq]


def _py_takes(seq: list[bytes]) -> list[int]:
    descs: list[bytes] = []
    wide = L.Wide()
    return [L._desc_why(b, descs, wide) for b in seq]


def test_lamps_c_agrees_with_desc_why(lamps_c, all_kept):
    good, names = D.pack_machine3(desc()), D.pack_machine3(chosen())
    assert lamps_c.host_why(0) == L.W_DESC and lamps_c.host_why(1) == L.W_DESC_DUP
    cases = [[good], [names], [names[:-8]], [names[:-1] + b"X"], [_bytes_with(names, 24 + 9, 1)],
             [_bytes_with(names, 24 + 8, 128)], [_bytes_with(names, 24 + 9, 33)], [good[:-10]], [good + bytes(8)],
             [_bytes_with(good, 6, 3)], [_bytes_with(good, 5, 63)], [good[:30] + (300).to_bytes(2, "little") + good[32:]],
             [D.pack_machine(D.TRXSD), names], [names, D.pack_machine(D.TRXSD)], [names, names]]
    many = [D.pack_machine3(D.MachineDesc3(t, "M", "M", chosen().knobs)) for t in range(32, 63)]
    cases.append([b for b in many if L._desc_why(b, []) == 0][:L.DESC3_MAX + 1])
    big = tuple(D.Knob3(lab, dflt, rec, 0, tuple(f"N{k}{j}" for j in range(2))) for k, (lab, dflt, rec) in enumerate(FASCIA))
    bigs = [D.pack_machine3(D.MachineDesc3(t, "B", "B", big)) for t in range(32, 63)]
    bigs = [b for b in bigs if L._desc_why(b, []) == 0][:30]          # 856 B each: the pool holds 28
    assert len(bigs) == 30 and _py_takes(bigs) == [0] * 28 + [L.W_DESC] * 2
    cases.append(bigs)
    for seq in cases:
        assert _c_takes(lamps_c, seq) == _py_takes(seq), seq[0][:8]


def test_lamps_c_hands_out_each_description_whole(lamps_c, all_kept):
    names = D.pack_machine3(chosen())
    plain = D.pack_machine3(desc(type=57)) if L._desc_why(D.pack_machine3(desc(type=57)), []) == 0 else None
    seq = [names] + ([plain] if plain else [])
    assert _c_takes(lamps_c, seq) == [0] * len(seq)
    got = ctypes.string_at(lamps_c.host_d3(58), len(names))
    assert got == names and D.parse_machine3(got) == chosen()
    if plain:
        assert ctypes.string_at(lamps_c.host_d3(57), len(plain)) == plain
    assert lamps_c.host_d3(40) is None


def test_every_rift_description_through_lamps_c(lamps_c):
    """(claude/lamp-rift) RIFT's ten class 3 descriptions (dnfw.rift.desc machine3) through lamps.c's intake: each alone is
    taken and handed out whole, as lamp.py takes it; all ten in one library: lamps.c and lamp.py agree on each"""
    from dnfw.rift import desc as RD
    packed = [D.pack_machine3(RD.machine3(d)) for d in RD.all_descs()]
    for d, b in zip(RD.all_descs(), packed):
        assert _c_takes(lamps_c, [b]) == _py_takes([b]) == [0], d.engine
        assert ctypes.string_at(lamps_c.host_d3(d.type), len(b)) == b, d.engine
        assert D.parse_machine3(b) == RD.machine3(d), d.engine
    assert _c_takes(lamps_c, packed) == _py_takes(packed)


def wide(owner: int, machine: int, n: int = 8) -> bytes:
    return D.pack_wide(desc(n, type=D.WIDE_FIRST), owner, machine)


def test_a_wide_description_is_class_4_with_its_number_last():
    b = wide(0x2005, 300)
    assert b[4] == D.CLASS_WIDE == 4 and struct.unpack("<I", b[-4:])[0] == 0x80000000 | 0x2005 << 9 | 300
    assert D.parse_wide(b) == (desc(8, type=D.WIDE_FIRST), D.wide_word(0x2005, 300))
    for owner, machine in ((-1, 0), (0x3F80, 0), (0x2000, 512)):
        with pytest.raises(ValueError):
            D.wide_word(owner, machine)


def test_wide_descriptions_through_lamps_c(lamps_c):
    """(2026-12-18) lamps.c and lamp.py agree on class 4: each gets the next runtime slot and is handed out on it as a class
    3 description of that type; the same machine twice, a firmware's number, a 33rd, a cut one refused"""
    good = [wide(0x3F7F, 1), wide(0x2005, 300), wide(0x2005, 0)]
    assert _c_takes(lamps_c, good) == _py_takes(good) == [0, 0, 0]
    for k, (b, word) in enumerate(zip(good, ((0x3F7F, 1), (0x2005, 300), (0x2005, 0)))):
        assert lamps_c.host_slot(D.wide_word(*word)) == 64 + k
        got = bytearray(ctypes.string_at(lamps_c.host_d3(64 + k), len(b) - 4))
        assert got[4] in (3, 4) and got[5] == 64 + k and got[6:] == b[6:-4]
    assert lamps_c.host_d3(67) is None and lamps_c.host_slot(D.wide_word(0x2005, 1)) == 0
    firmware = bytearray(good[0])
    firmware[-4:] = struct.pack("<I", 0x80000000 | 7 << 9 | 2)
    no_bit = bytearray(good[0])
    no_bit[-1] &= 0x7F
    for seq in ([good[0], good[0]], [bytes(firmware)], [bytes(no_bit)], [good[0][:-4]], [good[0][:-1]], [good[0] + bytes(4)],
                [_bytes_with(good[0], 5, 65)], [wide(0x2100, m) for m in range(34)]):
        c, py = _c_takes(lamps_c, seq), _py_takes(seq)
        assert c == py and c[-1] != 0, (c, py)
    assert _c_takes(lamps_c, [wide(0x2100, m) for m in range(33)])[-2:] == [0, L.W_WIDE]


def test_a_forty_knob_wide_machine_through_lamps_c(lamps_c):
    """(2026-12-20) 40 knobs on 5 pages, one a wide record: lamps.c and lamp.py take it and hand it out whole; a wide
    description naming a WaveTone record of a narrow range is refused by both"""
    b = D.pack_wide(wide40(), 0x3F7F, 7)
    assert len(b) == D.HDR3 + D.KNOB3 * 40 + 4
    assert _c_takes(lamps_c, [b]) == _py_takes([b]) == [0]
    got = bytearray(ctypes.string_at(lamps_c.host_d3(64), len(b) - 4))
    assert got[5] == 64 and got[6:] == b[6:-4]
    bad = bytearray(b)
    bad[24 + 10 * 2 + 6:24 + 10 * 2 + 8] = (247).to_bytes(2, "little")      # slot 27: TBL1 (0..1), not FM Drum's 265
    c, py = _c_takes(lamps_c, [bytes(bad)]), _py_takes([bytes(bad)])
    assert c == py == [L.W_DESC]


def test_terrains_description_through_lamps_c(lamps_c):
    """(2026-12-20) TERRAIN's lampised description (40 knobs, 5 pages, BANK / WAVX / WAVY lists): lamps.c and lamp.py
    take it and hand it out whole"""
    from dnfw.lampise import dkmodule as DK
    from dnfw.lampise import pack as P
    b = D.pack_wide(P.desc3(DK.read(DK.vendored("em/terreno"))), P.TEST_OWNER, P.TERRAIN_FIRST)
    assert _c_takes(lamps_c, [b]) == _py_takes([b]) == [0]
    got = bytearray(ctypes.string_at(lamps_c.host_d3(64), len(b) - 4))
    assert got[5] == 64 and got[6:] == b[6:-4]
