"""2.0 stage 3 item 4: a unit that runs wherever the ColdFire places it (docs/design/dsp-load/plugins.md 3.1).

A unit is assembled at its link place (dnfw.waverider.loader.unit_place). What in it depends on that place is a list of
relocations: each one 48-bit instruction whose low 24 bits hold an address inside the unit (a JUMP to one of its own
labels, an `I12 = return address - 1`), in its code or in a dispatch table its patches write (the JUMP to its entry).
The ColdFire (csrc/sampler/lamps.c, which this mirrors; dnfw.waverider.lamp the reference that calls it) places each
unit first-fit in the pool, adds the move to every relocation, sums the code again, and puts the record into the DSP's
library as the loader has always read it (place, code, patches; no relocations). The DSP's loader is unchanged: it
checks the place, the sums and the patches as before.

In a lamp (kind 1, entry version UNIT_ENTRY_VERSION) the unit record is the library's with header word 6 = R, the
relocation count, and R words after the patches:
  a word below the code's bytes   the byte offset of a 48-bit instruction in the code
  any other word                  the DM byte address of a 48-bit instruction a patch writes (a dispatch table's JUMP):
                                  its three address bytes are written by exactly one patch each
A 48-bit instruction at byte X (each 16-bit parcel little-endian, parcels in order: sharc_object.load_bytes) holds its
low 24 bits in bytes X+4 (bits 0-7), X+5 (bits 8-15) and X+2 (bits 16-23). Refused (the unit, not the lamp): an entry
of another version; more than RELOC_MAX; a relocation outside the code and the patches' written bytes; an address at the
link place that is not inside the unit; relocations not rising at least 6 bytes apart (one 48-bit instruction each, so no
byte two relocations touch); no room left in the pool.
"""
from __future__ import annotations

import dataclasses
import json
import re
import struct

UNIT_ENTRY_VERSION = 2                      # a kind 1 entry's version: a unit with its relocations (1, item 3's: none)
UNIT_ENTRY_ABI = 3                          # (ABI 1.0) an ABI lamp's unit: its import words after the record (abirec)
RELOC_MAX = 4096                            # (lamp ABI 1.2, the User 2026-12-27; 1,024 from 0.10 to 1.1) a check, not a table: wr_ld relocates from the record in DDR, lou.RCHUNK a block
PLACE_ALIGN = 0x100                         # a unit's place in the pool: a multiple of this from the pool's start
FIELD = (4, 5, 2)                           # the low 24 bits' bytes in a 48-bit instruction: bits 0-7, 8-15, 16-23
_LABEL_NOTE = re.compile(r"//\s*(->|return address)")


def field_get(b: bytes, x: int) -> int:
    return b[x + FIELD[0]] | b[x + FIELD[1]] << 8 | b[x + FIELD[2]] << 16


def field_put(b: bytearray, x: int, v: int) -> None:
    for k, at in enumerate(FIELD):
        b[x + at] = (v >> 8 * k) & 0xFF


def _offsets(spec: dict) -> list[int]:
    offs = spec["instruction_offsets"]
    return json.loads(offs) if isinstance(offs, str) else list(offs)


def code_relocs(name: str, sharc_dir) -> list[int]:
    """the byte offsets of span NAME's instructions whose address is one of its own: the literals its assembly writes
    with a label's note (`// -> label`, `// return address - 1: label`) that fall inside the span, matched in order to the
    48-bit instructions whose low 32 bits are that literal. Anything else inside the span's range (a constant, a literal
    without a label's note) stops it: the list must be exact"""
    spec = json.loads((sharc_dir / f"{name}.json").read_text(encoding="utf-8"))
    be = bytes.fromhex(spec["object_parcels_be"])
    lo = int(spec["load_sw"], 16)
    hi = lo + len(be) // 2
    want: list[int] = []
    for ln in (sharc_dir / f"{name}.asm").read_text(encoding="utf-8").splitlines():
        code = ln.split("//")[0]
        lits = [int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]+)", code)]
        inside = [v for v in lits if lo - 1 <= v <= hi]
        if inside and (len(lits) != 1 or not _LABEL_NOTE.search(ln)):
            raise ValueError(f"{name}: {ln.strip()!r}: a literal inside the unit without a label's note")
        want += inside
    offs = _offsets(spec)
    ends = offs[1:] + [len(be)]
    got = [o for o, e in zip(offs, ends) if e - o == 6 and lo - 1 <= int.from_bytes(be[o + 2:o + 6], "big") <= hi]
    vals = [int.from_bytes(be[o + 2:o + 6], "big") for o in got]
    if vals != want:
        raise ValueError(f"{name}: the instructions holding its own addresses {[hex(v) for v in vals]} are not its "
                         f"assembly's {[hex(v) for v in want]}")
    return got


def table_relocs(patches: list[tuple[int, int, int]], sites_dm: list[int]) -> list[int]:
    """the DM addresses of the patched JUMPs (SITES_DM), each checked to have its three address bytes written by one patch"""
    for x in sites_dm:
        for at in FIELD:
            if _patch_lane(patches, x + at) is None:
                raise ValueError(f"the JUMP at {x:#x}: byte {at} is not written by one patch")
    return list(sites_dm)


def _patch_lane(patches, byte_addr: int) -> int | None:
    """the index of the one patch that writes BYTE_ADDR (its mask's byte there 0), else None. (ABI 1.0) Other patches of
    its word may write its other bytes (lamps.c patch_byte; the DSP applies and takes back each patch alone, x_patch)"""
    hit = [j for j, (a, m, _v) in enumerate(patches) if a == byte_addr & ~3 and not (m >> 8 * (byte_addr & 3)) & 0xFF]
    return hit[0] if len(hit) == 1 else None


VISA_DM, VISA_SW = 0x80A00000, 0x800000     # DDR's VISA window: a DM byte address -> its sw (loader.ddr_sw)
L2_DM, L2_SW = 0x20000000, 0xB80000          # L2's: a DM byte address -> its sw (loader.l2_dm's inverse)

# -- (2.0, plugins.md 10.9) a unit's areas: the memory it needs besides its code ------------------------------------------
# Header word 7: A (bits 0-7, 0..AREA_MAX) | W << 8, W the words after the relocations (2 A + the const areas' words), so
# the DSP's index steps over them without reading them. After the relocations, A pairs: kind << 28 | flags << 20 |
# log2(align) << 16 | key, bytes (a voice's, with F_PERVOICE); then each const area's bytes, in area order, padded to a
# word. F_SHARED (the main session, 2026-12-15, for RIFT's transient scratch): every area of one KEY (1..0xFFFF) shares
# one grant, the first holder's size; a later one larger than the grant is refused; the grant is free when its last
# holder unloads. A key only with F_SHARED; a shared area is transient (F_NOZERO: never cleared, its holders write it
# before they read it) and not const; one unit names a key once.
# A relocation word with DATA_BIT names area j (bits AREA_SHIFT..+1) and the byte offset of a 48-bit instruction in the
# code (bits 0..27): its 32-bit field (FIELD32) holds area_link(j) + an offset inside the area at link time; the loader
# adds (the area's place - area_link(j)). Rising with the code's relocations by that offset, 6 bytes apart.
AREA_MAX = 4
A_L2, A_DDR, A_L1, A_CONST = 1, 2, 3, 4
F_PERVOICE, F_NOZERO, F_FALLBACK, F_SHARED = 1, 2, 4, 8   # F_FALLBACK: an L1 area to L2, an L2 area to DDR, when
F_ALL = F_PERVOICE | F_NOZERO | F_FALLBACK | F_SHARED       # its pool is full
KIND_SHIFT, FLAGS_SHIFT, ALIGN_SHIFT, KEY_MASK = 28, 20, 16, 0xFFFF
ALIGN_LOG_MIN, ALIGN_LOG_MAX = 2, 12        # a word .. 4 KB
VOICES = 16                                 # a per-voice area: VOICES x its stride
DATA_BIT = 1 << 31
AREA_SHIFT = 28
OFF_MASK = (1 << AREA_SHIFT) - 1
AREA_LINK0 = 0x90000000                     # area j links at AREA_LINK0 + j << 24 (no unit names it otherwise)
AREA_SPAN = 1 << 24                         # an area's link window (and its largest size)
FIELD32 = (4, 5, 2, 3)                      # the low 32 bits' bytes: bits 0-7, 8-15, 16-23, 24-31


def area_link(j: int) -> int:
    return AREA_LINK0 + (j << 24)


@dataclasses.dataclass(frozen=True)
class Area:
    kind: int
    flags: int
    align_log: int
    size: int                               # bytes (a voice's with F_PERVOICE; a const area's: its bytes' count)
    data: bytes = b""                       # a const area's bytes
    key: int = 0                            # F_SHARED's key

    def stride(self) -> int:
        a = 1 << self.align_log
        return -(-self.size // a) * a

    def total(self) -> int:
        return VOICES * self.stride() if self.flags & F_PERVOICE else self.stride()

    def pair(self) -> tuple[int, int]:
        return (self.kind << KIND_SHIFT | self.flags << FLAGS_SHIFT | self.align_log << ALIGN_SHIFT | self.key,
                self.size)


def area_bad(a: Area) -> str | None:
    """why lamps.c refuses area A, or None"""
    if a.kind not in (A_L2, A_DDR, A_L1, A_CONST):
        return f"kind {a.kind}"
    if a.flags & ~F_ALL or (a.flags & F_FALLBACK and a.kind not in (A_L1, A_L2)) or (a.kind == A_CONST and a.flags):
        return f"flags {a.flags:#x}"
    if not 0 <= a.key <= KEY_MASK or bool(a.key) != bool(a.flags & F_SHARED):
        return f"key {a.key:#x}: 1..0xffff with F_SHARED, else 0"
    if a.flags & F_SHARED and not a.flags & F_NOZERO:
        return "a shared area without F_NOZERO"
    if not ALIGN_LOG_MIN <= a.align_log <= ALIGN_LOG_MAX:
        return f"alignment 2^{a.align_log}"
    if a.size == 0 or a.total() > AREA_SPAN:
        return f"{a.size} bytes"
    if a.kind == A_CONST and len(a.data) != a.size:
        return "a const area's bytes"
    return None


def areas_words(areas: list[Area]) -> list[int]:
    """the words after the relocations: the pairs, then the const areas' bytes (each padded to a word)"""
    out = [w for a in areas for w in a.pair()]
    for a in areas:
        if a.kind == A_CONST:
            b = a.data + bytes(-len(a.data) % 4)
            out += list(struct.unpack(f"<{len(b) // 4}I", b))
    return out


def word7(areas: list[Area]) -> int:
    return len(areas) | len(areas_words(areas)) << 8


def parse_areas(r: bytes, hdr: int) -> list[Area] | None:
    """unit record R's areas (header word 7 and the words after its relocations), or None when they do not check"""
    _place, n, p, _s, nr, w7 = struct.unpack_from("<6I", r, 8)
    na, nw = w7 & 0xFF, w7 >> 8
    at = 4 * (hdr + n + 3 * p + nr)
    if na > AREA_MAX or len(r) != at + 4 * nw or nw < 2 * na:
        return None
    out, data_at = [], at + 8 * na
    for j in range(na):
        w0, size = struct.unpack_from("<2I", r, at + 8 * j)
        kind, flags = w0 >> KIND_SHIFT, (w0 >> FLAGS_SHIFT) & 0xFF
        align_log, key = (w0 >> ALIGN_SHIFT) & 0xF, w0 & KEY_MASK
        data = b""
        if kind == A_CONST:
            data = r[data_at:data_at + size]
            data_at += size + (-size % 4)
        a = Area(kind, flags, align_log, size, data, key)
        if area_bad(a):
            return None
        out.append(a)
    keys = [a.key for a in out if a.key]
    return out if data_at == len(r) and len(keys) == len(set(keys)) else None


def _key(w: int) -> int:
    return w & OFF_MASK if w & DATA_BIT else w


def data_reloc(j: int, off: int) -> int:
    """(10.9) a reference into area J by the instruction at byte OFF of the code"""
    assert 0 <= j < AREA_MAX and 0 <= off <= OFF_MASK and off % 2 == 0
    return DATA_BIT | j << AREA_SHIFT | off


def in_order(ws: list[int]) -> list[int]:
    """relocations as a record carries them: rising by the byte each one changes (a data one's offset)"""
    return sorted(ws, key=_key)


def _field32_spots(code_at: int, off: int) -> list[int]:
    return [code_at + off + at for at in FIELD32]


def place_record(r: bytes, new_place: int, hdr: int, l2: bool = False,
                 area_at: list[int] | None = None) -> bytes | None:
    """a lamp's unit record R (header HDR words, word 6 its relocation count, the relocations after the patches; its
    sizes, link place and code sum already checked) moved to NEW_PLACE -> the library's record (place NEW_PLACE, the code
    sum again, word 6 zero, no relocations, no areas), or None when a relocation or an area does not check. L2 (load on
    use, dnfw.waverider.lou): NEW_PLACE is a DM address in L2 (its code runs at sw L2_SW + (NEW_PLACE - L2_DM) / 2), as
    wr_ld leaves it LIVE there. AREA_AT: each area's place (plugins.md 10.9); default: its link address (a dry run)"""
    place, n, p, _s, nr = struct.unpack_from("<5I", r, 8)
    areas = parse_areas(r, hdr)
    if nr > RELOC_MAX or areas is None:
        return None
    area_at = [area_link(j) for j in range(len(areas))] if area_at is None else area_at
    if len(area_at) != len(areas):
        return None
    code_at, pat_at = 4 * hdr, 4 * (hdr + n)
    out = bytearray(r[:4 * (hdr + n + 3 * p)])
    pats = [struct.unpack_from("<3I", r, pat_at + 12 * j) for j in range(p)]
    lo = VISA_SW + (place - VISA_DM) // 2
    delta = (L2_SW + (new_place - L2_DM) // 2 if l2 else VISA_SW + (new_place - VISA_DM) // 2) - lo
    ws = struct.unpack_from(f"<{nr}I", r, pat_at + 12 * p)
    ks = [_key(w) for w in ws]
    if any(b < a + 6 for a, b in zip(ks, ks[1:])):   # rising, 6 bytes apart: no byte two relocations touch (lamps.c)
        return None
    for w in ws:
        if w & DATA_BIT:                    # (10.9) a reference into area j: its 32-bit field
            j, off = (w >> AREA_SHIFT) & 3, w & OFF_MASK
            if j >= len(areas) or off % 2 or off + 6 > 4 * n:
                return None
            spots = _field32_spots(code_at, off)
            v = sum(r[s] << 8 * k for k, s in enumerate(spots))
            if not area_link(j) <= v < area_link(j) + areas[j].total():
                return None
            v = (v + area_at[j] - area_link(j)) & 0xFFFFFFFF
            for k, s in enumerate(spots):
                out[s] = (v >> 8 * k) & 0xFF
            continue
        if w < 4 * n:
            if w % 2 or w + 6 > 4 * n:
                return None
            spots = [code_at + w + at for at in FIELD]
        else:
            lanes = [_patch_lane(pats, w + at) for at in FIELD]
            if None in lanes:
                return None
            spots = [pat_at + 12 * j + 8 + ((w + at) & 3) for j, at in zip(lanes, FIELD)]
        v = r[spots[0]] | r[spots[1]] << 8 | r[spots[2]] << 16
        if not lo - 1 <= v <= lo + 2 * n:
            return None
        v += delta
        for k, at in enumerate(spots):
            out[at] = (v >> 8 * k) & 0xFF
    code = struct.unpack_from(f"<{n}I", out, code_at)
    struct.pack_into("<I", out, 8, new_place)
    struct.pack_into("<3I", out, 20, sum(code) & 0xFFFFFFFF, 0, 0)
    return bytes(out)


def first_fit(taken: list[tuple[int, int]], nbytes: int, pool_bytes: int) -> int | None:
    """the lowest offset in the pool, a multiple of PLACE_ALIGN, where NBYTES fit beside TAKEN ([lo, hi) offsets)"""
    cands = sorted({0, *(-(-hi // PLACE_ALIGN) * PLACE_ALIGN for _lo, hi in taken)})
    for c in cands:
        if c + nbytes <= pool_bytes and not any(c < hi and c + nbytes > lo for lo, hi in taken):
            return c
    return None


def grown_record(rec: list[int], hdr: int, total: int) -> list[int]:
    """(lamp ABI 1.2, the limit's own test unit) the lamp record REC (HDR header words, no areas) with TOTAL relocations: copies
    of the instruction its first code relocation names appended after its code, each one more relocation (its field an
    address inside the unit, as the original's). Never run: the unit's own code ends before them. Its code words, sum and
    relocations fixed up; its patches as they were"""
    _magic, _mach, _place, n, p, _s, nr, w7 = rec[:8]
    if w7 or not nr <= total:
        raise ValueError(f"grown_record: areas {w7:#x} or {nr} relocations already, {total} asked")
    code = bytearray(struct.pack(f"<{n}I", *rec[hdr:hdr + n]))
    pats, rs = rec[hdr + n:hdr + n + 3 * p], rec[hdr + n + 3 * p:hdr + n + 3 * p + nr]
    x0 = next(w for w in rs if not w & DATA_BIT and w < 4 * n)
    one, first = bytes(code[x0:x0 + 6]), len(code)
    code += one * (total - nr)
    code += bytes(-len(code) % 4)
    n2 = len(code) // 4
    words = list(struct.unpack(f"<{n2}I", code))
    new = in_order(list(rs) + [first + 6 * j for j in range(total - nr)])
    return [*rec[:3], n2, p, sum(words) & 0xFFFFFFFF, total, 0, *words, *pats, *new]
