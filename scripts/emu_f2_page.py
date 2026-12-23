"""FILTER 2's pages (FLTR 3/4 and 4/4) in the ColdFire emulator, OS 1.12, on a build (csrc/filter2/f2.c, f2_page.c;
docs/design/effects/filter2.md; 2026-11-26, the User: "the same as filter 1, plus OFF").

    python scripts/emu_f2_page.py --snapshot SNAP --build BUILD.syx --json OUT

Keys pressed as a person presses them (emu_updown_pages.Rig). Each step leaves the glass as a PNG (OUT's folder
OUT_png/); the checks (FILTER 2 OK ends a pass):
  1. [FLTR] from TRIG: stock's FLTR 1/2 (word +0x90 = 0); [FLTR]: 2/2; [FLTR]: ours, 3/4 (f2_up 3), stock still on 2/2
     under it; [FLTR]: 4/4; [FLTR]: ours closes, stock's 1/2 (the tap went on to stock: 2/2 -> 1/2).
  2. The arrows: on 2/2 DOWN: 3/4; DOWN: 4/4; DOWN: still 4/4 (the end); UP: 3/4; UP: closed, stock's 2/2.
  3. FLTR 3/4's knobs into their kinds (f2_tcell, the UI pass's cells from the record): A ATK, B DEC, C SUS, D REL,
     E FREQ, F RESO, G (the type's third knob), H ENV.
  4. FLTR 4/4's: A DEL, B empty (2026-12-20), C DRIV, D KEY.T (top 100), E BASE and F WDTH (f2_tbw), G BW.RT right POST
     (f2_bwrt), H RSET right ON (f2_rset). Stock's FLTR 2/4 with FILTER 2 on (2026-12-20, the User): B (ROUT) right:
     PARALLEL (f2_par, f2_toggles), its SER / PAR box changes, no routes popup; left: SERIAL; C (MIX) down: FILTER 2's MIX.
  5. A on 3/4 opens the routes popup (mxp_opens), A again closes it.
  6. FUNC + turn G on 3/4: the FLT2 list; FUNC let go: picked (LIVE SELECT): its second row, MULTI-MODE (TYPE 1;
     f2_sel_row, f2_type, f2_on has the track); the other values kept. FUNC held + A on 3/4 turns DEL.
  7. NO closes ours; TRIG closes ours.
  8. The words (f2_pkt), once the frames ran: MAGIC 'F4'; ON = the voices playing the UI track's sound, SER; their
     four words carry FREQ RES G RSET BW.RT / ENV KEY.T DRIV MIX TYPE / ATK DEC SUS REL / DEL BASE WDTH as set; a voice
     on no sound of the kit has none.
  9. Old fields (direct: wish_put) on other tracks, written once as 20 bytes by f2_poll (f2_converts) with the
     User's conversion (2026-11-26): a 16-byte DIODE BP field and a 10-byte LADDER HP one (its envelope filter 1's,
     the sound's value slots 70 DEL .. 75 RSET, direct): TYPE 6 + MODL, G the mode's middle, KEY.T min(100, round(200 k
     / 127)), ENV 64 + round((e - 64) 128 / 126), FREQ RES DRIV MIX PAR ATK DEC RSET kept, FRQ2 127 RES2 0 MOD2 0,
     BASE 0 WDTH 127 BW.RT 0.
 9b. (2026-12-20, the User: "Reset DEL to 0 on load") a version 2 field of an ANALOG type: DEL 0, version 3, written once;
     of another type: kept. Filter 1 on an ANALOG type without WT_A1F: its DEL set 0 once, the mark written; with it: kept.
 10. Filter 1's page, pixel for pixel (the User: "knob for knob, same labels, same value texts, stock's envelope drawing,
     the same response curve"): for each of filter 1's types (MULTI-MODE, LOWPASS 4, EQUALIZER, COMB -, LEGACY LP/HP,
     COMB + and an ANALOG one), filter 1 set to it and FILTER 2 to the same type with the sound's filter values (direct),
     FLTR 3/4 equals stock's FLTR 1/4 and FLTR 4/4 equals stock's 2/4 below the title bar (x 18..121), but for 4/4's B
     and C (stock's empty places: on stock's 2/4 FILTER 2's ROUT and MIX, on 4/4 empty and DRIV, 2026-12-20) and, on the
     ANALOG type, 3/4's C D (2026-12-20, the User: one ANALOG filter; its second filter's FRQ2 RES2 places are empty).
 11. The title bar's icon on FLTR 3/4 and 4/4 is FILTER 2's type's (2026-11-26, the User): filter 1 MULTI-MODE,
     FILTER 2 COMB +: COMB +'s icon while the page's name is up, never MULTI-MODE's.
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
import emu_updown_pages as U  # noqa: E402
from emu_encoder_trace import guest  # noqa: E402
from emu_fltr_subpage import FLTR_VTABLE, find_views  # noqa: E402

UI_TRACK = 0x42432A6C
KIT = 0x800052A0
VSOUND = 0x800052A8
SUB = 0x90
N_C, N_K = 14, 13                               # f2.h: a voice's cells, its kinds
K = dict(TYPE=0, G=1, DRIV=2, KEYT=3, FREQ=4, RES=5, ENV=6, MIX=7, ATK=8, DEC=9, SUS=10, REL=11, DEL=12)
WT_FLT2 = 0x15
WT_A1F = 0x1B                                   # (2026-12-20) csrc/wishes/wish.h: filter 1's ANALOG type is this build's
F2_VERSION = 3                                  # f2.h (3 since 2026-12-20: an ANALOG type's DEL is its envelope's delay)
V_N = 20                                        # f2.h: the field's bytes (2026-11-26)
PUSH = 41                                       # encoder A's push; the eight 41..48
MAGIC = 0x4634                                  # 'F4' (dnfw.filter2.design.MAGIC >> 16)
# filter 1's value slots (the records' +4: FREQ 67, RESO 68, TYPE 66, ENV 69, DEL 70 ATK 71 DEC 72 SUS 73 REL 74, RSET
# 75, BASE 76, WDTH 77, BW.RT 78, KEY.T 79) for the pixel check, and FILTER 2's field with the same values
SLOTS = {66: 1, 67: 90, 68: 40, 69: 90, 70: 10, 71: 30, 72: 50, 73: 70, 74: 40, 75: 1, 76: 20, 77: 100, 78: 1, 79: 50}


# FILTER 2's defaults (csrc/filter2/f2.c DEF): TYPE 0 = OFF; DEF_ON: the same with TYPE 1, so the pages are there
DEF = bytes([0, 0, 0, 0, 64, 127, 0, 0, 127, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, F2_VERSION])
DEF_ON = bytes([1]) + DEF[1:]


def dots(lit: set, x0: int = 124) -> int:
    """lit pixels in the page dots' column (x 124..127, under the title bar)"""
    return sum(1 for x, y in lit if x >= x0 and y >= U.TITLE_ROWS)


def field(ty: int) -> bytes:
    """FILTER 2's 20 bytes (f2.h V_*) for TYPE TY with SLOTS' values"""
    s = SLOTS
    return bytes([ty, s[66], 0, s[79], s[69], 127, 0, s[68], s[67], 0, s[71], s[72], s[73], s[74], s[70], s[75], s[76],
                  s[77], s[78], F2_VERSION])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    r = U.Rig(a)
    lay = r.lay
    m = r.m
    rep: dict = {"steps": [], "checks": []}
    fails = []

    def u32(name: str, i: int = 0) -> int:
        return struct.unpack(">I", bytes(m.read(lay[name] + 4 * i, 4)))[0]

    def s32(name: str) -> int:
        return struct.unpack(">i", bytes(m.read(lay[name], 4)))[0]

    def sub() -> int:
        vs = find_views(m, FLTR_VTABLE)
        return struct.unpack(">I", bytes(m.read(vs[0] + SUB, 4)))[0] if vs else -1

    def track() -> int:
        return m.read(UI_TRACK, 1)[0] & 15

    def kit() -> int:
        return struct.unpack(">I", bytes(m.read(KIT, 4)))[0]

    def cells(t: int | None = None) -> list[int]:
        """track T's (the UI track's) knobs as the UI pass read them from its record: f2_tcell, cells by kind"""
        t = track() if t is None else t
        return list(struct.unpack(f">{N_C}H", bytes(m.read(lay["f2_tcell"] + 2 * N_C * t, 2 * N_C))))

    def popup_up() -> bool:                      # the routes popup up (routes_pop.c mxp_visible())
        return (guest(m, lay["mxp_visible"]) & 0xFFFFFFFF) != 0

    def kn(name: str, t: int | None = None) -> int:
        return cells(t)[K[name]] >> 8

    def step(name: str) -> dict:
        r.p.run_ticks(U.SETTLE_TICKS)
        st = {"step": name, "f2_up": s32("f2_up"), "sub": sub(), "cells": [c >> 8 for c in cells()]}
        r.png(r.glass(), name)
        rep["steps"].append(st)
        print(name, st, flush=True)
        return st

    def check(what: str, ok: bool, detail: str = "") -> None:
        rep["checks"].append({"what": what, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + what + (f": {detail}" if detail else ""), flush=True)
        if not ok:
            fails.append(what)

    scratch = lay["f2_tcell"] + 2 * N_C * 16     # (row 16 of f2_tcell, 28 bytes: a scratch here, zeroed after)

    def put(t: int, data: bytes) -> int:
        """track T's FILTER 2 field set to DATA (direct, the UI's registers kept)"""
        m.write(scratch, data)
        rc = guest(m, lay["wish_put"], kit() + 52 + 1163 * t, WT_FLT2, scratch, len(data)) & 0xFFFFFFFF
        m.write(scratch, bytes(2 * N_C))
        return rc

    def mark1(t: int) -> int:
        """track T's sound marked as this build's ANALOG filter 1 (WT_A1F: its DEL never reset as an old one's)"""
        m.write(scratch, bytes([1]))
        rc = guest(m, lay["wish_put"], kit() + 52 + 1163 * t, WT_A1F, scratch, 1) & 0xFFFFFFFF
        m.write(scratch, bytes(2 * N_C))
        return rc

    def get(t: int, tag: int = WT_FLT2) -> tuple[int, bytes]:
        n = guest(m, lay["wish_get"], kit() + 52 + 1163 * t, tag, scratch, 2 * N_C) & 0xFFFFFFFF
        out = bytes(m.read(scratch, 2 * N_C))
        m.write(scratch, bytes(2 * N_C))
        n = n - (1 << 32) if n & 0x80000000 else n
        return n, out[:max(n, 0)]

    gen0 = u32("f2_gen")
    # 0. (2026-12-11, the User: "can we have only 2 pages when filter 2 is off ?") FILTER 2 OFF: stock's FLTR alone,
    # 1/2 -> 2/2 -> 1/2, DOWN on 2/2 does nothing of ours, stock's two dots only
    t0 = track()
    rc0 = put(t0, DEF)
    r.tap(U.KEYS["TRIG"])
    r.tap(U.KEYS["FLTR"])
    s = step("0_off_1")
    off1 = s["sub"] == 0 and s["f2_up"] == 0
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    s = step("0_off_2")
    off2 = s["sub"] == 1 and s["f2_up"] == 0
    dots_off = dots(set(r.P.lit(r.glass())))
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    s = step("0_off_back1")
    off3 = s["sub"] == 0 and s["f2_up"] == 0
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    r.tap(U.DOWN)
    s = step("0_off_down")
    off4 = s["sub"] == 1 and s["f2_up"] == 0 and s32("f2_up") == 0
    rc0b = put(t0, DEF_ON)                      # a FILTER 2 type: the four pages from here on
    r.tap(U.KEYS["TRIG"])
    r.tap(U.KEYS["FLTR"])
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    s = step("0_on_2")
    dots_on = dots(set(r.P.lit(r.glass())))
    check("0: FILTER 2 OFF: [FLTR] 1/2 -> 2/2 -> 1/2 (stock's), DOWN on 2/2 opens nothing; two dots, four with a type",
          rc0 == 0 and rc0b == 0 and off1 and off2 and off3 and off4 and s["sub"] == 1 and 0 < dots_off < dots_on,
          f"put {rc0} {rc0b}, walk {off1} {off2} {off3} {off4}, dots off {dots_off} on {dots_on}")
    # 1. [FLTR] walks 1/4 -> 2/4 -> 3/4 -> 4/4 -> 1/4 (FILTER 2 TYPE 1)
    r.tap(U.KEYS["TRIG"])
    r.tap(U.KEYS["FLTR"])
    s = step("1_fltr1")
    check("1: FLTR 1/4 (stock's 1/2), ours not up", s["sub"] == 0 and s["f2_up"] == 0)
    r.tap(U.KEYS["FLTR"])
    s = step("1_fltr2")
    check("1: FLTR 2/4 (stock's 2/2)", s["sub"] == 1 and s["f2_up"] == 0)
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    s = step("1_fltr3")
    check("1: [FLTR] on 2/4 opens FLTR 3/4, stock stays on 2/2", s["f2_up"] == 3 and s["sub"] == 1)
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    s = step("1_fltr4")
    check("1: [FLTR] on 3/4: 4/4", s["f2_up"] == 4 and s["sub"] == 1)
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    s = step("1_back1")
    check("1: [FLTR] on 4/4: closed, stock's FLTR 1/2", s["f2_up"] == 0 and s["sub"] == 0)
    # 2. the arrows
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    r.tap(U.DOWN)
    s = step("2_down3")
    check("2: DOWN on 2/4: 3/4", s["f2_up"] == 3 and s["sub"] == 1)
    r.tap(U.DOWN)
    s = step("2_down4")
    check("2: DOWN on 3/4: 4/4", s["f2_up"] == 4)
    r.tap(U.DOWN)
    s = step("2_down4b")
    check("2: DOWN on 4/4: still 4/4 (the end)", s["f2_up"] == 4)
    r.tap(U.UP)
    s = step("2_up3")
    check("2: UP on 4/4: 3/4", s["f2_up"] == 3)
    r.tap(U.UP)
    s = step("2_up2")
    check("2: UP on 3/4: closed, stock's 2/2", s["f2_up"] == 0 and s["sub"] == 1)
    # 3. FLTR 3/4's knobs
    r.tap(U.DOWN)
    before = {n: kn(n) for n in K}
    for enc, d in ((0, 6), (1, -5), (2, 7), (3, -4), (4, -12), (5, 5), (6, 6), (7, 5)):
        r.turn(enc, d)
    s = step("3_knobs")
    after = {n: kn(n) for n in K}
    rep["page3"] = {"before": before, "after": after}
    check("3: FLTR 3/4: A ATK up, B DEC down, C SUS up, D REL down",
          after["ATK"] > before["ATK"] and after["DEC"] < before["DEC"] and after["SUS"] > before["SUS"]
          and after["REL"] < before["REL"])
    check("3: FLTR 3/4: E FREQ down, F RESO up, G (TYPE) up, H ENV up",
          after["FREQ"] < before["FREQ"] and after["RES"] > before["RES"] and after["G"] > before["G"]
          and after["ENV"] > before["ENV"])
    check("3: the 4/4 knobs untouched by the 3/4 turns",
          all(after[n] == before[n] for n in ("DEL", "KEYT", "MIX", "DRIV", "TYPE")))
    # 4. FLTR 4/4's
    r.tap(U.DOWN)
    t = track()
    b4 = {n: kn(n) for n in K}
    bw0 = bytes(m.read(lay["f2_tbw"] + 2 * t, 2))
    for enc, d in ((0, 4), (1, -9), (2, 5), (3, 60), (3, 60), (3, 60), (4, 7), (5, -6)):
        r.turn(enc, d)
    r.p.run_ticks(60)
    a4 = {n: kn(n) for n in K}
    bw1 = bytes(m.read(lay["f2_tbw"] + 2 * t, 2))
    rep["page4"] = {"before": b4, "after": a4, "bw": [list(bw0), list(bw1)]}
    check("4: FLTR 4/4: A DEL up, B empty (MIX untouched), C DRIV up, D KEY.T up to its top 100",
          a4["DEL"] > b4["DEL"] and a4["MIX"] == b4["MIX"] and a4["DRIV"] > b4["DRIV"] and a4["KEYT"] == 100)
    check("4: E BASE up, F WDTH down (the track's, f2_tbw)", bw1[0] > bw0[0] and bw1[1] < bw0[1], f"{bw0} -> {bw1}")
    r.turn(6, 1)
    r.turn(7, 1)
    s = step("4_bwrt_rset")
    check("4: G (BW.RT) right: POST (f2_bwrt); H (RSET) right: ON (f2_rset)",
          (u32("f2_bwrt") >> t) & 1 == 1 and (u32("f2_rset") >> t) & 1 == 1)
    # (2026-12-20, the User) ROUT and MIX on stock's FLTR 2/4, B and C, while FILTER 2 is on
    r.tap(U.UP)
    r.tap(U.UP)
    r.p.run_ticks(60)
    ser = r.glass()
    tog0, ref0, opens0, mix0 = u32("f2_toggles"), u32("mxp_refusals"), u32("mxp_opens"), kn("MIX")
    r.turn(1, 1)
    r.p.run_ticks(60)
    s = step("4_2of4_rout_par")
    par = r.glass()
    def label(g):                                       # B's cell (the SER / PAR box and its label)
        return {(x, y) for x, y in r.P.lit(g) if 48 <= x <= 76 and y <= 37}

    check("4/5: stock's FLTR 2/4 (FILTER 2 on), B (ROUT) right: PARALLEL (f2_par, f2_toggles), its cell changes, "
          "no routes popup",
          sub() == 1 and s32("f2_up") == 0 and (u32("f2_par") >> t) & 1 == 1 and u32("f2_toggles") == tog0 + 1
          and label(ser) != label(par) and u32("mxp_opens") == opens0 and not popup_up(),
          f"refusals {ref0} -> {u32('mxp_refusals')}")
    r.turn(1, -1)
    r.turn(2, -9)
    r.p.run_ticks(60)
    s = step("4_2of4_rout_ser_mix")
    check("4: B left: SERIAL; C (MIX) down, FILTER 2's MIX",
          (u32("f2_par") >> t) & 1 == 0 and kn("MIX") < mix0, f"MIX {mix0} -> {kn('MIX')}")
    # 5. A on 3/4: the routes popup
    r.tap(U.DOWN)
    opens0 = u32("mxp_opens")
    r.tap(PUSH + 0)
    r.p.run_ticks(60)
    s = step("5_push_a")
    check("5: A (ATK) pushed on 3/4: the routes popup", u32("mxp_opens") == opens0 + 1 and popup_up())
    r.tap(PUSH + 0)                             # (the popup's own knob pushed, no turn: closed, as stock's pages')
    r.p.run_ticks(60)
    check("5: A pushed again closes the popup, ours stays", not popup_up() and s32("f2_up") == 3)
    # 6. FUNC + turn G: the FLT2 list
    keep = {n: kn(n) for n in ("ATK", "FREQ", "MIX", "DEL")}
    r.down(U.FUNC, 4)
    r.turn(6, 1)                                # (the first turn opens it)
    r.turn(6, 9)                                # (2026-11-30: stock's SETTINGS rate: the knob's rest eats 9 counts,
    r.turn(6, 6)                                # then 6 counts a row) the row after the current: from MULTI-MODE (TYPE 1,
                                                # section 0's DEF_ON: FILTER 2 OFF has no 3/4 since 2026-12-11) LOWPASS 4
    s = step("6_flt2")
    r.up(U.FUNC, 4)
    r.p.run_ticks(120)
    row = guest(m, lay["f2_sel_row"], t) & 0xFFFFFFFF   # (the UI's registers and PC kept: it runs on after)
    s = step("6_picked")
    rep["flt2_row"] = row
    check("6: FUNC + G on 3/4: FLT2 list, FUNC let go: the next row, LOWPASS 4 (TYPE 2), picked",
          row == 2 and kn("TYPE") == 2 and m.read(lay["f2_type"] + t, 1)[0] == 2 and (u32("f2_on") >> t) & 1 == 1,
          f"row {row} TYPE {kn('TYPE')}")
    check("6: the pick keeps the other values (ATK, FREQ, MIX, DEL as turned)",
          all(kn(n) == v for n, v in keep.items()), str(keep))
    fa0 = {n: kn(n) for n in K}                 # FUNC held on 3/4: A is DEL (as stock's FLTR 1/2)
    r.down(U.FUNC, 4)
    r.turn(0, 5)
    r.up(U.FUNC, 4)
    r.p.run_ticks(60)
    func_a = {n: kn(n) for n in K}
    check("6: FUNC held + A on 3/4 turns DEL (ATK as it was)",
          s32("f2_up") == 3 and func_a["DEL"] > fa0["DEL"] and func_a["ATK"] == fa0["ATK"],
          f"DEL {fa0['DEL']} -> {func_a['DEL']}")
    # 7. leaving
    r.tap(U.NO)
    s = step("7_no")
    check("7: NO closes ours", s["f2_up"] == 0)
    r.tap(U.DOWN)
    r.tap(U.KEYS["TRIG"])
    s = step("7_trig")
    check("7: TRIG closes ours (TRIG's page)", s["f2_up"] == 0)
    # 8. the words (MULTI-MODE again, as before 2026-12-11: FILTER 2 SEL's pick, direct)
    guest(m, lay["f2_sel_pick"], t, 1)
    r.p.run_ticks(60)
    k0 = kit()
    rep["frames_packed"] = u32("f2_packs")
    if not rep["frames_packed"]:                # (no audio frame here: mx_eval never ran) the frame's packing, called
        m.write(VSOUND + 12, struct.pack(">I", k0 + 52 + 1163 * t))    # as mx_eval calls it with no matrix pass (every
        m.write(VSOUND + 20, struct.pack(">I", 0))                     # 2nd call), voice 3 on the UI track's sound,
        for _ in range(2):                                             # voice 5 on none
            guest(m, lay["f2_frame"], 0)
    vs = [struct.unpack(">I", bytes(m.read(VSOUND + 4 * v, 4)))[0] for v in range(16)]
    mine = [v for v in range(16) if vs[v] == k0 + 52 + 1163 * t]
    none = [v for v in range(16) if not (k0 + 52 <= vs[v] < k0 + 52 + 16 * 1163 and (vs[v] - k0 - 52) % 1163 == 0)]
    w = [u32("f2_pkt", i) for i in range(66)]
    c = {n: kn(n) for n in K}
    freq = cells()[K["FREQ"]]
    bw = bytes(m.read(lay["f2_tbw"] + 2 * t, 2))
    want = (freq | c["RES"] << 15 | c["G"] << 22 | 1 << 29 | 1 << 30,
            c["ENV"] | c["KEYT"] << 7 | c["DRIV"] << 14 | c["MIX"] << 21 | 1 << 28,
            c["ATK"] | c["DEC"] << 7 | c["SUS"] << 14 | c["REL"] << 21,
            c["DEL"] | bw[0] << 7 | bw[1] << 14)
    rep["words"] = [hex(x) for x in w]
    rep["voices_on_track"], rep["voices_on_none"] = mine, none
    check("8: f2_gen moved, MAGIC 'F4' in the words", u32("f2_gen") != gen0 and w[0] >> 16 == MAGIC)
    check("8: ON = the voices playing the UI track's sound, SER; their four words as set (RSET ON, BW.RT POST)",
          bool(mine) and (w[1] & 0xFFFF) == sum(1 << v for v in mine) and w[1] >> 16 == 0
          and all(tuple(w[2 + 4 * v:6 + 4 * v]) == want for v in mine), f"want {[hex(x) for x in want]}")
    check("8: a voice on no sound of the kit: no words", all(w[2 + 4 * v:6 + 4 * v] == [0, 0, 0, 0] for v in none))
    # 9. old fields converted
    t16, t10 = (t + 5) & 15, (t + 6) & 15
    old16 = bytes([4, 2, 10, 64, 100, 90, 1, 30, 70, 0, 20, 40, 60, 80, 9, 1])    # DIOD BP, KEY.T 64, ENV 100, PAR
    old10 = bytes([2, 3, 11, 127, 0, 100, 0, 31, 90, 0])                           # LADR HP, KEY.T 127, ENV 0
    env = {70: 5, 71: 40, 72: 50, 73: 60, 74: 70, 75: 1}       # filter 1's DEL ATK DEC SUS REL RSET (track t10)
    snd10 = k0 + 52 + 1163 * t10
    for slot, k in env.items():
        m.write(snd10 + 0x14 + 2 * slot, struct.pack(">H", k << 8))
    conv0 = u32("f2_converts")
    rc = (put(t16, old16), put(t10, old10))
    r.p.run_ticks(120)
    got16, got10 = get(t16), get(t10)
    rep["convert"] = {"put": rc, "16": [got16[0], list(got16[1])], "10": [got10[0], list(got10[1])],
                      "converts": u32("f2_converts") - conv0}
    want16 = bytes([10, 64, 10, min(100, round(200 * 64 / 127)), 64 + round(36 * 128 / 126), 90, 1, 30, 70, 0, 20, 40,
                    127, 0, 0, 1, 0, 127, 0, F2_VERSION])
    want10 = bytes([8, 89, 11, 100, 64 + round(-64 * 128 / 126) if 64 + round(-64 * 128 / 126) >= 0 else 0, 100, 0, 31,
                    90, 0, 40, 50, 127, 0, 0, 1, 0, 127, 0, F2_VERSION])
    check("9: a 16-byte field (DIODE BP): written once as 20 bytes, TYPE 10, G 64, KEY.T 101 -> 100, ENV 100 -> 101, "
          "FRQ2 127 RES2 0 MOD2 0, the rest kept", rc[0] == 0 and got16 == (20, want16), f"{list(got16[1])}")
    check("9: a 10-byte field (LADDER HP): its envelope filter 1's, written once as 20 bytes, TYPE 8, G 89, "
          "KEY.T 100, ENV 0", rc[1] == 0 and got10 == (20, want10), f"{list(got10[1])}")
    check("9: f2_converts counted both", u32("f2_converts") == conv0 + 2)
    # 9b. (2026-12-20, the User: "Reset DEL to 0 on load") a version 2 field (20 bytes) of an ANALOG type: DEL 0, version
    # 3, written once; of another type: its DEL kept. Filter 1 on an ANALOG type without WT_A1F (an older build's sound):
    # its DEL (record 44, slot 70) set 0 once and the mark written; with the mark: kept
    ta, tb, tc, td = (t + 7) & 15, (t + 8) & 15, (t + 9) & 15, (t + 10) & 15
    v2a = bytes([9, 64, 0, 0, 64, 127, 0, 0, 127, 0, 0, 64, 0, 64, 9, 0, 0, 127, 0, 2])      # OTA, DEL 9, version 2
    v2b = bytes([1]) + v2a[1:]                                                                # MULTI-MODE, DEL 9
    conv1, dels0 = u32("f2_converts"), u32("f2_a1f_dels")
    sc, sd = k0 + 52 + 1163 * tc, k0 + 52 + 1163 * td
    f1c, f1d = m.read(sc + 0xDF, 1), m.read(sd + 0xDF, 1)
    for snd_x in (sc, sd):
        m.write(snd_x + 0xDF, bytes([9]))                                                     # filter 1 OTA
        m.write(snd_x + 0x14 + 2 * 70, struct.pack(">H", 20 << 8))                           # DEL 20
    rc9b = (put(ta, v2a), put(tb, v2b), mark1(td))
    r.p.run_ticks(240)
    gota, gotb = get(ta), get(tb)
    delc, deld = (struct.unpack(">H", bytes(m.read(x + 0x14 + 2 * 70, 2)))[0] >> 8 for x in (sc, sd))
    markc = get(tc, WT_A1F)
    rep["v2"] = {"put": rc9b, "a": [gota[0], list(gota[1])], "b": [gotb[0], list(gotb[1])], "del_c": delc,
                 "del_d": deld, "mark_c": [markc[0], list(markc[1])], "dels": u32("f2_a1f_dels") - dels0}
    check("9b: a version 2 ANALOG field (OTA, DEL 9): written once as version 3, DEL 0, the rest kept",
          rc9b[0] == 0 and gota == (20, v2a[:14] + bytes([0]) + v2a[15:19] + bytes([F2_VERSION]))
          and u32("f2_converts") == conv1 + 1, f"{list(gota[1])}")
    check("9b: a version 2 field of another type (MULTI-MODE, DEL 9): not written, its DEL kept",
          rc9b[1] == 0 and gotb == (20, v2b), f"{list(gotb[1])}")
    check("9b: filter 1 OTA without WT_A1F (an older build's sound): DEL 20 -> 0 once, marked (version 1), counted; "
          "with the mark: DEL 20 kept", delc == 0 and markc == (1, bytes([1])) and deld == 20
          and u32("f2_a1f_dels") == dels0 + 1, f"DEL {delc} / {deld}, mark {markc}")
    m.write(sc + 0xDF, bytes(f1c))
    m.write(sd + 0xDF, bytes(f1d))
    # 10. filter 1's pages, pixel for pixel
    snd = k0 + 52 + 1163 * t
    for slot, k in SLOTS.items():
        m.write(snd + 0x14 + 2 * slot, struct.pack(">H", k << 8))
    pix = {}
    for ty, f1 in ((1, 0), (2, 1), (3, 2), (4, 3), (5, 4), (6, 5), (8, 8)):
        m.write(snd + 0xDF, bytes([f1]))
        if f1 >= 7:
            mark1(t)                             # (2026-12-20) this build's ANALOG filter 1: its DEL (10) kept
        rcp = put(t, field(ty))
        r.tap(U.KEYS["TRIG"])
        r.tap(U.KEYS["FLTR"])
        r.p.run_ticks(120)
        one = r.settled()
        r.tap(U.KEYS["FLTR"])
        r.p.run_ticks(120)
        two = r.settled()
        r.tap(U.DOWN)
        r.p.run_ticks(120)
        three = r.settled()
        up3 = s32("f2_up")
        r.tap(U.DOWN)
        r.p.run_ticks(120)
        four = r.settled()
        up4 = s32("f2_up")
        for name, g in ((f"10_t{ty}_stock1", one), (f"10_t{ty}_stock2", two), (f"10_t{ty}_f2_3", three),
                        (f"10_t{ty}_f2_4", four)):
            r.png(g, name)
        below = lambda g: {(x, y) for x, y in r.P.lit(g) if 18 <= x <= 121 and y >= U.TITLE_ROWS}    # noqa: E731
        # (2026-12-20, the User: one ANALOG filter) an ANALOG type's second filter's FRQ2 RES2 places, 3/4's C and D, are
        # empty on FILTER 2's pages; stock's FLTR page keeps its SUS REL there (MOD2's place is DEL on both)
        an = ty >= 7
        d3 = {(x, y) for x, y in below(one) ^ below(three) if not (an and 74 <= x <= 121 and y <= 37)}   # (C, D)
        d4 = {(x, y) for x, y in below(two) ^ below(four) if not (48 <= x <= 101 and y <= 37)}
        # (B, C: stock's FLTR 2/4 shows ROUT and MIX there while FILTER 2 is on; 4/4 has B empty, C DRIV)
        pix[ty] = {"filter1": f1, "put": rcp, "up": [up3, up4], "differ3": len(d3), "differ4": len(d4),
                   "lit": [len(below(one)), len(below(two))], "box3": [min(d3), max(d3)] if d3 else None}
        check(f"10: TYPE {ty} (filter 1's type {f1}): FLTR 3/4 is stock's FLTR 1/4, 4/4 is 2/4 but for B and C"
              + (" (ANALOG: 3/4's C D empty, the second filter's places)" if an else ""),
              rcp == 0 and up3 == 3 and up4 == 4 and len(below(one)) > 150 and not d3 and not d4,
              f"{len(d3)} and {len(d4)} pixels differ, {pix[ty]['box3']}")
        r.tap(U.KEYS["TRIG"])
    rep["pixels"] = pix
    # 11. (2026-11-26, the User) the title bar's icon on FILTER 2's pages is FILTER 2's type's, not filter 1's
    # (csrc/filter2/f2_page.c f2_title_type, csrc/inserts/ins.c): filter 1 MULTI-MODE, FILTER 2 COMB +; the icon is
    # drawn while the page's name is up (slid in): the glass read every 40 ticks after the page opens
    from dnfw.waverider import msel as MS
    m.write(snd + 0xDF, bytes([0]))
    rc11 = put(t, field(6))
    def lit_bar(g, rows) -> bool:                # the title bar's icon at x 119, row 2: unlit on lit
        lit = set(r.P.lit(g))
        return all(((119 + i, 2 + y) in lit) == (ch != "#") for y, row in enumerate(rows) for i, ch in enumerate(row))
    seen = {}
    r.tap(U.KEYS["TRIG"])
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    for page in (3, 4):
        r.tap(U.DOWN)
        f2s, f1s = [], []
        for _ in range(10):
            r.p.run_ticks(40)
            g = r.glass()
            f2s.append(lit_bar(g, MS.FILTER_ICONS[5]))
            f1s.append(lit_bar(g, MS.FILTER_ICONS[0]))
        r.png(g, f"11_icon_{page}")
        seen[page] = {"up": s32("f2_up"), "f2_icon": f2s, "f1_icon": f1s}
        check(f"11: FLTR {page}/4's title icon is FILTER 2's type's (COMB +), never filter 1's (MULTI-MODE)",
              rc11 == 0 and seen[page]["up"] == page and any(f2s) and not any(f1s), str(seen[page]))
    r.tap(U.KEYS["TRIG"])
    rep["icon"] = seen
    # 12. (2026-12-11) FILTER 2 set OFF while FLTR 3/4 is up (as the FLT2 list's OFF does): ours closes, stock's 2/2
    rc12 = put(t, field(1))
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    r.tap(U.KEYS["FLTR"])
    r.p.run_ticks(120)
    r.tap(U.DOWN)
    r.p.run_ticks(120)
    up12 = s32("f2_up")
    rc12b = put(t, DEF)
    s = step("12_off_closes")
    check("12: FILTER 2 set OFF on FLTR 3/4: ours closes, stock's FLTR 2/2 under it",
          rc12 == 0 and rc12b == 0 and up12 == 3 and s["f2_up"] == 0 and s["sub"] == 1,
          f"put {rc12} {rc12b}, up before {up12}, after {s}")
    r.tap(U.KEYS["TRIG"])
    rep["fails"] = fails
    pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    print("FILTER 2 OK" if not fails else f"FILTER 2 FAIL: {len(fails)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
