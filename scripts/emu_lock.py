"""2026-11-27, Multitone's LOCK (7D 03 command 11, docs/design/multitone/lock.md), stage A: stock 1.12's own
protection setters under digikit's ColdFire emulator, on the stock-booted 1.12 UI snapshot (no build of ours).

    DT2_SECTIONS=../sec112 DT2_MAIN_IMG=../sec112/section_3_MAIN_OS.bin DNFW_EMU_FLAGS='{"weakptr": false}' \\
        python -u scripts/emu_lock.py --snapshot SNAP --json OUT

The +Drive is played by Python (emu_erase.py's Disk), every block call logged with its exact byte count (the
bitmap is a 400-byte call: the stub keeps partial sectors, where emu_erase's harness rounds down). The disk starts
with stock's header at sector 0, the bitmap sector 0x800 holding what the snapshot's MmcFs holds, and filler in
stock's store and Multitone's range. For each kind (sound, kit, project) on an occupied item:

- the SET (stock's setter, state 1): returns 1; one write, sector 0x800, 400 bytes, nothing read; the item's bit set
  and no other bit changed; stock's query and its listing predicate answer protected (mask 0x12);
- the SET again: still protected (a SET never flips back); stock's toggle, for contrast, does flip it;
- the SET with state 0: unprotected (mask 0x7e), the same one write;
- a simulated reboot: the RAM bitmap and its valid byte wiped, stock's own boot read (0x4012d594, called by the
  MmcFs constructor) reads sector 0x800 back: the bitmap and every query as before the wipe.
An empty preset is refused by stock's setter (0, nothing written). At the end every sector but 0x800 is byte for
byte as it was.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_erase as E                                           # noqa: E402

MMCFS = 0x4018E0A8                       # the MmcFs singleton's getter -> MmcFs *
WP = 0x4012D888                          # isWriteProtected(fs, project slot)
OCC_PROJECT = 0x4012D802                 # project slot occupied (fs, slot)
SET_SOUND, TOGGLE_SOUND = 0x4012EA46, 0x4012EAFA    # (fs, id, state) / (fs, id)
SET_KIT, TOGGLE_KIT = 0x4013132E, 0x401313E4
SET_PROJECT = 0x4012EB5C
BITMAP_LOAD = 0x4012D594                 # (fs): sector 0x800, 400 B -> fs+0x1de79, valid byte = read ok
BANK_SOUND, BANK_KIT = 0x400ECA5E, 0x400EE006       # (bank): 1 when an occupied item of the bank is protected
VT_SOUND_PROT, VT_SOUND_OCC, VT_KIT_OCC, VT_KIT_PROT = 8, 16, 84, 132
VALID, BITMAP, BITMAP_LEN = 0x1DE78, 0x1DE79, 400
BASE = {"project": 0x1DE79, "sound": 0x1DE89, "kit": 0x1DF89}
COUNT = {"project": 128, "sound": 2048, "kit": 1024}
PER_BANK = {"sound": 256, "kit": 128}
SECTOR = 0x800
DEVICE = 48_340_992

failures: list[str] = []
report: dict = {"checks": {}, "facts": {}}


def check(name: str, ok: bool, detail: str = "") -> None:
    report["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def stub_driver(machine, disk: E.Disk, log: list) -> None:
    """stock's block read/write/TRIM entries -> Python, partial sectors kept (byte counts logged)"""
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    uc = machine.uc

    def blk(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        uc.mem_write(E.RESULT, bytes(4))
        if address == E.BLK_TRIM:
            s, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            log.append(("T", s, n))
            disk.trim(s, n)
            return
        s, nbytes, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        n = (nbytes + 511) // 512
        if address == E.BLK_READ:
            log.append(("R", s, nbytes))
            uc.mem_write(buf, b"".join(disk.get(s + k) for k in range(n))[:nbytes])
        else:
            log.append(("W", s, nbytes))
            data = bytes(uc.mem_read(buf, nbytes)).ljust(n * 512, b"\0")    # the tail: see lock.md (unverified)
            for k in range(n):
                disk.put(s + k, data[512 * k:512 * k + 512])
    machine.write(E.RESULT, bytes(4))
    for va in (E.BLK_READ, E.BLK_WRITE, E.BLK_TRIM):
        machine.write(va, bytes.fromhex("2039") + struct.pack(">I", E.RESULT) + bytes.fromhex("4e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    machine.write(E.BLK_READY, struct.pack(">I", 1))
    machine.write(E.BLK_SECTORS, struct.pack(">I", disk.dev))
    machine.flush()


class Fs:
    """stock's MmcFs, called in the paused machine"""

    def __init__(self, machine) -> None:
        self.m = machine
        self.fs = E.guest_call(machine, MMCFS)

    def call(self, fn: int, *args: int) -> int:
        return E.guest_call(self.m, fn, *args) & 0xFF

    def vt(self, off: int, idx: int) -> int:
        return self.call(self.m.long(self.m.long(self.fs) + off), self.fs, idx)

    def bitmap(self) -> bytes:
        return bytes(self.m.read(self.fs + BITMAP, BITMAP_LEN))

    def bit(self, kind: str, idx: int) -> int:
        return self.m.read(self.fs + BASE[kind] + idx // 8, 1)[0] >> (idx & 7) & 1

    def occupied(self, kind: str, idx: int) -> int:
        if kind == "project":
            return self.call(OCC_PROJECT, self.fs, idx)
        return self.vt(VT_SOUND_OCC if kind == "sound" else VT_KIT_OCC, idx)

    def query(self, kind: str, idx: int) -> int:
        if kind == "project":
            return self.call(WP, self.fs, idx)
        return self.vt(VT_SOUND_PROT if kind == "sound" else VT_KIT_PROT, idx)

    def mask(self, kind: str, idx: int) -> int:
        """the permission mask stock's listing gives the item (0x400eb926 / 0x400ed45a / 0x400eea08's tests)"""
        prot = self.query(kind, idx) if kind == "project" else (self.occupied(kind, idx) and self.query(kind, idx))
        return 0x12 if prot else 0x7E

    def set(self, kind: str, idx: int, state: int) -> int:
        fn = {"sound": SET_SOUND, "kit": SET_KIT, "project": SET_PROJECT}[kind]
        return self.call(fn, self.fs, idx, state)


def bit_diff(a: bytes, b: bytes) -> list[int]:
    return [8 * i + k for i in range(len(a)) for k in range(8) if (a[i] ^ b[i]) >> k & 1]


def run_kind(f: Fs, disk: E.Disk, log: list, kind: str, idx: int) -> None:
    tag = f"{kind} {idx}"
    off = (BASE[kind] - BITMAP) * 8 + idx
    report["facts"][kind] = {"id": idx, "before": f.query(kind, idx), "mask_before": f.mask(kind, idx)}
    for step, state in enumerate((1, 1, 0, 0, 1), 1):
        before, n = f.bitmap(), len(log)
        rv = f.set(kind, idx, state)
        calls, after = log[n:], f.bitmap()
        changed = bit_diff(before, after)
        want = [off] if before != after else []
        check(f"{tag}: step {step}, SET {state} returns 1, one write of sector 0x800 (400 B), nothing read",
              rv == 1 and calls == [("W", SECTOR, BITMAP_LEN)], f"rv {rv}, calls {calls}")
        check(f"{tag}: step {step}, SET {state}: its bit is {state}, no other bit changed, the card's copy is RAM's",
              f.bit(kind, idx) == state and changed == want and disk.get(SECTOR)[:BITMAP_LEN] == after,
              f"bits changed {changed}")
        check(f"{tag}: step {step}, SET {state}: stock's query {state}, listing mask {0x12 if state else 0x7E:#x}",
              f.query(kind, idx) == state and f.mask(kind, idx) == (0x12 if state else 0x7E),
              f"query {f.query(kind, idx)}, mask {f.mask(kind, idx):#x}")
    if kind in PER_BANK:
        bank = idx // PER_BANK[kind]
        report["facts"][kind]["bank_listing_locked"] = f.call(BANK_SOUND if kind == "sound" else BANK_KIT, bank)
        toggle = TOGGLE_SOUND if kind == "sound" else TOGGLE_KIT
        f.call(toggle, f.fs, idx)
        check(f"{tag}: stock's TOGGLE flips it back to 0 (why LOCK never uses it)", f.query(kind, idx) == 0)
        f.set(kind, idx, 1)


def reboot(f: Fs, log: list) -> None:
    kept, valid = f.bitmap(), f.m.read(f.fs + VALID, 1)[0]
    q = {k: f.query(k, report["facts"][k]["id"]) for k in BASE}
    f.m.write(f.fs + BITMAP, bytes(BITMAP_LEN))
    f.m.write(f.fs + VALID, b"\0")
    n = len(log)
    rv = f.call(BITMAP_LOAD, f.fs)
    q2 = {k: f.query(k, report["facts"][k]["id"]) for k in BASE}
    check("reboot: stock's boot read reads sector 0x800 (400 B) once and nothing else",
          rv == 1 and log[n:] == [("R", SECTOR, BITMAP_LEN)], f"rv {rv}, calls {log[n:]}")
    check("reboot: the bitmap, its valid byte and every query as before the wipe",
          f.bitmap() == kept and f.m.read(f.fs + VALID, 1)[0] == valid == 1 and q == q2, f"{q} -> {q2}")


def first(f: Fs, kind: str, want: int, start: int = 0) -> int | None:
    for i in range(start, COUNT[kind]):
        if f.occupied(kind, i) == want:
            return i
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    from emulib.machine import Machine
    machine = Machine(a.snapshot)
    disk, log = E.Disk(DEVICE), []
    stub_driver(machine, disk, log)
    f = Fs(machine)
    report["facts"]["mmcfs"] = hex(f.fs)
    check("MmcFs: the bitmap is valid in the snapshot", f.m.read(f.fs + VALID, 1)[0] == 1)
    disk.put(0, struct.pack(">II", 0xBEEFBACE, 0).ljust(512, b"\0"))
    disk.put(SECTOR, f.bitmap().ljust(512, b"\0"))
    for s in (1, 0x7FF, 0x801, 0x1000, 0x2000, 0x58000, 0x457FFF, 0x4D8000, 0x4D8001, 0x5D8000, 0x5FFD00):
        disk.put(s, bytes((s * 7 + k) & 0xFF for k in range(512)))
    start = {s: disk.get(s) for s in disk.s}
    occ = {k: [i for i in range(COUNT[k]) if f.occupied(k, i)] for k in BASE}
    prot = {k: [i for i in occ[k] if f.query(k, i)] for k in BASE}
    report["facts"]["occupied"] = {k: len(v) for k, v in occ.items()}
    report["facts"]["protected"] = {k: len(v) for k, v in prot.items()}
    print("  occupied", report["facts"]["occupied"], "protected", report["facts"]["protected"], flush=True)
    if not occ["project"]:                     # none in the snapshot: slot 3 marked occupied in RAM (stated)
        f.m.write(f.fs + 10 + 28 * 3, b"\x01")
        report["facts"]["project_poked"] = 3
        occ["project"] = [3]
    for kind in ("sound", "kit", "project"):
        unl = [i for i in occ[kind] if i not in prot[kind]]
        run_kind(f, disk, log, kind, (unl or occ[kind])[0])
    empty = first(f, "sound", 0)
    if empty is not None:
        n, before = len(log), f.bitmap()
        rv = f.set("sound", empty, 1)
        check(f"sound {empty} (empty): stock's SET refuses (0), nothing written, no bit changed",
              rv == 0 and log[n:] == [] and f.bitmap() == before, f"rv {rv}, calls {log[n:]}")
    # the name test stock's setters make before a lock (fs+8 vtable +68 / fs+12 vtable +56: 1 = the name is empty)
    nameless = {k: [E.guest_call(machine, machine.long(machine.long(f.fs + o) + v), f.fs + o, i) & 0xFF
                    for i in (first(f, k, 1), first(f, k, 0))] for k, o, v in (("sound", 8, 68), ("kit", 12, 56))}
    report["facts"]["nameless_occupied_empty"] = nameless
    check("stock's name test: an occupied factory item has a name, an empty slot none",
          all(v == [0, 1] for v in nameless.values()), str(nameless))
    reboot(f, log)
    other = [s for s in set(start) | set(disk.s) if s != SECTOR and disk.get(s) != start.get(s, bytes(512))]
    writes = sorted({(op, s) for op, s, _ in log if op != "R"})
    check("the card: only sector 0x800 was ever written, nothing trimmed, every other sector as it was",
          not other and writes == [("W", SECTOR)], f"other {other[:5]}, writes {writes}")
    faults = E.faults(machine)
    check("no fault", not faults, str(faults[:3]))
    report["failures"] = failures
    Path(a.json).write_text(json.dumps(report, indent=1))
    print("PASS" if not failures else f"FAIL ({len(failures)})", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
