"""emu_dma_watch.py: which eDMA channels a build touches while it runs (read-only; the cpu-dma survey, 2026-11-28,
docs/design/system/cpu-dma.md).

    emu_dma_watch.py --build X.syx --stock 1.12.syx --snapshot S [--periods 600] [--state stopped|playing|notes]
                     --out OUT.json

The coupled emulator (emu_coupled.Coupled, ColdFire alone, dsp=False) runs the snapshot with the build written over
it, as emu_cpu_ab.py does. Every CPU write into the eDMA's registers (0xFC044000..0xFC0440FF: CR, ERQ, SERQ, CERQ,
CINT, SSRT, ... and DCHPRI 0xFC044100..0xFC04413F) and its descriptors (TCD n at 0xFC045000 + 32 n) is recorded: by
channel, the TCD fields written and the channel numbers given to SERQ / CERQ / SEEI / CEEI / CINT / CERR / SSRT /
CDNE, each with the writing PC. Reads of a TCD are recorded too (a channel whose counters are polled is in use).
A channel is "free" here only if nothing touched it; the static read of stock 1.12 (the design note) is the other half.
"""
from __future__ import annotations

import argparse
import collections
import importlib
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
EC = importlib.import_module("emu_coupled")

EDMA, EDMA_END = 0xFC044000, 0xFC044140      # control registers + DCHPRI0..63
TCD, TCD_END = 0xFC045000, 0xFC045800        # 64 descriptors x 32 bytes
BYTE_REGS = {0x18: "SERQ", 0x19: "CERQ", 0x1A: "SEEI", 0x1B: "CEEI", 0x1C: "CINT", 0x1D: "CERR", 0x1E: "SSRT",
             0x1F: "CDNE"}
FIELDS = {0x00: "SADDR", 0x04: "ATTR", 0x06: "SOFF", 0x08: "NBYTES", 0x0C: "SLAST", 0x10: "DADDR", 0x14: "CITER",
          0x16: "DOFF", 0x18: "DLAST_SGA", 0x1C: "BITER", 0x1E: "CSR"}
K_PLAY = 20


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--stock", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--periods", type=int, default=600)
    ap.add_argument("--state", choices=("stopped", "playing"), default="stopped")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    from unicorn.m68k_const import UC_M68K_REG_PC

    t0 = time.perf_counter()
    c = EC.Coupled(a.build, a.snapshot, a.stock, verbose=False, dsp=False)
    tcd_w: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    tcd_r: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    ctl: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    def pc(uc) -> str:
        return f"0x{uc.reg_read(UC_M68K_REG_PC):08x}"

    def on_write(uc, _t, addr, size, val, _d):
        if TCD <= addr < TCD_END:
            ch, off = (addr - TCD) >> 5, (addr - TCD) & 31
            tcd_w[ch][f"{FIELDS.get(off, hex(off))}@{pc(uc)}"] += 1
        else:
            off = addr - EDMA
            name = BYTE_REGS.get(off) if size == 1 else None
            if name:
                ctl[name][f"{val & 0x7F}@{pc(uc)}"] += 1     # bit 6: all channels
            else:
                ctl[f"reg+0x{off:03x}"][f"0x{val & 0xFFFFFFFF:x}@{pc(uc)}"] += 1

    def on_read(uc, _t, addr, _size, _val, _d):
        ch, off = (addr - TCD) >> 5, (addr - TCD) & 31
        tcd_r[ch][f"{FIELDS.get(off, hex(off))}@{pc(uc)}"] += 1

    c.uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=EDMA, end=EDMA_END - 1)
    c.uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=TCD, end=TCD_END - 1)
    c.uc.hook_add(UC_HOOK_MEM_READ, on_read, begin=TCD, end=TCD_END - 1)
    if a.state == "playing":
        p = c.panel.panelin                                  # PLAY tapped, as emu_cpu_ab.py's set_state
        for on in (True, False):
            c.machine.pc = (p.press if on else p.release)(c.machine.m, c.panel.profile, *divmod(K_PLAY - 1, 8))
            c.periods(3)
    c.periods(a.periods)
    touched = sorted(set(tcd_w) | set(tcd_r) | {int(k.split("@")[0]) & 0x3F for n, cn in ctl.items()
                                                 if n in BYTE_REGS.values() for k in cn})
    res = {"build": a.build, "state": a.state, "periods": a.periods, "touched_channels": touched,
           "free_here": [ch for ch in range(64) if ch not in touched],
           "tcd_writes": {ch: dict(v) for ch, v in sorted(tcd_w.items())},
           "tcd_reads": {ch: dict(v) for ch, v in sorted(tcd_r.items())},
           "control": {k: dict(v) for k, v in sorted(ctl.items())},
           "faults": len(c.faults()), "wall_s": round(time.perf_counter() - t0, 1)}
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("state", "periods", "touched_channels", "faults", "wall_s")}))
    print(json.dumps(res["control"], indent=1)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
