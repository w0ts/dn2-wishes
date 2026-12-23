"""CHORUS on the ColdFire (RIFT v0.33; owner, 2026-11-28: "bump that monomachine chorus for the fx machine up to
the next build"): its machine type, its names and the records its sixteen controls ride. No numpy: the build
imports this.

An FX machine, as CONTACT: a track whose voice is another sound, chosen by SRC (the input, or another track's
block), trimmed by GAIN, played while the track has a note, through the track's own filter, amp, pan, sends,
LFOs and locks. Here that sound goes through the Monomachine's CHORUS, the Monomachine's own DSP code as
kittito ported it (dnfw.mfx2.chorus), in mono (an FX track's voice is mono: WID has no place).

Page 1, FX1 CHORUS: SRC GAIN DEL DEP / SPD MIX FB LEV.
Page 2, FX2 TONE: LP TRIG and six unused.
A track is one machine or another, so they ride ORGAN's records as CONTACT's do.
"""

from __future__ import annotations

from ..fascia import machines as FM
from ..organ import machines as OM

TYPE = 44  # Multitone (2026-12-10): RIFT's own block 35..47 (registry line 4) / was: after CONTACT's 27
KIND = TYPE - 4
LONG, SHORT = "Chorus", "CHR"
LISTED = True
FX = True                                  # MACHINE SEL's FX section, as CONTACT

SOURCES = ("IN", "IN L", "IN R") + tuple(f"T{n}" for n in range(1, 17))   # SRC: as CONTACT's
PAGES = {"FX1 CHORUS": ("SRC", "GAIN", "DEL", "DEP", "SPD", "MIX", "FB", "LEV"),
         "FX2 TONE": ("LP", "TRIG", "U3", "U4", "U5", "U6", "U7", "U8")}
CONTROLS = tuple(c for page in PAGES.values() for c in page)
LIVE = ("SRC", "GAIN", "DEL", "DEP", "SPD", "MIX", "FB", "LEV", "LP", "TRIG")
RIDES = dict(zip(CONTROLS, list(OM.RIDES.values())[:len(CONTROLS)]))
SLOTS = {c: FM.SLOTS[RIDES[c]] for c in CONTROLS}
TRIGS = ("OFF", "ON")
CHOICES = {"SRC": SOURCES, "TRIG": TRIGS}
LABELS = {c: (c if c in LIVE else "-") for c in CONTROLS}
LONG_NAMES = {"SRC": "Source", "GAIN": "Input Gain", "DEL": "Delay Time", "DEP": "Sweep Depth",
              "SPD": "Sweep Speed", "MIX": "Dry/Wet Mix", "FB": "Feedback", "LEV": "Level",
              "LP": "Lowpass", "TRIG": "Trig Restart", **{f"U{j}": "Unused" for j in range(3, 9)}}
BOX = {"SRC": "SRC", "TRIG": "TRIG"}
OPT_DEFAULTS = {"SRC": 0, "TRIG": 1}
# the Monomachine's start values (kittito's dnfw.mfx.pages START: DEL 64 DEP 64 SPD 64 MIX 127 FB 0 LP 127)
KNOB_DEFAULTS = {"GAIN": 96, "DEL": 64, "DEP": 64, "SPD": 64, "MIX": 127, "FB": 0, "LEV": 100, "LP": 127,
                 **{f"U{j}": 0 for j in range(3, 9)}}
NO_LFO = tuple(c for c in CONTROLS if RIDES[c] in FM.NO_LFO) + tuple(c for c in CONTROLS if c not in LIVE)   # (the unused U3..U8: named -, left out of the LFO list)
BIPOLAR = ()
PAGE_TITLES = tuple(PAGES)
PAGE_SUBTITLES = tuple(f"{LONG} {t.split(' ', 1)[1].capitalize()}" for t in PAGES)
UNUSED_RECORDS = tuple(r for r in (FM.SLOTS[x][0] for x in FM.CONTROLS) if r not in {SLOTS[c][0] for c in CONTROLS}) \
    + tuple(OM.UNUSED_RECORDS)
FM_SLOT_FIRST, FM_SLOT_LAST, FM_OWNED = FM.FM_SLOT_FIRST, FM.FM_SLOT_LAST, FM.FM_OWNED
GAIN_UNITY = 96                            # GAIN: as CONTACT's ((k - 96) x 12/31 dB; 0 off)

assert set(KNOB_DEFAULTS) | set(OPT_DEFAULTS) == set(CONTROLS)
assert set(LIVE) <= set(CONTROLS)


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


def gain_db(k: int) -> float | None:
    """GAIN's dB (None: off)"""
    return None if k <= 0 else (k - GAIN_UNITY) * 12.0 / 31.0


def c_header() -> str:
    """the tables csrc/ reads, as CONTACT's, prefix chr_"""
    q = chr(34)
    rows = [SLOTS[c] for c in CONTROLS]
    names: list[str] = []
    at = []
    for c in CONTROLS:
        at.append(len(names) if is_choice(c) else 0)
        if is_choice(c):
            names += list(CHOICES[c])
    if any(len(n) > 5 for n in names) or any(len(x) > 5 for x in LABELS.values()):
        raise ValueError("a CHORUS name is too long for its box or its label")
    dw = default_words()
    nolfo = [SLOTS[c][0] for c in NO_LFO] or [0]

    def arr(xs):
        return ", ".join(str(x) for x in xs)
    return "\n".join([
        "/* CHORUS (dnfw.chorus.machines) */",
        f"#define CHR_TYPE {TYPE}", f"#define CHR_KIND {KIND}", f"#define CHR_N {len(CONTROLS)}",
        f"#define CHR_PAGES {len(PAGES)}",
        f"static const unsigned short chr_rid[CHR_N] = {{{arr(r for r, _s, _l, _t in rows)}}};",
        f"static const unsigned char chr_slot[CHR_N] = {{{arr(s for _r, s, _l, _t in rows)}}};",
        f"static const unsigned char chr_lo[CHR_N] = {{{arr(lo for _r, _s, lo, _t in rows)}}};",
        f"static const unsigned char chr_top[CHR_N] = {{{arr(t for _r, _s, _l, t in rows)}}};",
        f"static const unsigned char chr_choices[CHR_N] = {{{arr(len(CHOICES[c]) if is_choice(c) else 0 for c in CONTROLS)}}};",
        f"static const unsigned char chr_choice_at[CHR_N] = {{{arr(at)}}};",
        f"static const char chr_choice_name[{len(names)}][8] = {{{', '.join(q + n + q for n in names)}}};",
        f"static const char chr_choice_box[{len(names)}][5] = {{{', '.join(q + n[:4] + q for n in names)}}};",
        f"static const unsigned char chr_bipolar[CHR_N] = {{{arr(int(c in BIPOLAR) for c in CONTROLS)}}};",
        f"static const char chr_label[CHR_N][6] = {{{', '.join(q + LABELS[c] + q for c in CONTROLS)}}};",
        f"static const unsigned short chr_default[CHR_N] = {{{arr(dw[c] for c in CONTROLS)}}};",
        f"static const unsigned char chr_live[CHR_N] = {{{arr(int(c in LIVE) for c in CONTROLS)}}};",
        f"#define CHR_NOLFO_N {len(nolfo)}",
        f"static const unsigned short chr_nolfo[CHR_NOLFO_N] = {{{arr(nolfo)}}};",
        "",
    ])
