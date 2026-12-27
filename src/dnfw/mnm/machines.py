"""The Monomachine machines as PERC's voice runs them (dnfw.md.voice): the four steps every
machine there has (host, init, trig, render), around each machine module's own
(docs/design/md-mnm/mnm.md).

- host: the eight 14-bit inputs (knob << 7) -> W[1..8], each knob / 128 (the Monomachine's
  parameter word, knob << 16, as a Q23 fraction);
- render: the machine's own pitch (`pitch`, from VW pitch), then two of its 16-frame blocks
  into the stream at OUT0.

The five machines ported from the Monomachine's own DSP code (SID 6581, DPRO-WAVE, DPRO-DDRW,
DPRO-DENS, VO-6; types 6, 7, 14, 15, 16) were removed on 2026-11-08 to make room for PLAITS and
the 303, and came back on 2026-11-11 (the User: LZMA gave the USB image room). They render after
the Monomachine kernel's pitch words (`_pitch`, theirs only):

F = note x 2048 / 12 + TUNE x 683 / 128 (TUNE 64: in tune), 0..0x5800; A = 2^(F / 2048) x
0x1D22A / 2^14 (the kernel's exp table and scaling, in float); pre, the previous slot's F
(PRCH, MSRC). Their tables come from the User's Monomachine OS (dnfw.mnm.tables, dnfw.mnm.rom).
"""

from __future__ import annotations

from . import core as C
from . import ddrw, dens, fm, sid, vo6, wave
from ..engines import machines as _ours    # our engines (src/dnfw/engines): their modules, types and parts
from ..md import core as K
from ..perc.dsl import Prog
from ..builder import selection as _sel

# in the order of PERC's machine index (dnfw.perc.program MNM_TYPES): the Monomachine's own five
# after the others (2026-11-11), so every machine already here keeps its index
_MNM_OS = ((sid, 6, "MNM_SID"), (wave, 6, "MNM_DPRO_WAVE"), (ddrw, 6, "MNM_DPRO_DDRW"), (dens, 6, "MNM_DPRO_DENS"),
           (vo6, 6, "MNM_VO6"))
# v0.59 (upstream): the Monomachine's FM+ STAT, PAR, DYN, each its own machine type as upstream numbers them (18, 19,
# 20: the User, never change upstream's machine ids), after JUNO so every machine already here keeps its index
_FM = ((fm.Stat, 18, "MNM_FMSTAT"), (fm.Par, 19, "MNM_FMPAR"), (fm.Dyn, 20, "MNM_FMDYN"))
_ALL = _ours.BEFORE + _MNM_OS + _ours.AFTER + _FM + _ours.LAST   # 2026-11-20: DRUM last
ALL_MODULES = tuple(M for M, _t, _p in _ALL)
# their types: ALL_TYPE_SLOTS below (53, 55, 54, 52, 51, 6, 6, 6, 6, 6, 50, 18, 19, 20; 2026-11-18: ours at 50..55,
# dnfw.engines.machines); 2026-11-12: JUNO last, so every machine already here keeps its index
# the builder (docs/builder.md): a machine left out of this build is emitted nowhere and its type
# is RESERVED below
PART = {M.NAME: part for M, _t, part in _ALL}
MODULES = tuple(M for M in ALL_MODULES if _sel.on(PART[M.NAME]))
# the Monomachine's own machines (the kernel's pitch words F, A, pre: `_pitch`)
MNM_OS_NAMES = ("SID 6581", "DPRO-WAVE", "DPRO-DDRW", "DPRO-DENS", "VO-6")
# v0.59: FM+ (its own types, not MONOMACHINE's engines) reads the kernel's pitch words too
FM_NAMES = ("FM+STAT", "FM+PAR", "FM+DYN")
KERNEL_NAMES = MNM_OS_NAMES + FM_NAMES
F_TOP = 0x5800


def _host(p: Prog, L: K.Layout) -> None:
    for k in range(8):
        K.inp(p, 0, k)
        p.lsh(0, 0, -7)
        p.iconst(12, -7)
        p.float_(0, 0, 12)
        K.ws(p, C.P0 + k, 0)


# v0.56 (owner, 2026-11-15: "time in ddrw is not working ... BR1 and BR2 controls are 99%
# inaudible"; docs/design/md-mnm/ddrw-fix.md). The Monomachine's DDRW model (ddrw.py) and its references are
# untouched: the DN2's host maps its knobs on the way in.
DDRW_BR = (4, 6)                    # BR1, BR2
DDRW_FADE = 6000.0 / (127 * 127)    # TIME 127: the fade over about 6,000 half-renders (2 s)
DDRW_RATE = 0x21D10 / 2.0 ** 23 * 2048.0   # ddrw._half's fade rate a half-render at g = 1, x (TIME + 1)


def _host_ddrw(p: Prog, L: K.Layout) -> None:
    """BR 1..127 -> the table's 64..127 (9 bits down to 3: the whole turn heard; 0 stays clean,
    the Monomachine's 15 bits); TIME -> the glide word g = (TIME + 1) / (RATE (1 + c TIME^2)), so
    the fade lasts 1 + c TIME^2 half-renders (TIME 16: ~30 ms, 64: ~0.5 s, 127: ~2 s), and 0 is
    the model's own instant change. Clobbers R0-R3, R12-R15, I12."""
    from ..perc import machines as PM
    for k in range(8):
        K.inp(p, 0, k)
        p.lsh(0, 0, -7)                         # 0..127
        if k in DDRW_BR:
            p.lsh(1, 0, 6)
            p.iop(1, 1, "-", 0)                 # 63 x
            p.iconst(12, 63)
            p.iop(1, 12, "+", 1)
            p.lsh(1, 1, -7)                     # (63 x + 63) >> 7: 0..63
            p.iconst(12, 64)
            p.iop(1, 12, "+", 1)
            p.ifz(0, "NE", lambda: p.ipass(0, 1))
        p.iconst(12, -7)
        p.float_(0, 0, 12)
        K.ws(p, C.P0 + k, 0)
    W = L.mnm.W
    K.inp(p, 0, 3)
    p.lsh(0, 0, -7)                             # TIME
    p.iconst(12, 0)
    p.float_(1, 0, 12)                          # t
    p.fop(2, 1, "*", 1)
    p.fconst(12, DDRW_FADE)
    p.fop(2, 2, "*", 12)
    p.fconst(12, 1.0)
    p.fop(2, 2, "+", 12)                        # 1 + c t^2
    p.fconst(12, DDRW_RATE)
    p.fop(2, 2, "*", 12)
    PM.recip(p, 3, 2)
    p.fconst(12, 1.0)
    p.fop(1, 1, "+", 12)                        # t + 1
    p.fop(3, 3, "*", 1)                         # g
    p.fconst(12, 0.0)
    p.ifz(0, "EQ", lambda: p.fpass(3, 12))      # TIME 0: the model's own (g unused there)
    p.st(W["gl"], 3)


# v0.26: semitones added to the DN2's note, so each machine's note 60 is 261.6 Hz as the
# DN2's own: on the Monomachine, for the same pitch, DPRO-WAVE sounds an octave under SID,
# DDRW, DENS and VO-6
TRANSPOSE = {"DPRO-WAVE": 12}


def _pitch(p: Prog, L: K.Layout, transpose: int = 0) -> None:
    """VW F, A and pre from VW pitch and TUNE (the Monomachine kernel's, for its own machines:
    28eb110's parent, unchanged). Clobbers R0-R3, R12-R15, I1, I12."""
    from ..perc import machines as PM
    C.vw(p, 1, "pitch")
    if transpose:
        p.fconst(12, float(transpose))
        p.fop(1, 1, "+", 12)
    p.fconst(12, 2048.0 / 12.0)
    p.fop(1, 1, "*", 12)
    C.knob(p, 2, 7)
    p.iconst(12, 0)
    p.float_(2, 2, 12)
    p.fconst(12, 683.0 / 128.0)
    p.fop(2, 2, "*", 12)
    p.trunc(2, 2)
    p.iconst(12, 0)
    p.float_(2, 2, 12)
    p.fop(1, 1, "+", 2)
    p.fconst(12, 0.0)
    p.fop(1, 1, "MAX", 12)
    p.fconst(12, float(F_TOP))
    p.fop(1, 1, "MIN", 12)
    p.trunc(1, 1)
    C.vws(p, "F", 1)
    p.iconst(12, 0)
    p.float_(1, 1, 12)
    p.fconst(12, 1.0 / 2048.0)
    p.fop(1, 1, "*", 12)
    PM.exp2(p, L.mnm.perc, 1, 1)
    p.fconst(12, 0x1D22A / 2.0 ** 14)
    p.fop(1, 1, "*", 12)
    C.vws(p, "A", 1)
    # the previous slot's F (slot 15's for slot 0): PRCH, MSRC
    p.ld(1, L.C["mdb"])
    p.iconst(12, -K.MD_STRIDE)
    p.iop(1, 12, "+", 1)
    p.iconst(12, L.state)
    p.if_(1, "LT", 12, lambda: (p.iconst(12, 16 * K.MD_STRIDE), p.iop(1, 12, "+", 1)), kind="i")
    p.seti(1, 1)
    p.ldi(2, C.VW["F"], 1)
    C.vws(p, "pre", 2)


def _render(M):
    def render(p: Prog, L: K.Layout) -> None:
        mL = L.mnm
        # I4 is the caller's (the slot's output: dnfw.md.voice.advance keeps I3, I4); the
        # halves below walk their own (v0.26 WIP wrote the voice's output over its words)
        p.e("R0 = I4;")
        if p.run:
            p.r[0] = p.i[4]
        p.st(mL.W["i4s"], 0)
        if M.NAME in KERNEL_NAMES:              # the Monomachine's own machines (v0.59: FM+ too) read F, A, pre
            _pitch(p, L, TRANSPOSE.get(M.NAME, 0))
        M.pitch(p, mL)
        if hasattr(M, "live_coefs"):          # 2026-11-20 (live knobs): note-start knobs at a trig and on its turn
            from ..md import voice as MDV
            MDV.live(p, lambda: M.live_coefs(p, mL))
        p.iconst(0, 0)
        p.st(mL.W["half"], 0)

        def one():                              # (2026-11-20, CLAP and the cymbals' room: the same I4 and half
            p.ld(2, mL.W["half"])               # count, two instructions fewer a machine)
            p.lsh(2, 2, 6)                      # 16 floats a half
            p.iconst(12, 4 * K.OUT0)
            p.iop(2, 12, "+", 2)
            p.ld(12, L.C["mdb"])
            p.iop(1, 12, "+", 2)
            p.seti(4, 1)
            M.half(p, mL)
            p.ld(2, mL.W["half"])
            p.iconst(12, 1)
            p.iop(2, 12, "+", 2)
            p.st(mL.W["half"], 2)
        p.loop(mL.W["tmp"], 2, one)
        p.ld(0, mL.W["i4s"])
        p.seti(4, 0)
    return render


def _pad8(t, fill):
    """page 2's eight places (the eighth, PERC's TYPE record, unused by a Monomachine machine)"""
    return tuple(t) + (fill,) * (8 - len(t))


def _knobs(d):
    """page 2's starts as knobs 0..127 (a module may give them as 0..1)"""
    return tuple(int(round(x * 127)) if isinstance(x, float) else int(x) for x in d)


def _adapter(M):
    return type(M.NAME.replace(" ", "").replace("-", ""), (), {
        "NAME": M.NAME, "ID": M.ID, "PNAMES": M.PNAMES, "MNM": M,
        # 2026-11-09: a second page (PERC's page-2 records; dnfw.waverider.pages.MNM_PAGE2)
        **({"PNAMES2": _pad8(M.PNAMES2, "---"), "DEFAULTS2": _pad8(_knobs(M.DEFAULTS2), 0)}
           if hasattr(M, "PNAMES2") else {}),
        # 2026-11-11: a third page (dnfw.perc.machines.P3_RECS; dnfw.waverider.pages.MNM_PAGE3)
        **({"PNAMES3": _pad8(M.PNAMES3, "---"), "DEFAULTS3": _pad8(_knobs(M.DEFAULTS3), 0)}
           if hasattr(M, "PNAMES3") else {}),
        # 2026-11-11: where each control is drawn (dnfw.waverider.pages mnm_order)
        **({"LAYOUT": M.LAYOUT} if hasattr(M, "LAYOUT") else {}),
        "host": staticmethod(_host_ddrw if M is ddrw else _host),
        "init": staticmethod(lambda p, L, M=M: M.init(p, L.mnm)),
        "trig": staticmethod(lambda p, L, M=M: M.trig(p, L.mnm)),
        "render": staticmethod(_render(M)),
    })


MACHINES = tuple(_adapter(M) for M in MODULES)
NAMES = tuple(M.NAME for M in MACHINES)
DEFAULTS = {M.NAME: M.DEFAULTS for M in MODULES}

# each voice's machine type (MACHINE SEL entry), in MODULES order. One table for the ColdFire
# (dnfw.waverider.coldfire, pages), the DSP's lookup (dnfw.waverider.dsp) and PERC's voice
# (dnfw.perc.program).
# v0.45 (2026-11-09, the User: keep upstream dn2mk2's numbers): BOUNCE is upstream's type 17, so
# SOPHIE moved 17 -> 20; PLAITS and TB303 keep 18 and 19.
# 2026-11-11 (the User: "i think one mono machine makes sense. and we should have uniformity about where we put
# the sub engine knob. so that it is logical and aligned with machinedrum"): the Monomachine's five ports are ONE
# machine, MONOMACHINE, on type 6 (SID's); its engine (SID 6581, DPRO-WAVE, DPRO-DDRW, DPRO-DENS, VO-6) is chosen
# by page 1 knob H (ENGN, the list popup with tags, as MACHINEDRUM's TYPE), the engine's first seven controls on
# A..G, its eighth (TUNE) on page 2 H (MACHINEDRUM's eighth's place). On the DSP each engine stays its own PERC
# voice (its index here), chosen by ENGN as PERC's TYPE chooses a Machinedrum machine (dnfw.perc.program). Types 7,
# 14, 15, 16 (the four engines' own until then) are reserved, never reused (RETIRED).
MONO_NAME = "MONOMACHINE"
MONO_TYPE = 6
MONO_ENGN = "ENGN"                       # the engine's control
MONO_ENGINE_K = 7                        # its place: page 1 H (PERC's eighth record, PD1: 0..100)
MONO_TUNE_J = 15                         # the engine's eighth (TUNE): page 2 H (PERC's TYPE record, 0..127)
ALL_TYPE_SLOTS = tuple(t for _M, t, _p in _ALL)          # ours (dnfw.engines.machines), 6: MONOMACHINE's five
# the four engines' former types (2026-11-11): a project's track on one stays there, silent, its page empty
RETIRED = {7: "DPRO-WAVE", 14: "DPRO-DDRW", 15: "DPRO-DENS", 16: "VO-6", 50: "JUNO"}   # (50: 2026-11-29, dropped)
TYPE_SLOTS = tuple(t for M, t in zip(ALL_MODULES, ALL_TYPE_SLOTS) if M in MODULES)   # each voice's type
TYPES = TYPE_SLOTS[:len(MACHINES)]       # per voice (NAMES' order): MONOMACHINE's engines all MONO_TYPE
MACHINE_TYPES = tuple(dict.fromkeys(TYPES))   # each machine type once
# MONOMACHINE's engines in this build (ENGN's choices, in this order): consecutive voices from MONO_FIRST
MONO_ENGINES = tuple(n for n in MNM_OS_NAMES if n in NAMES)
MONO_FIRST = NAMES.index(MONO_ENGINES[0]) if MONO_ENGINES else -1
assert all(NAMES.index(n) == MONO_FIRST + e for e, n in enumerate(MONO_ENGINES))
assert all((t == MONO_TYPE) == (n in MNM_OS_NAMES) for t, n in zip(TYPES, NAMES))
# ENGN's choices by name (4 characters: the page's choice box) and their tags (the list popup's, 11 at most)
MONO_CHOICES = {"SID 6581": "SID", "DPRO-WAVE": "WAVE", "DPRO-DDRW": "DDRW", "DPRO-DENS": "DENS", "VO-6": "VO-6"}
MONO_TAGS = {"SID 6581": "SID CHIP", "DPRO-WAVE": "32 WAVES", "DPRO-DDRW": "WAVE XFADE",
             "DPRO-DENS": "4-OSC CHORD", "VO-6": "FORMANTS"}


def mono_engine_of_knob(knob: int) -> int:
    """ENGN's knob (0..127) -> the engine, as the page reads a choice: (knob x n) >> 7"""
    return (knob * len(MONO_ENGINES)) >> 7


def mono_knob(e: int) -> int:
    """the knob in the middle of engine E's span (where MACHINE SEL and an engine change put ENGN)"""
    n = len(MONO_ENGINES)
    k = ((2 * e + 1) * 128) // (2 * n)
    assert mono_engine_of_knob(k) == e
    return k


# MACHINE SEL's order (dnfw.waverider.coldfire LIST_NEW): MONOMACHINE first (as the five were before their
# removal, SOPHIE after them), then FM+ (v0.59: after VO-6 in upstream's list, so after the machine VO-6 is an engine
# of here), then the others in TYPES' order
FM_TYPES = tuple(t for t, n in zip(TYPES, NAMES) if n in FM_NAMES)
LIST_TYPES = (((MONO_TYPE,) if MONO_ENGINES else ()) + FM_TYPES
              + tuple(t for t in MACHINE_TYPES if t != MONO_TYPE and t not in FM_TYPES))
# the machines this build leaves out (dnfw.builder): their types are reserved, never reused, so
# every other machine keeps its number and a project's track on one stays on it (silent, its
# page empty). None in the full build; MONOMACHINE's four retired types always.
LEFT_OUT = {t: (MONO_NAME if t == MONO_TYPE else M.NAME)
            for M, t in zip(ALL_MODULES, ALL_TYPE_SLOTS) if t not in TYPES}
from ..sampler import machines as _smp  # noqa: E402
# 2026-11-18: the types between upstream's machines and our block (dnfw.engines.machines: 21..49 today),
# and (2026-12-12) every free type up to the registry's last (REGISTRY_TOP, 62: another member's genie, a Wishes one
# to come), no machine on them: reserved as a removed machine's (silent, "Removed", never listed), so every type up to ours has
# its row (dnfw.waverider.coldfire) and a sound saved on one (our 21..23 before 2026-11-18) loads silent
FREE = {t: "FREE" for t in range(MONO_TYPE, _ours.REGISTRY_TOP + 1)
        if t not in ALL_TYPE_SLOTS and t not in RETIRED and t not in _smp.TYPES and t != _smp.BOUNCE_TYPE}
RESERVED = {**LEFT_OUT, **RETIRED, **FREE}
assert not set(RESERVED) & set(TYPES)
assert all(TYPES.count(t) == 1 for t in MACHINE_TYPES if t != MONO_TYPE), "two machines of ours on one type"
assert max(ALL_TYPE_SLOTS) <= _ours.TOP <= _ours.REGISTRY_TOP < 126, "the stored-sound LOAD's bound, TOP + 2, is a moveq (dnfw.waverider.coldfire)"
assert not set(_smp.TYPES) & (set(TYPES) | set(RESERVED)), "a machine type of ours is a sample machine's (v0.44 BOUNCE: 17)"
# The one-voice rule (csrc/sampler/rec.c vc_one_voice, generated as wr_gen.h vc_one_voice_type; the gate's voices1 run C):
# a track switched to one of these types from any other kind starts on VOICES 1, and leaving them gives back the VOICES it had.
# v0.78 (owner, 2026-11-28/29): PERC (MACHINEDRUM, 5), SLICE and the Monomachine machines. 2.1 (the User, 2026-12-26:
# "single voice makes sense for drums, tb-303, plaits, sophie and drone, but not for juno and analog"): MACHINEDRUM, SLICE,
# MONOMACHINE, FM+ (STAT, PAR, DYN) and the Wishes DRUM, TB-303, PLAITS, SOPHIE and DRONE engines. Nothing else: not ANALOG
# 2, JUNO, RIFT's machines, TRX-SD, the wide (lamp) machines, nor any reserved type (until 2.1 the rule asked mnm_index,
# which answers every reserved place and wide type too: RIFT on the DN2 started on one voice)
ONE_VOICE_ENGINES = (_ours.drum, _ours.tb303, _ours.plaits, _ours.sophie, _ours.drone)
ONE_VOICE_TYPES = frozenset(
    {next(t for t, n in _ours.LAMP_TYPES.items() if n == "MACHINEDRUM"), _smp.TYPE_OF["SLICE"]}
    | ({MONO_TYPE} & set(TYPES)) | set(FM_TYPES)
    | {t for M, t, _p in _ALL if M in ONE_VOICE_ENGINES and t in TYPES})
assert not ONE_VOICE_TYPES & set(RESERVED) and all(t < _ours.WIDE_FIRST for t in ONE_VOICE_TYPES)
# MACHINE SEL's names (long, short), as the DN2 lists its own
LIST_NAMES = {"SOPHIE": ("Sophie", "SOP"), "PLAITS": ("Plaits", "PLT"), "TB303": ("TB-303", "303"),
              "DRONE": ("Drone", "DRN"), "ANALOG2": ("Analog 2", "AN2"), "JUNO": ("Juno", "JNO"),
              "DRUM": ("Drum", "DRM"),
              MONO_NAME: ("Monomachine", "MNM"),
              # v0.59 (upstream's names)
              "FM+STAT": ("FM+ Stat", "FMS"), "FM+PAR": ("FM+ Par", "FMP"), "FM+DYN": ("FM+ Dyn", "FMD")}
REMOVED_NAMES = ("?", "?")               # a reserved type's name (MACHINE SEL never lists it; the track box
                                         # shows it): a genie this build has not (2026-12-12; "Removed" before)


class Removed:
    """A reserved type's place in the ColdFire's tables (no DSP code): eight unused controls."""
    NAME, PNAMES, DEFAULTS = "REMOVED", ("---",) * 8, (0,) * 8


def _mono_place(name: str):
    """MONOMACHINE on engine NAME as the ColdFire's tables hold a machine: the engine's controls (its NAME: its
    choices, widgets, units and long names are the engine's), ENGN on page 1 H, the engine's TUNE on page 2 H"""
    V = MACHINES[NAMES.index(name)]
    e = MONO_ENGINES.index(name)
    d = DEFAULTS[name]
    assert V.PNAMES[7] == "TUNE", name
    return type("Mono" + V.__name__, (), {
        "NAME": name, "HOST": MONO_NAME, "ENGINE": e, "ID": V.ID, "MNM": V.MNM,
        "PNAMES": tuple(V.PNAMES[:7]) + (MONO_ENGN,),
        "PNAMES2": ("---",) * 7 + (V.PNAMES[7],),
        "DEFAULTS": tuple(d[:7]) + (mono_knob(e),),
        "DEFAULTS2": (0,) * 7 + (d[7],),
    })


MONO_PLACES = tuple(_mono_place(n) for n in MONO_ENGINES)


# 2026-11-20 (the User: "own page per type"): the TABLE OF HOSTS. A host is a machine type whose page is one of
# several places, picked by one of its controls (SEL, at control J: page 1 H on both): MONOMACHINE by ENGN (each
# engine its own PERC voice on the DSP), DRUM by TYPE (one DSP voice that reads TYPE itself; its places are the
# ColdFire's alone). Each place has its own names, choices, units and start values (its NAME keys them); the
# host's first place is its type's, the others come after every type's (CF_EXTRA). The ColdFire reads every table at
# the place the SEL word picks (pages' mnm_live), and a SEL turned to another place writes that place's start
# (csrc/sampler/rec.c mono_poll), as MACHINE SEL writes the first place's.
class Host:
    def __init__(self, name: str, type_: int, sel: str, j: int, places: tuple, knob):
        self.NAME, self.TYPE, self.SEL, self.J, self.PLACES = name, type_, sel, j, places
        self.knob = knob                         # place e -> the SEL knob in the middle of its span (its start)
        assert all(P.HOST == name and P.PNAMES[j] == sel and P.DEFAULTS[j] == knob(e) for e, P in enumerate(places))


def _drum_place(P):
    """DRUM's type place (dnfw.engines.drum.drum PLACES) as the ColdFire's tables hold a machine: page 2's eight
    (PERC's seven page-2 records, then the TYPE record: unused) padded as _adapter pads a machine's"""
    return type("Place" + P.__name__, (), {
        "NAME": P.NAME, "HOST": P.HOST, "ENGINE": P.TYPE, "PNAMES": tuple(P.PNAMES), "DEFAULTS": tuple(P.DEFAULTS),
        "PNAMES2": _pad8(P.PNAMES2, "---"), "DEFAULTS2": _pad8(_knobs(P.DEFAULTS2), 0),
    })


def _hosts() -> tuple:
    out = []
    if MONO_ENGINES:
        out.append(Host(MONO_NAME, MONO_TYPE, MONO_ENGN, MONO_ENGINE_K, MONO_PLACES, mono_knob))
    if _ours.drum.NAME in NAMES:
        D = _ours.drum
        out.append(Host(D.NAME, TYPES[NAMES.index(D.NAME)], D.PNAMES[D.TYPE_K], D.TYPE_K,
                        tuple(_drum_place(P) for P in D.PLACES), D.type_knob))
    return tuple(out)


HOSTS = _hosts()                                 # MONOMACHINE first: its places keep their indices
HOST_BY_NAME = {h.NAME: h for h in HOSTS}
HOST_BY_TYPE = {h.TYPE: h for h in HOSTS}

# the ColdFire's Monomachine places, one per type 6, 7, 14.. in type order (its page code turns a
# type into this index by arithmetic: dnfw.waverider.pages is_wr): the live machines and the
# reserved types' placeholders; a host's is its first place's
CF_TYPES = tuple(sorted(set(TYPES) | set(RESERVED)))
CF_MACHINES = tuple(HOST_BY_TYPE[t].PLACES[0] if t in HOST_BY_TYPE else MACHINES[TYPES.index(t)] if t in TYPES
                    else Removed for t in CF_TYPES)
CF_LIST_NAMES = tuple(LIST_NAMES[getattr(M, "HOST", M.NAME)] if M is not Removed else REMOVED_NAMES
                      for M in CF_MACHINES)
CF_DEFAULTS = tuple(M.DEFAULTS if hasattr(M, "HOST") else DEFAULTS.get(M.NAME, Removed.DEFAULTS)
                    for M in CF_MACHINES)
# 2026-11-11: MONOMACHINE's other engines' places, after the types' (no kind reaches them: the page code picks one
# by ENGN, dnfw.waverider.pages MNM_MONO); 2026-11-20: then DRUM's other types' (by TYPE). CF_ALL every place, the
# page code's tables
CF_EXTRA = tuple(P for h in HOSTS for P in h.PLACES[1:])
CF_ALL = CF_MACHINES + CF_EXTRA
CF_ALL_LIST_NAMES = CF_LIST_NAMES + tuple(LIST_NAMES[M.HOST] for M in CF_EXTRA)
CF_ALL_DEFAULTS = CF_DEFAULTS + tuple(M.DEFAULTS for M in CF_EXTRA)
# each host's places, in its SEL's order: its type's, then its others' after the types'
CF_HOST_PLACES = {h.NAME: (CF_TYPES.index(h.TYPE),) + tuple(CF_ALL.index(P) for P in h.PLACES[1:]) for h in HOSTS}
assert all(CF_ALL[i] is P for h in HOSTS for i, P in zip(CF_HOST_PLACES[h.NAME], h.PLACES))
# each engine's place, in ENGN's order (none without MONOMACHINE in this build)
CF_MONO = CF_TYPES.index(MONO_TYPE) if MONO_ENGINES else -1
CF_MONO_PLACES = CF_HOST_PLACES.get(MONO_NAME, ())
