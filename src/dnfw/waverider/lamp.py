"""2.0 lamp files, stage 2 M2 (docs/design/dsp-load/plugins.md 3.2): the reference that writes them, and what the
ColdFire (csrc/sampler/lamps.c) makes of a set of them at power-on: the DSP library after the tables, and each lamp's
state. The lamps repository builds its files with `pack`; the emulator holds lamps.c to `library`.

All words little-endian. The header (64 bytes), the libs (12 bytes each), the entries (24 bytes each), their bytes:
see lamps.c's head comment, which this mirrors field for field.
"""
from __future__ import annotations

import json
import pathlib
import struct
import zlib
from dataclasses import dataclass, field

MAGIC = 0x504D4C57                          # "WLMP" in memory
FORMAT = 1
FORMAT_ABI = 2                              # (ABI 1.0) an ABI lamp's header: key 0, +40 the lamp ABI it needs
HDR = 64
LIB = 12
ENTRY = 24
LIBS_MAX = 8
ENTRIES_MAX = 64
FILE_MAX = 0x20000                          # lamps.c LAMP_FILE_MAX: a small lamp, read whole; a big lamp's piece 0
# (2.2, Voyce: a 0.85 MB lamp) a big lamp: FILE_MAX < its bytes <= BIG_MAX (lamps.c LAMP_BIG_MAX, the library's store
# sampler.machines LIB_STORE), at most BIG_LAMPS of them a power-on (those that passed their CRCs; past them LS_BIG).
# Laid out (else LS_BIG): no libs, every entry but the last inside piece 0, the last a unit from piece 0 to the file's
# end, its import words within it; that unit's code, patches, relocations and areas' table inside piece 0 (else its
# abi_resolve refuses it, W_IMPORT, or unit_take, W_RECORD). lamps.c reads the rest 64 KB at a time (BIG_WIN)
BIG_MAX = 0x200000
BIG_WIN = 0x10000
BIG_LAMPS = 2
LAMPS_MAX = 32
FMT = 0x4C                                  # the library entry's format (lib.c LIB_LAMP_FMT)
KIND_UNIT = 1
KIND_CF = 3                                 # (lamp ABI 1.2) a ColdFire module (dnfw.waverider.cflamp, lamps.c cf_part)
KIND_DESC = 2                               # (2.0 stage 3 item 3) an insert genie's description (dnfw.waverider.lampdesc)

# a lamp's state (LAMPS STATUS)
# LS_ABI: 2.0.0's only (a lamp of another major or a later minor); since 2.1 a lamp of another lamp ABI is LS_OTHER: for
# another Wishes version, skipped quietly (no error, no notice: the User, 2026-12-25, "at power we load the lamps we can")
LS_OK, LS_PART, LS_READ, LS_FORM, LS_CRC, LS_BASE, LS_BIG, LS_LIB, LS_UNSEEN, LS_DUP, LS_ABI, LS_OTHER = range(12)
LS_CF = 12                                  # (lamp ABI 1.2) its ColdFire part refused (Status.cf_why): the lamp whole
STATE_TEXT = {LS_OK: "accepted", LS_PART: "accepted, some genies refused", LS_READ: "the +Drive refused the read",
              LS_FORM: "not a lamp file", LS_CRC: "a CRC failed", LS_BASE: "built for another base",
              LS_BIG: "too large", LS_LIB: "a lib it needs is missing", LS_UNSEEN: "not read",
              LS_DUP: "a lamp with this id is in already", LS_ABI: "needs another lamp ABI",
              LS_OTHER: "for another Wishes version", LS_CF: "its ColdFire part refused"}
QUIET_STATES = frozenset({LS_OTHER})        # states that are no error: a lamp another slot's Wishes uses


STATUS_BYTES = 160                          # lamps.c LAMP_STAT_BYTES: a lamp's status record


def base_key() -> int:
    """this build's base key: the tables' checksum (READY's second word, link.c tbl_sum), which a lamp names in its header"""
    from ..md import core as md_core
    from ..sampler import machines as SM
    return SM.table_sum(md_core.tables_bytes())


ABI_RECORD = pathlib.Path(__file__).with_name("lamp_abi.json")


def _abi_entries() -> list[dict]:
    return json.loads(ABI_RECORD.read_text(encoding="utf-8"))["versions"]


def abi_versions() -> list[tuple[tuple[int, int], int | None]]:
    """the base's lamp ABI record (lamp_abi.json): each entry's (major, minor) and base key (None from 1.0 on: an ABI lamp
    names no base, plugins.md 12), in the file's order"""
    out = []
    for e in _abi_entries():
        major, minor = (int(x) for x in str(e["version"]).split("."))
        out.append(((major, minor), int(str(e["base_key"]), 16) if "base_key" in e else None))
    return out


def abi() -> tuple[int, int]:
    """this base's lamp ABI version (LAMPS STATUS reports it; cpage's LD_ABI): the record's last entry whose imports this tree
    has. That is the last entry in the tree as it is committed; one made with DN2_CHAIN=0 or DN2_STEREO=0 has not all of 1.1's"""
    from . import imports
    have = set(imports.NAMES)
    return [v for v, names in abi_imports() if names <= have][-1]


def abi_imports() -> list[tuple[tuple[int, int], set[str]]]:
    """each entry's version and its imports' names (none before 1.0)"""
    return [(v, {x["name"] for x in e.get("imports", ())}) for (v, _k), e in zip(abi_versions(), _abi_entries())]


def abi_services() -> list[tuple[str, ...] | None]:
    """(2.0 stage 3 item 2) each version's DSP service table (lamp_abi.json "dsp_services"; None before item 2)"""
    return [tuple(e["dsp_services"]) if "dsp_services" in e else None for e in _abi_entries()]


def abi_problems(key: int, services: tuple[str, ...] | None = None, tree: dict | None = None) -> list[str]:
    """the gate's abi step: the record only grows (versions rising, no key twice).
    Before 1.0 (plugins.md 5) its last entry names KEY, this tree's base key: a changed key needs a new version.
    From 1.0 on (plugins.md 12) no entry names a key: the 1.x entries extend each other within a major and the last one's
    lists are the tree's (dnfw.waverider.abi1.problems; TREE: abi1.tree_lists(), computed when not given).
    (item 2) SERVICES, the base's DSP service table (dnfw.inserts.design.ABI_DSP): the last entry's list; each recorded
    list only ever grows at its end (an entry's meaning never changes)"""
    vs = abi_versions()
    svs = [s for s in abi_services() if s is not None]
    bad_s = [f"the DSP services {list(b)} do not extend {list(a)}: entries are only appended" for a, b in zip(svs, svs[1:])
             if b[:len(a)] != a]
    if services is not None and (not svs or abi_services()[-1] != tuple(services)):
        bad_s.append(f"the base's DSP services are {list(services)}, the record's last entry has "
                     f"{list(abi_services()[-1]) if abi_services()[-1] else 'none'}: append a version with them")
    bad = [f"version {b[0][0]}.{b[0][1]} after {a[0][0]}.{a[0][1]}: versions must rise" for a, b in zip(vs, vs[1:])
           if b[0] <= a[0]]
    keys = [k for _v, k in vs if k is not None]
    bad += [f"base key {k:#010x} in two entries" for k in sorted(set(keys)) if keys.count(k) > 1]
    bad += [f"version {v[0]}.{v[1]} names a base key: from 1.0 on an entry names none" for v, k in vs
            if v[0] >= 1 and k is not None]
    bad += [f"version {v[0]}.{v[1]} names no base key" for v, k in vs if v[0] < 1 and k is None]
    if not vs:
        bad.append("no version recorded")
    elif vs[-1][0][0] >= 1:
        from . import abi1
        bad += abi1.problems(_abi_entries(), abi1.tree_lists() if tree is None else tree, _pool_words())
    elif vs[-1][1] != key & 0xFFFFFFFF:
        bad.append(f"the base key is {key & 0xFFFFFFFF:#010x}, the record's last entry ({vs[-1][0][0]}.{vs[-1][0][1]}) "
                   f"names {vs[-1][1]:#010x}: the base changed, so append a new version with this key to {ABI_RECORD.name}")
    return bad + bad_s


def _pool_words() -> list[int]:
    """PERC's constant pool as this tree built it (csrc/waverider/sharc/perc_pool.json)"""
    from .loader import SHARC
    return json.loads((SHARC / "perc_pool.json").read_text(encoding="utf-8"))["words"]


def room(tables_len: int = 0) -> int:
    """the library body's bytes lamps.c may fill: (2026-12-20) its own store in DDR (sampler.machines LIB_STORE) less the
    library's header, whatever the tables' length (TABLES_LEN, kept for the callers). The ColdFire keeps no copy of the
    body: link.c reads each piece from the lamps' files as it sends it (lamps.c smp_lamps_lib_get)"""
    from ..sampler import machines as SM
    from . import loader as LD
    return SM.LIB_STORE - 4 * LD.LIB_HDR


@dataclass(frozen=True)
class Entry:
    kind: int
    genie: int
    data: bytes
    version: int = 1
    imports: int = 0                        # (ABI 1.0) a version 3 unit: its import words at the data's end (the u16 at 6)


@dataclass(frozen=True)
class Lamp:
    id: str
    name: str
    base_key: int
    entries: tuple[Entry, ...]
    version: tuple[int, ...] = (0, 1)       # (major, minor[, build]): +16 major u16, +18 minor u8, +19 build u8
    order_hint: int = 0
    libs: tuple[tuple[str, int, int], ...] = field(default_factory=tuple)
    abi: tuple[int, int] | None = None      # (ABI 1.0) an ABI lamp (format 2, key 0): the lamp ABI it needs


def _name(s: str, n: int) -> bytes:
    b = s.encode("ascii")
    if len(b) > n:
        raise ValueError(f"{s!r}: more than {n} characters")
    return b.ljust(n, b"\0")


def version_bytes(version: tuple[int, ...]) -> bytes:
    """(2.1, the User 2026-12-25) a lamp's version, +16: major (u16), minor (u8), build (u8; 0 when not given). An ABI
    lamp's is its lamp ABI and a build that goes up when the lamp changes at the same ABI: 1.1.0. The bytes of a version
    of two numbers (0.1, every lamp before 2.1) are the old u16, u16 ones; a reader of two u16 shows X.Y for X.Y.0"""
    if len(version) not in (2, 3):
        raise ValueError(f"version {version}: (major, minor) or (major, minor, build)")
    major, minor, build = (*version, 0)[:3]
    if not (0 <= major <= 0xFFFF and 0 <= minor <= 0xFF and 0 <= build <= 0xFF):
        raise ValueError(f"version {version}: major 0..65535, minor and build 0..255")
    return struct.pack("<HBB", major, minor, build)


def version_of(data: bytes, at: int = 16) -> tuple[int, int, int]:
    """a lamp file's (or a status record's, AT 6) version: (major, minor, build)"""
    return struct.unpack_from("<HBB", data, at)


def version_text(data: bytes, at: int = 16) -> str:
    """"1.1.0" """
    return "%d.%d.%d" % version_of(data, at)


def pack(lamp: Lamp) -> bytes:
    """-> the lamp file"""
    if not 1 <= len(lamp.entries) <= ENTRIES_MAX or len(lamp.libs) > LIBS_MAX:
        raise ValueError("1..64 entries, 8 libs at most")
    libs = b"".join(_name(n, 8) + struct.pack("<HH", major, minor) for n, major, minor in lamp.libs)
    at = HDR + len(libs) + ENTRY * len(lamp.entries)
    table, data = b"", b""
    for e in lamp.entries:
        body = e.data + bytes(-len(e.data) % 4)
        table += struct.pack("<BBHHHIIII", e.kind, 0, e.genie, e.version, e.imports, at + len(data), len(e.data),
                             zlib.crc32(e.data), 0)
        data += body
    rest = libs + table + data
    total = HDR + len(rest)
    abi = 0 if lamp.abi is None else lamp.abi[0] << 16 | lamp.abi[1]
    head = (struct.pack("<IHH", MAGIC, FORMAT if lamp.abi is None else FORMAT_ABI, HDR) + _name(lamp.id, 8)
            + version_bytes(lamp.version)
            + _name(lamp.name, 12) + struct.pack("<BBH", lamp.order_hint, len(lamp.libs), len(lamp.entries))
            + struct.pack("<IIII", 0 if lamp.abi is not None else lamp.base_key & 0xFFFFFFFF, abi, total,
                          zlib.crc32(rest)))
    head += struct.pack("<I", zlib.crc32(head)) + bytes(8)
    assert len(head) == HDR
    return head + rest


def unit_entry(record_words: list[int], genie: int) -> Entry:
    """a kind 1 entry from one unit record as a lamp carries it (dnfw.waverider.loader.lamp_record: the library's record,
    header word 6 its relocation count, the relocations after the patches; dnfw.waverider.reloc)"""
    from . import reloc
    return Entry(KIND_UNIT, genie, struct.pack(f"<{len(record_words)}I", *record_words), reloc.UNIT_ENTRY_VERSION)


class IncompleteImports(ValueError):
    """an ABI unit whose import words do not cover every reference of its assembly (abirec.incomplete)"""


def abi_unit_entry(record_words: list[int], import_words: list[int], genie: int, refs: list) -> Entry:
    """(ABI 1.0) a kind 1 entry of version 3: an ABI record (dnfw.waverider.abirec.abi_record) and its import words.
    REFS: every reference to the base its unit's assembly makes (imports.unit_refs / refs_of). Refused (IncompleteImports)
    when a reference has no word or a word names none (the left-out import word: abirec.incomplete): no lamp is packed
    without its references known (the hostile test lamps build their entries by hand: raw_abi_entry)"""
    from . import abirec
    if bad := abirec.incomplete(list(record_words), list(import_words), refs):
        raise IncompleteImports("; ".join(bad[:4]) + (f" (and {len(bad) - 4} more)" if len(bad) > 4 else ""))
    return raw_abi_entry(record_words, import_words, genie)


def raw_abi_entry(record_words: list[int], import_words: list[int], genie: int, version: int | None = None) -> Entry:
    """an ABI unit entry as given, NOT checked: the hostile test lamps only (scripts/emu_lamps_abi.py, test_lamps_abi.py)"""
    from . import reloc
    ws = list(record_words) + list(import_words)
    return Entry(KIND_UNIT, genie, struct.pack(f"<{len(ws)}I", *ws), reloc.UNIT_ENTRY_ABI if version is None else version,
                 len(import_words))


def genie_entries(record_words: list[int], desc: Entry) -> tuple[Entry, Entry]:
    """a genie as a lamp carries it: its unit (kind 1) and its description DESC (kind 2, lampdesc.entry / machine_entry),
    under ONE genie word, the description's. lamps.c (lampgen.c lg_desc, LAMPS STATUS op 3) gives a unit its kind, type
    and name from the description with the same genie word: a unit under another word reads kind 0, no name (the DN2's
    round of 2026-12-14, finding A: dn2lamps packed every unit under genie 0)"""
    if desc.kind != KIND_DESC:
        raise ValueError("genie_entries: DESC is no description (kind 2)")
    return unit_entry(record_words, genie=desc.genie), desc


def unpaired(lamp: Lamp) -> list[int]:
    """the genie words of LAMP's descriptions that no unit of the lamp carries (each such description names no genie:
    op 3 shows its unit with no kind, type or name). A shipped lamp has none (tools/dn2lamps.py refuses to pack one)"""
    units = {e.genie & 0xFFF for e in lamp.entries if e.kind == KIND_UNIT}   # (stage 2) a genie's parts: bits 12-13
    return [e.genie for e in lamp.entries if e.kind == KIND_DESC and e.genie not in units]


# -- LAMPS STATUS op 3 (lamps.c, csrc/sampler/lampgen.c; plugins.md 3.4): one record a genie (a kind 1 entry) ----------
GEN_MAX = 256                               # lamps.c LAMP_GEN_MAX: genie records, every lamp's, in reading order
GEN_BYTES = 24                              # lampgen.c LG_BYTES
GEN_PER_REPLY = 8                           # lampgen.c LG_PER_REPLY
GEN_REPLY_FORMAT = 1
GS_IN, GS_OUT, GS_NODESC = 0, 1, 2          # in; refused at power-on; in, its description refused
# why (lamps.c W_*): its entry (outside the file, CRC); its unit record; a relocation; a machine an earlier unit has; no
# room in the library (bytes or units); its description does not check; its description's type is an earlier one's
W_ENTRY, W_RECORD, W_RELOC, W_DUP, W_ROOM, W_DESC, W_DESC_DUP = 1, 2, 3, 4, 5, 6, 7
W_WIDE = 8                                  # (2026-12-18) every runtime slot of the wide machines is taken
W_IMPORT = 9                                # (ABI 1.0) an import or a site that does not resolve (lamps.c abi_resolve)
WHY_TEXT = {0: "", W_ENTRY: "entry outside the file or CRC", W_RECORD: "unit record", W_RELOC: "relocation",
            W_DUP: "machine of an earlier unit", W_ROOM: "no room in the library", W_DESC: "description",
            W_DESC_DUP: "description's type taken", W_WIDE: "no slot left for a wide machine (32)",
            W_IMPORT: "an import or a site this base does not have"}
KIND_TEXT = {0: "?", 1: "insert", 2: "machine", 3: "machine", 4: "wide machine"}   # the WDSC description's class (0: none read)
POOL_TEXT = {0: "not in the pool", 1: "copying", 2: "LIVE", 3: "POOL FULL", 0xFF: "-"}
POOL_NONE = 0xFF                            # a genie refused at power-on


@dataclass
class GenieStatus:
    entry: int
    genie: int
    state: int
    why: int
    unit: int                               # its index in the library (POOL_NONE: refused)
    kind: int = 0
    type: int = -1                          # (-1: the genie word's low byte)
    name: str = ""

    def type_byte(self) -> int:
        return self.genie & 0xFF if self.type < 0 else self.type


@dataclass
class Status:
    state: int = LS_UNSEEN
    genies: int = 0
    accepted: int = 0
    refused_mask: int = 0
    genie_list: list[GenieStatus] = field(default_factory=list)   # (op 3) as recorded (GEN_MAX in all at most)
    cf: int = 0                             # (lamp ABI 1.2, the record's 148..150) 1: it has a ColdFire part (kind 3),
    cf_in: int = 0                          # 1: that part is in,
    cf_why: int = 0                         # its why when refused (W_ENTRY, cflamp.W_CF...)


@dataclass
class CfPool:
    """(lamp ABI 1.2) the ColdFire modules taken so far at one power-on (cfmods.c): this build's CF base key, the pool's
    bytes used, the hooks' table (id -> entry address) and the modules' bytes (address -> bytes)"""
    key: int = 0
    used: int = 0
    table: dict = field(default_factory=dict)
    mem: dict = field(default_factory=dict)
    chain: list = field(default_factory=list)   # (2.2.0) the shared hooks' takers, in order: (id, entry) (cflamp.SHARED)
    recs: list = field(default_factory=list)    # (2.2.0) each module in: its record's (length, CRC-32) (cfmods.c cf_same)


def genies_reply(gs: list[GenieStatus], first: int, pool) -> bytes:
    """lampgen.c lg_reply: op 3's reply for a lamp whose genie records are GS, from genie FIRST; POOL(unit) its pool
    state now (lou.c lou_unit_state)"""
    out = b""
    part = gs[first:first + GEN_PER_REPLY]
    for g in part:
        name = g.name.encode("ascii")[:12].ljust(12, b"\0")
        out += bytes([g.entry, g.kind, g.state, g.why, POOL_NONE if g.unit == POOL_NONE else pool(g.unit),
                      g.type_byte()]) + name
    return bytes([GEN_REPLY_FORMAT, len(gs) & 0xFF, first & 0xFF, len(part)]) + out


def parse_genies_reply(p: bytes) -> tuple[int, int, list[dict]]:
    """op 3's reply -> (genies of the lamp, first, the records as dicts)"""
    if len(p) < 4 or p[0] != GEN_REPLY_FORMAT or len(p) < 4 + 18 * p[3]:
        raise ValueError("not an op 3 reply")
    recs = []
    for k in range(p[3]):
        o = p[4 + 18 * k: 22 + 18 * k]
        recs.append({"entry": o[0], "kind": o[1], "state": o[2], "why": o[3], "pool": o[4], "type": o[5],
                     "name": o[6:18].split(b"\0")[0].decode("ascii", "replace")})
    return p[1], p[2], recs


def filter_name(genie: int) -> str:
    """lampgen.c lg_filter_name: a filter unit's name (it carries no description): an A2 model's as M.SEL names it, FILTER 2's;
    "" for any other genie word"""
    from . import lou, msel
    if genie == lou.F2_KEY:
        return "FILTER 2"
    return msel.FILTER_NAMES.get(genie - lou.FILT_KEY, "") if 7 <= genie - lou.FILT_KEY <= 11 else ""


def _desc_name(r: bytes) -> str:
    """lampgen.c lg_desc: a description's name (a machine's 6 bytes at 65, a class 3 machine's 6 at 8 (plugins.md 10.9),
    an insert's 4 at 8), printable ASCII only"""
    s, n = {2: (65, 6), 3: (8, 6), 4: (8, 6)}.get(r[4], (8, 4))
    out = ""
    for c in r[s:s + n]:
        if not 0x20 <= c < 0x7F:
            break
        out += chr(c)
    return out


@dataclass(frozen=True)
class Content:
    """(2.1, the User 2026-12-26: see what is in a lamp before installing it) one description a lamp file carries"""
    kind: int                               # the description's class: 1 insert, 2 and 3 machine, 4 wide machine
    type: int                               # its type byte (a wide machine: its class 3 type)
    name: str                               # its name as the DN2 shows it (_desc_name)
    word: int = 0                           # a wide machine's number (its last 4 bytes), else 0


def contents(data: bytes) -> list[Content]:
    """lamp file DATA -> its descriptions in the file's order, read from the bytes alone (no DN2; site/parts/lamps.html and
    wishes-lamps.js read them the same way); ValueError when DATA is not a lamp file or an entry lies outside it"""
    if len(data) < HDR or struct.unpack_from("<I", data)[0] != MAGIC:
        raise ValueError("not a lamp file")
    libs, n = data[33], struct.unpack_from("<H", data, 34)[0]
    out = []
    for k in range(n):
        kind, _z, _g, _v, _i, off, ln, _crc, _r = struct.unpack_from("<BBHHHIIII", data, HDR + LIB * libs + ENTRY * k)
        if off + ln > len(data):
            raise ValueError(f"entry {k} outside the file")
        r = data[off:off + ln]
        if kind != KIND_DESC or len(r) < 8:
            continue
        word = struct.unpack_from("<I", r, len(r) - 4)[0] if r[4] == 4 and len(r) >= 28 else 0
        out.append(Content(r[4], r[5], _desc_name(r), word))
    return out


class Wide(list):
    """(2026-12-18) the wide machines' runtime slots, lamps.c smp_wide: entry k is type byte WIDE_FIRST + k's machine word"""

    def __init__(self) -> None:
        super().__init__()
        self.described: set[int] = set()        # the slots whose description is taken (smp_wide_d3)

    def slot(self, word: int) -> int:
        from ..engines.machines import WIDE_FIRST
        return WIDE_FIRST + self.index(word) if word in self else 0

    def join(self, word: int) -> int:
        from ..engines.machines import WIDE_N
        if word not in self and len(self) < WIDE_N:
            self.append(word)
        return self.slot(word)


def wide_ok(word: int) -> bool:
    """lamps.c wide_ok: a lamp owner's machine"""
    from . import lampdesc as LDS
    return bool(word & LDS.WIDE_BIT) and LDS.WIDE_OWNER_LO <= (word & ~LDS.WIDE_BIT) >> 9 <= LDS.WIDE_OWNER_HI


def wide_patch(a: int, adr: int) -> list[int]:
    """lamps.c wide_patch: the JUMP (6 bytes at DM address A: 3E 06 hh 00 ll mm) to ADR as the record's two patches"""
    field = {a + 2: adr >> 16 & 0xFF, a + 4: adr & 0xFF, a + 5: adr >> 8 & 0xFF}
    out = []
    for at in (a & ~3, (a & ~3) + 4):
        out += [at, sum(0xFF << 8 * b for b in range(4) if at + b not in field),
                sum(field[at + b] << 8 * b for b in range(4) if at + b in field)]
    return out


def wide_adr(r: bytes, LD) -> int | None:
    """lamps.c wide_record_bad: the wide record R has slot WIDE_FIRST's two patches and their one relocation, its last ->
    the JUMP's address; None refused"""
    from . import reloc
    n, p, nr = struct.unpack_from("<I", r, 12)[0], *(struct.unpack_from("<I", r, at)[0] for at in (16, 24))
    pat = 4 * (LD.UNIT_HDR + n)
    g = LD.wide_gtab_dm()
    if p != 2 or not nr:
        return None
    rs = struct.unpack_from(f"<{nr}I", r, pat + 24)
    if rs[-1] != g or (nr > 1 and not rs[-2] & reloc.DATA_BIT and rs[-2] >= 4 * n):
        return None
    got = list(struct.unpack_from("<6I", r, pat))
    b = {got[3 * j] + k: got[3 * j + 2] >> 8 * k & 0xFF for j in range(2) for k in range(4)}
    if not {g + 2, g + 4, g + 5} <= set(b):
        return None
    adr = b[g + 2] << 16 | b[g + 5] << 8 | b[g + 4]
    return adr if got == wide_patch(g, adr) else None


def wide_record(r: bytes, slot: int, LD) -> bytes:
    """lamps.c unit_take: the wide unit R as the library has it, for the runtime slot SLOT"""
    from ..engines.machines import WIDE_FIRST
    from . import lou
    n, nr = struct.unpack_from("<I", r, 12)[0], struct.unpack_from("<I", r, 24)[0]
    pat, a, out = 4 * (LD.UNIT_HDR + n), LD.wide_gtab_dm() + 6 * (slot - WIDE_FIRST), bytearray(r)
    struct.pack_into("<I", out, 4, lou.MACH_ID + slot)
    struct.pack_into("<6I", out, pat, *wide_patch(a, wide_adr(r, LD)))
    struct.pack_into("<I", out, pat + 24 + 4 * (nr - 1), a)
    return bytes(out)


def wide_reply(wide: Wide, names: dict[int, str], first: int) -> bytes:
    """lamps.c wide_reply (LAMPS STATUS op 4): the wide machines from slot index FIRST; NAMES: type byte -> description's name"""
    from ..engines.machines import WIDE_FIRST
    part = wide[first:first + WIDE_PER_REPLY]
    out = bytes([1, len(wide), first & 0xFF, len(part)])
    for k, w in enumerate(part, WIDE_FIRST + first):
        out += struct.pack("<BBHH8s", k, 0, (w & 0x7FFFFFFF) >> 9, w & 511, names.get(k, "").encode("ascii")[:7])
    return out


WIDE_PER_REPLY = 8


def parse_wide_reply(p: bytes) -> tuple[int, int, list[dict]]:
    """op 4's reply -> (wide machines in, first, [type, owner, machine, name])"""
    if len(p) < 4 or p[0] != 1 or len(p) < 4 + 14 * p[3]:
        raise ValueError("not an op 4 reply")
    out = []
    for k in range(p[3]):
        t, _z, owner, machine, name = struct.unpack_from("<BBHH8s", p, 4 + 14 * k)
        out.append({"type": t, "owner": owner, "machine": machine, "name": name.split(b"\0")[0].decode("ascii", "replace")})
    return p[1], p[2], out


def _unit_why(r: bytes, taken: list[tuple[int, int]], room_left: int, LD, wide: Wide | None = None) -> int:
    """lamps.c unit_take: a lamp's unit record R -> 0 taken ((machine, code words) appended to TAKEN), else why (W_*).
    Format 3, load on use: R goes into the library as it is, its relocations kept, wr_ld places it in L2 when a slot
    needs it (dnfw.waverider.lou); every relocation checked here once (a dry run of dnfw.waverider.reloc.place_record).
    ROOM_LEFT: the bytes it may take, its zero words before it included"""
    from . import reloc
    if len(r) < 4 * LD.UNIT_HDR or len(r) % 4:
        return W_RECORD
    magic, mach, place, n, p, s, nr, w7 = struct.unpack_from("<8I", r)
    if (magic != LD.UNIT_MAGIC or n == 0 or n > LD.POOL_BYTES // 4 or p > LD.MAX_PATCHES or nr > reloc.RELOC_MAX
            or len(r) != 4 * (LD.UNIT_HDR + n + 3 * p + nr + (w7 >> 8)) or reloc.parse_areas(r, LD.UNIT_HDR) is None):
        return W_RECORD
    off = (place - LD.POOL_DM) & 0xFFFFFFFF                 # the link place: inside the pool
    if place % 4 or off >= LD.POOL_BYTES or 4 * n > LD.POOL_BYTES - off:
        return W_RECORD
    code = struct.unpack_from(f"<{n}I", r, 4 * LD.UNIT_HDR)
    if sum(code) & 0xFFFFFFFF != s:
        return W_RECORD
    if len(taken) >= LD.MAX_UNITS or len(r) > room_left:
        return W_ROOM
    from ..engines.machines import WIDE_FIRST, WIDE_N
    from . import lampdesc as LDS, lou
    wide, word = Wide() if wide is None else wide, mach if mach & LDS.WIDE_BIT else 0
    if word:                                    # (2026-12-18) its slot's genie word; a new slot only once it is taken
        if not wide_ok(word):
            return W_RECORD
        if not wide.slot(word) and len(wide) >= WIDE_N:
            return W_WIDE
        mach = lou.MACH_ID + (wide.slot(word) or WIDE_FIRST + len(wide))
    elif WIDE_FIRST <= (mach & lou.ID_MASK) - lou.MACH_ID < WIDE_FIRST + WIDE_N:
        return W_RECORD
    if any(m == mach for m, _n in taken):
        return W_DUP
    if reloc.place_record(r, place, LD.UNIT_HDR) is None or (word and wide_adr(r, LD) is None):
        return W_RELOC
    if word:
        wide.join(word)
    taken.append((mach, n))
    return 0


IMPORTS_MAX = 1024                          # lamps.c LD_IMPORTS_MAX (abi1.IMPORTS_MAX)


def _abi_resolve(r: bytes, ni: int, tables=None) -> bytes | None:
    """(ABI 1.0) an ABI unit's entry bytes R (the record, then NI import words) -> the record resolved for this build
    (abirec.resolve with TABLES, default abirec.build_tables()), or None refused"""
    from . import abirec
    tables = abirec.build_tables() if tables is None else tables
    ws = list(struct.unpack(f"<{len(r) // 4}I", r))
    rec, imps = ws[:len(ws) - ni], ws[len(ws) - ni:]
    out = abirec.resolve(rec, imps, *tables)
    return None if out is None else struct.pack(f"<{len(out)}I", *out)


def _unit_take(r: bytes, taken: list[tuple[int, int]], room_left: int, LD) -> bytes | None:
    """the library's record for R (as it is), or None when refused (_unit_why says why)"""
    return None if _unit_why(r, taken, room_left, LD) else bytes(r)


def library(files: list[tuple[bytes, int]], base_key: int, room: int,
            unreadable: frozenset[int] = frozenset(), descs: list[bytes] | None = None,
            lib_at: int | None = None, wide: Wide | None = None, base_abi: tuple[int, int] | None = None,
            tables=None, cf: CfPool | None = None) -> tuple[bytes, list[Status]]:
    """what lamps.c makes of FILES (each a lamp file and its LAMP ORDER value, in the library's index order) -> the
    library's bytes after the tables, and each file's status. ROOM: the body's bytes it may take. UNREADABLE: the
    files (indices) whose +Drive read fails (LS_READ: nothing of them taken, its id not held). DESCS (item 3), when
    given, gets the insert descriptions taken (kind 2), in order: lamps.c's smp_lamps_desc. LIB_AT: the library's DDR
    address (each record's zero words before it depend on it; default this build's, dnfw.waverider.loader.lib_ddr). WIDE,
    when given, gets the wide machines' slots (lamps.c smp_wide). (ABI 1.0) BASE_ABI: the base's lamp ABI (default this
    tree's, abi()); TABLES: its imports' and sites' tables (default this build's, abirec.build_tables()). (lamp ABI 1.2)
    CF, when given, gets the ColdFire modules taken (its key: the base's CF key; default: this build's, cflamp.base_key(),
    read only when a lamp has a ColdFire part)"""
    descs = [] if descs is None else descs
    wide = Wide() if wide is None else wide
    from . import loader as LD
    at = (LD.lib_ddr() if lib_at is None else lib_at) + 4 * LD.LIB_HDR
    status = [Status() for _ in files]
    order = sorted(range(len(files)), key=lambda i: (files[i][1], i))
    taken: list[tuple[int, int]] = []        # (machine, code words): the units in, in library order
    ids: set[bytes] = set()                 # the ids of the lamps in (LAMP ORDER): a second lamp of one id is refused
    ngen = [0]                              # (op 3) the genie records so far, every lamp's (GEN_MAX at most)
    bigs = [0]                              # (2.2) the big lamps read so far (BIG_LAMPS at most)
    body = b""
    for i in order:
        f, st = files[i][0], status[i]
        if (i in unreadable and HDR <= len(f) <= BIG_MAX        # (lamps.c: the sizes come from the index, then the read)
                and not (len(f) > FILE_MAX and bigs[0] >= BIG_LAMPS)):
            st.state = LS_READ
            continue
        st.state, body = _one(f, st, base_key, taken, body, room, LD, ids, descs, at, i, ngen, wide,
                              abi() if base_abi is None else base_abi, tables, cf, bigs)
        if st.state in (LS_OK, LS_PART):
            ids.add(f[8:16])
    words = struct.unpack(f"<{len(body) // 4}I", body)
    head = struct.pack("<5I", LD.LIB_MAGIC, LD.VERSION, len(taken), len(words), sum(words) & 0xFFFFFFFF)
    return head + body, status


DESC_MAX = 64                               # lamps.c DESC_MAX: the descriptions taken at most
DESC3_MAX = 64                              # (10.9 #6) lamps.c DESC3_MAX: the class 3 ones, the wide ones with them
DESC3_POOL = 24576                          # ... and DESC3_POOL: their bytes, one after another
DESC3_BYTES = 936                           # lampdesc.BYTES3_MAX (test_lampdesc3 holds it: lampdesc needs the MD image)


def _desc_why(r: bytes, descs: list[bytes], wide: Wide | None = None) -> int:
    """lamps.c desc_take: 0 a description it takes (and appends to DESCS): an insert genie's (class 1) or (item 7) a
    machine genie's (class 2), (plugins.md 10.9 #6) a machine genie with a record map (class 3); one a class and type, a
    machine type one description of class 2 or 3 (W_DESC_DUP); else W_DESC"""
    from ..engines.machines import FIXED_LAMP_TYPES as kept     # one set for classes 2 and 3, as lamps.c's one mask (MACH_GENIE_HI / LO)
    from ..inserts import design as D
    from . import lampdesc as LDS, syngenie as SG
    from ..sampler import dt2lamp as DT
    DT2_KEY = (DT.KEY_TYPE,) if DT.on() else ()   # (2.1) ONESHOT's type: the dt2 lamp's one description (cpage.py MACH_GENIE_LO)

    def machine(x: bytes) -> bool:
        return x[4] in (LDS.CLASS_MACHINE, LDS.CLASS_MACHINE3)
    if len(r) >= LDS.HDR3 and r[:4] == LDS.MAGIC.to_bytes(4, "little") and r[4] == LDS.CLASS_WIDE:
        # (2026-12-18) a wide machine's: taken as a class 3 description on its runtime slot
        taken3 = [x for x in descs if x[4] == LDS.CLASS_MACHINE3]
        if len(r) - 4 > LDS.BYTES3_MAX or len(taken3) >= DESC3_MAX or sum(map(len, taken3)) + len(r) - 4 > DESC3_POOL:
            return W_DESC
        try:
            _d, word = LDS.parse_wide(r)
        except ValueError:
            return W_DESC
        wide = Wide() if wide is None else wide
        if wide.slot(word) in wide.described:
            return W_DESC_DUP
        if not (slot := wide.join(word)):
            return W_WIDE
        wide.described.add(slot)
        descs.append(r[:4] + bytes([LDS.CLASS_MACHINE3, slot]) + r[6:-4])
        return 0
    if len(r) >= LDS.HDR3 and r[:4] == LDS.MAGIC.to_bytes(4, "little") and r[4] == LDS.CLASS_MACHINE3:
        # (plugins.md 10.9 #6) a machine genie with a record map: its own table (DESC3_MAX), one description a type
        taken3 = [x for x in descs if x[4] == LDS.CLASS_MACHINE3]
        if len(r) > LDS.BYTES3_MAX or len(taken3) >= DESC3_MAX or sum(map(len, taken3)) + len(r) > DESC3_POOL:
            return W_DESC
        try:
            ok = LDS.parse_machine3(r).type in kept
        except ValueError:
            return W_DESC
        if not ok:
            return W_DESC
        if any(machine(x) and x[5] == r[5] for x in descs):
            return W_DESC_DUP
        descs.append(bytes(r))
        return 0
    if len(r) != LDS.BYTES or sum(x[4] != LDS.CLASS_MACHINE3 for x in descs) >= DESC_MAX:
        return W_DESC
    try:
        if r[4] == LDS.CLASS_MACHINE:
            ok = LDS.parse_machine(r).type in {*kept, *SG.TYPES, *DT2_KEY}   # (2.0 stage 4) the engines; (2.1) the dt2 lamp's
        else:
            ok = LDS.parse(r).type in D.GENIE
    except ValueError:
        return W_DESC
    if not ok:
        return W_DESC
    if any((x[4] == r[4] or (machine(x) and machine(r))) and x[5] == r[5] for x in descs):
        return W_DESC_DUP
    descs.append(bytes(r))
    return 0


def _desc_ok(r: bytes, descs: list[bytes]) -> bool:
    """lamps.c desc_take: a description it takes (and appends to DESCS)"""
    return _desc_why(r, descs) == 0


def _genie_descs(f: bytes, ents_at: int, ents: int, gs: list[GenieStatus], dwhy: dict[int, int], wide: Wide) -> None:
    """lamps.c lamp_one's second pass (lampgen.c lg_desc): each genie's description (an entry of kind 2 and its genie word,
    72 bytes or a class 3 of 24..936, inside the file with its CRC good): its class, type and name; a refused one makes an in genie GS_NODESC"""
    for j in range(ents):
        kind, _z, genie, _v, _z2, off, ln, _crc, _z3 = struct.unpack_from("<BBHHHIIII", f, ents_at + ENTRY * j)
        if kind != KIND_DESC or dwhy.get(j) == W_ENTRY or not 24 <= ln <= DESC3_BYTES + 4 or (ln != 72 and f[off + 4] not in (3, 4)):
            continue                            # (72 bytes, or (plugins.md 10.9 #6) a class 3 of 24..936)
        r = f[off:off + ln]
        for g in gs:
            if g.genie & 0xFFF != genie or g.kind or struct.unpack_from("<I", r)[0] != 0x43534457 or not 1 <= r[4] <= 4:
                continue
            g.kind, g.type, g.name = r[4], r[5], _desc_name(r)
            if r[4] == 4 and not dwhy[j]:
                g.type = wide.slot(struct.unpack("<I", r[-4:])[0])
            if dwhy[j] and g.state == GS_IN:
                g.state, g.why = GS_NODESC, dwhy[j]


def _one(f: bytes, st: Status, base_key: int, taken: list, body: bytes, room: int, LD,
         ids: set[bytes] = frozenset(), descs: list[bytes] | None = None, body_at: int = 0, lamp: int = 0,
         ngen: list[int] | None = None, wide: Wide | None = None, base_abi: tuple[int, int] = (0, 0),
         tables=None, cf: CfPool | None = None, bigs: list[int] | None = None) -> tuple[int, bytes]:
    """one lamp file -> its state and the library's body (at DDR BODY_AT) with its units added (TAKEN grows with them).
    (op 3) its genies' records in ST.genie_list, while NGEN[0] (every lamp's so far) is under GEN_MAX. (2.2) BIGS[0]: the
    big lamps read so far (it grows by one with this one when it is big and passes its CRCs)"""
    ngen = [0] if ngen is None else ngen
    bigs = [0] if bigs is None else bigs
    wide = Wide() if wide is None else wide
    big = len(f) > FILE_MAX
    if len(f) > BIG_MAX or (big and bigs[0] >= BIG_LAMPS):
        return LS_BIG, body
    if len(f) < HDR:
        return LS_FORM, body
    magic, fmt, hdr = struct.unpack_from("<IHH", f)
    hint, libs, ents = struct.unpack_from("<BBH", f, 32)
    key, labi, total, crc_body, crc_head = struct.unpack_from("<5I", f, 36)
    if (magic != MAGIC or fmt not in (FORMAT, FORMAT_ABI) or hdr != HDR or total != len(f) or libs > LIBS_MAX or not 1 <= ents <= ENTRIES_MAX
            or HDR + LIB * libs + ENTRY * ents > total):
        return LS_FORM, body
    if big and not _big_laid_out(f, libs, ents):
        return LS_BIG, body
    if zlib.crc32(f[:52]) != crc_head or zlib.crc32(f[HDR:total]) != crc_body:
        return LS_CRC, body
    bigs[0] += big
    is_abi = fmt == FORMAT_ABI and key == 0
    if is_abi and labi != (base_abi[0] << 16 | base_abi[1]):     # (2.1) exactly this base's lamp ABI, else skipped
        return LS_OTHER, body
    if not is_abi and key != base_key & 0xFFFFFFFF:
        return LS_BASE, body
    if libs:
        return LS_LIB, body
    if f[8:16] in ids:
        return LS_DUP, body
    end = HDR + LIB * libs + ENTRY * ents
    cfm, why, cfj = _cf_part(f, end, total, ents, cf)
    same = cfm is None and not why and cfj < 0  # (2.2.0) its module in already (cf_same)
    st.cf, st.cf_why = int(cfm is not None or same or bool(why)), why
    if why:
        st.refused_mask |= 1 << cfj if cfj < 32 else 0
        return LS_CF, body
    dbad = False
    dwhy: dict[int, int] = {}
    from . import reloc
    for want, j in [(KIND_UNIT, j) for j in range(ents)] + [(KIND_DESC, j) for j in range(ents)]:    # the units first
        kind, _z, genie, ver, ni, off, ln, crc, _z3 = struct.unpack_from("<BBHHHIIII", f, HDR + LIB * libs + ENTRY * j)
        if kind != want:
            continue
        bad = off < end or off % 4 or ln > total or off > total - ln or zlib.crc32(f[off:off + ln]) != crc
        r = f[off:off + ln]
        if kind == KIND_DESC:                   # (item 3) a description: no genie of its own
            out = next((g.why for g in st.genie_list if g.genie & 0xFFF == genie and g.state == GS_OUT), 0)
            dwhy[j] = W_ENTRY if bad else out or _desc_why(r, [] if descs is None else descs, wide)
            if dwhy[j]:
                dbad = True
                if j < 32:
                    st.refused_mask |= 1 << j
            continue
        st.genies += 1
        pad = 4 * LD.pad_words(body_at + len(body))     # its header on MDMA1's 32 B in DDR
        if bad:
            why = W_ENTRY
        elif (ver != (reloc.UNIT_ENTRY_ABI if is_abi else reloc.UNIT_ENTRY_VERSION) or len(r) < 4 * LD.UNIT_HDR
              or len(r) % 4 or (ni and not is_abi) or ni > IMPORTS_MAX or 4 * ni > len(r) - 4 * LD.UNIT_HDR):
            why = W_RECORD
        else:
            # (2.2) a big lamp's last unit: only its first HAVE bytes are in piece 0 (lamps.c unit_take)
            have = min(FILE_MAX - off, ln - 4 * ni) if big and j == ents - 1 else ln - 4 * ni
            own = _own_bytes(r, LD)                 # (its code .. relocations, then its areas' table)
            why = W_RECORD if have < 4 * LD.UNIT_HDR else 0
            if is_abi and not why:              # (ABI 1.0) resolved first, in place (lamps.c abi_resolve)
                r = _abi_resolve(r, ni, tables) if own[0] <= have else None
                why = W_IMPORT if r is None else 0
            if not why and own[1] > have:
                why = W_RECORD
            why = why or _unit_why(r, taken, room - len(body) - pad, LD, wide)
        if not why:
            word = struct.unpack_from("<I", r, 4)[0]
            body += bytes(pad) + (wide_record(r, wide.slot(word), LD) if word >> 31 else bytes(r))
            st.accepted += 1
        elif j < 32:
            st.refused_mask |= 1 << j
        if ngen[0] < GEN_MAX:
            ngen[0] += 1
            st.genie_list.append(GenieStatus(j, genie, GS_OUT if why else GS_IN, why,
                                             POOL_NONE if why else len(taken) - 1, name=filter_name(genie)))
    _genie_descs(f, HDR + LIB * libs, ents, st.genie_list, dwhy, wide)
    if cfm is not None:                     # last: the ColdFire part (lamps.c cf_commit)
        _cf_commit(cfm, cf)
        st.cf_in = 1
    elif same:
        st.cf_in = 1
    return (LS_OK if st.accepted == st.genies and not dbad else LS_PART), body


def _own_bytes(r: bytes, LD) -> tuple[int, int]:
    """a unit record's (bytes up to its relocations' end, ... and its areas' table): what lamps.c needs in its buffer"""
    _m, _mach, _place, n, p, _s, nr, w7 = struct.unpack_from("<8I", r)
    head = 4 * (LD.UNIT_HDR + n + 3 * p + nr)
    return head, head + 8 * (w7 & 0xFF)


def _big_laid_out(f: bytes, libs: int, ents: int) -> bool:
    """(2.2, lamps.c big_laid_out) a big lamp: no libs, its last entry a unit from piece 0 to the file's end with its
    import words inside it, every other entry inside piece 0"""
    if libs:
        return False
    end, total = HDR + ENTRY * ents, len(f)
    for j in range(ents):
        kind, _z, _g, _v, ni, off, ln, _crc, _z3 = struct.unpack_from("<BBHHHIIII", f, HDR + ENTRY * j)
        if off < end or off % 4 or ln > total or off > total - ln:
            return False
        if j + 1 < ents and off + ln > FILE_MAX:
            return False
        if j + 1 == ents and (kind != KIND_UNIT or off + ln != total or off >= FILE_MAX or ni > IMPORTS_MAX
                              or 4 * ni > ln):
            return False
    return True


def _cf_part(f: bytes, end: int, total: int, ents: int, cf):
    """(lamp ABI 1.2, lamps.c cf_part) the lamp's ColdFire part: at most one kind 3 entry -> (its module or None, 0, 0), or
    (None, its why, its entry), checked against CF's pool and hooks before any part of the lamp is taken; (2.2.0) a record
    already in byte for byte (cf_same) -> (None, 0, -1)"""
    from . import cflamp
    m, why, same = None, 0, False
    for j in range(ents):
        kind, _z, _g, _v, _i, off, ln, crc, _z3 = struct.unpack_from("<BBHHHIIII", f, HDR + ENTRY * j)
        if kind != KIND_CF:
            continue
        if cf is not None and not cf.key:
            cf.key = cflamp.base_key()
        if m is not None or same:
            why = cflamp.W_CF
        elif off < end or off % 4 or ln > total or off > total - ln or zlib.crc32(f[off:off + ln]) != crc:
            why = W_ENTRY
        elif cf is not None and cflamp.same(f[off:off + ln], cf.recs):
            same = True
        else:
            why, m = cflamp.check(f[off:off + ln], cf.key if cf is not None else cflamp.base_key(), cflamp.HOOK_N)
            if not why and cf is not None and cflamp.dup(m, cf.table):
                why = cflamp.W_CF_DUP
            if not why and (cflamp.span(m) > cflamp.POOL_BYTES - (cf.used if cf is not None else 0)
                            or cf is not None and len(cf.mem) >= cflamp.MODS_MAX
                            or cflamp.shared_n(m) > cflamp.CHAIN_MAX - (len(cf.chain) if cf is not None else 0)):
                why = cflamp.W_CF_ROOM
        if why:
            return None, why, j
    return (None, 0, -1) if same else (m, 0, 0)


def _cf_commit(m, cf) -> None:
    from . import cflamp
    if cf is None:
        return
    at = cflamp.POOL + cf.used
    cf.mem[at] = cflamp.placed(m, at)
    cflamp.take(m, at, cf.table, cf.chain)
    cf.used += cflamp.span(m)
    cf.recs.append(cflamp.rec_id(cflamp.pack(m)))
