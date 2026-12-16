"""The page dots on the right of every page key's pages (2026-12-01, the User: "FILTER page: the page dots on the right
are broken, two lit at once"), on the ColdFire emulator with the build installed over its own UI snapshot, the UI running.

The dots (stock's 0x4006598a, ours through it): a column at x 125..127 under the title bar, one dot a page, 7 rows
apart, centred on row 37; the page's own filled (3 x 3), the others a pixel at x 126. For each page key (TRIG, SYN,
FLTR, AMP, FX, MOD) the key is tapped from another key's page (TRIG; for TRIG, SYN) and DOWN steps its pages to the last; on every page:
  1. the column holds whole dots only (a filled one or a pixel, nothing else), 7 rows apart;
  2. exactly one is filled, and it is this page's: the first on the key's first page, then one further each DOWN;
  3. (2026-12-01, the User: "Pages with an overview (like SYN): show a star as an extra 'virtual page' in the page dots")
     the keys whose hold shows an overview (SYN FLTR AMP FX MOD; csrc/waverider/dots.c) end the column with a star, a 3 x 3
     '+' at x 125..127 (a dot's size), centred 7 rows below the last dot; TRIG (its hold is the scope) has none.
FLTR's four (stock's two, FILTER 2's two: csrc/filter2/f2_page.c) are the case that broke: stock's two dots stayed under
ours. Every check prints PASS or FAIL; the last line is PASS or FAIL. Screens: --json's stem + _png/.
Usage: emu_pagedots.py --build BUILD.syx --snapshot SNAP --json OUT
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_updown_pages as U  # noqa: E402
from emu_encoder_trace import guest  # noqa: E402

TOP_ROW = 10                                    # the first row under the title bar
KEYS = ("TRIG", "SYN", "FLTR", "AMP", "FX", "MOD")
STARRED = ("SYN", "FLTR", "AMP", "FX", "MOD")
STAR = (".#.", "###", ".#.")    # dots.c's, rows from the top, x 125..127
WANT_PAGES = {"TRIG": 2, "SYN": 3, "FLTR": 4, "AMP": 2, "FX": 2, "MOD": 3}   # the snapshot's track (an FM machine)
# (2026-12-11, the User: "only 2 pages when filter 2 is off"): FLTR walked twice, FILTER 2 OFF (the snapshot's: stock's
# two pages, two dots) and then with a FILTER 2 type (TYPE 1, f2_sel_pick: four pages, four dots)
RUNS = (("TRIG", 2), ("SYN", 3), ("FLTR", 2), ("FLTR", 4), ("AMP", 2), ("FX", 2), ("MOD", 3))
UI_TRACK = 0x42432A6C                           # the UI's track byte (low 4 bits; emu_f2_page.py)


def star_at(lit: set) -> int | None:
    """the star's centre row, or None"""
    for top in range(TOP_ROW, 60):
        if all(((125 + i, top + r) in lit) == (ch == "#") for r, row in enumerate(STAR) for i, ch in enumerate(row)):
            return top + 1
    return None


def dots(lit: set) -> tuple[list[tuple[int, bool]], list[tuple[int, int]]]:
    """the column x 124..127 under the title bar, the star left out: its dots (centre row, filled) and the pixels that
    are no dot's"""
    st = star_at(lit)
    star_px = set() if st is None else {(125 + i, st - 1 + r) for r, row in enumerate(STAR)
                                        for i, ch in enumerate(row) if ch == "#"}
    col = {(x, y) for x, y in lit if x >= 124 and y >= TOP_ROW} - star_px
    found, used = [], set()
    for y in range(TOP_ROW, 64):
        if (126, y) not in col or (126, y) in used:
            continue
        block = {(x, y + d) for x in (125, 126, 127) for d in (0, 1, 2)}
        if block <= col:                        # a filled dot: 3 x 3, its centre row y + 1
            found.append((y + 1, True))
            used |= block
        else:
            found.append((y, False))
            used.add((126, y))
    return found, sorted(col - used)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    r = U.Rig(a)
    rep: dict = {"pages": {}}
    fails: list[str] = []

    def check(what: str, ok: bool, detail: str = "") -> None:
        print(("PASS " if ok else "FAIL ") + what + (f" -- {detail}" if detail else ""), flush=True)
        if not ok:
            fails.append(what)

    for name, n in RUNS:
        if name == "FLTR" and n == 4:           # a FILTER 2 type on the UI track: FILTER 2's 3/4 and 4/4 are there
            guest(r.m, r.lay["f2_sel_pick"], r.m.read(UI_TRACK, 1)[0] & 15, 1)
        r.tap(U.KEYS["SYN" if name == "TRIG" else "TRIG"])     # from another key's page: the key opens its first
        r.p.run_ticks(120)
        seen = []
        for i in range(n):
            r.tap(U.KEYS[name] if i == 0 else U.DOWN)
            r.p.run_ticks(120)
            g = r.settled()
            r.png(g, f"{name}_{i + 1}")
            d, stray = dots(set(r.P.lit(g)))
            seen.append({"dots": d, "stray": stray[:8], "star": star_at(set(r.P.lit(g)))})
            rows = [y for y, _ in d]
            lit_at = [k for k, (_, f) in enumerate(d) if f]
            check(f"{name} page {i + 1}: whole dots only, 7 rows apart",
                  not stray and len(d) >= 2 and all(b - a == 7 for a, b in zip(rows, rows[1:])),
                  f"rows {rows}, stray pixels {stray[:6]}")
            check(f"{name} page {i + 1}: one dot lit, this page's", lit_at == [i], f"lit {lit_at} of {len(d)}")
            if name == "FLTR":
                check(f"FLTR ({n} pages) page {i + 1}: {n} dots", len(d) == n, f"{len(d)} dots")
            st = star_at(set(r.P.lit(g)))
            if name in STARRED:
                check(f"{name} page {i + 1}: the overview's star, 7 rows below the last dot",
                      st is not None and bool(rows) and st == rows[-1] + 7, f"star at {st}, dots {rows}")
            else:
                check(f"{name} page {i + 1}: no star (no overview)", st is None, f"star at {st}")
        rep["pages"][name if name != "FLTR" else f"FLTR{n}"] = seen
    pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print(("FAIL: " + "; ".join(fails[:6])) if fails else
          "PASS: the page dots: one lit, the page's, on every page of TRIG SYN FLTR AMP FX MOD; the overview's star on "
          "SYN FLTR AMP FX MOD", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
