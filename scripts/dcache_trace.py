"""dcache_trace.py: the audio interrupt's code and DATA accesses traced in the coupled emulator (emu_cpu_ab's run), then a
model of the ColdFire's 8 KB 4-way 16-byte data cache (LRU, write-allocate) and the same for code. Per function:
instructions, code fills, data reads/writes by kind (SRAM, cached DDR, uncached), data-cache fills. Also the UI slice's
functions. Writes OUT (the report) and OUT.ddr (the ISR's DDR data accesses: a JSON line of function names, then
addr u32, fn u16, frame u16 records) for scripts/dcache_search.py.

    dcache_trace.py --build X.syx --stock 1.12.syx --snapshot ui1200M.snap --state notes|stopped|playing \
        --ours-json src/dnfw/mods/waverider_code.json --frames 60 --out OUT.json

(2026-12-22 cfcpu2's dprof.py, kept 2026-12-23: it chose cpage.HOT's rodata_at / data_at; docs/guides/cpu-speed.md)
"""
from __future__ import annotations

import argparse
import array
import collections
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent


def kind(a: int) -> str:
    if 0x80000000 <= a < 0x80010000:
        return "sram"
    if 0x40000000 <= a < 0x4E000000:
        return "ddr"
    if 0x4E000000 <= a < 0x50000000:
        return "unc"
    return "io"


class Cache:
    def __init__(self, kb=8, ways=4, line=16):
        self.sets = kb * 1024 // (ways * line)
        self.ways, self.sh = ways, line.bit_length() - 1
        self.s = [[] for _ in range(self.sets)]

    def touch(self, a: int) -> bool:
        ln = a >> self.sh
        st = self.s[ln % self.sets]
        if ln in st:
            st.remove(ln)
            st.append(ln)
            return False
        st.append(ln)
        if len(st) > self.ways:
            st.pop(0)
        return True


def _ranges(pcs: list[int]) -> list[list[int]]:
    """sorted PCs -> [lo, hi] runs (a gap of 64 B or more starts a new one)"""
    out = []
    for pc in pcs:
        if out and pc - out[-1][1] < 64:
            out[-1][1] = pc
        else:
            out.append([pc, pc])
    return out


def main() -> int:  # (one run: trace, then replay; its parts share the trace arrays)
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--stock", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--state", default="notes")
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--warmup", type=int, default=120)
    ap.add_argument("--ours-json", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(HERE))
    import emu_cpu_ab as AB
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    c = AB.EC.Coupled(a.build, a.snapshot, a.stock, verbose=False, dsp=False)
    c.periods(a.warmup)
    AB.set_state(c, a.state)
    sym = AB.symbols(a.ours_json, None)
    names: dict[int, str] = {}
    fidx: dict[str, int] = {}
    flist: list[str] = []

    def fi(pc: int) -> int:
        r = names.get(pc)
        if r is None:
            n = sym.lookup(pc)[0]
            r = fidx.get(n)
            if r is None:
                r = fidx[n] = len(flist)
                flist.append(n)
            names[pc] = r
        return r
    st = {"ph": None, "pc": 0}
    code = array.array("I")          # (fn << 0) per instruction: pc
    data = array.array("I")          # address
    dfn = array.array("H")
    dwr = array.array("B")
    ui = collections.Counter()
    seq = collections.Counter()      # (2026-12-27, cfcold) the sequencer tick's PCs: which of our routines it runs

    def on_code(uc, pc, size, _):
        ph = st["ph"]
        if ph == "isr":
            code.append(pc)
            st["pc"] = pc
        elif ph == "ui":
            ui[pc] += 1
        elif ph == "seq":
            seq[pc] += 1

    def on_r(uc, acc, addr, size, v, _):
        if st["ph"] == "isr":
            data.append(addr)
            dfn.append(fi(st["pc"]))
            dwr.append(0)

    def on_w(uc, acc, addr, size, v, _):
        if st["ph"] == "isr":
            data.append(addr)
            dfn.append(fi(st["pc"]))
            dwr.append(1)
    hs = [c.uc.hook_add(UC_HOOK_CODE, on_code), c.uc.hook_add(UC_HOOK_MEM_READ, on_r),
          c.uc.hook_add(UC_HOOK_MEM_WRITE, on_w)]
    fl = getattr(c.uc, "ctl_flush_tb", None)
    if fl:
        fl()
    marks = []
    for _ in range(a.frames):
        st["ph"] = "ui"
        c.ui_units += c.panel.settle(AB.EC.UI_SLICE)
        st["ph"] = "seq"
        c._seq_tick()
        st["ph"] = "isr"
        _, pc = c.call(AB.EC.ISR, until=AB.EC.ISR_RTE)
        st["ph"] = None
        c.blocks += 1
        marks.append((len(code), len(data)))
    for h in hs:
        c.uc.hook_del(h)
    # replay through the caches, ISR only (the UI's own traffic not modelled: a pessimist would add it)
    ic, dc = Cache(), Cache()
    warm = 10
    res = collections.defaultdict(lambda: collections.Counter())
    missat = collections.defaultdict(collections.Counter)
    ci = di = 0
    last_ln = -1
    for f, (ce, de) in enumerate(marks):
        meas = f >= warm
        for i in range(ci, ce):
            pc = code[i]
            fn = flist[fi(pc)]
            if meas:
                res[fn]["instr"] += 1
            ln = pc >> 4
            if ln != last_ln:
                last_ln = ln
                if ic.touch(pc) and meas:
                    res[fn]["ifill"] += 1
        for i in range(di, de):
            ad = data[i]
            fn = flist[dfn[i]]
            k = kind(ad)
            w = dwr[i]
            if meas:
                res[fn][k + ("_w" if w else "_r")] += 1
            if k == "ddr" and dc.touch(ad) and meas:
                res[fn]["dfill"] += 1
                missat[fn][(ad >> 4) << 4] += 1
        ci, di = ce, de
    n = a.frames - warm
    # (cfcpu2) the DDR data trace, ISR only, for offline what-ifs: addr u32, fn u16, frame u16
    with open(a.out + ".ddr", "wb") as fo:
        fo.write(json.dumps(flist).encode() + b"\n")
        ci = 0
        for f, (ce, de) in enumerate(marks):
            for i in range(ci, de):
                if kind(data[i]) == "ddr":
                    fo.write(struct.pack("<IHH", data[i], dfn[i], f))
            ci = de
    out = {fn: {k: v / n for k, v in cnt.items()} for fn, cnt in res.items()}
    tot = collections.Counter()
    for cnt in res.values():
        tot.update(cnt)
    uif = collections.Counter()
    for pc, v in ui.items():
        uif[sym.lookup(pc)[0]] += v
    seqf = collections.Counter()
    for pc, v in seq.items():
        seqf[sym.lookup(pc)[0]] += v
    pcs = sorted(set(code) | set(seq))           # (cfcold) every PC the ISR or the sequencer ran: none may be cold
    rep = {"frames": n, "total": {k: v / n for k, v in tot.items()}, "fn": out,
           "miss": {fn: {f"{ad:#x}": v / n for ad, v in cn.most_common(40)} for fn, cn in missat.items()},
           "ui": {k: v / a.frames for k, v in uif.most_common(60)},
           "seq": {k: v / a.frames for k, v in seqf.most_common()},
           "isr_seq_pc_ranges": _ranges(pcs)}
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1))
    print("total per frame", {k: round(v / n) for k, v in tot.items()})
    rows = sorted(out.items(), key=lambda kv: -(kv[1].get("instr", 0) + 20 * kv[1].get("ifill", 0)
                                                 + 20 * kv[1].get("dfill", 0) + 8 * kv[1].get("unc_r", 0)))
    print(f"{'function':28s} {'instr':>7s} {'ifill':>6s} {'dfill':>6s} {'sram':>6s} {'ddr':>6s} {'unc_r':>6s} {'unc_w':>6s}")
    for fn, v in rows[:50]:
        print(f"{fn:28s} {v.get('instr',0):7.0f} {v.get('ifill',0):6.0f} {v.get('dfill',0):6.0f} "
              f"{v.get('sram_r',0)+v.get('sram_w',0):6.0f} {v.get('ddr_r',0)+v.get('ddr_w',0):6.0f} "
              f"{v.get('unc_r',0):6.0f} {v.get('unc_w',0):6.0f}")
    print("UI slice functions (instructions a period):")
    for k, v in list(rep["ui"].items())[:30]:
        print(f"  {k:30s} {v:9.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
