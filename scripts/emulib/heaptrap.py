"""The allocator guard, in every emulator step (2026-12-05; QA-REPLY-usbmulti-boot-crash).

USB MULTI/MIDI's menu item read operator new's result from a0 instead of d0: a0 held the heap's own
control structure (0x4029F0E0 on 1.12; upstream's 1.11 0x4029EBA0), so the item was built on it and it was freed four times, at every
power-on. The gate's power-on step caught it only because the wreck happened to fault. With
DNFW_HEAPTRAP=1 (the gate sets it for every emulator step) this records every block malloc returns
(d0 at its one rts, 0x4012049A) and checks every free (0x401204CE, its argument at 4(sp)):
- a free inside the allocator's own state (0x4029F0E0..0x4029F100),
- a free of a block already freed and not returned again since (a double free),
- a free of an address that is not word-aligned,
each recorded with its PC's callers; when the process ends, any of them prints `HEAPTRAP FAIL ...`
and the process exits 98, failing the step. Blocks allocated before the step's snapshot are not
known, so a free of one of those is not a failure unless it breaks one of the rules above."""

from __future__ import annotations

import atexit
import json
import os
import struct
import sys

# OS 1.12 (the v0.93 merge, 2026-12-10: upstream's file names 1.11's 0x401201BA, 0x401201EE, 0x4029EBA0..C0 and
# translates them with its dnfw.osport, which this tree does not have). Mapped by scripts/port_os112.py (+0x2e0 code,
# +0x540 data) and read in 1.12's image: 0x4012049A is malloc's rts, 0x401204CE free's entry (lea -12(sp),sp; its
# first test compares the block with the word at 0x4029F0E0, the allocator's state)
MALLOC_RTS = 0x4012049A
FREE = 0x401204CE
STATE_LO, STATE_HI = 0x4029F0E0, 0x4029F100
EXIT = 98


def install(uc) -> None:
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    live: set[int] = set()
    freed: set[int] = set()
    bad = {"n": 0, "first": [], "mallocs": 0, "frees": 0}
    lo, hi = STATE_LO, STATE_HI

    def callers(sp: int) -> list[str]:
        try:
            words = struct.unpack(">32I", bytes(uc.mem_read(sp, 128)))
        except Exception:                       # noqa: BLE001
            return []
        return [f"{v:#010x}" for v in words if 0x40000400 <= v < 0x40220000 or 0x46700000 <= v < 0x46B00000][:6]

    def on_malloc(uc, address, size, user):
        p = uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFFFFFF
        bad["mallocs"] += 1
        if p:
            live.add(p)
            freed.discard(p)

    def on_free(uc, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        p = struct.unpack(">I", bytes(uc.mem_read(sp + 4, 4)))[0]
        bad["frees"] += 1
        if p == 0:
            return
        why = None
        if lo <= p < hi:
            why = "inside the allocator's own state"
        elif p in freed:
            why = "already freed"
        elif p & 3:
            why = "not word-aligned"
        if why:
            bad["n"] += 1
            if len(bad["first"]) < 8:
                bad["first"].append({"free": f"{p:#010x}", "why": why, "callers": callers(sp)})
            return
        freed.add(p)
        live.discard(p)

    uc.hook_add(UC_HOOK_CODE, on_malloc, begin=MALLOC_RTS, end=MALLOC_RTS)
    uc.hook_add(UC_HOOK_CODE, on_free, begin=FREE, end=FREE)

    def at_exit():
        if bad["n"]:
            sys.stdout.flush()
            print(f"HEAPTRAP FAIL: {bad['n']} bad free(s) of {bad['frees']} ({bad['mallocs']} mallocs seen): "
                  f"{json.dumps(bad['first'])}", flush=True)
            sys.stderr.flush()
            os._exit(EXIT)

    atexit.register(at_exit)
