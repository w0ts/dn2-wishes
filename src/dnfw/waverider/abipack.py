"""(ABI 1.0, plugins.md 12, step E) a lamp packed as an ABI lamp: format 2, key 0, the lamp ABI it needs at +40, each unit a
version 3 entry (its references to the base as import links, its patch sites named: dnfw.waverider.abirec).

A unit is packed only with every reference its assembly makes known (imports.unit_refs / refs_of): lamp.abi_unit_entry
refuses one whose import words leave a reference out (abirec.incomplete). The units of this build are found by their code:
each lamp record this build links (loader.lamp_record, and a RIFT unit's wide record) maps to its generator's u_*.json and
.asm; a lampised unit gives its own (dnfw.lampise.pack)."""
from __future__ import annotations

import functools

from . import abirec as A
from . import imports as IM
from . import lamp as L


class AbiPackError(ValueError):
    """a unit that cannot be packed as an ABI unit"""


@functools.lru_cache(maxsize=1)
def _tables():
    return A.build_tables()


@functools.lru_cache(maxsize=1)
def build_sources() -> dict[tuple[int, ...], str]:
    """this build's units: the code of each lamp record it links (a RIFT unit's wide record too) -> its span (u_<slug>)"""
    from . import loader as LD
    out: dict[tuple[int, ...], str] = {}
    for k, name in enumerate(LD.all_units()):
        recs = [LD.lamp_record(k)] + ([LD.wide_lamp_record(k)] if LD.is_rift(k) else [])
        for rec in recs:
            out.setdefault(tuple(rec[8:8 + rec[3]]), LD.span_name(name))
    return out


def unit_entry(rec: list[int], genie: int, refs: list[IM.Ref]) -> L.Entry:
    """a keyed lamp record REC (as this build links it) and its assembly's references REFS -> its ABI entry (checked)"""
    try:
        ar, ws = A.link_imports(A.name_sites(list(rec), _tables()[2]), refs)
    except (A.AbiError, ValueError) as e:
        raise AbiPackError(str(e)) from e
    return L.abi_unit_entry(ar, ws, genie, refs)


def _names(version: tuple[int, int]) -> set[str]:
    """what lamp ABI VERSION lets a lamp use (lamp_abi.json's entry)"""
    return next((names for v, names in L.abi_imports() if v == version), set())


def abify(lamp: L.Lamp, extra: dict[tuple[int, ...], list[IM.Ref]] | None = None,
          need: tuple[int, int] | None = None) -> L.Lamp:
    """LAMP (keyed, its units version 2 as this build links them) -> the same lamp as an ABI lamp needing NEED (default
    this tree's lamp ABI, lamp.abi()). EXTRA: refs of units this build's generators do not make (lampised), by code"""
    import struct
    extra = extra or {}
    need = L.abi() if need is None else need
    remember(extra)
    srcs = build_sources()
    out = []
    for e in lamp.entries:
        if e.kind != L.KIND_UNIT:
            out.append(e)
            continue
        if e.version != 2 or e.imports:
            raise AbiPackError(f"{lamp.id}: a unit entry of version {e.version}, not a keyed one")
        rec = list(struct.unpack(f"<{len(e.data) // 4}I", e.data))
        code = tuple(rec[8:8 + rec[3]])
        if code in extra:
            refs = extra[code]
        elif code in srcs:
            refs = IM.unit_refs(srcs[code], _tables()[0])
        else:
            raise AbiPackError(f"{lamp.id}: a unit (genie {e.genie:#x}) whose code is no unit of this build's: its "
                               "references cannot be known, so it is not packed")
        if bad := sorted({IM.NAMES[r.index] for r in refs} - _names(need)):
            raise AbiPackError(f"{lamp.id}: a unit (genie {e.genie:#x}) uses {', '.join(bad)}, which lamp ABI "
                               f"{need[0]}.{need[1]} does not have")
        out.append(unit_entry(rec, e.genie, refs))
    return L.Lamp(id=lamp.id, name=lamp.name, base_key=0, entries=tuple(out), version=(*need, build_of(lamp.id)),
                  order_hint=lamp.order_hint, libs=lamp.libs, abi=need)


# (2.1, the User 2026-12-25: "use abi version, with a build suffix. 1.1.0 (the zero is the build suffix we increment when we
# update the lamp for the same abi version)") an ABI lamp's version is the lamp ABI it needs and its build: each lamp id's
# build at this tree's lamp ABI, 0 unless listed. When a lamp's bytes change at an ABI a release already shipped it at, its
# build goes up by one here (scripts/wishes_lamps.py check_builds refuses the same id and version with other bytes); a
# new lamp ABI starts every lamp at 0 again (empty this table then)
BUILDS: dict[str, int] = {}


def build_of(lamp_id: str) -> int:
    """lamp LAMP_ID's build at this tree's lamp ABI (BUILDS)"""
    return BUILDS.get(lamp_id, 0)


_PACKED: dict[tuple[int, ...], list[IM.Ref]] = {}       # (this process) the lampised units' references abify was given


def remember(extra: dict[tuple[int, ...], list[IM.Ref]]) -> None:
    _PACKED.update(extra)


def source_refs(spec_path, asm_path=None) -> tuple[tuple[int, ...], list[IM.Ref]]:
    """another tool's unit source: its object SPEC_PATH (JSON: object_parcels_be, instruction_offsets, load_sw, as the
    generators' u_*.json) and its assembly (ASM_PATH, default the .asm beside it) -> (its code words, its references)"""
    import json
    import pathlib
    from ..image import sharc_object
    from . import loader as LD
    spec_path = pathlib.Path(spec_path)
    asm_path = spec_path.with_suffix(".asm") if asm_path is None else pathlib.Path(asm_path)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    code = tuple(LD._words(LD._w4(sharc_object.load_bytes(bytes.fromhex(spec["object_parcels_be"])))))
    return code, IM.refs_of(spec, asm_path.read_text(encoding="utf-8"), spec_path.stem, _tables()[0])


def check_lamp(data: bytes, sources: dict[tuple[int, ...], list[IM.Ref]] | None = None) -> tuple[list[str], list[str]]:
    """an ABI lamp file DATA against this build -> (problems, notes). It must be an ABI lamp of exactly this base's lamp
    ABI (2.1); every unit must resolve here (lamp.py's intake = lamps.c's); and every unit's import words must
    cover every reference its assembly makes (abirec.incomplete): the unit is found among this build's units, the
    lampised units packed in this process, or SOURCES (another tool's: source_refs), by its code resolved here"""
    import struct
    bad: list[str] = []
    notes: list[str] = []
    if len(data) < L.HDR or struct.unpack_from("<I", data)[0] != L.MAGIC:
        return ["not a lamp file"], notes
    fmt = struct.unpack_from("<H", data, 4)[0]
    key, need = struct.unpack_from("<II", data, 36)
    if fmt != L.FORMAT_ABI or key != 0:
        return [f"not an ABI lamp (format {fmt}, base key {key:#010x}): a keyed lamp loads on its own build only"], notes
    base = L.abi()
    notes.append(f"needs lamp ABI {need >> 16}.{need & 0xFFFF}; this build is {base[0]}.{base[1]}")
    tables = _tables()
    _lib, st = L.library([(data, 0)], L.base_key(), L.room(), tables=tables)
    s = st[0]
    if s.state not in (L.LS_OK, L.LS_PART):
        return bad + [f"refused whole: {L.STATE_TEXT.get(s.state, s.state)}"], notes
    for g in s.genie_list:
        if g.why:
            bad.append(f"entry {g.entry} (genie {g.genie:#x}) refused: {L.WHY_TEXT.get(g.why, g.why)}")
    known = {**{c: None for c in build_sources()}, **_PACKED, **(sources or {})}
    srcs = build_sources()
    _hint, libs, ents = struct.unpack_from("<BBH", data, 32)
    for j in range(ents):
        kind, _z, genie, ver, ni, off, ln, _crc, _z3 = struct.unpack_from("<BBHHHIIII", data, L.HDR + L.LIB * libs + L.ENTRY * j)
        if kind != L.KIND_UNIT:
            continue
        ws = list(struct.unpack(f"<{ln // 4}I", data[off:off + ln]))
        rec, words = ws[:len(ws) - ni], ws[len(ws) - ni:]
        back = A.resolve(rec, words, *tables)
        if back is None:
            continue                                        # (refused above)
        code = tuple(back[8:8 + back[3]])
        refs = _match(code, known, srcs)
        if refs is None:
            bad.append(f"entry {j} (genie {genie:#x}): no source for its code, so its completeness cannot be checked "
                       "(give its unit's object and assembly: --source UNIT.json)")
            continue
        bad += [f"entry {j} (genie {genie:#x}): {x}" for x in A.incomplete(rec, words, refs)]
    return bad, notes


def _match(code: tuple[int, ...], known: dict, srcs: dict) -> list[IM.Ref] | None:
    """the references of the known unit whose code CODE is: exactly, or differing only inside the fields of that unit's
    own references (a reference left without its import word keeps its link value there: that is what incomplete names)"""
    import struct

    def refs_of(c):
        return known[c] if known[c] is not None else IM.unit_refs(srcs[c], _tables()[0])
    if code in known:
        return refs_of(code)
    b = struct.pack(f"<{len(code)}I", *code)
    for c in known:
        if len(c) != len(code):
            continue
        kb = struct.pack(f"<{len(c)}I", *c)
        diff = [i for i in range(len(b)) if b[i] != kb[i]]
        if not diff or len(diff) > 64:
            continue
        refs = refs_of(c)
        fields = {r.at + x for r in refs for x in (2, 3, 4, 5)}
        if all(i in fields for i in diff):
            return refs
    return None
