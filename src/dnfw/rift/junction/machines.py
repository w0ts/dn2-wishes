"""JUNCTION on the ColdFire (RIFT v0.43, in DIGIDRUM's place: its type 22, its kind and its records; owner's option
b, 2026-12-02): its machine type, its names, and the records its 32 controls ride. No numpy: the build imports this.

Page 1, SYN1 DRUM: TYPE TUNE PNCH DEC, then the type's own four (O1..O4). Page 2, SYN2 CIRCUIT: the type's own eight
electrical controls (E1..E8). Page 3, SYN3 CHARGE: eight shared. Page 4, SYN4 NETWORK: eight structural choices,
latched at the trig and never modulated. Pages 1 and 2 ride DIGIDRUM's sixteen records (so an old DIGIDRUM track's
values land here), pages 3 and 4 the next sixteen, as SILT's do. The C side keeps DIGIDRUM's `dgd` prefix.
"""

from __future__ import annotations

from ..fascia import machines as FM
from ..organ import machines as OM
from . import names as LV

TYPE = 40  # Multitone (2026-12-10): RIFT's own block 35..47 (registry line 4) / was: DIGIDRUM's (RIFT v0.43: JUNCTION in its place)
KIND = TYPE - 4
LONG, SHORT = "Junction", "JNC"
LISTED = True

TYPES = LV.TYPES
TYPE_BOX = ("KICK", "SNAR", "HAT", "CLAP", "CYMB", "TOM")
OWN = {t: LV.OWN[t] + LV.CIRC[t] for t in TYPES}         # the twelve a type names: O1..O4, E1..E8
PAGES = {"SYN1 DRUM": ("TYPE", "TUNE", "PNCH", "DEC", "O1", "O2", "O3", "O4"),
         "SYN2 CIRCUIT": tuple(f"E{i + 1}" for i in range(8)),
         "SYN3 CHARGE": LV.SHARED,
         "SYN4 NETWORK": LV.STRUCT}
CONTROLS = tuple(c for page in PAGES.values() for c in page)
assert CONTROLS == LV.KNOBS
RIDES = dict(zip(CONTROLS, OM.RIDES.values()))
SLOTS = {c: FM.SLOTS[RIDES[c]] for c in CONTROLS}
CHOICES = {"TYPE": TYPES, **LV.CHOICES}
LABELS = {c: c for c in CONTROLS}          # O1..O4 and E1..E8 are drawn with the type's own names (OWN)
LONG_NAMES = {"TYPE": "Drum Type", "TUNE": "Tune", "PNCH": "Punch", "DEC": "Decay",
              **{f"O{i + 1}": f"Type Control {i + 1}" for i in range(4)},
              **{f"E{i + 1}": f"Circuit {i + 1}" for i in range(8)},
              "QNTY": "Charge Quantity", "POL": "Polarity", "PULS": "Pulse Length", "SLEW": "Slew",
              "MORPH": "Morph", "LAYER": "Layer", "MEM": "Memory", "DIFF": "Diffusion",
              "TOPO": "Topology", "INJ": "Injection", "JUNC": "Junction", "PICK": "Pickup", "PITCH": "Pitch Mode",
              "RAIL": "Rail", "QUAL": "Quality", "BEHV": "Behaviour"}
OWN_LONG = {"THMP": "Thump", "DROP": "Drop", "COMP": "Compress", "BODY": "Body", "SNAP": "Snap", "WOOD": "Wood",
            "METL": "Metal", "WIRE": "Wires", "OPEN": "Open", "WOSH": "Whoosh", "DISS": "Dissonance", "CLMP": "Clump",
            "REBD": "Rebound", "TAIL": "Tail", "TIN": "Tin", "SHIM": "Shimmer", "SPAN": "Span", "RING": "Ring",
            "PAD": "Padding", "ROOM": "Room", "SAT": "Saturation", "CAP": "Capacitance", "IND": "Inductance",
            "RAIL": "Rail", "RES": "Resistance", "SAG": "Sag", "LEAK": "Leakage", "PROBE": "Probe",
            "AVAL": "Avalanche", "HYST": "Hysteresis", "DIOD": "Diode", "COUP": "Coupling", "BIAS": "Bias",
            "CHAOS": "Chaos", "WARP": "Warp"}
BOX = {"KICK": "KICK", "SNARE": "SNAR", "HAT": "HAT", "CLAP": "CLAP", "CYMBAL": "CYMB", "TOM": "TOM",
       "AUTO": "AUTO", "CHAIN": "CHN", "RING": "RING", "LATT": "LATT", "BRCH": "BRCH", "BRDG": "BRDG", "LAM": "LAM",
       "SINGLE": "SNGL", "DUAL": "DUAL", "OPPOS": "OPPS", "SCATTER": "SCAT", "DIODE": "DIOD", "TRANS": "TRNS",
       "SCHMITT": "SCHM", "MIXED": "MIX", "VOLT": "VOLT", "CURR": "CURR", "DIFF": "DIFF", "FLUX": "FLUX",
       "EDGE": "EDGE", "BUS": "BUS", "TRACK": "TRK", "FIXED": "FIX", "HARM": "HARM", "INHARM": "INHR",
       "PASSIVE": "PASS", "LIMITED": "LIM", "REACT": "REAC", "NORM": "NORM", "ECO": "ECO", "DISCH": "DSCH",
       "AVAL": "AVAL", "COLL": "COLL", "LTCH": "LTCH"}
OPT_DEFAULTS = {"TYPE": 0, **{c: 0 for c in LV.STRUCT}, "QUAL": 1}   # RIFT v0.53 (the owner, 2026-12-08): ECO when the machine loads; NORM by hand
_d = LV.defaults()
KNOB_DEFAULTS = {c: _d[i] for i, c in enumerate(CONTROLS) if c not in OPT_DEFAULTS}
NO_LFO = tuple(c for c in CONTROLS if RIDES[c] in FM.NO_LFO)   # (page 4 latched at the trig, as SILT's)
BIPOLAR = ("TUNE",)
PAGE_TITLES = tuple(PAGES)
PAGE_SUBTITLES = tuple(f"{LONG} {t.split(' ', 1)[1].capitalize()}" for t in PAGES)
UNUSED_RECORDS = tuple(r for r in (FM.SLOTS[x][0] for x in FM.CONTROLS) if r not in {SLOTS[c][0] for c in CONTROLS}) \
    + tuple(OM.UNUSED_RECORDS)
FM_SLOT_FIRST, FM_SLOT_LAST, FM_OWNED = FM.FM_SLOT_FIRST, FM.FM_SLOT_LAST, FM.FM_OWNED

assert set(KNOB_DEFAULTS) | set(OPT_DEFAULTS) == set(CONTROLS)


def is_choice(c: str) -> bool:
    return c in CHOICES


def word_of(c: str, k: int) -> int:
    return FM.word_of(RIDES[c], k)


def option(c: str, k: int) -> int:
    n = len(CHOICES[c])
    return min((min(max(k, 0), 127) * n) >> 7, n - 1)


def rep_word(c: str, o: int) -> int:
    ks = [k for k in range(128) if option(c, k) == o]
    return word_of(c, (ks[0] + ks[-1]) // 2)


def default_words() -> dict[str, int]:
    out = {c: word_of(c, KNOB_DEFAULTS[c]) for c in KNOB_DEFAULTS}
    out.update({c: rep_word(c, o) for c, o in OPT_DEFAULTS.items()})
    return out


def c_header() -> str:
    """the tables csrc/ reads (wr_gen.h), prefix dgd_ (DIGIDRUM's slot); and the type's own twelve labels
    (dgd_own: 6 types x 12, what O1..O4 and E1..E8 are drawn as) with their long names"""
    q = chr(34)
    rows = [SLOTS[c] for c in CONTROLS]
    names: list[str] = []
    boxes: list[str] = []
    at = []
    for c in CONTROLS:
        at.append(len(names) if is_choice(c) else 0)
        if is_choice(c):
            names += list(CHOICES[c])
            boxes += [BOX[x] for x in CHOICES[c]]
    if any(len(b) > 4 for b in boxes) or any(len(n) > 7 for n in names) or any(len(x) > 5 for x in LABELS.values()) \
            or any(len(o) > 5 for t in TYPES for o in OWN[t]):
        raise ValueError("a JUNCTION name is too long for its box, the header or its label")
    dw = default_words()
    nolfo = [SLOTS[c][0] for c in NO_LFO] or [0]

    def arr(xs):
        return ", ".join(str(x) for x in xs)
    return "\n".join([
        "/* JUNCTION, in DIGIDRUM's slot (dnfw.junction.machines) */",
        f"#define DGD_TYPE {TYPE}", f"#define DGD_KIND {KIND}", f"#define DGD_N {len(CONTROLS)}",
        f"#define DGD_PAGES {len(PAGES)}", f"#define DGD_OWN_N 12", f"#define DGD_TYPES {len(TYPES)}",
        f"static const unsigned short dgd_rid[DGD_N] = {{{arr(r for r, _s, _l, _t in rows)}}};",
        f"static const unsigned char dgd_slot[DGD_N] = {{{arr(s for _r, s, _l, _t in rows)}}};",
        f"static const unsigned char dgd_lo[DGD_N] = {{{arr(lo for _r, _s, lo, _t in rows)}}};",
        f"static const unsigned char dgd_top[DGD_N] = {{{arr(t for _r, _s, _l, t in rows)}}};",
        f"static const unsigned char dgd_choices[DGD_N] = {{{arr(len(CHOICES[c]) if is_choice(c) else 0 for c in CONTROLS)}}};",
        f"static const unsigned char dgd_choice_at[DGD_N] = {{{arr(at)}}};",
        f"static const char dgd_choice_name[{len(names)}][8] = {{{', '.join(q + n + q for n in names)}}};",
        f"static const char dgd_choice_box[{len(boxes)}][5] = {{{', '.join(q + b + q for b in boxes)}}};",
        f"static const unsigned char dgd_bipolar[DGD_N] = {{{arr(int(c in BIPOLAR) for c in CONTROLS)}}};",
        f"static const char dgd_label[DGD_N][6] = {{{', '.join(q + LABELS[c] + q for c in CONTROLS)}}};",
        f"static const char dgd_own[DGD_TYPES][DGD_OWN_N][6] = {{{', '.join('{' + ', '.join(q + o + q for o in OWN[t]) + '}' for t in TYPES)}}};",
        f"static const char *const dgd_own_long[DGD_TYPES][DGD_OWN_N] = {{{', '.join('{' + ', '.join(q + OWN_LONG[o] + q for o in OWN[t]) + '}' for t in TYPES)}}};",
        f"static const unsigned short dgd_default[DGD_N] = {{{arr(dw[c] for c in CONTROLS)}}};",
        f"#define DGD_NOLFO_N {len(nolfo)}",
        f"static const unsigned short dgd_nolfo[DGD_NOLFO_N] = {{{arr(nolfo)}}};",
        "",
    ])
