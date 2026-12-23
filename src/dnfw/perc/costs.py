"""v1.06 (stability audit F27, F29): each PERC and Monomachine machine's worst block, in cycles.

From the stability audit's cost table (docs/qa/COST-TABLE-worst-block.md on branch audit/stability, 2026-12-11),
the "heaviest" column: the costliest single block of one voice at the machine's heaviest setting (PERC: the
defaults with every track effect on; the Monomachine machines: every knob at its top), measured in the SHARC
runner on v0.96's DSP program.

The guard reads it from WORST_DDR (dnfw.waverider.dsp), indexed as guard.worst_of builds the index from the slot's
key: PERC (frame type MACHINE_TYPE) by its TYPE knob, 0..127; a Monomachine machine at 128 + its frame type.
A voice is then never expected at less than its machine's worst block (x 1.25), from its first note, so the guard
needs no first run to learn a machine (F27: after a load or a machine change the first blocks learned from a block
that rendered almost nothing; F29: a machine nothing had run yet was expected at FLOOR, 60,000, and with six
samples ringing that never fitted, so the track never played).
"""
from __future__ import annotations

import struct

HEAVIEST = {
    "TRX-CY": 39254, "TRX-BD": 7759, "EFM-CY": 35335, "PI-SD": 28811, "PI-HH": 21227, "GND-SN": 8025,
    "SID 6581": 12421, "DPRO-WAVE": 18771, "DPRO-DDRW": 20505, "DPRO-DENS": 39320, "VO-6": 40902,
    "FM+STAT": 12798, "FM+PAR": 18748, "FM+DYN": 12957, "TRX-B2": 11081, "TRX-SD": 12910, "TRX-XT": 7965,
    "TRX-CP": 36857, "TRX-RS": 12039, "TRX-CB": 22170, "TRX-CH": 25305, "TRX-OH": 25355, "TRX-MA": 31563,
    "TRX-CL": 12189, "TRX-XC": 7992, "TRX-S2": 29412, "EFM-BD": 21490, "EFM-SD": 24402, "EFM-XT": 24025,
    "EFM-CP": 25012, "EFM-RS": 28662, "EFM-CB": 29632, "EFM-HH": 22281, "GND-NS": 7667, "GND-IM": 7137,
    "PI-BD": 26215, "PI-MT": 29425, "PI-ML": 30248, "PI-MA": 18388, "PI-RS": 28441, "PI-RC": 21521,
    "PI-CC": 22872,
}
PERC_KNOBS = 128             # index 0..127: PERC by its TYPE knob
MNM_BASE = 128               # 128 + frame type: a Monomachine machine
WORDS = 160                  # the index is clamped to WORDS - 1
UNKNOWN = 60_000             # an index no machine has (guard.FLOOR): as before
LINES = 1 << 24              # audit trial D (F32): a flag on the machines that keep delay lines (md.voice clears them when
#                              a voice starts one; until 2026-12-18 when it left one), and on the indexes no machine has


def lines(name: str) -> int:
    return LINES if name.startswith("PI-") or name == "VO-6" else 0


def table() -> list[int]:
    from . import machines as PM
    from . import program as PP
    from ..mnm import machines as MM
    out = [UNKNOWN | LINES] * WORDS
    n = len(PM.NAMES)
    for knob in range(PERC_KNOBS):
        name = PM.NAMES[min((knob * n) >> 7, n - 1)]
        out[knob] = HEAVIEST[name] | lines(name)
    for typ, k in PP.MNM_TYPES.items():
        # Wishes: our own Monomachine-style machines (PLAITS, ANALOG 2, ...; types up to OURS_RANGE) have no audit
        # figure and keep UNKNOWN, as every machine did before v1.06. A type past the table would be clamped to its
        # last word, which therefore stays UNKNOWN (ours: their guard path is PLAITS' start bound, perc.guard.around,
        # which never reads this table's figure)
        if MM.NAMES[k] in HEAVIEST and MNM_BASE + typ < WORDS - 1:
            out[MNM_BASE + typ] = HEAVIEST[MM.NAMES[k]] | lines(MM.NAMES[k])
    # ours (upstream v1.09's LINES): one MONOMACHINE type carries several engines by ENGN, VO-6 among them; a type
    # one of whose machines keeps delay lines carries the flag
    for typ in set(MM.TYPES):
        if MNM_BASE + typ < WORDS - 1 and any(lines(n) for n, t in zip(MM.NAMES, MM.TYPES) if t == typ):
            out[MNM_BASE + typ] |= LINES
    return out


def table_bytes() -> bytes:
    return struct.pack(f"<{WORDS}I", *table())
