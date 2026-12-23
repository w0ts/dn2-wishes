"""ANALOG 2's filters as the DN2's filter machines (docs/a2f.md): which ColdFire filter types exist,
their names, and which this build carries (dnfw.builder.parts: one part a model).

Filter types 7..11 (7 and 8 were SHFT and GRAN until v0.27; a saved sound on them loaded as
Multi-Mode since, and loads as these machines from this build on). Each machine is one model, one filter
(FREQ RES MODE; 2026-12-20, the User: "analog filters should be one filter", a second one, FRQ2 RES2 MOD2,
ran in series until then), an attack-decay envelope and key tracking on its cutoff
(dnfw.engines.analog2.filters.pages.A2F_NAMES: the page).
"""

from __future__ import annotations

MODELS = ("SVF", "LADR", "OTA", "DIOD", "MS20")         # Optimist's a2_models.h order (SVF: ANALOG 2's own)
TYPES = {7 + k: m for k, m in enumerate(MODELS)}          # ColdFire filter type -> model
NAMES = {7: ("A2 SVF", "SVF2"), 8: ("A2 Ladder", "LADR"), 9: ("A2 OTA", "OTA"),
         10: ("A2 Diode", "DIOD"), 11: ("A2 MS-20", "MS20")}   # (long, short <= 5), the FLTR list
PART = {t: f"FLT_A2{m}" for t, m in TYPES.items()}        # dnfw.builder.parts keys
MODES = ("LP12", "LP24", "BP", "HP", "NTCH")


def _built() -> tuple[int, ...]:
    from ....builder import selection
    return tuple(t for t in TYPES if selection.on(PART[t]))


BUILT_TYPES = _built()
BUILT_MODELS = tuple(TYPES[t] for t in BUILT_TYPES)

# 2026-12-04 (the User: "some filters are SUPER quiet"): what a selection of an A2 machine from another filter type sets
# (csrc/msel/msel.c flt_commit), as frame indices (dnfw.waverider.frame.RECORD_FIELDS) -> words: filter 2 transparent,
# FRQ2 127 (73, Multi-Mode's SUS), RES2 0 (74, REL), MOD2 LP12 (70, DLY). Multi-Mode's own defaults there (0, 64, 0)
# made filter 2 a 12 dB low-pass at 30 Hz. Gate steps a2fdef (the ColdFire sets them) and sharc:a2f (their level).
# 2026-12-20: the second filter is gone, so these places are read by nothing; the commit still writes them (Multi-Mode's
# SUS REL DLY when the track goes back to it), unchanged until the User decides
COMMIT_DEFAULTS = {73: 0x7F00, 74: 0x0000, 70: 0x0000}

# 2.0 stage 4 family 4 (docs/design/dsp-load/plugins.md 10.4): the models leave the base. a2f.asm keeps the pass, the slot's
# work and the one copy of `half` (wr_a2f_half), which calls the slot's model through its genie table (wr_a2f_gtab); each
# model is a unit of its own (dnfw.waverider.loader FILT_UNITS, genie word 0x400 + its filter type), in the wish-fx lamp.
# A model with no lamp: the slot passes unfiltered (the User's default). FILTER 2's ANALOG types run the same copy
GENIE_MODELS = BUILT_MODELS
