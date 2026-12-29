"""Multitone's working-project guard in the ColdFire emulator (csrc/mtdata/boot112.c; the gate's `wsguard` step, a
brick-risk step: docs/design/multitone/shared-data-plan.md 10, the User's decision of 2026-11-25).

    bench_ns112.sh TREE python scripts/emu_wsguard.py STOCK.syx BUILD.syx [--parts c,o,i,h,u,s,d] [--limit N]
        [--h-cases crc,tie,erased,length,stampread,bankread]
        [--symbols src/dnfw/mods/waverider_code.json] [--png-dir DIR] [--json OUT]
    stage 1: ... --symbols src/dnfw/mods/multitone_code.json --switched mt1_switches --member mt1_mem

What it proves: no stock write path can leave the working project or a slot unreadable because of our hooks, and a
working project this firmware cannot open is neither opened nor overwritten until the user answers.

From reset (the build's own syx through emulib.quickboot, DNFW_DDR_ALIAS=1), the stock block driver played by Python
on a +Drive dict for the WHOLE run (bank A = the working image of the stock UI snapshot, a real one):
  c  unstamped (stock's own): the check says compatible; stock reads the image (0x400f21e4 reached), boot flag bit 0
     clear, nothing held, no fault, the UI composed (panel_diff reached);
  o  stamped by this build (its MTFW identity, tied to bank A): the same;
  i  stamped by a firmware this build does not open (tied to bank A): held. Boot flag bit 0 set, the image read
     0x400f21e4 never reached, stock's empty project built (0x400bb44c), the MRAM request 0x405ce858 never set (held,
     its value kept), the power-off bank never picked (0x40296048 stays -1; held when 0x4002f170 is reached), no
     block write into the working project's banks (0x40000..0x4FFFF), no fault, the UI composed;
  h  hostile stamps, each a normal boot as c: a bad CRC, a tie to the other bank, an erased sector, a length past
     the sector, a failed read of the stamp, a failed read of bank A.
On stock 1.12's UI snapshot with the build installed over it (from reset the UI loop is never reached, see
scripts/emu_safemode_question.py), the +Drive played the same way:
  u  mt112_boot run on an incompatible stamp (held), the two held-back steps as start-up leaves them: the question
     opens by itself (2026-12-16, the User: "a popup, with two options, and select up down and yes": stock's
     MultiChoiceWindow 0x40118492 as a vertical list, built from our chunk, its vtable our copy, last on
     MainScreenView's screen), its title "OTHER 1.0 PROJECT:", its rows LOAD A PROJECT (lit) and START NEW (DROPS IT);
     NO: nothing (the window stays, the first row lit, still held); DOWN: START NEW lit; YES: the hold released
     (0x405ce858 replayed, 0x40296048 picked), the window gone, no fault; two seconds later the working stamp written
     once, tied to the picked bank, LAST = this build. Held again, DOWN, UP (the first row lit again), YES on LOAD A
     PROJECT: the window gone, still held; then stock's own LOAD succeeding (its count, csrc/sampler/hooks.S)
     releases it.
     2026-11-26 (the User): the same with the held project's header saying "unsaved changes" (its byte 0x3E): the
     title reads "OTHER 1.0 LEFT AN" / "UNSAVED PROJECT:"; START NEW releases, LOAD A PROJECT keeps the hold.
     (2026-12-16, the User: "why extra spaces between lines ?") the lines closer than stock's 13 px: title lines 7 px
     apart, 10 px to the first row, rows 9 px apart, the box's height their span + 22 (boot112.c tighten).
  d  stock's "unsaved changes" byte (0x405ce89a, the image's 0x3E, inside the header's sum): set, stock's project
     save 0x400402d8 clears it through stock's setter 0x4003ebe2 (a knob turn is tried and printed, not checked: in
     the emulator it never reaches stock's change listener 0x4005e0fe, the only path that sets it).
  s  stock's slot write 0x40040190(project, slot 5, an empty callback) through our exit hook: it returns what stock
     returned (true), the slot's stamp written at 0x4D8007 tied to the CRC-32 of the slot's first sector as written,
     and our code wrote no other sector (every other write is stock's own, inside the slot).
  q  (named only: stage 1's gate runs it; 2026-11-29, the User: 1.12 + MULTITONE's screen garbled, keys dead) the
     question shown cleanly. Every draw of stock's UI loop (0x4011d60a) is recorded with the dirty byte it finds: one
     with the byte clear pushes an UNDRAWN buffer to the glass (what stage 1's mt1_poll did on every pass while the
     window was up, measured on main 7b35e30f: 38 such draws in this part). Stage 1: held with the screen saver over
     the main page, the question waits; the saver gone, it opens on the quiet main page (s1quest.c), marked dirty
     once; up and idle: no undrawn draw, the glass steady and equal to a full redraw; NO: nothing (the list up, the
     glass unchanged, no mark); YES on the lit first row, LOAD A PROJECT: the window gone, still held, one more mark;
     FLTR, AMP, SYN each change the page; held again, DOWN: START NEW lit (stock's own redraw), YES: released, FLTR and
     AMP change the page.
     For a Wishes build the saver step is skipped (its question opens at its first chance, page.c sets the byte).
     The real first UI pass after a power-on is not reachable here (from reset the emulator never reaches the UI
     loop): the saver stands in for "another view over the main page".
  k  (2026-12-10, the DN2: Wishes -> RIFT by PICK + RESTART, no power-off write; RIFT opened Wishes' project as stock's
     own) the working stamp kept across a restart (csrc/mtdata/boot.c, the sector's two halves): the first half
     another firmware's claim tied to bank B (its next bank, never written), the second half that firmware's stamp of
     bank A, carried by the claim -> held as i. The second half zero (what a build before the change writes): a
     normal boot, as h's "tie".
  r  (the same day) on the UI snapshot, u's steps held on another firmware's project in bank B, START NEW: two
     seconds later the claim's first half is this build tied to bank A (the one its power-off fills), its second half
     the other firmware's stamp of bank B, carried. (From RIFT's mt-port/checks/emu_rift_keep.py, 63c38bf7.)
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys
import zlib

os.environ.setdefault("DNFW_DDR_ALIAS", "1")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")    # (digikit's emu.symbols, as emu_safeboot.py)

from dnfw.cli.files import read_image                 # noqa: E402
from dnfw.firmware.load import load                   # noqa: E402

REPORTER = 0x4011ED4A
BLK_READ, BLK_WRITE, BLK_READY, BLK_SECTORS = 0x4012C87A, 0x4012CA60, 0x4461C68C, 0x4461C6B0
RESULT = 0x46A20C00
DEVICE = 48_340_992
FLAGS = 0x40287A60
BANK_A, BANK_B, BANKS_END = 0x40000, 0x48000, 0x50000
STAMP_WS = 0x4D8001
IMAGE, IMAGE_BYTES = 0x405CE85C, 12_890_388
READ_WORKING, EMPTY_PROJECT = 0x400F21E4, 0x400BB44C
MRAM_FLAG, NEXT_BANK = 0x405CE858, 0x40296048
NEXT_SITE, PICK_NEXT = 0x4002F170, 0x400F2008
SLOT_WRITE, CURRENT_PROJECT = 0x40040190, 0x4018AC5A
QUESTION_CTOR, QUESTION_CLASS, MAIN_VIEW = 0x40112D0E, 0x4020671C, 0x44648980   # (ConfirmWindow: the slot check's)
LIST_CTOR, LIST_ROW = 0x40118492, 156             # MultiChoiceWindow(this, &rows, &title, &fn, vertical); its lit row
ROWS = ("LOAD A PROJECT", "START NEW (DROPS IT)")  # the question's rows (boot112.c, 2026-12-16)
LOAD_ACTION, LOAD_LIST, VIEW_PUSH = 0x401AB704, 0x401AB67A, 0x4011BABA       # ProjectMenuView's LOAD, its list, push
UNSAVED_AT, UNSAVED_RAM = 0x3E, 0x405CE89A        # stock's "unsaved changes" byte: in the image's header, in RAM
SAVE_PROJECT = 0x400402D8                          # stock's project save (project, slot or -1: the current, cb)
FRAMES = 0x4058F8D4
STACK_TOP, SENTINEL, SCRATCH = 0x46A20000, 0x46A20400, 0x46A20800
OTHER = struct.pack(">HHBBBB16s16s", 9, 0, 1, 0, 0, 0, b"Someone", b"Other")

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def crc(b: bytes) -> int:
    return zlib.crc32(b) & 0xFFFFFFFF


def be32(uc, va: int) -> int:
    return struct.unpack(">I", bytes(uc.mem_read(va, 4)))[0]


def tlv(tag: int, v: bytes) -> bytes:
    return struct.pack(">HH", tag, len(v)) + v


def stamp_sector(me: bytes, tie: int, types=(0,)) -> bytes:
    bits = 0
    for t in types:
        bits |= 1 << (127 - t)
    ks = tlv(3, me) + tlv(4, bits.to_bytes(16, "big"))
    head = b"MTWS" + struct.pack(">HHI", 1, len(ks), tie) + ks
    return (head + struct.pack(">I", crc(head))).ljust(512, b"\0")


class Build:
    def __init__(self, stock_syx: pathlib.Path, build_syx: pathlib.Path, symbols: pathlib.Path):
        self.path = build_syx
        self.stock3 = load(read_image(stock_syx)).container.find(3).unpack()
        self.sec3 = load(read_image(build_syx)).container.find(3).unpack()
        j = json.loads(symbols.read_text())
        self.sym = j.get("layout") or j["symbols"]          # (Wishes' waverider_code.json; stage 1's own JSON)
        at = self.sec3.find(b"MTFW\x00\x01")
        if at < 0:                                         # 2026-11-28: layout 2 (layout 1 + the build date, at its end:
            at = self.sec3.find(b"MTFW\x00\x02")         # the identity and the types run where layout 1 has them)
        if at < 0:
            raise SystemExit("no MTFW descriptor in the build")
        self.me = self.sec3[at + 8:at + 48]               # its identity body (csrc/mtdata/mtdata.h)
        bits = int.from_bytes(self.sec3[at + 52:at + 68], "big")    # its types run (the descriptor's 128-bit set)
        self.run = [t for t in range(128) if bits >> (127 - t) & 1]
        from emu import symbols
        self.panel_diff = symbols.resolve(self.stock3).panel_diff   # (as emu_safeboot.py: resolved on stock)
        self.wired = all(self.sec3[va - 0x40000400:va - 0x40000400 + 2] in (b"\x4e\xb9", b"\x4e\xf9")
                         for va in (0x400BB4A0, NEXT_SITE, 0x40040282))


def snapshot_image() -> bytes:
    """the working image of the stock UI snapshot (a real one: header and all), for bank A"""
    from emulib.machine import SNAP, Machine
    return Machine(SNAP).read(IMAGE, IMAGE_BYTES)


def disk_with(image: bytes, extra: dict | None = None) -> dict:
    """the +Drive: formatted (stock's store header in sector 0, else the format guard asks; scripts/drive_card.py),
    bank A = IMAGE, EXTRA's sectors"""
    padded = image + bytes(-len(image) % 512)
    d = {0: bytes.fromhex("beefbace00000001") + bytes(504)}
    d.update({BANK_A + k: padded[512 * k:512 * k + 512] for k in range(len(padded) // 512)})
    d.update(extra or {})
    return d


def boot(b: Build, disk: dict, *, limit: int, fail=lambda s: False) -> dict:
    from emulib import quickboot
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
    from unicorn.m68k_const import UC_M68K_REG_A2, UC_M68K_REG_A7

    r = {"fault": None, "io": [], "frames": 0, "read_working": 0, "empty_project": 0, "mram_set": [], "next_site": 0,
         "pick_next": 0, "boot_ran": 0, "ui": 0}
    sym = b.sym

    def pre_start(m):
        uc = m.uc

        def driver(write):
            def hook(uc, address, size, user):
                sp = uc.reg_read(UC_M68K_REG_A7)
                sector, nbytes, buf = (be32(uc, sp + 4 * k) for k in (1, 2, 3))
                if write:
                    data = bytes(uc.mem_read(buf, nbytes)) + bytes(-nbytes % 512)
                    for k in range(len(data) // 512):
                        disk[sector + k] = data[512 * k:512 * k + 512]
                elif fail(sector):
                    r["io"].append(("R!", sector, nbytes))
                    uc.mem_write(RESULT, struct.pack(">i", -1))
                    return
                else:
                    data = b"".join(disk.get(sector + k, bytes(512)) for k in range((nbytes + 511) // 512))
                    uc.mem_write(buf, data[:nbytes])
                r["io"].append(("W" if write else "R", sector, nbytes))
                uc.mem_write(RESULT, struct.pack(">i", 0))
            return hook

        played = {"on": False}

        def at_boot(uc, address, size, user):          # the first call of ours at the eMMC-ready point
            r["boot_ran"] += 1
            if not played["on"]:
                stub = bytes.fromhex("2039") + struct.pack(">I", RESULT) + bytes.fromhex("4e75")
                for va in (BLK_READ, BLK_WRITE):
                    uc.mem_write(va, stub)
                    uc.ctl_remove_cache(va, va + 8)
                uc.mem_write(BLK_READY, struct.pack(">I", 1))
                uc.mem_write(BLK_SECTORS, struct.pack(">I", DEVICE))
                played["on"] = True

        def at_reporter(uc, address, size, user):
            r["fault"] = bytes(uc.mem_read(uc.reg_read(UC_M68K_REG_A2), 16)).hex()
            uc.emu_stop()

        def count(key):
            def h(uc, address, size, user):
                r[key] += 1
            return h

        def at_mram(uc, access, addr, size, value, user):
            if value:
                r["mram_set"].append(value)

        dn7 = struct.unpack(">I", b.sec3[0x400CF0F2 - 0x40000400 + 2:0x400CF0F2 - 0x40000400 + 6])[0]
        uc.hook_add(UC_HOOK_CODE, at_boot, begin=dn7, end=dn7)
        uc.hook_add(UC_HOOK_CODE, driver(False), begin=BLK_READ, end=BLK_READ)
        uc.hook_add(UC_HOOK_CODE, driver(True), begin=BLK_WRITE, end=BLK_WRITE)
        uc.hook_add(UC_HOOK_CODE, at_reporter, begin=REPORTER, end=REPORTER)
        uc.hook_add(UC_HOOK_CODE, count("read_working"), begin=READ_WORKING, end=READ_WORKING)
        uc.hook_add(UC_HOOK_CODE, count("empty_project"), begin=EMPTY_PROJECT, end=EMPTY_PROJECT)
        uc.hook_add(UC_HOOK_CODE, count("next_site"), begin=NEXT_SITE, end=NEXT_SITE)
        uc.hook_add(UC_HOOK_CODE, count("pick_next"), begin=PICK_NEXT, end=PICK_NEXT)
        uc.hook_add(UC_HOOK_CODE, count("ui"), begin=b.panel_diff, end=b.panel_diff)   # the UI composed a frame
        uc.hook_add(UC_HOOK_MEM_WRITE, at_mram, begin=MRAM_FLAG, end=MRAM_FLAG + 3)

    holder: dict = {}
    m, st, stop = quickboot.run(str(b.path), b.sec3, limit=limit, machine_out=holder, pre_start=pre_start)
    uc = m.uc
    r["stop"] = repr(stop)
    r["frames"] = be32(uc, FRAMES)
    for k in ("mt112_state", "mt112_armed", "mt112_verdict", "mt112_bank", "mt112_mram_held", "mt112_next_held"):
        r[k] = be32(uc, sym[k])
    r["flags"] = be32(uc, FLAGS)
    r["next_bank"] = struct.unpack(">i", bytes(uc.mem_read(NEXT_BANK, 4)))[0]
    r["bank_writes"] = [x for x in r["io"] if x[0] == "W" and BANK_A <= x[1] < BANKS_END]
    return r


def normal(r: dict) -> bool:
    return (r["fault"] is None and r["boot_ran"] >= 1 and r["mt112_state"] == 1 and r["mt112_armed"] == 0
            and r["read_working"] >= 1 and not r["flags"] & 1 and not r["bank_writes"] and r["ui"] > 0)


def show(r: dict) -> str:
    return (f"state {r['mt112_state']}, verdict {r['mt112_verdict']}, bank {r['mt112_bank']:#x}, armed "
            f"{r['mt112_armed']}, flags {r['flags']:#x}, image read {r['read_working']}, empty {r['empty_project']}, "
            f"MRAM set {r['mram_set']}, 0x4002f170 {r['next_site']}, pick {r['pick_next']}, next bank "
            f"{r['next_bank']}, held {r['mt112_mram_held']}/{r['mt112_next_held']}, bank writes "
            f"{r['bank_writes'][:3]}, fault {r['fault']}, UI frames {r['ui']}, stop {r['stop']}")


def part_c(b, image, limit):
    r = boot(b, disk_with(image), limit=limit)
    check("c: unstamped: compatible, stock reads its image, nothing held", normal(r), show(r))


def part_o(b, image, limit):
    # (types this build runs: its lowest and its highest, from its descriptor; Wishes 0 and 56, stage 1's stock 0 and 4)
    r = boot(b, disk_with(image, {STAMP_WS: stamp_sector(b.me, BANK_A, (b.run[0], b.run[-1]))}), limit=limit)
    check("o: stamped by this build on the current bank: compatible, stock reads its image", normal(r), show(r))


def part_i(b, image, limit):
    disk = disk_with(image, {STAMP_WS: stamp_sector(OTHER, BANK_A)})
    before = {s: v for s, v in disk.items() if BANK_A <= s < BANKS_END}
    r = boot(b, disk, limit=limit)
    after = {s: v for s, v in disk.items() if BANK_A <= s < BANKS_END}
    held_next = r["next_site"] == 0 or (r["mt112_next_held"] == 1 and r["pick_next"] == 0)
    check("i: another firmware's working project: held, never read, never overwritten",
          r["fault"] is None and r["mt112_state"] == 2 and r["mt112_armed"] == 1 and r["mt112_verdict"] == 1
          and r["flags"] & 1 and r["read_working"] == 0 and r["empty_project"] >= 1 and not r["mram_set"]
          and r["mt112_mram_held"] == 1 and r["next_bank"] == -1 and held_next and not r["bank_writes"]
          and before == after and r["ui"] > 0, show(r))


# part h's six hostile cases, each one boot from reset; --h-cases picks some (the gate runs each in its own process,
# 2026-11-26), every one by default. Key -> (its stamp sector, the sector whose read fails or None, its check)
H_CASES = ("crc", "tie", "erased", "length", "stampread", "bankread")
PARTS = ("c", "o", "i", "h", "k", "u", "s", "d", "q", "r")   # (the order; 2026-12-10 k, r: the kept stamp)
DEFAULT_PARTS = PARTS                                   # (Wishes' gate: every part; 2026-11-29 q too, wquest.c)


def h_case(key: str) -> tuple[bytes, int | None, str]:
    good = bytes(stamp_sector(OTHER, BANK_A))
    return {"crc": (good[:20] + bytes([good[20] ^ 1]) + good[21:], None, "h: bad CRC: a normal boot"),
            "tie": (stamp_sector(OTHER, BANK_B), None, "h: the other bank's tie: a normal boot"),
            "erased": (b"\xff" * 512, None, "h: erased: a normal boot"),
            "length": (good[:6] + b"\xff\xff" + good[8:], None, "h: a length past the sector: a normal boot"),
            "stampread": (good, STAMP_WS, "h: the stamp's read fails: a normal boot"),
            "bankread": (good, BANK_A, "h: bank A's read fails: no hold, stock's own path (no fault)")}[key]


def part_h(b, image, limit, keys=H_CASES):
    for key in keys:
        sec, bad, name = h_case(key)
        r = boot(b, disk_with(image, {STAMP_WS: sec}), limit=limit,
                 fail=(lambda s: False) if bad is None else (lambda s, bad=bad: s == bad))
        if key == "bankread":
            check(name, r["fault"] is None and r["mt112_state"] == 1 and r["mt112_armed"] == 0
                  and not r["flags"] & 1 and not r["bank_writes"], show(r))
        else:
            check(name, normal(r), show(r))


# -- on the UI snapshot --------------------------------------------------------------------------------------------

def ui_machine(b: Build, png_dir: pathlib.Path):
    from dnfw.mods import platform
    from emulib.image import differences
    from emulib.machine import SNAP, Machine
    from emulib.panel import Panel
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    m = Machine(SNAP)
    uc = m.uc
    snap_img = pathlib.Path(SNAP + ".section_3_MAIN_OS.bin")
    if snap_img.exists():
        stock = b.stock3
        m.apply([(va, stock[va - 0x40000400:va - 0x40000400 + len(x)])
                 for va, x in differences(stock, snap_img.read_bytes()) if va + len(x) <= 0x40000400 + len(stock)])
    m.apply(differences(b.stock3, b.sec3))
    for va, blob in platform.emu_runtime(b.sec3):
        m.write(va, blob)
    if getattr(b, "member", None):                  # stage 1: a member boot (mt1_late's mt1_member_boot)
        m.write(b.sym[b.member], struct.pack(">I", 1))
    m.flush()
    disk: dict[int, bytes] = {}
    io = {"writes": [], "faults": [], "ctor_from": []}

    def blk(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        sector, n, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        caller = struct.unpack(">I", bytes(uc.mem_read(sp, 4)))[0]
        if address == BLK_READ:
            uc.mem_write(buf, b"".join(disk.get(sector + k, bytes(512)) for k in range((n + 511) // 512))[:n])
        else:
            io["writes"].append((sector, n, caller))
            data = bytes(uc.mem_read(buf, n)) + bytes(-n % 512)
            for k in range(len(data) // 512):
                disk[sector + k] = data[512 * k:512 * k + 512]
    for va in (BLK_READ, BLK_WRITE):
        m.write(va, bytes.fromhex("70004e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    m.write(BLK_READY, struct.pack(">I", 1))
    m.write(BLK_SECTORS, struct.pack(">I", DEVICE))
    m.flush()
    uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: io["faults"].append(hex(ad)), begin=REPORTER, end=REPORTER)
    def at_ctor(u, ad, sz, us):                       # ConfirmWindow(this, &title, &line, fn, 0): who, and its two lines
        sp = u.reg_read(K.UC_M68K_REG_A7)
        io["ctor_from"].append(be32(u, sp))
        io["texts"].append(tuple(cstr(u, be32(u, be32(u, sp + off))) for off in (8, 12)))
    io["texts"] = []
    uc.hook_add(UC_HOOK_CODE, at_ctor, begin=QUESTION_CTOR, end=QUESTION_CTOR)

    def at_list(u, ad, sz, us):                       # MultiChoiceWindow(this, &rows, &title, &fn, vertical)
        sp = u.reg_read(K.UC_M68K_REG_A7)
        io["list_from"].append(be32(u, sp))
        vec = be32(u, sp + 8)
        beg, end = be32(u, vec), be32(u, vec + 4)
        rows = tuple(cstr(u, be32(u, a)) for a in range(beg, min(end, beg + 32), 4))
        io["lists"].append((cstr(u, be32(u, be32(u, sp + 12))), rows, be32(u, sp + 20) & 0xFF))
    io["lists"], io["list_from"] = [], []
    uc.hook_add(UC_HOOK_CODE, at_list, begin=LIST_CTOR, end=LIST_CTOR)
    io["hits"] = {}
    for va in (LOAD_ACTION, LOAD_LIST, VIEW_PUSH, b.sym["mt112_poll"], 0x4002E464):
        uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: io["hits"].__setitem__(hex(ad), io["hits"].get(hex(ad), 0) + 1),
                    begin=va, end=va)
    return m, Panel(m, png_dir=str(png_dir)), disk, io


def cstr(uc, va: int) -> str:
    """the characters a std::string's pointer names (NUL-ended, at most 40)"""
    if not 0x40000000 <= va < 0x48000000:
        return "?"
    return bytes(uc.mem_read(va, 40)).split(b"\0")[0].decode("ascii", "replace")


def header_with(h: bytes, unsaved: int) -> bytes:
    """a bank header with its "unsaved changes" byte (0x3E) set to UNSAVED and stock's sum (+4) made again"""
    h = bytearray(h)
    h[UNSAVED_AT] = unsaved
    n = (struct.unpack_from(">I", h, 12)[0] + 8) >> 2
    total = sum(struct.unpack_from(">I", h, 8 + 4 * k)[0] ^ (k + 1) for k in range(n)) & 0xFFFFFFFF
    struct.pack_into(">I", h, 4, total)
    return bytes(h)


def guest(m, fn: int, *args: int, limit: int = 50_000_000) -> int:
    """FN(ARGS) run to its return, at most LIMIT blocks -> its d0 (every register put back after)"""
    from emulib import bounded
    from emulib.cpu import kept
    from unicorn import m68k_const as K
    uc = m.uc
    with kept(uc):
        sp = STACK_TOP - 0x100
        m.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x) for x in args))
        m.write(SENTINEL, bytes.fromhex("4e714e71"))
        uc.reg_write(K.UC_M68K_REG_A7, sp)
        bounded.run(uc, m.m, fn, SENTINEL, limit)
        return uc.reg_read(K.UC_M68K_REG_D0)


def views(m, objects: bool = False) -> list[int]:
    """the classes (vtables) of the views on MainScreenView's screen, in its list's order; OBJECTS: the views"""
    def ram(a):
        return 0x40000000 <= a < 0x48000000 and not a & 3
    mv = m.long(MAIN_VIEW)
    if not ram(mv) or not ram(m.long(mv + 44)):
        return []
    s = m.long(mv + 44)
    node, out = m.long(s + 28), []
    for _ in range(32):
        if node == s + 20 or not ram(node):
            break
        v = m.long(node + 8)
        out.append(v if objects else m.long(v) if ram(v) else 0)
        node = m.long(node)
    return out


def qclass(b: Build) -> int:
    """the question window's class: boot112.c's copy of stock's MultiChoiceWindow vtable (mt112_q_vt + 2 words)"""
    return b.sym["mt112_q_vt"] + 8


def lit_row(m) -> int:
    """the top view's lit row (MultiChoiceWindow +156), -1 without a view"""
    v = views(m, objects=True)
    return m.long(v[-1] + LIST_ROW) if v else -1


def list_lines(m) -> tuple[list[int], int]:
    """the top view's lines' y (MultiChoiceWindow +180, 8 words) and its height (+84)"""
    v = views(m, objects=True)
    if not v:
        return [], -1
    return [m.long(v[-1] + 180 + 4 * k) for k in range(8)], m.long(v[-1] + 84)


def tight(m, title_lines: int) -> bool:
    """the lines as boot112.c's tighten lays them out: title 7 apart, 10 to the rows, rows 9 apart, height span + 22"""
    ys, height = list_lines(m)
    steps = [ys[k] - ys[k + 1] for k in range(title_lines + 1)]
    want = [7] * (title_lines - 1) + [10, 9]
    return steps == want and height == sum(want) + 22


def list_fits(t) -> bool:
    """every line of a recorded list (title lines, rows) within stock's 21 characters"""
    return bool(t) and all(len(x) <= 21 for x in t[0].split("\n") + list(t[1]))


def hold(b: Build, m, disk: dict, unsaved: int = 0) -> None:
    """the state start-up leaves an incompatible boot in: mt112_boot on the played +Drive (bank A current, its header's
    "unsaved changes" byte UNSAVED, the other firmware's stamp), the MRAM request and the bank pick held back,
    0x40296048 -1"""
    s = b.sym
    disk.update({BANK_A: header_with(m.read(IMAGE, 512), unsaved), STAMP_WS: stamp_sector(OTHER, BANK_A)})
    m.write(s["mt112_asked"], bytes(4))
    m.write(MRAM_FLAG, bytes(4))
    guest(m, s["mt112_boot"])
    guest(m, s["mt112_next"])                        # 0x4002f170's call, as the application task makes it
    m.write(s["mt112_mram_held"], struct.pack(">I", 1))
    m.write(s["mt112_mram_d0"], struct.pack(">I", 1))
    m.flush()


def until_asked(m, panel, s, least=40_000_000, most=400_000_000):
    """run at least LEAST, then on until the question is up (mt112_asked != 0) or MOST: stage 1's question waits for
    a quiet main page (s1quest.c: 30 panel ticks), Wishes' opens at its first chance"""
    ran = panel.settle(least)
    while not m.long(s["mt112_asked"]) and ran < most:
        ran += panel.settle(20_000_000)
    panel.settle(20_000_000)                         # (the window drawn)


def part_u(b, image, limit, png_dir):
    from emulib.panel import DOWN, NO, UP, YES
    from unicorn import m68k_const as K
    m, panel, disk, io = ui_machine(b, png_dir)
    s, qc = b.sym, qclass(b)
    del image, limit
    hold(b, m, disk)
    armed0, next0 = m.long(s["mt112_armed"]), m.long(NEXT_BANK)
    until_asked(m, panel, s)
    v1, a1, r1 = views(m), m.long(s["mt112_asked"]), lit_row(m)
    shot_q = panel.screen("ws-question")
    ours = [f for f in io["list_from"] if abs(f - s["mt112_poll"]) < 0x2000]
    check("u: held, the question opens by itself (stock's MultiChoiceWindow with our vtable, from our chunk, last on "
          "MainScreenView's screen), its first row lit",
          armed0 == 1 and next0 == 0xFFFFFFFF and a1 == 1 and ours and v1[-1:] == [qc] and r1 == 0,
          f"armed {armed0}, 0x40296048 {next0:#x}, asked {a1}, list from {[hex(f) for f in io['list_from']]}, "
          f"views {[hex(v) for v in v1]} (ours {qc:#x}), lit {r1}, png {shot_q}")
    lists = io["lists"][-1:]
    check("u: saved (its header's byte 0): the title and the two rows as built, a vertical list, each line within 21 "
          "characters, the lines closer than stock's (7 / 10 / 9 px)",
          m.long(s["mt112_unsaved"]) == 0 and lists == [("OTHER 1.0 PROJECT:", ROWS, 1)] and list_fits(lists[0])
          and tight(m, 1),
          f"unsaved {m.long(s['mt112_unsaved'])}, lists {io['lists']}, lines {list_lines(m)}")
    nos0 = m.long(s["mt112_q_nos"])
    panel.tap(NO)
    panel.settle(30_000_000)
    v_no = views(m)
    check("u: NO does nothing: the window stays, its first row lit, still held (nothing picked, nothing replayed)",
          v_no == v1 and lit_row(m) == 0 and m.long(s["mt112_asked"]) == 1 and m.long(s["mt112_armed"]) == 1
          and m.long(NEXT_BANK) == 0xFFFFFFFF and m.long(MRAM_FLAG) == 0 and m.long(s["mt112_q_nos"]) > nos0
          and not io["faults"],
          f"views {[hex(v) for v in v_no]}, lit {lit_row(m)}, asked {m.long(s['mt112_asked'])}, "
          f"armed {m.long(s['mt112_armed'])}, NOs dropped {m.long(s['mt112_q_nos']) - nos0}, faults {io['faults']}")
    panel.tap(DOWN)
    panel.settle(20_000_000)
    r_down = lit_row(m)
    shot_d = panel.screen("ws-down")
    check("u: DOWN lights START NEW (row 1); the window stays, nothing answered",
          r_down == 1 and views(m) == v1 and m.long(s["mt112_asked"]) == 1 and m.long(s["mt112_armed"]) == 1,
          f"lit {r_down}, asked {m.long(s['mt112_asked'])}, png {shot_d}")
    w0 = len(io["writes"])
    panel.tap(YES)
    panel.settle(60_000_000)
    v2 = views(m)
    shot_y = panel.screen("ws-yes-new")
    nb = struct.unpack(">i", m.read(NEXT_BANK, 4))[0]
    check("u: YES on START NEW: released (0x405ce858 replayed, 0x40296048 picked), the window gone, the UI goes on",
          m.long(s["mt112_asked"]) == 2 and m.long(s["mt112_armed"]) == 0 and m.long(MRAM_FLAG) == 1
          and nb in (0, 1) and qc not in v2 and v2 == v1[:-1] and not io["faults"]
          and io["hits"].get(hex(s["mt112_poll"]), 0) > 0,
          f"asked {m.long(s['mt112_asked'])}, armed {m.long(s['mt112_armed'])}, MRAM {m.long(MRAM_FLAG)}, next {nb}, "
          f"views {[hex(v) for v in v2]}, faults {io['faults']}, png {shot_y}, hits {io['hits']}, "
          f"pc {m.uc.reg_read(K.UC_M68K_REG_PC):#x}")
    m.write(FRAMES, struct.pack(">I", (m.long(FRAMES) + 4000) & 0xFFFFFFFF))
    m.flush()
    panel.settle(60_000_000)
    ws = [w for w in io["writes"][w0:] if w[0] == STAMP_WS]
    sec = disk.get(STAMP_WS, bytes(512))
    want_tie = BANK_B if nb == 1 else BANK_A
    n = struct.unpack_from(">H", sec, 6)[0]
    check("u: the working stamp written once, tied to the bank the power-off write fills, LAST = this build",
          len(ws) == 1 and sec[:4] == b"MTWS" and struct.unpack_from(">I", sec, 8)[0] == want_tie
          and sec[12:16] == struct.pack(">HH", 3, 40) and sec[16:56] == b.me
          and struct.unpack_from(">I", sec, 12 + n)[0] == crc(sec[:12 + n]),
          f"writes {ws}, sector {sec[:24].hex()}, tie want {want_tie:#x}")
    # LOAD A PROJECT: held until stock's own LOAD (or NEW) succeeds
    hold(b, m, disk)
    m.write(s["mt112_loads"], bytes(4))
    m.flush()
    until_asked(m, panel, s)
    v3 = views(m)
    panel.tap(DOWN)
    panel.tap(UP)
    panel.settle(20_000_000)
    r_up = lit_row(m)
    panel.tap(YES)
    panel.settle(60_000_000)
    v4 = views(m)
    shot_n = panel.screen("ws-load")
    held = (m.long(s["mt112_asked"]) == 3 and m.long(s["mt112_armed"]) == 1 and m.long(NEXT_BANK) == 0xFFFFFFFF
            and m.long(MRAM_FLAG) == 0)
    check("u: held again, DOWN then UP (the first row lit again), YES on LOAD A PROJECT: the window gone, still held "
          "(nothing picked, nothing replayed)",
          v3[-1:] == [qc] and r_up == 0 and qc not in v4 and held and not io["faults"],
          f"views {[hex(v) for v in v3]} -> {[hex(v) for v in v4]}, lit after UP {r_up}, "
          f"asked {m.long(s['mt112_asked'])}, armed {m.long(s['mt112_armed'])}, next {m.long(NEXT_BANK):#x}, "
          f"faults {io['faults']}, png {shot_n}")
    sw = s[b.switched]
    m.write(sw, struct.pack(">I", (m.long(sw) + 1) & 0xFFFFFFFF))   # stock's LOAD done (the count mt112_switched reads)
    m.flush()
    panel.settle(40_000_000)
    nb = struct.unpack(">i", m.read(NEXT_BANK, 4))[0]
    check("u: stock's own LOAD succeeded: the hold released (0x405ce858 replayed, 0x40296048 picked), no question",
          m.long(s["mt112_armed"]) == 0 and m.long(s["mt112_loads"]) == 1 and nb in (0, 1) and m.long(MRAM_FLAG) == 1
          and qc not in views(m) and not io["faults"],
          f"armed {m.long(s['mt112_armed'])}, releases {m.long(s['mt112_loads'])}, next {nb}, MRAM {m.long(MRAM_FLAG)}")
    # 2026-11-26 (the User): the held project with unsaved changes: the title says so; the rows as before
    for new, name in ((True, "START NEW"), (False, "LOAD A PROJECT")):
        hold(b, m, disk, unsaved=1)
        m.flush()
        until_asked(m, panel, s)
        v5 = views(m)
        shot = panel.screen(f"ws-unsaved-{'new' if new else 'load'}")
        lists = io["lists"][-1:]
        check(f"u: unsaved (its header's byte 1): the title says so on two lines, each within 21 characters "
              f"({name} next)",
              m.long(s["mt112_unsaved"]) == 1 and v5[-1:] == [qc]
              and lists == [("OTHER 1.0 LEFT AN\nUNSAVED PROJECT:", ROWS, 1)] and list_fits(lists[0]) and tight(m, 2),
              f"unsaved {m.long(s['mt112_unsaved'])}, lists {lists}, lines {list_lines(m)}, views {[hex(v) for v in v5]}, png {shot}")
        if new:
            panel.tap(DOWN)
        panel.tap(YES)
        panel.settle(60_000_000)
        armed = m.long(s["mt112_armed"])
        check(f"u: unsaved, {name}: as when saved ({'released' if new else 'still held'}), the window gone",
              qc not in views(m) and armed == (0 if new else 1) and not io["faults"]
              and m.long(s["mt112_asked"]) == (2 if new else 3),
              f"armed {armed}, asked {m.long(s['mt112_asked'])}, faults {io['faults']}")
    sw = s[b.switched]
    m.write(sw, struct.pack(">I", (m.long(sw) + 1) & 0xFFFFFFFF))
    m.flush()
    panel.settle(40_000_000)



def part_d(b, image, limit, png_dir):
    """stock's "unsaved changes" byte (0x405ce89a = the image's 0x3E): an edit sets it, stock's project save clears it"""
    from emulib.panel import YES
    m, panel, disk, io = ui_machine(b, png_dir)
    del image, limit, YES
    panel.settle(5_000_000)
    from unicorn import UC_HOOK_MEM_WRITE
    from unicorn import m68k_const as K
    m.write(UNSAVED_RAM, b"\0")
    m.flush()
    writes = []
    m.uc.hook_add(UC_HOOK_MEM_WRITE, lambda u, acc, ad, sz, v, us: writes.append((v, hex(u.reg_read(K.UC_M68K_REG_PC)))),
                  begin=UNSAVED_RAM, end=UNSAVED_RAM)
    from unicorn import UC_HOOK_CODE
    seen = {}
    for va in (0x4005E0FE, 0x4003EBE2, 0x400BB82C):   # the project's change listener, the setter, the byte's writer
        m.uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: seen.__setitem__(hex(ad), seen.get(hex(ad), 0) + 1),
                      begin=va, end=va)
    before = m.read(UNSAVED_RAM, 1)[0]
    shot0 = panel.screen("unsaved-before")
    tries = []
    for name, how in (("turns", lambda: [(setattr(panel.m, "pc", panel.panelin.encoder(panel.m.m, panel.profile, 1, 1)),
                                          panel.settle(5_000_000)) for _ in range(12)]),
                      ("push+turn", lambda: panel.push_and_turn(1, 1, times=4))):
        how()                                         # knob B (WAV1 on the snapshot's page) moved: an edit
        panel.settle(300_000_000)
        tries.append((name, m.read(UNSAVED_RAM, 1)[0], len(writes)))
        if tries[-1][1]:
            break
    edited = m.read(UNSAVED_RAM, 1)[0]
    shot1 = panel.screen("unsaved-turned")
    # (not a check: 2026-11-26 the turns above never reached stock's change listener 0x4005e0fe, the byte's only
    # setter of 1 (0x4005e116 -> 0x4003ebe2 -> 0x400bb82c), so "an edit sets it" stays read from the listing)
    print(f"  note  d: knob B turned: the byte {before} -> {edited}, {tries}, listener/setter/writer calls {seen}",
          flush=True)
    m.write(UNSAVED_RAM, b"\1")                      # the byte set, as stock's setter leaves it
    m.flush()
    seen.clear()
    project = guest(m, CURRENT_PROJECT)
    m.write(SCRATCH, bytes(16))
    m.flush()
    ok = guest(m, SAVE_PROJECT, project, 5, SCRATCH)
    saved = m.read(UNSAVED_RAM, 1)[0]
    hdr = m.read(IMAGE, 256)
    check("d: stock's SAVE (0x400402d8, to slot 5) clears the unsaved byte through stock's own setter 0x4003ebe2; "
          "the byte is the image's 0x3E (what the power-off write copies), inside the header's sum",
          ok & 0xFF == 1 and saved == 0 and seen.get("0x4003ebe2") == 1 and bool(writes) and writes[-1][0] == 0
          and not io["faults"] and (struct.unpack_from(">I", hdr, 12)[0] + 8) >> 2 > (UNSAVED_AT - 8) // 4,
          f"save {ok & 0xFF}, the byte 1 -> {saved}, calls {seen}, writes {writes[-3:]}, faults {io['faults']}, "
          f"png {shot0} {shot1}")


def part_s(b, image, limit, png_dir):
    m, panel, disk, io = ui_machine(b, png_dir)
    s = b.sym
    del image, limit
    panel.settle(5_000_000)
    project = guest(m, CURRENT_PROJECT)
    m.write(SCRATCH, bytes(16))                       # an empty std::function: no progress calls
    m.flush()
    w0, s0 = len(io["writes"]), m.long(s["mt112_slot_writes"])
    ok = guest(m, SLOT_WRITE, project, 5, SCRATCH)
    writes = io["writes"][w0:]
    first = (5 + 11) * 0x8000
    ours = [w for w in writes if not (first <= w[0] < first + 0x8000)]
    sec = disk.get(0x4D8002 + 5, bytes(512))
    check("s: stock's slot write through our exit: true returned, the slot's stamp tied to its first sector",
          ok is not None and ok & 0xFF == 1 and m.long(s["mt112_slot_writes"]) == s0 + 1 and sec[:4] == b"MTWS"
          and struct.unpack_from(">I", sec, 8)[0] == crc(disk.get(first, bytes(512)))
          and [w[0] for w in ours] == [0x4D8002 + 5] and not io["faults"],
          f"project {project:#x}, d0 {ok}, slot writes {m.long(s['mt112_slot_writes'])}, {len(writes)} writes, "
          f"outside the slot {ours}, faults {io['faults']}")


SAVER_CLASS = 0x40205C94                           # stock's TimeoutView (the screen saver's black view)
SCREEN_DRAW, UI_PASS = 0x4011D60A, 0x4002E464
SYN, FLTR, AMP = (0, 1), (0, 2), (0, 3)            # page keys: codes 2, 3, 4


def part_q(b, image, limit, png_dir):
    """2026-11-29 (the User: after a Wishes session, 1.12 + MULTITONE showed a garbled screen and dead keys): the LOAD /
    NEW question shown cleanly. Every draw stock's UI loop makes (0x4011d60a) is recorded with the dirty byte it
    finds (screen + 32): a draw with the byte clear pushes an UNDRAWN buffer to the glass (the two last frames
    alternate). Stage 1 (s1quest.c) and Wishes (2026-11-29, csrc/waverider/wquest.c: before it, wr_poll marked the screen
    dirty on every pass while the question was up, a full redraw each pass): the question waits while another view
    (the screen saver) covers the main page, and opens once the main page is alone and quiet; it marks the screen
    dirty once when it opens and once when it closes, so stock draws nothing more while it is up and idle."""
    from emulib.panel import DOWN, NO, UP, YES
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    m, panel, disk, io = ui_machine(b, png_dir)
    s, stage1 = b.sym, bool(b.member)
    QUESTION_CLASS = qclass(b)                       # (the list's class: our copy of stock's vtable, 2026-12-16)
    pre = "mt1_q_" if stage1 else "wr_q_"           # the quiet-page counters: s1quest.c's or wquest.c's
    quiet = pre + "dirty" in s                       # (a build without them: the old Wishes path, checked as before)
    del image, limit
    draws: list[int] = []

    def at_draw(u, ad, sz, us):
        scr = be32(u, u.reg_read(K.UC_M68K_REG_A7) + 4)
        draws.append(bytes(u.mem_read(scr + 32, 1))[0])
    m.uc.hook_add(UC_HOOK_CODE, at_draw, begin=SCREEN_DRAW, end=SCREEN_DRAW)

    def passes():
        return io["hits"].get(hex(UI_PASS), 0)

    def run(n):
        """N instructions -> (draws with the byte clear, draws, distinct frames on the glass, UI passes)"""
        d0, f0, p0 = len(draws), panel.frames(), passes()
        panel.settle(n)
        d = draws[d0:]
        return d.count(0), len(d), len({bytes(f) for f in panel.capture.frames[f0:]}), passes() - p0

    def last():
        return bytes(panel.capture.frames[-1]) if panel.capture.frames else b""

    def clean():
        """the frame stock draws when asked to draw everything again (its dirty byte set by hand)"""
        scr = m.long(m.long(MAIN_VIEW) + 44)
        m.write(scr + 32, b"\x01")
        m.flush()
        panel.settle(15_000_000)
        return last()

    def qv(name):
        return m.long(s[pre + name]) if pre + name in s else -1   # (the counters; -1 in a build without them)

    def dirt():
        return qv("dirty") if quiet else -1

    panel.settle(20_000_000)
    main_frame, rest = last(), views(m)
    print(f"  (views at rest {[hex(v) for v in views(m)]}, main view {m.long(MAIN_VIEW):#x}, panel tick "
          f"{m.long(0x466768B0)})", flush=True)
    undrawn_all = 0
    if quiet:
        # 1. the screen saver over the main page: held, the question waits; the first key takes the saver away, and
        #    the question opens on the quiet main page
        ui = m.long(m.long(MAIN_VIEW) + 44) - 64
        m.write(ui + 232, struct.pack(">I", 1))
        m.write(ui + 228, struct.pack(">I", m.long(ui + 240) * 30))
        m.flush()
        panel.settle(15_000_000)
        v0 = views(m)
        hold(b, m, disk)
        u1 = run(40_000_000)
        a1, v1 = m.long(s["mt112_asked"]), views(m)
        check("q: held with the screen saver over the main page: the question waits (not opened over another view)",
              SAVER_CLASS in v0 and a1 == 0 and QUESTION_CLASS not in v1 and not io["faults"],
              f"views {[hex(v) for v in v0]} -> {[hex(v) for v in v1]}, asked {a1}, quiet ticks "
              f"{qv('idle')}, passes {u1[3]}, faults {io['faults']}")
        panel.tap(UP)                                # (the saver takes the first key)
        u2 = run(40_000_000)
        undrawn_all += u1[0] + u2[0]
    else:
        hold(b, m, disk)
        u2 = run(60_000_000)
        undrawn_all += u2[0]
    a2, v2 = m.long(s["mt112_asked"]), views(m)
    shot_open = panel.screen("q-open")
    check("q: the question opens on the main page (the list on top of the main page's views as at rest)"
          + (", by a quiet main page, not by the late fallback" if quiet else ""),
          a2 == 1 and v2[-1:] == [QUESTION_CLASS] and v2[:-1] == rest and SAVER_CLASS not in v2
          and (not quiet or qv("late") == 0),
          f"asked {a2}, views {[hex(v) for v in v2]}, late {qv('late') if quiet else '-'}, "
          f"draws {u2[1]} ({u2[0]} undrawn), png {shot_open}")
    # 2. the question up, nothing pressed: no undrawn push, one steady frame, the frame a full redraw gives
    u3 = run(40_000_000)
    up = last()
    ref = clean()
    undrawn_all += u3[0]
    full3 = u3[1] - u3[0]                            # draws with the byte set: full redraws while up and idle (Wishes,
    # measured 2026-11-29: one, ~0.2 s after the open, its byte set by stock's own UI loop 0x4002e322; none marked by
    # wquest.c past the open: dirty marks 1. Before wquest.c, wr_poll set the byte on every pass: a full draw each pass)
    check("q: the question up and idle: no undrawn buffer pushed, the glass steady, equal to a full redraw of it"
          + (", one redraw marked by us" if quiet else "") + (", no full redraw each pass (stock's own one at most)" if quiet and not stage1 else ""),
          u3[0] == 0 and u3[2] <= 1 and up == ref and ref != main_frame and (not quiet or dirt() == 1)
          and (not quiet or stage1 or full3 <= 1),
          f"{u3[3]} UI passes, {u3[1]} draws ({u3[0]} undrawn, {full3} full), {u3[2]} distinct frames, frame == redraw "
          f"{up == ref}, differs from the page {ref != main_frame}, dirty marks {dirt()}")
    dsym = {}
    if stage1:
        from dnfw.mods import multitone as M
        dsym = M.SPEC.get("dbg", {}).get("symbols", {})
    if stage1 and "s1t_boot_closed" in dsym:
        # 2b. (2026-12-04, the DN2: stage 1 v1.0's type guard window drawn under the FM TONE page at start-up) a view
        #     over the window, as when one is pushed after it: the window's node put under the main page's own view,
        #     stock's relayout and a full redraw (the DN2's picture); s1type.c's keep_top (the debug chunk) closes it,
        #     and the question is asked again on top, its box and two lines on the glass as before, the glass a full
        #     redraw
        from emu_multitone_typeguard import PAGE_CLASS, RELAYOUT, box_of
        bx0 = box_of(up)
        scr = m.long(m.long(MAIN_VIEW) + 44)
        head = scr + 20
        ns, n = [], m.long(head)
        while n != head and len(ns) < 40:
            ns.append(n)
            n = m.long(n)
        win, under = ns[-1], next((k for k in ns if m.long(m.long(k + 8)) == PAGE_CLASS), None)
        closed0, dirt0 = m.long(dsym["s1t_boot_closed"]), dirt()
        if under is not None:
            nx, pv = m.long(win), m.long(win + 4)
            m.write(pv, struct.pack(">I", nx))
            m.write(nx + 4, struct.pack(">I", pv))
            pv = m.long(under + 4)
            m.write(win, struct.pack(">I", under))
            m.write(win + 4, struct.pack(">I", pv))
            m.write(pv, struct.pack(">I", win))
            m.write(under + 4, struct.pack(">I", win))
            m.flush()
            guest(m, RELAYOUT, scr)
        u = run(60_000_000)
        undrawn_all += u[0]
        v = views(m)
        again = last()
        bx = box_of(again)
        shot_again = panel.screen("q-again")
        ref = clean()
        check("q: a view over the window: closed, the question asked again on top, its box and lines as before",
              under is not None and m.long(s["mt112_asked"]) == 1 and v[-1:] == [QUESTION_CLASS]
              and v.count(QUESTION_CLASS) == 1 and v[:-1] == rest and m.long(dsym["s1t_boot_closed"]) == closed0 + 1
              and again == ref and bx0 is not None and bx is not None and bx[4] == bx0[4] and not io["faults"],
              f"closed {m.long(dsym['s1t_boot_closed']) - closed0}, asked {m.long(s['mt112_asked'])}, views "
              f"{[hex(x) for x in v]}, glass == redraw {again == ref}, dirty marks {dirt0} -> {dirt()}, box "
              f"{bx0[:4] if bx0 else None} -> {bx[:4] if bx else None}, png {shot_again}")
    dirt_open = dirt()
    panel.tap(FLTR)                                  # (modal: the window keeps it, as stock's own questions do)
    blocked = last() == ref and m.long(s["mt112_asked"]) == 1
    print(f"  (FLTR with the question up: the window kept it {blocked})", flush=True)
    # 3. NO: nothing (the list stays, as on the glass); YES on the lit first row, LOAD A PROJECT: the window gone,
    #    still held; the page keys reach stock again
    panel.tap(NO)
    u_no = run(20_000_000)
    undrawn_all += u_no[0]
    check("q: NO: nothing, the list still up and the glass as it was, no undrawn push, no redraw marked",
          m.long(s["mt112_asked"]) == 1 and m.long(s["mt112_armed"]) == 1 and views(m)[-1:] == [QUESTION_CLASS]
          and last() == ref and u_no[0] == 0 and (not quiet or dirt() == dirt_open) and not io["faults"],
          f"asked {m.long(s['mt112_asked'])}, views {[hex(v) for v in views(m)]}, glass unchanged {last() == ref}, "
          f"draws {u_no[1]} ({u_no[0]} undrawn), dirty marks {dirt()}, faults {io['faults']}")
    panel.tap(YES)
    u4 = run(30_000_000)
    after_no = last()
    undrawn_all += u4[0]
    v4 = views(m)
    check("q: YES on LOAD A PROJECT: the window gone, still held, no undrawn push"
          + (", one redraw marked" if quiet else ""),
          m.long(s["mt112_asked"]) == 3 and m.long(s["mt112_armed"]) == 1 and QUESTION_CLASS not in v4
          and u4[0] == 0 and after_no != ref and (not quiet or dirt() == dirt_open + 1) and not io["faults"],
          f"asked {m.long(s['mt112_asked'])}, armed {m.long(s['mt112_armed'])}, views {[hex(v) for v in v4]}, "
          f"draws {u4[1]} ({u4[0]} undrawn), dirty marks {dirt()}, faults {io['faults']}")
    frames = [after_no]
    for key in (FLTR, AMP, SYN):
        panel.tap(key)
        u = run(15_000_000)
        undrawn_all += u[0]
        frames.append(last())
    shot_keys = panel.screen("q-after-load-keys")
    check("q: after LOAD A PROJECT every key works: FLTR, AMP, SYN each change the page",
          all(frames[k] != frames[k + 1] for k in range(3)) and QUESTION_CLASS not in views(m),
          f"changed {[frames[k] != frames[k + 1] for k in range(3)]}, png {shot_keys}")
    # 4. held again, DOWN (START NEW lit: stock's own redraw), YES: released, the window gone, the page keys reach
    #    stock
    hold(b, m, disk)
    u5 = run(60_000_000)
    a5 = m.long(s["mt112_asked"])
    before_down = last()
    panel.tap(DOWN)
    u_down = run(20_000_000)
    lit, after_down = lit_row(m), last()
    shot_down = panel.screen("q-down")
    check("q: held again, the list up, DOWN: START NEW lit and on the glass (stock's redraw), no undrawn push",
          a5 == 1 and lit == 1 and after_down != before_down and u_down[0] == 0 and m.long(s["mt112_asked"]) == 1,
          f"asked {a5}, lit {lit}, glass changed {after_down != before_down}, draws {u_down[1]} ({u_down[0]} "
          f"undrawn), png {shot_down}")
    panel.tap(YES)
    u6 = run(30_000_000)
    undrawn_all += u5[0] + u6[0] + u_down[0]
    frames = [last()]
    for key in (FLTR, AMP):
        panel.tap(key)
        u = run(15_000_000)
        undrawn_all += u[0]
        frames.append(last())
    shot_yes = panel.screen("q-after-yes-keys")
    check("q: then YES on START NEW: released, the window gone, FLTR and AMP change the page",
          a5 == 1 and m.long(s["mt112_asked"]) == 2 and m.long(s["mt112_armed"]) == 0
          and QUESTION_CLASS not in views(m) and frames[0] != frames[1] and frames[1] != frames[2]
          and not io["faults"],
          f"asked {a5} -> {m.long(s['mt112_asked'])}, armed {m.long(s['mt112_armed'])}, pages changed "
          f"{[frames[0] != frames[1], frames[1] != frames[2]]}, faults {io['faults']}, png {shot_yes}")
    check("q: no undrawn buffer pushed to the glass over the whole part", undrawn_all == 0,
          f"{undrawn_all} draws with stock's dirty byte clear")


WS_HALF = 256                                      # (csrc/mtdata/boot.h MT_WS_HALF: the stamp sector's two halves)


def keep_sector(tie_next: int, tie_current: int | None) -> bytes:
    """another firmware's claim tied to TIE_NEXT in the first half; its stamp of TIE_CURRENT in the second (zeros: None)"""
    first = stamp_sector(OTHER, tie_next)[:WS_HALF]
    second = stamp_sector(OTHER, tie_current)[:WS_HALF] if tie_current is not None else bytes(WS_HALF)
    return first + second


def stamp_in(half: bytes):
    """(tie, LAST) of a valid stamp in HALF, or None"""
    n = struct.unpack_from(">H", half, 6)[0]
    if half[:4] != b"MTWS" or n > WS_HALF - 16 or struct.unpack_from(">I", half, 12 + n)[0] != zlib.crc32(half[:12 + n]):
        return None
    return struct.unpack_from(">I", half, 8)[0], half[16:56]


def part_k(b, image, limit):
    """a restart's claim over the kept stamp: held; the claim alone (an older writer): a normal boot"""
    disk = disk_with(image, {STAMP_WS: keep_sector(BANK_B, BANK_A)})
    before = {s: v for s, v in disk.items() if BANK_A <= s < BANKS_END}
    r = boot(b, disk, limit=limit)
    after = {s: v for s, v in disk.items() if BANK_A <= s < BANKS_END}
    check("k keep: another firmware's claim on B over its kept stamp of A (a restart): held, never read, never "
          "overwritten", r["fault"] is None and r["mt112_state"] == 2 and r["mt112_armed"] == 1
          and r["mt112_verdict"] == 1 and r["flags"] & 1 and r["read_working"] == 0 and r["empty_project"] >= 1
          and not r["mram_set"] and r["next_bank"] == -1 and not r["bank_writes"] and before == after
          and r["ui"] > 0, show(r))
    r = boot(b, disk_with(image, {STAMP_WS: keep_sector(BANK_B, None)}), limit=limit)
    check("k claim: the claim alone (a build before the kept stamp wrote it): a normal boot, as before", normal(r),
          show(r))


def part_r(b, image, limit, png_dir):
    """held on another firmware's project in bank B, START NEW: the claim carries the other firmware's stamp of B"""
    from emulib.panel import DOWN, YES
    m, panel, disk, io = ui_machine(b, png_dir)
    s = b.sym
    # (the UI snapshot's stock state has B current, so stock's pick at the release gives A, as on the unit)
    disk.update({BANK_B: header_with(m.read(IMAGE, 512), 0), STAMP_WS: stamp_sector(OTHER, BANK_B)})
    m.write(s["mt112_asked"], bytes(4))
    m.write(MRAM_FLAG, bytes(4))
    guest(m, s["mt112_boot"])
    guest(m, s["mt112_next"])
    m.write(s["mt112_mram_held"], struct.pack(">I", 1))
    m.write(s["mt112_mram_d0"], struct.pack(">I", 1))
    m.flush()
    held = (m.long(s["mt112_state"]), m.long(s["mt112_bank"]))
    until_asked(m, panel, s)
    w0 = len(io["writes"])
    panel.tap(DOWN)                                  # (START NEW, the list's second row)
    panel.tap(YES)
    panel.settle(60_000_000)
    nb = struct.unpack(">i", m.read(NEXT_BANK, 4))[0]
    m.write(FRAMES, struct.pack(">I", (m.long(FRAMES) + 4000) & 0xFFFFFFFF))
    m.flush()
    panel.settle(60_000_000)
    ws = [w for w in io["writes"][w0:] if w[0] == STAMP_WS]
    sec = disk.get(STAMP_WS, bytes(512))
    first, second = stamp_in(sec[:WS_HALF]), stamp_in(sec[WS_HALF:])
    want = BANK_B if nb == 1 else BANK_A
    check("r carry: held on bank B, START NEW, then the claim: first half this build tied to bank A (the one it will "
          "write), second half the other firmware's stamp of bank B, carried", held == (2, BANK_B) and len(ws) == 1
          and first == (want, b.me) and want == BANK_A and second == (BANK_B, OTHER) and not io["faults"],
          f"held {held}, writes {ws}, next {nb}, first {first and hex(first[0])}, second {second and hex(second[0])}, "
          f"faults {io['faults']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stock", type=pathlib.Path)
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--parts", default=",".join(DEFAULT_PARTS))
    ap.add_argument("--h-cases", default=",".join(H_CASES),
                    help=f"part h: which hostile cases ({','.join(H_CASES)}; default every one)")
    ap.add_argument("--limit", type=int, default=800_000_000)
    ap.add_argument("--symbols", type=pathlib.Path, default=HERE.parent / "src/dnfw/mods/waverider_code.json")
    ap.add_argument("--switched", default="smp_pj_loads",
                    help="the symbol of the count the build's mt112_switched() adds stock's LOADs into")
    ap.add_argument("--member", default=None,
                    help="stage 1: the symbol of mt1_mem (its first word set to 1 in the UI parts, as mt1_late "
                         "leaves it on every boot but STOP; the UI snapshot never ran mt1_late)")
    ap.add_argument("--png-dir", type=pathlib.Path, default=pathlib.Path("out/wsguard"))
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    h_keys = tuple(k for k in a.h_cases.split(",") if k)
    unknown = [k for k in h_keys if k not in H_CASES] + [p for p in a.parts.split(",") if p not in PARTS]
    if unknown or not h_keys:
        ap.error(f"unknown part or h case: {unknown or a.h_cases!r}")
    b = Build(a.stock, a.build, a.symbols)
    b.switched = a.switched
    b.member = a.member
    check("the build carries the three hooks (0x400bb4a0, 0x4002f170, 0x40040282)", b.wired)
    print(f"identity {b.me.hex()}", flush=True)
    image = snapshot_image() if set(a.parts.split(",")) & {"c", "o", "i", "h", "k"} else b""
    for p in a.parts.split(","):
        if p in ("u", "s", "d", "q", "r"):
            {"u": part_u, "s": part_s, "d": part_d, "q": part_q, "r": part_r}[p](b, image, a.limit, a.png_dir)
        elif p == "h":
            part_h(b, image, a.limit, h_keys)
        else:
            {"c": part_c, "o": part_o, "i": part_i, "k": part_k}[p](b, image, a.limit)
    print(f"{'PASS' if not failures else 'FAIL'}: {len(failures)} failure(s)")
    if a.json:
        a.json.write_text(json.dumps({"failures": failures}, indent=1))
    return 1 if failures else 0


if __name__ == "__main__":
    os.environ.setdefault("DNFW_EMU_FLAGS", '{"weakptr": false}')
    raise SystemExit(main())
