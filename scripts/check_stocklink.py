"""csrc/stocklink against stock: the same bytes, under Unicorn (the coupled emulator never reaches this code: the
DSPI never reports a transfer done there, and no USB host streams).

    python scripts/check_stocklink.py dev SECTION_3 BASE_CODE.json OURS_CODE.json {CHECK|all} [--n N] [--seed S]
                                      [--negative]
    python scripts/check_stocklink.py gate STOCK_SECTION_3 BUILD_SECTION_3 CODE.json [--seed S]   (the gate's linkfast)

dev: two machines, stock 1.12's MAIN OS with BASE's waverider edits and chunks (main, before csrc/stocklink), and the
same with OURS'. gate: the build's own section 3 (every mod's edits), and the same with each stocklink site
(dnfw.waverider.coldfire STOCKLINK_SITES) put back to stock's bytes, both with CODE's chunks; every site the build
edits must be covered by a check that runs, with its negative controls; a build with no site edited
(DN2_STOCK_LINK_FAST off) has nothing to prove. Each trial seeds both machines with the same random memory, runs the
same stock entry in both, and compares: every byte either wrote (outside the waverider chunks, whose layouts may
differ, and the stack below the final sp: dead), the ordered list of peripheral writes (0xec000000.., 0xfc000000..),
the registers the code after reads, and for the MAC the accumulator, its extension and MACSR. It counts the
instructions each side ran, and the uncached (DDR alias) loads and stores.

  fill    0x400cf922 (the SPI frame routine, the staging fill and the reply copy) with random frames, staging,
          lengths, boot lengths (a DSP restart sets it again), DSPI states, reply copies or none
  rcopy   the reply copy alone: stock's memcpy against skl_rcopy, random areas, lengths and overlaps; every register
  tx      the audio interrupt's transmit-fill part (0x40025f56 .. after the smp_tdm hook) over runs of frames: modes
          5, 6 (Overbridge) and others switched at random (also between the two mode reads), the USB-in flag and its
          slot bytes (outside 0..15 too), packets sent or not, halves alternating or not, the interrupt re-installed
          after garbage in both halves (the service interrupt), the SSI init's clear; the halves after every frame
  obbuild the mode-6 packet builder 0x40003118 (csrc/obfast): random receive halves, records, packet state and
          USB controller registers, three frames a trial, overlapping areas too
  obcue   (2026-12-20) the same builder with a track cued in Overbridge mode (cue_route, a random track a trial): ours =
          stock's bytes with the cued track's pair copied raw over channels 40 / 41 of every sample stock's loop made
          (when asked), then the track's own channel zeroed (2026-12-21, asked or not)
  obin    the Overbridge input 0x40003376 (csrc/obfast): random USB receive descriptor chains and buffers, the state,
          three frames a trial, a buffer over the transmit half too
  obbad   (2026-12-18) the same routine given broken blocks by the host: byte 0 of 8..127 and 0x80..0xff, alone and several
          in a row, between good ones: the same bytes as stock given byte 0 as 7 or as 0, nothing written below the half
  rxclr   mode 6's receive-half clear (0x400279e8 .. 0x40027a10, csrc/stocklink skl_rxclr): the half H (2 KB) and
          the 84 B at 0x800053c0, random halves, SRAM and H; every register, the flags, the arguments left pushed
          (obin also covers csrc/obfast obf_clr, the Overbridge input's transmit-half clear, 2026-11-21)
  usbout  mode 5's USB out (0x400276a2 .. 0x40027768): the stream flag, mono flag and both channel bytes over their
          whole range, both halves, random receive halves and reply records, a random accumulator and MACSR mode
  rflip   (2026-12-02, reply2x: csrc/stocklink 10., docs/design/system/reply-double-buffer.md) the reply as a flipped
          double buffer against stock's copy, over runs of frames: each push's transfer done at once (the same reply
          into stock's RB0 and ours' skl_rdst), EOQF seen or not, the link length changed at times, service pushes;
          every SRAM byte through the view (ours' buffers' roles mapped onto stock's) and stock's raw getter 0x400cfbf4
  rsites  each stock instruction reply2x replaces (dnfw.waverider.coldfire REPLY2X_SITES) alone, from random registers,
          flags, SRAM and roles: registers and pushed longs through the view, the flags stock's instruction keeps

reply2x: ours' two reply buffers swap roles; every comparison maps stock's RB0/RB1 onto ours' through the view
(Pair.view), and every check starts ours in a random phase (Pair.phase).

--negative runs each with deliberate faults in ours and must find a difference (else the check proves nothing).
Exit 0 only if every trial matched (and every fault was found).
"""
from __future__ import annotations

import argparse
import json
import random
import pathlib
import struct
import sys

from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MODE_BIG_ENDIAN, Uc
from unicorn.m68k_const import (UC_CPU_M68K_CFV4E, UC_M68K_REG_A0, UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0,
                                UC_M68K_REG_PC, UC_M68K_REG_SR)

BASE = 0x40000400
DREG = [UC_M68K_REG_D0 + i for i in range(8)]
AREG = [UC_M68K_REG_A0 + i for i in range(8)]
SCRATCH = 0x47F00000                     # our harness code and the stack (inside the mapped RAM, no build uses it)
STACK_TOP = 0x47FF0000
FP_FRAME = STACK_TOP + 0x1000            # the interrupt's frame (fp), above the stacks
HALT = SCRATCH                           # a nop: every run stops here
SNIP = SCRATCH + 0x100                   # MAC snippets
PERIPH = ((0xEC000000, 0xEC100000), (0xFC000000, 0xFD000000))
RAM = ((0x40000000, 0x48000000), (0x4E000000, 0x50000000), (0x80000000, 0x80010000))
TX, RX = 0x4E6E8100, 0x4E6E7100
STAGE_AT, STAGE_N = 0x80002510, 1374 * 4              # (cfcpu) the DSPI staging, 1,374 PUSHR longs
CNT_AT = 0x80002510 + 4 * 21 + 2        # 2026-11-26 (link-wd): the frame counter, entry 21's data half (frame bytes 42..43)
# 2026-12-02 (reply2x, csrc/stocklink 10.): the reply's two buffers. Stock: eDMA 28 fills RB0, the link call copies it
# into RB1, every reader reads RB1. Ours may have them swapped (skl_rpub = RB0, skl_rdst = RB1). Every comparison then
# goes through the view: stock's RB1 is ours' skl_rpub, stock's RB0 ours' skl_rdst (bytes, the TCD 28 destination
# written, registers and stacked longs that hold an address in them).
RB0, RB1, RLEN = 0x80001A20, 0x800053A4, 2748
TCD28_DADDR = 0xFC045390


def in_reply(v: int, incl_end: bool = False) -> bool:
    e = RLEN + (1 if incl_end else 0)
    return RB0 <= v < RB0 + e or RB1 <= v < RB1 + e


class Machine:
    def __init__(self, img: bytes, code: dict, name: str):
        """IMG: section 3 as this machine runs it; CODE: the waverider chunks loaded beside it"""
        self.name, self.code = name, code
        uc = self.uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)
        for lo, hi in RAM + PERIPH:
            uc.mem_map(lo, hi - lo)
        uc.mem_write(BASE, bytes(img))
        self.chunks = []
        for k in ("chunk", "c_chunk", "c_cold_chunk", "machines_chunk", "flt_chunk"):   # 2026-12-28: + the cold half (layer A)
            if k in code:
                b = bytes.fromhex(code[k]["code"])
                uc.mem_write(code[k]["load"], b)
                self.chunks.append((code[k]["load"], code[k]["load"] + len(b) + 0x40000))   # + its BSS (generous)
        if "fr_ram" in code["layout"]:                   # 2026-11-28: the frame record ring is our RAM, as the chunks are
            self.chunks.append((code["layout"]["fr_ram"], code["layout"]["fr_ram"] + 0xB000))
        uc.mem_write(HALT, b"\x4e\x71" * 8)
        # MAC snippets: set acc0 = d1, macsr = d2 (then halt); read acc0 -> d0, macsr -> d1, accext01 -> d3
        uc.mem_write(SNIP, bytes.fromhex("a101a902") + b"\x4e\xf9" + struct.pack(">I", HALT))
        uc.mem_write(SNIP + 0x20, bytes.fromhex("a180a981ab83") + b"\x4e\xf9" + struct.pack(">I", HALT))
        self.writes, self.pwrites, self.count, self.unc_w, self.unc_r = {}, [], 0, 0, 0
        self.hooks = {}
        self.byterev = False
        uc.hook_add(UC_HOOK_MEM_WRITE, self._w)
        uc.hook_add(UC_HOOK_MEM_READ, self._r, begin=0x4E000000, end=0x4FFFFFFF)
        uc.hook_add(UC_HOOK_CODE, self._c)

    def sym(self, s):
        return self.code["c_text_symbols"].get(s) or self.code["layout"][s]

    def _w(self, uc, access, addr, size, value, data):
        for lo, hi in PERIPH:
            if lo <= addr < hi:
                self.pwrites.append((addr, size, value & ((1 << 8 * size) - 1)))
                return
        if 0x4E000000 <= addr < 0x50000000:
            self.unc_w += 1                              # an uncached (DDR alias) store
        for i in range(size):
            self.writes[addr + i] = 1

    def _r(self, uc, access, addr, size, value, data):
        self.unc_r += 1                                  # an uncached (DDR alias) load

    def _c(self, uc, addr, size, data):
        self.count += 1
        if self.byterev:                                 # the core stops at ColdFire ISA_C's `byterev %dN` (0x02c0 + N): done here
            op = struct.unpack(">H", bytes(uc.mem_read(addr, 2)))[0]
            if op & 0xFFF8 == 0x02C0:
                reg = DREG[op & 7]
                uc.reg_write(reg, int.from_bytes((uc.reg_read(reg) & 0xFFFFFFFF).to_bytes(4, "big"), "little"))
                uc.reg_write(UC_M68K_REG_PC, addr + 2)
        h = self.hooks.get(addr)
        if h:
            h(self)

    def run(self, start, until, limit=5_000_000):
        try:
            self.uc.emu_start(start, until, count=limit)
        except Exception as e:                           # noqa: BLE001  (where, for the report)
            pc = self.uc.reg_read(UC_M68K_REG_PC)
            regs = " ".join(f"{v:#x}" for v in self.regs())
            raise RuntimeError(f"{self.name}: {e} at pc {pc:#x} (from {start:#x}); d0-d7 a0-a7 {regs}") from e
        pc = self.uc.reg_read(UC_M68K_REG_PC)
        assert pc == until, f"{self.name}: stopped at {pc:#x}, not {until:#x}"

    def ret(self):
        """emulate an rts from the hook at a function's entry"""
        sp = self.uc.reg_read(UC_M68K_REG_A7)
        ra = struct.unpack(">I", self.uc.mem_read(sp, 4))[0]
        self.uc.reg_write(UC_M68K_REG_A7, sp + 4)
        self.uc.reg_write(UC_M68K_REG_PC, ra)

    def long(self, a):
        return struct.unpack(">I", self.uc.mem_read(a, 4))[0]

    def put(self, a, b):
        self.uc.mem_write(a, b)

    def regs(self):
        return [self.uc.reg_read(r) & 0xFFFFFFFF for r in DREG + AREG]

    def mac(self):
        self.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x100)
        keep = self.regs()
        self.run(SNIP + 0x20, HALT)
        out = (self.uc.reg_read(DREG[0]) & 0xFFFFFFFF, self.uc.reg_read(DREG[1]) & 0xFFFFFFFF,
               self.uc.reg_read(DREG[3]) & 0xFFFFFFFF)
        for r, v in zip(DREG + AREG, keep):
            self.uc.reg_write(r, v)
        return out

    def set_mac(self, acc, macsr):
        self.uc.reg_write(DREG[1], acc)
        self.uc.reg_write(DREG[2], macsr)
        self.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x100)
        self.run(SNIP, HALT)

    def begin(self):
        self.writes, self.pwrites, self.count, self.unc_w, self.unc_r = {}, [], 0, 0, 0

    def ours(self, a):
        return any(lo <= a < hi for lo, hi in self.chunks)


def applied(sec3: bytes, code: dict) -> bytes:
    """stock's section 3 with CODE's waverider edits"""
    img = bytearray(sec3)
    for e in code["edits"]:
        at = e["va"] - BASE
        old, new = bytes.fromhex(e["stock"]), bytes.fromhex(e["new"])
        assert bytes(img[at:at + len(old)]) == old, f"{e['va']:#x} not stock"
        img[at:at + len(new)] = new
    return bytes(img)


class Pair:
    def __init__(self, img_base, code_base, img_ours, code_ours):
        self.args = (img_base, code_base, img_ours, code_ours)
        self.m = [Machine(img_base, code_base, "main"), Machine(img_ours, code_ours, "ours")]

    def fresh(self):
        return Pair(*self.args)

    def both(self, f):
        return [f(m) for m in self.m]

    def put(self, a, b):
        for m in self.m:
            m.put(a, b)

    # ---- 2026-12-02 (reply2x): the view of stock's reply buffers in ours -------------------------------------------
    def reply2x(self) -> bool:
        return "skl_rpub" in self.m[1].code["layout"]

    def swapped(self) -> bool:
        """ours' buffers' roles: False stock's (RB1 published), True swapped; a broken pair raises"""
        if not self.reply2x():
            return False
        o = self.m[1]
        pub, dst = o.long(o.sym("skl_rpub")), o.long(o.sym("skl_rdst"))
        if {pub, dst} != {RB0, RB1}:
            raise AssertionError(f"ours' reply roles broken: rpub {pub:#x} rdst {dst:#x}")
        return pub == RB0

    def view(self):
        """-> v(a, incl_end=False): stock's address A as ours holds it now (an involution: also ours' -> stock's)"""
        sw = self.swapped()

        def v(a: int, incl_end: bool = False) -> int:
            if not sw:
                return a
            e = RLEN + (1 if incl_end else 0)
            if RB1 <= a < RB1 + e:
                return RB0 + (a - RB1)
            if RB0 <= a < RB0 + e:
                return RB1 + (a - RB0)
            return a
        return v

    def phase(self, rng, p_swap=0.5) -> bool:
        """ours' roles set at random, its buffers' bytes swapped to match (stock's memory as ours holds it)"""
        if not self.reply2x():
            return False
        o = self.m[1]
        sw = rng.random() < p_swap
        pub, dst = (RB0, RB1) if sw else (RB1, RB0)
        for name, val in (("skl_rpub", pub), ("skl_rdst", dst)):
            o.put(o.sym(name), struct.pack(">I", val))
        if sw:
            x, y = bytes(o.uc.mem_read(RB0, RLEN)), bytes(o.uc.mem_read(RB1, RLEN))
            o.put(RB0, y)
            o.put(RB1, x)
        return sw

    def pw_ours(self) -> list:
        """ours' peripheral writes, the TCD 28 destination as stock's address"""
        v = self.view()
        return [(ad, sz, v(val) if ad == TCD28_DADDR else val) for ad, sz, val in self.m[1].pwrites]

    def compare(self, what, regs_skip=(), sp_floor=None, skip=()):
        """-> a list of differences (empty: the same). SKIP: addresses left out (a declared exception, checked apart).
        Through the view (reply2x): stock's byte at x against ours' at v(x); a differing long that holds a reply
        address in stock and the same address through the view in ours is the same."""
        a, b = self.m
        diffs = []
        v = self.view()
        addrs = sorted(x for x in set(a.writes) | {v(y) for y in b.writes} if not a.ours(x) and not b.ours(v(x))
                       and not (sp_floor is not None and SCRATCH <= x < sp_floor) and x not in skip)
        cuts = {RB0, RB0 + RLEN, RB1, RB1 + RLEN}
        # the bytes either side wrote, read back from both (runs of consecutive addresses, cut at the buffers' edges)
        i = 0
        while i < len(addrs) and not diffs:
            j = i
            while j + 1 < len(addrs) and addrs[j + 1] == addrs[j] + 1 and j - i < 4096 and addrs[j + 1] not in cuts:
                j += 1
            lo, n = addrs[i], addrs[j] - addrs[i] + 1
            x, y = bytes(a.uc.mem_read(lo, n)), bytes(b.uc.mem_read(v(lo), n))
            k = 0
            while x != y and k < n:
                k = next((t for t in range(k, n) if x[t] != y[t]), n)
                if k == n:
                    break
                w = (lo + k) & ~3
                sa, sb = a.long(w), b.long(v(w))
                if sa != sb and in_reply(sa, True) and sb == v(sa, True):
                    k = w + 4 - lo                       # a reply address, the same through the view
                    continue
                diffs.append(f"{what}: memory {lo + k:#x}: main {x[k]:02x} ours {y[k]:02x}"
                             + (f" (ours at {v(lo + k):#x})" if v(lo + k) != lo + k else ""))
                break
            i = j + 1
        pb = self.pw_ours()
        if a.pwrites != pb:
            diffs.append(f"{what}: peripheral writes differ ({len(a.pwrites)} / {len(pb)}): "
                         f"{next((p, q) for p, q in zip(a.pwrites + [None], pb + [None]) if p != q)}")
        ra, rb = a.regs(), b.regs()
        names = [f"d{i}" for i in range(8)] + [f"a{i}" for i in range(8)]
        for n_, x, y in zip(names, ra, rb):
            if n_ not in regs_skip and x != y and not (in_reply(x, True) and y == v(x, True)):
                diffs.append(f"{what}: {n_} main {x:#x} ours {y:#x}")
        return diffs


CHECKS: dict = {}                                        # name -> (check, its negative controls)


def rbytes(rng, n):
    return rng.getrandbits(8 * n).to_bytes(n, "big") if n else b""


# ---- 1. the SPI frame routine --------------------------------------------------------------------------------
def check_fill(p: Pair, rng, n, neg=False):
    bad, counts = 0, [0, 0, 0, 0, 0]
    if neg is True:                                           # a fault: the last entry's command left as 0x8001
        o = p.m[1]
        at = o.sym("skl_fill")
        code = bytes(o.uc.mem_read(at, 0x400))           # (2026-11-26: the link record before the fill)
        k = code.find(bytes.fromhex("30bc0801"))         # move.w #0x0801,(%a0) (2026-12-22, cfcpu: laid once)
        assert k >= 0, "skl_fill: the last entry's command not found"
        o.put(at + k, bytes.fromhex("30bc8001"))
    o = p.m[1]
    has_rec = "skl_pushes" in o.code["layout"]          # (2026-11-26: skl_fill's link record, csrc/stocklink)
    pushes0 = struct.unpack(">I", bytes(o.uc.mem_read(o.sym("skl_pushes"), 4)))[0] if has_rec else 0
    want_pushes = 0
    has_cnt = "skl_fcount" in o.code["layout"]          # (2026-11-26, link-wd: the frame counter)
    has_wd = "skl_wd_run" in o.code["layout"]           # (2026-11-26, link-wd: the push watchdog; check_wd holds it)
    counted = 0
    has_cmds = "skl_cmds" in o.code["layout"]           # (2026-12-22, cfcpu: the command halves laid, data only after)
    kept = 0
    for t in range(n):
        if has_wd:                                       # (each trial alone: a run of 16 skips is check_wd's)
            o.put(o.sym("skl_wd_run"), bytes(4))
        # (cfcpu) the staging's only writer is the routine itself: in most trials the staging is kept as the last
        # trial left it in ours (put into both, so they start the same) and ours' skl_cmds as it left it; else the
        # whole SRAM is random and ours' flag 0, as at a load. Negative control 'stale': the SRAM random, the flag 1.
        keep = has_cmds and neg != "stale" and t > 0 and rng.random() < 0.7
        stage = bytes(o.uc.mem_read(STAGE_AT, STAGE_N)) if keep else b""
        p.put(0x80000000, rbytes(rng, 0x10000))          # the SRAM: frame, staging, reply buffers
        if keep:
            p.put(STAGE_AT, stage)
            kept += bool(o.long(o.sym("skl_cmds")))
        elif has_cmds:
            o.put(o.sym("skl_cmds"), struct.pack(">I", 1 if neg == "stale" else 0))
        p.phase(rng)                                     # (2026-12-02, reply2x: ours' roles at random)
        boot = rng.choice([2748, 2748, 2748, 2800, 2900, 2688, 1000, 0, rng.randrange(0, 4000)])
        p.put(0x42441958, struct.pack(">I", boot))
        sr = rng.getrandbits(32) | (1 << 28) if rng.random() < 0.85 else rng.getrandbits(32) & ~(1 << 28)
        p.put(0xEC03802C, struct.pack(">I", sr))
        p.put(0xEC038000, rbytes(rng, 4))
        ln = rng.choice([2688, 2688, 2688, 2688, 2800, 2000, 1344, 0, rng.randrange(0, 2801)])
        args = (ln, 0x80005E60, rng.choice([2748, 0, 100]), rng.choice([0x800053A4, 0]))
        for m in p.m:
            m.begin()
            sp = STACK_TOP - 0x1000
            m.put(sp, struct.pack(">IIIII", HALT, *args))
            for r in DREG + AREG[:6]:
                m.uc.reg_write(r, 0x11110000 + r)
            m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
            m.uc.reg_write(UC_M68K_REG_A7, sp)
            m.run(0x400CF922, HALT)
        # 2026-11-26 (link-wd), THE ONE EXCEPTION: the frame counter. On the audio frame's push through the fast fill
        # (2,688 bytes, the boot's 2,748), ours writes its counter into entry 21's data half (the frame's bytes 42..43,
        # which stock's ColdFire never writes and stock's DSP never reads: docs/design/machines/drum.md "The frame counter"); those two
        # bytes alone are left out of the comparison and checked here: ours = the counter (1..0xFFFF, one more than the
        # last push's), stock = the frame's own bytes 42..43.
        fast = has_cnt and ln == 2688 and boot == 2748 and sr >> 28 & 1
        skip = (CNT_AT, CNT_AT + 1) if fast else ()
        d = p.compare(f"fill trial {t} (len {ln}, boot {boot}, done {sr >> 28 & 1})", regs_skip=("d1", "a0", "a1"),
                      sp_floor=STACK_TOP - 0x1000, skip=skip)
        if fast:
            cnt = o.long(o.sym("skl_fcount"))
            got_o = struct.unpack(">H", bytes(o.uc.mem_read(CNT_AT, 2)))[0]
            got_m = bytes(p.m[0].uc.mem_read(CNT_AT, 2))
            frame42 = bytes(p.m[0].uc.mem_read(0x80005E60 + 42, 2))
            if not (1 <= cnt <= 0xFFFF and got_o == cnt and got_m == frame42):
                d.append(f"fill trial {t}: the frame counter: ours {got_o:#x} (skl_fcount {cnt:#x}), "
                         f"stock {got_m.hex()} (the frame's {frame42.hex()})")
            counted += 1
        if d:
            bad += 1
            if bad <= 5:
                print("  " + "\n  ".join(d))
        want_pushes += bool(boot and sr >> 28 & 1)       # (the audio frame's push, past the link and SR tests)
        if ln == 2688 and boot == 2748 and sr >> 28 & 1 and args[3]:
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    if has_rec and not neg:                              # 2026-11-26 (t9): skl_fill's link record counts each push
        got = struct.unpack(">I", bytes(o.uc.mem_read(o.sym("skl_pushes"), 4)))[0] - pushes0
        if got != want_pushes:
            bad += 1
            print(f"  fill: skl_pushes counted {got} pushes, {want_pushes} were made")
        else:
            print(f"  fill: skl_pushes counted the {got} pushes made (of {n} trials)")
    if has_cnt and not neg:
        print(f"  fill: the frame counter checked on {counted} fast pushes (entry 21's data half, the one exception)")
    if has_cmds and not neg:
        print(f"  fill: {kept} trials began with the staging kept and its command halves laid (skl_cmds 1)")
    return bad, counts


CHECKS["fill"] = (check_fill, [True, "stale"])


def check_rcopy(p: Pair, rng, n, neg=False):
    bad, counts = 0, [0, 0, 0, 0, 0]
    o = p.m[1]
    if neg:                                              # a fault: the last byte of a copy not made
        at = o.sym("skl_rcopy0" if p.reply2x() else "skl_rcopy")   # (reply2x: the copy behind the flip's entry)
        code = bytes(o.uc.mem_read(at, 0x100))
        k = code.find(bytes.fromhex("12d8"))             # move.b (%a0)+,(%a1)+
        assert k >= 0, "skl_rcopy: move.b (%a0)+,(%a1)+ not found"
        o.put(at + k, bytes.fromhex("5288"))             # addq.l #1,%a0 (the store dropped)
    for t in range(n):
        p.put(0x80000000, rbytes(rng, 0x10000))
        n_ = rng.choice([2748, 2748, 2748, 0, 1, 31, 32, 33, 35, 64, 100, 2749, 2800, rng.randrange(0, 4000)])
        src = 0x80000000 + rng.randrange(0, 0x3000) * rng.choice([1, 1, 2]) // 2 * 2 + rng.choice([0, 0, 1, 2, 3])
        dst = rng.choice([src + rng.randrange(-64, 65), 0x80000000 + rng.randrange(0, 0x7000),
                          0x80000000 + rng.randrange(0, 0x7000) + rng.choice([1, 2, 3])])
        dst = max(dst, 0x80000000)                       # (inside the SRAM: an overlap below its start is not one)
        if rng.random() < 0.4:
            src, dst = 0x80001A20, 0x800053A4
        # (2026-12-02, reply2x) the link length and DSPI SR the flip reads, ours' roles (a copy of other areas than
        # the audio frame's is made as before, whatever the roles: stock's memcpy's bytes and registers)
        p.put(0x42441958, struct.pack(">I", rng.choice([2748, 2748, 2800, 0, 2000])))
        p.put(0xEC03802C, struct.pack(">I", rng.getrandbits(32)))
        p.phase(rng, 0.5 if (src, dst, n_) == (RB0, RB1, RLEN) else 0.0)
        for m, entry in zip(p.m, (0x40134770, p.m[1].sym("skl_rcopy"))):
            m.begin()
            sp = STACK_TOP - 0x1000
            m.put(sp, struct.pack(">IIII", HALT, dst, src, n_))
            for r in DREG + AREG[:7]:
                m.uc.reg_write(r, 0x44440000 + r)
            m.uc.reg_write(UC_M68K_REG_A7, sp)
            m.run(entry, HALT)
        d = p.compare(f"rcopy trial {t} (dst {dst:#x}, src {src:#x}, n {n_})", sp_floor=STACK_TOP - 0x1000)
        if d:
            bad += 1
            if bad <= 5:
                print("  " + "\n  ".join(d))
        if n_ == 2748 and dst == 0x800053A4:
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
    return bad, counts


CHECKS["rcopy"] = (check_rcopy, [True])


# ---- 2. the transmit half --------------------------------------------------------------------------------------
class TxWorld:
    """the scripted parts every frame: 0x40003ede (USB-in), 0x40003376 (Overbridge in), 0x4013831c, smp_tdm"""
    def __init__(self, p: Pair, rng):
        self.p, self.rng, self.plan = p, rng, {}
        for m in p.m:
            m.hooks[0x40003EDE] = self.usbin
            m.hooks[0x40003376] = self.obin
            m.hooks[0x4013831C] = lambda m_: m_.ret()
            m.hooks[m.sym("smp_tdm")] = self.tdm

    def usbin(self, m):
        m.put(0x4664BF4C, self.plan["usbin"])
        if self.plan.get("mode2") is not None:
            m.put(0x4058F2A8, struct.pack(">I", self.plan["mode2"]))
        m.ret()

    def obin(self, m):
        sp = m.uc.reg_read(UC_M68K_REG_A7)
        half = m.long(sp + 4)
        for f, data in self.plan["ob"]:
            m.put(half + 64 * f, data)
        m.ret()

    def tdm(self, m):
        if self.plan["send"]:
            h = self.plan["h"]
            for i, u in enumerate(self.plan["packet"]):
                m.put(TX + (h << 11) + 4 * (16 * (i >> 3) + 8 + (i & 7)), struct.pack(">I", u))
            s = m.sym("smp_tdm_sent")
            m.put(s, struct.pack(">I", (m.long(s) + 1) & 0xFFFFFFFF))
        m.ret()


def check_tx(p: Pair, rng, frames, neg=None):
    w = TxWorld(p, rng)
    o = p.m[1]
    if neg == "after":                                   # a fault: the deferred clears never made
        at = o.sym("skl_tx_after")
        o.put(at, b"\x4e\x75")
    elif neg == "install":                               # a fault: the re-install vouches for the halves
        at = o.sym("skl_isr_install")
        o.put(at + 2, b"\x4e\x71" * 3)
    elif neg == "column":                                # a fault: a column's 32 clears start one frame late
        code = bytes(o.uc.mem_read(o.sym("skl_mode5") - 0x400, 0x800))
        k = code.find(bytes.fromhex("2080214000402140"))  # move.l %d0,(%a0) ; move.l %d0,64(%a0) ; ...
        if k < 0:
            raise SystemExit("negative control: the clear's pattern not found")
        o.put(o.sym("skl_mode5") - 0x400 + k, b"\x4e\x71")
    bad, counts, h = 0, [0, 0, 0, 0, 0], 0
    p.put(TX, rbytes(rng, 0x1000))                       # power-on: whatever the halves hold
    for t in range(frames):
        ev = rng.random()
        if ev < 0.03:                                    # the service interrupt wrote both halves, then the audio
            p.put(TX, rbytes(rng, 0x1000))              # interrupt is installed again
            for m in p.m:
                m.begin()
                m.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x100)
                m.run(0x40025576, 0x40025582)
        elif ev < 0.05:                                  # the SSI's init clears both halves
            p.put(TX, bytes(0x1000))
        h = h ^ 1 if rng.random() < 0.95 else h
        mode = rng.choices([5, 6, 4, 0, 7], [70, 12, 8, 5, 5])[0]
        flag = rng.random() < 0.6
        a = rng.choice([0, 1, 2, 3, 0, 1, 6, 7, 8, 15, 14, 9]) if rng.random() < 0.95 else rng.randrange(-128, 128)
        b = rng.choice([1, 0, 2, 3, 1, 7, 8, 15, 12]) if rng.random() < 0.95 else rng.randrange(-128, 128)
        w.plan = {"h": h, "usbin": rbytes(rng, 256), "send": rng.random() < 0.4,
                  "packet": [rng.getrandbits(32) for _ in range(256)],
                  "mode2": rng.choice([5, 6, 4]) if rng.random() < 0.05 else None,
                  "ob": [(f, rbytes(rng, 32 if rng.random() < 0.7 else 64)) for f in range(32) if rng.random() < 0.5]}
        p.put(0x4058F2A8, struct.pack(">I", mode))
        p.put(0x80005366, bytes([flag, a & 0xFF, b & 0xFF]))
        p.put(0x4058F884, rbytes(rng, 4))
        for m in p.m:
            m.begin()
            m.put(FP_FRAME - 56, struct.pack(">I", h))
            m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
            m.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x2000)
            for r in DREG + AREG[:6]:
                m.uc.reg_write(r, 0x22220000 + r)
            m.run(0x40025F56, 0x400260A0)
        d = p.compare(f"tx frame {t} (h {h}, mode {mode}, flag {flag:d}, A {a}, B {b}, send {w.plan['send']:d})",
                      sp_floor=STACK_TOP - 0x2000)
        x, y = (bytes(m.uc.mem_read(TX, 0x1000)) for m in p.m)
        if x != y:
            k = next(i for i in range(0x1000) if x[i] != y[i])
            d.append(f"tx frame {t}: transmit halves differ at {TX + k:#x}")
        if d:
            bad += 1
            if bad <= 5:
                print("  " + "\n  ".join(d))
            p.m[1].put(TX, x)                            # carry on from main's halves (one fault, one report)
        if mode == 5:
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    return bad, counts


CHECKS["tx"] = (check_tx, ["after", "install", "column"])


# ---- 3. mode 5's USB out --------------------------------------------------------------------------------------
FIXED = None                                             # --usb A,B,MONO: one setting only (for its counts)


def check_usbout(p: Pair, rng, n, neg=False):
    bad, counts = 0, [0, 0, 0, 0, 0]
    if neg:                                              # a fault: loop 2 reads A's value in place of B's
        o = p.m[1]
        at = o.sym("skl_usbout")
        code = bytes(o.uc.mem_read(at, 0x200))
        k = code.find(bytes.fromhex("202b002c"))         # move.l F_IX+8(%a3),%d0
        o.put(at + k, bytes.fromhex("202b0024"))         # ... F_IX+0
    for t in range(n):
        p.put(RX, rbytes(rng, 0x1000))
        p.put(0x800053A4, rbytes(rng, 2748))
        p.phase(rng)                                     # (2026-12-02, reply2x: the getter reads ours' published one)
        h = rng.randrange(2)
        stream = rng.random() < 0.9
        mono = rng.random() < 0.4
        if rng.random() < 0.8:
            a = rng.choice([0, 0, 0, 1, 2, 4, 6, 12, 13, 14, 15, 20, 40])
            b = rng.choice([a + 1, a + 1, a, a + 2, a - 1, 1, 0, 13, 14, 15, 16])
        else:
            a, b = rng.randrange(-128, 128), rng.randrange(-128, 128)
        b = max(-128, min(127, b))
        if FIXED:
            a, b, mono, stream = FIXED[0], FIXED[1], FIXED[2], True
        p.put(0x80005362, bytes([stream * rng.randrange(1, 256), mono * rng.randrange(1, 256), a & 0xFF, b & 0xFF]))
        p.put(0x4058F2A8, struct.pack(">I", 5))
        acc = rng.getrandbits(32)
        macsr = rng.choice([0x20, 0x20, 0x20, 0x00, 0x60, 0xA0, 0x30, 0x40])
        for m in p.m:
            m.begin()
            m.set_mac(acc, macsr)
            m.begin()
            m.put(FP_FRAME - 56, struct.pack(">I", h))
            m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
            m.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x2000)
            for r in DREG + AREG[:6]:
                m.uc.reg_write(r, 0x33330000 + r)
            m.run(0x400276A2, 0x40027768)
        d = p.compare(f"usbout trial {t} (stream {stream:d}, mono {mono:d}, A {a}, B {b}, h {h}, macsr {macsr:#x})",
                      regs_skip=("d6",), sp_floor=STACK_TOP - 0x2000)
        ma, mb = p.m[0].mac(), p.m[1].mac()
        if ma != mb:
            d.append(f"usbout trial {t}: acc0/macsr/accext main {ma} ours {mb}")
        if d:
            bad += 1
            if bad <= 5:
                print("  " + "\n  ".join(d))
        if stream:
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    return bad, counts


CHECKS["usbout"] = (check_usbout, [True])


# ---- csrc/usbfs: hook P, the first SETUP's port speed picks entry 5 (docs/design/system/usb-fs-audio.md section 6) ------------
def check_usbspeed(p: Pair, rng, n, neg=False):
    """Stock's `move.l #1000,%d0` at 0x40006f94 against hook P, on random modes, entry pointers, PORTSC words and registers.
    The same everywhere (every register, every byte written, the entry pointer) but when the mode is 5, the host is full speed
    (PSPD 00) and the entry is stock's or ours: then the pointer becomes ours and nothing else differs. NEG: ours reads the
    opposite speed (the comparison must see it)."""
    bad, counts = 0, [0, 0, 0, 0, 0]
    ours_entry = p.m[1].sym("usbfs_entry")
    stock5 = 0x40287AF0 + 5 * 40
    for t in range(n):
        mode = rng.choice([0, 1, 2, 3, 4, 5, 5, 5, 6])
        psp = rng.choice([0, 0, 1, 2, 2, 3])
        if mode in (2, 6) and psp in (0, 2):  # 2026-11-30: a full-speed host on mode 2 / 6 now switches to mode 5 (stock's own 0x40006c16), proved by
            psp = 1 if psp == 2 else 3         # scripts/emu_usb_fs.py's auto part, not by this window comparison (the NEG run's flipped speed must not reach it either)
        sc = (rng.getrandbits(32) & ~(3 << 26)) | (psp << 26)
        cur = rng.choice([stock5, stock5, ours_entry, ours_entry, stock5 + 40, 0, rng.getrandbits(32) & ~3])
        want = cur
        if mode == 5 and cur in (stock5, ours_entry):
            want = ours_entry if psp == 0 else stock5
        regs = [rng.getrandbits(32) for _ in range(15)]
        for k, m in enumerate(p.m):
            m.begin()
            for a_, hv in zip((0xA3, 0xA4, 0xB2, 0xE1, 0xE2, 0x130, 0x131, 0x13E, 0x13F), (0x38, 0x00, 0x04, 0x38, 0x00, 0x00, 0x02, 0x00, 0x02)):
                m.put(0x402FC3C3 + a_, bytes([hv]))                 # stock's configuration bytes: each trial starts from them
            m.put(0x4058F2A8, struct.pack(">I", mode))
            m.put(0x4058F2A4, struct.pack(">I", cur))
            m.put(0xFC0B0184, struct.pack(">I", sc ^ (2 << 26) if neg and k == 1 else sc))
            for r, v in zip(DREG + AREG[:7], regs):
                m.uc.reg_write(r, v)
            m.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x2000)
            m.run(0x40006F94, 0x40006F9A)
        entry_at = range(0x4058F2A4, 0x4058F2A8)
        cfg = [0x402FC3C3 + a for a in (0xA3, 0xA4, 0xB2, 0xE1, 0xE2, 0x130, 0x131, 0x13E, 0x13F)]     # the configuration bytes P patches in place
        d = p.compare(f"usbspeed trial {t} (mode {mode}, PSPD {psp}, entry {cur:#x})", regs_skip=(), sp_floor=STACK_TOP - 0x2000,
                      skip=[*entry_at, *cfg])
        fs_b, hs_b = (0x88, 0x01, 0x03, 0x88, 0x01, 0x40, 0x00, 0x40, 0x00), (0x38, 0x00, 0x04, 0x38, 0x00, 0x00, 0x02, 0x00, 0x02)
        oc = [bytes(p.m[1].uc.mem_read(a, 1))[0] for a in cfg]
        mc = [bytes(p.m[0].uc.mem_read(a, 1))[0] for a in cfg]
        if mode == 5 and cur in (stock5, ours_entry):
            if oc != list(fs_b if want == ours_entry else hs_b):
                d.append(f"usbspeed trial {t}: the configuration bytes {oc} are not the {'full' if want == ours_entry else 'high'}-speed ones")
        elif oc != mc:
            d.append(f"usbspeed trial {t}: the configuration bytes changed with no decision: {mc} / {oc}")
        got = [m.long(0x4058F2A4) for m in p.m]
        if got != [cur, want]:
            d.append(f"usbspeed trial {t}: entry main {got[0]:#x} (want {cur:#x}) ours {got[1]:#x} (want {want:#x})")
        if d:
            bad += 1
            if bad <= 5:
                print("  " + "\n  ".join(d))
        counts[0] += p.m[0].count
        counts[1] += p.m[1].count
        counts[2] += 1
    return bad, counts


CHECKS["usbspeed"] = (check_usbspeed, [True])


# ---- csrc/usbfs stage 2: the audio path's stubs, each against the stock window it replaces (flag off) ----------------
USBWIN_SCR = 0x46F00000                                   # a scratch area the windows' pointers may use (outside our chunks)


def _usbwin_setup(sym, m, rng):
    """the registers and words the window reads: random, but a pointer that is dereferenced points into USBWIN_SCR"""
    if sym in ("usbfs_in_slot", "usbfs_out_slot"):
        m.uc.reg_write(DREG[1 if sym == "usbfs_in_slot" else 0], rng.randrange(16))
    elif sym == "usbfs_out_len":
        m.uc.reg_write(AREG[0], USBWIN_SCR)
    elif sym == "usbfs_fb_value":
        m.uc.reg_write(DREG[0], rng.randrange(16))
        m.uc.reg_write(AREG[1], USBWIN_SCR)
        m.put(STACK_TOP - 0x2000 + 4, struct.pack(">I", rng.getrandbits(32)))
    elif sym == "usbfs_fb_len":
        m.uc.reg_write(AREG[0], USBWIN_SCR)
    elif sym == "usbfs_out_rd":                          # (2026-12-12: back) a2 the dTD, the offset already read
        m.uc.reg_write(AREG[2], USBWIN_SCR)
        m.put(0x4058EE74, struct.pack(">I", rng.getrandbits(32)))
    elif sym == "usbfs_in_rate":
        m.put(0x40287A84, struct.pack(">I", rng.getrandbits(32)))
    elif sym == "usbfs_mode_hook":                       # (2026-12-18) the mode before: 6 with no host sync too (the words of
        m.put(0x4058F2A8, struct.pack(">I", rng.choice([2, 5, 6, 6])))   # the hold are 0; the hold itself: emu_usb_tmp.py host)
    elif sym == "usbfs_silent":                          # (2026-12-05) the fill returns at once (no stream): the clear and the calls
        m.put(0x4058EEE8, bytes(4))


def check_usbwin(p: Pair, rng, n, neg=False):
    """Every audio-path stub of csrc/usbfs against the stock window at its site, on random registers and words: every register
    and every byte written the same (flag off). NEG: ours with usbfs_on = 1, which must differ."""
    from dnfw.waverider.coldfire import USBFS_SITES      # noqa: PLC0415
    sites = [(va, len(hx) // 2, sym) for va, hx, sym, *_ in USBFS_SITES if sym != "usbfs_speed_hook"]
    bad, counts = 0, [0, 0, 0, 0, 0]
    if neg:
        p.m[1].put(p.m[1].sym("usbfs_on"), struct.pack(">I", 1))
    for m in p.m:
        m.byterev = True
    for t in range(n):
        for va, ln, sym in sites:
            if neg and sym == "usbfs_in_start":          # flag on: the stub never comes back to stock's 0x40003b32 (the others differ)
                continue
            regs = [rng.getrandbits(32) for _ in range(15)]
            words = {a: rng.getrandbits(32) for a in (0x4058EED0, 0x40287A84, 0x40287A8C)}
            until = 0x40003B32 if sym == "usbfs_in_start" else va + ln
            # hook M: on through stock's next instruction, which loads d0; d1, a0, a1 are free there (stock has just called its
            # teardown, and goes on at 0x40006bc6, which reads none of them)
            free = ("d1", "a0", "a1") if sym == "usbfs_mode_hook" else ()
            until += 2 if free else 0
            if sym == "xf_request_hook":                 # (2026-12-25) the request handler's entry, on to its first compare: stock
                until, free = 0x40006018, ("a1",)        # loads d0, d1, d2 and a0 there; a1 is the caller's to lose
            for m in p.m:
                m.begin()
                for a, v in words.items():
                    m.put(a, struct.pack(">I", v))
                for r, v in zip(DREG + AREG[:7], regs):
                    m.uc.reg_write(r, v)
                m.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x2000)
                _usbwin_setup(sym, m, random.Random(t * 1000 + va))
                m.run(va, until)
            d = p.compare(f"usbwin {sym} trial {t}", regs_skip=free, sp_floor=STACK_TOP - 0x2000)
            if d:
                bad += 1
                if bad <= 5:
                    print("  " + "\n  ".join(d))
            counts[2] += 1
    return bad, counts


CHECKS["usbwin"] = (check_usbwin, [True])


# ---- csrc/obfast: the Overbridge path ------------------------------------------------------------------------
OBG = 0x40306000                                          # the Overbridge streaming state's globals (0x40306010..)


OB_BOUNDS = (0x40002F9E, 0x400031FC)     # the prime's and the builder's compare of the next ring index (d1) with the bound


def ob_ring_len(p: Pair) -> int:
    """(2026-12-02, round 2 B; coldfire.OBRING_SITES) the build's packet ring: 12 buffers when its builder's bound is cut
    (0x400031f6 moveq #11), else stock's 16. With 12, main (the build with stock's bounds put back) is shown a next index
    of 12 as 16 at both compares (OB_BOUNDS): stock's own wrap then ends its ring after buffer 11 too, so the two are
    compared on the same ring (the bound's register and d1 are written again before any other use). p.ob_wraps counts
    main's wraps there"""
    at = 0x400031F6 - BASE
    if p.args[2][at:at + 2] != bytes.fromhex("7c0b"):
        return 16
    if OB_BOUNDS[0] not in p.m[0].hooks:
        p.ob_wraps = [0]

        def bound(m):
            if m.uc.reg_read(DREG[1]) & 0xFFFFFFFF == 12:
                m.uc.reg_write(DREG[1], 16)
                p.ob_wraps[0] += 1
        for a in OB_BOUNDS:
            p.m[0].hooks[a] = bound
    return 12


def ob_globals(p: Pair, rng):
    """the builder's and the input's state: random, in the ranges the code keeps it in (indices masked as it masks;
    the ring's index and current buffer within the build's ring, ob_ring_len)"""
    ring = ob_ring_len(p)
    p.put(OBG, bytes(0x300))                             # (pointers among them: set below, the rest 0)
    put = lambda a, v: p.put(a, struct.pack(">I", v & 0xFFFFFFFF))          # noqa: E731
    put(0x40306290, rng.getrandbits(32))
    put(0x40306040, rng.randrange(4))                   # (a ring of four, 0x40306050 + 128 x it)
    put(0x40306010, rng.getrandbits(32))
    put(0x4030629C, rng.random() < 0.95)
    put(0x40306284, rng.random() < 0.3)
    put(0x40306298, rng.random() < 0.85)
    put(0x4030625C, rng.random() < 0.3)
    for a in (0x4664BF48, 0x40306268, 0x40306258):
        put(a, rng.randrange(0, 4))
    put(0x40306278, rng.choice([0, 0, rng.randrange(-3, 41)]))
    cnt = rng.randrange(0, 7)
    put(0x40306024, cnt)
    put(0x40306020, 0x80008C00 + 1012 * rng.randrange(ring) if cnt or rng.random() < 0.5 else 0)
    put(0x40306038, rng.randrange(ring))
    put(0x4030603C, rng.randrange(32))
    put(0x40306034, rng.randrange(16))
    put(0x40306030, rng.randrange(16))
    p.put(0x4664BF0C, rbytes(rng, 4))
    # the input: a chain of USB receive descriptors (byte 7 0: filled), each with its buffer (byte 0 the frames)
    n = rng.randrange(1, 4)
    for i in range(n):
        d, buf = 0x80009F00 + 64 * i, 0x8000A400 + 0x400 * i
        if rng.random() < 0.25:                          # a buffer over the transmit half: the copy's areas overlap
            buf = TX + rng.choice([0, 0x800]) - 20 + 64 * rng.randrange(0, 4) + rng.randrange(-15, 16) * 2
        p.put(d + 7, bytes([0 if rng.random() < 0.9 else 0x80]))
        put(d + 48, buf)
        put(d + 52, 0x80009F00 + 64 * (i + 1) if i + 1 < n else 0)
        p.put(buf, bytes([rng.randrange(2 if i == 0 else 1, 8), rng.randrange(256)]))   # (1..7 frames: more or less than
        p.put(buf + 20, rbytes(rng, 40 * 32))                # that is a broken block, check_obbad; the first's frames done below)
    put(0x40306264, 0x80009F00 if rng.random() < 0.95 else 0)
    put(0x40306260, 0x80009F00 + 64 * (n - 1))           # the chain's tail (0x40002eac appends there)
    put(0x40306294, rng.random() < 0.5)
    put(0x4030627C, rng.random() < 0.3)
    put(0x40306274, rng.randrange(0, 41))
    put(0x40306018, rng.randrange(0, 3))
    put(0x40306014, 0 if rng.random() < 0.8 else rng.randrange(-2, 10))   # (> 0: frames skipped, no copy)
    put(0x40306254, rng.random() < 0.3)
    put(0x40306250, rng.randrange(0, 20))
    if rng.random() < 0.12:                              # (2026-12-18) the first frame copied D = 2..30 B up, over itself,
        done, buf = rng.randrange(0, 3), TX + rng.choice([0, 0x800])    # into the half's first slot; byte 0 before the
        buf -= 32 + 32 * done + 2 * rng.randrange(1, 16)                 # half, so the copy leaves the block whole
        p.put(buf, bytes([rng.randrange(done + 1, 8)]) + rbytes(rng, 255))
        p.put(0x80009F00 + 7, b"\0")
        for a, v in ((0x80009F00 + 48, buf), (0x40306264, 0x80009F00), (0x40306018, done), (0x40306014, 0), (0x40306274, 0)):
            put(a, v)
    p.put(0xFC0B0140, rbytes(rng, 16 * 4))               # the USB controller's registers (0xfc0b0140..)
    p.put(0x80000000, bytes(0x800))                      # the endpoints' queue heads (0x401d0a4c: 0x80000000 + ..):
    if rng.random() < 0.3:                               # empty, or one queued transfer descriptor in our area
        p.put(0x800001C0 + 48, struct.pack(">II", 0x80009E00, 0x80009E00))
        p.put(0x80009E00, struct.pack(">II", 1, rng.getrandbits(15)) + bytes(56))


def ob_patch(o: Machine, sym: str, find: str, put: str):
    at = o.sym(sym)
    code = bytes(o.uc.mem_read(at, 0x200))
    k = code.find(bytes.fromhex(find))
    if k < 0:
        raise SystemExit(f"negative control: {find} not found in {sym}")
    o.put(at + k, bytes.fromhex(put))


def ob_call(p: Pair, entry: int, args: tuple, tag: str, skip=()):
    for m in p.m:
        m.begin()
        sp = STACK_TOP - 0x2000
        m.put(sp, struct.pack(">I" + "I" * len(args), HALT, *args))
        for r in DREG + AREG[:7]:
            m.uc.reg_write(r, 0x55550000 + r)
        m.uc.reg_write(UC_M68K_REG_SR, 0x2500)          # supervisor, the audio interrupt's mask
        m.uc.reg_write(UC_M68K_REG_A7, sp)
        m.run(entry, HALT)
    return p.compare(tag, sp_floor=STACK_TOP - 0x2000, skip=skip)


def check_obbuild(p: Pair, rng, n, neg=None):
    """the mode-6 packet builder 0x40003118 (args: the receive half, the records, a header source or 0, the frames),
    three frames a trial on the same state. (The cached receive path, check obcache, was removed on 2026-12-22: on the
    DN2 it cost more than it saved, 89.1 % busy against 86.0 %.)"""
    bad, counts = 0, [0, 0, 0, 0, 0]
    runs = ob_count(p.m[1], "obf_build_pair")
    if neg == "data":                                    # a fault: the records' last long not copied (2026-11-29:
        ob_patch(p.m[1], "obf_build_pair", "48e8001f0078", "48e8000f0078")   # the straight samples, no test;
        # 2026-12-22, cfcpu: movem.l %d0-%d4,120(%a0), the frame in one movem)
    elif neg == "data_tested":                           # the same in the samples tested one by one
        ob_patch(p.m[1], "obf_build_pair", "48e9003e0040", "48e9001e0040")
    elif neg == "overlap":                               # a fault: copy 1's overlap test never true
        ob_patch(p.m[1], "obf_build_pair", "7838b284", "7800b284")
    elif neg == "range":                                 # a fault: (2026-11-29) the call's D1 test takes D1 >= 0 as
        ob_patch(p.m[1], "obf_build_pair", "7a38", "7a00")   # clear of copy 1 (moveq #56 -> #0)
    for t in range(n):
        p.put(0x80000000, rbytes(rng, 0x10000))
        p.put(RX, rbytes(rng, 0x1000))
        ob_globals(p, rng)
        for f in range(3):
            h = rng.randrange(2)
            buf = p.m[0].long(0x40306020) or 0x80008C00
            here = buf + 20 + 140 * p.m[0].long(0x40306024)  # where the next entry goes
            rec = 0x800053C0
            if rng.random() < 0.15:                      # records over the packet buffer: copy 2 overlaps
                rec = here + 56 + rng.randrange(-100, 100) * 2
            rx = RX + 0x800 * h
            if rng.random() < 0.1:                       # a receive frame over the packet buffer: copy 1 overlaps
                rx = here + rng.randrange(-60, 60) * 2
            hdr = rng.choice([0, 0, 0x80006000])
            d = ob_call(p, 0x40003118, (rx, rec, hdr, rng.choice([32, 32, 32, 7, 0, rng.randrange(0, 41)])),
                        f"obbuild trial {t} frame {f}")
            if d:
                bad += 1
                if bad <= 5:
                    print("  " + "\n  ".join(d))
                break
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    print(f"  (obf_build_pair ran {runs[0]} times in these trials)", flush=True)
    return bad, counts


OB_LOOP_TOP = 0x40003264                                 # stock's sample loop top in the builder (a4 the entry, d7 < d3)
OB_LOOP_OUT = 0x400032AE                                 # where stock's sample loop leaves (obf_build_pair's exit too)


def ob_cue_word(t: int) -> int:
    """the model of obf_cue's offsets for track T: L offset << 16 | R offset in a 140-byte Overbridge sample"""
    lo = 9 + 8 * t if t < 6 else 56 + 6 * (t - 6)
    return lo << 16 | (lo + 4 if t < 6 else lo + 3)


def ob_cue_model(m: Machine, entries: list, word, asked: bool = True) -> None:
    """the cue output (2026-12-20, csrc/obfast obf_cue) applied to stock's result at the end of each sample loop (one
    a packet; a later packet's copies may read what an earlier one wrote): in each sample entry that loop made, in order,
    when ASKED bytes 134..136 (channel 40) = the 3 bytes at L's offset, 137..139 (41) = the 3 at R's, then (2026-12-21,
    asked or not) the 3 bytes at L's and at R's offset zeroed: the cued track's own channel silent; WORD None (asked, no
    track routed): zeros on 40 / 41"""
    for e in entries:
        if word is None:
            m.put(e + 134, bytes(6))
            for i in range(134, 140):
                m.writes[e + i] = 1
            continue
        if asked:
            m.put(e + 134, bytes(m.uc.mem_read(e + (word >> 16), 3)))
            m.put(e + 137, bytes(m.uc.mem_read(e + (word & 0xFFFF), 3)))
            for i in range(134, 140):
                m.writes[e + i] = 1
        for off in (word >> 16, word & 0xFFFF):
            m.put(e + off, bytes(3))
            for i in range(3):
                m.writes[e + off + i] = 1


def check_obcue(p: Pair, rng, n, neg=None):
    """(2026-12-20) the builder in Overbridge mode with the cue output asked or not (LIVE ON's LC_OBCUE in ours' lc_on,
    other bits at random) and a track routed or not (cue_route, a random track): not asked, ours' memory = stock's,
    a route or not; asked (or, 2026-12-21, the cue screen's USB ON: cue_usbon, at random), stock's with the model applied to every entry stock's loop made (its loop top's a4 while
    d7 < d3): 40 / 41 the routed track's pair raw, or zeros with no route; every other byte stock's. Random receive
    halves, records, packet state and counts, overlaps included, as obbuild"""
    bad, counts = 0, [0, 0, 0, 0, 0]
    o = p.m[1]
    if any(k not in o.code["layout"] for k in ("cue_route", "lc_on")) or "obf_cue" not in o.code.get("c_text_symbols", {}):
        print("  obcue: no cue_route / lc_on / obf_cue in this build")
        return 1, counts
    runs = ob_count(o, "obf_cue")
    entries: list = []
    has_usbon = "cue_usbon" in o.code["layout"]

    cur = {"word": False, "asked": True}

    def top(m):
        if m.uc.reg_read(DREG[7]) & 0xFFFFFFFF < m.uc.reg_read(DREG[3]) & 0xFFFFFFFF:
            entries.append(m.uc.reg_read(AREG[4]) & 0xFFFFFFFF)

    def out(m):                                          # the loop's end: each loop's entries as obf_cue, at its end
        if cur["word"] is not False:
            ob_cue_model(m, entries, cur["word"], cur["asked"])
        seen.extend(entries)
        entries.clear()
    seen: list = []
    p.m[0].hooks[OB_LOOP_TOP] = top
    p.m[0].hooks[OB_LOOP_OUT] = out
    if neg == "byte":                                    # a fault: R's last byte to 138, not 139
        ob_patch(o, "obf_cue", "1544008b", "1544008a")
    elif neg == "count":                                 # a fault: every other sample left out (280 B a step)
        ob_patch(o, "obf_cue", "4bed008c04830000008c", "4bed008c048300000118")
    elif neg == "zero":                                  # a fault: the zeros' long at 132, not 136
        ob_patch(o, "obf_cue", "42aa0088", "42aa0084")
    elif neg == "flag":                                  # a fault: the flag's bit 4 (LC_APP), not 5
        ob_patch(o, "obf_cue", "08020005", "08020004")
    elif neg == "chan":                                  # (2026-12-21) a fault: the track channel's first byte kept
        ob_patch(o, "obf_cue", "4213422b0001", "4e71422b0001")
    elif neg == "swap":                                  # a fault: R's first byte to 134 (over L's), 137 left
        ob_patch(o, "obf_cue", "15440089", "15440086")
    for t in range(n):
        p.put(0x80000000, rbytes(rng, 0x10000))
        p.put(RX, rbytes(rng, 0x1000))
        ob_globals(p, rng)
        tr = rng.randrange(-4, 16)                       # (below 0: no track routed)
        asked = rng.random() < 0.75 if neg != "flag" else rng.random() < 0.5
        bits = rng.choice([0, 0x01, 0x02, 0x08, 0x10, 0x1F]) & ~0x20
        o.put(o.sym("lc_on"), bytes([bits | (0x20 if asked else 0)]))
        o.put(o.sym("cue_route"), struct.pack(">I", 0x100 | tr if tr >= 0 else 0))
        usbon = has_usbon and neg != "flag" and rng.random() < 0.3   # (2026-12-21) the cue screen's USB ON asks too
        if has_usbon:
            o.put(o.sym("cue_usbon"), bytes([1 if usbon else 0]))
        on = asked or usbon                              # (2026-12-21: a routed track's channel zeroed asked or not)
        word = (ob_cue_word(tr) if tr >= 0 else None) if on else (ob_cue_word(tr) if tr >= 0 else False)
        if neg == "zero":
            word = None if on else False
            o.put(o.sym("cue_route"), bytes(4))
        for f in range(3):
            h = rng.randrange(2)
            buf = p.m[0].long(0x40306020) or 0x80008C00
            here = buf + 20 + 140 * p.m[0].long(0x40306024)
            rec = 0x800053C0
            if rng.random() < 0.15:
                rec = here + 56 + rng.randrange(-100, 100) * 2
            rx = RX + 0x800 * h
            if rng.random() < 0.1:
                rx = here + rng.randrange(-60, 60) * 2
            hdr = rng.choice([0, 0, 0x80006000])
            args = (rx, rec, hdr, rng.choice([32, 32, 32, 7, 0, rng.randrange(0, 41)]))
            entries.clear()
            seen.clear()
            cur["word"] = word
            cur["asked"] = on
            sp = STACK_TOP - 0x2000
            for m in p.m:
                m.begin()
                m.put(sp, struct.pack(">I" + "I" * len(args), HALT, *args))
                for r in DREG + AREG[:7]:
                    m.uc.reg_write(r, 0x55550000 + r)
                m.uc.reg_write(UC_M68K_REG_SR, 0x2500)
                m.uc.reg_write(UC_M68K_REG_A7, sp)
                m.run(0x40003118, HALT)
            d = p.compare(f"obcue trial {t} frame {f} (asked {asked}, usb {usbon}, track {tr + 1 if tr >= 0 else None}, "
                          f"{len(seen)} samples)",
                          sp_floor=STACK_TOP - 0x2000)
            if d:
                bad += 1
                if bad <= 5:
                    print("  " + "\n  ".join(d))
                break
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    print(f"  (obf_cue ran {runs[0]} times in these trials)", flush=True)
    if not neg and runs[0] == 0:
        print("  obcue: the cue output never ran")
        bad += 1
    return bad, counts


CHECKS["obbuild"] = (check_obbuild, ["data", "data_tested", "overlap", "range"])
CHECKS["obcue"] = (check_obcue, ["byte", "count", "swap", "zero", "flag", "chan"])


OB_RING, OB_RING_A = 0x80008C00, 0x80008C00 + 12 * 1012   # stock's packet buffers; (round 2 B) the 12th's end
OB_PRIME, OB_DESC, OB_QUEUE = 0x40002F84, 0x40002C7C, 0x40005A86


def check_obring(p: Pair, rng, n, neg=None):
    """(2026-12-02, round 2 B; coldfire.OBRING_SITES) stock's packet ring cut from 16 buffers to 12: main is the build
    with the two bounds put back to stock's 15, ours the build. In main, at each of the two bounds' compares (ob_ring_len,
    as in every check of the builder here), a next index of 12 is shown to the compare as 16: stock's own code then
    takes its wrap there, so main is stock's code with the ring ending after buffer 11. (The bound's register, d2 / d6,
    and d1 are written again before any other use: the change can do nothing else.) Random states (ob_globals) with the
    ring index 0..11, four
    calls a trial, each the pre-roll's prime 0x40002f84 (its descriptor taken from 0x40002c7c and its queue call
    0x40005a86 answered here: both stock's, outside the change) or the builder 0x40003118 (which may fill and take
    several packets a call). Every byte, peripheral write and register must be the same in both; ours must never write a
    byte of buffers 12..15 (0x8000bb70..0x8000cb40, home A), name one in 0x40306020, or hold an index past 11.
    Negative controls: either bound put back to 15 in ours."""
    bad, counts = 0, [0, 0, 0, 0, 0]
    if ob_ring_len(p) != 12:
        print("  obring: the build's ring is not cut to 12")
        return 1, counts
    wraps = p.ob_wraps
    if neg == "prime":
        p.m[1].put(0x40002F90, bytes.fromhex("740f"))
    elif neg == "build":
        p.m[1].put(0x400031F6, bytes.fromhex("7c0f"))

    def desc(m):
        m.uc.reg_write(DREG[0], STACK_TOP - 0x1000)
        m.ret()
    for m in p.m:
        m.hooks[OB_DESC] = desc
        m.hooks[OB_QUEUE] = lambda m: m.ret()
    for t in range(n):
        p.put(0x80000000, rbytes(rng, 0x10000))
        p.put(RX, rbytes(rng, 0x1000))
        ob_globals(p, rng)
        p.put(0x40306038, struct.pack(">I", rng.choice([11, 10, rng.randrange(12)])))
        cnt = p.m[0].long(0x40306024)
        p.put(0x40306020, struct.pack(">I", OB_RING + 1012 * rng.randrange(12) if cnt or rng.random() < 0.5 else 0))
        for f in range(4):
            tag = f"obring trial {t} call {f}"
            if rng.random() < 0.4:
                d = ob_call(p, OB_PRIME, (), tag + " (prime)")
            else:
                d = ob_call(p, 0x40003118, (RX + 0x800 * rng.randrange(2), 0x800053C0, rng.choice([0, 0x80006000]),
                                            rng.choice([32, 32, 7, 0, rng.randrange(0, 41)])), tag + " (build)")
            hit = [x for x in p.m[1].writes if OB_RING_A <= x < OB_RING + 16 * 1012]
            cur, ko = p.m[1].long(0x40306020), p.m[1].long(0x40306038)
            if hit:
                d.append(f"{tag}: ours wrote {min(hit):#x}, buffers 12..15")
            if OB_RING_A <= cur < OB_RING + 16 * 1012:
                d.append(f"{tag}: ours' current buffer {cur:#x} is one of 12..15")
            if ko > 11:
                d.append(f"{tag}: ours' ring index {ko}")
            if d:
                bad += 1
                if bad <= 5 and not neg:
                    print("  " + "\n  ".join(d))
                break
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
    print(f"  (obring: main's ring wrapped after buffer 11 {wraps[0]} times in these trials)", flush=True)
    if not neg and wraps[0] == 0:
        print("  obring: no wrap tested")
        bad += 1
    return bad, counts


CHECKS["obring"] = (check_obring, ["prime", "build"])


def ob_count(o: Machine, sym: str) -> list:
    """count the runs of our routine SYM (and so of the stock copies it stands for) in machine O"""
    n = [0]
    if sym in o.code.get("c_text_symbols", {}):
        o.hooks[o.sym(sym)] = lambda m: n.__setitem__(0, n[0] + 1)
    return n


def check_obin(p: Pair, rng, n, neg=None):
    """the Overbridge input 0x40003376 (args: the transmit half, a status pointer or 0, a position pointer or 0, the
    frames), three frames a trial on the same state"""
    bad, counts = 0, [0, 0, 0, 0, 0]
    runs, broken = ob_count(p.m[1], "obf_in_loop"), [0, 0]

    def byte0(m):                                        # (2026-12-18) stock at its byte 0 - done (d0; d1 done): a block no
        left, done = (m.uc.reg_read(r) & 0xFFFFFFFF for r in DREG[:2])      # host sends (a copy over the block's own byte 0,
        broken[0] |= left >> 31 or left + done > 7       # the areas overlap): ours differs on purpose, judged by check_obbad
    p.m[0].hooks[0x40003450] = byte0
    if neg == "data":                                    # a fault: a frame's last long not copied (the straight frames)
        ob_patch(p.m[1], "obf_in_loop", "48d50f0f", "48d5070f")
    elif neg == "data_tested":                           # the same in the frames tested one by one (the store after
        at = p.m[1].sym("obf_in_loop")                   # the per-frame overlap test)
        code = bytes(p.m[1].uc.mem_read(at, 0x200))
        k = code.find(bytes.fromhex("48d50f0f"), code.find(bytes.fromhex("0c8100000020")))
        p.m[1].put(at + k, bytes.fromhex("48d5070f"))
    elif neg == "overlap":                               # a fault: the overlap test never true
        ob_patch(p.m[1], "obf_in_loop", "0c8100000020", "0c8100000000")
    elif neg == "range":                                 # a fault: (2026-11-29) the call's test always takes the run
        ob_patch(p.m[1], "obf_in_loop", "7620b2836c", "7620b28360")   # as clear (bge.s -> bra.s): every frame straight
    elif neg == "clear":                                 # a fault: (2026-11-21) obf_clr's first movem stores 7 longs
        ob_patch(p.m[1], "obf_clr", "48d000ff", "48d0007f")
    for t in range(n):
        p.put(0x80000000, rbytes(rng, 0x10000))
        p.put(TX, rbytes(rng, 0x1000))
        ob_globals(p, rng)
        for f in range(3):
            h = rng.randrange(2)
            args = (TX + 0x800 * h, rng.choice([0, 0x80006100]), rng.choice([0, 0x80006200]),
                    rng.choice([32, 32, 32, 7, 0, rng.randrange(0, 41)]))
            broken[0] = 0
            d = ob_call(p, 0x40003376, args, f"obin trial {t} frame {f}")
            if broken[0]:
                broken[1] += 1
                break
            if d:
                bad += 1
                if bad <= 5:
                    print("  " + "\n  ".join(d))
                break
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    print(f"  (obf_in_loop ran {runs[0]} times in these trials; {broken[1]} ended early, at a broken block)", flush=True)
    if broken[1] > n // 10:
        raise SystemExit(f"obin: {broken[1]} of {n} trials met a broken block: too few judged")
    return bad, counts


CHECKS["obin"] = (check_obin, ["data", "data_tested", "overlap", "range", "clear"])


def check_obbad(p: Pair, rng, n, neg=None):
    """the Overbridge input given broken blocks (2026-12-18): stock's ring of 16 descriptors and 256 B blocks, twelve of them
    filled, some with a byte 0 no block can have; ours gets them as they are, main (stock's loop) with byte 0 as 0 (0x80 and
    above) or 7 (8..127). Four periods of 32 frames: every byte the same but the blocks' byte 0 itself (and d0 at the end,
    the byte 0 read last: the only caller, 0x4002602a, does not read it), so the good blocks after a broken one arrive whole; and ours writes nothing in the 8 KB below the half"""
    bad, counts = 0, [0, 0, 0, 0, 0]
    if neg == "below":                                   # a fault: a count below 0 leaves the loop as in stock
        ob_patch(p.m[1], "obf_bad", "78002007", "4e712007")
    elif neg == "past":                                  # a fault: no block ever too long
        at = p.m[1].sym("obf_in_loop")                   # (asr.l #8,%d0 ; bne.w: the branch never taken)
        k = bytes(p.m[1].uc.mem_read(at, 0x60)).index(bytes.fromhex("e0806600"))
        p.m[1].put(at + k + 2, bytes.fromhex("4e714e71"))
    dtd, buf, filled = (lambda i: 0x80008800 + 64 * (i % 16)), (lambda i: 0x8000CB40 + 256 * (i % 16)), 12
    heads = {buf(i) for i in range(16)}

    def put(a, v):
        p.put(a, struct.pack(">I", v & 0xFFFFFFFF))
    for t in range(n):
        p.put(0x80000000, rbytes(rng, 0x10000))
        p.put(TX - 0x2000, rbytes(rng, 0x3000))
        ob_globals(p, rng)
        kinds = [rng.choice(["good", "good", "low", "high"]) for _ in range(filled)]
        if t < 3 * 16:                                   # the named ones first: 0x80, 0xc0, 0xff, one to four in a row
            run = t // 3 % 4 + 1
            kinds = ["good"] + [(0x80, 0xC0, 0xFF)[t % 3]] * run + ["good"] * (filled - 1 - run)
        for i, kind in enumerate(kinds):
            raw = kind if isinstance(kind, int) else {"good": rng.randrange(1, 8), "low": rng.randrange(0x80, 0x100),
                                                      "high": rng.randrange(8, 0x80)}[kind]
            for m, b0 in ((p.m[0], 0 if raw > 127 else min(raw, 7)), (p.m[1], raw)):
                m.put(buf(i), bytes([b0]))
            p.put(buf(i) + 1, bytes([rng.choice([0xFF, rng.randrange(28)])]))
            p.put(dtd(i) + 7, b"\0")
            put(dtd(i) + 48, buf(i))
            put(dtd(i) + 52, dtd(i + 1) if i + 1 < filled else 0)
        for a, v in ((0x40306264, dtd(0)), (0x40306260, dtd(filled - 1)), (0x40306034, filled), (0x40306030, filled),
                     (0x40306018, 0), (0x40306014, 0), (0x40306274, 0), (0x4030627C, 0), (0x40306294, 1)):
            put(a, v)
        held = None                                      # the writes of a period whose end ours' block waits past
        for f in range(4):
            args = (TX + 0x800 * (f & 1), 0x80006100, 0x80006200, 32)
            d = ob_call(p, 0x40003376, args, f"obbad trial {t} period {f}", skip=heads)
            last = [m.uc.reg_read(DREG[0]) & 0xFFFFFFFF for m in p.m]
            if last[0] == 7 and 7 < last[1] < 0x80:      # (d0 at the end: a block of 8..127 the periods' end cut: its byte 0 as it came)
                d = [x for x in d if ": d0 main 0x7 ours" not in x]
            low = [a for a in p.m[1].writes if TX - 0x2000 <= a < TX]
            if held:                                     # this period and the one before it as one
                for m, (w, pw) in zip(p.m, held):
                    m.writes.update(w)
                    m.pwrites[:0] = pw
                d = p.compare(f"obbad trial {t} periods {f - 1}, {f}", regs_skip=("d0", "d1", "a0", "a1"),
                              sp_floor=STACK_TOP - 0x2000, skip=heads)
                held = None
            if [m.long(0x40306018) for m in p.m] == [0, 7] and f < 3:    # a block of 8..127, its 7th frame this
                held = [(dict(m.writes), list(m.pwrites)) for m in p.m]  # period's last: ours ends it in the next
                d = []
            if low:
                d.append(f"obbad trial {t} period {f}: {len(low)} bytes written below the half, from {min(low):#x}")
            if d:
                bad += 1
                if bad <= 5:
                    print("  " + "\n  ".join(d))
                break
            counts[0] += p.m[0].count
            counts[1] += p.m[1].count
            counts[2] += 1
            counts[3] += p.m[0].unc_w + p.m[0].unc_r
            counts[4] += p.m[1].unc_w + p.m[1].unc_r
    return bad, counts


CHECKS["obbad"] = (check_obbad, ["below", "past"])


# ---- 8. mode 6's receive-half clear (skl_rxclr) ---------------------------------------------------------------
def check_rxclr(p: Pair, rng, n, neg=False):
    """0x400279e8 .. 0x40027a10: stock's two clears through jsr (%a2) (the receive half H, 2 KB; 84 B at
    0x800053c0) against skl_rxclr: random halves, SRAM and registers; every register, the four arguments left"""
    bad, counts = 0, [0, 0, 0, 0, 0]
    if neg:                                              # a fault: the 84 B's last long not cleared
        ob_patch(p.m[1], "skl_rxclr", "48e8001f0040", "48e8000f0040")
    for t in range(n):
        p.put(RX, rbytes(rng, 0x1000))
        p.put(0x80005000, rbytes(rng, 0x800))
        p.phase(rng)                                     # (2026-12-02, reply2x: the 84 B of ours' published one)
        h = rng.choice([0, 1, 0, 1, 0, 1, 2, 3])
        for m in p.m:
            m.begin()
            m.put(FP_FRAME - 56, struct.pack(">I", h))
            m.uc.reg_write(UC_M68K_REG_SR, 0x2500)      # (first: a write of SR may switch the stack pointer)
            m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
            m.uc.reg_write(UC_M68K_REG_A7, STACK_TOP - 0x2000)
            for r in DREG + AREG[:6]:
                m.uc.reg_write(r, 0x66660000 + r + 0x100 * t)
            m.run(0x400279E8, 0x40027A10)
        d = p.compare(f"rxclr trial {t} (h {h})", sp_floor=STACK_TOP - 0x2000 - 16)
        sa, sb = (m.uc.reg_read(UC_M68K_REG_SR) & 0x1F for m in p.m)
        if sa != sb:
            d.append(f"rxclr trial {t}: flags main {sa:#x} ours {sb:#x}")
        if d:
            bad += 1
            if bad <= 5:
                print("  " + "\n  ".join(d))
        counts[0] += p.m[0].count
        counts[1] += p.m[1].count
        counts[2] += 1
        counts[3] += p.m[0].unc_w + p.m[0].unc_r
        counts[4] += p.m[1].unc_w + p.m[1].unc_r
    return bad, counts


CHECKS["rxclr"] = (check_rxclr, [True])


# ---- 10. the reply as a flipped double buffer (2026-12-02, reply2x; csrc/stocklink section 10) ---------------------
def _patch_near(o: Machine, sym: str, find: bytes, put: bytes, span=0x200, every=False, back=0):
    at = o.sym(sym) - back
    code = bytes(o.uc.mem_read(at, span))
    j = code.find(find)
    assert j >= 0, f"{sym}: {find.hex()} not found"
    while j >= 0:
        o.put(at + j, put)
        j = code.find(find, j + 1) if every else -1


def _rflip_fault(q: Pair, neg):
    o = q.m[1]
    rpub, rdst = struct.pack(">I", o.sym("skl_rpub")), struct.pack(">I", o.sym("skl_rdst"))
    if neg == "publish":                                 # the flip publishes nothing: move.l %a0,skl_rpub dropped
        _patch_near(o, "skl_daddr", b"\x23\xc8" + rpub, b"\x4e\x71" * 3, 0x200, back=0x200)
    elif neg == "unflip":                                # a push of another length into RB1: bsr.s skl_unflip dropped
        at = o.sym("skl_daddr")
        code = bytes(o.uc.mem_read(at, 0x40))
        j = code.find(bytes.fromhex("0c8100000abc"))
        assert j >= 0 and code[j + 8] == 0x61, "skl_daddr: its bsr.s skl_unflip not found"
        o.put(at + j + 8, b"\x4e\x71" * 2)                # (bsr.w: 4 bytes)
    elif neg == "nocopy":                                # no push now: the copy into the published buffer dropped
        _patch_near(o, "skl_daddr", b"\x22\x79" + rpub + b"\x61\x00",
                    b"\x22\x79" + rpub + b"\x4e\x71\x4e\x71", 0x200, back=0x200)
    elif neg == "rawsrc":                                # the raw getter reads the published buffer
        _patch_near(o, "skl_rw11", b"\x20\x79" + rdst, b"\x20\x79" + rpub)


def _call_link(q: Pair, args):
    for m in q.m:
        m.begin()
        sp = STACK_TOP - 0x1000
        m.put(sp, struct.pack(">IIIII", HALT, *args))
        for r in DREG + AREG[:6]:
            m.uc.reg_write(r, 0x11110000 + r)
        m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
        m.uc.reg_write(UC_M68K_REG_A7, sp)
        m.run(0x400CF922, HALT)


def _sram_view_diff(q: Pair, skip=()) -> str | None:
    """every SRAM byte, stock's at x against ours' at v(x); -> the first difference or None"""
    v = q.view()
    a, b = q.m
    edges = (0x80000000, RB0, RB0 + RLEN, RB1, RB1 + RLEN, 0x80010000)
    for lo, hi in zip(edges, edges[1:]):
        x, y = bytes(a.uc.mem_read(lo, hi - lo)), bytes(b.uc.mem_read(v(lo), hi - lo))
        if x != y:
            k = next((t for t in range(hi - lo) if x[t] != y[t] and lo + t not in skip), None)
            if k is not None:
                return f"SRAM {lo + k:#x} (ours at {v(lo + k):#x}): main {x[k]:02x} ours {y[k]:02x}"
    return None


def _raw_getter(q: Pair, rng) -> str | None:
    """stock's getter 0x400cfbf4 (move.w 0x80001a36,%d0 ; rts) in both: d0, a0, the flags"""
    d0, a0, ccr = rng.getrandbits(32), rng.getrandbits(32), rng.randrange(32)
    out = []
    for m in q.m:
        sp = STACK_TOP - 0x3000
        m.put(sp, struct.pack(">I", HALT))
        m.uc.reg_write(UC_M68K_REG_SR, 0x2700 | ccr)
        m.uc.reg_write(UC_M68K_REG_A7, sp)
        m.uc.reg_write(DREG[0], d0)
        m.uc.reg_write(AREG[0], a0)
        m.run(0x400CFBF4, HALT)
        out.append((m.uc.reg_read(DREG[0]) & 0xFFFFFFFF, m.uc.reg_read(AREG[0]) & 0xFFFFFFFF,
                    m.uc.reg_read(UC_M68K_REG_SR) & 0x1F, m.uc.reg_read(UC_M68K_REG_A7) & 0xFFFFFFFF))
    return None if out[0] == out[1] else f"the raw getter: main {[hex(x) for x in out[0]]} ours {[hex(x) for x in out[1]]}"


def check_rflip(p: Pair, rng, n, neg=None):
    """the reply as a flipped double buffer (csrc/stocklink 10.) against stock's copy, over a run of N frames with the
    link modelled: each push's transfer done at once (dma_now: the same reply into stock's RB0 and ours' skl_rdst), its
    EOQF seen at the next frame or not (no push then: stock copies the buffer under way), the link length changed at
    times (2,748; 2,800, 2,750, 2,700, 2,000: a push of another length goes back to stock's roles), a service push
    (the 0x4244198c frame, no copy) between frames. After every call: its writes, peripheral writes and registers
    through the view (compare); after the transfer: every SRAM byte through the view (the published buffer is stock's
    copy, the one eDMA 28 fills stock's RB0, the staging and the frame stock's) and stock's raw getter 0x400cfbf4."""
    bad, counts = 0, [0, 0, 0, 0, 0]
    if not p.reply2x():
        print("  rflip: no double buffer in this build")
        return 0, counts
    q = p
    _rflip_fault(q, neg)
    q.put(0x80000000, rbytes(rng, 0x10000))
    q.phase(rng)
    linklen, flips, unflips, copies, swaps = 2748, 0, 0, 0, 0
    try:
        bad = _rflip_frames(q, rng, n, neg, [linklen, flips, unflips, copies, swaps], counts)
    except AssertionError as e:                          # ours' roles broken (a fault): a difference
        if neg is None:
            print(f"  rflip: {e}")
        bad += 1
    return bad, counts


def _rflip_frames(q: Pair, rng, n, neg, st, counts) -> int:
    o = q.m[1]
    bad = 0
    linklen, flips, unflips, copies, swaps = st
    for f in range(n):
        r = rng.random()
        if r < 0.06:                                     # (a link length change: rare on the DN2, often here)
            linklen = rng.choice([2800, 2750, 2700, 2000])
        elif r < 0.30:
            linklen = 2748
        q.put(0x42441958, struct.pack(">I", linklen))
        done = rng.random() < 0.8
        q.put(0xEC03802C, struct.pack(">I", rng.getrandbits(32) & ~(1 << 28) | done << 28))
        o.put(o.sym("skl_wd_run"), bytes(4))             # (the watchdog's runs are check_wd's)
        calls = [(0xA80, 0x4244198C, 0, 0)] if rng.random() < 0.05 else []
        calls.append((2688, 0x80005E60, RLEN, RB1))
        for args in calls:
            sw0 = q.swapped()
            _call_link(q, args)
            audio = args[1] == 0x80005E60
            fast = audio and linklen == 2748 and done
            skip = (CNT_AT, CNT_AT + 1) if fast else ()
            what = f"rflip frame {f} ({'audio' if audio else 'service'}, link {linklen}, done {done:d}, " \
                   f"swapped {sw0:d}->{q.swapped():d})"
            d = q.compare(what, regs_skip=("d1", "a0", "a1"), sp_floor=STACK_TOP - 0x1000, skip=skip)
            if audio:
                if q.swapped() != sw0:
                    flips += linklen == 2748 and done
                    unflips += linklen != 2748
                swaps += q.swapped()
                copies += not (linklen == 2748 and done)
                if fast:
                    counts[0] += q.m[0].count
                    counts[1] += q.m[1].count
                    counts[2] += 1
            dma_now(q, rng)
            x = _sram_view_diff(q, (CNT_AT, CNT_AT + 1))   # (the frame counter: the one exception, checked by fill)
            if x:
                d.append(f"{what}: after the transfer: {x}")
            x = _raw_getter(q, rng)
            if x:
                d.append(f"{what}: {x}")
            if d:
                bad += 1
                if bad <= 5 and neg is None:
                    print("  " + "\n  ".join(d[:3]))
            # the next frame: the transfer started (if any) is under way: EOQF set only if it is seen done
            q.put(0xEC03802C, struct.pack(">I", rng.getrandbits(32) & ~(1 << 28) | done << 28))
        if bad > 20:
            break
    if neg is None:
        print(f"  rflip: {f + 1} frames: {flips} flips, {copies} copies (no full push), {unflips} back to stock's "
              f"roles; ours swapped after {swaps} of them")
        if not (flips and copies and unflips):           # every path taken, or the run proves less than it says
            print(f"  rflip: not every path taken (flips {flips}, copies {copies}, back to stock's roles {unflips})")
            bad += 1
    return bad


CHECKS["rflip"] = (check_rflip, ["publish", "unflip", "nocopy", "rawsrc"])


def check_rsites(p: Pair, rng, n, neg=None):
    """each stock instruction reply2x replaces (dnfw.waverider.coldfire REPLY2X_SITES: a jsr, or the raw getter's jmp)
    alone, stock's against ours from random registers, flags, SRAM and roles: the registers through the view (a0 of
    the lea sites, the long the pea sites push), the flags (all five where stock's instruction keeps or sets them; X
    where it is a pea or the push's lea: N Z V C dead there, csrc/stocklink 10.), every byte written through the view"""
    from dnfw.waverider.coldfire import REPLY2X_SITES     # noqa: PLC0415
    bad, counts = 0, [0, 0, 0, 0, 0]
    if not p.reply2x():
        print("  rsites: no double buffer in this build")
        return 0, counts
    q = p
    o = q.m[1]
    if neg == "pea16":                                   # skl_rpea pushes +0x16 in place of +0x1c
        _patch_near(o, "skl_rpea", bytes.fromhex("41e8001c"), bytes.fromhex("41e80016"), 0x20)
    elif neg == "w11":                                   # the raw getter reads word 10
        _patch_near(o, "skl_rw11", bytes.fromhex("30280016"), bytes.fromhex("30280014"), 0x20)
    seen = {}
    for t in range(n):
        va, _hex, sym, _call, _what = REPLY2X_SITES[t % len(REPLY2X_SITES)]
        q.put(0x80000000, rbytes(rng, 0x10000))
        q.phase(rng)
        regs = [rng.getrandbits(32) for _ in range(14)]
        if sym == "skl_daddr":
            regs[1] = rng.choice([2748, 2748, 2800, 2000, regs[1]])
        ccr = rng.randrange(32)
        getter = sym == "skl_rw11"
        sp0 = STACK_TOP - 0x2000
        for m in q.m:
            m.begin()
            m.uc.reg_write(UC_M68K_REG_SR, 0x2700 | ccr)
            for r, val in zip(DREG + AREG[:6], regs):
                m.uc.reg_write(r, val)
            m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
            m.put(sp0, struct.pack(">I", HALT))
            m.uc.reg_write(UC_M68K_REG_A7, sp0)
            m.run(va, HALT if getter else va + 6)
        floor = min(m.uc.reg_read(UC_M68K_REG_A7) & 0xFFFFFFFF for m in q.m)
        d = q.compare(f"rsites {va:#x} ({sym}) trial {t}", sp_floor=floor)
        sa, sb = (m.uc.reg_read(UC_M68K_REG_SR) & 0x1F for m in q.m)
        mask = 0x10 if sym in ("skl_rpea", "skl_daddr") else 0x1F
        if (sa ^ sb) & mask:
            d.append(f"rsites {va:#x} ({sym}) trial {t}: flags main {sa:#x} ours {sb:#x} (compared {mask:#x})")
        spa, spb = (m.uc.reg_read(UC_M68K_REG_A7) & 0xFFFFFFFF for m in q.m)
        if spa != spb:
            d.append(f"rsites {va:#x} ({sym}) trial {t}: sp main {spa:#x} ours {spb:#x}")
        seen[va] = seen.get(va, 0) + 1
        if d:
            bad += 1
            if bad <= 5 and neg is None:
                print("  " + "\n  ".join(d[:3]))
        counts[0] += q.m[0].count
        counts[1] += q.m[1].count
        counts[2] += 1
    if neg is None:
        print(f"  rsites: {len(seen)} sites, " + ", ".join(f"{va:#x} x{k}" for va, k in sorted(seen.items())))
    return bad, counts


CHECKS["rsites"] = (check_rsites, ["pea16", "w11"])


# ---- 9. the push watchdog (2026-11-26, link-wd; csrc/stocklink skl_wd) ----------------------------------------
# The DSPI and eDMA as memory the harness sets each frame: SR (bit 28 EOQF: the last transfer ended; TXCTR 15:12), TCR
# (TCNT 31:16: the SPI frames clocked out), eDMA 29's CITER / CSR (the entries it took), ES / ERRL (an error).
WD_SR, WD_TCR, WD_MCR = 0xEC03802C, 0xEC038008, 0xEC038000
WD_ES, WD_ERRL, WD_SERQ, WD_CERQ = 0xFC044004, 0xFC04402C, 0xFC044018, 0xFC044019
WD_T28, WD_T29 = 0xFC045380, 0xFC0453A0
WD_W, WD_N, WD_FRAMES = 1374, 16, 0x4058F8D4
WD_STAGE = 0x80002510


def _wd_halt_writes():
    return [(WD_MCR, 4, 0x80010C01), (WD_ERRL, 4, 0x30000000), (WD_MCR, 4, 0x80010C00)]


def _wd_resume_writes(k, sr):
    """the re-arm's peripheral writes for a resume at K (csrc/stocklink skl_wd_fire), in order (the TCD 28 destination
    as stock's address: compare with Pair.pw_ours)"""
    n = WD_W - k
    t29 = [(0x00, 4, WD_STAGE + 4 * k), (0x04, 2, 0x0202), (0x06, 2, 4), (0x08, 4, 4), (0x0C, 4, 0),
           (0x10, 4, 0xEC038034), (0x14, 2, n), (0x16, 2, 0), (0x18, 4, 0), (0x1C, 2, n), (0x1E, 2, 8)]
    t28 = [(0x00, 4, 0xEC03803A), (0x04, 2, 0x0101), (0x06, 2, 0), (0x08, 4, 2), (0x0C, 4, 0),
           (0x10, 4, 0x80001A20 + 2 * k), (0x14, 2, n), (0x16, 2, 2), (0x18, 4, 0), (0x1C, 2, n), (0x1E, 2, 8)]
    return ([(WD_CERQ, 1, 29), (WD_CERQ, 1, 28)] + _wd_halt_writes() + [(WD_T29 + o, z, v) for o, z, v in t29]
            + [(WD_T28 + o, z, v) for o, z, v in t28] + [(WD_SR, 4, sr | 1 << 28), (WD_SERQ, 1, 29), (WD_SERQ, 1, 28)])


def dma_now(p: Pair, rng) -> int:
    """(2026-12-02, reply2x) the transfer the last call's push started (eDMA 28 armed: SERQ 28), as done at once: the
    same random reply into each machine's TCD 28 destination, its CITER words. -> the bytes written (0: no push)"""
    if (0xFC044018, 1, 28) not in p.m[0].pwrites:
        return 0
    n = 2 * struct.unpack(">H", bytes(p.m[0].uc.mem_read(TCD28_DADDR + 4, 2)))[0]
    data = rbytes(rng, n)
    for m in p.m:
        at = m.long(TCD28_DADDR)
        if 0x80000000 <= at and at + n <= 0x80010000:
            m.put(at, data)
    return n


class _Wd:
    """one pair under the frame-by-frame model of the DSPI: both machines see the same registers each frame"""

    def __init__(self, p: Pair, rng):
        self.p, self.rng, self.tcnt, self.fr, self.bad = p, rng, rng.randrange(0x10000), rng.randrange(1 << 30), []
        p.put(0x80000000, rbytes(rng, 0x10000))
        p.phase(rng)                                     # (2026-12-02, reply2x: ours' roles at random)
        p.put(0x42441958, struct.pack(">I", 2748))
        p.put(WD_MCR, struct.pack(">I", 0x80010C00))
        for a in (WD_ES, WD_ERRL):
            p.put(a, bytes(4))
        self.o = p.m[1]
        for name in ("skl_wd_run", "skl_wd_fires", "skl_wd_resumes"):
            self.o.put(self.o.sym(name), bytes(4))

    def regs(self, done, txctr=0, sr_main=None):
        sr = (self.rng.getrandbits(32) & ~(1 << 28) & ~0xF000) | done << 28 | txctr << 12
        for m in self.p.m:
            m.put(WD_SR, struct.pack(">I", sr))
            m.put(WD_TCR, struct.pack(">I", (self.tcnt & 0xFFFF) << 16))
            m.put(WD_FRAMES, struct.pack(">I", self.fr))
        if sr_main is not None:
            self.p.m[0].put(WD_SR, struct.pack(">I", sr_main(sr)))
        return sr

    def call(self, frame=0x80005E60, ln=2688):
        args = (ln, frame, 2748, 0x800053A4)
        for m in self.p.m:
            m.begin()
            sp = STACK_TOP - 0x1000
            m.put(sp, struct.pack(">IIIII", HALT, *args))
            for r in DREG + AREG[:6]:
                m.uc.reg_write(r, 0x11110000 + r)
            m.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
            m.uc.reg_write(UC_M68K_REG_A7, sp)
            m.run(0x400CF922, HALT)
        self.fr += 1

    def dma(self):
        """(2026-12-02, reply2x) the eDMA 28 transfer a push started, done at once: the same reply bytes into each
        machine's programmed destination (stock's RB0, ours' skl_rdst), so the next frame's reply is a real one"""
        dma_now(self.p, self.rng)

    def same(self, what, pushed, regs_skip=("d1", "a0", "a1"), pw=True):
        skip = (CNT_AT, CNT_AT + 1) if pushed else ()
        d = self.p.compare(what, regs_skip=regs_skip, sp_floor=STACK_TOP - 0x1000, skip=skip)
        if not pw:
            d = [x for x in d if "peripheral writes" not in x]
        self.bad += d
        self.dma()
        return not d

    def healthy(self, n, what):
        """N frames, each pushing (the last transfer ended), TCNT on by a frame's words: stock's behaviour, both"""
        for _ in range(n):
            self.regs(1)
            self.call()
            self.same(f"{what}: a healthy frame", True)
            self.tcnt += WD_W

    def long(self, name):
        return self.o.long(self.o.sym(name))


def _wd_stall(w: _Wd, k, txctr, what, err=False, kt=None, fire=True):
    """a push that never ends after K words reach the wire (TXCTR more in the FIFO); then frames with EOQF clear until
    the watchdog fires (WD_N); -> the staging's data halves as that push left them (the frame the SHARC was getting)"""
    p, o = w.p, w.o
    w.regs(1)
    w.call()                                             # the push whose transfer stops
    w.same(f"{what}: the push before the stall", True)
    stage = bytes(o.uc.mem_read(WD_STAGE, 4 * WD_W))
    taken = k + txctr
    for m in p.m:                                        # the hardware's state once it stopped
        m.put(WD_T29 + 0x14, struct.pack(">H", WD_W - taken if taken < WD_W else WD_W))
        m.put(WD_T29 + 0x1E, struct.pack(">H", 0x08 | (0x80 if taken >= WD_W else 0)))
        if err:
            m.put(WD_ES, struct.pack(">I", 0x8000001D | 1 << 8))      # VLD | channel 29, a source bus error (model)
            m.put(WD_ERRL, struct.pack(">I", 1 << 29))
    w.tcnt += k if kt is None else kt
    fires0 = w.long("skl_wd_fires")
    for i in range(WD_N - 1):
        w.regs(0, txctr)
        w.call()
        w.same(f"{what}: stalled frame {i + 1}", False)
    if w.long("skl_wd_fires") != fires0 or w.long("skl_wd_run") != WD_N - 1:
        w.bad.append(f"{what}: {WD_N - 1} skips: fires {w.long('skl_wd_fires') - fires0}, run {w.long('skl_wd_run')}")
    return stage, fires0


def check_wd(p: Pair, rng, n, neg=False):
    """the watchdog: stock's behaviour on every frame of a healthy link and of skip runs under WD_N (the counter bytes
    aside, as in fill); the re-arm on the WD_N-th skip in a row: a resume of the stopped frame from k (k = 1, mid,
    W - 1, with an eDMA error too) whose words make, with the k the SHARC holds, exactly the staged frame (its EOQ
    entry last), stock's skip on that frame and a normal push on the next; a fresh re-arm then stock's push in the same
    frame (k = 0, the two counts disagreeing, TCNT's k out of range); the service frame's skips never counted"""
    bad, counts = 0, [0, 0, 0, 0, 0]
    o = p.m[1]
    if "skl_wd_run" not in o.code["layout"]:
        print("  wd: no watchdog in this build")
        return 0, counts
    fault = {"nofire": ("b1fc00000010", "b1fc00007fff"),     # WD_N raised to 0x7fff (cmpa.l #16,%a0)
             "addr": ("068280002510", "068280002514")}.get(neg)  # the resume's source one entry late

    def mk():
        q = p.fresh()
        if fault:
            m = q.m[1]
            at = m.sym("skl_wd")
            code = bytes(m.uc.mem_read(at, 0x400))
            j = code.find(bytes.fromhex(fault[0]))
            assert j >= 0, f"skl_wd: {fault[0]} not found"
            m.put(at + j, bytes.fromhex(fault[1]))
        return q
    # 1. a healthy link with skip runs under WD_N (stock's behaviour every frame, no re-arm)
    w = _Wd(mk(), rng)
    frames = max(200, n)
    run = 0
    for f in range(frames):
        done = 1 if run >= WD_N - 1 else int(rng.random() < 0.6)
        run = 0 if done else run + 1
        w.regs(done, rng.randrange(5) if not done else 0)
        w.call(0x80005E60 if rng.random() < 0.97 else 0x4244198C, 2688)
        w.same(f"wd healthy frame {f} (done {done})", bool(done))
        if done:
            w.tcnt += WD_W
            for m, c in zip(w.p.m, (0, 1)):
                counts[c] += m.count
            counts[2] += 1
    if w.long("skl_wd_fires"):
        w.bad.append(f"wd: {w.long('skl_wd_fires')} re-arms on a healthy link of {frames} frames (runs under {WD_N})")
    print(f"  wd: {frames} frames of a healthy link (skip runs 0..{WD_N - 1}): re-arms {w.long('skl_wd_fires')}")
    bad += len(w.bad)
    for x in w.bad[:5]:
        print("  " + x)
    # 2. the service frame's skips are never counted
    w = _Wd(mk(), rng)
    w.healthy(2, "wd service")
    for i in range(3 * WD_N):
        w.regs(0)
        w.call(0x4244198C, 2688)
        w.same(f"wd service skip {i}", False)
    if w.long("skl_wd_fires") or w.long("skl_wd_run"):
        w.bad.append(f"wd service: fires {w.long('skl_wd_fires')} run {w.long('skl_wd_run')} (the service frame counted)")
    bad += len(w.bad)
    for x in w.bad[:5]:
        print("  " + x)
    # 3. the stalls
    cases = [("k=1", 1, 0, False, None, "resume"), ("k=mid", 700, 3, False, None, "resume"),
             ("k=1373", WD_W - 1, 0, False, None, "resume"), ("k=mid, eDMA error", 517, 2, True, None, "resume"),
             ("k=0", 0, 0, False, None, "fresh"), ("k=0, FIFO full", 0, 4, True, None, "fresh"),
             ("counts disagree", 300, 0, False, 301, "fresh"), ("TCNT out of range", 300, 0, False, 2000, "fresh"),
             ("all sent, EOQF not set", WD_W, 0, False, None, "fresh"),
             ("k=random", rng.randrange(1, WD_W), 0, False, None, "resume")]
    for name, k, txctr, err, kt, mode in cases:
        w = _Wd(mk(), rng)
        what = f"wd stall {name}"
        w.healthy(3, what)
        stage, fires0 = _wd_stall(w, k, txctr, what, err, kt)
        if mode == "resume":
            sr = w.regs(0, txctr)
            w.call()
            ours = w.p.pw_ours()
            want = _wd_resume_writes(k, sr)
            if ours != want:
                w.bad.append(f"{what}: the re-arm's writes: " + next(
                    (f"#{i} ours {a} want {b}" for i, (a, b) in enumerate(zip(ours + [None] * 99, want + [None] * 99))
                     if a != b), "?"))
            if w.p.m[0].pwrites:
                w.bad.append(f"{what}: stock wrote a peripheral on a skip")
            w.same(f"{what}: the re-arm frame (memory)", False, regs_skip=("d0", "d1", "a0", "a1"), pw=False)
            # the SHARC's side: the K words it holds, then the resumed transfer's: exactly the staged frame, in step
            src = struct.unpack(">I", bytes(w.o.uc.mem_read(WD_T29, 4)))[0]
            cnt = struct.unpack(">H", bytes(w.o.uc.mem_read(WD_T29 + 0x14, 2)))[0]
            sent = bytes(w.o.uc.mem_read(src, 4 * cnt)) if 0x80000000 <= src < 0x80010000 else b""
            got = [stage[4 * i + 2:4 * i + 4] for i in range(k)] + [sent[4 * i + 2:4 * i + 4] for i in range(cnt)]
            want_w = [stage[4 * i + 2:4 * i + 4] for i in range(WD_W)]
            if got != want_w or sent[-4:-2] != b"\x08\x01" or bytes(w.o.uc.mem_read(WD_STAGE, 4 * WD_W)) != stage:
                w.bad.append(f"{what}: the SHARC's frame: {len(got)} words, "
                             f"{'the staged frame' if got == want_w else 'NOT the staged frame'}, "
                             f"last command {sent[-4:-2].hex()}")
            if (w.long("skl_wd_fires") - fires0, w.long("skl_wd_resumes"), w.long("skl_wd_k")) != (1, 1, k):
                w.bad.append(f"{what}: record fires {w.long('skl_wd_fires') - fires0} resumes "
                             f"{w.long('skl_wd_resumes')} k {w.long('skl_wd_k')}")
            if err and (w.long("skl_wd_err") != 1 << 29 or not w.long("skl_wd_es") >> 31):
                w.bad.append(f"{what}: the eDMA error not recorded")
            w.tcnt += WD_W - k                           # the resumed words go out, EOQ last: the next push is stock's
            w.healthy(2, what + ", after")
        else:
            sr_m = w.regs(0, txctr, sr_main=lambda v: v | 1 << 28)
            w.call()
            ours, main_ = w.p.pw_ours(), w.p.m[0].pwrites
            head = [(WD_CERQ, 1, 29), (WD_CERQ, 1, 28)] + _wd_halt_writes()
            if ours[:5] != head or ours[5:] != main_ or not main_:
                w.bad.append(f"{what}: a fresh re-arm then stock's push: ours {ours[:6]}.. ({len(ours)}), "
                             f"stock's push {len(main_)} writes")
            w.same(f"{what}: the re-arm frame (memory)", True, regs_skip=("d0", "d1", "a0", "a1"), pw=False)
            if (w.long("skl_wd_fires") - fires0, w.long("skl_wd_resumes"), w.long("skl_wd_k")) != (1, 0, 0):
                w.bad.append(f"{what}: record fires {w.long('skl_wd_fires') - fires0} resumes "
                             f"{w.long('skl_wd_resumes')} k {w.long('skl_wd_k')}")
            w.tcnt += WD_W
            w.healthy(2, what + ", after")
        print(f"  wd: {what}: {mode}, kt {w.long('skl_wd_kt')} kd {w.long('skl_wd_kd')}, "
              f"{'ok' if not w.bad else 'FAIL'}")
        bad += len(w.bad)
        for x in w.bad[:5]:
            print("  " + x)
    return bad, counts


CHECKS["wd"] = (check_wd, ["nofire", "addr"])

# ---- 10. the frame record ring (2026-11-28, csrc/stocklink skl_frring; docs/design/system/frame-ring.md) ------------------
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools" / "dn2tools" / "src"))
FRAMES_AT = 0x4058F8D4


class _Peek:
    """dn2tools.framering's channel over the emulator's memory (it does what the test channel's PEEK does)"""

    def __init__(self, m: Machine):
        self.m = m

    def peek(self, address: int, length: int) -> bytes:
        return bytes(self.m.uc.mem_read(address, length))


def _ring_frame(rng, event: bool) -> bytes:
    f = bytearray(rbytes(rng, 2688))
    f[34:42] = bytes(8)
    f[42:44] = bytes(2)                                  # (stock's builder never writes these two bytes)
    if event:
        for off in rng.sample((34, 36, 38, 40), rng.choice([1, 1, 2, 4])):
            f[off:off + 2] = struct.pack(">H", rng.randrange(1, 0x10000))
    return bytes(f)


def check_ring(p: Pair, rng, n, neg=None):
    """ours alone: N audio pushes (about a third carry a trigger mask) through the fill; the ring read back with
    dn2tools.framering.read_ring (PEEK over the emulator's memory) holds exactly the pushes that carried a mask, the
    last ENTRIES of them, each with its frame's header and slot map, its frame clock, its counter and push count; stale
    bytes in the ring's RAM never show; a push without a mask costs 8 instructions and writes nothing there.
    NEG: a fault patched into skl_fill's test ('never' records nothing, 'noskip' records every push)."""
    from dn2tools import framering as FR                 # noqa: PLC0415
    o = p.m[1]
    lay = o.code["layout"]
    if "skl_fr_ptr" not in lay:
        print("  ring: no frame ring in this build (nothing to prove)")
        return 0, [0, 0, 0, 0, 0]
    at = o.sym("skl_fill")
    code = bytes(o.uc.mem_read(at, 0x100))
    k = code.find(bytes.fromhex("84806704"))        # or.l d0,d2 ; beq.s 6f
    assert k >= 0, "skl_fill: the trigger-mask test not found"
    if neg == "never":
        o.put(at + k + 2, bytes.fromhex("6004"))         # bra.s: no record
    elif neg == "noskip":
        o.put(at + k + 2, bytes.fromhex("4e71"))  # nop: every push is recorded
    ring0 = lay["fr_ram"]
    o.put(ring0, rbytes(rng, 0xB000))                    # the last run's ring: stale bytes everywhere
    o.put(o.sym("skl_fr_ptr"), bytes(4))
    pushes0 = o.long(o.sym("skl_pushes"))
    want, bad, cost = [], 0, {True: [], False: []}
    for t in range(n):
        event = rng.random() < 0.33
        frame = _ring_frame(rng, event)
        o.put(0x80005E60, frame)
        o.put(0x42441958, struct.pack(">I", 2748))
        o.put(0xEC03802C, struct.pack(">I", 1 << 28))
        o.put(FRAMES_AT, struct.pack(">I", 5000 + 7 * t))
        if "skl_wd_run" in lay:
            o.put(o.sym("skl_wd_run"), bytes(4))
        o.begin()
        sp = STACK_TOP - 0x1000
        o.put(sp, struct.pack(">IIIII", HALT, 2688, 0x80005E60, 2748, 0x800053A4))
        for r in DREG + AREG[:6]:
            o.uc.reg_write(r, 0x11110000 + r)
        o.uc.reg_write(UC_M68K_REG_A6, FP_FRAME)
        o.uc.reg_write(UC_M68K_REG_A7, sp)
        o.run(0x400CF922, HALT)
        cost[event].append(o.count)
        if event:
            want.append((5000 + 7 * t, o.long(o.sym("skl_fcount")), o.long(o.sym("skl_pushes")), frame[:220], frame[2648:2684]))
    ring = FR.read_ring(_Peek(o))
    if neg is None:
        diffs = []
        if not ring["present"] or ring["total"] != len(want):
            diffs.append(f"ring total {ring.get('total')} for {len(want)} pushes with a mask")
        keep = want[-ring.get("entries", 0):] if ring["present"] else []
        got = ring["records"]
        if len(got) != len(keep) or ring.get("skipped"):
            diffs.append(f"{len(got)} records read, {len(keep)} expected (skipped {ring.get('skipped')})")
        for i, (r, w) in enumerate(zip(got, keep)):
            raw_head = bytes.fromhex(r["header_hex"])
            if (r["frames"], r["counter"], r["pushes"], raw_head) != w[:4] or r["seq"] != len(want) - len(keep) + i + 1:
                diffs.append(f"record {i} (seq {r['seq']}): frames/counter/pushes/header differ from the push's")
                break
            if r["slot_map"] != [struct.unpack(">H", w[4][2 + 2 * s:4 + 2 * s])[0] for s in range(16)]:
                diffs.append(f"record {i}: the slot map differs")
                break
        if got and "t_s" not in got[0]:
            diffs.append("decoder")
        bad = len(diffs)
        for d in diffs[:5]:
            print("  ring: " + d)
        if want and ring["present"]:
            ev, no = sum(cost[True]) / len(cost[True]), sum(cost[False]) / max(1, len(cost[False]))
            print(f"  ring: {len(want)} records of {n} pushes (ring keeps {ring['entries']}, read {len(got)}); instructions a push: "
                  f"with a mask {ev:.0f}, without {no:.0f}: the ring costs {ev - no:.0f} on a push with a mask, "
                  f"and the 8-instruction mask test on every push (the routine is ~3,500 either way)")
    else:
        n_got = ring["total"] if ring["present"] else 0
        bad = int(n_got != len(want))
    return bad, [0, 0, 0, 0, 0]


CHECKS["ring"] = (check_ring, ["never", "noskip"])


# each stocklink site (dnfw.waverider.coldfire STOCKLINK_SITES, by symbol) -> the checks that prove it
SITE_CHECKS = {"skl_fill": ("fill", "ring"), "skl_rcopy": ("fill", "rcopy", "rflip"),
               # 2026-12-02 (reply2x, csrc/stocklink 10.)
               "skl_daddr": ("fill", "wd", "rflip", "rsites"), "skl_rlea": ("usbout", "rsites"), "skl_rlea16": ("rsites",),
               "skl_rpea": ("rsites",), "skl_rw11": ("rflip", "rsites"), "skl_mode5": ("tx",), "skl_modex": ("tx",),
               "skl_isr_install": ("tx",), "skl_usbout": ("usbout",),
               "obf_build_pair": ("obbuild", "obcue"), "obf_in_loop": ("obin", "obbad"), "skl_rxclr": ("rxclr",), "obf_clr": ("obin",),
               "skl_wd": ("fill", "wd"), "usbfs_speed_hook": ("usbspeed",), "usbfs_unplug_hook": ("usbwin",), "usbfs_mode_hook": ("usbwin",),
               "xf_request_hook": ("usbwin",),
               **{s: ("usbwin",) for s in ("usbfs_in_reset", "usbfs_in_slot", "usbfs_in_rate", "usbfs_in_start", "usbfs_cb_mask", "usbfs_out_tok", "usbfs_out_slot", "usbfs_out_len", "usbfs_fb_value", "usbfs_fb_tok", "usbfs_fb_len", "usbfs_silent", "usbfs_out_rd")}}
GATE_N = {"fill": 600, "rcopy": 2000, "tx": 4000, "usbout": 800, "obbuild": 1500, "obcue": 600, "obin": 1500, "obbad": 600, "rxclr": 600,
          "wd": 3000, "ring": 500, "rflip": 1500, "rsites": 1800, "usbspeed": 3000, "usbwin": 300, "obring": 1500}


def run_checks(make, names, n, seed, negative) -> bool:
    ok = True
    for what in names:
        fn, faults = CHECKS[what]
        rng = random.Random(seed)
        bad, counts = fn(make(), rng, n or GATE_N[what])
        k = max(1, counts[2])
        print(f"{what}: {n or GATE_N[what]} trials, {bad} differing; instructions a call in the common case "
              f"({counts[2]} calls): main {counts[0] / k:.0f}, ours {counts[1] / k:.0f}; uncached loads + stores "
              f"main {counts[3] / k:.0f}, ours {counts[4] / k:.0f}", flush=True)
        ok &= bad == 0
        if negative:
            for f in faults:
                nb, _ = fn(make(), random.Random(seed + 7), min(n or GATE_N[what], 400), f)
                print(f"{what}: negative control {f}: {nb} differing (must be > 0)", flush=True)
                ok &= nb > 0
    return ok


def gate(stock3: bytes, build3: bytes, code: dict, seed: int) -> bool:
    """the gate's linkfast: every stocklink site the build edits, proved against the same build with it put back"""
    from dnfw.waverider.coldfire import OBRING_SITES, declared_sites, site_bytes     # noqa: PLC0415
    syms = code.get("c_text_symbols", {})
    base, names, on = bytearray(build3), [], []
    for va, stock_hex, sym, call, _what, tail in declared_sites():
        at, want = va - BASE, bytes.fromhex(stock_hex)
        have = build3[at:at + len(want)]
        if have == want:
            continue
        shape = site_bytes(stock_hex, syms.get(sym, 0), call, tail)
        if sym not in syms or have != shape:
            print(f"FAIL: {va:#x} ({sym}) is neither stock's bytes nor the jump to {sym} the code map names")
            return False
        if sym not in SITE_CHECKS:
            print(f"FAIL: {va:#x} ({sym}) has no check here")
            return False
        base[at:at + len(want)] = want
        on.append(f"{va:#x} {sym}")
        names += [c for c in SITE_CHECKS[sym] if c not in names]
    for va, stock_hex, new_hex, _what, _after in OBRING_SITES:   # (2026-12-02, round 2 B) the ring of 12
        at, want = va - BASE, bytes.fromhex(stock_hex)
        have = build3[at:at + len(want)]
        if have == want:
            continue
        if have != bytes.fromhex(new_hex):
            print(f"FAIL: {va:#x} (the Overbridge ring's bound) is neither stock's {stock_hex} nor {new_hex}")
            return False
        base[at:at + len(want)] = want
        on.append(f"{va:#x} obring")
        names += [] if "obring" in names else ["obring"]
    if not on:
        print("PASS: no declared site in this build (DN2_STOCK_LINK_FAST and DN2_OB_FAST off): nothing to prove")
        return True
    print(f"{len(on)} declared sites on: " + ", ".join(on), flush=True)
    ok = run_checks(lambda: Pair(bytes(base), code, build3, code), [c for c in CHECKS if c in names], 0, seed, True)
    print(("PASS" if ok else "FAIL") + f": {len(on)} sites, checks {', '.join(c for c in CHECKS if c in names)}: "
          + ("the same bytes as stock's, every fault found" if ok else "a difference, or a fault not found"))
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    d = sub.add_parser("dev")
    d.add_argument("sec3")
    d.add_argument("base")
    d.add_argument("ours")
    d.add_argument("what", choices=[*CHECKS, "all"])
    d.add_argument("--n", type=int, default=0)
    d.add_argument("--seed", type=int, default=1)
    d.add_argument("--negative", action="store_true")
    d.add_argument("--usb", default=None, help="usbout: A,B,MONO fixed (one setting's counts)")
    g = sub.add_parser("gate")
    g.add_argument("stock3")
    g.add_argument("build3")
    g.add_argument("code")
    g.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if a.mode == "gate":
        ok = gate(open(a.stock3, "rb").read(), open(a.build3, "rb").read(), json.load(open(a.code)), a.seed)
        return 0 if ok else 1
    if a.usb:
        global FIXED
        FIXED = tuple(int(x) for x in a.usb.split(","))
    sec3 = open(a.sec3, "rb").read()
    base, ours = json.load(open(a.base)), json.load(open(a.ours))
    ib, io = applied(sec3, base), applied(sec3, ours)
    ok = run_checks(lambda: Pair(ib, base, io, ours), list(CHECKS) if a.what == "all" else [a.what], a.n, a.seed,
                    a.negative)
    print("ALL SAME" if ok else "DIFFERENCES FOUND")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
