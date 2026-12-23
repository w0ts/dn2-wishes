"""(ours, 2.0 rift lamps) RIFT's ten engines as class 3 machine descriptions (plugins.md 10.9 #6): per engine its type,
a name (6 characters at most), RIFT's short name, and its knobs in RIFT's page order, each (label of 4 characters at
most, default knob value 0..127, record). Read from RIFT's own machines modules, so an old RIFT project opens on the
same records. Plain data: dnfw.waverider.lampdesc (claude/lamp-cf) packs it (MachineDesc3, Knob3).

Known differences from RIFT's own page (rift-lamp.md, known issues): labels are cut to 4 characters (SHORT_LABELS);
each knob carries its record's top and a choice's names (class 3 v2, main's OK 2026-12-15; the packer may cut names
of 7 characters). The sound is RIFT's either way: the DSP reads the same records.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass

ENGINES = ("fascia", "organ", "silt", "ligature", "junction", "contour", "spall", "contact", "chorus", "strata")
NAMES = {"fascia": "FASCIA", "organ": "ORGAN", "silt": "SILT", "ligature": "LIGATR", "junction": "JUNCTN",
         "contour": "CONTUR", "spall": "SPALL", "contact": "CONTCT", "chorus": "CHORUS", "strata": "STRATA"}
# (2026-12-18; a first drawing, for the User's OK) MACHINE SEL's 7 x 5 icon of each machine, carried in its lamp's
# description: the base holds none. The list shows the whole names (dnfw.engines.machines RIFT_TYPES); NAMES above is
# the description's six-character field
ICONS = {
    "fascia": ["#.#.#.#", "#.#.#.#", "#######", "#.#.#.#", "#.#.#.#"],      # strings over a bridge
    "organ": ["#......", "#.#....", "#.#.#..", "#.#.#.#", "#######"],       # pipes on their chest
    "silt": ["#..#..#", "..#..#.", ".#.#.#.", "#.#.#.#", ".#####."],        # grains settling
    "ligature": ["##.....", "###....", "...#...", "....###", ".....##"],    # two blocks, a wire
    "junction": ["#.....#", ".#...#.", "..###..", ".#...#.", "#.....#"],    # four arms meet
    "contour": ["..###..", ".#...#.", "#..#..#", ".#...#.", "..###.."],     # a hill's lines from above
    "spall": ["#...#..", "..#....", "#....#.", "...#...", ".#....#"],       # particles
    "contact": ["#.....#", "##...##", "###.###", "##...##", "#.....#"],     # two points about to touch
    "chorus": [".#...#.", "#.#.#.#", ".......", ".#...#.", "#.#.#.#"],      # one wave twice
    "strata": ["#######", ".......", "##.####", ".......", "####.##"],      # layers
}
LABEL_MAX = 4
# RIFT's labels over 4 characters -> ours (the rest are RIFT's own)
SHORT_LABELS = {"MORPH": "MRPH", "SHIFT": "SHFT", "RATIO": "RATO", "CHIFF": "CHIF", "SPEECH": "SPCH", "SPREAD": "SPRD",
                "TRATE": "TRAT", "CELESTE": "CELE", "GRAIN": "GRAN", "PRESS": "PRES", "SPEED": "SPED", "ROSIN": "ROSN",
                "SCRAP": "SCRP", "VOICES": "VOIC", "DRIFT": "DRFT", "GLISS": "GLIS", "ROUGH": "RUFF", "SHAPE": "SHAP",
                "PATCH": "PTCH", "LAYER": "LAYR", "PITCH": "PTCH", "QNTY": "QNTY", "S10A": "S10A", "S10B": "S10B",
                "S11A": "S11A", "S11B": "S11B", "S12A": "S12A", "S12B": "S12B", "CELST": "CELE", "DRIVE": "DRIV", "LEVEL": "LEVL",
                "VOICE": "VOIC"}


@dataclass(frozen=True)
class Knob:
    label: str
    default: int                # RIFT's knob value 0..127 (a choice: its option is min((k c) >> 7, c - 1))
    record: int
    top: int                    # the record's range RIFT reads, 0..top, shown as 0..127 (fascia.machines.knob)
    choices: tuple[str, ...]    # a choice knob's names, RIFT's (empty: a plain knob)


@dataclass(frozen=True)
class Desc:
    engine: str
    type: int
    name: str
    short: str
    knobs: tuple[Knob, ...]
    icon: tuple[int, ...]       # 5 rows, 7 bits each, the left column bit 6


def _label(raw: str) -> str:
    out = SHORT_LABELS.get(raw, raw)
    if len(out) > LABEL_MAX:
        raise ValueError(f"RIFT label {raw!r} has no 4-character form in SHORT_LABELS")
    return out


def _default(M, c: str, words: dict[str, int]) -> int:
    """the knob value whose record word is the one RIFT's MACHINE SEL writes (M.default_words: DEFAULTS or
    KNOB_DEFAULTS, a choice at its option's middle knob value)"""
    ks = [k for k in range(128) if M.word_of(c, k) == words[c]]
    if not ks:
        raise ValueError(f"{M.__name__}: no knob value gives {c}'s default word {words[c]:#x}")
    own = {**getattr(M, "KNOB_DEFAULTS", {}), **getattr(M, "DEFAULTS", {})}.get(c)
    return own if own in ks else ks[0]          # RIFT's own number when it gives that word


def _names(names) -> tuple[str, ...]:
    """a choice's names for class 3 v2 (2..32 names of 7 characters at most); a one-name choice (CONTACT's EXC, BODY)
    is a plain knob"""
    out = tuple(names)
    if len(out) < 2:
        return ()
    if len(out) > 32 or any(not 1 <= len(n) <= 7 for n in out):
        raise ValueError(f"choice names {out!r}: 2..32 names of 1..7 characters")
    return out


def describe(engine: str) -> Desc:
    from .fascia import machines as FM
    M = importlib.import_module(f".{engine}.machines", __package__)
    rides = getattr(M, "RIDES", None) or {c: c for c in M.CONTROLS}
    labels = getattr(M, "LABELS", {c: c for c in M.CONTROLS})
    words = M.default_words()
    choices = {**getattr(M, "CHOICES", {}), **({"PATCH": M.PATCH_NAMES} if engine == "ligature" else {})}
    #     (LIGATURE's PATCH: RIFT shows the project's wiring 1..128; here it picks a factory patch, (k 13) >> 7: genie.wired)
    knobs = tuple(Knob(_label(labels.get(c, c)), _default(M, c, words), FM.SLOTS[rides[c]][0], FM.SLOTS[rides[c]][3],
                       _names(choices.get(c, ()))) for c in M.CONTROLS)
    if len({k.record for k in knobs}) != len(knobs):
        raise ValueError(f"{engine}: a record named twice")
    icon = tuple(int(row.replace("#", "1").replace(".", "0"), 2) for row in ICONS[engine])
    return Desc(engine, M.TYPE, NAMES[engine], M.SHORT, knobs, icon)


def all_descs() -> tuple[Desc, ...]:
    return tuple(describe(e) for e in ENGINES)


def machine3(d: Desc):
    """D as the class 3 description a lamp carries (dnfw.waverider.lampdesc MachineDesc3)"""
    from ..waverider import lampdesc as LDS
    return LDS.MachineDesc3(d.type, d.name, d.short,
                            tuple(LDS.Knob3(k.label, k.default, k.record, k.top, k.choices) for k in d.knobs), icon=d.icon)
