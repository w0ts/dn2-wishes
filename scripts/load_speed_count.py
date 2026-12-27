"""Instructions per 64 KB of the sample loader's ColdFire steps (docs/design/sampling/load-speed.md), in unicorn.

    python scripts/load_speed_count.py SYMS.json

SYMS.json: scripts/load_speed_syms.py's output (every symbol, statics too, of the committed C chunk). The committed
src/dnfw/mods/waverider_code.json's edits and chunks are written over stock 1.12's MAIN OS (scratch/sec112, as
scratch/upload-speed/count.py does). The +Drive driver (0x4012C87A read, 0x4012CA60 write) is a stub that fills the
buffer from a Python image and returns 0: the eMMC's own time is the DN2's (the store probe measured it), not here.
Counts what our code runs, nothing timed. Measures:

  read    link.c's load_poll (inlined in smp_boot, counted as the pass minus an idle pass), L_READ of one K_FRAMES chunk (the +Drive read stubbed, the overview and the slices' columns)
  verify  load_poll, L_VERIFY with the DSP's status matching (the two sums, the slot's byte sums)
  tdm     smp_tdm, one audio period with a job running, minus one with none (the packet's 124 words)
  an      smp_boot with the analysis running (analyse_poll, the slice editor's 1,024 columns), minus one without
"""

from __future__ import annotations

import bisect
import collections
import json
import os
import pathlib
import random
import struct
import sys

from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_MODE_BIG_ENDIAN, Uc, UcError
from unicorn.m68k_const import UC_CPU_M68K_ANY, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC, UC_M68K_REG_SR

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEC3 = pathlib.Path(os.environ.get("DT2_SECTIONS", ROOT / "scratch/sec112")) / "section_3_MAIN_OS.bin"
BASE = 0x40000400
BLK_READ, BLK_WRITE = 0x4012C87A, 0x4012CA60
BLK_READY, BLK_SECTORS = 0x4461C68C, 0x4461C6B0
STORE_SECTOR = 0x600000
MIRROR = 0x46B00000
STAGE0, STAGE3 = MIRROR + 0x10000, MIRROR + 0x40000
POOL_DDR, POOL_MAGIC = 0x84000000, 0x31504D53
STATUS_MAGIC, LINK_SEED, REPLY_TAIL_AT, CMD_VERIFY = 0x5A00, 0x1D0F, 0xA9C, 7
L_READ, L_VERIFY = 1, 3
K_FRAMES = 1
CHUNK = 0x10000
RET, SP = 0x4F000000, 0x4F0F0000


class Box:
    def __init__(self, syms: dict[str, int], kinds: dict[str, str] | None = None) -> None:
        J = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
        self.S = syms
        text = sorted((a, n) for n, a in syms.items() if (kinds or {}).get(n, "").lower() == "t")
        self.tk = [a for a, _ in text]
        self.tn = [n for _, n in text]
        self.prof = False
        u = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        u.ctl_set_cpu_model(UC_CPU_M68K_ANY)
        u.mem_map(0x40000000, 0x10000000)
        u.mem_map(0x80000000, 0x20000)
        u.mem_map(0xFC000000, 0x1000000)
        u.mem_write(BASE, SEC3.read_bytes())
        for e in J["edits"]:
            u.mem_write(e["va"], bytes.fromhex(e["new"]))
        for c in J.values():
            if isinstance(c, dict) and "load" in c and "code" in c:
                u.mem_write(c["load"], bytes.fromhex(c["code"]))
        u.mem_write(RET, b"\x4e\x71" * 8)
        for a in (BLK_READ, BLK_WRITE, 0x401236D2, 0x40001896, 0x4000155C, 0x400013A6, 0x4000141A, 0x400044CA):
            u.mem_write(a, b"\x70\x00\x4e\x75")           # moveq #0,d0; rts
        u.mem_write(BLK_READY, struct.pack(">I", 1))
        u.mem_write(BLK_SECTORS, struct.pack(">I", 0x3A00000))
        self.u = u
        self.image = bytearray()
        self.hdr_sector = b""
        self.reads_b = 0
        self.count = 0
        self.by = collections.Counter()
        self.reads = 0
        u.hook_add(UC_HOOK_CODE, self._code)

    def _code(self, u, pc, size, _) -> None:
        self.count += 1
        if self.prof:
            i = bisect.bisect_right(self.tk, pc) - 1
            self.by[self.tn[i] if i >= 0 and pc < 0x46B00000 else f"stock {pc & ~0xFFF:#x}"] += 1
        if pc == BLK_READ:                              # (sector, bytes, buf): the image's bytes into buf
            sp = u.reg_read(UC_M68K_REG_A7)
            sector, n, buf = struct.unpack(">III", u.mem_read(sp + 4, 12))
            off = (sector - STORE_SECTOR - 1) * 512
            if off == -512 and self.hdr_sector:          # the image's header sector
                u.mem_write(buf, self.hdr_sector[:n])
            elif 0 <= off and off + n <= len(self.image):
                u.mem_write(buf, bytes(self.image[off:off + n]))
            self.reads += 1
            self.reads_b += n

    def w32(self, name_or_addr, v: int) -> None:
        a = self.S[name_or_addr] if isinstance(name_or_addr, str) else name_or_addr
        self.u.mem_write(a, struct.pack(">I", v & 0xFFFFFFFF))

    def r32(self, name: str) -> int:
        return struct.unpack(">I", self.u.mem_read(self.S[name], 4))[0]

    def call(self, f: str | int, *args: int) -> int:
        a = self.S[f] if isinstance(f, str) else f
        sp = SP - 4 * len(args) - 4
        self.u.mem_write(sp, struct.pack(">I", RET) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
        self.u.reg_write(UC_M68K_REG_SR, 0x2700)
        self.u.reg_write(UC_M68K_REG_A7, sp)
        self.count = 0
        self.reads = 0
        self.by.clear()
        try:
            self.u.emu_start(a, RET, count=200_000_000)
        except UcError as e:
            raise SystemExit(f"{f}: {e} at {self.u.reg_read(UC_M68K_REG_PC):#x}")
        assert self.u.reg_read(UC_M68K_REG_PC) == RET
        return self.count


def le_words(b: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(b) // 4}I", b))


def setup_pool(x: Box, frames: int, fmt: int) -> int:
    """one slot (bank A's 0) of FRAMES frames at pool offset 0x1000; -> its bytes"""
    fb = 2 if fmt == 1 else 4
    n = (frames * fb + 511) & ~511
    rnd = random.Random(1)
    x.image = bytearray(0x1000 + n + CHUNK)
    x.image[0x1000:0x1000 + n] = rnd.randbytes(n)
    d = bytearray(0x1000)
    struct.pack_into("<II", d, 0, POOL_MAGIC, 1)
    struct.pack_into("<IIII", d, 8, POOL_DDR + 0x1000, frames, 48000, fmt)
    d[2056:2063] = b"TESTSMP"
    x.u.mem_write(MIRROR, bytes(d))
    x.w32("smp_dir_ok", 1)
    return n


def status_words(seq: int, a: int, b: int) -> bytes:
    h = [0] * 16
    h[0] = STATUS_MAGIC
    h[10], h[11], h[12], h[13], h[14] = a & 0xFFFF, a >> 16, b & 0xFFFF, b >> 16, seq & 0xFFFF
    h[15] = (LINK_SEED + sum(h[:15])) & 0xFFFF
    return struct.pack(">16H", *h)


def measure_load(x: Box, frames: int, fmt: int) -> dict[str, int]:
    setup_pool(x, frames, fmt)
    x.w32("smp_booted", 2)                                        # (link.c's load_poll is inlined in smp_boot)
    x.w32("smp_lstate", 0)
    bases = [(x.call("smp_boot"), x.reads) for _ in range(6)]
    print("idle passes (instructions, +Drive reads):", bases)
    base = bases[-1][0]
    x.prof = True
    x.call("smp_boot")
    print("the next chunk's read pass, by function:", x.by.most_common(10))
    x.prof = False
    off = 0x1000 + 2 * CHUNK                                      # a chunk in the slot's middle
    x.w32("l_kind", K_FRAMES)
    x.w32("l_off", off)
    x.w32("l_end", off + 4 * CHUNK)
    x.w32("l_entry", 0)
    x.w32("l_slot", 0)
    x.w32("smp_lstate", L_READ)
    read = x.call("smp_boot") - base
    assert x.r32("smp_lstate") == 2 and x.reads == 1, (x.r32("smp_lstate"), x.reads)
    # L_VERIFY: the DSP's sums as the ColdFire computes them, the seq the command took
    x.w32("smp_lstate", L_VERIFY)
    seq = x.r32("l_vseq")
    words = le_words(bytes(x.u.mem_read(STAGE0, CHUNK)))
    sa = sb = 0
    for w in words:
        sa = (sa + w) & 0xFFFFFFFF
        sb = (sb + sa) & 0xFFFFFFFF
    rp = x.S.get("skl_rpub")
    at = (struct.unpack(">I", x.u.mem_read(rp, 4))[0] if rp else 0x800053A4) + REPLY_TAIL_AT
    if not (0x80000000 <= at < 0x80020000 or 0x40000000 <= at < 0x50000000):
        at = 0x800053A4 + REPLY_TAIL_AT
        x.w32(rp, 0x800053A4)
    x.u.mem_write(at, status_words(seq, sa, sb))
    walk0 = x.r32("smp_walk")
    x.prof = True
    verify = x.call("smp_boot") - base
    print("verify pass, by function:", x.by.most_common(8))
    x.call("smp_boot")
    print("the next chunk's read pass, by function:", x.by.most_common(10))
    x.prof = False
    assert x.r32("smp_walk") == walk0 + CHUNK, "the chunk did not check out"
    return {"pass_idle": base, "read": read, "verify": verify}


def measure_tdm(x: Box) -> dict[str, int]:
    x.w32("smp_tables", 2)
    x.w32("job_data", 0)
    for k in range(400):
        x.call("smp_tdm", k & 1)
    idle = sorted(x.call("smp_tdm", k & 1) for k in range(64))
    x.w32("job_base", 0x1000 // 4)
    x.w32("job_n", CHUNK // 4)
    x.w32("job_fast_next", 0)
    x.w32("job_data", STAGE0)
    busy = []
    while x.r32("job_fast_next") < CHUNK // 4 and len(busy) < 400:
        busy.append(x.call("smp_tdm", len(busy) & 1))
    x.w32("job_data", 0)
    mid = idle[len(idle) // 2]
    return {"idle_period_median": mid, "idle_min": idle[0], "idle_max": idle[-1],
            "busy_period_median": sorted(busy)[len(busy) // 2], "periods": len(busy),
            "chunk_total_over_idle": sum(busy) - mid * len(busy)}


def measure_analysis(x: Box, frames: int, fmt: int) -> dict[str, int]:
    setup_pool(x, frames, fmt)
    x.w32("smp_booted", 2)
    x.w32("smp_lstate", 0)
    base = [x.call("smp_boot") for _ in range(3)]
    x.call("smp_analyse", 0)
    assert x.r32("an_state") == 1, "the analysis did not start"
    with_an = []
    for _ in range(3):
        a0 = x.r32("an_at")
        c = x.call("smp_boot")
        assert x.r32("an_at") == a0 + CHUNK, "analyse_poll did not take a chunk"
        with_an.append(c)
    return {"pass_without": min(base), "pass_with": min(with_an), "chunk": min(with_an) - min(base)}


def main() -> int:
    syms = json.loads(pathlib.Path(sys.argv[1]).read_text())
    assert syms["same"], "the symbols are not the committed build's"
    out = {}
    for name, frames, fmt in (("mono int16", 5_000_000, 1), ("stereo int16", 2_500_000, 2)):
        x = Box(syms["symbols"], syms["kinds"])
        out[name] = {**measure_load(x, frames, fmt), **{f"an_{k}": v for k, v in
                                                        measure_analysis(Box(syms["symbols"]), frames, fmt).items()}}
    out["tdm"] = measure_tdm(Box(syms["symbols"]))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
