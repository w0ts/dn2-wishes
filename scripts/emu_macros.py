"""MACROS (csrc/macros/mac.c; the User, 2026-12-01) in the ColdFire emulator, OS 1.12, on a build.

    python scripts/emu_macros.py --snapshot SNAP --build BUILD.syx --json OUT

Keys pressed as a person presses them (emu_updown_pages.Rig: the panel tick clock, FRAMES following it). Each step leaves
the glass as a PNG in OUT's folder OUT_png/. The checks ("MACROS OK" ends a pass):
  1. one FUNC + [FLTR]: stock's SETUP menu (its view), MACROS not opened; NO: the page again.
  2. FUNC + [FLTR] twice within 0.4 s (FUNC held for both, and FUNC let go between): stock's MODULATION SETUP view up,
     opened by us, on the remembered source (VELOCITY at power-on); the glass: "MODULATION SETUP" on top, the six names
     in two lines below it, the active one inverted.
  3. RIGHT, LEFT, DOWN, UP: the source moves (VELOCITY -> AFTERTOUCH -> VELOCITY -> MOD WHEEL -> VELOCITY), the view
     is stock's ModSetupView each time, and the glass differs from the source's before.
  4. NO: back to the page the double tap was made on (its view list as before), MACROS down.
  5. The source remembered: PITCH BEND picked, NO, another page (SYN), the double tap again: PITCH BEND.
  6. Two FUNC + [FLTR] 0.6 s apart: stock's (SETUP opens, then closes), MACROS not opened.
  7. SETUP's own VELOCITY MOD row: stock's page, nothing of ours drawn over it (its second line "VELOCITY" stays).
  8. (2026-12-10) MACROS on VELOCITY right after: below the two name lines (stock's META line, the destinations, the
     knobs, the values) the glass is stock's VELOCITY page's, pixel for pixel.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_updown_pages as U

SETUP_VT, MODSET_VT = 0x401F1B84, 0x40203E80
FLTR = 3
TICKS_PER_S = 121                       # the panel tick (docs/guides/tools/remote-ui.md, measured on the unit)
FAILS: list[str] = []


def check(what: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + what + (f": {detail}" if detail else ""), flush=True)
    if not ok:
        FAILS.append(what)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    r = U.Rig(a)
    m, lay = r.m, r.lay

    def lng(x: int) -> int:
        return struct.unpack(">I", bytes(m.read(x, 4)))[0]

    def var(name: str) -> int:
        return lng(lay[name])

    screen = lng(lay["wr_screen_obj"]) if "wr_screen_obj" in lay else 0

    def views() -> list[int]:
        s = screen or 0x44671630
        out, node = [], lng(s + 28)
        for _ in range(32):
            if node == s + 20 or not node:
                break
            v = lng(node + 8)
            out.append(lng(v) if v else 0)
            node = lng(node)
        return out

    shots: dict[str, str] = {}

    def shot(name: str) -> bytes:
        g = r.settled()
        r.png(g, name)
        shots[name] = str(r.p.png_dir / f"{name}.png")
        return g

    def rows(g: bytes, y0: int, y1: int) -> list[str]:
        return r.P.ascii_art(g)[y0:y1]

    def func_fltr(after: int = U.AFTER_TICKS) -> None:
        r.down(U.FUNC, 4)
        r.tap(FLTR, 6, 4)
        r.up(U.FUNC, after)

    def double(func_held: bool = True) -> None:
        if func_held:
            r.down(U.FUNC, 4)
            r.tap(FLTR, 6, 12)
            r.tap(FLTR, 6, 4)
            r.up(U.FUNC, U.AFTER_TICKS)
        else:
            func_fltr(6)
            func_fltr()

    r.tap(U.KEYS["TRIG"])
    page = shot("00_trig_page")
    page_views = views()
    check("start: the TRIG page", MODSET_VT not in page_views and SETUP_VT not in page_views, str(len(page_views)))

    func_fltr()
    shot("01_single_tap_setup")
    check("1. one FUNC + [FLTR]: stock's SETUP", views() == [SETUP_VT] and var("mac_opens") == 0,
          f"views {[hex(v) for v in views()]} opens {var('mac_opens')}")
    r.tap(U.NO)
    shot("02_setup_no")
    check("1. NO: the page again", views() == page_views)

    double(True)
    g = shot("03_double_tap_velocity")
    check("2. double tap (FUNC held): MACROS up", views() == [MODSET_VT] and var("mac_up") == 1 and var("mac_opens") == 1,
          f"views {[hex(v) for v in views()]} up {var('mac_up')} opens {var('mac_opens')}")
    check("2. on VELOCITY (power-on)", var("mac_src") == 1, str(var("mac_src")))
    top = rows(g, 0, 20)
    check("2. MODULATION SETUP kept on top, two name lines drawn", any("#" in t for t in top[0:5])
          and any("#" in t for t in top[6:12]) and any("#" in t for t in top[13:19]))
    inv = sum(t[44:85].count("#") for t in top[6:13])
    check("2. the active name (VELOCITY, line 1 column 2) inverted", inv > 41 * 7 // 2, f"{inv} lit")

    before = g
    for key, want, name in ((U.RIGHT, 2, "04_right_aftertouch"), (U.LEFT, 1, "05_left_velocity"),
                            (U.DOWN, 4, "06_down_modwheel"), (U.UP, 1, "07_up_velocity")):
        r.tap(key)
        g = shot(name)
        check(f"3. {name}: source {want}, stock's view", var("mac_src") == want and views() == [MODSET_VT],
              f"src {var('mac_src')} views {[hex(v) for v in views()]}")
        check(f"3. {name}: the glass changed", g != before)
        before = g

    vals = rows(before, 56, 64)
    for _ in range(4):
        r.turn(4, 30)                   # E: the first column's depth (stock's knob, under ours)
    g = shot("07b_knob_e_depth")
    check("3. knob E on MACROS: the depth moves (stock's), ours still drawn", views() == [MODSET_VT]
          and var("mac_up") == 1 and rows(g, 56, 64) != vals)
    r.turn(0, 2)                        # A: the first column's destination (stock's list)
    shot("07c_knob_a_dest")
    check("3. knob A on MACROS: no fault, a view up", len(views()) >= 1, f"views {[hex(v) for v in views()]}")
    r.tap(U.NO)
    shot("07d_no_after_knob_a")
    if views() != [MODSET_VT]:          # (A opened stock's destination list and NO closed it, or NO left)
        print("   note: after A and NO", [hex(v) for v in views()], flush=True)
    if views() != [MODSET_VT]:
        double(True)
    r.tap(U.LEFT)
    r.tap(U.DOWN)                       # VELOCITY -> KEY TRACK -> PITCH BEND
    shot("08_pitchbend")
    check("5. PITCH BEND picked", var("mac_src") == 3, str(var("mac_src")))
    r.tap(U.NO)
    shot("09_no_back")
    check("4. NO: back to the page of before", views() == page_views and var("mac_up") == 0,
          f"views {[hex(v) for v in views()]}")

    r.tap(U.KEYS["SYN"])
    shot("10_syn_page")
    syn_views = views()
    double(False)
    shot("11_double_tap_funcletgo_pitchbend")
    check("5. double tap (FUNC let go between) on SYN: MACROS on PITCH BEND", views() == [MODSET_VT]
          and var("mac_src") == 3, f"src {var('mac_src')} views {[hex(v) for v in views()]}")
    r.tap(U.NO)
    shot("12_no_back_syn")
    check("4. NO: back to SYN", views() == syn_views)

    opens = var("mac_opens")
    func_fltr(int(0.6 * TICKS_PER_S))
    shot("13_slow_first")
    func_fltr()
    shot("14_slow_second")
    check("6. two taps 0.6 s apart: stock's (SETUP closed again), MACROS not opened",
          views() == syn_views and var("mac_opens") == opens, f"views {[hex(v) for v in views()]}")

    func_fltr()
    for _ in range(12):
        r.tap(U.DOWN, 6, 8)
    r.tap(U.YES)
    g = shot("15_setup_row_velocity_stock")
    check("7. SETUP's VELOCITY MOD row: stock's page, not ours", views() == [MODSET_VT] and var("mac_up") == 0
          and var("mac_opens") == opens)
    draws = var("mac_draws")
    for _ in range(4):
        r.turn(4, 30)
    g2 = shot("15b_stock_page_knob_e")
    check("7. knob E on stock's page: the depth moves; nothing of ours drawn", rows(g2, 56, 64) != rows(g, 56, 64)
          and var("mac_draws") == draws)
    r.tap(U.NO)
    r.tap(U.NO)
    shot("16_end")
    # 8. (2026-12-10, the User: stock's META line back, the values as stock shows them) MACROS on VELOCITY right after
    # stock's own VELOCITY page: below the two name lines (rows 21..63: the META line, the destinations, the knobs and
    # their values, the source's level) the glass is stock's, pixel for pixel
    double(True)                        # (PITCH BEND remembered) -> UP: KEY TRK -> RIGHT: VELOCITY
    r.tap(U.UP)
    r.tap(U.RIGHT)
    g3 = shot("17_ours_velocity")
    diff = [y for y in range(21, 64) if rows(g3, y, y + 1) != rows(g2, y, y + 1)]
    check("8. MACROS on VELOCITY: rows 21..63 (META, destinations, knobs, values) as stock's VELOCITY page",
          var("mac_src") == 1 and views() == [MODSET_VT] and not diff, f"src {var('mac_src')}, rows differing {diff[:8]}")
    check("8. stock's META line drawn (rows 25..29 lit)", any("#" in t for t in rows(g3, 25, 30)))
    r.tap(U.NO)
    shot("18_end")

    res = {"fails": FAILS, "shots": shots, "counts": {k: var(k) for k in ("mac_opens", "mac_doubles", "mac_moves",
                                                                          "mac_draws")}}
    pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    print("counts", res["counts"], flush=True)
    print("MACROS OK" if not FAILS else f"MACROS FAIL {FAILS}", flush=True)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
