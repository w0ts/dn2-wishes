"""2.0, "the tables' room" (docs/design/dsp-load/dsp-room-2026-12-17.md section 11): stock's WAVETONE and SWARMER tables
T1..T3 as a unit of the loader. Their room in L2 (lou.TAB, 290 KB) is lent to the lamps, last, when they do not fit elsewhere;
only while it is lent stock's lookup reads a copy of the tables in DDR. Stock's two machines play the same words either way.

  the copies   made at every power-on (boot_program), each word compared with L2's: lou.TAB_LOOK, the tables whole (T1's first
               row to T3's last), DELTA past their place in L2, what stock's lookup reads while the room is lent; and in the
               unit's record (lou.TAB_REC) the words of lou.TAB, what MDMA1 brings back. Neither is written again
  the unit     in the last slot (lou.TAB_SLOT). LIVE: the tables in L2. Its patches are the nine words of stock's lookup that
               name a table (LOOKUP), each with L2's high halfword; the slot's words "before" are the same with the copy's
  lend         an ordinary UNLOAD, refused by nobody (ldserve x_inuse): nine words written. L2 still holds every table then,
               and no lamp's byte can come before the next block (the slot is RETIRED for one, then the lamp's LOAD starts)
  return       an ordinary LOAD: MDMA1, the sum, and only then the nine words. Wrong sum: refused, the copy read as before
  kept rows    a voice slot of either machine keeps the addresses of the rows it read last (KEPT) and takes another way through
               its code when a new one differs. So right after the nine words, in the same call of the loader, each kept one
               moves by DELTA too (kept_lines, in the L1 part): the voices compute what they would have without the switch
  any mixture  of old and new among the nine words reads right: both places hold the same words from before the first is
               written until after the last one is (test/test_ldtables.py), so nothing depends on who runs in between
  a copy that does not compare at power-on: the slot never LIVE, so the ColdFire never lends the room (lou_tab.h)
"""
from __future__ import annotations

from .ldserve import Line, _j, _l, _ld, _li, _st, _x

# stock's one lookup routine (sw 0x1c4a91..0x1c4b53): the sw address of each instruction ureg = a table's address (its second
# parcel the high halfword), and that address
LOOKUP = {0x1C4AD6: 0x2002F0D0, 0x1C4AE9: 0x2002F0D0, 0x1C4AF5: 0x2002F8D8, 0x1C4B06: 0x20047938, 0x1C4B16: 0x2005F998,
          0x1C4B38: 0x2002F0D0, 0x1C4B40: 0x2002F0D0, 0x1C4B48: 0x2002F0D0, 0x1C4B50: 0x2002F0D0}
STOCK = (0x2002F0CC, 0x200779F8)            # T1..T3 as stock's boot stream clears them
# each machine's voice slots in L1: (the first, a slot's bytes, the first row address in it, the groups of KEPT_ROWS of them,
# a group's bytes): SWARMER's seven oscillators, WAVETONE's two. Measured: the words of the slots that name a table, 8 pages of
# each machine with the knobs turning; every one of them, and no other
KEPT = ((0x241298 + 0x8348, 0x55C, 0x50, 7, 0x84), (0x241298 + 0x2408, 0x30C, 0xB8, 2, 0xC0))
KEPT_SLOTS, KEPT_ROWS = 16, 4
BOOT_CHUNK = 2320                           # words a block the boot part compares (32 blocks, 21 ms; no voice sounds yet)
PH_COMPARE = 4                              # (boot) PH 0, 2: start a copy; 1, 3: wait for it; 4: compare


def delta() -> int:
    """the copy's distance from L2: whole 64 KB, so only the high halfword of an address changes"""
    from . import lou
    d = lou.TAB_LOOK - lou.TAB_LINES[0]
    assert d % 0x10000 == 0 and lou.TAB_LINES[0] <= STOCK[0] and STOCK[1] <= lou.TAB_LINES[1]
    return d


def patches() -> list[tuple[int, int, int]]:
    """(word's DM byte address, mask of the bits kept, value) of each LOOKUP instruction's high halfword, L2's"""
    out = []
    for sw, at in LOOKUP.items():
        half = 2 * (sw + 1)                                    # (block 3's code: DM byte = 2 sw)
        lane = 16 if half & 2 else 0
        out.append((half & ~3, 0xFFFFFFFF ^ 0xFFFF << lane, (at >> 16) << lane))
    assert len({a for a, _m, _v in out}) == len(out)
    return out


def lent(word: int, mask: int) -> int:
    """a patched word while the room is lent: the copy's high halfword"""
    d = delta() >> 16
    return word & mask | (word & ~mask & 0xFFFFFFFF) + ((d << 16 | d) & ~mask)


def kept_lines() -> list[Line]:
    """the end of the L1 part (loader.l1_program), so it runs right after every change of patched words: nothing when stock's
    lookup reads the place it read the last time (KEPT_SEEN), else each kept row address that names the other place moved to
    this one. Only R9..R11 and I0 change (I3: wr_ld's). A word that names no row (STOCK's end, a slot never played) stays"""
    from . import loader as LD
    at, mask, value = patches()[0]
    regs = ("R12", "R13", "R14", "R15")
    p = [_l(f"R9 = DM({at:#x});", "kr_go"), _li("R10", 0xFFFFFFFF ^ mask), _l("R9 = R9 AND R10;"), _l(f"R10 = {LD.ref(LD.KEPT_SEEN)};"),
         _l("COMP(R9, R10);"), _j("IF EQ", "kr_x"), _l(f"{LD.ref(LD.KEPT_SEEN)} = R9;"),
         *(_l(f"{LD.ref(a)} = {r};") for a, r in zip(LD.KEPT_SAVE, regs, strict=True)),
         _li("R12", STOCK[0] + delta()), _li("R13", -delta() & 0xFFFFFFFF), _li("R14", STOCK[1] - STOCK[0]),   # back to L2
         _li("R10", value), _l("COMP(R9, R10);"), _j("IF EQ", "kr_m"),
         _li("R12", STOCK[0]), _li("R13", delta())]
    for k, (base, size, first, groups, step) in enumerate(KEPT):
        p += [_li("R15", base + first, "kr_m" if not k else None), _l("R11 = R15;", f"kr_s{k}"), _l("I0 = R11;", f"kr_g{k}")]
        for j in range(KEPT_ROWS):
            p += [_l(f"R9 = DM({j}, I0);"), _l("R10 = R9 - R12;"), _l("COMPU(R10, R14);"), _l("IF LT R9 = R9 + R13;"),
                  _l(f"DM({j}, I0) = R9;")]
        p += [_li("R9", step), _l("R11 = R11 + R9;"), _li("R9", groups * step), _l("R9 = R15 + R9;"), _l("COMP(R11, R9);"),
              _j("IF LT", f"kr_g{k}"), _li("R9", size), _l("R15 = R15 + R9;"), _li("R9", base + first + KEPT_SLOTS * size),
              _l("COMP(R15, R9);"), _j("IF LT", f"kr_s{k}")]
    return [*p, *(_l(f"{r} = {LD.ref(a)};") for a, r in zip(LD.KEPT_SAVE, regs, strict=True)), _l("RTS;", "kr_x")]


def boot_sw() -> int:
    """ldrt.asm's place: the pool right after ldr2's room (free until ST 5)"""
    from . import lou
    return 0xB80000 + (lou.POOL_A[0] + lou.GROW - 0x20000000) // 2


def record_head(total: int | None = None) -> list[tuple[int, int | None]]:
    """(byte offset in the record, word; None: the sum): its header, then its patches after the tables' words"""
    from . import loader as LD, lou
    at = 4 * (LD.UNIT_HDR + lou.TAB_WORDS)
    head = [LD.UNIT_MAGIC, lou.MACH_ID + lou.TAB_KEY, lou.TAB[0], lou.TAB_WORDS, len(LOOKUP), total, 0, 0]
    pat = [w for patch in patches() for w in patch]
    return [(4 * k, w) for k, w in enumerate(head)] + [(at + 4 * k, w) for k, w in enumerate(pat)]


def copies() -> tuple[tuple[int, int, int], ...]:
    """MDMA1's two copies: (from, to, bytes)"""
    from . import loader as LD, lou
    return ((lou.TAB_LINES[0], lou.TAB_LOOK, lou.TAB_LINES[1] - lou.TAB_LINES[0]),
            (lou.TAB[0], lou.TAB_REC + 4 * LD.UNIT_HDR, 4 * lou.TAB_WORDS))


def _boot_copy() -> list[Line]:
    """PH 0, 2: a copy started; PH 1, 3: one look at it, the cache steps at its end; each the next PH"""
    from . import lou, mdma
    off = mdma.off()
    p = [_ld("R9", "PH", "x_tabs"), _li("R10", PH_COMPARE), _l("COMP(R9, R10);"), _j("IF EQ", "tb_2"),
         _li("R10", 1), _l("R10 = R9 AND R10;"), _j("IF NE", "tb_st"),
         _x("x_dmabusy"), _l("R9 = PASS R9;"), _j("IF NE", "tb_end"), _ld("R9", "PH"), _l("R9 = PASS R9;")]
    for k, (src, dst, n) in enumerate(copies()):
        assert src % mdma.BURST == dst % mdma.BURST == n % mdma.BURST == 0
        p += ([_j("IF NE", "tb_b")] if not k else [])
        p += [_li("R14", src, "tb_b" if k else None), _li("R15", dst), _li("R12", n)] + ([_j("", "tb_go")] if not k else [])
    return [*p, _x("x_dmago", "tb_go"),
            _ld("R9", "PH", "tb_nx"), _l("R9 = R9 + 1;"), _st("PH", "R9"),                # (POS, SUM: the library's sum's still)
            _li("R9", 0), _st("WAITB", "R9"), _st("POS", "R9"), _st("SUM", "R9"), _l("RTS;"),
            _l(f"R9 = DM({mdma.reg(mdma.DST_CH, 'STAT'):#x});", "tb_st"), _li("R10", mdma.STAT_IRQERR), _l("R10 = R9 AND R10;"),
            _j("IF NE", "tb_off"), _li("R10", mdma.STAT_RUN), _l("R10 = R9 AND R10;"), _j("IF EQ", "tb_dn"),
            _ld("R9", "WAITB"), _l("R9 = R9 + 1;"), _st("WAITB", "R9"), _li("R10", lou.DMA_BLOCKS), _l("COMP(R9, R10);"),
            _j("IF GE", "tb_off"), _l("RTS;"),
            ("tb_off", off[0][1], None), *off[1:], _j("", "tb_end"),
            ("tb_dn", off[0][1], None), *off[1:], _x("x_cache"), _l("R10 = PASS R10;"), _j("IF EQ", "tb_end"), _j("", "tb_nx")]


def _boot_compare() -> list[Line]:
    """PH 4: BOOT_CHUNK words of L2's tables against both copies, summed (R12); after the last the copy's lines at both ends"""
    from . import loader as LD, lou
    assert lou.TAB_WORDS % BOOT_CHUNK == 0
    p = [_ld("R13", "POS", "tb_2"), _l("R10 = LSHIFT R13 BY 2;")]
    for reg, at in (("I0", lou.TAB[0]), ("I1", lou.TAB_REC + 4 * LD.UNIT_HDR), ("I2", lou.TAB[0] + delta())):
        p += [_li("R9", at), _l("R9 = R9 + R10;"), _l(f"{reg} = R9;")]
    p += [_ld("R12", "SUM"), _li("R11", BOOT_CHUNK),
          _l("R9 = DM(I0, M6);", "tb_c"), _l("R10 = DM(I1, M6);"), _l("COMP(R9, R10);"), _j("IF NE", "tb_end"),
          _l("R10 = DM(I2, M6);"), _l("COMP(R9, R10);"), _j("IF NE", "tb_end"),
          _l("R12 = R12 + R9;"), _l("R11 = R11 - 1;"), _j("IF NE", "tb_c"),
          _st("SUM", "R12"), _li("R10", BOOT_CHUNK), _l("R13 = R13 + R10;"), _st("POS", "R13"), _li("R10", lou.TAB_WORDS),
          _l("COMP(R13, R10);"), _j("IF GE", "tb_e0"), _l("RTS;")]
    for k, (lo, hi) in enumerate(((lou.TAB_LINES[0], lou.TAB[0]), (lou.TAB[1], lou.TAB_LINES[1]))):
        p += [_li("R9", lo, f"tb_e{k}"), _l("I0 = R9;"), _li("R9", lo + delta()), _l("I2 = R9;"), _li("R11", (hi - lo) // 4),
              _l("R9 = DM(I0, M6);", f"tb_f{k}"), _l("R10 = DM(I2, M6);"), _l("COMP(R9, R10);"), _j("IF NE", "tb_end"),
              _l("R11 = R11 - 1;"), _j("IF NE", f"tb_f{k}")]
    return p


def _boot_unit() -> list[Line]:
    """the record's header and patches; the slot's words "before" (each lookup word must be L2's now); the unit's index, one
    past the library's; the slot LIVE"""
    from . import loader as LD, lou
    p: list[Line] = [_li("R9", lou.TAB_REC), _l("I0 = R9;")]
    at = 0
    for off_b, w in record_head():
        if off_b != at:
            p += [_li("R9", lou.TAB_REC + off_b), _l("I0 = R9;")]
        p += [_l("DM(I0, M6) = R12;")] if w is None else [_li("R9", w), _l("DM(I0, M6) = R9;")]
        at = off_b + 4
    d = delta() >> 16
    p += [_li("R9", lou.TAB_REC + 4 * (LD.UNIT_HDR + lou.TAB_WORDS)), _l("I1 = R9;"),
          _li("R9", lou.slot_ddr(lou.TAB_SLOT) + 4 * lou.SAVED_AT), _l("I2 = R9;"), _li("R11", len(LOOKUP)),
          _l("R9 = DM(I1, M6);", "tb_w"), _l("I0 = R9;"), _l("R10 = DM(I1, M6);"), _l("R13 = DM(I1, M6);"),
          _l("R14 = DM(0, I0);"), _l("R15 = R14 AND R10;"), _l("R9 = R15 OR R13;"), _l("COMP(R9, R14);"), _j("IF NE", "tb_end"),
          _l("R10 = NOT R10;"), _li("R9", d << 16 | d), _l("R9 = R9 AND R10;"), _l("R13 = R13 + R9;"), _l("R15 = R15 OR R13;"),
          _l("DM(I2, M6) = R15;"), _l("R11 = R11 - 1;"), _j("IF NE", "tb_w"),
          _ld("R12", "SEEN_UNITS"), _l("R9 = LSHIFT R12 BY 2;"), _li("R10", lou.uidx_ddr()), _l("R9 = R9 + R10;"),
          _l("I0 = R9;"), _li("R9", lou.TAB_REC), _l("DM(0, I0) = R9;"), _l("R9 = R12 + 1;"), _st("SEEN_UNITS", "R9"),
          _li("R9", lou.slot_ddr(lou.TAB_SLOT)), _l("I0 = R9;")]
    slot = [lou.S_LIVE, None, lou.TAB[0], 4 * lou.TAB_WORDS, lou.TAB_REC, lou.TAB_KEY, len(LOOKUP), 1]
    assert lou.SAVED_AT == len(slot)
    for w in slot:
        p += [_l("DM(I0, M6) = R12;")] if w is None else [_li("R9", w), _l("DM(I0, M6) = R9;")]
    return [*p, _ld("R9", "LIVE"), _li("R10", 1 << lou.TAB_SLOT), _l("R9 = R9 OR R10;"), _st("LIVE", "R9")]


def boot_program() -> list[Line]:
    """ldrt: one step a block of ST_TABS, called from wr_ld with R9..R15, I0, I1, I2, I4 free, M6 = 1, I3 the loader's. At its
    end, good or not, ST 5"""
    from . import loader as LD
    return [*_boot_copy(), *_boot_compare(), *_boot_unit(),
            _li("R9", 0, "tb_end"), _st("PH", "R9"), _st("POS", "R9"), _st("SUM", "R9"), _st("WAITB", "R9"),
            _li("R9", LD.ST_DONE), _st("ST", "R9"), _l("RTS;")]
