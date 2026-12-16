"""Read a knob's value from the screen and set it exactly (a closed loop over KEY/encoder injection).

The UI accelerates injected turns, so a turn count does not map to a value (docs/guides/tools/remote-ui.md). While a
knob is being turned the unit prints its value as digits in the small label under it. `read_value` matches those
glyphs (the 4x5 digit font, learned from the unit 2026-12-08); `set_value` turns, reads and corrects until the
label shows the target.

Limits: knobs A..D (the top row; E..H's labels are cut off by the screen's edge), non-negative integer values (a
list, a note name or a sign is not read: None), and a value only shows after the knob moved (the first turn after a pause shows the
parameter, so `set_value` nudges first).
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from . import screen as S

# the 4x5 digit font, one row per string
_DIGITS: dict[int, tuple[str, ...]] = {
    0: (".##.", "#..#", "#..#", "#..#", ".##."),
    1: (".#.", "##.", ".#.", ".#.", "###"),
    2: ("###.", "...#", ".##.", "#...", "####"),
    3: ("###.", "...#", ".##.", "...#", "###."),
    4: ("#..#", "#..#", "####", "...#", "...#"),
    5: ("####", "#...", "###.", "...#", "###."),
    6: (".###", "#...", "###.", "#..#", ".##."),
    7: ("####", "...#", "..#.", ".#..", ".#.."),
    8: (".##.", "#..#", ".##.", "#..#", ".##."),
    9: (".##.", "#..#", ".###", "...#", ".##."),
}
_GLYPHS = {g: d for d, g in _DIGITS.items()}
LABEL_ROWS = range(32, 37)  # the label row of the top knobs, 5 pixel rows
CELL_X = {"A": (22, 49), "B": (49, 76), "C": (76, 103), "D": (103, 128)}


def glyphs(frame: bytes, x0: int, x1: int, rows=LABEL_ROWS) -> list[tuple[str, ...]]:
    """-> the glyphs in columns x0..x1 of the frame, split at empty columns, each as strings of '#' and '.'"""
    px = S.rows(frame)
    ys = list(rows)
    lit = [any(px[y][x] for y in ys) for x in range(x0, x1)]
    out, x = [], 0
    while x < len(lit):
        if lit[x]:
            s = x
            while x < len(lit) and lit[x]:
                x += 1
            out.append(tuple("".join("#" if px[y][x0 + c] else "." for c in range(s, x)) for y in ys))
        else:
            x += 1
    return out


def read_value(frame: bytes, enc: str) -> int | None:
    """-> the integer in knob ENC's label, or None when the label is not a number (its name, a list entry)"""
    x0, x1 = CELL_X[enc.upper()]
    gl = glyphs(frame, x0, x1)
    if not gl or len(gl) > 4:
        return None
    n = 0
    for g in gl:
        d = _GLYPHS.get(g)
        if d is None:
            return None
        n = n * 10 + d
    return n


@dataclass(frozen=True)
class SetResult:
    ok: bool
    value: int | None
    turns: int


def set_value(turn: Callable[[str, int], None], frame: Callable[[], bytes], enc: str, target: int,
              *, settle: float = 0.3, max_turns: int = 60) -> SetResult:
    """Turn knob ENC until its label reads TARGET. TURN(enc, counts) injects, FRAME() reads the screen.
    The label may show the parameter's name until the knob moves, so the first read follows a small nudge."""
    turns = 0
    seen = read_value(frame(), enc)
    last = None
    while turns < max_turns:
        if seen == target:
            return SetResult(True, seen, turns)
        if seen is None:
            step = 3                      # a nudge to make the value show
        else:
            err = target - seen
            step = max(-30, min(30, err * 3 if abs(err) > 1 else (3 if err > 0 else -3)))
            if last is not None and seen == last and abs(step) < 30:
                step = step * 2           # a turn that changed nothing: a bigger one
        turn(enc, step)
        turns += 1
        time.sleep(settle)
        last = seen
        seen = read_value(frame(), enc)
    return SetResult(seen == target, seen, turns)
