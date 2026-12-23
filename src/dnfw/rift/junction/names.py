"""JUNCTION's names and choices (no numpy: the build imports this; dnfw.junction.live and .machines read it)."""

# TYPE's six choices, in DIGIDRUM's order so an old project's type lands on its kin (owner's option b):
# BD MODERN -> KICK, SD BASIC -> SNARE, SD VINTAGE -> HAT (DIGIDRUM had none), CP VINTAGE -> CLAP,
# CY ALLOY -> CYMBAL, PC CARBON -> TOM
TYPES = ("KICK", "SNARE", "HAT", "CLAP", "CYMBAL", "TOM")
OWN = {"KICK": ("THMP", "DROP", "COMP", "BODY"), "SNARE": ("SNAP", "WOOD", "METL", "WIRE"),
       "HAT": ("OPEN", "WOSH", "METL", "DISS"), "CLAP": ("CLMP", "REBD", "COMP", "TAIL"),
       "CYMBAL": ("TIN", "SHIM", "SPAN", "RING"), "TOM": ("PAD", "THMP", "RING", "ROOM")}
# SYN2: the display studies' eight, ordered so DIGIDRUM's page-2 defaults (0 64 64 0 64 0 127 100) are good
# settings here (owner, 2026-12-02): slots 1, 4, 6 amounts (0 natural), 2, 3, 5 centred, 7 LEAK (127 = the
# type's own), 8 PROBE (100 = the type's own pickup)
CIRC = {"KICK": ("SAT", "CAP", "IND", "RAIL", "RES", "SAG", "LEAK", "PROBE"),
        "SNARE": ("AVAL", "CAP", "RES", "HYST", "DIOD", "COUP", "LEAK", "PROBE"),
        "HAT": ("AVAL", "CAP", "IND", "BIAS", "RES", "CHAOS", "LEAK", "PROBE"),
        "CLAP": ("AVAL", "CAP", "DIOD", "BIAS", "RES", "HYST", "COUP", "PROBE"),
        "CYMBAL": ("CHAOS", "IND", "CAP", "WARP", "COUP", "DIOD", "LEAK", "PROBE"),
        "TOM": ("SAG", "CAP", "IND", "BODY", "RES", "COUP", "LEAK", "PROBE")}
SHARED = ("QNTY", "POL", "PULS", "SLEW", "MORPH", "LAYER", "MEM", "DIFF")
STRUCT = ("TOPO", "INJ", "JUNC", "PICK", "PITCH", "RAIL", "QUAL", "BEHV")
CHOICES = {"TOPO": ("AUTO", "CHAIN", "RING", "LATT", "BRCH", "BRDG", "LAM"),
           "INJ": ("AUTO", "SINGLE", "DUAL", "OPPOS", "SCATTER"),
           "JUNC": ("AUTO", "DIODE", "TRANS", "SCHMITT", "MIXED"),
           "PICK": ("AUTO", "VOLT", "CURR", "DIFF", "FLUX", "EDGE", "BUS"),
           "PITCH": ("TRACK", "FIXED", "HARM", "INHARM"),
           "RAIL": ("PASSIVE", "LIMITED", "REACT"),
           "QUAL": ("NORM", "ECO"),
           "BEHV": ("AUTO", "DISCH", "AVAL", "COLL", "LTCH")}
# the knobs' defaults: page 1 as DIGIDRUM's (TUNE 64, PNCH 30, DEC 64, the four 64), page 2 DIGIDRUM's own page-2
# defaults, page 3 centred or off, page 4 each first choice
DEF_P1 = (0, 64, 30, 64, 64, 64, 64, 64)
DEF_P2 = (0, 64, 64, 0, 64, 0, 127, 100)
DEF_P3 = (64, 0, 64, 0, 64, 0, 0, 0)
KNOBS = ("TYPE", "TUNE", "PNCH", "DEC", "O1", "O2", "O3", "O4", *(f"E{i + 1}" for i in range(8)), *SHARED, *STRUCT)


def defaults() -> list:
    """the 32 knobs at JUNCTION's start (TYPE KICK)"""
    return [5, 64, 30, 64, 64, 64, 64, 64, *DEF_P2, *DEF_P3, *(95 if nm == "QUAL" else 0 for nm in STRUCT)]   # (RIFT v0.53: QUAL ECO)
