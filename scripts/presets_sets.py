"""The sets of presets we publish (presets/<folder>/): which machines, which file prefixes. Standard library only:
scripts/presets_zip.py runs in the Pages workflow, where the project is not installed. A new machine of ours is one
row here (presets_sync.py refuses a prefix with no row)."""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class Set:
    folder: str                # presets/<folder>/, and the zip's name
    title: str
    types: tuple[int, ...]     # the machine types its sounds may use (docs/design/machines/machine-types.md)
    prefixes: tuple[str, ...]  # the file names' first word
    what: str
    init_only: bool = False    # machines that are not ours: INIT sounds only
    notices: tuple[str, ...] = ()   # files that go with the set, in its folder and its zip (a licence, a credit)
    # (2026-12-22) a lamp's wide machines (Multitone spec/envelope.md 3.1): each prefix's (owner, machine), its file's
    # wishes.bin the record that names it (byte 244 holds the owner's top bits only; types then holds that byte)
    wide: tuple[tuple[str, int, int], ...] = ()


SETS = (
    Set("AN2", "ANALOG 2", (51,), ("AN2",), "ANALOG 2 (type 51): an INIT and sounds after Optimist's factory presets; AN2 25..32: Optimist's eight JUNO "
        "presets remade on ANALOG 2 while JUNO was out (2026-11-30 .. 2026-12-04). Since 2026-12-20 ANALOG 2 has no filter of its own: these sounds "
        "play without the filter they were made with (not remade yet)"),
    Set("DRN", "DRONE", (52,), ("DRN",), "DRONE (type 52): an INIT and sounds after Optimist's factory presets"),
    Set("JUN", "JUNO", (57,), ("JUN",),
        "JUNO (type 57 since 2026-12-04; 50 is retired): the Juno-106 voice, an INIT and sounds after Optimist's JUNO presets"),
    Set("SPH", "SOPHIE", (53,), ("SPH",),
        "SOPHIE (type 53): an INIT and drum sounds after Schwung Sophie's factory kit"),
    Set("303", "TB-303", (54,), ("303",), "TB-303 (type 54): an INIT and acid sounds after Optimist's ACID presets"),
    Set("PLT", "PLAITS", (55,), ("PLT",), "PLAITS (type 55): an INIT and sounds after Optimist's PLAITS presets"),
    Set("DRM", "DRUM", (56,), ("DRM",),
        "DRUM (type 56): KICK, SNARE, CLOSED and OPEN HAT, TOM, CLAP, RIDE and CRASH sounds (TYPE on page 1 H), "
        "named by kind (BD SD CH OH TOM CP RD CR); a name ending +DS, +FZ, +FD or +TP wants the DIST, FUZZ, FOLD or TAPE insert on its track (the project's, not the sound's)"),
    Set("MD", "MACHINEDRUM", (5,), ("MD",),
        "MACHINEDRUM (type 5, PERC): an INIT and drum sounds of the Machinedrum models"),
    Set("MNM", "MONOMACHINE", (6,), ("MNM",),
        "MONOMACHINE (type 6): an INIT and sounds of each engine (SID, WAVE, DDRW, DENS, VO-6)"),
    Set("RIFT", "RIFT", (36, 37, 38, 39, 40, 41, 42, 43, 44, 47), ("FSC", "ORG", "SLT", "LIG", "JNC", "CTR", "SPL", "CNT", "CHR", "STA"),
        "RIFT's ten machines by De-Pattern (types 36 to 44 and 47; Wishes 2.0 with RIFT's lamps): an INIT and sounds each of FASCIA (FSC), "
        "ORGAN (ORG), SILT (SLT), LIGATURE (LIG), JUNCTION (JNC), CONTOUR (CTR), SPALL (SPL), STRATA (STA), CHORUS (CHR) and CONTACT (CNT); "
        "FASCIA's and LIGATURE's after De-Pattern's own patches, AGPL-3.0 (RIFT/LICENSE)", notices=("LICENSE", "NOTICE.txt")),
    Set("DIGIKIT", "digikit", (0xC0,), ("PD", "ANA", "BD", "PLK"),
        "digikit's PD, ANALOG and BD by fadedlimes and PLUCK by digikit (wide machines of the digikit lamp, 0x2005: "
        "Wishes 2.0 with the digikit lamp): an INIT and sounds each, PD, ANA, BD and PLK; AGPL-3.0 (DIGIKIT/LICENSE). "
        "Each file carries its machine in a Wishes record (wishes.bin), which Transfer does not send",
        notices=("LICENSE", "NOTICE.txt"), wide=(("PD", 0x2005, 0), ("ANA", 0x2005, 1), ("BD", 0x2005, 2), ("PLK", 0x2005, 3))),
    Set("TERRAIN", "TERRAIN", (0xC0,), ("TER",),
        "TERRAIN by em, from terrain-dn2 (the terrain lamp's wide machine, 0x2006: Wishes 2.0 with the terrain lamp): an "
        "INIT and sounds; AGPL-3.0 (TERRAIN/LICENSE). Each file carries its machine in a Wishes record (wishes.bin), "
        "which Transfer does not send", notices=("LICENSE", "NOTICE.txt"), wide=(("TER", 0x2006, 0),)),
    Set("INIT", "INIT of the other machines", (0, 1, 2, 3, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20),
        ("FMT", "WVT", "FMD", "SWM", "ONE", "WRP", "STR", "RPT", "GRD", "SLC", "FLX", "FMP", "DT2"),
        "an INIT sound for each machine that is not ours: Elektron's FM TONE, WAVETONE, FM DRUM, SWARMER; "
        "upstream's ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, FLEX and FM+ STAT / PAR / DYN", init_only=True),
)
BY_PREFIX = {p: s for s in SETS for p in s.prefixes}
BY_FOLDER = {s.folder: s for s in SETS}




# -- (2026-12-22, the User) the DN2's preset banks: A our synths, B our drums by kind ------------------------------------
# Each bank is laid out from slot 1 with no gap. Bank A: its parts in order, each a set prefix's presets by file number
# (00 INIT first). Bank B: every preset of its parts, grouped by drum kind (DRUM_KINDS' order), within a kind in its
# parts' order and by file number. "=NAME": one slot kept for a sound of the User's own that is not published (B001, the
# User's kick: the zip and the Backup folder leave its number free). "|": the parts after it were added later and go
# after the others, laid out on their own, so the slots before them keep their numbers. "PFX NN": that one preset (TERRAIN's KICK goes to the
# drums; a preset placed in a bank by name leaves the other bank). A part with no presets yet gives no slots.
# presets_zip.py makes a zip of each bank, laid out as on the DN2 ("A001 NAME.dn2pst", the sound's own name);
# scripts/presets_to_bank.py --layout writes it.
@dataclasses.dataclass(frozen=True)
class Bank:
    letter: str
    title: str
    what: str
    parts: tuple[str, ...]
    by_kind: bool = False


BANK_SIZE = 256
# the drum kinds, in bank B's order, each with the words of a sound's name that say it (the first word that says one wins)
DRUM_KINDS = (("KICK", ("BD", "BOOM", "KICK")), ("SNARE", ("SD", "RS")), ("CLAP", ("CP",)), ("CLOSED HAT", ("CH", "HAT")),
              ("OPEN HAT", ("OH",)), ("RIDE", ("RD",)), ("CRASH", ("CR", "CY")), ("TOM", ("TOM",)),
              ("PERCUSSION", ("COWBELL", "BELL", "KNOCK", "HIT", "RATTLE", "RAIN", "SWARM")), ("INIT", ("INIT",)))
# a set's sounds whose names say no kind: the machine's own (digikit's BD is a kick)
KIND_OF_PREFIX = {"BD": "KICK"}
BANKS = (
    Bank("A", "Bank A: synths", "every synth set in the DN2's bank A, numbered as there: ANALOG 2, JUNO, DRONE, TB-303, "
         "PLAITS, MONOMACHINE, RIFT's synth and FX machines, the INITs of the machines that are not ours, then "
         "digikit's PD, ANALOG and PLUCK and TERRAIN (added after: the slots before them keep their numbers)",
         ("AN2", "JUN", "DRN", "303", "PLT", "MNM", "FSC", "ORG", "SLT", "LIG", "CTR", "STA", "CNT", "CHR",
          *BY_FOLDER["INIT"].prefixes, "|", "PD", "ANA", "PLK", "TER")),
    Bank("B", "Bank B: drums", "every drum sound in the DN2's bank B, numbered as there, by kind: kicks, snares and "
         "rimshots, claps, closed hats, open hats, rides, crashes, toms, percussion, then the drum machines' INITs (DRUM, "
         "SOPHIE, MACHINEDRUM, RIFT's JUNCTION and SPALL); then digikit's BD and TERRAIN's KICK, by kind (added after: "
         "the slots before them keep their numbers); B001 is left free: it holds a sound of the User's own on the DN2",
         ("=H_KICK", "DRM", "SPH", "MD", "JNC", "SPL", "|", "BD", "TER 07"), by_kind=True),
)


def payload_name(path) -> str:
    """the sound's own name: its payload's name in the file's manifest (what the DN2 lists)"""
    import json
    import zipfile
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read("manifest.json"))["Payload"]


def drum_kind(prefix: str, name: str) -> tuple[str, bool]:
    """-> (a drum sound's kind, whether its name said it): the first word of the name after the prefix that names one"""
    for word in name.split(" ")[1:]:
        for kind, words in DRUM_KINDS:
            if word in words:
                return kind, True
    return KIND_OF_PREFIX.get(prefix, "PERCUSSION"), False


def _files(src, part: str) -> list:
    if part == "|":
        return []
    import pathlib
    prefix, _, number = part.partition(" ")
    folder = pathlib.Path(src) / BY_PREFIX[prefix].folder
    files = [f for f in folder.glob(f"{prefix} *.dn2pst") if not number or _number(f) == int(number)]
    return sorted(files, key=lambda f: (_number(f), f.name))


def _number(f) -> int:
    """a preset file's number: its name's first word of digits ("FSC 03 VIBRAPHONE", "DT2 GRD 00 INIT")"""
    return int(next(w for w in f.name.split(" ") if w.isdigit()))


def layout(bank: Bank, src) -> list[tuple[int, object, str]]:
    """-> [(slot 1.., the preset's path or None for a kept slot, its name)] in BANK's order, from the presets folder SRC"""
    taken = {f for b in BANKS if b is not bank for p in b.parts if " " in p for f in _files(src, p)}
    kept = [p[1:] for p in bank.parts if p.startswith("=")]
    order = [k for k, _w in DRUM_KINDS]
    items, group = [], []
    for p in (*bank.parts, "|"):
        if p == "|":                                    # a group added later goes after, laid out on its own
            if bank.by_kind:
                group.sort(key=lambda it: order.index(drum_kind(it[2], it[1])[0]))  # (stable: parts' order in a kind)
            items += group
            group = []
        elif not p.startswith("="):
            group += [(f, payload_name(f), p.split(" ")[0]) for f in _files(src, p) if f not in taken]
    out = [(k + 1, None, n) for k, n in enumerate(kept)]
    out += [(len(out) + k + 1, f, n) for k, (f, n, _p) in enumerate(items)]
    if len(out) > BANK_SIZE:
        raise ValueError(f"bank {bank.letter}: {len(out)} presets, a bank holds {BANK_SIZE}")
    return out


def bank_file(bank: Bank, slot: int, name: str) -> str:
    """a slot's file name in the bank's zip and folder: "A001 NAME.dn2pst" (the Backup folder's style)"""
    return f"{bank.letter}{slot:03d} {name}.dn2pst"
