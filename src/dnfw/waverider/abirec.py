"""An ABI lamp's unit record (docs/design/dsp-load/plugins.md 12; lamp_abi.json from 1.0): no base address in it.

abi_record turns a unit's lamp record as this build links it (loader.lamp_record, wide_lamp_record) into the record an
ABI lamp carries (a kind 1 entry, version 3):
- each reference to the base (dnfw.waverider.imports.unit_refs) holds its import's link value in its field
  (imports.link: a code import's 24-bit field CODE_LINK + i, a block's 32-bit field DATA_LINK + i << 20 + its offset),
  and the entry carries one import word for it after the record (imports.word: the kind bit, the index, the byte);
- each patch site is named (dnfw.waverider.sites): a JUMP site's two patches are lamp.wide_patch(link, target) and its
  relocation word is the link; a lookup word's patch has the link for its address;
- header word 5 is the linked code's sum.

resolve is lamps.c's resolution (csrc/sampler/lamps.c imp_resolve, site_resolve), in Python: the record with this build's
addresses, or None when anything does not check (a wrong import is refused, never followed).
"""
from __future__ import annotations

import struct

from . import imports as IM, reloc, sites as ST

HDR = 8                                     # loader.UNIT_HDR


class AbiError(ValueError):
    pass


def _parse(rec: list[int]) -> tuple[int, int, int, list[int], list[tuple[int, int, int]], list[int], list[int]]:
    n, p, nr = rec[3], rec[4], rec[6]
    code = rec[HDR:HDR + n]
    pats = [tuple(rec[HDR + n + 3 * j:HDR + n + 3 * j + 3]) for j in range(p)]
    rs = rec[HDR + n + 3 * p:HDR + n + 3 * p + nr]
    rest = rec[HDR + n + 3 * p + nr:]
    return n, p, nr, code, pats, rs, rest


def _byte_of(pats: list[tuple[int, int, int]], a: int) -> int | None:
    """lamps.c patch_byte: the one patch that writes byte A (its mask's byte there 0) -> that byte of its value"""
    hit = [(v >> 8 * (a & 3)) & 0xFF for w, m, v in pats if w == a & ~3 and not (m >> 8 * (a & 3)) & 0xFF]
    return hit[0] if len(hit) == 1 else None


def _jump_target(pats: list[tuple[int, int, int]], a: int) -> int | None:
    b = [_byte_of(pats, a + x) for x in reloc.FIELD]
    return None if None in b else b[0] | b[1] << 8 | b[2] << 16


def _wide(a: int, adr: int) -> list[tuple[int, int, int]]:
    from .lamp import wide_patch
    w = wide_patch(a, adr)
    return [tuple(w[3 * j:3 * j + 3]) for j in range(2)]


def name_sites(rec: list[int], tab: list[tuple[int, int]] | None = None) -> list[int]:
    """REC (a lamp record linked for this build) with its patch sites named (sites.link)"""
    tab = ST.table() if tab is None else tab
    n, p, nr, code, pats, rs, rest = _parse(rec)
    jumps = [w for w in rs if not w & reloc.DATA_BIT and w >= 4 * n]
    new_pats: list[tuple[int, int, int]] = []
    new_rs = [w for w in rs if w & reloc.DATA_BIT or w < 4 * n]
    covered: set[int] = set()
    for a in jumps:
        adr = _jump_target(pats, a)
        if adr is None:
            raise AbiError(f"the JUMP at {a:#x}: its patches do not write its address")
        kind, idx = ST.name_of(a, tab)
        link = ST.link(kind, idx)
        new_pats += _wide(link, adr)
        new_rs.append(link)
        covered |= {a & ~3, (a & ~3) + 4}
    for w, m, v in pats:
        if w in covered:
            continue
        if m != 0:
            raise AbiError(f"a patch at {w:#x} is neither a JUMP site's nor a lookup word's")
        kind, idx = ST.name_of(w, tab, word=True)
        new_pats.append((ST.link(kind, idx), 0, v))
    if len(new_pats) > 16:
        raise AbiError(f"{len(new_pats)} patches with the sites named, the loader takes 16")
    new_rs = reloc.in_order(new_rs)
    hdr = list(rec[:HDR])
    hdr[4], hdr[6] = len(new_pats), len(new_rs)
    return hdr + code + [x for t in new_pats for x in t] + new_rs + rest


def _put(b: bytearray, at: int, v: int, data: bool) -> None:
    for k, x in enumerate(reloc.FIELD32 if data else reloc.FIELD):
        b[at + x] = (v >> 8 * k) & 0xFF


def _get(b: bytes, at: int, data: bool) -> int:
    return sum(b[at + x] << 8 * k for k, x in enumerate(reloc.FIELD32 if data else reloc.FIELD))


def link_imports(rec: list[int], refs: list[IM.Ref]) -> tuple[list[int], list[int]]:
    """REC with each of REFS' fields holding its import's link value -> (the record, its import words)"""
    n, p, nr, code, pats, rs, rest = _parse(rec)
    b = bytearray(struct.pack(f"<{n}I", *code))
    near = sorted(reloc._key(w) for w in rs if w & reloc.DATA_BIT or w < 4 * n)
    words = []
    for r in refs:
        data = IM.is_block(r.index)
        if _get(b, r.at, data) != r.value:
            raise AbiError(f"byte {r.at}: the field holds {_get(b, r.at, data):#x}, not {r.value:#x}")
        if any(abs(k - r.at) < 6 for k in near):
            raise AbiError(f"byte {r.at}: a relocation of the unit's own touches the same instruction")
        _put(b, r.at, IM.link(r.index, r.off), data)
        words.append(IM.word(r.index, r.at))
    code2 = list(struct.unpack(f"<{n}I", bytes(b)))
    hdr = list(rec[:HDR])
    hdr[5] = sum(code2) & 0xFFFFFFFF
    return hdr + code2 + rec[HDR + n:], words


def abi_record(rec: list[int], span: str, tab: list[tuple[int, int]] | None = None,
               table: list[int] | None = None) -> tuple[list[int], list[int]]:
    """the unit SPAN's lamp record REC (as this build links it) -> (its ABI record, its import words)"""
    return link_imports(name_sites(rec, tab), IM.unit_refs(span, table))


def incomplete(rec: list[int], words: list[int], refs: list[IM.Ref]) -> list[str]:
    """(the left-out import word, 2026-12-22) an ABI record REC and its import WORDS against REFS, every reference to the base
    its unit's assembly makes (imports.unit_refs / refs_of): [] when each reference has exactly its word and its field holds
    its link value, and no word names anything else. A reference with no word would keep its link value in the code, which
    the ColdFire cannot see (it follows only the words): a JUMP or a write to 0xE00000 + i or 0xA0000000 + .. on the DSP"""
    n = rec[3] if len(rec) > 3 else 0
    if len(rec) < HDR + n:
        return ["the record is cut short"]
    b = struct.pack(f"<{n}I", *rec[HDR:HDR + n])
    want = {IM.word(r.index, r.at): r for r in refs}
    got = list(words)
    bad = [f"the reference at byte {r.at} ({IM.NAMES[r.index]}{'+%#x' % r.off if r.off else ''}) has no import word"
           for w, r in want.items() if w not in got]
    bad += [f"import word {w:#010x} names no reference of the unit's assembly" for w in got if w not in want]
    bad += [f"import word {w:#010x} given twice" for w in sorted(set(got)) if got.count(w) > 1]
    for w, r in want.items():
        data = IM.is_block(r.index)
        if r.at + 6 <= len(b) and _get(b, r.at, data) != IM.link(r.index, r.off):
            bad.append(f"the reference at byte {r.at}: its field holds {_get(b, r.at, data):#x}, not its link "
                       f"{IM.link(r.index, r.off):#x}")
    return bad


# -- lamps.c's resolution, in Python ------------------------------------------------------------------------------------
def resolve(rec: list[int], words: list[int], table: list[int], extents: list[int], ncode: int,
            tab: list[tuple[int, int]], strides: list[int] | None = None) -> list[int] | None:
    """an ABI record REC and its import WORDS -> the record with this build's addresses (TABLE: each import's address;
    EXTENTS: each block's bytes, 0 for code; NCODE the code imports' count; TAB the site table), or None refused"""
    strides = [k.stride for k in ST.KINDS] if strides is None else strides
    if len(rec) < HDR:
        return None
    n, p, nr = rec[3], rec[4], rec[6]
    if n == 0 or p > 16 or HDR + n + 3 * p + nr > len(rec):
        return None
    _n, _p, _nr, code, pats, rs, rest = _parse(rec)
    out_pats = list(pats)
    out_rs = list(rs)
    # the sites: each link a site of this build's
    for j, (w, m, v) in enumerate(pats):
        if not ST.SITE_LINK <= w < ST.SITE_LINK + (len(strides) << ST.KIND_SHIFT) + 8:
            continue
        if m == 0:                                           # a word site
            real = _site_real(w, tab, strides, word=True)
            if real is None:
                return None
            out_pats[j] = (real, 0, v)
    for i, w in enumerate(rs):
        if w & reloc.DATA_BIT or w < 4 * n:
            continue
        if not ST.SITE_LINK <= w < ST.SITE_LINK + (len(strides) << ST.KIND_SHIFT):
            continue                                         # (a record of the old kind: its DM address, checked as ever)
        real = _site_real(w, tab, strides, word=False)
        adr = _jump_target(pats, w)
        if real is None or adr is None or [t for t in pats if t[0] in (w & ~3, (w & ~3) + 4)] != _wide(w, adr):
            return None
        idx = [j for j, t in enumerate(pats) if t[0] in (w & ~3, (w & ~3) + 4)]
        for j, t in zip(idx, _wide(real, adr)):
            out_pats[j] = t
        out_rs[i] = real
    if any(ST.SITE_LINK <= t[0] < ST.SITE_LINK + (len(strides) << ST.KIND_SHIFT) + 8 for t in out_pats):
        return None                                          # a site patch with no JUMP relocation of its own
    out_rs = reloc.in_order(out_rs)
    # the imports
    b = bytearray(struct.pack(f"<{n}I", *code))
    near = sorted(reloc._key(w) for w in rs if w & reloc.DATA_BIT or w < 4 * n)
    last = -6
    for w in words:
        i, at, data = (w >> IM.IDX_SHIFT) & IM.IDX_MAX, w & IM.OFF_MASK, bool(w & IM.IMP_DATA)
        if i >= len(table) or data != (i >= ncode) or at % 2 or at + 6 > 4 * n or at < last + 6:
            return None
        if any(abs(k - at) < 6 for k in near):
            return None
        last = at
        v = _get(b, at, data)
        if data:
            link = IM.DATA_LINK + (i << IM.DATA_SHIFT)
            if not link <= v < link + extents[i]:
                return None
            _put(b, at, (table[i] + v - link) & 0xFFFFFFFF, True)
        else:
            if v != IM.CODE_LINK + i:
                return None
            _put(b, at, table[i], False)
    code2 = list(struct.unpack(f"<{n}I", bytes(b)))
    hdr = list(rec[:HDR])
    if hdr[5] != sum(code) & 0xFFFFFFFF:
        return None
    hdr[5] = sum(code2) & 0xFFFFFFFF
    return hdr + code2 + [x for t in out_pats for x in t] + out_rs + rest


def _site_real(link: int, tab: list[tuple[int, int]], strides: list[int], word: bool) -> int | None:
    """a site's LINK -> its DM address in this build (TAB), or None: no site of that kind and index"""
    kind, off = (link - ST.SITE_LINK) >> ST.KIND_SHIFT, (link - ST.SITE_LINK) & ((1 << ST.KIND_SHIFT) - 1)
    if kind >= len(tab) or kind >= len(strides) or (strides[kind] == ST.WORD) != word:
        return None
    ls = ST.LINK_STRIDE[strides[kind]]
    base, count = tab[kind]
    if off % ls or off // ls >= count:
        return None
    return base + strides[kind] * (off // ls)


def build_tables() -> tuple[list[int], list[int], int, list[tuple[int, int]]]:
    """this build's (import addresses, extents, code imports' count, site table): lamps.c's LD_IMPORTS, LD_IMPORT_EXT,
    LD_NCODE, LD_SITES"""
    return (IM.base_table(), [0] * len(IM.CODE) + [b.extent for b in IM.BLOCKS], len(IM.CODE), ST.table())
