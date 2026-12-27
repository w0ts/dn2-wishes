"""What a RIFT voice asks the frame guard for in the block its note is struck: cycles on the DN2 (2.1, 2026-12-25).

Each ask is the dearest strike of the machine's worst setting (src/dnfw/load/worst_settings.json, the entry named here: the host model,
its tables in DDR), x what the DN2 took over the model for the same machine (the guard-off run, kits BENCH 6 and 7, the DN2 strike a voice
over the model's of the same panel and note, at least 1: the DN2 takes no fewer cycles than instructions), x MARGIN. Until 2.1.0-rc2 the
asks were the SHARC runner's dearest strikes from before the 12-25 speed work, x 1.04: two to four times what the voices now take.

A strike refused is better than one cut (JUNCTION, SILT and FASCIA stop themselves in their strike block); an ask too high costs notes.
JUNCTION asks by its panel (PARTS), as FASCIA does (fascia_room.py).

Unmeasured on the DN2, so kept as they were: CHORUS (KEPT). SPALL and CONTACT ask FLOOR, as every machine whose ask comes under it. A wide
runtime slot asks FLOOR: the walk cannot tell its machine.
"""
from __future__ import annotations

from .junction import machines as JM

FLOOR = 30_000                     # the least any of them asks (DN2-Rift's LIGHT_FLOOR)
MARGIN = 1.15                      # (the User's 15 %, 2026-12-25)
# type: (the dearest strike of the entry's worst setting, host model cycles; the DN2's cycles / the model's; its worst_settings.json entry)
# [M, the DN2 guard-off build 3635ae84, 2026-12-25: strike a voice, the higher of UNISON and staggered notes, over the model at the kit's panel]
MACHINES = {
    37: (27_687, 1.0, "ORGAN"),        # DN2 24,373 / model 26,803 (0.91, taken as 1): every rank on, its dearest at notes 94 to 100
    38: (48_319, 1.44, "SILT"),        # DN2 57,024 / 39,594
    39: (19_363, 1.218, "LIGATURE"),   # DN2 22,672 / 18,615
    41: (21_758, 1.109, "CONTOUR"),    # DN2 22,157 / 19,982
    47: (14_961, 1.5, "STRATA"),       # DN2 22,438 / 14,957
}
KEPT = {44: 71_000}                # CHORUS: its 2.1.0-rc2 ask (the runner's 62,050 x 1.1 x 1.04); not measured on the DN2 yet
# JUNCTION by its panel: the TYPE record (0..120) a drum starts at, its name, the DN2's cycles / the model's (at least 1), and in thousands of
# the DN2's cycles the ask with none of PARTS on, then what each part adds. Fitted on the host model, 2026-12-25: per drum its worst settings
# (worst_settings.json "JUNCTION <drum>"), the step's DRUM_PANELS one, its defaults and ten at random, each with every set of PARTS on and off
# (16 sets): every set's ask covers its dearest strike x the factor x MARGIN. Factors [M, the guard-off run]: CYMBAL 40,497 / 42,308, CLAP
# 37,406 / 36,497, SNARE 32,491 / 33,325, HAT 27,037 / 32,216, TOM 29,958 / 28,748; KICK not measured: TOM's, the highest of the five
DRUM_MACHINE = 40
DRUMS = ((0, "KICK", 1.042, (27, 2, 2, 0, 1)), (21, "SNARE", 1.0, (31, 4, 3, 4, 0)), (41, "HAT", 1.0, (33, 4, 2, 1, 0)),
         (60, "CLAP", 1.025, (33, 5, 4, 1, 4)), (81, "CYMBAL", 1.0, (36, 7, 3, 5, 0)), (101, "TOM", 1.042, (30, 3, 3, 0, 0)))
THOUSAND = 1000


def _records(knob: str, option: str) -> tuple[int, int]:
    """the first and the last record value (the frame word's upper byte) at which the choice KNOB is OPTION, as junction.program read_knobs reads it"""
    _rec, _slot, low, top = JM.SLOTS[knob]
    assert low == 0
    at = [r for r in range(top + 1) if JM.CHOICES[knob][JM.option(knob, int(r * 127 / top + 0.502))] == option]
    assert at == list(range(at[0], at[-1] + 1))
    return at[0], at[-1]


# (the knob, the first and the last record value at which the part is on): a layer sounds when its knob is over 96 or 64 (junction.program _trig_layers)
PARTS = (("QUAL", *_records("QUAL", "NORM")), ("JUNC", *_records("JUNC", "TRANS")), ("O4", 97, 127), ("O2", 65, 127))
AT = (0, 8, 14, 20, 26)            # where a drum's five numbers stand in its word (packed)
assert all(v < 1 << b - a for *_, row in DRUMS for v, a, b in zip(row, AT, (*AT[1:], 32)))


def packed(row: tuple[int, ...]) -> int:
    """a drum's five numbers in one word, for the walk"""
    return sum(v << at for v, at in zip(row, AT))


def _ask(model: int, factor: float, _entry: str = "") -> int:
    return max(FLOOR, int(-(-(model * factor * MARGIN) // THOUSAND) * THOUSAND))


FLOORS = {**{ty: KEPT[ty] if ty in KEPT else _ask(*MACHINES[ty]) for ty in sorted({*MACHINES, *KEPT})},
          DRUM_MACHINE: THOUSAND * max(sum(row) for *_, row in DRUMS)}


def drum_of(records: dict[str, int]) -> tuple:
    return [d for d in DRUMS if records["TYPE"] >= d[0]][-1]


def floor_of(ty: int, records: dict[str, int] | None = None) -> int:
    """what the guard expects machine TY's strike to cost at least, on the DN2; RECORDS: a JUNCTION's, by knob (None: its dearest panel)"""
    if ty != DRUM_MACHINE or records is None:
        return FLOORS.get(ty, FLOOR)
    row = drum_of(records)[3]
    return THOUSAND * (row[0] + sum(v for v, (knob, first, last) in zip(row[1:], PARTS) if first <= records[knob] <= last))


# MACHINE SEL's star only (dnfw.waverider.msel star_costs; the guard does not read it), unchanged in 2.1: the dearest strike the SHARC runner
# showed before the 12-25 speed work. FASCIA: the heaviest panel, its state in L2 (fascia_room.py DDR_TOP)
# CONTACT: its dearest block, reading a track, GAIN and LEV at 127 (the rift step's 16 in a chain; the strike 2,646). Its cost does not depend on
# what it reads (contact.program render has no branch on a sample)
STAR = {37: 47_900, 38: 70_500, 39: 53_000, 41: 22_900, 44: 62_050, 47: 70_200, 40: 111_678}
RUNNER_ONLY = {36: 218_013, 42: 17_400, 43: 2_899}


def dearest_strike(ty: int) -> int:
    """MACHINE SEL's star: the dearest strike of RIFT machine TY the SHARC runner had shown (before the 12-25 speed work)"""
    return STAR[ty] if ty in STAR else RUNNER_ONLY[ty]


def runner_most(ty: int, records: dict[str, int] | None = None) -> int:
    """the dearest strike of machine TY on the SHARC runner (as the model) its ask covers: a block that costs more there makes the ask too small"""
    if ty == DRUM_MACHINE and records is not None:
        return int(floor_of(ty, records) / drum_of(records)[2])
    if ty in MACHINES:
        return int(FLOORS[ty] / MACHINES[ty][1])
    return STAR[ty] if ty in KEPT else FLOOR
