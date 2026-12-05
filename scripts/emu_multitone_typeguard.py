"""Multitone stage 1's type guard (csrc/multitone/s1type.c, s1type.S: the User's B2, 2026-12-01) on stock 1.12's
own sound loader and saver, in the ColdFire emulator. Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1 DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_multitone_typeguard.py STAGE1.syx --case member|stop|project [--sounds JSON] [--json OUT]
        [--stock STOCK.syx --png-dir DIR]   (project)

JSON (default test/data/typeguard/sounds.json) holds ANALOG 2 (51), PLAITS (55) and TB-303 (54) sounds as a Wishes
build saves them (359 B each, hex). The machine is emu_multitone_member.py's: the stock 1.12 UI snapshot
(ui1200M) with the build's kernel chunk and debug chunk copied to their load addresses (the loader's job), the +Drive
played by Python at stock's block driver (empty: mt112_boot finds no stamp and lets stock go on), mt1_mem.member as
mt1_late leaves it. Stock's loader 0x400dd34e(live, stored) and saver 0x400dd80a(stored, live) are entered directly on
track 2's live sound of the playing kit (sw.py's), the UI loop's poll is mt1_dbg_poll(screen) as mt1_poll calls it.
Unicorn does not see a write through the DDR's alias as self-modifying code: the translated blocks are dropped after
mt1_member_late (the unit invalidates its instruction cache there itself, s1t_boot's CACR write).

  member  mt1_member_late: the two sites jump to the stubs; each Wishes sound: stock's LOAD gives FM TONE (type 0),
          stock's SAVE gives back the stored bytes stock's own round trip writes, but with the original type (byte
          244); a stock sound loaded and saved: byte for byte stock's own; a Wishes sound whose live copy is replaced
          by another sound (a paste): saved as stock saves it (type 0, counted as a mismatch); no hold (no slot
          write-protected, the power-off bank as picked) and, once the loads are quiet, no window (2026-12-04: B1 and
          its question removed; no ConfirmWindow built)
  project (2026-12-04, the User: "we had a perfectly okay notice before") a Wishes project opened through stock's own
          LOAD, the UI loop running (project_case below): a slot Wishes v1.0 stamped gets the slot check's window
          (slotchk112.c) alone, whole and on top (PNG), NO loads nothing; YES loads it, no second window, that slot
          alone read-only (SAVE refused, SAVE AS written, B2 keeping the machines); a slot with no stamp: no window,
          SAVE written with the machines kept (B2)
  stop    a STOP boot (member 0): mt1_member_late and the poll patch nothing (the six bytes at each site stock's), a
          Wishes sound loads and saves as on stock 1.12 (type 0), no window
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

LOAD, SAVE = 0x400DD34E, 0x400DD80A
LOAD_SITE, SAVE_SITE = 0x400DD3E6, 0x400DD8B2
LOAD_STOCK, SAVE_STOCK = bytes.fromhex("712a001c7406"), bytes.fromhex("156b00de00f4")
KIT_PTR, STRIDE, TRACK = 0x800052A0, 1163, 1
TYPE_LIVE, TYPE_STORED = 0xDE, 244
LANE = {b for k in range(4, 29, 4) for b in (28 + 2 * k, 29 + 2 * k)}       # Wishes' link: stock's save zeroes it
BLK_READ, BLK_WRITE = 0x4012C87A, 0x4012CA60
BLK_READY, BLK_SECTORS = 0x4461C68C, 0x4461C6B0
NEXT_BANK, FRAMES, MAIN_VIEW = 0x40296048, 0x4058F8D4, 0x44648980
BUF, RESULT = 0x47A00000, 0x47A10000
TYPES = (51, 55, 54)

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def chunks_of(build: pathlib.Path):
    """-> the build's kernel chunk and debug chunk (CodeChunks)"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    from dnfw.mods import multitone as M, platform

    sec3 = load(read_image(build)).container.find(3).unpack()
    _, chunks = platform.split(sec3)
    codes = {c.load: c for c in (platform.area.CodeChunk.unpack(d) for k, d in chunks if k == platform.area.CODE)}
    return codes[M.SPEC["load"]], codes[M.SPEC["dbg"]["load"]]


QUESTION_CLASS = 0x4020671C                       # stock's ConfirmWindow
QUESTION_CTOR = 0x40112D0E                        # ConfirmWindow::ConfirmWindow (every question built)
PAGE_CLASS = 0x401E2CA4                           # the main page's own view (second on its list at rest)
RELAYOUT = 0x4011D91A                             # stock's screen relayout (which views draw), as its push ends
SAVER_CLASS = 0x40205C94                          # TimeoutView, the screen saver's black view
STOCK = "/scratch/os112/dl/Digitone_II_OS1.12.syx"
BOX_W, BOX_H = 64, 16                             # the window's box at least (stock's ConfirmWindow: ~82 x 26)


def margin_of(xa: int, y0: int, xb: int, y1: int) -> list[tuple[int, int]]:
    """-> the one-pixel ring just inside the rectangle (xa, y0)..(xb, y1)"""
    return ([(x, y0 + 1) for x in range(xa + 1, xb)] + [(x, y1 - 1) for x in range(xa + 1, xb)]
            + [(xa + 1, y) for y in range(y0 + 1, y1)] + [(xb - 1, y) for y in range(y0 + 1, y1)])


def box_of(frame: bytes):
    """-> (x0, y0, x1, y1, inside) of the largest lit rectangle frame at least BOX_W x BOX_H on the glass whose
    one-pixel inner margin is dark (the window's box: its border drawn, its inside cleared), INSIDE the lit pixels
    within it (its two lines); None when there is none (2026-12-04: the DN2's broken picture has none)"""
    from emu import panel as P
    px = P.lit(frame)
    best = None
    for y0 in range(64):
        for y1 in range(y0 + BOX_H - 1, 64):
            x = 0
            while x < 128:
                if (x, y0) not in px or (x, y1) not in px:
                    x += 1
                    continue
                x1 = x
                while x1 + 1 < 128 and (x1 + 1, y0) in px and (x1 + 1, y1) in px:
                    x1 += 1
                for xa in range(x, x1 - BOX_W + 2):          # the widest pair of lit verticals on this run
                    if not all((xa, y) in px for y in range(y0, y1 + 1)):
                        continue
                    xb = next((xb for xb in range(x1, xa + BOX_W - 2, -1)
                               if all((xb, y) in px for y in range(y0, y1 + 1))
                               and not any(q in px for q in margin_of(xa, y0, xb, y1))), None)
                    if xb is None:
                        continue
                    area = (xb - xa) * (y1 - y0)
                    if best is None or area > best[0]:
                        inside = frozenset((xx, y) for (xx, y) in px if xa < xx < xb and y0 < y < y1)
                        best = (area, (xa, y0, xb, y1, inside))
                    break
                x = x1 + 1
    return best[1] if best else None


PM_LOAD, LOAD_BODY, LOAD_EPILOGUE = 0x4009DD8C, 0x4009DD94, 0x4009E05C    # stock's interactive project load
WP, MMCFS = 0x4012D888, 0x4018E0A8                # MmcFs::isWriteProtected(fs, slot); the MmcFs
CURRENT_PROJECT, SAVE_PROJECT = 0x4018AC5A, 0x400402D8   # the live project; stock's SAVE (project, slot, cb)
STAMP0 = 0x4D8002                                 # MT_STAMP_SLOT(0)
FN = 0x47A20000                                   # an empty std::function (16 zero bytes), as the menu passes
STAMPED, UNSTAMPED, OTHER_SLOT = 6, 7, 9
WISHES_LINE = "MADE WITH WISHES 1.0"


def slot_sector(n: int) -> int:
    return (n + 11) * 0x8000


def slot_head(name: bytes) -> bytes:
    return (struct.pack(">II", 0xBEEFBACE, 90000) + name.ljust(16, b"\0")).ljust(512, b"\x22")


def wishes_stamp(tie: int) -> bytes:
    """a slot stamp (MTWS) as Wishes v1.0.0 writes it after its SAVE: MADE = LAST = Wishes 1.0, USES its three
    machine types (ANALOG 2, TB-303, PLAITS) and FM TONE"""
    from dnfw.multitone import mtfw
    me = mtfw.descriptor("1.0.0").identity.pack()
    types = bytearray(16)
    for t in (0,) + TYPES:
        types[t >> 3] |= 0x80 >> (t & 7)
    k = b"".join(struct.pack(">HH", n, len(v)) + v for n, v in sorted({1: bytes(8), 2: me, 3: me, 4: bytes(types)}.items()))
    body = struct.pack(">IHHI", 0x4D545753, 1, len(k), tie) + k
    return (body + struct.pack(">I", zlib.crc32(body))).ljust(512, b"\0")


def project_case(a, orig) -> dict:
    """a Wishes project opened by stage 1 through stock's own LOAD (2026-12-04, the User: "we had a perfectly okay
    notice before"; the type guard's own window removed). The stage-1 build on the stock 1.12 UI snapshot
    (emu_wsguard.py's ui_machine: the build's MAIN OS edits, its chunks, a member boot, the +Drive played by Python),
    the UI loop running; mt1_member_late patches the two sites. Slot 6 holds a project Wishes v1.0 stamped (its MTWS
    tied to its header), slot 7 one with no stamp. Stock's interactive load 0x4009dd8c is entered as the PROJECT menu's
    LOAD enters it; its body past the slot check's hook is its own epilogue for this run (emu_slotchk.py's way), and the
    project's sounds are then loaded through stock's sound loader on every track of the playing kit, as the load does.
      1. slot 6: the slot check's window alone, whole and the top view (its box and two lines on the glass, PNG):
         "MADE WITH WISHES 1.0" / "OPEN READ-ONLY? Y/N"; NO: nothing loads, nothing read-only;
      2. asked again, YES: the load runs, the sounds load, the loads go quiet and the page with them: no second window
         (no ConfirmWindow built), slot 6 alone read-only, the power-off bank as the application task picked it;
         stock's SAVE over slot 6 refused (nothing of it written); SAVE AS to slot 9 written, every untouched sound
         stored with its own machine (B2);
      3. slot 7 (no stamp): the load begins at once, no window at all; stock's SAVE to slot 7 written, every untouched
         sound stored with its own machine (B2)."""
    import types as _t
    import emu_wsguard as W
    from dnfw.mods import multitone as M
    from emulib.panel import NO, YES
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    stock3 = W.load(W.read_image(a.stock)).container.find(3).unpack()
    sec3 = W.load(W.read_image(a.build)).container.find(3).unpack()
    sym, dsym = M.SPEC["symbols"], M.SPEC["dbg"]["symbols"]
    b = _t.SimpleNamespace(stock3=stock3, sec3=sec3, sym=sym, member="mt1_mem")
    m, panel, disk, io = W.ui_machine(b, a.png_dir)
    for n, name in ((STAMPED, b"WISHES"), (UNSTAMPED, b"OLDWISHES")):
        disk[slot_sector(n)] = slot_head(name)
    disk[STAMP0 + STAMPED] = wishes_stamp(zlib.crc32(slot_head(b"WISHES")))

    def last() -> bytes:
        return bytes(panel.capture.frames[-1]) if panel.capture.frames else b""

    def i32(name: str) -> int:
        return m.long(sym[name])

    def tg(name: str) -> int:
        return m.long(dsym["s1t_" + name])

    began: list[int] = []

    def at_body(uc_, address, size, user):
        began.append(struct.unpack(">I", bytes(uc_.mem_read(uc_.reg_read(K.UC_M68K_REG_A6) + 8, 4)))[0])

    def load_slot(slot: int) -> bool:
        n = len(began)
        W.guest(m, PM_LOAD, slot, FN, 0, 1)
        return len(began) > n

    def load_sounds() -> None:                       # every track of the playing kit, as a project's load does
        for t in range(16):
            m.write(BUF, orig[TYPES[t % 3]])
            m.flush()
            W.guest(m, LOAD, m.long(KIT_PTR) + 52 + STRIDE * t, BUF)

    def quiet() -> None:                             # the loads quiet (v1.0's B1 asked here), the page with them
        m.write(FRAMES, struct.pack(">I", m.long(FRAMES) + 3000))
        m.flush()
        for _ in range(8):
            panel.settle(15_000_000)

    def save(slot: int) -> tuple[int, bytes, list]:
        w0 = len(io["writes"])
        m.write(FN, bytes(16))
        m.flush()
        ok = W.guest(m, SAVE_PROJECT, W.guest(m, CURRENT_PROJECT), slot, FN) & 0xFF
        first = slot_sector(slot)
        mine = [w for w in io["writes"][w0:] if first <= w[0] < first + 0x8000]
        data = b"".join(disk.get(first + k, bytes(512)) for k in range(0x8000)) if mine else b""
        return ok, data, mine

    def machines(data: bytes) -> dict:
        """each Wishes sound's stored type in DATA, found by its values (stored bytes 94..241, unique to it)"""
        out = {}
        for t in TYPES:
            at = data.find(orig[t][94:242])
            out[t] = data[at - 94 + 244] if at >= 0 else None
        return out

    res: dict = {}
    panel.settle(20_000_000)
    rest = W.views(m)
    W.guest(m, sym["mt1_member_late"])
    m.flush()
    check("project: the type guard's sites patched (s1t_state 1)", tg("state") == 1, f"state {tg('state')}")
    m.write(LOAD_BODY, bytes.fromhex("4ef9") + struct.pack(">I", LOAD_EPILOGUE))
    m.write(FN, bytes(16))
    m.flush()
    m.uc.hook_add(UC_HOOK_CODE, at_body, begin=LOAD_BODY, end=LOAD_BODY)
    built: list[int] = []
    m.uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: built.append(ad), begin=W.QUESTION_CTOR, end=W.QUESTION_CTOR)
    bank0 = m.long(NEXT_BANK)

    # 1. slot 6, Wishes' stamp: the slot check's window, alone and on top; NO
    ok = load_slot(STAMPED)
    for _ in range(4):
        panel.settle(10_000_000)
    v1, up = W.views(m), last()
    shot_q = panel.screen("project-question")
    bx = box_of(up)
    texts = io["texts"][-1:] if io["texts"] else []
    check("project: slot 6 (stamped by Wishes 1.0): the load does not begin; the slot check's window, alone and the "
          "top view, whole on the glass (its box, its two lines inside)",
          not ok and i32("mt_sc_state") == 1 and texts == [(WISHES_LINE, "OPEN READ-ONLY? Y/N")] and len(built) == 1
          and v1[-1:] == [QUESTION_CLASS] and v1.count(QUESTION_CLASS) == 1 and v1[:-1] == rest and bx is not None,
          f"began {ok}, texts {texts}, windows built {len(built)}, views {[hex(v) for v in v1]}, box "
          f"{bx[:4] if bx else None}, png {shot_q}")
    panel.tap(NO, after=8_000_000)
    panel.settle(10_000_000)
    check("project: NO: nothing loads, slot 6 not read-only, the window gone",
          not began and i32("mt_sc_state") == 0 and m.read(sym["mt_ro_bits"], 16) == bytes(16)
          and QUESTION_CLASS not in W.views(m), f"began {began}, ro {m.read(sym['mt_ro_bits'], 16).hex()}")

    # 2. asked again, YES: loaded, no second window, slot 6 alone read-only
    load_slot(STAMPED)
    for _ in range(4):
        panel.settle(10_000_000)
    panel.tap(YES, after=8_000_000)
    panel.settle(10_000_000)
    loaded = began[-1:] == [STAMPED]
    mapped0 = tg("mapped")
    load_sounds()
    quiet()
    v2 = W.views(m)
    shot_y = panel.screen("project-yes-loaded")
    ro = m.read(sym["mt_ro_bits"], 16)
    check("project: YES: the load runs (slot 6), its Wishes sounds load (stock maps them, B2 stashes them); the loads "
          "and the page quiet: no second window (no ConfirmWindow built), slot 6 alone read-only, the power-off bank "
          "as picked",
          loaded and tg("mapped") == mapped0 + 16 and len(built) == 2 and QUESTION_CLASS not in v2
          and ro == struct.pack(">I", 1 << STAMPED) + bytes(12) and m.long(NEXT_BANK) == bank0,
          f"began {began}, mapped {tg('mapped') - mapped0}, windows built {len(built)} (2: the two slot questions), "
          f"views {[hex(v) for v in v2]}, ro {ro.hex()}, bank {m.long(NEXT_BANK):#x} (was {bank0:#x}), png {shot_y}")
    fs = W.guest(m, MMCFS)
    wp = {n: W.guest(m, WP, fs, n) & 0xFF for n in (STAMPED, UNSTAMPED, OTHER_SLOT)}
    ok6, _, w6 = save(STAMPED)
    shot_ro = panel.screen("project-save-refused")
    check("project: stock's SAVE over slot 6 (read-only): refused, not one sector of it written; isWriteProtected 1 "
          "for slot 6 only",
          ok6 == 0 and not w6 and wp == {STAMPED: 1, UNSTAMPED: 0, OTHER_SLOT: 0},
          f"save {ok6}, {len(w6)} writes, isWriteProtected {wp}, png {shot_ro}")
    r0, mis0 = tg("restored"), tg("mismatch")
    ok9, data9, w9 = save(OTHER_SLOT)
    got9 = machines(data9)
    check("project: SAVE AS to slot 9: written, each untouched Wishes sound stored with its own machine (B2)",
          ok9 == 1 and bool(w9) and got9 == {t: t for t in TYPES} and tg("restored") - r0 >= 16
          and tg("mismatch") == mis0,
          f"save {ok9}, {len(w9)} writes, stored types {got9}, restored {tg('restored') - r0}, "
          f"mismatch {tg('mismatch') - mis0}")

    # 3. slot 7, no stamp: no window at all; SAVE keeps the machines (B2)
    asks0, n_built = i32("mt_sc_asks"), len(built)
    ok = load_slot(UNSTAMPED)
    load_sounds()
    quiet()
    v3 = W.views(m)
    shot_u = panel.screen("project-unstamped")
    check("project: slot 7 (no stamp): the load begins at once; its Wishes sounds load; the loads and the page quiet: "
          "no window at all, nothing more read-only",
          ok and began[-1] == UNSTAMPED and i32("mt_sc_asks") == asks0 and len(built) == n_built
          and QUESTION_CLASS not in v3 and m.read(sym["mt_ro_bits"], 16) == ro and m.long(NEXT_BANK) == bank0,
          f"began {began}, asks {i32('mt_sc_asks') - asks0}, windows built {len(built) - n_built}, views "
          f"{[hex(v) for v in v3]}, png {shot_u}")
    r0, mis0 = tg("restored"), tg("mismatch")
    ok7, data7, w7 = save(UNSTAMPED)
    got7 = machines(data7)
    check("project: stock's SAVE to slot 7: written, each untouched Wishes sound stored with its own machine (B2)",
          ok7 == 1 and bool(w7) and got7 == {t: t for t in TYPES} and tg("restored") - r0 >= 16
          and tg("mismatch") == mis0,
          f"save {ok7}, {len(w7)} writes, stored types {got7}, restored {tg('restored') - r0}, "
          f"mismatch {tg('mismatch') - mis0}")
    res.update(rest=[hex(v) for v in rest], texts=io["texts"], shots=[shot_q, shot_y, shot_ro, shot_u],
               faults=io["faults"])
    check("project: no fault", not io["faults"], str(io["faults"]))
    return res


def main() -> int:
    from emu_erase import guest_call
    from dnfw.mods import multitone as M
    from emulib.machine import SNAP, Machine
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--sounds", type=pathlib.Path, default=HERE.parent / "test/data/typeguard/sounds.json")
    ap.add_argument("--case", choices=("member", "stop", "project"), required=True)
    ap.add_argument("--snapshot", default=SNAP)
    ap.add_argument("--stock", type=pathlib.Path, default=pathlib.Path(STOCK), help="project: stock 1.12's .syx")
    ap.add_argument("--png-dir", type=pathlib.Path, default=pathlib.Path("out/typeguard"), help="project: the PNGs")
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()

    kern, dbg = chunks_of(a.build)
    sym, dsym = M.SPEC["symbols"], M.SPEC["dbg"]["symbols"]
    if kern.image[8:64] != bytes.fromhex(M.SPEC["code"])[8:64] or dbg.image != bytes.fromhex(M.SPEC["dbg"]["code"]):
        raise SystemExit("the build's chunks are not multitone_code.json's: rebuild it from this tree")
    orig = {t: bytes.fromhex(json.loads(a.sounds.read_text())["sounds"][str(t)]) for t in TYPES}
    if a.case == "project":
        res = project_case(a, orig)
        res["failures"] = failures
        if a.json:
            a.json.write_text(json.dumps(res, indent=1))
        print("TYPEGUARD", "PASS" if not failures else f"FAIL {failures}")
        return 0 if not failures else 1
    machine = Machine(a.snapshot)
    uc = machine.uc
    if machine.read(LOAD_SITE, 6) != LOAD_STOCK or machine.read(SAVE_SITE, 6) != SAVE_STOCK:
        raise SystemExit("the snapshot's loader or saver sites are not stock 1.12's bytes")
    machine.write(kern.load, kern.image)
    machine.write(dbg.load, dbg.image)

    def blk(uc_, address, size, user):            # an empty +Drive: every read is zeros, every write dropped
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        _s, nbytes, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        if address == BLK_READ:
            uc.mem_write(buf, bytes(nbytes))
        uc.mem_write(RESULT, bytes(4))
    for va in (BLK_READ, BLK_WRITE):
        machine.write(va, bytes.fromhex("2039") + struct.pack(">I", RESULT) + bytes.fromhex("4e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    machine.write(BLK_READY, struct.pack(">I", 1))
    machine.write(BLK_SECTORS, struct.pack(">I", 0x02E00000))
    machine.flush()

    def call(fn, *args):
        return guest_call(machine, fn, *args)

    def long(va):
        return struct.unpack(">I", machine.read(va, 4))[0]

    def tg() -> dict:
        names = ["s1t_state", "s1t_mapped", "s1t_restored", "s1t_mismatch"]
        return {n[4:]: long(dsym[n]) for n in names}

    built: list[int] = []                                           # ConfirmWindows built (any question at all)
    uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: built.append(ad), begin=QUESTION_CTOR, end=QUESTION_CTOR)

    snd = long(KIT_PTR) + 52 + STRIDE * TRACK

    def save() -> bytes:
        machine.write(BUF, bytes(359))
        machine.flush()
        call(SAVE, BUF, snd)
        return machine.read(BUF, 359)

    def load(b: bytes) -> int:
        machine.write(BUF, b)
        machine.flush()
        call(LOAD, snd, BUF)
        return machine.read(snd + TYPE_LIVE, 1)[0]

    res: dict = {"case": a.case, "snd": hex(snd)}
    ro = sym["mt_ro_bits"]
    machine.write(sym["mt1_mem"], struct.pack(">I", 1 if a.case == "member" else 0))
    machine.write(NEXT_BANK, struct.pack(">i", 0))                 # the application task picked bank A (as at the UI)
    machine.flush()
    plain = save()                                                  # the playing sound, stock's own save, before
    call(sym["mt1_member_late"])                                    # as mt1_hook calls it after mt1_late
    machine.flush()                                                 # (the unit: s1t_boot's CACR write)
    screen = long(long(MAIN_VIEW) + 44)
    call(sym["mt1_dbg_poll"], screen)
    sites = (machine.read(LOAD_SITE, 6), machine.read(SAVE_SITE, 6))
    res["sites"] = [s.hex() for s in sites]
    res["after_boot"] = tg()

    if a.case == "stop":
        check("STOP: nothing patched (s1t_state 0)", tg()["state"] == 0, json.dumps(tg()))
        check("STOP: both sites stock 1.12's six bytes", sites == (LOAD_STOCK, SAVE_STOCK), str(res["sites"]))
        for t in TYPES:
            live = load(orig[t])
            got = save()
            check(f"STOP: type {t} loads as FM TONE and saves as stock 1.12 saves it (type 0, the link zeroed)",
                  live == 0 and got[TYPE_STORED] == 0 and [i for i in range(359) if got[i] != orig[t][i]]
                  == sorted({TYPE_STORED} | {i for i in LANE if orig[t][i]}), f"live {live}, stored {got[TYPE_STORED]}")
        machine.write(FRAMES, struct.pack(">I", long(FRAMES) + 3000))
        call(sym["mt1_dbg_poll"], screen)
        st = tg()
        check("STOP: no load counted, no window", st["mapped"] == 0 and not built, json.dumps(st))
        check("STOP: no slot write-protected, the power-off bank as picked",
              machine.read(ro, 16) == bytes(16) and long(NEXT_BANK) == 0)
    else:
        check("member: patched (s1t_state 1)", tg()["state"] == 1, json.dumps(tg()))
        want = (bytes.fromhex("4ef9") + struct.pack(">I", dsym["s1t_load_stub"]),
                bytes.fromhex("4ef9") + struct.pack(">I", dsym["s1t_save_stub"]))
        check("member: the loader's and the saver's sites jump to the stubs", sites == want, str(res["sites"]))
        back = load(plain)
        got = save()
        check("member: a stock sound (FM TONE) loads and saves byte for byte as stock's own, nothing stashed",
              back == plain[TYPE_STORED] and got == plain and tg()["mapped"] == 0,
              f"diff {[i for i in range(359) if got[i] != plain[i]]}")
        res["types"] = {}
        for t in TYPES:
            live = load(orig[t])
            st = tg()
            got = save()
            diff = [i for i in range(359) if got[i] != orig[t][i]]
            res["types"][t] = {"live": live, "stored": got[TYPE_STORED], "diff": diff}
            check(f"member: type {t}: stock's LOAD gives FM TONE (live type 0), stashed", live == 0
                  and st["mapped"] >= 1, json.dumps(st))
            check(f"member: type {t}: stock's SAVE gives back type {t}, every other byte as stock's own round trip "
                  "(only Wishes' link zeroed)", got[TYPE_STORED] == t and set(diff) <= LANE, f"diff {diff}")
        check("member: no hold (2026-12-04, B1 removed): no slot write-protected, the power-off bank as picked",
              machine.read(ro, 16) == bytes(16) and long(NEXT_BANK) == 0, f"next {long(NEXT_BANK):#x}")
        load(orig[51])
        machine.write(snd, machine.read(long(KIT_PTR) + 52, STRIDE))     # track 1's sound pasted over track 2's
        machine.flush()
        mis0 = tg()["mismatch"]
        got = save()
        check("member: a stashed sound replaced by another (a paste): saved as stock saves it, counted",
              got[TYPE_STORED] == machine.read(snd + TYPE_LIVE, 1)[0] and tg()["mismatch"] == mis0 + 1,
              f"stored {got[TYPE_STORED]}")
        machine.write(FRAMES, struct.pack(">I", long(FRAMES) + 30000))  # the loads long quiet (v1.0's B1 asked here)
        machine.write(screen + 32, b"\x00")
        machine.flush()
        for _ in range(4):
            call(sym["mt1_dbg_poll"], screen)
        check("member: the loads quiet, the UI loop's polls: no window built (the type guard asks nothing)",
              not built, f"windows built {len(built)}")
        live = load(orig[55])
        got = save()
        check("member: B2 stays on: a later Wishes sound saved with its type, still no hold",
              live == 0 and got[TYPE_STORED] == 55 and machine.read(ro, 16) == bytes(16) and long(NEXT_BANK) == 0,
              json.dumps(tg()))
    res["end"] = tg()
    res["failures"] = failures
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
    print("TYPEGUARD", "PASS" if not failures else f"FAIL {failures}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
