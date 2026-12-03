"""Multitone stage 1's stock 1.12 as a member of the shared data rule (csrc/multitone/s1member.c; the shared-data
plan's section 14), on stock 1.12's own project settings loader and saver, in the ColdFire emulator. Emulator only.

    (in the dn2mk2-bench container, DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_multitone_member.py STAGE1.syx --case stamp|keep|stop [--json OUT]

The stock 1.12 UI snapshot (ui1200M) with STAGE1's kernel chunk copied to its load address (the loader's job) and
stage 1's two settings edits applied over stock's bytes (0x400df58c -> jmp mt1_ps_load_stub, 0x400df89e -> jmp
mt1_ps_save_stub, as dnfw.mods.multitone MEMBER_EDITS writes them). mt1_mem.member is what mt1_late leaves: 1 on every
boot but STOP held, 0 on a STOP boot (emu_multitone_s1.py --case stop proves mt1_late sets it so). Stock's own loader
0x400df050(live, stored, 0) and saver 0x400df6de(stored, live, 0) are entered directly (emu_wishes_items.py's way);
the UI loop's work is mt1_member_poll, called as mt1_poll calls it. The +Drive is played by Python at stock's block
driver's entries (emu_erase.py's way): every sector read and written is logged.

  stamp  a stock project (no link): LOAD, SAVE -> the stored settings equal stock's own save but for the 14-byte
         link at 544 (version 2); the UI pass files one cell DN2W (kind 5, spelling byte 2) at the link's hash whose
         record is the kernel's section alone: PID (8 B), MADE = LAST = Elektron . DN2 . 1.12 (number 0), USES (the
         live kits' types); a second SAVE, nothing changed: the same link, no cell written
  keep   a project last saved by Wishes 0.72 (a v2 record: section 1 with its PID, MADE and LAST, section 3 with
         Wishes' fields) on the +Drive: LOAD, the UI pass reads its cell, SAVE -> a new cell: section 3 byte for byte,
         PID and MADE kept, LAST = stock 1.12; a project whose cell is missing keeps its link as loaded (unstamped)
  stop   a STOP boot (member 0): LOAD and SAVE of the Wishes project -> the stored settings byte for byte stock's own
         save (the link's place zeros), mt1_member_poll reads and writes nothing; mt112_boot is never reached through
         mt1_member_late, mt112_slot_written writes no slot stamp (mt112_self refuses): no stamp, no check, nothing
         on the +Drive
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

PS_LOAD, PS_SAVE = 0x400DF050, 0x400DF6DE
PS, PS_STORED, PS_LANE = 0x42432A61, 1024, 544
BLK_READ, BLK_WRITE = 0x4012C87A, 0x4012CA60
BLK_READY, BLK_SECTORS = 0x4461C68C, 0x4461C6B0
BUF = 0x47A00000                           # stored settings buffers: in the window (a PLAY / stock boot leaves it free)
RESULT = 0x47A10000
CELL0, CELLS = 0x5D8000, 92160
STOCK_ID = struct.pack(">HHI", 0, 0, 0x010C0000) + b"Elektron".ljust(16, b"\0") + b"DN2".ljust(16, b"\0")
WISH_ID = struct.pack(">HHI", 3, 0, 0x00480000) + b"w0ts".ljust(16, b"\0") + b"Wishes".ljust(16, b"\0")
MEM = ["member", "loads", "saves", "stamps", "kept", "skips", "rec_state", "rec_len", "rec_ver", "gen", "pend_seq",
       "done_seq", "cells_read", "cells_written", "cells_found", "io_fails", "lost", "desc_ok"]

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def kernel_of(build: pathlib.Path):
    """the Multitone kernel chunk (its CodeChunk) of a stage-1 build (emu_multitone_rx.py uses it too; it lived in
    emu_multitone_list.py, removed with the stock-UI list)"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    from dnfw.mods import multitone as M, platform

    sec3 = load(read_image(build)).container.find(3).unpack()
    _, chunks = platform.split(sec3)
    codes = [platform.area.CodeChunk.unpack(d) for c, d in chunks if c == platform.area.CODE]
    return next(c for c in codes if c.load == M.SPEC["load"])


def tlv(fields: list[tuple[int, bytes]]) -> bytes:
    return b"".join(struct.pack(">HH", t, len(v)) + v for t, v in fields)


def untlv(b: bytes) -> dict[int, bytes]:
    out, i = {}, 0
    while i + 4 <= len(b):
        t, n = struct.unpack_from(">HH", b, i)
        out[t] = b[i + 4:i + 4 + n]
        i += 4 + n
    return out


def link14(rec: bytes, version: int) -> bytes:
    from dnfw.wishes import record as R
    h0, h1 = R.hash_of(rec)
    head = 0x5700 | version
    return struct.pack(">7H", head, h0 >> 16, h0 & 0xFFFF, h1 >> 16, h1 & 0xFFFF, len(rec),
                       R._check(h0, h1, len(rec), head))


def cell(rec: bytes, version: int) -> bytes:
    from dnfw.wishes import record as R
    h0, h1 = R.hash_of(rec)
    c = bytearray(512)
    struct.pack_into(">IBBHII", c, 0, 0x444E3257, 1, 5, len(rec), h0, h1)
    c[19] = 2 if version == 2 else 0
    c[20:20 + len(rec)] = rec
    a, b = 1, 0
    for k in range(508):
        a = (a + c[k]) & 0xFFFFFFFF
        b = (b + a) & 0xFFFFFFFF
    struct.pack_into(">I", c, 508, ((b << 16 ^ a) ^ 0x57495348) & 0xFFFFFFFF)
    return bytes(c)


def cell_at(h0: int) -> int:
    return CELL0 + h0 % CELLS


def main() -> int:
    from emu_erase import Disk, guest_call
    from dnfw.mods import multitone as M
    from emulib.machine import SNAP, Machine
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--case", choices=("stamp", "keep", "stop"), required=True)
    ap.add_argument("--snapshot", default=SNAP)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()

    k = kernel_of(a.build)
    sym = M.SPEC["symbols"]
    if k.load != M.SPEC["load"] or k.image[8:64] != bytes.fromhex(M.SPEC["code"])[8:64]:
        raise SystemExit("the build's kernel is not multitone_code.json's: rebuild it from this tree")
    machine = Machine(a.snapshot)
    uc = machine.uc
    machine.write(k.load, k.image)
    for va, stock, op, name, _what in M.MEMBER_EDITS[:2]:            # the settings LOAD and SAVE
        if machine.read(va, 6) != stock:
            raise SystemExit(f"the snapshot's 0x{va:08x} is not stock 1.12's bytes")
    edits = {va: (stock, M._member_bytes(stock, op, sym[name])) for va, stock, op, name, _ in M.MEMBER_EDITS[:2]}

    def hooks(on: bool) -> None:
        for va, (stock, new) in edits.items():
            machine.write(va, new if on else stock)
        machine.flush()

    disk = Disk()
    io: list[tuple[str, int, int]] = []

    def blk(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        s, nbytes, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        n = (nbytes + 511) // 512
        if address == BLK_READ:
            io.append(("R", s, n))
            uc.mem_write(buf, b"".join(disk.get(s + i) for i in range(n))[:nbytes])
        else:
            io.append(("W", s, n))
            data = bytes(uc.mem_read(buf, n * 512))
            for i in range(n):
                disk.put(s + i, data[512 * i:512 * i + 512])
        uc.mem_write(RESULT, bytes(4))
    for va in (BLK_READ, BLK_WRITE):
        machine.write(va, bytes.fromhex("2039") + struct.pack(">I", RESULT) + bytes.fromhex("4e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    machine.write(BLK_READY, struct.pack(">I", 1))
    machine.write(BLK_SECTORS, struct.pack(">I", disk.dev))
    machine.flush()

    def call(fn, *args):
        return guest_call(machine, fn, *args)

    def mem() -> dict:
        return dict(zip(MEM, struct.unpack(f">{len(MEM)}I", machine.read(sym["mt1_mem"], 4 * len(MEM)))))

    def member(v: int) -> None:
        machine.write(sym["mt1_mem"], struct.pack(">I", v))
        machine.flush()

    def stored(i: int) -> int:
        return BUF + 0x400 * i

    def save(i: int, noise: int = 0x5A) -> bytes:
        machine.write(stored(i), bytes([noise]) * PS_STORED)
        machine.flush()
        call(PS_SAVE, stored(i), PS, 0)
        return machine.read(stored(i), PS_STORED)

    def load(i: int) -> None:
        call(PS_LOAD, PS, stored(i), 0)

    # stock's own save, the hooks out: what every stored byte but the link's must be
    hooks(False)
    plain = save(0)
    hooks(True)
    res: dict = {"case": a.case}

    # Wishes 0.72's project: section 1 (its PID, MADE, LAST, USES) and section 3 (its fields), a v2 record
    wpid = bytes.fromhex("1122334455667788")
    k1 = tlv([(1, wpid), (2, WISH_ID), (3, WISH_ID), (4, bytes(16))])
    k3 = tlv([(0x0010, b"wishes-field"), (0x0013, bytes(range(20)))])
    wrec = tlv([(1, k1), (3, k3)])
    wlink = link14(wrec, 2)

    if a.case == "stop":
        member(0)
        machine.write(stored(1), plain[:PS_LANE] + wlink + plain[PS_LANE + 14:])
        machine.flush()
        disk.put(cell_at(int.from_bytes(wlink[2:6], "big")), cell(wrec, 2))
        io.clear()
        load(1)
        call(sym["mt1_member_poll"])
        got = save(2)
        call(sym["mt1_member_poll"])
        call(sym["mt1_member_late"])                       # as mt1_hook calls it after mt1_late
        call(sym["mt112_slot_written"], 3, 1)              # as mt112_slot_tail calls it after a slot write
        st = struct.unpack(">I", machine.read(sym["mt112_state"], 4))[0]
        m = mem()
        check("STOP: the stored settings are stock's own save, byte for byte (the link's place zeros)", got == plain,
              f"{sum(x != y for x, y in zip(got, plain))} byte(s) differ")
        check("STOP: nothing read or written on the +Drive (no cell read, no cell, no stamp)", io == [], f"{io[:6]}")
        check("STOP: the hooks counted nothing (member 0)", (m["member"], m["loads"], m["saves"], m["stamps"]) ==
              (0, 0, 0, 0), f"{m}")
        check("STOP: the boot check never ran (mt112_state 0), no slot stamp", st == 0 and
              struct.unpack(">I", machine.read(sym["mt112_slot_writes"], 4))[0] == 0, f"mt112_state {st}")
        res.update(mem=m, io=io)
    else:
        member(1)
        if a.case == "stamp":
            machine.write(stored(1), plain)
        else:
            machine.write(stored(1), plain[:PS_LANE] + wlink + plain[PS_LANE + 14:])
            disk.put(cell_at(int.from_bytes(wlink[2:6], "big")), cell(wrec, 2))
        machine.flush()
        load(1)
        io.clear()
        call(sym["mt1_member_poll"])                       # (keep: the cell read)
        reads = list(io)
        m0 = mem()
        got = save(2)
        io.clear()
        call(sym["mt1_member_poll"])                       # the cell filed
        writes = [x for x in io if x[0] == "W"]
        m1 = mem()
        lk = got[PS_LANE:PS_LANE + 14]
        head, h0hi, h0lo = struct.unpack_from(">3H", lk)
        h0 = h0hi << 16 | h0lo
        check("the stored settings: stock's own save but for the 14-byte link at 544",
              got[:PS_LANE] == plain[:PS_LANE] and got[PS_LANE + 14:] == plain[PS_LANE + 14:],
              f"{sum(x != y for x, y in zip(got[:PS_LANE] + got[PS_LANE + 14:], plain[:PS_LANE] + plain[PS_LANE + 14:]))} differ")
        check("the link: 'W', version 2", head == 0x5702, f"{lk.hex()}")
        c = disk.get(cell_at(h0))
        n = struct.unpack_from(">H", c, 6)[0]
        rec = c[20:20 + n]
        check("one cell written, at the link's hash: DN2W, kind 5 (project), spelling 2, the link's record",
              writes == [("W", cell_at(h0), 1)] and c[:4] == b"DN2W" and c[5] == 5 and c[19] == 2
              and link14(rec, 2) == lk, f"writes {writes}, cell head {c[:20].hex()}")
        secs = untlv(rec)
        k = untlv(secs.get(1, b""))
        if a.case == "stamp":
            check("the record is the kernel's section alone", list(secs) == [1], f"{list(secs)}")
            check("PID 8 B; MADE = LAST = Elektron . DN2 . 1.12 (number 0); USES 16 B of types + no section",
                  len(k.get(1, b"")) == 8 and k.get(2) == STOCK_ID and k.get(3) == STOCK_ID
                  and len(k.get(4, b"")) == 16, f"{ {t: v.hex() for t, v in k.items()} }")
            io.clear()
            again = save(3)
            call(sym["mt1_member_poll"])
            check("saved again, nothing changed: the same link, no cell written",
                  again[PS_LANE:PS_LANE + 14] == lk and not [x for x in io if x[0] == "W"], f"{io}")
        else:
            check("the UI pass read the Wishes project's cell (HAVE)", m0["rec_state"] == 2 and reads, f"{m0} {reads}")
            check("Wishes' section 3 kept byte for byte", secs.get(3) == k3, f"{secs.get(3, b'').hex()}")
            check("PID and MADE kept (Wishes'), LAST = stock 1.12", k.get(1) == wpid and k.get(2) == WISH_ID
                  and k.get(3) == STOCK_ID, f"{ {t: v.hex() for t, v in k.items()} }")
            # a project whose cell is not on this +Drive: its link written back as loaded
            gone = plain[:PS_LANE] + link14(tlv([(1, k1), (3, tlv([(0x0011, b"x")]))]), 2) + plain[PS_LANE + 14:]
            machine.write(stored(4), gone)
            machine.flush()
            load(4)
            call(sym["mt1_member_poll"])
            kept = save(5)
            check("a cell not found: the link kept as loaded (state BAD), the record never guessed",
                  kept[PS_LANE:PS_LANE + 14] == gone[PS_LANE:PS_LANE + 14] and mem()["rec_state"] == 3, f"{mem()}")
        res.update(mem=m1, writes=writes, record=rec.hex())
    ok = not failures
    print(f"{'PASS' if ok else 'FAIL'} ({a.case}): {len(failures)} failure(s)")
    if a.json:
        res["failures"] = failures
        a.json.write_text(json.dumps(res, indent=1, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    os.environ.setdefault("DNFW_EMU_FLAGS", '{"weakptr": false}')
    raise SystemExit(main())
