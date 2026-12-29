"""emu_browser_keys.py: the sample browser's UP and DOWN, opened over every page (ColdFire, the panel driven).

[PRESET] held 1.3 s on a sample track opens the browser over whatever page is up. It covers the screen, so the keys are its own:
UP and DOWN move its two rows, and the page under it (FX 1/3's next page, FILTER 2's, the macros') does not step.
2026-12-25, the User on the DN2: "sample browser got unresponsive. up/down is not working". Exit 0 and "BROWSER KEYS OK" when
every page passes.

    emu_browser_keys.py --build BUILD.syx --snapshot SNAP --work DIR [--pages FX 1/3,MOD]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_long_keys as LK  # noqa: E402  (its rig, taps and browser helpers)

UP, DOWN = tuple(((c - 1) >> 3, (c - 1) & 7) for c in (11, 14))
PAGES = tuple((what, ((c - 1) >> 3, (c - 1) & 7), n) for what, c, n in (      # what, its page key's code, taps
    ("SYN 1", 2, 0), ("FLTR 1", 3, 1), ("FLTR 2", 3, 2), ("FLTR 3", 3, 3), ("AMP", 4, 1), ("FX 1/3", 5, 1), ("FX 2/3", 5, 2),
    ("FX 3/3", 5, 3), ("MOD", 6, 1)))

TICKS_S, REST_S = 120, 3        # the panel's ticks a second; the seconds at rest
REST_DRAWS = 6                  # a second: the browser's own 4 and stock's
KEY_TICKS = 12                  # 0.1 s


def browser_over_pages(r, pages) -> None:
    """2026-12-25 (the User, on the DN2: "sample browser got unresponsive. up/down is not working"): the browser opened from
    each page takes UP and DOWN itself, and the page under it stays where it was"""
    lay = r.lay
    under = [k for k in ("ins_up", "f2_up", "fxp_up", "mac_up", "scope_up") if k in lay]
    for name, key, taps in pages:
        LK.to_syn(r)
        for _ in range(taps):
            LK.tap(r, key, 60)
        r.ticks(LK.SETTLE)
        r.p.press_for(LK.PRESET, LK.HOLD)
        r.p.release_for(LK.PRESET, 60)
        opened, at = r.long("smp_fb_open") == 1, []
        before = {k: r.long(k) for k in under}      # (once open: [PRESET] itself closes FX 2/3 and 3/3, as any key not theirs)
        for arrow in (UP, DOWN, UP, DOWN):          # (its two rows: +DRIVE, PROJECT RAM)
            LK.tap(r, arrow, 40)
            at.append(r.long("smp_fb_cur"))
        after = {k: r.long(k) for k in under}
        LK.fact(f"the browser opened over {name}: UP and DOWN move it, the page under it stays", opened and at == [0, 1, 0, 1]
             and after == before, f"open {opened}, rows {at}, under it {before} -> {after}")
        LK.close_browser(r)
    LK.to_syn(r)


def browser_at_rest(r) -> None:
    """2026-12-28 (issue 12, "sample browsing very laggy"): the browser asked for a full redraw at every item of the UI queue,
    30 a second on the DN2 with nothing pressed. At rest it draws 4 times a second at most, and a key's press still at once"""
    LK.to_syn(r)
    r.p.press_for(LK.PRESET, LK.HOLD)
    r.p.release_for(LK.PRESET, 60)
    r.ticks(TICKS_S)
    n0 = r.long("wr_draws")
    r.ticks(REST_S * TICKS_S)
    rest = r.long("wr_draws") - n0
    LK.fact(f"the browser at rest: at most {REST_DRAWS} draws a second", r.long("smp_fb_open") == 1
            and rest <= REST_DRAWS * REST_S, f"{rest} draws in {REST_S} s")
    drawn = []
    for arrow in (UP, DOWN, UP, DOWN):
        n0 = r.long("wr_draws")
        LK.tap(r, arrow, KEY_TICKS)
        drawn.append(r.long("wr_draws") - n0)
    LK.fact("each key's press is drawn at once", min(drawn) >= 1, f"draws a press {drawn}")
    LK.close_browser(r)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--pages", default="", help="names of PAGES, comma-separated; all without it")
    a = p.parse_args()
    want = [x for x in a.pages.split(",") if x]
    pages = [x for x in PAGES if not want or x[0] in want]
    if len(pages) != (len(want) or len(PAGES)):
        print(f"BROWSER KEYS FAILED: unknown page in {want}")
        return 1
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    r = LK.rig(a.build, a.snapshot, work, lay)
    r.m.write(lay["mtr_start_done"], (1).to_bytes(4, "big"))
    LK.set_type(r, 8)                               # ONESHOT: a sample track
    browser_at_rest(r)
    browser_over_pages(r, pages)
    faults = list(getattr(r.m, "faults", []))
    LK.fact("no fault (no guest exception)", not faults, str(faults[:3]))
    good = all(LK.FACTS.values())
    print("BROWSER KEYS OK" if good else "BROWSER KEYS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
