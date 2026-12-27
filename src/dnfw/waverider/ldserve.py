"""2.0 load on use, the DSP's half (docs/design/dsp-load/plugins.md 10.3; dnfw.waverider.lou has the formats): wr_ld's
unit index at power-on and its serving, one step a block, emitted into ldr.asm by dnfw.waverider.loader.program, and its
subroutines in ldr2.asm (X2: at the start of the pool's block A, lou.GROW bytes the main session gave the loader on
2026-12-14; a jump table first, so ldr.asm calls them at fixed addresses).

  index    (ST 2) one unit a block: zero words before it skipped (at most 7: its header on 32 B), its header checked (magic,
           code words, patches, relocations, its code on 32 B, its link place inside the VISA pool), its record's address
           into the unit index (DDR, lou.UIDX_OFF); a header that does not check refuses the library (ST 6). Then (ready)
           the slots FREE, the serving words zero, a request of the boot before dropped, ldr2 copied from the tables to
           block A and summed (ST 8 if not), the cache steps once (ldr2 fetched as written; the library's lines out of the
           D-cache: MDMA1 reads DDR) and ST 5
  serving  (ST 5) a step a block, PH:
             0 idle     a request page whose seq is not DONE: checked whole (magic, ops, sum), TAKEN, op 0
             1 op       the next op, or DONE. LOAD: the slot FREE, the unit indexed and in no other slot, its genie of a type
                        this base knows, the place on 0x100 and its span inside ONE pool block, clear of every slot not
                        FREE, MDMA1 neither enabled nor running -> LOADING, MDMA1 started. UNLOAD: the slot LIVE, no
                        sounding voice slot's type (PERC's TYPES_OFF, the slot not resting: RESTS_OFF) and no insert
                        record's type (inserts.program TABLE) its genie's ->
                        every patched byte back, the cache steps, RETIRED (FREE at the next block)
             2 dma      one look at MDMA1's STAT: an error, or DMA_BLOCKS blocks: refused; done: the cache steps (no stale
                        line of the place is read)
             3 verify   the place's sum, CHUNK words a block, against the record's
             4 reloc    the code's relocations, RCHUNK a block: each field inside the unit at its link place, the move added
             5 patch    every patch inside a dispatch table, the old words saved in the slot, written; the patched JUMPs
                        relocated (a failure: every word back, refused); the cache steps; LIVE
           A refusal: REFUSED bit j (op j), WHY (the first), the slot FREE. Only the slot and its patches change.
  measured (the DN2, 2026-12-14: the limit is set from these): LMAX / LLAST (wr_ld's cycles in a block with work) and the
           most cycles from MARK0 to the end of our voices in idle, busy and cold blocks (dnfw.waverider.loader LOU_WORDS)
"""
from __future__ import annotations

Line = tuple

# ldr2's subroutines, in its jump table's order (each called at x2_sw() + 3 k)
X2 = ("x_slot", "x_l1chk", "x_cache", "x_sm", "x_bit", "x_unpatch", "x_relp", "x_rptr", "x_rel", "x_inuse", "x_key",
      "x_room", "x_dmabusy", "x_dmago", "x_patch", "x_trel",
      "x_meas", "x_azero", "x_aop", "x_areas", "x_aclr", "x_drel", "x_croom")     # (plugins.md 10.9: ldareas.NAMES)


def x2_sw() -> int:
    from . import lou
    return 0xB80000 + (lou.POOL_A[0] - 0x20000000) // 2


def _x(name: str, label: str | None = None) -> Line:
    """CALL ldr2's NAME (through its jump table)"""
    return (label, f"CALL {x2_sw() + 3 * X2.index(name):#x};", None)


def _l(text: str, label: str | None = None, target: str | None = None) -> Line:
    return (label, text, target)


def _lab(label: str, line: Line) -> Line:
    return (label, line[1], line[2])


def _j(cond: str, target: str, label: str | None = None) -> Line:
    return (label, f"{cond + ' ' if cond else ''}JUMP {{t}};", target)


def _call(target: str, label: str | None = None) -> Line:
    return (label, "CALL {t};", target)


def _ld(reg: str, key: str, label: str | None = None) -> Line:
    from . import loader as LD
    return (label, f"{reg} = {LD.ref(LD.S[key])};", None)


def _st(key: str, reg: str, label: str | None = None) -> Line:
    from . import loader as LD
    return (label, f"{LD.ref(LD.S[key])} = {reg};", None)


def _li(reg: str, value: int, label: str | None = None) -> Line:
    return (label, f"{reg} = {value & 0xFFFFFFFF:#x};", None)


def _inc(key: str, label: str | None = None) -> list[Line]:
    return [_ld("R9", key, label), _l("R9 = R9 + 1;"), _st(key, "R9")]


def _refuse(code: int, loading: bool = False) -> list[Line]:
    return [_li("R9", code), _j("", "sv_lrefuse" if loading else "sv_refuse")]


def _bit_or(key: str) -> list[Line]:
    """KEY |= 1 << CSLOT. R9, R10"""
    return [_x("x_bit"), _ld("R9", key), _l("R9 = R9 OR R10;"), _st(key, "R9")]


def _bit_clear(key: str) -> list[Line]:
    """KEY &= ~(1 << CSLOT). R9, R10"""
    return [_x("x_bit"), _l("R10 = NOT R10;"), _ld("R9", key), _l("R9 = R9 AND R10;"), _st(key, "R9")]


# -- the unit index (ST 2) and ready, in ldr ------------------------------------------------------------------------------

def index_program(lib: int) -> list[Line]:
    """ld_unit (ST 2) and ld_ready. LIB: the library's DDR address. A header that does not check: JUMP ld_badlib"""
    from . import loader as LD, lou, reloc
    bad = "ld_badlib"
    p = [_ld("R9", "K", "ld_unit"), _l(f"R10 = DM({lib + 8:#x});"), _l("COMP(R9, R10);"), _j("IF GE", "ld_ready"),
         _l(f"R12 = DM({lib + 12:#x});"), _li("R13", 0),
         # the zero words before the record (its header on 32 B): at most 7
         _ld("R11", "CUR", "ix_pad"), _li("R10", LD.UNIT_HDR), _l("R11 = R11 + R10;"), _l("COMP(R11, R12);"), _j("IF GT", bad),
         _call("ld_hdr"), _l("R9 = DM(0, I4);"), _l("R9 = PASS R9;"), _j("IF NE", "ix_hdr"),
         *_inc("CUR"), _l("R13 = R13 + 1;"), _li("R10", 7), _l("COMP(R13, R10);"), _j("IF GT", bad), _j("", "ix_pad"),
         _li("R10", LD.UNIT_MAGIC, "ix_hdr"), _l("COMP(R9, R10);"), _j("IF NE", bad),
         _l("R9 = I4;"), _li("R10", LD.PAD_ALIGN - 1), _l("R9 = R9 AND R10;"), _j("IF NE", bad),
         _l("R13 = DM(3, I4);"), _l("R13 = PASS R13;"), _j("IF LE", bad),                       # 0 < n <= the VISA pool's
         _li("R10", LD.POOL_BYTES // 4), _l("COMP(R13, R10);"), _j("IF GT", bad),
         _l("R14 = DM(4, I4);"), _l("R14 = PASS R14;"), _j("IF LT", bad),                       # 0 <= p <= MAX_PATCHES
         _li("R10", min(LD.MAX_PATCHES, lou.SAVED_MAX)), _l("COMP(R14, R10);"), _j("IF GT", bad),
         _l("R15 = DM(6, I4);"), _l("R15 = PASS R15;"), _j("IF LT", bad),                       # 0 <= r <= RELOC_MAX
         _li("R10", reloc.RELOC_MAX), _l("COMP(R15, R10);"), _j("IF GT", bad),
         _l("R9 = DM(2, I4);"), _li("R10", LD.POOL_DM), _l("R11 = R9 - R10;"), _j("IF LT", bad),   # its link place
         _li("R10", 3), _l("R10 = R11 AND R10;"), _j("IF NE", bad),
         _l("R10 = LSHIFT R13 BY 2;"), _l("R11 = R11 + R10;"), _li("R10", LD.POOL_BYTES), _l("COMP(R11, R10);"),
         _j("IF GT", bad),
         _l("R10 = R14 + R14;"), _l("R10 = R10 + R14;"), _l("R10 = R10 + R13;"), _l("R10 = R10 + R15;"),
         _li("R9", LD.UNIT_HDR), _l("R10 = R10 + R9;"),                                         # its words
         # (plugins.md 10.9) and the words after its relocations: header word 7 >> 8 (its areas; lamps.c checked them)
         _l("R9 = DM(7, I4);"), _l("R9 = LSHIFT R9 BY -8;"), _l("R10 = R10 + R9;"),
         _ld("R11", "CUR"), _l("R11 = R11 + R10;"), _l("COMP(R11, R12);"), _j("IF GT", bad), _st("CUR", "R11"),
         _ld("R9", "K"), _l("R9 = LSHIFT R9 BY 2;"), _li("R10", lou.uidx_ddr()), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
         _l("R9 = I4;"), _l("DM(0, I0) = R9;"),
         *_inc("K"), _j("", "ld_out")]
    # ready: the slots FREE, the serving words zero, a stale request dropped, ldr2 in place, the cache steps, ST 5
    lou_w = [LD.S[n] for n in LD.LOU_WORDS]
    assert lou_w == list(range(lou_w[0], lou_w[0] + 4 * len(lou_w), 4))
    x2 = LD._words(LD.x2_image())
    l1 = LD._words(LD.l1_image())
    p += [_li("R9", 0, "ld_ready"), _li("R10", lou.state_ddr()), _l("I0 = R10;"), _li("R11", lou.SLOTS),
          _li("R12", 4 * lou.SLOT_WORDS),
          _l("DM(0, I0) = R9;", "ix_z"), _l("DM(7, I0) = R9;"), _l("R10 = R10 + R12;"), _l("I0 = R10;"), _l("R11 = R11 - 1;"), _j("IF NE", "ix_z"),
          _li("R10", lou_w[0]), _l("I0 = R10;"), _li("R11", len(lou_w)),
          _l("DM(I0, M6) = R9;", "ix_w"), _l("R11 = R11 - 1;"), _j("IF NE", "ix_w"),
          _st("LIVE", "R9"), _st("REFUSED", "R9"),
          _l(f"DM({lou.req_ddr() + 4:#x}) = R9;"),                              # a request of the boot before: never served
          _li("R9", LD.x2_ddr()), _l("I0 = R9;"), _li("R9", lou.POOL_A[0]), _l("I1 = R9;"), _li("R11", len(x2)),
          _l("R9 = DM(I0, M6);", "ix_c"), _l("DM(I1, M6) = R9;"), _l("R11 = R11 - 1;"), _j("IF NE", "ix_c"),
          _li("R9", lou.POOL_A[0]), _l("I0 = R9;"), _li("R11", len(x2)), _li("R10", 0), _call("ld_sm"),
          _li("R9", LD.sum_words(x2)), _l("COMP(R9, R10);"), _j("IF NE", "ix_x2bad"),
          _li("R9", LD.X_DM), _l("I0 = R9;"), _li("R11", len(l1)), _li("R10", 0), _call("ld_sm"),
          _st("L1SUM", "R10"), _li("R9", LD.sum_words(l1)), _l("COMP(R9, R10);"), _j("IF NE", "ld_l1bad"),
          _l(f"CALL {LD.X_SW:#x};"), *_inc("INV"),
          _li("R9", LD.ST_TABS), _st("ST", "R9"), _j("", "ld_out"),      # (ldtables: stock's tables copied first)
          _li("R9", LD.ST_X2, "ix_x2bad"), _st("ST", "R9"), _j("", "ld_out"),
          _li("R9", LD.ST_L1, "ld_l1bad"), _st("ST", "R9"), _j("", "ld_out")]
    return p


# -- serving (ST 5), in ldr -----------------------------------------------------------------------------------------------

def _measure() -> list[Line]:
    """the block before this one: MARK0 .. OURS_END into SP_COLD (the block after the cache steps), SP_BUSY (loader work)
    or SP_IDLE; then FLP = FLC, FLC = 0, MKP = this block's MARK0. R9..R12"""
    from . import loader as LD
    from ..perc import guard as G
    return [_ld("R9", "MKP", "x_meas"), _l("R9 = PASS R9;"), _j("IF EQ", "sv_m1"),
            _l(f"R10 = DM({G.OURS_END:#x});"), _l("R10 = R10 - R9;"),
            _ld("R11", "FLP"), _li("R12", LD.FL_CACHE), _l("R11 = R11 AND R12;"), _j("IF NE", "sv_mcold"),
            _ld("R11", "FLC"), _li("R12", LD.FL_BUSY), _l("R11 = R11 AND R12;"), _j("IF NE", "sv_mbusy"),
            _ld("R11", "SP_IDLE"), _l("COMP(R10, R11);"), _j("IF LE", "sv_m1"), _st("SP_IDLE", "R10"), _j("", "sv_m1"),
            _ld("R11", "SP_BUSY", "sv_mbusy"), _l("COMP(R10, R11);"), _j("IF LE", "sv_m1"), _st("SP_BUSY", "R10"),
            _j("", "sv_m1"),
            _ld("R11", "NCOLD", "sv_mcold"), _l("R11 = R11 + 1;"), _st("NCOLD", "R11"),
            _ld("R11", "SP_COLD"), _l("COMP(R10, R11);"), _j("IF LE", "sv_m1"), _st("SP_COLD", "R10"),
            _l(f"R9 = DM({G.MARK0:#x});", "sv_m1"), _st("MKP", "R9"), _ld("R9", "FLC"), _st("FLP", "R9"),
            _li("R9", 0), _st("FLC", "R9"), _l("RTS;")]


def serve_program() -> list[Line]:
    """ld_serve: entered at ST 5 with R9..R15, I0, I1, I2, I4 free and M6 = 1; leaves by JUMP ld_out"""
    from . import loader as LD, lou
    p = [_x("x_meas", "ld_serve")]                                       # (in ldr2: wr_ld's room, 10.9)
    p += [_ld("R9", "RET"), _l("R9 = PASS R9;"), _j("IF EQ", "sv_disp"),           # a RETIRED slot: FREE now
          _l("R9 = R9 - 1;"), _x("x_slot"), _li("R10", lou.S_FREE), _l("DM(0, I4) = R10;"), _li("R10", 0),
          _st("RET", "R10"),
          _ld("R9", "PH", "sv_disp")]
    for ph, lab in enumerate(("sv_idle", "sv_op", "sv_dma", "sv_verify", "sv_reloc", "sv_patch", "sv_aclr")):
        p += [_li("R10", ph), _l("COMP(R9, R10);"), _j("IF EQ", lab)]
    p += [_j("", "ld_out")]
    # the end of a block with work: BUSY, wr_ld's cycles (LLAST, LMAX); the next op (in the next block)
    p += [_ld("R9", "FLC", "sv_work"), _li("R10", LD.FL_BUSY), _l("R9 = R9 OR R10;"), _st("FLC", "R9"),
          _l("R9 = EMUCLK;"), _ld("R10", "T0"), _l("R9 = R9 - R10;"), _st("LLAST", "R9"), _ld("R10", "LMAX"),
          _l("COMP(R9, R10);"), _j("IF LE", "ld_out"), _st("LMAX", "R9"), _j("", "ld_out"),
          *_inc("OPJ", "sv_next"), _li("R9", 1), _st("PH", "R9"), _j("", "sv_work")]
    p += _idle() + _op() + _load() + _unload() + _dma() + _verify() + _reloc() + _patch() + _aclr() + _refusals()
    return p


def _idle() -> list[Line]:
    from . import lou
    req = lou.req_ddr()
    return [_l(f"R9 = DM({req + 4:#x});", "sv_idle"), _l("R9 = PASS R9;"), _j("IF EQ", "ld_out"),
            _ld("R10", "DONE"), _l("COMP(R9, R10);"), _j("IF EQ", "ld_out"),
            _l("R12 = R9;"),
            _l(f"R10 = DM({req:#x});"), _li("R11", lou.REQ_MAGIC), _l("COMP(R10, R11);"), _j("IF NE", "sv_badreq"),
            _l(f"R13 = DM({req + 8:#x});"), _l("R13 = PASS R13;"), _j("IF LT", "sv_badreq"),
            _li("R10", lou.OPS_MAX), _l("COMP(R13, R10);"), _j("IF GT", "sv_badreq"),
            _li("R9", req), _l("I0 = R9;"), _li("R11", 3), _li("R10", lou.SEED), _call("ld_sm"),
            _l("R11 = R13 + R13;"), _j("IF EQ", "sv_sumd"),
            _li("R9", req + 4 * lou.HDR_WORDS), _l("I0 = R9;"), _call("ld_sm"),
            _l(f"R9 = DM({req + 12:#x});", "sv_sumd"), _l("COMP(R9, R10);"), _j("IF NE", "sv_badreq"),
            _st("TAKEN", "R12"), _st("M", "R13"), _li("R9", 0), _st("OPJ", "R9"), _st("REFUSED", "R9"), _st("WHY", "R9"),
            _x("x_azero"),                                   # (10.9) an AREA op of an earlier request is never used
            _li("R9", 1), _st("PH", "R9"), _j("", "sv_work"),
            _st("DONE", "R12", "sv_badreq"), _li("R9", -1), _st("REFUSED", "R9"),
            _li("R9", lou.W_REQ << 8), _st("WHY", "R9"), _j("", "sv_work")]


def _op() -> list[Line]:
    """the next op: its slot (CSLOT, I4), kind, unit (R12), place (R13); or the request DONE"""
    from . import lou
    return [_ld("R9", "OPJ", "sv_op"), _ld("R10", "M"), _l("COMP(R9, R10);"), _j("IF LT", "sv_op1"),
            _ld("R9", "TAKEN"), _st("DONE", "R9"), _li("R9", 0), _st("PH", "R9"), _j("", "sv_work"),
            _l("R10 = LSHIFT R9 BY 3;", "sv_op1"), _li("R11", lou.req_ddr() + 4 * lou.HDR_WORDS), _l("R10 = R10 + R11;"),
            _l("I0 = R10;"), _l("R12 = DM(0, I0);"), _l("R13 = DM(1, I0);"),
            _l("R14 = LSHIFT R12 BY -16;"), _li("R10", 0xFF), _l("R14 = R14 AND R10;"),
            _li("R10", lou.SLOTS), _l("COMP(R14, R10);"), _j("IF LT", "sv_op2"), *_refuse(lou.W_SLOT),
            _st("CSLOT", "R14", "sv_op2"),
            _l("R15 = LSHIFT R12 BY -24;"), _li("R10", 0xFFFF), _l("R12 = R12 AND R10;"),
            _l("R9 = R14;"), _x("x_slot"),
            _li("R10", lou.UNLOAD), _l("COMP(R15, R10);"), _j("IF EQ", "sv_unload"),
            _li("R10", lou.LOAD), _l("COMP(R15, R10);"), _j("IF EQ", "sv_load"),
            _li("R10", lou.AREA_OP), _l("COMP(R15, R10);"), _j("IF NE", "sv_op3"),
            _x("x_aop"), _l("R9 = PASS R9;"), _j("IF NE", "sv_refuse"), _j("", "sv_next"),   # (10.9) an area's place
            *[_lab("sv_op3", ln) if i == 0 else ln for i, ln in enumerate(_refuse(lou.W_KIND))]]


def _load() -> list[Line]:
    """LOAD unit R12 at place R13 into slot CSLOT (I4)"""
    from . import lou
    return [_l("R9 = DM(0, I4);", "sv_load"), _l("R9 = PASS R9;"), _j("IF EQ", "sv_ld1"), *_refuse(lou.W_BUSY),
            _ld("R10", "SEEN_UNITS", "sv_ld1"), _l("COMP(R12, R10);"), _j("IF LT", "sv_ld2"), *_refuse(lou.W_UNIT),
            _l("R9 = LSHIFT R12 BY 2;", "sv_ld2"), _li("R10", lou.uidx_ddr()), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
            _l("R9 = DM(0, I0);"), _st("CREC", "R9"), _l("I1 = R9;"), _l("R11 = DM(3, I1);"), _st("CN", "R11"),
            _l("R9 = DM(1, I1);"), _x("x_key"), _l("R15 = PASS R15;"), _j("IF NE", "sv_ld3"), *_refuse(lou.W_GENIE),
            # (CN again: x_key's x_live takes R11)
            _ld("R11", "CN", "sv_ld3"), _l("R10 = LSHIFT R11 BY 2;"), _li("R9", lou.SPAN_ALIGN - 1), _l("R10 = R10 + R9;"),
            _li("R9", -lou.SPAN_ALIGN), _l("R10 = R10 AND R9;"), _st("POS", "R10"),          # its span (POS until PH 3)
            _x("x_room"), _l("R9 = PASS R9;"), _j("IF NE", "sv_refuse"),
            _x("x_croom"), _l("R9 = PASS R9;"), _j("IF NE", "sv_refuse"),         # (10.9) clear of every slot's areas
            _x("x_dmabusy"), _l("R9 = PASS R9;"), _j("IF NE", "sv_refuse"),
            _st("CPLACE", "R13"),
            # the slot: LOADING, its unit, place, span, record, key, patches
            _li("R9", lou.S_LOADING), _l("DM(0, I4) = R9;"), _l("DM(1, I4) = R12;"), _l("DM(2, I4) = R13;"),
            _ld("R9", "POS"), _l("DM(3, I4) = R9;"), _ld("R9", "CREC"), _l("DM(4, I4) = R9;"), _l("DM(5, I4) = R15;"),
            _l("I1 = R9;"), _l("R9 = DM(4, I1);"), _l("DM(6, I4) = R9;"),
            *_bit_or("LOADING"),
            # (10.9) its areas, before anything of it is written: W_AREA refuses it (the slot FREE again)
            _ld("R9", "CREC"), _l("I1 = R9;"), _x("x_areas"), _l("R9 = PASS R9;"), _j("IF NE", "sv_lrefuse"),
            _ld("R13", "CPLACE"),
            _ld("R14", "CREC"), _li("R10", 4 * 8), _l("R14 = R14 + R10;"), _l("R15 = R13;"), _ld("R12", "POS"),
            _x("x_dmago"),
            _li("R9", 0), _st("WAITB", "R9"), _li("R9", 2), _st("PH", "R9"), _j("", "sv_work")]


def _unload() -> list[Line]:
    """UNLOAD slot CSLOT (I4): refused while in use, else every patched byte back, the cache steps, RETIRED"""
    from . import lou
    return [_l("R9 = DM(0, I4);", "sv_unload"), _li("R10", lou.S_LIVE), _l("COMP(R9, R10);"), _j("IF EQ", "sv_ul1"),
            *_refuse(lou.W_NOTLIVE),
            _l("R12 = DM(5, I4);", "sv_ul1"), _x("x_inuse"), _l("R10 = PASS R10;"), _j("IF EQ", "sv_ul2"),
            *_bit_or("INUSE"), *_refuse(lou.W_INUSE),
            _x("x_l1chk", "sv_ul2"), _l("R10 = PASS R10;"), _j("IF EQ", "ld_l1bad"),
            _x("x_unpatch"), _x("x_cache"),
            *_bit_clear("LIVE"), *_bit_clear("INUSE"),
            _ld("R9", "CSLOT"), _x("x_slot"), _li("R10", lou.S_RETIRED), _l("DM(0, I4) = R10;"),
            _li("R10", 0), _l("DM(7, I4) = R10;"),
            _l("R9 = R9 + 1;"), _st("RET", "R9"), _j("", "sv_next")]


def _dma() -> list[Line]:
    from . import lou, mdma
    return [_l(f"R9 = DM({mdma.reg(mdma.DST_CH, 'STAT'):#x});", "sv_dma"), _li("R10", mdma.STAT_IRQERR),
            _l("R10 = R9 AND R10;"), _j("IF NE", "sv_dmaerr"),
            _li("R10", mdma.STAT_RUN), _l("R10 = R9 AND R10;"), _j("IF EQ", "sv_dmadone"),
            *_inc("WAITB"), _li("R10", lou.DMA_BLOCKS), _l("COMP(R9, R10);"), _j("IF LT", "sv_work"),
            *_refuse(lou.W_DMATMO, loading=True),
            _li("R9", lou.W_DMAERR, "sv_dmaerr"), _j("", "sv_lrefuse"),
            _lab("sv_dmadone", mdma.off()[0]), *mdma.off()[1:],
            _x("x_cache"), _l("R10 = PASS R10;"), _j("IF EQ", "ld_l1bad"),
            _li("R9", 0), _st("POS", "R9"), _st("SUM", "R9"), _li("R9", 3), _st("PH", "R9"), _j("", "sv_work")]


def _verify() -> list[Line]:
    from . import loader as LD, lou
    return [_ld("R12", "CN", "sv_verify"), _ld("R13", "POS"), _l("R11 = R12 - R13;"), _li("R14", LD.CHUNK),
            _l("R11 = MIN(R11, R14);"),
            _l("R9 = LSHIFT R13 BY 2;"), _ld("R10", "CPLACE"), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
            _l("R13 = R13 + R11;"), _st("POS", "R13"), _ld("R10", "SUM"), _call("ld_sm"), _st("SUM", "R10"),
            _l("COMP(R13, R12);"), _j("IF LT", "sv_work"),
            _ld("R9", "CREC"), _l("I1 = R9;"), _l("R9 = DM(5, I1);"), _l("COMP(R9, R10);"), _j("IF EQ", "sv_vok"),
            *_refuse(lou.W_SUM, loading=True),
            _li("R9", 0, "sv_vok"), _st("POS", "R9"), _li("R9", 4), _st("PH", "R9"), _j("", "sv_work")]


def _reloc() -> list[Line]:
    """the code's relocations (a word below its code's bytes), RCHUNK a block (WAITB counts them)"""
    from . import lou
    return [_li("R9", 0, "sv_reloc"), _st("WAITB", "R9"), _x("x_relp"),
            _ld("R9", "POS", "sv_rl"), _l("R10 = DM(6, I1);"), _l("COMP(R9, R10);"), _j("IF GE", "sv_rdone"),
            _ld("R10", "WAITB"), _li("R11", lou.RCHUNK), _l("COMP(R10, R11);"), _j("IF GE", "sv_work"),
            _l("R10 = R10 + 1;"), _st("WAITB", "R10"),
            _x("x_rptr"), _l("R9 = R9 + 1;"), _st("POS", "R9"),
            _l("R12 = DM(0, I0);"), _l("R12 = PASS R12;"), _j("IF LT", "sv_rdat"),
            _ld("R10", "CN"), _l("R10 = LSHIFT R10 BY 2;"), _l("COMP(R12, R10);"), _j("IF GE", "sv_rl"),   # a table's: PH 5
            _li("R11", 1), _l("R11 = R12 AND R11;"), _j("IF NE", "sv_rbad"),
            _li("R11", 6), _l("R11 = R12 + R11;"), _l("COMP(R11, R10);"), _j("IF GT", "sv_rbad"),
            _ld("R11", "CPLACE"), _l("R12 = R12 + R11;"), _x("x_rel"), _l("R10 = PASS R10;"), _j("IF NE", "sv_rl"),
            _li("R9", lou.W_RELOC, "sv_rbad"), _j("", "sv_lrefuse"),
            # (10.9) a data relocation: into its area (x_drel takes R13, R14: the code's parameters again)
            _x("x_drel", "sv_rdat"), _l("R10 = PASS R10;"), _j("IF EQ", "sv_rbad"), _x("x_relp"), _j("", "sv_rl"),
            _li("R9", 0, "sv_rdone"), _st("POS", "R9"), _li("R9", 6), _st("PH", "R9"), _j("", "sv_work")]


def _aclr() -> list[Line]:
    """(10.9) PH 6: its areas cleared (not const, not NOZERO), CHUNK words a block; then PH 5 (the patches)"""
    return [_x("x_aclr", "sv_aclr"), _l("R10 = PASS R10;"), _j("IF EQ", "sv_work"),
            _li("R9", 5), _st("PH", "R9"), _j("", "sv_work")]


def _patch() -> list[Line]:
    """the patches checked, saved, written; the patched JUMPs relocated; the cache steps; LIVE"""
    from . import lou
    return [_x("x_l1chk", "sv_patch"), _l("R10 = PASS R10;"), _j("IF EQ", "ld_l1bad"),
            _ld("R9", "CSLOT"), _x("x_slot"), _x("x_patch"), _l("R10 = PASS R10;"), _j("IF NE", "sv_pt1"),
            *_refuse(lou.W_PATCH, loading=True),
            _x("x_trel", "sv_pt1"), _l("R10 = PASS R10;"), _j("IF NE", "sv_pt2"), *_refuse(lou.W_RELOC, loading=True),
            _x("x_cache", "sv_pt2"),
            _ld("R9", "CSLOT"), _x("x_slot"), _li("R10", lou.S_LIVE), _l("DM(0, I4) = R10;"),
            # (2.0 stage 2) word 7: the unit's part + 1 while LIVE (x_live)
            _l("R9 = DM(4, I4);"), _l("I0 = R9;"), _l("R9 = DM(1, I0);"), _l(f"R9 = LSHIFT R9 BY {-lou.PART_SHIFT};"),
            _l("R9 = R9 + 1;"), _l("DM(7, I4) = R9;"),
            *_bit_or("LIVE"), *_bit_clear("LOADING"), _j("", "sv_next")]


def _refusals() -> list[Line]:
    """sv_refuse: op OPJ refused (R9 its code): WHY (the first), REFUSED bit min(OPJ, 31), the next op. sv_lrefuse: the
    same for a LOADING slot: MDMA1 off, the slot FREE, LOADING bit clear"""
    from . import lou, mdma
    return [_ld("R10", "WHY", "sv_refuse"), _l("R10 = PASS R10;"), _j("IF NE", "sv_rf1"),
            _l("R9 = LSHIFT R9 BY 8;"), _ld("R10", "OPJ"), _l("R9 = R9 OR R10;"), _st("WHY", "R9"),
            _ld("R9", "OPJ", "sv_rf1"), _li("R10", 31), _l("R9 = MIN(R9, R10);"), _li("R10", 1),
            _l("R10 = LSHIFT R10 BY R9;"), _ld("R9", "REFUSED"), _l("R9 = R9 OR R10;"), _st("REFUSED", "R9"),
            _j("", "sv_next"),
            _l("R12 = R9;", "sv_lrefuse"), *mdma.off(), _ld("R9", "CSLOT"), _x("x_slot"),
            _li("R10", lou.S_FREE), _l("DM(0, I4) = R10;"), *_bit_clear("LOADING"), _l("R9 = R12;"), _j("", "sv_refuse")]


# -- ldr2: the subroutines (block A's first lou.GROW bytes) ---------------------------------------------------------------

def x2_program() -> list[Line]:
    """ldr2: a jump table (X2's order), then each subroutine (RTS); nothing in it names ldr's code. Called from wr_ld only
    (I3 = loader.I3_BASE: the words through it, loader.ref)"""
    p: list[Line] = [_j("", n) for n in X2]
    from . import ldareas
    assert X2[-len(ldareas.NAMES):] == ldareas.NAMES
    p += _x_small() + _x_reloc() + _x_inuse() + _x_key() + _x_room() + _x_dma() + _x_patch() + _measure()
    p += ldareas.x2_lines()
    return p


def _x_small() -> list[Line]:
    from . import loader as LD, lou
    l1 = LD._words(LD.l1_image())
    return [
        # I4 = slot R9's words in DDR. R10, R11
        _l("R10 = R9 + R9;", "x_slot"), _l("R10 = R10 + R9;"), _l("R10 = LSHIFT R10 BY 5;"), _li("R11", lou.state_ddr()),
        _l("R10 = R10 + R11;"), _l("I4 = R10;"), _l("RTS;"),
        # R10 += the R11 (> 0) words from I0. R9
        _l("R9 = DM(I0, M6);", "x_sm"), _l("R10 = R10 + R9;"), _l("R11 = R11 - 1;"), _j("IF NE", "x_sm"), _l("RTS;"),
        # R10 = 1 << CSLOT. R9
        _ld("R9", "CSLOT", "x_bit"), _li("R10", 1), _l("R10 = LSHIFT R10 BY R9;"), _l("RTS;"),
        # R10 = 1 when the L1 part (the cache steps) still sums as built, else 0 (L1SUM). R9..R11, I0
        _li("R9", LD.X_DM, "x_l1chk"), _l("I0 = R9;"), _li("R11", len(l1)), _li("R10", 0), _call("x_sm"),
        _st("L1SUM", "R10"), _li("R9", LD.sum_words(l1)), _l("COMP(R9, R10);"), _li("R10", 1), _j("IF EQ", "x_rts"),
        _li("R10", 0), _l("RTS;", "x_rts"),
        # the L1 part checked, then the cache steps, INV + 1, CACHE in this block's flags: R10 = 1; else R10 = 0. R9..R11, I0
        _call("x_l1chk", "x_cache"), _l("R10 = PASS R10;"), _j("IF EQ", "x_rts"),
        _l(f"CALL {LD.X_SW:#x};"), *_inc("INV"), _ld("R9", "FLC"), _li("R10", LD.FL_CACHE), _l("R9 = R9 OR R10;"),
        _st("FLC", "R9"), _li("R10", 1), _l("RTS;"),
        # I0 = R12 = slot I4's first patch (its record's code end), I1 = the words it saved, R14 = its patches. R9, R10
        _l("R9 = DM(4, I4);", "x_pats"), _l("I1 = R9;"), _l("R10 = DM(3, I1);"), _l("R10 = LSHIFT R10 BY 2;"),
        _li("R12", 4 * LD.UNIT_HDR), _l("R12 = R12 + R10;"), _l("R12 = R12 + R9;"), _l("R14 = DM(6, I4);"),
        _l("I0 = R12;"), _l("R9 = I4;"), _li("R10", 4 * lou.SAVED_AT), _l("R9 = R9 + R10;"), _l("I1 = R9;"), _l("RTS;"),
        # slot I4's patched words back (each patch's bytes from the word saved before it). R9, R10, R12..R14, I0..I2
        _call("x_pats", "x_unpatch"), _l("R14 = PASS R14;"), _j("IF EQ", "x_rts"),
        _l("R9 = DM(I0, M6);", "x_up"), _l("I2 = R9;"), _l("R10 = DM(I0, M6);"), _l("R13 = DM(I0, M6);"),
        _l("R9 = DM(0, I2);"), _l("R9 = R9 AND R10;"), _l("R10 = NOT R10;"), _l("R13 = DM(I1, M6);"),
        _l("R13 = R13 AND R10;"), _l("R9 = R9 OR R13;"), _l("DM(0, I2) = R9;"), _l("R14 = R14 - 1;"), _j("IF NE", "x_up"),
        _l("RTS;"),
        # R10 = 1 if the word R9 is inside one of the dispatch tables (whole words), else 0: the ranges [lo, hi) are data
        # words at the end of ldr2's room (loader.x2_ranges_dm, x2_image), one loop for all of them (2.0 stage 2: an
        # unrolled test a range grew ldr2 by 36 B each genie range). R11, I2
        # (stage 4 family 6: ldr2's room) x_tin: the same for the whole word that holds DM byte R12 + R9 (x_trel's two)
        _l("R9 = R12 + R9;", "x_tin"), _li("R10", -4), _l("R9 = R9 AND R10;"),
        _li("R10", 3, "x_inrange"), _l("R10 = R9 AND R10;"), _j("IF NE", "x_no"),
        _li("R10", LD.x2_ranges_dm()), _l("I2 = R10;"), _li("R11", len(LD.x2_ranges())),
        _l("R10 = DM(I2, M6);", "x_rl"), _l("COMP(R9, R10);"), _j("IF LT", "x_rs"),
        _l("R10 = DM(I2, M6);"), _l("COMP(R9, R10);"), _j("IF LT", "x_yes"), _j("", "x_rd"),
        _l("R10 = DM(I2, M6);", "x_rs"),
        _l("R11 = R11 - 1;", "x_rd"), _j("IF NE", "x_rl"),
        _li("R10", 0, "x_no"), _l("RTS;"), _li("R10", 1, "x_yes"), _l("RTS;")]


def _x_reloc() -> list[Line]:
    from . import loader as LD, reloc
    return [
        # the relocation parameters (reloc.place_record's check: lo - 1 <= v <= lo + 2 n): R13 = lo - 2, R14 = lo + 2 n,
        # R15 = the move to the L2 place; I1 = the record. R9..R11
        _ld("R9", "CREC", "x_relp"), _l("I1 = R9;"), _l("R9 = DM(2, I1);"), _li("R10", reloc.VISA_DM),
        _l("R9 = R9 - R10;"), _l("R9 = LSHIFT R9 BY -1;"), _li("R10", reloc.VISA_SW), _l("R9 = R9 + R10;"),
        _ld("R11", "CN"), _l("R11 = R11 + R11;"), _l("R14 = R9 + R11;"),
        _ld("R10", "CPLACE"), _li("R11", reloc.L2_DM), _l("R10 = R10 - R11;"), _l("R10 = LSHIFT R10 BY -1;"),
        _li("R11", reloc.L2_SW), _l("R10 = R10 + R11;"), _l("R15 = R10 - R9;"), _l("R13 = R9 - 1;"), _l("R13 = R13 - 1;"),
        _l("RTS;"),
        # I0 = the address of relocation R9 of the record I1 (after its header, code and patches). R10, R11
        _l("R10 = DM(4, I1);", "x_rptr"), _l("R11 = R10 + R10;"), _l("R10 = R11 + R10;"), _ld("R11", "CN"),
        _l("R10 = R10 + R11;"), _li("R11", LD.UNIT_HDR), _l("R10 = R10 + R11;"), _l("R10 = R10 + R9;"),
        _l("R10 = LSHIFT R10 BY 2;"), _l("R11 = I1;"), _l("R10 = R10 + R11;"), _l("I0 = R10;"), _l("RTS;"),
        # the 24-bit field of the 48-bit instruction at DM byte R12 (even): bytes R12+4, +5 (bits 0-15) and +2 (16-23),
        # inside (R13, R14], moved by R15 (a table's JUMP: after its patch wrote it, the patch's byte there: the ColdFire's
        # dry run, lamps.c, checked each lands in a patch's own byte, reloc._patch_lane). R10 = 1 done, 0 refused (nothing
        # written). R9, R11, I2; R12..R15 kept. (The sum R9 + R15 keeps bits 24-31: the moved field is inside 24 bits)
        _call("x_fget", "x_rel"), _li("R10", 0xFFFFFF), _l("R11 = R9 AND R10;"),
        _l("COMP(R11, R13);"), _j("IF LE", "x_no"), _l("COMP(R11, R14);"), _j("IF GT", "x_no"),
        _l("R9 = R9 + R15;"),
        # (2026-12-18, ldr2's room: one copy for x_rel and ldareas x_drel, both lanes) x_fput: R9 into the 32-bit field
        # (reloc.FIELD32: bytes +4, +5, +2, +3) of the 48-bit instruction at DM byte R12 (even), I2 as x_fget left it;
        # R10 = 1. R9..R11
        _call("x_rot", "x_fput"), _li("R10", 2), _l("R10 = R12 AND R10;"), _j("IF NE", "x_fp1"),
        _l("R10 = DM(0, I2);"), _li("R11", 0xFFFF), _l("R10 = R10 AND R11;"), _l("R11 = LSHIFT R9 BY 16;"),
        _l("R10 = R10 OR R11;"), _l("DM(0, I2) = R10;"),
        _l("R10 = DM(1, I2);"), _li("R11", 0xFFFF0000), _l("R10 = R10 AND R11;"), _l("R9 = LSHIFT R9 BY -16;"),
        _l("R9 = R9 OR R10;"), _l("DM(1, I2) = R9;"), _j("", "x_yes"),
        _l("DM(0, I2) = R9;", "x_fp1"), _j("", "x_yes"),
        # x_fget: R9 = that 32-bit field; I2 = the word its bytes start in. R10
        _li("R10", 2, "x_fget"), _l("R10 = R12 AND R10;"), _j("IF NE", "x_fg1"),
        _l("I2 = R12;"), _l("R9 = DM(0, I2);"), _l("R9 = LSHIFT R9 BY -16;"), _l("R10 = DM(1, I2);"),
        _l("R10 = LSHIFT R10 BY 16;"), _l("R9 = R9 OR R10;"), _j("", "x_rot"),
        _l("R10 = R12 + R10;", "x_fg1"), _l("I2 = R10;"), _l("R9 = DM(0, I2);"),
        # x_rot: R9's halves exchanged. R10
        _l("R10 = LSHIFT R9 BY 16;", "x_rot"), _l("R9 = LSHIFT R9 BY -16;"), _l("R9 = R9 OR R10;"), _l("RTS;")]
        # (the 2.0 + effects merge, ldr2's room: 20 B short) a refusal returns through x_inrange's x_no (R10 = 0, RTS)


def rests_back() -> int:
    """(x_inuse) the word offset from a slot's TYPES_OFF word (I0, x_at's) to the same slot's RESTS_OFF word (PERC's
    mnm_ages: its quiet blocks in a row)"""
    from ..perc import program as PP
    return (PP.RESTS_OFF - PP.TYPES_OFF) // 4


def walk_mask() -> int:
    """(x_inuse) the RIFT walk's types, four a bit: bit 31 - type // 4, so a shift left by type // 4 makes it the sign"""
    from ..rift import walk as RW
    fours = {t // 4 for t in RW.ENTRY_TYPES}
    assert {4 * f + k for f in fours for k in range(4)} == set(RW.ENTRY_TYPES)
    return sum(1 << (31 - f) for f in fours)


INUSE_LEVEL = 0x37800000                    # 2^-16 (-96 dB, PERC's MNM_QUIET_LEVEL) as a float's bits


def send_words() -> tuple[tuple[int, int], ...]:
    """(x_inuse) the send effects' (key, DM address of the word that is not 0 while the send runs ours): FDN8's and XDLY's
    `cur` (the type that ran last: the bus pass puts the send's back after an instance), JUNO's last TYPE run (jsend)"""
    from . import lou
    from ..fdn8 import program as FP
    from ..inserts import design as D
    from ..xdly import program as XP
    return ((lou.INS_KEY + D.FDN8, FP.C["cur"]), (lou.INS_KEY + D.XDLY, XP.C["cur"]),
            (lou.INS_KEY + D.JUNO, D.JS_STATE + 4 * 6))


def _alias() -> list[Line]:
    """(2.1, the dt2 lamp: dnfw.sampler.dt2lamp) the type alias in x_inuse: a slot's type R9 that counts as the sample
    engines' key (dt2lamp.alias: 9-13, 17) becomes it (dt2lamp.KEY_TYPE, 8), so the one genie of the seven types is in
    use while any of them sounds. dt2lamp.alias_mask's bit 31 - t: a shift left by the type makes it the sign (a type
    of 32 or more, or under 0, shifts no bit of the mask there). Its jump lands on the compare after it (x_ua). R10"""
    from ..sampler import dt2lamp
    mask = dt2lamp.alias_mask()
    if not mask:
        return []
    assert not mask & 1 << 31 and dt2lamp.KEY_TYPE not in dt2lamp.alias()
    return [_li("R10", mask), _l("R10 = LSHIFT R10 BY R9;"), _l("R10 = PASS R10;"), _j("IF GE", "x_ua"),
            _li("R9", dt2lamp.KEY_TYPE)]


def _x_inuse() -> list[Line]:
    """R10 = 1 when key R12 is in use: a machine genie's (its type): a voice slot SOUNDING it: its type last block (PERC's
    TYPES_OFF) the genie's AND not resting (RESTS_OFF under MNM_REST_AT: PERC renders a resting voice no more, its
    note's sound died away after the AMP; finding D, the User's "silent voices let go", 2026-12-14); an insert genie's
    (INS_KEY + type): an insert record's type (inserts.design TABLE). (2.0 stage 2) And any genie while a later part of
    it is LIVE (x_live: MACHINEDRUM's events unit stays while its render unit runs).
    (2026-12-18) An insert key also while the send runs it (send_words). A filter key (FILT_KEY + type, F2_KEY): a voice
    slot that runs it as its filter 1 (a2f's TAG, the model + 1) or as its FILTER 2 (the slot's TYPE, f2's words) AND
    sounds: a sample of its last block (the chain's buffer, after the AMP) at INUSE_LEVEL or over (lou.filter_in_use).
    (2026-12-18) A RIFT genie's or a wide machine's (the RIFT walk's types): a voice slot of its type that sounds, by
    the same sample test: PERC counts no rests for them, RESTS_OFF keeps the slot's last machine's (lou.walk_in_use).
    R9..R15 (a filter's: R12 too), I0"""
    from . import lou
    from ..engines.analog2.filters import program as AP
    from ..filter2 import design as F2
    from ..inserts import design as D
    from ..perc import program as PP
    sends: list[Line] = []
    for key, at in send_words():
        sends += [_li("R9", at), _li("R10", key), _l("COMP(R12, R10);"), _j("IF EQ", "x_us")]
    assert AP.TYPE0 == 7 and 4 * AP.SLOT_WORDS == 64 and F2.N_TYPES <= 16
    # (the tables' room, ldtables) stock's tables may always go: their key is a type no machine has
    assert lou.TAB_KEY < lou.INS_KEY and not walk_mask() << lou.TAB_KEY // 4 & 1 << 31
    return [_l("R15 = R12;", "x_inuse"), _l("R10 = DM(7, I4);"), _call("x_live"), _l("R10 = PASS R10;"),
            _j("IF NE", "x_rts"),                       # (2.0 stage 2) a later part of its genie LIVE: in use
            _li("R10", lou.INS_KEY), _l("COMP(R12, R10);"), _j("IF GE", "x_uins"),
            # a machine genie's: R13 = its type, R14 = 0 (the slots' machine types are what is compared)
            _l("R13 = PASS R12;"), _li("R14", 0), _j("", "x_uf0"),
            _l("R13 = R12 - R10;", "x_uins"), _li("R10", lou.FILT_KEY - lou.INS_KEY), _l("R11 = R13 - R10;"),
            _j("IF GE", "x_uf"),
            *sends, _j("", "x_ut"),
            _l("I0 = R9;", "x_us"), _l("R9 = DM(0, I0);"), _l("R9 = PASS R9;"), _j("IF NE", "x_yes"),
            _li("R9", D.TABLE, "x_ut"), _l("I0 = R9;"), _li("R11", D.RECORDS),
            _l("R9 = DM(0, I0);", "x_ui"), _li("R10", (1 << D.TYPE_BITS) - 1), _l("R10 = R9 AND R10;"),
            _j("IF NE", "x_ui1"), _l("R9 = PASS R9;"), _j("IF EQ", "x_ui1"),
            _l(f"R10 = LSHIFT R9 BY {-D.TYPE_BITS};"), _li("R9", D.EXT_BASE), _l("R10 = R10 + R9;"),
            _l("COMP(R10, R13);", "x_ui1"), _j("IF EQ", "x_yes"),
            _l("R9 = I0;"), _li("R10", 4 * D.FIELDS), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
            _l("R11 = R11 - 1;"), _j("IF NE", "x_ui"), _j("", "x_no"),
            # a filter's: R13 = the filter type (FILTER 2's key: 1, any TYPE but OFF, R14 its cap), R11 = the slot, 15..0
            _l("R13 = PASS R11;", "x_uf"), _li("R14", 15), _li("R10", lou.F2_KEY - lou.FILT_KEY), _l("COMP(R13, R10);"),
            _j("IF NE", "x_uf0"), _li("R13", 1), _li("R14", 1),
            _li("R11", 15, "x_uf0"), _li("R12", 0x7FFFFFFF),
            _l("R14 = PASS R14;", "x_uf1"), _j("IF NE", "x_uf2"),
            _li("R10", PP.MNM_SCRATCH + PP.TYPES_OFF), _call("x_at4"), *_alias(), _l("COMP(R9, R13);", "x_ua" if _alias() else None),
            _j("IF NE", "x_ufn"),
            _li("R10", walk_mask()), _l("R9 = LSHIFT R13 BY -2;"), _l("R10 = LSHIFT R10 BY R9;"), _l("R10 = PASS R10;"),
            _j("IF LT", "x_ufs"),                       # the RIFT walk's type: by its sound
            _l(f"R9 = DM({rests_back()}, I0);"), _li("R10", PP.MNM_REST_AT), _l("COMP(R9, R10);"),
            _j("IF LT", "x_yes"), _j("", "x_ufn"),
            _l("R9 = LSHIFT R11 BY 6;", "x_uf2"), _li("R10", AP.STATE + 4 * AP.TAG), _call("x_at"), _li("R10", AP.TYPE0 - 1),
            _l("R9 = R9 + R10;"), _l("COMP(R9, R13);"), _j("IF EQ", "x_ufs"),          # (a TAG of 0: type 6, no model's)
            _l("R9 = LSHIFT R11 BY 4;"), _li("R10", F2.slots_ddr() + 4), _call("x_at"), _l("R9 = LSHIFT R9 BY -28;"),
            _l("R9 = MIN(R9, R14);"), _l("COMP(R9, R13);"), _j("IF NE", "x_ufn"),
            _li("R10", AP.BUFFERS, "x_ufs"), _call("x_at4"), _l("I0 = R9;"),
            _li("R10", INUSE_LEVEL), _li("R15", 2 * 16),
            _l("R9 = DM(I0, M6);", "x_ufp"), _l("R9 = R9 AND R12;"), _l("COMP(R9, R10);"),
            _j("IF GE", "x_yes"), _l("R15 = R15 - 1;"), _j("IF NE", "x_ufp"),
            _l("R11 = R11 - 1;", "x_ufn"), _j("IF GE", "x_uf1"), _j("", "x_no"),
            # x_at4: R9 = word R11 of the table at R10; x_at: R9 = the word at R10 + R9. I0 at it
            _l("R9 = LSHIFT R11 BY 2;", "x_at4"), _l("R9 = R9 + R10;", "x_at"), _l("I0 = R9;"), _l("R9 = DM(0, I0);"), _l("RTS;")]
    # (the 2.0 + effects merge, ldr2's room) its answers are x_inrange's x_no / x_yes (R10 = 0 / 1, RTS)


def _x_key() -> list[Line]:
    """R15 = the key of a unit whose header's genie word is R9 (lou.key_of: its id's page in lou.KEY_MASK, one test for every
    genie of the page; a machine genie's key its type), or 0. A later part (lou.part_of > 0) of a genie: its key only while
    a slot LIVE holds a part of the same genie (its key), so a later part's patches (MACHINEDRUM's render unit: the type's
    lookup word, last) are never written before its first part runs. R9, R10, R14, I0"""
    from . import lou
    return [_li("R15", 0, "x_key"), _li("R10", lou.ID_MASK), _l("R10 = R9 AND R10;"),
            _l(f"R14 = LSHIFT R10 BY {-lou.KEY_PAGE};"), _l("R14 = -R14;"),
            _li("R15", lou.KEY_MASK), _l("R15 = LSHIFT R15 BY R14;"), _li("R14", 1), _l("R15 = R15 AND R14;"),
            _j("IF EQ", "x_rts"),
            _li("R14", lou.ID_MASK & -lou.MACH_SPAN), _l("R14 = R10 AND R14;"), _li("R15", lou.MACH_ID),
            _l("COMP(R14, R15);"), _j("IF NE", "x_kp"), _l("R10 = R10 - R15;"),
            _l("R15 = PASS R10;", "x_kp"), _j("IF EQ", "x_rts"),
            _l(f"R14 = LSHIFT R9 BY {-lou.PART_SHIFT};"), _l("R14 = PASS R14;"), _j("IF EQ", "x_rts"),
            _li("R10", lou.PARTS_MAX), _l("COMP(R14, R10);"), _j("IF GE", "x_k0"),
            _li("R10", 0), _call("x_live"), _l("R10 = PASS R10;"), _j("IF NE", "x_rts"),
            _li("R15", 0, "x_k0"), _l("RTS;"),
            # x_live: R10 = 1 when a slot other than one of part R10 - 1 holds key R15 LIVE with a later part (its word 7,
            # part + 1 while LIVE, over R10), else 0. R9, R11, R14, I0
            _li("R9", lou.state_ddr(), "x_live"), _l("I0 = R9;"), _li("R14", lou.SLOTS), _li("R11", 4 * lou.SLOT_WORDS),
            _l("R9 = DM(5, I0);", "x_lv"), _l("COMP(R9, R15);"), _j("IF NE", "x_lx"), _l("R9 = DM(7, I0);"),
            _l("COMP(R9, R10);"), _j("IF GT", "x_yes"),
            _l("R9 = I0;", "x_lx"), _l("R9 = R9 + R11;"), _l("I0 = R9;"), _l("R14 = R14 - 1;"), _j("IF NE", "x_lv"),
            _j("", "x_no")]                         # (ldr2's room: x_inrange's R10 = 0, RTS)


def _x_room() -> list[Line]:
    """unit R12 at place R13, its span POS: R9 = 0 when the place is on PLACE_ALIGN, its span inside one pool block, the
    unit in no slot and the span clear of every slot not FREE; else the refusal's code. R10, R11, R14, I0, I2 (and ACON)"""
    from . import lou, reloc as RL
    p = [_li("R9", lou.PLACE_ALIGN - 1, "x_room"), _l("R9 = R13 AND R9;"), _j("IF NE", "x_noplace"),
         # (2026-12-18, ldr2's room) the span inside one pool block: x_inpool's table, as an L2 area's (R15, x_key's key, kept)
         _ld("R14", "POS"), _l("R14 = R14 + R13;"), _st("ACON", "R15"), _li("R15", RL.A_L2 << RL.KIND_SHIFT),
         _call("x_inpool"), _ld("R15", "ACON"), _l("R9 = PASS R9;"), _j("IF EQ", "x_pok"),
         _li("R9", lou.W_PLACE, "x_noplace"), _l("RTS;"),
          _li("R9", lou.state_ddr(), "x_pok"), _l("I0 = R9;"), _li("R11", lou.SLOTS),
          _l("R9 = DM(0, I0);", "x_ov"), _l("R9 = PASS R9;"), _j("IF EQ", "x_ovn"),
          _l("R9 = DM(1, I0);"), _l("COMP(R9, R12);"), _j("IF NE", "x_ov1"), _li("R9", lou.W_DUP), _l("RTS;"),
          _l("R10 = DM(2, I0);", "x_ov1"), _l("R9 = DM(3, I0);"), _l("R9 = R9 + R10;"), _l("COMP(R13, R9);"),
          _j("IF GE", "x_ovn"), _ld("R9", "POS"), _l("R9 = R9 + R13;"), _l("COMP(R9, R10);"), _j("IF LE", "x_ovn"),
          _li("R9", lou.W_OVER), _l("RTS;"),
          _l("R9 = I0;", "x_ovn"), _li("R10", 4 * lou.SLOT_WORDS), _l("R9 = R9 + R10;"), _l("I0 = R9;"),
          _l("R11 = R11 - 1;"), _j("IF NE", "x_ov"), _li("R9", 0), _l("RTS;")]
    return p


def _x_dma() -> list[Line]:
    """x_dmabusy: R9 = W_DMA when MDMA1 is enabled or running (another user's: never touched), else 0. R11.
    x_dmago: MDMA1 started, R14 -> R15, R12 bytes (a multiple of 32). R9, R11"""
    from . import lou, mdma
    busy = mdma.busy_test("R11", "x_db1")
    go = mdma.setup_1d("R14", "R15", "R12", "R11")
    return [_lab("x_dmabusy", busy[0]), *busy[1:], _li("R9", 0), _l("RTS;"), _li("R9", lou.W_DMA, "x_db1"), _l("RTS;"),
            _lab("x_dmago", go[0]), *go[1:], _l("RTS;")]


def _x_patch() -> list[Line]:
    """x_patch: slot I4's patches: every one inside a dispatch table, then each word saved in the slot and written; R10 = 1,
    or 0 (nothing written). x_trel: its patched JUMPs (a relocation at or past its code's bytes: a DM address) relocated,
    each inside a table; a failure: every patched word back (x_unpatch), R10 = 0. R9..R15, I0..I2"""
    return [
        _call("x_pats", "x_patch"), _l("R14 = PASS R14;"), _j("IF EQ", "x_pok1"),
        _l("R13 = R14;"),
        _l("R9 = DM(I0, M6);", "x_pc"), _l("R10 = DM(I0, M6);"), _l("R10 = DM(I0, M6);"), _call("x_inrange"),
        _l("R10 = PASS R10;"), _j("IF EQ", "x_rts2"), _l("R13 = R13 - 1;"), _j("IF NE", "x_pc"),
        _l("I0 = R12;"),
        _l("R9 = DM(I0, M6);", "x_pw"), _l("I2 = R9;"), _l("R10 = DM(I0, M6);"), _l("R11 = DM(I0, M6);"),
        _l("R9 = DM(0, I2);"), _l("DM(I1, M6) = R9;"), _l("R9 = R9 AND R10;"), _l("R9 = R9 OR R11;"),
        _l("DM(0, I2) = R9;"), _l("R14 = R14 - 1;"), _j("IF NE", "x_pw"),
        _li("R10", 1, "x_pok1"), _l("RTS;", "x_rts2"),
        _call("x_relp", "x_trel"), _li("R9", 0), _st("POS", "R9"),
        _ld("R9", "POS", "x_tr"), _l("R10 = DM(6, I1);"), _l("COMP(R9, R10);"), _j("IF GE", "x_pok1"),
        _call("x_rptr"), _l("R9 = R9 + 1;"), _st("POS", "R9"),
        _l("R12 = DM(0, I0);"), _ld("R10", "CN"), _l("R10 = LSHIFT R10 BY 2;"), _l("COMP(R12, R10);"),
        _j("IF LT", "x_tr"),
        _li("R9", 2), _call("x_tin"),
        _l("R10 = PASS R10;"), _j("IF EQ", "x_tbad"),
        _li("R9", 5), _call("x_tin"),
        _l("R10 = PASS R10;"), _j("IF EQ", "x_tbad"),
        _call("x_rel"), _l("R10 = PASS R10;"), _j("IF NE", "x_tr"),
        _call("x_unpatch", "x_tbad"), _li("R10", 0), _l("RTS;")]
