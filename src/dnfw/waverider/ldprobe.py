"""The DSP load probe (2.0 on-demand loading, stage 1; docs/design/dsp-load/on-demand.md).

Question it answers on the DN2: can the SHARC run code that arrives after boot over the fast link, and what does it cost
to run that code from L1, L2 and DDR? No emulator models the SHARC's caches, so only the unit can tell.

How it travels and runs:
  payload   appended to the tables the ColdFire ships at power-on (dnfw.md.core.tables_bytes, link.c K_TABLES): the main
            routine's image (it runs in L1 block 0 at X_DM, above stock's software stack), the test routine's image and a
            stub's image. Nothing on the ColdFire side changes but the shipped bytes.
  gate      `wr_ldb` (resident, appended to mbx.asm, entered at mbx's exit with R9..R11 saved): each block, while ST is 0,
            it sums the payload's words in the pool; only when the sum is this build's (SUM_ALL) does it copy the main
            image to X_DM (ST 1). Before every call it sums X_DM's words again (SUM_MAIN); a difference stops it for good
            (ST 3): never code that is not this build's.
  main      one step a block (RES word 0), returns the next ST (5 go on, 4 done):
              1  L1 test: stub and routine written to L1 (no cache there), run
              2  L2 test: the stub the boot stream put in L2 (L2_DEST) runs; the routine is written over it; run with SYNC
                 only (b), then after a whole-cache write-back-invalidate of the data cache and an invalidate of the
                 instruction cache (c), timed cold and warm
              3  L2 sled: 2,040 B of 48-bit NOPs and an RTS (boot stream), cold and warm: the fetch cost of L2 code
              4  waits for the Mac's go (a DSP peek of GO_DDR), then the same test in DDR (DDR_DEST, VISA window)
              5  DDR sled
              then step 6: done (ST 4: the gate calls main no more)
  safety    every place the routine is written already holds valid code (the boot stream's stub, or the stub written to
            L1), and a cache line is written back whole: a cache step that fails runs the stub (STUB_K), never garbage.

Results (RES_DM, 48 words; read with tools/dn2tools dsp_peek, scripts/ldprobe_read.py):
   0 step   1 'LDP1'   2 SHL1C_CFG (last read)   3..19 zero
  20..27 L1, 28..35 L2, 36..43 DDR: a (stub run: STUB_K), b (after SYNC only), c (after WBI + invalidate: EXPECT),
         cold cycles, warm cycles (least of 3), WBI cycles, invalidate cycles, 0
  44, 45 L2 sled cold, warm   46, 47 DDR sled cold, warm

Manual references (ADSP-2156x HRM Rev 1.0, SHARC+ Core PRM Rev 1.4, datasheet Rev B): SHL1C_CFG 0x3E000, CFG2 0x3E002,
ranges 0x3E010..0x3E01F (PRM table 33-5); DMCAWB bit 15, DMCAINV 14, DMCAEN 8, ICAINV 6, ICAEN 0 (PRM 32-2..32-4); twelve
unrelated 48-bit instructions after any cache MMR access, cache MMRs only from L1 (PRM 8-9); SYNC flushes write buffers
only, a JUMP after it refetches (PRM 9-3); FLUSH CACHE clears the instruction-conflict cache (PRM 4-50); VISA code may
fetch from DDR 0x80A00000..0x80FFFFFF only (datasheet table 6).
"""
from __future__ import annotations

import json
import pathlib
import re
import struct

ENABLED = False                       # 2026-12-12: probe 4 passed on the DN2; its place is the loader's (dnfw.waverider.loader)

SHARC = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "sharc"

# where things are
X_DM = 0x26F800                       # L1 block 0, above stock's software stack (B7 0x26F000, L7 0x1FD words: to 0x26F7F4)
X_SW = X_DM // 2
X_END = 0x26FE80
L1_DEST = 0x26FE80                    # 2 lines: the routine's line, then one of zeros (48-bit NOPs)
RES_DM = 0x26FF00                     # 48 words
SAVE_DM = 0x26FFC0                    # 16 words: main's saves and maint's numbers
GO_DDR = X_DM                         # a DSP peek of this address (main's first word: harmless to read, never a result)
                                      # starts step 4's DDR test
L2_DEST = 0x200E9000                  # the top 4 KB of PERC's old L2 span (dsp.PERC_L2_SPAN shrinks by 4 KB)
L2_SLED = L2_DEST + 128               # the sled: in the stub's span (one span, fewer boot blocks), .. 0x200E9900
LDB_DM = 0x200E9A00                   # wr_ldb, the gate (boot stream), .. 0x200EA000
LDB_SW = 0xB80000 + (LDB_DM - 0x20000000) // 2
LDB_SPAN = 0x200EA000 - LDB_DM
DDR_DEST = 0x80A00000                 # DDR's VISA window (datasheet table 6), free (dsp.ddr_spans)
DDR_SLED = DDR_DEST + 128
DEST_BYTES = 128                      # the stub's line (the routine is written over it), then one of zeros
SLED_NOPS = 340                       # 48-bit NOPs: 2,040 B, then the RTS
SLED_BYTES = SLED_NOPS * 6 + 8 + 128

# the boot gate's words (state block: mbx's five saves are free once it jumps here; 0x2DE168.. unused until now)
ST = 0x2DE168                         # 0 waiting, 1 copied (first call), 5 running, 2 bad payload, 3 X changed, 4 done
CHK = 0x2DE16C                        # the last sum the gate computed (debug)
# probe 2 (2026-12-12, after the DN2 showed the DSP peek never answers, on the probe and on rc10 alike): the gate sends its own
# results, unasked, in the debug monitor's answer packet (MBX_MAGIC, smp.asm's idle choice, the same road as LK's packet,
# which the DN2 does show): every OUT_EVERY-th block, when no answer is waiting, one page of 7 words; the ColdFire's mbx_in
# keeps the last page in the monitor's RAM (struct mon rep_seq, rep[7]), where the Mac reads it with PEEK; DUMP LINK's
# tdmrx[14..15] shows a page's magic and seq when it catches one. The seq: OUT_TAG | page << 8 | ST.
CNT = 0x2DE170                        # the gate's block counter (probe 2)
OUT_EVERY = 4                         # a page every 4th block (power of 2)
OUT_PAGES = 8                         # page 0 the status, pages 1..7 RES's 48 words (7 a page)
OUT_TAG = 0xC000
STAGE0 = 0x2E04C0                     # page 0's 7 words staged in the DSP peek's register staging (sampler.machines MBX_RAW)
# probe 3 (2026-12-12, probe 2 on the DN2: one answer packet went out, then the DSP's transmit packet froze on it and the link's
# reply words stopped; no page was ever seen: the DSP stopped making packets soon after main's first calls, which probe 2 made
# by itself in the block the payload checked): main runs only when the Mac asks, ONE call a request: a DSP peek of GO_STEP
# (or GO_DDR), a request word 0 the gate has not taken before (GO_LAST; set to the pool's word at the copy, so a stale request
# never counts). The pages flow from power-on whatever main does; a frozen link after the Nth go names the step that stopped it.
GO_STEP = X_DM + 4                    # main's second word: harmless to read
GO_LAST = 0x2DE174                    # the last request word 0 that made a call
CALLS = 0x2DE178                      # main's calls so far (page 0)

STUB_K = 0x53545542                   # "BUTS": what the stub returns
ROUTINE_K = 0x4C440000
ROUTINE_N = 64
EXPECT = ROUTINE_K + ROUTINE_N * (ROUTINE_N + 1) // 2
LDP1 = 0x3150444C                     # "LDP1"
PAY_MAGIC = 0x5950444C                # "LDPY"

SHL1C_CFG, SHL1C_CFG2, SHL1C_RANGE0 = 0x3E000, 0x3E002, 0x3E010
DMCAWB, DMCAINV, DMCAEN, ICAINV, ICAEN = 1 << 15, 1 << 14, 1 << 8, 1 << 6, 1 << 0


def l2_sw(dm: int) -> int:
    return 0xB80000 + (dm - 0x20000000) // 2


def ddr_sw(dm: int) -> int:
    assert 0x80A00000 <= dm < 0x81000000
    return 0x800000 + (dm - 0x80A00000) // 2


def nop48() -> list[tuple[str | None, str, str | None]]:
    return [(None, ".NOCOMPRESS;", None)] + [(None, "NOP;", None)] * 12 + [(None, ".COMPRESS;", None)]


# -- the shipped pieces: position-independent, one cache line each ----------------------------------------------------

def routine_text() -> str:
    """R0 = ROUTINE_K + R1 + (R1 - 1) + ... + 1 (R1 >= 1): a loop and a return, all in one 64 B line. Only R0 and R1 change:
    R2 is main's (the least warm time). (Probe 4: the sum starts at ROUTINE_K; probe 3 added it at the end through R2, and a
    16-bit add just before the RTS is one the runner decodes as a 48-bit compute.)"""
    return "\n".join([
        ".SECTION/PM seg_pmco;", ".GLOBAL ld_routine.;", "ld_routine.:",
        f"      R0 = {ROUTINE_K:#x};",
        "      R0 = R0 + R1;",
        "      R1 = R1 - 1;",
        "      IF NE JUMP (PC, -2);",
        ".NOCOMPRESS;", "      NOP;", ".COMPRESS;",
        "      RTS;", ""])


def stub_text() -> str:
    return "\n".join([".SECTION/PM seg_pmco;", ".GLOBAL ld_stub.;", "ld_stub.:",
                      f"      R0 = {STUB_K:#x};", "      RTS;", ""])


def rts_text() -> str:
    return "\n".join([".SECTION/PM seg_pmco;", ".GLOBAL ld_rts.;", "ld_rts.:", "      RTS;", ""])


def _obj(name: str) -> bytes:
    from ..image import sharc_object
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    return sharc_object.load_bytes(bytes.fromhex(spec["object_parcels_be"]))


def _line(name: str) -> bytes:
    b = _obj(name)
    if len(b) > 64:
        raise ValueError(f"{name} is {len(b)} B: more than one cache line")
    return b + bytes(64 - len(b))


def dest_image() -> bytes:
    """what the boot stream puts at L2_DEST and DDR_DEST: the stub's line, a line of zeros, then the sled (SLED_NOPS
    48-bit NOPs, an RTS, 128 B of zeros)"""
    rts = _obj("ldrts")
    return _line("ldstub") + bytes(DEST_BYTES - 64) + bytes(6 * SLED_NOPS) + rts + bytes(8 - len(rts)) + bytes(128)


TAIL_WORDS = 20                       # 80 B of zeros (48-bit NOPs) the gate writes after main (hwrules BRANCH-12)


def _w4(b: bytes) -> bytes:
    return b + bytes(-len(b) % 4)


def main_image() -> bytes:
    """main's code as shipped (no tail: the gate writes the zeros after it)"""
    b = _w4(_obj("ldmain"))
    if X_DM + len(b) + 4 * TAIL_WORDS > X_END:
        raise ValueError(f"ldmain ({len(b)} B and its tail) passes X_END")
    return b


def n_routine() -> int:
    return len(_w4(_obj("ldroutine"))) // 4


def n_stub() -> int:
    return len(_w4(_obj("ldstub"))) // 4


def _words(b: bytes) -> list[int]:
    assert len(b) % 4 == 0
    return list(struct.unpack(f"<{len(b) // 4}I", b))


def payload() -> bytes:
    """the routine, the stub, then main (each to a whole word; the first two at offsets main's code names; the gate sums
    all of it). The tables' chunk is in the image unpacked and the image is near the 2 MiB USB buffer: every byte counts"""
    return _w4(_obj("ldroutine")) + _w4(_obj("ldstub")) + main_image()


def n_main() -> int:
    return len(main_image()) // 4


def n_all() -> int:
    return len(payload()) // 4


def sum_words(b: bytes) -> int:
    return sum(_words(b)) & 0xFFFFFFFF


def pay_ddr() -> int:
    """the payload's DDR address: right after the tables that shipped before it"""
    from ..md import core as md_core
    from ..sampler import machines as SM
    from . import dsp
    return dsp.SMP_POOL_DDR + SM.TABLE_AREA + len(md_core.tables_bytes_base())


def routine_ddr() -> int:
    return pay_ddr()


def stub_ddr() -> int:
    return pay_ddr() + 4 * n_routine()


def main_ddr() -> int:
    return stub_ddr() + 4 * n_stub()


def go_cell() -> int:
    """the debug monitor's request word 1 (the address): a peek of GO_DDR writes it"""
    from . import mbx
    return mbx.pool_ddr() + 4


# -- the gate, wr_ldb (ldboot.asm, in L2 at LDB_DM): mbx.asm's exit jumps here --------------------------------------

def boot_program(return_sw: int) -> list[tuple[str | None, str, str | None]]:
    """R9, R10, R11, I0, I1 saved in mbx's five words (free once mbx has given them back) and given back at the end"""
    from . import mbx
    pay = pay_ddr()
    return [
        ("wr_ldb", f"DM({mbx.SAVE_R9:#x}) = R9;", None),
        (None, f"DM({mbx.SAVE_R10:#x}) = R10;", None),
        (None, f"DM({mbx.SAVE_R11:#x}) = R11;", None),
        (None, f"DM({mbx.SAVE_I0:#x}) = I0;", None),
        (None, f"DM({mbx.SAVE_I1:#x}) = I1;", None),
        (None, f"R9 = DM({ST:#x});", None),
        (None, "R9 = PASS R9;", None),
        (None, "IF NE JUMP {t};", "wr_ldb_run"),
        (None, f"R9 = {pay:#x};", None),                       # waiting: the payload's sum
        (None, "I0 = R9;", None),
        (None, f"R11 = {n_all()};", None),
        (None, "CALL {t};", "wr_ldb_sum"),
        (None, f"DM({CHK:#x}) = R10;", None),
        (None, f"R9 = {sum_words(payload()):#x};", None),
        (None, "COMP(R9, R10);", None),
        (None, "IF NE JUMP {t};", "wr_ldb_out"),               # not (yet) this build's: wait
        (None, f"R9 = {main_ddr():#x};", None),                # copy main to X
        (None, "I0 = R9;", None),
        (None, f"R9 = {X_DM:#x};", None),
        (None, "I1 = R9;", None),
        (None, f"R11 = {n_main()};", None),
        ("wr_ldb_cp", "R9 = DM(I0, M6);", None),
        (None, "DM(I1, M6) = R9;", None),
        (None, "R11 = R11 - 1;", None),
        (None, "IF NE JUMP {t};", "wr_ldb_cp"),
        (None, f"R11 = {TAIL_WORDS};", None),                 # then the zeros (48-bit NOPs) after it
        (None, "R9 = 0;", None),
        ("wr_ldb_z", "DM(I1, M6) = R9;", None),
        (None, "R11 = R11 - 1;", None),
        (None, "IF NE JUMP {t};", "wr_ldb_z"),
        (None, "R9 = 1;", None),
        (None, f"DM({ST:#x}) = R9;", None),
        (None, f"R10 = DM({mbx.pool_ddr():#x});", None),     # probe 3: the request in the pool now never counts as a go
        (None, f"DM({GO_LAST:#x}) = R10;", None),
        (None, "JUMP {t};", "wr_ldb_out"),
        ("wr_ldb_run", "R10 = 1;", None),                      # 1 or 5: run when asked; else (2, 3, 4) nothing
        (None, "COMP(R9, R10);", None),
        (None, "IF EQ JUMP {t};", "wr_ldb_gochk"),
        (None, "R10 = 5;", None),
        (None, "COMP(R9, R10);", None),
        (None, "IF NE JUMP {t};", "wr_ldb_out"),
        ("wr_ldb_gochk", f"R10 = DM({go_cell():#x});", None),  # probe 3: a peek of GO_STEP or GO_DDR ...
        (None, f"R11 = {GO_STEP:#x};", None),
        (None, "COMP(R10, R11);", None),
        (None, "IF EQ JUMP {t};", "wr_ldb_new"),
        (None, f"R11 = {GO_DDR:#x};", None),
        (None, "COMP(R10, R11);", None),
        (None, "IF NE JUMP {t};", "wr_ldb_out"),
        ("wr_ldb_new", f"R10 = DM({mbx.pool_ddr():#x});", None),   # ... that is a new request: one call
        (None, f"R11 = DM({GO_LAST:#x});", None),
        (None, "COMP(R10, R11);", None),
        (None, "IF EQ JUMP {t};", "wr_ldb_out"),
        (None, f"DM({GO_LAST:#x}) = R10;", None),
        (None, f"R10 = DM({CALLS:#x});", None),
        (None, "R10 = R10 + 1;", None),
        (None, f"DM({CALLS:#x}) = R10;", None),
        ("wr_ldb_ver", f"R9 = {X_DM:#x};", None),              # X still this build's main, word for word
        (None, "I0 = R9;", None),
        (None, f"R11 = {n_main()};", None),
        (None, "CALL {t};", "wr_ldb_sum"),
        (None, f"R9 = {sum_words(main_image()):#x};", None),
        (None, "COMP(R9, R10);", None),
        (None, "IF EQ JUMP {t};", "wr_ldb_go"),
        (None, "R9 = 3;", None),
        (None, f"DM({ST:#x}) = R9;", None),
        (None, "JUMP {t};", "wr_ldb_out"),
        ("wr_ldb_go", "FLUSH CACHE;", None),
        (None, "SYNC;", None),
        (None, f"R9 = DM({ST:#x});", None),
        (None, f"CALL {X_SW:#x};", None),                     # main: R9 in (1 first), R9 out (5 or 4)
        (None, f"DM({ST:#x}) = R9;", None),
        *out_program(),
        ("wr_ldb_ret", f"I0 = DM({mbx.SAVE_I0:#x});", None),
        (None, f"I1 = DM({mbx.SAVE_I1:#x});", None),
        (None, f"R9 = DM({mbx.SAVE_R9:#x});", None),
        (None, f"R10 = DM({mbx.SAVE_R10:#x});", None),
        (None, f"R11 = DM({mbx.SAVE_R11:#x});", None),
        (None, f"JUMP {return_sw:#x};", None),
        ("wr_ldb_sum", "R10 = 0;", None),                      # R10 = the sum of R11 words from I0
        ("wr_ldb_sl", "R9 = DM(I0, M6);", None),
        (None, "R10 = R10 + R9;", None),
        (None, "R11 = R11 - 1;", None),
        (None, "IF NE JUMP {t};", "wr_ldb_sl"),
        (None, "RTS;", None),
    ]


def page0_sources() -> tuple[int, ...]:
    """page 0: ST, CHK, the DSP peek's request words 0 and 1 as the DSP reads them, the last request mbx served, main's calls
    (probe 3; probe 2 had AMP ON/OFF's pool word there), the gate's block count"""
    from . import mbx
    return (ST, CHK, mbx.pool_ddr(), mbx.pool_ddr() + 4, mbx.LAST, CALLS, CNT)


def out_program() -> list[tuple[str | None, str, str | None]]:
    """at wr_ldb_out (every block, every path): CNT += 1; every OUT_EVERY-th block with MBX_DUE 0, page p = (CNT / OUT_EVERY)
    mod OUT_PAGES into MBX_UNITS (the seq, then 7 words as low / high halves) and MBX_DUE = 1. R9, R10, R11, I0, I1 only"""
    from ..sampler import machines as SM
    from . import mbx
    sh = OUT_EVERY.bit_length() - 1
    src = page0_sources()
    p = [("wr_ldb_out", f"R9 = DM({CNT:#x});", None), (None, "R9 = R9 + 1;", None), (None, f"DM({CNT:#x}) = R9;", None),
         (None, f"R10 = {OUT_EVERY - 1};", None), (None, "R10 = R9 AND R10;", None), (None, "IF NE JUMP {t};", "wr_ldb_ret"),
         (None, f"R10 = DM({SM.MBX_DUE:#x});", None), (None, "R10 = PASS R10;", None), (None, "IF NE JUMP {t};", "wr_ldb_ret")]
    for k, a in enumerate(src):                                  # stage page 0 (cheap: 7 loads, every 4th block)
        p += [(None, f"R10 = DM({a:#x});", None), (None, f"DM({STAGE0 + 4 * k:#x}) = R10;", None)]
    p += [(None, f"R9 = LSHIFT R9 BY {-sh};", None), (None, f"R10 = {OUT_PAGES - 1};", None),
          (None, "R9 = R9 AND R10;", None),                       # R9 = the page
          (None, f"R10 = {STAGE0:#x};", None), (None, "R9 = PASS R9;", None), (None, "IF EQ JUMP {t};", "wr_ldb_pg"),
          (None, "R10 = LSHIFT R9 BY 5;", None),                                                    # 32 p
          (None, "R11 = LSHIFT R9 BY 2;", None), (None, "R10 = R10 - R11;", None),                   # 28 p
          (None, f"R11 = {RES_DM - 28:#x};", None), (None, "R10 = R10 + R11;", None),                # RES + 28 (p - 1)
          ("wr_ldb_pg", "I0 = R10;", None),
          (None, f"R10 = {SM.MBX_UNITS:#x};", None), (None, "I1 = R10;", None),
          (None, "R10 = LSHIFT R9 BY 8;", None), (None, f"R11 = {OUT_TAG:#x};", None), (None, "R10 = R10 OR R11;", None),
          (None, f"R11 = DM({ST:#x});", None), (None, "R9 = 0xFF;", None), (None, "R11 = R11 AND R9;", None),
          (None, "R10 = R10 OR R11;", None), (None, "DM(I1, M6) = R10;", None),                       # unit 1: the seq
          (None, f"R11 = {mbx.RAW_WORDS};", None),
          ("wr_ldb_ow", "R9 = DM(I0, M6);", None),
          (None, "R10 = LSHIFT R9 BY 16;", None), (None, "R10 = LSHIFT R10 BY -16;", None), (None, "DM(I1, M6) = R10;", None),
          (None, "R10 = LSHIFT R9 BY -16;", None), (None, "DM(I1, M6) = R10;", None),
          (None, "R11 = R11 - 1;", None), (None, "IF NE JUMP {t};", "wr_ldb_ow"),
          (None, "R10 = 1;", None), (None, f"DM({SM.MBX_DUE:#x}) = R10;", None)]
    return p


# -- main, shipped, run at X_DM ----------------------------------------------------------------------------------------

MS = {n: SAVE_DM + 4 * k for k, n in enumerate(
    ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "I0", "I1", "I4", "I12", "TWBI", "TINV"))}
RES = {"step": RES_DM, "magic": RES_DM + 4, "cfg": RES_DM + 8,
       "l1": RES_DM + 80, "l2": RES_DM + 112, "ddr": RES_DM + 144, "sl2": RES_DM + 176, "sddr": RES_DM + 184}
assert RES["sddr"] + 8 == SAVE_DM and MS["TINV"] + 4 <= 0x270000


def _set_i(i: int, value: int) -> list[tuple[str | None, str, str | None]]:
    return [(None, f"R0 = {value:#x};", None), (None, f"I{i} = R0;", None)]


def _step_done(n: int) -> list[tuple[str | None, str, str | None]]:
    return [(None, f"R0 = {n};", None), (None, f"DM({RES['step']:#x}) = R0;", None), (None, "JUMP {t};", "m_ret5")]


def call_places() -> tuple[int, ...]:
    """the sw of every place main calls: L1, L2, L2's sled, DDR, DDR's sled"""
    return (L1_DEST // 2, l2_sw(L2_DEST), l2_sw(L2_SLED), ddr_sw(DDR_DEST), ddr_sw(DDR_SLED))


def _dest_args(dm: int, sw: int, res: int, write_stub: int) -> list[tuple[str | None, str, str | None]]:
    return [(None, f"R6 = {dm:#x};", None), (None, f"R7 = {sw - 1:#x};", None), (None, f"R8 = {write_stub};", None),
            *_set_i(1, res)]


def main_program() -> list[tuple[str | None, str, str | None]]:
    regs = ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "I0", "I1", "I4", "I12")
    p: list[tuple[str | None, str, str | None]] = [("m_entry", f"DM({MS['R0']:#x}) = R0;", None)]
    p += [(None, f"DM({MS[r]:#x}) = {r};", None) for r in regs[1:]]
    p += [(None, "R0 = 1;", None), (None, "COMP(R9, R0);", None), (None, "IF NE JUMP {t};", "m_go"),
          *_set_i(4, RES_DM), (None, "R2 = 48;", None), (None, "CALL {t};", "m_zeros"),     # first call: RES cleared
          (None, f"R0 = {LDP1:#x};", None), (None, f"DM({RES['magic']:#x}) = R0;", None),
          *_step_done(1)]
    p += [("m_go", f"R0 = DM({RES['step']:#x});", None)]
    for k in range(1, 6):
        p += [(None, f"R2 = {k};", None), (None, "COMP(R0, R2);", None), (None, "IF EQ JUMP {t};", f"m_s{k}")]
    p += [(None, "JUMP {t};", "m_ret5")]
    p += [("m_s1", "NOP;", None), *_dest_args(L1_DEST, L1_DEST // 2, RES["l1"], 1),
          (None, "CALL {t};", "m_dtest"), *_step_done(2)]
    p += [("m_s2", "NOP;", None), *_dest_args(L2_DEST, l2_sw(L2_DEST), RES["l2"], 0),
          (None, "CALL {t};", "m_dtest"), *_step_done(3)]
    p += [("m_s3", f"R0 = DM({RES['l2'] + 8:#x});", None), (None, f"R2 = {EXPECT:#x};", None), (None, "COMP(R0, R2);", None),
          (None, "IF NE JUMP {t};", "m_s3x"),
          (None, f"R7 = {l2_sw(L2_SLED) - 1:#x};", None), *_set_i(1, RES["sl2"]), (None, "CALL {t};", "m_stest"),
          ("m_s3x", "NOP;", None), *_step_done(4)]
    p += [("m_s4", f"R0 = DM({go_cell():#x});", None), (None, f"R2 = {GO_DDR:#x};", None), (None, "COMP(R0, R2);", None),
          (None, "IF NE JUMP {t};", "m_ret5"),
          *_dest_args(DDR_DEST, ddr_sw(DDR_DEST), RES["ddr"], 0), (None, "CALL {t};", "m_dtest"), *_step_done(5)]
    p += [("m_s5", f"R0 = DM({RES['ddr'] + 8:#x});", None), (None, f"R2 = {EXPECT:#x};", None), (None, "COMP(R0, R2);", None),
          (None, "IF NE JUMP {t};", "m_s5x"),
          (None, f"R7 = {ddr_sw(DDR_SLED) - 1:#x};", None), *_set_i(1, RES["sddr"]), (None, "CALL {t};", "m_stest"),
          ("m_s5x", "R0 = 6;", None), (None, f"DM({RES['step']:#x}) = R0;", None),     # done: the gate stops
          (None, "R9 = 4;", None), (None, "JUMP {t};", "m_out")]
    p += [("m_ret5", "R9 = 5;", None)]
    p += [("m_out", f"R0 = DM({MS['R0']:#x});", None)]
    p += [(None, f"{r} = DM({MS[r]:#x});", None) for r in regs[1:]]
    p += [(None, "RTS;", None)]
    p += _dtest() + _stest() + _helpers()
    return p


def _dtest() -> list[tuple[str | None, str, str | None]]:
    """R6 = the place (DM), R7 = its sw - 1, I1 = its 8 result words, R8 = 1: write the stub there first (L1)"""
    timed = [(None, "R3 = EMUCLK;", None), (None, "CALL {t};", "m_calld"), (None, "R4 = EMUCLK;", None),
             (None, "R4 = R4 - R3;", None)]
    p = [("m_dtest", "R8 = PASS R8;", None), (None, "IF EQ JUMP {t};", "m_dt1"),
         (None, f"R0 = {stub_ddr():#x};", None), (None, "I0 = R0;", None), (None, "I4 = R6;", None),
         (None, f"R2 = {n_stub()};", None), (None, "CALL {t};", "m_copy"),
         (None, f"R2 = {32 - n_stub()};", None), (None, "CALL {t};", "m_zeros"),
         ("m_dt1", "CALL {t};", "m_maint"),
         (None, "CALL {t};", "m_calld"), (None, "DM(I1, M6) = R0;", None),                     # a: the stub
         (None, f"R0 = {routine_ddr():#x};", None), (None, "I0 = R0;", None), (None, "I4 = R6;", None),
         (None, f"R2 = {n_routine()};", None), (None, "CALL {t};", "m_copy"), (None, "SYNC;", None),
         (None, "CALL {t};", "m_calld"), (None, "DM(I1, M6) = R0;", None),                     # b: SYNC only
         (None, "CALL {t};", "m_maint"),
         *timed, (None, "DM(I1, M6) = R0;", None), (None, "DM(I1, M6) = R4;", None),            # c, cold
         (None, "R2 = 0x7fffffff;", None)]
    for _ in range(3):
        p += [*timed, (None, "R2 = MIN(R2, R4);", None)]
    p += [(None, "DM(I1, M6) = R2;", None),
          (None, f"R0 = DM({MS['TWBI']:#x});", None), (None, "DM(I1, M6) = R0;", None),
          (None, f"R0 = DM({MS['TINV']:#x});", None), (None, "DM(I1, M6) = R0;", None),
          (None, "RTS;", None)]
    return p


def _stest() -> list[tuple[str | None, str, str | None]]:
    """R7 = the sled's sw - 1, I1 = its 2 result words: invalidate, then a cold run and a warm run"""
    timed = [(None, "R3 = EMUCLK;", None), (None, "CALL {t};", "m_calld"), (None, "R4 = EMUCLK;", None),
             (None, "R4 = R4 - R3;", None)]
    return [("m_stest", "CALL {t};", "m_maint"), *timed, (None, "DM(I1, M6) = R4;", None),
            *timed, (None, "DM(I1, M6) = R4;", None), (None, "RTS;", None)]


def _helpers() -> list[tuple[str | None, str, str | None]]:
    # calld: R1 = ROUTINE_N, then a direct CALL of the place R7 names (its sw - 1); R5 is free here (maint sets it before
    # use). (Probe 4, 2026-12-12: this was `I12 = R7; CALL (M14, I12)`. selas writes that line's 32-bit form with the
    # CALL bit where the SHARC+ reads (LA): a JUMP that pops the PC stack, so the place's RTS came back two levels up, past
    # every result store; probe 3's rows stayed 0 on the DN2 and in the runner alike. INDIRECT_CALL refuses the form.)
    p = [("m_calld", f"R1 = {ROUTINE_N};", None)]
    for k, sw in enumerate(call_places()):
        p += [(None, f"R5 = {sw - 1:#x};", None), (None, "COMP(R7, R5);", None), (None, "IF EQ JUMP {t};", f"m_cd{k}")]
    p += [(None, "R0 = 0;", None), (None, "RTS;", None)]                  # not a place of the probe's: no call
    for k, sw in enumerate(call_places()):
        p += [(f"m_cd{k}", f"CALL {sw:#x};", None), (None, "RTS;", None)]
    p += [
         # R2 words from I0 to I4. (Probe 3, 2026-12-12: until now the comment above sat at the end of this line and swallowed
         # the store and the count: m_copy was a load and a jump on stale flags, an endless read through memory; step 1, the
         # first that copies, stopped the DSP on the DN2 (probe 2: the link froze after main's first calls).)
         ("m_copy", "R0 = DM(I0, M6);", None), (None, "DM(I4, M6) = R0;", None), (None, "R2 = R2 - 1;", None),
         (None, "IF NE JUMP {t};", "m_copy"), (None, "RTS;", None),
         ("m_zeros", "R0 = 0;", None),                                  # R2 words of zeros from I4
         ("m_zl", "DM(I4, M6) = R0;", None), (None, "R2 = R2 - 1;", None), (None, "IF NE JUMP {t};", "m_zl"),
         (None, "RTS;", None),
         # maint: the data cache written back and invalidated, then the instruction cache invalidated, each timed;
         # then the conflict cache flushed and the write buffers drained; RTS refetches (PRM 9-3)
         ("m_maint", f"R4 = {DMCAWB | DMCAINV:#x};", None), (None, f"R5 = {DMCAEN:#x};", None),
         (None, "R3 = EMUCLK;", None), (None, "CALL {t};", "m_l1c"), (None, "R0 = EMUCLK;", None),
         (None, "R0 = R0 - R3;", None), (None, f"DM({MS['TWBI']:#x}) = R0;", None),
         (None, f"R4 = {ICAINV:#x};", None), (None, f"R5 = {ICAEN:#x};", None),
         (None, "R3 = EMUCLK;", None), (None, "CALL {t};", "m_l1c"), (None, "R0 = EMUCLK;", None),
         (None, "R0 = R0 - R3;", None), (None, f"DM({MS['TINV']:#x}) = R0;", None),
         (None, "FLUSH CACHE;", None), (None, "SYNC;", None), (None, "RTS;", None),
         # l1c: SHL1C_CFG |= R4 if (CFG & R5) (the cache is on), then CFG as it was
         ("m_l1c", f"R0 = DM({SHL1C_CFG:#x});", None), *nop48(),
         (None, f"DM({RES['cfg']:#x}) = R0;", None),
         (None, "R2 = R0 AND R5;", None), (None, "IF EQ JUMP {t};", "m_l1cx"),
         (None, "R2 = R0 OR R4;", None),
         (None, f"DM({SHL1C_CFG:#x}) = R2;", None), *nop48(),
         (None, f"DM({SHL1C_CFG:#x}) = R0;", None), *nop48(),
         ("m_l1cx", "RTS;", None)]
    return p


# -- assembly text -----------------------------------------------------------------------------------------------------

BRANCH_WORDS = ("JUMP", "CALL", "RTS")


def labels(prog) -> dict[str, int]:
    """label -> instruction index (directives are not instructions)"""
    out, k = {}, 0
    for lab, text, _t in prog:
        if lab:
            out[lab] = k
        if not text.startswith("."):
            k += 1
    return out


def asm_text(prog, title: str, entry_sw: int, offsets: list[int] | None = None,
             by: str = "scripts/gen_ldprobe.py from dnfw.waverider.ldprobe") -> str:
    idx = labels(prog)
    lines = [f"// {title}", f"// GENERATED by {by}; do not edit by hand.", "",
             ".SECTION/PM seg_pmco;", ""]
    for lab, text, tgt in prog:
        if lab:
            lines += [f".GLOBAL {lab}.;", f"{lab}.:"]
        if text.startswith("."):
            lines.append(text)
        elif tgt:
            sw = entry_sw + (offsets[idx[tgt]] // 2 if offsets else 0)
            lines.append(f"      {text.format(t=hex(sw))}                  // -> {tgt}.")
        else:
            lines.append(f"      {text}")
    lines.append(".ld..end:")
    return "\n".join(lines) + "\n"


INDIRECT_CALL = re.compile(r"\bCALL\s*\(\s*M\d+\s*,\s*I\d+\s*\)", re.I)


def check_branches(prog, offsets: list[int], total: int) -> list[str]:
    """hwrules' BRANCH-WIN (two branch starts under 3 short words apart) on the assembled offsets; and no register-indirect
    CALL (selas's 32-bit form of it is a JUMP (LA) on the SHARC+: probe 3, 2026-12-12)"""
    out, prev = [], None
    ins = [t for _l, t, _g in prog if not t.startswith(".")]
    out += [f"INDIRECT-CALL: {t}" for t in ins if INDIRECT_CALL.search(t)]
    for k, text in enumerate(ins):
        if any(w in text for w in BRANCH_WORDS):
            sw = offsets[k] // 2
            if prev is not None and 0 < sw - prev[0] < 3:
                out.append(f"BRANCH-WIN: {prev[1]} / {text}")
            prev = (sw, text)
    return out
