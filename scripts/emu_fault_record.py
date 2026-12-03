"""The fault record (csrc/devtest/fault.S, fault.c; docs/design/system/debug-monitor.md "FAULT") in the ColdFire emulator, on the
real OS 1.12 image: an exception is injected into a booted build, and the build's exception reporter must still draw its screen
exactly as without the hook, while the record fills.

    # in the bench container (scripts/emu_boot_check.py's environment), from the repository root:
    python scripts/emu_fault_record.py CONTROL.syx BUILD.syx [--frames 3] [--limit 450000000]

CONTROL.syx is a build WITHOUT the hook (the same tree before this change), BUILD.syx the build with it. Both are booted from
reset to the same number of composed frames (emu_boot_check's milestone), then the same exception is pushed as the CPU would
push it (a format 4 frame, vector 4 illegal instruction, a PC in stock's code, recognisable register values) and the stock
default handler 0x40001252 is entered. Checked:

1. the reporter 0x4011ed4a is reached in both, and runs to its `halt` (0x4011edec);
2. everything it writes to the panel's debug UART (0xec07000c: the characters of the EXCEPTION screen) is the same byte
   sequence in both: the screen is as stock's;
3. in BUILD: the record holds the frame, the four registers the default handler saved, the eleven live registers, the
   stack words above the frame, the count, the running TCB; in CONTROL the block is untouched (still what the boot left);
4. a second injected fault in BUILD (the harness lets the reporter's halt end the run, then injects again) makes count 2 and
   a new record (the control's screen is only compared on the first).

The emulator does not model DMA timer 0 or the panel's UART as a screen: "the screen" here is the reporter's own output
stream, which is what draws it.
"""

from __future__ import annotations

import argparse
import pathlib
import struct
import sys

sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from emu import symbols                                                   # noqa: E402
from emulib import quickboot                                              # noqa: E402
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE                       # noqa: E402
from unicorn.m68k_const import (UC_M68K_REG_A0, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC,  # noqa: E402
                                UC_M68K_REG_SR)

from dnfw.cli.files import read_image                                     # noqa: E402
from dnfw.firmware.load import load                                       # noqa: E402

SYX = pathlib.Path("/mnt/d/01_Code/Z_Personal/dn2_firmware/00_Resources/00_Firmware/Digitone_II_OS1.11_dist/Digitone_II_OS1.11.syx")
REPORTER, REPORTER_HALT, DEFAULT_HANDLER = 0x4011ED4A, 0x4011EDEC, 0x40001252
UART = 0xEC07000C
FAULT_RAM = 0x47700000 + 0xC0200
MAGIC = 0x464C5431
FRAME_LONG0, FRAME_PC = 0x40102000, 0x400D1234        # format 4, vector 4 (illegal instruction), SR 0x2000; the faulting PC
DREGS = [0x11110000 + k for k in range(8)]             # d0..d7
AREGS = [0xAA000000 + 0x1111 * k for k in range(7)]    # a0..a6

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


def main_os(path: pathlib.Path) -> bytes:
    return load(read_image(path)).container.find(3).unpack()


def boot(sec3: bytes, frames: int, limit: int):
    """-> the machine after LIMIT instructions (a stop from inside the frame hook crashes this unicorn), and the frames composed"""
    holder, state = {}, {"frames": 0}

    def pre_start(m):
        def at_frame(uc, address, size, user):
            state["frames"] += 1
        m.uc.hook_add(UC_HOOK_CODE, at_frame, begin=holder["frame_at"], end=holder["frame_at"])

    stock3 = load(read_image(SYX)).container.find(3).unpack()
    holder["frame_at"] = symbols.resolve(stock3).panel_diff
    m, st, stop = quickboot.run(str(SYX), sec3, limit=limit, machine_out=holder, pre_start=pre_start)
    return m, state["frames"], st["n"], stop


def inject(m, run_limit: int = 2_000_000) -> dict:
    """push the exception as the CPU does, enter the default handler, run to the reporter's halt; -> what was seen"""
    uc = m.uc
    seen = {"reporter": False, "halt": False, "uart": bytearray()}

    def at_reporter(uc_, address, size, user):
        seen["reporter"] = True

    def at_halt(uc_, address, size, user):
        seen["halt"] = True
        uc_.emu_stop()

    def at_uart(uc_, access, address, size, value, user):
        if seen["reporter"]:
            seen["uart"].append(value & 0xFF)
    h1 = uc.hook_add(UC_HOOK_CODE, at_reporter, begin=REPORTER, end=REPORTER)
    h2 = uc.hook_add(UC_HOOK_CODE, at_halt, begin=REPORTER_HALT, end=REPORTER_HALT)
    h3 = uc.hook_add(UC_HOOK_MEM_WRITE, at_uart, begin=UART, end=UART)
    uc.reg_write(UC_M68K_REG_SR, 0x2700)
    sp = (uc.reg_read(UC_M68K_REG_A7) - 0x40) & ~3          # somewhere on the booted task's stack, clear of live data
    uc.mem_write(sp, struct.pack(">II", FRAME_LONG0, FRAME_PC))
    uc.mem_write(sp + 8, b"".join(struct.pack(">I", 0x5E000000 + k) for k in range(64)))   # the same stack words in every run
    for k, v in enumerate(DREGS):
        uc.reg_write(UC_M68K_REG_D0 + k, v)
    for k, v in enumerate(AREGS):
        uc.reg_write(UC_M68K_REG_A0 + k, v)
    uc.reg_write(UC_M68K_REG_A7, sp)
    seen["frame"] = sp
    seen["stack_above"] = bytes(uc.mem_read(sp + 8, 256))
    try:
        uc.emu_start(DEFAULT_HANDLER, 0, count=run_limit)
    finally:
        for h in (h1, h2, h3):
            uc.hook_del(h)
    seen["uart"] = bytes(seen["uart"])
    return seen


def record(m) -> list[int]:
    try:
        return list(struct.unpack(">88I", bytes(m.uc.mem_read(FAULT_RAM, 88 * 4))))
    except Exception:                                   # noqa: BLE001  (a page nothing has touched is not mapped: all zeros)
        return [0] * 88


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("control", type=pathlib.Path)
    p.add_argument("build", type=pathlib.Path)
    p.add_argument("--frames", type=int, default=3)
    p.add_argument("--limit", type=int, default=120_000_000)
    a = p.parse_args()

    print(f"CONTROL {a.control.name}: boot to {a.frames} frames, then an injected exception")
    mc, fc, nc, stop = boot(main_os(a.control), a.frames, a.limit)
    print(f"  booted {fc} frame(s) in {nc:,} instructions (stop {stop!r})")
    before_c = record(mc)
    sc = inject(mc)
    print(f"BUILD {a.build.name}: the same")
    mb, fb, nb, stop = boot(main_os(a.build), a.frames, a.limit)
    print(f"  booted {fb} frame(s) in {nb:,} instructions (stop {stop!r})")
    before_b = record(mb)
    sb = inject(mb)

    check("both booted past the same milestone (at least one composed frame each)", fc >= a.frames and fb >= a.frames, f"{fc} / {fb} frames")
    check("the stock reporter is reached and runs to its halt in the control", sc["reporter"] and sc["halt"])
    check("... and in the build with the hook (its first instructions replayed, then stock's own)", sb["reporter"] and sb["halt"])
    check("the reporter drew something (the control's screen output is not empty)", len(sc["uart"]) > 40, f"{len(sc['uart'])} bytes")
    check("the build's screen output is byte for byte the control's", sb["uart"] == sc["uart"], f"{len(sb['uart'])} / {len(sc['uart'])} bytes")
    raw = sb["uart"]
    first = raw.index(0x50) if 0x50 in raw else 0                          # every character goes out after a 'P' command byte
    text = bytes(b for b in raw[first + 1::2] if 32 <= b < 127).decode("ascii", "replace")
    check("the screen text names the exception, the vector and the PC", "EXCEPTION" in text and "V04" in text and "400D1234" in text, text[:70])

    r = record(mb)
    check("the build's record: magic, count 1, the running TCB, the frame address",
          r[0] == MAGIC and r[1] == 1 and r[3] == struct.unpack(">I", bytes(mb.uc.mem_read(0x4664BCDC, 4)))[0] and r[4] == sb["frame"],
          f"magic {r[0]:#x} count {r[1]} frame {r[4]:#x}")
    check("... the frame as pushed: format / vector / SR and the PC", r[6] == FRAME_LONG0 and r[7] == FRAME_PC)
    check("... d0, d1, a0, a1 as the default handler saved them", r[8:12] == [DREGS[0], DREGS[1], AREGS[0], AREGS[1]], str([hex(x) for x in r[8:12]]))
    check("... d2..d7 and a2..a6 as they were when the fault came", r[12:18] == DREGS[2:8] and r[18:23] == AREGS[2:7], str([hex(x) for x in r[12:23]]))
    check("... the 64 stack words above the frame", struct.pack(">64I", *r[24:88]) == sb["stack_above"][:256], "")
    check("... the SP at the hook's entry is below the frame (the handler's pushes)", r[5] < r[4] and r[4] - r[5] <= 0x100, f"{r[5]:#x}")
    check("control: the control's block is untouched by its fault", record(mc) == before_c and record(mc)[0] != MAGIC)
    check("control: the build's block had no record before the fault", before_b[0] != MAGIC)

    sb2 = inject(mb)
    r2 = record(mb)
    check("a second fault: count 2 and the new frame recorded", r2[1] == 2 and r2[4] == sb2["frame"] and sb2["halt"], f"count {r2[1]}")
    print(f"\n{len(failures)} failure(s): {failures}" if failures else "\nall checks pass")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
