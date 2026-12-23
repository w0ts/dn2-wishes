"""Bank step in the preset list: FUNC + LEFT / RIGHT steps stock's bank filter (the gate's `bankstep` step).

    emu_bank_step.py --build BUILD.syx --snapshot SNAP --work DIR

The User (2026-12-22): "in preset selector, could funct+left/right move bank per bank ?", banks only
(csrc/presets/bankstep.c, docs/design/ui/engine-filter.md "Bank step"). On the ColdFire emulator with the build over its UI
snapshot, the UI running, from the SYN page, PRESET, YES (the LOAD list, stock's bank filter ALL):
  1. FUNC + RIGHT: bank A (ALL goes to A), our message box over the list (the screen a second later differs);
  2. FUNC + RIGHT twice more: bank C; the list, the box gone, pixel for pixel the one stock's own SEL BANK gives for C
     (a fresh machine: LEFT, DOWN, YES, RIGHT x 3, NO, NO: stock's path, which the build leaves as it was);
  3. FUNC + LEFT twice: A; once more: H (wraps); FUNC + RIGHT: A again (wraps);
  4. FUNC held, RIGHT pressed, FUNC let go first, then RIGHT: one step (B), no SORTING from the arrow's release; the
     list on B pixel for pixel the one stock's SEL BANK gives for B (another fresh machine, RIGHT x 2);
  5. the control: plain LEFT opens SORTING as stock's does, the bank left alone (B), SORTING's own panel as the fresh
     machine's plain LEFT gives it but for SEL BANK's row (B there, ALL on the fresh one; the list shows on the right).
Every check prints PASS or FAIL; the last line is BANK STEP OK or BANK STEP FAILED. Exit 0 when every one passes.
"""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
import emu_long_keys as LK  # noqa: E402  (its taps, keys and rig)
import emu_mix_overview as MO  # noqa: E402
from emulib.panel import DOWN, LEFT, NO, RIGHT, YES  # noqa: E402

BANK_SEL = 0x4028C654                   # stock 1.12's bank filter: -1 ALL, 0..7 A..H
BOX_GONE = 400                          # panel ticks after a step: the box (1 s) has gone
SEL_BANK_ROW = (7, 16)                  # SORTING's SEL BANK row, the glass's rows (y) it is drawn in
LEFT_PANEL = 70                         # SORTING's panel: x 0..69 (its edge at x 71)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"{'PASS' if ok else 'FAIL'}: {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def bank(r) -> int:
    v = r.m.long(BANK_SEL)
    return v - (1 << 32) if v & 0x80000000 else v


def open_list(r) -> None:
    LK.to_syn(r)
    LK.tap(r, LK.PRESET, 60)
    r.ticks(200)
    LK.tap(r, YES, 60)
    r.ticks(200)


def func_tap(r, key, func_first_up: bool = False) -> None:
    r.p.press_for(LK.FUNC, 10)
    r.p.press_for(key, 8)
    if func_first_up:
        r.p.release_for(LK.FUNC, 8)
        r.p.release_for(key, 60)
    else:
        r.p.release_for(key, 30)
        r.p.release_for(LK.FUNC, 60)


def left_panel(g, rows):
    """SORTING's own panel (x below LEFT_PANEL; the list shows on the right), SEL BANK's row (ROWS) left out"""
    return [[0] * len(row) if rows[0] <= y < rows[1] else row[:LEFT_PANEL] for y, row in enumerate(g)]


def ours(a, work: pathlib.Path, lay: dict):
    r = LK.rig(a.build, a.snapshot, work / "ours", lay)
    steps0 = r.long("bks_steps")
    open_list(r)
    fact("0. the LOAD list open, stock's bank filter ALL", bank(r) == -1, f"{bank(r)}")
    func_tap(r, RIGHT)
    up = r.shot("b1_a_box")
    fact("1. FUNC + RIGHT from ALL: bank A", bank(r) == 0, f"{bank(r)}")
    fact("1. counted once (bks_steps)", r.long("bks_steps") == steps0 + 1, f"{r.long('bks_steps') - steps0}")
    r.ticks(BOX_GONE)
    gone = r.shot("b1_a")
    fact("1. the bank shown in our message box, gone a second later", MO.diff(up, gone) > 50, f"{MO.diff(up, gone)}")
    func_tap(r, RIGHT)
    func_tap(r, RIGHT)
    r.ticks(BOX_GONE)
    c_func = r.shot("b2_c")
    fact("2. FUNC + RIGHT twice more: bank C", bank(r) == 2, f"{bank(r)}")
    func_tap(r, LEFT)
    func_tap(r, LEFT)
    fact("3. FUNC + LEFT twice: bank A", bank(r) == 0, f"{bank(r)}")
    func_tap(r, LEFT)
    r.ticks(BOX_GONE)
    r.shot("b3_h")
    fact("3. FUNC + LEFT from A: bank H (wraps)", bank(r) == 7, f"{bank(r)}")
    func_tap(r, RIGHT)
    fact("3. FUNC + RIGHT from H: bank A (wraps)", bank(r) == 0, f"{bank(r)}")
    n0 = r.long("bks_steps")
    func_tap(r, RIGHT, func_first_up=True)
    r.ticks(BOX_GONE)
    b_rel = r.shot("b4_b_func_first_up")
    fact("4. FUNC let go before RIGHT: one step, bank B", bank(r) == 1 and r.long("bks_steps") == n0 + 1,
         f"bank {bank(r)}, steps {r.long('bks_steps') - n0}")
    LK.tap(r, LEFT, 60)
    r.ticks(100)
    sort_b = r.shot("b5_sorting")
    fact("5. plain LEFT: SORTING opens (the screen changes), the bank left alone (B)",
         MO.diff(sort_b, b_rel) > 500 and bank(r) == 1, f"diff {MO.diff(sort_b, b_rel)}, bank {bank(r)}")
    return c_func, b_rel, sort_b


def stock_sel_bank(a, work: pathlib.Path, lay: dict, n: int, tag: str):
    """a fresh machine: the list, plain LEFT (SORTING, its shot), then stock's own SEL BANK, RIGHT x N, NO, NO -> both"""
    r = LK.rig(a.build, a.snapshot, work / tag, lay)
    open_list(r)
    LK.tap(r, LEFT, 60)
    r.ticks(100)
    sort_all = r.shot(f"{tag}_sorting")
    LK.tap(r, DOWN, 30)
    LK.tap(r, YES, 60)
    r.ticks(100)
    for _ in range(n):
        LK.tap(r, RIGHT, 40)
        r.ticks(60)
    r.shot(f"{tag}_selbank")
    fact(f"reference: stock's SEL BANK, RIGHT x {n}: bank {'ABCDEFGH'[n - 1]}", bank(r) == n - 1, f"{bank(r)}")
    LK.tap(r, NO, 40)
    r.ticks(100)
    LK.tap(r, NO, 40)
    r.ticks(BOX_GONE)
    got = r.shot(f"{tag}_list")
    del r
    gc.collect()
    return sort_all, got


def reference(a, work: pathlib.Path, lay: dict, c_func, b_rel, sort_b) -> None:
    sort_all, b_stock = stock_sel_bank(a, work, lay, 2, "ref_b")
    pa, pb = left_panel(sort_all, SEL_BANK_ROW), left_panel(sort_b, SEL_BANK_ROW)
    d = sum(x != y for ra, rb in zip(pa, pb) for x, y in zip(ra, rb))
    fact("4/5. the arrow's release with FUNC let go opened nothing: the list then differs from SORTING",
         MO.diff(b_rel, sort_all) > 500, f"{MO.diff(b_rel, sort_all)}")
    fact("5. plain LEFT's SORTING panel is the fresh machine's plain LEFT's, but for SEL BANK's row", d == 0, f"{d}")
    fact("4. the list on B after FUNC + arrows is pixel for pixel the one stock's SEL BANK gives",
         MO.diff(b_stock, b_rel) == 0, f"{MO.diff(b_stock, b_rel)}")
    _s, c_stock = stock_sel_bank(a, work, lay, 3, "ref_c")
    fact("2. the list on C after FUNC + RIGHT is pixel for pixel the one stock's SEL BANK gives",
         MO.diff(c_stock, c_func) == 0, f"{MO.diff(c_stock, c_func)}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="the build (.syx)")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    from dnfw.mods import waverider as W
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}
    missing = [k for k in ("bks_steps",) if k not in lay]
    if missing:
        print(f"BANK STEP FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        shots = ours(a, work, lay)
        gc.collect()
        reference(a, work, lay, *shots)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
    gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "bankstep.json").write_text(json.dumps({"pass": good, "facts": FACTS}, indent=1))
    print("BANK STEP OK" if good else "BANK STEP FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
