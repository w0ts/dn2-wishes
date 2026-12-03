"""The matrix frame's memory traffic: the cached DDR lines mx_eval touches a frame, by area (2026-11-28, claude/cpu-mx).

    emu_mx_lines.py --build B.syx --snapshot S [--sym B_code.json] [--frames N] [--seed 1] [--json OUT]

The set-up and the frames are scripts/emu_insframe_ab.py's worst case (every voice's three LFOs moving, every track 23
routes, ENV2 locks, trigs). Around each frame's evaluator call (lfo_fast + mx_eval) every data read and write in the
cached DDR (0x40000000..0x47FFFFFF, ACR0 copyback) and in its uncached alias (0x48000000..0x4FFFFFFF) is recorded with
its pc. The ColdFire's data cache is 8 KB with 16-byte lines (docs/design/modulation/matrix.md); the rest of the audio
interrupt and the UI run between two frames, so the DN2's mx_eval finds its lines cold (the probe build's profile,
2026-11-21). Reported per frame, for the accesses whose pc is in mx_eval (its inlined envelopes and routes; f2_prep
and f2_frame are their own functions):

  lines      the distinct 16-byte lines touched (cold cache: each one a line fill, at best)
  by area    the route tables, env_out, the scratch row, the ENV2 knob rows, the rest of MX_RAM, our code chunk's
             data (0x46...), stock's DDR, the uncached alias
  sram       (2026-12-02, sram-p0) mx_eval's accesses to the on-chip SRAM by area (env_out, the live tables, the knob
             rows: csrc/include/sram_pool.h): not cached, so counted as accesses, never as lines
  misses     a modelled cache (class Cache: an ASSUMED geometry) fed with every access of the frame (smoother, MOD
             SETUP, lfo_fast, f2_prep, mx_eval, ...), cold at the frame's start: the misses at mx_eval's pcs
  instr      mx_eval's instructions (the PC hook's count, mod_eval's whole call counted too)

Instruction counts are the emulator's (Unicorn counts instructions, not cycles); lines are an ESTIMATE of fills (the
cache's ways and replacement are not modelled: a line touched twice in one frame is counted once)."""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import pathlib
import sys

TREE = pathlib.Path.cwd()
sys.path.insert(0, str(TREE / "scripts"))
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import emu_insframe_ab as IA            # noqa: E402
import emu_modulation as MO             # noqa: E402
from emulib import mxlayout             # noqa: E402

LINE = 16
SRAM = (0x80000000, 0x80010000)         # the on-chip SRAM: not cached, a single-cycle access (no line fill)
SRAM_AREAS = (((0x80001010, 0x80001210), "SRAM env_out"),    # (2026-12-02, round 2 B: csrc/include/sram_pool.h)
              ((0x80001210, 0x80001990), "SRAM LFO state"), ((0x80001990, 0x80001A10), "SRAM sp_val, sounds"),
              ((0x8000F990, 0x8000FB10), "SRAM envelopes"), ((0x8000FB10, 0x8000FFD0), "SRAM f2_tcell, dmask, ins_cell"),
              ((0x8000BB70, 0x8000DB40), "SRAM live tables (MK homes)"),
              ((mxlayout.KROW_SRAM, mxlayout.KROW_SRAM + 32 * mxlayout.KROW_CELLS), "SRAM knob rows"))


class Cache:
    """ASSUMED geometry (the repo does not document it): 8 KB, 16-byte lines, 4 ways x 128 sets, LRU, copyback with
    write-allocate; cold at the start of each frame (the UI and the rest of the interrupt run between frames)"""
    WAYS, SETS = 4, 128

    def __init__(self) -> None:
        self.sets: list[list[list[int]]] = [[] for _ in range(self.SETS)]    # [line, dirty], most recent last

    def touch(self, ln: int, write: bool) -> tuple[bool, int]:
        s = self.sets[ln % self.SETS]
        for i, e in enumerate(s):
            if e[0] == ln:
                s.append(s.pop(i))
                e[1] |= write
                return True, 0
        pushed = 0
        if len(s) == self.WAYS:
            pushed = s.pop(0)[1]
        s.append([ln, int(write)])
        return False, pushed


class Lines(IA.Run):
    def __init__(self, build, snap, sym, seed):
        super().__init__(build, snap, sym, seed)
        self.L = mxlayout.of_size(self.size)
        code = sorted((a, n) for n, a in sym.items() if isinstance(a, int) and 0x40000000 <= a < 0x50000000)
        self.addrs = [a for a, _ in code]
        lo = sym["mx_eval"]
        i = bisect.bisect_right(self.addrs, lo)
        self.mx_lo, self.mx_hi = lo, self.addrs[i] if i < len(self.addrs) else lo + 0x2000
        self.acc: list[tuple[int, int, bool]] = []
        self.ninstr = 0
        self.per: list[dict] = []

    def area(self, a: int) -> str:
        if a >= 0x80000000:                                 # (2026-12-02, sram-p0) the on-chip SRAM (sram_pool.h)
            for (lo, hi), name in SRAM_AREAS:
                if lo <= a < hi:
                    return name
            return "SRAM stock"
        if a >= 0x48000000:
            return "uncached alias"
        L, rel = self.L, a - self.mx
        if 0 <= rel < self.size:
            if self.sram:                                   # (sram-p0) env_out, the rows out of struct mx_state
                return "route tables" if L.tab <= rel < L.iroute else "MX_RAM other"
            if L.tab <= rel < L.env_out:
                return "route tables"
            if L.env_out <= rel < L.scratch:
                return "env_out"
            if L.scratch <= rel < L.e2row:
                return "scratch row"
            if L.e2row <= rel < L.iroute:
                return "ENV2 knob rows"
            return "MX_RAM other"
        if 0x46000000 <= a < 0x47000000:
            return "code chunk data"
        return "stock DDR"

    def frame(self, f):
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
        from unicorn.m68k_const import UC_M68K_REG_PC
        uc, lo, hi = self.m.uc, self.mx_lo, self.mx_hi
        self.acc, self.ninstr = [], 0

        def mem(u, access, address, size, value, user):
            pc = u.reg_read(UC_M68K_REG_PC)
            self.acc.append((address, size, access == 17, lo <= pc < hi))   # UC_MEM_WRITE = 17

        def code(u, pc, size, user):
            if lo <= pc < hi:
                self.ninstr += 1

        hs = [uc.hook_add(UC_HOOK_MEM_READ, mem, begin=0x40000000, end=0x4FFFFFFF),
              uc.hook_add(UC_HOOK_MEM_WRITE, mem, begin=0x40000000, end=0x4FFFFFFF),
              uc.hook_add(UC_HOOK_MEM_READ, mem, begin=SRAM[0], end=SRAM[1] - 1),
              uc.hook_add(UC_HOOK_MEM_WRITE, mem, begin=SRAM[0], end=SRAM[1] - 1),
              uc.hook_add(UC_HOOK_CODE, code)]
        try:
            out = super().frame(f)
        finally:
            for h in hs:
                uc.hook_del(h)
        lines, by = set(), collections.defaultdict(set)
        miss, mby, push = 0, collections.Counter(), 0
        sram = collections.Counter()
        cache = Cache()
        for a, n, w, mine in self.acc:
            if a >= SRAM[0]:                                # never through the cache: counted as accesses
                if mine:
                    sram[self.area(a)] += 1
                continue
            for ln in range(a // LINE, (a + n - 1) // LINE + 1):
                if ln * LINE >= 0x48000000:                 # the uncached alias: every access a bus cycle
                    if mine:
                        miss += 1
                        mby["uncached alias"] += 1
                    continue
                hit, pushed = cache.touch(ln, w)
                if mine:
                    lines.add(ln)
                    by[self.area(ln * LINE)].add(ln)
                    if not hit:
                        miss += 1
                        mby[self.area(ln * LINE)] += 1
                    push += pushed
        self.per.append({"lines": len(lines), "instr": self.ninstr, "mod_eval": self.cost_mx[-1], "miss": miss,
                         "push": push, "accesses": sum(1 for x in self.acc if x[3]),
                         "by": {k: len(v) for k, v in sorted(by.items())}, "mby": dict(mby), "sram": dict(sram)})
        return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--sym", default=str(TREE / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--frames", type=int, default=60)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--json")
    a = p.parse_args()
    sym = json.loads(pathlib.Path(a.sym).read_text())["layout"]
    r = Lines(a.build, a.snapshot, sym, a.seed)
    for f in range(a.frames):
        r.frame(f)
    per = r.per[5:]                     # the first frames settle (tables laid out, envelopes start)
    keys = sorted({k for x in per for k in x["by"]})
    mean = lambda xs: sum(xs) / len(xs)                                         # noqa: E731
    rep = {"build": a.build, "entry": r.L.entry, "tab_b": r.L.tab_b, "frames": len(per),
           "lines_mean": mean([x["lines"] for x in per]), "lines_max": max(x["lines"] for x in per),
           "instr_mean": mean([x["instr"] for x in per]), "instr_max": max(x["instr"] for x in per),
           "mod_eval_mean": mean([x["mod_eval"] for x in per]),
           "miss_mean": mean([x["miss"] for x in per]), "miss_max": max(x["miss"] for x in per),
           "push_mean": mean([x["push"] for x in per]), "accesses_mean": mean([x["accesses"] for x in per]),
           "by_mean": {k: mean([x["by"].get(k, 0) for x in per]) for k in keys},
           "miss_by_mean": {k: mean([x["mby"].get(k, 0) for x in per]) for k in sorted({k for x in per for k in x["mby"]})}}
    print(f"mx_eval {a.build}: route {r.L.entry} B, table {r.L.tab_b} B")
    print(f"  lines a frame: mean {rep['lines_mean']:.1f}, max {rep['lines_max']}; instructions mean "
          f"{rep['instr_mean']:.0f}, max {rep['instr_max']} (mod_eval {rep['mod_eval_mean']:.0f})")
    print(f"  modelled misses (8 KB 4-way LRU, cold each frame): mean {rep['miss_mean']:.1f}, max {rep['miss_max']}; "
          f"dirty pushes {rep['push_mean']:.1f}; data accesses {rep['accesses_mean']:.0f}")
    print(f"    {'area':18s} {'lines':>7s} {'misses':>7s}")
    for k, v in rep["by_mean"].items():
        print(f"    {k:18s} {v:7.1f} {rep['miss_by_mean'].get(k, 0):7.1f}")
    rep["sram_mean"] = {k: mean([x["sram"].get(k, 0) for x in per]) for k in sorted({k for x in per for k in x["sram"]})}
    if rep["sram_mean"]:                # (2026-12-02, sram-p0) not cached: accesses a frame, no line fills
        print(f"    {'SRAM area':18s} {'accesses':>8s}")
        for k, v in rep["sram_mean"].items():
            print(f"    {k:18s} {v:8.1f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
