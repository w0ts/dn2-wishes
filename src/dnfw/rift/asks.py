"""What a RIFT voice asks the frame guard for in the block its note is struck: cycles on the DN2 (2026-12-19).

Until then the asks were the SHARC runner's cycles x 1.15. The DN2 takes 1.0 to 1.6 x the runner's cycles, by machine, so a voice let in with the
runner's number could pass the limit and be cut in its own strike block (JUNCTION, SILT and FASCIA stop themselves there). A strike refused is
better than one cut. Each ask is the dearest strike the runner has shown, x what the DN2 took for the same blocks, x MARGIN.

An ask too high costs notes too: in a fresh project, every slot still on a stock voice, the walk starts at 227,000 and the limit is 361,000, so a
machine that asks for more than 133,000 is silent there even alone. So JUNCTION asks by its panel (PARTS), as FASCIA does (fascia_room.py).

Unmeasured on the DN2, so on the runner's number: CHORUS and CONTACT. A wide runtime slot asks FLOOR: the walk cannot tell its machine.
"""
from __future__ import annotations

from .junction import machines as JM

FLOOR = 30_000                     # the least any of them asks (DN2-Rift's LIGHT_FLOOR)
MARGIN = 1.04
# type: (the runner's dearest strike, the DN2's cycles / the runner's)
MACHINES = {
    37: (47_900, 1.6),             # ORGAN, every rank on, notes 94 to 100 (its cost grows with the pitch: 40,900 at 36 to 64)
    38: (70_500, 1.48),            # SILT
    39: (53_000, 1.4),             # LIGATURE
    41: (22_900, 1.4),             # CONTOUR
    44: (62_050, 1.1),             # CHORUS: the DN2's factor is not measured; 1.1 keeps the ask it had
    47: (70_200, 1.46),            # STRATA
}                                  # (SPALL, 17,400 x 1.0, and CONTACT ask FLOOR)
# JUNCTION by its panel: the TYPE record (0..120) a drum starts at, its name, the DN2's factor, and in thousands of the DN2's cycles the ask of its
# dearest panel with none of PARTS on, then what each part adds. Over 414 panels a drum (the host model 2026-12-19: each knob alone, 260 at random, and the
# dearest one found by a search), always a new hit: no panel costs more than its ask there. CYMBAL's row is the DN2's own [M, 2026-12-19, builds g and h]: 84,000 to
# 136,300 over five panels and 149,481 for the dearest one known, 2.3 % under its ask; 1.33 to 1.37 x the runner's cycles for the same strikes; the layers of SNARE and CLAP are raised as
# CYMBAL's had to be
DRUM_MACHINE = 40
DRUMS = ((0, "KICK", 1.46, (66, 4, 3, 0, 0)), (21, "SNARE", 1.48, (83, 12, 10, 12, 0)), (41, "HAT", 1.39, (77, 11, 11, 0, 0)),
         (60, "CLAP", 1.44, (84, 17, 16, 0, 13)), (81, "CYMBAL", 1.37, (96, 25, 20, 12, 0)), (101, "TOM", 1.49, (78, 7, 2, 0, 0)))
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


def _ask(runner: int, factor: float) -> int:
    return max(FLOOR, int(-(-(runner * factor * MARGIN) // THOUSAND) * THOUSAND))


FLOORS = {**{ty: _ask(*row) for ty, row in MACHINES.items()}, DRUM_MACHINE: THOUSAND * max(sum(row) for *_, row in DRUMS)}


def drum_of(records: dict[str, int]) -> tuple:
    return [d for d in DRUMS if records["TYPE"] >= d[0]][-1]


def floor_of(ty: int, records: dict[str, int] | None = None) -> int:
    """what the guard expects machine TY's strike to cost at least, on the DN2; RECORDS: a JUNCTION's, by knob (None: its dearest panel)"""
    if ty != DRUM_MACHINE or records is None:
        return FLOORS.get(ty, FLOOR)
    row = drum_of(records)[3]
    return THOUSAND * (row[0] + sum(v for v, (knob, first, last) in zip(row[1:], PARTS) if first <= records[knob] <= last))


# MACHINE SEL's star only (dnfw.waverider.msel star_costs; the guard does not read it): the dearest strike the runner has shown of the
# machines that are not in MACHINES. FASCIA: the heaviest panel, its state in L2 (fascia_room.py DDR_TOP)
# CONTACT: its dearest block, reading a track, GAIN and LEV at 127 (the rift step's 16 in a chain; the strike 2,646). Its cost does not depend on
# what it reads (contact.program render has no branch on a sample)
RUNNER_ONLY = {36: 218_013, 42: 17_400, 43: 2_899}


def dearest_strike(ty: int) -> int:
    """the dearest strike of RIFT machine TY the SHARC runner has shown, whatever its panel"""
    if ty == DRUM_MACHINE:
        return max(int(THOUSAND * sum(row) / factor) for _at, _name, factor, row in DRUMS)
    return MACHINES[ty][0] if ty in MACHINES else RUNNER_ONLY[ty]


def runner_most(ty: int, records: dict[str, int] | None = None) -> int:
    """the dearest strike of machine TY on the SHARC runner: a block that costs more there makes the ask too small"""
    if ty == DRUM_MACHINE and records is not None:
        return int(floor_of(ty, records) / drum_of(records)[2])
    return MACHINES[ty][0] if ty in MACHINES else FLOOR
