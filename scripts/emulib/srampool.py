"""The SRAM pool watch (2026-12-02, sram-p0; docs/design/system/sram-pool.md 4.3 and 7.5): who reads and writes the
on-chip SRAM the frame borrows from stock (csrc/include/sram_pool.h), in every ColdFire Unicorn of the process.

With DNFW_SRAMPOOL=FILE (the gate's sitecustomize installs it, as the RAM guard):

O (0x80001000..0x80001a20) and P0 (0x8000f980..0x80010000), persistent, ours alone; every access classed by its pc:
- ours: our code (the DDR, 0x46000000..0x48000000): counted, by range, read / write;
- reset: stock's reset copy and clear of the SRAM (0x4000047c..0x400004b2);
- anything else (a stock pc, or the emulator's DMA models once the run started) is a violation.

F (0x80005f40..0x800068e0), the DSP frame above its header words, the matrix's frame scratch at order 4. Render is
the pcs of DNFW_SRAMPOOL_RENDER ("lo-hi,lo-hi", hex: mx_eval, f2_prep, f2_frame from the build's symbols). Inside the
audio interrupt (its entry 0x40025e36 to its rte 0x40027bc6) every byte render writes is "scratch" until a stock pc
writes it again (the build, order 5). Violations:
- a read of a scratch byte by any pc but render's, or by the DMA models (the scratch seen by someone else);
- a scratch byte still scratch at the interrupt's rte or at the next entry (the frame sent with render's bytes in it);
- a write into F by our code that is neither render's nor one of our hooks inside stock's order-5 build
  (DNFW_SRAMPOOL_BUILD: wish_voice_copy, wish_memcpy_stock, wish_post_copy: they rewrite the frame as stock's build does).
Render's writes outside the interrupt (a harness calling mx_eval by hand) are counted ("F w render outside"), not
judged: on the unit mx_eval runs only from the frame (hooks.S mod_eval).

MK (2026-12-02, round 2 B), the live route tables' mode-keyed homes in the USB area: A 0x8000bb70..0x8000cb40 (mode 6:
stock's packet buffers 12..15, never primed with the ring cut to 12), B 0x8000cb40..0x8000db40 (modes 5 and 2: mode 6's
bulk receive ring). Stock and the DMA models use these bytes in the other modes and clear them at every USB setup, so
their accesses are counted, and judged only against what our code put there:
- our code writes a home only while the mode word (0x4058f2a8) is the home's mode (A: 6; B: 5 or 2);
- a byte our code wrote and nobody wrote since is never read by stock or the DMA models (our tables seen as theirs);
- a home stock or the DMA models wrote into is "dirty" until our code writes its first word again (mk_poll's "copying"
  mark); our code reads nothing of a dirty home but its first word (the token the frame and mk_poll check).

K (0x800066e0..0x800068e0, the top 512 B of F, 2026-12-02 sram-r2a): order 4's own stack (hooks.S mod_eval switches
the SP to K's top for mod_eval_pre, the evaluator, mx_eval, smp_lfo_fix and back). While the SP is inside K, every
access to K is the stack's ("K w stack", "K r stack": anyone's pc, a level-6/7 handler's frame included; "... stack
emulator": the emulator's own reads and writes there, the exception frames its rte reads; mod_eval's guard words are
"K w guard"), a write
marks its bytes scratch as render's do, and the lowest byte written is kept ("K low": the deepest the stack went;
"K depth" = K's top - it). Violations: a stack write into K's guard (its first 16 bytes) by any pc but mod_eval's
own guard writes (the stack overflowed); and, as for render's bytes, a stack byte read outside order 4 by anyone
(the SP not in K) or by the DMA models, or still scratch at the rte or the next entry (the build did not rewrite it).

At exit one JSON line is appended to FILE: {"argv", "counts": {"O r ours": n, ...}, "violations": [...first 40],
"nviol"}. scripts/emu_srampool.py (the gate's `srampool` step) runs the build under it and fails on any violation.
"""

from __future__ import annotations

import atexit
import json
import os
import sys

RANGES = {"O": (0x80001000, 0x80001A20), "P0": (0x8000F980, 0x80010000)}
HOMES = {"A": (0x8000BB70, 0x8000CB40, (6,)), "B": (0x8000CB40, 0x8000DB40, (5, 2))}   # (round 2 B) MK
MODE_WORD = 0x4058F2A8
F = (0x80005F40, 0x800068E0)
KSTK = (0x800066E0, 0x800068E0)                             # order 4's stack (csrc/include/sram_pool.h SP_K, SP_K_TOP)
KGUARD = 16
OURS = (0x46000000, 0x48000000)
RESET = (0x40000464, 0x400004B2)
ISR_ENTRY, ISR_RTE = 0x40025E36, 0x40027BC6
MAXV = 40


def classify(pc: int) -> str:
    if OURS[0] <= pc < OURS[1]:
        return "ours"
    if RESET[0] <= pc < RESET[1]:
        return "reset"
    return "stock"


def where(addr: int) -> str | None:
    for name, (lo, hi) in RANGES.items():
        if lo <= addr < hi:
            return name
    return None


def render_ranges(text: str) -> list[tuple[int, int]]:
    out = []
    for part in filter(None, text.split(",")):
        lo, hi = part.split("-")
        out.append((int(lo, 16), int(hi, 16)))
    return out


def install_process(path: str) -> None:
    import unicorn                                       # noqa: PLC0415
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE  # noqa: PLC0415
    from unicorn import m68k_const as K                  # noqa: PLC0415

    render = render_ranges(os.environ.get("DNFW_SRAMPOOL_RENDER", ""))
    kguard_pcs = render_ranges(os.environ.get("DNFW_SRAMPOOL_KGUARD", ""))   # mod_eval: its guard writes
    build = render_ranges(os.environ.get("DNFW_SRAMPOOL_BUILD", ""))
    counts: dict[str, int] = {}
    viol: list = []
    vkinds: dict[str, int] = {}
    nviol = [0]
    started: set = set()
    st = {"isr": False, "dirty": set()}
    injected: list = []                                         # emulator-pushed frames on K still open (k_stack)
    mk = {"ours": set(), "dirty": {h: False for h in HOMES}}      # (round 2 B) the homes' bytes ours, the homes dirty

    def bump(k: str, n: int = 1) -> None:
        counts[k] = counts.get(k, 0) + n

    def bad(*rec) -> None:
        nviol[0] += 1
        vk = f"{rec[0]} {rec[1]}"
        vkinds[vk] = vkinds.get(vk, 0) + 1
        if len(viol) < MAXV and sum(1 for v in viol if v[:2] == list(rec[:2])) < 8:   # the first 8 of each kind
            viol.append(list(rec))

    def is_render(pc: int) -> bool:
        return any(lo <= pc < hi for lo, hi in render)

    def note(kind: str, rw: str, pc: int | None, addr: int, size: int, value: int | None) -> None:
        r = where(addr)
        if r is None:
            return
        if kind in ("ours", "reset"):
            bump(f"{r} {rw} {kind}")
            return
        bad(kind, rw, None if pc is None else f"{pc:#010x}", f"{addr:#010x}", size,
            None if value is None else f"{value & 0xFFFFFFFF:#x}")

    def k_stack(rw: str, pc: int, sp: int, addr: int, size: int) -> bool:
        """an access to K while the SP is in K: the stack's -> True (handled)"""
        if not (KSTK[0] <= sp <= KSTK[1] and KSTK[0] <= addr < KSTK[1]):
            return False
        if rw == "w" and any(lo <= pc < hi for lo, hi in kguard_pcs):
            bump("K w guard")                            # mod_eval's own guard words: not the stack's depth
            if st["isr"]:
                st["dirty"].update(range(addr, addr + size))
            return True
        bump(f"K {rw} stack" + ("" if pc else " emulator"))
        # (2026-12-15) an exception frame the emulator pushes on K (pc 0: digikit's raise_vector, which takes no
        # account of the interrupt mask: it delivered the panel's level-3 vector 154 under order 4's mask 7) opens a
        # handler on top of order 4; the handler is over once the SP is back above its frame (its rte). Its bytes
        # are counted apart ("K irq depth"): K_ROOM is the room kept for the handlers that can come on top, so
        # "K depth" is order 4's own stack alone, as emu_srampool.py's rule reads it
        injected[:] = [f for f in injected if sp <= f]
        if rw == "w" and not pc and addr not in injected:
            injected.append(addr)
        if rw == "w" and injected:
            if addr < counts.get("K irq low", KSTK[1]):
                counts["K irq low"] = addr
                counts["K irq depth"] = KSTK[1] - addr
        elif rw == "w":
            if addr < counts.get("K low", KSTK[1]):
                counts["K low"] = addr
                counts["K depth"] = KSTK[1] - addr
            if addr < KSTK[0] + KGUARD:
                bad(classify(pc), "K guard written by the stack", f"{pc:#010x}", f"{addr:#010x}", size, None)
            if st["isr"]:
                st["dirty"].update(range(addr, addr + size))
        return True

    def f_access(rw: str, pc: int | None, addr: int, size: int, sp: int = 0) -> None:
        a, b = max(addr, F[0]), min(addr + size, F[1])
        if a >= b:
            return
        if pc is not None and k_stack(rw, pc, sp, a, b - a):
            return
        dirty = st["dirty"]
        if pc is None:                                   # the DMA models
            if rw == "r" and any(x in dirty for x in range(a, b)):
                bad("dma", "F r scratch", None, f"{a:#010x}", b - a, None)
            return
        if is_render(pc):
            bump(f"F {rw} render" + ("" if st["isr"] else " outside"))
            if rw == "w" and st["isr"]:
                dirty.update(range(a, b))
            return
        kind = classify(pc)
        if kind == "ours" and any(lo <= pc < hi for lo, hi in build):
            kind = "build"                               # our hooks inside stock's order-5 build (wish_voice_copy)
        if rw == "w":
            bump(f"F w {kind}")
            if kind == "ours":
                bad("ours", "F w not render", f"{pc:#010x}", f"{a:#010x}", b - a, None)
            dirty.difference_update(range(a, b))
            return
        hit = [x for x in range(a, b) if x in dirty]
        if hit:
            bad(kind, "F r scratch", f"{pc:#010x}", f"{hit[0]:#010x}", b - a, None)

    def edge(where_: str) -> None:
        dirty = st["dirty"]
        if dirty:
            bad("frame", f"F scratch left at the {where_}", None, f"{min(dirty):#010x}", len(dirty), f"{max(dirty):#x}")
            dirty.clear()

    orig_start, orig_write, orig_read = unicorn.Uc.emu_start, unicorn.Uc.mem_write, unicorn.Uc.mem_read

    def home_of(addr: int) -> str | None:
        for h, (lo, hi, _modes) in HOMES.items():
            if lo <= addr < hi:
                return h
        return None

    def mk_access(uc, rw: str, pc: int | None, addr: int, size: int) -> None:
        """(round 2 B) an access to a mode-keyed home"""
        h = home_of(addr)
        if h is None:
            return
        lo, hi, modes = HOMES[h]
        kind = "dma" if pc is None else classify(pc)
        span = range(max(addr, lo), min(addr + size, hi))
        bump(f"MK {h} {rw} {kind}")
        owned = mk["ours"]
        if kind == "ours":
            if rw == "w":
                mode = int.from_bytes(bytes(orig_read(uc, MODE_WORD, 4)), "big")
                if mode not in modes:
                    bad("ours", f"MK {h} w in mode {mode}", f"{pc:#010x}", f"{addr:#010x}", size, None)
                owned.update(span)
                if addr == lo:
                    mk["dirty"][h] = False
            elif mk["dirty"][h] and addr + size > lo + 4:
                bad("ours", f"MK {h} r dirty home", f"{pc:#010x}", f"{addr:#010x}", size, None)
            return
        if rw == "w":
            if owned.intersection(span):
                mk["dirty"][h] = True
                owned.difference_update(span)
            return
        hit = [x for x in span if x in owned]
        if hit:
            bad(kind, f"MK {h} r ours", None if pc is None else f"{pc:#010x}", f"{hit[0]:#010x}", size, None)

    def emu_start(self, *a, **k):
        if getattr(self, "_arch", None) == unicorn.UC_ARCH_M68K and id(self) not in started:
            started.add(id(self))

            def wrote(uc, access, address, size, value, user):
                pc = uc.reg_read(K.UC_M68K_REG_PC)
                note(classify(pc), "w", pc, address, size, value)

            def read(uc, access, address, size, value, user):
                pc = uc.reg_read(K.UC_M68K_REG_PC)
                note(classify(pc), "r", pc, address, size, None)

            def fw(uc, access, address, size, value, user):
                f_access("w", uc.reg_read(K.UC_M68K_REG_PC), address, size, uc.reg_read(K.UC_M68K_REG_A7))

            def fr(uc, access, address, size, value, user):
                f_access("r", uc.reg_read(K.UC_M68K_REG_PC), address, size, uc.reg_read(K.UC_M68K_REG_A7))

            def mkw(uc, access, address, size, value, user):
                mk_access(uc, "w", uc.reg_read(K.UC_M68K_REG_PC), address, size)

            def mkr(uc, access, address, size, value, user):
                mk_access(uc, "r", uc.reg_read(K.UC_M68K_REG_PC), address, size)

            def entry(uc, address, size, user):
                bump("isr entries")
                edge("send (the next entry)")
                st["isr"] = True

            def rte(uc, address, size, user):
                edge("interrupt's rte")
                st["isr"] = False
            for lo, hi in RANGES.values():
                self.hook_add(UC_HOOK_MEM_WRITE, wrote, begin=lo, end=hi - 1)
                self.hook_add(UC_HOOK_MEM_READ, read, begin=lo, end=hi - 1)
            self.hook_add(UC_HOOK_MEM_WRITE, fw, begin=F[0], end=F[1] - 1)
            self.hook_add(UC_HOOK_MEM_READ, fr, begin=F[0], end=F[1] - 1)
            mk_lo, mk_hi = min(v[0] for v in HOMES.values()), max(v[1] for v in HOMES.values())
            self.hook_add(UC_HOOK_MEM_WRITE, mkw, begin=mk_lo, end=mk_hi - 1)
            self.hook_add(UC_HOOK_MEM_READ, mkr, begin=mk_lo, end=mk_hi - 1)
            self.hook_add(UC_HOOK_CODE, entry, begin=ISR_ENTRY, end=ISR_ENTRY)
            self.hook_add(UC_HOOK_CODE, rte, begin=ISR_RTE, end=ISR_RTE)
        return orig_start(self, *a, **k)

    def dma(self, address: int, n: int, rw: str) -> None:
        if id(self) not in started:
            return
        f = sys._getframe(2)                             # noqa: SLF001
        if not f.f_globals.get("__name__", "").startswith("emu."):
            return                                       # the harness's own pokes and peeks: not the unit's
        sp = self.reg_read(K.UC_M68K_REG_A7)
        if KSTK[0] <= address < KSTK[1] and k_stack(rw, 0, sp, address, n):
            return                                       # the emulator's own exception frames (its rte) on K's stack
        for lo, hi in RANGES.values():
            a, b = max(address, lo), min(address + n, hi)
            if a < b:
                note("dma", rw, None, a, b - a, None)
        f_access(rw, None, address, n)
        for h, (lo, hi, _m) in HOMES.items():
            a, b = max(address, lo), min(address + n, hi)
            if a < b:
                mk_access(self, rw, None, a, b - a)

    def mem_write(self, address, data, *a, **k):
        dma(self, address, len(data), "w")
        return orig_write(self, address, data, *a, **k)

    def mem_read(self, address, size, *a, **k):
        dma(self, address, size, "r")
        return orig_read(self, address, size, *a, **k)

    unicorn.Uc.emu_start = emu_start
    unicorn.Uc.mem_write = mem_write
    unicorn.Uc.mem_read = mem_read

    def at_exit():
        with open(path, "a") as f:
            f.write(json.dumps({"argv": sys.argv[:4], "pid": os.getpid(), "counts": counts, "nviol": nviol[0],
                                "vkinds": vkinds, "violations": viol, "render": [[hex(a), hex(b)] for a, b in render]}) + "\n")
    atexit.register(at_exit)
