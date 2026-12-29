"""Lamps on a Digitone II running a 2.0 loader build (stage 2 M2; docs/design/dsp-load/plugins.md 3.2), over USB.

    python tools/dn2lamps.py pack-md -o md.lamp                (2.0 stage 4) the md lamp: MACHINEDRUM (type 5: units MD-E and
                                                               MD-R, one description) and TRX-SD (58), for THIS tree's base
    python tools/dn2lamps.py pack-trxsd -o trxsd.lamp          (item 7) the machine genie TRX-SD on type 58 (its unit and its
                                                               description), lamp id "md", for THIS tree's base (needs the MD ROM)
    python tools/dn2lamps.py pack-rect -o rect.lamp            (2.0 stage 3) a lamp with the insert genie RECT's unit and its
                                                               description (item 3: name, labels, defaults...);
                                                               --test-label: its knob B labelled DRV2 (the page's labels are
                                                               the lamp's); for THIS tree's base (needs the MD ROM)
    python tools/dn2lamps.py pack-wishes -o wishes.lamp        (2.0 stage 4) the "wishes" lamp: our seven synth engines
                                                               (dnfw.waverider.syngenie), each its unit and its presence
                                                               description; --genies PLAITS,DRUM: those alone
    python tools/dn2lamps.py pack-dn2mk2 -o dn2mk2.lamp        (2.0 stage 4) the "dn2mk2" lamp: upstream's FM+ STAT, PAR, DYN
                                                               (AGPL-3.0), each its unit and its presence description; its
                                                               notice and source link in OUT.info.json (the index's notes)
    python tools/dn2lamps.py pack-dt2 -o dt2.lamp              (2.1) the "dt2" lamp, DN2MK2 SMP+: the seven sample engines
    python tools/dn2lamps.py pack-ins -o ins.lamp              (item 6) the insert genies' lamp (id INS_LAMP_ID): every
                                                               insert genie of the base (RECT, FLNG, FILT), each its unit
                                                               and its description; --genies RECT,FLNG: those alone
    python tools/dn2lamps.py pack-rift -o rift.lamp            (2.0, RIFT) the "rift" lamp: its RIFT genies (RIFT_LAMPS), each
                                                               with its areas and its class 3 description; pack-rift2: the
                                                               "rift2" lamp, LIGATURE, SILT and JUNCTION
    python tools/dn2lamps.py pack-digikit -o digikit.lamp      (2.0, lampise) the "digikit" lamp (DIGIKIT): digikit's PD, ANALOG,
                                                               BD and PLUCK (AGPL-3.0) lampised as wide machines with their
                                                               class 4 pages (test owner 0x3F7F, machines 400..403); needs
                                                               the bench (selas); notice and source link in OUT.info.json
    python tools/dn2lamps.py pack-terrain -o terrain.lamp      (2.0, lampise) the "terrain" lamp (TERRAIN): terrain-dn2's em/terreno
                                                               (AGPL-3.0, derived from digikit) lampised as one wide machine
                                                               with its class 4 pages (test owner 0x3F7F, machine 404); needs
                                                               the bench (selas); notice and source link in OUT.info.json
    python tools/dn2lamps.py pack-widetest -o widetest.lamp    (TEST ONLY) two wide machines (2026-12-18), CONTOUR's unit
                                                               twice under the test lamp owner's numbers, id "widetest"
    python tools/dn2lamps.py pack-fx -o wish-fx.lamp           (stage 4) the "wish-fx" lamp (WISHES FX): CHOR WIDE JUNO, FDN8 and
                                                               XDLY with a presence description each; the A2 models and
                                                               FILTER 2's pass as units alone
    python tools/dn2lamps.py pack-poolfill -o poolfill.lamp    (2.0 load on use, TEST ONLY: never published, deleted after
                                                               the round) FILT's unit grown to POOLFILL_WORDS code words
                                                               (zero words after its code: never run), id "poolfill": it
                                                               fits the pool's block A alone, never beside TRX-SD there
    python tools/dn2lamps.py install A.lamp [B.lamp ...]       into the +Drive's library (used at the next power-on)
    python tools/dn2lamps.py status                            what the last power-on made of them
    python tools/dn2lamps.py order ENTRY N                     LAMP ORDER: lower first (at the next power-on)
    python tools/dn2lamps.py delete ENTRY                      a lamp out of the library

    options: --port "Digitone II" (Windows: a substring of the port name), --chunk 512 (bytes a message)

The sample link's own client (tools/dn2samples.py Link and its requests): winmidi on Windows, mido + python-rtmidi on
the Mac (scripts/flash_cli.py's port match: exactly one Digitone II connected; the Mac's DN2 tools' Python,
scratch/remoteui/venv/bin/python). scripts/emu_lamps.py runs these commands against the emulator's link first.

A lamp is used at power-on only: install, then power the DN2 off and on.

(ABI 1.0, plugins.md 12, 2026-12-22) Every pack-* command writes an ABI lamp: format 2, base key 0, the lamp ABI this tree
has at +40 (lamp.abi(), lamp_abi.json's last entry), each unit an entry of version 3 whose references to the base are
import words and whose patch sites are named (dnfw.waverider.abipack). From 2.1 (the User, 2026-12-25) it loads only on a
Wishes of exactly its lamp ABI (lamps.c writes that build's addresses in at power-on); another Wishes skips it quietly,
state "for another Wishes version" in `status` (no error: another Multitone slot's Wishes uses it). Its version is its
lamp ABI and a build (1.1.0; abipack.BUILDS). The packer refuses a unit whose import words leave out any reference its assembly
makes to the base (the left-out import word: abirec.incomplete); `scripts/abi_entry.py --check-lamp FILE` holds a lamp
file to the same rule. pack-poolfill alone stays keyed (a test lamp for this build only: its grown code is no unit's).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

from dnfw.waverider import lamp as L

L_INFO, L_BEGIN, L_WRITE, L_END, L_DELETE, L_STATUS, L_ORDER = 16, 18, 19, 20, 22, 84, 85


def what_lamp(data: bytes) -> str:
    """a lamp file's header in words: the lamp ABI it needs, or the base key it was built for"""
    if len(data) < L.HDR:
        return "not a lamp file"
    fmt, (key, need) = struct.unpack_from("<H", data, 4)[0], struct.unpack_from("<II", data, 36)
    if fmt == L.FORMAT_ABI and key == 0:
        return f"an ABI lamp needing lamp ABI {need >> 16}.{need & 0xFFFF}"
    return f"base key {key:#010x} (keyed: this build only)"


def packed(lamp: L.Lamp, keyed: bool = False) -> bytes:
    """the lamp file, refused when a description names no unit of the lamp (op 3 would show that genie with no kind,
    type or name: the DN2 round of 2026-12-14, finding A). (ABI 1.0, 2026-12-22) packed as an ABI lamp (format 2, key 0,
    dnfw.waverider.abipack: every unit's references checked complete), KEYED: as given (a test lamp of this build only)"""
    bad = L.unpaired(lamp)
    if bad:
        raise SystemExit(f"{lamp.id}: descriptions with no unit under their genie word: {[hex(g) for g in bad]}")
    if keyed:
        return L.pack(lamp)
    from dnfw.waverider import abipack
    return L.pack(abipack.abify(lamp))


def pack_trxsd() -> bytes:
    """(2.0 stage 3 item 7) the machine genie TRX-SD on type 58: its unit and its description (name, page, icon: the base
    keeps none). Id "md" (the lamps repository's md lamp holds the machinedrum genie), so it goes in beside the "wishes" lamp"""
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    return packed(L.Lamp(id="md", name="MD TEST", base_key=L.base_key(),
                         entries=L.genie_entries(LD.lamp_record(LD.unit_index("TRX-SD")), LDS.machine_entry(LDS.TRXSD))))


# (2.0 stage 4) the id "wishes" is the synth engines' lamp now (the User, 2026-12-15): the small inserts' lamp is "wish-ins"
# (shown "WISHES INS") and the FX's "wish-fx" ("WISHES FX"; the effects port packs it): a lamp id is 8 bytes (lamp.pack)
INS_LAMP_ID = "wish-ins"
INS_NAME = INS_LAMP_NAME = "WISHES INS"
FX_LAMP_ID, FX_LAMP_NAME = "wish-fx", "WISHES FX"


def pack_md() -> bytes:
    """(2.0 stage 4) the md lamp: MACHINEDRUM on type 5, one genie of two units (MD-E, part 0: host and init; MD-R, part 1:
    render and trig; dnfw.waverider.mdgenie) under its one description, and TRX-SD on 58 (its unit and its description).
    Without it a track on type 5 is silent, MACHINE SEL lists no MACHINEDRUM and the track box reads "?"
    (csrc/msel/mgenie.c md_ready)"""
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    from dnfw.waverider import mdgenie as MG
    e, r = (LD.unit_index(n) for n in MG.UNITS)
    entries = (*L.genie_entries(LD.lamp_record(e), LDS.machine_entry(LDS.MACHINEDRUM)),
               L.unit_entry(LD.lamp_record(r), genie=LD.genie_id(r)),
               *L.genie_entries(LD.lamp_record(LD.unit_index("TRX-SD")), LDS.machine_entry(LDS.TRXSD)),
               L.Entry(L.KIND_CF, 0, _cf_part("md")))     # (2.2.0) PERC's pages: csrc/waverider/md_draw.c
    assert entries[0].genie == LD.genie_id(e), (hex(entries[0].genie), hex(LD.genie_id(e)))
    return packed(L.Lamp(id="md", name=LAMP_NAMES["md"], base_key=L.base_key(), entries=entries))


def pack_genies(names: tuple[str, ...], name: str, test_label: bool = False, lamp_id: str = INS_LAMP_ID,
                bare: tuple[str, ...] = (), cf: bytes | None = None) -> bytes:
    """the "wish-ins" lamp (WISHES INS) with the insert genies NAMES, each its unit and its description (the base has none built in:
    without the lamp a genie is not listed, and a slot holding it plays dry). Its id is the TRX-SD test lamp's: one lamp
    of an id is taken, so that one comes out of the library first. TEST_LABEL: RECT's knob B labelled DRV2 (DRIV)"""
    import dataclasses

    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    from dnfw.inserts import design as D
    by_name = {D.NAMES[d.type]: d for d in LDS.GENIES}          # (stage 4) by design's name: GATER's description says GATR
    entries = []
    for g in names:
        d = by_name[g]
        if test_label and g == "RECT":
            d = dataclasses.replace(d, labels=(d.labels[0], "DRV2", *d.labels[2:]))
        entries += L.genie_entries(LD.lamp_record(LD.unit_index(g)), LDS.entry(d))
    for g in bare:                                              # (stage 4 family 4) a unit with no description
        k = LD.unit_index(g)
        entries.append(L.unit_entry(LD.lamp_record(k), genie=LD.genie_id(k)))
    if cf is not None:                                          # (lamp ABI 1.2) its one ColdFire module, kind 3, last
        entries.append(L.Entry(L.KIND_CF, 0, cf))
    return packed(L.Lamp(id=lamp_id, name=name, base_key=L.base_key(), entries=tuple(entries)))


def pack_rect(test_label: bool = False) -> bytes:
    """RECT alone (stage 3 items 3-4's lamp)"""
    return pack_genies(("RECT",), "WISHES TEST" if test_label else INS_NAME, test_label)


def pack_ins() -> bytes:
    """(item 6) every insert genie of the base: RECT, FLNG, FILT and (stage 4) the eight moved voice inserts
    (loader.VOICE_UNITS): WISHES INS"""
    from dnfw.waverider import loader as LD
    return pack_genies(LD.VOICE_UNITS, INS_NAME, cf=_cf_part("wish-ins"))   # (2.2.0) the overviews' drawing (ovw_draw.c)


def _cf_part(lamp: str) -> bytes:
    """(2.2.0, POOL22) LAMP's ColdFire module (dnfw.waverider.cfparts: its pages, out of the base), for this build's base"""
    from dnfw.waverider import cfparts
    return cfparts.packed(lamp)


def pack_fx() -> bytes:
    """(stage 4) the FX genies built so far (loader.POST_UNITS: CHOR, WIDE, JUNO; family 4: the A2 filter models,
    loader.FILT_UNITS): WISHES FX. A filter model has no description (the base's filter list keeps its five types; no
    lamp, the slot passes unfiltered): its unit alone, under its genie word (lou.FILT_KEY + its filter type); (family 5)
    FILTER 2's pass the same way (loader.F2_UNITS, lou.F2_KEY; no lamp: FILTER 2 does nothing); (family 6) FDN8 and XDLY
    (loader.BUS_UNITS), with a presence description each (no lamp: not listed as inserts, the sends play stock's)"""
    from dnfw.waverider import loader as LD
    return pack_genies(LD.POST_UNITS + LD.BUS_UNITS, FX_LAMP_NAME, lamp_id=FX_LAMP_ID,
                       bare=LD.FILT_UNITS + LD.F2_UNITS + LD.CMP3_UNITS,     # (2.2.0) CMP3: its unit alone, lou.CMP3_KEY,
                       cf=_cf_part("wish-fx"))          # (2.2.0) its pages' ColdFire module: XDLY, FDN8, CMP3


def pack_wishes(names: tuple[str, ...] = (), lid: str = "wishes") -> bytes:
    """(2.0 stage 4) the "wishes" lamp (LID "dn2mk2": upstream's FM+): its engines NAMES (default every one of it,
    dnfw.waverider.syngenie.LAMPS), each its
    unit (one part) under its presence description (lampdesc.syn_presence: the base keeps the engine's pages and names).
    Without it an engine is not in MACHINE SEL, a track on it is silent and its track box reads "?" (csrc/msel/mgenie.c
    syn_ready)"""
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    from dnfw.waverider import syngenie as SG
    entries = []
    for n in names or SG.LAMPS[lid]:
        assert SG.lamp_of(n) == lid, (n, lid)
        entries += L.genie_entries(LD.lamp_record(LD.unit_index(SG.unit(n))), LDS.machine_entry(LDS.syn_presence(SG.ENGINES[n])))
    return packed(L.Lamp(id=lid, name=LAMP_NAMES[lid], base_key=L.base_key(), entries=tuple(entries)))


def pack_dt2() -> bytes:
    """(2.1, docs/design/dsp-load/engines-lamp.md) the "dt2" lamp, DN2MK2 SMP+: the sample engines (ONESHOT, WERP, STRETCH,
    REPITCH, GRID, SLICE, FLEX), one unit (dnfw.sampler.dt2lamp UNIT) under one presence description on ONESHOT's type
    (lampdesc.dt2_presence; the other six types count as it). Without it the seven types are not in MACHINE SEL, a track on
    one is silent and its track box reads "?" (csrc/msel/mgenie.c syn_ready); the recorder, the link and the pool stay"""
    from dnfw.sampler import dt2lamp as DT
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    if not DT.on():
        raise SystemExit("pack-dt2: the sample engines are the base's in this build (dnfw.sampler.dt2lamp)")
    entries = L.genie_entries(LD.lamp_record(LD.unit_index(DT.UNIT)), LDS.machine_entry(LDS.dt2_presence()))
    return packed(L.Lamp(id=DT.LAMP, name=LAMP_NAMES[DT.LAMP], base_key=L.base_key(), entries=tuple(entries)))


LAMP_NAMES = {"wishes": "WISHES SYNTH", "dn2mk2": "DN2MK2 FM+", "dt2": "DN2MK2 SMP+"}   # (the User, 2026-12-24: was WISHES;
# 2026-12-25: dt2 "DN2MK2 SMP+", "+ because we added a lot")
# (2.0 stage 4, the User 2026-12-15) what a lamp's info carries (a repository index's "notes", plugins.md 4.1): dn2mk2's
# FM+ is upstream's code under AGPL-3.0, so its notice and where its corresponding source is. Nothing is published upstream
INFO = {"dn2mk2": {"notes": "FM+ STAT, PAR and DYN from De-Pattern's dn2mk2-firmware, AGPL-3.0. Corresponding source: "
                              "https://github.com/w0ts/dn2-wishes (THIRD-PARTY.md)", "license": "AGPL-3.0-or-later",
                    "source": "https://github.com/w0ts/dn2-wishes"},
        # (2.1) the sample engines: upstream's sampler (De-Pattern's dn2mk2-firmware, AGPL-3.0), with Wishes' own additions
        "dt2": {"warn": "Without it there are no sample machines: ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE and FLEX "
                        "leave MACHINE SEL and their tracks are silent (the recorder and the samples stay).",
                "notes": "ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE and FLEX: the sample engines of De-Pattern's "
                         "dn2mk2-firmware with Wishes' additions, AGPL-3.0. Corresponding source: "
                         "https://github.com/w0ts/dn2-wishes (THIRD-PARTY.md)", "license": "AGPL-3.0-or-later",
                "source": "https://github.com/w0ts/dn2-wishes"}}


# RIFT's ten machines pass one lamp's LAMP_FILE_MAX (2026-12-18): two lamps, by size
# (the User, 2026-12-24: RIFT 1 and RIFT 2, two checkboxes on the page; were RIFT TEST and RIFT TEST 2)
RIFT_LAMPS = {"rift": ("RIFT 1", ("CONTOUR", "SPALL", "ORGAN", "STRATA", "CONTACT", "CHORUS", "FASCIA")),
              "rift2": ("RIFT 2", ("LIGATURE", "SILT", "JUNCTION"))}
for _lid, (_name, _units) in RIFT_LAMPS.items():
    LAMP_NAMES[_lid] = _name
    INFO[_lid] = {"notes": f"{', '.join(_units)}: RIFT by the DN2-Rift project (De-Pattern), AGPL-3.0. Licence and third-party "
                           "notices: src/dnfw/rift (LICENSE, THIRD-PARTY.md, NOTICE.md) in the corresponding source: "
                           "https://github.com/w0ts/dn2-wishes", "license": "AGPL-3.0-or-later",
                  "source": "https://github.com/w0ts/dn2-wishes"}


def pack_rift(lid: str = "rift") -> bytes:
    """(2.0, the rift lamps; claude/lamp-rift) the lamp LID of RIFT_LAMPS: each RIFT genie of this base (loader.RIFT_UNITS)
    it carries, its unit with its areas and its class 3 description (dnfw.rift.desc: RIFT's records, so an old RIFT project
    opens as it sounded). RIFT by De-Pattern (DN2-Rift), AGPL-3.0 (src/dnfw/rift/NOTICE.md)"""
    from dnfw.rift import desc as RD
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    by_type = {d.type: d for d in RD.all_descs()}
    name, units = RIFT_LAMPS[lid]
    if not set(units) & set(LD.RIFT_UNITS):
        raise SystemExit(f"{lid}: this base has none of its machines")
    entries = []
    for g in (u for u in LD.RIFT_UNITS if u in units):
        d = by_type[LD.RIFT_TYPE[g]]
        entries += L.genie_entries(LD.lamp_record(LD.unit_index(g)), LDS.machine3_entry(RD.machine3(d)))
    # (2.2.0) no ColdFire module here: RIFT's pages (18.5 KB) would take both 2.0 lamps past FILE_MAX (measured: 144,204
    # and 133,520 B); the release's RIFT lamps are the split ones (pack_split), which carry it
    return packed(L.Lamp(id=lid, name=name, base_key=L.base_key(), entries=tuple(entries)))


# (2.1, the User 2026-12-26) RIFT's and FM+'s machines in two kinds of lamps: those that play 16 voices at their init
# sound, and those that cannot ("RIFT*", "FM+*"), so users can install only the 16-voice-ready ones. The grouping is the
# SYN overview's steady star (dnfw.load.ovstar, read at build time: never a list kept here); a group past one lamp's
# FILE_MAX goes on in a second lamp of it ("RIFT 2", "RIFT* 2"), the machines in their base order. A machine keeps its
# type in any lamp, so a project finds it. Ids new in 2.1 (the 2.0 lamps were rift, rift2 and dn2mk2): FAMILY's 16-voice
# lamps FAM16, FAM16B, .., its starred FAMX, FAMXB, ..; their version the lamp ABI and build 0 (1.1.0)
SPLIT_FAMILIES = {"rift": ("RIFT", "rift16", "riftx"), "fm": ("FM+", "fm16", "fmx")}
SPLIT_MORE = ("", "b", "c")                    # a group's first, second and third lamp
SPLIT_IDS = tuple(i + m for _n, a, b in SPLIT_FAMILIES.values() for i in (a, b) for m in SPLIT_MORE)
SPLIT_NOTES = {"rift": "RIFT by the DN2-Rift project (De-Pattern), AGPL-3.0. Licence and third-party notices: src/dnfw/rift "
                       "(LICENSE, THIRD-PARTY.md, NOTICE.md) in the corresponding source: https://github.com/w0ts/dn2-wishes",
               "fm": "from De-Pattern's dn2mk2-firmware, AGPL-3.0. Corresponding source: https://github.com/w0ts/dn2-wishes "
                     "(THIRD-PARTY.md)"}
_SPLIT: dict[str, tuple[str, str, tuple[str, ...]]] = {}


def _family_units(fam: str) -> tuple[tuple[str, int], ...]:
    """FAMILY's machines in their base order, each with its machine type"""
    if fam == "rift":
        from dnfw.waverider import loader as LD
        return tuple((u, LD.RIFT_TYPE[u]) for u in LD.RIFT_UNITS)
    from dnfw.mnm import machines as M
    from dnfw.waverider import syngenie as SG
    types = {m.NAME: ty for m, ty in zip(M.CF_ALL, M.CF_TYPES)}
    return tuple((n, types[n]) for n in SG.LAMPS[SG.FM_LAMP])


def _split_entries(fam: str, units: tuple[str, ...]) -> list:
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    entries = []
    if fam == "rift":
        from dnfw.rift import desc as RD
        by_type = {d.type: d for d in RD.all_descs()}
        for g in units:
            entries += L.genie_entries(LD.lamp_record(LD.unit_index(g)), LDS.machine3_entry(RD.machine3(by_type[LD.RIFT_TYPE[g]])))
        return entries
    from dnfw.waverider import syngenie as SG
    for n in units:
        entries += L.genie_entries(LD.lamp_record(LD.unit_index(SG.unit(n))), LDS.machine_entry(LDS.syn_presence(SG.ENGINES[n])))
    return entries


def _chunks(fam: str, units: tuple[str, ...]) -> list[tuple[str, ...]]:
    """UNITS in lamps of FILE_MAX at most, in order: a lamp's size is its header and each unit's own part (measured: a
    lamp of several machines is exactly the sum of one-machine lamps less their headers)"""
    out: list[list[str]] = []
    size = 0
    cf = len(_cf_part("rift")) + L.ENTRY if fam == "rift" else 0   # (2.2.0) RIFT's pages' module in each of its lamps
    for u in units:
        own = len(L.pack(L.Lamp(id="size", name="SIZE", base_key=0, entries=tuple(_split_entries(fam, (u,)))))) - L.HDR
        if not out or size + own > L.FILE_MAX:
            out.append([])
            size = L.HDR + 4096 + cf         # (room for what abify adds: its import words, the ABI header)
        out[-1].append(u)
        size += own
    return [tuple(c) for c in out]


def split_lamps() -> dict[str, tuple[str, str, tuple[str, ...]]]:
    """(2.1) lamp id -> (its name, its family, its machines), in the release's order: each family's 16-voice lamps, then
    its starred ones. Worked out once a process (the star table, the machines' sizes)"""
    if _SPLIT:
        return _SPLIT
    from dnfw.load import ovstar as OS
    star = OS.steady()
    for fam, (name, ready, short) in SPLIT_FAMILIES.items():
        units = _family_units(fam)
        for gid, gname, group in ((ready, name, tuple(u for u, ty in units if ty not in star)),
                                  (short, name + "*", tuple(u for u, ty in units if ty in star))):
            if not group:
                continue
            chunks = _chunks(fam, group)
            if len(chunks) > len(SPLIT_MORE):
                raise SystemExit(f"{gid}: {len(chunks)} lamps, {len(SPLIT_MORE)} at most")
            for k, c in enumerate(chunks):
                _SPLIT[gid + SPLIT_MORE[k]] = (gname + (f" {k + 1}" if k else ""), fam, c)
    return _SPLIT


def lamp_name(lid: str) -> str:
    """lamp LID's name (LAMP_NAMES; a split lamp's from split_lamps)"""
    return split_lamps()[lid][0] if lid in SPLIT_IDS else LAMP_NAMES[lid]


def lamp_info(lid: str) -> dict:
    """lamp LID's notice, licence and source (INFO; a split lamp's: its machines and its family's notice)"""
    if lid not in SPLIT_IDS:
        return INFO.get(lid, {})
    _name, fam, units = split_lamps()[lid]
    return {"notes": f"{', '.join(units)}: {SPLIT_NOTES[fam]}", "license": "AGPL-3.0-or-later",
            "source": "https://github.com/w0ts/dn2-wishes"}


def pack_split(lid: str) -> bytes:
    """(2.1) the split lamp LID (split_lamps); refused when this tree's star table gives it no machine"""
    lamps = split_lamps()
    if lid not in lamps:
        raise SystemExit(f"{lid}: no such lamp with this tree's star table (its lamps: {', '.join(lamps)})")
    name, fam, units = lamps[lid]
    entries = _split_entries(fam, units)
    if fam == "rift":                          # (2.2.0) RIFT's pages: one module in every RIFT lamp (cfmods.c cf_same)
        entries.append(L.Entry(L.KIND_CF, 0, _cf_part("rift")))
    data = packed(L.Lamp(id=lid, name=name, base_key=L.base_key(), entries=tuple(entries)))
    if len(data) > L.FILE_MAX:
        raise SystemExit(f"{lid}: {len(data):,} B, more than one lamp's {L.FILE_MAX:,} B")
    return data


DIGIKIT_ID, DIGIKIT_NAME = "digikit", "DIGIKIT"
DIGIKIT_SOURCE = "https://github.com/ElekLabs/digikit"
DIGIKIT_COMMIT = "40e1f995add1"
LAMP_NAMES[DIGIKIT_ID] = DIGIKIT_NAME
INFO[DIGIKIT_ID] = {"notes": "PD (Phase Dist), ANALOG and BD (Bass Drum) by fadedlimes, PLUCK by digikit: machine modules of "
                             f"ElekLabs' digikit ({DIGIKIT_SOURCE}, commit {DIGIKIT_COMMIT}), AGPL-3.0, lampised at build "
                             "time. Licence and notices: src/dnfw/lampise/vendor/digikit (LICENSE, VENDOR.json) and "
                             "THIRD-PARTY.md in the corresponding source: https://github.com/w0ts/dn2-wishes",
                    "license": "AGPL-3.0-or-later", "source": "https://github.com/w0ts/dn2-wishes"}


def pack_digikit() -> bytes:
    """(2.0, lampise) the "digikit" lamp (DIGIKIT): the lampised digikit modules in dnfw.lampise.pack.DIGIKIT_LAMP's order,
    each a wide machine with its class 4 page under the lamp's registry number (pack.DIGIKIT_OWNER, machines
    pack.DIGIKIT_FIRST..: the numbers lamps/digikit.json gives the Wishes app). Needs the bench (selas, as scripts/lampise_check.py)"""
    import tempfile

    from dnfw.lampise import dkmodule as DK
    from dnfw.lampise import pack as P
    mods = [DK.read(DK.vendored(mid)) for mid in P.DIGIKIT_LAMP]
    with tempfile.TemporaryDirectory(prefix="dklamp-") as tmp:
        data, _texts = P.lamp_file(mods, pathlib.Path(tmp), DIGIKIT_ID, DIGIKIT_NAME, P.DIGIKIT_OWNER, P.DIGIKIT_FIRST)
    if len(data) > L.FILE_MAX:
        raise SystemExit(f"{DIGIKIT_ID}: {len(data):,} B, more than one lamp's {L.FILE_MAX:,} B")
    return data


TERRAIN_ID, TERRAIN_NAME = "terrain", "TERRAIN"
TERRAIN_SOURCE = "https://github.com/ycmdynp9vw-coder/terrain-dn2"
TERRAIN_COMMIT = "1722b406929f"
LAMP_NAMES[TERRAIN_ID] = TERRAIN_NAME
INFO[TERRAIN_ID] = {"notes": f"TERRAIN (TERRN) by em: the terreno machine module of terrain-dn2 ({TERRAIN_SOURCE}, commit "
                             f"{TERRAIN_COMMIT}), derived from digikit by Em D ({DIGIKIT_SOURCE}), AGPL-3.0, lampised at build "
                             "time. Licence and notices: src/dnfw/lampise/vendor/terrain-dn2 (LICENSE, NOTICE, VENDOR.json) and "
                             "THIRD-PARTY.md in the corresponding source: https://github.com/w0ts/dn2-wishes",
                    "license": "AGPL-3.0-or-later", "source": "https://github.com/w0ts/dn2-wishes"}


def pack_terrain() -> bytes:
    """(2.0, lampise) the "terrain" lamp (TERRAIN): terrain-dn2's em/terreno (dnfw.lampise.pack.TERRAIN_LAMP), one wide
    machine with its class 4 pages under the lamp's registry number (pack.TERRAIN_OWNER, machine pack.TERRAIN_FIRST: the
    number lamps/terrain.json gives the Wishes app). Needs the bench (selas, as scripts/lampise_check.py)"""
    import tempfile

    from dnfw.lampise import dkmodule as DK
    from dnfw.lampise import pack as P
    mods = [DK.read(DK.vendored(mid)) for mid in P.TERRAIN_LAMP]
    with tempfile.TemporaryDirectory(prefix="terlamp-") as tmp:
        data, _texts = P.lamp_file(mods, pathlib.Path(tmp), TERRAIN_ID, TERRAIN_NAME, P.TERRAIN_OWNER, P.TERRAIN_FIRST)
    if len(data) > L.FILE_MAX:
        raise SystemExit(f"{TERRAIN_ID}: {len(data):,} B, more than one lamp's {L.FILE_MAX:,} B")
    return data


VOYCE_ID, VOYCE_NAME = "voyce", "VOYCE"
VOYCE_SOURCE = "https://github.com/shhimhuntingrabbits/digivoice-voyce"
VOYCE_COMMIT = "f5f3f61"
LAMP_NAMES[VOYCE_ID] = VOYCE_NAME
INFO[VOYCE_ID] = {"notes": f"VOYCE, a singing voice, by shhimhuntingrabbits ({VOYCE_SOURCE}, commit {VOYCE_COMMIT}), AGPL-3.0; "
                           "its voices from VocalSet (CC BY 4.0). A big lamp (about 0.85 MB): it adds about 3.5 s to every "
                           "power-on, and a Voyce track stays silent for about 5 s after it while the DSP unpacks its "
                           "sound. Licence and notices: third_party/voyce (LICENSE, NOTICE.md, CREDITS.md) and "
                           "THIRD-PARTY.md in the corresponding source: https://github.com/w0ts/dn2-wishes",
                  "license": "AGPL-3.0-or-later", "source": "https://github.com/w0ts/dn2-wishes"}


def pack_voyce() -> bytes:
    """(2.2) the "voyce" lamp (VOYCE): Voyce's genie as one wide machine with its class 4 page and its ColdFire module
    (dnfw.voyce.lamp), owner 0x2007, machine 0. A big lamp (lamp.BIG_MAX). Needs the bench (selas, as
    scripts/voyce_genie_check.py)"""
    import tempfile

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
    import voyce_genie_check as VC
    from dnfw.voyce import lamp as VL
    with tempfile.TemporaryDirectory(prefix="voyce-lamp-") as tmp:
        data = VL.lamp_file(VC.resolve_unit, pathlib.Path(tmp))
    if VC.UNPROVEN:
        raise SystemExit(f"{VOYCE_ID}: multifunction lines not proven: {VC.UNPROVEN[:3]}")
    if len(data) > L.BIG_MAX:
        raise SystemExit(f"{VOYCE_ID}: {len(data):,} B, more than a big lamp's {L.BIG_MAX:,} B")
    return data


THRU_ID, THRU_NAME = "thru", "THRU"
LAMP_NAMES[THRU_ID] = THRU_NAME
INFO[THRU_ID] = {"notes": "THRU, another track's sound through this track's chain (Wishes' own; after the idea of Overtone's "
                          "THRU, complex-ping, AGPL-3.0: no code of it). It hears its source one block (0.67 ms) late. "
                          "Its ColdFire module runs in the audio interrupt every frame (MIX's cut, the layering): at most "
                          "2,973 instructions a frame, 8 THRU tracks layering (scripts/thru_cf_cost.py).",
                 "license": "AGPL-3.0-or-later", "source": "https://github.com/w0ts/dn2-wishes"}


def pack_thru() -> bytes:
    """(2.2) the "thru" lamp (THRU): THRU's genie as one wide machine with its class 4 page and its ColdFire module
    (dnfw.thru.lamp), owner 0x200A, machine 0. Needs the bench (selas and m68k gcc, as scripts/thru_genie_check.py)"""
    import tempfile

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
    import thru_genie_check as TC
    from dnfw.thru import lamp as TL
    with tempfile.TemporaryDirectory(prefix="thru-lamp-") as tmp:
        data = TL.lamp_file(TC.resolve_unit, pathlib.Path(tmp))
    if TC.UNPROVEN:
        raise SystemExit(f"{THRU_ID}: multifunction lines not proven: {TC.UNPROVEN[:3]}")
    if len(data) > L.FILE_MAX:
        raise SystemExit(f"{THRU_ID}: {len(data):,} B, more than one lamp's {L.FILE_MAX:,} B")
    return data


WAVERIDER_ID, WAVERIDER_NAME = "waverid", "WAVERIDER"
WAVERIDER_COMMIT = "88d8b7bc"
LAMP_NAMES[WAVERIDER_ID] = WAVERIDER_NAME
INFO[WAVERIDER_ID] = {"notes": "WAVERIDER: Waverider, dn2mk2's wavetable machine up to its v0.10 (De-Pattern, "
                               f"https://github.com/De-Pattern/dn2mk2-firmware, commit {WAVERIDER_COMMIT}), AGPL-3.0, "
                               "with its nine wavetables. A big lamp (about 0.15 MB). Notices: "
                               "src/dnfw/wavegenie/v010/NOTICE.md and THIRD-PARTY.md in the corresponding source: "
                               "https://github.com/w0ts/dn2-wishes",
                      "license": "AGPL-3.0-or-later", "source": "https://github.com/w0ts/dn2-wishes"}


def pack_waverider() -> bytes:
    """(2.2) the "waverid" lamp (WAVERIDER): dn2mk2 v0.10's Waverider as one wide machine with its class 4 page
    (dnfw.wavegenie.lamp), owner 0x2008, machine 0. A big lamp (lamp.BIG_MAX): its nine tables are its const area. Needs
    the bench (selas with tools/selache's patches, as scripts/waverider_genie_check.py)"""
    import tempfile

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
    import waverider_genie_check as WC
    from dnfw.wavegenie import lamp as WL
    with tempfile.TemporaryDirectory(prefix="waverider-lamp-") as tmp:
        data = WL.lamp_file(WC.resolve_unit, pathlib.Path(tmp))
    if len(data) > L.BIG_MAX:
        raise SystemExit(f"{WAVERIDER_ID}: {len(data):,} B, more than a big lamp's {L.BIG_MAX:,} B")
    return data


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def lamp_adds(lid: str, genies: tuple[str, ...] = ()) -> str:
    """(the User, 2026-12-24) what lamp LID adds, one plain line for the builder page (its info's "adds", beside its name),
    from the lists its packer packs (GENIES: a --genies lamp's own): the machines by their full names (MACHINE SEL's long
    names; RIFT's and the lampised ones' whole names, where the screen shortens them)"""
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    if lid in ("wishes", "dn2mk2"):
        from dnfw.mnm import machines as M
        from dnfw.waverider import syngenie as SG
        names = [M.LIST_NAMES[n][0].upper() for n in genies or SG.LAMPS[lid]]
        return f"{_count(len(names), 'machine', 'machines')}: {', '.join(names)}"
    if lid == "md":
        return f"MACHINEDRUM and {LDS.TRXSD.name}"
    if lid == "dt2":
        from dnfw.sampler import machines as SM
        return f"{_count(len(SM.NAMES), 'machine', 'machines')}: {', '.join(SM.NAMES)}"
    if lid == INS_LAMP_ID:
        names = genies or LD.VOICE_UNITS
        return f"{_count(len(names), 'insert', 'inserts')}: {', '.join(names)}"
    if lid == FX_LAMP_ID:
        bus = {"FDN8": "the FDN8 reverb", "XDLY": "the XDLY delay"}
        f2 = ["FILTER 2"] if LD.F2_UNITS else []
        parts = [*LD.POST_UNITS, *(bus.get(n, n) for n in LD.BUS_UNITS), *f2]
        filt = LD.FILT_UNITS
        return (f"FX and filters: {', '.join(parts)}"
                + (f" and {_count(len(filt), 'filter model', 'filter models')} ({', '.join(filt)})" if filt else ""))
    if lid in RIFT_LAMPS:
        units = [u for u in LD.RIFT_UNITS if u in RIFT_LAMPS[lid][1]]
        return f"{_count(len(units), 'machine', 'machines')}: {', '.join(units)}"
    if lid in SPLIT_IDS:                                            # (2.1) the split lamps
        from dnfw.mnm import machines as M
        _name, fam, units = split_lamps()[lid]
        names = [u if fam == "rift" else M.LIST_NAMES[u][0].upper() for u in units]
        return f"{_count(len(names), 'machine', 'machines')}: {', '.join(names)}"
    if lid in (DIGIKIT_ID, TERRAIN_ID):
        from dnfw.lampise import dkmodule as DK
        from dnfw.lampise import pack as P
        mods = [DK.read(DK.vendored(mid)) for mid in (P.DIGIKIT_LAMP if lid == DIGIKIT_ID else P.TERRAIN_LAMP)]
        names = [m.name.upper() if m.id in P.NAMES else P.names(m)[0] for m in mods]
        return f"{_count(len(names), 'machine', 'machines')}: {', '.join(names)}"
    if lid == VOYCE_ID:
        return "1 machine: VOYCE (a singing voice)"
    if lid == THRU_ID:
        return "1 machine: THRU (another track through this one)"
    if lid == WAVERIDER_ID:
        return "1 machine: WAVERIDER (dn2mk2's wavetable machine, two oscillators, nine tables)"
    raise KeyError(lid)


def lamp_short16(lid: str, genies: tuple[str, ...] = ()) -> list[str]:
    """(2.1, the User 2026-12-26: users pick the 16-voice-ready lamps) the machines of lamp LID that cannot play 16 voices
    at their init sound, by the names lamp_adds gives them (its info's "short16"): the firmware's own steady star of the
    SYN and FILTER overviews (dnfw.load.ovstar, read at build time; a lampised wide machine: MACHINE SEL's star, as the
    firmware's: 2.1, the DN2's count under 16 in dnfw.load.voices, or no count yet). Inserts and FX: none (not machines)"""
    from dnfw.load import ovstar as OS
    star = OS.steady()
    if lid in ("wishes", "dn2mk2"):
        from dnfw.mnm import machines as M
        from dnfw.waverider import syngenie as SG
        types = {**{m.NAME: ty for m, ty in zip(M.CF_ALL, M.CF_TYPES)}, **{h.NAME: h.TYPE for h in M.HOSTS}}
        return [M.LIST_NAMES[n][0].upper() for n in genies or SG.LAMPS[lid] if types.get(n) in star]
    if lid == "md":
        from dnfw.engines.machines import GENIE_TYPES
        from dnfw.waverider import lampdesc as LDS
        trx = next(ty for ty, n in GENIE_TYPES.items() if n == LDS.TRXSD.name)
        return [n for n, ty in (("MACHINEDRUM", 5), (LDS.TRXSD.name, trx)) if ty in star]
    if lid in SPLIT_IDS:                                            # (2.1) a starred lamp: every machine of it
        return lamp_adds(lid).split(": ", 1)[1].split(", ") if split_lamps()[lid][0].split(" ")[0].endswith("*") else []
    if lid in RIFT_LAMPS:
        from dnfw.engines.machines import RIFT_TYPES
        from dnfw.waverider import loader as LD
        by = {n: ty for ty, n in RIFT_TYPES.items()}
        return [u for u in LD.RIFT_UNITS if u in RIFT_LAMPS[lid][1] and by[u] in star]
    if lid in (DIGIKIT_ID, TERRAIN_ID):
        from dnfw.lampise import cost as LC
        from dnfw.lampise import dkmodule as DK
        from dnfw.lampise import pack as P
        from dnfw.waverider import msel
        over = {w for w, b in msel.wide_stars().items() if b}
        words = {m: w for w, m in _wide_words().items()}
        mods = [DK.read(DK.vendored(mid)) for mid in (P.DIGIKIT_LAMP if lid == DIGIKIT_ID else P.TERRAIN_LAMP)]
        assert all(m.id in LC.RUNNER for m in mods), "a lampised machine without a measured cost"
        return [m.name.upper() if m.id in P.NAMES else P.names(m)[0] for m in mods if words[m.id] in over]
    return []


def lamp_star16(data: bytes) -> list[str]:
    """(2.1) the names, as the DN2 and the file show them (dnfw.waverider.lamp.contents), of lamp file DATA's machines with
    the steady star: a machine by its type (dnfw.load.ovstar), a wide machine by its number (MACHINE SEL's star). The
    Manager's Lamps tab stars a genie list's machines by these (its info's "star16")"""
    from dnfw.load import ovstar as OS
    star = OS.steady()
    got = L.contents(data)
    over: set = set()
    if any(c.kind == 4 for c in got):
        from dnfw.waverider import msel
        over = {w for w, b in msel.wide_stars().items() if b}           # (2.1) MSEL_WIDE_STAR, dnfw.load.voices
    return [c.name for c in got if (c.kind in (2, 3) and c.type in star) or (c.kind == 4 and c.word in over)]


def _wide_words() -> dict[int, str]:
    """each lampised machine's wide word -> its module id (dnfw.lampise.cost.runner_by_word's words)"""
    from dnfw.lampise import pack as P
    from dnfw.waverider import lampdesc as LDS
    return {LDS.wide_word(owner, first + k): m for mods, owner, first in P.LAMPS.values() for k, m in enumerate(mods)}


# the release's lamps by their pack command (their info.json beside the file: "adds", and the notice where INFO has one)
PACK_IDS = {"pack-wishes": "wishes", "pack-dn2mk2": "dn2mk2", "pack-dt2": "dt2", "pack-md": "md", "pack-ins": INS_LAMP_ID, "pack-fx": FX_LAMP_ID,
            "pack-rift": "rift", "pack-rift2": "rift2", "pack-digikit": DIGIKIT_ID, "pack-terrain": TERRAIN_ID, "pack-voyce": VOYCE_ID,
            "pack-waverider": WAVERIDER_ID, "pack-thru": THRU_ID, **{f"pack-{i}": i for i in SPLIT_IDS}}
LAMP_NAMES.update({"md": "MACHINEDRUM", INS_LAMP_ID: INS_NAME, FX_LAMP_ID: FX_LAMP_NAME})


WIDE_TEST_OWNER, WIDE_TEST_MACHINES = 0x3F7F, (1, 300)   # the last lamp number: never given to a lamp (registry/lamps.txt)


def pack_widetest() -> bytes:
    """(test only, 2026-12-18, docs/design/dsp-load/wide-types-adoption.md) two WIDE machines, id 'widetest', name WIDE TEST: RIFT's
    CONTOUR unit twice, WIDE1 and WIDE2 (machines 1 and 300 of the test owner), each with CONTOUR's page (its knobs on
    the wide records of the same slots, lampdesc.knobs_on_wide). They sound as
    CONTOUR does; what they test is the number: list, play, save, load, without the lamp and back"""
    import dataclasses

    from dnfw.engines.machines import WIDE_FIRST
    from dnfw.rift import desc as RD
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    d = next(x for x in RD.all_descs() if x.type == LD.RIFT_TYPE["CONTOUR"])
    entries = []
    for k, m in enumerate(WIDE_TEST_MACHINES):
        page = RD.machine3(d)                   # (2026-12-20) its knobs on the wide records of their slots: CONTOUR's unit reads
        dk = dataclasses.replace(page, type=WIDE_FIRST, name=f"WIDE{k + 1}", short=f"WD{k + 1}",   # the same words
                                 knobs=LDS.knobs_on_wide(page.knobs))
        entries += LDS.wide_entries(LD.wide_lamp_record(LD.unit_index("CONTOUR")), dk, WIDE_TEST_OWNER, m, k)
    return packed(L.Lamp(id="widetest", name="WIDE TEST", base_key=L.base_key(), entries=tuple(entries)))


POOLFILL_WORDS = 2366                       # 9,464 B (FILT 179 + 3 x 729: whole 48-bit words; span 9,472 B): block A (10,496 B) alone; not beside TRX-SD (2,048 B); not B (6,912 B)


def pack_poolfill() -> bytes:
    """(load on use, test only) FILT's lamp record with its code grown to POOLFILL_WORDS: zero words (SHARC NOPs, in
    whole 48-bit pairs: 3 words each) after its code, its count and its code sum updated; its patches and relocations
    unchanged (they point into its own code, which keeps its place). With FILT's description, id 'poolfill'"""
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    rec = LD.lamp_record(LD.unit_index("FILT"))
    n = rec[3]
    grow = POOLFILL_WORDS - n
    if grow <= 0 or grow % 3:
        raise SystemExit(f"POOLFILL: FILT has {n} code words; {POOLFILL_WORDS} must be more, by a multiple of 3")
    code = rec[LD.UNIT_HDR:LD.UNIT_HDR + n] + [0] * grow
    hdr = list(rec[:LD.UNIT_HDR])
    hdr[3], hdr[5] = POOLFILL_WORDS, LD.sum_words(code)
    big = hdr + code + rec[LD.UNIT_HDR + n:]
    by_name = {d.name: d for d in LDS.GENIES}
    return packed(L.Lamp(id="poolfill", name="POOLFILL", base_key=L.base_key(),
                         entries=L.genie_entries(big, LDS.entry(by_name["FILT"]))), keyed=True)   # (test only: keyed)


def lib_adler(b: bytes, s: int = 1) -> int:
    """the library's frames check (lib.c's adler, as dn2samples.lib_adler)"""
    a_, b_ = s & 0xFFFF, s >> 16
    for x in b:
        a_ = (a_ + x) % 65521
        b_ = (b_ + a_) % 65521
    return b_ << 16 | a_


def install(link, path: pathlib.Path, chunk: int) -> None:
    data = path.read_bytes()
    if not 64 <= len(data) <= L.BIG_MAX or data[:4] != b"WLMP":   # (2.2: a big lamp too)
        raise SystemExit(f"{path}: not a lamp file (or over {L.BIG_MAX} bytes)")
    name = path.stem.upper()[:35].encode("ascii", "replace")
    b = link.call(L_BEGIN, struct.pack("<IBBI", len(data), L.FMT, 0, 0) + name)
    idx = struct.unpack_from("<I", b)[0]
    t0 = time.time()
    for o in range(0, len(data), chunk):
        link.call(L_WRITE, struct.pack("<I", o) + data[o:o + chunk])
    link.call(L_END, struct.pack("<I", lib_adler(data)), timeout=10.0)
    print(f"  {path.name}: entry {idx}, {len(data):,} B in {time.time() - t0:.1f} s (used at the next power-on)")


def status(link) -> None:
    p = link.call(L_STATUS, bytes([0]))
    key, abi, n, units, lib = struct.unpack_from("<IIBBI", p)
    now = p[15] if len(p) > 15 else n
    if len(p) >= 20 and p[14] >= 2:
        v = struct.unpack_from("<I", p, 16)[0]
        print(f"lamp ABI {v >> 16}.{v & 0xFFFF}")
    print(f"base key {key:#010x}; at power-on: {n} lamp(s), {units} DSP unit(s) in, a {lib:,} B library sent; "
          f"{now} lamp entr{'y' if now == 1 else 'ies'} in the library now")
    for i in range(n):
        r = link.call(L_STATUS, bytes([1, i]))
        k, state, genies, gin = struct.unpack_from("<HBBB", r)
        order, mask = struct.unpack_from("<I", r, 12)[0], struct.unpack_from("<I", r, 44)[0]
        name = r[24:36].split(b"\0")[0].decode("ascii", "replace")
        lkey = struct.unpack_from("<I", r, 36)[0]
        need = struct.unpack_from("<I", r, 48)[0] if len(r) >= 52 else 0
        extra = f", built for {lkey:#010x}" if state == L.LS_BASE else ""
        extra += f", lamp ABI {need >> 16}.{need & 0xFFFF}" if need else ""
        extra += f", refused entries mask {mask:#x}" if mask else ""
        ver = L.version_text(r, 6)
        if state in L.QUIET_STATES:             # (2.1) another Wishes version's lamp: skipped, no error
            print(f"  entry {k:4d}  {name:12s} {ver:8s} order {order:3d}  {L.STATE_TEXT[state]}{extra}: not loaded here")
            continue
        print(f"  entry {k:4d}  {name:12s} {ver:8s} order {order:3d}  {L.STATE_TEXT.get(state, state)}: {gin} of {genies} genies in{extra}")
        for g in lamp_genies(link, i):
            why = f" ({L.WHY_TEXT.get(g['why'], g['why'])})" if g["why"] else ""
            state_text = {L.GS_IN: "in", L.GS_OUT: "REFUSED", L.GS_NODESC: "in, description refused"}.get(g["state"], g["state"])
            print(f"      genie entry {g['entry']:2d}  {L.KIND_TEXT.get(g['kind'], g['kind']):7s} type {g['type']:3d}  "
                  f"{g['name']:12s} {state_text}{why}; pool: {L.POOL_TEXT.get(g['pool'], g['pool'])}")
    for w in wide_machines(link):
        print(f"  type {w['type']:3d}: wide machine {w['name']:8s} lamp owner {w['owner']:#06x}, machine {w['machine']}")


def wide_machines(link) -> list[dict]:
    """LAMPS STATUS op 4 (2026-12-18): the wide machines in since power-on, each its type byte, owner, machine and name;
    [] from a build without op 4"""
    out, first = [], 0
    while True:
        try:
            total, _f, recs = L.parse_wide_reply(link.call(L_STATUS, bytes([4, first])))
        except (ValueError, RuntimeError, SystemExit):
            return out
        out += recs
        first += len(recs)
        if not recs or first >= total:
            return out


def lamp_genies(link, i: int) -> list[dict]:
    """LAMPS STATUS op 3 (plugins.md 3.4): lamp I's genies, eight a reply; [] from a build without op 3"""
    out, first = [], 0
    while True:
        try:
            p = link.call(L_STATUS, bytes([3, i, first]))
            total, _f, recs = L.parse_genies_reply(p)
        except (ValueError, RuntimeError, SystemExit):
            return out
        out += recs
        first += len(recs)
        if not recs or first >= total:
            return out


class MidoPort:
    """the port dn2samples.Link talks through (winmidi.Port's send / receive / close), over mido on macOS and Linux:
    the sample link's own client and its own requests, as tools/dn2samples.py sends them on Windows (dn2tools'
    unit, with its guard on the commands that change the unit's storage, is never used for these)"""

    def __init__(self) -> None:
        import queue
        sys.path.insert(0, str(HERE.parent / "scripts"))
        from flash_cli import PORT_MATCH, need_mido   # (mido + python-rtmidi, the Mac's DN2 tools' own)
        mido = need_mido()
        ins = [n for n in mido.get_input_names() if PORT_MATCH.search(n)]
        outs = [n for n in mido.get_output_names() if PORT_MATCH.search(n)]
        if len(ins) != 1 or len(outs) != 1:
            raise SystemExit(f"found {len(ins)} Digitone II input(s), {len(outs)} output(s): connect exactly one, "
                             "close Transfer/Overbridge. Nothing sent.")
        self.mido, self.inbox = mido, queue.Queue()
        self.out = mido.open_output(outs[0])
        self.inp = mido.open_input(ins[0], callback=lambda m: m.type == "sysex"
                                   and self.inbox.put(bytes([0xF0, *m.data, 0xF7])))

    def send(self, data: bytes) -> None:
        self.out.send(self.mido.Message("sysex", data=bytes(data)[1:-1]))

    def receive(self, seconds: float = 1.0, until=None) -> list[bytes]:
        import queue
        msgs, end = [], time.monotonic() + seconds
        while time.monotonic() < end and not (until and until(msgs)):
            try:
                msgs.append(self.inbox.get(timeout=max(0.005, min(0.05, end - time.monotonic()))))
            except queue.Empty:
                pass
        return msgs

    def close(self) -> None:
        self.inp.close()
        self.out.close()


def open_link(want: str):
    """-> (dn2samples.Link, closer)"""
    from dn2samples import Link
    if sys.platform == "win32":
        import winmidi
        port = winmidi.Port(want)
    else:
        port = MidoPort()
    return Link(port), port.close


def run_command(link, command: str, args: list[str], chunk: int = 512) -> None:
    """one command over LINK (dn2samples.Link: the DN2's, or the emulator's in scripts/emu_lamps.py)"""
    if command == "install":
        link.call(L_INFO)                       # the library read (made on the first send)
        for f in args:
            install(link, pathlib.Path(f), chunk)
    elif command == "status":
        status(link)
    elif command == "order":
        if len(args) != 2:
            raise SystemExit("order ENTRY N")
        link.call(L_ORDER, struct.pack("<HI", int(args[0]), int(args[1])))
        print(f"  entry {args[0]}: order {args[1]} (at the next power-on)")
    else:
        for x in args:
            link.call(L_DELETE, struct.pack("<H", int(x)))
            print(f"  entry {x} deleted")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("pack-md", "pack-trxsd", "pack-rect", "pack-wishes", "pack-dn2mk2", "pack-dt2", "pack-ins", "pack-fx", "pack-rift", "pack-rift2",
                                        *(f"pack-{i}" for i in SPLIT_IDS), "pack-digikit", "pack-terrain", "pack-voyce", "pack-waverider", "pack-thru", "pack-widetest", "pack-poolfill", "install", "status",
                                        "order", "delete"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("-o", "--out", default="trxsd.lamp")
    ap.add_argument("--port", default="Digitone II")
    ap.add_argument("--chunk", type=int, default=512)
    ap.add_argument("--test-label", action="store_true", help="pack-rect: knob B labelled DRV2")
    ap.add_argument("--genies", default="", help="pack-wishes / pack-ins: these genies alone (e.g. PLAITS,DRUM / RECT,FLNG)")
    a = ap.parse_args(argv)
    if a.command.startswith("pack-"):
        packers = {"pack-trxsd": pack_trxsd, "pack-rect": lambda: pack_rect(a.test_label),
                   "pack-wishes": lambda: pack_wishes(tuple(a.genies.split(",")) if a.genies else ()),
                   "pack-dn2mk2": lambda: pack_wishes(tuple(a.genies.split(",")) if a.genies else (), "dn2mk2"),
                   "pack-dt2": pack_dt2,
                   "pack-ins": lambda: pack_genies(tuple(a.genies.split(",")), INS_NAME) if a.genies else pack_ins(),
                   **{f"pack-{i}": (lambda i=i: pack_split(i)) for i in SPLIT_IDS},
                   "pack-fx": pack_fx, "pack-rift": pack_rift, "pack-rift2": lambda: pack_rift("rift2"), "pack-digikit": pack_digikit, "pack-terrain": pack_terrain, "pack-voyce": pack_voyce, "pack-waverider": pack_waverider, "pack-thru": pack_thru, "pack-widetest": pack_widetest, "pack-md": pack_md, "pack-poolfill": pack_poolfill}
        data = packers[a.command]()
        pathlib.Path(a.out).write_bytes(data)
        lid = PACK_IDS.get(a.command)
        if lid:                                                 # what it adds and its notice, beside it (the index's notes)
            genies = tuple(a.genies.split(",")) if a.genies and a.command in ("pack-wishes", "pack-dn2mk2", "pack-ins") else ()
            info = {"id": lid, "name": lamp_name(lid), "adds": lamp_adds(lid, genies), "short16": lamp_short16(lid, genies),
                    "star16": lamp_star16(data), **lamp_info(lid)}
            pathlib.Path(a.out + ".info.json").write_text(json.dumps(info, indent=1))
        print(f"{a.out}: {len(data):,} B, {what_lamp(data)}")
        return 0
    if not 16 <= a.chunk <= 512:
        raise SystemExit("--chunk: 16..512 bytes")
    link, close = open_link(a.port)
    try:
        run_command(link, a.command, a.args, a.chunk)
    finally:
        close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
