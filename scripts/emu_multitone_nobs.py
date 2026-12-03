"""Multitone: the chain without the reset in the emulator (docs/design/multitone/multitone-nobs.md, csrc/multitone/nobs.c).
Emulator only. In the dn2mk2-bench container (DNFW_DDR_ALIAS=1):

    python scripts/emu_multitone_nobs.py STAGE1.syx GUEST.syx --card OUT.img --case CASE [--limit N] --json OUT

A sparse +Drive image holds the root (pick = slot 1, MT1_ROOT_NOBS set unless the case is `off`) and slot 1 (GUEST's
container). STAGE1 boots from its entry with that card, on ONE machine, no reset anywhere:

  jump     stage 1 chains GUEST without the reset; the guest runs LIMIT instructions on the same machine (the
           peripheral models keep the host's state) and is compared with its own direct boot:
           P-N1 every MMIO register the host (and stage 1) wrote before the jump is put back by the quiesce or
                rewritten by the guest (its first access a write, or a read whose register ends as in the direct boot)
           P-N2 the guest equal to its direct boot: block order, SHARC bytes, flash requests, chip reads at main, its
                decision point and the end; every register's last value at its decision point and at the end; the RAM
                at the end (a byte that differs is the host's, left untouched, or one of the kernel's patch bytes)
           P-N3 the registers whose first guest access is a read (listed), each ending as in the direct boot
           P-N4 every interrupt the host enabled is off at its source and masked at the INTC before the guest's first
                instruction (EPORT IRQ2 first); the emulator raises no peripheral vector meanwhile
           P-N5 the eDMA's requests cleared (CERQ all) before the jump; every channel the guest enables has its TCD
                written by the guest first
           P-N6 no byte of the window, the kernel or the host's flags word whose last write before the cache step went
                through the data cache (dropped there on the DN2) is read after it
           and: the route NOBS in mt_state and the stamps, the kernel's state "booted", the flags with bit 5 clear,
           no NOR program/erase, no read of the host's container; the instructions from the decision point to the
           guest's first instruction; the progress record (progress.h) at the guest's first instruction at the
           kernel's split, and at the end at its late for a Wishes guest (it drew its decision point's bar). The
           direct boot gets the kernel's 64 KiB as the nobs run had them at the guest's entry (head, state, record),
           so a Wishes guest draws the same bar in both and P-N2 stays whole
  jump2    jump with slot 1 in format v2 (scripts/mt_slot.py: the MAIN OS stored unpacked, the container's other bytes
           as ranges; the install's default): the same checks, and the stamps say a v2 slot
  off      the root's bit clear: the reset route (our soft reset reached), stamps and mark say OFF
  startup  one byte of the staged guest's start-up changed (0x40001c20): the reset route, STARTUP
  uart     UART8's transmitter never empty: the reset route, UART
  edma     eDMA channel 34 stays active: the reset route, EDMA
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_multitone_p1 as P1                                   # noqa: E402  (scripts/ is not a package)
import emu_multitone_p3 as P3                                   # noqa: E402
import mt_label                                                 # noqa: E402
from emu import dspboot                                         # noqa: E402
from emulib import quickboot                                    # noqa: E402
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UcError   # noqa: E402
from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_PC  # noqa: E402

SPEC = json.loads((HERE.parent / "src/dnfw/mods/multitone_code.json").read_text())
SYM = SPEC["symbols"]
MT_WIN, MT_LOAD, MT_MARK, MT_TOP = 0x47800000, 0x47F00000, 0x47F0FF00, 0x47F10000
UC = 0x08000000
DRV_BASE, PART = 0x4D8000, 0x4000
RCR = 0xEC090000
ENTRY = 0x400004E8
CACR_AT = bytes.fromhex("203c0104c1004e7b0002")      # nobs.c tail(): move.l #CACR_BOOT_INV,d0; movec d0,cacr
ROUTES = {0: "none", 1: "reset", 2: "nobs"}
# stage 1 no longer takes the route without the reset (2026-11-27: it wipes the +Drive,
# docs/research/storage/drive-wipe-2026-11-27.md): every case must show the reset route, why "off"
NOBS_ROUTE = False
NOBS_WHY = ["taken", "off", "base", "startup", "check", "edma", "uart"]
# the quiesce's writes (nobs.c), in its order: (address, size, value)
QUIESCE = [(0xFC090003, 1, 0), (0xFC090006, 1, 0xFF), (0xFC090000, 2, 0),
           (0xFC04801C, 1, 0x40), (0xFC04C01C, 1, 0x40), (0xFC05001C, 1, 0x40), (0xFC044019, 1, 0x40),
           (0xEC070014, 1, 2), (0xEC074014, 1, 0), (0xFC080000, 2, 4), (0xFC074000, 2, 0), (0xFC088000, 2, 4),
           (0xFC078000, 2, 0), (0xFC03C030, 4, 0), (0xFC0CC038, 4, 0)]
SERQ = 0xFC044018
# the emulator models no DSPI1: its SR keeps the last word written, where the part clears the flags written as 1
# (MCF5441x DSPI SR, write 1 to clear [I]). Both boots get this small model instead: a frame pushed with EOQ (bit 27)
# sets TCF and EOQF (stock polls EOQF, 0x400cecb0), a write of 1s clears them; so the quiesce's clear is not read
# back as flags by the guest
DSPI1_SR, DSPI1_PUSHR = 0xFC03C02C, 0xFC03C034
STUCK = 150_000_000                                  # a nobs run that has not reached the decision point by then
HOST_DC_ON = 0x4000055E                              # after the start-up's `movec %d0,%cacr` (the data cache on)
INJECT_AT = {"startup": 0x40001C20}
PROG_AT, PROG_S1_END, PROG_SPLIT, PROG_LATE = 0x47F0FFC0, 30, 30, 30     # progress.h (2026-11-28: the reset route resumes at 30)


def prog_of(raw: bytes) -> dict | None:
    """the progress record (progress.h) if valid"""
    magic, ver, pct, split, late = struct.unpack(">5I", raw[:20])
    if magic != 0x4D545047 or ver != 1 or struct.unpack(">I", raw[60:64])[0] != zlib.crc32(raw[:60]):
        return None
    return {"pct": pct, "split": split, "late": late, "name": raw[20:44].split(b"\0")[0].decode("ascii", "replace")}


def root(pick: int, flags: int) -> bytes:
    body = struct.pack(">7I", 0x4D54524F, 1, pick, 0, 0, 0, flags)
    return body + struct.pack(">I", zlib.crc32(body))


def make_card(path: pathlib.Path, guest: pathlib.Path, flags: int, fmt: int = 1) -> dict:
    """slot 1 in format v1 (the container; with an MTID record: the label "guest 0.1.2 11-28") or v2 (scripts/mt_slot.py:
    the MAIN OS stored unpacked, the ranges; no MTID record: no label, SLOT 01). The headers' stored names are never
    shown (2026-11-28: stage 1 labels a slot from its MTID record only, mt_label.py)"""
    cont = dspboot.container(str(guest))
    if fmt == 2:
        import mt_slot                            # (scripts/, on sys.path above)
        s2 = mt_slot.slot_v2(cont)
        head, payload = s2.header(b"guest v2"), s2.payload
    else:
        body = struct.pack(">6I", 0x4D54534C, 1, 0x0112, len(cont), zlib.crc32(cont), 0) + \
            b"guest".ljust(32, b"\0") + bytes(4)
        head = (body + struct.pack(">I", zlib.crc32(body))).ljust(mt_label.REC_AT, b"\0") + \
            mt_label.mtid_record(b"guest", (0, 1, 2, 0), b"2026-11-28")
        payload = cont
    with open(path, "wb") as f:
        f.truncate((DRV_BASE + 2 * PART) * 512)
        f.write(bytes.fromhex("beefbace00000001"))          # a formatted +Drive (scripts/drive_card.py)
        f.seek(DRV_BASE * 512)
        f.write(root(1, flags))
        f.seek((DRV_BASE + PART) * 512)
        f.write(head)
        f.seek((DRV_BASE + PART + 1) * 512)
        f.write(payload)
    return {"cont_len": len(cont), "root_flags": flags, "fmt": fmt, "payload_len": len(payload)}


def find_cacr() -> int:
    code = bytes.fromhex(SPEC["code"])
    i = code.find(CACR_AT)
    if i < 0 or code.find(CACR_AT, i + 1) >= 0:
        raise SystemExit("nobs.c's cache step not found once in the kernel chunk")
    return SPEC["load"] + i + 6


class Rec:
    """what one boot did, from the moment `on` is set (the guest's first instruction, or the direct boot's)"""

    def __init__(self):
        self.blocks, self.mmio_h = hashlib.sha256(), hashlib.sha256()
        self.sharc, self.nor, self.requests, self.checkpoints = bytearray(), [], [], {}
        self.req_sps: list = []                   # SP at each call of the read routine (mt_read's frame below it)
        self.writes: dict[int, list] = {}         # address -> [count, last value, first values...]
        self.first: dict[int, tuple] = {}         # address -> (kind, n, pc) of the first access
        self.at: dict[str, dict] = {}             # checkpoint -> {address: last value}
        self.serq: list = []                      # (n, channel) of every eDMA SERQ write
        self.first_w: dict[int, int] = {}         # address -> n of its first write

    def write(self, a, v, n, pc):
        if a == SERQ:
            self.serq.append((n, v))
        w = self.writes.setdefault(a, [0, None])
        w[0] += 1
        w[1] = v
        if len(w) < 34:
            w.append(v)
        self.first.setdefault(a, ("W", n, pc))
        self.first_w.setdefault(a, n)
        self.mmio_h.update(struct.pack(">II", a, v))
        if a == P1.SHARC_PUSHR and (v >> 16) & 0xFFFF == 0x9001:
            self.sharc.append(v & 0xFF)
        elif a == P1.NOR_PUSHR and (v >> 16) & 0xFFFF == 0x8402 and (v & 0xFF) in P1.NOR_WRITES:
            self.nor.append((n, hex(v)))

    def checkpoint(self, name, n):
        if name not in self.checkpoints:
            self.checkpoints[name] = {"n": n, "blocks": self.blocks.hexdigest()}
            self.at[name] = {a: w[1] for a, w in self.writes.items()}


def boot(kind: str, s1: pathlib.Path, guest: pathlib.Path, card: pathlib.Path | None, limit: int,
         inject: str = "", kern: bytes | None = None) -> dict:
    """KERN (the direct boot): the kernel's 64 KiB (MT_LOAD..MT_TOP) as the nobs run had them at the guest's first
    instruction, put in place before the direct boot starts: its head, its state "booted" and the progress record
    (progress.h), so a Wishes guest draws its half of the bar in both boots and the comparison stays whole (the
    region is outside the RAM comparison; stock 1.12 never reads it)"""
    g_img, _, _ = P3.guest_parts(guest)
    base = P3.base_of(g_img)
    read_va = P3.VERS[base][0]
    nobs = kind == "nobs"
    rec = Rec()
    out = {"kind": kind, "stop": None, "phase_n": {}, "nobs_writes": [], "host_writes": {}, "vectors_nobs": [],
           "lost_reads": [], "lost_n": 0}
    on, kin, phase = [not nobs], [0], ["host" if nobs else "guest"]
    holder = {}

    def gn():
        return holder["st"]["n"] - kin[0]

    def extra(uc, a, size, st):
        if not on[0] or MT_LOAD <= a < MT_TOP:
            kin[0] += 1
            if nobs and st["n"] > STUCK and "stage1" not in out["phase_n"]:
                out["stop"] = "stuck before the decision point"
                uc.emu_stop()
        elif st["n"] - kin[0] >= limit:
            uc.emu_stop()

    restore, keep = quickboot._alias_ddr()
    try:
        if nobs:
            with P3._Swap(P3.flash_of(s1, False), SYM["mt_tramp"]):
                m, st, start = dspboot.prepare(str(s1), P1.sections(s1)[1], extra_hook=extra, card_image=str(card))
        else:
            with P3._Swap(P3.flash_of(guest, False), None):
                m, st, start = dspboot.prepare(str(guest), g_img, extra_hook=extra)
    except Exception:
        restore()
        raise
    holder["st"] = st
    uc = m.uc
    uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))
    if kern is not None:
        uc.mem_write(MT_LOAD, kern)
    cacr_pc = find_cacr() if NOBS_ROUTE else None    # nobs.c is not built since 2026-11-27
    # P-N6: the last write of each byte of the window, the kernel and the flags word, cached (1) or not (0)
    lost = bytearray(MT_TOP - MT_WIN)
    flags_lost = [False]
    dc_on = [False]                                   # the host's data cache on (its start-up's CACR write)
    dspi1_sr = [0]                                    # DSPI1 SR, write 1 to clear (the emulator has no DSPI1 model)

    def set_phase(name):
        def h(u, a, s, d):
            if phase[0] != name and name not in out["phase_n"]:
                phase[0] = name
                out["phase_n"][name] = st["n"]
                if name == "nobs" and inject:
                    do_inject(u)
        return h

    def do_inject(u):
        if inject == "startup":
            va = INJECT_AT["startup"]
            b = u.mem_read(MT_WIN + va - 0x40000400, 1)[0]
            u.mem_write(MT_WIN + va - 0x40000400, bytes([b ^ 0xFF]))
        elif inject == "uart":
            m.mmio[0xEC070004] = 0x05000000              # RxRDY | TxRDY, never TxEMP
        elif inject == "edma":
            u.mem_write(0xFC045000 + 34 * 0x20 + 0x1E, b"\x00\x40")
            if hasattr(m, "mmio"):
                m.mmio[0xFC04545E & ~3] = 0x00000040

    def on_block(u, a, size, d):
        if nobs and not on[0] and phase[0] == "nobs" and a == ENTRY:
            on[0] = True
            out["phase_n"]["guest"] = st["n"]
            sp_ = u.reg_read(UC_M68K_REG_A7)
            out["flags_at_entry"] = hex(struct.unpack(">I", bytes(u.mem_read(sp_ + 4, 4)))[0])
            out["ram_at_entry"] = P1.ram_pages(u)
            out["kern_at_entry"] = bytes(u.mem_read(MT_LOAD, MT_TOP - MT_LOAD))
            out["prog_at_entry"] = prog_of(bytes(u.mem_read(PROG_AT, 64)))
        if on[0] and not MT_LOAD <= a < MT_TOP:
            rec.blocks.update(a.to_bytes(4, "big"))

    def on_mmio_w(u, acc, a, size, v, d):
        v &= (1 << (8 * size)) - 1
        if on[0]:
            rec.write(a, v, gn(), u.reg_read(UC_M68K_REG_PC))
        elif phase[0] == "nobs":
            out["nobs_writes"].append((a, size, v))
        else:
            out["host_writes"][a] = v
        if a == RCR and v & 0x80:
            out["stop"] = "soft reset"
            u.emu_stop()

    def on_mmio_r(u, acc, a, size, v, d):
        if on[0] and a in out["host_writes"]:
            rec.first.setdefault(a, ("R", gn(), u.reg_read(UC_M68K_REG_PC)))

    def on_ram_w(u, acc, a, size, v, d):              # the window and the kernel, cached or through the alias
        if on[0] or out.get("cache_n") is not None:
            return
        cached = a < UC + MT_WIN and dc_on[0]
        lo = a - (MT_WIN if cached else UC + MT_WIN)
        for i in range(size):
            if 0 <= lo + i < len(lost):
                lost[lo + i] = 1 if cached else 0

    def on_flags_w(u, acc, a, size, v, d):
        if out.get("cache_n") is None:
            flags_lost[0] = a < UC and dc_on[0]

    def on_dc_on(u, a, s, d):
        if not on[0]:
            dc_on[0] = True

    def on_sr_w(u, acc, a, size, v, d):
        if a == DSPI1_PUSHR:
            if v & 0x08000000:
                dspi1_sr[0] |= 0x90000000
        else:
            dspi1_sr[0] &= ~v & 0xFFFFFFFF

    def on_sr_r(u, acc, a, size, v, d):
        u.mem_write(DSPI1_SR, struct.pack(">I", dspi1_sr[0]))

    def on_cacr(u, a, s, d):
        out["cache_n"] = st["n"]
        out["lost_n"] = sum(lost) + (4 if flags_lost[0] else 0)
        out["lost_control"] = bool(lost[SYM["mt1_state"] - MT_WIN])     # stage 1 writes it through the cache

    def on_ram_r(u, acc, a, size, v, d):              # after the cache step: a byte whose last write was cached
        if out.get("cache_n") is None:
            return
        lo = a - MT_WIN
        if any(0 <= lo + i < len(lost) and lost[lo + i] for i in range(size)) and len(out["lost_reads"]) < 20:
            out["lost_reads"].append((hex(a), size, hex(u.reg_read(UC_M68K_REG_PC))))

    def on_ram_w2(u, acc, a, size, v, d):             # a write after the cache step makes the byte good again
        if out.get("cache_n") is None:
            return
        lo = (a - UC if a >= UC + MT_WIN else a) - MT_WIN
        for i in range(size):
            if 0 <= lo + i < len(lost):
                lost[lo + i] = 0

    def checkpoint(name):
        def h(u, a, s, d):
            if on[0]:
                rec.checkpoint(name, gn())
        return h

    def on_request(u, a, s, d):
        if on[0]:
            sp_ = u.reg_read(UC_M68K_REG_A7)
            rec.requests.append(struct.unpack(">II", bytes(u.mem_read(sp_ + 4, 8))))
            rec.req_sps.append(sp_)

    orig = m.raise_vector

    def counted(vec, *a, **k):
        if nobs and not on[0] and phase[0] == "nobs":
            out["vectors_nobs"].append(vec)
        return orig(vec, *a, **k)
    m.raise_vector = counted

    jed = []
    P3.play_jedec(uc, base, jed)
    uc.hook_add(UC_HOOK_BLOCK, on_block)
    for lo, hi in P1.MMIO:
        uc.hook_add(UC_HOOK_MEM_WRITE, on_mmio_w, begin=lo, end=hi)
        uc.hook_add(UC_HOOK_MEM_READ, on_mmio_r, begin=lo, end=hi)
    uc.hook_add(UC_HOOK_CODE, checkpoint("main"), begin=P1.MAIN, end=P1.MAIN)
    uc.hook_add(UC_HOOK_CODE, checkpoint("decision"), begin=P1.DECISION, end=P1.DECISION)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_sr_w, begin=DSPI1_SR, end=DSPI1_SR + 3)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_sr_w, begin=DSPI1_PUSHR, end=DSPI1_PUSHR + 3)
    uc.hook_add(UC_HOOK_MEM_READ, on_sr_r, begin=DSPI1_SR, end=DSPI1_SR + 3)
    if nobs:
        uc.hook_add(UC_HOOK_CODE, on_dc_on, begin=HOST_DC_ON, end=HOST_DC_ON)
        uc.hook_add(UC_HOOK_CODE, set_phase("stage1"), begin=SYM["mt1_hook"], end=SYM["mt1_hook"])
        if "mt_nobs" in SYM:   # not built since 2026-11-27 (stage 1 never takes the route without the reset)
            uc.hook_add(UC_HOOK_CODE, set_phase("nobs"), begin=SYM["mt_nobs"], end=SYM["mt_nobs"])
        if cacr_pc is not None:
            uc.hook_add(UC_HOOK_CODE, on_cacr, begin=cacr_pc, end=cacr_pc)
        uc.hook_add(UC_HOOK_CODE, on_request, begin=read_va, end=read_va)
        for lo in (MT_WIN, UC + MT_WIN):
            uc.hook_add(UC_HOOK_MEM_WRITE, on_ram_w, begin=lo, end=lo + len(lost) - 1)
            uc.hook_add(UC_HOOK_MEM_WRITE, on_ram_w2, begin=lo, end=lo + len(lost) - 1)
        uc.hook_add(UC_HOOK_MEM_READ, on_ram_r, begin=MT_WIN, end=MT_TOP - 1)
        for lo in (P3.FLAGS_VA, UC + P3.FLAGS_VA):
            uc.hook_add(UC_HOOK_MEM_WRITE, on_flags_w, begin=lo, end=lo + 3)
        uc.hook_add(UC_HOOK_MEM_READ, lambda u, acc, a, size, v, d: out["lost_reads"].append(
            ("flags", hex(a))) if out.get("cache_n") is not None and flags_lost[0] and not on[0] else None,
            begin=P3.FLAGS_VA, end=P3.FLAGS_VA + 3)
    try:
        uc.emu_start(start, 0, count=limit + 400_000_000)
        out["stop"] = out["stop"] or "limit"
    except UcError as e:
        out["stop"] = out["stop"] or str(e)
    finally:
        restore()
    m.ddr_alias = keep
    rec.checkpoint("end", gn())
    out["rec"] = rec
    out["chip"] = [(o, n) for o, n, _ in st["reads"]]
    out["ram"] = P1.ram_pages(uc)
    out["n_total"] = st["n"]
    if nobs:
        out["state"] = P3.state(uc, SYM)
        tail = struct.unpack(">2I", bytes(uc.mem_read(SYM["mt_state"] + 40 + 16 * 4, 8)))
        out["state"]["route"], out["state"]["route_why"] = ROUTES.get(tail[0], tail[0]), tail[1]
        # s1.h struct mt1_state, 14 words (why .. cont_len, fmt, route, route_why, t_nobs), then 'MTS1'
        keep_w = struct.unpack(">15I", bytes(uc.mem_read(MT_MARK + 0x80, 60)))
        out["stamps"] = {"marker_ok": keep_w[14] == 0x4D545331, "why": keep_w[0], "fmt": keep_w[10],
                         "route": ROUTES.get(keep_w[11]),
                         "route_why": NOBS_WHY[keep_w[12]] if keep_w[12] < len(NOBS_WHY) else keep_w[12],
                         "t_reset": keep_w[7], "t_nobs": keep_w[13]}
        out["mark"] = bytes(uc.mem_read(MT_MARK, 112))
    out["prog_end"] = prog_of(bytes(uc.mem_read(PROG_AT, 64)))
    return out


def checks_jump(n: dict, d: dict, guest_img: bytes) -> dict:
    rn, rd = n["rec"], d["rec"]
    c = {}
    restored = {a for a, _, _ in n["nobs_writes"]}
    host = n["host_writes"]
    # P-N1 / P-N3
    reads_first = sorted(a for a in host if rn.first.get(a, ("",))[0] == "R")
    unhandled = []
    for a in host:
        f = rn.first.get(a)
        if a in restored or (f and f[0] == "W"):
            continue
        if f and f[0] == "R" and all(rn.at[k].get(a) == rd.at[k].get(a) for k in ("decision", "end") if k in rn.at):
            continue
        if f is None and a not in rd.writes:         # neither boot touches it after: the host's value stays
            unhandled.append((hex(a), "left, untouched by both boots"))
            continue
        unhandled.append((hex(a), str(f)))
    c["P-N1 every register written before the jump: put back, or rewritten by the guest"] = \
        not [u for u in unhandled if "untouched" not in u[1]]
    c["P-N3 every register the guest reads first ends as in the direct boot"] = all(
        rn.at[k].get(a) == rd.at[k].get(a) for a in reads_first for k in ("decision", "end") if k in rn.at)
    # P-N2
    for k in ("main", "decision", "end"):
        c[f"P-N2 {k}: same instruction count and block order"] = rn.checkpoints.get(k) == rd.checkpoints.get(k)
    c["P-N2 SHARC bytes equal"] = bytes(rn.sharc) == bytes(rd.sharc)
    c["P-N2 flash requests equal"] = rn.requests == [tuple(r) for r in d["chip"]]
    regs_diff = sorted(hex(a) for k in ("decision", "end") for a in set(rn.at.get(k, {})) | set(rd.at.get(k, {}))
                       if rn.at[k].get(a) != rd.at[k].get(a))
    c["P-N2 every register's last value equal at the decision point and the end"] = not regs_diff
    excl = [(MT_WIN, MT_TOP)]
    rdiff = P1.ram_diff(d["ram"], n["ram"], n["ram_at_entry"], excl)
    patch_bytes = {hex(P3.VERS[0x0112][0] + i) for i in range(8)} | {hex(P3.VERS[0x0112][1] + i) for i in range(6)}
    # mt_read runs on the guest's stack where stock's read routine ran (its frame holds other words: Stage 2b's "3 in
    # mt_read's stack frame"): a byte up to 256 B below the SP of a call of the read routine is allowed too
    frames = [(sp - 256, sp) for sp in rn.req_sps]
    odd = [x for x in rdiff["first_divergent"] if x not in patch_bytes and
           not any(lo <= int(x, 16) < hi for lo, hi in frames)]
    c["P-N2 RAM: every differing byte is the host's, a patch byte or in mt_read's frame"] = \
        not odd and rdiff["divergent_bytes"] == len(rdiff["first_divergent"])
    rdiff["outside"] = odd
    # P-N4 / P-N5
    w = n["nobs_writes"]
    pos = {}
    for i, (a, size, v) in enumerate(w):
        pos.setdefault((a, size, v), i)
    c["P-N4 the quiesce's writes all made, in order, EPORT IRQ2 first"] = \
        all(q in pos for q in QUIESCE) and [pos[q] for q in QUIESCE] == sorted(pos[q] for q in QUIESCE)
    c["P-N4 no peripheral vector raised between the quiesce and the guest"] = \
        all(v == 32 for v in n["vectors_nobs"])
    tcd_first = all(any(0xFC045000 + ch * 0x20 <= a < 0xFC045020 + ch * 0x20 and
                        rn.first_w[a] <= ns for a in rn.writes) for ns, ch in rn.serq if ch < 64)
    c["P-N5 CERQ all before the jump; each channel the guest enables has its TCD written first"] = \
        (0xFC044019, 1, 0x40) in pos and tcd_first
    # P-N6
    c["P-N6 no byte last written through the data cache is read after the cache step"] = not n["lost_reads"]
    c["P-N6 its control: stage 1's own state (written through the cache) is marked"] = bool(n.get("lost_control"))
    st = n["state"]
    c["the kernel booted the guest, route nobs (mt_state and the stamps)"] = \
        st["why"] == "booted" and st["route"] == "nobs" and n["stamps"]["route"] == "nobs"
    c["the guest got the flags with bit 5 clear"] = n.get("flags_at_entry") == "0x80008404"
    c["no NOR program/erase"] = not rn.nor
    c["no read of the host's container"] = not [o for o, ln in n["chip"] if o < 0x400000 and o + ln > P3.NOR]
    n["unhandled"], n["reads_first"], n["regs_diff"], n["rdiff"] = unhandled, [hex(a) for a in reads_first], \
        regs_diff, rdiff
    return c


def checks_fallback(n: dict, case: str) -> dict:
    want = "off"     # every case: stage 1 never takes the route without the reset (2026-11-27, the +Drive wipe)
    mk = n["mark"]
    return {"stopped at our soft reset (the reset route)": n["stop"] == "soft reset",
            f"the stamps: route reset, why {want}": (n["stamps"]["route"], n["stamps"]["route_why"]) ==
            ("reset", want) and n["stamps"]["marker_ok"],
            f"the mark: MBHO, spare[0] = {want}, its CRC": mk[:4] == b"MBHO" and
            NOBS_WHY[struct.unpack(">I", mk[100:104])[0]] == want and
            struct.unpack(">I", mk[108:112])[0] == zlib.crc32(mk[:108]),
            f"the progress record kept for the reset route: {PROG_S1_END} %, split {PROG_SPLIT}":
            n.get("prog_end") is not None and (n["prog_end"]["pct"], n["prog_end"]["split"]) == (PROG_S1_END,
                                                                                                PROG_SPLIT)}


def wishes_guest(guest: pathlib.Path) -> bool:
    """GUEST is a Wishes build of this tree (its C chunk's first bytes in its MAIN OS): it draws its half of the bar"""
    wr = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    return bytes.fromhex(wr["c_chunk"]["code"])[:256] in P1.sections(guest)[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--case", default="jump", choices=("jump", "jump2", "off", "startup", "uart", "edma"))
    ap.add_argument("--limit", type=int, default=150_000_000)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    a = ap.parse_args()
    fmt = 2 if a.case == "jump2" else 1
    out = {"case": a.case, "card": make_card(a.card, a.guest, 0 if a.case == "off" else 1, fmt)}
    n = boot("nobs", a.stage1, a.guest, a.card, a.limit, "" if a.case in ("jump", "jump2", "off") else a.case)
    ph = n["phase_n"]
    out["stop"], out["phase_n"], out["stamps"] = n["stop"], ph, n["stamps"]
    print(f"nobs run ({a.case}): {n['stop']}, phases {ph}, stamps {n['stamps']}", flush=True)
    if NOBS_ROUTE and a.case in ("jump", "jump2"):
        d = boot("direct", a.stage1, a.guest, None, a.limit, kern=n.get("kern_at_entry"))
        c = checks_jump(n, d, P3.guest_parts(a.guest)[0])
        c[f"the stamps: stage 1 read a v{fmt} slot, 'MTS1' after them"] = \
            n["stamps"]["fmt"] == fmt and n["stamps"]["marker_ok"]
        name = mt_label.record_name(mt_label.card_label(a.card, DRV_BASE + PART), 1)   # the label from its record
        pe, pz = n.get("prog_at_entry"), n.get("prog_end")
        c[f"the progress record at the guest's first instruction: {PROG_SPLIT} % (the kernel's split), "
          f"late {PROG_LATE}, the name"] = \
            pe is not None and (pe["pct"], pe["split"], pe["late"], pe["name"]) == (PROG_SPLIT, PROG_SPLIT,
                                                                                    PROG_LATE, name)
        late = PROG_LATE if wishes_guest(a.guest) else PROG_SPLIT
        c[f"the progress record at the end: {late} % (a Wishes guest drew its decision point's bar; stock draws "
          f"nothing)"] = pz is not None and pz["pct"] == late and pz["name"] == name
        out["instructions"] = {"decision_to_guest": ph.get("guest", 0) - ph.get("stage1", 0),
                               "stage1_to_nobs": ph.get("nobs", 0) - ph.get("stage1", 0),
                               "nobs_to_guest": ph.get("guest", 0) - ph.get("nobs", 0)}
        out.update({k: n[k] for k in ("unhandled", "reads_first", "regs_diff", "rdiff", "lost_reads", "lost_n",
                                      "state", "flags_at_entry", "vectors_nobs")})
        out["nobs_writes"] = [(hex(x), s, hex(v)) for x, s, v in n["nobs_writes"]]
        out["host_registers"] = len(n["host_writes"])
        out["checkpoints"] = {"nobs": n["rec"].checkpoints, "direct": d["rec"].checkpoints}
        out["first_reads"] = {hex(x): str(n["rec"].first[x]) for x in sorted(n["host_writes"]) if x in n["rec"].first
                              and n["rec"].first[x][0] == "R"}
        print(f"  instructions: {out['instructions']}", flush=True)
    else:
        c = checks_fallback(n, a.case)
    out["checks"] = c
    for k, ok in c.items():
        print(f"  {'PASS' if ok else 'FAIL'} {k}", flush=True)
    ok = all(c.values())
    out["pass"] = ok
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
