"""Multitone stage 1's type guard (csrc/multitone/s1type.c, s1type.S: the User's B1 + B2, 2026-12-01) on stock 1.12's
own sound loader and saver, in the ColdFire emulator. Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1 DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_multitone_typeguard.py STAGE1.syx --case member|stop [--sounds JSON] [--json OUT]

JSON (default test/data/typeguard/sounds.json) holds ANALOG 2 (51), PLAITS (55) and TB-303 (54) sounds as a Wishes
build saves them (359 B each, hex). The machine is emu_multitone_member.py's: the stock 1.12 UI snapshot
(ui1200M) with the build's kernel chunk and debug chunk copied to their load addresses (the loader's job), the +Drive
played by Python at stock's block driver (empty: mt112_boot finds no stamp and lets stock go on), mt1_mem.member as
mt1_late leaves it. Stock's loader 0x400dd34e(live, stored) and saver 0x400dd80a(stored, live) are entered directly on
track 2's live sound of the playing kit (sw.py's), the UI loop's poll is mt1_dbg_poll(screen) as mt1_poll calls it.
Unicorn does not see a write through the DDR's alias as self-modifying code: the translated blocks are dropped after
mt1_member_late (the unit invalidates its instruction cache there itself, s1t_boot's CACR write).

  member  mt1_member_late: the two sites jump to the stubs; each Wishes sound: stock's LOAD gives FM TONE (type 0), the
          hold arms (every slot write-protected, the power-off bank deferred), stock's SAVE gives back the stored bytes
          stock's own round trip writes, but with the original type (byte 244); a stock sound loaded and saved: byte
          for byte stock's own, no hold; a Wishes sound whose live copy is replaced by another sound (a paste): saved
          as stock saves it (type 0, counted as a mismatch); the poll, once the loads are quiet: the window asked
          once on the quiet main page; YES: the hold released (the slots writable again, the bank picked again)
  stop    a STOP boot (member 0): mt1_member_late and the poll patch nothing (the six bytes at each site stock's), a
          Wishes sound loads and saves as on stock 1.12 (type 0), no hold, no window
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


def main() -> int:
    from emu_erase import guest_call
    from dnfw.mods import multitone as M
    from emulib.machine import SNAP, Machine
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--sounds", type=pathlib.Path, default=HERE.parent / "test/data/typeguard/sounds.json")
    ap.add_argument("--case", choices=("member", "stop"), required=True)
    ap.add_argument("--snapshot", default=SNAP)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()

    kern, dbg = chunks_of(a.build)
    sym, dsym = M.SPEC["symbols"], M.SPEC["dbg"]["symbols"]
    if kern.image[8:64] != bytes.fromhex(M.SPEC["code"])[8:64] or dbg.image != bytes.fromhex(M.SPEC["dbg"]["code"]):
        raise SystemExit("the build's chunks are not multitone_code.json's: rebuild it from this tree")
    orig = {t: bytes.fromhex(json.loads(a.sounds.read_text())["sounds"][str(t)]) for t in TYPES}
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
        names = ["s1t_state", "s1t_mapped", "s1t_restored", "s1t_mismatch", "s1t_held", "s1t_asked", "s1t_asks",
                 "s1t_next_held"]
        return {n[4:]: long(dsym[n]) for n in names}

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
        check("STOP: no load counted, no hold, no window", (st["mapped"], st["held"], st["asks"]) == (0, 0, 0),
              json.dumps(st))
        check("STOP: no slot write-protected, the power-off bank as picked",
              machine.read(ro, 16) == bytes(16) and long(NEXT_BANK) == 0)
    else:
        check("member: patched (s1t_state 1)", tg()["state"] == 1, json.dumps(tg()))
        want = (bytes.fromhex("4ef9") + struct.pack(">I", dsym["s1t_load_stub"]),
                bytes.fromhex("4ef9") + struct.pack(">I", dsym["s1t_save_stub"]))
        check("member: the loader's and the saver's sites jump to the stubs", sites == want, str(res["sites"]))
        back = load(plain)
        got = save()
        check("member: a stock sound (FM TONE) loads and saves byte for byte as stock's own, no hold",
              back == plain[TYPE_STORED] and got == plain and tg()["held"] == 0 and tg()["mapped"] == 0,
              f"diff {[i for i in range(359) if got[i] != plain[i]]}")
        res["types"] = {}
        for t in TYPES:
            live = load(orig[t])
            st = tg()
            got = save()
            diff = [i for i in range(359) if got[i] != orig[t][i]]
            res["types"][t] = {"live": live, "stored": got[TYPE_STORED], "diff": diff}
            check(f"member: type {t}: stock's LOAD gives FM TONE (live type 0) and arms the hold", live == 0
                  and st["held"] == 1, json.dumps(st))
            check(f"member: type {t}: stock's SAVE gives back type {t}, every other byte as stock's own round trip "
                  "(only Wishes' link zeroed)", got[TYPE_STORED] == t and set(diff) <= LANE, f"diff {diff}")
        check("member: the hold: every slot 0..127 write-protected, the power-off bank deferred (-1)",
              machine.read(ro, 16) == b"\xff" * 16 and struct.unpack(">i", machine.read(NEXT_BANK, 4))[0] == -1
              and tg()["next_held"] == 1)
        load(orig[51])
        machine.write(snd, machine.read(long(KIT_PTR) + 52, STRIDE))     # track 1's sound pasted over track 2's
        machine.flush()
        mis0 = tg()["mismatch"]
        got = save()
        check("member: a stashed sound replaced by another (a paste): saved as stock saves it, counted",
              got[TYPE_STORED] == machine.read(snd + TYPE_LIVE, 1)[0] and tg()["mismatch"] == mis0 + 1,
              f"stored {got[TYPE_STORED]}")
        call(sym["mt1_dbg_poll"], screen)
        check("member: no window while the loads are not quiet yet", tg()["asks"] == 0, json.dumps(tg()))
        machine.write(FRAMES, struct.pack(">I", long(FRAMES) + 3000))
        call(sym["mt1_dbg_poll"], screen)
        st = tg()
        check("member: the window asked once, on the quiet main page", st["asks"] == 1 and st["asked"] == 1,
              json.dumps(st))
        call(sym["mt1_dbg_poll"], screen)
        check("member: not asked twice", tg()["asks"] == 1)
        machine.write(dsym["s1t_asked"], struct.pack(">I", 2))         # YES (the window's answer, s1type.c answer)
        call(sym["mt1_dbg_poll"], screen)
        st = tg()
        check("member: YES releases the hold: the slots writable again, the power-off bank picked again",
              st["held"] == 0 and machine.read(ro, 16) == bytes(16) and long(NEXT_BANK) != 0xFFFFFFFF
              and st["next_held"] == 0, f"{json.dumps(st)} next {long(NEXT_BANK):#x}")
        live = load(orig[55])
        got = save()
        check("member: after YES, B2 stays on (a Wishes sound saved with its type) and the new load arms the hold",
              live == 0 and got[TYPE_STORED] == 55 and tg()["held"] == 1, json.dumps(tg()))
    res["end"] = tg()
    res["failures"] = failures
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
    print("TYPEGUARD", "PASS" if not failures else f"FAIL {failures}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
