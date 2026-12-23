"""JUNCTION's six tables (TYPE's networks) and its knobs' modulation rows (dnfw.junction.live._apply).
The networks are the v1 audition's (2026-12-02: searched toward measured targets, junction_v1.mp3); GAIN is set
per type so its defaults peak near DIGIDRUM's (0.74 x 0.8). Edit here, then regenerate the DSP's tables."""

BASE = {
 "KICK": {
  "nodes": 4,
  "edges": [
   [
    0,
    1
   ],
   [
    1,
    2
   ],
   [
    2,
    3
   ],
   [
    3,
    0
   ],
   [
    0,
    2
   ]
  ],
  "rate": [
   54.9102,
   35.6116,
   169.165,
   60.2514,
   43.5567
  ],
  "loss": [
   0.199044,
   0.0995219,
   0.0774059,
   0.05529,
   0.176928
  ],
  "th": [
   0.0,
   0.0,
   0.0,
   0.151902,
   0.0
  ],
  "tr": [
   0.0,
   0.0,
   0.0,
   0.00118326,
   0.0
  ],
  "jit": [
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "drop": [
   0.528644,
   0.440536,
   0.352429,
   0.264322,
   0.616751
  ],
  "diode": [
   1,
   1,
   1,
   1,
   1
  ],
  "pj": [
   0.4,
   0.0,
   0.0,
   0.0,
   0.3
  ],
  "leak": [
   0.5625,
   0.5625,
   0.5625,
   0.5625
  ],
  "inj": [
   1.0,
   0.0,
   -0.15,
   0.0
  ],
  "pv": [
   0.8,
   0.0,
   -0.8,
   0.0
  ],
  "pf": 0.0,
  "sat": 4.0,
  "ilen": 97,
  "gain": 2.36
 },
 "SNARE": {
  "nodes": 6,
  "edges": [
   [
    0,
    1
   ],
   [
    1,
    2
   ],
   [
    2,
    0
   ],
   [
    0,
    3
   ],
   [
    3,
    4
   ],
   [
    4,
    5
   ],
   [
    5,
    3
   ],
   [
    1,
    4
   ]
  ],
  "rate": [
   230.643,
   147.89,
   131.596,
   3212.33,
   5720.12,
   2227.15,
   5609.69,
   387.141
  ],
  "loss": [
   0.0838456,
   0.0598897,
   0.0319412,
   0.0159706,
   0.0119779,
   0.00958235,
   0.00798529,
   0.0239559
  ],
  "th": [
   0.0,
   0.0,
   0.0,
   0.0210929,
   0.0158197,
   0.0105465,
   0.0105465,
   0.0263661
  ],
  "tr": [
   0.0,
   0.0,
   0.0,
   0.0887745,
   0.147957,
   0.177549,
   0.177549,
   0.118366
  ],
  "jit": [
   0.0,
   0.0,
   0.0,
   0.63,
   0.72,
   0.81,
   0.81,
   0.54
  ],
  "drop": [
   0.350983,
   0.233989,
   0.116994,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "diode": [
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0
  ],
  "pj": [
   0.2,
   0.0,
   0.0,
   0.0,
   0.0,
   0.3,
   0.3,
   0.0
  ],
  "leak": [
   0.28125,
   0.28125,
   0.28125,
   0.28125,
   0.28125,
   0.28125
  ],
  "inj": [
   1.0,
   0.0,
   0.0,
   0.5,
   0.0,
   0.0
  ],
  "pv": [
   0.6,
   0.0,
   -0.4,
   0.15,
   0.0,
   -0.15
  ],
  "pf": 3.90262,
  "sat": 2.0,
  "ilen": 12,
  "gain": 1.62
 },
 "HAT": {
  "nodes": 6,
  "edges": [
   [
    0,
    1
   ],
   [
    1,
    2
   ],
   [
    2,
    3
   ],
   [
    3,
    4
   ],
   [
    4,
    5
   ],
   [
    5,
    0
   ],
   [
    0,
    3
   ],
   [
    1,
    4
   ],
   [
    2,
    5
   ]
  ],
  "rate": [
   7557.79,
   6067.76,
   4081.97,
   15000.0,
   13662.6,
   5889.56,
   9298.75,
   3524.33,
   4551.88
  ],
  "loss": [
   0.166673,
   0.166673,
   0.166673,
   0.166673,
   0.166673,
   0.166673,
   0.166673,
   0.166673,
   0.166673
  ],
  "th": [
   0.00116426,
   0.00116426,
   0.00116426,
   0.00116426,
   0.00116426,
   0.00116426,
   0.00116426,
   0.00116426,
   0.00116426
  ],
  "tr": [
   0.869359,
   0.869359,
   0.869359,
   0.869359,
   0.869359,
   0.869359,
   0.869359,
   0.869359,
   0.869359
  ],
  "jit": [
   0.9,
   0.9,
   0.9,
   0.9,
   0.9,
   0.9,
   0.9,
   0.9,
   0.9
  ],
  "drop": [
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "diode": [
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0
  ],
  "pj": [
   0.1,
   0.1,
   0.1,
   0.1,
   0.1,
   0.1,
   0.1,
   0.1,
   0.1
  ],
  "leak": [
   0.296875,
   0.296875,
   0.296875,
   0.296875,
   0.296875,
   0.296875
  ],
  "inj": [
   0.65,
   -0.65,
   0.65,
   -0.65,
   0.65,
   -0.65
  ],
  "pv": [
   0.1,
   0.0,
   -0.1,
   0.0,
   0.1,
   0.0
  ],
  "pf": 23.8675,
  "sat": 1.2,
  "ilen": 3,
  "gain": 0.71
 },
 "CLAP": {
  "nodes": 6,
  "edges": [
   [
    0,
    1
   ],
   [
    0,
    2
   ],
   [
    0,
    3
   ],
   [
    0,
    4
   ],
   [
    1,
    5
   ],
   [
    2,
    5
   ],
   [
    3,
    5
   ],
   [
    4,
    5
   ],
   [
    5,
    0
   ]
  ],
  "rate": [
   1222.69,
   2175.26,
   995.734,
   659.348,
   1758.6,
   921.705,
   2574.49,
   863.04,
   284.923
  ],
  "loss": [
   0.0185217,
   0.0185217,
   0.0185217,
   0.0185217,
   0.0277826,
   0.0277826,
   0.0277826,
   0.0277826,
   0.0926086
  ],
  "th": [
   0.332595,
   0.399114,
   0.465633,
   0.532152,
   0.066519,
   0.066519,
   0.066519,
   0.066519,
   0.0
  ],
  "tr": [
   0.234289,
   0.234289,
   0.234289,
   0.234289,
   0.130161,
   0.130161,
   0.130161,
   0.130161,
   0.0
  ],
  "jit": [
   0.325,
   0.325,
   0.325,
   0.325,
   0.585,
   0.585,
   0.585,
   0.585,
   0.0
  ],
  "drop": [
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "diode": [
   1,
   1,
   1,
   1,
   0,
   0,
   0,
   0,
   0
  ],
  "pj": [
   0.0,
   0.0,
   0.0,
   0.0,
   0.3,
   0.3,
   0.3,
   0.3,
   0.0
  ],
  "leak": [
   0.25875,
   0.00675,
   0.00675,
   0.00675,
   0.00675,
   0.106875
  ],
  "inj": [
   1.6,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "pv": [
   0.0,
   0.3,
   -0.3,
   0.3,
   -0.3,
   0.0
  ],
  "pf": 1.10035,
  "sat": 5.0,
  "ilen": 62,
  "gain": 15.7
 },
 "CYMBAL": {
  "nodes": 8,
  "edges": [
   [
    0,
    1
   ],
   [
    1,
    2
   ],
   [
    2,
    3
   ],
   [
    3,
    4
   ],
   [
    4,
    5
   ],
   [
    5,
    6
   ],
   [
    6,
    7
   ],
   [
    7,
    0
   ],
   [
    0,
    4
   ],
   [
    2,
    6
   ],
   [
    1,
    5
   ],
   [
    3,
    7
   ]
  ],
  "rate": [
   1309.04,
   2391.79,
   5425.59,
   10133.8,
   3352.11,
   3412.14,
   10716.4,
   8582.09,
   2946.13,
   8863.51,
   8650.93,
   15000.0
  ],
  "loss": [
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175,
   2.35175
  ],
  "th": [
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984,
   0.00399984
  ],
  "tr": [
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477,
   0.00161477
  ],
  "jit": [
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6,
   0.6
  ],
  "drop": [
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "diode": [
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0,
   0
  ],
  "pj": [
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08,
   0.08
  ],
  "leak": [
   0.975,
   0.975,
   0.975,
   0.975,
   0.975,
   0.975,
   0.975,
   0.975
  ],
  "inj": [
   0.9,
   0.0,
   -0.63,
   0.0,
   0.45,
   0.0,
   -0.36,
   0.0
  ],
  "pv": [
   0.3,
   -0.3,
   0.3,
   -0.3,
   0.3,
   -0.3,
   0.3,
   -0.3
  ],
  "pf": 1.89065,
  "sat": 1.5,
  "ilen": 8,
  "gain": 2.22
 },
 "TOM": {
  "nodes": 6,
  "edges": [
   [
    0,
    1
   ],
   [
    1,
    2
   ],
   [
    2,
    3
   ],
   [
    3,
    0
   ],
   [
    1,
    3
   ],
   [
    0,
    4
   ],
   [
    4,
    5
   ]
  ],
  "rate": [
   45.569,
   119.455,
   147.169,
   136.295,
   207.791,
   64.5117,
   118.48
  ],
  "loss": [
   0.198479,
   0.132319,
   0.0992396,
   0.0826996,
   0.165399,
   0.413498,
   0.661597
  ],
  "th": [
   0.0,
   0.0,
   0.0,
   0.566388,
   0.0,
   0.0,
   0.0
  ],
  "tr": [
   0.0,
   0.0,
   0.0,
   0.0234557,
   0.0,
   0.0,
   0.0
  ],
  "jit": [
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "drop": [
   0.0404011,
   0.0336676,
   0.0269341,
   0.0202006,
   0.0404011,
   0.0,
   0.0
  ],
  "diode": [
   1,
   1,
   1,
   1,
   1,
   1,
   1
  ],
  "pj": [
   0.2,
   0.0,
   0.0,
   0.0,
   0.0,
   0.05,
   0.05
  ],
  "leak": [
   0.45,
   0.45,
   0.45,
   0.45,
   1.6875,
   1.6875
  ],
  "inj": [
   0.9,
   0.135,
   0.0,
   0.0,
   0.0,
   0.0
  ],
  "pv": [
   0.8,
   0.0,
   -0.5,
   0.0,
   0.125,
   -0.1
  ],
  "pf": 0.0,
  "sat": 1.5,
  "ilen": 125,
  "gain": 1.2
 }
}


def topology(name: str, n: int, e: int) -> list:
    """page 4's TOPO: a fixed graph on the type's N nodes (its E rates cycled onto it)"""
    if name == "CHAIN":
        es = [(i, i + 1) for i in range(n - 1)]
    elif name == "RING":
        es = [(i, (i + 1) % n) for i in range(n)]
    elif name == "LATT":
        h = n // 2
        es = [(i, i + 1) for i in range(h - 1)] + [(h + i, h + i + 1) for i in range(n - h - 1)] + [(i, h + i) for i in range(h)]
    elif name == "BRCH":
        es = [(0, i) for i in range(1, n)] + [(i, i + 1) for i in range(1, n - 1, 2)]
    elif name == "BRDG":
        es = [(0, 1), (0, 2), (1, 3), (2, 3), (1, 2)] + [(3, i) for i in range(4, n)] + [(i, i + 1) for i in range(4, n - 1)]
    else:                                      # LAM: two chains, laminated rung by rung
        h = n // 2
        es = [(i, i + 1) for i in range(h - 1)] + [(h + i, h + i + 1) for i in range(n - h - 1)] + [(i, h + i) for i in range(0, h, 2)]
    return [es[i % len(es)] for i in range(min(max(len(es), 3), 12))]


# a row: (target, which (a bitmask; 0 all), kind, amount); see live._apply
def _common(ty):
    """the SYN2 names every type shares a meaning for"""
    return {
        "CAP": (("rate", 0, "exp", -1.0),),
        "IND": (("rate", 0, "exp", -0.6), ("loss", 0, "exp", 0.6)),
        "RES": (("loss", 0, "exp", -1.5),),
        "LEAK": (("leak", 0, "expq", 3.0),),
        "PROBE": (("pv", 0, "expp", 2.0), ("pj", 0, "expp", -2.0)),
        "SAT": (("sat", 0, "mulq", 4.0),),
        "RAIL": (("drop", 0, "mulq", 1.5), ("inj", 0, "mulq", 0.6)),
        "SAG": (("drop", 0, "add", 0.6),),
        "AVAL": (("tr", 0, "mulq", 2.0), ("jit", 0, "add", 0.6)),
        "DIOD": (("th", 0, "exp", -1.5),),
        "HYST": (("hy", 0, "hyst", 0.45),),
        "BIAS": (("bias", 0, "add", 0.15),),
        "CHAOS": (("jit", 0, "add", 1.0),),
        "COUP": (("rate", 0b111000000000, "exp", 0.8), ("tr", 0, "exp", 1.0)),
        "WARP": (("rate", 0b101010101010, "exp", 0.5), ("rate", 0b010101010101, "exp", -0.5)),
        "BODY": (("loss", 0b11, "exp", 1.5),),
    }


MODS = {
    "KICK": {**_common("KICK"),
             "THMP": (("inj", 0b0100, "exp", 2.0), ("pj", 0b1, "exp", 1.0)),
             "DROP": (("drop", 0, "exp", 2.0),),
             "COMP": (("sat", 0, "exp", 2.0),),
             "BODY": (("tr", 0b1000, "exp", 2.0), ("loss", 0b10001, "exp", 1.0))},
    "SNARE": {**_common("SNARE"),
              "SNAP": (("inj", 0b1000, "exp", 2.0), ("ilen", 0, "exp", -1.0)),
              "WOOD": (("rate", 0b10, "exp", 0.5), ("loss", 0b111, "exp", 1.0)),
              "METL": (("rate", 0b1111000, "exp", 0.6), ("pv", 0b101000, "exp", 1.5)),
              "WIRE": (("tr", 0, "exp", 2.0), ("pf", 0, "exp", 2.0), ("jit", 0, "exp", 1.0))},
    "HAT": {**_common("HAT"),
            "OPEN": (("loss", 0, "exp", 3.0), ("leak", 0, "exp", 3.0)),
            "WOSH": (("tr", 0, "exp", 1.5), ("pf", 0, "exp", 2.0)),
            "METL": (("rate", 0, "exp", 0.3), ("pv", 0, "exp", 2.0)),
            "DISS": ()},                         # RIFT v0.44: METAL's ratios (live.Hit), CHIK's place
    "CLAP": {**_common("CLAP"),
             "CLMP": (("th", 0b1111, "exp", -1.5),),
             "REBD": (("leak", 0b1, "exp", 2.0), ("jit", 0, "exp", 1.0)),
             "COMP": (("sat", 0, "exp", 2.0),),
             "TAIL": (("loss", 0, "exp", 2.0), ("leak", 0b100000, "exp", 2.0))},
    "CYMBAL": {**_common("CYMBAL"),
               "TIN": (("pv", 0, "exp", 2.0), ("rate", 0, "exp", 0.3)),
               "SHIM": (("tr", 0, "exp", 2.0), ("jit", 0, "exp", 1.0), ("pf", 0, "exp", 1.5)),
               "SPAN": (("rate", 0b101010101010, "exp", 0.6), ("rate", 0b010101010101, "exp", -0.4)),
               "RING": (("loss", 0, "exp", 2.5), ("leak", 0, "exp", 2.5))},
    "TOM": {**_common("TOM"),
            "PAD": (("ilen", 0, "exp", 2.0), ("tr", 0, "exp", -2.0)),
            "THMP": (("drop", 0, "exp", 2.0), ("inj", 0b10, "exp", 2.0)),
            "RING": (("loss", 0, "exp", 2.0),),
            "ROOM": (("leak", 0b110000, "exp", 3.0), ("pv", 0b110000, "exp", 2.0))},
}
MODS_SHARED = {
    "QNTY": (("inj", 0, "exp", 2.0),),
    "POL": (("inj", 0b10101010, "mulq", -2.0),),
    "PULS": (("ilen", 0, "exp", 2.0),),
    "SLEW": (("sat", 0, "mulq", -0.7),),
    "MORPH": (("rate", 0b101010101010, "exp", 0.4), ("rate", 0b010101010101, "exp", -0.4)),
    "LAYER": (("pf", 0, "mulq", 4.0), ("tr", 0, "mulq", 1.0)),
    "MEM": (("mem", 0, "add", 0.9),),
    "DIFF": (("loss", 0, "mulq", -0.7), ("leak", 0, "mulq", -0.7)),
}
# RIFT v0.49 (the owner's audit of 2026-12-04: LAYER, SLEW and POL barely moved most drums): stronger rows on KICK,
# SNARE, CLAP and TOM; HAT (its pages are its metal's since v0.49) and CYMBAL (the owner: "i wouldnt change anything")
# keep MODS_SHARED's. LAYER: more of the flux and the breakdown; SLEW: the edges' rates fall with the charge too (a
# glide); POL: the odd nodes pushed the other way even where the type injects nothing there (push-pull on every drum)
MODS_V050 = {
    "LAYER": (("pf", 0, "mulq", 16.0), ("tr", 0, "mulq", 3.0)),
    "SLEW": (("sat", 0, "mulq", -0.7), ("drop", 0, "add", 0.6)),
    "POL": (("inj", 0b10101010, "mulq", -2.0), ("inj", 0b10101010, "add", -0.6)),
}
V050_TYPES = ("KICK", "SNARE", "CLAP", "TOM")
# RIFT v0.52 (the v0.49 review's 2K-B1, Discord Q-R-3's neighbour): TOM's LAYER did nothing (its circuit has no breakdown, so
# pf and tr have nothing to move). On TOM it raises the nodes' voltage swing (pv), x 1 at 0 (bit for bit as before) to x 4 at 127:
# measured in the model, rms 0.138 -> 0.355, the -40 dB tail 1.49 -> 2.0 s, the centroid 317 -> 543 Hz (a fuller, longer,
# brighter body), the peak 0.65 (under the 0.9 ceiling)
MODS_V052_TOM = {"LAYER": (("pv", 0, "mulq", 3.0),)}


# -- compiled: what the DSP's table holds, and what live.Hit reads (one source for both) -----------------------
TARGETS = ("rate", "loss", "th", "tr", "jit", "drop", "pj", "hy", "leak", "inj", "pv", "pf", "sat", "ilen", "bias", "mem")
EDGE_T, NODE_T = TARGETS[:8], TARGETS[8:11]
KINDS = ("exp", "expq", "expp", "mulq", "add", "hyst")
TOPOS = ("AUTO", "CHAIN", "RING", "LATT", "BRCH", "BRDG", "LAM")
N_MAX, E_MAX = 8, 12


def compiled(ty: str, types: tuple, own: dict, circ: dict, shared: tuple) -> dict:
    """the type's table: its base arrays (edges cycled at run time), its topologies (edge lists and the edge
    counts at NORM and ECO), its INJ and PICK patterns (unit sums), and its modulation rows by control index
    (0..31: page 1 at 0..7, SYN2 at 8..15, SYN3 at 16..23)"""
    b = BASE[ty]
    n = b["nodes"]
    topo = []
    for t in TOPOS:
        es = [tuple(e) for e in b["edges"]] if t == "AUTO" else topology(t, n, len(b["edges"]))
        e_norm = len(es)
        e_eco = max(3, (2 * e_norm + 2) // 3)
        topo.append((e_norm, e_eco, [e[0] for e in es] + [0] * (E_MAX - e_norm), [e[1] for e in es] + [0] * (E_MAX - e_norm)))
    half = n // 2
    inj_pat = []
    for m in ("SINGLE", "DUAL", "OPPOS", "SCATTER"):
        x = [0.0] * N_MAX
        if m == "SINGLE":
            x[0] = 1.0
        elif m == "DUAL":
            x[0] = x[half] = 0.5
        elif m == "OPPOS":
            x[0], x[half] = 0.5, -0.5
        else:
            x[:n] = [(1.0 if i % 2 == 0 else -1.0) / n for i in range(n)]
        inj_pat.append(x)
    names = {}
    for i, nm in enumerate(own[ty]):
        names[nm] = 4 + i
    for i, nm in enumerate(circ[ty]):
        names.setdefault(nm, 8 + i)
        names[("C", nm)] = 8 + i
    rows = []
    for nm, rs in MODS[ty].items():
        if nm in own[ty]:
            idx = 4 + own[ty].index(nm)
        elif nm in circ[ty]:
            idx = 8 + circ[ty].index(nm)
        else:
            continue
        for (tgt, which, kind, amt) in rs:
            rows.append((idx, TARGETS.index(tgt), which, KINDS.index(kind), amt))
    # a name both own and SYN2 (KICK's BODY? no; TOM's BODY is SYN2, its RING own): each its own rows above
    for i, nm in enumerate(shared):
        for (tgt, which, kind, amt) in (MODS_V052_TOM if ty == "TOM" and nm in MODS_V052_TOM else
                                        MODS_V050 if ty in V050_TYPES and nm in MODS_V050 else MODS_SHARED)[nm]:
            rows.append((16 + i, TARGETS.index(tgt), which, KINDS.index(kind), amt))
    rows.sort(key=lambda r: r[0])
    return dict(n=n, e_base=len(b["edges"]), topo=topo, inj_pat=inj_pat, rows=rows, **{k: b[k] for k in
                ("rate", "loss", "th", "tr", "jit", "drop", "diode", "pj", "leak", "inj", "pv", "pf", "sat", "ilen", "gain")})
