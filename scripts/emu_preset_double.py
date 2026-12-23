"""[PRESET] pressed twice opens the preset list (csrc/inserts/ovw.c), in the ColdFire emulator: the gate step `preset2x`.

    emu_preset_double.py --build BUILD.syx --snapshot SNAP --work DIR [--stock-snapshot SNAP]

The User (2026-12-15): a double press on [PRESET] opens the preset list directly; today it takes [PRESET], then YES. The
first press opens stock's PRESET / KIT menu exactly as today (stock acts on the release); a second press within about
0.3 s of the first tap's release opens the list, whatever item the menu has selected: ovw.c calls stock's own LOAD
(0x4008af7a, what the menu's YES does on its first item: the menu's key handler 0x4008c78e, the jump table's entry 0).

On the build and its own snapshot, from a SYN page, and stock 1.12 on ui1200M (the control):
 1. one [PRESET] tap: the PRESET / KIT menu, pixel for pixel stock's; the list not opened (ovw_preset_dbl 0);
 2. two taps inside the window (a person's: 12 ticks down, 25 up; and a fast one, 8 down, 10 up): the preset list
    "LOAD PRESET > TRACK n" (ovw_preset_dbl +1 each), pixel for pixel stock's menu + YES;
    its NO (2026-12-16, the User: "double preset: NO should not go back one level, but go directly back to the previous
    screen") closes the list and the menu (ovw_preset_back +1): the screen's views are the ones before the double press,
    neither the menu nor the list on top, and the glass is the screen before, pixel for pixel;
 3. two taps far apart (60 ticks up, past the window): the menu opened and closed, the screen before, as stock's two
    taps; no list (ovw_preset_dbl unchanged);
 4. with the menu's cursor on SAVE (item 1), MANAGE (2) and a KIT item (5) when the second press comes: still the preset
    list, and its NO the screen before;
 5. a third press right after a double starts a new pair (a lone tap: the menu, not a list);
 6. the stock way, PRESET then YES: the list's NO goes back one level, to the menu (the menu's view on top,
    ovw_preset_back unchanged), pixel for pixel stock's; the menu's NO then the screen before;
 7. (2026-12-17, the User: "preset button double press: yes should also go back to previous screen (like no)") YES:
    a. the stock way, PRESET, YES, DOWN, YES: the row's preset loaded into the UI track (its sound record changed), the
       menu on top again (ovw_preset_yes unchanged), as stock's;
    b. a double press, DOWN, YES: the next row's preset loaded (the record changed again), and two ticks after the
       release the menu is gone too: stock's "LOADED" notice over the views before the double press; settled, the
       same views, neither menu nor list on top (ovw_preset_yes +1);
    c. the stock way back to the row of a. (UP, YES): its record again; then the stock way to the row of b. (DOWN,
       YES): the very record b. loaded, and after the menu's NO the page pixel for pixel the one b. left (the records
       compared on the bytes a load defines, LOAD_DEFINED: past them stock leaves heap bytes, different at each load);
    d. a double press, FUNC + YES: nothing loaded (the record unchanged), the list stays (ovw_preset_yes unchanged);
       its NO the screen before;
 and no fault. Stock 1.12: its list's NO is the menu, ours' after PRESET and YES; ours' after a double is stock's screen
 before the menu; its list's YES loads and leaves the menu up, ours' after PRESET and YES.
 Exit 0 and "PRESET DOUBLE OK" when every fact holds (WORK/preset2x.json, PNGs).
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
LIST_VT = 0x401EE154                    # the preset list's ("LOAD PRESET > TRACK n") view's vtable (stock 1.12)
NOTICE_VT = 0x40207294                  # stock's notice "LOADED 'NAME'" after a load, about 2 s (measured, stock 1.12)
UP, DOWN, FUNC = (1, 2), (1, 5), LK.FUNC
SOUND_SIZE = 1163                       # a track's sound record in the kit (emu_long_keys.set_type's walk)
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


def views(r) -> list[int]:
    """the screen's views, the top one first (ovw.c on_screen's walk: from screen + 24 through each node's +4)"""
    s = r.long("wr_screen_obj")
    out, node = [], r.m.long(s + 24) if s else 0
    while node and node != s + 20 and len(out) < 32:
        out.append(r.m.long(node + 8))
        node = r.m.long(node + 4)
    return out


def top_vt(r) -> int:
    v = top_view(r)
    return r.m.long(v) if v else 0


def back_after_no(r, tag: str, before: list[int], pre) -> tuple[bool, str]:
    """NO on a list a double press opened: the views before the double, neither the menu nor the list on top, the glass
    the screen before, ovw_preset_back +1"""
    b0 = r.long("ovw_preset_back")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    g = r.shot(f"o_{tag}_no")
    px = MO.diff(g, pre)
    vt = top_vt(r)
    ok = views(r) == before and vt not in (MENU_VT, LIST_VT) and px == 0 and r.long("ovw_preset_back") == b0 + 1
    return ok, f"views same {views(r) == before}, top vt {vt:#x}, {px} px, back +{r.long('ovw_preset_back') - b0}"


def sound(r) -> bytes:
    """the UI track's sound record in the kit (what a preset load writes)"""
    kit = r.m.long(LK.KIT_PTR)
    t = r.m.read(LK.UI_TRACK, 1)[0] & 15
    return r.m.read(kit + 52 + SOUND_SIZE * t, SOUND_SIZE)


# (2026-12-17, measured on stock 1.12 in the emulator) the part of a track's live sound a preset load defines: stock's load
# (0x4012f422) allocates a 1,163-byte live object and its stored -> live loader (0x400dd34e) fills it from the 364-byte
# stored sound only up to here; the rest is whatever the heap held (stock's own strings were seen there), and the list's
# YES copies all 1,163 bytes. Two stock loads of the same preset differed from +0x176 (and +0x177) on, never before it
LOAD_DEFINED = 0x176


def differ(x: bytes, y: bytes) -> str:
    """the offsets where two sound records differ (the first 12), with their bytes"""
    at = [i for i in range(min(len(x), len(y))) if x[i] != y[i]]
    return f"{len(at)} bytes: " + ", ".join(f"+{i:#x} {x[i]:#04x}/{y[i]:#04x}" for i in at[:12])


def stock_load(r, move) -> tuple[bytes, int]:
    """the stock way: PRESET, YES (the menu's LOAD), MOVE (UP or DOWN) once, YES (the list's: the load on its release);
    -> (the sound record, the top view's vtable once settled)"""
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    menu_cursor(r, 0)
    r.ticks(SETTLE)
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    LK.tap(r, move, 40)
    r.ticks(300)
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    return sound(r), top_vt(r)


def yes_steps(r, o) -> None:
    """7. YES on the list: the stock way, after a double press, the stock way again, FUNC + YES"""
    D = MO.diff
    LK.to_syn(r)
    # a. the stock way: loads the next row, the menu up again
    s0, y0 = sound(r), r.long("ovw_preset_yes")
    s_a, vt = stock_load(r, DOWN)
    fact("the stock way, PRESET, YES, DOWN, YES: the preset loaded into the track, the menu on top again (ovw_preset_yes "
         "unchanged)", s_a != s0 and vt == MENU_VT and r.long("ovw_preset_yes") == y0,
         f"loaded {s_a != s0} top vt {vt:#x} yes +{r.long('ovw_preset_yes') - y0}")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    # b. a double press, DOWN, YES: the next row loaded, the screen before
    LK.to_syn(r)
    before, y0 = views(r), r.long("ovw_preset_yes")
    pair(r, 12, WINDOW_GAP)
    ok_list = top_vt(r) == LIST_VT
    LK.tap(r, DOWN, 40)
    r.ticks(300)
    r.p.press_for(YES, 8)
    r.p.release_for(YES, 2)
    early = views(r)
    vt_early = r.m.long(early[0]) if early else 0
    r.ticks(SETTLE)
    s_b = sound(r)
    o["yes_b"] = r.shot("o_yes_b")
    fact("a double press, DOWN, YES: the preset loaded into the track (the record changed)", ok_list and s_b != s_a,
         f"list {ok_list} loaded {s_b != s_a}")
    fact("... two ticks after YES's release the menu and the list are gone: stock's LOADED notice over the views before "
         "the double press", vt_early == NOTICE_VT and early[1:] == before, f"top vt {vt_early:#x} rest same "
         f"{early[1:] == before}")
    fact("... settled: the views before the double press, neither menu nor list on top (ovw_preset_yes +1)",
         views(r) == before and top_vt(r) not in (MENU_VT, LIST_VT, NOTICE_VT) and r.long("ovw_preset_yes") == y0 + 1,
         f"views same {views(r) == before} top vt {top_vt(r):#x} yes +{r.long('ovw_preset_yes') - y0}")
    # c. the stock way back to a.'s row, then to b.'s: the same records, the same page
    s_c1, _vt = stock_load(r, UP)
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    s_c2, vt = stock_load(r, DOWN)
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    g = r.shot("o_yes_c")
    fact("the stock way to b.'s row: the very record b.'s YES loaded, and after the menu's NO the page b. left, pixel "
         "for pixel (the bytes a load defines, LOAD_DEFINED)", s_c1[:LOAD_DEFINED] == s_a[:LOAD_DEFINED]
         and s_c2[:LOAD_DEFINED] == s_b[:LOAD_DEFINED] and vt == MENU_VT and D(g, o["yes_b"]) == 0,
         f"a again {s_c1[:LOAD_DEFINED] == s_a[:LOAD_DEFINED]} b again {s_c2[:LOAD_DEFINED] == s_b[:LOAD_DEFINED]} top vt "
         f"{vt:#x} {D(g, o['yes_b'])} px"
         + ("" if s_c1[:LOAD_DEFINED] == s_a[:LOAD_DEFINED] else f"; a again differs at {differ(s_c1, s_a)}, is the original {s_c1 == s0}, is b. {s_c1 == s_b}")
         + ("" if s_c2[:LOAD_DEFINED] == s_b[:LOAD_DEFINED] else f"; b again differs at {differ(s_c2, s_b)}, is a. {s_c2 == s_a}"))
    # d. FUNC + YES on a double press's list: nothing loaded, the list stays; its NO the screen before
    LK.to_syn(r)
    pre_d, before, y0 = r.glass(), views(r), r.long("ovw_preset_yes")
    pair(r, 12, WINDOW_GAP)
    LK.tap(r, DOWN, 40)
    r.ticks(300)
    s_d0 = sound(r)
    r.p.press_for(FUNC, 10)
    r.p.press_for(YES, 8)
    r.p.release_for(YES, 30)
    r.p.release_for(FUNC, 30)
    r.ticks(SETTLE)
    fact("a double press, FUNC + YES: nothing loaded, the list stays (ovw_preset_yes unchanged)",
         sound(r) == s_d0 and top_vt(r) == LIST_VT and r.long("ovw_preset_yes") == y0,
         f"same record {sound(r) == s_d0} top vt {top_vt(r):#x} yes +{r.long('ovw_preset_yes') - y0}")
    ok, why = back_after_no(r, "func_yes", before, pre_d)
    fact("... its NO: the screen before the double press", ok, why)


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
        pre2, before = r.shot(f"o_pre_{tag}"), views(r)
        o[f"pre_{tag}"] = pre2
        pair(r, press, gap)
        o[f"list_{tag}"] = r.shot(f"o_list_{tag}")
        fact(f"two [PRESET] taps ({press} down, {gap} up): the preset list opened by ovw.c (ovw_preset_dbl +1), not the menu",
             r.long("ovw_preset_dbl") == d0 + 1 and D(o[f"list_{tag}"], o["menu"]) > 300 and top_vt(r) == LIST_VT,
             f"dbl {r.long('ovw_preset_dbl') - d0} top vt {top_vt(r):#x}")
        ok, why = back_after_no(r, f"list_{tag}", before, pre2)
        o[f"list_{tag}_no"] = r.glass()
        fact(f"... its NO: straight back to the screen before the double press (the same views, neither menu nor list on "
             f"top, pixel for pixel; ovw_preset_back +1)", ok, why)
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
        pre4, before = r.glass(), views(r)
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
        ok, why = back_after_no(r, f"cur{item}", before, pre4)
        fact(f"... its NO (the cursor on item {item} before): the screen before the double press", ok, why)
    # 5. a lone tap after a double: the menu, no list
    LK.to_syn(r)
    pair(r, 12, WINDOW_GAP)
    LK.tap(r, NO, 60)                    # (2026-12-16: the list's NO closes the menu too: the SYN page)
    r.ticks(SETTLE)
    d0 = r.long("ovw_preset_dbl")
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    o["lone"] = r.shot("o_lone")
    fact("a lone [PRESET] tap after a double: the menu, not a list", r.long("ovw_preset_dbl") == d0
         and D(o["lone"], o["pre3"]) > 300 and D(o["lone"], o["list_hu"]) > 300 and D(o["lone"], o["menu"]) < 3000,
         "the menu remembers the cursor the poke left (KIT SAVE): only the highlight differs")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    # 6. the stock way: PRESET, YES, NO goes back one level (the menu); the menu's NO the screen before
    LK.to_syn(r)
    pre6, before = r.shot("o_pre6"), views(r)
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    menu_cursor(r, 0)                    # (the cursor on LOAD, as a fresh menu's: 5. left it on KIT SAVE)
    r.ticks(SETTLE)
    o["s_menu"] = r.shot("o_s_menu")
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    o["s_list"] = r.shot("o_s_list")
    lst_vt = top_vt(r)
    b0, d0 = r.long("ovw_preset_back"), r.long("ovw_preset_dbl")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    o["s_list_no"] = r.shot("o_s_list_no")
    fact("the stock way, PRESET, YES, NO: one level back, the menu on top (ovw_preset_back unchanged), the menu's glass of 1.",
         lst_vt == LIST_VT and top_vt(r) == MENU_VT and r.long("ovw_preset_back") == b0 and r.long("ovw_preset_dbl") == d0
         and D(o["s_list_no"], o["menu"]) == 0,
         f"list vt {lst_vt:#x} top vt {top_vt(r):#x} back +{r.long('ovw_preset_back') - b0} {D(o['s_list_no'], o['menu'])} px")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    fact("... the menu's NO: the screen before (the same views, pixel for pixel)",
         views(r) == before and D(r.shot("o_s_menu_no"), pre6) == 0, f"{D(r.glass(), pre6)} px")
    yes_steps(r, o)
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
    fact("stock 1.12: NO on the list goes back one level, to the menu (its glass before YES), as ours' after PRESET and YES",
         D(s_no, menu) == 0 and cmp(s_no, o["s_list_no"]) == 0, f"{D(s_no, menu)} {cmp(s_no, o['s_list_no'])} px")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
    s_back = r.shot("s_menu_no")
    # (each SYN tap steps the SYN page: ours' doubles of 2. started from different pages; compared from the same one)
    same = [t for t in ("hu", "fast") if cmp(pre, o[f"pre_{t}"]) == 0]
    fact("stock 1.12: the menu's NO: the screen before the menu, the screen ours' NO leaves after a double press from it",
         D(s_back, pre) == 0 and bool(same) and all(cmp(s_back, o[f"list_{t}_no"]) == 0 for t in same),
         f"{D(s_back, pre)} px; same page as {same}: " + " ".join(f"{cmp(s_back, o[f'list_{t}_no'])}" for t in same))
    LK.to_syn(r)
    pre3 = r.shot("s_pre3")
    for press, gap in ((12, WINDOW_GAP), (12, FAR_GAP)):
        pair(r, press, gap)
        fact(f"negative control, stock 1.12: two taps ({press} down, {gap} up): the menu opened and closed, the screen before, no list",
             D(r.shot(f"s_pair_{gap}"), pre3) == 0 and D(r.shot(f"s_pair_{gap}"), lst) > 300)
    fact("stock 1.12: the far-apart pair is the screen ours leaves", cmp(r.glass(), o["far"]) == 0)
    # 7. stock's list YES: the row's preset loaded, the menu up again once its notice is gone (ours' after PRESET, YES)
    LK.to_syn(r)
    s0 = sound(r)
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    menu7 = r.shot("s_menu7")
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    LK.tap(r, DOWN, 40)
    r.ticks(300)
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    fact("stock 1.12: the list's YES loads the row's preset into the track and goes back to the menu (its glass)",
         sound(r) != s0 and D(r.shot("s_list_yes"), menu7) == 0, f"loaded {sound(r) != s0} {D(r.glass(), menu7)} px")
    LK.tap(r, NO, 60)
    r.ticks(SETTLE)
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
