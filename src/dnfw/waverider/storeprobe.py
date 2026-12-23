"""The 2.0 store probe (docs/design/dsp-load/store-probe.md): before load on use is built, the DN2 measures how a genie's
unit can reach the DSP's L2 pool, so the User can pick where the store lives. A TEST BUILD ONLY (ENABLED); the main
session runs it on the DN2 with tools/dn2storeprobe.py.

DSP half, in wr_ld (dnfw.waverider.loader: the probe runs only once the loader is done, ST 5, one step a block):
  a request   the debug monitor's DSP peek of GO + 4 * k (k = 0..len(OPS) - 1: harmless words of the probe's own) starts
              op k + 1, once: a request word 0 the probe has not seen before (LAST; set to the pool's word while wr_ld
              waits, so a stale request never counts). Requests while an op runs are not looked at
  ops         core     DDR -> L2 by the core (ld_cp: 4 instructions a word), CHUNK_W words a block, timed by EMUCLK (CYC,
                       MAX); after the last chunk the cache steps (ldrl1: the D-cache written back, the I-cache
                       invalidated), timed (WB)
              mdma     the same by memory DMA channel pair MDMA1, one piece of CHUNK_W words a block, the core waiting for it
                       (setup and wait: CYC, MAX; the setup alone: SET). The cache steps before the first piece too (the
                       source's dirty lines out: timed, WB). A channel found enabled or running is refused (STATUS 4):
                       stock never names an MDMA channel in its DSP code (scripts/mdma_scan.py); the DN2 says so at run time
              mdma bg  the whole BIG block in ONE transfer, started and left running (2D: the destination wraps WIN_BYTES);
                       each block after looks at it once: no core time but the setup (SET) and the look
  the end     after the last piece (bg: once done) the cache steps (timed, WB: a copied unit needs them before it runs, and
              the destination is then read from L2, not from stale lines), T1, then the last piece (bg: the window) summed
              against its source, not timed: STATUS 2, or 3 if they differ. Only the last: a check of every piece would
              add its reads to every block the guard sees
  source      SRC: the tables' area in DDR (dnfw.sampler.machines TABLE_AREA, 512 KB: only read here)
  destination WIN_DM: WIN_BYTES of L2 in stock FX's allotment (dnfw.waverider.stockfx FX_ALLOT, unused while stockfx is off:
              the gate's floor rule and rammap say stock never writes there); a piece lands at WIN_DM + (pos mod WIN_BYTES)
  results     RES (L1, after the loader's words): read with the DSP peek (tools/dn2storeprobe.py)

ColdFire half (csrc/sampler/link.c under WR_STOREPROBE): SysEx 86 STORE PROBE moves BYTES into a free stretch of the DSP's
pool (pool_room) over the link as a load does (K_PROBE: CHUNK pieces, each VERIFYed), from the ColdFire's RAM (its tables)
or from a +Drive library entry (smp_lib_read, timed with DTCN0), and reports the link periods, the read ticks and the
guard's counts (csrc/meter/skips.c) before and after.

DMA channel register blocks: the ADSP-2156x Hardware Reference (Rev 1.0) table 27-2, as digikit's tools/sharcimm.py
lists them (dnfw.waverider.mdma DMA_CHANNELS); the registers inside a block (DMA_REGS) and DMA_CFG / DMA_STAT's fields: ADI's own headers
(analogdevicesinc/openocd src/flash/nor/adsp/spi/adsp_regs_common.h; lnxdsp-u-boot adi_mdma.h: the destination enabled
first, then the source).
"""
from __future__ import annotations

from .mdma import (BURST, CFG_DST, CFG_EN, CFG_SRC, CFG_TWOD, DST_CH, SRC_CH, STAT_IRQERR, STAT_RUN, STAT_W1C,
                   reg)                              # (shared with load on use: dnfw.waverider.mdma)

ENABLED = False                             # the store probe build only (claude/lamp-base's probe commit turns it on)

BIG = 0x10000                               # an MD-sized unit (the md group's: ~70 KB, plugins.md 10.2)
SMALL = 3 * 1024                            # a small genie (RECT, FLNG, FILT: 1..3 KB)
CHUNK_W = 1024                              # words a block (4 KB), core and piece-wise MDMA alike
WIN_BYTES = 0x2000                          # the L2 window every piece lands in (pos mod WIN_BYTES)
WIN_DM = 0x20098400                         # stockfx.FX_ALLOT's start (0x20098400..0x2009B400, 12 KB)
WIN_W = WIN_BYTES // 4
assert WIN_W % CHUNK_W == 0 and BIG % WIN_BYTES == 0 and SMALL // 4 <= CHUNK_W and SMALL % BURST == 0
TIMEOUT = 200_000                           # core cycles a piece may take (0.2 ms: 4 KB at 20 MB/s)
TIMEOUT_BG = 10 * 666_667                   # the background transfer: 10 blocks
CLOCK = 1_000_000_000                       # the core's cycles a second (EMUCLK)

# ops 1..: (name, bytes, how)
OPS = (("core 64K", BIG, "core"), ("core 3K", SMALL, "core"), ("mdma 64K", BIG, "mdma"), ("mdma 3K", SMALL, "mdma"),
       ("mdma bg 64K", BIG, "bg"))
FIRST_MDMA = 3                              # ops FIRST_MDMA.. use the channels
OP_BG = len(OPS)
assert all(h == "core" for _n, _b, h in OPS[:FIRST_MDMA - 1]) and all(h != "core" for _n, _b, h in OPS[FIRST_MDMA - 1:])
assert OPS[OP_BG - 1][2] == "bg" and OPS[OP_BG - 1][1] == BIG

# results (L1, after dnfw.waverider.loader's words, before its SAVE area)
RES = 0x26FF50
WORDS = ("STATE", "LAST", "OP", "STATUS", "POS", "WORDS", "BLKS", "CYC", "MAX", "SET", "WB", "T0", "T1", "SUMS", "SUMD",
         "CFG_S", "CFG_D", "STAT_S", "STAT_D", "RUNS")
A = {n: RES + 4 * k for k, n in enumerate(WORDS)}
GO = RES + 4 * len(WORDS)                   # GO + 4 * k: op k + 1 (never read for a result)
GO_END = GO + 4 * len(OPS)
ST_RUNNING, ST_OK, ST_BADSUM, ST_BUSY, ST_ERR, ST_TIMEOUT = 1, 2, 3, 4, 5, 6
STATUS_TEXT = {0: "never ran", ST_RUNNING: "running", ST_OK: "done, the last piece sums", ST_BADSUM: "STOPPED: THE LAST PIECE DOES NOT SUM",
               ST_BUSY: "refused: the MDMA channel was enabled or running", ST_ERR: "MDMA error (IRQERR)",
               ST_TIMEOUT: "MDMA timeout"}


def src_dm() -> int:
    from ..sampler import machines as SM
    return SM.POOL_DDR + SM.TABLE_AREA


def check_layout() -> None:
    """the probe's words between the loader's and its SAVE area; its window inside stock FX's unused allotment"""
    from . import loader as LD
    from . import stockfx
    from ..sampler import machines as SM
    words = probe_build_words()
    top = max(v for v in words if LD.LDS <= v < LD.SAVE)                # the loader's L1 words (its others: ZW, L1 0x2de168..)
    assert top < RES and GO_END <= LD.SAVE, (hex(top), hex(GO_END))
    assert not any(RES <= v < GO_END for v in words)
    assert not stockfx.ENABLED, "the window is stock FX's allotment: free only while stockfx is off"
    lo, hi = stockfx.FX_ALLOT
    assert lo <= WIN_DM and WIN_DM + WIN_BYTES <= hi
    assert BIG <= SM.TABLE_ROOM


def probe_build_words() -> list[int]:
    """the loader's words in a probe build: all but load on use's (LOU_WORDS share RES: a probe build has no load on use,
    loader.program refuses the two together)"""
    from . import loader as LD
    return [v for n, v in LD.S.items() if n not in LD.LOU_WORDS]


Line = tuple  # (label | None, text, target | None)


def _l(text: str, label: str | None = None, target: str | None = None) -> Line:
    return (label, text, target)


def _ld(reg_: str, name: str, label: str | None = None) -> Line:
    return _l(f"{reg_} = DM({A[name]:#x});", label)


def _st(name: str, reg_: str) -> Line:
    return _l(f"DM({A[name]:#x}) = {reg_};")


def _w(addr: int, value_reg: str) -> Line:
    return _l(f"DM({addr:#x}) = {value_reg};")


def _j(cond: str, target: str) -> Line:
    return _l(f"{cond + ' ' if cond else ''}JUMP {{t}};", None, target)


def init_lines(label: str) -> list[Line]:
    """at the head of wr_ld's wait phase (LABEL moves here): nothing running, the request word seen so far taken. R9 only"""
    from . import mbx
    return [_l(f"R9 = DM({mbx.pool_ddr():#x});", label), _st("LAST", "R9"), _l("R9 = 0;"), _st("STATE", "R9")]


def _cache_steps() -> Line:
    from . import loader as LD
    return _l(f"CALL {LD.X_SW:#x};")            # R9, R10, R11 (ldrl1)


def _mdma_setup(src: str, dst: str, nbytes: str, scratch: str, two_d: bool) -> list[Line]:
    """the channels' status cleared, source and destination set, the destination enabled, then the source. R9 and SCRATCH;
    SRC, DST, NBYTES kept"""
    p = [_l(f"R9 = {STAT_W1C:#x};"), _w(reg(DST_CH, "STAT"), "R9"), _w(reg(SRC_CH, "STAT"), "R9"),
         _l(f"{scratch} = LSHIFT {nbytes} BY -5;"),                      # elements of BURST bytes
         _w(reg(SRC_CH, "ADDRSTART"), src), _w(reg(SRC_CH, "XCNT"), scratch),
         _l(f"R9 = {BURST};"), _w(reg(SRC_CH, "XMOD"), "R9"), _w(reg(DST_CH, "ADDRSTART"), dst)]
    if two_d:                                                           # rows of WIN_BYTES, each back to the window's start
        p += [_l(f"{scratch} = {WIN_BYTES // BURST};"), _w(reg(DST_CH, "XCNT"), scratch), _w(reg(DST_CH, "XMOD"), "R9"),
              _l(f"{scratch} = {BIG // WIN_BYTES};"), _w(reg(DST_CH, "YCNT"), scratch),
              _l(f"{scratch} = {(-(WIN_BYTES - BURST)) & 0xFFFFFFFF:#x};"), _w(reg(DST_CH, "YMOD"), scratch),
              _l(f"R9 = {CFG_DST | CFG_TWOD:#x};")]
    else:
        p += [_w(reg(DST_CH, "XCNT"), scratch), _w(reg(DST_CH, "XMOD"), "R9"), _l(f"R9 = {CFG_DST:#x};")]
    return p + [_w(reg(DST_CH, "CFG"), "R9"), _l(f"R9 = {CFG_SRC:#x};"), _w(reg(SRC_CH, "CFG"), "R9")]


def _mdma_off() -> list[Line]:
    return [_l("R9 = 0;"), _w(reg(SRC_CH, "CFG"), "R9"), _w(reg(DST_CH, "CFG"), "R9")]


def _stats() -> list[Line]:
    """the channels' CFG and STAT words into the results. R9"""
    return [x for name, ch, r in (("CFG_S", SRC_CH, "CFG"), ("CFG_D", DST_CH, "CFG"), ("STAT_S", SRC_CH, "STAT"),
                                  ("STAT_D", DST_CH, "STAT"))
            for x in (_l(f"R9 = DM({reg(ch, r):#x});"), _st(name, "R9"))]


def _finish(status_reg: str, label: str | None = None) -> list[Line]:
    """STATUS from STATUS_REG, RUNS + 1, nothing running; on to ld_out. R9"""
    head = _l(f"DM({A['STATUS']:#x}) = {status_reg};", label)
    return [head, _ld("R9", "RUNS"), _l("R9 = R9 + 1;"), _st("RUNS", "R9"), _l("R9 = 0;"), _st("STATE", "R9"),
            _j("", "ld_out")]


def _start() -> list[Line]:
    """sp_run: an op running -> sp_step; else a new GO request starts one"""
    from . import mbx
    w0, w1 = mbx.pool_ddr(), mbx.pool_ddr() + 4
    p = [_ld("R9", "STATE", "sp_run"), _l("R9 = PASS R9;"), _j("IF NE", "sp_step"),
         _l(f"R9 = DM({w0:#x});"), _ld("R10", "LAST"), _l("COMP(R9, R10);"), _j("IF EQ", "ld_out"),
         _st("LAST", "R9"), _l(f"R10 = DM({w1:#x});"), _l(f"R11 = {GO:#x};"), _l("R10 = R10 - R11;"), _j("IF LT", "ld_out"),
         _l(f"R11 = {4 * len(OPS)};"), _l("COMP(R10, R11);"), _j("IF GE", "ld_out"),
         _l("R11 = 3;"), _l("R11 = R10 AND R11;"), _j("IF NE", "ld_out"),
         _l("R10 = LSHIFT R10 BY -2;"), _l("R10 = R10 + 1;"), _st("OP", "R10"),          # R10 = the op, 1..
         _l("R9 = 0;"),
         *[_st(n, "R9") for n in ("POS", "BLKS", "CYC", "MAX", "SET", "WB", "T1", "SUMS", "SUMD", "CFG_S", "CFG_D",
                                  "STAT_S", "STAT_D")],
         _l(f"R9 = {ST_RUNNING};"), _st("STATUS", "R9"), _l("R9 = EMUCLK;"), _st("T0", "R9"),
         _l(f"R11 = {BIG // 4};"), _st("WORDS", "R11")]
    for k, (_n, size, _how) in enumerate(OPS):
        if size != BIG:
            p += [_l(f"R9 = {k + 1};"), _l("COMP(R10, R9);"), _j("IF NE", f"sp_w{k}"), _l(f"R11 = {size // 4};"),
                  _st("WORDS", "R11"), _l("NOP;", f"sp_w{k}")]
    p += [_l(f"R9 = {FIRST_MDMA};"), _l("COMP(R10, R9);"), _j("IF LT", "sp_go"),
          # MDMA: the channels must be off and idle
          _l("CALL {t};", None, "sp_stats"),
          _ld("R9", "CFG_S"), _ld("R11", "CFG_D"), _l("R9 = R9 OR R11;"), _l(f"R11 = {CFG_EN};"), _l("R9 = R9 AND R11;"),
          _j("IF NE", "sp_busy"),
          _ld("R9", "STAT_S"), _ld("R11", "STAT_D"), _l("R9 = R9 OR R11;"), _l(f"R11 = {STAT_RUN};"), _l("R9 = R9 AND R11;"),
          _j("IF NE", "sp_busy"),
          # the source's dirty lines out to DDR first (timed: WB)
          _l("R12 = EMUCLK;"), _cache_steps(), _l("R13 = EMUCLK;"), _l("R13 = R13 - R12;"), _st("WB", "R13"),
          _ld("R10", "OP"), _l(f"R9 = {OP_BG};"), _l("COMP(R10, R9);"), _j("IF NE", "sp_go"),
          # the background transfer: started now (SET), looked at in the blocks after
          _l(f"R14 = {src_dm():#x};"), _l(f"R15 = {WIN_DM:#x};"), _l(f"R11 = {BIG:#x};"),
          _l("R12 = EMUCLK;"), *_mdma_setup("R14", "R15", "R11", "R13", two_d=True),
          _l("R13 = EMUCLK;"), _l("R13 = R13 - R12;"), _st("SET", "R13"),
          _ld("R10", "OP", "sp_go"), _st("STATE", "R10"), _j("", "ld_out"),
          _l(f"R10 = {ST_BUSY};", "sp_busy"), *_finish("R10")]
    return p


def _step() -> list[Line]:
    """sp_step: one block of the op running"""
    return [_ld("R9", "BLKS", "sp_step"), _l("R9 = R9 + 1;"), _st("BLKS", "R9"),
            _ld("R10", "STATE"), _l(f"R9 = {OP_BG};"), _l("COMP(R10, R9);"), _j("IF EQ", "sp_bg"),
            # this block's piece: R11 = MIN(WORDS - POS, CHUNK_W) words from R14 to R15
            _ld("R12", "WORDS"), _ld("R13", "POS"), _l("R11 = R12 - R13;"), _l(f"R14 = {CHUNK_W};"), _l("R11 = MIN(R11, R14);"),
            _l("R9 = LSHIFT R13 BY 2;"), _l(f"R14 = {src_dm():#x};"), _l("R14 = R14 + R9;"),
            _l(f"R9 = {WIN_W - 1};"), _l("R9 = R13 AND R9;"), _l("R9 = LSHIFT R9 BY 2;"), _l(f"R15 = {WIN_DM:#x};"),
            _l("R15 = R15 + R9;"),
            _l("R13 = R13 + R11;"), _st("POS", "R13"),
            _l(f"R9 = {FIRST_MDMA};"), _l("COMP(R10, R9);"), _j("IF GE", "sp_piece"),
            # core: the copy, timed (R13 = its cycles)
            _l("I0 = R14;"), _l("I1 = R15;"), _l("R10 = R11;"),
            _l("R12 = EMUCLK;"), _l("CALL {t};", None, "ld_cp"), _l("R13 = EMUCLK;"), _l("R13 = R13 - R12;"),
            _ld("R9", "CYC"), _l("R9 = R9 + R13;"), _st("CYC", "R9"),
            _l("R11 = R10;"), _j("", "sp_max"),
            # MDMA, one piece: set up (SET), wait; CYC both (R13)
            _l("R10 = LSHIFT R11 BY 2;", "sp_piece"),
            _l("R12 = EMUCLK;"), *_mdma_setup("R14", "R15", "R10", "R13", two_d=False),
            _l("R13 = EMUCLK;"), _l("R13 = R13 - R12;"), _ld("R9", "SET"), _l("R9 = R9 + R13;"), _st("SET", "R9"),
            _l(f"R9 = DM({reg(DST_CH, 'STAT'):#x});", "sp_poll"), _l(f"R10 = {STAT_IRQERR};"), _l("R10 = R9 AND R10;"),
            _j("IF NE", "sp_err"),
            _l(f"R10 = {STAT_RUN};"), _l("R10 = R9 AND R10;"), _j("IF EQ", "sp_pdone"),
            _l("R13 = EMUCLK;"), _l("R13 = R13 - R12;"), _l(f"R10 = {TIMEOUT};"), _l("COMP(R13, R10);"),
            _j("IF GT", "sp_tmo"), _j("", "sp_poll"),
            _l("R13 = EMUCLK;", "sp_pdone"), _l("R13 = R13 - R12;"), _ld("R9", "CYC"), _l("R9 = R9 + R13;"), _st("CYC", "R9"),
            _l("CALL {t};", None, "sp_halt"),
            _j("", "sp_max"),
            _l(f"R10 = {ST_ERR};", "sp_err"), _j("", "sp_stop"),
            _l(f"R10 = {ST_TIMEOUT};", "sp_tmo"),
            _l("R9 = EMUCLK;", "sp_stop"), _st("T1", "R9"), _l("CALL {t};", None, "sp_halt"), *_finish("R10"),
            # MAX (R13); more to go: the next block. The last piece: the cache steps (timed: WB; a copied unit needs them before
            # it runs, and the MDMA's destination is read from L2, not from stale lines), T1, then that piece summed on both
            # sides (only the last: a check of every piece would add its reads to every block the guard sees)
            _ld("R9", "MAX", "sp_max"), _l("COMP(R13, R9);"), _j("IF LE", "sp_more"), _st("MAX", "R13"),
            _ld("R12", "WORDS", "sp_more"), _ld("R9", "POS"), _l("COMP(R9, R12);"), _j("IF LT", "ld_out"),
            _l("I4 = R11;", "sp_last"), _l("R12 = EMUCLK;"), _cache_steps(), _l("R13 = EMUCLK;"), _l("R13 = R13 - R12;"),
            _ld("R9", "WB"), _l("R9 = R9 + R13;"), _st("WB", "R9"), _l("R11 = I4;"), _l("R9 = EMUCLK;"), _st("T1", "R9"),
            _l("R12 = R11;"),
            _l("I0 = R14;"), _l("R10 = 0;"), _l("CALL {t};", None, "ld_sm"), _st("SUMS", "R10"),
            _l("I0 = R15;"), _l("R10 = 0;"), _l("R11 = R12;"), _l("CALL {t};", None, "ld_sm"), _st("SUMD", "R10"),
            _ld("R9", "SUMS"), _l(f"R11 = {ST_BADSUM};"), _l("COMP(R9, R10);"), _j("IF NE", "sp_fin"),
            _l(f"R11 = {ST_OK};"),
            *_finish("R11", "sp_fin")]


def _background() -> list[Line]:
    """sp_bg: the background transfer, one look a block"""
    return [_l(f"R9 = DM({reg(DST_CH, 'STAT'):#x});", "sp_bg"), _l(f"R10 = {STAT_IRQERR};"), _l("R10 = R9 AND R10;"),
            _j("IF NE", "sp_err"),
            _l(f"R10 = {STAT_RUN};"), _l("R10 = R9 AND R10;"), _j("IF EQ", "sp_bgdone"),
            _l("R13 = EMUCLK;"), _ld("R12", "T0"), _l("R13 = R13 - R12;"), _l(f"R10 = {TIMEOUT_BG};"), _l("COMP(R13, R10);"),
            _j("IF GT", "sp_tmo"), _j("", "ld_out"),
            _l("CALL {t};", "sp_bgdone", "sp_halt"),
            _l(f"R9 = {BIG // 4};"), _st("POS", "R9"),
            _l(f"R14 = {src_dm() + BIG - WIN_BYTES:#x};"), _l(f"R15 = {WIN_DM:#x};"), _l(f"R11 = {WIN_W};"),
            _j("", "sp_last")]                                             # the window against the source's last WIN_BYTES


def _subroutines() -> list[Line]:
    """sp_stats: the channels' CFG and STAT words into the results; sp_halt: the same, then both channels off. R9"""
    st = _stats()
    return [(("sp_stats",) + st[0][1:]), *st[1:], _l("RTS;"),
            _l("CALL {t};", "sp_halt", "sp_stats"), *_mdma_off(), _l("RTS;")]


def program() -> list[Line]:
    """the probe's part of wr_ld, entered at sp_run (wr_ld's ST 5) with R9..R15, I0, I1, I4 free (saved by mbx and wr_ld) and
    M6 = 1; leaves by JUMP ld_out. Uses wr_ld's ld_cp (R11 words I0 -> I1: R9, R11) and ld_sm (R10 += R11 words from I0)"""
    return _start() + _step() + _background() + _subroutines()


def decode(words: list[int]) -> dict[str, int]:
    """the result words as read (WORDS order) -> name -> value"""
    return dict(zip(WORDS, words))


def us(cycles: int) -> float:
    return cycles * 1e6 / CLOCK
