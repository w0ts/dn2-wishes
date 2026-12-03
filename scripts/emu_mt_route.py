"""ROUTE (7D 03 command 9) in the Wishes guest's receiver (csrc/multitone/guestrx.c), in the ColdFire emulator: the jump
(the root's MT1_ROOT_NOBS) is taken only under a stage 1 that decides early (nobs2 B2, docs/design/multitone/nobs2.md
2.7 and 9). Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DT2_SECTIONS = stock 1.12's sections)
    python scripts/emu_mt_route.py WISHES.syx --work DIR [--json OUT]

The Wishes build is put into stock 1.12's UI snapshot as scripts/emu_erase.py puts it (its MAIN OS, its runtime chunks;
the +Drive a Python card behind stock's block driver), and the SysEx router is called with each 7D 03 message, as the
MIDI task calls it. What the receiver reads of stage 1 is the kernel's head at MT_LOAD (mt.h struct mt_head: magic
'MTKT', build id, the state pointer, the capabilities) and the state it points to (why 1: this firmware booted as its
guest); each case writes them there:

  none        no kernel head (Wishes flashed as the OS): ROUTE 1 status 5, nothing written; ROUTE 0 status 0
  f2c324b1    the head of stage 1 f2c324b1 (build id 0xC88150EA, no capability): ROUTE 1 status 5, nothing written
  notbooted   ba801720's head, its state's why 0 (not booted by the kernel): ROUTE 1 status 5
  ba801720    the head of stage 1 ba801720, in the DN2's flash (build id 0x09A66287, before MT_HEAD_EARLY): ROUTE 1
              status 0, the root written with flags 1 (INFO word 11 = 1, the root's sector: MTRO, its CRC); ROUTE 0
              status 0, flags 0 again
  capbit      an unknown build id with MT_HEAD_EARLY (stage 1 built since 2026-11-29): ROUTE 1 status 0, flags 1

The slot-header recorder in Wishes' receiver (the User, 2026-11-30; csrc/multitone/hlrec.h), in each case after ROUTE:
INFO's capabilities (31 booted as a guest, 29 not: bit 4 LOG), then FORGET of empty slot HL_SLOT: status 0, one entry
in the recorder's sector (FORGET, the slot, the request's seq, who 2 when booted as a guest else 3, number 3, the
header empty before, the head's build id or 0 without a head), written before the slot's header sector, and LOG part 0
= the sector's first 128 B.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

MT_LOAD = 0x47F00000                             # mt.h MT_LOAD: the kernel's head
STATE_AT = 0x47F0E000                            # where the fake kernel state is put (inside the kernel's RAM)
MAGIC_HEAD = 0x4D544B54                          # 'MTKT'
HEAD_EARLY = 0x1                                 # mt.h MT_HEAD_EARLY
ROOT_SECTOR, ROOT_MAGIC = 0x4D8000, 0x4D54524F
INFO, ROUTE, FORGET, LOG = 1, 9, 6, 15
HL_SECTOR, HL_SLOT, PART = 0x4D80E0, 7, 0x4000
NOT_EARLY = 5
CASES = {  # name: (head present, build id, capabilities, state why, ROUTE 1 taken)
    "none": (False, 0, 0, 0, False),
    "f2c324b1": (True, 0xC88150EA, 0, 1, False),
    "notbooted": (True, 0x09A66287, 0, 0, False),
    "ba801720": (True, 0x09A66287, 0, 1, True),
    "capbit": (True, 0x12345678, HEAD_EARLY, 1, True),
}

failures: list[str] = []
report: dict = {"checks": {}}


def check(name: str, ok: bool, detail: str = "") -> None:
    report["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def build_dir(syx: pathlib.Path, work: pathlib.Path) -> pathlib.Path:
    """WORK/build/section_3_MAIN_OS.bin: the build's MAIN OS, as emu_erase.py's --build reads it"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    d = work / "build"
    d.mkdir(parents=True, exist_ok=True)
    (d / "section_3_MAIN_OS.bin").write_bytes(load(read_image(syx)).container.find(3).unpack())
    return d


def send(machine, msg: bytes) -> list[bytes]:
    """MSG through the SysEx router (source 2, USB) -> what stock's sender sent"""
    import emu_erase as E
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    uc = machine.uc
    sent: list[bytes] = []

    def at_sender(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        b, n, _ab, _port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        sent.append(bytes(uc.mem_read(b, n)))
    h = uc.hook_add(UC_HOOK_CODE, at_sender, begin=E.SYSEX_SENDER, end=E.SYSEX_SENDER)
    buf = E.SENTINEL + 0x1000
    machine.write(buf, msg)
    try:
        E.guest_call(machine, E.SYSEX_ROUTER, buf, len(msg), 2, limit=200_000_000)
    finally:
        uc.hook_del(h)
    return sent


def hdrlog(name: str, mt, disk, booted: bool, build: int) -> None:
    """the recorder in Wishes' receiver: FORGET of an empty slot recorded first, then the header zeroed; LOG"""
    import mt_cli
    d = mt(INFO).get("data", b"")
    caps = struct.unpack_from(">I", d, 48)[0] if len(d) >= 52 else None
    w0 = len(disk.log)
    f = mt(FORGET, struct.pack(">I", HL_SLOT))
    writes = [(x[0], x[1]) for x in disk.log[w0:] if x[0] == "W"]
    log = mt_cli.hdrlog_parse(disk.s.get(HL_SECTOR, bytes(512)))
    e = log["entries"][-1] if log["entries"] else {}
    lg = mt(LOG, struct.pack(">I", 0))
    rec = {"caps": caps, "forget": f.get("status"), "writes": writes, "log": log, "log0": lg.get("status")}
    report[name + ":hdrlog"] = rec
    got = (e.get("op"), e.get("slot"), e.get("req_seq"), e.get("who"), e.get("number"), e.get("was_valid"),
           e.get("build"))
    exp = ("FORGET", HL_SLOT, f.get("seq"), "Wishes (guest)" if booted else "Wishes (OS)", 3, False, build)
    check(f"{name}: INFO capabilities {31 if booted else 29}; FORGET {HL_SLOT} (empty): 0, recorded first (the "
          "recorder's sector, then the header's), one entry: FORGET, its seq, who "
          f"{2 if booted else 3}, number 3, header empty before, build {build:#010x}; LOG 0 = the sector's first 128 B",
          caps == (31 if booted else 29) and f.get("status") == 0
          and writes == [("W", HL_SECTOR), ("W", 0x4D8000 + HL_SLOT * PART)] and log["valid"] and log["next"] == 1
          and got == exp and lg.get("status") == 0 and lg.get("data") == disk.s.get(HL_SECTOR, b"")[:128],
          f"{caps} {f.get('status')} {writes} {got} vs {exp} LOG {lg.get('status')}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("guest", type=pathlib.Path, help="the Wishes build (.syx)")
    ap.add_argument("--work", type=pathlib.Path, required=True)
    ap.add_argument("--snapshot", default=None)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    import emu_erase as E
    from emu_multitone_rx import mt_decode, mt_request
    from emulib.machine import SNAP
    bdir = build_dir(a.guest, a.work)
    seq = [0x200]
    for name, (head, build, caps, why, taken) in CASES.items():
        disk = E.Disk()
        ns = argparse.Namespace(build=str(bdir), snapshot=a.snapshot or SNAP)
        machine, st = E.harness(ns, disk)
        if head:
            machine.write(STATE_AT, struct.pack(">I", why))
            machine.write(MT_LOAD, struct.pack(">4I", MAGIC_HEAD, build, STATE_AT, caps))
        else:
            machine.write(MT_LOAD, bytes(16))
        machine.flush()

        def mt(cmd: int, args: bytes = b"") -> dict:
            seq[0] += 1
            got = [d for d in (mt_decode(r) for r in send(machine, mt_request(seq[0], cmd, args))) if d]
            return got[0] if len(got) == 1 and got[0].get("seq") == seq[0] else {}

        def flags() -> int | None:
            d = mt(INFO).get("data", b"")
            return struct.unpack_from(">I", d, 44)[0] if len(d) >= 48 else None

        w0 = len([x for x in disk.log if x[0] == "W"])
        r1 = mt(ROUTE, struct.pack(">I", 1))
        f1 = flags()
        writes1 = [x for x in disk.log if x[0] == "W"][w0:]
        root = disk.s.get(ROOT_SECTOR, bytes(512))
        r0 = mt(ROUTE, struct.pack(">I", 0))
        f0 = flags()
        rec = {"route1": r1.get("status"), "flags1": f1, "writes1": [list(x) for x in writes1],
               "route0": r0.get("status"), "flags0": f0, "errors": st.get("errors")}
        report[name] = rec
        if taken:
            m, ver, *_rest, spare, crc = struct.unpack_from(">8I", root)
            good = (r1.get("status") == 0 and f1 == 1 and writes1 == [("W", ROOT_SECTOR, 1)] and m == ROOT_MAGIC
                    and spare == 1 and crc == zlib.crc32(root[:28]))
            what = "ROUTE 1 taken (status 0): the root written once, MTRO, flags 1, its CRC; INFO flags 1"
        else:
            good = r1.get("status") == NOT_EARLY and f1 == 0 and not writes1
            what = "ROUTE 1 refused, status 5 (NOT EARLY), nothing written, INFO flags 0"
        check(f"{name}: {what}; ROUTE 0 status 0, flags 0",
              good and r0.get("status") == 0 and f0 == 0 and not st.get("errors"), json.dumps(rec)[:300])
        hdrlog(name, mt, disk, head and why == 1, build if head else 0)
    report["ok"] = not failures
    if a.json:
        a.json.write_text(json.dumps(report, indent=1, default=str))
    print(("PASS" if not failures else f"FAIL: {len(failures)} check(s)") + " emu_mt_route", flush=True)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
