"""SAFE MODE from reset in the ColdFire emulator (docs/design/system/safe-mode.md; the gate's `safeboot` step).

    bench_ns112.sh TREE python scripts/emu_safeboot.py STOCK.syx BUILD.syx [--parts a,b,...] [--limit N] [--json OUT]

The build's own syx is the flash (digikit dspboot through emulib.quickboot, DNFW_DDR_ALIAS=1: the uncached alias
0x4e/0x4f... is the same memory, as on the unit). The stock block driver's read and write are played by Python on a
+Drive dict between dn7_late and the uploader's return (as scripts/emu_lzma7_cache.py), so the boot record's
reads and writes are seen; a write to the reset control register (0xEC090000) stops the run, as a reset would.
A restart that keeps RAM is a fresh boot with the RAM mark the first one left copied in before it starts.

Parts:
  a  normal boot, empty +Drive: the record written once with pending = 1, nothing else of ours written there;
     no reset, no fault, the SHARC got its program, the UI composed.
  b  the record pending (the last boot never became healthy): the late point writes safe_tries 1, leaves the SAFE
     mark and resets. The restart (the mark copied in): the kernel applied SAFE MODE (sm_why 1); right after the
     loader, MAIN OS in RAM is stock 1.12 except exactly the never-restored runs and the overrides O1, O2, O4;
     boot flag bit 0 set; every later CODE chunk's init never ran; nothing pushed to the SHARC; no record write;
     no fault; the UI composed.
     f (in b's SAFE boot): the empty project: the working project's +Drive read (0x400f21e4) never reached, stock's
     empty project built (0x400bb44c), the MRAM flag 0x405ce858 never set (O4), no "Write project MRAM" job
     (0x4002d03a), no call of the stock block write at all.
  n  the marks the stock UI leaves, from reset (the UI loop itself is never reached from reset: the question's keys
     are scripts/emu_safemode_question.py's, on stock's UI snapshot): a NORMAL-ONCE mark (the question's NO) -> a
     normal boot that counts afresh (pending 1, safe_tries 0), the SHARC programmed; a SAFE mark of the STOP entry
     (why 2) -> SAFE MODE applied, reason 2.
  e  hostile: a mark with a bad CRC, a mark of another build, an erased (0xFF) record, a record of another build,
     a cut record: each a normal boot, no reset.
  t  the mark lost across the reset, twice: the third boot is normal (safe_tries spent) and no reset.
  2026-11-22, the dual boot (docs/design/system/safe-mode-stock-dsp.md; csrc/safemode/stock7*.c): stock 1.12's section 7 on the
  played +Drive at 0x5EE800 (stock7.h), as the builder page writes it:
  s  the record pending, stock_tries 0, the copy there: the late point leaves a SAFE mark with `stock` 1 and writes
     stock_tries 1; the SAFE boot writes O5/O6 and O1 -> sm_stock7; the upload runs after the eMMC's set-up; the
     SHARC receives 0x03 + stock 1.12's boot stream byte for byte (s7_state 1); MAIN OS after the loader = stock +
     the never-restored runs + O1, O2, O4, O5, O6 + flag bit 0; the only +Drive calls are reads inside the copy;
     no write; no fault; the UI composed.
  s2 a SAFE mark with `stock` 1 and: no copy (s7_state 4), one byte of the section wrong (6), a failed read of the
     section (5): nothing pushed, no +Drive write, no fault, the UI composed (today's SAFE MODE).
     s2a, s2b, s2c: each of the three alone (2026-11-25: each a SAFE boot of its own; the gate runs them side by side)
  s3 the second try in a row (stock_tries 1): the mark's `stock` 0; O5/O6 stock after the loader, O1 sm_refuse7,
     no +Drive read at all in the SAFE boot, nothing pushed.
  s4 the normal boot never reads the copy (the SHARC gets ours), and NO (part n's NORMAL-ONCE) sets stock_tries 0.
  2026-11-27 (guest-hang): g, the build as a Multitone guest (the kernel's head and state put in place): the record
     pending and then also a SAFE mark of this build: no reset, no record write, sm_state 10, the mark ignored
     (sm_why 6), the SHARC programmed, the UI composed.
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
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

from dnfw import safemode as T                        # noqa: E402
from dnfw.cli.files import read_image                 # noqa: E402
from dnfw.firmware.load import load                   # noqa: E402
from dnfw.mods import platform, safemode as M         # noqa: E402
from emu import symbols                               # noqa: E402
from emulib import quickboot                          # noqa: E402
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE   # noqa: E402
from unicorn.m68k_const import UC_M68K_REG_A2, UC_M68K_REG_A7   # noqa: E402

REPORTER = 0x4011ED4A
PUSHR = 0xEC038034
RCR = 0xEC090000
AFTER_LATE = 0x400CF0F8
AFTER_LOADER = 0x40000546                  # the first instruction after the loader returns (its nop at 0x40000544)
BLK_READ, BLK_WRITE, BLK_READY, BLK_SECTORS = 0x4012C87A, 0x4012CA60, 0x4461C68C, 0x4461C6B0
RESULT = 0x46A20C00
DEVICE = 48_340_992
SECTOR = 0x5FFB00                           # v0.69.2: the record's place (csrc/include/dmove.h DM_SAFE_NEW)
OLD_SECTOR = 0x6E0300                       # until v0.69.1: moved once by normal.c at the first boot
DM, DM_MAGIC, DM_XOR = 0x5FFC00, 0x444E3256, 0x4D4F5645
MOVE_WRITES = (0x5FF102, DM)                # the inserts' mark, the move record (dmove.c, normal.c, lzma7cache.c)
DSP_NEW = (0x5FF200, 0x5FFA01)              # the DSP program's copy (lzma7cache.c, v0.69.2)


def dm_rec(bits):
    return struct.pack(">4I", DM_MAGIC, DM_MAGIC ^ 0xFFFFFFFF, bits, bits ^ DM_XOR).ljust(512, b"\0")


def moved(disk):
    """a +Drive whose SAFE MODE record has moved already (the move record's SAFE bit)"""
    return {**disk, DM: dm_rec(1)}
FLAGS = 0x40287A60
BSS_START = 0x402FD000                      # stock 1.12's BSS (docs/design/system/os112-port.md)
MARK, MAGIC_MARK, MAGIC_REC = 0x476F8000, 0x534D4D4B, 0x444E3242
PROJECT_READ_WORKING = 0x400F21E4                            # flags & 3 == 0: the working project read from the +Drive
EMPTY_PROJECT = 0x400BB44C                                   # stock's empty project (flag bit 0, or a failed load)
MRAM_FLAG, MRAM_JOB = 0x405CE858, 0x4002D03A                 # set by 0x400bb4a0 (O4); the "Write project MRAM" job
S7_HDR, S7_END = 0x5EE800, 0x5EF001                          # 2026-11-22: stock's section 7 for SAFE MODE (stock7.h)
UPLOADER, EMMC_SETUP = 0x400CF4B0, 0x4012BE52                # the DSP uploader; the eMMC driver's set-up (lzma7cache.c)
O5, O6 = 0x400CF086, 0x400CF0F2

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def be32(uc, va):
    return struct.unpack(">I", bytes(uc.mem_read(va, 4)))[0]


def crc(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def mark_bytes(kind, build, why=0, bad_crc=False, stock=0):
    body = struct.pack(">7I", MAGIC_MARK, kind, build, why, stock, 0, 0)
    return body + struct.pack(">I", crc(body) ^ (1 if bad_crc else 0))


def rec_bytes(build, pending, tries, entered=0, stock_tries=0):
    body = struct.pack(">7I", MAGIC_REC, 1, build, pending, tries, entered, stock_tries)
    return (body + struct.pack(">I", crc(body))).ljust(512, b"\0")


def rec_of(sector):
    if not sector or len(sector) < 32:
        return None
    w = struct.unpack(">8I", sector[:32])
    return {"magic": w[0], "build": w[2], "pending": w[3], "safe_tries": w[4], "entered": w[5],
            "stock_tries": w[6], "crc_ok": crc(sector[:28]) == w[7]}


def stock7_disk(stored: bytes) -> dict:
    """the copy as stock7rx.c's END leaves it: the header (stock7.h), then the stored section in whole sectors"""
    from dnfw.codec import aplib
    stream = aplib.depack(stored[8:8 + struct.unpack(">I", stored[:4])[0]])
    hdr = struct.pack(">6I", 0x444E3753, 1, len(stored), crc(stored), len(stream), crc(stream))
    disk = {S7_HDR: (hdr + struct.pack(">I", crc(hdr))).ljust(512, b"\0")}
    padded = stored + bytes(-len(stored) % 512)
    for k in range(len(padded) // 512):
        disk[S7_HDR + 1 + k] = padded[512 * k:512 * k + 512]
    return disk


class Build:
    def __init__(self, stock_syx, build_syx):
        self.path = build_syx
        stock = load(read_image(stock_syx)).container
        self.stock3 = stock.find(3).unpack()
        self.stock7 = stock.find(7).stored                 # 2026-11-22: section 7 as Elektron stores it
        self.stream7 = stock.find(7).unpack()              # ... and the boot stream it gives
        self.sec3 = load(read_image(build_syx)).container.find(3).unpack()
        self.base, self.chunks = platform.split(self.sec3)
        codes = [platform.area.CodeChunk.unpack(d) for c, d in self.chunks if c == platform.area.CODE]
        self.kernel = next(c for c in codes if c.load == M.SPEC["load"])
        self.later_inits = [c.init for c in codes if c.load != M.SPEC["load"] and c.init]
        _, self.build, off, n, _ = struct.unpack_from(M.HEAD, self.kernel.image, 0)
        self.table = self.kernel.image[off:off + n]
        self.why_va = M.SPEC["symbols"]["sm_why"]
        self.profile = symbols.resolve(self.stock3)        # (the build jumps at panel_diff's entry: resolve on stock)


def boot(b: Build, disk: dict, *, limit: int, mark: bytes | None = None, stop_after_loader: bool = False,
         fail_read=lambda sector: False, ram: dict | None = None, peek: dict | None = None) -> dict:
    """RAM: bytes put in place before the start (address -> bytes; part g: the Multitone kernel's head); PEEK: words
    read at the end (name -> address)"""
    holder = {}
    r = {"fault": None, "pushed": 0, "bytes": bytearray(), "events": [], "io": [], "reset": False, "frames": 0, "inits_run": 0, "after_loader": None,
         "read_working": 0, "empty_project": 0, "mram_job": 0, "mram_set": [], "blk_writes": 0}
    played = {"on": False, "saved": {}}

    def pre_start(m):
        uc = m.uc
        if mark is not None:
            m.ensure(MARK)
            uc.mem_write(MARK, mark)
        for va, data in (ram or {}).items():
            m.ensure(va)
            uc.mem_write(va, data)

        def on_push(uc, access, addr, size, value, user):
            if (value >> 16) & 0xFFFF == 0x9001:
                r["pushed"] += 1
                r["bytes"].append(value & 0xFF)

        def on_rcr(uc, access, addr, size, value, user):
            if addr == RCR and value & 0x80:
                r["reset"] = True
                r["mark_after_reset"] = bytes(uc.mem_read(MARK, 32))
                uc.emu_stop()

        def at_late(uc, address, size, user):
            for va in (BLK_READ, BLK_WRITE, BLK_READY, BLK_SECTORS):
                played["saved"][va] = bytes(uc.mem_read(va, 8 if va in (BLK_READ, BLK_WRITE) else 4))
            stub = bytes.fromhex("2039") + struct.pack(">I", RESULT) + bytes.fromhex("4e75")
            for va in (BLK_READ, BLK_WRITE):
                uc.mem_write(va, stub)
                uc.ctl_remove_cache(va, va + 8)
            uc.mem_write(BLK_READY, struct.pack(">I", 1))
            uc.mem_write(BLK_SECTORS, struct.pack(">I", DEVICE))
            played["on"] = True

        def at_after_late(uc, address, size, user):
            if played["on"]:
                for va, v in played["saved"].items():
                    uc.mem_write(va, v)
                    uc.ctl_remove_cache(va, va + len(v))
                played["on"] = False

        def driver(write):
            def hook(uc, address, size, user):
                if not played["on"]:
                    return
                sp = uc.reg_read(UC_M68K_REG_A7)
                sector, nbytes, buf = (be32(uc, sp + 4 * k) for k in (1, 2, 3))
                if write:
                    data = bytes(uc.mem_read(buf, nbytes)) + bytes(-nbytes % 512)
                    for k in range(len(data) // 512):
                        disk[sector + k] = data[512 * k:512 * k + 512]
                elif fail_read(sector):
                    r["io"].append(("R!", sector, nbytes))
                    uc.mem_write(RESULT, struct.pack(">i", -1))
                    return
                else:
                    data = b"".join(disk.get(sector + k, bytes(512)) for k in range((nbytes + 511) // 512))
                    uc.mem_write(buf, data[:nbytes])
                r["io"].append(("W" if write else "R", sector, nbytes))
                uc.mem_write(RESULT, struct.pack(">i", 0))
            return hook

        def at_reporter(uc, address, size, user):
            r["fault"] = bytes(uc.mem_read(uc.reg_read(UC_M68K_REG_A2), 16)).hex()
            uc.emu_stop()

        def at_frame(uc, address, size, user):
            r["frames"] += 1

        def count(key):
            def h(uc, address, size, user):
                r[key] += 1
            return h

        def at_mram(uc, access, addr, size, value, user):
            if value:
                r["mram_set"].append(value)

        def at_init(uc, address, size, user):
            r["inits_run"] += 1

        def at_after_loader(uc, address, size, user):
            if r["after_loader"] is None:
                r["after_loader"] = bytes(uc.mem_read(T.BASE, T.STOCK_LEN))
                r["flags"] = be32(uc, FLAGS)
                r["why"] = be32(uc, b.why_va)
                r["applied"] = be32(uc, M.SPEC["symbols"]["sm_live"] + 4)
                r["mark_after_init"] = bytes(uc.mem_read(MARK, 32))
                r["reason"] = be32(uc, M.SPEC["symbols"]["sm_live"] + 8)
                r["stock"] = be32(uc, M.SPEC["symbols"]["sm_live"] + 12)
                if stop_after_loader:
                    uc.emu_stop()

        lay = M.SPEC["symbols"]
        uc.hook_add(UC_HOOK_MEM_WRITE, on_push, begin=PUSHR, end=PUSHR + 3)
        uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=RCR, end=RCR)
        dn7 = _dn7_late(b)
        uc.hook_add(UC_HOOK_CODE, at_late, begin=dn7, end=dn7)
        late7 = M.SPEC["symbols"]["sm_late7"]                  # 2026-11-22: O6's target in a SAFE boot with stock's DSP
        uc.hook_add(UC_HOOK_CODE, at_late, begin=late7, end=late7)

        def event(name):
            def h(uc, address, size, user):
                r["events"].append(name)
            return h
        uc.hook_add(UC_HOOK_CODE, event("emmc"), begin=EMMC_SETUP, end=EMMC_SETUP)
        uc.hook_add(UC_HOOK_CODE, event("upload"), begin=UPLOADER, end=UPLOADER)
        uc.hook_add(UC_HOOK_CODE, at_after_late, begin=AFTER_LATE, end=AFTER_LATE)
        uc.hook_add(UC_HOOK_CODE, driver(False), begin=BLK_READ, end=BLK_READ)
        uc.hook_add(UC_HOOK_CODE, driver(True), begin=BLK_WRITE, end=BLK_WRITE)
        uc.hook_add(UC_HOOK_CODE, at_reporter, begin=REPORTER, end=REPORTER)
        uc.hook_add(UC_HOOK_CODE, at_frame, begin=b.profile.panel_diff, end=b.profile.panel_diff)
        uc.hook_add(UC_HOOK_CODE, at_after_loader, begin=AFTER_LOADER, end=AFTER_LOADER)
        for va in b.later_inits:
            uc.hook_add(UC_HOOK_CODE, at_init, begin=va, end=va)
        uc.hook_add(UC_HOOK_CODE, count("read_working"), begin=PROJECT_READ_WORKING, end=PROJECT_READ_WORKING)
        uc.hook_add(UC_HOOK_CODE, count("empty_project"), begin=EMPTY_PROJECT, end=EMPTY_PROJECT)
        uc.hook_add(UC_HOOK_CODE, count("mram_job"), begin=MRAM_JOB, end=MRAM_JOB)
        uc.hook_add(UC_HOOK_CODE, count("blk_writes"), begin=BLK_WRITE, end=BLK_WRITE)
        uc.hook_add(UC_HOOK_MEM_WRITE, at_mram, begin=MRAM_FLAG, end=MRAM_FLAG + 3)
        del lay

    m, st, stop = quickboot.run(str(b.path), b.sec3, limit=limit, machine_out=holder, pre_start=pre_start)
    r["stop"] = repr(stop)
    try:
        r["s7_state"] = be32(m.uc, M.SPEC["symbols"]["s7_state"])
    except Exception as exc:                             # (a run that never mapped the kernel's RAM)
        r["s7_state"] = f"unread: {exc}"
    r["bytes"] = bytes(r["bytes"])
    r["peek"] = {k: be32(m.uc, va) for k, va in (peek or {}).items()}
    return r


def _dn7_late(b: Build) -> int:
    """dn7_late's address: the jsr at 0x400cf0f2 in the build"""
    at = 0x400CF0F2 - T.BASE
    op = b.sec3[at:at + 6]
    if op[:2] != b"\x4e\xb9":
        raise SystemExit("0x400cf0f2 is not the build's jsr dn7_late")
    return struct.unpack(">I", op[2:])[0]


def part_a(b, limit):
    disk = {}
    r = boot(b, disk, limit=limit)
    rec = rec_of(disk.get(SECTOR))
    writes = [x for x in r["io"] if x[0] == "W"]
    check("a: no fault, no reset", r["fault"] is None and not r["reset"], f"fault {r['fault']}, stop {r['stop']}")
    check("a: the record written once, pending 1, this build", rec is not None and rec["pending"] == 1
          and rec["build"] == b.build and rec["crc_ok"] and rec["safe_tries"] == 0
          and [w for w in writes if w[1] == SECTOR] == [("W", SECTOR, 512)], f"{rec}, writes {writes[:4]}")
    check("a: our other +Drive writes are DN7C's and the moves' marks only (v0.69.2)",
          all(w[1] == SECTOR or DSP_NEW[0] <= w[1] < DSP_NEW[1] or w[1] in MOVE_WRITES for w in writes)
          and not [w for w in writes if w[1] == OLD_SECTOR], f"{len(writes)} writes")
    m = disk.get(DM, b"")
    check("a: the move record's SAFE and DSP bits set at the first boot (nothing at the old places to copy)",
          len(m) >= 16 and struct.unpack(">4I", m[:16])[0] == DM_MAGIC and struct.unpack(">4I", m[:16])[2] & 3 == 3,
          m[:16].hex())
    check("a: the SHARC got its program, the UI composed", r["pushed"] > 500_000 and r["frames"] > 0,
          f"{r['pushed']:,} B pushed, {r['frames']} frame(s)")
    check("a: SAFE MODE not applied", r.get("applied") == 0 and r.get("why") == 0,
          f"applied {r.get('applied')}, why {r.get('why')}")
    return r


def part_b(b, limit):
    disk = moved({SECTOR: rec_bytes(b.build, 1, 0)})
    r1 = boot(b, disk, limit=limit)
    rec = rec_of(disk.get(SECTOR))
    mk = r1.get("mark_after_reset", b"")
    check("b: pending -> safe_tries 1 written, the SAFE mark left, a reset", r1["reset"] and rec and rec["safe_tries"] == 1
          and rec["pending"] == 1 and mk[:8] == struct.pack(">II", MAGIC_MARK, 1) and r1["pushed"] == 0,
          f"reset {r1['reset']}, {rec}, mark {mk[:12].hex()}, pushed {r1['pushed']}")
    if not r1["reset"]:
        return
    before = dict(disk)
    r = boot(b, disk, limit=limit, mark=mk)
    ram = r["after_loader"] or b""
    stock = b.stock3
    allowed = {va - T.BASE + k for va, _, _ in T.OVERRIDES for k in range(6)}
    allowed |= {FLAGS - T.BASE + k for k in range(4)}  # the boot flags: the bootstrap's word, bit 0 ORed in
    upto = BSS_START - T.BASE                          # (the BSS clear has run by then: stock's image past it is zero)
    diff = [i for i in range(min(len(ram), upto)) if ram[i] != stock[i]]
    odd = [i for i in diff if not T._never(i, 1) and i not in allowed]
    check("b: the kernel applied SAFE MODE", r.get("why") == 1 and r.get("applied") == 1,
          f"why {r.get('why')}, applied {r.get('applied')}")
    check("b: the mark wiped by the init", r.get("mark_after_init") == bytes(32))
    check("b: after the loader, MAIN OS = stock 1.12 + the never-restored runs + O1, O2, O4 + flag bit 0",
          bool(ram) and not odd, f"{len(diff)} B differ, {len(odd)} outside them"
          + (f", first 0x{T.BASE + odd[0]:08x}" if odd else ""))
    check("b: boot flag bit 0 (EMPTY RESET)", (r.get("flags") or 0) & 1 == 1, f"0x{r.get('flags') or 0:08x}")
    check("b: none of our other inits ran", r["inits_run"] == 0, f"{r['inits_run']} of {len(b.later_inits)}")
    check("b: nothing pushed to the SHARC", r["pushed"] == 0, f"{r['pushed']}")
    check("b: SAFE MODE wrote nothing to the +Drive", disk == before and not [x for x in r["io"] if x[0] == "W"])
    check("b: no fault, no reset, the UI composed", r["fault"] is None and not r["reset"] and r["frames"] > 0,
          f"fault {r['fault']}, frames {r['frames']}, stop {r['stop']}")
    check("f: the working project never read from the +Drive; stock's empty project built",
          r["read_working"] == 0 and r["empty_project"] > 0, f"read {r['read_working']}, empty {r['empty_project']}")
    check("f: no MRAM flag set (O4), no 'Write project MRAM' job, no block write at all",
          not r["mram_set"] and r["mram_job"] == 0 and r["blk_writes"] == 0,
          f"flag writes {r['mram_set']}, job {r['mram_job']}, block writes {r['blk_writes']}")


def part_n(b, limit):
    """the two marks the stock UI leaves (question.c's NO, normal.c's STOP entry), from reset; the keys themselves are
    scripts/emu_safemode_question.py's (a from-reset run never reaches the UI loop)"""
    disk = moved({SECTOR: rec_bytes(b.build, 1, 1)})
    r = boot(b, disk, limit=limit, mark=mark_bytes(2, b.build, why=3))
    rec = rec_of(disk.get(SECTOR))
    check("n: a NORMAL-ONCE mark (NO): a normal boot that counts afresh (pending 1, safe_tries 0), the SHARC programmed",
          r["fault"] is None and not r["reset"] and r.get("applied") == 0 and rec and rec["pending"] == 1
          and rec["safe_tries"] == 0 and r["pushed"] > 500_000,
          f"fault {r['fault']}, reset {r['reset']}, applied {r.get('applied')}, {rec}, pushed {r['pushed']:,}")
    r2 = boot(b, {}, limit=limit, mark=mark_bytes(1, b.build, why=2), stop_after_loader=True)
    check("n: a SAFE mark of the STOP entry (why 2): SAFE MODE applied, reason 2 kept for the question",
          r2.get("applied") == 1 and r2.get("reason") == 2,
          f"applied {r2.get('applied')}, reason {r2.get('reason')}, why {r2.get('why')}")


def part_e(b, limit):
    cases = [("a mark with a bad CRC", {}, mark_bytes(1, b.build, bad_crc=True)),
             ("a mark of another build", {}, mark_bytes(1, b.build ^ 1)),
             ("an erased record (0xFF)", moved({SECTOR: b"\xff" * 512}), None),
             ("a record of another build, pending", moved({SECTOR: rec_bytes(b.build ^ 1, 1, 0)}), None),
             ("a cut record (CRC wrong)", moved({SECTOR: rec_bytes(b.build, 1, 0)[:20] + bytes(492)}), None)]
    for name, disk, mark in cases:
        r = boot(b, disk, limit=limit, mark=mark)
        rec = rec_of(disk.get(SECTOR))
        check(f"e: {name}: a normal boot", r["fault"] is None and not r["reset"] and r.get("applied") == 0
              and rec and rec["pending"] == 1 and rec["safe_tries"] == 0 and rec["build"] == b.build,
              f"reset {r['reset']}, applied {r.get('applied')}, {rec}")


def part_t(b, limit):
    disk = moved({SECTOR: rec_bytes(b.build, 1, 0)})
    resets = []
    for k in range(3):
        r = boot(b, disk, limit=limit)                 # the mark is never carried: lost across each reset
        resets.append(r["reset"])
        if r["fault"]:
            break
    rec = rec_of(disk.get(SECTOR))
    check("t: the mark lost twice: two resets, then a normal boot", resets == [True, True, False]
          and rec and rec["safe_tries"] == 2 and rec["pending"] == 1, f"resets {resets}, {rec}")


def part_m(b, limit):
    """v0.69.2: a +Drive as v0.69.1 left it (the record at 0x6E0300, no move record), the last boot never healthy
    (pending): the first boot copies the record to 0x5FFB00, sets the move record's SAFE bit, never writes the old
    sector, and decides on the copy exactly as part b does on a moved record (safe_tries 1, the SAFE mark, a reset)"""
    old = rec_bytes(b.build, 1, 0)
    disk = {OLD_SECTOR: old}
    r = boot(b, disk, limit=limit)
    rec = rec_of(disk.get(SECTOR))
    m = disk.get(DM, b"")
    writes = [x for x in r["io"] if x[0] == "W"]
    check("m: the old record moved: copied to 0x5FFB00, the move record's SAFE bit set, 0x6E0300 never written",
          disk.get(OLD_SECTOR) == old and not [w for w in writes if w[1] == OLD_SECTOR]
          and len(m) >= 16 and struct.unpack(">4I", m[:16])[0] == DM_MAGIC and struct.unpack(">4I", m[:16])[2] & 1,
          f"writes {writes[:6]}, move record {m[:16].hex()}")
    mk = r.get("mark_after_reset", b"")
    check("m: ... and the boot decided on it as on a moved one: safe_tries 1 written, the SAFE mark left, a reset",
          r["reset"] and rec and rec["safe_tries"] == 1 and rec["pending"] == 1
          and mk[:8] == struct.pack(">II", MAGIC_MARK, 1), f"reset {r['reset']}, {rec}, mark {mk[:12].hex()}")


def _after_loader_diff(b, r):
    """MAIN OS right after the loader against stock: the offsets outside the never-restored runs, the overrides
    and the boot flags"""
    ram = r["after_loader"] or b""
    allowed = {va - T.BASE + k for va, _, _ in T.OVERRIDES for k in range(6)}
    allowed |= {FLAGS - T.BASE + k for k in range(4)}
    upto = BSS_START - T.BASE
    return bool(ram), [i for i in range(min(len(ram), upto)) if ram[i] != b.stock3[i] and not T._never(i, 1)
                       and i not in allowed]


def _site(r, va):
    ram = r["after_loader"] or b""
    return ram[va - T.BASE:va - T.BASE + 6].hex()


def _in_copy(io):
    return all(S7_HDR <= s and s + (n + 511) // 512 <= S7_END for _, s, n in io)


def part_s(b, limit):
    disk = {**moved({SECTOR: rec_bytes(b.build, 1, 0)}), **stock7_disk(b.stock7)}
    r1 = boot(b, disk, limit=limit)
    rec = rec_of(disk.get(SECTOR))
    mk = r1.get("mark_after_reset", b"")
    check("s: pending, stock_tries 0 -> a SAFE mark with stock 1, stock_tries 1 written, a reset",
          r1["reset"] and rec and rec["stock_tries"] == 1 and rec["safe_tries"] == 1
          and mk[:20] == struct.pack(">5I", MAGIC_MARK, 1, b.build, 1, 1),
          f"reset {r1['reset']}, {rec}, mark {mk[:20].hex()}")
    if not r1["reset"]:
        return
    before = dict(disk)
    r = boot(b, disk, limit=limit, mark=mk)
    want = b"\x03" + b.stream7
    check("s: SAFE MODE applied with stock's DSP program (sm_live.stock 1)",
          r.get("applied") == 1 and r.get("stock") == 1, f"applied {r.get('applied')}, stock {r.get('stock')}")
    have, odd = _after_loader_diff(b, r)
    check("s: after the loader, MAIN OS = stock 1.12 + the never-restored runs + O1, O2, O4, O5, O6 + flag bit 0",
          have and not odd and _site(r, O5) == "4e714e714e71"
          and _site(r, O6)[:4] == "4eb9" and int(_site(r, O6)[4:], 16) == M.SPEC["symbols"]["sm_late7"]
          and int(_site(r, 0x400CF73A)[4:], 16) == M.SPEC["symbols"]["sm_stock7"],
          f"{len(odd)} B outside, O5 {_site(r, O5)}, O6 {_site(r, O6)}, O1 {_site(r, 0x400CF73A)}")
    check("s: the SHARC received 0x03 + stock 1.12's boot stream byte for byte (s7_state 1)",
          r["bytes"] == want and r["s7_state"] == 1,
          f"{len(r['bytes']):,} of {len(want):,} B, equal {r['bytes'] == want}, s7_state {r['s7_state']}")
    ev = r["events"]
    check("s: the upload after the eMMC's set-up, once",
          ev.count("upload") == 1 and "emmc" in ev and ev.index("emmc") < ev.index("upload"), str(ev[:6]))
    reads = [x for x in r["io"] if x[0] == "R"]
    check("s: the +Drive only read, inside the copy (header, then the section), nothing written",
          disk == before and not [x for x in r["io"] if x[0] != "R"] and reads and _in_copy(reads)
          and reads[0] == ("R", S7_HDR, 512), f"{len(reads)} reads, first {reads[:2]}")
    check("s: no fault, no reset, the UI composed", r["fault"] is None and not r["reset"] and r["frames"] > 0,
          f"fault {r['fault']}, frames {r['frames']}, stop {r['stop']}")


def part_s2(b, limit, only=None):
    """ONLY: one case's index (parts s2a, s2b, s2c: each case a SAFE boot of its own, 2026-11-25 gate speed); None:
    all three, in order (part s2)"""
    good = stock7_disk(b.stock7)
    bad = dict(good)
    k = S7_HDR + 1 + 600
    bad[k] = bytes([bad[k][0] ^ 0x10]) + bad[k][1:]
    cases = [("no copy", {}, lambda s: False, 4),
             ("one byte of the section wrong", bad, lambda s: False, 6),
             ("a failed read of the section", good, lambda s: S7_HDR < s < S7_END, 5)]
    for name, copy, fail, state in (cases if only is None else [cases[only]]):
        disk = {**moved({SECTOR: rec_bytes(b.build, 1, 1, stock_tries=1)}), **copy}
        before = dict(disk)
        r = boot(b, disk, limit=limit, mark=mark_bytes(1, b.build, why=1, stock=1), fail_read=fail)
        check(f"s2: {name}: stock tried and refused (s7_state {state}); nothing pushed, nothing written, the UI",
              r.get("stock") == 1 and r["s7_state"] == state and r["pushed"] == 0 and disk == before
              and not [x for x in r["io"] if x[0] == "W"] and r["fault"] is None and not r["reset"]
              and r["frames"] > 0,
              f"stock {r.get('stock')}, s7_state {r['s7_state']}, pushed {r['pushed']}, fault {r['fault']}, "
              f"frames {r['frames']}")


def part_s3(b, limit):
    disk = {**moved({SECTOR: rec_bytes(b.build, 1, 1, stock_tries=1)}), **stock7_disk(b.stock7)}
    r1 = boot(b, disk, limit=limit)
    rec = rec_of(disk.get(SECTOR))
    mk = r1.get("mark_after_reset", b"")
    check("s3: the second try in a row: a SAFE mark with stock 0 (stock_tries 2 written)",
          r1["reset"] and rec and rec["stock_tries"] == 2 and rec["safe_tries"] == 2
          and mk[:20] == struct.pack(">5I", MAGIC_MARK, 1, b.build, 1, 0), f"{rec}, mark {mk[:20].hex()}")
    if not r1["reset"]:
        return
    before = dict(disk)
    r = boot(b, disk, limit=limit, mark=mk)
    have, odd = _after_loader_diff(b, r)
    check("s3: today's SAFE MODE: O5/O6 stock, O1 sm_refuse7, no +Drive call at all, nothing pushed, the UI",
          r.get("applied") == 1 and r.get("stock") == 0 and have and not odd
          and _site(r, O5) == "4eb9400cf4b0" and _site(r, O6) == "23c04243989c"
          and int(_site(r, 0x400CF73A)[4:], 16) == M.SPEC["symbols"]["sm_refuse7"]
          and not r["io"] and r["pushed"] == 0 and disk == before and r["fault"] is None and r["frames"] > 0,
          f"stock {r.get('stock')}, O5 {_site(r, O5)}, O6 {_site(r, O6)}, io {r['io'][:3]}, pushed {r['pushed']}")


def part_s4(b, limit):
    disk = {**moved({SECTOR: rec_bytes(b.build, 0, 0)}), **stock7_disk(b.stock7)}
    r = boot(b, disk, limit=limit)
    check("s4: the normal boot never reads the copy; the SHARC gets ours",
          not [x for x in r["io"] if S7_HDR <= x[1] < S7_END] and r["pushed"] > 500_000 and not r["reset"]
          and r["fault"] is None and r["bytes"][1:] != b.stream7,
          f"io {len(r['io'])}, pushed {r['pushed']:,}")
    disk = moved({SECTOR: rec_bytes(b.build, 1, 1, stock_tries=1)})
    boot(b, disk, limit=limit, mark=mark_bytes(2, b.build, why=3))
    rec = rec_of(disk.get(SECTOR))
    check("s4: NO (a NORMAL-ONCE mark) sets stock_tries 0", rec and rec["stock_tries"] == 0, f"{rec}")


# 2026-11-27 (guest-hang, cause B): a Multitone guest (the kernel booted this firmware: its head at MT_LOAD, its state
# "booted", csrc/multitone/guest.h mt_guest_booted) never runs SAFE MODE; stage 1's root counts its boots
MT_LOAD, MT_STATE, MT_MAGIC_HEAD, SM_STATE_GUEST = 0x47F00000, 0x47F00100, 0x4D544B54, 10


def guest_ram() -> dict:
    """the kernel's head and state as its init leaves them when it boots a guest (mt.h: magic, build, state; why 1
    BOOTED, base 0x0112, slot 1)"""
    return {MT_LOAD: struct.pack(">4I", MT_MAGIC_HEAD, 0, MT_STATE, 0), MT_STATE: struct.pack(">3I", 1, 0x0112, 1)}


def sm_state_va() -> int:
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    return lay["sm_state"]


def part_g(b, limit):
    """g: the build booted as a Multitone guest. g1: SAFE MODE's record pending (an older guest's): no reset, the
    record neither read into a SAFE reset nor written, sm_state 10, the SHARC programmed, the UI composed. g2: the same
    with a SAFE mark of this build in RAM (an older guest build left it): the kernel ignores it (sm_why 6), wipes it,
    and the boot is g1's. The control is part b (the same record, no guest: the SAFE reset)."""
    peek = {"sm_state": sm_state_va()}
    for tag, mark in (("g1", None), ("g2", mark_bytes(1, b.build, why=1))):
        disk = moved({SECTOR: rec_bytes(b.build, 1, 0)})
        before = dict(disk)
        r = boot(b, disk, limit=limit, mark=mark, ram=guest_ram(), peek=peek)
        writes = [x for x in r["io"] if x[0] == "W"]
        check(f"{tag}: a guest boot: no reset, no fault", not r["reset"] and r["fault"] is None,
              f"reset {r['reset']}, fault {r['fault']}, stop {r['stop']}")
        check(f"{tag}: SAFE MODE stood down (sm_state 10), not applied", r["peek"].get("sm_state") == SM_STATE_GUEST
              and r.get("applied") == 0, f"sm_state {r['peek'].get('sm_state')}, applied {r.get('applied')}")
        check(f"{tag}: SAFE MODE's record untouched (no write at its place, new or old)",
              disk.get(SECTOR) == before[SECTOR] and not [w for w in writes if w[1] in (SECTOR, OLD_SECTOR)],
              f"{len(writes)} writes")
        check(f"{tag}: the SHARC got its program, the UI composed", r["pushed"] > 500_000 and r["frames"] > 0,
              f"{r['pushed']:,} B pushed, {r['frames']} frame(s)")
        if mark is None:
            check("g1: no SAFE MODE mark (sm_why 0)", r.get("why") == 0, f"why {r.get('why')}")
        else:
            check("g2: the older build's SAFE mark ignored on a guest boot (sm_why 6) and wiped",
                  r.get("why") == 6 and r.get("mark_after_init") == bytes(32), f"why {r.get('why')}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stock", type=pathlib.Path)
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--parts", default="a,b")
    ap.add_argument("--limit", type=int, default=800_000_000)   # (a first boot decodes section 7: the UI after ~700 M)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    b = Build(a.stock, a.build)
    print(f"build id 0x{b.build:08x}, table {len(b.table):,} B, later inits {len(b.later_inits)}", flush=True)
    for p in a.parts.split(","):
        {"a": part_a, "b": part_b, "e": part_e, "n": part_n, "t": part_t, "m": part_m, "s": part_s, "s2": part_s2,
         "s2a": lambda b, limit: part_s2(b, limit, 0), "s2b": lambda b, limit: part_s2(b, limit, 1),
         "s2c": lambda b, limit: part_s2(b, limit, 2),
         "s3": part_s3, "s4": part_s4, "g": part_g}[p](b, a.limit)
    print(f"{'PASS' if not failures else 'FAIL'}: {len(failures)} failure(s)")
    if a.json:
        a.json.write_text(json.dumps({"failures": failures}, indent=1))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
