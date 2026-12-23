"""2.0 genie memory, the DSP's half (docs/design/dsp-load/plugins.md 10.9): wr_ld's area subroutines, in ldr2 (ldserve's X2
jump table calls them). A unit's areas are placed by the ColdFire (csrc/sampler/lou.c, dnfw.waverider.lou.plan); here
each is checked before anything of it is written, cleared, and the unit's data references moved to it.

  x_azero  a request taken: every FREE slot's area entries zeroed (an AREA op of a refused LOAD is never used later)
  x_aop    AREA op (slot FREE, area j < AREA_MAX): the entry's lo = the place, hi = key = 0
  x_areas  LOAD, before MDMA1 starts: its record's A areas (header word 7, the pairs after its relocations), each:
           its room (the size rounded to its alignment, x VOICES per voice); a const area's place its bytes in the
           record (the store, DDR); any other's place its AREA op's, on its alignment, inside its pools (L2: the pool's
           blocks, DDR with its fallback; L1: L1's pool, L2's blocks with its fallback; DDR: DDR's pool) and clear of the
           unit's code, of every other slot not FREE (its code and its areas; an area of the same F_SHARED key at the
           same place is the same grant, not an overlap: the main session, 2026-12-15) and of its earlier areas -> the
           entry (lo, hi, key); entries past A zeroed. Any refusal: W_AREA, nothing written but the entries
  x_aclr   the clear step (PH 6, after verify): CHUNK words a block of each area not const and not NOZERO
  x_drel   a data relocation (bit 31): area j < A, its instruction's 32-bit field inside [link j, link j + room) ->
           moved to the area's place; R10 = 1 done, 0 refused (nothing written)
All in DM byte addresses (L2 0x2..., L1 0x2..., DDR 0x8...): one signed order (no range crosses 0x80000000).
"""
from __future__ import annotations

from .ldserve import Line, _call, _j, _l, _ld, _li, _st

NAMES = ("x_azero", "x_aop", "x_areas", "x_aclr", "x_drel", "x_croom")


def _ranges(kind: int, fallback: bool) -> list[tuple[int, int]]:
    from . import lou, reloc as RL
    l2 = lou.pool_blocks()
    if kind == RL.A_L2:
        return l2 + (list(lou.DDR_POOL) if fallback else [])
    if kind == RL.A_L1:
        return list(lou.L1_POOL) + (l2 if fallback else [])
    return list(lou.DDR_POOL)


def _x_azero() -> list[Line]:
    """every FREE slot's pairs zeroed. R9..R11, I0, I2"""
    from . import lou
    return [_li("R9", lou.state_ddr(), "x_azero"), _l("I0 = R9;"),
            _li("R11", 0),
            _l("R9 = DM(0, I0);", "x_az1"), _l("R9 = PASS R9;"), _j("IF NE", "x_az2"), _l("R9 = R11;"), _call("x_apair"),
            _li("R10", 0), _li("R9", lou.APAIR_WORDS),
            _l("DM(I2, M6) = R10;", "x_az3"), _l("R9 = R9 - 1;"), _j("IF NE", "x_az3"),
            _l("R9 = I0;", "x_az2"), _li("R10", 4 * lou.SLOT_WORDS), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
            _l("R11 = R11 + 1;"), _li("R10", lou.SLOTS), _l("COMP(R11, R10);"), _j("IF LT", "x_az1"), _l("RTS;")]


def _x_apair() -> list[Line]:
    """I2 = slot R9's entries. R9, R10"""
    from . import lou
    return [_l(f"R10 = LSHIFT R9 BY {(4 * lou.APAIR_WORDS).bit_length() - 1};", "x_apair"),
            _li("R9", lou.apair_ddr()), _l("R10 = R10 + R9;"), _l("I2 = R10;"), _l("RTS;")]


def _x_aop() -> list[Line]:
    """AREA op: slot I4 (CSLOT), area R12 (the op's unit field), place R13 -> R9 = 0 done, else its refusal"""
    from . import lou
    assert 4 * lou.APAIR_WORDS == 1 << ((4 * lou.APAIR_WORDS).bit_length() - 1)
    return [_l("R9 = DM(0, I4);", "x_aop"), _l("R9 = PASS R9;"), _j("IF EQ", "x_ao1"), _li("R9", lou.W_BUSY), _l("RTS;"),
            _li("R9", lou.AREA_MAX, "x_ao1"), _l("COMP(R12, R9);"), _j("IF LT", "x_ao2"), _li("R9", lou.W_AREA),
            _l("RTS;"),
            _ld("R9", "CSLOT", "x_ao2"), _call("x_apair"), _l("R9 = LSHIFT R12 BY 4;"), _l("R10 = I2;"),
            _l("R10 = R10 + R9;"), _l("I2 = R10;"), _l("DM(0, I2) = R13;"),
            _li("R9", 0), _l("DM(1, I2) = R9;"), _l("DM(2, I2) = R9;"), _l("DM(3, I2) = R9;"), _l("RTS;")]


def _x_ovl() -> list[Line]:
    """the AREA_MAX entries at I2 (lo or hi 0: none) against [R13, R14): R9 = 1 when one overlaps, else 0. With R12 (a
    key, not 0): an entry of key R12 at place R13 is the same grant, not an overlap (the main session, 2026-12-15).
    R9, R10, R15, I2"""
    from . import lou
    return [_li("R10", lou.AREA_MAX, "x_ovl"), _li("R15", 16),
            _l("R9 = DM(0, I2);", "x_ol"), _l("R9 = PASS R9;"), _j("IF EQ", "x_oln"),
            _l("COMP(R9, R13);"), _j("IF NE", "x_olc"), _l("R9 = PASS R12;"), _j("IF EQ", "x_olk"),
            _l("R9 = DM(2, I2);"), _l("COMP(R9, R12);"), _j("IF EQ", "x_oln"),
            _l("R9 = DM(0, I2);", "x_olk"),
            _l("COMP(R9, R14);", "x_olc"), _j("IF GE", "x_oln"),
            _l("R9 = DM(1, I2);"), _l("R9 = PASS R9;"), _j("IF EQ", "x_oln"), _l("COMP(R9, R13);"), _j("IF LE", "x_oln"),
            _li("R9", 1), _l("RTS;"),
            _l("R9 = I2;", "x_oln"), _l("R9 = R9 + R15;"), _l("I2 = R9;"), _l("R10 = R10 - 1;"), _j("IF NE", "x_ol"),
            _li("R9", 0), _l("RTS;")]


def _x_areas() -> list[Line]:
    """LOAD's areas (the module's text). In: I1 = the record (CREC), CPLACE, POS (its code's span), CSLOT. Out: R9 = 0,
    or W_AREA. R9..R15, I0, I2"""
    from . import loader as LD, lou, reloc as RL
    p: list[Line] = [
        _l("R9 = DM(7, I1);", "x_areas"), _li("R10", 0xFF), _l("R9 = R9 AND R10;"), _st("AN", "R9"),
        _li("R10", lou.AREA_MAX), _l("COMP(R9, R10);"), _j("IF GT", "x_abad"),
        # APR = the record + 4 (HDR + n + 3 p + r); ACON = APR + 8 A (the const areas' bytes)
        _l("R10 = DM(4, I1);"), _l("R11 = R10 + R10;"), _l("R10 = R11 + R10;"), _l("R11 = DM(3, I1);"),
        _l("R10 = R10 + R11;"), _l("R11 = DM(6, I1);"), _l("R10 = R10 + R11;"), _li("R11", LD.UNIT_HDR),
        _l("R10 = R10 + R11;"), _l("R10 = LSHIFT R10 BY 2;"), _l("R11 = I1;"), _l("R10 = R10 + R11;"), _st("APR", "R10"),
        _l("R9 = LSHIFT R9 BY 3;"), _l("R10 = R10 + R9;"), _st("ACON", "R10"),
        _li("R9", 0), _st("AJ", "R9"),
        # area AJ: I2 = its pair; past A: zeroed
        _call("x_aent", "x_aj"),
        _ld("R10", "AN"), _l("COMP(R9, R10);"), _j("IF LT", "x_aj1"),
        _li("R10", 0), _l("DM(0, I2) = R10;"), _l("DM(1, I2) = R10;"), _l("DM(2, I2) = R10;"), _l("DM(3, I2) = R10;"),
        _j("", "x_anext"),
        # R15 = its word 0, R14 = its room (size rounded to 1 << align, x VOICES with PERVOICE)
        _ld("R10", "APR", "x_aj1"), _l("R9 = LSHIFT R9 BY 3;"), _l("R10 = R10 + R9;"), _l("I0 = R10;"),
        _l("R15 = DM(0, I0);"), _l("R14 = DM(1, I0);"), _li("R10", RL.KEY_MASK), _l("R12 = R15 AND R10;"),
        _call("x_alog"), _li("R10", 1), _l("R10 = LSHIFT R10 BY R11;"), _l("R10 = R10 - 1;"),
        _l("R14 = R14 + R10;"), _l("R10 = NOT R10;"), _l("R14 = R14 AND R10;"),
        _li("R10", RL.F_PERVOICE << RL.FLAGS_SHIFT), _l("R10 = R15 AND R10;"), _j("IF EQ", "x_aj2"),
        _l(f"R14 = LSHIFT R14 BY {RL.VOICES.bit_length() - 1};"),
        # a const area: its bytes in the record (ACON), then ACON past them (rounded to a word)
        _l(f"R10 = LSHIFT R15 BY {-RL.KIND_SHIFT};", "x_aj2"), _li("R11", RL.A_CONST), _l("COMP(R10, R11);"), _j("IF NE", "x_aj3"),
        _ld("R13", "ACON"), _l("R10 = DM(1, I0);"), _li("R11", 3), _l("R10 = R10 + R11;"), _l("R11 = NOT R11;"),
        _l("R10 = R10 AND R11;"), _l("R10 = R10 + R13;"), _st("ACON", "R10"), _l("R14 = R14 + R13;"),
        _j("", "x_aset"),
        # any other: its AREA op's place, on its alignment
        _l("R13 = DM(0, I2);", "x_aj3"), _l("R13 = PASS R13;"), _j("IF EQ", "x_abad"),
        _call("x_alog"), _li("R10", 1), _l("R10 = LSHIFT R10 BY R11;"), _l("R10 = R10 - 1;"),
        _l("R10 = R13 AND R10;"), _j("IF NE", "x_abad"),
        _l("R14 = R14 + R13;"),                                        # R14 = hi
        _call("x_inpool"), _l("R9 = PASS R9;"), _j("IF NE", "x_abad"),
        # clear of its own code
        _ld("R9", "CPLACE"), _l("COMP(R9, R14);"), _j("IF GE", "x_ac1"), _ld("R10", "POS"), _l("R9 = R9 + R10;"),
        _l("COMP(R9, R13);"), _j("IF GT", "x_abad"),
        # of every other slot not FREE: its code, its pairs; and of this slot's own pairs (an earlier area's, the others 0)
        _li("R9", lou.state_ddr(), "x_ac1"), _l("I0 = R9;"), _li("R11", 0),
        _l("R9 = DM(0, I0);", "x_as"), _l("R9 = PASS R9;"), _j("IF EQ", "x_asn"),
        _ld("R10", "CSLOT"), _l("COMP(R11, R10);"), _j("IF EQ", "x_asn"),
        _l("R9 = DM(2, I0);"), _l("COMP(R9, R14);"), _j("IF GE", "x_asp"), _l("R10 = DM(3, I0);"), _l("R9 = R9 + R10;"),
        _l("COMP(R9, R13);"), _j("IF GT", "x_aover"),
        _l("R9 = R11;", "x_asp"), _call("x_apair"),
        _call("x_ovl"), _l("R9 = PASS R9;"), _j("IF NE", "x_aover"),
        _l("R9 = I0;", "x_asn"), _li("R10", 4 * lou.SLOT_WORDS), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
        _l("R11 = R11 + 1;"), _li("R10", lou.SLOTS), _l("COMP(R11, R10);"), _j("IF LT", "x_as"),
        _ld("R9", "CSLOT"), _call("x_apair"),                          # this slot's own earlier pairs
        _call("x_ovl"), _l("R9 = PASS R9;"), _j("IF NE", "x_aover"),   # (its own: lamps.c gives a key once)
        # the pair: lo R13, hi R14
        _call("x_aent", "x_aok"),
        _l("DM(0, I2) = R13;", "x_aset"), _l("DM(1, I2) = R14;"), _l("DM(2, I2) = R12;"), _li("R9", 0),
        _l("DM(3, I2) = R9;"),
        _ld("R9", "AJ", "x_anext"), _l("R9 = R9 + 1;"), _st("AJ", "R9"), _li("R10", lou.AREA_MAX), _l("COMP(R9, R10);"),
        _j("IF LT", "x_aj"), _li("R9", 0), _st("AJ", "R9"), _l("RTS;"),     # (AJ 0 again: the clear step's)
        _li("R9", lou.W_AREA, "x_aover"), _l("RTS;"),
        _li("R9", lou.W_AREA, "x_abad"), _l("RTS;"),
        # x_alog: R11 = log2 of the alignment of word 0 R15. R10
        _l(f"R11 = LSHIFT R15 BY {-RL.ALIGN_SHIFT};", "x_alog"), _li("R10", 0xF), _l("R11 = R11 AND R10;"), _l("RTS;")]
    return p


def pool_table() -> list[tuple[int, int, int]]:
    """the pools x_inpool reads (ldr2's data, before the patch ranges: loader.x2_image): (mask, lo, hi) each, MASK a bit
    1 << (2 kind + fallback) for each kind that may lie there (with its fallback or without)"""
    from . import lou, reloc as RL

    def bit(kind: int, fb: int) -> int:
        return 1 << (2 * kind + fb)
    l2 = bit(RL.A_L2, 0) | bit(RL.A_L2, 1) | bit(RL.A_L1, 1)
    out = [(l2, lo, hi) for lo, hi in lou.pool_blocks()]
    out += [(bit(RL.A_DDR, 0) | bit(RL.A_DDR, 1) | bit(RL.A_L2, 1), lo, hi) for lo, hi in lou.DDR_POOL]
    out += [(bit(RL.A_L1, 0) | bit(RL.A_L1, 1), lo, hi) for lo, hi in lou.L1_POOL]
    for kind in (RL.A_L2, RL.A_DDR, RL.A_L1):           # the table says what _ranges says
        for fb in (0, 1):
            got = [(lo, hi) for m, lo, hi in out if m & bit(kind, fb)]
            assert sorted(got) == sorted(_ranges(kind, bool(fb))), (kind, fb)
    return out


def _x_inpool() -> list[Line]:
    """[R13, R14) inside one of the pools its kind and fallback allow (R15: its word 0; pool_table): R9 = 0, else 1.
    R9..R11, R15, I2"""
    from . import loader as LD, reloc as RL
    return [_l(f"R10 = LSHIFT R15 BY {-RL.KIND_SHIFT};", "x_inpool"), _l("R10 = R10 + R10;"),
            _li("R11", RL.F_FALLBACK << RL.FLAGS_SHIFT), _l("R11 = R15 AND R11;"), _j("IF EQ", "x_ip0"),
            _l("R10 = R10 + 1;"),
            _li("R11", 1, "x_ip0"), _l("R11 = LSHIFT R11 BY R10;"), _li("R10", LD.x2_pools_dm()), _l("I2 = R10;"),
            _li("R10", len(pool_table())),
            _l("R9 = DM(I2, M6);", "x_ipl"), _l("R9 = R9 AND R11;"), _j("IF EQ", "x_ips"),
            _l("R15 = DM(I2, M6);"), _l("R9 = DM(I2, M6);"), _l("COMP(R13, R15);"), _j("IF LT", "x_ipn"),
            _l("COMP(R14, R9);"), _j("IF LE", "x_ipok"), _j("", "x_ipn"),
            _l("R9 = DM(I2, M6);", "x_ips"), _l("R9 = DM(I2, M6);"),
            _l("R10 = R10 - 1;", "x_ipn"), _j("IF NE", "x_ipl"),
            _li("R9", 1), _l("RTS;"), _li("R9", 0, "x_ipok"), _l("RTS;")]


def _x_aent() -> list[Line]:
    """I2 = area AJ's entry of slot CSLOT; R9 = AJ. R10, R11"""
    return [_ld("R9", "CSLOT", "x_aent"), _call("x_apair"), _ld("R9", "AJ"), _l("R10 = LSHIFT R9 BY 4;"), _l("R11 = I2;"),
            _l("R11 = R11 + R10;"), _l("I2 = R11;"), _l("RTS;")]


def _x_aclr() -> list[Line]:
    """one clear step: up to CHUNK words of area AJ from word POS (an area const or NOZERO skipped); R10 = 1 when every
    area is clear (AJ, POS 0 again), else 0. R9..R15, I0, I2"""
    from . import loader as LD, lou, reloc as RL
    return [_ld("R9", "AJ", "x_aclr"), _ld("R10", "AN"), _l("COMP(R9, R10);"), _j("IF LT", "x_acl1"),
            _li("R9", 0), _st("AJ", "R9"), _st("POS", "R9"), _li("R10", 1), _l("RTS;"),
            _ld("R10", "APR", "x_acl1"), _l("R11 = LSHIFT R9 BY 3;"), _l("R10 = R10 + R11;"), _l("I0 = R10;"),
            _l("R15 = DM(0, I0);"), _l(f"R10 = LSHIFT R15 BY {-RL.KIND_SHIFT};"), _li("R11", RL.A_CONST),
            _l("COMP(R10, R11);"), _j("IF EQ", "x_acnx"), _li("R11", RL.F_NOZERO << RL.FLAGS_SHIFT),
            _l("R11 = R15 AND R11;"), _j("IF NE", "x_acnx"),
            _call("x_aent"),
            _l("R13 = DM(0, I2);"), _l("R14 = DM(1, I2);"), _l("R14 = R14 - R13;"), _l("R14 = LSHIFT R14 BY -2;"),
            _ld("R12", "POS"), _l("R11 = R14 - R12;"), _j("IF LE", "x_acnx"), _li("R10", LD.CHUNK),
            _l("R11 = MIN(R11, R10);"), _l("R10 = LSHIFT R12 BY 2;"), _l("R10 = R10 + R13;"), _l("I0 = R10;"),
            _l("R12 = R12 + R11;"), _st("POS", "R12"), _li("R10", 0),
            _l("DM(I0, M6) = R10;", "x_acz"), _l("R11 = R11 - 1;"), _j("IF NE", "x_acz"), _li("R10", 0), _l("RTS;"),
            _ld("R9", "AJ", "x_acnx"), _l("R9 = R9 + 1;"), _st("AJ", "R9"), _li("R9", 0), _st("POS", "R9"),
            _li("R10", 0), _l("RTS;")]


def _x_drel() -> list[Line]:
    """data relocation R12 (bit 31: area j at bits 28-29, offset bits 0-27): R10 = 1 moved, 0 refused (x_no). The field is
    read and written by ldserve's x_fget, x_fput (both lanes). R9..R14, I2"""
    from . import reloc as RL
    return [_l(f"R9 = LSHIFT R12 BY {-RL.AREA_SHIFT};", "x_drel"), _li("R10", 3), _l("R13 = R9 AND R10;"),
            _ld("R10", "AN"), _l("COMP(R13, R10);"), _j("IF GE", "x_no"),
            _li("R10", RL.OFF_MASK), _l("R12 = R12 AND R10;"), _li("R10", 1), _l("R10 = R12 AND R10;"), _j("IF NE", "x_no"),
            _li("R10", 6), _l("R10 = R12 + R10;"), _ld("R11", "CN"), _l("R11 = LSHIFT R11 BY 2;"), _l("COMP(R10, R11);"),
            _j("IF GT", "x_no"),
            # R14 = the area's lo, R11 = its room; R13 = the link j's address
            _ld("R9", "CSLOT"), _call("x_apair"), _l("R10 = LSHIFT R13 BY 4;"), _l("R11 = I2;"), _l("R11 = R11 + R10;"),
            _l("I2 = R11;"), _l("R14 = DM(0, I2);"), _l("R11 = DM(1, I2);"), _l("R11 = R11 - R14;"),
            _l("R13 = LSHIFT R13 BY 24;"), _li("R10", RL.AREA_LINK0), _l("R13 = R13 + R10;"),
            # the field: its instruction at CPLACE + offset (even); inside [R13, R13 + R11): moved to R14 + (R9 - R13)
            _ld("R10", "CPLACE"), _l("R12 = R12 + R10;"), _call("x_fget"),
            _l("R9 = R9 - R13;"), _j("IF LT", "x_no"), _l("COMP(R9, R11);"), _j("IF GE", "x_no"),
            _l("R9 = R9 + R14;"), _j("", "x_fput")]


def _x_croom() -> list[Line]:
    """LOAD's code [R13, R13 + POS) clear of every area of every slot not FREE: R9 = 0, else W_OVER. R9..R11, R14, I0, I2;
    R12, R13, R15 kept (through AN, ACON)"""
    from . import lou
    return [_st("AN", "R12", "x_croom"), _st("ACON", "R15"), _li("R12", 0),     # (AN, ACON: x_areas sets them later)
            _ld("R14", "POS"), _l("R14 = R14 + R13;"), _li("R9", lou.state_ddr()), _l("I0 = R9;"),
            _li("R11", 0),
            _l("R9 = DM(0, I0);", "x_cr1"), _l("R9 = PASS R9;"), _j("IF EQ", "x_crn"), _l("R9 = R11;"), _call("x_apair"),
            _call("x_ovl"), _l("R9 = PASS R9;"), _j("IF NE", "x_crov"),
            _l("R9 = I0;", "x_crn"), _li("R10", 4 * lou.SLOT_WORDS), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
            _l("R11 = R11 + 1;"), _li("R10", lou.SLOTS), _l("COMP(R11, R10);"), _j("IF LT", "x_cr1"),
            _li("R9", 0), _j("", "x_crx"),
            _li("R9", lou.W_OVER, "x_crov"),
            _ld("R12", "AN", "x_crx"), _ld("R15", "ACON"), _l("RTS;")]


def x2_lines() -> list[Line]:
    return (_x_azero() + _x_apair() + _x_aop() + _x_areas() + _x_inpool() + _x_aclr() + _x_drel() + _x_croom() + _x_ovl() + _x_aent())
