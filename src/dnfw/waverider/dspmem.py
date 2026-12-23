"""The DSP's fast memory (L1 and L2) and how much of it this build uses before any lamp is loaded: the system meter's
" RAM" row under DSP (csrc/meter/meter.c; the User, 2026-12-17: "the share of ALL the DSP's memory in use", next to the
lamp space's share).

Used = stock's boot stream (code, data, its fill blocks) + stock's run-time reservations (the three L1 caches, the
non-cacheable L2 window) + every area of ours (dsp.regions(), top level) - the lamp pool's blocks (lou.blocks, L2, and
lou.L1_POOL). The lamp pool's run-time use is added on the DN2 (lou.c lou_fast_bytes). DDR is left out: 512 MB, of which
the sample pool alone reserves 400 MB; on one bar with L1 and L2 (1.6 MB) it would read the same whatever the lamps do.
"""

from __future__ import annotations

# the DSP's on-chip memories, DM byte addresses: L1 blocks 0..3 (640 KB), L2 (1 MB)
L1 = ((0x240000, 0x270000), (0x2C0000, 0x2F0000), (0x300000, 0x320000), (0x380000, 0x3A0000))
L2 = ((0x20000000, 0x20100000),)
FAST = L1 + L2
# stock DN2 1.11 / 1.12 section 7's boot stream in L1 and L2 (dnfw.image.bootstream.load_regions, the L1 alias
# 0x28000000 removed; test/test_dspmem.py checks it against DT2_SECTIONS when it is there)
STOCK_LOADED = ((0x240000, 0x240300), (0x2403F0, 0x26F000), (0x2C0000, 0x2DD52C), (0x380000, 0x3825C0),
                (0x3825C4, 0x39BFFC), (0x20000000, 0x2001E880), (0x2001E888, 0x2008823C))
# what stock's startup takes at run time (docs/research/coldfire/memory-map.md, "What is where"): the DM cache (block 1's
# top 16 KB), the PM cache (block 2's), the I-cache (block 3's), the non-cacheable L2 window 0x200FA000..0x200FDFFF
STOCK_RESERVED = ((0x2EC000, 0x2F0000), (0x31C000, 0x320000), (0x39C000, 0x3A0000), (0x200FA000, 0x200FE000))


def union(spans) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for lo, hi in sorted(s for s in spans if s[0] < s[1]):
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def minus(spans, cut) -> list[tuple[int, int]]:
    out = []
    cut = union(cut)
    for a, b in union(spans):
        cur = a
        for c, d in cut:
            if d <= cur or c >= b:
                continue
            if c > cur:
                out.append((cur, c))
            cur = max(cur, d)
        if cur < b:
            out.append((cur, b))
    return out


def clip(spans, mem) -> list[tuple[int, int]]:
    return union((max(a, lo), min(b, hi)) for a, b in spans for lo, hi in mem if b > lo and a < hi)


def size(spans) -> int:
    return sum(b - a for a, b in union(spans))


def lamp_pool() -> list[tuple[int, int]]:
    """the lamp pool's blocks in fast memory: L2 (lou.blocks) and L1 (lou.L1_POOL)"""
    from . import lou
    return union(list(lou.blocks()) + [p for p in lou.L1_POOL if p[0] < p[1]])


def ours() -> list[tuple[int, int]]:
    from . import dsp
    return clip([(lo, hi) for _w, lo, hi, c in dsp.regions() if not c], FAST)


def static_used() -> list[tuple[int, int]]:
    """the fast memory used before any lamp is loaded"""
    return minus(clip(list(STOCK_LOADED) + list(STOCK_RESERVED) + ours(), FAST), lamp_pool())


def figures() -> tuple[int, int, int]:
    """-> (TOTAL, STATIC, POOL): fast memory's bytes, those used before any lamp, the lamp pool's"""
    total = size(FAST)
    used, pool = size(static_used()), size(lamp_pool())
    assert not any(a < d and c < b for a, b in static_used() for c, d in lamp_pool())
    assert used + pool <= total
    return total, used, pool
