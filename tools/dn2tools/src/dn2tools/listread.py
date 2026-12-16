"""Read the unit's list screens (MACHINE SEL, an insert's M.SEL, FX swaps ...) and pick an item by name, closed loop.

A list screen draws its items in the unit's 3x5 font on text lines 8 pixels apart (`LINE_Y`), glyphs on a 4-pixel
pitch; the highlighted item is an inverted bar (its row above the text lit). `read_items` turns a frame into the
items it shows, each with its text and whether it is highlighted. `pick` presses a key one step at a time, reading
the screen after every press, until the item named is the highlighted one: no key counts, so a list that wraps, a
press the unit dropped or a list that opened somewhere else cannot land on the wrong item (2026-12-14: blind
counts picked DIST for RECT and FILT for stock).

The glyphs are the unit's own, learned from its screens (`learn`, data/listfont.json); a glyph not learned yet
reads as '?', and a leading word of '?' (an item's icon) is not part of its name.
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass
from typing import Callable

from . import screen as S

LINE_Y = (12, 20, 28, 36, 44, 52)   # the top pixel row of each text line of a list
GLYPH_W, PITCH = 3, 4
WORD_GAP = 2                         # blank columns that end a word
ITEM_GAP = 6                         # blank columns that end an item
FONT_PATH = pathlib.Path(__file__).with_name("data") / "listfont.json"


@dataclass(frozen=True)
class Item:
    line: int          # 0..5, top first
    x0: int
    x1: int
    text: str          # its name, icon left out ('?' for a glyph not learned)
    highlighted: bool


def load_font(path: pathlib.Path = FONT_PATH) -> dict[tuple[int, ...], str]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text())["glyphs"]
    return {tuple(int(c) for c in key.split(",")): ch for key, ch in raw.items()}


def save_font(font: dict[tuple[int, ...], str], path: pathlib.Path = FONT_PATH) -> None:
    glyphs = {",".join(str(c) for c in key): ch for key, ch in sorted(font.items(), key=lambda kv: kv[1])}
    path.write_text(json.dumps({"about": "the unit's 3x5 list font: 3 column masks (bit 0 = top row) -> char, "
                                         "learned from its screens (dn2tools.listread.learn)",
                                "glyphs": glyphs}, indent=1) + "\n")


def _columns(frame: bytes, y0: int) -> tuple[list[int], list[bool]]:
    """-> each column's 5-row ink mask (bit 0 the top row) and whether it lies in a highlight bar"""
    ink, inv = [], []
    for x in range(S.W):
        bar = S.pixel(frame, x, y0 - 1)
        mask = 0
        for dy in range(5):
            if S.pixel(frame, x, y0 + dy) != bar:
                mask |= 1 << dy
        ink.append(mask)
        inv.append(bar)
    return ink, inv


def _runs(ink: list[int], x0: int, x1: int, gap: int) -> list[tuple[int, int]]:
    """-> the [start, end) runs of inked columns in x0..x1 split where GAP or more blank columns follow"""
    out: list[tuple[int, int]] = []
    start, blank = None, 0
    for x in range(x0, x1):
        if ink[x]:
            if start is None:
                start = x
            blank = 0
            end = x + 1
        elif start is not None:
            blank += 1
            if blank >= gap:
                out.append((start, end))
                start, blank = None, 0
    if start is not None:
        out.append((start, end))
    return out


def _word_glyphs(ink: list[int], a: int, b: int) -> list[tuple[int, ...]] | None:
    """a run of glyphs on the 4-pixel pitch -> their column masks; None if the run is not glyphs (an icon, a rule)"""
    if (b - a + 1) % PITCH:
        return None
    out = []
    for g in range(a, b, PITCH):
        if g + GLYPH_W < b and ink[g + GLYPH_W]:     # the column between two glyphs is blank
            return None
        out.append(tuple(ink[g:g + GLYPH_W]))
    return out


def _decode(word: list[tuple[int, ...]] | None, font: dict[tuple[int, ...], str]) -> str:
    return "?" if word is None else "".join(font.get(g, "?") for g in word)


def separators(frame: bytes) -> list[int]:
    """-> the x of each dotted rule between a list's columns (lit on every other row of the list, its neighbours
    dark there); an item never spans one (2026-12-14: the swap list's category bar ran into the next column)"""
    out = []
    for x in range(1, S.W - 1):
        dots = sum(S.pixel(frame, x, y) for y in range(LINE_Y[0] - 2, S.H - 4, 2))
        side = sum(S.pixel(frame, x + d, y) for d in (-1, 1) for y in range(LINE_Y[0] - 2, S.H - 4, 2))
        if dots >= 20 and side <= 4:
            out.append(x)
    return out


def _spans(frame: bytes) -> list[tuple[int, int]]:
    cuts = [-1] + separators(frame) + [S.W]
    return [(a + 1, b) for a, b in zip(cuts, cuts[1:]) if b - a > 1]


def _is_mark(word: str) -> bool:
    return set(word) == {"?"}                             # an icon or the category's selection dot


def read_line(frame: bytes, line: int, font: dict[tuple[int, ...], str] | None = None) -> list[Item]:
    font = load_font() if font is None else font
    y0 = LINE_Y[line]
    ink, inv = _columns(frame, y0)
    items = []
    for x0, x1 in _spans(frame):
        for a, b in _runs(ink, x0, x1, ITEM_GAP):
            words = [_decode(_word_glyphs(ink, wa, wb), font) for wa, wb in _runs(ink, a, b, WORD_GAP)
                     if wb - wa > 1]
            while words and _is_mark(words[0]):
                words.pop(0)
            while words and _is_mark(words[-1]):
                words.pop()
            if words:
                items.append(Item(line, a, b, " ".join(words), any(inv[a:b])))
    return items


def read_items(frame: bytes, font: dict[tuple[int, ...], str] | None = None) -> list[Item]:
    font = load_font() if font is None else font
    return [it for line in range(len(LINE_Y)) for it in read_line(frame, line, font)]


def highlighted(frame: bytes, font: dict[tuple[int, ...], str] | None = None) -> list[str]:
    return [it.text for it in read_items(frame, font) if it.highlighted]


def learn(frame: bytes, labels: dict[int, list[str]],
          font: dict[tuple[int, ...], str] | None = None) -> dict[tuple[int, ...], str]:
    """LABELS: line -> the names its items show, left to right (icons left out). -> the font with their glyphs added.
    A line whose words do not have the labels' letter counts raises ValueError (nothing is guessed)."""
    out = dict(load_font() if font is None else font)
    for line, names in labels.items():
        ink, _ = _columns(frame, LINE_Y[line])
        words = [w for x0, x1 in _spans(frame) for a, b in _runs(ink, x0, x1, ITEM_GAP)
                 for w in (_word_glyphs(ink, wa, wb) for wa, wb in _runs(ink, a, b, WORD_GAP) if wb - wa > 1)
                 if w is not None]
        want = [w for name in names for w in name.split(" ")]
        fit = _align(words, want)
        if fit is None:
            raise ValueError(f"line {line}: words of {[len(w) for w in words]} glyphs do not fit {want}")
        for w, name in zip(fit, want):
            for g, ch in zip(w, name):
                if out.get(g, ch) != ch:
                    raise ValueError(f"line {line}: glyph {g} already reads {out[g]!r}, label says {ch!r}")
                out[g] = ch
    return out


def _align(words: list[list[tuple[int, ...]]], want: list[str]) -> list[list[tuple[int, ...]]] | None:
    """-> the subsequence of WORDS whose glyph counts are WANT's, in order (icons that look like words are skipped)"""
    out, i = [], 0
    for name in want:
        while i < len(words) and len(words[i]) != len(name):
            i += 1
        if i == len(words):
            return None
        out.append(words[i])
        i += 1
    return out


@dataclass(frozen=True)
class PickResult:
    ok: bool
    presses: int
    seen: tuple[str, ...]


def pick(press: Callable[[str], None], frame: Callable[[], bytes], wait_change: Callable[[bytes], bytes | None],
         name: str, keys: tuple[str, str] = ("DOWN", "UP"), max_presses: int = 64,
         font: dict[tuple[int, ...], str] | None = None) -> PickResult:
    """Press KEYS[0] one step at a time until NAME is highlighted; at the list's end (the screen stops changing)
    go back with KEYS[1]. Stops when NAME shows, when the list has come round to an item seen already in this
    direction (NAME is not in it), or after MAX_PRESSES."""
    font = load_font() if font is None else font
    want = name.upper()
    cur = frame()
    if not highlighted(cur, font):                  # no list open: a press would act on a page, not a list
        return PickResult(False, 0, ())
    seen: list[str] = []
    key, presses = _direction(cur, want, keys, font), 0
    while True:
        hi = highlighted(cur, font)
        if want in hi:
            return PickResult(True, presses, tuple(seen))
        tag = " | ".join(hi)
        if tag in seen and key == keys[0]:          # came round: the list wraps and NAME is not in it
            return PickResult(False, presses, tuple(seen + [tag]))
        seen.append(tag)
        if presses >= max_presses:
            return PickResult(False, presses, tuple(seen))
        nxt = None
        for _ in range(2):                          # a second press if the first was dropped
            press(key)
            presses += 1
            nxt = _settle(wait_change, cur, font)
            if nxt is not None:
                break
        if nxt is None:                             # the end of the list: back the other way, once
            if key != keys[0]:
                return PickResult(False, presses, tuple(seen))
            key, seen = keys[1], []
            continue
        cur = nxt


def _settle(wait_change: Callable[[bytes], bytes | None], cur: bytes,
            font: dict[tuple[int, ...], str]) -> bytes | None:
    """-> the next frame whose highlight differs from CUR's. Moving a list's cursor tries each item (M.SEL, MACHINE
    SEL); one the unit refuses puts up a message box (POOL FULL) over the list: wait it out, up to ~3 s."""
    before = highlighted(cur, font)
    ref = cur
    for _ in range(4):
        nxt = wait_change(ref)
        if nxt is None:
            return None
        hi = highlighted(nxt, font)
        if hi and hi != before:
            return nxt
        ref = nxt                                   # a box, or a redraw: keep waiting
    return None


def _direction(frame: bytes, want: str, keys: tuple[str, str], font: dict[tuple[int, ...], str]) -> str:
    """KEYS[1] when WANT shows above or left of the highlighted item of its column group, else KEYS[0]"""
    items = read_items(frame, font)
    for t in (it for it in items if it.text == want):
        group = [it for it in items if _same_span(frame, it, t)]
        hl = [it for it in group if it.highlighted]
        if hl:
            order = sorted(group, key=lambda it: (it.x0 // 20, it.line))
            return keys[1] if order.index(t) < order.index(hl[0]) else keys[0]
    return keys[0]


def _same_span(frame: bytes, a: Item, b: Item) -> bool:
    return any(x0 <= a.x0 < x1 and x0 <= b.x0 < x1 for x0, x1 in _spans(frame))


# FX page 2 (the inserts): knob A's label reads M.SEL (rows 32..36 from x 23, learned 2026-12-14); page 1 shows BR
INSERT_MARK = ("#...#....###.####.#", "##.##...#....#....#", "#.#.#....##..###..#", "#...#......#.#....#",
               "#...#.#.###..####.###")
INSERT_MARK_XY = (23, 32)


def on_insert_page(frame: bytes) -> bool:
    x0, y0 = INSERT_MARK_XY
    return all(S.pixel(frame, x0 + dx, y0 + dy) == (c == "#")
               for dy, row in enumerate(INSERT_MARK) for dx, c in enumerate(row))
