"""A restored snapshot: memory, calls, instruction counts.

Everything here is true of any build. What a build *installs* is its own
business; this is the machine it installs into.

The build flags must match the ones the snapshot was saved with or digikit's
manifest guard refuses -- which is the guard working, and worth leaving alone.
`FLAGS` are `ui1200M`'s.
"""

from __future__ import annotations

import gc
import os
import struct
import sys

DIGIKIT = "/mnt/d/01_Code/Z_Personal/digikit-up"
ROOT = "/mnt/d/01_Code/Z_Personal/dn2_firmware"
SYX = f"{ROOT}/00_Resources/00_Firmware/Digitone_II_OS1.11_dist/Digitone_II_OS1.11.syx"
SNAP = "/root/dn2-snapshots/Digitone_II_OS1.11/ui1200M.snap"

STACK, SCRATCH = 0x46A00000, 0x46A10000
SCRATCH_END = 0x46A40000          # dnfw.waverider.pages.C_LOAD: the C renderer starts here (2026-11-12)
FLAGS = dict(unblock=True, softfloat=True, bitmap=True, dsp=True,
             weakptr=True, slc=True, sdgate=True, esdhc=True)



DDR_BASE, DDR_BYTES = 0x40000000, 0x08000000     # the ColdFire's DDR, 128 MiB; its uncached alias follows it
PAGE = 0x100000                                  # digikit maps memory in 1 MiB pages


def _merge(page: int, cached: bytes, alias: bytes) -> bytes:
    """One DDR page and its alias page, saved apart by a snapshot made before the alias was modelled -> the page as
    one memory holds it: each 32-bit word from the view that wrote it (the other is zero). A word non-zero and
    different in both cannot be told apart: RuntimeError."""
    out = bytearray(cached)
    for i in range(0, PAGE, 4):
        a = alias[i:i + 4]
        if a == cached[i:i + 4] or a == b"\0\0\0\0":
            continue
        if cached[i:i + 4] != b"\0\0\0\0":
            raise RuntimeError(f"the snapshot holds {page + i:#010x} = {cached[i:i + 4].hex()} and its uncached alias "
                               f"{page + DDR_BYTES + i:#010x} = {a.hex()}: two memories, cannot be merged")
        out[i:i + 4] = a
    return bytes(out)


class _DdrAlias:
    """2026-11-26 (mt-main: slotchk, livectl stage 9): with DNFW_DDR_ALIAS=1 (the gate sets it for every emulator
    step), the DDR's uncached alias 0x48000000..0x4fffffff is the same memory as 0x40000000..0x47ffffff, as in the
    boot runs (emulib/quickboot.py) and on the instrument: ACR0 0x4007e020 covers only 0x40000000..0x47ffffff
    (copyback), so 0x48... is the DDR uncached; stock's +Drive bounce buffer 0x4e6f9300 overwrote 0x46708000 on the
    DN2 (2026-11-08, 7f7e7d6c); SAFE MODE's mark written at 0x4f6f8000 and the boot probe's stamps at 0x4f6f8080 were
    read back at 0x476f80xx on the DN2 (2026-11-25, docs/design/multitone/multiboot.md K2, U13). Without it a snapshot run
    faulted on our code's uncached reads (0x4f6f8080 sm_poll's mtp_stamp, 0x4ff00008 mt_prog_guest).

    In place while digikit builds the machine and restores the snapshot (`with`): every mapping of a DDR or alias
    page becomes the one host memory, both views mapped once. The 1.12 snapshots were saved before the alias was
    modelled, so stock's alias writes sit in pages of their own (ui1200M: 0x4e600000, 0x4e700000): writes into the
    alias during the build are held back, then `settle` merges each page word by word (a word written through one view
    only, the other zero, keeps its value; a word non-zero and different in both stops the run: measured on ui1200M,
    ui800M-v014, ui800M-sophie, boot400M: none) and replays any smaller write in its order."""

    def __init__(self):
        import ctypes
        import mmap
        self.mem = mmap.mmap(-1, DDR_BYTES)          # anonymous: zeros, committed only where written
        self.base = ctypes.addressof(ctypes.c_char.from_buffer(self.mem))
        self.held: list[tuple[int, bytes]] = []
        self.done: set[int] = set()

    def __enter__(self):
        import unicorn
        self._map, self._write = unicorn.Uc.mem_map, unicorn.Uc.mem_write
        me = self

        def mem_map(uc, address, size, perms=unicorn.UC_PROT_ALL):
            if getattr(uc, "_arch", None) != unicorn.UC_ARCH_M68K or not DDR_BASE <= address < DDR_BASE + 2 * DDR_BYTES:
                return me._map(uc, address, size, perms)
            if address + size > DDR_BASE + 2 * DDR_BYTES:
                raise ValueError(f"a mapping {address:#x}+{size:#x} runs past the DDR's alias")
            if id(uc) not in me.done:                # the whole DDR, both views, once
                uc.mem_map_ptr(DDR_BASE, DDR_BYTES, unicorn.UC_PROT_ALL, me.base)
                uc.mem_map_ptr(DDR_BASE + DDR_BYTES, DDR_BYTES, unicorn.UC_PROT_ALL, me.base)
                me.done.add(id(uc))
            return None

        def mem_write(uc, address, data, *a, **k):
            if getattr(uc, "_arch", None) == unicorn.UC_ARCH_M68K and \
                    DDR_BASE + DDR_BYTES <= address < DDR_BASE + 2 * DDR_BYTES:
                me.held.append((address, bytes(data)))      # merged by settle(), after the restore
                return None
            return me._write(uc, address, data, *a, **k)

        unicorn.Uc.mem_map, unicorn.Uc.mem_write = mem_map, mem_write
        return self

    def __exit__(self, *exc):
        import unicorn
        unicorn.Uc.mem_map, unicorn.Uc.mem_write = self._map, self._write
        return False

    def settle(self, uc, m) -> None:
        """After the build: the held alias writes into the one memory; digikit's ensure() told both views exist."""
        if id(uc) not in self.done:
            raise RuntimeError("the DDR was never mapped while the machine was built: no alias to settle")
        for address, data in self.held:
            if len(data) == PAGE and not address & (PAGE - 1):
                page = address - DDR_BYTES
                cached = bytes(uc.mem_read(page, PAGE))
                uc.mem_write(page, _merge(page, cached, data))
            else:
                uc.mem_write(address, data)
        self.held.clear()
        known = getattr(m, "mapped", None)
        if known is not None:
            known.update(range(DDR_BASE, DDR_BASE + 2 * DDR_BYTES, PAGE))
        m.ddr_alias = self.mem


def _free_gap(n: int, after: int) -> int:
    """The first 16-aligned gap of N bytes at or above AFTER between the RAM ranges this build claims
    (dnfw.mods.waverider.ram(): its code chunks and every run-time area), below the last of them: room no
    part of the build loads or uses, so a harness's scratch there cannot overlap the code under test."""
    from dnfw.mods import waverider
    claims = sorted((e.start, e.start + e.length) for e in waverider.ram() if e.start + e.length > after)
    at = (after + 15) & ~15
    for lo, hi in claims:
        if lo >= at + n:
            return at
        at = max(at, (hi + 15) & ~15)
    raise MemoryError(f"no free gap of {n:#x} bytes among the build's RAM claims above {after:#x}")

class Machine:
    """A snapshot, restored and ready to be asked things."""

    def __init__(self, snapshot=SNAP, syx=SYX, digikit=DIGIKIT, defer_timers=True, **flags):
        if digikit not in sys.path:
            sys.path.insert(0, digikit)
            sys.path.insert(0, f"{digikit}/tools")
        from emu.longrun import build

        from . import honest
        honest.install()      # nobs2 B0 (emulib/honest.py): a resumed machine gets them non-strict

        # 2026-11-26 (erase ran past a 10 GiB cap in its power-on cases): a machine a harness let go is a reference
        # cycle (its hooks hold it), so only Python's collector frees it, and the collector counts Python objects,
        # not Unicorn's memory: measured on ui1200M, four machines built and dropped in turn held 1.2, 2.4, 3.6,
        # 4.7 GiB without a collection and 1.2 GiB with one (the uncached alias on or off alike). Collect first.
        gc.collect()
        settings = dict(FLAGS)
        # DNFW_EMU_FLAGS='{"weakptr": false}': a snapshot made by digikit's own
        # `emu.checkpoint` on a clone whose weak-pointer site is Digitakt II's
        import json
        settings.update(json.loads(os.environ.get("DNFW_EMU_FLAGS", "{}")))
        settings.update(flags)
        if defer_timers:
            settings["deferred_components"] = ("timers",)
        alias = _DdrAlias() if os.environ.get("DNFW_DDR_ALIAS") == "1" else None
        if alias is None:
            built = build(snapshot, syx=syx, **settings)
        else:
            with alias:
                built = build(snapshot, syx=syx, **settings)
        # build() -> (machine, events, state, pc, input queue, hook registrar).
        # `hook_at` is that registrar; `at` below is this class's own scratch
        # allocator, and the two must not share a name.
        self.m, self.ev, self.st, self.pc, self.inq, self.hook_at = built
        self.uc = self.m.uc
        self._whole_ddr()
        if alias is not None:
            alias.settle(self.uc, self.m)
            self.ddr_alias = alias.mem               # the machine's RAM: lives as long as the emulator
            self.flush()
        self.ret = STACK + 0x800
        self.at = SCRATCH
        self.count = 0
        self.bitrev_count = 0
        self._bitrev_shim()
        if os.environ.get("DNFW_LOWTRAP") == "1":   # v0.46: the wild-read trap (emulib/lowtrap.py)
            from emulib.lowtrap import install
            install(self.uc)
        if os.environ.get("DNFW_CODEGUARD") == "1":   # remoteui-6: the C chunk's code stays (emulib/codeguard.py)
            from emulib import codeguard
            codeguard.install(self.uc)

        if os.environ.get("DNFW_HEAPTRAP") == "1":  # 2026-12-05: the allocator guard (emulib/heaptrap.py)
            from emulib.heaptrap import install as heap_install
            heap_install(self.uc)

    def _whole_ddr(self):
        """2026-11-19 (newproj, the wishes slab's page 0x47300000): a snapshot holds only the 1 MiB pages that had
        been touched when it was saved, and digikit records the first access to any other page as a fault (then maps
        a zero page). On the instrument the whole DDR, 0x40000000..0x47ffffff, is memory: every page the snapshot
        lacks is mapped here first, zeros, as the boot runs map the whole DDR (emulib/quickboot.py). Accesses outside
        the DDR are still faults; wild writes into our RAM are the RAM guard's and the wild-read trap's."""
        ensure = getattr(self.m, "ensure", None)
        if ensure is None:
            raise RuntimeError("digikit's Machine has no ensure(): the DDR cannot be mapped")
        for page in range(0x40000000, 0x48000000, 0x100000):
            ensure(page)

    def _bitrev_shim(self):
        """v0.34 (docs/research/coldfire/timing-model.md): BITREV Dn (0x00C0..0x00C7, ColdFire ISA_C) is not
        decoded by the patched Unicorn: it raises vector 4. Stock's voice allocation uses
        `bitrev; ff1` to find the lowest set bit of its free-voice mask whenever a note
        triggers, so with the audio interrupt running on its own the first [TRIG] press
        faulted at 0x4002aa80 -- on stock firmware too. Caught at the firmware's default
        exception handler (0x40001252): a vector-4 frame whose PC holds a BITREV is
        emulated there and the frame popped, so the handler never runs and nothing else
        pays (947 per-address hooks on every 0x00Cn word halved the emulator's speed)."""
        import struct
        from unicorn import UC_HOOK_CODE
        from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC, UC_M68K_REG_SR
        DEFAULT_HANDLER = 0x40001252

        def h(uc, addr, size, data):
            sp = uc.reg_read(UC_M68K_REG_A7)
            fv, sr, pc = struct.unpack(">HHI", bytes(uc.mem_read(sp, 8)))
            if (fv >> 2) & 0xFF != 4:
                return
            w = struct.unpack(">H", bytes(uc.mem_read(pc, 2)))[0]
            if not 0x00C0 <= w <= 0x00C7:
                return
            reg = UC_M68K_REG_D0 + (w & 7)
            v = uc.reg_read(reg) & 0xFFFFFFFF
            uc.reg_write(reg, int(f"{v:032b}"[::-1], 2))
            uc.reg_write(UC_M68K_REG_A7, sp + 8)
            uc.reg_write(UC_M68K_REG_SR, sr)
            uc.reg_write(UC_M68K_REG_PC, pc + 2)
            self.bitrev_count += 1
        self.uc.hook_add(UC_HOOK_CODE, h, begin=DEFAULT_HANDLER, end=DEFAULT_HANDLER)

    # --- memory -----------------------------------------------------------
    def write(self, va, data):
        """Write, mapping the pages first if they are not there yet."""
        from unicorn import UC_PROT_ALL, UcError

        try:
            self.uc.mem_write(va, data)
        except UcError:
            for page in range(va & ~0xFFFFF, va + len(data) + 0x100000, 0x100000):
                try:
                    self.uc.mem_map(page, 0x100000, UC_PROT_ALL)
                except UcError:
                    pass
            self.uc.mem_write(va, data)

    def read(self, va, n):
        return bytes(self.uc.mem_read(va, n))

    def word(self, va):
        return struct.unpack(">H", self.read(va, 2))[0]

    def long(self, va):
        return struct.unpack(">I", self.read(va, 4))[0]

    def alloc(self, n):
        va = (self.at + 15) & ~15
        if va < SCRATCH_END < va + n:              # 2026-11-13: the fixed scratch is full (our C renderer starts
            va = _free_gap(n, va)                  # at SCRATCH_END): the next fit in the build's own RAM claims
        self.at = va + n
        self.write(va, bytes(n))
        return va

    def flush(self):
        """Drop translated blocks.

        Unicorn caches them, and a write through the API is not the
        self-modifying code it watches for: a routine run *before* a patch was
        installed keeps running its old translation, hook and all. It fails
        silently and plausibly (`docs/guides/tools/emulator.md`).
        """
        try:
            self.uc.ctl_flush_tb()
        except AttributeError:
            self.uc.ctl_remove_cache(0x40000000, 0x40401000)

    # --- installing a build ------------------------------------------------
    def apply(self, runs):
        """Write every changed run of a build, then flush."""
        for va, blob in runs:
            self.write(va, blob)
        self.flush()
        return sum(len(b) for _, b in runs)

    def patch_sites(self, rows):
        """Write each recorded site, refusing one that is not stock here."""
        for what, va, patched, stock in rows:
            if self.read(va, len(stock)) != stock:
                raise SystemExit(f"{what} at 0x{va:08x} is not stock in this snapshot")
            self.write(va, patched)
        self.flush()

    def load_code_chunk(self, chunk):
        """Do the startup loader's job: copy, zero the BSS, call the init.

        A snapshot has already run past the loader, so a harness that wants the
        `CODE` chunk running has to do this itself.
        """
        load, length, bss, init, blob = chunk
        self.write(load, blob)
        self.write(load + length, bytes(bss))
        if init:
            self.call(init)
        return load

    # --- calling ----------------------------------------------------------
    def call(self, fn, *args, limit=20_000_000):
        """Enter `fn` with `args` as a `jsr` would, and stop at the return."""
        from unicorn.m68k_const import UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0

        frame = struct.pack(">I", self.ret) + b"".join(
            struct.pack(">I", a & 0xFFFFFFFF) for a in args)
        self.write(STACK, frame)
        self.uc.reg_write(UC_M68K_REG_A7, STACK)
        self.uc.reg_write(UC_M68K_REG_A6, 0)
        # 2026-11-23: digikit's fast stepper keeps its block hook installed after a panel run, and stops the machine
        # once its budget (`left`) is spent, whatever is running. A call made after a run inherited what that run
        # left: emu_matrix's env2pop called mx_eval with 86 blocks left, and the call stopped inside it, silently
        # (its result read as the function's; the next call then ran 0 instructions). The call gets its own budget
        # (`count=` still bounds it) and the stepper's is put back after.
        stepper = getattr(self.m, "_fast_stepper_obj", None)
        kept = stepper.left if stepper is not None else None
        if stepper is not None:
            stepper.left = limit
        try:
            self.uc.emu_start(fn, self.ret, count=limit)
        finally:
            if stepper is not None:
                stepper.left = kept
        return self.uc.reg_read(UC_M68K_REG_D0)

    def cost(self, fn, *args):
        """-> (result, instructions). The counter is a Python callback per
        instruction, so it is installed for this one call and removed."""
        from unicorn import UC_HOOK_CODE

        self.count = 0
        handle = self.uc.hook_add(UC_HOOK_CODE, self._tick)
        try:
            result = self.call(fn, *args)
        finally:
            self.uc.hook_del(handle)
        return result, self.count

    def _tick(self, uc, address, size, user):
        self.count += 1

    # --- watching -----------------------------------------------------------
    def watch_writes(self, low, high, note):
        """Call `note(pc, address, value, size)` for writes in [low, high]."""
        from unicorn import UC_HOOK_MEM_WRITE
        from unicorn.m68k_const import UC_M68K_REG_PC

        def wrote(uc, access, address, size, value, user):
            note(uc.reg_read(UC_M68K_REG_PC), address, value, size)

        return self.uc.hook_add(UC_HOOK_MEM_WRITE, wrote, begin=low, end=high)
