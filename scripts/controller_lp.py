# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Launchpad X drawn in HTML for the Controller manual (scripts/make_controller.py puts each one where its fragment says
<!--@lp NAME-->), after Launchpad 95's manual: a dark body, rounded pads with a radial gradient per colour, round top and side
buttons, a word in each pad saying what it does, and a legend of the colours under each drawing.

The colours are jank's own (jank's core/jank_lpnote.h JLN_COLOR_*, jank_lpapp.h JLAPP_*, jank_lpstep.h JLST_COLOR_*,
jank_lpmix.h JLMX_COLOR_*, jank_lpsess.h JLSS_COLOR_*): Launchpad X palette indexes, each drawn with an RGB close to the
Launchpad's. A pad is (index, label) or (index, label, "pulse" | "flash")."""
from __future__ import annotations

import html

# palette index: (class, background RGB, text colour, name)
PALETTE = {
    0: ("c0", "#3a3a3a", "#9a9a9a", "off"),
    1: ("c1", "#555555", "#cfcfcf", "dark grey"),
    3: ("c3", "#f4f4f4", "#333", "white"),
    5: ("c5", "#ff3b2f", "#2a0a08", "red"),
    7: ("c7", "#6b1d18", "#e8b9b5", "red, third"),
    9: ("c9", "#ff9d2a", "#3a2205", "amber"),
    11: ("c11", "#6b4214", "#f0d3b0", "amber, third"),
    13: ("c13", "#ffec2e", "#3a3505", "yellow"),
    15: ("c15", "#6b6316", "#efe9b0", "yellow, third"),
    17: ("c17", "#86ff3a", "#1c3a08", "lime (pan)"),
    21: ("c21", "#2eff3a", "#073a0b", "green"),
    23: ("c23", "#166b1c", "#bfe9c2", "green, third"),
    25: ("c25", "#2ee86a", "#073a19", "green (volume)"),
    29: ("c29", "#2effc0", "#07392b", "mint"),
    31: ("c31", "#166b52", "#bfe9dc", "mint, third"),
    37: ("c37", "#3ad7ff", "#06323d", "light blue"),
    38: ("c38", "#1f7d96", "#d2f1fa", "light blue, half"),
    39: ("c39", "#164a59", "#bfe3ee", "light blue, third"),
    43: ("c43", "#2a3a8f", "#d0d6f5", "dark blue"),
    45: ("c45", "#3b5bff", "#f0f3ff", "blue"),
    46: ("c46", "#25267a", "#d3d3f5", "blue, half"),
    47: ("c47", "#1a2566", "#c9cff0", "blue, third"),
    49: ("c49", "#9a42d6", "#f6ecfc", "purple, half"),
    53: ("c53", "#ff3ccc", "#3a0730", "pink"),
    55: ("c55", "#6b1a57", "#f3c3e8", "pink, third"),
    60: ("c60", "#ff6b24", "#3a1505", "orange (sends)"),
}


def css() -> str:
    """the drawings' style: the Launchpad body, pads, round buttons, the colours, the legend"""
    out = [
        ".lp-wrap { overflow-x: auto; margin: var(--sp-3) 0; }",
        "table.launchpad { border: 2px solid #777; background: #262626; padding: 18px; border-collapse: separate; border-spacing: 6px;"
        " border-radius: 12px; width: auto; margin: 0; font: 10px/1.15 Arial, Helvetica, sans-serif; }",
        "table.launchpad td { box-sizing: content-box; width: 54px; height: 54px; min-width: 54px; padding: 1px; border: 0; border-radius: 5px;"
        " text-align: center; vertical-align: middle; overflow-wrap: anywhere; }",
        "table.launchpad tr.top td, table.launchpad td.side { border: 1px solid #111; border-radius: 50%; width: 46px; height: 46px; min-width: 46px; }",
        "table.launchpad td.logo { background: transparent; }",
        "table.launchpad td.pulse { animation: lp-pulse 1.6s ease-in-out infinite; }",
        "table.launchpad td.flash { animation: lp-flash 0.5s steps(1) infinite; }",
        "@keyframes lp-pulse { 50% { filter: brightness(0.45); } }",
        "@keyframes lp-flash { 50% { background: #3a3a3a; color: #9a9a9a; } }",
        "@media (prefers-reduced-motion: reduce) { table.launchpad td.pulse, table.launchpad td.flash { animation: none; } }",
        "ul.lp-legend { list-style: none; padding: 0; margin: 0 0 var(--sp-3); display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: var(--fs-2); }",
        "ul.lp-legend li { display: flex; align-items: center; gap: 6px; }",
        "ul.lp-legend .sw { width: 14px; height: 14px; border-radius: 3px; border: 1px solid #111; display: inline-block; }",
    ]
    for cls, rgb, ink, _ in PALETTE.values():
        out.append(f"table.launchpad td.{cls}, .sw.{cls} {{ background: radial-gradient(ellipse at center, {rgb} 15%, color-mix(in srgb, {rgb} 72%, #000) 99%);"
                   f" color: {ink}; }}")
    return "\n".join(out) + "\n"


def _cell(p, extra: str = "") -> str:
    idx, label = p[0], p[1]
    cls = [PALETTE[idx][0]] + ([p[2]] if len(p) > 2 else []) + ([extra] if extra else [])
    return f'<td class="{" ".join(cls)}">{html.escape(label)}</td>'


def board(top, rows, side, legend, label: str) -> str:
    """top: 8 buttons; rows: 8 rows of 8 pads, the top row first; side: 8 scene buttons, scene 1 first; legend: (index, meaning)"""
    assert len(top) == 8 and len(rows) == 8 and len(side) == 8 and all(len(r) == 8 for r in rows), label
    out = [f'<div class="lp-wrap"><table class="launchpad" aria-label="{html.escape(label)}">',
           '<tr class="top">' + "".join(_cell(b) for b in top) + '<td class="logo"></td></tr>']
    for r, s in zip(rows, side):
        out.append("<tr>" + "".join(_cell(p) for p in r) + _cell(s, "side") + "</tr>")
    out.append("</table></div>")
    items = "".join(f'<li><span class="sw {PALETTE[i][0]}"></span>{html.escape(m)}</li>' for i, m in legend)
    return "\n".join(out) + f'\n<ul class="lp-legend">{items}</ul>\n'


# ---- the buttons of each screen
def top_row(mode: str, up=21, down=21, left=23, right=21):
    note = 37 if mode == "note" else 39
    custom = {"melodic": 21, "drum": 9}.get(mode, 23)
    capture = 29 if mode == "mixer" else 31
    session = 3 if mode == "session" else 1
    arrows = {"note": ("octave up", "octave down", "prev track", "next track"),
              "melodic": ("octave up", "octave down", "prev track", "next track"),
              "drum": ("", "", "prev track", "next track"),
              "mixer": ("tracks 1-8", "tracks 9-16", "", ""),
              "session": ("banks A-D", "banks E-H", "", "")}[mode]
    return [(up, arrows[0]), (down, arrows[1]), (left, arrows[2]), (right, arrows[3]), (session, "Session"),
            (note, "Note"), (custom, "Custom"), (capture, "Capture")]


PLAY_SIDE = [(0, ""), (0, ""), (0, ""), (0, ""), (23, "start / stop"), (55, "Delete (hold)"), (0, ""), (7, "Record")]
DARK = (0, "")
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = [0, 2, 4, 5, 7, 9, 11]


def _diatonic(y: int, x: int):
    """the default layout, C major, a row up = 3 scale steps (jank_lpnote.c pad_index, horizontal diatonic)"""
    deg = (x + 3 * y) % 7
    colour = 49 if deg == 0 else 37 if deg in (2, 4) else 38
    return (colour, NAMES[MAJOR[deg]])


def _chromatic(y: int, x: int):
    pc = (x + 5 * y) % 12
    colour = 49 if pc == 0 else 37 if pc in (4, 7) else 38 if pc in MAJOR else 43
    return (colour, NAMES[pc])


def note_rows(fn, note_rows_count: int = 8):
    return [[fn(y, x) for x in range(8)] for y in range(note_rows_count - 1, -1, -1)]


NOTE_LEGEND = [(49, "the root"), (37, "the scale's 3rd and 5th"), (38, "the other notes of the scale"), (21, "a note that sounds")]


def note_default() -> str:
    rows = note_rows(_diatonic)
    for y in range(8):                 # one note sounding (index 16 along the scale): every pad with that pitch lights
        for x in range(8):
            if x + 3 * y == 16:
                rows[7 - y][x] = (21, rows[7 - y][x][1])
    return board(top_row("note"), rows, PLAY_SIDE, NOTE_LEGEND, "Note mode, C major, diatonic")


def note_chromatic() -> str:
    return board(top_row("note"), note_rows(_chromatic), PLAY_SIDE,
                 NOTE_LEGEND[:3] + [(43, "a note outside the scale")], "Note mode, chromatic layout, C major")


def _tracks(colours) -> list:
    return [[(colours(t), f"T{t}") for t in range(1, 9)], [(colours(t), f"T{t}") for t in range(9, 17)]]


def note_trigger() -> str:
    rows = note_rows(_diatonic, 6) + _tracks(lambda t: 21 if t == 1 else 5 if t == 5 else 13)
    return board(top_row("note"), rows, PLAY_SIDE, [(13, "a track"), (21, "the current track"), (5, "a track that sounds")],
                 "Note mode with the track pads in TRIGGER")


def note_select() -> str:
    rows = note_rows(_diatonic, 6) + _tracks(lambda t: 9 if t == 1 else 3)
    return board(top_row("note"), rows, PLAY_SIDE, [(3, "a track"), (9, "the selected track")], "Note mode with the track pads in SELECT")


SCALES = ["Chromatic", "Ionian (Maj)", "Dorian", "Phrygian", "Lydian", "Mixolydian", "Aeolian (Min)", "Locrian", "Penta. Min",
          "Penta. Maj", "Melodic Minor", "Harmonic Min", "Whole Tone", "Blues", "Combo Minor", "Persian"]


def scale_page() -> str:
    rows = [
        [(7, "absolute root"), (21, "horizontal"), DARK, DARK, (7, "chords"), (5, "diatonic"), (7, "chromatic"), (37, "track pads")],
        [(23, "C#"), (23, "D#"), (45, "relative scale"), (23, "F#"), (23, "G#"), (23, "A#"), (45, "5th back"), DARK],
        [(21, "C"), (23, "D"), (23, "E"), (23, "F"), (23, "G"), (23, "A"), (23, "B"), (45, "5th fwd")],
        [(9, "scales 1-16"), (11, "17-32"), (11, "33-36"), DARK, DARK, DARK, DARK, DARK],
        [(45 if i == 1 else 47, n) for i, n in enumerate(SCALES[:8])],
        [(47, n) for n in SCALES[8:16]],
    ] + _tracks(lambda t: 9 if t == 1 else 3)
    return board(top_row("note"), rows, PLAY_SIDE,
                 [(21, "on: the key, horizontal"), (5, "on: absolute root, the layout"), (45, "the scale in use, relative scale, circle of fifths"),
                  (9, "the page of scales shown"), (3, "a track (a press selects it)")], "The scale page, Note held")


def _steps(trigs, head):
    rows = []
    for r in range(4):
        row = []
        for c in range(8):
            s = r * 8 + c + 1
            row.append((5 if s == head and s in trigs else 45 if s == head else 21 if s in trigs else 1, str(s)))
        rows.append(row)
    return rows


def _lower(left, page_pads=True):
    """the lower half: the 4 x 4 on the left given; the 4 x 4 on the right is the loop selector, one pad a block of 8 steps
    (blocks 1-4 on its top row, 5-8 below, and so on: 16 blocks, 128 steps): the looped blocks bright green (here 1 and 2),
    the other blocks of the clip dim green (3 and 4), blocks past the clip's end dark; a pad past the end, pressed, makes the clip longer"""
    pages = ([[(21, "blk 1"), (21, "blk 2"), (23, "blk 3"), (23, "blk 4")]] + [[DARK] * 4 for _ in range(3)]) if page_pads \
        else [[DARK] * 4 for _ in range(4)]
    return [left[i] + pages[i] for i in range(4)]


def step_melodic() -> str:
    notes = [[48, 50, 52, 53], [55, 57, 59, 60], [62, 64, 65, 67], [69, 71, 72, 74]]
    def key(n):
        pc = n % 12
        return (3 if n == 55 else 49 if pc == 0 else 37 if pc in (4, 7) else 38, NAMES[pc])
    left = [[key(n) for n in row] for row in reversed(notes)]
    rows = _steps({1, 4, 7, 9, 12, 15, 17, 20, 23, 25, 28, 31}, 6) + _lower(left)
    return board(top_row("melodic", left=23), rows, PLAY_SIDE,
                 [(21, "a step with a trig / a block that loops"), (23, "a block that does not loop"), (1, "a step without"), (45, "the playhead on an empty step"),
                  (5, "the playhead on a step that plays"), (3, "the picked note"), (49, "the root")], "Melodic step mode")


def step_drum() -> str:
    left = [[(21 if t == 1 else 5 if t == 6 else 13, f"T{t}") for t in range(r * 4 + 1, r * 4 + 5)] for r in range(4)]
    rows = _steps({1, 5, 9, 13, 17, 21, 25, 29}, 9) + _lower(left)
    return board(top_row("drum", up=0, down=0, left=23), rows, PLAY_SIDE,
                 [(21, "a trig / the track shown"), (1, "no trig"), (5, "the playhead on a trig / a track that plays"),
                  (13, "a track")], "Drum step mode")


MIX_SIDE_LABELS = ["volume", "pan", "delay", "reverb", "chorus", "mute", "solo", ""]


def _mix_side(view: str):
    sides = []
    for i, name in enumerate(MIX_SIDE_LABELS):
        if i < 5:
            sides.append((13 if view == name else 15, name))
        elif i == 5:
            sides.append((13 if view == "mutesolo" else 15, "mute"))
        elif i == 6:
            sides.append((45 if view == "mutesolo" else 47, "solo"))
        else:
            sides.append(DARK)
    return sides


def mixer_overview() -> str:
    rows = [[(25, f"vol {t}") for t in range(1, 9)], [(17, f"pan {t}") for t in range(1, 9)],
            [(60, "delay")] * 8, [(60, "reverb")] * 8, [(60, "chorus")] * 8,
            [(15 if t == 3 else 13, f"mute {t}") for t in range(1, 9)],
            [(45 if t == 5 else 47, f"solo {t}") for t in range(1, 9)], [DARK] * 8]
    return board(top_row("mixer", up=23, down=21, left=0, right=0), rows, _mix_side(""),
                 [(25, "volume"), (17, "pan"), (60, "the sends"), (13, "not muted"), (15, "muted"), (45, "soloed"),
                  (47, "not soloed"), (15, "a view button")], "The mixer overview, tracks 1-8")


def mixer_volume() -> str:
    lit = [7, 5, 6, 8, 4, 6, 3, 0]
    rows = [[(25, "") if lit[c] >= 8 - r else DARK for c in range(8)] for r in range(8)]
    rows[7] = [(25 if lit[c] else 0, f"T{c + 1}") for c in range(8)]
    return board(top_row("mixer", up=23, down=21, left=0, right=0), rows, _mix_side("volume"),
                 [(25, "the volume, up to that pad's step"), (13, "the view shown"), (15, "the other views")],
                 "The mixer's volume faders, tracks 1-8")


def mixer_mutesolo() -> str:
    rows = [[DARK] * 8 for _ in range(4)]
    rows += [[(15 if t == 3 else 13, f"mute {t}") for t in range(1, 9)], [(13, f"mute {t}") for t in range(9, 17)],
             [(45 if t == 5 else 47, f"solo {t}") for t in range(1, 9)], [(47, f"solo {t}") for t in range(9, 17)]]
    return board(top_row("mixer", up=23, down=21, left=0, right=0), rows, _mix_side("mutesolo"),
                 [(13, "not muted"), (15, "muted"), (45, "soloed"), (47, "not soloed")], "Mute and solo, all 16 tracks")


def session() -> str:
    def pad(bank: str, n: int):
        name = f"{bank}{n:02d}"
        if name == "A01":
            return (21, name, "pulse")
        if name == "A05":
            return (21, name, "flash")
        if name in ("B01", "B02", "B03"):
            return (23, name)
        if name in ("A02", "A03", "A04", "A09", "C01", "C02", "D01"):
            return (7, name)
        return (0, name)
    rows = [[pad(b, n) for n in range(start, start + 8)] for b in "ABCD" for start in (1, 9)]
    side = [DARK] * 4 + [(21, "start / stop"), (55, "Delete (hold)"), DARK, (7, "Record")]
    return board(top_row("session", up=23, down=21, left=0, right=0), rows, side,
                 [(21, "playing (pulsing); cued (flashing, stage 8)"), (23, "in the chain (stage 8)"), (7, "holds trigs"),
                  (0, "empty")], "The session page, banks A-D")


DIAGRAMS = {
    "note": note_default, "note-chromatic": note_chromatic, "note-trigger": note_trigger, "note-select": note_select,
    "scale": scale_page, "step-melodic": step_melodic, "step-drum": step_drum, "mixer": mixer_overview,
    "mixer-volume": mixer_volume, "mixer-mutesolo": mixer_mutesolo, "session": session,
}
