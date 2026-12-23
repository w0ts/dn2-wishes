"""dcache_search.py: choose cpage.HOT's rodata_at / data_at (the page renderer's .rodata and .data offsets in their 2 KiB
windows) from the audio interrupt's traced DDR data accesses (scripts/dcache_trace.py's OUT.ddr, one per state).

The model is the ColdFire's 8 KB 4-way data cache with 16-byte lines (128 sets: address bits 4..10), LRU, write-allocate,
frames 10..39 of each trace. A layout moves the traced build's .rodata and .data by whole bytes: every traced access
inside one of them moves with it; nothing else moves (MX_RAM never: the 4th LFO's lfowaves instance key is its record's
address bits 1..10, so moving it changes that LFO's custom waves' output).

A layout is allowed only if
  - .rodata starts in the window .text ends in, and .data in the window .rodata ends in (no window skipped: the image
    does not grow by the alignment), and
  - the image ends at or below --limit (the page renderer's span: base + pages.C_SPAN).

    dcache_search.py --traced-ro LO HI --traced-da LO HI --text-end A --limit A notes.ddr stopped.ddr playing.ddr \\
        [--also RO DA ...]

--traced-ro / --traced-da: the traced build's .rodata [start, end) and .data [start, image end) (its link's symbols:
__text_end's placement, __rodata_end, __data_start, __image_end). --also: layouts to report besides the best (e.g. the
old offsets, wherever they land). Prints each state's fills a frame and their mean.

(2026-12-22 cfcpu2's search3.py / evalsh.py / evalrr.py, kept 2026-12-23 with the window and span rules)
"""
from __future__ import annotations

import argparse
import struct
import sys
from dataclasses import dataclass

ALIGN = 0x800
FIRST, LAST = 10, 40               # the frames counted (after the trace's own warm-up)
SETS, WAYS, LINE_SHIFT = 128, 4, 4


@dataclass(frozen=True)
class Geometry:
    text_end: int
    ro_len: int
    da_len: int
    limit: int


def load(path: str) -> list[tuple[int, int]]:
    raw = open(path, "rb").read()
    body = raw[raw.index(b"\n") + 1:]
    out = []
    for i in range(0, len(body), 8):
        a, _, f = struct.unpack_from("<IHH", body, i)
        if f < LAST:
            out.append((a, f))
    return out


def fills(acc: list[tuple[int, int]], ranges: list[tuple[int, int, int]]) -> float:
    """-> the data-cache fills a frame with each (lo, hi, shift) range moved by its shift"""
    sets: list[list[int]] = [[] for _ in range(SETS)]
    miss = 0
    for a, f in acc:
        for lo, hi, sh in ranges:
            if lo <= a < hi:
                a += sh
                break
        ln = a >> LINE_SHIFT
        st = sets[ln & (SETS - 1)]
        if ln in st:
            if st[-1] != ln:
                st.remove(ln)
                st.append(ln)
            continue
        st.append(ln)
        if len(st) > WAYS:
            st.pop(0)
        if f >= FIRST:
            miss += 1
    return miss / (LAST - FIRST)


def place(after: int, at: int) -> int:
    """the linker's (ALIGN(. - at, ALIGN) + at), or ALIGN(ALIGN) for at 0 (cbuild._linker_script)"""
    if at == 0:
        return (after + ALIGN - 1) & -ALIGN
    return ((after - at + ALIGN - 1) & -ALIGN) + at


def layout(g: Geometry, ro: int, da: int) -> tuple[int, int, bool]:
    """-> (.rodata start, .data start, allowed)"""
    rs = place(g.text_end, ro)
    re_ = rs + g.ro_len
    ds = place(re_, da)
    same = rs // ALIGN == g.text_end // ALIGN and ds // ALIGN == re_ // ALIGN
    return rs, ds, same and ds + g.da_len <= g.limit


def score(traces: list[list[tuple[int, int]]], tro: tuple[int, int], tda: tuple[int, int], rs: int, ds: int) -> list[float]:
    ranges = [(tro[0], tro[1], rs - tro[0]), (tda[0], tda[1], ds - tda[0])]
    return [fills(t, ranges) for t in traces]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--traced-ro", nargs=2, type=lambda s: int(s, 0), required=True)
    ap.add_argument("--traced-da", nargs=2, type=lambda s: int(s, 0), required=True)
    ap.add_argument("--text-end", type=lambda s: int(s, 0), required=True)
    ap.add_argument("--limit", type=lambda s: int(s, 0), required=True)
    ap.add_argument("--also", nargs=2, type=lambda s: int(s, 0), action="append", default=[])
    ap.add_argument("--top", type=int, default=8)
    a = ap.parse_args()
    tro, tda = tuple(a.traced_ro), tuple(a.traced_da)
    g = Geometry(a.text_end, tro[1] - tro[0], tda[1] - tda[0], a.limit)
    traces = [load(p) for p in a.traces]
    res = []
    for ro in range(0, ALIGN, 16):
        for da in range(0, ALIGN, 16):
            rs, ds, ok = layout(g, ro, da)
            if ok:
                f = score(traces, tro, tda, rs, ds)
                res.append((sum(f) / len(f), ro, da, f))
    if not res:
        print("no allowed layout: the image does not fit with .rodata and .data in their windows", file=sys.stderr)
        return 1
    res.sort()
    print(f"{len(res)} allowed layouts; states {a.traces}")
    for m, ro, da, f in res[:a.top]:
        print(f"  rodata_at {ro:#05x} data_at {da:#05x}: {' '.join(f'{x:6.1f}' for x in f)}  mean {m:6.1f}")
    for ro, da in a.also:
        rs, ds, ok = layout(g, ro, da)
        f = score(traces, tro, tda, rs, ds)
        print(f"  also {ro:#05x}/{da:#05x} (.rodata {rs:#x}, .data {ds:#x}, image end {ds + g.da_len:#x}, "
              f"{'allowed' if ok else 'NOT allowed'}): {' '.join(f'{x:6.1f}' for x in f)}  mean {sum(f) / len(f):6.1f}")
    print(f"BEST rodata_at={res[0][1]:#x} data_at={res[0][2]:#x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
