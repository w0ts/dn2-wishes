"""(2026-12-21) The lampised machines' cost, for MACHINE SEL's star (docs/design/dsp-load/plugins.md 7.1).

No lamp header carries a cost yet (plugins.md's kind 6 is not built), so the base knows its own lampised machines' cost, as
it knows RIFT's (dnfw.rift.asks RUNNER_ONLY): the dearest block the bench has shown of each module's lamp unit, in SHARC
runner instructions, over every case of scripts/lampise_check.py and both slots (its reports' unit_instructions_max).
dnfw.waverider.msel wide_star_costs puts them on the load table's scale ((n + per_voice) x (1 + margin)), the same way as
RIFT's. Measured in the farm's bench container (claude/stars, 2026-12-21) [M: the runner; not measured on a DN2]:

- PD 4,587, ANALOG 4,920, BD 3,773 (2.1, a fresh voice zeroing only what the note path does not): the note block.
- PLUCK 66,901 (2.1, claude/pluckfast 2026-12-26, its line cleared lazily: dnfw.lampise.lazy; 80,692 before): the case
  "low note, knobs zero", the block that fills its string's line for a low note (digikit's own code 66,540 in that block);
  8,563 with the knobs moving, 5,019 with the defaults (18,812 before), a ringing block about 1,180.
- TERRAIN 9,442 (9,836 before 2.1): knobs moving every block (the first block of a note, 8,895 with the defaults; 4,980 a steady block).

Rerun: scripts/lampise_check.py in the bench container, then copy each module's highest unit_instructions_max here.
"""
from __future__ import annotations

RUNNER = {
    "fadedlimes/pd": 4_587,
    "fadedlimes/analog": 4_920,
    "fadedlimes/bd": 3_773,
    "digikit/pluck": 66_901,
    "em/terreno": 9_442,
}


def runner_by_word() -> dict[int, int]:
    """each lampised machine's wide word (its lamp owner and machine number, as pack.lamp_file gives them) -> RUNNER's"""
    from ..waverider import lampdesc as LDS
    from . import pack as P
    words = {m: LDS.wide_word(owner, first + k) for mods, owner, first in P.LAMPS.values() for k, m in enumerate(mods)}
    assert set(words) == set(RUNNER), "a lampised machine without a measured cost (or a cost for none): measure it"
    return {words[m]: n for m, n in RUNNER.items()}
