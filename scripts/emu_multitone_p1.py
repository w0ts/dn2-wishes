"""Multitone stage 2, P1 (docs/design/multitone/multiboot.md 1.6): is a guest staged by the host and started after the soft
reset the same machine as the guest booted directly? Emulator only, the kernel played by Python (not built).

    bench_ns112.sh TREE python scripts/emu_multitone_p1.py HOST.syx GUEST.syx [--limit N] [--json OUT]

- **host**: HOST boots from its MAIN OS entry (digikit emu.dspboot) to the eMMC-ready decision point `0x400cf0f2`,
  where the kernel would decide; its whole RAM is kept (a soft reset keeps RAM: K2).
- **chain**: a fresh machine (the soft reset gives fresh on-chip peripherals; the emulator's models start fresh) boots
  GUEST from its entry with that RAM under it: the host's bytes everywhere, except GUEST's MAIN OS image (the kernel's
  copy over `0x40000400`), the host's packed section 3 at `0x40400000` (the second bootstrap pass's read buffer), the
  staging window `0x47800000..` holding GUEST's stored sections 3, 7 and 8 (as the host staged them), and the bytes
  the emulator itself places (vector table, trampolines: kept, counted).
- **poison**: as chain, but every DDR byte under it 0xA5 instead of the host's (RAM as any power-on or host may
  leave it).
- **direct**: GUEST booted the same way on zeroed RAM. **control**: a second direct run (the emulator is
  deterministic or the comparison means nothing).

Compared, direct vs chain (and direct vs control), at GUEST's `main`, at its decision point and at the end (--limit
instructions): the instruction count there, a hash of every executed block's address in order, every MMIO write
(address, size, value, in order), the bytes pushed to the SHARC (DSPI1 PUSHR), the NOR commands pushed on DSPI0 (any
program or erase command is listed: P8), the SPI NOR reads the guest makes (what the kernel's R1 must redirect: P3),
and at the end the RAM: every byte where chain differs from direct must still hold the host's byte there (a place the
guest never wrote, or wrote back the same); a byte that differs from both is a divergence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

from dnfw.cli.files import read_image                    # noqa: E402
from dnfw.firmware.load import load                      # noqa: E402
from emu import dspboot, symbols                         # noqa: E402
from emulib import quickboot                              # noqa: E402
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_WRITE   # noqa: E402

MAIN, DECISION = 0x40000568, 0x400CF0F2
IMAGE = 0x40000400
BOOT_BUF = 0x40400000
WINDOW = 0x47800000
SHARC_PUSHR, NOR_PUSHR = 0xEC038034, 0xFC05C034
NOR_WRITES = {0x02: "page program", 0x20: "erase 4K", 0x52: "erase 32K", 0xD8: "erase 64K", 0xC7: "chip erase",
              0x60: "chip erase", 0x42: "program sec reg", 0x44: "erase sec reg", 0x06: "write enable"}
MMIO = ((0xEC000000, 0xEFFFFFFF), (0xFC000000, 0xFFFFFFFF))


def boot(path, image, limit, holder, pre):
    """dspboot.run with the DDR's uncached alias mapped as the same memory (quickboot._alias_ddr, as the gate's
    boot steps and the unit: a Wishes boot without it crashes the emulator itself), the instruction count kept."""
    restore, keep = quickboot._alias_ddr()
    try:
        m, st, stop = dspboot.run(str(path), image, limit=limit, machine_out=holder, pre_start=pre)
    finally:
        restore()
    m.ddr_alias = keep
    return m, st, stop


def be32(uc, va):
    return struct.unpack(">I", bytes(uc.mem_read(va, 4)))[0]


def sections(path):
    fw = load(read_image(path))
    s3 = fw.container.find(3)
    return fw, s3.unpack(), {sid: fw.container.find(sid).stored for sid in (3, 7, 8)}


def ram_pages(uc):
    pages = {}
    for begin, end, _ in uc.mem_regions():
        if begin >= 0xE0000000 or quickboot.UNCACHED <= begin < quickboot.UNCACHED + quickboot.DDR_BYTES:
            continue                                     # MMIO, and the alias (the same memory as the DDR)
        pages[begin] = bytes(uc.mem_read(begin, end - begin + 1))
    return pages


def host_ram(host: pathlib.Path, image: bytes, limit: int) -> dict:
    holder = {}

    def pre(m):
        m.uc.hook_add(UC_HOOK_CODE, lambda uc, a, s, u: uc.emu_stop(), begin=DECISION, end=DECISION)

    m, st, stop = boot(host, image, limit, holder, pre)
    pc_ok = st["n"] < limit
    return {"pages": ram_pages(m.uc), "n": st["n"], "reached": pc_ok}


def overlay(m, under: dict, guest_image: bytes, staged: bytes, host_packed3: bytes) -> dict:
    """Puts the host's RAM under the fresh guest machine, the played kernel's and bootstrap's writes on top."""
    uc = m.uc
    mine = ram_pages(uc)                                 # what prepare() placed: the guest image + emulator artefacts
    kept = 0
    for base, data in under.items():
        if not quickboot.DDR <= base < quickboot.DDR + quickboot.DDR_BYTES:
            for off in range(0, len(data), 0x1000):
                m.ensure(base + off)
        uc.mem_write(base, data)
    lo, hi = IMAGE, IMAGE + len(guest_image)
    for base, data in mine.items():
        for off in range(0, len(data), 4096):
            page = data[off:off + 4096]
            a = base + off
            if a + 4096 <= lo or a >= hi:
                nz = [i for i, b in enumerate(page) if b]
                if nz:
                    kept += len(nz)
                    buf = bytearray(uc.mem_read(a, 4096))
                    for i in nz:
                        buf[i] = page[i]
                    uc.mem_write(a, bytes(buf))
    for off in range(0, len(host_packed3) + 4096, 4096):
        m.ensure(BOOT_BUF + off)
    uc.mem_write(BOOT_BUF, host_packed3)
    for off in range(0, len(staged) + 4096, 4096):
        m.ensure(WINDOW + off)
    uc.mem_write(WINDOW, staged)
    for off in range(0, len(guest_image) + 4096, 4096):
        m.ensure(IMAGE + off)
    uc.mem_write(IMAGE, guest_image)
    return {"emulator_bytes_kept": kept}


def guest_run(guest: pathlib.Path, image: bytes, limit: int, under=None, staged=b"", host_packed3=b"") -> dict:
    holder = {}
    rec = {"blocks": hashlib.sha256(), "mmio": hashlib.sha256(), "mmio_n": 0, "sharc": bytearray(), "nor": [],
           "flash_reads": [], "checkpoints": {}, "overlay": None}

    def pre(m):
        st, uc = holder["st"], m.uc
        if under is not None:
            rec["overlay"] = overlay(m, under, image, staged, host_packed3)

        def on_block(uc, a, size, u):
            rec["blocks"].update(a.to_bytes(4, "big"))

        def on_mmio(uc, access, a, size, value, u):
            rec["mmio"].update(struct.pack(">IBI", a, size, value & 0xFFFFFFFF))
            rec["mmio_n"] += 1
            if a == SHARC_PUSHR and (value >> 16) & 0xFFFF == 0x9001:
                rec["sharc"].append(value & 0xFF)
            elif a == NOR_PUSHR and (value >> 16) & 0xFFFF == 0x8402 and (value & 0xFF) in NOR_WRITES:
                rec["nor"].append((st["n"], hex(value)))

        def checkpoint(name):
            def hook(uc, a, s, u):
                if name not in rec["checkpoints"]:
                    rec["checkpoints"][name] = {"n": st["n"], "blocks": rec["blocks"].hexdigest(),
                                                "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]}
            return hook

        def on_flash(uc, a, s, u):
            sp = uc.reg_read(dspboot.UC_M68K_REG_A7)
            rec["flash_reads"].append((hex(be32(uc, sp + 4)), be32(uc, sp + 8)))

        if not os.environ.get("P1_NO_BLOCKS"):           # a Wishes boot segfaults unicorn with it (2026-11-24)
            uc.hook_add(UC_HOOK_BLOCK, on_block)
        if not os.environ.get("P1_NO_MMIO"):
            for lo, hi in MMIO:
                uc.hook_add(UC_HOOK_MEM_WRITE, on_mmio, begin=lo, end=hi)
        uc.hook_add(UC_HOOK_CODE, checkpoint("main"), begin=MAIN, end=MAIN)
        uc.hook_add(UC_HOOK_CODE, checkpoint("decision"), begin=DECISION, end=DECISION)
        fr = symbols.resolve(image).flash_read          # the DN2's own read routine (dspboot plays it)
        uc.hook_add(UC_HOOK_CODE, on_flash, begin=fr, end=fr)

    m, st, stop = boot(guest, image, limit, holder, pre)
    rec["checkpoints"]["end"] = {"n": st["n"], "blocks": rec["blocks"].hexdigest(), "mmio": rec["mmio"].hexdigest(),
                                 "mmio_n": rec["mmio_n"]}
    rec["ram"] = ram_pages(m.uc)
    rec["stop"] = str(stop)
    rec["sharc_sha"] = hashlib.sha256(rec["sharc"]).hexdigest()
    rec["sharc_n"] = len(rec["sharc"])
    return rec


def ram_diff(direct: dict, chain: dict, host: dict, exclude, chunk: int = 1 << 20) -> dict:
    """-> bytes where chain != direct, split into 'host byte left' and 'divergent' (neither). In 1 MiB chunks (a whole
    128 MiB region at once took 1 GiB of int64 addresses: 2026-11-24, killed by its own cap)."""
    import numpy as np
    left = diverge = 0
    first = []
    for base, d in direct.items():
        c = chain.get(base)
        if c is None or c == d:
            continue
        h = host.get(base, b"")
        n = min(len(d), len(c))
        for off in range(0, n, chunk):
            k = min(chunk, n - off)
            dv = np.frombuffer(d, np.uint8, k, off)
            cv = np.frombuffer(c, np.uint8, k, off)
            if np.array_equal(dv, cv):
                continue
            hb = h[off:off + k]
            hv = np.frombuffer(hb + bytes(k - len(hb)), np.uint8)
            a0 = base + off
            keep = np.ones(k, bool)
            for lo, hi in exclude:
                i, j = max(lo - a0, 0), min(hi - a0, k)
                if i < j:
                    keep[i:j] = False
            diff = (dv != cv) & keep
            bad = diff & (cv != hv)
            left += int((diff & (cv == hv)).sum())
            diverge += int(bad.sum())
            if len(first) < 20 and bad.any():
                first += [hex(a0 + int(x)) for x in np.flatnonzero(bad)[:20 - len(first)]]
    for base in chain.keys() - direct.keys():
        left += sum(1 for b in chain[base] if b)
    return {"host_bytes_left": left, "divergent_bytes": diverge, "first_divergent": first}


def compare(a: dict, b: dict) -> dict:
    out = {}
    for k in ("main", "decision", "end"):
        x, y = a["checkpoints"].get(k), b["checkpoints"].get(k)
        out[k] = "equal" if x == y else {"direct": x, "other": y}
    out["sharc"] = "equal" if (a["sharc_sha"], a["sharc_n"]) == (b["sharc_sha"], b["sharc_n"]) else \
        {"direct": a["sharc_n"], "other": b["sharc_n"]}
    out["flash_reads"] = "equal" if a["flash_reads"] == b["flash_reads"] else "differ"
    out["nor_writes"] = {"direct": a["nor"], "other": b["nor"]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("host", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--limit", type=int, default=150_000_000)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    _, h_img, h_st = sections(a.host)
    _, g_img, g_st = sections(a.guest)
    staged = g_st[3] + g_st[7] + g_st[8]
    host = host_ram(a.host, h_img, 200_000_000)
    print(f"host: reached the decision point {host['reached']} at {host['n']:,}", flush=True)
    direct = guest_run(a.guest, g_img, a.limit)
    control = guest_run(a.guest, g_img, a.limit)
    chain = guest_run(a.guest, g_img, a.limit, under=host["pages"], staged=staged, host_packed3=h_st[3])
    poison_ram = {quickboot.DDR: bytes([0xA5]) * quickboot.DDR_BYTES}     # RAM as a power-on might leave it
    poison = guest_run(a.guest, g_img, a.limit, under=poison_ram, staged=staged, host_packed3=h_st[3])
    excl = [(WINDOW, WINDOW + len(staged) + 4096), (BOOT_BUF, BOOT_BUF + len(h_st[3]) + 4096)]
    out = {"host": a.host.name, "guest": a.guest.name, "limit": a.limit, "host_decision_n": host["n"],
           "overlay": chain["overlay"], "stops": [direct["stop"], control["stop"], chain["stop"]],
           "control_vs_direct": compare(direct, control), "chain_vs_direct": compare(direct, chain),
           "ram_control": ram_diff(direct["ram"], control["ram"], {}, excl),
           "ram_chain": ram_diff(direct["ram"], chain["ram"], host["pages"], excl),
           "poison_vs_direct": compare(direct, poison),
           "ram_poison": ram_diff(direct["ram"], poison["ram"], poison_ram, excl),
           "flash_reads": direct["flash_reads"][:40], "flash_reads_n": len(direct["flash_reads"]),
           "checkpoints": direct["checkpoints"]}
    print(json.dumps(out, indent=1, default=str), flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
