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
INFO's capabilities (31 booted as a guest, 29 not: bit 4 LOG; + 32, SIDECAR, with Wishes' own identity engine, MT_SV_OWN,
since 2026-12-13), then FORGET of empty slot HL_SLOT: status 0, one entry
in the recorder's sector (FORGET, the slot, the request's seq, who 2 when booted as a guest else 3, number 3, the
header empty before, the head's build id or 0 without a head), written before the slot's header sector, and LOG part 0
= the sector's first 128 B.

The guest-size limits (2026-12-12, stage 1 1.1.0; the User: a later change of them needs only a new stage 1): BEGIN2 in
the receiver checks a v2 slot against the limits of the stage 1 that booted it, its services entry MT_SV_LIMITS
(csrc/mtdata/services.h struct mt_sv_limits, read by s1.h mt1_lim_get), else the compiled ones (s1.h MT1_IMG_MAX:
5 MiB since stage 1 1.3.0, the User 2026-12-27; 4 MiB until 1.2.x). On one machine, a BEGIN2 of an image of RAISED - 512
B (RAISED = MT1_IMG_MAX + 1 MiB: over the compiled bound) and one of exactly MT1_IMG_MAX, under each services area:

  lim:none     no table (zeros, as with no stage 1): RAISED - 512 refused (status 1, ROOM 2), MT1_IMG_MAX taken
  lim:v10      a table of services 1.0 (16 entries, no MT_SV_LIMITS; a stage 1 1.0.x): the same
  lim:raised   services 1.1, the record's img_max RAISED: RAISED - 512 taken, MT1_IMG_MAX taken
  lim:badcheck the same record with its check word wrong: the compiled limits (refused, taken)
  lim:toobig   a record whose img_max is over 16 MiB (s1.h MT1_LIM_CAP, a bound against nonsense): the compiled limits
  lim:old      stage 1 1.1..1.2.x's record (img_max 4 MiB, rooms 3 MiB - 64 KiB - 512): both refused (a guest of this
               tree under the stage 1 the DN2 had before 1.3.0 keeps that stage 1's 4 MiB)
  lim:real     this tree's own services chunk (dnfw.mods.multitone SPEC sv), its record's img_max set to RAISED (check
               word and chunk CRC redone): RAISED - 512 taken (the reader reads the real layout)
  lim:real112  the same chunk as built (img_max MT1_IMG_MAX): RAISED - 512 refused, MT1_IMG_MAX taken

RESTART (7D 03 command 10; Wishes 2.0.1, scripts/emu_mt_restart.py) in Wishes' receiver, on a machine of its own (booted
as a guest, REMOTE CONTROL ON, this tree's services chunk): an INFO's root read runs with rx_busy 1 (read at stock's
block read: the state the busy case sets); wait, busy, held (ERASE MOD DATA's lock), opened (BEGIN2 of slot 5, then its
END) as emu_mt_restart.py says; then RESTART after that install's END, and after lamp writes (two lamps of one id
through the sample link, 7D 01 BEGIN / WRITE / END, each END status 0): each time the pass after 200 ms resets.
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

SV_AT, SV_BODY = 0x47EF0000, 24                  # services.h MT_SV_AT, MT_SV_BODY
LIM_MAGIC, LIM_WORDS, LIM_ENTRY = 0x4D544C4D, 16, 16   # 'MTLM', MT_SV_LIM_WORDS, MT_SV_LIMITS
def _compiled() -> tuple[int, int]:
    """s1.h MT1_IMG_MAX and MT1_V2_ROOM, the compiled values (dnfw.multitone.guestfit reads the headers)"""
    from dnfw.multitone import guestfit
    L = guestfit.limits()
    return L["MT1_IMG_MAX"], L["MT1_V2_ROOM"]


IMG_MAX, V2_ROOM = _compiled()                   # 5 MiB and 2 MiB - 64 KiB - 512 since stage 1 1.3.0
RAISED = IMG_MAX + 0x100000                      # a raised img_max a later stage 1 could publish
OLD = (0x400000, 0x2F0000 - 512, 0x2F0000 - 512)   # stage 1 1.1..1.2.x's record (img_max 4 MiB): the DN2 before 1.3.0
LIM_SLOT, BEGIN2, ROOM2 = 5, 8, 11 << 8 | 2      # BEGIN2's refusal: fgsites.h MT_RX_WHY(MT_RX_ROOM, 2)
LIM_CASES = {  # name: (services_area's spec, RAISED - 512 taken, IMG_MAX taken)
    "none": (None, False, True),
    "v10": ((1, 0, None), False, True),
    "raised": ((1, 1, (RAISED, V2_ROOM, V2_ROOM)), True, True),
    "badcheck": ((1, 1, (RAISED, V2_ROOM, V2_ROOM), 1), False, True),
    "toobig": ((1, 1, (0x2000000, V2_ROOM, V2_ROOM)), False, True),   # over s1.h MT1_LIM_CAP (16 MiB)
    "old": ((1, 1, OLD), False, False),           # a guest of this tree under stage 1 1.2.x: its 4 MiB, not 5
    "real": ("real", True, True),
    "real112": ("real112", False, True),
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


def own_engine() -> bool:
    """2026-12-13: a Wishes with its own sample identity engine (dnfw.waverider.cpage SV_OWN, MT_SV_OWN: no svneed.c's
    mt_sv_need linked): guestrx.c then always offers SIDECAR (INFO capability bit 5)"""
    syms = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    return "mt_sv_need" not in syms


def hdrlog(name: str, mt, disk, booted: bool, build: int) -> None:
    """the recorder in Wishes' receiver: FORGET of an empty slot recorded first, then the header zeroed; LOG"""
    import mt_cli
    want_caps = (31 if booted else 29) | (32 if own_engine() else 0)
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
    check(f"{name}: INFO capabilities {want_caps}; FORGET {HL_SLOT} (empty): 0, recorded first (the "
          "recorder's sector, then the header's), one entry: FORGET, its seq, who "
          f"{2 if booted else 3}, number 3, header empty before, build {build:#010x}; LOG 0 = the sector's first 128 B",
          caps == want_caps and f.get("status") == 0
          and writes == [("W", HL_SECTOR), ("W", 0x4D8000 + HL_SLOT * PART)] and log["valid"] and log["next"] == 1
          and got == exp and lg.get("status") == 0 and lg.get("data") == disk.s.get(HL_SECTOR, b"")[:128],
          f"{caps} {f.get('status')} {writes} {got} vs {exp} LOG {lg.get('status')}")


def services_area(spec: tuple | None) -> bytes:
    """the services chunk's front at SV_AT for SPEC = (major, minor, (img_max, v2_room, v1_room) or None[, a value
    XORed into the check word]); None: zeros. The entries other than MT_SV_LIMITS point at a word of code after it"""
    if spec is None:
        return bytes(0x200)
    if spec in ("real", "real112"):
        return real_services(RAISED if spec == "real" else None)
    major, minor, lim, *bad = spec
    count = LIM_ENTRY + 1 if lim else LIM_ENTRY
    rec_at = SV_AT + SV_BODY + 8 * count
    code = rec_at + (4 * LIM_WORDS if lim else 0)
    ents = [(rec_at, 1) if k == LIM_ENTRY else (code, 1) for k in range(count)]
    rec = b""
    if lim:
        words = [LIM_MAGIC, 1 << 16, 4 * LIM_WORDS, *lim] + [0] * (LIM_WORDS - 7)
        x = 0
        for w in words:
            x ^= w
        rec = struct.pack(f">{LIM_WORDS}I", *words, (x ^ 0xFFFFFFFF) ^ (bad[0] if bad else 0))
    body = b"".join(struct.pack(">2I", *e) for e in ents) + rec + struct.pack(">I", 0x4E754E75)  # (rts, rts)
    crc = zlib.crc32(body)
    return struct.pack(">6I", 0x4D545356, major << 16 | minor, count, SV_BODY + len(body), crc, 0x010100) + body


def real_services(img_max: int | None) -> bytes:
    """this tree's services chunk (gen_multitone_code.py's), its limits record's img_max set to IMG_MAX when given"""
    from dnfw.mods import multitone as M
    sv = bytearray(bytes.fromhex(M.SPEC["sv"]["code"]))
    count = struct.unpack_from(">I", sv, 8)[0]
    at = struct.unpack_from(">I", sv, SV_BODY + 8 * LIM_ENTRY)[0] - SV_AT
    if img_max is not None:
        struct.pack_into(">I", sv, at + 12, img_max)
        words = struct.unpack_from(f">{LIM_WORDS - 1}I", sv, at)
        x = 0
        for w in words:
            x ^= w
        struct.pack_into(">I", sv, at + 4 * (LIM_WORDS - 1), x ^ 0xFFFFFFFF)
        struct.pack_into(">I", sv, 16, zlib.crc32(bytes(sv[SV_BODY:])))
    assert count == LIM_ENTRY + 1 and struct.unpack_from(">I", sv, at)[0] == LIM_MAGIC, "not services 1.1"
    return bytes(sv)


def begin2_args(img_len: int) -> bytes:
    """BEGIN2's args for slot LIM_SLOT: an image of IMG_LEN B, one 512-byte range at the container's start"""
    total = ((img_len + 511) & ~511) + 512
    return (struct.pack(">4I", LIM_SLOT, total, 0, 0x0112) + bytes(32) + struct.pack(">3I", img_len, 0, 1)
            + struct.pack(">3I", 0, 512, 0x12345678) + bytes(12 * 3) + struct.pack(">I", 0xFFFFFFFF) + bytes(32))


def limits(a, bdir: pathlib.Path) -> None:
    """the guest-size limits (the docstring's lim:CASE): BEGIN2's verdicts under each services area"""
    import emu_erase as E
    from emu_multitone_rx import mt_decode, mt_request
    from emulib.machine import SNAP
    disk = E.Disk()
    machine, st = E.harness(argparse.Namespace(build=str(bdir), snapshot=a.snapshot or SNAP), disk)
    seq = [0x600]

    def begin2(img_len: int) -> tuple:
        seq[0] += 1
        got = [d for d in (mt_decode(r) for r in send(machine, mt_request(seq[0], BEGIN2, begin2_args(img_len)))) if d]
        r = got[0] if len(got) == 1 and got[0].get("seq") == seq[0] else {}
        d = r.get("data", b"")
        return r.get("status"), struct.unpack_from(">I", d, 0)[0] if len(d) >= 4 else None
    for name, (spec, taken, max_taken) in LIM_CASES.items():
        machine.write(SV_AT, services_area(spec))
        machine.flush()
        big, mx = begin2(RAISED - 512), begin2(IMG_MAX)
        report["lim:" + name] = {"raised-512": big, "img_max": mx, "errors": st.get("errors")}
        want_big = (0, 0) if taken else (1, ROOM2)
        want_mx = (0, 0) if max_taken else (1, ROOM2)
        check(f"lim:{name}: BEGIN2 of {RAISED - 512:#x} B {'taken' if taken else 'refused (status 1, ROOM 2)'}; "
              f"{IMG_MAX:#x} B {'taken' if max_taken else 'refused (status 1, ROOM 2)'}",
              big == want_big and mx == want_mx and not st.get("errors"), f"{big} {mx} {st.get('errors')}")


def restart(a, bdir: pathlib.Path) -> None:
    """RESTART in Wishes' receiver (the docstring's last paragraph; scripts/emu_mt_restart.py)"""
    import emu_erase as E
    import emu_mt_restart as MR
    from emu_multitone_rx import mt_decode, mt_request
    from emu_safemode_rpc import pack7, unpack7
    from emulib.machine import SNAP
    from unicorn import UC_HOOK_CODE
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    disk = E.Disk()
    machine, st = E.harness(argparse.Namespace(build=str(bdir), snapshot=a.snapshot or SNAP), disk)
    uc = machine.uc
    machine.write(STATE_AT, struct.pack(">I", 1))
    machine.write(MT_LOAD, struct.pack(">4I", MAGIC_HEAD, 0x12345678, STATE_AT, HEAD_EARLY))
    machine.write(SV_AT, services_area("real112"))
    machine.write(lay["set_remote"], b"\x01")             # REMOTE CONTROL ON (u8)
    machine.flush()
    seq = [0x800]

    def mt(cmd: int, args: bytes = b"") -> dict:
        seq[0] += 1
        got = [d for d in (mt_decode(r) for r in send(machine, mt_request(seq[0], cmd, args))) if d]
        return got[0] if len(got) == 1 and got[0].get("seq") == seq[0] else {}

    busy_at_read: list[int] = []

    def at_read(uc_, address, size, user):
        busy_at_read.append(struct.unpack(">I", machine.read(lay["rx_busy"], 4))[0])
    h = uc.hook_add(UC_HOOK_CODE, at_read, begin=E.BLK_READ, end=E.BLK_READ)
    machine.flush()
    info = mt(INFO)
    uc.hook_del(h)
    machine.flush()
    check("restart: an INFO's root read (stock's block read) runs with rx_busy 1, the state the busy case sets",
          info.get("status") == 0 and bool(busy_at_read) and all(v == 1 for v in busy_at_read),
          f"status {info.get('status')}, rx_busy at the reads {busy_at_read}")

    def poll() -> None:
        E.guest_call(machine, lay["mt_rx_poll"], limit=200_000_000)

    def lock(v: int) -> None:
        machine.write(lay["smp_er_lock"], struct.pack(">i", v))

    rs = MR.Restart(machine, lay, mt, poll, check, "restart:")
    rs.run(lambda: lock(1), lambda: lock(0), "ERASE MOD DATA's lock",
           lambda: mt(BEGIN2, begin2_args(IMG_MAX)).get("status"), lambda: mt(4), "BEGIN2 of slot 5")
    rs.after("an install's END (BEGIN2 of slot 5, END with nothing sent: refused, the install closed)")

    def sx(cmd: int, payload: bytes = b"") -> int | None:   # the sample link (7D 01), as scripts/emu_lamps.py sends it
        msg = bytes([0xF0, 0, 0x20, 0x3C, 0x7D, 1]) + pack7(struct.pack(">HB", 7, cmd) + payload) + b"\xF7"
        got = send(machine, msg)
        return unpack7(got[-1][6:-1])[3] if got else None

    from dnfw.waverider import lamp as L
    from dnfw.waverider import loader as LD

    def lamp(name: str, code: list[int]) -> bytes:
        r = [LD.UNIT_MAGIC, 230, LD.POOL_DM, len(code), 0, sum(code) & 0xFFFFFFFF, 0, 0] + code
        return L.pack(L.Lamp(id="RESTART", name=name, base_key=0x12345678, entries=(L.unit_entry(r, 0),)))

    def adler(b: bytes) -> int:
        x, y = 1, 0
        for c in b:
            x = (x + c) % 65521
            y = (y + x) % 65521
        return y << 16 | x

    machine.write(lay["smp_lib_state"], bytes(4))
    sx(16)
    ends = []
    for name, code in (("RSOLD", [1, 2, 3]), ("RSNEW", [4, 5, 6, 7])):
        f = lamp(name, code)
        b = sx(18, struct.pack("<IBBI", len(f), L.FMT, 0, 0) + name.encode())
        w = [sx(19, struct.pack("<I", o) + f[o:o + 300]) for o in range(0, len(f), 300)]
        ends.append((b, set(w), sx(20, struct.pack("<I", adler(f)))))
    report["restart:lamps"] = {"sends": [[x[0], sorted(x[1]), x[2]] for x in ends], "errors": st.get("errors")}
    check("restart: two lamps of one id sent through the sample link (BEGIN, WRITE, END: each status 0)",
          all(x == (0, {0}, 0) for x in ends) and not st.get("errors"), json.dumps(report["restart:lamps"]))
    rs.after("lamp writes (two lamps of one id: the newer replaces the older at its END)")
    report["restart"] = rs.record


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
    limits(a, bdir)
    restart(a, bdir)
    report["ok"] = not failures
    if a.json:
        a.json.write_text(json.dumps(report, indent=1, default=str))
    print(("PASS" if not failures else f"FAIL: {len(failures)} check(s)") + " emu_mt_route", flush=True)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
