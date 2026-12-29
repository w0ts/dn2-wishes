"""v0.39, ERASE MOD DATA under digikit's ColdFire emulator (csrc/sampler/erase.c,
docs/design/system/erase-mod-data.md): the gate's check. Since 2026-12-10 the item is ERASE THIS FIRMWARE'S DATA (the
User's rule of 2026-11-27: a firmware erases only its own data): the regions are Wishes' records as the registry
(dnfw.multitone.mtfw) names them, the microtuning and PERFORM records among them; every sector of the sample
library (DN2L, DN2X, DN2F) stays byte for byte.

    DT2_SECTIONS=../sec111 DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin \\
    DNFW_EMU_FLAGS='{"weakptr": false}' ../digikit/.venv/bin/python -u scripts/emu_erase.py \\
        --build out/b --snapshot ../digikit/out/snapshots/dn2-1.11/ui800M-v014.snap \\
        --scenario ui|link|boot --json out/erase-ui.json [--png-dir out/erase]

The +Drive is played by Python, as in the link16 and pools checks: the stock block driver's
three entries (0x4012c87a read, 0x4012ca60 write, 0x4012c792 TRIM) become `moveq #0,%d0 ;
rts` and a hook does their work first. Every call is logged as the eMMC commands the stock
routine sends for it (CMD18 / CMD25 at the sector; TRIM: CMD35 start, CMD36 start + count
- 1, CMD38 argument 1, the routine's own arithmetic, docs/design/system/erase-mod-data.md). The device
is the size of the owner's (Kingston, reconfigured: 48,340,992 sectors) unless a scenario
says otherwise.

Scenarios (each from a fresh machine):

- **ui**: the +Drive filled with data in every mod region, in the stock store, in the
  factory buffer and in the free gaps; the browser opened as a person opens it (the sample
  list, FUNC + YES), then +DRIVE, RIGHT: the menu; YES, NO at the first question; RIGHT,
  YES, YES, NO at the second; LEFT out of the menu: after each, not one command but reads,
  the +Drive byte for byte as it was. Then RIGHT, YES, YES, YES: ERASED. Checked: TRIM
  ranges inside the regions only, covering each exactly; not one write from the
  first TRIM on (nor after, a setting changed); every byte outside the regions as it was;
  every sector of the regions read back erased; the verify's reads inside the regions; the
  screens; YES closes. The +Drive's state after selected TRIM calls is kept for **boot**.
- **link**: link command 28 (a wrong word refused, nothing done), then "ERASE": ERASED,
  with a card whose erased state reads 0xFF; command 29's reply. Then a card that ignores
  one TRIM (a sector left as it was: NOT ERASED at that sector) and one whose TRIM returns
  an error (TRIM ERROR at its sector), each failing with the exact sector, the screen drawn.
- **link** (v0.41, a unit's "TRIM ERROR AT 817905"): the card's busy line is played too (PRSSTAT
  bit 24, the eSDHC's DAT0 level, read as the stock TRIM reads it). A **flaky card**: some TRIM
  calls return while the card is still programming (stock's DAT0 wait ends early on a stale
  post), and a command sent then gets no answer (CTOE: the call returns -1, nothing erased),
  as does a read; some calls fail once on their own. It must end ERASED, the regions covered
  exactly, no command ever sent while the line says busy. A card that **keeps failing at one
  sector**: ERASE FAILED at that call's sector after 5 tries, and asked again it carries on
  from that call (not from the start) and fails there again. A card that **stays busy**: CARD
  STAYED BUSY, no command sent to it. v0.39's erase fails the first (TRIM ERROR).
- **boot**: a power-on (the mod's boot code, its own RAM fresh) on each kept state: after
  the first TRIM, inside the lists, after every header, inside the pool's frames, inside
  the library's, and after the whole erase -- and on a +Drive the mod never wrote: each
  boots (no fault, its boot done), reads the pool as empty, writes only in its regions;
  the whole erase boots exactly as the never-written +Drive does (the same state, the same
  writes).
"""

from __future__ import annotations

import argparse
import bisect
import importlib
import json
import os
import pathlib
import random
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from emulib.image import differences                           # noqa: E402
from emulib import bounded                                      # noqa: E402
from emulib.cpu import kept                                       # noqa: E402
from emulib.machine import Machine                             # noqa: E402
mtfw = importlib.import_module("dnfw.multitone.mtfw")             # the registry (2026-12-10; src on the path above)

BLK_READ, BLK_WRITE, BLK_TRIM = 0x4012C87A, 0x4012CA60, 0x4012C792
BLK_READY, BLK_SECTORS = 0x4461C68C, 0x4461C6B0
SYSEX_ROUTER, SYSEX_SENDER = 0x4012194E, 0x401236D2
KIT, SOUND_STRIDE = 0x4210D08C, 1163
DEVICE = 48_340_992                     # the Kingston 32 GB part, reconfigured (docs/research/storage/drive-storage-research.md)
POOL0, POOL_END = 0x600000, 0x6C8001
FLOOR = 0x5D8000                                # erase.c ER_FLOOR (v0.69.2: the wishes record; 0x5E0000, 0x600000 before)
PL0, PL_END = 0x6D0000, 0x6E0300
SET = 0x6FF000
HI, HI_END = 0x6FF800, 0x6FF80F                 # v0.43: the library's folders 64..127 (lib.c); 2026-12-25: 128..223 from 0x6FF808
LIB0, LIB_DATA = 0x700000, 0x700105
XA, XA_END = 0x6F0000, 0x6F0701                 # v0.45: the library's entries 2,048..16,383 (lib.c LIB_X_AT)
INS0, INS_END = 0x5FF000, 0x5FF102             # 2026-11-11: the inserts' records (inserts/store.c), 129 x 2 copies
# v0.69.2 (csrc/include/dmove.h): SAFE MODE's record, the DSP copy and the wishes record below the pool image, the
# bank lists back at upstream's places; the move record DM (never erased)
SB = 0x5FFB00                                  # 2026-11-21: SAFE MODE's boot record, one sector
DN7C, DN7C_END = 0x5FF200, 0x5FFA01            # 2026-11-11: the DSP program's copy (waverider/lzma7cache.c)
S7, S7_END = 0x5EE800, 0x5EF001                 # 2026-11-22: stock's DSP program for SAFE MODE (safemode/stock7.h)
WS, WS_END = 0x5D8000, 0x5EE800                 # 2026-11-11: the wishes record's cells (csrc/wishes/store.c), 92,160
BLA, BLA_END = 0x6E0600, 0x6E0600 + 2 * 64 * 464   # v0.65: the bank lists, projects 0..63 (pools.c: upstream's place)
BLB, BLB_END = 0x6F0800, 0x6F0800 + 2 * 64 * 464   # .. and 64..127
DM = 0x5FFC00                                  # v0.69.2: the move record (dmove.c), never erased
WSET = 0x5FFD00                                # 2026-11-25: Wishes' own settings (jump.c), one sector
TUNE, TUNE_END = 0x6E0400, 0x6E0500            # 2026-12-10: the microtuning records (DN2T, tune.c), erased since
RCL, RCL_END = 0x5EF200, 0x5EFA02               # 2026-12-18: a recalled project in no slot (DN2R, recall/unsaved.c)
PK, PK_END = 0x5F0000, 0x5FC001                 # 2.1: the stored analysis (DN2Y, sampler/peaks.c), header first
PERF, PERF_END = 0x6E0500, 0x6E0600            # 2026-12-10: the PERFORM records (DN2P, perf.c), erased since
INS_MARK = INS_END                             # the inserts' move mark (DN2M), never erased (as the move record DM)
# 2026-12-10, from the registry (dnfw.multitone.mtfw): what ERASE THIS FIRMWARE'S DATA must not name
SAMPLES = ("DN2L", "DN2X", "DN2F")             # the shared sample library: only Multitone's root erases it
KERNEL = ("MTRO", "MTWS", "MTSL")              # Multitone's root, stamps, slots
MARKS = ("DN2V", "DN2M")                       # the move record and the inserts' move mark: a move would run again
SHARED = ("DN2H", "MTSP")                      # the samples' identities and sidecars: kept, as the samples they describe
                                               # (docs/design/sampling/sample-identity.md: "ERASE MOD DATA leaves it";
                                               # sample-sidecar.md item 7: unchanged unless the User decides otherwise)


def ceil(dev):
    """2026-11-25, the library's ceiling (lib.c smp_lib_ceil): the device less 1 GiB, to 1 MiB; LIB_DATA when too small"""
    return (dev - 0x200000) & ~0x7FF if dev > LIB_DATA + 0x200000 + 0x800 else LIB_DATA
OLD = ((0x6E0300, 0x6E0301), (0x6E8000, 0x6E8801), (0x6E0600, 0x6E0700), (0x5E0000, 0x5EE800), (0x6F0800, 0x6FF000),
       (0x5F0000, 0x5FE800), (0x6E0400, 0x6E0502))   # v0.69.2: the places the moves read from (once)
STACK_TOP, SENTINEL = 0x46A20000, 0x46A20400
RESULT = SENTINEL + 0x800               # what a stubbed driver entry returns (the hook sets it)
PRSSTAT = 0xFC0CC024                    # the eSDHC's present state: bit 24 DAT0 (v0.41)

failures: list[str] = []
report: dict = {"checks": {}}


def check(name, ok, detail=""):
    report["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def ins_move(k, s, n):
    """2026-11-22 (inserts/store.c move_once, v0.69.2 dmove.c): the moves read the old places once and write their
    marks (the inserts' mark at INS_END, the move record DM)"""
    return (s in (INS_END, DM) and n == 1) or (k == "R" and any(a <= s and s + n <= b for a, b in OLD))


def regions(dev):
    # 2026-11-28: not the library (DN2L, its extension DN2X, its folders DN2F): shared, the samples
    # 2026-12-10: + the microtuning and PERFORM records (DN2T, DN2P)
    return [(POOL0, POOL_END), (PL0, PL_END), (SB, SB + 1), (INS0, INS_END), (DN7C, DN7C_END), (WS, WS_END),
            (S7, S7_END), (BLA, BLA_END), (BLB, BLB_END), (SET, SET + 1), (WSET, WSET + 1), (TUNE, TUNE_END),
            (PERF, PERF_END), (RCL, RCL_END), (PK, PK_END)]


def registry_formats():
    """2026-12-10: the registry's +Drive formats -> {id: (owner, [(first, end excluded)])} (absolute ranges only; the
    library's CEIL-relative end read as the device's end, it only bounds what must never be named)"""
    reg = mtfw.registry()
    return reg, {m.id: (m.owner, [(r.lo.offset if not r.lo.base else 1 << 40,
                                   r.hi.offset + 1 if not r.hi.base else 1 << 40) for r in m.drive])
                 for m in reg.formats}


def registry_problems(regs=None):
    """2026-12-10, the User: ERASE THIS FIRMWARE'S DATA erases Wishes' records only. REGS (the regions) against the
    registry: every format Wishes owns or implements is inside them, but the samples (SAMPLES), their identities and
    sidecars (SHARED), Multitone's kernel (KERNEL) and the move marks (MARKS); none of those is touched; and nothing lies in another line's own range.
    -> the problems, [] when none"""
    regs = regions(DEVICE) if regs is None else regs
    reg, fmts = registry_formats()
    line = reg.firmware(mtfw.WISHES)
    ours = {k for k, (owner, _) in fmts.items() if owner == mtfw.WISHES} | set(line.formats)
    out = []

    def inside(a, b):
        return any(x <= a and b <= y for x, y in regs)

    def touches(a, b):
        return any(a < y and x < b for x, y in regs)
    for k, (owner, spans) in sorted(fmts.items()):
        for a, b in spans:
            if k in SAMPLES or k in SHARED or k in KERNEL or k in MARKS:
                if touches(a, b):
                    out.append(f"{k} {a:#x}..{b - 1:#x} is named, and must never be")
            elif k == "DN2W" or k in ours:
                if not inside(a, b):
                    out.append(f"{k} {a:#x}..{b - 1:#x} (Wishes' records) is not erased")
            elif touches(a, b):
                out.append(f"{k} {a:#x}..{b - 1:#x} (line {owner}'s own) is named")
    # nothing outside Wishes' own line span and the formats it implements (the lists' superblock-to-lists gap,
    # 0x6D0002..0x6D00FF, is pools.c's own region, inside DN2J..DN2K's reach)
    allowed = [(r.lo.offset, r.hi.offset + 1) for r in line.drive if not r.lo.base and not r.hi.base]
    allowed += [ab for k in ours | {"DN2W"} if k not in SAMPLES + SHARED + KERNEL + MARKS for ab in fmts[k][1]]
    allowed += [(0x6D0002, 0x6D0100)]
    for a, b in regs:
        s = a
        while s < b:
            nxt = [y for x, y in allowed if x <= s < y]
            if not nxt:
                out.append(f"{s:#x} (in {a:#x}..{b - 1:#x}) is not Wishes'")
                break
            s = max(nxt)
    return out


def library(s, n, dev):
    """2026-11-28: the library (DN2X, DN2F, DN2L to its ceiling): no longer erased, still Wishes' to read and write at
    power-on (lib.c makes a fresh one where none checks)"""
    return any(a <= s and s + n <= b for a, b in ((XA, XA_END), (HI, HI_END), (LIB0, ceil(dev))))


def identities_read(k, s, n):
    """2026-12-13 (MT_SV_OWN, the batch build): Wishes' own sample identity engine (mtdata/ids.c) reads the samples'
    identities (DN2H, the registry's span) at power-on, as stage 1's did for it. A READ only: DN2H stays SHARED, a
    write there at power-on is still outside"""
    return k == "R" and any(a <= s and s + n <= b for a, b in registry_formats()[1]["DN2H"][1])


def joined(regs):
    """REGS with the ones that touch as one range, as the TRIMs' cover is merged (2026-11-12: the wishes
    record's cells end where the settings sector starts, 0x6FF000)"""
    out = []
    for a, b in sorted(regs):                   # (v0.65.1: the bank lists lie below the pool image)
        if out and out[-1][1] == a:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


def in_regions(s, n, dev):
    return any(a <= s and s + n <= b for a, b in regions(dev))


class Disk:
    """the +Drive: written sectors, and the ranges TRIM erased (read as ERASED)"""

    def __init__(self, dev=DEVICE, erased=0x00):
        self.s: dict[int, bytes] = {}
        self.ks: list[int] = []
        self.dirty = False
        self.trimmed: list[list[int]] = []
        self.dev, self.erased = dev, erased
        self.log: list[tuple] = []           # ("R"|"W"|"T", sector, sectors)
        self.cmds: list[tuple[int, int]] = []    # the eMMC commands, (index, argument)
        self.ignore = None                   # a sector a TRIM leaves as it was (a bad card)
        self.fail_at = None                  # the TRIM call that returns an error
        self.on_trim = None
        # v0.41: the card's busy line (PRSSTAT's DAT0), as PRSSTAT reads and calls see it
        self.busy = 0                        # reads (or calls) the card stays busy for
        self.rng = None                      # a flaky card: early returns, one-off errors
        self.stuck = None                    # a sector whose TRIM always fails
        self.busy_after = None               # the TRIM call after which the card stays busy
        self.while_busy = 0                  # commands sent while the line said busy
        self.prs_reads = 0
        self.busy_seen = 0                   # PRSSTAT reads that found it busy
        self.failed: list[tuple] = []        # ("T"|"R", sector, sectors): calls that returned -1

    def tick(self):
        if self.busy > 0 and self.busy < 1 << 30:
            self.busy -= 1

    def copy(self):
        d = Disk(self.dev, self.erased)
        d.s = dict(self.s)
        d.trimmed = [list(t) for t in self.trimmed]
        d.dirty = True
        return d

    def put(self, sector, data):
        if sector not in self.s:
            self.dirty = True
        self.s[sector] = bytes(data)

    def get(self, sector):
        if sector in self.s:
            return self.s[sector]
        i = bisect.bisect_right([t[0] for t in self.trimmed], sector) - 1
        if i >= 0 and self.trimmed[i][0] <= sector < self.trimmed[i][1]:
            return bytes([self.erased]) * 512
        return bytes(512)

    def trim(self, s, n):
        if self.dirty:
            self.ks = sorted(self.s)
            self.dirty = False
        i = bisect.bisect_left(self.ks, s)
        j = bisect.bisect_left(self.ks, s + n)
        for k in self.ks[i:j]:
            if k != self.ignore:
                del self.s[k]
        self.ks[i:j] = [k for k in self.ks[i:j] if k == self.ignore]
        if self.trimmed and self.trimmed[-1][1] == s:
            self.trimmed[-1][1] = s + n
        else:
            self.trimmed.append([s, s + n])
            self.trimmed.sort()
        if self.ignore is not None and s <= self.ignore < s + n and self.ignore not in self.s:
            pass


def install(a, machine):
    stock = open(os.path.join(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin"), "rb").read()
    snap_image = pathlib.Path(a.snapshot + ".section_3_MAIN_OS.bin")
    if snap_image.exists():
        back = [(va, stock[va - 0x40000400:va - 0x40000400 + len(b)]) for va, b in
                differences(stock, snap_image.read_bytes()) if va + len(b) <= 0x40000400 + len(stock)]
        machine.apply(back)
    image = (pathlib.Path(a.build) / "section_3_MAIN_OS.bin").read_bytes()
    machine.apply(differences(stock, image))
    sys.path.insert(0, str(HERE.parent / "src"))
    from dnfw.mods import platform                         # noqa: PLC0415
    for va, blob in platform.emu_runtime(image):
        machine.write(va, blob)
    from emulib import attkit
    attkit.store_kit(machine)  # (2026-11-21) a converted kit stored back: converted once
    # the sample link's 5 MB RAM window (SMP_MIRROR) is DDR on the unit; the snapshot maps
    # only the pages stock touched (as emu_slides.py)
    from unicorn import UC_PROT_ALL, UcError
    from dnfw.sampler import machines as SMx                # noqa: PLC0415
    for page in [*range(SMx.MIRROR, SMx.MIRROR + 0x500000, 0x100000),   # (v0.65: and the banks' RAM)
            *range(SMx.BANK_RAM & ~0xFFFFF, SMx.BANK_RAM + SMx.BANK_RAM_BYTES + 0xFFFFF & ~0xFFFFF, 0x100000)]:
        try:
            machine.uc.mem_map(page, 0x100000, UC_PROT_ALL)
        except UcError:
            pass
    machine.flush()


def harness(a, disk, ready=True):
    """-> a machine with the build in, the +Drive played by DISK"""
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    machine = Machine(a.snapshot)
    uc = machine.uc
    install(a, machine)
    state = {"disk": disk, "calls": 0}

    def blk(uc_, address, size, user):
        d = state["disk"]
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        try:
            if address == BLK_TRIM:
                s, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
                state["calls"] += 1
                if d.busy > 0:                  # v0.41: the card still programming: CMD35 unanswered
                    d.while_busy += 1
                    d.tick()
                    d.cmds.append((35, s))
                    d.failed.append(("T", s, n))
                    uc.mem_write(RESULT, struct.pack(">i", -1))
                    return
                once = d.rng is not None and d.rng.random() < 1 / 60
                if (d.fail_at is not None and state["calls"] == d.fail_at) or once \
                        or (d.stuck is not None and s <= d.stuck < s + n):
                    d.cmds.append((35, s))
                    d.failed.append(("T", s, n))
                    uc.mem_write(RESULT, struct.pack(">i", -1))               # no answer (CTOE)
                    return
                d.log.append(("T", s, n))
                d.cmds += [(35, s), (36, (s + n - 1) & 0xFFFFFFFF), (38, 1)]   # 0x4012c792's own
                if d.rng is not None and d.rng.random() < 1 / 20:
                    # returned early: still programming, briefly, or for longer than a pass's look
                    d.busy = d.rng.randrange(1, 8) if d.rng.random() < 0.7 else d.rng.randrange(5000, 9000)
                if d.busy_after is not None and state["calls"] >= d.busy_after:
                    d.busy = 1 << 30
                uc.mem_write(RESULT, bytes(4))
                d.trim(s, n)
                if d.on_trim:
                    d.on_trim(state["calls"], s, n)
                return
            uc.mem_write(RESULT, bytes(4))
            s, nbytes, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
            n = nbytes // 512
            if address == BLK_READ and d.busy > 0:
                d.while_busy += 1
                d.tick()
                d.failed.append(("R", s, n))
                uc.mem_write(RESULT, struct.pack(">i", -1))
                return
            if address == BLK_READ:
                d.log.append(("R", s, n))
                d.cmds.append((18, s))
                uc.mem_write(buf, b"".join(d.get(s + k) for k in range(n)))
            else:
                d.log.append(("W", s, n))
                d.cmds.append((25, s))
                data = bytes(uc.mem_read(buf, nbytes))
                for k in range(n):
                    d.put(s + k, data[512 * k:512 * k + 512])
        except Exception as e:                  # noqa: BLE001 -- the report says
            state.setdefault("errors", []).append(repr(e)[:200])
    # each entry becomes move.l RESULT,%d0 ; rts, and the hook does its work (and sets RESULT) first
    machine.write(RESULT, bytes(4))
    for va in (BLK_READ, BLK_WRITE, BLK_TRIM):
        machine.write(va, bytes.fromhex("2039") + struct.pack(">I", RESULT) + bytes.fromhex("4e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    machine.write(BLK_READY, struct.pack(">I", 1 if ready else 0))
    machine.write(BLK_SECTORS, struct.pack(">I", disk.dev))
    # v0.41: PRSSTAT (0xfc0cc024) as the card's busy line says: DAT0 (bit 24) low while busy,
    # no inhibit (bits 0, 1) -- each read is time passing
    from unicorn import UC_HOOK_MEM_READ

    def prs(uc_, typ, address, size, value, user):
        d = state["disk"]
        d.prs_reads += 1
        busy = d.busy > 0
        d.busy_seen += busy
        d.tick()
        v = struct.unpack(">I", bytes(uc.mem_read(PRSSTAT, 4)))[0] & ~3
        uc.mem_write(PRSSTAT, struct.pack(">I", (v & ~(1 << 24)) if busy else (v | 1 << 24)))
    uc.hook_add(UC_HOOK_MEM_READ, prs, begin=PRSSTAT, end=PRSSTAT + 3)
    machine.flush()
    return machine, state


def fill(disk, rng):
    """mod data in every region; stock data, the factory buffer and the gaps around them"""
    def junk():
        return bytes(rng.randrange(1, 255) for _ in range(512))
    mod = [POOL0, POOL0 + 1, POOL0 + 2, POOL0 + 777, 0x6C8000, PL0, PL0 + 1, PL0 + 2, 0x6D00FF, 0x6D0100, 0x6D0101,
           0x6D0100 + 256 * 7, 0x6D0100 + 256 * 257, 0x6E02FF, SB, INS0, INS0 + 1, INS0 + 256, INS_END - 1, DN7C, DN7C + 1, DN7C_END - 1, WS, WS + 1, WS + 0x7777, WS_END - 1, S7, S7 + 1, S7 + 1176, S7_END - 1, BLA, BLA + 1, BLA + 464, BLA_END - 1, BLB, BLB + 465, BLB_END - 1, SET,
           TUNE, TUNE + 1, TUNE + 129, TUNE_END - 1, PERF, PERF + 1, PERF + 77, PERF_END - 1, RCL, RCL + 1, RCL + 2, RCL_END - 1,
           PK, PK + 1, PK + 3 * 777 + 2, PK_END - 1]   # (2026-12-10: + DN2T, DN2P; 2.1: + DN2Y)
    mod += [rng.randrange(POOL0, POOL_END) for _ in range(60)]
    other = [0x0, 0x800, 0x1000, 0x2000, 0x58000, 0x457FFF, 0x458000, 0x500000, 0x5D7FFF, S7_END, RCL - 1, RCL_END, 0x5EFFFF, PK - 1, PK_END, 0x5FE7FF, INS0 - 1,
             INS_END, DN7C - 1, DN7C_END, SB - 1, SB + 1, DM, 0x5FFFFF, 0x6C8001, 0x6CFFFF, 0x6E0300, 0x6E03FF, BLA_END, 0x6EFFFF, 0x6F0701, 0x6F07FF, 0x6FF001, 0x6FF7FF, 0x6FF805, 0x6FFFFF]
    # 2026-11-28: the library stays (shared: the samples), headers, extension, folders and frames
    other += [XA, XA + 1, XA + 1792, HI, HI + 4, HI + 8, HI + 9, HI_END - 1, HI_END, LIB0, LIB0 + 1, LIB0 + 256, 0x700104, LIB_DATA, LIB_DATA + 1,
              ceil(disk.dev) - 1] + [s for s in (0x800000, 0x1000000) if s < ceil(disk.dev)]
    other += [rng.randrange(LIB0, ceil(disk.dev)) for _ in range(30)]
    other += [rng.randrange(0, FLOOR) for _ in range(60)]
    # 2026-11-26: above the library's ceiling (the top 1 GiB, the members' END-relative ranges) only DN2L's own
    # extents are Wishes' (none here): whatever lies there stays
    if ceil(disk.dev) < disk.dev:
        other += [ceil(disk.dev), disk.dev - 2049, disk.dev - 1] + [rng.randrange(ceil(disk.dev), disk.dev) for _ in range(20)]
    for s in mod + other:
        disk.put(s, junk())
    return sorted(set(mod)), sorted(set(other))


def guest_call(machine, fn, *args, limit=50_000_000):
    """FN called in the paused machine, every register put back (as emu_waverider_menu.py's
    guest_call); the fast stepper's budget lifted for the call. -> d0"""
    from unicorn import m68k_const as K
    uc = machine.uc
    with kept(uc):                              # D0-A7, PC and SR put back (emulib/cpu.py)
        sp = STACK_TOP - 0x100
        machine.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
        machine.write(SENTINEL, bytes.fromhex("4e714e71"))
        uc.reg_write(K.UC_M68K_REG_A7, sp)
        bounded.run(uc, machine.m, fn, SENTINEL, limit)
        d0 = uc.reg_read(K.UC_M68K_REG_D0)
    return d0


def faults(machine):
    got = list(getattr(machine.m, "faults", []))
    for f in got:
        report.setdefault("fault_records", []).append(repr(f)[:300])
    return got


def browser(machine, panel, lay, SMx):
    """the sample list, then FUNC + YES: the browser on its two stores (the gate's drive
    step's own key sequence, ship_gate.py 6l)"""
    from emulib.panel import YES
    put = lambda va, v: machine.write(va, struct.pack(">I", v))          # noqa: E731
    seen = report.setdefault("lead_in", [])

    def note(what):
        seen.append({"at": what, **{k: struct.unpack(">i", machine.read(lay[k], 4))[0] for k in
                     ("smp_booted", "smp_dir_ok", "smp_lst_open", "smp_fb_open", "smp_fb_store")}})
        print("  lead-in", seen[-1], flush=True)
    panel.settle(2_000_000)
    for t in range(16):
        machine.write(KIT + 52 + SOUND_STRIDE * t + 0xDE, b"\x08")
    for t in range(16):
        machine.write(KIT + 52 + SOUND_STRIDE * t + 0x6A, bytes([2, 0]))
    d = bytearray(0x1000)
    struct.pack_into("<II", d, 0, 0x31504D53, 4)
    struct.pack_into("<IIfI", d, 8, 0x84001000, 48000, 1.0, 1)
    d[0x808:0x80C] = b"KICK"
    machine.write(SMx.MIRROR, bytes(d[:0xC10]))
    put(lay["smp_dir_ok"], 1)
    panel.settle(6_000_000)
    panel.tap((0, 1))                                            # SRC: the track's page
    panel.settle(6_000_000)
    note("SRC")
    put(lay["smp_periods"], 0)
    put(lay["smp_pos_at"], 0)
    panel.settle(12_000_000)
    panel.tap((0, 1))
    panel.settle(6_000_000)
    for t in range(16):
        machine.write(KIT + 52 + SOUND_STRIDE * t + 0x6A, bytes([3, 0]))
    put(lay["smp_overlay_dirty"], 1)
    panel.settle(10_000_000)
    guest_call(machine, lay["smp_quant"], KIT + 52, SMx.RECORDS[SMx.SAMP_REC][0], 2 << 8)   # SAMP turned: the list
    machine.write(KIT + 52 + 0x6A, bytes([2, 0]))
    put(lay["smp_overlay_dirty"], 1)
    panel.settle(10_000_000)
    note("SAMP turned")
    panel.hold((2, 0), 2_000_000)                               # FUNC + YES
    panel.tap(YES)
    panel.let_go((2, 0), 8_000_000)
    note("FUNC + YES")
    panel.screen("erase_lead_in")


def run_ui(a, lay, SMx):
    from emulib.panel import LEFT, NO, RIGHT, UP, YES, Panel
    rng = random.Random(39)
    disk = Disk()
    mod, other = fill(disk, rng)
    machine, st = harness(a, disk, ready=False)                 # (as the drive step's machine)
    panel = Panel(machine, png_dir=a.png_dir or "out/erase")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    f0 = len(faults(machine))
    panel.settle(20_000_000)
    browser(machine, panel, lay, SMx)
    machine.write(BLK_READY, struct.pack(">I", 1))              # the +Drive up from here on
    panel.settle(4_000_000)
    check("the browser opens on its two stores", i32("smp_fb_open") == 1 and i32("smp_fb_store") == -1,
          f"open {i32('smp_fb_open')}, store {i32('smp_fb_store')}")
    if i32("smp_fb_cur") != 0:
        panel.tap(UP, after=4_000_000)                          # +DRIVE
    before = {s: disk.get(s) for s in mod + other}
    mark = len(disk.log)

    def nothing(what):
        new = [x for x in disk.log[mark:] if x[0] != "R"]
        same = all(disk.get(s) == b for s, b in before.items())
        check(f"{what}: nothing erased or written", not new and same and i32("smp_er_lock") == 0
              and i32("smp_er_state") == 0, f"{len(new)} command(s), the +Drive {'as it was' if same else 'CHANGED'}")
    panel.tap(RIGHT, after=6_000_000)
    report["screens"] = {"menu": panel.screen("erase_menu")}
    check("+DRIVE, RIGHT: the ERASE MOD DATA menu", i32("smp_fb_menu") == 3, f"menu {i32('smp_fb_menu')}")
    panel.tap(YES, after=6_000_000)
    report["screens"]["ask1"] = panel.screen("erase_ask1")
    check("YES: the first question", i32("smp_fb_menu") == 4)
    panel.tap(NO, after=6_000_000)
    check("NO at the first question closes it", i32("smp_fb_menu") == 0 and i32("smp_fb_open") == 1)
    nothing("NO at the first question")
    panel.tap(RIGHT, after=4_000_000)
    panel.tap(YES, after=4_000_000)
    panel.tap(YES, after=6_000_000)
    report["screens"]["ask2"] = panel.screen("erase_ask2")
    check("YES, YES: the second question", i32("smp_fb_menu") == 5)
    panel.tap(NO, after=6_000_000)
    check("NO at the second question closes it", i32("smp_fb_menu") == 0)
    nothing("NO at the second question")
    panel.tap(RIGHT, after=4_000_000)
    panel.tap(LEFT, after=4_000_000)
    check("LEFT leaves the menu", i32("smp_fb_menu") == 0)
    nothing("LEFT out of the menu")

    # the erase, with the +Drive kept after selected TRIM calls (the boot scenario's)
    keep = {1: "after the pool's header", 12: "inside the lists", 34: "after the lists",
            38: "after every header", 41: "after the inserts' records",     # 2026-12-10: + 2 (the tunings, PERFORM)
            200: "inside the pool's frames", 2000: "inside the library's frames"}
    kept = {}

    def on_trim(k, s, n):
        if k in keep:
            kept[keep[k]] = disk.copy()
    disk.on_trim = on_trim
    mark = len(disk.log)
    panel.tap(RIGHT, after=4_000_000)
    panel.tap(YES, after=4_000_000)
    panel.tap(YES, after=4_000_000)
    panel.tap(YES, after=4_000_000)
    report["screens"]["erasing"] = panel.screen("erase_running")
    for k in range(400):
        if i32("smp_er_state") in (3, 4) or (k >= 3 and i32("smp_er_state") == 0):
            break
        panel.settle(10_000_000)
    panel.settle(6_000_000)
    report["screens"]["done"] = panel.screen("erase_done")
    stt, err = i32("smp_er_state"), i32("smp_er_err")
    report.update(state=stt, err=err, trims=i32("smp_er_trims"), reads=i32("smp_er_reads"),
                  verified=[i32("smp_er_checks"), i32("smp_er_nchecks")], sector=f"{i32('smp_er_sector') & 0xFFFFFFFF:#x}")
    check("three YES: ERASED", stt == 3 and err == 0, f"state {stt}, err {err}, sector {report['sector']}")
    log = disk.log[mark:]
    trims = [(s, n) for k, s, n in log if k == "T"]
    writes = [(s, n) for k, s, n in log if k == "W"]
    reads = [(s, n) for k, s, n in log if k == "R"]
    first_t = next((i for i, x in enumerate(log) if x[0] == "T"), None)
    report["commands"] = {"trims": len(trims), "writes": len(writes), "reads": len(reads),
                          "cmd35": sum(1 for c, _ in disk.cmds if c == 35), "cmd38": sum(1 for c, _ in disk.cmds if c == 38),
                          "first_trims": [f"{s:#x}+{n}" for s, n in trims[:6]], "last_trim": f"{trims[-1][0]:#x}+{trims[-1][1]}" if trims else None}
    check("every TRIM inside one of the regions, never below 0x5D8000 (ER_FLOOR), at most 2,048 sectors",
          trims and all(in_regions(s, n, DEVICE) and s >= FLOOR and 1 <= n <= 2048 for s, n in trims),
          f"{len(trims)} TRIM calls")
    cover = sorted(trims)
    merged = []
    for s, n in cover:
        if merged and merged[-1][1] == s:
            merged[-1][1] = s + n
        elif merged and merged[-1][1] > s:
            merged.append(["OVERLAP", s])
        else:
            merged.append([s, s + n])
    want = [list(r) for r in regions(DEVICE)]          # 2026-11-25: + WSET; the library to its ceiling
    check("the TRIMs cover exactly the regions (2026-11-11: the inserts' records, the DSP program's copy, the wishes record's cells; v0.65 the bank lists; 2026-11-28: not the library), each sector once",
          merged == joined(want), f"{[[hex(x) if isinstance(x, int) else x for x in m] for m in merged]}")
    order = [s for s, _ in trims[:36]]
    nws = (WS_END - WS + 2047) // 2048                  # v0.69.2: the wishes record's calls (45 for 92,160 cells)
    npk = (PK_END - PK + 2047) // 2048                  # 2.1: the stored analysis' calls (25: its header first)
    pk_want = [(s, min(2048, PK_END - s)) for s in range(PK, PK_END, 2048)]
    w = 37 + npk                                        # (the stored analysis after PERFORM: erase.c job 5)
    check("headers first: the pool's, the lists' region, the settings, the tunings and PERFORM (2026-12-10), the "
          "stored analysis from its header (2.1), the inserts' records, the DSP program's copy, the wishes record's "
          "cells (2026-11-11), then the frames (2026-11-28: no library)",
          len(trims) > w + 61 + nws and order[0] == POOL0 and order[1] == PL0 and SET in order[:36]
          and trims[35] == (TUNE, TUNE_END - TUNE) and trims[36] == (PERF, PERF_END - PERF)
          and trims[37:w] == pk_want
          and trims[w] == (INS0, INS_END - INS0)
          and trims[w + 1] == (DN7C, 2048) and trims[w + 2] == (DN7C + 2048, DN7C_END - DN7C - 2048)
          and [s for s, _ in trims[w + 3:w + 3 + nws]] == list(range(WS, WS_END, 2048))
          and [s for s, _ in trims[w + 3 + nws:w + 32 + nws]] == list(range(BLA, BLA_END, 2048))
          and [s for s, _ in trims[w + 32 + nws:w + 61 + nws]] == list(range(BLB, BLB_END, 2048))
          and trims[w + 61 + nws][0] == POOL0 + 1,
          str([hex(x) for x in order[:3]]) + f"; at 35..{w + 2}: "
          + str([f"{s:#x}+{c}" for s, c in trims[35:w + 3]][:6]) + " ...")
    check("not one write from the first TRIM on", first_t is not None and not [x for x in log[first_t:] if x[0] == "W"],
          f"{len(writes)} write(s) in all")
    check("the verify's reads inside the regions", reads and all(in_regions(s, n, DEVICE) for s, n in reads),
          f"{len(reads)} read(s)")
    check("every byte outside the regions as it was", all(disk.get(s) == before[s] for s in other),
          f"{len(other)} sectors: the stock store, the factory buffer, the gaps")
    bad = [hex(s) for s in mod if disk.get(s) != bytes(512)]
    check("every written sector of the regions reads erased", not bad, f"{len(mod)} sectors, {bad[:4]}")
    # 2026-12-10 (the User: ERASE THIS FIRMWARE'S DATA, never the samples): the library's every sector as it was, not
    # one command in it; Wishes' records, as the registry names them, all erased
    lib = [s for s in other if library(s, 1, DEVICE)]
    in_lib = [(k, hex(s0), n0) for k, s0, n0 in log if k != "R" and any(a_ < b_ and s0 < b_ and a_ < s0 + n0 for a_, b_ in
                                                                        ((XA, XA_END), (HI, HI_END), (LIB0, ceil(DEVICE))))]
    check("the sample library (DN2L, DN2X, DN2F) byte for byte as it was: not one TRIM or write in it",
          len(lib) >= 30 and all(disk.get(s) == before[s] for s in lib) and not in_lib,
          f"{len(lib)} library sectors compared, {len(in_lib)} command(s) in it {in_lib[:2]}")
    probs = registry_problems()
    tunes = [hex(s) for s in mod if (TUNE <= s < PERF_END) and disk.get(s) != bytes(512)]
    check("Wishes' records as the registry names them all erased (the microtuning and PERFORM records among them, "
          "2026-12-10); the samples, Multitone's root, stamps and slots, the move marks never named",
          not probs and not tunes and disk.get(DM) == before[DM] and disk.get(INS_MARK) == before[INS_MARK],
          f"{probs[:3]}, tunings/PERFORM left {tunes[:3]}")
    check("the commands: CMD35, CMD36, CMD38(1) for each TRIM",
          report["commands"]["cmd35"] == len(trims) == report["commands"]["cmd38"]
          and all(arg == 1 for c, arg in disk.cmds if c == 38))
    kept["after the whole erase"] = disk.copy()
    # a setting changed now: nothing written (the latch until power-off)
    mark2 = len(disk.log)
    machine.write(lay["jmp_dirty"], b"\x01")
    panel.settle(10_000_000)
    check("after it, a setting changed: not written (nothing of ours writes until a restart)",
          not [x for x in disk.log[mark2:] if x[0] != "R"] and i32("smp_er_lock") == 1)
    panel.tap(YES, after=6_000_000)
    check("YES closes the result", i32("smp_fb_open") == 0)
    check("no fault", len(faults(machine)) == f0, f"{len(faults(machine)) - f0}")
    check("no driver hook error", not st.get("errors"), str(st.get("errors"))[:200])
    return kept


def sysex(machine, uc, K, cmd, payload, seq=7):
    raw = [seq >> 8, seq & 0xFF, cmd] + list(payload)
    out, i = [], 0
    while i < len(raw):
        grp = raw[i:i + 7]
        top = 0
        for k, b in enumerate(grp):
            if b & 0x80:
                top |= 0x40 >> k
        out += [top] + [b & 0x7F for b in grp]
        i += 7
    msg = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01] + out + [0xF7])
    buf = SENTINEL + 0x1000
    sent = []

    def at_sender(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        b, n, _ab, port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        sent.append(bytes(uc.mem_read(b, n)))
    from unicorn import UC_HOOK_CODE
    h = uc.hook_add(UC_HOOK_CODE, at_sender, begin=SYSEX_SENDER, end=SYSEX_SENDER)
    machine.write(buf, msg)
    guest_call(machine, SYSEX_ROUTER, buf, len(msg), 2)
    uc.hook_del(h)
    if not sent:
        return None
    body, j = sent[-1][6:-1], 0
    got = []
    while j < len(body):
        top = body[j]
        for k in range(1, 8):
            if j + k >= len(body):
                break
            got.append(body[j + k] | (0x80 if top & (0x40 >> (k - 1)) else 0))
        j += 8
    return got


def foreign_cell():
    """2026-11-25: a cell (csrc/wishes/store.c's layout) holding an envelope with firmware 9's section (spelling 2)"""
    rec = struct.pack(">HH", 3, 5) + struct.pack(">HHB", 0x10, 1, 7) + struct.pack(">HH", 9, 5) + struct.pack(">HHB", 1, 1, 9)
    c = bytearray(512)
    c[:8] = b"DN2W\x01\x01" + len(rec).to_bytes(2, "big")
    c[19] = 2
    c[20:20 + len(rec)] = rec
    a, b = 1, 0
    for x in c[:508]:
        a += x
        b += a
    c[508:] = ((((b << 16) ^ a) & 0xFFFFFFFF) ^ 0x57495348).to_bytes(4, "big")
    return bytes(c)


def covered(trims, dev):
    """v0.41: the TRIMs that went through cover exactly the regions (a range may be sent
    again only after it failed, so each still once)"""
    merged = []
    for s, n in sorted(trims):
        if merged and merged[-1][1] == s:
            merged[-1][1] = s + n
        elif merged and merged[-1][1] > s:
            return False
        else:
            merged.append([s, s + n])
    return merged == joined(regions(dev))


def run_link(a, lay, SMx):
    from unicorn import m68k_const as K
    from emulib.panel import NO, Panel
    out = {}
    STUCK = POOL0 + 1 + 2048 * 50 + 5                  # (2026-11-28: in the pool's frames; the library is not erased)
    # 2026-11-25: devices large enough for a library below its ceiling (0xA00000 sectors: the ceiling 0x800000)
    for name, dev, erased, ignore, fail_at in (("erased 0xFF", 0xA00000, 0xFF, None, None),
                                               ("a sector left as it was", 0xA00000, 0x00, POOL0, None),
                                               ("a TRIM error", 0xA00000, 0x00, None, 40),
                                               ("a flaky card", 0xA00000, 0x00, None, None),
                                               ("a card failing at one sector", 0xA00000, 0x00, None, None),
                                               ("a card that stays busy", 0xA00000, 0x00, None, None),
                                               ("another firmware's cell", 0xA00000, 0x00, None, None)):
        rng = random.Random(7)
        disk = Disk(dev, erased)
        mod, other = fill(disk, rng)
        disk.ignore, disk.fail_at = ignore, fail_at
        if name == "a flaky card":
            disk.rng = random.Random(41)
        elif name == "a card failing at one sector":
            disk.stuck = STUCK
        elif name == "a card that stays busy":
            disk.busy_after = 50
        elif name == "another firmware's cell":
            disk.put(WS + 777, foreign_cell())          # 2026-11-25: a record with firmware 9's section
        machine, st = harness(a, disk)
        panel = Panel(machine, png_dir=a.png_dir or "out/erase")
        i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0] if n in lay else 0     # noqa: E731 (v0.41's counters: 0 on v0.39)
        f0 = len(faults(machine))
        panel.settle(20_000_000)
        mark = len(disk.log)
        r = sysex(machine, machine.uc, K, 28, b"ERASX")
        panel.settle(10_000_000)
        if name == "erased 0xFF":
            check("link 28 with a wrong word: refused, nothing done",
                  r is not None and r[2] == 28 | 0x80 and r[3] == 1 and i32("smp_er_state") == 0
                  and not [x for x in disk.log[mark:] if x[0] != "R"], str(r[:4] if r else r))
        r = sysex(machine, machine.uc, K, 28, b"ERASE")
        ok28 = r is not None and r[3] == 0
        machine.write(lay["smp_fb_open"], struct.pack(">I", 1))      # (the browser up: the screen shows it)
        for _ in range(600):
            if i32("smp_er_state") in (3, 4):
                break
            panel.settle(10_000_000)
        panel.settle(6_000_000)
        shot = panel.screen("erase_link_" + name.replace(" ", "_").replace("0x", ""))
        r29 = sysex(machine, machine.uc, K, 29, b"")
        stt, err, sec = i32("smp_er_state"), i32("smp_er_err"), i32("smp_er_sector") & 0xFFFFFFFF
        trims = [(s, n) for k, s, n in disk.log if k == "T"]
        writes = [x for x in disk.log[mark:] if x[0] == "W"]
        out[name] = {"state": stt, "err": err, "sector": hex(sec), "reply29": r29[:24] if r29 else None, "screen": shot}
        safe = all(in_regions(s, n, dev) for s, n in trims) and not writes \
            and all(disk.get(s) == b for s, b in [(s, disk.get(s)) for s in other])
        if name == "erased 0xFF":
            st29 = r29 is not None and r29[4] == 3 and r29[5] == 0
            check("link 28 \"ERASE\": ERASED, on a card whose erased state reads 0xFF; 29 reports it",
                  ok28 and stt == 3 and st29 and safe and all(disk.get(s) == b"\xff" * 512 for s in mod),
                  f"state {stt}, reply {r29[:6] if r29 else None}")
        elif ignore is not None:
            check("a card that leaves a sector: NOT ERASED at that sector, shown",
                  stt == 4 and err == 4 and sec == ignore and safe, f"state {stt}, err {err}, sector {sec:#x}")
        elif name == "a TRIM error":
            # v0.41: a call that fails once is tried again after a pause, and the erase ends ERASED
            check("a TRIM that fails once: tried again, ERASED, the regions covered exactly",
                  stt == 3 and err == 0 and safe and covered(trims, dev) and len(disk.failed) == 1
                  and i32("smp_er_retries") == 1 and all(disk.get(s) == bytes(512) for s in mod),
                  f"state {stt}, err {err}, sector {sec:#x}, {len(disk.failed)} failed call(s), "
                  f"{i32('smp_er_retries')} retried")
        elif name == "a flaky card":
            out[name].update(failed=len(disk.failed), while_busy=disk.while_busy, prs_reads=disk.prs_reads,
                             retries=i32("smp_er_retries"), waits=i32("smp_er_waits"), trims=len(trims))
            check("a flaky card (TRIMs returning while it programs, one-off errors): ERASED, the "
                  "regions covered exactly, every sector erased",
                  stt == 3 and err == 0 and safe and covered(trims, dev)
                  and all(disk.get(s) == bytes(512) for s in mod),
                  f"state {stt}, err {err}, sector {sec:#x}, {len(trims)} TRIMs, {len(disk.failed)} failed, "
                  f"{i32('smp_er_retries')} retried, {i32('smp_er_waits')} busy waits")
            check("a flaky card: no command sent while its busy line was low; the waits and the one-off "
                  "errors both seen",
                  disk.while_busy == 0 and disk.busy_seen > 0 and i32("smp_er_waits") > 0 and i32("smp_er_retries") > 0,
                  f"{disk.while_busy} sent while busy, busy seen {disk.busy_seen} times, {i32('smp_er_waits')} passes "
                  f"waited, {i32('smp_er_retries')} retries")
        elif name == "a card failing at one sector":
            first = next((k for k in range(len(trims)) if trims[k][0] <= STUCK < trims[k][0] + trims[k][1]), None)
            call0 = STUCK - (STUCK - (POOL0 + 1)) % 2048
            tries1 = sum(1 for k, s0, n0 in disk.failed if k == "T" and s0 == call0)
            check("a card failing at one sector: ERASE FAILED (CARD ERASE FAILED) at that call's sector "
                  "after 5 tries, shown; 29 says asking again carries on",
                  stt == 4 and err == 2 and sec == call0 and tries1 == 5 and first is None and safe
                  and r29 is not None and len(r29) >= 53 + 4 and r29[4 + 52] == 1,
                  f"state {stt}, err {err}, sector {sec:#x} (want {call0:#x}), {tries1} tries, "
                  f"resume {r29[4 + 52] if r29 and len(r29) > 56 else None}")
            n_t = len(trims)
            mark_again = len(disk.log)
            r = sysex(machine, machine.uc, K, 28, b"ERASE")
            for _ in range(200):
                panel.settle(10_000_000)
                if i32("smp_er_state") in (3, 4):
                    break
            again = [(s0, n0) for k, s0, n0 in disk.log[mark_again:] if k == "T"]
            tries2 = sum(1 for k, s0, n0 in disk.failed if k == "T" and s0 == call0)
            check("asked again: it carries on at the failing call (no TRIM from the start again), and "
                  "fails there again",
                  r is not None and r[3] == 0 and i32("smp_er_state") == 4 and i32("smp_er_err") == 2
                  and not again and tries2 == 10 and len([x for x in disk.log if x[0] == "T"]) == n_t,
                  f"state {i32('smp_er_state')}, {len(again)} new TRIM(s), {tries2} tries in all")
            panel.screen("erase_link_failing_again")
            panel.tap(NO, after=6_000_000)
            check("a failure seen and closed: it may be asked again (the state idle, the lock kept)",
                  i32("smp_er_state") == 0 and i32("smp_er_lock") == 1 and i32("smp_fb_open") == 0)
        elif name == "another firmware's cell":
            cells = [(s, n) for s, n in trims if s < WS_END and s + n > WS]
            check("2026-11-25: a cell with another firmware's section: ERASED, the cells kept (not one TRIM in "
                  "them), every other region erased",
                  stt == 3 and not cells and i32("smp_er_kept_cells") == 1 and disk.get(WS + 777) == foreign_cell()
                  and all(in_regions(s, n, dev) for s, n in trims) and not writes,
                  f"state {stt}, err {err}, {len(cells)} TRIMs in the cells, kept {i32('smp_er_kept_cells')}")
        else:
            check("a card that stays busy: CARD STAYED BUSY, no command sent to it while busy",
                  stt == 4 and err == 6 and disk.while_busy == 0 and safe,
                  f"state {stt}, err {err}, sector {sec:#x}, {disk.while_busy} sent while busy, "
                  f"{len(trims)} TRIMs")
        check(f"{name}: no fault", len(faults(machine)) == f0 and not st.get("errors"))
    report["link"] = out


def boot_once(a, lay, disk):
    """a power-on of the mod on DISK: its RAM fresh (the build installed again), its boot run"""
    machine, st = harness(a, disk)
    from emulib.panel import Panel
    panel = Panel(machine, png_dir=a.png_dir or "out/erase")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    f0 = len(faults(machine))
    mark = len(disk.log)
    for _ in range(12):
        panel.settle(5_000_000)
        if i32("smp_booted") == 1:                              # the DSP's RAM check never answers here:
            machine.write(lay["smp_periods"], struct.pack(">I", 1_000_000))     # its four seconds pass
        if i32("smp_booted") == 2:
            break
    panel.settle(20_000_000)
    log = disk.log[mark:]
    res = {"booted": i32("smp_booted"), "dir_ok": i32("smp_dir_ok"), "hi": i32("smp_hi"),
           "lib": i32("smp_lib_state"), "pl_on": i32("smp_pl_on"), "pl_case": i32("smp_pl_boot_case"),
           "jmp_on": machine.read(lay["jmp_on"], 1)[0], "faults": len(faults(machine)) - f0,
           "errors": st.get("errors"),
           "writes": [(s, n, disk.get(s).hex()[:16]) for k, s, n in log if k == "W"],
           "outside": [(k, hex(s), n) for k, s, n in log if not in_regions(s, n, disk.dev) and s >= FLOOR
                       and not ins_move(k, s, n) and not library(s, n, disk.dev)
                       and not identities_read(k, s, n)],
           "low_writes": [(k, hex(s), n) for k, s, n in log if k != "R" and s < FLOOR]}
    return res


def run_boot(a, lay, SMx, kept):
    rows = {}
    never = boot_once(a, lay, Disk())
    rows["a +Drive the mod never wrote"] = never
    for name, d in kept.items():
        d.log, d.cmds, d.on_trim = [], [], None
        rows[name] = boot_once(a, lay, d)
    for name, r in rows.items():
        ok = (r["faults"] == 0 and not r["errors"] and r["booted"] == 2 and r["dir_ok"] == 0
              and not r["outside"] and not r["low_writes"])
        check(f"power-on {name}: boots, the pool empty, writes only in its regions", ok,
              f"booted {r['booted']}, dir_ok {r['dir_ok']}, lib {r['lib']}, lists case {r['pl_case']}, "
              f"jump {r['jmp_on']}, {len(r['writes'])} write(s), faults {r['faults']}, outside {r['outside'][:2]}")
    full = rows.get("after the whole erase")
    if full is not None:
        keys = ("booted", "dir_ok", "hi", "lib", "pl_on", "pl_case", "jmp_on", "writes")
        diff = [k for k in keys if full[k] != never[k]]
        check("after the whole erase it boots exactly as on a +Drive the mod never wrote (fresh install)",
              not diff, f"differs in {diff}")
    report["boot"] = {k: {kk: vv for kk, vv in v.items() if kk != "writes"} | {"writes": len(v["writes"])}
                      for k, v in rows.items()}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--scenario", choices=("ui", "link", "boot", "all"), default="all")
    p.add_argument("--json", default=None)
    p.add_argument("--png-dir", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    sys.path.insert(0, str(HERE.parent / "src"))
    from dnfw.sampler import machines as SMx                    # noqa: PLC0415
    kept = {}
    if a.scenario in ("ui", "boot", "all"):
        kept = run_ui(a, lay, SMx)
        if a.scenario in ("boot", "all"):
            # (the whole erase: the ui run's +Drive at its end is the last kept state's, erased on)
            pass
    if a.scenario in ("link", "all"):
        run_link(a, lay, SMx)
    if a.scenario in ("boot", "all"):
        run_boot(a, lay, SMx, kept)
    report["failures"] = failures
    report["ok"] = not failures
    print(json.dumps({k: v for k, v in report.items() if k not in ("checks",)}, indent=1, default=str)[:4000])
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str) + "\n")
    print(f"erase ({a.scenario}): {'PASS' if not failures else 'FAIL ' + ', '.join(failures)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
