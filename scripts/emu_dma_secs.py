"""Our +Drive sectors and stock's DMA (2026-12-12): the gate step `dmasecs`.

    emu_dma_secs.py --build BUILD.syx --snapshot SNAP --work DIR

Stock 1.12's block read (0x4012c87a) fills a 16-aligned, whole-sector destination by eSDHC DMA. The RAM guard
(scripts/emulib/ramguard.py) refuses a DMA write that changes a chunk the build places, and until 2026-12-12 a dozen of
our sector buffers were the C chunk's .data. The steps that take those paths play the +Drive from Python
(emu_erase.py's Disk, emu_slotchk.py, emu_xfer_pause.py's PyDrive: the read's bytes written by the harness, which the
guard counts as a harness write, never as DMA), and the steps that use the emulated card read only zeros into
buffers that hold zeros (a DMA that changes nothing passes the guard). So the real DMA path into them was never run
under the guard.

Here every path runs stock's own block read, unstubbed, against the snapshot's emulated card (digikit's eSDHC: the
data moved by its eDMA model, which the guard sees as DMA), with bytes that are never zero on the card. Only stock's
TRIM is stubbed (it moves no data, and the card model does not erase). The cases, from the build's own snapshot:

  slotload  Multitone's slot check (csrc/mtdata/slotchk112.c mt_slotchk_load) on project slot 5: its header and stamp
  rxslot    a 7D 03 SLOT request (guestrx.c, command 7) for firmware slot 5's header: the reply holds the card's bytes
  install   a 7D 03 install into slot 9 (BEGIN2, every WRITE, END): END's read-back of every sector (guestrx.c sec)
  peek      link 83 PEEK at offset 0 (link.c pk_sec): the reply holds the card's bytes
  header    the pool image's header (link.c header_read, hdr)
  library   the library's boot (lib.c smp_lib_boot): the superblock, folders 64..127's header (hi_sec), the extension's
            header (x_sec)
  jump      the settings sectors DN2S and WSET (jump.c jmp_poll, sector)
  tune      the active project's microtuning record (tune.c tn_poll, rec)
  perf      ... its PERFORM record (perf.c pf_poll, rec)
  fwscan    REMOVE FIRMWARE's scan of the 63 firmware slots (eraseall.c smp_er_fw_scan, fw_sec): slot 3 found
  erase     ERASE MOD DATA (erase.c), first, on a card holding only a foreign cell: the cells' look (the foreign cell
            first: kept) and the read-back to ERASED (er_buf); then the harness unlocks for the cases after

Each case: stock's read entered at least as often as the path reads, the eSDHC's DMA moved those bytes, no read handed
a destination inside a chunk the build places (the gate's RAM-guard rows, DNFW_RAMGUARD, else this tree's), and what
the path read is what the card holds where the case can see it. Under the gate the RAM guard runs in this process too
(a DMA write into a placed chunk: CODEGUARD FAIL, exit 98). "DMA SECS OK" and exit 0 when every fact holds
(WORK/dmasecs.json).
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import pathlib
import re
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
MO = importlib.import_module("emu_mix_overview")          # its Rig (from HERE, put on the path above)
XP = importlib.import_module("emu_xfer_pause")            # its messages and install payload

DRIVE_READ, DRIVE_TRIM = 0x4012C87A, 0x4012C792       # stock 1.12's block read and TRIM
ACTIVE_PROJECT = 0x405CE899                            # stock's active project (signed byte; tune.c, perf.c)
CSRC = HERE.parent / "csrc"
FACTS: dict[str, bool] = {}
DETAIL: dict[str, object] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def define(path: str, name: str) -> int:
    """a `#define NAME 0x...u` of csrc/PATH (the harness reads the sector numbers from the sources)"""
    m = re.search(rf"#define {name}\s+(0x[0-9A-Fa-f]+|\d+)u?\b", (CSRC / path).read_text())
    if not m:
        raise SystemExit(f"DMA SECS FAILED: no #define {name} in csrc/{path}")
    return int(m.group(1), 0)


def junk(sector: int) -> bytes:
    """a sector's bytes, none of them zero, different for every sector"""
    return bytes(1 + ((sector * 131 + i * 7 + (i >> 5)) % 255) for i in range(512))


class Card:
    """the snapshot's emulated card (digikit emu.esdhc): what lies on it, what its eDMA moved"""

    def __init__(self, m):
        self.esdhc = m.ev["esdhc"]                                  # (digikit's longrun keeps the model in its events)
        self.card = self.esdhc.card

    def put(self, sector: int, data: bytes) -> None:
        base = sector * 512
        self.card.overlay.update((base + i, b) for i, b in enumerate(data.ljust(512, b"\0")[:512]))

    def get(self, sector: int) -> bytes:
        return bytes(self.card.data_for(18, sector, 512))

    def moved(self) -> int:
        return self.esdhc.dma_bytes


class Reads:
    """every entry of stock's block read: (sector, bytes, destination), never stubbed"""

    def __init__(self, m):
        from unicorn import UC_HOOK_CODE
        from unicorn.m68k_const import UC_M68K_REG_A7
        self.log: list[tuple[int, int, int]] = []

        def at(uc, ad, sz, us):
            sp = uc.reg_read(UC_M68K_REG_A7)
            self.log.append(struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12))))
        m.uc.hook_add(UC_HOOK_CODE, at, begin=DRIVE_READ, end=DRIVE_READ)


class Replies:
    """the 7D 01 / 7D 03 replies stock's sender is handed: (sub, seq, cmd, status, data)"""

    def __init__(self, m):
        from unicorn import UC_HOOK_CODE
        from unicorn.m68k_const import UC_M68K_REG_A7
        self.got: list[tuple] = []

        def at(uc, ad, sz, us):
            sp = uc.reg_read(UC_M68K_REG_A7)
            b, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            raw = bytes(uc.mem_read(b, n))
            if raw[:5] == XP.HDR[:5] and raw[5] in (1, 3) and raw.endswith(b"\xf7"):
                body = XP.unpack7(raw[6:-1])
                if len(body) >= 4:
                    self.got.append((raw[5], body[0] << 8 | body[1], body[2] & 0x7F, body[3], body[4:]))
        m.uc.hook_add(UC_HOOK_CODE, at, begin=XP.SYSEX_SEND, end=XP.SYSEX_SEND)

    def last(self, sub: int, cmd: int):
        return next((g for g in reversed(self.got) if g[0] == sub and g[2] == cmd), None)


def chunk_rows(build: str) -> list[tuple[str, int, int]]:
    """(name, load, end) of every chunk the build places: the gate's RAM-guard rows, else this tree's"""
    path = os.environ.get("DNFW_RAMGUARD")
    if path and pathlib.Path(path).is_file():
        rows = json.loads(pathlib.Path(path).read_text())
    else:
        from dnfw.cli.files import read_image
        from dnfw.firmware.load import load
        from emulib import ramguard
        rows = ramguard.build_rows(load(read_image(pathlib.Path(build))).container.find(3).unpack())
    return [(r["name"], r["load"], r["load"] + len(r["code"]) // 2) for r in rows]


class Case:
    """one path: its reads and the DMA they made, held to the rules"""

    def __init__(self, rig, card: Card, reads: Reads, rows, name: str):
        self.rig, self.card, self.reads, self.rows, self.name = rig, card, reads, rows, name

    def __enter__(self):
        self.at, self.dma = len(self.reads.log), self.card.moved()
        return self

    def __exit__(self, *exc):
        return False

    def check(self, least: int) -> list[tuple[int, int, int]]:
        got = self.reads.log[self.at:]
        moved = self.card.moved() - self.dma
        inside = sorted({f"{d:#010x} ({nm})" for _, n, d in got for nm, lo, hi in self.rows if d < hi and lo < d + n})
        DETAIL[self.name] = {"reads": len(got), "dma_bytes": moved,
                             "destinations": sorted({f"{d:#010x}" for _, _, d in got}), "inside_a_chunk": inside}
        fact(f"{self.name}: stock's block read entered {least}+ times, its eDMA moved the bytes",
             len(got) >= least and moved >= 512 * least, f"{len(got)} reads, {moved} B moved")
        fact(f"{self.name}: no read's destination inside a chunk the build places", not inside, ", ".join(inside))
        return got


def call(r, name: str, *args) -> int:
    return MO.EM.guest(r.m, r.sym[name], *args)


def slotload(r, card, reads, rows):
    with Case(r, card, reads, rows, "slotload") as c:
        slot = 5
        sec = call(r, "mt_slot_sector", slot)
        stamp = 0x4D8002 + slot                                     # mtdata.h MT_STAMP_SLOT
        card.put(sec, junk(sec))
        card.put(stamp, junk(stamp))
        args = r.m.alloc(16)
        r.m.write(args, struct.pack(">4I", slot, 0, 0, 1))
        r.m.write(r.lay["mt_sc_state"], bytes(4))
        k0 = r.m.long(r.lay["mt_sc_checks"])
        rc = call(r, "mt_slotchk_load", args)
        got = c.check(2)
        fact("slotload: the check ran (mt_sc_checks + 1), read the slot's header and its stamp, and let the load go on",
             r.m.long(r.lay["mt_sc_checks"]) == k0 + 1 and rc == 1 and [g[0] for g in got[:2]] == [sec, stamp],
             f"rc {rc}, sectors {[hex(g[0]) for g in got]}")


def mt_msg(r, rep, seq, cmd, args=b"", sub=0x03):
    XP.send(r, r.buf, XP.msg(seq, cmd, args, sub))
    return rep.last(sub, cmd)


def rxslot(r, card, reads, rows, rep):
    with Case(r, card, reads, rows, "rxslot") as c:
        sec = 0x4D8000 + 5 * 0x4000                                 # s1.h MT1_SLOT_SECTOR(5)
        card.put(sec, junk(sec))
        got = mt_msg(r, rep, 0x0501, 7, struct.pack(">II", 5, 0))
        c.check(1)
        fact("rxslot: SLOT 5 part 0 answered (status 0) with the card's 128 bytes",
             got is not None and got[3] == 0 and bytes(got[4][:128]) == junk(sec)[:128], f"{got and got[:4]}")


def install(r, card, reads, rows, rep):
    with Case(r, card, reads, rows, "install") as c:
        args, payload = XP.install_payload()
        seq = 0x0600
        b = mt_msg(r, rep, seq, 8, args)
        for off in range(0, len(payload), 512):
            seq += 1
            mt_msg(r, rep, seq, 3, struct.pack(">I", off) + payload[off:off + 512])
        w = rep.last(3, 3)
        e = mt_msg(r, rep, seq + 1, 4)
        got = c.check(len(payload) // 512)
        first = 0x4D8000 + XP.INSTALL_SLOT * 0x4000 + 1             # the payload's first sector (guestrx.c read_back)
        back = [g for g in got if first <= g[0] < first + (len(payload) + 511) // 512]
        fact("install: BEGIN2 and every WRITE taken (status 0), END's read-back read every stored sector, END answered",
             b is not None and b[3] == 0 and w is not None and w[3] == 0 and e is not None
             and len(back) >= len(payload) // 512 and card.get(first) == payload[:512],
             f"begin {b and b[:4]} write {w and w[:4]} end {e and e[:4]} read back {len(back)}")


def peek(r, card, reads, rows, rep):
    with Case(r, card, reads, rows, "peek") as c:
        store = define("sampler/link.c", "STORE_SECTOR")
        card.put(store + 1, junk(store + 1))
        got = mt_msg(r, rep, 0x0701, 83, struct.pack(">I", 0), sub=0x01)
        c.check(1)
        fact("peek: PEEK 0 answered (status 0) with the card's first 112 bytes of the image",
             got is not None and got[3] == 0 and bytes(got[4][4:116]) == junk(store + 1)[:112], f"{got and got[:4]}")


def header(r, card, reads, rows):
    with Case(r, card, reads, rows, "header") as c:
        store = define("sampler/link.c", "STORE_SECTOR")
        card.put(store, junk(store))
        rc = call(r, "header_read")
        got = c.check(1)
        fact("header: the pool header read from its sector, refused (not an image's)", rc == 0 and got[0][0] == store,
             f"rc {rc}, {[hex(g[0]) for g in got]}")


def library(r, card, reads, rows):
    with Case(r, card, reads, rows, "library") as c:
        lib, hi, xa = (define("sampler/lib.c", n) for n in ("LIB_SECTOR", "LIB_HI_AT", "LIB_X_AT"))
        w = [0x444E324C, define("sampler/lib.c", "LIB_VERSION"), define("sampler/lib.c", "LIB_CAP_LO")]
        w.append((~w[0] ^ w[1] ^ w[2] ^ 0x5AA5C33C) & 0xFFFFFFFF)   # lib.c sb_check
        card.put(lib, struct.pack(">4I", *w) + junk(lib)[16:])
        card.put(hi, junk(hi))
        card.put(xa, junk(xa))
        r.m.write(r.lay["smp_lib_state"], bytes(4))
        call(r, "smp_lib_boot")
        got = c.check(3)
        fact("library: the superblock taken (state 2), folders 64..127's header and the extension's read",
             r.m.long(r.lay["smp_lib_state"]) == 2 and {lib, hi, xa} <= {g[0] for g in got},
             f"state {r.m.long(r.lay['smp_lib_state'])}, {[hex(g[0]) for g in got][:8]}")


def jump(r, card, reads, rows):
    with Case(r, card, reads, rows, "jump") as c:
        s1, s2 = define("jump/jump.c", "SET_SECTOR"), define("jump/jump.c", "WSET_SECTOR")
        card.put(s1, junk(s1))
        card.put(s2, junk(s2))
        r.m.write(r.lay["jmp_loaded"], bytes(4))
        call(r, "jmp_poll")
        got = c.check(2)
        fact("jump: DN2S and WSET read", [g[0] for g in got[:2]] == [s1, s2], f"{[hex(g[0]) for g in got]}")


def record(r, card, reads, rows, name, path, at, owner, poll):
    with Case(r, card, reads, rows, name) as c:
        a = struct.unpack(">b", r.m.read(ACTIVE_PROJECT, 1))[0]
        if not 0 <= a < 128:
            r.m.write(ACTIVE_PROJECT, bytes([3]))
            a = 3
        base = define(path, at) + 2 * a
        card.put(base, junk(base))
        card.put(base + 1, junk(base + 1))
        r.m.write(r.lay[owner], struct.pack(">i", -2))
        dm_all = define("include/dmove.h", "DM_ALL")              # (the harness's: the v0.69.2 +Drive moves taken
        r.m.write(r.lay["dm_bits"], struct.pack(">I", dm_all))     # as done; tune.c waits on them, a blank card has none)
        why = (f"ready {r.m.long(0x4461C68C)} sectors {r.m.long(0x4461C6B0):#x} dm_ok {call(r, 'dm_ok')} "
               f"erase lock {r.m.long(r.lay['smp_er_lock'])}")
        call(r, poll)
        got = c.check(2)
        fact(f"{name}: project {a}'s two copies read", {base, base + 1} <= {g[0] for g in got},
             f"{[hex(g[0]) for g in got]}; {why}; owner now {struct.unpack('>i', r.m.read(r.lay[owner], 4))[0]}")


def fwscan(r, card, reads, rows):
    with Case(r, card, reads, rows, "fwscan") as c:
        for n in range(1, 64):
            s = 0x4D8000 + n * 0x4000                               # eraseall.c er_x_slot_sector
            card.put(s, (b"MTSL" + bytes(20) + b"DMA3" + bytes(4)) if n == 3 else junk(s))
        call(r, "smp_er_fw_scan")
        c.check(63)
        fact("fwscan: slot 3 found as the first firmware (smp_er_fw 3)", r.m.long(r.lay["smp_er_fw"]) == 3,
             f"smp_er_fw {r.m.long(r.lay['smp_er_fw'])}")


def erase(r, card, reads, rows):
    with Case(r, card, reads, rows, "erase") as c:
        cell = define("sampler/erase.c", "WISH_AT")
        foreign = bytearray(junk(cell))                             # erase.c er_cell_foreign: DN2W 1, envelope,
        foreign[0:8] = b"DN2W\x01\x00\x00\x04"                     # a section numbered 5 (another firmware's)
        foreign[19:24] = b"\x02\x00\x05\x00\x00"
        card.put(cell, bytes(foreign))
        call(r, "smp_er_start")
        for _ in range(4000):
            if r.m.long(r.lay["smp_er_state"]) not in (1, 2):
                break
            call(r, "smp_er_poll")
        got = c.check(2)
        state, kept = r.m.long(r.lay["smp_er_state"]), r.m.long(r.lay["smp_er_kept_cells"])
        fact("erase: the cells' look read the foreign cell first and kept the cells, the read-back ran to ERASED",
             kept == 1 and state == 3 and got and got[0][0] == cell and len(got) >= 2,
             f"kept {kept} state {state} err {r.m.long(r.lay['smp_er_err'])} reads {len(got)}")
        r.m.write(r.lay["smp_er_state"], bytes(4))                  # (the harness's: nothing locked for the cases after)
        r.m.write(r.lay["smp_er_lock"], bytes(4))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    code = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    lay = code["layout"]
    sym = {**code["c_text_symbols"], **{k: v for k, v in lay.items() if isinstance(v, int)}}
    need = [k for k in ("mt_slot_sector", "mt_slotchk_load", "header_read", "smp_lib_boot", "jmp_poll", "tn_poll", "dm_ok",
                        "pf_poll", "smp_er_fw_scan", "smp_er_start", "smp_er_poll", "smp_rx") if k not in sym]
    need += [k for k in ("mt_sc_state", "mt_sc_checks", "smp_lib_state", "jmp_loaded", "tn_owner", "pf_owner",
                         "smp_er_fw", "smp_er_state", "smp_er_kept_cells", "smp_er_err", "smp_er_lock", "dm_bits") if k not in lay]
    if need:
        print(f"DMA SECS FAILED: not in the layout: {need}")
        return 1
    work = pathlib.Path(a.work)
    try:
        rows = chunk_rows(a.build)
        r = MO.Rig(a.build, a.snapshot, work / "ours", lay)
        r.sym = sym
        r.buf = r.m.alloc(1100)                                     # (one message buffer for every send)
        reads, rep = Reads(r.m), Replies(r.m)
        r.m.write(DRIVE_TRIM, bytes.fromhex("70004e75"))           # TRIM: moveq #0,%d0 ; rts (no data moves)
        r.m.flush()
        card = Card(r.m)
        DETAIL["chunks"] = [f"{nm} {lo:#010x}..{hi:#010x}" for nm, lo, hi in rows]
        erase(r, card, reads, rows)                                 # (first: its read-back finds a card of zeros)
        slotload(r, card, reads, rows)
        rxslot(r, card, reads, rows, rep)
        peek(r, card, reads, rows, rep)
        header(r, card, reads, rows)
        library(r, card, reads, rows)
        jump(r, card, reads, rows)
        record(r, card, reads, rows, "tune", "sampler/tune.c", "TN_AT", "tn_owner", "tn_poll")
        record(r, card, reads, rows, "perf", "sampler/perf.c", "PF_AT", "pf_owner", "pf_poll")
        fwscan(r, card, reads, rows)
        install(r, card, reads, rows, rep)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
    good = bool(FACTS) and all(FACTS.values())
    work.mkdir(parents=True, exist_ok=True)
    (work / "dmasecs.json").write_text(json.dumps({"facts": FACTS, "detail": DETAIL}, indent=1))
    print("DMA SECS OK" if good else "DMA SECS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
