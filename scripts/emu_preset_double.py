"""[PRESET] pressed twice opens the preset list (csrc/inserts/ovw.c), in the ColdFire emulator: the gate step `preset2x`.

    emu_preset_double.py --build BUILD.syx --snapshot SNAP --work DIR [--stock-snapshot SNAP]

The User (2026-12-15): a double press on [PRESET] opens the preset list directly; today it takes [PRESET], then YES. The
first press opens stock's PRESET / KIT menu exactly as today (stock acts on the release); a second press within about
0.3 s of the first tap's release opens the list, whatever item the menu has selected: ovw.c calls stock's own LOAD
(0x4008af7a, what the menu's YES does on its first item: the menu's key handler 0x4008c78e, the jump table's entry 0).

On the build and its own snapshot, from a SYN page, and stock 1.12 on ui1200M (the control):
 1. one [PRESET] tap: the PRESET / KIT menu, pixel for pixel stock's; the list not opened (ovw_preset_dbl 0);
 2. two taps inside the window (a person's: 12 ticks down, 25 up; and a fast one, 8 down, 10 up): the preset list
    "LOAD PRESET > TRACK n" (ovw_preset_dbl +1 each), pixel for pixel stock's menu + YES; its NO leaves (back to the menu) as stock's does;
 3. two taps far apart (60 ticks up, past the window): the menu opened and closed, the screen before, as stock's two
    taps; no list (ovw_preset_dbl unchanged);
 4. with the menu's cursor on SAVE (item 1), MANAGE (2) and a KIT item (5) when the second press comes: still the preset list;
 5. a third press right after a double starts a new pair (a lone tap: the menu, not a list);
 and no fault. Exit 0 and "PRESET DOUBLE OK" when every fact holds (WORK/preset2x.json, PNGs).
"""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_long_keys as LK  # noqa: E402  (its taps, keys and rig)
import emu_mix_overview as MO  # noqa: E402

PRESET, YES, NO = LK.PRESET, LK.YES, LK.NO
MENU_VT = 0x401E71B8                    # the PRESET / KIT menu view's vtable (stock 1.12)
CURSOR_AT = 88                          # the menu view's cursor: 0..3 the PRESET column, 4..6 the KIT column
SETTLE = 1000
WINDOW_GAP = 25                         # ticks up between a person's two presses (ovw.c PDTAP_TICKS 36: inside)
FAR_GAP = 60                            # ... past the window
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def pair(r, press: int, gap: int) -> None:
    """[PRESET] pressed twice: PRESS ticks down each, GAP ticks up between"""
    r.p.press_for(PRESET, press)
    r.p.release_for(PRESET, gap)
    r.p.press_for(PRESET, press)
    r.p.release_for(PRESET, 60)
    r.ticks(SETTLE)


def top_view(r) -> int:
    """the screen's top view (tune.c tn_kb_up's walk), 0 when none"""
    s = r.long("wr_screen_obj")
    if not s:
        return 0
    node = r.m.long(s + 28)
    return 0 if node == s + 20 else r.m.long(node + 8)


def menu_cursor(r, item: int) -> bool:
    """the PRESET / KIT menu up: its cursor on ITEM (a redraw follows on its own); False when the menu is not the top view"""
    v = top_view(r)
    if not v or r.m.long(v) != MENU_VT:
        return False
    r.m.write(v + CURSOR_AT, item.to_bytes(4, "big"))
    r.m.flush()
    return True


def to_syn_shot(r, tag):
    LK.to_syn(r)
    return r.shot(f"{tag}_pre")


def ours(a, work, lay):
    r = LK.rig(a.build, a.snapshot, work / "ours", lay)
    D = MO.diff
    o = {}
    d0 = r.long("ovw_preset_dbl")
    o["pre"] = to_syn_shot(r, "o")
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    o["menu"] = r.shot("o_menu")
    fact("one [PRESET] tap: the PRESET / KIT menu (the screen changed), the list not opened",
         D(o["menu"], o["pre"]) > 300 and r.long("ovw_preset_dbl") == d0)
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    o["menu_closed"] = r.shot("o_menu_closed")
    to_syn_shot(r, "o")
    # 2. the double: a person's (12 down, 25 up) and a fast one (8 down, 10 up)
    for tag, press, gap in (("hu", 12, WINDOW_GAP), ("fast", 8, 10)):
        d0 = r.long("ovw_preset_dbl")
        LK.to_syn(r)
        pair(r, press, gap)
        o[f"list_{tag}"] = r.shot(f"o_list_{tag}")
        fact(f"two [PRESET] taps ({press} down, {gap} up): the preset list opened by ovw.c (ovw_preset_dbl +1), not the menu",
             r.long("ovw_preset_dbl") == d0 + 1 and D(o[f"list_{tag}"], o["menu"]) > 300, f"dbl {r.long('ovw_preset_dbl') - d0}")
        LK.tap(r, NO, 60)
        r.ticks(SETTLE)
        o[f"list_{tag}_no"] = r.shot(f"o_list_{tag}_no")
    # 3. far apart: stock's two taps (the menu opened, closed)
    LK.to_syn(r)
    o["pre3"] = r.shot("o_pre3")
    d0 = r.long("ovw_preset_dbl")
    pair(r, 12, FAR_GAP)
    o["far"] = r.shot("o_far")
    fact(f"two [PRESET] taps {FAR_GAP} ticks apart (past the window): the menu opened and closed, the screen before, no list",
         r.long("ovw_preset_dbl") == d0 and D(o["far"], o["pre3"]) == 0, f"{D(o['far'], o['pre3'])} px")
    # 4. the menu's cursor on another item when the second press comes
    for item in (1, 2, 5):
        LK.to_syn(r)
        d0 = r.long("ovw_preset_dbl")
        r.p.press_for(PRESET, 12)
        r.p.release_for(PRESET, 4)
        r.ticks(4)
        moved = menu_cursor(r, item)
        r.ticks(6)
        o[f"cur{item}"] = r.shot(f"o_cur{item}")
        r.p.press_for(PRESET, 12)
        r.p.release_for(PRESET, 60)
        r.ticks(SETTLE)
        o[f"cur{item}_list"] = r.shot(f"o_cur{item}_list")
        fact(f"the menu's cursor on item {item} at the second press: the preset list all the same",
             moved and r.long("ovw_preset_dbl") == d0 + 1 and D(o[f"cur{item}_list"], o["list_hu"]) == 0,
             f"moved {moved} dbl {r.long('ovw_preset_dbl') - d0} {D(o[f'cur{item}_list'], o['list_hu'])} px")
        LK.tap(r, NO, 60)
        r.ticks(SETTLE)
    # 5. a lone tap after a double: the menu, no list
    LK.to_syn(r)
    pair(r, 12, WINDOW_GAP)
    LK.tap(r, NO, 60)                    # (the list's NO leaves for the menu, as stock's; a second NO closes it)
    r.ticks(SETTLE)
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    d0 = r.long("ovw_preset_dbl")
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    o["lone"] = r.shot("o_lone")
    fact("a lone [PRESET] tap after a double: the menu, not a list", r.long("ovw_preset_dbl") == d0
         and D(o["lone"], o["pre3"]) > 300 and D(o["lone"], o["list_hu"]) > 300 and D(o["lone"], o["menu"]) < 3000,
         "the menu remembers the cursor the poke left (KIT SAVE): only the highlight differs")
    return o


def stock(a, work, o) -> None:
    snap = a.stock_snapshot or str(pathlib.Path(a.snapshot).parent / "ui1200M.snap")
    r = LK.rig(None, snap, work / "stock")
    D = MO.diff

    def cmp(x, y):
        return D(LK.no_dots(x), LK.no_dots(y))
    LK.to_syn(r)
    pre = r.shot("s_pre")
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    menu = r.shot("s_menu")
    fact("stock 1.12: one [PRESET] tap: the same menu, pixel for pixel ours", cmp(menu, o["menu"]) == 0, f"{cmp(menu, o['menu'])} px")
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    lst = r.shot("s_list")
    fact("stock 1.12: the menu and YES: the preset list, pixel for pixel what ours opens on two taps",
         cmp(lst, o["list_hu"]) == 0 and cmp(lst, o["list_fast"]) == 0 and D(lst, menu) > 300,
         f"{cmp(lst, o['list_hu'])} {cmp(lst, o['list_fast'])} px")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    s_no = r.shot("s_list_no")
    fact("stock 1.12: NO on the list leaves as it does after ours' double", cmp(s_no, o["list_hu_no"]) == 0 and cmp(s_no, o["list_fast_no"]) == 0,
         f"{cmp(s_no, o['list_hu_no'])} px")
    LK.to_syn(r)
    pre3 = r.shot("s_pre3")
    for press, gap in ((12, WINDOW_GAP), (12, FAR_GAP)):
        pair(r, press, gap)
        fact(f"negative control, stock 1.12: two taps ({press} down, {gap} up): the menu opened and closed, the screen before, no list",
             D(r.shot(f"s_pair_{gap}"), pre3) == 0 and D(r.shot(f"s_pair_{gap}"), lst) > 300)
    fact("stock 1.12: the far-apart pair is the screen ours leaves", cmp(r.glass(), o["far"]) == 0)
    del pre


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock-snapshot", default=None)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    missing = [k for k in ("ovw_preset_dbl", "wr_screen_obj") if k not in lay]
    if missing:
        print(f"PRESET DOUBLE FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        o = ours(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ours ran to the end ({type(e).__name__}: {e})", False)
        o = None
    gc.collect()
    if o:
        stock(a, work, o)
    good = bool(FACTS) and all(FACTS.values())
    (work / "preset2x.json").write_text(json.dumps({"facts": FACTS}, indent=1))
    print("PRESET DOUBLE OK" if good else "PRESET DOUBLE FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
