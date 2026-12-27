"""The SHARC runner's `rift` step (2.0, the rift lamps; docs/design/dsp-load/rift-lamp.md): RIFT's genies through the
RIFT walk, on this tree's DSP image, every output word against the genie's own run mode (which the host tests hold
bit for bit to DN2-Rift's run_voice and live.Voice: test/test_rift_<engine>_genie.py).

The image: the insert genies as the loader leaves them LIVE (loader.preloaded), then the RIFT units a case plays (of
loader.RIFT_UNITS; not all have room in L2 at once) as they would be LIVE: their code assembled at a free place of the L2
pool, area 0, the state, there too (FAR: in DDR, where the planner puts it when L2 is full); area 1, the hot scratch, ONE
for all (genie HOT_KEY at the L1 pool's 0x31A940: the planner's first grant); area 2, the tables, in DDR, as a loaded genie
reads them (its record in the store: plugins.md 10.9; until 2026-12-19 they stood in L2 here); area 3, lines, in the DDR
pool; and the walk's table entry for its type patched into a JUMP to its entry. (A lamp's unit is linked at its areas'
windows and relocated by the loader; that path is the loader's own steps'. Here the code is assembled where it runs.)

Checks, every block of every case:
  1. at a genie's entry, its model (dnfw.rift.genie.run) runs on the DSP's memory there; back in the walk, the slot's
     buffer is the model's, every word, bit for bit;
  2. the slot is heard (a peak over 0.001 in the cases that sound), and no run halts;
  3. a slot of a RIFT type with no genie (45) is silent (exactly 0), and a MIDI track never enters a genie;
  4. (2026-12-18, wide machine types) CONTOUR's unit on the runtime slots 64 and 95 (their entries of the walk's table),
     the model's every word; a slot no lamp's machine has (70) silent;
  5. the engines one after the other in one frame, on the one hot scratch;
  6. (the quiet rest, dnfw.rift.genie GenieCG.quiet_rest) a released note's tail: at the genie's entry the slot's buffer
     still holds the block the track's chain left there (it reaches its level by the block HEARD says and is heard in every
     one after), so the rest counts the track's silence and never a cleared buffer; the voice goes on. A voice put to rest
     too early on purpose must fail this check (CUT);
  7. (2026-12-18) the frame guard with the machines at their heaviest, the clock fed as the stress step feeds it (cycles =
     instructions + 0.9 x (4 x L2 + 10 x DDR accesses), sharc_waverider_m5 step_stress): 4 STRATA notes all play; of 16
     struck in one block some are left out, at once and for the whole note, no voice flickers, and our voices are done by
     0.8 of the frame; no strike costs more than its ask was made for (dnfw.rift.asks); each machine's
     measured cost a block is printed. The machines with a deadline of their own (SILT, JUNCTION, FASCIA) read the same clock;
     a strike that meets it would fade: the voices that play never do.

    called by scripts/sharc_waverider_m5.py --steps rift   (RIFT_ONLY=NAME runs the cases whose name starts so)
"""
from __future__ import annotations

import contextlib
import copy
import functools
import gc
import json
import os
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
WIDE_TYPES, WIDE_NONE = (64, 95), 70       # (4.) the first and the last runtime slot; one with no machine
WIDE_UNIT = "CONTOUR"                      # (4.) the unit the runtime slots play
SILENT_TRACK = 2                           # (3., 4.) the track of the type with no genie
L1_PLACES = {0x5249: 0x31A940}             # genie HOT_KEY: the L1 pool's first run (lou.L1_POOL; the planner's first grant)
NOTE_ON = (34, 38)                         # the masks a note raises: its trig, the filter envelope's (frame.TRIG_MASKS raises the
#                                            two note-offs beside them, 36 and 40: SILT then ends its note in the same block)
NOTE_OFF = 36                              # the frame's note-off mask, bit t (dnfw.rift.genie OFF_WORD)
BUFFERS = 0x254A60                         # the voices' buffer pointers (fascia.program BUFFERS)
# our engines' units taken out of the image (loader.unloaded), as the planner does: the runner's image holds every genie live
# at once, past the 32 slots of the DN2, whose pool holds only what the tracks use (lou.c: every held unit no one wants is
# unloaded first). No case here plays an engine of the lamps (syngenie.UNITS) or MACHINEDRUM (mdgenie.UNITS): all of them
# leave (the 2.0 memmap review, 2026-12-23: with MD-R, PLAITS and DRUM alone gone, PARA's 32 KB stayed in block D and
# LIGATURE + SILT had no room, SILT's and LIGATURE's state beside MACHINEDRUM went to DDR). The insert genies stay
MAKE_ROOM = ("MD-R", "MD-E", "PLAITS", "DRUM", "ANALOG2", "TB303", "SOPHIE", "DRONE", "JUNO-SYN", "FM+PAR", "FM+STAT", "FM+DYN",
             "DT2")                        # (2.1) and the sample engines (the dt2 lamp, dnfw.sampler.dt2lamp): no case plays a sample
FAR = "its state in DDR"                   # (7.) the guard cases so named: place_unit's FAR
NOTHING = "expecting nothing"              # (7.) FASCIA's own admission switched off (fascia_room.py: every part 0): its deadline alone
DT2_IN = "the dt2 lamp in"                 # (7., 2.1) the sample engines' unit left in the image beside it: its code where the
#                                            runner's preloaded image puts it (largest first, in block B), not where the DN2 does (block D,
#                                            test_dt2_beside_fascia.py), so its state may go to DDR there; the frame must hold either way
BESIDE = ("FASCIA", "STRATA", "JUNCTION", "SILT", "LIGATURE", "ORGAN")   # the heaviest, by their strikes
# (the User, 2026-12-23: "record it") a guard case whose strike costs more than its ask was made for, a known issue of 2.0: the
# case's name -> the most its strike may cost (measured, the emulator's cycles: one more fails). Only the ask check; every
# other check of the case still blocks. LIGATURE beside MACHINEDRUM: its state (52,224 B) has no room in L2 and goes to the
# DDR pool (F_FALLBACK), where its strike costs 64,538 against the 53,000 of its ask (dnfw.rift.asks); fixed in 2.0.1, on the
# branch claude/ligature-ask (the ask made for its state in DDR)
KNOWN_OVER = {"guard: 4 ligature beside 8 P-I and 4 VO-6, DENS, a new note each block": 64_538}
TURN = ("FASCIA", "JUNCTION", "LIGATURE", "ORGAN", "SILT", "STRATA")     # whose everything costs far more than their defaults
TURNED = 6
MAKE_ROOM_BESIDE = tuple(n for n in MAKE_ROOM if n not in ("MD-E", "MD-R", "DT2"))   # (sharc_scratch_step's kits: MACHINEDRUM and the
#                                            sample voices play too)


def room(keep: tuple[str, ...] = ()) -> tuple[str, ...]:
    """(2.1, 2026-12-26) every unit of the runner's preloaded image (loader.preload_units: the insert genies, the lamps' engines,
    MACHINEDRUM, the sample engines) but KEEP, the ones a case plays: all of them leave, as the DN2's pool holds only what the
    tracks use. Before, the insert genies stayed where the preloaded image put them, every unit at once, largest first: with the
    2.1 pool's larger block A, PLAITS took it and FILTER2 went to the middle of block B, and FASCIA's state, which had fitted
    beside its code there with 768 B to spare, went to DDR"""
    from dnfw.waverider import loader as LD
    return tuple(LD.all_units()[k] for k in LD.preload_units() if LD.all_units()[k] not in keep)


def room_of(name: str) -> tuple[str, ...]:
    """the units guard case NAME takes out: all but what it plays (beside: MACHINEDRUM; the dt2 lamp in: DT2)"""
    return room(("MD-E", "MD-R") if "beside" in name else ("DT2",) if DT2_IN in name else ())


def check_room() -> None:
    """MAKE_ROOM is every engine of the lamps (the sample engines' unit too, 2.1) and MACHINEDRUM's two parts, as this build has
    them"""
    from dnfw.waverider import loader as LD
    from dnfw.waverider import mdgenie as MG
    from dnfw.waverider import syngenie as SG
    want = {*SG.UNITS, *MG.UNITS, *LD.DT2_UNITS}
    if {n for n in MAKE_ROOM if n in LD.all_units()} != want:
        raise SystemExit(f"rift step: MAKE_ROOM {sorted(MAKE_ROOM)} is not the lamps' engines and MACHINEDRUM {sorted(want)}")


def _free_l2(need: int, used: list[tuple[int, int]], room: tuple[str, ...], big_last: bool = False) -> int:
    """the planner's place (lou.fit, on 0x100) of NEED bytes in the L2 pool's blocks outside USED and the preloaded genies but
    ROOM: their code and their areas, as the device's planner takes them (loader.preload_places; the 2.0 memmap review,
    2026-12-23: with the code alone a RIFT unit's state landed on PARA's shadow pool and FDN8's diffusers). BIG_LAST: an
    area of lou.AREA_BIG or more, placed from the last block back (lou.place_areas)"""
    from dnfw.waverider import loader as LD
    from dnfw.waverider import lou
    places = LD.preload_places()
    kept = [k for k in places if LD.all_units()[k] not in room]
    taken = sorted([(places[k], places[k] + 4 * LD.unit_record(k)[3]) for k in kept]
                   + [(p, p + a.total()) for k in kept for p, a in zip(LD.preload_areas()[k], LD.unit_areas(k)[0])] + used)
    blocks = lou.blocks()
    at = lou.fit(taken, need, list(reversed(blocks)) if big_last and need >= lou.AREA_BIG else blocks, lou.PLACE_ALIGN)
    if at is None:
        raise SystemExit(f"rift step: no {need} B free in the L2 pool")
    return at


def _tab_fit(need: int, used: list[tuple[int, int]]) -> int:
    """(lou_tab.h) NEED bytes of the tables' room (lou.TAB), lent when a genie fits nowhere else: the last of all places"""
    from dnfw.waverider import lou
    at = lou.fit(sorted(used), need, [lou.TAB], lou.PLACE_ALIGN)
    if at is None:
        raise SystemExit(f"rift step: no {need} B free in the L2 pool, nor in the tables' room")
    return at


def _l2_or_none(need: int, used: list[tuple[int, int]], room: tuple[str, ...]) -> int | None:
    """an F_FALLBACK L2 area's place, or None when the L2 pool has no room for it: the DDR pool then (lou.place_areas)"""
    try:
        return _free_l2(need, used, room, big_last=True)
    except SystemExit:
        return None


def memmap_objects(infos: dict, room: tuple[str, ...]) -> None:
    """(the 2.0 memmap review, 2026-12-23) when this run records memory (scripts/sharc_memmap.py, every gate part): its
    object table as the image about to run holds it. The units ROOM took out are no longer objects, and each RIFT unit
    placed here (INFOS, place_unit's) is one of its own, r_<NAME>, over its code; INFOS {} and ROOM () give back the table
    as the recorder built it. Without it the RIFT units' accesses were filed as u_mdr, u_plaits, u_drum or stock."""
    import sys
    from dnfw.waverider import loader as LD
    mods = {id(m): m for m in list(sys.modules.values())
            if str(getattr(m, "__file__", "") or "").endswith("sharc_memmap.py") and hasattr(m, "OURS")}
    gone = {LD.span_name(LD.all_units()[LD.unit_index(n)]) for n in room if n in LD.all_units()}
    for m in mods.values():
        base = m.__dict__.setdefault("RIFT_BASE_OURS", list(m.OURS))
        placed = [(0xB80000 + (i["place"] - 0x20000000) // 2, 0xB80000 + (i["place"] + i["code_bytes"] - 0x20000000) // 2,
                   f"r_{n}") for n, i in infos.items()]
        m.OURS[:] = sorted([o for o in base if o[2] not in gone] + placed)
        m._owner_cache.clear()


def _assemble(text: str, sw: int):
    import sharc_resolve_jumps as R
    from dnfw.image import sharc_object
    with tempfile.TemporaryDirectory() as tmp:
        out, be, offs = R.resolve(text, sw, pathlib.Path(tmp))
    return R.labels(out), offs, sharc_object.load_bytes(be), _clock_sites(out, offs)


def _clock_sites(out: str, offs: list[int]) -> list[int]:
    """the byte offsets of the instructions after each `R8 = EMUCLK;` (a machine's own deadline)"""
    src = [c for c in (ln.split("//", 1)[0].strip() for ln in out.splitlines())
           if c and not c.startswith(".") and not c.endswith(":")]
    assert len(src) == len(offs), (len(src), len(offs))
    return [offs[k + 1] for k, c in enumerate(src) if c == "R8 = EMUCLK;"]


def _grant_ddr(need: int, ddr: list[int]) -> int:
    """NEED bytes of the planner's DDR pool (lou.DDR_POOL), after DDR's grants so far; not zeroed, as the planner's NOZERO"""
    from dnfw.waverider import lou
    lo, hi = lou.DDR_POOL[0]
    at = lo + sum(ddr)
    ddr.append(-(-need // 0x1000) * 0x1000)
    assert lo + sum(ddr) <= hi, "the DDR pool is full"
    return at


def _nothing():
    """FASCIA's unit made inside this expects every block to cost 0 (its area's words and its constants)"""
    from dnfw.rift import fascia_room as FR
    from unittest import mock
    return mock.patch.multiple(FR, BASE={at: 0 for at in FR.AT}, ON={c: (0, 0) for c in FR.ON},
                               COSTS={c: {at: (0,) * len(v) for at, v in by.items()} for c, by in FR.COSTS.items()})


def place_unit(name: str, used: list[tuple[int, int]], ddr: list[int], room: tuple[str, ...], far: bool = False,
               nothing: bool = False) -> tuple[bytes, dict]:
    """unit NAME assembled where it will run -> (its boot blocks, its info); its L2 bytes join USED, its DDR ones DDR.
    FAR: its state in DDR, where the planner puts it when L2 is full (F_FALLBACK), zeroed as the loader does"""
    from dnfw.image import bootstream as BS
    from dnfw.rift import genie as GN
    from dnfw.waverider import dsp
    with _nothing() if nothing else contextlib.nullcontext():   # (its table of costs too: area 2 is the probe's)
        probe = GN.unit(name)                 # its size, assembled once at the link windows
    size = len(_assemble(probe.text, dsp.RIFT_SW)[2])
    state, tables = probe.areas[0].total(), probe.areas[2].data
    lines = [a.total() for a in probe.areas[3:]]   # (area 3: lines in DDR)

    def grant(need: int) -> int:               # each on its own, as the loader grants them
        try:
            at = _free_l2(need, used, room)
        except SystemExit:                     # (lou.c place_all: no room in the blocks, the tables' room lent to it)
            at = _tab_fit(need, used)
            print(f"    rift: {name}'s code ({need} B) has no room in the pool's blocks: in the tables' room (lent)", flush=True)
        used.append((at, at + need))
        return at

    def grant_state() -> int | None:           # area 0 is F_FALLBACK: the DDR pool when L2 has no room (lou.place_areas)
        at = _l2_or_none(state, used, room)
        if at is not None:
            used.append((at, at + state))
        return at
    place = grant(size + 64)                       # the code first, then its areas after it, as lou.plan places a genie
    at_state = None if far else grant_state()
    fell = not far and at_state is None            # (2026-12-23: L2 full, area 0 in DDR as the planner puts it, zeroed)
    if fell:
        print(f"    rift: {name}'s state ({state} B) has no room in L2: in the DDR pool (F_FALLBACK)", flush=True)
    places = {0: _grant_ddr(state, ddr) if far or fell else at_state, 1: L1_PLACES[probe.areas[1].key], 2: _grant_ddr(len(tables), ddr),
              **{3 + j: _grant_ddr(n, ddr) for j, n in enumerate(lines)}}
    with _nothing() if nothing else contextlib.nullcontext():
        unit = GN.unit(name, places)
    sw = 0xB80000 + (place - 0x20000000) // 2
    labs, offs, code, clocks = _assemble(unit.text, sw)
    assert len(code) <= size + 64, f"{name}'s code: {len(code)} B where it runs, {size} B at its link windows"
    info = {"place": place, "code_bytes": len(code), "areas": places, "type": unit.type,
            "entry_sw": sw + offs[labs[unit.entry]] // 2, "clocks": [sw + o // 2 for o in clocks],
            "data_refs": len(GN.text_refs(unit.text, unit.areas))}
    info["state_in_ddr"] = far or fell
    info["lent"] = _in_tab(place)
    return BS.block(place, code) + BS.block(places[2], tables) + (BS.block(places[0], bytes(state)) if far or fell else b""), info


def _in_tab(at: int) -> bool:
    from dnfw.waverider import lou
    return lou.TAB[0] <= at < lou.TAB[1]


def lend_state(state, tables: dict[int, int]) -> None:
    """(ldtables, lend) what the DSP holds once the room is lent, on a runner's STATE: the copy in DDR of TABLES (the L2
    words of lou.TAB_LINES, as the image without the lamp holds them after init; made at power-on, boot_program), the nine
    words of stock's lookup with the copy's high halfword (written as the loader writes them: DM writes over the code, as
    sharc_tabroom.py's case runs them), every kept row address moved by delta (kept_lines) and KEPT_SEEN the place now read"""
    import sharc_waverider_voice as m2
    from dnfw.waverider import ldtables as T
    from dnfw.waverider import loader as LD
    from dnfw.waverider import lou
    d = T.delta()
    for at, w in tables.items():
        m2.poke(state, at + d, w)
    for at, mask, value in T.patches():
        word = m2.word(state, at)
        if word is None or word & ~mask & 0xFFFFFFFF != value:
            raise SystemExit(f"rift step: stock's lookup word at {at:#x} is {word}, not the tables' in L2")
        m2.poke(state, at, T.lent(word, mask))
    for base, size, first, groups, step in T.KEPT:
        for at in (base + k * size + first + g * step + 4 * j for k in range(T.KEPT_SLOTS) for g in range(groups)
                   for j in range(T.KEPT_ROWS)):
            w = m2.word(state, at) or 0
            if T.STOCK[0] <= w < T.STOCK[1]:
                m2.poke(state, at, w + d)
    at, mask, value = T.patches()[0]
    m2.poke(state, LD.KEPT_SEEN, T.lent(value, mask) & ~mask & 0xFFFFFFFF)
    assert lou.TAB_LINES[0] + d == lou.TAB_LOOK


def build(stream: bytes, names: tuple[str, ...], room: tuple[str, ...], far: bool = False,
          nothing: bool = False) -> tuple[bytes, dict, int]:
    """STREAM (the image with the insert genies LIVE) with the units NAMES LIVE on their types -> (stream, {name: info},
    the walk's return address)"""
    from dnfw.image import bootstream as BS
    from dnfw.image import sharc_object
    from dnfw.rift import walk as W
    from dnfw.waverider import dsp
    from dnfw.waverider import loader as LD
    extra, infos, used, ddr = b"", {}, [], []
    stream = LD.unloaded(stream, [LD.unit_index(n) for n in room if n in LD.all_units()])
    for name in names:                         # (in the order the planner places them: the first track's first, lou.c place_all)
        try:
            blocks, infos[name] = place_unit(name, used, ddr, room, far, nothing)
        except SystemExit as e:
            raise SystemExit(f"{e} (placing {name} of {names}, the room of {room}; placed {sorted(infos)})") from None
        extra += blocks
    spec = json.loads((LD.SHARC / "rift.json").read_text(encoding="utf-8"))
    rbe = bytearray.fromhex(spec["object_parcels_be"])
    rl = LD._label_sw("rift", dsp.RIFT_SW)
    entries = {i["type"]: i["entry_sw"] for i in infos.values()}
    entries.update({ty: infos[WIDE_UNIT]["entry_sw"] for ty in WIDE_TYPES if WIDE_UNIT in infos})
    for ty, entry in entries.items():         # the walk's table entry for the type: JUMP entry
        off = 2 * (rl[W.gtab_label(ty)] - dsp.RIFT_SW)
        assert rbe[off:off + 2] == b"\x06\x3e", rbe[off:off + 6].hex()
        rbe[off:off + 6] = LD.jump_word(entry)
    extra += BS.block(dsp.RIFT_L2_LOAD, sharc_object.load_bytes(bytes(rbe)))
    rets = sorted(v for k, v in rl.items() if "_rret_" in k)
    assert len(rets) == 1, rets
    return BS.insert_before_final(stream, extra), infos, rets[0]


def _frame(sound, slots: dict, trig=(), mtypes: dict | None = None, on: dict | None = None, off=(), route: bool = False) -> bytes:
    """SLOTS = {track: (engine, its knobs, note)} (ON = {track: the type it plays as}, the engine's own otherwise);
    MTYPES = {track: type} for other tracks (MIDI elsewhere); OFF: the tracks with a note-off; ROUTE: every slot plays the
    track of its number (the frame's slot map, which an FX machine reads; all 0 otherwise)"""
    from dnfw.rift import bench as RB
    from dnfw.rift import genie as GN
    from dnfw.rift.fascia import machines as FM
    from dnfw.waverider import frame as FR
    f = FR.init_frame(sound, 4)
    for t in range(16) if route else ():
        f.put(0xA5A + 2 * t, t)
    for t, (name, knobs, note) in slots.items():
        f.header(FR.MACHINE, t, (on or {}).get(t, GN.ENGINES[name].program.TYPE))
        for w, ride in zip(RB.words(name, knobs), RB.rides(name)):
            f.put(168 + 2 * FM.SLOTS[ride][1] + 146 * t, w)
        f.header(FR.NOTE, t, RB.note_word(note))
        f.put(52 + 2 * t, 127 << 8)
    for t, ty in (mtypes or {}).items():
        f.header(FR.MACHINE, t, ty)
    for t in trig:
        f.trigger(t, NOTE_ON)
    if off:
        f.put(NOTE_OFF, sum(1 << t for t in off))
    return f.to_bytes()


def _moving(dk: list[int], b: int) -> list[int]:
    return [(dk[j] + 7 * b * (j + 1)) % 128 for j in range(len(dk))]


def cases(sound) -> list[tuple]:
    """(name, blocks, the block's frame, the tracks on a genie {track: engine}, does it have to sound)"""
    from dnfw.rift import bench as RB

    def fr(slots, trig=(), **kw):
        return _frame(sound, slots, trig, **kw)
    C, S, OR, T = "CONTOUR", "SPALL", "ORGAN", "STRATA"
    dc, ds, do, dt = (RB.panel(e) for e in (C, S, OR, T))
    CN, CH = "CONTACT", "CHORUS"
    LI, SI, J = "LIGATURE", "SILT", "JUNCTION"
    F = "FASCIA"
    dl, di, dj, df = (RB.panel(e) for e in (LI, SI, J, F))

    def src(name, track, **kw):                # an FX machine's panel: its source track TRACK's block
        return RB.panel(name, SRC=RB.src_knob(3 + track), **kw)
    ridge = RB.panel(C, SURF=70, RATIO=90, SIZX=120, CNTX=20)
    rings = RB.panel(S, TYPE=70, DENS=100, SIZE=70, CLMP=60, GAP=30)
    return [
        ("contour defaults: a note, a retrigger", 16, lambda b: fr({0: (C, dc, 55.0)}, (0,) if b in (1, 10) else ()),
         {0: C}, True),
        ("contour surfaces morphed and folded, track 13", 10,
         lambda b: fr({13: (C, RB.panel(C, SURF=16 * (b % 8) + 3, MORPH=70, FOLD=40, GRIT=20, FM=50, FDBK=40, WARP=60,
                                        DRFT=90, ROT=33), 50.0)}, (13,) if b == 1 else ()), {13: C}, True),
        ("contour every knob moving", 14, lambda b: fr({0: (C, _moving(dc, b), 48.0)}, (0,) if b in (1, 8) else ()),
         {0: C}, False),
        ("contour two at once, and type 45 (no genie) silent", 10,
         lambda b: fr({0: (C, dc, 45.0), 1: (C, ridge, 64.0)}, (0, 1) if b == 1 else (), mtypes={SILENT_TRACK: 45}),
         {0: C, 1: C}, True),
        ("contour wide: runtime slots 64 and 95 beside 41, and 70 (no machine) silent", 10,
         lambda b: fr({0: (C, dc, 45.0), 1: (C, ridge, 64.0), 13: (C, dc, 50.0)}, (0, 1, 13) if b == 1 else (),
                      mtypes={SILENT_TRACK: WIDE_NONE}, on={0: 64, 13: 95}), {0: C, 1: C, 13: C}, True),
        ("spall defaults: a note, a retrigger", 16, lambda b: fr({0: (S, ds, 55.0)}, (0,) if b in (1, 10) else ()),
         {0: S}, True),
        ("spall each particle and algorithm, clumps, track 13", 13,
         lambda b: fr({13: (S, RB.panel(S, TYPE=32 * (b % 4) + 5, ALG=43 * (b // 4 % 3) + 5, DENS=120, SIZE=70, CLMP=60,
                                        GAP=10, MEM=40), 52.0)}, (13,) if b == 1 else ()), {13: S}, True),
        ("spall every knob moving", 14, lambda b: fr({0: (S, _moving(ds, b), 48.0)}, (0,) if b in (1, 8) else ()),
         {0: S}, False),
        ("released: contour's and spall's tails, read as the chain left them", 12,
         lambda b: fr({0: (C, dc, 45.0), 3: (S, rings, 50.0)}, (0, 3) if b == 1 else (), off=(0, 3) if b == 4 else ()),
         {0: C, 3: S}, True),
        (f"released: {CUT}, contour's tail (the check must find it)", 12,
         lambda b: fr({0: (C, dc, 45.0), 3: (S, rings, 50.0)}, (0, 3) if b == 1 else (), off=(0, 3) if b == 4 else ()),
         {0: C, 3: S}, True),
        ("both: contour and spall in one frame on one hot scratch, and type 45 silent", 10,
         lambda b: fr({0: (S, rings, 45.0), 1: (C, dc, 64.0), 3: (S, ds, 50.0), 13: (C, ridge, 57.0)},
                      (0, 1, 3, 13) if b == 1 else (), mtypes={SILENT_TRACK: 45}), {0: S, 1: C, 3: S, 13: C}, True),
        ("organ defaults: a note, a retrigger (the old voice's fade)", 14,
         lambda b: fr({0: (OR, do, 55.0)}, (0,) if b in (1, 8) else ()), {0: OR}, True),
        ("organ each stop, every rank, pages 3 and 4, track 13", 12,
         lambda b: fr({13: (OR, loud(OR, STOP=26 * (b % 5) + 10), 50.0)}, (13,) if b == 1 else ()), {13: OR}, True),
        ("organ every knob moving", 14, lambda b: fr({0: (OR, _moving(do, b), 48.0)}, (0,) if b in (1, 8) else ()),
         {0: OR}, False),
        ("strata defaults: a note, a retrigger", 12, lambda b: fr({0: (T, dt, 55.0)}, (0,) if b in (1, 8) else ()),
         {0: T}, True),
        ("strata each material, everything on, track 13", 10,
         lambda b: fr({13: (T, loud(T, SCAN=25 * (b % 6)), 50.0)}, (13,) if b == 1 else ()), {13: T}, True),
        ("strata every knob moving", 12, lambda b: fr({0: (T, _moving(dt, b), 48.0)}, (0,) if b in (1, 8) else ()),
         {0: T}, False),
        ("released: organ's and strata's tails, read as the chain left them", 12,
         lambda b: fr({0: (OR, do, 45.0), 3: (T, dt, 50.0)}, (0, 3) if b == 1 else (), off=(0, 3) if b == 4 else ()),
         {0: OR, 3: T}, True),
        ("all four in one frame on one hot scratch, and type 45 silent", 10,
         lambda b: fr({0: (S, rings, 45.0), 1: (T, dt, 64.0), 3: (OR, do, 50.0), 13: (C, ridge, 57.0)},
                      (0, 1, 3, 13) if b == 1 else (), mtypes={SILENT_TRACK: 45}), {0: S, 1: T, 3: OR, 13: C}, True),
        ("fx: contact and chorus on a contour track, and on each other (a chain), a retrigger", 24,
         lambda b: fr({0: (C, dc, 55.0), 1: (CN, src(CN, 0), 60.0), 3: (CH, src(CH, 0, MIX=90), 60.0),
                       5: (CH, src(CH, 1, TRIG=127, DEL=90, DEP=90, SPD=110), 60.0), 13: (CN, src(CN, 3, GAIN=110), 60.0)},
                      (0, 1, 3, 5, 13) if b == 1 else (3, 5) if b == 9 else (), route=True),
         {0: C, 1: CN, 3: CH, 5: CH, 13: CN}, True),
        ("fx: every knob moving, and two taking each other", 20,
         lambda b: fr({0: (C, dc, 55.0), 1: (CN, [RB.src_knob(3)] + _moving(RB.panel(CN), b)[1:], 60.0),
                       3: (CH, [RB.src_knob(3)] + _moving(RB.panel(CH), b)[1:], 60.0), 5: (CH, src(CH, 6, GAIN=127), 60.0),
                       6: (CN, src(CN, 5, GAIN=127), 60.0)}, (0, 1, 3, 5, 6) if b in (1, 8) else (), route=True),
         {0: C, 1: CN, 3: CH, 5: CH, 6: CN}, True),
        ("ligature defaults: a note, a retrigger, a note-off", 24,
         lambda b: fr({0: (LI, dl, 55.0)}, (0,) if b in (1, 10) else (), off=(0,) if b == 16 else ()), {0: LI}, True),
        ("ligature each factory patch, its settings moving, track 13", 28,
         lambda b: fr({13: (LI, [patch(b // 2 % 13)] + _moving(dl, b)[1:], 50.0)}, (13,) if b in (1, 14) else ()), {13: LI}, True),
        ("silt a fresh voice: its lines cleared, then its first note", 32, lambda b: fr({3: (SI, di, 55.0)}, (3,) if b == 1 else ()),
         {3: SI}, True),
        ("silt ready, each material in the mass, every player", 12,
         lambda b: fr({t: (SI, loud(SI, MAT=32 * m + 16, QUAL=64), 50.0 + t) for m, t in enumerate((0, 3, 9, 13))},
                      (0, 3, 9, 13) if b in (1, 8) else ()), {t: SI for t in (0, 3, 9, 13)}, True),
        ("silt ready, every knob but the material moving", 14,
         lambda b: fr({0: (SI, _moving(di, b)[:24] + [di[24]] + _moving(di, b)[25:], 48.0)}, (0,) if b in (1, 8) else ()),
         {0: SI}, False),
        ("junction every drum, everything on, struck again", 14,
         lambda b: fr({t: (J, loud(J, TYPE=21 * k + 11), 48.0 + t) for k, t in enumerate((0, 1, 3, 7, 9, 13))},
                      (0, 1, 3, 7, 9, 13) if b in (1, 5, 9) else ()), {t: J for t in (0, 1, 3, 7, 9, 13)}, True),
        ("junction every knob moving", 14, lambda b: fr({0: (J, _moving(dj, b), 48.0)}, (0,) if b % 4 == 1 else ()), {0: J}, False),
        ("released, silt ready: ligature's and silt's tails, read as the chain left them", 12,
         lambda b: fr({0: (LI, dl, 45.0), 3: (SI, di, 50.0)}, (0, 3) if b == 1 else (), off=(0, 3) if b == 4 else ()),
         {0: LI, 3: SI}, True),
        (f"released, silt ready: {CUT}, silt's tail (the check must find it)", 16,
         lambda b: fr({0: (SI, di, 50.0), 3: (LI, dl, 45.0)}, (0, 3) if b == 1 else (), off=(0, 3) if b == 4 else ()),
         {0: SI, 3: LI}, True),
        ("one hot scratch, silt ready: contour, silt and junction in one frame, type 45 silent", 10,
         lambda b: fr({0: (C, dc, 45.0), 1: (SI, di, 64.0), 3: (J, dj, 50.0), 13: (C, ridge, 57.0)},
                      (0, 1, 3, 13) if b in (1, 6) else (), mtypes={SILENT_TRACK: 45}), {0: C, 1: SI, 3: J, 13: C}, True),
        ("fascia defaults: a note, a retrigger (a fade, then the strike), a note-off", 24,
         lambda b: fr({0: (F, df, 55.0)}, (0,) if b in (1, 10) else (), off=(0,) if b == 16 else ()), {0: F}, True),
        ("fascia the exciters and bodies, every stage on, track 13", 16,
         lambda b: fr({13: (F, loud(F, TYPA=21 * (b // 2 % 6) + 10, TYPB=21 * (b // 3 % 6) + 10, BODA=12 * (b // 4) + 6,
                                    BODB=12 * (b // 4) + 18), 50.0)}, (13,) if b % 4 == 1 else ()), {13: F}, True),
        ("fascia every knob moving", 14, lambda b: fr({0: (F, _moving(df, b), 48.0)}, (0,) if b in (1, 8) else ()), {0: F}, False),
        ("released: fascia's tail, and silt ready on the same hot scratch", 12,
         lambda b: fr({0: (F, df, 57.0), 3: (SI, di, 50.0)}, (0, 3) if b == 1 else (), off=(0, 3) if b == 4 else ()),
         {0: F, 3: SI}, True),
    ]


def patch(k: int) -> int:
    """the middle knob value of LIGATURE's factory patch K (13 of them)"""
    ks = [x for x in range(128) if (x * 13) >> 7 == k]
    return ks[len(ks) // 2]


# the panels that cost the most (every stage on, every partial, rank and particle alive, nothing held still)
LOUD = {"CONTOUR": dict(SURF=70, MORPH=70, FOLD=60, GRIT=60, FM=90, FDBK=80, WARP=60, DRFT=90, ROT=33),
        "SPALL": dict(TYPE=70, ALG=100, DENS=127, SIZE=127, CLMP=127, GAP=0, MEM=60, RING=110),
        "ORGAN": dict(R16=127, R8=127, R4=127, R223=127, R2=127, R135=127, R1=127, CHIFF=127, AIR=127, WIND=90, TREM=100,
                      CELESTE=90, PERC=110, PDEC=80, MTUN=80, KCLK=100, MCHR=70, MIXT=100, ROTR=100, RSPD=90, BRTH=110,
                      TURB=90, BREK=100, BDEP=80, PRES=90, BLOM=70, EDGE=90, PVEL=80),
        "STRATA": dict(SIZE=64, DENS=127, MASS=127, COHE=100, TURB=100, EROD=60, LEV=127, MRPH=70, BLUR=100, FORM=100,
                       WARP=20, BED=110, RING=90, DETH=100, SPRD=0, BRTH=0, FLOW=80, SETL=110, SEED=33, DRV=110, VELS=100),
        "CONTACT": dict(GAIN=127, LEV=127),
        "CHORUS": dict(GAIN=127, DEL=127, DEP=127, SPD=127, MIX=127, FB=127, LEV=127, LP=64, TRIG=127),
        # (SILT, JUNCTION, LIGATURE: the heaviest of the panels drawn at random on the host model, rift-lamp.md)
        "SILT": dict(PART=47, TENS=89, MASS=64, COHE=64, VISC=127, GRAIN=127, DENS=64, BODY=0, PRESS=64, SPEED=127, POS=64,
                     ROSIN=121, SCRAP=42, SNAP=65, AIR=0, INST=52, SPREAD=64, VOICES=127, DRIFT=127, VIBR=96, GLISS=127,
                     FORM=127, ROUGH=127, MORPH=64, MAT=48, GEST=64, MODE=127, DIST=64, LOOP=0, SHAPE=4, TUNE=127, QUAL=127),
        "FASCIA": dict(TYPA=32, TYPB=64, HARD=37, DUST=0, TZFM=127, BEND=3, MIX=27, DEC=0, BODA=64, BODB=113, TUNE=0,
                       GEOM=127, MATL=64, POS=127, COUP=0, DAMP=0, MORPH=127, FORM=86, SHIFT=35, RING=127, SIDE=69,
                       FOLD=127, LPG=64, CHAR=127, ATK=9, CLIK=127, CTYP=127, XMOD=0, FDBK=25, BUZZ=64, WATR=127, VARY=102)}
# JUNCTION's dearest strike, drum by drum (a search on the host model, 2026-12-19: 120 panels at random, then knob by knob), its knobs in
# the order of its CONTROLS; CYMBAL's is the machine's
DRUM_PANELS = {"KICK": (10, 0, 127, 127, 127, 64, 64, 127, 64, 127, 0, 127, 127, 127, 87, 127, 127, 99, 64, 98, 0, 127, 127, 64, 100, 64, 64, 100, 112, 106, 32, 64),
               "SNARE": (32, 64, 0, 127, 127, 0, 0, 127, 0, 127, 127, 127, 127, 0, 64, 0, 127, 127, 127, 127, 0, 0, 127, 64, 100, 115, 64, 118, 112, 106, 32, 38),
               "HAT": (53, 64, 0, 64, 64, 0, 0, 64, 64, 0, 127, 64, 62, 127, 64, 64, 0, 127, 127, 127, 127, 64, 127, 27, 9, 89, 64, 118, 112, 106, 32, 38),
               "CLAP": (74, 0, 64, 127, 127, 127, 0, 70, 127, 127, 127, 127, 127, 64, 0, 64, 0, 64, 52, 127, 127, 0, 0, 0, 9, 38, 64, 100, 112, 106, 32, 38),
               "CYMBAL": (96, 127, 0, 127, 0, 127, 64, 127, 127, 0, 127, 64, 127, 127, 64, 127, 127, 127, 127, 7, 64, 0, 0, 64, 100, 115, 64, 118, 112, 106, 32, 115),
               "TOM": (117, 0, 127, 0, 127, 9, 127, 127, 127, 127, 127, 46, 127, 0, 64, 127, 0, 0, 64, 127, 127, 64, 127, 64, 100, 64, 64, 118, 112, 106, 32, 64)}
# FASCIA asks for its own room, by its panel (dnfw.rift.fascia_room): the walk keeps no cost of it, so its blocks are measured here,
# from its genie's entry to its return, and held to what it expects of a strike
ASKS = ("FASCIA",)
OVER = 1.2
# LIGATURE's DRONE: every setting as drawn
_DRONE = (45, 118, 103, 0, 64, 127, 29, 64, 64, 127, 120, 0, 0, 127, 0, 0, 127, 0, 21, 64, 79, 59, 0, 0, 93, 106, 64, 77, 0, 127, 64, 127)


def loud(name: str, **kw) -> list[int]:
    from dnfw.rift import bench as RB
    from dnfw.rift import genie as GN
    whole = {"LIGATURE": _DRONE, "JUNCTION": DRUM_PANELS["CYMBAL"]}.get(name, ())
    drone = dict(zip(GN.ENGINES[name].machines.CONTROLS, whole))
    return RB.panel(name, **{**drone, **LOUD.get(name, {}), **kw})


def drum(name: str) -> list[int]:
    from dnfw.rift import genie as GN
    return loud("JUNCTION", **dict(zip(GN.ENGINES["JUNCTION"].machines.CONTROLS, DRUM_PANELS[name])))


def drum_at_default(name: str) -> list[int]:
    from dnfw.rift import bench as RB
    n = len(DRUM_PANELS)
    return RB.panel("JUNCTION", TYPE=(128 * list(DRUM_PANELS).index(name) + 64) // n)


def drum_records(knobs: list[int]) -> dict[str, int]:
    """the frame's record values of a JUNCTION panel, by knob: the walk asks by them (asks.floor_of)"""
    from dnfw.rift import bench as RB
    from dnfw.rift import genie as GN
    return {c: w >> 8 for c, w in zip(GN.ENGINES["JUNCTION"].machines.CONTROLS, RB.words("JUNCTION", knobs))}


# (7.) a fresh project on the DN2, empty: the RIFT walk's start and the guard's LIMIT there. 2026-12-19, test build g: 226,000 to 227,800 and a tail
# of 216,000 to 223,000. 2026-12-25 [M, 2.1.0-rc2 7ba91f19 in slot 22, tools/dn2rift.py frame]: the walk starts at 47,400 to 49,000 (stock's 23,800
# before our splice, then 24,300 to the ask), LIMIT 384,100 to 388,700. The clock and the limit of these cases stand at the worst of those reads
# (LIMIT = FRAME - FRESH_TAIL - FRAME // 8 = 384,034). An ask over what is left is a machine that never plays
FRESH, FRESH_START, FRESH_TAIL = "in a fresh project", 49_000, 199_300


def fresh_cases(sound) -> list[tuple]:
    """(7.) each machine, and each of JUNCTION's drums, alone at its default panel in a fresh project: the first note plays"""
    from dnfw.rift import bench as RB
    from dnfw.rift import genie as GN

    def case(engine: str, knobs: list[int], label: str) -> tuple:
        return (f"guard: {label} alone {FRESH}", 8,
                lambda b: _frame(sound, {0: (engine, knobs, 60.0)}, (0,) if b == STRUCK else (), route=GN.ENGINES[engine].fx), engine, 1, 1)
    return [*(case(e, RB.panel(e), e.lower()) for e in GN.ENGINES if e != "JUNCTION"),
            *(case("JUNCTION", drum_at_default(d), f"junction's {d.lower()}") for d in DRUM_PANELS)]


def guard_cases(sound) -> list[tuple]:
    """(7.) (name, blocks, the block's frame, the engine, how many tracks, how many of them must play on)"""
    def notes(engine: str, n: int, at=(1,), everyday: bool = False, panel: list[int] | None = None,
              brings: bool = False):
        from dnfw.rift import bench as RB
        from dnfw.rift import genie as GN
        fx = GN.ENGINES[engine].fx                # track t reads track t + 1, the last the input: the longest chain

        def knobs(t: int) -> list[int]:
            return loud(engine, SRC=RB.src_knob(3 + t + 1 if t + 1 < n else 0)) if fx else \
                RB.panel(engine) if everyday else panel or loud(engine)
        # BRINGS: the slots are MIDI's until the block of the note, which brings the machine
        return lambda b: _frame(sound, {t: (engine, knobs(t), 40.0 + 2 * t) for t in range(n)}, range(n) if b in at else (),
                                on=dict.fromkeys(range(n), MIDI) if brings and b < min(at) else None, route=fx)
    return [("guard: 4 strata, everything on", 8, notes("STRATA", 4, (1, 6)), "STRATA", 4, 4),
            ("guard: 16 strata struck in one block", 12, notes("STRATA", 16), "STRATA", 16, 4),
            ("guard: 16 organ, every rank", 6, notes("ORGAN", 16), "ORGAN", 16, 4),
            ("guard: 16 contour, everything on", 6, notes("CONTOUR", 16), "CONTOUR", 16, 4),
            ("guard: 16 spall, everything on", 6, notes("SPALL", 16), "SPALL", 16, 4),
            ("guard: 16 contact in a chain", 6, notes("CONTACT", 16), "CONTACT", 16, 16),
            ("guard: 4 chorus, everything on", 12, notes("CHORUS", 4, (1, 9)), "CHORUS", 4, 4),
            *((f"guard: 4 {e.lower()}, the note brings the machine", 10, notes(e, 4, (1, 7), brings=True), e, 4, 4)
              for e in ("CHORUS", "STRATA", "SILT")),
            ("guard: 16 chorus in a chain", 12, notes("CHORUS", 16), "CHORUS", 16, 4),
            ("guard: 4 ligature, everything on", 10, notes("LIGATURE", 4, (1, 7)), "LIGATURE", 4, 4),
            ("guard: 16 ligature", 8, notes("LIGATURE", 16), "LIGATURE", 16, 4),
            ("guard: 4 silt ready, everything on", 10, notes("SILT", 4, (1, 7)), "SILT", 4, 4),
            ("guard: 16 silt ready", 8, notes("SILT", 16), "SILT", 16, 4),
            ("guard: 4 junction, the heaviest cymbal", 10, notes("JUNCTION", 4, (1, 7)), "JUNCTION", 4, 2),   # (437,000 cycles for four: over the limit)
            *((f"guard: 4 junction, the heaviest {d.lower()}", 10, notes("JUNCTION", 4, (1, 7), panel=drum(d)), "JUNCTION", 4, 3 if d == "CLAP" else 4)
              for d in DRUM_PANELS if d != "CYMBAL"),
            ("guard: 16 junction, the heaviest cymbal", 8, notes("JUNCTION", 16), "JUNCTION", 16, 2),
            ("guard: 4 fascia, its vibraphone", 10, notes("FASCIA", 4, (1, 7), True), "FASCIA", 4, 4),
            ("guard: 4 fascia, the heaviest panel", 10, notes("FASCIA", 4, (1, 7)), "FASCIA", 4, 1),
            ("guard: 16 fascia", 8, notes("FASCIA", 16, (1,), True), "FASCIA", 16, 4),
            ("guard: 16 fascia, the heaviest panel", 8, notes("FASCIA", 16), "FASCIA", 16, 1),
            (f"guard: 4 fascia, the heaviest panel, {NOTHING}", 10, notes("FASCIA", 4, (1, 7)), "FASCIA", 4, 0),
            # (its state is the largest: beside MACHINEDRUM the planner puts it in DDR)
            (f"guard: 4 fascia, its vibraphone, {FAR}", 10, notes("FASCIA", 4, (1, 7), True), "FASCIA", 4, 3),
            (f"guard: 4 fascia, the heaviest panel, {FAR}", 10, notes("FASCIA", 4, (1, 7)), "FASCIA", 4, 0),
            # (2.1: the dt2 lamp loaded with a FASCIA track; the guard prices the state where it is, the frame must hold)
            (f"guard: 4 fascia, its vibraphone, {DT2_IN}", 10, notes("FASCIA", 4, (1, 7), True), "FASCIA", 4, 3),
            (f"guard: 4 fascia, the heaviest panel, {DT2_IN}", 10, notes("FASCIA", 4, (1, 7)), "FASCIA", 4, 0)]


def beside_cases(M5, sound, machines) -> list[tuple]:
    """(7., 2026-12-19) RIFT beside our own heavy machines: 4 of a RIFT machine with everything on (tracks 12..15), MACHINEDRUM's P-I
    machines on 0..7 and MONOMACHINE's VO-6 and DENS on 8..11, every knob of ours at random and moving in every block; all
    struck in block 1, then a new note on the next track each block. The walk comes after PERC, so RIFT gets what is left: the
    check is that our voices end in time (none of the four must play)"""
    import random

    from dnfw.mnm import machines as MM
    from dnfw.perc import machines as PM
    from dnfw.rift import bench as RB
    from dnfw.rift import genie as GN
    from dnfw.rift.fascia import machines as FM
    from dnfw.waverider import frame as FR
    pi = [k for k, n in enumerate(PM.NAMES) if n.startswith("PI-")]
    mn = [MM.NAMES.index("VO-6"), MM.NAMES.index("DPRO-DENS")]
    ours, theirs = range(8, 12), range(12, 16)

    def frames(engine: str, b: int) -> bytes:
        rnd = random.Random(80 + b)

        def drum(t: int) -> dict:
            return M5.perc_words(pi[(t + b) % len(pi)], params=[rnd.random() for _ in range(8)], fx=[rnd.random() for _ in range(7)])
        f = M5.base_frame(sound, machines, overrides=drum(0), trigger=False,
                          others={**{t: 5 for t in range(1, 8)}, **{t: MM.TYPES[mn[t % 2]] for t in ours},
                                  **{t: GN.ENGINES[engine].program.TYPE for t in theirs}})
        for t in range(1, 12):
            words = drum(t) if t < 8 else M5.mnm_words(mn[t % 2], [rnd.randrange(128) for _ in range(8)])
            for slot, w in words.items():
                f.param(t, slot, w)
        for t in theirs:
            for w, ride in zip(RB.words(engine, loud(engine)), RB.rides(engine)):
                f.param(t, FM.SLOTS[ride][1], w)
            f.header(FR.NOTE, t, RB.note_word(40.0 + 2 * t))
            f.put(52 + 2 * t, 127 << 8)
        for t in range(16) if b == STRUCK else ((b % 16,) if b > STRUCK else ()):
            f.trigger(t, NOTE_ON)
        return f.to_bytes()
    return [(f"guard: 4 {e.lower()}{' ready' if e == 'SILT' else f', {FAR},' if e == 'FASCIA' else ''} beside 8 P-I and 4 VO-6, DENS, a new note each block", 18,
             functools.partial(frames, e), e, 4, 0) for e in BESIDE]


def turned_cases(sound) -> list[tuple]:
    """(7.) 16 voices struck with the defaults; from block TURNED on every setting stands at the heaviest, as a knob, an LFO, a
    p-lock or the matrix may move it under a sounding voice. The guard expects 1.5 x the voice's last block: too little here.
    It reads the clock before each voice, so one voice's surprise is all that can pass the limit"""
    from dnfw.rift import bench as RB
    return [(f"guard: 16 {e.lower()}{' ready' if e == 'SILT' else ''} turned from the defaults to everything on", 12,
             lambda b, e=e: _frame(sound, {t: (e, loud(e) if b >= TURNED else RB.panel(e), 40.0 + 2 * t) for t in range(16)},
                                   range(16) if b == STRUCK else ()), e, 16, 0) for e in TURN]


def _ready(m2, st, engine: str, L, t: int, done: set) -> None:
    """SILT's lines as cleared (the runner's DDR starts at 0), once a voice: else its first note waits 24 blocks for them"""
    from dnfw.rift import genie as GN
    from dnfw.rift.own import CLEAN_BACK
    if engine == "SILT" and t not in done:
        m2.poke(st, L.state + GN.ENGINES[engine].stride * (t + 1) - 4 * CLEAN_BACK, 0xFFFFFFFF)
        done.add(t)


def _peak(words: list[int]) -> float:
    import numpy as np
    return float(np.abs(np.array(words, np.uint32).view(np.float32)).max())


def _run_case(M5, init, case, infos, ret_sw) -> dict:
    from dnfw.perc.dsl import Mem
    from dnfw.rift import genie as GN
    from dnfw.rift import walk as W
    m2 = M5.m2
    name, n, frames, tracks, need_sound = case
    layouts = {k: GN.layout(k, i["areas"]) for k, i in infos.items()}
    log = {"entries": [], "bad": [], "peak": 0.0, "silent": True, "seen": False, "heard": {}, "resting": set()}
    cur: dict = {}
    readied: set[int] = set()

    def entry_of(engine):
        def at_entry(r):
            st = r.state
            t = m2.word(st, W.T_WORD) or 0
            if "ready" in name:
                _ready(m2, st, engine, layouts[engine], t, readied)
            if CUT in name and t == CUT_TRACK and len(log["heard"].get(t, ())) == CUT_AT:
                word, at = GN.ENGINES[engine].program.VOICE, layouts[engine].state + GN.ENGINES[engine].stride * t    # (as its go_quiet)
                m2.poke(st, at + 4 * word["rest" if engine == "SILT" else "on"], int(engine == "SILT"))
            mem = Mem(lambda a, st=st: m2.word(st, a) or 0)
            buf = m2.word(st, BUFFERS + 4 * t) or 0
            log["heard"].setdefault(t, []).append(_peak([m2.word(st, buf + 4 * k) or 0 for k in range(32)]))
            GN.run(engine, layouts[engine], mem, t)
            voice = layouts[engine].state + GN.ENGINES[engine].stride * t
            if log["heard"][t][2:] and not mem.get(voice + 4 * GN.ENGINES[engine].program.VOICE["on"]):
                log["resting"].add(t)
            cur[t] = ([mem.get(buf + 4 * k) for k in range(32)], buf)
            log["entries"].append((t, engine))
        return at_entry

    def at_back(r):
        st = r.state
        t = m2.word(st, W.T_WORD) or 0
        if t == SILENT_TRACK:                    # type 45 or 70, no genie: wr_rift_none zeroed it
            buf2 = m2.word(st, BUFFERS + 4 * t) or 0
            log["silent"] = log["silent"] and not any(m2.word(st, buf2 + 4 * k) for k in range(32))
            log["seen"] = True
        if t not in cur:
            return
        want, buf = cur.pop(t)
        got = [m2.word(st, buf + 4 * k) or 0 for k in range(32)]
        if got != want:
            log["bad"].append(t)
        log["peak"] = max(log["peak"], _peak(got))
    hooks = {i["entry_sw"]: entry_of(k) for k, i in infos.items()}
    rr = M5.run_blocks(init, frames, n, extra_hooks={**hooks, ret_sw: at_back})
    silent = log["silent"] and (log["seen"] or "silent" not in name)
    if name.startswith("released"):              # (6.) from HEARD_BY on: the chain's sound at every entry, no rest
        print(f"    rift released: heard at each entry {({t: [f'{x:.2g}' for x in v] for t, v in log['heard'].items()})}")
        why = {t: w for t, v in log["heard"].items() if (w := f"{tracks[t]} is at rest" if t in log["resting"] else tail_fault(v, tracks[t]))}
        if CUT in name:                          # (the control: the voice put to rest too early must be found, the other must not)
            print(f"    rift released: the planted cut: {why}")
            silent = silent and list(why) == [CUT_TRACK]
        else:
            print(f"    rift released: {why or 'each reaches its level in time and stays heard'}")
            silent = silent and not why
    ok = (rr.get("ok", True) and not log["bad"] and set(log["entries"]) == set(tracks.items()) and silent
          and (log["peak"] > 0.001 or not need_sound))
    print(f"    rift {name}: {'ok' if ok else 'FAIL'} ({len(log['entries'])} entries, {len(log['bad'])} differing, "
          f"peak {log['peak']:.3g})", flush=True)
    return {"ok": ok, "blocks_differing": len(log["bad"]), "entries": len(log["entries"]), "peak": log["peak"],
            "halt": rr.get("halt"), "silent": silent}


# (6.) a note struck in block 1 is heard at LEVEL or more at the genie's entry of block BY at the latest, and over the quiet
# rest's level at every one after it. (SILT swells; the quiet rest must not take its first blocks for its end)
HEARD = {"SILT": (11, 3e-4)}
HEARD_ELSE = (6, 5e-4)
CUT, CUT_TRACK, CUT_AT = "a planted cut", 0, 8   # (the control: this track's voice put to rest at its entry of block CUT_AT)


def tail_fault(heard: list[float], engine: str) -> str:
    """"" when HEARD (the peak the track's chain left, at each of the genie's entries) reaches its level in time and stays heard"""
    from dnfw.rift import genie as GN
    by, level = HEARD.get(engine, HEARD_ELSE)
    if len(heard) <= by or max(heard[:by + 1]) < level:
        return f"{engine} is not heard at {level} by block {by}"
    first = next(b for b, x in enumerate(heard) if x >= level)
    gone = [b for b, x in enumerate(heard) if b > first and x <= GN.PP.MNM_QUIET_LEVEL]
    return f"{engine} falls silent in block {gone[0]}" if gone else ""


FRAME, MEM_SCALE = 666_667, 0.9                # (7.) a frame's cycles at 1 GHz; step_stress's MEM_SCALE
STRUCK = 1                                     # (7.) the block of the guard cases' notes


def _gaps(sounding: list[set], t: int) -> int:
    """the silent blocks of voice T after its first"""
    first = next(b for b, x in enumerate(sounding) if t in x)
    return sum(t not in x for x in sounding[first:])


def came_back(sounding: list[set], trigs: list[set]) -> list[tuple[int, int, int]]:
    """the voices that fell silent and came back without a new note: (track, the silent blocks' first, the block it is back)"""
    out = []
    for t in range(16):
        heard = silent = None
        for b, x in enumerate(sounding):
            if t in trigs[b]:
                heard = silent = None
            if t in x:
                if silent is not None:
                    out.append((t, silent, b))
                heard, silent = b, None
            elif heard is not None and silent is None:
                silent = b
    return out


def step_faults(played: list[set], trigs: list[set], edges: list[dict], first: dict, tracks) -> list[tuple[int, int, str]]:
    """the blocks a voice left out did not fade from its last sample to 0, or one that is back did not fade in. EDGES: each block's
    (first, last) sample a slot as the walk leaves it; FIRST[block, slot]: the genie's own first sample"""
    out = []
    for b in range(1, len(edges)):
        for t in tracks:
            (x, end), last = edges[b][t], edges[b - 1][t][1]
            if t in played[b - 1] and t not in played[b] and (abs(x - last * 31 / 32) > 1e-6 or abs(end) > 1e-6):
                out.append((b, t, "left out with a step"))
            if t in played[b] and t not in played[b - 1] and b > STRUCK and t not in trigs[b] and abs(x - first[b, t] / 32) > 1e-6:
                out.append((b, t, "back with a step"))
    return out


MIDI = 4                                        # stock's machine type that renders nothing
ON_FOR = 1000                                   # the blocks counted as a guard case starts: a DN2 that has been on for a while


def _run_guard(M5, init, case, infos, ret_sw) -> dict:
    """(7.) a case with the clock fed: every `R8 = EMUCLK;` of our voices reads the block's start + its cycles so far.
    INIT is warm: PERC's fill of its tables (the first 32 blocks after power-on, ~150,000 cycles each) is done"""
    import numpy as np

    from dnfw.perc import guard as G
    from dnfw.rift import genie as GN
    from dnfw.rift import walk as W
    m2 = M5.m2
    name, n, frames, engine, tracks, least = case
    counts, undo = M5._count_memory()
    now = {"b": 0}
    played, costs, ends, limits, skips, trigs, noted = [], [], [], [], [], [], []
    asks, own, came, died = engine in ASKS, [], {}, []
    edges, first = [], {}                          # (each block's first and last sample a slot, as the walk leaves them; the genie's own first)

    def cycles(r) -> int:
        return int(getattr(r, "steps_n", 0) + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))

    def base() -> int:
        return (now["b"] + 1) * FRAME
    late = {"by": 0}                               # (a fresh project: what the walk starts later than here)

    def at_walk(r) -> None:
        late["by"] = FRESH_START - cycles(r)
        m2.poke(r.state, G.LIMIT, FRAME - FRESH_TAIL - FRAME // 8)

    def clock(r) -> None:
        r.state.uregs[M5.fx.UREG_CODES["R8"]] = M5.fx.Const((base() + cycles(r) + late["by"]) & 0xFFFFFFFF)

    def samples(st, t: int) -> tuple[float, float]:
        at = m2.word(st, BUFFERS + 4 * t) or 0
        return tuple(float(x) for x in np.array([m2.word(st, at) or 0, m2.word(st, at + 4 * 31) or 0], "<u4").view("<f4"))

    def at_dispatch(r) -> None:
        counts.update(L1=0, L2=0, DDR=0, on=True)
        late["by"] = 0
        if now["b"] == 0:                        # (2026-12-19: near 0 a first note looked like one with no gap before it)
            m2.poke(r.state, W.BLOCKS, ON_FOR)
        trigs.append({t for t in range(16) if (m2.word(r.state, W.TRIG_WORD) or 0) >> (16 + t) & 1})

    def at_perc(r) -> None:
        M5.m2.poke(r.state, G.MARK0, base() & 0xFFFFFFFF)
        M5.m2.poke(r.state, G.MARK, (base() + cycles(r)) & 0xFFFFFFFF)

    layout, readied = GN.layout(engine, infos[engine]["areas"]), set()
    its_slots = range(12, 16) if "beside" in name else range(tracks)

    def at_entry(r) -> None:
        t = m2.word(r.state, W.T_WORD) or 0
        _ready(m2, r.state, engine, layout, t, readied)
        played[-1].add(t)
        came[t] = cycles(r)

    def at_back(r) -> None:
        t = m2.word(r.state, W.T_WORD) or 0
        if t in came:
            own[-1][t] = cycles(r) - came.pop(t)
            first[now["b"], t] = samples(r.state, t)[0]
            if NOTHING in name and own[-1][t] > 20_000:   # (a block that sounds; its deadline stops it: it fades from the voice's last sample)
                at = layout.state + GN.ENGINES[engine].stride * t
                word = {k: m2.word(r.state, at + 4 * GN.ENGINES[engine].program.VOICE[k]) or 0 for k in ("dead", "on")}
                if word["dead"]:
                    out = np.array([m2.word(r.state, (m2.word(r.state, BUFFERS + 4 * t) or 0) + 4 * k) or 0 for k in range(32)], "<u4").view("<f4")
                    died.append((now["b"], t, word["on"], float(abs(out[-1])), float(abs(np.diff(out)).max()), float(abs(out).max())))

    def frame_of(b: int):
        now["b"] = b
        played.append(set())
        own.append([0] * 16)
        return frames(b)
    end_sw = max(M5._after_emuclk("rift"))      # the walk's end mark: OURS_END's read of the clock, after every voice

    def at_end(r) -> None:
        clock(r)
        st = r.state
        costs.append(own[-1] if asks else [m2.word(st, W.COST + 4 * t) or 0 for t in range(16)])
        edges.append({t: samples(st, t) for t in its_slots})
        ends.append(cycles(r) + late["by"])
        limits.append(m2.word(st, G.LIMIT) or 0)
        skips.append(m2.word(st, G.SKIPS) or 0)
        noted.append(m2.word(st, W.LAST_STRIKE) or 0)
    hooks = {M5.dsp.PERC_SW: at_perc, M5.m3.DISPATCH: at_dispatch, infos[engine]["entry_sw"]: at_entry, ret_sw: at_back}
    hooks.update({s: clock for s in (*M5._voice_clock_sites(), *infos[engine]["clocks"])})
    hooks[end_sw] = at_end
    if FRESH in name:
        assert M5.dsp.RIFT_SW not in hooks
        hooks[M5.dsp.RIFT_SW] = at_walk
    try:
        rr = M5.run_blocks(init, frame_of, n, extra_hooks=hooks)
    finally:
        undo()
    ran = [(b, t) for b in range(n) for t in played[b]]
    worst = max((costs[b][t] for b, t in ran), default=0)
    going = max((costs[b][t] for b, t in ran if b > STRUCK), default=0)    # (CHORUS's first strike clears a line: 5 x its block)
    strike = max((costs[b][t] for b, t in ran if b == STRUCK), default=0)
    from dnfw.rift import asks as RA
    panel = (next(drum_at_default(d) if FRESH in name else drum(d) for d in (*DRUM_PANELS, "CYMBAL") if d.lower() in name or d == "CYMBAL")
             if engine == "JUNCTION" else None)
    floor = RA.runner_most(GN.ENGINES[engine].program.TYPE, panel and drum_records(panel))
    if asks:
        from dnfw.rift import bench as RB
        from dnfw.rift import fascia_room as FR
        floor = int(OVER * FR.runner_cost_of(RB.seen(engine, RB.words(engine, RB.panel(engine) if "vibraphone" in name or FRESH in name or name.endswith("16 fascia") else loud(engine))), "strike",
                                        FAR in name or infos[engine].get("state_in_ddr", False)))
    known = floor < worst <= KNOWN_OVER.get(name, 0)
    issue = (f"KNOWN ISSUE: {name}: a block costs {worst:,}, more than the {floor:,} its ask was made for (KNOWN_OVER: at most "
             f"{KNOWN_OVER[name]:,}; fixed in 2.0.1, claude/ligature-ask)") if known else None
    if issue:
        print(f"    rift {issue}", flush=True)
    # a voice sounds in a block when its genie ran and cost a quarter of the most after the strike or more (a stolen one's still runs: at rest)
    sounding = [{t for t in played[b] if 4 * costs[b][t] > going} for b in range(n)]
    settled = sounding[STRUCK + W.STEAL_AT:]
    steps = step_faults(played, trigs, edges, first, its_slots)
    let_in = [(b, [t for t in trigs[b] & played[b] & set(its_slots)]) for b in range(n)]
    strikes_noted = [noted[b] >> 24 in who and noted[b] & 0xFFFFFF == costs[b][noted[b] >> 24] for b, who in let_in if who]
    checks = {"no halt": bool(rr.get("ok", True)),
              **({"a strike's cost is noted (walk.LAST_STRIKE)": bool(strikes_noted) and all(strikes_noted)} if not asks else {}),
              "a voice left out fades out, and in again when it is back": not steps,
              "our voices done by 0.8 of the frame": max(ends) <= 0.8 * FRAME,
              "no block costs more than its ask was made for": worst <= floor or known,
              "SKIPS counts a voice left out once a note": skips[-1] <= sum(map(len, trigs)),
              f"at least {least} play": min(len(x) for x in settled) >= least,
              **({"its first note is not left out": not skips[-1] and 0 in played[STRUCK]} if FRESH in name else {}),
              **({"its deadline stopped a voice, each such block fades to 0": any(d[5] for d in died) and not any(d[3] for d in died)}
                 if NOTHING in name else {}),
              **({"no voice flickers": (all(_gaps(sounding, t) <= 1 for t in settled[-1]) if asks else   # (a note may wait a block)
                                        all(sounding[b] == sounding[b - 1] for b in range(STRUCK + W.STEAL_AT + 1, n)   # (a new note asks
                                            if not any(trigs[b - k] for k in range(W.STEAL_AT))))} if least else {})}   # again: it may get in)
    ok = all(checks.values())
    print(f"    rift {name}: {'ok' if ok else 'FAIL'}; a block at most {worst:,} cycles ({100 * worst / FRAME:.1f} % of the frame; "
          f"the strike {strike:,}, at most {floor:,}; after it {going:,}), sounding a block {[len(x) for x in sounding]}, our end at most "
          f"{max(ends) / FRAME:.3f} of the frame, limit {limits[-1]:,}, left out {skips[-1]}; "
          f"failed: {[k for k, v in checks.items() if not v]}", flush=True)
    back = came_back(sounding, trigs)
    print(f"      silent and back without a new note (track, from, to): {back}; steps (block, track, what): {steps}", flush=True)
    if died:
        print(f"      stopped by the deadline (block, track, on, its last sample, its largest step, its peak): {died}", flush=True)
    if not ok:
        for b in range(n):
            print(f"      block {b}: ran {sorted(played[b])}, our end {ends[b]:,}, limit {limits[b]:,}, costs {costs[b]}", flush=True)
    return {"ok": ok, "checks": checks, "worst": worst, "strike": strike, "known_issue": issue, "sounding": [len(x) for x in sounding], "ends": ends, "skips": skips, "back": back}


HEAVY = ("LIGATURE", "SILT", "JUNCTION", "FASCIA")
# the step in parts of half an hour to an hour, each a process of its own in the gate (2026-12-19: one after another its cases took
# over an hour and a half); "rift" still runs it whole. part_of gives each case its one part
PARTS = ("rift-light", "rift-heavy", "rift-guard", "rift-fascia", "rift-beside", "rift-turned", "rift-frame")


def part_of(case: tuple) -> str:
    name, who = case[0], case[3]
    if not name.startswith("guard: "):
        return "rift-heavy" if set(who.values()) & set(HEAVY) else "rift-light"
    return "rift-beside" if "beside" in name else "rift-turned" if "turned" in name else "rift-fascia" if who == "FASCIA" else "rift-guard"


def run(M5, snap, m2mach, m5img, sound, machines, part: str | None = None) -> dict:
    import sharc_rift_frame as F
    from dnfw.waverider import loader as LD
    names = tuple(LD.RIFT_UNITS)
    check_room()
    todo = [c for c in cases(sound) if set(c[3].values()) <= set(names)]   # (a build may hold fewer machines than the walk)
    untested = set(names) - {e for c in todo for e in c[3].values()}
    if untested:
        raise SystemExit(f"rift step: no case plays {sorted(untested)}")

    @functools.lru_cache(maxsize=1)
    def image_of(engines: tuple[str, ...], room: tuple[str, ...] | None = None, far: bool = False, nothing: bool = False):
        """the image with the units ENGINES LIVE, placed in that order (all of them at once have no room in L2), and their places"""
        stream, infos, ret_sw = build(m5img.stream, engines, all_out if room is None else room, far, nothing)
        img = copy.copy(m5img)
        img.stream, img.memory = stream, m5img.memory.__class__.from_stream(stream)
        for k, i in infos.items():
            print(f"    rift: {k} at {i['place']:#x} ({i['code_bytes']} B, {i['data_refs']} area references), "
                  f"areas {[hex(v) for v in i['areas'].values()]}", flush=True)
            sizes[k] = i["code_bytes"]
        return img, infos, ret_sw
    @functools.lru_cache(maxsize=1)
    def tables() -> dict[int, int]:
        """the L2 words of lou.TAB_LINES after init, in the image with no lamp there (what power-on copies to DDR)"""
        import sharc_waverider_voice as m2
        from dnfw.waverider import lou
        base = M5.init_on(snap, m2mach, m5img, warm=True)
        return {a: m2.word(base.state, a) or 0 for a in range(lou.TAB_LINES[0], lou.TAB_LINES[1], 4)}

    def init_of(img, infos, warm: bool = False):
        """the runner on IMG; the tables' room lent first when a unit's code is there (lend_state)"""
        runner = M5.init_on(snap, m2mach, img, warm=warm)
        if any(i["lent"] for i in infos.values()):
            lend_state(runner.state, tables())
        return runner
    only = os.environ.get("RIFT_ONLY")
    todo = [c for c in todo if part in (None, part_of(c)) and (not only or only in c[0])]
    guards = [c for c in guard_cases(sound) + fresh_cases(sound) + beside_cases(M5, sound, machines) + turned_cases(sound) if c[3] in names]
    unguarded = set(names) - {c[3] for c in guards}
    if unguarded:
        raise SystemExit(f"rift step: no guard case plays {sorted(unguarded)}")
    guards = [c for c in guards if part in (None, part_of(c)) and (not only or only in c[0])]
    sizes: dict[str, int] = {}
    res: dict = {}
    all_out = room()                             # (every preloaded unit out: the walk's and the guard's cases play none but the
    #                                              beside and dt2 ones (room_of); the frame's play every insert and send: MAKE_ROOM)
    def no_room(case, *args) -> bool:
        """(2026-12-23) a case whose units the L2 pool has no room for fails alone, so one pass names every such case"""
        try:
            image_of(*args)
        except SystemExit as e:
            if "B free in the L2 pool" not in str(e):
                raise
            print(f"    rift: {case[0]}: FAIL, {e}", flush=True)
            res[case[0]] = {"ok": False, "why": str(e)}
            return True
        return False
    for case in todo:
        order = tuple(dict.fromkeys(case[3][t] for t in sorted(case[3])))   # (track order, as the planner)
        if no_room(case, order):
            continue
        img, infos, ret_sw = image_of(order)
        memmap_objects(infos, all_out)
        res[case[0]] = _run_case(M5, init_of(img, infos), case, infos, ret_sw)
        gc.collect()                             # (a case's machine: without it nine cases passed 4 GB, 2026-12-18)
    for case in guards:
        out = room_of(case[0])
        if no_room(case, (case[3],), out, FAR in case[0], NOTHING in case[0]):
            continue
        img, infos, ret_sw = image_of((case[3],), out, FAR in case[0], NOTHING in case[0])
        memmap_objects(infos, out)
        res[case[0]] = _run_guard(M5, init_of(img, infos, warm=True), case, infos, ret_sw)
        res[case[0]]["areas_at"] = at = [hex(v) for v in infos[case[3]]["areas"].values()]   # (L2 0x20..., DDR 0x81...)
        if case[3] == "FASCIA" and FAR not in case[0] and DT2_IN not in case[0]:   # (a layout shift fails here, loudly, not
            state = list(infos[case[3]]["areas"].values())[0]                        # by changing what the case tests)
            res[case[0]]["checks"] = {**res[case[0]].get("checks", {}), "FASCIA's state is in L2": 0x20000000 <= state < 0x21000000}
            if not 0x20000000 <= state < 0x21000000:
                print(f"    rift {case[0]}: FAIL, FASCIA's state is not in L2 ({at[0]}): the image's layout moved", flush=True)
                res[case[0]]["ok"] = False
        gc.collect()
    todo += guards
    for case in [c for c in F.cases(names) if part in (None, "rift-frame") and (not only or only in c[0])]:
        img, infos, _ret = image_of((case[1],), MAKE_ROOM) if case[1] else (m5img, {}, 0)   # (every insert and send plays: they stay)
        memmap_objects(infos, MAKE_ROOM if case[1] else ())
        res[case[0]] = F.run_case(M5, M5.init_on(snap, m2mach, img, warm=True), case, infos.get(case[1]), sound, machines)
        todo.append(case)
        gc.collect()
    good = sum(bool(res[c[0]]["ok"]) for c in todo)
    print(f"    rift {part or 'whole'}: {len(todo)} cases, {len(res)} verdicts, {good} ok, {len(todo) - good} failed", flush=True)
    if len(res) != len(todo):
        raise SystemExit("rift step: two cases have one name")
    res["code_bytes"] = sizes
    res["known_issues"] = [r["known_issue"] for c in todo if (r := res[c[0]]).get("known_issue")]
    res["ok"] = bool(todo) and all(res[c[0]]["ok"] for c in todo)
    return res


if __name__ == "__main__":
    raise SystemExit("run it through scripts/sharc_waverider_m5.py --steps rift")
