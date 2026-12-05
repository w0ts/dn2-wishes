"""Our machines with their own filter skip stock's filter 1 (2026-11-29, the User; docs/design/machines/own-filter.md).

TB-303, JUNO and ANALOG 2 each run a filter of their own (JUNO dropped 2026-11-29, back 2026-12-04 on type 57). Until now each of their voices also ran the track's stock
filter 1 (MULTI-MODE at the init sound: 1,432 cycles a voice a block, COMB 4,227; measured in the SHARC runner). Now
such a voice takes stock's "no filter" (DSP filter 0), as a slot on a filter type past 5 always has.

How (measured in the runner, 2026-11-29): the per-block routine sw 0x1c2712 maps each slot's frame FILTER header to the
record's DSP filter number (+0x1dc, written at sw 0x1c2c7a) from its FRAME COPY (read at sw 0x1c2b37), and copies the
new frame into that copy only later in the same block (sw 0x1c3033), so the record follows the copy a block later.
This pass, at the start of a2f.asm (after that copy, every block), rewrites in the copy the FILTER header of every
slot whose MACHINE header is one of OWN_FILTER_NAMES and whose filter is a stock one (0..5) to NO_FILTER (6: the
unpack's "no filter", which no pass of ours claims; ANALOG's filter machines are 7..11). The next block's unpack then
does exactly what it does for a ColdFire filter type 6: the record's +0x1dc is 0, the chain skips filter 1. Everything
downstream (a2f, FILTER 2, the chain) reads the rewritten copy as a type-6 slot. One block late after a machine or
filter change, as stock's own mapping is.

Not touched: the ColdFire's sound (the FLTR page keeps the type and its values), the filter machines 7..11, any other
machine. The rewrite only happens with one of these machines in the build (built_types).
"""

from __future__ import annotations

OWN_FILTER_NAMES = ("TB303", "JUNO", "ANALOG2")  # our machines with a filter of their own, by module NAME (JUNO: back 2026-12-04)
STOCK_MAX = 5                                   # ColdFire filter types 0..5: stock's six filters
NO_FILTER = 6                                   # the unpack's DSP filter 0 (dnfw.waverider.frame.FILTER_TO_DSP)
FRAME = 0x25C48C                                # the frame copy sw 0x1c2712 keeps (scripts/sharc_waverider_m5 FRAME_COPY)
MACHINE_HDR = FRAME + 148                       # 16 x u16 a voice slot (dnfw.waverider.frame.MACHINE)
FILTER_HDR = FRAME + 180                        # 16 x u16 a voice slot (dnfw.waverider.frame.FILTER)


def built_types() -> tuple[int, ...]:
    """the machine types (as the frame carries them) of OWN_FILTER_NAMES in this build"""
    from ..mnm import machines as MM
    built = dict(zip((M.NAME for M in MM.MODULES), MM.TYPE_SLOTS))
    return tuple(sorted(built[n] for n in OWN_FILTER_NAMES if n in built))


def rewrite(machines: list[int], filters: list[int], types: tuple[int, ...] | None = None) -> list[int]:
    """the model: the 16 slots' filter headers after the pass, from their machine and filter headers (u16)"""
    ts = built_types() if types is None else types
    return [NO_FILTER if m in ts and 0 <= f <= STOCK_MAX else f for m, f in zip(machines, filters)]


def emit(p, idx: int, cnt: int, types: tuple[int, ...] | None = None) -> None:
    """the pass in the DSL (dnfw.perc.dsl Prog): 8 words, two slots each, no jump but the loop's. IDX, CNT: two
    scratch words of the caller's (free here). Uses R0-R15 and I4 (a2f.asm's start: every register is free)"""
    from ..engines.analog2.filters import models as AM
    ts = built_types() if types is None else types
    if not ts:
        return
    assert len(ts) <= 3
    tregs = (9, 10, 11)[:len(ts)]
    p.iconst(0, 0)
    p.st(idx, 0)
    p.iconst(0, 8)
    p.st(cnt, 0)

    def consts() -> None:                       # (mloop's tail takes R0 and R12 only)
        p.iconst(1, 0xFFFF)
        p.iconst(3, 1)
        for r, t in zip(tregs, ts):
            p.iconst(r, t)
        p.iconst(13, STOCK_MAX)
        p.iconst(14, NO_FILTER)
        p.iconst(15, 0)

    def half(shift: int) -> None:
        if shift:
            p.lsh(6, 4, -16)                    # R6: the slot's machine
            p.lsh(7, 5, -16)                    # R7: its filter
        else:
            p.iop(6, 4, "AND", 1)
            p.iop(7, 5, "AND", 1)
        p.iop(8, 15, "+", 15)                   # R8: 1 when the slot is rewritten
        for r in tregs:
            p.comp_iop_if(6, r, "EQ", 8, 8, "+", 3)
        p.comp_iop_if(7, 13, "GT", 8, 8, "-", 8)
        p.iop(12, 14, "-", 7)                   # R12: NO_FILTER - the filter, at its half
        if shift:
            p.lsh(12, 12, 16)
        p.comp_iop_if(8, 15, "NE", 5, 12, "+", 5)

    def each() -> None:
        p.ld(0, idx)                            # 4 k
        p.iconst(12, MACHINE_HDR)
        p.iop(2, 12, "+", 0)
        p.seti(4, 2)
        p.ldi(4, 0, 4)                          # R4: slots 2k, 2k + 1's machines
        p.ldi(5, (FILTER_HDR - MACHINE_HDR) // 4, 4)   # R5: their filters
        half(0)
        half(16)
        p.sti((FILTER_HDR - MACHINE_HDR) // 4, 4, 5)
        p.ld(8, idx)
        p.iconst(12, 4)
        p.iop(0, 8, "+", 12)
        p.st(idx, 0)
    consts()
    AM.mloop(p, cnt, each)
