#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""(2.2) THRU's ColdFire module in the audio interrupt: its instructions a frame, the worst frame (docs/design/system/
cf-pool.md section 2: a module hook that runs in the audio interrupt is the exception; its lamp's gate measures its frame
cost the way a DSP genie's is measured).

The module (dnfw.thru.lamp cf_module, as the lamp carries it) is placed by cflamp.load in the pool and run alone on the
ColdFire CPU of the emulator (Unicorn, the CFV4E model), called as rectrig.c ms_frame_end calls its hook:
th_frame(frame, 0, 0, 0). The base routine it calls, lamps.c smp_wide_word, runs too: the same C, linked at the base's
address of it (waverider_code.json c_text_symbols), with its table of wide machines. Stock 1.12's words it reads (the kit
pointer, each voice's track) are set as the cases want. Unicorn counts instructions, not cycles (emu_cpu_ab.py's measure).

Cases (each 64 frames, every frame's count; the worst is the case's):
  none     16 stock tracks, no THRU: what a loaded lamp costs when no track plays THRU
  one      track 1 THRU of T1, MIX 64 (the fade), LAYR ON, notes on both tracks
  worst    tracks 9..16 THRU of T1..T8, MIX moving, LAYR ON, a note-on or note-off on every voice every frame
Prints `PASS thru-cf` when every case ran to its return and a THRU case did its work (a source's LEVEL changed, a note
bit added); --json writes the numbers.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

# the DDR the pool and the base's code live in, mapped whole (zeros but the module and smp_wide_word): the gate's RAM guard
# (scripts/emulib/ramguard.py, in every emulator step) reads the base's words there; the case's own memory lies outside it
DDR_LO, DDR_BYTES = 0x46000000, 0x01000000
FRAME_AT = 0x10000000                          # the case's frame (2688 B), the stack below it
STACK_TOP = 0x10010000
RET_AT = 0x10020000                            # th_frame returns here: the run stops
KIT_AT = 0x10040000                            # the kit's sounds (type bytes at + 52 + 0xDE + 1163 t)
STOCK_LO, STOCK_HI = 0x80000000, 0x80010000    # stock's RAM words (KIT_POINTER, VOICE_TRACK)
FRAMES = 64
WAVETONE = 5                                   # a stock machine's type byte (not a wide one)


def wide_base(work: pathlib.Path):
    """lamps.c smp_wide_word, the same C, linked just after the base's address of it (cbuild links on a longword) ->
    (image, its load address, the base's address, its symbols, its bss); the base's address gets a jump to it"""
    from dnfw.engines.machines import WIDE_FIRST, WIDE_N
    from dnfw.patch import cbuild
    from dnfw.waverider import cflamp as CF
    at = json.loads(CF.SPEC.read_text())["c_text_symbols"]["smp_wide_word"]
    work.mkdir(parents=True, exist_ok=True)
    src = work / "wide.c"
    src.write_text("typedef unsigned int u32;\n"
                   f"u32 smp_wide[{WIDE_N}];\nu32 smp_wide_n;\n"
                   "u32 smp_wide_word(u32 type)\n{\n"
                   f"    return type - {WIDE_FIRST}u < smp_wide_n ? smp_wide[type - {WIDE_FIRST}u] : 0u;\n}}\n")
    load = (at + 0x100) & ~0xFF
    linked = cbuild.build([src], base=load, entries=["smp_wide_word"])
    return linked.image, load, at, linked.symbols, linked.bss


class Cpu:
    def __init__(self, work: pathlib.Path):
        from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_MODE_BIG_ENDIAN, UC_PROT_ALL, Uc
        from unicorn import m68k_const as K
        from dnfw.thru import lamp as TL
        from dnfw.waverider import cflamp as CF
        self.K = K
        uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        uc.ctl_set_cpu_model(K.UC_CPU_M68K_CFV4E)
        self.uc = uc
        mod, _link = TL.cf_module(work / "mod")
        whys, table, mem = CF.load([CF.pack(mod)], CF.base_key(), CF.HOOK_N, (CF.POOL, CF.POOL + CF.POOL_BYTES))
        assert whys == [0] and CF.HOOK_FRAME in table, (whys, table)
        self.entry = table[CF.HOOK_FRAME]
        img, load, at, syms, bss = wide_base(work / "wide")
        assert DDR_LO <= CF.POOL and CF.POOL + CF.POOL_BYTES <= DDR_LO + DDR_BYTES and DDR_LO <= at < load + len(img) + bss
        assert load + len(img) + bss <= DDR_LO + DDR_BYTES
        for base, size in ((DDR_LO, DDR_BYTES), (FRAME_AT, 0x50000), (STOCK_LO, STOCK_HI - STOCK_LO)):
            uc.mem_map(base, size, UC_PROT_ALL)
        for a, b in mem.items():
            uc.mem_write(a, b)
        uc.mem_write(load, img + bytes(bss))
        uc.mem_write(at, struct.pack(">HI", 0x4EF9, syms["smp_wide_word"]))    # jmp: not counted (the base's own entry)
        self.wide_tab, self.wide_n = syms["smp_wide"], syms["smp_wide_n"]
        self.mod_lo, self.mod_hi = min(mem), max(a + len(b) for a, b in mem.items())
        self.n = 0
        self.wide_calls = 0

        def count(_uc, addr, _size, _u) -> None:
            if addr == at:
                self.wide_calls += 1
            else:
                self.n += 1
        uc.hook_add(UC_HOOK_CODE, count)

    def w32(self, a: int, v: int) -> None:
        self.uc.mem_write(a, struct.pack(">I", v & 0xFFFFFFFF))

    def r16(self, a: int) -> int:
        return struct.unpack(">H", self.uc.mem_read(a, 2))[0]

    def w16(self, a: int, v: int) -> None:
        self.uc.mem_write(a, struct.pack(">H", v & 0xFFFF))

    def call(self) -> int:
        """th_frame(FRAME_AT, 0, 0, 0) to its rts -> instructions"""
        K, uc = self.K, self.uc
        sp = STACK_TOP - 20
        uc.mem_write(sp, struct.pack(">IIIII", RET_AT, FRAME_AT, 0, 0, 0))
        uc.reg_write(K.UC_M68K_REG_A7, sp)
        self.n = 0
        uc.emu_start(self.entry, RET_AT, count=2_000_000)
        assert uc.reg_read(K.UC_M68K_REG_PC) == RET_AT, "th_frame did not return"
        return self.n


def setup(cpu: Cpu, thru: dict[int, int]) -> None:
    """THRU = {THRU track: its source track}: the kit's types, smp_wide's one entry (THRU's word), each voice on its track"""
    from dnfw.engines.machines import WIDE_FIRST
    from dnfw.thru import lamp as TL
    from dnfw.thru import words as W
    cpu.w32(TL.KIT_POINTER, KIT_AT)
    cpu.w32(cpu.wide_tab, TL.word())
    cpu.w32(cpu.wide_n, 1)
    for t in range(16):
        cpu.uc.mem_write(KIT_AT + 52 + 0xDE + 1163 * t, bytes([WIDE_FIRST if t in thru else WAVETONE]))
        cpu.w32(TL.VOICE_TRACK + 4 * t, t)                  # voice v plays track v
    cpu.uc.mem_write(FRAME_AT, bytes(2688))
    for v in range(16):
        cpu.w16(FRAME_AT + 116 + 2 * v, 100 << 8)           # LEVEL
        for s in (86, 87, 88):
            cpu.w16(FRAME_AT + 168 + 2 * s + 146 * v, 64 << 8)
    for t, s in thru.items():
        for name, k in (("SRC", W.middle(W.SRC_NAMES.index(f"T{s + 1}"), len(W.SRC_NAMES))), ("MIX", 64),
                        ("LAYR", W.middle(1, 2))):
            cpu.w16(FRAME_AT + 168 + 2 * W.KNOBS[name][0] + 146 * t, k << 8)


def run_case(cpu: Cpu, name: str) -> dict:
    thru = {"none": {}, "one": {1: 0}, "worst": {8 + k: k for k in range(8)}}[name]
    setup(cpu, thru)
    counts, worked = [], False
    for f in range(FRAMES):
        on = 0xFFFF if f % 2 == 0 else 0
        off = 0 if f % 2 == 0 else 0xFFFF
        if name == "one":
            on, off = (1 if f % 4 == 0 else 0), (1 if f % 4 == 2 else 0)
        cpu.w16(FRAME_AT + 34, on)
        cpu.w16(FRAME_AT + 36, off)
        for v in range(16):
            cpu.w16(FRAME_AT + 116 + 2 * v, 100 << 8)
        for t in thru:                                      # MIX moving
            from dnfw.thru import words as W
            cpu.w16(FRAME_AT + 168 + 2 * W.KNOBS["MIX"][0] + 146 * t, ((32 + 3 * f) % 128) << 8)
        cpu.wide_calls = 0
        counts.append(cpu.call())
        lv = [cpu.r16(FRAME_AT + 116 + 2 * v) >> 8 for v in range(16)]
        bits = cpu.r16(FRAME_AT + 34), cpu.r16(FRAME_AT + 36)
        worked |= any(lv[s] != 100 for s in thru.values()) or bits != (on, off)
    return {"case": name, "frames": FRAMES, "worst_instr": max(counts), "mean_instr": round(sum(counts) / len(counts), 1),
            "first": counts[:4], "wide_calls_last": cpu.wide_calls, "did_work": worked,
            "ok": (worked if thru else not worked)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="thru-cf-") as tmp:
        cpu = Cpu(pathlib.Path(tmp))
        rows = [run_case(cpu, c) for c in ("none", "one", "worst")]
    for r in rows:
        print(("PASS " if r["ok"] else "FAIL ") + json.dumps(r), flush=True)
    ok = all(r["ok"] for r in rows)
    if a.json:
        a.json.write_text(json.dumps({"ok": ok, "cases": rows}, indent=1) + "\n", encoding="utf-8")
    print("PASS thru-cf" if ok else "FAIL thru-cf", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
