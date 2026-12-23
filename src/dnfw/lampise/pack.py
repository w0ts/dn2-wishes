"""A lampised digikit module as a lamp: its knobs, its page (class 4), its unit record, the lamp file
(docs/design/dsp-load/lampise.md 3, 5).

The unit is a wide machine's, as tools/dn2lamps.py pack-widetest's (loader.wide_lamp_record): its code linked after the
build's last unit (loader.pool_room_left), the walk's wide entry patched to it (lamp.wide_patch), its relocations its two
return addresses, its area-0 references and the patch's JUMP (last, lamps.c wide_record_bad), then area 0.
"""
from __future__ import annotations

import dataclasses
import pathlib

from . import asm as A
from . import dkmodule as DK

# WaveTone records whose word is 0..0x7f00 (knob 0..127, nothing to rescale: digikit's parameter words are unit * 256),
# with their frame slots (dnfw.perc.machines PARAMS, FX_PARAMS, P3_RECS): the first eight a module's parameters take
FULL_RECORDS = ((241, 30), (253, 40), (254, 41), (255, 42), (256, 43), (257, 44), (258, 45), (260, 47))
TEST_OWNER = 0x3F7F                       # registry/lamps.txt's TEST ONLY number (widetest's: its machines 1 and 300)
FIRST_MACHINE = 400                       # a test lamp's machine numbers under it (lamp_file's default): 400..
# (2026-12-22, the User) the published lamps' own numbers in Multitone's registry/lamps.txt: digikit 0x2005, terrain
# 0x2006, each lamp's machines from 0. A sound or preset stores them (byte 244 and WTYPE): never change them again
DIGIKIT_OWNER, DIGIKIT_FIRST = 0x2005, 0
TERRAIN_OWNER = 0x2006
ICON = (0x1C, 0x22, 0x49, 0x22, 0x1C)     # a plain mark for a lampised machine (5 rows of 7 bits)
# (the User, 2026-12-20: "that will do") each lampised machine's own MACHINE SEL icon, 7 x 5, rows top to bottom
# (bit 6 the left column once packed); a module not named here keeps the plain mark ICON
MODULE_ICONS = {
    "fadedlimes/pd": ['....#..', '...##..', '..#.#..', '.#..#..', '#...###'],  # a sine bent into a saw
    "fadedlimes/analog": ['.#####.', '#.....#', '#..#..#', '#...#.#', '#######'],  # a VU meter's needle
    "fadedlimes/bd": ['#......', '.#.....', '..#....', '...###.', '#######'],  # the kick's falling pitch
    "digikit/pluck": ['#.....#', '.#...#.', '..#.#..', '...#...', '...#...'],  # a string pulled by a pick
    "em/terreno": ['...#...', '..#.#..', '.#...#.', '#..#..#', '..#.#..'],  # a ridge before a ridge
}
# the digikit lamp's modules, in order: machine DIGIKIT_FIRST + k is the k-th. table.py writes the app's JSON in this
# order; a lamp built with lamp_file must pass the same order for the app's machine numbers to match it
DIGIKIT_LAMP = ("fadedlimes/pd", "fadedlimes/analog", "fadedlimes/bd", "digikit/pluck")
# (2026-12-20) the TERRAIN lamp: terrain-dn2's em/terreno alone, machine 0 of its own owner
TERRAIN_LAMP = ("em/terreno",)
TERRAIN_FIRST = 0
# each published lampised lamp: id -> (its modules in order, its owner, its first machine number)
LAMPS = {"digikit": (DIGIKIT_LAMP, DIGIKIT_OWNER, DIGIKIT_FIRST), "terrain": (TERRAIN_LAMP, TERRAIN_OWNER, TERRAIN_FIRST)}
# MACHINE SEL's six characters where the module's name is longer (RIFT's way, dnfw.rift.desc NAMES: LIGATR, CONTUR)
NAMES = {"em/terreno": "TERRN"}
# a list parameter's names (a choice knob, lampdesc.Knob3.choices), by module and params row id: TERRAIN's from its own
# pages (terrain-dn2 modules/pagine/src/cf/tab6.h BANKN, disegno6.c pg_terreno2 ONDE)
_WAVES = ("SINE", "TRI", "SQR", "SAW")
CHOICES = {"em/terreno": {"terreno_bank": ("CLSC", "HARM", "EDGE", "CHAO", "FM", "FOLD", "BITS", "CHEB"),
                          "terreno_wavx": _WAVES, "terreno_wavy": _WAVES}}


def wide_range(slot: int) -> tuple[int, int]:
    """the word range a wide machine's knob writes on frame SLOT (its record's whole range, docs/design/dsp-load/wide-40.md
    9, measured in the 1.12 parameter table): WAVETONE TUN1's on 25, FM TONE's ratio offsets 0..0x7ffe on 58..61"""
    if slot == 25:
        return 0x400, 0x7C00
    if 58 <= slot <= 61:
        return 0, 0x7FFE
    return 0, 0x7F00


def fix_of(p: DK.Param, slot: int) -> A.Fix | None:
    """what the shim does to the word on SLOT before the module reads it as P: nothing when the record's range is inside
    the module's; a list of 2^k values (lo 0, hi a whole step < 0x1000) scaled over the knob's travel; else clamped"""
    lo, hi = wide_range(slot)
    if p.lo <= lo and hi <= p.hi:
        return None
    count = (p.hi >> 8) + 1
    if p.lo == 0 and p.hi < 0x1000 and not p.hi & 0xFF and count & (count - 1) == 0 and count > 1:
        return A.Fix("scale", 0, p.hi, 15 - (count.bit_length() - 1))
    return A.Fix("clamp", p.lo, p.hi)


@dataclasses.dataclass(frozen=True)
class Knob:
    label: str
    default: int
    record: int
    frame_slot: int
    choices: tuple[str, ...] = ()
    fix: A.Fix | None = None


def label(short: str) -> str:
    """the page's four characters: the short name, its dots dropped when longer (TERRAIN's N.HLD -> NHLD)"""
    return (short if len(short) <= 4 else short.replace(".", ""))[:4].upper()


def knobs(m: DK.Module) -> tuple[Knob, ...]:
    """the module's knobs in its parameter words' order"""
    if m.slots:
        return _slot_knobs(m)
    if len(m.params) > len(FULL_RECORDS):
        raise DK.ModuleError(f"{m.id}: {len(m.params)} parameters, {len(FULL_RECORDS)} full-range records")
    out = []
    for p, (rec, slot) in zip(m.params, FULL_RECORDS):
        if not 0 <= p.default <= 127:
            raise DK.ModuleError(f"{m.id}: {p.short} default {p.default}: 0..127")
        out.append(Knob(p.short[:4], p.default, rec, slot))
    return tuple(out)


def _slot_knobs(m: DK.Module) -> tuple[Knob, ...]:
    """an entry-style module: word k on frame slot 25 + k, on that slot's wide record (WIDE_RECORD_MAP), at the record's
    whole range; a narrower word range the shim scales or clamps (fix_of); a list with its names (CHOICES)"""
    from ..engines.machines import WIDE_RECORD_MAP
    names_of = CHOICES.get(m.id, {})
    out = []
    for k, p in enumerate(m.params):
        slot = DK.FIRST_SLOT + k
        f = fix_of(p, slot)
        ch = names_of.get(p.id, ())
        if ch and (f is None or f.kind != "scale" or len(ch) != (p.hi >> 8) + 1):
            raise DK.ModuleError(f"{m.id}: {p.short} has {len(ch)} names, not a list of {(p.hi >> 8) + 1}")
        if f is not None and f.kind == "scale" and not ch:
            raise DK.ModuleError(f"{m.id}: {p.short} is a list of {(p.hi >> 8) + 1} values with no names (CHOICES)")
        out.append(Knob(label(p.short), p.default, WIDE_RECORD_MAP[slot][1], slot, ch, f))
    return tuple(out)


def prefix(m: DK.Module) -> str:
    return f"lp_{m.machine}_"


def text(m: DK.Module, area0: int, area1: int = 0, area2: int = 0) -> str:
    ks = knobs(m)
    return A.unit_text(m, prefix(m), tuple(k.frame_slot for k in ks), area0, A.WALK, area1, area2,
                       tuple(k.fix for k in ks))


def names(m: DK.Module) -> tuple[str, str]:
    """the name MACHINE SEL shows (6 characters at most) and the short name (3)"""
    if m.id in NAMES:
        return NAMES[m.id], m.short.upper()[:3]
    return (m.short if len(m.name) > 6 else m.name).upper()[:6], m.short.upper()[:3]


def icon(m: DK.Module) -> tuple[int, ...]:
    """the module's 7 x 5 icon as 5 rows of 7 bits, the left column bit 6 (MODULE_ICONS, else the plain ICON)"""
    rows = MODULE_ICONS.get(m.id)
    return tuple(int(r.replace("#", "1").replace(".", "0"), 2) for r in rows) if rows else ICON


def page_order(m: DK.Module) -> tuple[int, ...]:
    """the parameter words in the page's order (an entry-style module's pages rows; else as declared)"""
    return tuple(w for pg in m.pages for w in pg) if m.pages else tuple(range(len(m.params)))


def desc3(m: DK.Module):
    """the machine's class 3 description (type WIDE_FIRST: a wide machine's, packed as class 4 by wide_entries)"""
    from ..engines.machines import WIDE_FIRST
    from ..waverider import lampdesc as LDS
    name, short = names(m)
    ks = knobs(m)
    return LDS.MachineDesc3(WIDE_FIRST, name, short,
                            tuple(LDS.Knob3(ks[w].label, ks[w].default, ks[w].record, 127, ks[w].choices)
                                  for w in page_order(m)), icon=icon(m))


def areas(m: DK.Module) -> list:
    """area 0: the voices (L2, per voice, to DDR when L2 is full); area 1, when the module keeps data words: them and the
    shim's flag, once for all voices (L2, zero at load, to DDR when full)"""
    from ..waverider import reloc
    L = A.Layout(m.desc["state_bytes"], m.desc["state_clear_bytes"], len(m.params))
    out = [reloc.Area(reloc.A_L2, reloc.F_PERVOICE | reloc.F_FALLBACK, L.log2, L.stride)]
    if m.data:
        out.append(reloc.Area(reloc.A_L2, reloc.F_FALLBACK, 2, 4 * (len(m.data) + 1)))
    if len(m.data) > A.DATA_INLINE_MAX:             # area 2: their values, copied into area 1 on the first run
        img = A.data_image(m)
        out.append(reloc.Area(reloc.A_CONST, 0, 2, len(img), img))
    return out


def place(k: int = 0) -> int:
    """the link place of the K-th lampised unit: after the build's last unit, UNIT_ALIGN apart"""
    from ..waverider import loader as LD
    at = LD.POOL_DM + LD.POOL_BYTES - LD.pool_room_left()
    at = -(-at // LD.UNIT_ALIGN) * LD.UNIT_ALIGN + k * 4 * LD.UNIT_ALIGN
    assert at + 4 * LD.UNIT_ALIGN <= LD.POOL_DM + LD.POOL_BYTES, "no room left in the pool's window"
    return at


_BUILT: dict[tuple[str, int], tuple[str, bytes, list[int]]] = {}     # (module id, link place) -> record()'s assembly


def record(m: DK.Module, work: pathlib.Path, k: int = 0, at: int | None = None) -> tuple[list[int], str]:
    """-> (the unit's lamp record as a wide machine's, its resolved assembly). AT: its link place (default place(k), each
    unit 4 UNIT_ALIGN apart); a unit placed by AT may be larger (TERRAIN's code is about 30 KB), within the pool"""
    from ..engines.machines import WIDE_SLOTS
    from ..image import sharc_object
    from ..rift import genie as GN
    from ..waverider import lamp, lou, reloc
    from ..waverider import loader as LD
    from . import resolve as RS
    ars = areas(m)
    room = 4 * LD.UNIT_ALIGN if at is None else LD.POOL_DM + LD.POOL_BYTES - at
    at = place(k) if at is None else at
    src, be, offs = RS.resolve(text(m, reloc.area_link(0), reloc.area_link(1), reloc.area_link(2)), LD.ddr_sw(at), work)
    _BUILT[(m.id, at)] = (src, be, offs)                    # (ABI 1.0: unit_refs reads them)
    code = LD._words(LD._w4(sharc_object.load_bytes(be)))
    if 4 * len(code) > room:
        raise DK.ModuleError(f"{m.id}: {4 * len(code)} B of code, more than its room ({room} B)")
    data = GN.data_relocs(be, offs, tuple(GN.AreaSpec(a.kind, a.flags, a.align_log, a.size) for a in ars), src)
    g = LD.wide_gtab_dm()
    rs = reloc.in_order(RS.return_offsets(src, offs) + data) + [g]
    if reloc.in_order(rs) != rs or len(rs) > reloc.RELOC_MAX:
        raise DK.ModuleError(f"{m.id}: relocations {len(rs)} (the loader takes {reloc.RELOC_MAX}) or out of order")
    entry = LD.ddr_sw(at)                                   # the shim's entry: the code's first instruction
    pts = lamp.wide_patch(g, entry)
    hdr = [LD.UNIT_MAGIC, lou.MACH_ID + WIDE_SLOTS[0], at, len(code), 2, LD.sum_words(code), len(rs), reloc.word7(ars)]
    return hdr + code + pts + rs + reloc.areas_words(ars), src


def unit_refs(m: DK.Module, work: pathlib.Path, at: int) -> list:
    """(ABI 1.0) every reference to the base the lampised unit of M (linked at AT) makes, from its own object and assembly
    (imports.refs_of), as record() resolved and assembled them"""
    from ..waverider import imports as IM
    from ..waverider import loader as LD
    if (m.id, at) not in _BUILT:
        record(m, work, at=at)
    src, be, offs = _BUILT[(m.id, at)]
    spec = {"object_parcels_be": be.hex(), "instruction_offsets": list(offs), "load_sw": f"{LD.ddr_sw(at):#x}"}
    return IM.refs_of(spec, src, f"lampise:{m.id}")


def lamp_file(mods: list[DK.Module], work: pathlib.Path, lamp_id: str = "dktest", name: str = "DIGIKIT TEST",
              owner: int = TEST_OWNER, first: int = FIRST_MACHINE, keyed: bool = False) -> tuple[bytes, dict[str, str]]:
    """-> (the lamp file of MODS, each a wide machine, and each unit's resolved assembly by module id). (ABI 1.0) an ABI
    lamp (dnfw.waverider.abipack), KEYED: for this build's base key (a test lamp)"""
    from ..waverider import lamp as L
    from ..waverider import lampdesc as LDS
    from ..waverider import loader as LD
    from ..waverider import abipack
    entries, texts, refs = [], {}, {}
    at = place(0)
    for k, m in enumerate(mods):
        rec, src = record(m, work / m.machine, k, at)
        entries += LDS.wide_entries(rec, desc3(m), owner, first + k, k)
        texts[m.id] = src
        refs[tuple(rec[8:8 + rec[3]])] = unit_refs(m, work / m.machine, at)
        at += max(4 * LD.UNIT_ALIGN, -(-4 * rec[3] // LD.UNIT_ALIGN) * LD.UNIT_ALIGN)    # the next: after its code
    lamp = L.Lamp(id=lamp_id, name=name, base_key=L.base_key(), entries=tuple(entries))
    bad = L.unpaired(lamp)
    if bad:
        raise DK.ModuleError(f"descriptions with no unit under their genie word: {[hex(x) for x in bad]}")
    if keyed:
        return L.pack(lamp), texts
    return L.pack(abipack.abify(lamp, refs)), texts       # (ABI 1.0) each unit's references from its own assembly
