"""Stage 1's +Drive sectors and stock's DMA (2026-12-12): the stage-1 gate step `dmasecs` (scripts/gate_stage1.py).

    emu_s1_dma_secs.py STAGE1.syx [--snapshot SNAP] --work DIR

The stage-1 side of scripts/emu_dma_secs.py. Stock 1.12's block read (0x4012c87a) fills a 16-aligned whole-sector
destination by eSDHC DMA; the RAM guard (scripts/emulib/ramguard.py, its rows given by the gate in DNFW_RAMGUARD: the
kernel, the debug channel and the services chunks) fails a DMA write that changes a byte of a chunk the build places.
Until 2026-12-12 stage 1's sectors were its chunks' .data (gen_multitone_code.py S1_SECS_KERNEL, S1_SECS_DBG).

The machine is scripts/emu_multitone_rx.py's: stock 1.12's UI snapshot with STAGE1's kernel and debug chunks copied
to their load addresses and its two UI-time edits, the decision taken (mt1_state.why = NO_PICK). Stock's own block
read runs unstubbed against digikit's card model holding bytes that are never zero; only stock's TRIM (no data moves)
returns at once. The cases:

  slotload  the slot check (slotchk112.c mt_slotchk_load, s1slot.c) on project slot 5: its header and stamp
  rxslot    a 7D 03 SLOT request (guestrx.c through s1rx.c, mt_rx) for firmware slot 5's header: the card's bytes
  install   a 7D 03 install into slot 9 (BEGIN2, every WRITE, END): END's read-back of every stored sector
  erase     the scheduled erase (s1erase.c mt1_erase) of a SLOT 5 request MTER put on the card: the request and the
            records it reads, then its result MTEZ written

Each case: stock's read entered, the eDMA moved the bytes, no read destination inside a chunk the build places, the
bytes arrived where the case can see them; the RAM guard runs in the process (CODEGUARD FAIL, exit 98).
"DMA SECS OK" and exit 0 when every fact holds (WORK/s1dmasecs.json).
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
DS = importlib.import_module("emu_dma_secs")              # its Card, Reads, Replies, Case, facts
XP = DS.XP                                                # emu_xfer_pause: the messages, the install payload
RX = importlib.import_module("emu_multitone_rx")          # the stage-1 machine's sites and constants

DRIVE_TRIM = DS.DRIVE_TRIM
ER_REQ, ER_RES = RX.ER_REQ, RX.ER_RES
SLOT5_PLAN = (3, 5, 0x87752D36)                           # emu_mt_erase.py PLANS["slot"]: SLOT 5, 2.6.2's worked id


def chunk_rows(spec: dict) -> list[tuple[str, int, int]]:
    """(name, load, end) of every chunk: the gate's RAM-guard rows, else the stage-1 code's"""
    path = os.environ.get("DNFW_RAMGUARD")
    if path and pathlib.Path(path).is_file():
        rows = json.loads(pathlib.Path(path).read_text())
        return [(r["name"], r["load"], r["load"] + len(r["code"]) // 2) for r in rows]
    return [(n, c["load"], c["load"] + len(c["code"]) // 2) for n, c in
            (("stage 1's kernel", spec), ("stage 1's debug channel", spec["dbg"]), ("stage 1's services", spec["sv"]))]


def machine_of(build: pathlib.Path, snapshot: str, spec: dict):
    """emu_multitone_rx.py's: the snapshot, STAGE1's edits, kernel and debug chunks"""
    from emu_multitone_member import kernel_of
    from emu_s1debug import chunks_of
    from emulib.machine import Machine
    k = kernel_of(build)
    if k.load != spec["load"] or k.image[8:64] != bytes.fromhex(spec["code"])[8:64]:
        raise SystemExit("the build's kernel is not multitone_code.json's: rebuild it from this tree")
    m = Machine(snapshot)
    for va, stock in ((RX.RX_SITE, RX.RX_STOCK), (RX.POLL_SITE, RX.POLL_STOCK)):
        if m.read(va, 6) != stock:
            raise SystemExit(f"the snapshot's bytes at 0x{va:08x} are not stock 1.12's")
        m.write(va, RX.edit_bytes(build, va))
    m.write(k.load, k.image)
    dbg = chunks_of(build)[1]
    if dbg is None or dbg.image[:len(spec["dbg"]["code"]) // 2] != bytes.fromhex(spec["dbg"]["code"]):
        raise SystemExit("the build's debug chunk is not multitone_code.json's: rebuild it from this tree")
    m.write(dbg.load, dbg.image + bytes(dbg.bss))
    return m


class Rig:
    """the machine, stage 1's symbols, the MIDI link (emu_multitone_rx.py's Link: stock's USB receive, the router's
    edit, mt_rx); calls through emu_erase.guest_call"""

    def __init__(self, m, sym: dict, png_dir: pathlib.Path):
        from emu_erase import guest_call
        from emulib.panel import Panel
        self.m, self.sym, self._call = m, sym, guest_call
        self.panel = Panel(m, png_dir=str(png_dir))
        self.panel.settle(20_000_000)
        self.link = RX.Link(m, self.panel)

    def call(self, name: str, *args) -> int:
        return self._call(self.m, self.sym[name], *args, limit=400_000_000)


# END's wait, as emu_multitone_rx.py's install gives it. The fast stepper charges 3.87 instructions a translated block,
# and the translator makes every instruction a block of its own in a page's last 32 bytes: 1.2.1's CRC loop
# (0x47f02fe0) lies there, so the same 90,839,499 kernel instructions were charged 343 M, not 38 M (2026-12-18)
END_BUDGET = 2_000_000_000


def send(r: Rig, rep, seq: int, cmd: int, args: bytes = b"", budget: int = 120_000_000):
    """one 7D 03 request through stock's receive -> (sub, seq, cmd, status, data) of its reply, or None"""
    got, _ = r.link.send(RX.mt_request(seq, cmd, args), budget=budget, step=250_000)
    mine = [d for d in (RX.mt_decode(g) for g in got) if d and "status" in d and d.get("seq") == seq]
    return (3, seq, mine[0]["cmd"] & 0x7F, mine[0]["status"], mine[0]["data"]) if len(mine) == 1 else None


def slotload(r, card, reads, rows):
    with DS.Case(r, card, reads, rows, "slotload") as c:
        slot = 5
        sec = r.call("mt_slot_sector", slot)
        stamp = 0x4D8002 + slot                                     # mtdata.h MT_STAMP_SLOT
        card.put(sec, DS.junk(sec))
        card.put(stamp, DS.junk(stamp))
        args = r.m.alloc(16)
        r.m.write(args, struct.pack(">4I", slot, 0, 0, 1))
        r.m.write(r.sym["mt_sc_state"], bytes(4))
        r.m.write(r.sym["mt1_mem"], struct.pack(">I", 1))          # a member boot (mt1_late's), as emu_slotchk.py
        r.m.flush()
        k0, s0 = r.m.long(r.sym["mt_sc_checks"]), r.m.long(r.sym["mt_sc_skips"])
        rc = r.call("mt_slotchk_load", args)
        DS.DETAIL["slotload_skips"] = r.m.long(r.sym["mt_sc_skips"]) - s0
        got = c.check(2)
        DS.fact("slotload: the check ran (mt_sc_checks + 1), read the slot's header and its stamp, let the load go on",
                r.m.long(r.sym["mt_sc_checks"]) == k0 + 1 and rc == 1 and [g[0] for g in got[:2]] == [sec, stamp],
                f"rc {rc}, sectors {[hex(g[0]) for g in got]}")


def rxslot(r, card, reads, rows, rep):
    with DS.Case(r, card, reads, rows, "rxslot") as c:
        sec = 0x4D8000 + 5 * 0x4000                                 # s1.h MT1_SLOT_SECTOR(5)
        card.put(sec, DS.junk(sec))
        got = send(r, rep, 0x0501, RX.SLOT, struct.pack(">II", 5, 0))
        c.check(1)
        DS.fact("rxslot: SLOT 5 part 0 answered (status 0) with the card's 128 bytes",
                got is not None and got[3] == 0 and bytes(got[4][:128]) == DS.junk(sec)[:128], f"{got and got[:4]}")


def install(r, card, reads, rows, rep):
    with DS.Case(r, card, reads, rows, "install") as c:
        args, payload = XP.install_payload()
        seq = 0x0600
        b = send(r, rep, seq, RX.BEGIN2, args)
        for off in range(0, len(payload), 512):
            seq += 1
            last = send(r, rep, seq, RX.WRITE, struct.pack(">I", off) + payload[off:off + 512])
            if last is None or last[3] != 0:
                break
        w = last
        e = send(r, rep, seq + 1, RX.END, budget=END_BUDGET)
        got = c.check(len(payload) // 512)
        first = 0x4D8000 + XP.INSTALL_SLOT * 0x4000 + 1             # the payload's first sector (guestrx.c read_back)
        back = [g for g in got if first <= g[0] < first + (len(payload) + 511) // 512]
        DS.fact("install: BEGIN2 and every WRITE taken (status 0), END's read-back read every stored sector, END answered",
                b is not None and b[3] == 0 and w is not None and w[3] == 0 and e is not None
                and len(back) >= len(payload) // 512 and card.get(first) == payload[:512],
                f"begin {b and b[:4]} write {w and w[:4]} end {e and e[:4]} read back {len(back)}")


def erase(r, card, reads, rows):
    with DS.Case(r, card, reads, rows, "erase") as c:
        op, target, pid = SLOT5_PLAN
        body = struct.pack(">IHHIIIII", 0x4D544552, 1, 32, op, target, pid, 0x534C4F54, 1)   # MTER: SLOT 5, serial 1
        card.put(ER_REQ, body + struct.pack(">I", zlib.crc32(body)))
        card.put(ER_RES, bytes(512))
        r.call("mt1_erase")
        got = c.check(1)
        res = card.get(ER_RES)
        DS.fact("erase: the request read from its sector, a result MTEZ written (the request cleared or kept as the "
                "result says)", got and got[0][0] == ER_REQ and res[:4] == b"MTEZ",
                f"reads {[hex(g[0]) for g in got][:6]} result {res[:24].hex()}")
        DS.DETAIL["erase_result"] = res[:32].hex()


def main() -> int:
    from dnfw.mods import multitone as M
    from emulib.machine import SNAP
    p = argparse.ArgumentParser()
    p.add_argument("build", type=pathlib.Path)
    p.add_argument("--snapshot", default=SNAP)
    p.add_argument("--work", required=True, type=pathlib.Path)
    a = p.parse_args()
    spec = M.SPEC
    sym = spec["symbols"]
    need = [k for k in ("mt_rx", "mt_slotchk_load", "mt_slot_sector", "mt1_erase", "mt1_state", "mt1_mem", "mt_sc_state",
                        "mt_sc_checks", "mt_sc_skips") if k not in sym]
    if need:
        print(f"DMA SECS FAILED: not in multitone_code.json's symbols: {need}")
        return 1
    try:
        rows = chunk_rows(spec)
        m = machine_of(a.build, a.snapshot, spec)
        reads, rep = DS.Reads(m), None
        m.write(DRIVE_TRIM, bytes.fromhex("70004e75"))             # TRIM: moveq #0,%d0 ; rts (no data moves)
        m.write(sym["mt1_state"], struct.pack(">I", RX.WHY_NO_PICK))   # the decision taken (mt1_late's, no pick)
        m.flush()
        r = Rig(m, sym, a.work / "png")
        card = DS.Card(m)
        DS.DETAIL["chunks"] = [f"{nm} {lo:#010x}..{hi:#010x}" for nm, lo, hi in rows]
        slotload(r, card, reads, rows)
        rxslot(r, card, reads, rows, rep)
        install(r, card, reads, rows, rep)
        erase(r, card, reads, rows)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        DS.fact(f"ran to the end ({type(e).__name__}: {e})", False)
    good = bool(DS.FACTS) and all(DS.FACTS.values())
    a.work.mkdir(parents=True, exist_ok=True)
    (a.work / "s1dmasecs.json").write_text(json.dumps({"facts": DS.FACTS, "detail": DS.DETAIL}, indent=1))
    print("DMA SECS OK" if good else "DMA SECS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
