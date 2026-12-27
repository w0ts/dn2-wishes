"""2.0 stage 3 item 3 (docs/design/dsp-load/plugins.md 3.2, kind 2): an insert genie's ColdFire description, the lamp
entry csrc/sampler/lamps.c reads and csrc/inserts/ins.c draws the genie's page from. The base keeps no copy: with no
lamp the type is not listed, and a slot that holds it is kept, sent as OFF and shown "?" (the User's rulings, 2026-12-13).

Kind 2 entry, genie 0x100 + type (as the type's DSP unit), 72 bytes, little-endian. Place k is the page's knob k (its
label, a switch); stored field k is the record's (its default, its route, a swap's knob K(k+1)); the map ties them:

    0  'WDSC' (u32)      4  class (u8: 1 an insert the pre pass runs)      5  type (u8)
    6  route mask (u8: bit k, field k a route may move; MIX always)        7  switch mask (u8: bit k, place k a switch,
                                                                              0 / 127; "AUTO" its label for AUTO)
    8  name (4, ASCII, zeros after)                12  labels: 6 x 6 (place k's, 5 characters at most, zeros after)
    48 defaults (6 x u8, 0..127: field k's)        54 swap holds (6 x u8: K1..K6, fields 0..5, a swap holds, 0xFF the
                                                      default; K1 (field 0) is the swap's amount, never held)
    60 swap MIX (u8: 0 127 while the amount is above 0, else 0; 1 always 127)
    61 icon (5 rows of 7 bits, bit 6 the left column: the lists' and M.SEL's, as msel_fx_icon)
    66 place map (6 x u8: place k's field, a permutation of 0..5; item 6, 2026-12-13: FLNG's page DLY DPTH RATE FDBK
       over fields DPTH DLY RATE FDBK, its swap's amount DPTH)
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

from ..engines.machines import WIDE_FIRST, WIDE_RECORD_MAP
from . import lamp as L

KIND_DESC = L.KIND_DESC
MAGIC = 0x43534457                          # "WDSC" in memory
BYTES = 72
CLASS_INSERT = 1
PLACES = 6
LABEL_MAX = 5
HOLD_DEFAULT = 0xFF
IDENTITY = (0, 1, 2, 3, 4, 5)
_FMT = "<IBBBB4s36s6s6sB5s6s"
assert struct.calcsize(_FMT) == BYTES


@dataclass(frozen=True)
class InsertDesc:
    type: int
    name: str
    labels: tuple[str, ...]
    defaults: tuple[int, ...]
    route_mask: int
    switch_mask: int
    icon: tuple[int, ...] = (0,) * 5
    swap_hold: tuple[int, ...] = (HOLD_DEFAULT,) * PLACES
    swap_mix_always: bool = False
    place_map: tuple[int, ...] = IDENTITY

    def __post_init__(self) -> None:
        bad = []
        if not 1 <= self.type <= 255:
            bad.append(f"type {self.type}")
        if not 1 <= len(self.name) <= 4 or not self.name.isascii():
            bad.append(f"name {self.name!r}: 1..4 ASCII characters")
        if len(self.labels) != PLACES or any(len(x) > LABEL_MAX or not x.isascii() for x in self.labels):
            bad.append(f"labels {self.labels!r}: {PLACES}, {LABEL_MAX} ASCII characters at most")
        if len(self.defaults) != PLACES or any(not 0 <= v <= 127 for v in self.defaults):
            bad.append(f"defaults {self.defaults!r}: {PLACES} of 0..127")
        if len(self.swap_hold) != PLACES or any(not (0 <= v <= 127 or v == HOLD_DEFAULT) for v in self.swap_hold) \
                or self.swap_hold[0] != HOLD_DEFAULT:
            bad.append(f"swap holds {self.swap_hold!r}: {PLACES} of 0..127 or 0xFF, K1 (the amount) 0xFF")
        if len(self.icon) != 5 or any(not 0 <= v < 0x80 for v in self.icon):
            bad.append(f"icon {self.icon!r}: 5 rows of 7 bits")
        if not 0 <= self.route_mask < 1 << PLACES or not 0 <= self.switch_mask < 1 << PLACES:
            bad.append("masks: 6 bits")
        if sorted(self.place_map) != list(IDENTITY):
            bad.append(f"place map {self.place_map!r}: a permutation of 0..{PLACES - 1}")
        if bad:
            raise ValueError("an insert description: " + "; ".join(bad))

    def genie(self) -> int:
        return 0x100 + self.type


def pack(d: InsertDesc) -> bytes:
    return struct.pack(_FMT, MAGIC, CLASS_INSERT, d.type, d.route_mask, d.switch_mask, d.name.encode().ljust(4, b"\0"),
                       b"".join(x.encode().ljust(6, b"\0") for x in d.labels), bytes(d.defaults), bytes(d.swap_hold),
                       1 if d.swap_mix_always else 0, bytes(d.icon), bytes(d.place_map))


def parse(b: bytes) -> InsertDesc:
    """the entry's bytes -> its description; ValueError when lamps.c would refuse it"""
    if len(b) != BYTES:
        raise ValueError(f"{len(b)} bytes, not {BYTES}")
    magic, cls, typ, route, sw, name, labels, dflt, hold, mix, icon, pmap = struct.unpack(_FMT, b)
    if magic != MAGIC or cls != CLASS_INSERT or mix > 1:
        raise ValueError("not an insert description")

    def text(raw: bytes) -> str:
        s = raw.split(b"\0", 1)[0]
        if raw[len(s):].strip(b"\0"):
            raise ValueError("text: bytes after its end")
        return s.decode("ascii")
    return InsertDesc(typ, text(name), tuple(text(labels[6 * k:6 * k + 6]) for k in range(PLACES)), tuple(dflt),
                      route, sw, tuple(icon), tuple(hold), bool(mix), tuple(pmap))


def entry(d: InsertDesc) -> L.Entry:
    return L.Entry(KIND_DESC, d.genie(), pack(d))


# RECT (2026-12-12, fx-ports-plan.md; until item 3 compiled into csrc/inserts/ins.c): DIST's path with the rectifier.
# RECT 127 (the full wave), DRIV 19, TONE 90, LOW 64, PGAIN 64 (unity), AUTO off; routes as DIST (not its AUTO); a swap
# holds AUTO on (127), the rest its default; the swap's MIX by its amount; its icon (dnfw.waverider.msel FX_ICONS)
RECT = InsertDesc(type=14, name="RECT", labels=("RECT", "DRIV", "TONE", "LOW", "PGAIN", "AUTO"),
                  defaults=(127, 19, 90, 64, 64, 0), route_mask=0x1F, switch_mask=0x20, icon=(34, 85, 85, 85, 73),
                  swap_hold=(HOLD_DEFAULT,) * 5 + (127,))

# FLNG (2026-12-12, fx-ports-plan.md; item 6 a genie, until then compiled into csrc/inserts/ins.c): Optimist's flanger line.
# The page DLY DPTH RATE FDBK (the User's order) over fields DPTH 0 (K1, a swap's amount), DLY 1, RATE 2, FDBK 3; defaults
# DPTH 127, DLY 127 (5 ms), RATE 45 (0.256 Hz), FDBK 64; all four routable; a swap's MIX by its amount, its knobs their
# defaults; its icon (dnfw.waverider.msel FX_ICONS)
FLNG = InsertDesc(type=15, name="FLNG", labels=("DLY", "DPTH", "RATE", "FDBK", "", ""), defaults=(127, 127, 45, 64, 0, 0),
                  route_mask=0x0F, switch_mask=0, icon=(16, 42, 69, 69, 69), place_map=(1, 0, 2, 3, 4, 5))
# FILT (2026-12-12): Optimist's DJ filter. FILT 64 (off: the dry; below a low-pass closing, above a high-pass opening),
# RESO 36; both routable; a swap's MIX 127 always (its amount 0 is the low-pass closed, 64 the dry by the DSP itself)
FILT = InsertDesc(type=16, name="FILT", labels=("FILT", "RESO", "", "", "", ""), defaults=(64, 36, 0, 0, 0, 0),
                  route_mask=0x03, switch_mask=0, icon=(99, 20, 20, 20, 20), swap_mix_always=True)


def presence(type_: int, name: str, icon: tuple[int, ...]) -> InsertDesc:
    """(2.0 stage 4, plugins.md 10.4: the User's "presence only", 2026-12-15) a moved voice insert whose ColdFire data stays in
    the base (ins.c's tables: design.GENIE not in design.GDESC): its description only says its lamp is in. Name and icon as
    the base's (dnfw.waverider.msel FX_NAMES, FX_ICONS); labels, defaults, routes, switches and holds unused (zeros, a swap's
    holds its defaults)"""
    return InsertDesc(type=type_, name=name, labels=("",) * PLACES, defaults=(0,) * PLACES, route_mask=0, switch_mask=0,
                      icon=icon)


# (stage 4) the moved voice inserts, design.GENIE's order after RECT, FLNG, FILT (icons: msel.FX_ICONS, bit 6 the left column)
PRESENCE = {1: presence(1, "FUZZ", (84, 124, 4, 7, 5)), 2: presence(2, "TAPE", (119, 85, 119, 34, 28)),
            3: presence(3, "FOLD", (20, 42, 34, 65, 65)), 6: presence(6, "HARM", (127, 0, 119, 0, 85)),
            9: presence(9, "SUB", (85, 42, 0, 62, 65)), 10: presence(10, "DIST", (14, 24, 62, 12, 56)),
            11: presence(11, "GATR", (107, 107, 107, 107, 107)), 12: presence(12, "RING", (62, 85, 73, 85, 62)),
            # (stage 4 family 2) the post pass's three, in the wish-fx lamp
            4: presence(4, "CHOR", (34, 85, 8, 34, 85)), 5: presence(5, "WIDE", (8, 42, 73, 42, 8)),
            13: presence(13, "JUNO", (95, 74, 74, 74, 95)),
            # (stage 4 family 6) the bus engines, in the wish-fx lamp
            7: presence(7, "FDN8", (9, 37, 85, 37, 9)), 8: presence(8, "XDLY", (64, 64, 80, 84, 85))}


def _genies() -> tuple[InsertDesc, ...]:
    from ..inserts import design as D
    full = {d.type: d for d in (RECT, FLNG, FILT)}
    return tuple(full.get(y) or PRESENCE[y] for y in D.GENIE)


GENIES = _genies()                          # (item 6; stage 4) the base's insert genies' descriptions, design.GENIE's order


# -- (2.0 stage 3 item 7) a machine genie's description: class 2 ------------------------------------------------------
# Kind 2 entry, genie MACHINE_GENIE_ID + type, 72 bytes, little-endian; csrc/msel/mgenie.c fills the machine's place in the
# page tables, MACHINE SEL's name, icon and lamp from it (dnfw.engines.machines GENIE_TYPES: the types the base keeps for
# genies, a page of eight knobs, page 1):
#
#     0  'WDSC' (u32)     4  class (u8: 2 a machine)     5  type (u8)     6  pages (u8: 1)     7  0
#     8  short name (4: 3 characters at most, zeros after: the track box)
#     12 labels: 8 x 5 (knob k's, 4 characters at most, zeros after)      52 defaults (8 x u8, knobs 0..127)
#     60 icon (5 rows of 7 bits, as MACHINE SEL's)                         65 name (7: 6 characters at most, zeros after:
#                                                                            MACHINE SEL's entry, the track box's title)
CLASS_MACHINE = 2
MACHINE_GENIE_ID = 0x200
KNOBS = 8
MLABEL_MAX = 4
_MFMT = "<IBBBB4s40s8s5s7s"
assert struct.calcsize(_MFMT) == BYTES


@dataclass(frozen=True)
class MachineDesc:
    type: int
    name: str
    short: str
    labels: tuple[str, ...]
    defaults: tuple[int, ...]
    icon: tuple[int, ...] = (0,) * 5

    def __post_init__(self) -> None:
        bad = []
        from ..engines.machines import LAMP_TYPES
        from . import syngenie as SG                # (2.0 stage 4) and the dn2mk2 lamp's FM+ (18..20)
        from ..sampler import dt2lamp as DT         # (2.1) and the dt2 lamp's sample engines (ONESHOT's 8: the alias)
        low = sorted({*LAMP_TYPES, *(t for t in SG.TYPES if t < 32), *((DT.KEY_TYPE,) if DT.ENABLED else ())})
        if not (32 <= self.type <= 62 or self.type in low):
            bad.append(f"type {self.type}: 32..62 or a stock-range type a lamp brings {low}")
        if not 1 <= len(self.name) <= 6 or not self.name.isascii():
            bad.append(f"name {self.name!r}: 1..6 ASCII characters")
        if not 1 <= len(self.short) <= 3 or not self.short.isascii():
            bad.append(f"short name {self.short!r}: 1..3 ASCII characters")
        if len(self.labels) != KNOBS or any(len(x) > MLABEL_MAX or not x.isascii() for x in self.labels):
            bad.append(f"labels {self.labels!r}: {KNOBS}, {MLABEL_MAX} ASCII characters at most")
        if len(self.defaults) != KNOBS or any(not 0 <= v <= 127 for v in self.defaults):
            bad.append(f"defaults {self.defaults!r}: {KNOBS} of 0..127")
        if len(self.icon) != 5 or any(not 0 <= v < 0x80 for v in self.icon):
            bad.append(f"icon {self.icon!r}: 5 rows of 7 bits")
        if bad:
            raise ValueError("a machine description: " + "; ".join(bad))

    def genie(self) -> int:
        return MACHINE_GENIE_ID + self.type


def pack_machine(d: MachineDesc) -> bytes:
    return struct.pack(_MFMT, MAGIC, CLASS_MACHINE, d.type, 1, 0, d.short.encode().ljust(4, b"\0"),
                       b"".join(x.encode().ljust(5, b"\0") for x in d.labels), bytes(d.defaults), bytes(d.icon),
                       d.name.encode().ljust(7, b"\0"))


def _text(raw: bytes) -> str:
    s = raw.split(b"\0", 1)[0]
    if raw[len(s):].strip(b"\0") or len(s) == len(raw):
        raise ValueError("text: not ended by a zero, or bytes after its end")
    return s.decode("ascii")


def parse_machine(b: bytes) -> MachineDesc:
    """the entry's bytes -> its description; ValueError when lamps.c would refuse it"""
    if len(b) != BYTES:
        raise ValueError(f"{len(b)} bytes, not {BYTES}")
    magic, cls, typ, pages, zero, short, labels, dflt, icon, name = struct.unpack(_MFMT, b)
    if magic != MAGIC or cls != CLASS_MACHINE or pages != 1 or zero:
        raise ValueError("not a machine description")
    return MachineDesc(typ, _text(name), _text(short), tuple(_text(labels[5 * k:5 * k + 5]) for k in range(KNOBS)),
                       tuple(dflt), tuple(icon))


def machine_entry(d: MachineDesc) -> L.Entry:
    return L.Entry(KIND_DESC, d.genie(), pack_machine(d))


# TRX-SD on 58 (item 7; dnfw.engines.machines GENIE_TYPES): MACHINEDRUM's TRX-SD, its eight controls as PERC's page has
# them (dnfw.md.trx1.TRXSD PNAMES), its defaults the ones the base gives MACHINEDRUM's TRX-SD (dnfw.perc.live defaults,
# as knobs); MACHINE SEL's PERC icon (dnfw.waverider.msel OWNER_ICONS)
TRXSD = MachineDesc(type=58, name="TRX-SD", short="TSD", labels=("PTCH", "DEC", "BUMP", "BENV", "SNAP", "TONE", "TUNE", "CLIP"),
                    defaults=(64, 32, 0, 64, 64, 64, 64, 0), icon=(1, 2, 62, 65, 127))
# (2.0 stage 4) MACHINEDRUM on 5 (the md lamp, dnfw.waverider.mdgenie): its page, names and MACHINE SEL row stay the base's
# (csrc/msel/mgenie.c md_ready reads only that a description of type 5 is in). Its fields are PERC's own: the name and
# short name MACHINE SEL and the track box show, PERC's eight records as page 1 has them (mgenie.c mg_label's list), the
# drum icon (dnfw.waverider.msel MACHINE_ICONS 5); the defaults are never read
MACHINEDRUM = MachineDesc(type=5, name="MD", short="MD", labels=("TUN1", "TUN2", "HOLD", "LEV1", "NLEV", "BASE", "CHAR", "PD1"),
                          defaults=(64,) * 8, icon=(0x3E, 0x41, 0x7F, 0x41, 0x3E))
MACHINE_GENIES = (TRXSD,)


# -- (plugins.md 10.9 #6) a machine genie with a record map: class 3 ---------------------------------------------------
# Kind 2 entry, genie MACHINE_GENIE_ID + type, little-endian. A ported machine keeps its own records, so its old
# projects open as they sounded; csrc/sampler/lamps.c takes it into its class 3 pool, csrc/msel/mgenie.c mg_desc3(type)
# hands it out (version 2, 2026-12-15: a top and an optional choice-name table per knob, for DN2-Rift's ports):
#
#     0  'WDSC' (u32)     4  class (u8: 3)     5  type (u8)     6  pages (u8: 1..5, = ceil(n / 8))     7  knobs n (u8: 1..40)
#     8  name (7: 6 characters at most, zeros after)      15 short name (4: 3 at most)      19 icon (5 rows of 7 bits)
#     24 n knobs of 10: label (5: 4 characters at most, zeros after), default (u8: the knob k, 0..127), record (u16),
#        top (u8: 0 = 127, else 1..127), choices c (u8: 0 = none, 2..32)
#     24 + 10 n: the name table: for each knob with c > 0, in knob order, c names of 8 (7 characters at most, zeros after)
#
# Size 24 + 10 n + 8 x (sum of c), at most 64 names: 936 B at most (2026-12-20, docs/design/dsp-load/wide-40.md: 40 knobs, 5 pages;
# 856 and 4 pages before). Knob k is page k // 8, place k % 8. A record once; a
# record must be one a machine track stores (MACHINE_RECORDS). The knob shows k on 0..127: from the record's word,
# v = clamp(word >> 8, 0, top), k = v when top is 127, else (v * 254 + top) // (2 * top); writing k stores the nearest v.
# A choice knob's name is names[min((k * c) >> 7, c - 1)] (DN2-Rift's rule: dnfw.rift.<engine>.machines); a choice
# written from the list writes the middle k of its span.
CLASS_MACHINE3 = 3
KNOBS3_MAX = 40
PAGES3_MAX = 5
HDR3 = 24
KNOB3 = 10
CNAME3 = 8                                  # a choice name: 7 characters at most, NUL-filled
CHOICES3_MAX = 32                           # names of one knob
NAMES3_MAX = 64                             # names of one description
BYTES3_MAX = HDR3 + KNOB3 * KNOBS3_MAX + CNAME3 * NAMES3_MAX      # 936
_M3FMT = "<IBBBB7s4s5s"
_K3FMT = "<5sBHBB"
assert struct.calcsize(_M3FMT) == HDR3 and struct.calcsize(_K3FMT) == KNOB3
# the records a machine track stores: WaveTone's synth page (238..262, frame slots 25..49: dnfw.perc.machines,
# dnfw.sampler.machines) and FM Tone's (208..211, 227..237, frame slots 50..64), which the base's slot shim gives RIFT's types
# (dnfw.waverider.coldfire slot_shim, canon_valid; DN2-Rift's FASCIA, dnfw.rift.fascia.machines FM_OWNED): what a class 3 knob of any type but a wide machine's may name
WAVETONE_RECORDS = frozenset(range(238, 263))
FMTONE_RECORDS = frozenset((*range(208, 212), *range(227, 238)))
MACHINE_RECORDS = WAVETONE_RECORDS | FMTONE_RECORDS
# (2026-12-20, docs/design/dsp-load/wide-40.md) a WIDE machine's (class 4) records: one a frame slot 25..64, each with its
# slot's whole range (dnfw.engines.machines WIDE_RECORD_MAP: WaveTone's, FM Tone's, FM Drum's, Swarmer's). The slot shim
# answers the wide types' slots with these and canon_valid owns these alone, so a wide sound keeps 40 words a knob each
WIDE_RECORDS = frozenset(r for _m, r in WIDE_RECORD_MAP.values())
WIDE_RECORD_SLOT = {r: s for s, (_m, r) in WIDE_RECORD_MAP.items()}
# the frame slot of each record a class 3 knob may name (the 1.12 parameter table's slot field)
RECORD_SLOT = {**{r: s for s, r in zip((25, 26, 29, 30, 31, 32, 35, 36, 28, 27, 37, 39, 34, 33), range(238, 252))},
               252: 38, **{253 + k: 40 + k for k in range(10)}, **{227 + k: 50 + k for k in range(8)},
               **{208 + k: 58 + k for k in range(4)}, **{235 + k: 62 + k for k in range(3)}, **WIDE_RECORD_SLOT}


def wide_record(rec: int) -> int:
    """the wide machines' record on RECORD's frame slot: a class 3 page's knob moved onto a wide machine keeps its slot"""
    return WIDE_RECORD_MAP[RECORD_SLOT[rec]][1]


def knobs_on_wide(knobs: tuple["Knob3", ...]) -> tuple["Knob3", ...]:
    """a class 3 page's knobs as a wide machine names them: each on the wide record of its slot (wide_record), so a unit
    built for that page reads the same frame words (the tests' wide machines carry RIFT's pages this way)"""
    import dataclasses
    return tuple(dataclasses.replace(k, record=wide_record(k.record)) for k in knobs)


def records_for(type_: int) -> frozenset[int]:
    """the records a class 3 description of TYPE may name: a wide machine's (WIDE_FIRST) its own 40, any other MACHINE_RECORDS"""
    return WIDE_RECORDS if type_ == WIDE_FIRST else MACHINE_RECORDS


@dataclass(frozen=True)
class Knob3:
    label: str
    default: int
    record: int
    top: int = 0                            # 0: 127
    choices: tuple[str, ...] = ()           # () or 2..32 names

    def name_of(self, k: int) -> str:
        """a choice knob's name at knob value k (0..127)"""
        c = len(self.choices)
        return self.choices[min((k * c) >> 7, c - 1)]


@dataclass(frozen=True)
class MachineDesc3:
    type: int
    name: str
    short: str
    knobs: tuple[Knob3, ...]
    icon: tuple[int, ...] = (0,) * 5

    def __post_init__(self) -> None:
        bad = []
        from ..engines.machines import LAMP_TYPES
        if not (32 <= self.type <= 62 or self.type in LAMP_TYPES or self.type == WIDE_FIRST):
            bad.append(f"type {self.type}: 32..62 or a stock-range type a lamp brings {sorted(LAMP_TYPES)}")
        if not 1 <= len(self.name) <= 6 or not _printable(self.name):
            bad.append(f"name {self.name!r}: 1..6 ASCII characters")
        if not 1 <= len(self.short) <= 3 or not _printable(self.short):
            bad.append(f"short name {self.short!r}: 1..3 ASCII characters")
        if not 1 <= len(self.knobs) <= KNOBS3_MAX:
            bad.append(f"{len(self.knobs)} knobs: 1..{KNOBS3_MAX}")
        for k, kn in enumerate(self.knobs):
            if not 1 <= len(kn.label) <= MLABEL_MAX or not _printable(kn.label):
                bad.append(f"knob {k} label {kn.label!r}: 1..{MLABEL_MAX} ASCII characters")
            if not 0 <= kn.default <= 127:
                bad.append(f"knob {k} default {kn.default}: 0..127")
            if kn.record not in records_for(self.type):
                bad.append(f"knob {k} record {kn.record}: not one a {'wide ' if self.type == WIDE_FIRST else ''}machine track "
                           "stores")
            if not 0 <= kn.top <= 127:
                bad.append(f"knob {k} top {kn.top}: 0 (127) or 1..127")
            if kn.choices and not 2 <= len(kn.choices) <= CHOICES3_MAX:
                bad.append(f"knob {k}: {len(kn.choices)} choices, 2..{CHOICES3_MAX} (one choice: a plain knob)")
            for nm in kn.choices:
                if not 1 <= len(nm) <= CNAME3 - 1 or not _printable(nm):
                    bad.append(f"knob {k} choice {nm!r}: 1..{CNAME3 - 1} ASCII characters")
        if sum(len(kn.choices) for kn in self.knobs) > NAMES3_MAX:
            bad.append(f"more than {NAMES3_MAX} choice names")
        recs = [kn.record for kn in self.knobs]
        if len(set(recs)) != len(recs):
            bad.append("a record named twice")
        if len(self.icon) != 5 or any(not 0 <= v < 0x80 for v in self.icon):
            bad.append(f"icon {self.icon!r}: 5 rows of 7 bits")
        if bad:
            raise ValueError("a class 3 machine description: " + "; ".join(bad))

    @property
    def pages(self) -> int:
        return (len(self.knobs) + 7) // 8

    def genie(self) -> int:
        return MACHINE_GENIE_ID + self.type


def _printable(s: str) -> bool:
    """ASCII, as lamps.c text_ok takes it; no NUL inside (it ends the text)"""
    return s.isascii() and "\0" not in s


def pack_machine3(d: MachineDesc3) -> bytes:
    head = struct.pack(_M3FMT, MAGIC, CLASS_MACHINE3, d.type, d.pages, len(d.knobs), d.name.encode().ljust(7, b"\0"),
                       d.short.encode().ljust(4, b"\0"), bytes(d.icon))
    knobs = b"".join(struct.pack(_K3FMT, k.label.encode().ljust(5, b"\0"), k.default, k.record, k.top, len(k.choices))
                     for k in d.knobs)
    names = b"".join(nm.encode().ljust(CNAME3, b"\0") for k in d.knobs for nm in k.choices)
    return head + knobs + names


def parse_machine3(b: bytes) -> MachineDesc3:
    """the entry's bytes -> its description; ValueError when lamps.c would refuse it (desc3_bad)"""
    if len(b) < HDR3 + KNOB3:
        raise ValueError(f"{len(b)} bytes: a class 3 description has {HDR3 + KNOB3} at least")
    magic, cls, typ, pages, n, name, short, icon = struct.unpack(_M3FMT, b[:HDR3])
    if magic != MAGIC or cls != CLASS_MACHINE3 or not 1 <= n <= KNOBS3_MAX or len(b) < HDR3 + KNOB3 * n \
            or pages != (n + 7) // 8:
        raise ValueError("not a class 3 machine description (magic, class, knobs, pages or size)")
    raw = [struct.unpack(_K3FMT, b[HDR3 + KNOB3 * k:HDR3 + KNOB3 * (k + 1)]) for k in range(n)]
    at = HDR3 + KNOB3 * n
    if len(b) != at + CNAME3 * sum(r[4] for r in raw):
        raise ValueError("not a class 3 machine description (size: its knobs and choice names)")
    knobs = []
    for lab, dflt, rec, top, c in raw:
        names = tuple(_text(b[at + CNAME3 * j:at + CNAME3 * (j + 1)]) for j in range(c))
        at += CNAME3 * c
        knobs.append(Knob3(_text(lab), dflt, rec, top, names))
    return MachineDesc3(typ, _text(name), _text(short), tuple(knobs), tuple(icon))


def machine3_entry(d: MachineDesc3) -> L.Entry:
    return L.Entry(KIND_DESC, d.genie(), pack_machine3(d))


# -- (2026-12-18, docs/design/dsp-load/wide-types-adoption.md) a WIDE machine's description: class 4 ----------------------------
# Class 3's bytes with type WIDE_FIRST (64), then one word (u32): WIDE_BIT | owner << 9 | machine, the machine's number for
# good (owner 0x2000..0x3F7F of registry/lamps.txt, machine 0..511). Its unit's header has the same word as its genie word,
# is built for slot WIDE_FIRST (loader.wide_gtab_dm) and pairs with it under WIDE_GENIE | k, k its place in the lamp.
# csrc/sampler/lamps.c gives the machine a runtime type byte, 64..95, at power-on; that byte is in no file and no sound
CLASS_WIDE = 4
WIDE_BIT = 0x80000000
WIDE_OWNER_LO, WIDE_OWNER_HI = 0x2000, 0x3F7F
WIDE_MACHINE_MAX = 511
WIDE_GENIE = 0xA00


def wide_word(owner: int, machine: int) -> int:
    if not (WIDE_OWNER_LO <= owner <= WIDE_OWNER_HI and 0 <= machine <= WIDE_MACHINE_MAX):
        raise ValueError(f"a wide machine: owner {owner:#x}, machine {machine}")
    return WIDE_BIT | owner << 9 | machine


def pack_wide(d: MachineDesc3, owner: int, machine: int) -> bytes:
    if d.type != WIDE_FIRST:
        raise ValueError(f"a wide machine's description has type {WIDE_FIRST}, not {d.type}")
    b = bytearray(pack_machine3(d))
    b[4] = CLASS_WIDE
    return bytes(b) + struct.pack("<I", wide_word(owner, machine))


def parse_wide(b: bytes) -> tuple[MachineDesc3, int]:
    """the entry's bytes -> its description (type WIDE_FIRST) and its wide word; ValueError when lamps.c would refuse it"""
    if len(b) < HDR3 + 4 or b[4] != CLASS_WIDE:
        raise ValueError("not a wide machine's description")
    word = struct.unpack("<I", b[-4:])[0]
    if not word & WIDE_BIT or wide_word((word & ~WIDE_BIT) >> 9, word & WIDE_MACHINE_MAX) != word:
        raise ValueError("not a wide machine's number")
    body = bytearray(b[:-4])
    body[4] = CLASS_MACHINE3
    d = parse_machine3(bytes(body))
    if d.type != WIDE_FIRST:
        raise ValueError(f"a wide machine's description has type {WIDE_FIRST}")
    return d, word


def wide_entries(record_words: list[int], d: MachineDesc3, owner: int, machine: int, k: int = 0) -> tuple[L.Entry, L.Entry]:
    """wide machine K of a lamp as the lamp carries it: its unit (RECORD_WORDS: built for slot WIDE_FIRST, its genie word
    written here) and its description"""
    from . import lou
    if record_words[1] != lou.MACH_ID + WIDE_FIRST:
        raise ValueError(f"a wide machine's unit is built for slot {WIDE_FIRST}, not genie {record_words[1]:#x}")
    rec = [record_words[0], wide_word(owner, machine), *record_words[2:]]
    return L.genie_entries(rec, L.Entry(KIND_DESC, WIDE_GENIE | k, pack_wide(d, owner, machine)))


def _icon_bits(rows: list[str]) -> tuple[int, ...]:
    """MACHINE SEL's 7 x 5 icon rows ("#" set) -> 5 rows of 7 bits, bit 6 the left column"""
    return tuple(sum(1 << (6 - i) for i, ch in enumerate(r) if ch == "#") for r in rows)


def syn_presence(t: int) -> MachineDesc:
    """(2.0 stage 4, the wishes lamp: dnfw.waverider.syngenie) engine type T's PRESENCE description: the base keeps its
    page, names, defaults and MACHINE SEL row (csrc/msel/mgenie.c syn_ready reads only that a class 2 description of T is
    in, as the effects' presence-only descriptions, plugins.md 10.4.1). Its fields are the base's own: MACHINE SEL's name
    (6 characters) and icon, the track box's short name; no labels, the defaults never read"""
    from ..mnm import machines as MM
    from . import msel, syngenie as SG
    name = next(n for n, ty in SG.ENGINES.items() if ty == t)
    return MachineDesc(type=t, name=msel.OUR_NAMES[name][:6], short=MM.LIST_NAMES[name][1], labels=("",) * KNOBS,
                       defaults=(0,) * KNOBS, icon=_icon_bits(msel.OUR_ICONS[name]))


def dt2_presence() -> MachineDesc:
    """(2.1, the dt2 lamp: dnfw.sampler.dt2lamp) the sample engines' one PRESENCE description, on ONESHOT's type (the
    seven types count as it: the type alias, mgenie.c syn_ready). The base keeps every page, name and MACHINE SEL row;
    its name is what POOL FULL says (lou.c genie_name), its icon ONESHOT's"""
    from ..sampler import dt2lamp as DT
    from . import msel
    return MachineDesc(type=DT.KEY_TYPE, name=DT.GENIE_NAME, short=DT.GENIE_SHORT, labels=("",) * KNOBS,
                       defaults=(0,) * KNOBS, icon=_icon_bits(msel.MACHINE_ICONS[DT.KEY_TYPE]))


def syn_lamp_machines() -> tuple[MachineDesc, ...]:
    """(2.0 stage 4) the presence descriptions the wishes and dn2mk2 lamps carry (tools/dn2lamps.py pack-wishes,
    pack-dn2mk2), syngenie.UNITS order; (2.1) then the dt2 lamp's (pack-dt2). The emulator steps that put the lamps'
    descriptions in take these"""
    from ..sampler import dt2lamp as DT
    from . import syngenie as SG
    return (*(syn_presence(SG.ENGINES[SG.machine(n)]) for n in SG.UNITS), *((dt2_presence(),) if DT.on() else ()))


def presence_types() -> tuple[int, ...]:
    """(2.1) the machine types a presence description keeps in MACHINE SEL (csrc/msel/mgenie.c syn_ready): the wishes and
    dn2mk2 lamps' engines (syngenie.TYPES), then the sample types behind the dt2 lamp; with none of them in, these leave"""
    from ..sampler import dt2lamp as DT, machines as SM
    from . import syngenie as SG
    return (*SG.TYPES, *(SM.TYPES if DT.on() else ()))


def lamp_presences(lid: str) -> tuple[MachineDesc, ...]:
    """(2.0 stage 4) the presence descriptions lamp LID carries (syngenie.LAMPS: wishes, dn2mk2), in the lamp's order"""
    from . import syngenie as SG
    return tuple(syn_presence(SG.ENGINES[n]) for n in SG.LAMPS[lid])


def md_lamp_machines() -> tuple[MachineDesc, ...]:
    """(2.0 stage 4) the machine descriptions the md lamp carries (tools/dn2lamps.py pack-md): TRX-SD, and MACHINEDRUM when
    it is a genie (dnfw.waverider.mdgenie). The emulator steps that put the md lamp's descriptions in (csrc/msel/mgenie.c
    mg_ready) take these, so MACHINEDRUM stays listed as with the lamp"""
    from . import mdgenie as MG
    return (TRXSD, MACHINEDRUM) if MG.ENABLED else (TRXSD,)
