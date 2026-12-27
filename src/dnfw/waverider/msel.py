"""MACHINE SEL in two columns (2026-11-11, the User's design E; csrc/msel/msel.c draws it over stock's view).

The rows are the ones stock's MachineListView builds (row builder 0x4005b2c0), made here from the same
lists: the machine page from coldfire.LIST_NEW with a divider wherever coldfire's group(type) changes (as
0x40059274 rewritten tells stock), the filter page from a2f.coldfire's FLTR list (stock draws no divider
there). The emulator test walks the cursor over every row and holds these tables to stock's count. Each
type has a name (12 characters at most: two 61-pixel columns, the list's own 3 x 5 font) and a 7 x 5 icon.
"""
from __future__ import annotations

from ..engines.machines import WIDE_SLOTS

# the names, at most 12 characters (the User, 2026-11-11, mock-up E4: each of ours by what it is, "ANALOG everywhere";
# "drone and tb303 are not monomachine!"; one MONOMACHINE entry, its engine chosen inside it, as MACHINEDRUM's: since
# 2026-11-11 the five Monomachine ports are that one machine on type 6, OUR_NAMES below; 7, 14, 15, 16 are reserved,
# never listed). Elektron's machines and the sample machines keep stock's names. PERC is the Machinedrum's machines
# (its own type 5)
MACHINE_NAMES = {0: "FM TONE", 1: "WAVETONE", 2: "FM DRUM", 3: "SWARMER", 4: "MIDI",
                 5: "MACHINEDRUM",
                 6: "SID 6581", 7: "DPRO-WAVE", 14: "DPRO-DDRW", 15: "DPRO-DENS", 16: "VO-6 VOICE",
                 8: "ONESHOT", 9: "WERP", 10: "STRETCH", 11: "REPITCH", 12: "GRID", 13: "SLICE", 17: "BOUNCE"}
# our other Monomachine-style machines by their module's NAME (dnfw.mnm.machines), whatever type they get: SOPHIE is
# Schwung Sophie, PLAITS Mutable's Plaits, TB303 Open303, DRONE and ANALOG2 Optimist's; MONOMACHINE the five ports
# as one machine (2026-11-11, dnfw.mnm.machines MONO_NAME, on type 6: _ours)
OUR_NAMES = {"SOPHIE": "SOPHIE", "PLAITS": "PLAITS", "TB303": "TB-303", "DRONE": "DRONE", "ANALOG2": "ANALOG",
             "JUNO": "JUNO", "MONOMACHINE": "MONOMACHINE", "DRUM": "DRUM",
             "FM+STAT": "FM+ STAT", "FM+PAR": "FM+ PAR", "FM+DYN": "FM+ DYN"}     # v0.59 (upstream's FM+, types 18..20)
FILTER_NAMES = {0: "MULTI-MODE", 1: "LOWPASS 4", 2: "EQUALIZER", 3: "COMB -", 4: "LEGACY LP/HP", 5: "COMB +",
                7: "ANALOG SVF", 8: "ANALOG LADR", 9: "ANALOG OTA", 10: "ANALOG DIODE", 11: "ANALOG MS-20"}
# the icons, 7 x 5, rows top to bottom (scratch/lists/mock_e.py, the mock-up the User approved)
MACHINE_ICONS = {
    0: [".#.....", "#.#....", "...#...", "....#.#", ".....#."],      # FM TONE: a sine
    1: ["#..#..#", "##.##.#", "#.#.#.#", "#..#..#", "#..#..#"],      # WAVETONE: a saw table
    2: ["#......", "##.....", "#.#....", "#..##..", "#....##"],      # FM DRUM: a decay
    3: ["#.#.#.#", ".#.#.#.", "#.#.#.#", ".#.#.#.", "#.#.#.#"],      # SWARMER: a swarm
    4: [".#####.", "#.#.#.#", "#.....#", "#..#..#", ".#####."],      # MIDI: the DIN socket
    5: [".#####.", "#.....#", "#######", "#.....#", ".#####."],      # PERC: a drum
    6: ["#.#.#.#", "#######", "#.....#", "#######", "#.#.#.#"],      # SID 6581: the chip, its pins
    7: ["###.###", "#.#.#..", "#.#.#..", "#.#.#..", "#.###.."],      # DPRO-WAVE: a pulse
    14: ["....##.", "...#.#.", "..#.#..", ".#.#...", "##....."],     # DPRO-DDRW: a pencil's stroke
    15: ["##.#.##", ".##.##.", "##.#.##", ".##.##.", "##.#.##"],     # DPRO-DENS: dense
    16: ["..###..", "..###..", "..###..", "#.###.#", ".#####."],     # VO-6: a microphone
    8: ["#......", "##.....", "###....", "##.....", "#......"],      # ONESHOT: play once
    9: ["#...#..", ".#.#.#.", "..#...#", "...#...", "....#.."],      # WERP: a warp
    10: ["..#.#..", ".#...#.", "#######", ".#...#.", "..#.#.."],     # STRETCH: <->
    11: ["...#...", "..###..", ".#.#.#.", "...#...", "...#..."],     # REPITCH: pitch up
    12: ["#######", "#..#..#", "#######", "#..#..#", "#######"],     # GRID: a grid
    13: ["#.#.#.#", "#.#.#.#", "#.#.#.#", "#.#.#.#", "#.#.#.#"],     # SLICE: cuts
    17: ["#.....#", ".#...#.", "..#.#..", ".#...#.", "#.....#"],     # BOUNCE (when listed)
}
OUR_ICONS = {
    "SOPHIE": ["...#...", "..#.#..", ".#...#.", "#.....#", "###.###"],      # a ping
    "PLAITS": ["#...#..", ".#.#.#.", "..#...#", ".#.#.#.", "#...#.."],      # a braid
    "TB303": [".#...#.", ".......", "#.....#", ".#...#.", "..###.."],       # the acid smiley
    "DRONE": ["#######", ".......", "#######", ".......", "#######"],       # held tones
    "ANALOG2": ["...#..#", "..##.##", ".#.#.#.", "#..##..", "...#..."],     # two saws
    "JUNO": ["#.##.##", "#.##.##", "#######", "#.#.#.#", "#######"],        # the Juno's keys
    "MONOMACHINE": ["#######", "#.#.#.#", "#.#.#.#", "#.....#", "#######"],  # a keyboard
    "DRUM": ["..###..", ".#...#.", "#.#.#.#", ".#...#.", "..###.."],        # a drum seen from above, two sticks
    # v0.59 FM+: sines, one over the other (STAT: two operators), side by side (PAR: three), a sine over a decay (DYN)
    "FM+STAT": [".#.....", "#.#.#.#", "....#..", ".#.....", "#.#.#.#"],
    "FM+PAR": ["#..#..#", "#..#..#", ".......", "#######", "...#..."],
    "FM+DYN": [".#.....", "#.#.#.#", "....#..", "#......", ".######"],
}


def _ours() -> dict[int, str]:
    """type -> our module's NAME, for those of this build's Monomachine-style machines OUR_NAMES names"""
    from ..mnm import machines as MM
    out = {t: M.NAME for M, t in zip(MM.ALL_MODULES, MM.ALL_TYPE_SLOTS) if M.NAME in OUR_NAMES}
    if MM.MONO_ENGINES:                          # 2026-11-11: the five ports are one machine (dnfw.mnm.machines)
        out[MM.MONO_TYPE] = MM.MONO_NAME
    return out


def machine_names() -> dict[int, str]:
    return {**MACHINE_NAMES, **{t: OUR_NAMES[n] for t, n in _ours().items()}}


# v0.68.1 (the User, 2026-11-22: upstream v0.68's MACHINE SEL icons, "A"): upstream's machines take the owner's icon
# sheet (dnfw.msicons, drawn there at up to 34 x 22 for stock's left pane, which our two columns cover) brought down to
# our 7 x 5 cells; the types are msicons.TYPE_ICON's. Ours (JUNO .. PLAITS, DRUM) and the stock machines keep theirs;
# MONOMACHINE (type 6: our one machine for the five Monomachine ports, upstream's SID) takes the owner's SID icon
# (the User, 2026-11-22)
OWNER_ICONS = {
    "PERC": ["......#", ".....#.", ".#####.", "#.....#", "#######"],      # a stick on a drum
    "WAVE": [".##....", "#..#...", "#######", "...#..#", "....##."],      # a sine over its axis
    "DDRW": [".#.....", "#.#..#.", "...##.#", ".#....#", "#.#...."],      # strokes drawn by hand
    "DENS": ["#.#..#.", "###.#..", "####..#", "#####.#", "#######"],      # dense at the left, dots to the right
    "VO-6": [".###...", "#...###", ".###...", "#...###", ".###..."],      # voices, one over the other
    "STAT": ["#.##.#.", ".#..#.#", "##.#..#", "..#.##.", "#.#..##"],      # static
    "PAR": ["...#...", "..###..", ".#.#.#.", "#..#..#", "...#..."],       # operators fanning out
    "DYN": [".#...#.", "#.#.#.#", "#..#..#", "#.#.#.#", ".#...#."],       # a loop through itself
    "SID": ["#.#.#.#", "#######", "#.###.#", "#######", "#.#.#.#"],       # the chip, its pins, its die
    "DT2": [".#.....", "###....", "#######", "###....", ".#....."],       # the sample machines' sign
    "FLEX": ["..#####", "..#...#", "#####.#", "#...###", "#####.."],      # takes, one behind the other
}
OWNER_KEEP: set[int] = set()                     # types upstream draws whose cell keeps ours (none)
# the six DT2 sample machines, each its own variation of the DT2 sign (the User, 2026-11-22: "the waveform is cool,
# we can use it as the base for werp, stretch, repitch, grid and slice"; variant A of each); upstream's single
# "DT2" stays in OWNER_ICONS as the sign they share
DT2_ICONS = {
    8: ["##.#...", "#.###..", "#######", "#.###..", "#..#..."],      # ONESHOT: a flagged start line, then the sample
    9: [".#.....", "###..#.", "####.#.", "###.#..", ".#....."],      # WERP: the tail bent
    10: [".#...#.", "##...##", "#######", "##...##", ".#...#."],     # STRETCH: pulled out both ways
    11: [".#...#.", "###.###", "####.#.", "###.###", ".#...#."],     # REPITCH: the sample and an up/down arrow
    12: [".##.#.#", "##..#.#", "##.#.#.", "##..#.#", ".##.#.#"],     # GRID: lines through, cut where they cross
    13: [".#.....", "##.#...", "##.##.#", "##.#...", ".#....."],     # SLICE: cut into pieces
}


def owner_icons() -> dict[int, list[str]]:
    """type -> the owner's 7 x 5 icon, for upstream's machines (dnfw.msicons.TYPE_ICON) but OWNER_KEEP;
    the DT2 machines take their own (DT2_ICONS)"""
    from .. import msicons
    return {t: DT2_ICONS.get(t, OWNER_ICONS[n]) for t, n in msicons.TYPE_ICON.items() if t not in OWNER_KEEP}


def machine_icons() -> dict[int, list[str]]:
    return {**MACHINE_ICONS, **{t: OUR_ICONS[n] for t, n in _ours().items()}, **owner_icons()}


FILTER_ICONS = {
    0: ["##....#", "..#..#.", "...##..", "..#..#.", "##....#"],      # MULTI-MODE
    1: ["####...", "....#..", ".....#.", "......#", "......#"],      # LOWPASS 4
    4: ["###....", "...#...", "....#..", ".....#.", "......#"],      # LEGACY LP/HP
    3: ["#.#.#.#", "#.#.#.#", "#.#.#.#", ".#.#.#.", ".#.#.#."],      # COMB -
    5: [".#.#.#.", ".#.#.#.", "#.#.#.#", "#.#.#.#", "#.#.#.#"],      # COMB +
    2: ["...#...", "..#.#..", "##...##", ".......", "......."],      # EQUALIZER
    7: ["..#....", ".#.#...", "#...##.", "......#", "......#"],      # A2 SVF
    8: ["###....", "#..#...", "#...#..", "#....#.", "#.....#"],      # A2 LADDER
    9: ["####...", "....#..", ".....#.", "......#", "......."],      # A2 OTA
    10: ["...#...", "..##...", "#####..", "..##...", "...#..."],     # A2 DIODE
    11: ["..#....", ".#.#...", "#...#..", ".....#.", "......#"],     # A2 MS-20
}
# INSERT SEL (2026-11-20, the User: "same code/ui as filter and synth engine"): the per-track inserts' types by type
# number (dnfw.inserts.design; the names csrc/inserts/ins.c NAME shows on the page's M.SEL), listed OFF first, then
# A-Z (ins.c ORDER), each with its icon. ONE table for the icons: INSERT SEL, the INSERT page's M.SEL box and the
# FX overview (csrc/inserts/ovw_draw.c, dnfw.inserts.overview) all draw these (msel.c msel_fx_icon). The drawings
# follow the machine icons' rule (scratch/fxicons/icons_v2.py: gear -> its look, a word -> the word, else the scope)
# and wait for the User's OK: a redraw is a change of this table alone.
FX_NAMES = {0: "OFF", 1: "FUZZ", 2: "TAPE", 3: "FOLD", 4: "CHOR", 5: "WIDE", 6: "HARM", 7: "FDN8", 8: "XDLY",
            9: "SUB", 10: "DIST", 11: "GATR", 12: "RING", 13: "JUNO", 14: "RECT", 15: "FLNG", 16: "FILT"}
FX_ICONS = {
    0: ["..###..", ".#..##.", ".#.#.#.", ".##..#.", "..###.."],     # OFF: the "none" sign (the User, 2026-11-20)
    4: [".#...#.", "#.#.#.#", "...#...", ".#...#.", "#.#.#.#"],     # CHOR: one wave twice, the second a step behind
    10: ["...###.", "..##...", ".#####.", "...##..", ".###..."],    # DIST: the overdrive pedal's lightning bolt
    7: ["...#..#", ".#..#.#", "#.#.#.#", ".#..#.#", "...#..#"],     # FDN8: ripples spreading in a room
    3: ["..#.#..", ".#.#.#.", ".#...#.", "#.....#", "#.....#"],     # FOLD: a wave, its top folded back down
    1: ["#.#.#..", "#####..", "....#..", "....###", "....#.#"],     # FUZZ: a square with hairs on it
    11: ["##.#.##", "##.#.##", "##.#.##", "##.#.##", "##.#.##"],    # GATR: the sound chopped: on, off, on
    6: ["#######", ".......", "###.###", ".......", "#.#.#.#"],     # HARM: the string whole, halves, quarters
    13: ["#.#####", "#..#.#.", "#..#.#.", "#..#.#.", "#.#####"],    # JUNO: the Juno-106's CHORUS I and II
    12: [".#####.", "#.#.#.#", "#..#..#", "#.#.#.#", ".#####."],    # RING: the ring modulator's sign, x in a circle
    9: ["#.#.#.#", ".#.#.#.", ".......", ".#####.", "#.....#"],     # SUB: a note and its octave below
    2: ["###.###", "#.#.#.#", "###.###", ".#...#.", "..###.."],     # TAPE: two reels, the tape under them
    5: ["...#...", ".#.#.#.", "#..#..#", ".#.#.#.", "...#..."],     # WIDE: from the middle out, both ways
    8: ["#......", "#......", "#.#....", "#.#.#..", "#.#.#.#"],     # XDLY: repeats, each quieter
    # 2026-12-12 (fx-ports, the scope's look; wait for the User's OK as the others did)
    14: [".#...#.", "#.#.#.#", "#.#.#.#", "#.#.#.#", "#..#..#"],    # RECT: the full wave, both halves up
    15: ["..#....", ".#.#.#.", "#...#.#", "#...#.#", "#...#.#"],    # FLNG: the comb, its notches coming closer
    16: ["##...##", "..#.#..", "..#.#..", "..#.#..", "..#.#.."],    # FILT: a low-pass and a high-pass, the DJ knob's two sides
}
# FILTER 2 SEL (2026-11-25, the User: "FILTER 2 like filter 1"): MACHINE SEL's third page. 2026-11-26 (the User: "the
# same as filter 1, plus OFF"): OFF, then filter 1's 11 filter types with filter 1's names and icons, in filter 1's list
# order (filter_rows: stock's MULTI-MODE, LOWPASS 4, LEGACY LP/HP, COMB -, COMB +, EQUALIZER, then the ANALOG ones).
# A row's type is FILTER 2's TYPE (dnfw.filter2.design: 0 OFF, 1..6 filter 1's 0..5, 7..11 filter 1's 7..11), the byte
# WT_FLT2 stores (csrc/filter2/f2.c f2_sel_row). OFF the insert list's "none" sign.
F2_TYPES = 12
NAME_MAX = 12
DIVIDER = -1


def machine_lamps() -> tuple[tuple[str, tuple[int, ...]], ...]:
    """2.0 (docs/design/dsp-load/plugins.md section 7): MACHINE SEL's lamps, (name, types) in list order
    (coldfire.MACHINE_LAMPS); csrc/msel/mlamp.c builds the list stock reads from them"""
    from . import coldfire as C
    return C.MACHINE_LAMPS


# 2026-12-18 (docs/design/dsp-load/wide-types-adoption.md): the wide machines, a lamp's own, named by its number: their
# runtime types (64..95) are rows of one more lamp, the last, shown only when one is in (mlamp.c msel_mset.n, mgenie.c)
WIDE_LAMP = "OTHER"                      # (2026-12-20, the User: third-party lamps are ONE entry, OTHER; was LAMPS)
# 2026-12-18 (the User: "why is contur on category MD"; docs/design/dsp-load/rift-lamp.md) RIFT's machines have a lamp
# row of their own, after the built-in ones and before LAMPS, also shown only while one is in. Both are added at
# power-on by the first machine that needs them (mgenie.c new_lamp), so no list ever holds an empty lamp
RIFT_LAMP = "RIFT"


def _genie_types() -> tuple[int, ...]:
    """(2.0 stage 3 item 7) the machine genies' types (dnfw.engines.machines GENIE_TYPES)"""
    from ..engines.machines import GENIE_TYPES
    return tuple(sorted(GENIE_TYPES))


def mgenie_c() -> list[str]:
    """(item 7) csrc/msel/mgenie.c's constants: each machine genie's type, its place in the page tables (dnfw.mnm.machines
    CF_TYPES: a reserved type's, Removed), its lamp in MACHINE SEL (coldfire.MD_LAMP for TRX-SD) and the name its sounds
    keep of the lamp file to install (coldfire.MD_LAMP_FILE)"""
    from ..mnm import machines as MM
    from . import coldfire as C
    ts = _genie_types()
    lamp = [n for n, _ in machine_lamps()].index(C.MD_LAMP)
    assert ts == (58,)                          # (another genie needs its own lamp and lamp file here)
    assert all(t in MM.RESERVED and MM.CF_MACHINES[MM.CF_TYPES.index(t)] is MM.Removed for t in ts)
    # (2026-12-14) the types with no machine in this build (each a Removed place): mgenie.c mg_dead, bit t of LO / HI
    none = [t for t, M in zip(MM.CF_TYPES, MM.CF_MACHINES) if M is MM.Removed]
    assert all(0 <= t < 64 for t in none)
    return [f"#define MG_N {len(ts)}",
            f"#define MG_NONE_LO {sum(1 << t for t in none if t < 32):#x}u",
            f"#define MG_NONE_HI {sum(1 << (t - 32) for t in none if t >= 32):#x}u",
            "static const unsigned char mg_type[MG_N] = {" + ", ".join(map(str, ts)) + "};",
            "static const unsigned char mg_place[MG_N] = {" + ", ".join(str(MM.CF_TYPES.index(t)) for t in ts) + "};",
            "static const unsigned char mg_lamp[MG_N] = {" + ", ".join(str(lamp) for _ in ts) + "};",
            f'#define MG_LAMP_FILE "{C.MD_LAMP_FILE}"',
            *_syn_lamp_c(), *mgenie3_c(), *_md_lamp_c()]


def _syn_lamp_c() -> list[str]:
    """(2.0 stage 4, the wishes lamp: dnfw.waverider.syngenie) the engines' types behind their lamp and each one's place in
    the page tables (dnfw.mnm.machines CF_TYPES): mgenie.c syn_ready takes a type out of MACHINE SEL's list at power-on, and
    puts "?" in its track box, when no lamp gave its description (class 2, presence only). (2.1) The sample types the same
    way, behind the dt2 lamp (dnfw.sampler.dt2lamp): its one description is ONESHOT's type, the others count as it (the
    type alias: mg_syn_key, the type whose description holds type mg_syn_type). A sample type has no place in the page
    tables (its names are the base's machine name table's, coldfire.MACHINE_NAMES): mg_syn_place 255, its track box keeps
    its name"""
    from ..mnm import machines as MM
    from ..sampler import dt2lamp as DT, machines as SM
    from . import syngenie as SG
    ts = SG.TYPES + (tuple(SM.TYPES) if DT.on() else ())
    if not ts:
        return ["#define MG_SYN_N 0"]
    assert len(set(ts)) == len(ts)
    assert all(t in MM.CF_TYPES and MM.CF_MACHINES[MM.CF_TYPES.index(t)] is not MM.Removed for t in SG.TYPES)
    assert not set(ts) - set(SG.TYPES) & set(MM.CF_TYPES) and len(MM.CF_TYPES) < 255
    return [f"#define MG_SYN_N {len(ts)}",
            "static const unsigned char mg_syn_type[MG_SYN_N] = {" + ", ".join(map(str, ts)) + "};",
            "static const unsigned char mg_syn_key[MG_SYN_N] = {" + ", ".join(str(DT.key_type(t)) for t in ts) + "};",
            "static const unsigned char mg_syn_place[MG_SYN_N] = {"
            + ", ".join(str(MM.CF_TYPES.index(t) if t in MM.CF_TYPES else 255) for t in ts)
            + "};"]


def mgenie3_c() -> list[str]:
    """(2.0, RIFT's lamps: docs/design/dsp-load/rift-lamp.md) csrc/msel/mgenie.c's class 3 constants: the types a class 3
    description may fill (dnfw.engines.machines RIFT_TYPES), each its place in the page tables (a Removed place, as a
    genie's) and its whole name (a description holds six characters: CONTUR; the types are RIFT's alone, so the base
    can name them, with or without their lamp), and the two lamps added at power-on"""
    from ..engines.machines import RIFT_TYPES
    from ..mnm import machines as MM
    from ..rift import pagetab                  # (2026-12-19) their pages: symbols, labels, middles (csrc/rift/page.c)
    from ..rift.fascia import machines as FM
    ts = tuple(sorted(RIFT_TYPES))
    assert all(t in MM.RESERVED and MM.CF_MACHINES[MM.CF_TYPES.index(t)] is MM.Removed for t in ts)
    assert all(len(n) <= MG3_NAME_MAX for n in RIFT_TYPES.values())
    # FM Tone's records RIFT's controls ride (slots 50..64): no WISHES kind names them (page.c wr_names' list), so page.c
    # names them apart while a class 3 machine is on the active track
    fm = [r for lo, hi in FM.FM_OWNED for r in range(lo, hi + 1)]
    # (2026-12-20, docs/design/dsp-load/wide-40.md) and the other machines' records a wide machine's knobs ride (WIDE_RECORD_MAP:
    # FM Tone's, FM Drum's, Swarmer's on the slots WaveTone's records give only a narrow range)
    from ..engines.machines import WIDE_RECORD_MAP
    fm += sorted(r for m, r in WIDE_RECORD_MAP.values() if m != 1 and r not in fm)
    return [f"#define MG3_N {len(ts)}", f"#define MG3_FM_N {len(fm)}",
            "static const unsigned short mg3_fm_ids[MG3_FM_N] = {" + ", ".join(map(str, fm)) + "};",
            "static const unsigned char mg3_type[MG3_N] = {" + ", ".join(map(str, ts)) + "};",
            "static const unsigned char mg3_place[MG3_N] = {" + ", ".join(str(MM.CF_TYPES.index(t)) for t in ts) + "};",
            "static const char *const mg3_full[MG3_N] = {" + ", ".join(f'"{RIFT_TYPES[t]}"' for t in ts) + "};",
            f'#define MSEL_RIFT_LAMP "{RIFT_LAMP}"', f'#define MSEL_WIDE_LAMP "{WIDE_LAMP}"', pagetab.c_header()]


MG3_NAME_MAX = 8                                # (the missing-lamp box: "RIFT: LIGATURE" in its 20 characters)


def _md_lamp_c() -> list[str]:
    """(2.0 stage 4, the md lamp: dnfw.waverider.mdgenie) MACHINEDRUM's type, behind its lamp: mgenie.c md_ready takes it
    out of MACHINE SEL's list at power-on when no lamp gave its description (class 2, type 5)"""
    from . import mdgenie as MG
    return [f"#define MG_MD_TYPE {MG.TYPE}"] if MG.ENABLED else []


def _lamp_of(lamps, t: int) -> int:
    return next((k for k, (_, ts) in enumerate(lamps) if t in ts), -1)


def _group(t: int) -> int:
    """group(type) as csrc/msel/mlamp.c msel_group answers stock (coldfire GROUP_FN jumps there): the type's lamp + 1,
    0 for a negative type or one in no lamp. Stock's row builder divides wherever it changes"""
    return _lamp_of(machine_lamps(), t) + 1 if t >= 0 else 0


def machine_rows() -> list[int]:
    from . import coldfire as C
    rows, last = [], None
    for t in C.LIST_NEW:
        g = _group(t)
        if last is not None and g != last:
            rows.append(DIVIDER)
        rows.append(t)
        last = g
    return rows


def shown_index(rows: list[int], at: int) -> int:
    """the cell (counted over the whole list) msel.c draws stock's row AT in: the dividers take none (2026-11-20, the
    User: "remove the lines --------------")"""
    return sum(1 for t in rows[:at] if t != DIVIDER)


def filter_rows() -> list[int]:
    from ..engines.analog2.filters import coldfire as F
    return list(F.LIST_NEW)


def fx_rows() -> list[int]:
    """INSERT SEL's rows: OFF, then the types A-Z by name (csrc/inserts/ins.c ORDER)"""
    return [0] + sorted((y for y in FX_NAMES if y), key=lambda y: FX_NAMES[y])


def filter_lamps() -> tuple[tuple[str, tuple[int, ...]], ...]:
    """FILTER SEL's lamps: stock's filters, then ours (the A2 filter machines)"""
    from ..engines.analog2.filters import coldfire as F
    return (("DN2", tuple(F.LIST_STOCK)), ("WISHES", tuple(F.NEW_FILTERS)))


def f2_lamps() -> tuple[tuple[str, tuple[int, ...]], ...]:
    """FILTER 2 SEL's lamps, by FILTER 2's TYPE: OFF its own, then filter 1's"""
    return (("OFF", (0,)),) + tuple((n, tuple(f2_type(t) for t in ts)) for n, ts in filter_lamps())


def fx_lamps() -> tuple[tuple[str, tuple[int, ...]], ...]:
    """INSERT SEL's lamps: OFF its own, then ours (the swap lists name lamp 0 DN2: their type 0 is the stock effect)"""
    return (("OFF", (0,)), ("WISHES", tuple(fx_rows()[1:])))


def f2_type(ftype: int) -> int:
    """filter 1's filter type -> FILTER 2's TYPE (dnfw.filter2.design.cf_type's inverse)"""
    return ftype + 1 if ftype < 6 else ftype


def f2_rows() -> list[tuple[int, str, list[str]]]:
    """FILTER 2 SEL's 12 rows in their order: (TYPE, name, icon)"""
    return [(0, "OFF", FX_ICONS[0])] + [(f2_type(t), FILTER_NAMES[t], FILTER_ICONS[t]) for t in filter_rows()]


def _icon_bytes(rows: list[str]) -> list[int]:
    assert len(rows) == 5 and all(len(r) == 7 for r in rows)
    return [sum(1 << (6 - i) for i, ch in enumerate(r) if ch == "#") for r in rows]


def c_header() -> str:
    mrows, frows, irows = machine_rows(), filter_rows(), fx_rows()
    out = ["/* MACHINE SEL in two columns (dnfw.waverider.msel) */",
           f"#define MSEL_MROWS {len(mrows)}", f"#define MSEL_FROWS {len(frows)}", f"#define MSEL_IROWS {len(irows)}",
           "static const signed char msel_mrows[MSEL_MROWS] = {" + ", ".join(map(str, mrows)) + "};",
           "static const signed char msel_frows[MSEL_FROWS] = {" + ", ".join(map(str, frows)) + "};",
           "static const signed char msel_irows[MSEL_IROWS] = {" + ", ".join(map(str, irows)) + "};"]
    from ..inserts import design as _insd    # (2.0 stage 3 item 3) an insert genie's name and icon are its lamp's (genies.c):
    genie = set(_insd.GDESC)                 # the base's tables carry none (a blank name, no icon); (stage 4) the other
                                             # genies keep theirs in the base (presence only)
    fx_names = {t: "" if t in genie else n for t, n in FX_NAMES.items()}
    fx_icons = {t: ["......."] * 5 if t in genie else r for t, r in FX_ICONS.items()}
    for kind, names, icons, rows in (("m", machine_names(), machine_icons(), mrows), ("f", FILTER_NAMES, FILTER_ICONS, frows),
                                     ("i", fx_names, fx_icons, irows)):
        # (2.0 stage 3 item 7) MACHINE SEL's names and icons run to the machine genies' types (no name, no icon: their
        # lamp's description gives them, csrc/msel/mgenie.c), writable, one copy (weak)
        genies = (*_genie_types(), *WIDE_SLOTS) if kind == "m" else ()
        top = max([t for t in rows if t >= 0] + list(genies)) + 1
        for t in rows:
            if t >= 0:
                assert t in names and t in icons, (kind, t)
                assert len(names[t]) <= NAME_MAX, names[t]
        assert not set(genies) & set(names), "a machine genie's type has a name in the base"
        decl = ("__attribute__((weak)) const char *" if kind == "m"
                else "__attribute__((weak)) const char *const ")
        out.append(f"{decl}msel_{kind}name[{top}] = {{"
                   + ", ".join(f'"{names[t]}"' if t in names else "0" for t in range(top)) + "};")
        decl = ("__attribute__((weak)) unsigned char " if kind == "m"
                else "static const unsigned char ")
        out.append(f"{decl}msel_{kind}icon[{top}][5] = {{"
                   + ", ".join("{" + ", ".join(str(b) for b in _icon_bytes(icons[t])) + "}" if t in icons else "{0}"
                               for t in range(top)) + "};")
    from . import coldfire as C
    out += [f"#define MSEL_LIST0 {len(C.LIST_NEW)}", f"#define MSEL_LIST_MAX {C.LIST_MAX}",
            f"#define MSEL_STOCK_VEC {C.LIST_VEC:#x}u", f"#define MSEL_STOCK_GUARD {C.LIST_GUARD:#x}u",
            "#define MSEL_LIST_INIT {" + ", ".join(map(str, C.LIST_NEW)) + "}"]
    sc = star_costs()
    star = {"m": machine_stars(), "f": dict.fromkeys(stars(sc["f"]), 1), "i": dict.fromkeys(stars(sc["i"]), 1),
            "f2": dict.fromkeys(filter2_stars(), 1)}             # (2.1) machines and FILTER 2: the DN2's counts
    for kind, lamps, rows in (("m", (*machine_lamps(), (RIFT_LAMP, ()), (WIDE_LAMP, ())), mrows), ("f", filter_lamps(), frows), ("i", fx_lamps(), irows),
                              ("f2", f2_lamps(), [t for t, _, _ in f2_rows()])):
        out += _lamp_c(kind, lamps, rows, star[kind])
    out += wide_stars_c()
    out.append(f"#define MSEL_STAR_BUDGET {STAR_BUDGET}u   /* PLACEHOLDER, not measured on the unit (dnfw.waverider.msel) */")
    out += mgenie_c()
    f2 = f2_rows()                              # FILTER 2 SEL: its rows' TYPEs in list order; names, icons by TYPE
    by_type = {t: (n, ic) for t, n, ic in f2}
    assert all(len(n) <= NAME_MAX for _, n, _ in f2) and len(f2) == F2_TYPES and sorted(by_type) == list(range(F2_TYPES))
    out += [f"#define MSEL_F2ROWS {len(f2)}",
            "static const signed char msel_f2rows[MSEL_F2ROWS] = {" + ", ".join(str(t) for t, _, _ in f2) + "};",
            "static const char *const msel_f2name[MSEL_F2ROWS] = {"
            + ", ".join(f'"{by_type[t][0]}"' for t in range(F2_TYPES)) + "};",
            "static const unsigned char msel_f2icon[MSEL_F2ROWS][5] = {"
            + ", ".join("{" + ", ".join(str(b) for b in _icon_bytes(by_type[t][1])) + "}" for t in range(F2_TYPES)) + "};"]
    return "\n".join(out) + "\n"


LAMP_NAME_MAX = 7                               # the lamps' column (csrc/msel/mlamp.c LX0..LX1): seven characters

# The star (docs/design/dsp-load/plugins.md 7.1, decided by the User 2026-12-12): a genie of which 16 voices do not fit
# gets "NAME*" in the lists. STAR_BUDGET is the cycles a frame leaves our voices with 16 tracks busy. PLACEHOLDER [not
# measured on the unit]: the kit load check's LOAD_AVAIL as of 2026-12-12 (src/dnfw/load/table.json "avail": the brief's
# 310,000 less the measured fixed work); the real number comes from upstream v0.97's read-only `tools/dn2diag.py guard`
# once v0.97 is merged. Static: the measured dearest cost a voice (or an instance), never the live load.
STAR_BUDGET = 296_650
STAR_VOICES = 16                                # a machine's voices, and the most instances of a filter or an insert
                                                # (one a voice) [I: an insert type in more than one of a track's slots
                                                # is not counted]


def star_costs() -> dict[str, dict[int, int | None]]:
    """kind -> type -> the dearest measured cost a voice / an instance (dnfw.load's table: the kit load check's own
    measurements; RIFT's: dnfw.rift.asks, the runner's dearest strike, on the table's scale). A built-in type with no
    measurement (stock's filters, FLEX) has no entry and no star; None: a lamp's machine with no cost known, which counts as
    over (plugins.md 7.1), so stars() gives it one"""
    from .. import load as LD
    from ..engines.machines import GENIE_TYPES, RIFT_TYPES
    from ..mnm import machines as MM
    from ..rift import asks
    t = LD.load()
    m = {int(k): v for k, v in t["type"].items()}                      # stock 0..4, the sample machines
    m[5] = max(t["md"])                                                 # MACHINEDRUM: its dearest TYPE
    # every place's type, its dearest: by the firmware's own places (2026-12-19: matched by name, DRUM had no cost, its
    # places being "DRUM KICK" and so on)
    assert t["mnm_names"] == [M.NAME for M in MM.CF_ALL], "table.json is stale: run scripts/gen_load_table.py"
    type_of = {**dict(enumerate(MM.CF_TYPES)), **{p: h.TYPE for h in MM.HOSTS for p in MM.CF_HOST_PLACES[h.NAME]}}
    for p, M in enumerate(MM.CF_ALL):
        if M is not MM.Removed:
            m[type_of[p]] = max(m.get(type_of[p], 0), t["mnm"][p])
    m.update({ty: t["engines"][n] for ty, n in GENIE_TYPES.items()})    # TRX-SD: the same code as MACHINEDRUM's TYPE
    m.update({ty: round((asks.dearest_strike(ty) + t["per_voice"]) * (1 + t["margin"])) for ty in RIFT_TYPES})
    f = {int(k): v for k, v in t["filter"].items()}
    i = {int(k): v for k, v in t["ins"].items()}
    return {"m": m, "f": f, "i": i, "w": wide_star_costs(t)}


def wide_star_costs(t: dict) -> dict[int, int]:
    """a lampised wide machine's word (lampdesc.wide_word: its lamp owner and machine number) -> its cost a voice, on the
    load table's scale as RIFT's (dnfw.lampise.cost: the bench's dearest block). A wide machine not here has no cost known:
    csrc/msel/mgenie.c gives it the star (plugins.md 7.1, unknown counts as over)"""
    from ..lampise import cost as LC
    return {w: round((n + t["per_voice"]) * (1 + t["margin"])) for w, n in LC.runner_by_word().items()}


# (2.1, the User 2026-12-26: "MAX 12" beside the star, from ONE table of DN2 counts) MACHINE SEL's machine star is the
# DN2's count (dnfw.load.voices): msel_mstar[type] holds the published count when it is under 16 (the star, and "MAX n"
# on the highlighted row, csrc/msel/mlamp.c), 0 for 16, 255 for the star with no count (a wide machine nobody measured).
# The filters and inserts keep the cost star (1); FILTER 2's star (1) is the DN2's count too (filter2_stars). MAX_X: where "MAX n" starts, its last pixel at RX1 - 1;
# a starred name and its star end before it (STARRED_NAME_MAX characters, 4 pixels each, from RX0 + 10)
MAX_TEXT = "MAX %d"
STARRED_NAME_MAX = 11


def max_x(n: int) -> int:
    """mlamp.c entry: the left pixel of "MAX n" (n 1..15), right-aligned to RX1 - 1"""
    return ENTRY_X[1] - (23 if n > 9 else 19)


def listed_machines() -> dict[int, str]:
    """every machine type MACHINE SEL can list (0..63) -> the name it shows: the built-in rows, the genie (TRX-SD) and
    RIFT's machines (named by the base, mgenie.c mg3_full)"""
    from ..engines.machines import GENIE_TYPES, RIFT_TYPES
    names = machine_names()
    return {**{t: names[t] for t in machine_rows() if t >= 0}, **GENIE_TYPES, **RIFT_TYPES}


def machine_stars() -> dict[int, int]:
    """type -> msel_mstar's byte (dnfw.load.voices.star_byte), every listed machine checked against the table"""
    from ..load import voices as V
    listed = listed_machines()
    V.check(listed)
    out = {ty: V.star_byte(n) for ty, n in V.by_type().items()}
    long_ = [listed[ty] for ty, b in out.items() if b and len(listed[ty]) > STARRED_NAME_MAX]
    assert not long_, f"a starred name past {STARRED_NAME_MAX} characters runs into MAX n: {long_}"
    return out


def filter2_stars() -> set[int]:
    """the FILTER 2 TYPEs with FILTER 2 SEL's star (msel_f2star 1). The User, 2026-12-26: set by a DN2 count at the worst
    corner, not by the model's cost (the 2026-12-21 cost star, the model + the dearest stock machine + f2_on / 16, is
    gone): dnfw.load.voices's FILTER 2 row, every TYPE but OFF when it is under 16. 16 today (FILTER 2 at its heaviest on
    16 FM TONE voices): none"""
    from ..load import voices as V
    return V.f2_stars(range(F2_TYPES))


def wide_stars() -> dict[int, int]:
    """a lampised wide machine's word -> its star byte (dnfw.load.voices); a word not here gets UNKNOWN at power-on"""
    from ..load import voices as V
    return {w: V.star_byte(n, wide=True) for w, n in V.wide_words().items()}


def wide_stars_c() -> list[str]:
    """MSEL_WIDE_WORDS and MSEL_WIDE_STAR (parallel: the ColdFire has no 8-byte scaled index): every lampised wide machine
    and its star byte, for mgenie.c's fill3 (a word not in them: 255, the star with no count). The types 64..95 are given
    at power-on, so their star is set there, from the machine's word"""
    star = wide_stars()
    words = sorted(star)
    return [f"#define MSEL_WIDE_KNOWN {len(words)}",
            "#define MSEL_WIDE_WORDS {" + ", ".join(f"{w:#010x}u" for w in words) + "}",
            "#define MSEL_WIDE_STAR {" + ", ".join(str(star[w]) for w in words) + "}"]


def stars(costs: dict[int, int | None]) -> set[int]:
    """the types with a star: STAR_VOICES x the cost over STAR_BUDGET, or a cost nobody has measured (None)"""
    return {ty for ty, c in costs.items() if c is None or STAR_VOICES * c > STAR_BUDGET}


def _lamp_c(kind: str, lamps, rows: list[int], star: dict[int, int] | None = None) -> list[str]:
    """a list's lamps for csrc/msel/mlamp.c: msel_KINDlamp (names), msel_KINDlamp_of[type] (its lamp, 255 none),
    msel_KINDstar[type] (STAR's byte, 0: no star); every row's type in one lamp, and the lamps in the rows' order (a
    lamp's rows together)"""
    star = star or {}
    listed = [t for t in rows if t >= 0]
    assert all(sum(t in ts for _, ts in lamps) == 1 for t in listed), (kind, listed)
    order = [_lamp_of(lamps, t) for t in listed]
    assert order == sorted(order), (kind, order)
    assert all(len(n) <= LAMP_NAME_MAX for n, _ in lamps), kind
    genies = (*_genie_types(), *WIDE_SLOTS) if kind == "m" else ()   # (item 7) in no lamp until their description
    top = max([t for _, ts in lamps for t in ts] + list(genies)) + 1
    assert top <= 255 and not set(genies) & set(listed)
    of = [_lamp_of(lamps, t) for t in range(top)]
    decl = "__attribute__((weak)) unsigned char " if kind == "m" else "static const unsigned char "
    names = "__attribute__((weak)) const char *" if kind == "m" else "static const char *const "   # (m: new_lamp)
    return [f"#define MSEL_{kind.upper()}LAMPS {len(lamps)}", f"#define MSEL_{kind.upper()}LAMP_TOP {top}",
            f"{names}msel_{kind}lamp[{len(lamps)}] = {{" + ", ".join(f'"{n}"' for n, _ in lamps) + "};",
            f"{decl}msel_{kind}lamp_of[{top}] = {{"
            + ", ".join(str(k if k >= 0 else 255) for k in of) + "};",
            # (m: writable, mgenie.c fill3 sets a wide machine's star at power-on, from MSEL_WIDE_WORDS, MSEL_WIDE_STAR)
            f"{decl if kind == 'm' else 'static const unsigned char '}msel_{kind}star[{top}] = {{"
            + ", ".join(str(star.get(ty, 0)) for ty in range(top)) + "};"]


# csrc/msel/mlamp.c's geometry (the gate's msel and insel steps read the screens by it)
LAMP_X = (2, 33)                                # the lamps' column: the cursor's bar LX0 - 1..LX1
ENTRY_X = (40, 121)                             # the entries' column: RX0 (the icon at + 1) .. RX1
LAMP_TOP, LAMP_ROWS = 12, 6


def lamp_screen(rows: list[int], lamps, at: int) -> dict:
    """what ml_draw draws for ROWS (dividers < 0) with the cursor on row AT: the cursor's lamp ("lit"), the lamps shown
    ("lamps": (lamp, y)), the cursor lamp's entries shown ("entries": (row, y)), its entry count ("shown") and the
    first one shown ("first")"""
    at = at if 0 <= at < len(rows) else 0
    while at < len(rows) and rows[at] < 0:
        at += 1
    lit = _lamp_of(lamps, rows[at]) if at < len(rows) else -1
    mine = [i for i, t in enumerate(rows) if t >= 0 and _lamp_of(lamps, t) == lit]
    first = mine.index(at) // LAMP_ROWS * LAMP_ROWS if at in mine else 0
    held = _held(rows, lamps)                    # (2.1) a lamp that holds no row is not drawn
    lfirst = (held.index(lit) if lit in held else 0) // LAMP_ROWS * LAMP_ROWS
    return {"lit": lit, "shown": len(mine), "first": first,
            "lamps": [(l_, LAMP_TOP + 8 * k) for k, l_ in enumerate(held[lfirst:lfirst + LAMP_ROWS])],
            "entries": [(i, LAMP_TOP + 8 * k) for k, i in enumerate(mine[first:first + LAMP_ROWS])]}


def lamp_jump(rows: list[int], lamps, at: int, d: int) -> int:
    """mlamp.c ml_jump: the first row of the lamp before (D < 0) / after AT's, AT when there is none"""
    j = at if at >= 0 else 0
    while j < len(rows) and rows[j] < 0:
        j += 1
    cur, held = (_lamp_of(lamps, rows[j]) if j < len(rows) else -1), _held(rows, lamps)
    ahead = [l_ for l_ in held if (l_ < cur if d < 0 else l_ > cur)]  # (2.1) a lamp that holds no row is passed
    if not ahead:
        return at
    want = ahead[-1] if d < 0 else ahead[0]
    return next(i for i, t in enumerate(rows) if t >= 0 and _lamp_of(lamps, t) == want)


def _held(rows: list[int], lamps) -> list[int]:
    """(2.1, the User 2026-12-26: "a group without anything is not a group") the lamps, in order, that hold a row of ROWS:
    mlamp.c draws, counts and reaches only these"""
    have = {_lamp_of(lamps, t) for t in rows if t >= 0}
    return [k for k in range(len(lamps)) if k in have]
