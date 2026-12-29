"""Lists of items in two columns, at stock's SETTINGS rate (2026-11-30, the User: "list items: can you make them all 2
columns as requested and discussed ... and can you use the same speed as is used by the main setting stock menu
(setting button) when turning level/data encoder ? this is THE reference for list of item + encoders"): the gate's
`lists` step, on the ColdFire emulator with the build installed over its own UI snapshot, the UI running.

The rate (csrc/knobs/knob.h; measured on stock 1.12's SETTINGS list, docs/design/ui/popups.md "The list rate"): a list
opened is a knob left alone, its rest (48) eats the first records (3 a count) down to 24; then 6 counts a row, the
leftover dropped, each row holding the rest again (+48); the rest refills 1 a knob tick (10 a second). The turns below
are records of D counts (the panel's encoder sums), each in its own UI item.

  1. MOD (LFO1), knob E turned +1: the WAVE list popup opens (the opening turn only opens it), drawn as MACHINE SEL's
     grid: the title bar inverted, the lit cell the value's, both columns filled (14 waves), the scrollbar;
  2. E +30: eaten by the rest; E +12: two rows; LEVEL/DATA +6 twice: eaten (the rest a row leaves), the third: a row;
     the lit cell follows (the value moved through the list's own path); NO closes it;
  3. MACHINE SEL (stock's MachineListView): LEVEL/DATA +9, +6 moves stock's cursor one row (stock's own rate: the
     reference, unchanged); FUNC + SYN twice: FILTER 2 SEL (ours), LEVEL/DATA +9, +6: one row (before 2026-11-30 its
     LEVEL went to stock's hidden filter cursor); NO;
  4. FX twice (INSERT 1), A pushed: INSERT SEL; LEVEL/DATA +9, +6: one row (the rest 21 + 48 after it); A +6 three
     times: eaten (69 -> 51 -> 33 -> 15), the fourth: a row; NO;
  5. (2026-12-01, the User: the two-column list "everywhere there is a list of items") the tunings: FUNC + KEYBOARD
     (KB SETUP), H turned +1: the TUNE list popup opens in the grid (nothing changes), H +30 eaten, +12 two rows: the
     track tuned with the second tuning past 12-TET (OFF first), its cell lit; H pushed: TUNING; A +1: the list over
     it, the tuning kept; A +30 eaten, +6 a row, +6 eaten: the tuning after; NO twice, the state put back (tn_set);
  6. (2026-12-10, the re-audit) GATER's PATN (16 patterns on a 0..127 knob): slot 1 GATER (ins_isel_pick), INSERT 1, C
     turned +1: the PATN list popup in the grid, the knob's value kept; C +30 eaten, +12 two rows: the value two
     patterns on (the middle of its band), its cell lit;
  7. an A2 filter's MODE (filter 1 ANALOG SVF, record 38: LP12 LP24 BP HP NTCH on a 0..127 record): FLTR 1/4, G +1: the
     MODE list popup; G +30, +12: two rows, the lit cell two on;
  7b. (2.0, 2026-12-12) FUNC + G on FLTR 1/4: the FLT1 list in FILTER SEL's two columns (the dotted line, the lamps
     left with WISHES inverted, ANALOG SVF's entry inverted, the title bar); FUNC + UP into DN2's lamp (DN2 inverted, its
     last filter lit); NO: closed, the filter as it was;
  8. FILTER 2 ANALOG (its own byte G, FLTR 3/4's G): the same list, FILTER 2's byte moved two modes (filter 1's kept);
  9. no fault.

Every check prints PASS or FAIL; the last line is PASS or FAIL. Screens: --json's stem + _png/ (popup_open, popup_moved,
msel_level, f2sel_level, isel_level, kbsetup_tune_open, kbsetup_tune_moved, tuning_tune_open, tuning_tune_moved).
Usage: emu_lists.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

FRAMES = 0x4058F8D4
MOD_KEY, FX_KEY, SYN_KEY, FUNC_KEY = (0, 5), (0, 4), (0, 1), (2, 0)     # codes 6, 5, 2, 17
TRIG_KEY, KEYBOARD, PUSH_H = (0, 0), (2, 1), (5, 7)                     # codes 1, 18, 48
NO = (1, 3)                                                             # code 12
DOWN_KEY = (1, 5)                                                       # code 14
PUSH_A = (5, 0)                                                         # code 41
LEVEL, KNOB_A, KNOB_E, KNOB_H = 8, 0, 4, 7                              # panel encoder channels
MSEL_VT, MSEL_CURSOR = 0x401DFDE8, 420                                  # stock's MachineListView, its cursor row
# msel.c's grid: cell k at x 2 + 61 (k // 6), glyph top y 12 + 8 (k % 6) from the glass's top; the lit cell's bar runs
# to x + 58 (x - 1 .. x + 58, y - 2 .. y + 5), past any name (a name ends by x + 57)
ROWS, COLW, X0, TOP = 6, 61, 2, 12


def cell_xy(k: int) -> tuple[int, int]:
    return X0 + (k // ROWS) * COLW, TOP + 8 * (k % ROWS)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    from emu_encoder_trace import guest
    from emulib.image import differences
    from emulib.machine import Machine
    from emulib.panel import Panel
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    from dnfw.mods import platform
    from dnfw.sampler import machines as SMx
    from unicorn import UC_PROT_ALL, UcError

    spec = json.loads(pathlib.Path(a.layout).read_text())
    lay, fn = spec["layout"], spec["c_text_symbols"]
    m = Machine(a.snapshot)
    stock = open(pathlib.Path(os.environ.get("DT2_SECTIONS", HERE.parent.parent / "sec111")) / "section_3_MAIN_OS.bin",
                 "rb").read()
    m.apply([(va, stock[va - 0x40000400:va - 0x40000400 + len(b)])
             for va, b in differences(stock, open(a.snapshot + ".section_3_MAIN_OS.bin", "rb").read())
             if va + len(b) <= 0x40000400 + len(stock)])
    sec3 = load(read_image(pathlib.Path(a.build))).container.find(3).unpack()
    m.apply(differences(stock, sec3))
    for va, blob in platform.emu_runtime(sec3):
        m.write(va, blob)
    from emulib import attkit
    attkit.store_kit(m)
    for pg in range(SMx.MIRROR & ~0xFFFFF, SMx.MIRROR + 0x500000, 0x100000):
        try:
            m.uc.mem_map(pg, 0x100000, UC_PROT_ALL)
        except UcError:
            pass
    m.flush()
    shots = pathlib.Path(a.json or "out/lists").with_suffix("")
    panel = Panel(m, png_dir=str(shots) + "_png")
    panel.tick_clock(FRAMES)

    results: list[tuple[str, bool]] = []
    report: dict = {"screens": {}}

    def check(name, ok, detail=""):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""), flush=True)

    for need in ("wpop_shown", "msel_grid", "ins_view_of"):
        if need not in fn:
            print(f"FAIL: no {need} in this build's C chunk: not the lists' grid", flush=True)
            return 1

    def i32(name):
        return int.from_bytes(m.read(lay[name], 4), "big", signed=True)

    def turn(enc, d):
        """one record of D counts on encoder ENC (8: LEVEL/DATA), handled (smp_input_seq moved) and drawn"""
        seq0 = m.long(lay["smp_input_seq"])
        panel.m.pc = panel.panelin.encoder(m.m, panel.profile, enc, d)
        panel.settle(10_000_000)
        for _ in range(6):
            if m.long(lay["smp_input_seq"]) != seq0:
                break
            panel.settle(5_000_000)
        panel.settle(10_000_000)                # (the redraw it asks for)

    def shot(name):
        report["screens"][name] = panel.screen(name)

    def glass():
        f = panel.capture.frames
        return frozenset(panel.panel.lit(bytes(f[-1]))) if f else frozenset()

    def lit_cell(g):
        """the grid's lit cell (0..11) on glass G, or None (none, or more than one)"""
        on = [k for k in range(2 * ROWS) if all((cell_xy(k)[0] + 58, cell_xy(k)[1] + r) in g for r in range(-1, 5))]
        return on[0] if len(on) == 1 else None

    def column_inked(g, col):
        """lit pixels inside column COL's cells' name area, the lit cell's bar left out"""
        x0 = X0 + col * COLW
        return sum(1 for x, y in g if x0 + 1 <= x <= x0 + 50 and TOP - 1 <= y <= TOP + 8 * ROWS)

    def popup_up():
        return guest(m, fn["wpop_shown"]) & 0xFFFFFFFF

    panel.settle(5_000_000)

    # 1. the WAVE list popup, opened by E
    panel.tap(MOD_KEY, after=20_000_000)
    panel.settle(20_000_000)
    shot("mod_page")
    g0 = glass()
    turn(KNOB_E, 1)
    g1 = glass()
    shot("popup_open")
    up1, at1 = popup_up(), lit_cell(g1)
    check("1. E turned on MOD: the WAVE list popup up", up1 == 1, f"wpop_shown {up1}")
    check("1. the title bar inverted (the list's label and place)", sum(1 for x in range(128) if (x, 0) in g1) > 100,
          f"{sum(1 for x in range(128) if (x, 0) in g1)} of 128 lit on row 0")
    check("1. one lit cell, the value's", at1 is not None, f"lit cell {at1}")
    check("1. two columns: names in both (14 waves)", column_inked(g1, 0) > 40 and column_inked(g1, 1) > 40,
          f"{column_inked(g1, 0)} / {column_inked(g1, 1)} pixels")
    check("1. the scrollbar (x 124 and 127, y 12..47)", all((124, y) in g1 and (127, y) in g1 for y in range(12, 48)))
    check("1. the page under it covered (the glass changed)", g1 != g0)

    # 2. the rate: E, then LEVEL/DATA
    seen = [at1]
    for enc, d in ((KNOB_E, 30), (KNOB_E, 12), (LEVEL, 6), (LEVEL, 6), (LEVEL, 6)):
        turn(enc, d)
        seen.append(lit_cell(glass()))
    shot("popup_moved")
    want = None if at1 is None else [at1, at1, at1 + 2, at1 + 2, at1 + 2, at1 + 3]
    check("2. E +30 eaten by the rest, +12 two rows; LEVEL/DATA +6 twice eaten, the third a row (stock's SETTINGS rate)",
          seen == want, f"lit cells {seen}, want {want}")
    check("2. the popup still up after LEVEL/DATA's turns", popup_up() == 1)
    panel.tap(NO, after=20_000_000)
    check("2. NO closes it", popup_up() == 0)

    # 3. MACHINE SEL (stock's) and FILTER 2 SEL (ours) on LEVEL/DATA
    panel.tap(SYN_KEY, after=20_000_000)
    panel.hold(FUNC_KEY, 3_000_000)
    panel.tap(SYN_KEY, after=3_000_000)
    panel.let_go(FUNC_KEY, after=20_000_000)
    v = guest(m, fn["ins_view_of"], MSEL_VT) & 0xFFFFFFFF
    c0 = m.long(v + MSEL_CURSOR) if v else None
    turn(LEVEL, 9)
    c1 = m.long(v + MSEL_CURSOR) if v else None
    turn(LEVEL, 6)
    c2 = m.long(v + MSEL_CURSOR) if v else None
    shot("msel_level")
    check("3. MACHINE SEL up (stock's view)", v != 0, f"{v:#x}")
    check("3. MACHINE SEL on LEVEL/DATA (stock's, the reference): +9 nothing, +6 one row", (c0, c1) == (c0, c0) and
          c0 is not None and c2 == c0 + 1, f"cursor {c0} {c1} {c2}")
    for _ in range(2):
        panel.hold(FUNC_KEY, 3_000_000)
        panel.tap(SYN_KEY, after=3_000_000)
        panel.let_go(FUNC_KEY, after=20_000_000)
    f_open, f0 = i32("f2sel_open"), i32("f2sel_at")
    stock_c = m.long(v + MSEL_CURSOR) if v else None
    turn(LEVEL, 9)
    f1 = i32("f2sel_at")
    turn(LEVEL, 6)
    f2 = i32("f2sel_at")
    shot("f2sel_level")
    check("3. FUNC + SYN twice: FILTER 2 SEL up", f_open == 1, f"f2sel_open {f_open}")
    check("3. FILTER 2 SEL on LEVEL/DATA: +9 nothing, +6 one row; stock's hidden cursor untouched",
          (f1, f2) == (f0, f0 + 1) and (m.long(v + MSEL_CURSOR) if v else None) == stock_c,
          f"rows {f0} {f1} {f2}, stock's cursor {stock_c} -> {m.long(v + MSEL_CURSOR) if v else None}")
    panel.tap(NO, after=20_000_000)
    panel.tap(NO, after=20_000_000)

    # 4. INSERT SEL: LEVEL/DATA, then A
    import struct
    from dnfw.inserts import design as _D                                # (ins.c TYPES: len(design.NAMES), 17)
    if _D.GATER in _D.GENIE and "smp_lamps_desc" in lay:                 # (2.0 stage 4) the moved inserts are genies, listed
        from dnfw.waverider import lampdesc as _LDS                      # only with their lamp: its presence descriptions in,
        pres = [y for y in _D.GENIE if y not in _D.GDESC]                # as lamps.c takes wish-ins' and wish-fx's (family 6:
        m.write(lay["smp_lamps_desc"], b"".join(_LDS.pack(_LDS.PRESENCE[y]) for y in pres))     # all of them, the list was
        m.write(lay["smp_lamps_ndesc"], struct.pack(">I", len(pres)))    # its OFF row alone without this)
    panel.tap(FX_KEY, after=10_000_000)
    panel.tap(FX_KEY, after=30_000_000)
    panel.tap(PUSH_A, after=20_000_000)
    i_open, i0 = i32("isel_open"), i32("isel_at")
    turn(LEVEL, 9)
    i1 = i32("isel_at")
    turn(LEVEL, 6)
    i2 = i32("isel_at")
    rows_a = []
    for d in (6, 6, 6, 6):
        turn(KNOB_A, d)
        rows_a.append(i32("isel_at"))
    shot("isel_level")
    check("4. A pushed on INSERT 1: INSERT SEL up", i_open == 1, f"isel_open {i_open}")
    check("4. INSERT SEL on LEVEL/DATA: +9 nothing, +6 one row", (i1, i2) == (i0, i0 + 1), f"rows {i0} {i1} {i2}")
    check("4. then A +6 three times eaten (the rest a row leaves), the fourth a row (the same list, the same rate)",
          rows_a == [i0 + 1, i0 + 1, i0 + 1, i0 + 2], f"rows {rows_a}")
    panel.tap(NO, after=20_000_000)
    check("4. NO closes it", i32("isel_open") == 0)

    # 5. (2026-12-01) the tunings in the grid: KB SETUP's H, TUNING's A (csrc/sampler/tune.c)
    if "tn_cur" in lay:
        panel.tap(TRIG_KEY, after=20_000_000)
        panel.hold(FUNC_KEY, 3_000_000)
        panel.tap(KEYBOARD, after=3_000_000)
        panel.let_go(FUNC_KEY, after=30_000_000)
        cur0, mask0 = i32("tn_cur"), i32("tn_mask")
        turn(KNOB_H, 1)
        g5 = glass()
        shot("kbsetup_tune_open")
        up5, at5 = popup_up(), lit_cell(g5)
        check("5. KB SETUP: H turned, the TUNE list popup up, nothing changed", up5 == 1 and
              (i32("tn_cur"), i32("tn_mask")) == (cur0, mask0), f"wpop_shown {up5}, tn_cur {cur0} -> {i32('tn_cur')}")
        check("5. KB SETUP's TUNE list in the grid: one lit cell, names in both columns (19 tunings)",
              at5 is not None and column_inked(g5, 0) > 40 and column_inked(g5, 1) > 40,
              f"lit {at5}, {column_inked(g5, 0)} / {column_inked(g5, 1)} pixels")
        turn(KNOB_H, 30)
        turn(KNOB_H, 12)
        g5b = glass()
        shot("kbsetup_tune_moved")
        on5 = i32("tn_mask") >> (m.read(0x42432A6C, 1)[0] & 15) & 1
        check("5. H +30 eaten, +12 two rows: the track tuned with the second tuning past 12-TET, its cell lit",
              on5 == 1 and i32("tn_cur") == 2 and lit_cell(g5b) == (None if at5 is None else at5 + 2),
              f"tn_cur {i32('tn_cur')}, tuned {on5}, lit {lit_cell(g5b)}")
        panel.tap(PUSH_H, after=30_000_000)
        cur1 = i32("tn_cur")
        check("5. H pushed: TUNING up", i32("tn_ui") == 1, f"tn_ui {i32('tn_ui')}")
        turn(KNOB_A, 1)
        g6 = glass()
        shot("tuning_tune_open")
        check("5. TUNING: A turned, the TUNE list popup up over it, the tuning kept", popup_up() == 1 and
              i32("tn_cur") == cur1 and lit_cell(g6) is not None, f"tn_cur {cur1} -> {i32('tn_cur')}, lit {lit_cell(g6)}")
        turn(KNOB_A, 30)
        turn(KNOB_A, 6)
        turn(KNOB_A, 6)
        shot("tuning_tune_moved")
        check("5. A +30 eaten, +6 a row, the next +6 eaten (stock's SETTINGS rate): the next tuning", i32("tn_cur") == cur1 + 1,
              f"tn_cur {cur1} -> {i32('tn_cur')}")
        panel.tap(NO, after=20_000_000)
        panel.tap(NO, after=20_000_000)
        tn_set = fn.get("tn_set")
        if tn_set:
            guest(m, tn_set, 0, 0, 0)               # (back as found: 12-TET, C, no track tuned)
    else:
        check("5. the tunings' list: no tune.c in this build", False)

    track = m.read(0x42432A6C, 1)[0] & 15
    kit = struct.unpack(">I", bytes(m.read(0x800052A0, 4)))[0]
    snd = kit + 52 + 1163 * track
    KNOB_C, KNOB_G = 2, 6

    # 6. (2026-12-10) GATER's PATN in the grid (csrc/inserts/ins.c patn_move)
    if "ins_isel_pick" in fn and "ins_kv" in lay:
        panel.tap(TRIG_KEY, after=20_000_000)
        guest(m, fn["ins_isel_pick"], 0, 11)
        kv = lay["ins_kv"] + ((track * 2 + 0) * len(_D.NAMES) + 11) * 6 + 1   # ins_kv[t][slot 0][GATER][PATN]
        m.write(kv, bytes([4]))                                          # 16TH, the middle of its band
        panel.tap(FX_KEY, after=10_000_000)
        panel.tap(FX_KEY, after=30_000_000)
        turn(KNOB_C, 1)
        g7 = glass()
        shot("gater_patn_open")
        up7, at7, v7 = popup_up(), lit_cell(g7), m.read(kv, 1)[0]
        check("6. INSERT 1 GATER: C turned, the PATN list popup up in the grid, PATN kept", up7 == 1 and at7 == 0
              and v7 == 4, f"wpop_shown {up7}, lit {at7}, PATN {v7}")
        turn(KNOB_C, 30)
        turn(KNOB_C, 12)
        g7b = glass()
        shot("gater_patn_moved")
        v7b = m.read(kv, 1)[0]
        check("6. C +30 eaten, +12 two rows: PATN two patterns on (4TH, the middle of its band), its cell lit",
              v7b == 2 * 8 + 4 and lit_cell(g7b) == 2, f"PATN {v7b}, lit {lit_cell(g7b)}")
        panel.tap(NO, after=20_000_000)
        guest(m, fn["ins_isel_pick"], 0, 0)                             # (back as found: slot 1 OFF)
    else:
        check("6. GATER's PATN list: no ins_isel_pick / ins_kv in this build", False)

    # 7. an A2 filter's MODE on filter 1's FLTR 1/4 (csrc/waverider/page.c flt_cell)
    f1_was = m.read(snd + 0xDF, 1)[0]
    m.write(snd + 0xDF, bytes([7]))                                      # ANALOG SVF (an A2 filter: types 7..11)
    panel.tap(TRIG_KEY, after=20_000_000)
    panel.tap((0, 2), after=30_000_000)                                  # [FLTR]: FLTR 1/4
    turn(KNOB_G, 1)
    g8 = glass()
    shot("a2_mode_open")
    up8, at8 = popup_up(), lit_cell(g8)
    check("7. filter 1 ANALOG SVF, FLTR 1/4: G turned, the MODE list popup up in the grid", up8 == 1 and at8 is not None,
          f"wpop_shown {up8}, lit {at8}")
    sg = 1 if at8 is None or at8 <= 2 else -1                            # (toward the far end of the five)
    turn(KNOB_G, 30 * sg)
    turn(KNOB_G, 12 * sg)
    g8b = glass()
    shot("a2_mode_moved")
    check("7. G 30 counts eaten, 12 more two rows: the mode two on, its cell lit",
          at8 is not None and lit_cell(g8b) == at8 + 2 * sg, f"lit {at8} -> {lit_cell(g8b)}")
    panel.tap(NO, after=20_000_000)

    # 7b. (2.0, 2026-12-12: plugins.md 7, "FUNC + G's filter popup") the FLT1 list in FILTER SEL's two columns: FUNC held,
    # G turned on FLTR 1/4 (filter 1 ANALOG SVF, WISHES' lamp); FUNC + UP moves a row, into DN2's lamp; NO puts it back
    if "msel_fp_draw" in fn:
        from dnfw.waverider import msel as MS
        frows, flamps = MS.filter_rows(), MS.filter_lamps()
        at0 = frows.index(7)
        sc0 = MS.lamp_screen(frows, flamps, at0)
        ups = sum(1 for k in range(at0) if MS._lamp_of(flamps, frows[k]) == sc0["lit"]) + 1   # to DN2's last row
        sc1 = MS.lamp_screen(frows, flamps, at0 - ups)

        def lamp_lit(g, sc):
            """the lit lamp's bar on glass G (mlamp.c bar: LX0 - 1 .. LX1, y - 2 .. y + 5), and only it"""
            ys = dict(sc["lamps"])
            on = [l_ for l_, y in sc["lamps"] if all((MS.LAMP_X[1], y + r) in g for r in range(-1, 5))]
            return on == [sc["lit"]] and sc["lit"] in ys

        def entry_lit(g, sc, at):
            y = dict(sc["entries"]).get(at)
            return y is not None and all((MS.ENTRY_X[1], y + r) in g for r in range(-1, 5))

        panel.hold(FUNC_KEY, 3_000_000)
        turn(KNOB_G, 1)
        g7c = glass()
        shot("flt1_list_open")
        op = guest(m, fn["msel_fp_open"]) & 0xFFFFFFFF
        check("7b. FUNC + G on FLTR 1/4: the FLT1 list up, drawn in two columns: the dotted line at x 36",
              op == 1 and sum(1 for y in range(10, 60, 2) if (36, y) in g7c) >= 20, f"fp_open {op}")
        check("7b. the lamps left, the cursor's (WISHES, ANALOG SVF's) inverted; its entry inverted on the right",
              lamp_lit(g7c, sc0) and entry_lit(g7c, sc0, at0), f"lit lamp {sc0['lit']}, entry row {at0}")
        check("7b. the title bar inverted (FLT1 and the place)", sum(1 for x in range(128) if (x, 0) in g7c) > 100)
        for _ in range(ups):
            panel.tap((1, 2), after=10_000_000)                          # UP (FUNC still held): one row
        g7d = glass()
        shot("flt1_list_dn2")
        check(f"7b. FUNC + UP x{ups}: into DN2's lamp, its last filter lit, DN2 inverted on the left",
              sc1["lit"] != sc0["lit"] and lamp_lit(g7d, sc1) and entry_lit(g7d, sc1, at0 - ups),
              f"lit lamp {sc1['lit']}, entry row {at0 - ups}")
        panel.tap(NO, after=20_000_000)
        panel.let_go(FUNC_KEY, after=20_000_000)
        check("7b. NO closes it, the filter as it was (ANALOG SVF)",
              (guest(m, fn["msel_fp_open"]) & 0xFFFFFFFF) == 0 and m.read(snd + 0xDF, 1)[0] == 7,
              f"filter {m.read(snd + 0xDF, 1)[0]}")
    else:
        check("7b. the FUNC + G list in two columns: no msel_fp_draw in this build", False)

    # 8. FILTER 2 ANALOG: its own byte (csrc/filter2/f2_page.c list_move)
    scratch = lay["f2_tcell"] + 2 * 14 * 16
    f2 = bytes([7, 0, 0, 64, 64, 127, 0, 0, 100, 0, 0, 0, 127, 0, 0, 1, 0, 127, 0, 2])   # ANALOG, G (MODE) 0
    m.write(scratch, f2)
    rc9 = guest(m, lay["wish_put"], snd, 0x15, scratch, len(f2)) & 0xFFFFFFFF
    m.write(scratch, bytes(28))
    panel.tap(TRIG_KEY, after=20_000_000)
    panel.tap((0, 2), after=30_000_000)
    panel.tap((0, 2), after=30_000_000)
    panel.tap(DOWN_KEY, after=30_000_000)                                # FLTR 3/4: FILTER 2's first page
    turn(KNOB_G, 1)
    g9 = glass()
    shot("f2_mode_open")
    up9, at9 = popup_up(), lit_cell(g9)
    turn(KNOB_G, 30)
    turn(KNOB_G, 12)
    g9b = glass()
    shot("f2_mode_moved")
    n9 = guest(m, lay["wish_get"], snd, 0x15, scratch, 28) & 0xFFFFFFFF
    got9 = bytes(m.read(scratch, 28))
    m.write(scratch, bytes(28))
    check("8. FILTER 2 ANALOG, FLTR 3/4: G turned, the MODE list popup up (MODE 0 lit)", rc9 == 0 and up9 == 1 and at9 == 0,
          f"put {rc9}, wpop_shown {up9}, lit {at9}")
    check("8. G +30 eaten, +12 two rows: FILTER 2's MODE byte in the third mode's band (BP), its cell lit",
          n9 == 20 and got9[1] * 5 // 127 == 2 and lit_cell(g9b) == 2, f"byte {got9[1]}, lit {lit_cell(g9b)}")
    panel.tap(NO, after=20_000_000)
    m.write(snd + 0xDF, bytes([f1_was]))

    faults = getattr(m.m, "faults", [])
    check("9. no fault", not faults, str(faults[:3]))
    failed = [n for n, ok in results if not ok]
    report["results"] = results
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str))
    print(f"{len(results) - len(failed)}/{len(results)} passed", flush=True)
    print(("FAIL: " + "; ".join(failed[:6])) if failed else
          "PASS: the lists in two columns at stock's SETTINGS rate: the popup's grid, its knob and LEVEL/DATA, "
          "MACHINE SEL, FILTER 2 SEL, INSERT SEL, the tunings (KB SETUP's H, TUNING's A), GATER's PATN, the A2 filters' "
          "MODE (filter 1 and FILTER 2), FUNC + G's list in two columns", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
