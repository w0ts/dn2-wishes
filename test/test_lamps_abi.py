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
        ar, ws = A.abi_record(rec, LD.span_name(name), tables[3], tables[0])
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
                                      else 0 <= v - IM.link(i) < IM.BLOCKS[i - len(IM.CODE)].extent), name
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


def test_the_minor_and_major_rules(records, tables):
    """an ABI lamp fits a base of its major whose minor is at least its own: older minor in, newer refused, another major
    refused (LS_ABI); a 0.x base takes none"""
    name, rec, ar, ws = records[0]
    f10 = _lamp(name, ar, ws, rec[1], (1, 0))
    assert _state(f10, tables, (1, 0))[0] == L.LS_OK
    assert _state(f10, tables, (1, 3))[0] == L.LS_OK                     # an older minor: in
    assert _state(_lamp(name, ar, ws, rec[1], (1, 4)), tables, (1, 3))[0] == L.LS_ABI
    assert _state(_lamp(name, ar, ws, rec[1], (2, 0)), tables, (1, 3))[0] == L.LS_ABI
    assert _state(f10, tables, (2, 0))[0] == L.LS_ABI
    assert _state(f10, tables, (0, 24))[0] == L.LS_ABI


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
    for tag, abi in (("base", defs["LD_ABI"]), ("minor3", "0x10003u")):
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
    base = lamps_c["base"].host_base_abi()
    assert lamps_c["base"].host_abi_fits(base) and not lamps_c["base"].host_abi_fits(base + 1)
    assert not lamps_c["base"].host_abi_fits(base + 0x10000)
    m3 = lamps_c["minor3"]
    assert all(m3.host_abi_fits(0x10000 + k) for k in range(4)) and not m3.host_abi_fits(0x10004)
    assert not m3.host_abi_fits(0x20000) and not m3.host_abi_fits(0x00018)
