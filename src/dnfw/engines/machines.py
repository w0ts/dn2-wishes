"""Our engines in PERC's machine list (dnfw.mnm.machines, upstream's adapter and list): each with its machine
type (MACHINE SEL entry) and its builder part (docs/builder.md). BEFORE comes ahead of the Monomachine's own five
in PERC's machine index, AFTER behind them (2026-11-12: JUNO last; 2026-11-29: JUNO dropped, AFTER empty), LAST behind
FM+ (DRUM; 2026-12-04: JUNO back, after DRUM)."""

from __future__ import annotations

from .analog2 import analog2
from .drum import drum
from .drone import drone
from .juno import juno
from .plaits import plaits
from .sophie import sophie
from .tb303 import tb303

# (module, its machine type, its builder part).
# 2026-11-18 (upstream v0.59 took 18, 19, 20 for FM+ STAT, PAR, DYN; the User: never change upstream's machine ids,
# ours move to a block far from where upstream adds machines; the User, the same day: 50..55): JUNO 50, ANALOG2 51,
# DRONE 52, SOPHIE 53, TB303 54, PLAITS 55; 21..49 are upstream's to come (reserved here). PERC's slot loop tells
# ours by a range (dnfw.perc.program OURS_RANGE), the preset ENGINE filter by its rows, so nothing limits them to
# 32 (docs/design/machines/machine-types.md). No conversion: a sound saved by an earlier build on 18..23 loads as what upstream has
# there (18..20 FM+, 21..23 nothing: silent, "Removed").
# Before (v0.45 .. v0.58.x): SOPHIE 20, PLAITS 18, TB303 19; DRONE 21, ANALOG2 22 (2026-11-10); JUNO 23 (2026-11-12);
# 26..31 on the up-v059 branch for a few hours of 2026-11-18 (never in a published build)
TOP = 57                                         # 2026-12-04: JUNO back on 57 (50 stays retired)
# 2026-12-12 (the User's (A): every genie keeps its Multitone registry number): the registry's machine types end here
# (multitone registry/firmwares.txt: "machine types ... (0..62)"; Wishes' block 50..62). Every type up to it that this
# build has no machine for is reserved (dnfw.mnm.machines FREE): it loads as itself, is saved back as it came, plays
# silent (the DSP's MIDI slot) and shows "?". Past it (63..) no firmware hands out a type: stock's LOAD rule (FM TONE)
REGISTRY_TOP = 62
# 2026-12-13 (2.0 stage 3 item 7; the main session, lamps a96c4d9: md/machinedrum genie.toml [types] trx_sd = 58): the
# machine genies, each on a type of its own for good. The base has no machine on it: its DSP code comes only from a lamp
# (dnfw.waverider.loader MACHINE_GENIES), its name and page from the lamp's description (dnfw.waverider.lampdesc). With no
# lamp it stays reserved (dnfw.mnm.machines FREE: silent, "?"). 58 is TRX-SD's: a project saved with the test lamp still
# means TRX-SD when the MD lamp ships; no other machine ever takes it
GENIE_TYPES = {58: "TRX-SD"}
assert all(TOP < t <= REGISTRY_TOP for t in GENIE_TYPES)
# (2.0, the rift lamps, docs/design/dsp-load/rift-lamp.md) RIFT's ten engines, each on its Multitone registry type (line
# 4: RIFT's block; 45 and 46 are not engines). Kept for machine genies like GENIE_TYPES (a lamp's class 3 description
# may name them: MACH_GENIE_HI, lamp._desc_why), but a set of its own: GENIE_TYPES' users (dnfw.md.voice GENIES, mgenie.c's
# places) assume the MD lamp's dispatch; a RIFT genie runs through the RIFT walk (dnfw.rift.walk ENGINES, the same list)
RIFT_TYPES = {36: "FASCIA", 37: "ORGAN", 38: "SILT", 39: "LIGATURE", 40: "JUNCTION", 41: "CONTOUR", 42: "SPALL",
              43: "CONTACT", 44: "CHORUS", 47: "STRATA"}
assert all(32 <= t <= REGISTRY_TOP for t in RIFT_TYPES) and not set(RIFT_TYPES) & set(GENIE_TYPES)
# (2.0, 2026-12-18, docs/design/dsp-load/wide-types-adoption.md) the runtime slots: the machine types a track has in RAM
# while it holds a WIDE machine, a lamp's machine named by the lamp's number and its own (the stored byte 0x80..0xFE and the
# record's WTYPE). Given at power-on (csrc/sampler/lamps.c), never stored: above every stored type (0..62), positive in a
# signed byte. 63 stays unused
WIDE_FIRST, WIDE_N = 64, 32
WIDE_SLOTS = tuple(range(WIDE_FIRST, WIDE_FIRST + WIDE_N))
assert WIDE_FIRST > REGISTRY_TOP + 1 and WIDE_SLOTS[-1] <= 127
# (2.0, 2026-12-20, docs/design/dsp-load/wide-40.md) a wide machine's 40 records: frame slot -> (the stock machine whose record
# answers the slot on a wide type, that record). Each is the slot's record with stock 1.12's whole range 0..0x7f00 (0x7ffe for
# FM TONE's ratio offsets), measured in the 1.12 parameter table; slot 25 keeps WAVETONE's TUN1 (0x400..0x7c00, a tune's own).
# Machines: 0 FM TONE, 1 WAVETONE, 2 FM DRUM, 3 SWARMER. csrc via dnfw.waverider.coldfire (slot_shim, canon_valid) and
# lamps.c (MACH_WREC*): a class 4 knob names one of these records, and the knob's word is the sound's word of its slot
WIDE_RECORD_MAP = {25: (1, 238), 26: (2, 264), 27: (2, 265), 28: (2, 270), 29: (3, 295), 30: (1, 241), 31: (0, 206),
                   32: (0, 207), 33: (2, 271), 34: (2, 272), 35: (0, 212), 36: (1, 245), 37: (0, 214), 38: (1, 252),
                   39: (0, 216), 40: (1, 253), 41: (1, 254), 42: (1, 255), 43: (1, 256), 44: (1, 257), 45: (1, 258),
                   46: (0, 223), 47: (1, 260), 48: (1, 261), 49: (1, 262),
                   **{50 + k: (0, 227 + k) for k in range(8)}, **{58 + k: (0, 208 + k) for k in range(4)},
                   **{62 + k: (0, 235 + k) for k in range(3)}}
assert sorted(WIDE_RECORD_MAP) == list(range(25, 65)) and len({r for _m, r in WIDE_RECORD_MAP.values()}) == 40
# (2.0 stage 2, 2026-12-15) machines a lamp may bring on a type of the stock range: MACHINEDRUM on 5 (its code leaves the
# base for the md lamp, plugins.md 10.4). A class 2 description may name these as well as GENIE_TYPES (lamps.c mach_desc_bad)
LAMP_TYPES = {5: "MACHINEDRUM"}
assert all(1 <= t < 32 for t in LAMP_TYPES)
# (2026-12-19) every fixed type one of our lamps fills: what a description may name (lamp.py, cpage.py MACH_GENIE_HI / LO) and what
# the build declares it can play (dnfw.multitone.mtfw types_run), lamp in or not. If a lamp gets an owner number and wide types
# at its release (the RIFT lamps), its types leave these sets, and the build no longer declares them
FIXED_LAMP_TYPES = frozenset((*GENIE_TYPES, *RIFT_TYPES, *LAMP_TYPES))
BEFORE = ((sophie, 53, "MNM_SOPHIE"), (plaits, 55, "MNM_PLAITS"), (tb303, 54, "MNM_TB303"),
          (drone, 52, "MNM_DRONE"), (analog2, 51, "MNM_ANALOG2"))
# 2026-11-29 (the User: "drop JUNO"): the JUNO machine is gone (its DSP room to FX 1/3's lean swaps); its type 50 is
# retired (dnfw.mnm.machines.RETIRED): a track on it loads silent, no conversion. Its tables, the JUNO chorus send and
# the JUNO post insert stay (dnfw.engines.juno.tables, dnfw.inserts.jsend / post)
AFTER = ()
# 2026-11-20: DRUM (56, the next of ours) after FM+ (dnfw.mnm.machines), so every machine already here keeps its index
# 2026-12-04 (the User: JUNO back): JUNO on a NEW type, 57 (the next of ours; retired 50 is never reused), last, so
# every machine already here keeps its index. A track saved on 50 still loads silent (no conversion)
LAST = ((drum, 56, "MNM_DRUM"), (juno, 57, "MNM_JUNO"))
# the numbers our builds used before 2026-11-18 (docs/design/machines/machine-types.md; nothing reads them)
MOVED = {"PLAITS": (18, 55), "TB303": (19, 54), "SOPHIE": (20, 53), "DRONE": (21, 52), "ANALOG2": (22, 51),
         "JUNO": (23, 50)}                                      # (JUNO: 57 since 2026-12-04, 50 retired)


def type_of(name: str) -> int:
    """our engine NAME's machine type (PLAITS, TB303, SOPHIE, DRONE, ANALOG2, JUNO)"""
    for M, t, _p in BEFORE + AFTER + LAST:
        if M.NAME == name:
            return t
    raise KeyError(name)
