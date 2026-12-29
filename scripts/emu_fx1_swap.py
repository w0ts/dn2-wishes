"""FX 1/3's swaps on the ColdFire (csrc/fxswap/fxs.c, docs/design/effects/inserts.md "FX 1/3's swaps"): the gate's `fx1swap`
step, on the ColdFire emulator with the build installed over its own UI snapshot, the UI running.

  1. FX 1/3 (stock's track FX page): A pushed and let go at once: the routes popup opens (stock's short push as before),
     no list; closed again with a second push;
  2. A held 0.6 s: the list opens while it is held (BR, the stock row lit), and stays after the release; no routes popup;
     knob A and LEVEL/DATA turned at stock's SETTINGS rate (2026-11-30: +1 and +30 eaten by the knob's rest, +12 two
     rows, LEVEL +6 twice eaten, the third a row) to row 3, DOWN twice to FUZZ (row 5 of INSERT SEL's A-Z rows since
     2026-12-12: stock DIST FILT FLNG FOLD FUZZ ..); YES: picked, the list closed; the sound's field WT_FX1 = (1, 0, 0);
  3. negative control: B held 0.6 s, DOWN twice, NO: nothing picked (the field unchanged);
     C held, DOWN x 12 (TAPE, the last row: 11; 2.0 stage 3 items 3 and 6: the insert genies RECT, FLNG and FILT are
     listed only with their lamp's descriptions, which the step puts in as lamps.c takes them), the knob's push: picked,
     the field (1, 0, 2);
  3b. (2026-12-12) B's list to FILT (row 2) with OVER at 0: YES picks it and stock's own knob path sets OVER to 64 (FILT's
     dry, fxs.c filt_dry); B back to stock and OVER as it was after it;
  4. the labels: records 301 / 302 / 304 (BR, SRR, OVER) read FUZZ, TAPE and stock's OVER; the value text plain;
  5. the frame (fxs_frame): a voice on the track: BR and SRR's cells read into fxs_vcell and set to 0, OVER's untouched;
     negative control: a voice on another track (all stock): every cell untouched;
  6. stock's SAVE and LOAD carry the field; a stored sound without it loads all stock (no field, the masks all set);
     all three back to stock: the field removed (a stock sound byte for byte);
  7. no fault.

Every check prints PASS or FAIL; the last line is PASS or FAIL.
Usage: emu_fx1_swap.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

KIT_PTR, STRIDE = 0x800052A0, 1163
UI_TRACK = 0x42432A6C
FRAMES = 0x4058F8D4
LOAD, SAVE, STORED = 0x400DD34E, 0x400DD80A, 359      # stock's sound LOAD / SAVE (scripts/emu_wishes.py)
SCRATCH = 0x46A30000                                   # our stored sounds (emu_wishes.py's place)
BUF = SCRATCH + 0x1000
FX_KEY = (0, 4)                                        # [FX] (code 5)
YES, NO, DOWN = (1, 1), (1, 3), (1, 5)                 # codes 10, 12, 14
SYN_KEY, FUNC_KEY = (0, 1), (2, 0)                     # codes 2, 17 (code = 8 x channel + bit + 1)
PUSH = [(5, b) for b in range(8)]                      # encoders A..H pushed, codes 41..48
TAG = 0x0016                                           # WT_FX1
MIRROR, VSOUND = 0x800068E4, 0x800052A8
CELLS = (95, 96, 98)                                   # BR, SRR, OVER
RID = {"BR": 301, "SRR": 302, "OVER": 304}
LONG_TICKS = 75                                        # 0.62 s of panel ticks (121 a second)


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
    from dnfw.waverider import pages as WP
    from unicorn import UC_PROT_ALL, UcError

    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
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
    for at, n in ((SMx.MIRROR, 0x500000), (SCRATCH, 0x10000)):
        for pg in range(at & ~0xFFFFF, at + n, 0x100000):
            try:
                m.uc.mem_map(pg, 0x100000, UC_PROT_ALL)
            except UcError:
                pass
    m.flush()
    panel = Panel(m, png_dir=str(pathlib.Path(a.json or "out/fx1_swap").with_suffix("")) + "_png")
    panel.tick_clock(FRAMES)

    results: list[tuple[str, bool]] = []
    report: dict = {}

    def check(name, ok, detail=""):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""), flush=True)

    if "fxs_poll" not in lay:
        print("FAIL: no FX 1/3 swaps in this build (fxs_poll not in its layout)", flush=True)
        return 1
    rec_base = WP.stock_bases()["REC_BASE"]
    kit = m.long(KIT_PTR)

    def snd(t):
        return kit + 52 + STRIDE * t

    def i32(name):
        return struct.unpack(">i", m.read(lay[name], 4))[0]

    def field(t):
        n = guest(m, lay["wish_get"], snd(t), TAG, BUF, 3) & 0xFFFFFFFF
        return tuple(m.read(BUF, 3)) if n == 3 else None

    def cstr(va):
        b = bytes(m.read(va, 16))
        return b[:b.index(0)].decode("latin-1") if 0 in b else b.decode("latin-1")

    def label(rid):
        at = rec_base + 60 * rid
        return cstr(m.long(at + 0x30)), m.long(at + 0x34)

    def poll():
        guest(m, lay["fxs_poll"])

    def turn(knob, delta):
        # (2026-11-28, measured on sandbox) the first detent after that encoder's push gives no item (after stock's own
        # short push too: the routes popup's): the detent goes again, once, when none came
        seq0 = m.long(lay["smp_input_seq"])
        ran = 0
        for _ in range(2):
            panel.m.pc = panel.panelin.encoder(m.m, panel.profile, knob, delta)
            ran += panel.settle(10_000_000)
            for _ in range(4):                  # (until the item has gone through smp_ui_pop)
                if m.long(lay["smp_input_seq"]) != seq0:
                    break
                ran += panel.settle(5_000_000)
            if m.long(lay["smp_input_seq"]) != seq0:
                break
        print(f"    (turn {knob} {delta:+d}: items {m.long(lay['smp_input_seq']) - seq0}, ran {ran}, pc {m.pc:#x})", flush=True)

    def ticks(n):
        panel.run_ticks(n)

    ran0 = panel.settle(5_000_000)
    # (2.0 stage 3 item 6) the insert genies' descriptions in, as csrc/sampler/lamps.c takes them from the "wishes" lamp
    # (tools/dn2lamps.py pack-rect; the gate's lamps step proves lamps.c takes them): RECT, FLNG and FILT listed. The
    # lists with no lamp are the insel step's
    from dnfw.waverider import lampdesc as LDS
    descs = b"".join(LDS.pack(d) for d in LDS.GENIES)
    m.write(lay["smp_lamps_desc"], descs)
    m.write(lay["smp_lamps_ndesc"], struct.pack(">I", len(LDS.GENIES)))
    m.flush()
    u = m.read(UI_TRACK, 1)[0] & 15
    o = (u + 1) & 15
    for t in (u, o):
        guest(m, lay["wish_put"], snd(t), TAG, BUF, 0)        # all stock to begin
    panel.tap(FX_KEY, after=20_000_000)
    ran1 = panel.settle(20_000_000)
    report["fx page"] = panel.screen("fx_page")
    print(f"active track {u}; the other track {o}; ran {ran0}, {ran1} instructions; pc {m.pc:#x}; faults {getattr(m.m, 'faults', [])[:2]}", flush=True)

    # 1. a short push: the routes popup, as before
    opens0 = m.long(lay["fxs_opens"])
    panel.press_for(PUSH[0], 6)
    panel.release_for(PUSH[0], 20)
    r1 = (guest(m, lay["mxp_visible"]), i32("fxs_open"), m.long(lay["fxs_opens"]) - opens0)
    report["routes popup"] = panel.screen("short_push")
    check("1. A pushed briefly: the routes popup, no list", r1 == (1, 0, 0), str(r1))
    panel.press_for(PUSH[0], 6)
    panel.release_for(PUSH[0], 20)
    check("1. pushed again: the routes popup closed", guest(m, lay["mxp_visible"]) == 0)

    # 2. a long push: the list
    panel.press_for(PUSH[0], LONG_TICKS)
    held = (i32("fxs_open"), i32("fxs_at"))
    a_bit = 1 << (41 - 32)                      # A's push (code 41) in rec.c's held keys
    hb_down = m.long(lay["smp_held_hi"]) & a_bit
    report["list held"] = panel.screen("list_held")
    panel.release_for(PUSH[0], 20)
    hb_up = m.long(lay["smp_held_hi"]) & a_bit
    check("2. rec.c's held keys: A's push set while held, clear after its release (2026-11-29, the DN2: inverted)",
          (bool(hb_down), bool(hb_up)) == (True, False), f"{hb_down:#x} {hb_up:#x}")
    after = (i32("fxs_open"), guest(m, lay["mxp_visible"]))
    check("2. A held 0.6 s: the list (BR, the stock row lit) while held", held == (1, 0), str(held))
    check("2. let go: the list stays, no routes popup", after == (1, 0), str(after))
    probe = ("smp_input_seq", "mxp_wobbles", "ldp_turns", "smp_knob_d", "fxs_knobs")
    p0 = [m.long(lay[k]) for k in probe if k in lay]
    # (2026-11-30, the User: stock's SETTINGS rate, csrc/knobs/knob.h) the list opened is a knob left alone: its rest
    # (48) eats the first records, 3 a count, down to 24; then 6 counts a row, each row holding the rest again (+48)
    lits = []
    for knob, d in ((0, 1), (0, 30), (0, 12), (8, 6), (8, 6), (8, 6)):    # A, then LEVEL/DATA (encoder 8)
        turn(knob, d)
        lits.append(i32("fxs_at"))
    check("2. the list's knob at stock's SETTINGS rate: +1 and +30 eaten by the rest, +12 two rows; LEVEL/DATA moves "
          "it too: +6 twice eaten (the rest after a row), the third a row (INSERT SEL's A-Z rows: stock, DIST, FILT, "
          "FLNG)", lits == [0, 0, 2, 2, 2, 3], str(lits))
    panel.tap(DOWN, after=5_000_000)            # (2026-12-12: FOLD, FUZZ two rows on)
    panel.tap(DOWN, after=5_000_000)
    lit = i32("fxs_at")
    report["list grid"] = panel.screen("list_grid")
    print(f"    (the turn: {dict(zip(probe, zip(p0, [m.long(lay[k]) for k in probe if k in lay])))})", flush=True)
    report["list FUZZ"] = panel.screen("list_fuzz")
    panel.tap(YES, after=10_000_000)
    poll()
    r2 = (lit, i32("fxs_open"), field(u))
    if "fxs_knobs" in lay:
        print(f"    (fxs_pop: {m.long(lay['fxs_knobs'])} knob items while open, last {m.long(lay['fxs_kseen']):#x})", flush=True)
    check("2. A turned to row 3, DOWN twice to FUZZ (row 5); YES: picked, closed, the field (1, 0, 0)",
          r2 == (5, 0, (1, 0, 0)), str(r2))

    # 3. NO picks nothing; the push picks. (2026-11-29, the DN2: after a pick with YES, YES stayed "held" and the next
    # long push never opened the list) no key left held after the pick, and B's long push opens the list
    held = (m.long(lay["smp_held_lo"]), m.long(lay["smp_held_hi"]))
    check("3. after the YES pick: no key left held (rec.c's tracker)", held == (0, 0), f"{held[0]:#x} {held[1]:#x}")
    panel.press_for(PUSH[1], LONG_TICKS)
    opened_b = i32("fxs_open")
    panel.release_for(PUSH[1], 10)
    check("3. then B held 0.6 s: its list opens", opened_b == 2, str(opened_b))
    panel.tap(DOWN, after=5_000_000)
    panel.tap(DOWN, after=5_000_000)
    panel.tap(NO, after=10_000_000)
    poll()
    r3a = (i32("fxs_open"), field(u))
    check("3. B's list, DOWN twice, NO: closed, nothing picked", r3a == (0, (1, 0, 0)), str(r3a))
    panel.press_for(PUSH[2], LONG_TICKS)
    panel.release_for(PUSH[2], 10)
    for _ in range(12):                         # (12 rows, TAPE the last: 11; one more stays there)
        panel.tap(DOWN, after=5_000_000)
    lit = i32("fxs_at")
    panel.tap(PUSH[2], after=10_000_000)
    poll()
    r3b = (lit, i32("fxs_open"), field(u))
    check("3. C's list, DOWN x 12 (TAPE, the last row, 11: the genies' descriptions in), its push: picked, the field "
          "(1, 0, 2)", r3b == (11, 0, (1, 0, 2)), str(r3b))

    # 3b. (2026-12-12, fx-ports) FILT picked: stock's OVER knob under it set to 64 (FILT's dry) by stock's own knob path
    if "fxs_filt_sets" in lay:
        over_at = snd(u) + 0x14 + 2 * 98                 # the sound's word of record 304 (OVER), value << 8
        over0 = bytes(m.read(over_at, 2))
        m.write(over_at, struct.pack(">H", 0))
        m.flush()
        sets0 = m.long(lay["fxs_filt_sets"])
        panel.press_for(PUSH[1], LONG_TICKS)
        panel.release_for(PUSH[1], 10)
        panel.tap(DOWN, after=5_000_000)
        panel.tap(DOWN, after=5_000_000)
        lit = i32("fxs_at")
        panel.tap(YES, after=10_000_000)
        poll()
        r3c = (lit, i32("fxs_open"), field(u), struct.unpack(">H", m.read(over_at, 2))[0] >> 8,
               m.long(lay["fxs_filt_sets"]) - sets0)
        report["fx page FILT"] = panel.screen("fx_page_filt")
        check("3b. B's list, DOWN twice (FILT), YES: picked, the field (1, 16, 2), OVER 0 -> 64 by stock's knob path",
              r3c == (2, 0, (1, 16, 2), 64, 1), str(r3c))
        guest(m, lay["fxs_set"], snd(u), 1, 0)
        m.write(over_at, over0)
        m.flush()
        poll()
        check("3b. B back to stock: the field (1, 0, 2)", field(u) == (1, 0, 2), str(field(u)))

        # 3c. (2026-12-12) the evidence for the three new drawings on the page: A RECT, B FLNG, C FILT at the amounts 0,
        # 64 and 127 (screens fx_page_new_*), then the track as it was
        keep_f = field(u)
        words = [snd(u) + 0x14 + 2 * c for c in (95, 98, 96)]          # records 301, 304, 302 (fxs.c fxs_cell)
        keep_w = [bytes(m.read(w, 2)) for w in words]
        for k, y in enumerate((14, 15, 16)):                           # RECT, FLNG, FILT (dnfw.inserts.design)
            guest(m, lay["fxs_set"], snd(u), k, y)
        draws0 = m.long(lay["fxs_draws"]) if "fxs_draws" in lay else 0
        for amt in (0, 64, 127):
            for w in words:
                m.write(w, struct.pack(">H", amt << 8))
            if "smp_overlay_dirty" in lay:
                m.write(lay["smp_overlay_dirty"], struct.pack(">i", 1))
            m.flush()
            poll()
            panel.settle(20_000_000)
            report[f"fx page RECT FLNG FILT at {amt}"] = panel.screen(f"fx_page_new_{amt}")
        drew = (m.long(lay["fxs_draws"]) - draws0) if "fxs_draws" in lay else 1
        for k, y in enumerate(keep_f):
            guest(m, lay["fxs_set"], snd(u), k, y)
        for w, b in zip(words, keep_w):
            m.write(w, b)
        m.flush()
        poll()
        check("3c. A RECT, B FLNG, C FILT drawn at 0, 64, 127; then the track as it was", drew > 0 and field(u) == keep_f,
              f"draws {drew}, field {field(u)}")

    # 4. the labels
    poll()
    panel.settle(20_000_000)
    report["fx page swapped"] = panel.screen("fx_page_swapped")
    lb = {k: label(r) for k, r in RID.items()}
    report["labels"] = {k: (v[0], hex(v[1])) for k, v in lb.items()}
    if "fxs_draws" in lay:                      # (2026-11-29, fx-cost) the swapped knobs' icons drawn over stock's
        check("4. the swapped knobs' icons drawn (fxs_draw)", m.long(lay["fxs_draws"]) > 0, str(m.long(lay["fxs_draws"])))
    check("4. labels: BR -> FUZZ, SRR -> TAPE (plain values), OVER stock's",
          lb["BR"] == ("FUZZ", 0x400E3030) and lb["SRR"] == ("TAPE", 0x400E3030) and lb["OVER"][0] == "OVER", str(lb))

    # 4b. (2026-11-29, the User) the list up, [FX]: the list closes, nothing picked, the page stays FX 1 (no INSERT page)
    if "fxs_fxcloses" in lay:
        up0, f0 = i32("ins_up"), field(u)
        panel.press_for(PUSH[0], LONG_TICKS)
        panel.release_for(PUSH[0], 10)
        opened = i32("fxs_open")
        panel.tap(FX_KEY, after=20_000_000)
        poll()
        r4b = (opened, i32("fxs_open"), field(u), i32("ins_up"), m.long(lay["fxs_fxcloses"]))
        check("4b. A's list up, [FX]: closed, nothing picked, still FX 1 (no INSERT page)",
              r4b == (1, 0, f0, up0, 1), str(r4b))

    # 4c. (2026-11-29, the User: "sometimes the long press does not bring up the fx selector") a held push still opens
    # the list when the pushed knob moves a count by itself
    if "fxs_cancels" in lay:
        pends0 = m.long(lay["fxs_pends"])
        panel.press_for(PUSH[1], 10)
        turn(1, 1)                              # the pushed knob: one count
        panel.run_ticks(LONG_TICKS)             # (still held: no new press)
        jit = (i32("fxs_open"), m.long(lay["fxs_pends"]) - pends0)
        panel.release_for(PUSH[1], 10)
        panel.tap(NO, after=10_000_000)
        poll()
        check("4c. B held (one push) and moved 1 count meanwhile: the list opens", jit == (2, 1), str(jit))
        # (a push held and turned: in the emulator the turn never reaches fxs_pop, fxs_pknobs stays 0, cause not
        # found; the DN2's counters fxs_pknobs / fxs_cancels tell what the unit does)

    # 5. the frame
    vals = {95: 0x4000, 96: 0x2000, 98: 0x6000}

    def put_cells(b):
        for s, v in vals.items():
            m.write(MIRROR + 34 + 202 * b + 2 * s, struct.pack(">H", v))

    def cells(b):
        return tuple(struct.unpack(">H", m.read(MIRROR + 34 + 202 * b + 2 * s, 2))[0] for s in CELLS)
    old = [bytes(m.read(VSOUND + 4 * b, 4)) for b in (2, 3)]
    m.write(VSOUND + 8, struct.pack(">I", snd(u)))
    m.write(VSOUND + 12, struct.pack(">I", snd(o)))
    put_cells(2)
    put_cells(3)
    m.flush()
    guest(m, lay["fxs_frame"])
    v2 = tuple(struct.unpack(">3H", m.read(lay["fxs_vcell"] + 8 * 2, 6)))
    c2, c3 = cells(2), cells(3)
    for b, raw in zip((2, 3), old):
        m.write(VSOUND + 4 * b, raw)
    m.flush()
    check("5. a voice on the track: BR and SRR read, then 0; OVER untouched",
          c2 == (0, 0, 0x6000) and v2 == (0x4000, 0x6000, 0x2000), f"cells {c2} kept {v2}")
    check("5. a voice on an all-stock track: every cell untouched", c3 == (0x4000, 0x2000, 0x6000), str(c3))

    # 6. SAVE / LOAD
    st_on, st_old = SCRATCH, SCRATCH + 0x200
    m.write(st_on, bytes(STORED))
    m.write(st_old, bytes(STORED))
    m.flush()
    guest(m, SAVE, st_old, snd(o), 0)                       # a stored sound without the field
    guest(m, SAVE, st_on, snd(u), 0)
    guest(m, LOAD, snd(o), st_on)
    panel.settle(10_000_000)
    poll()
    r6a = field(o)
    guest(m, LOAD, snd(o), st_old)
    panel.settle(10_000_000)
    poll()
    masks = struct.unpack(">3H", m.read(lay["fxs_and"] + 8 * o, 6))
    r6b = (field(o), masks)
    check("6. a sound saved with FUZZ / TAPE, loaded into another track: its field", r6a == (1, 0, 2), str(r6a))
    check("6. a stored sound without the field: all stock (no field, masks all set)",
          r6b == (None, (0xFFFF, 0xFFFF, 0xFFFF)), str(r6b))
    for k in range(3):
        guest(m, lay["fxs_set"], snd(u), k, 0)
    poll()
    lb2 = label(RID["BR"])
    check("6. all three back to stock: the field removed, BR's label stock's", field(u) is None and lb2[0] == "BR",
          f"{field(u)} {lb2}")

    # 6b. (2026-11-29, the DN2: SYN "held" after FUNC + SYN) MACHINE SEL takes SYN's release itself; the next key's press
    # lets the tracker's stale SYN go (rec.c held_settle, stock's KEY_HELD)
    panel.press_for(FUNC_KEY, 2)
    panel.press_for(SYN_KEY, 10)
    panel.release_for(SYN_KEY, 10)
    panel.release_for(FUNC_KEY, 20)
    syn_after = m.long(lay["smp_held_lo"]) & 4
    panel.tap(NO, after=10_000_000)
    syn_settled = m.long(lay["smp_held_lo"]) & 4
    check("6b. FUNC + SYN let go, then NO pressed: SYN not held any more", not syn_settled,
          f"after FUNC + SYN {syn_after:#x}, after NO {syn_settled:#x}")
    panel.tap(FX_KEY, after=20_000_000)          # (back to the FX page)

    faults = getattr(m.m, "faults", [])
    check("7. no fault", not faults, str(faults[:3]))
    failed = [n for n, ok in results if not ok]
    report["results"] = results
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str))
    print(f"{len(results) - len(failed)}/{len(results)} passed", flush=True)
    print(("FAIL: " + "; ".join(failed[:6])) if failed else
          "PASS: FX 1/3's swaps: the long push's list, the picks, the labels, stock held at 0 in the frame, SAVE / LOAD",
          flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
