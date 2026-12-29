"""ABI 1.0 lamps (docs/design/dsp-load/plugins.md 12): an ABI lamp's records, lamp.py's intake of them, and csrc/sampler/lamps.c's
abi_resolve against dnfw.waverider.abirec.resolve (test/lamps3_host.c, built with the build's own constants)."""
from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.waverider import abirec as A, imports as IM, lamp as L, loader as LD, sites as ST  # noqa: E402

KEY = 0x12345678


@pytest.fixture(scope="module")
def tables():
    return A.build_tables()


@pytest.fixture(scope="module")
def records(tables):
    """every unit: (name, its lamp record as linked here, its ABI record, its import words)"""
    out = []
    for k, name in enumerate(LD.all_units()):
        rec = LD.lamp_record(k)
        ar, ws = A.abi_record(rec, LD.span_name(name), tables[2], tables[0])
        out.append((name, rec, ar, ws))
    return out


def test_an_abi_record_holds_no_base_address(records, tables):
    """no field of an ABI record that names the base holds a base address: each holds its link value, each site its link"""
    table = tables[0]
    for name, _rec, ar, ws in records:
        n = ar[3]
        code = struct.pack(f"<{n}I", *ar[8:8 + n])
        for w in ws:
            i, at = (w >> IM.IDX_SHIFT) & IM.IDX_MAX, w & IM.OFF_MASK
            v = A._get(code, at, IM.is_block(i))
            assert v != table[i] and (v == IM.CODE_LINK + i if not IM.is_block(i)
                                      else 0 <= v - IM.link(i) < IM.block(i).extent), name
        pats = [ar[8 + n + 3 * j] for j in range(ar[4])]
        assert all(ST.in_window(a) for a in pats), (name, [hex(a) for a in pats])


def test_resolved_at_this_build_is_the_lamp_record(records, tables):
    for name, rec, ar, ws in records:
        back = A.resolve(ar, ws, *tables)
        assert back is not None, name
        n = rec[3]
        assert back[8:8 + n] == rec[8:8 + n] and back[5] == rec[5], name


def _lamp(name, ar, ws, genie, abi=None):
    abi = L.abi() if abi is None else abi
    return L.pack(L.Lamp(id=name[:8], name=name, base_key=0, abi=abi, entries=(L.raw_abi_entry(ar, ws, genie),)))


def _state(f, tables, base_abi=None):
    _lib, st = L.library([(f, 0)], KEY, 0x200000, lib_at=0x81000000, base_abi=base_abi, tables=tables)
    return st[0].state, [g.why for g in st[0].genie_list]


def test_only_the_bases_own_lamp_abi_loads(records, tables):
    """(2.1, the User 2026-12-25: "refuse. wrong abi.") an ABI lamp loads only on a base of exactly its lamp ABI; an older
    minor, a later one, another major: skipped quietly (LS_OTHER, "for another Wishes version"), nothing of it in"""
    name, rec, ar, ws = records[0]
    f10 = _lamp(name, ar, ws, rec[1], (1, 0))
    assert _state(f10, tables, (1, 0)) == (L.LS_OK, [0])
    assert _state(f10, tables, (1, 3)) == (L.LS_OTHER, [])                # an older minor: another Wishes version's
    assert _state(_lamp(name, ar, ws, rec[1], (1, 4)), tables, (1, 3)) == (L.LS_OTHER, [])
    assert _state(_lamp(name, ar, ws, rec[1], (2, 0)), tables, (1, 3)) == (L.LS_OTHER, [])
    assert _state(f10, tables, (2, 0)) == (L.LS_OTHER, [])
    assert _state(f10, tables, (0, 24)) == (L.LS_OTHER, [])
    assert L.LS_OTHER in L.QUIET_STATES and L.STATE_TEXT[L.LS_OTHER] == "for another Wishes version"


def test_two_abis_of_one_id_side_by_side(records, tables):
    """2.0.0's 1.0 lamp and 2.1's 1.1 lamp of the same id on one +Drive: on a 1.1 base the 1.1 one is in and the 1.0 one
    skipped, whichever comes first in LAMP ORDER (the skipped one is never in, so LS_DUP does not count it); on a 1.0 base
    the other way round. The library is the one the fitting lamp makes alone"""
    name, rec, ar, ws = records[0]
    old, new = _lamp("SAMEID", ar, ws, rec[1], (1, 0)), _lamp("SAMEID", ar, ws, rec[1], (1, 1))
    for base, fit in (((1, 1), new), ((1, 0), old)):
        alone = L.library([(fit, 0)], KEY, 0x200000, lib_at=0x81000000, base_abi=base, tables=tables)[0]
        for files in ([(old, 0), (new, 1)], [(old, 1), (new, 0)]):
            lib, st = L.library(files, KEY, 0x200000, lib_at=0x81000000, base_abi=base, tables=tables)
            want = [L.LS_OK if f is fit else L.LS_OTHER for f, _o in files]
            assert [s.state for s in st] == want and lib == alone, (base, [o for _f, o in files])


def test_an_abi_lamps_version_is_its_abi_and_a_build():
    """(2.1, the User: "1.1.0 (the zero is the build suffix ...)") +16 major u16, +18 minor u8, +19 build u8; two numbers
    pack as the old u16, u16 (every lamp before 2.1: 0.1)"""
    f = L.pack(L.Lamp(id="V", name="V", base_key=0, abi=(1, 1), version=(1, 1, 3),
                      entries=(L.Entry(L.KIND_UNIT, 0, bytes(4)),)))
    assert f[16:20] == bytes([1, 0, 1, 3]) and L.version_of(f) == (1, 1, 3) and L.version_text(f) == "1.1.3"
    assert L.version_bytes((0, 1)) == struct.pack("<HH", 0, 1) and L.version_bytes((1, 1)) == L.version_bytes((1, 1, 0))
    for bad in ((1, 256, 0), (1, 1, 256), (1,), (1, 1, 1, 1)):
        with pytest.raises(ValueError):
            L.version_bytes(bad)


def test_hostile_imports_and_sites_are_refused(tables):
    import emu_lamps_abi as E
    for nm, f, want in E._hostile(L, A, IM, LD, L.abi()):
        st, whys = _state(f, tables)
        assert st == want, nm
        if nm in ("IMPPAST", "IMPKIND", "IMPOTHER", "SITEPAST"):
            assert whys == [L.W_IMPORT], nm


def test_a_keyed_lamp_is_held_to_its_key(records, tables):
    name, rec, _ar, _ws = records[0]
    f = L.pack(L.Lamp(id="K", name="K", base_key=KEY, entries=(L.unit_entry(rec, rec[1]),)))
    assert _state(f, tables)[0] == L.LS_OK
    assert L.library([(f, 0)], KEY ^ 1, 0x200000, lib_at=0x81000000, tables=tables)[1][0].state == L.LS_BASE
    # a keyed lamp's unit of version 3 (import words in a keyed lamp): refused
    e = L.raw_abi_entry(rec, [IM.word(0, 0)], rec[1])
    f3 = L.pack(L.Lamp(id="K3", name="K3", base_key=KEY, entries=(L.Entry(e.kind, e.genie, e.data, 2, 1),)))
    assert _state(f3, tables) == (L.LS_PART, [L.W_RECORD])


def test_site_links_never_share_a_word():
    """a JUMP site's link is on a word, 8 bytes from the next: its two patches are its own in the lamp"""
    for k in range(len(ST.KINDS)):
        a, b = ST.link(k, 0), ST.link(k, 1)
        assert a % 4 == 0 and (b - a) == ST.LINK_STRIDE[ST.KINDS[k].stride]


# -- csrc/sampler/lamps.c abi_resolve = abirec.resolve (needs the build's constants: the DSP image) ----------------------
@pytest.fixture(scope="module")
def lamps_c(tmp_path_factory):
    from dnfw.waverider import cpage
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    defs = cpage.page_defines()
    libs = {}
    for tag, abi in (("base", defs["LD_ABI"]), ("minor3", "0x10003u"), ("minor1", "0x10001u")):
        out = tmp_path_factory.mktemp("lampsabi") / f"liblampsabi_{tag}.so"
        d = [f"-D{k}={v}" for k, v in {**defs, "LD_ABI": abi}.items()]
        r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", *d,
                            str(ROOT / "test" / "lamps3_host.c"), "-o", str(out)], capture_output=True, text=True)
        if r.returncode:
            pytest.fail(r.stderr[-4000:])
        lib = ctypes.CDLL(str(out))
        lib.host_resolve.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
        lib.host_abi_fits.argtypes = [ctypes.c_uint32]
        lib.host_base_abi.restype = ctypes.c_uint32
        libs[tag] = lib
    return libs


def _c_resolve(lib, ar, ws):
    buf = ctypes.create_string_buffer(struct.pack(f"<{len(ar)}I", *ar), 4 * len(ar))
    imp = struct.pack(f"<{len(ws)}I", *ws) if ws else b"\0\0\0\0"
    if lib.host_resolve(buf, 4 * len(ar), imp, len(ws)):
        return None
    return list(struct.unpack(f"<{len(ar)}I", buf.raw))


def _mutations(ar, ws):
    """hostile variants of one ABI record: (what, record, import words)"""
    n, p, nr = ar[3], ar[4], ar[6]
    out = []
    if ws:
        w0 = ws[0]
        out += [("index past", ar, [(w0 & ~(IM.IDX_MAX << IM.IDX_SHIFT)) | len(IM.NAMES) << IM.IDX_SHIFT] + ws[1:]),
                ("kind bit", ar, [w0 ^ IM.IMP_DATA] + ws[1:]), ("odd byte", ar, [w0 + 1] + ws[1:]),
                ("past the code", ar, [(w0 & ~IM.OFF_MASK) | 4 * n] + ws[1:]), ("twice", ar, [w0, w0] + ws[1:]),
                ("falling", ar, ws[::-1] if len(ws) > 1 else ws + [w0])]
        bad = list(ar)
        at = w0 & IM.OFF_MASK
        b = bytearray(struct.pack(f"<{n}I", *bad[8:8 + n]))
        b[at + (3 if w0 & IM.IMP_DATA else 4)] ^= 0x40      # the field off its link (a block's: past its extent), the sum kept
        bad[8:8 + n] = struct.unpack(f"<{n}I", bytes(b))
        bad[5] = sum(bad[8:8 + n]) & 0xFFFFFFFF
        out.append(("field off its link", bad, ws))
    wrong_sum = list(ar)
    wrong_sum[5] ^= 1
    out.append(("code sum", wrong_sum, ws))
    for j in range(nr):
        w = ar[8 + n + 3 * p + j]
        if ST.in_window(w):
            far = list(ar)
            far[8 + n + 3 * p + j] = w + 0x8000
            out.append(("site past its table, its patches left", far, ws))
            break
    return out


def test_lamps_c_resolves_as_abirec(lamps_c, records, tables):
    lib = lamps_c["base"]
    for name, _rec, ar, ws in records:
        assert _c_resolve(lib, ar, ws) == A.resolve(ar, ws, *tables), name
        for what, r, w in _mutations(ar, ws):
            assert A.resolve(r, w, *tables) is None, (name, what)
            assert _c_resolve(lib, r, w) is None, (name, what)
        # an import word left out: its field keeps its link, which no table check can see (the code is the lamp's own,
        # as any code it carries); C and Python agree on it
        assert _c_resolve(lib, ar, ws[1:]) == A.resolve(ar, ws[1:], *tables), name


def test_lamps_c_abi_rule(lamps_c):
    """(2.1) exactly the base's lamp ABI, as lamp.py"""
    base = lamps_c["base"].host_base_abi()
    assert lamps_c["base"].host_abi_fits(base) and not lamps_c["base"].host_abi_fits(base + 1)
    assert not lamps_c["base"].host_abi_fits(base - 1) and not lamps_c["base"].host_abi_fits(base + 0x10000)
    m3 = lamps_c["minor3"]
    assert m3.host_abi_fits(0x10003) and not any(m3.host_abi_fits(0x10000 + k) for k in (0, 1, 2, 4))
    assert not m3.host_abi_fits(0x20000) and not m3.host_abi_fits(0x00018)
    assert lamps_c["base"].host_ls_other() == L.LS_OTHER and lamps_c["base"].host_ls_abi() == L.LS_ABI


def test_lamp_abi_1_2_against_2_1s_base(lamps_c):
    """(lamp ABI 1.2, the User 2026-12-27) this base is 1.2; 2.1's (1.1) takes a 1.1 lamp and refuses a 1.2 one, this one
    the other way round (lamps.c abi_fits; the whole lamp, LS_OTHER: never half in)"""
    base = lamps_c["base"]
    assert base.host_base_abi() == 0x10002 and L.abi() == (1, 2)
    assert base.host_abi_fits(0x10002) and not base.host_abi_fits(0x10001)
    assert lamps_c["minor1"].host_abi_fits(0x10001) and not lamps_c["minor1"].host_abi_fits(0x10002)


def test_a_unit_of_4096_relocations_loads_on_1_2_only(records, tables, monkeypatch):
    """(lamp ABI 1.2) TRX-SD's ABI record grown to RELOC_MAX (4,096) relocations (reloc.grown_record): its 1.2 lamp loads
    here, one more relocation is that genie refused (W_RECORD, the rest of the lamp plays on); at 2.1's limit (1,024) the
    same 1.2 lamp would be refused whole on 2.1's base anyway (another lamp ABI), and a 1.1 lamp of 1,025 has its genie
    refused (W_RECORD), as 2.1 does"""
    from dnfw.waverider import reloc as RL
    name, rec, ar, ws = records[0]
    assert RL.RELOC_MAX == 4096
    big = RL.grown_record(ar, LD.UNIT_HDR, RL.RELOC_MAX)
    assert big[6] == RL.RELOC_MAX and len(big) == LD.UNIT_HDR + big[3] + 3 * big[4] + RL.RELOC_MAX
    assert _state(_lamp(name, big, ws, rec[1], (1, 2)), tables, (1, 2)) == (L.LS_OK, [0])
    over = RL.grown_record(ar, LD.UNIT_HDR, RL.RELOC_MAX + 1)
    assert _state(_lamp(name, over, ws, rec[1], (1, 2)), tables, (1, 2)) == (L.LS_PART, [L.W_RECORD])
    assert _state(_lamp(name, big, ws, rec[1], (1, 2)), tables, (1, 1)) == (L.LS_OTHER, [])
    monkeypatch.setattr(RL, "RELOC_MAX", 1024)
    mid = RL.grown_record(ar, LD.UNIT_HDR, 1025)
    assert _state(_lamp(name, mid, ws, rec[1], (1, 1)), tables, (1, 1)) == (L.LS_PART, [L.W_RECORD])
    assert _state(_lamp(name, RL.grown_record(ar, LD.UNIT_HDR, 1024), ws, rec[1], (1, 1)), tables, (1, 1)) == (L.LS_OK, [0])


# -- (2.1) csrc/sampler/lamps.c smp_lamp_replace: only the same id AND the same lamp ABI word (+40) ---------------------
def _head(lid: str, abi: tuple[int, int] | None) -> bytes:
    """a lamp file's first sector as smp_lamp_replace reads it on THIS host: its first word compared as it lies in memory
    ('WLMP' read big-endian on the ColdFire), so on a little-endian host the magic's four bytes are reversed and the
    header's CRC-32 made over them (link16's lamps scenario runs the same code on the ColdFire with real files)"""
    import zlib
    f = bytearray(L.pack(L.Lamp(id=lid, name=lid, base_key=0 if abi else KEY, abi=abi,
                                entries=(L.Entry(L.KIND_UNIT, 0, bytes(4)),))).ljust(512, b"\0")[:512])
    f[0:4] = f[0:4][::-1]
    struct.pack_into("<I", f, 52, zlib.crc32(bytes(f[:52])))
    return bytes(f)


def _replace(lib, lamps: list[tuple[int, bytes]], new_entry: int) -> tuple[list[int], list[int]]:
    """the library LAMPS ((entry, first sector), in entry order), smp_lamp_replace(NEW_ENTRY) -> (entries deleted, left)"""
    lib.host_lib_clear()
    for k, h in lamps:
        lib.host_lib_add(k, h)
    buf = ctypes.create_string_buffer(512)
    lib.host_replace(new_entry, buf)
    return ([lib.host_lib_deleted(j) for j in range(lib.host_lib_ndeleted())],
            [lib.host_lib_entry(i) for i in range(lib.host_lib_n())])


def test_installing_a_lamp_keeps_its_id_of_another_lamp_abi(lamps_c):
    """the User, 2026-12-25 ("we will for sure have 1.0 and 1.1 version when we build 2.1"): installing 2.1's 1.1 lamp of
    an id deletes the older 1.1 lamp of that id (the 2.0.1 replace) and keeps 2.0.0's 1.0 one, which 2.0.0's slot needs;
    a keyed lamp of the id (ABI word 0) is only replaced by a keyed one"""
    lib = lamps_c["base"]
    lib.host_lib_add.argtypes = [ctypes.c_int, ctypes.c_char_p]
    old10, old11, other, new11 = (_head("wishes", (1, 0)), _head("wishes", (1, 1)), _head("md", (1, 1)),
                                  _head("wishes", (1, 1)))
    deleted, left = _replace(lib, [(3, old10), (5, old11), (6, other), (9, new11)], 9)
    assert (deleted, left) == ([5], [3, 6, 9])                   # the 1.0 lamp of the id stays beside the new 1.1 one
    deleted, left = _replace(lib, [(3, old10), (9, new11)], 9)
    assert (deleted, left) == ([], [3, 9])
    deleted, left = _replace(lib, [(2, _head("wishes", None)), (3, old10), (4, _head("wishes", None))], 4)
    assert (deleted, left) == ([2], [3, 4])                      # keyed: ABI word 0, replaced by a keyed one only
    deleted, left = _replace(lib, [(3, old10), (5, old11), (7, old11), (9, new11)], 9)
    assert (deleted, left) == ([7, 5], [3, 9])                   # (down the list: every older 1.1 one)
    deleted, left = _replace(lib, [(3, old10), (5, old11)], 3)
    assert (deleted, left) == ([], [3, 5])                       # a 1.0 install (2.0.0's page) keeps the 1.1 one too
    lib.host_lib_clear()
