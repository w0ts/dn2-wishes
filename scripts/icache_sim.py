"""icache_sim.py: the audio interrupt's instruction fetches through a model of the ColdFire's instruction cache
(2026-12-17, load-2.0 cut 3: the cache-set claim of docs/design/dsp-load/load-2.0-2026-12-17.md section 3.3, measured
on a model since the emulator has no cache).

    icache_sim.py TRACE [--move LO:HI:DELTA ...] [--kb 8] [--ways 4] [--line 16] [--frames N]

TRACE: every PC the interrupt ran, in order (emu_cpu_ab.py --isr-trace: big-endian u32, frame after frame). Each
--move relocates the code in [LO, HI) by DELTA bytes, as a different link would place it (a routine's own bytes are
the same, only where they lie changes). The model: KB kilobytes, WAYS ways, LINE-byte lines (the MCF5441x's as
docs/guides/cpu-speed.md gives them: 8 KB, 4-way, 16 B: a way is 2 KiB, a set is address bits 4..10), true LRU, no
prefetch, no stall model. Prints the line fills (misses) a frame, the first FRAMES skipped as warm-up.

A model's misses are not the DN2's cycles: the real core prefetches, its replacement is not documented here as LRU,
and the data cache and the bus are not modelled. The model says only whether one layout makes the interrupt's own
code fight for sets more than another.
"""

from __future__ import annotations

import argparse
import array
import pathlib
import sys


def lines_of(pcs: array.array, line: int, moves: list[tuple[int, int, int]]) -> list[int]:
    """the PCs as cache-line numbers, relocated, consecutive repeats dropped (one fetch a line)"""
    out: list[int] = []
    last = -1
    sh = line.bit_length() - 1
    for pc in pcs:
        for lo, hi, d in moves:
            if lo <= pc < hi:
                pc += d
                break
        ln = pc >> sh
        if ln != last:
            out.append(ln)
            last = ln
    return out


def simulate(lns: list[int], sets: int, ways: int, warm: int, total: int, entry: int = -1) -> float:
    """true LRU; -> misses after WARM of TOTAL equal parts (frames). ENTRY: the interrupt's first line; when given,
    the cache is emptied there (the UI between two interrupts took every line: the cold bound)"""
    cache: list[list[int]] = [[] for _ in range(sets)]
    miss = 0
    cut = len(lns) * warm // total
    for i, ln in enumerate(lns):
        if ln == entry:
            cache = [[] for _ in range(sets)]
        s = cache[ln % sets]
        if ln in s:
            s.remove(ln)
            s.append(ln)
            continue
        if i >= cut:
            miss += 1
        if len(s) >= ways:
            s.pop(0)
        s.append(ln)
    return miss


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("trace")
    ap.add_argument("--move", action="append", default=[], help="LO:HI:DELTA (hex or decimal)")
    ap.add_argument("--kb", type=int, default=8)
    ap.add_argument("--ways", type=int, default=4)
    ap.add_argument("--line", type=int, default=16)
    ap.add_argument("--frames", type=int, required=True, help="frames in the trace (emu_cpu_ab --frames)")
    ap.add_argument("--warm", type=int, default=10, help="frames not counted")
    ap.add_argument("--cold", action="store_true",
                    help="empty the cache at every interrupt entry (the trace's first PC): the UI took every line")
    ap.add_argument("--sweep", default=None,
                    help="LO:HI:STEP: move [LO, HI) by 0, STEP, 2*STEP .. below one way (2 KiB), one line each")
    a = ap.parse_args()
    pcs = array.array("I")
    pcs.frombytes(pathlib.Path(a.trace).read_bytes())
    if sys.byteorder == "little":
        pcs.byteswap()
    moves = [tuple(int(x, 0) for x in m.split(":")) for m in a.move]
    sets = a.kb * 1024 // (a.ways * a.line)
    way = sets * a.line
    runs = [moves]
    if a.sweep:
        lo, hi, step = (int(x, 0) for x in a.sweep.split(":"))
        runs = [[*moves, (lo, hi, d)] for d in range(0, way, step)]
    for mv in runs:
        lns = lines_of(pcs, a.line, mv)
        entry = lns[0] if a.cold else -1
        per = simulate(lns, sets, a.ways, a.warm, a.frames, entry) / (a.frames - a.warm)
        print(f"{a.kb} KB {a.ways}-way {a.line} B{' cold' if a.cold else ''}: {per:.1f} line fills a frame "
              f"({len(pcs) / a.frames:.0f} instructions, {len(lns) / a.frames:.0f} line fetches a frame), "
              f"moves {[f'{x:#x}:{y:#x}:{d:#x}' for x, y, d in mv] or 'none'}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
