"""(ours, 2.0 rift lamps) the pages of RIFT's ten machines: what csrc/rift/page.c draws them from, as C for wr_gen.h
(dnfw.waverider.msel mgenie3_c). A lamp's class 3 description (desc.py; its format is unchanged) gives a machine's
records, tops, defaults and choices' names; this gives each control what the description has no room for: its symbol, its
real label (up to five letters), and whether it has a middle.

LINE_GLYPHS, _LINE_OF, SPL_LINE, STR_LINE, line_glyph and jnc_line are RIFT's own (DN2-Rift, De-Pattern, AGPL-3.0: LICENSE
here), taken from its src/dnfw/waverider/pages.py at the commit VENDOR.json records; the labels, middles, box words,
JUNCTION's bitmaps and LIGATURE's wirings are read from the vendored machine modules. No numpy.
"""
from __future__ import annotations

import importlib
import json
import pathlib

from . import desc as D

# -- RIFT's, src/dnfw/waverider/pages.py ---------------------------------------------------------------------------------
LINE_GLYPHS = ("ARC", "TUNE", "LEV", "DECAY", "ATTACK", "PULSE", "DOTS", "FM", "FOLD", "POS", "RAYS", "SPREAD",
               "NOISE", "RATE", "STRC", "SINE", "PIPE", "BOW", "GAP", "CLMP", "MEM", "SIZE", "PEAK", "DAMP")
_LINE_OF = {
    "TUNE": ("TUNE", "MTUN", "SHIFT", "GLISS", "BEND", "FINE"),
    "LEV": ("LEV", "LEVL", "MIX", "MIXT", "HIT", "PVEL", "VSNS"),
    "DECAY": ("DEC", "PDEC", "SPEECH", "DRIFT", "REL"),
    "DAMP": ("DAMP",),
    "ATTACK": ("ATK", "CHIFF", "BLOM", "PERC"),
    "PULSE": ("HARD", "CLIK", "KCLK", "SNAP", "PNCH", "AMD", "STRK", "FELT"),
    "DOTS": ("DUST", "GRAIN", "DENS", "PART", "SCRAP", "WATR", "GRAN", "GDEN", "GRIT"),
    "FM": ("TZFM", "RING", "SIDE", "GFM", "EP"),
    "FOLD": ("FOLD", "CHAR", "ROUGH", "DRIV", "OVER"),
    "POS": ("POS", "EQF", "CNTX", "CNTY"), "RAYS": ("BRIT", "FORM", "EDGE", "EQG", "TONE", "ROT"),
    "SPREAD": ("SPREAD", "CELESTE", "VOICES", "COUP", "FLTW", "GSPR", "GSIZ", "SIZX", "SIZY"),
    "NOISE": ("AIR", "WIND", "TURB", "BRTH", "BREK", "BUZZ", "VARY", "EXCT", "DRFT"),
    "RATE": ("TREM", "TRATE", "ROTR", "RSPD", "LFO1", "LFO2", "VIBR", "AMF", "RATIO"),
    "STRC": ("STRC",), "SINE": ("FDBK", "MORPH", "LPG", "MCHR", "WARP"),
    "BOW": ("SPEED", "ROSIN", "INST"),
}
# SPALL's and STRATA's own: their words mean other things on other machines
SPL_LINE = {"SIZE": "SIZE", "GAP": "GAP", "CLMP": "CLMP", "MEM": "MEM", "FRQA": "PEAK", "FRQB": "PEAK",
            "RING": "DECAY", "SPRD": "SPREAD", "MIX": "LEV"}
STR_LINE = {"SCAN": "STRC", "SIZE": "SPREAD", "DENS": "DOTS", "MASS": "RAYS", "COHE": "FM", "TURB": "NOISE",
            "EROD": "GAP", "LEV": "LEV", "MRPH": "SINE", "BLUR": "SPREAD", "TUNE": "TUNE", "SHFT": "TUNE",
            "FORM": "RAYS", "WARP": "SINE", "BED": "NOISE", "RING": "FM", "BRTH": "ATTACK", "DETH": "DECAY",
            "SPRD": "SPREAD", "FLOW": "RATE", "SETL": "POS", "SEED": "DOTS", "DRV": "FOLD", "VELS": "LEV"}


def line_glyph(name: str, own: dict | None = None) -> int:
    if own and name in own:
        return LINE_GLYPHS.index(own[name])
    for g, names in _LINE_OF.items():
        if name in names:
            return LINE_GLYPHS.index(g)
    if name.startswith("R") and name[1:].isdigit():
        return LINE_GLYPHS.index("PIPE")
    return LINE_GLYPHS.index("ARC")


def jnc_line(name: str) -> int:
    """JUNCTION's: its bitmaps (junction/glyphs.py) past the drawn ones; TUNE keeps the shared one"""
    from .junction import glyphs as G
    if name in G.NAMES:
        return len(LINE_GLYPHS) + G.NAMES.index(name)
    return LINE_GLYPHS.index("TUNE") if name == "TUNE" else LINE_GLYPHS.index("ARC")


# -- ours ----------------------------------------------------------------------------------------------------------------
F_MIDDLE, F_UNUSED, F_GAIN, F_OCTAVE = 1, 2, 4, 8       # rp_flag's bits (csrc/rift/page.c)
LABEL_MAX, BOX_MAX = 5, 4
FONT_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ+-./"
JNC, LIG, OWN_AT, OWN_N = "junction", "ligature", 4, 12


def modules() -> dict:
    return {e: importlib.import_module(f".{e}.machines", __package__) for e in D.ENGINES}


def controls(engine: str) -> list[tuple[str, str, int, int]]:
    """the engine's controls in page order: (control, label, symbol, flags)"""
    M = modules()[engine]
    labels = getattr(M, "LABELS", {})
    live = getattr(M, "LIVE", M.CONTROLS)
    own = {"spall": SPL_LINE, "strata": STR_LINE}.get(engine)
    out = []
    for c in M.CONTROLS:
        flags = (F_MIDDLE if c in getattr(M, "BIPOLAR", ()) else 0) | (0 if c in live else F_UNUSED) \
            | (F_GAIN if c == "GAIN" and hasattr(M, "GAIN_UNITY") else 0) \
            | (F_OCTAVE if engine == "fascia" and c == "TUNE" else 0)
        out.append((c, labels.get(c, c), jnc_line(c) if engine == JNC else line_glyph(c, own), flags))
    return out


def box_words() -> dict[str, str]:
    """a choice's name -> its word in the box, where RIFT's is not the name's first four letters"""
    out: dict[str, str] = {}
    for e, M in modules().items():
        box = getattr(M, "BOX", {})
        names = [n for ns in getattr(M, "CHOICES", {}).values() for n in ns]
        for n in (*names, *(M.PATCH_NAMES if e == LIG else ())):
            w = box.get(n, n)[:BOX_MAX]
            if out.setdefault(n, w) != w:
                raise ValueError(f"{e}: {n!r} has two box words, {out[n]!r} and {w!r}")
    return {n: w for n, w in out.items() if w != n[:BOX_MAX]}


def records() -> list[int]:
    """every record a RIFT machine's knob turns (their value texts are swapped while it is the active track's)"""
    return sorted({k.record for d in D.all_descs() for k in d.knobs})


def _q(s: str) -> str:
    return '"' + s + '"'


def _arr(xs) -> str:
    return "{" + ", ".join(str(x) for x in xs) + "}"


def _columns(rows) -> tuple[int, int, int]:
    """a 3 x 5 letter's rows ("101", ...) as its columns, bit 0 the top row"""
    return tuple(sum(1 << r for r, row in enumerate(rows) if row[b] == "1") for b in range(3))


def c_header() -> str:
    from .junction import glyphs as G
    from .ligature import wire as LV
    Ms = modules()
    J, L = Ms[JNC], Ms[LIG]
    ctl = {e: controls(e) for e in D.ENGINES}
    flat = [x for e in D.ENGINES for x in ctl[e]]
    if any(not 1 <= len(lab) <= LABEL_MAX or not lab.isascii() for _c, lab, _g, _f in flat):
        raise ValueError("a RIFT label is not 1..5 letters")
    at = [sum(len(ctl[e]) for e in D.ENGINES[:k]) for k in range(len(D.ENGINES) + 1)]
    box, recs = box_words(), records()
    own = [J.OWN[t] for t in J.TYPES]
    assert J.CONTROLS[OWN_AT:OWN_AT + OWN_N] == tuple([f"O{k}" for k in range(1, 5)] + [f"E{k}" for k in range(1, 9)])
    assert all(len(o) == OWN_N and all(len(x) <= LABEL_MAX for x in o) for o in own)
    font = json.loads((pathlib.Path(__file__).resolve().parents[1] / "font3x5.json").read_text())["glyphs"]
    types = list(LV.TYPES)
    tname = [LV.TYPE_NAMES[t] for t in types]
    fac = LV.factory()
    assert len(fac) == len(L.PATCH_NAMES) and all(len(w) == LV.WWORDS for w in fac)
    bitmaps = G.table()
    out = [
        "/* RIFT's ten machines' pages (dnfw.rift.pagetab; DN2-Rift, De-Pattern, AGPL-3.0: src/dnfw/rift/NOTICE.md) */",
        *(f"#define LG_{g} {i}" for i, g in enumerate(LINE_GLYPHS)),
        f"#define LG_JB0 {len(LINE_GLYPHS)}", f"#define LG_JB_N {len(G.NAMES)}",
        f"#define RP_N {len(D.ENGINES)}", f"#define RP_CTL {len(flat)}", f"#define RP_KNOBS {max(map(len, ctl.values()))}",
        f"#define RPF_MIDDLE {F_MIDDLE}", f"#define RPF_UNUSED {F_UNUSED}", f"#define RPF_GAIN {F_GAIN}",
        f"#define RPF_OCTAVE {F_OCTAVE}",
        f"#define RP_JNC_TYPE {J.TYPE}", f"#define RP_LIG_TYPE {L.TYPE}",
        f"#define RP_FX_A {Ms['contact'].TYPE}", f"#define RP_FX_B {Ms['chorus'].TYPE}",
        f"static const unsigned char rp_type[RP_N] = {_arr(Ms[e].TYPE for e in D.ENGINES)};",
        f"static const unsigned char rp_at[RP_N + 1] = {_arr(at)};",
        f"static const char rp_label[RP_CTL][6] = {_arr(_q(x[1]) for x in flat)};",
        f"static const unsigned char rp_glyph[RP_CTL] = {_arr(x[2] for x in flat)};",
        f"static const unsigned char rp_flag[RP_CTL] = {_arr(x[3] for x in flat)};",
        f"#define RP_RECS {len(recs)}",
        f"static const unsigned short rp_recs[RP_RECS] = {_arr(recs)};",
        f"#define RP_BOX_N {len(box)}",
        f"static const char rp_box[RP_BOX_N][2][8] = {_arr('{' + _q(n) + ', ' + _q(w) + '}' for n, w in box.items())};",
        f"#define RP_OWN_AT {OWN_AT}", f"#define RP_OWN_N {OWN_N}", f"#define RP_OWN_TYPES {len(own)}",
        f"static const char rp_own_label[RP_OWN_TYPES][RP_OWN_N][6] = {_arr(_arr(_q(x) for x in o) for o in own)};",
        f"static const unsigned char rp_own_glyph[RP_OWN_TYPES][RP_OWN_N] = {_arr(_arr(jnc_line(x) for x in o) for o in own)};",
        f"static const unsigned int jn_bmp[LG_JB_N][{G.H}] = {_arr(_arr(hex(r) for r in rows) for rows, _m in bitmaps)};",
        f"static const unsigned char jn_mode[LG_JB_N] = {_arr(m for _r, m in bitmaps)};",
        # characters 32..95 as three columns, bit 0 the top row (blank where the font has none)
        (f"static const unsigned char rp_font[64][3] = "
         f"{_arr(_arr(_columns(font[chr(c)]) if chr(c) in FONT_CHARS else (0, 0, 0)) for c in range(32, 96))};"),
        f"#define RP_LIG_NT {len(types)}", f"#define RP_LIG_NB {LV.NB}", f"#define RP_LIG_NP {len(fac)}",
        f"#define RP_LIG_WORDS {LV.WWORDS}",
        f"static const unsigned char lig_types[RP_LIG_NT] = {_arr(types)};",
        f"static const char lig_tshort[RP_LIG_NT][5] = {_arr(_q(L.TYPE_SHORT[n]) for n in tname)};",
        f"static const char lig_tset[RP_LIG_NT][2][5] = {_arr(_arr(_q(x) for x in L.TYPE_SETS[n]) for n in tname)};",
        f"static const char lig_bchar[{LV.NB + 1}] = {_q(L.BLOCK_CHARS)};",
        f"static const unsigned int lig_factory[RP_LIG_NP][RP_LIG_WORDS] = {_arr(_arr(hex(x) for x in w) for w in fac)};",
    ]
    return "\n".join(out) + "\n"
