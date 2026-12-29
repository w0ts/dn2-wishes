"""The lamp ABI 1.0's imports (docs/design/dsp-load/plugins.md 12.2): what a lamp's DSP unit uses of the base, by number.

A unit refers to the base in two ways that the base may move from build to build:
  code   a JUMP or CALL to one of the base's routines (24-bit field: bytes 4, 5, 2 of the 48-bit instruction);
  block  a data word of one of the base's blocks (32-bit field: bytes 4, 5, 2, 3), DM(addr) or a register load.
Each one is an entry of IMPORTS, numbered in its order: 1.0's code entries, 1.0's blocks, then what each later version adds,
code or block (LATER). A released lamp holds the numbers, so the list is append-only in lamp_abi.json's 1.x entries; what an entry means is frozen: a routine's contract (its registers in and
out, what it touches), a block's fields (lamp_abi.json "blocks": the byte offsets lamps read or write, each with its
size). The addresses are not: lamps.c fills them in at power-on from LD_IMPORTS (this build's `base_table`).

In a lamp (unit entry version 3, dnfw.waverider.reloc) the field of each reference holds its LINK value, a window no
unit names otherwise (code: CODE_LINK + index; a block: DATA_LINK + index << DATA_SHIFT + the field's offset), and an
import word after the record says where: index << IDX_SHIFT | the instruction's byte offset, IMP_DATA set for a block.
lamps.c checks the window, then writes the base's address in; the DSP's loader never sees an import.

`unit_refs` finds every reference of a generated unit (u_<slug>.asm with its .json) exactly: each literal outside the
unit's own span in a JUMP / CALL, a DM / PM address or a register load is either an import or refused (ImportError);
the instruction holding it is found by the assembly's line order (loader._label_sw's rule) and its field checked.
"""
from __future__ import annotations

import dataclasses
import functools
import json
import pathlib
import re

SHARC = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "sharc"

IDX_SHIFT = 20                              # an import word: index << 20 | byte offset (a unit's code is under 1 MiB)
OFF_MASK = (1 << IDX_SHIFT) - 1
IMP_DATA = 1 << 31                          # the reference is a block's (32-bit field); clear: code (24-bit field)
IDX_MAX = 0x7FF                             # 11 bits: bits 20..30
CODE_LINK = 0xE00000                        # code import i links at CODE_LINK + i (24 bits; no unit's code is there)
DATA_LINK = 0xA0000000                      # block import i links at DATA_LINK + (i << DATA_SHIFT) + offset: up to
DATA_SHIFT = 22                             # 0xC0000000 for 128 imports; a block's window: 4 MiB
DATA_SPAN = 1 << DATA_SHIFT


class ImportError_(ValueError):
    """a unit refers to the base in a way the import list does not name"""


@dataclasses.dataclass(frozen=True)
class Code:
    name: str                               # the base's label (its stem: the generators number labels _NNN)
    span: str                               # the base span it is in ("" a fixed address: stock 1.12's)
    about: str
    fixed: int = 0                          # stock's entry (span "")


@dataclasses.dataclass(frozen=True)
class Block:
    name: str
    anchor: int                             # its base address in this build (see ANCHOR_SRC)
    extent: int                             # the bytes a literal may fall in to be this block's (classification only)
    about: str


# -- the list, in index order: 1.0's code entries, 1.0's blocks (both closed: 1.0 is released), then LATER, append-only ---
CODE_10: tuple[Code, ...] = (                    # (2026-12-22, the shrink pass: no unit calls service 0, kept: the services are CODE[:8] in ABI_DSP order)
    Code("wr_in_abi_none", "inserts", "DSP service 0: none (returns)"),
    Code("wr_in_abi_exp2", "inserts", "DSP service: 2^x"),
    Code("wr_in_abi_fz_peak", "inserts", "DSP service: the fuzz's peak follower"),
    Code("wr_in_abi_recip", "inserts", "DSP service: 1 / x"),
    Code("wr_in_abi_sine", "inserts", "DSP service: sine"),
    Code("wr_in_abi_ins_auto_pre", "inserts", "DSP service: the insert's automation, before"),
    Code("wr_in_abi_ins_auto_post", "inserts", "DSP service: the insert's automation, after"),
    Code("wr_in_abi_tp_sat", "inserts", "DSP service: the tape saturation"),
    Code("wr_pk_md_init_end", "perc", "PERC: a machine unit's init step ends here"),
    Code("wr_pk_md_trig_end", "perc", "PERC: a machine unit's trig step ends here"),
    Code("wr_pk_md_render_end", "perc", "PERC: a machine unit's render step ends here"),
    Code("wr_pk_md_host_end", "perc", "PERC: a machine unit's host step ends here"),
    Code("wr_pk_md_init_3", "perc2b", "PERC: MACHINEDRUM's init, its third part"),
    Code("wr_pk_sub_recip", "perc", "PERC helper: 1 / x"),
    Code("wr_pk_sub_exp2", "perc", "PERC helper: 2^x"),
    Code("wr_pk_sub_trx_coefs", "perc", "PERC helper: TRX's coefficients"),
    Code("wr_pk_sub_pl_sinp", "perc", "PERC helper: PLAITS' sine"),
    Code("wr_pk_sub_pldk_exp2", "perc", "PERC helper: the PLAITS / digikit 2^x"),
    Code("wr_pk_sub_pldk_soft", "perc", "PERC helper: the PLAITS / digikit soft clip"),
    Code("wr_pk_sub_pldk_svfset", "perc", "PERC helper: the PLAITS / digikit SVF's coefficients"),
    Code("wr_pk_sub_pldk_svf", "perc", "PERC helper: the PLAITS / digikit SVF"),
    Code("wr_pk_sub_a2rc", "perc", "PERC helper: ANALOG 2's RC"),
    Code("wr_pk_sub_a2inc", "perc", "PERC helper: ANALOG 2's phase increment"),
    Code("wr_pk_sub_fm_ramped", "perc", "PERC helper: FM's ramped level"),
    Code("wr_pk_sub_fm_feedback", "perc", "PERC helper: FM's feedback"),
    Code("wr_pk_sub_fm_level", "perc", "PERC helper: FM's level"),
    Code("wr_pk_sub_fm_carrier2", "perc", "PERC helper: FM's second carrier"),
    Code("wr_pk_sub_fm_decimate", "perc", "PERC helper: FM's decimator"),
    Code("wr_ip_sub_exp2", "inspost", "the post inserts' helper: 2^x"),
    Code("wr_ip_sub_recip", "inspost", "the post inserts' helper: 1 / x"),
    Code("wr_ip_sub_sine", "inspost", "the post inserts' helper: sine"),
    Code("wr_ip_sub_span", "inspost", "the post inserts' helper: span"),
    Code("wr_a2f_slot", "a2f", "a2f.asm's one copy of a slot's work (FILTER 2 hands a slot on)"),
    Code("wr_f2_gnone", "f2", "f2.asm's absent genie: the fade, the registers back, back to the chain"),
    Code("stock_reverb", "", "stock 1.12's reverb, entered as the bus called it (FDN8's way out to stock)", 0xB836BC),
    Code("stock_delay", "", "stock 1.12's delay, entered as the bus called it (XDLY's way out to stock)", 0xB8482C),
)


BLOCKS_10: tuple[Block, ...] = (
    Block("stock112", 0x240000, 0x2C000, "stock 1.12's own words: ENGINE, the AMP levels, the engine's input block, the "
          "filter envelope's delays, the frame copy, triggers and note-offs, the frame image's FX routing (fixed while "
          "the base is stock 1.12)"),
    Block("walk", 0x26FC00, 0x300, "the RIFT walk's words (dnfw.rift.walk WORDS): T, RET, FRESH, the FX machines' words"),
    Block("ldwords", 0x26FF00, 0x50, "the loader's words (dnfw.waverider.loader LDS): the insert genies' run counts"),
    Block("a2f", 0x2DD600, 0x800, "the A2 filter pass's words (dnfw.engines.analog2.filters.program STATE)"),
    Block("perc", 0x2DDE80, 0x180, "PERC's scratch (dnfw.waverider.dsp PERC_SCRATCH_DM)"),
    Block("clock", 0x2DE000, 0x140, "the guard, idle_load's words, the block counter, MARK0 (dnfw.perc.guard GUARD)"),
    Block("para", 0x2E0E44, 0xF0, "PARA's words (dnfw.waverider.dsp PARA_DM)"),
    Block("ins", 0x2E3000, 0xA80, "the insert pass's words (dnfw.waverider.dsp INS_STATE_DM)"),
    Block("post", 0x2E3A80, 0x580, "the post insert pass's words (dnfw.waverider.dsp POST_STATE_DM)"),
    Block("bus", 0x2E4050, 0x1380, "the bus pass's L1 stores of the FDN8 and XDLY instances (dnfw.inserts.bus FD_L1)"),
    Block("mnm", 0x2E5400, 0x1000, "the Monomachine render scratch and the bus pass's transient words (dnfw.waverider.dsp "
          "MNM_RENDER_DM)"),
    Block("fdn8", 0x2E6400, 0xA00, "FDN8's words, shared by its host and its genie (dnfw.fdn8.program STATE)"),
    Block("xdly", 0x2E6E00, 0x200, "XDLY's words, shared by its host and its genie (dnfw.waverider.dsp XDLY_STATE_DM)"),
    Block("mdstate", 0x2E7000, 0x9000, "the L1 state of MACHINEDRUM and the FM engines (dnfw.waverider.dsp MD_STATE_DM)"),
    Block("mdtables", 0x82000000, 0x80000, "the Machinedrum ROM's tables and the shipped tables in DDR (dnfw.waverider.dsp "
          "MD_TABLES_DDR, dnfw.md.core TABLE_LAYOUT)"),
    Block("plaitsbig", 0x82600000, 0x80000, "PLAITS' big buffers in DDR, 32 KB a voice (dnfw.engines.plaits.plk BIG_DDR)"),
    Block("fdn8ring", 0x82400000, 0x40000, "FDN8's delay ring in DDR, shared by its host and its genie (dnfw.fdn8.program RING)"),
    Block("f2ddr", 0x82C00000, 0x90000, "FILTER 2's DDR: the comb rings, the stock types' states, LEGACY's scratch, PAR's "
          "input (dnfw.filter2.design DDR_LO)"),
    Block("busrings", 0x82800000, 0x400000, "the bus's FDN8 instances' rings in DDR, 512 KB each (dnfw.inserts.design "
          "FDN8_RING_DDR)"),
    Block("stockddr", 0x80000000, 0x400000, "stock 1.12's DDR, as stock lays it out: the send FX's states (the reverb's, "
          "the delay's at dnfw.xdly.design STOCK_STATE), the track buffers"),
    Block("percl2", 0x200A4000, 0x6000, "PERC's L2 scratch from dnfw.waverider.dsp MNM_SCRATCH_L2: the diffusers' rings, "
          "the scratch words, the P-I tables (PIRS_TAB_L2)"),
    Block("side", 0x200ADB00, 0x800, "the slots' side blocks (dnfw.engines.drone.drone SIDE_L2)"),
    Block("picurve", 0x200B8800, 0x800, "the P-I curve (dnfw.waverider.dsp PI_CURVE_L2)"),   # (2.1: 0x200B5600 until the dt2 lamp)
)


def _later() -> tuple[Code | Block, ...]:
    """what 1.1 adds (2026-12-25), FILTER 2's unit's: with our voice chain the ANALOG models on two lanes at once (dnfw.filter2.analogs),
    and with stereo samples too its right sides (dnfw.filter2.sides). A tree made with a switch off has not all of them: its lamp ABI
    is 1.0 (lamp.abi)"""
    from ..filter2 import sides
    from ..voicechain import live as chain
    if not chain.chain_on():
        return ()
    half = Code("wr_a2f_half", "a2f", "a2f.asm's models' one entry (FILTER 2's pairs)")
    if not sides.on():
        return (half,)
    return (half,
            Block("vcright", chain.BLOCKS, chain.END - chain.BLOCKS, "the voice chain's right sides' blocks, 128 B a voice (dnfw.voicechain.live BLOCKS)"),
            Block("f2right", sides.DDR, sides.DDR_BYTES, "FILTER 2's right sides in DDR: histories, inputs, ANALOG states, the combs' "
                  "delays (dnfw.filter2.sides DDR)"),
            # 2026-12-25 (the User: 1.1 is not released, so it may still grow): SOPHIE's exp2 written out reads the table
            Block(PERC_EXP2, _dsp().PERC_EXP2_DM, PERC_EXP2_BYTES, "PERC's exp2 table, its L1 copy: 513 f32, 2^x for "
                  "x in -16..16, 1/16 apart (dnfw.waverider.dsp PERC_EXP2_DM, dnfw.perc.machines table_exp2)"),
            # 2026-12-25 (claude/englamp step 1, docs/design/dsp-load/engines-lamp.md 3): two places 1.0's units already bind to
            # with no import, out of sight of the check until import_scope: FILTER 2's L1 data, the sample pool's control words
            # and the voice chain's L1 words. (The pool's TABLE_AREA, which u_mde reads from PERC's constant pool, is left out:
            # naming it makes the pool-note rule refuse u_mde until dnfw.perc.cpool keeps that load immediate, a code change)
            Block(F2_L1, _f2().L1B2_LO, _f2().L1B2_HI - _f2().L1B2_LO, "FILTER 2's L1 data in block 2: the slots' states (16 x "
                  "48 B) and its other words (dnfw.filter2.design L1B2_LO .. L1B2_HI)"),
            Block(POOL_CTL, _sm().POOL_DDR + _sm().TABLE_READY, _sm().REC_END - _sm().TABLE_READY, "the sample pool's "
                  "control words in DDR, TABLE_READY to its end: READY, TAPE's page, the levels' want word, the slices, the "
                  "preview table, the inserts' area 2 (dnfw.sampler.machines POOL_DDR + TABLE_READY .. + REC_END)"),
            Block(VC_L1, chain.WORK, chain.L1_END - chain.WORK, "the voice chain's L1 words in block 2: the pairs' work, "
                  "MASK (the voices with a right side), MATCH (dnfw.voicechain.live WORK .. L1_END)"),
            *_dt2(), *_ins_lbuf(), *_cmp3())


def _ins_lbuf() -> tuple[Block, ...]:
    """(1.1, 2026-12-26, claude/abcfast; 1.1 is in no release yet) the insert pass's L1 block scratch LBUF: TAPE's saturation two
    samples at a time (dnfw.inserts.program TAPE_SIMD) keeps its y there between its SIMD pass and the ring's copy (a SIMD store
    reaches no DDR ring)"""
    from ..inserts import program as INS
    return (Block(INS_LBUF, INS.LBUF, 4 * INS.D.BLOCK, "the insert pass's L1 block scratch, 32 floats: TAPE's y between its "
                  "two passes (dnfw.inserts.program LBUF)"),)


def _cmp3() -> tuple[Code | Block, ...]:
    """(2.2.0; lamp ABI 1.2, in no release yet, grew by these four: main's go 2026-12-28) what CMP3's unit (u_cmp3, the
    wish-fx lamp; dnfw.cmp3) names in the base: stock 1.12's compressor, its way out while MAGIC is off; stock's compressor
    tables in L1 it reads (the ratios, ATK, REL, MIX, SCF); its own words and its block buffers (dnfw.cmp3.design PAR ..
    WORDS_END, BUFS .. BUFS_END: written by the unit only, no boot span)"""
    from ..cmp3 import design as C3
    if not C3.GENIE:
        return ()
    return (Code(CMP3_STOCK, "", "stock 1.12's master compressor, entered as the master called it (CMP3's way out to stock)",
                 C3.STOCK_COMP),
            Block(CMP3_TAB, C3.TAB, 4 * C3.TAB_WORDS, "stock's master compressor tables in L1: 1/r of the ratios, ATK, REL, MIX, "
                  "the side-chain filter (dnfw.cmp3.design TAB)"),
            Block(CMP3_L1, C3.PAR, C3.WORDS_END - C3.PAR, "CMP3's parameter block and words in L1 block 2 (dnfw.cmp3.design PAR "
                  ".. WORDS_END)"),
            Block(CMP3_BUF, C3.BUFS, C3.BUFS_END - C3.BUFS, "CMP3's block buffers in L1, 13 x 128 B (dnfw.cmp3.design BUFS .. "
                  "BUFS_END)"))


CMP3_STOCK, CMP3_TAB, CMP3_L1, CMP3_BUF = "stock_comp", "cmp3tab", "cmp3l1", "cmp3buf"     # (2.2.0) CMP3's unit's


def _dt2() -> tuple[Code | Block, ...]:
    """(1.1, claude/englamp step 2, docs/design/dsp-load/engines-lamp.md 3) what the sample engines' unit (dnfw.sampler.dt2lamp)
    names in the base: its way back to out_guard, and the foundation's words it shares with smp.asm and the ColdFire"""
    from ..sampler import dt2lamp
    if not dt2lamp.ENABLED:
        return ()
    d = _dsp()
    from ..inserts import program as INS
    from ..sampler import program as SP, stretch
    return (Code(dt2lamp.BACK, "smp", "smp.asm: a sample voice's way back, to out_guard (the dt2 unit's last JUMP)"),
            Block(SMP_VOICE, d.SMP_STATE_DM, 16 * SP.STATE_STRIDE, "the 16 sample voices' state, 128 B each (dnfw.sampler.program V; "
                  "dnfw.waverider.dsp SMP_STATE_DM)"),
            Block(SMP_SC, d.SMP_SCRATCH_DM, 0x100, "the sample machines' scratch words (dnfw.sampler.program SC_WORDS, Layout.C; "
                  "dnfw.waverider.dsp SMP_SCRATCH_DM)"),
            Block(SMP_DEC, d.SMP_DEC_DM, SP.RELATCH + 16 * 16 - d.SMP_DEC_DM, "the sample voices' decimators (16 x 48 B), the "
                  "decimator's table and gain (DTAB), the taps line, then RELATCH (16 B a slot) (dnfw.waverider.dsp SMP_DEC_DM .. "
                  "dnfw.sampler.program RELATCH)"),
            Block(SMP_TAB, d.SMP_TABLES_DM, SP.POLY_BYTES, "the interpolator's polyphase rows in L1 block 3 (dnfw.sampler.program "
                  "tables_bytes, dnfw.waverider.dsp SMP_TABLES_DM)"),
            Block(PRE_TAB, INS.PRE_TAB, 0x40, "the inserts before the chain, a word a track (dnfw.inserts.program PRE_TAB): what "
                  "keeps a voice mono (dnfw.sampler.stereo.allowed)"),
            Block(ST_JOB, stretch.TEMPLATE, stretch.AT + stretch.ROOM - stretch.TEMPLATE, "STRETCH's search: its template, "
                  "sums and JOB words in L2 (dnfw.sampler.stretch TEMPLATE .. AT + ROOM); the base clears JOB each block"),
            Block(SMP_DIR, d.SMP_POOL_DDR, _sm().DATA_OFFSET, "the sample pool's directory page in DDR: its entries, the "
                  "buffers' directory (dnfw.sampler.machines POOL_DDR .. + DATA_OFFSET)"))


SMP_VOICE, SMP_SC, SMP_DEC, SMP_TAB, PRE_TAB, ST_JOB, SMP_DIR = (
    "smpvoice", "smpsc", "smpdec", "smptab", "pretab", "stjob", "smpdir")        # (1.1) the dt2 unit's blocks


PERC_EXP2 = "percexp2"                      # the block SOPHIE's written-out exp2 reads (dnfw.engines.sophie INLINE_EXP2)
PERC_EXP2_BYTES = 513 * 4                   # dnfw.perc.machines EXP2_N words (test_imports holds it to the table)


def _dsp():
    from . import dsp
    return dsp


def _f2():
    from ..filter2 import design
    return design


def _sm():
    from ..sampler import machines
    return machines


F2_L1 = "f2l1"                              # (1.1) FILTER 2's L1 data (u_filter2's 0x31b000)
POOL_CTL = "poolctl"                        # (1.1) the sample pool's control words (u_tape's TP_PG_DDR 0x8bfdff00)
VC_L1 = "vcl1"                              # (1.1) the voice chain's L1 words (u_filter2's MASK 0x301c80)
INS_LBUF = "inslbuf"                        # (1.1, abcfast) the inserts' L1 scratch LBUF (u_tape's 0x31a800)


LATER = _later()
IMPORTS: tuple[Code | Block, ...] = (*CODE_10, *BLOCKS_10, *LATER)
CODE = tuple(x for x in IMPORTS if isinstance(x, Code))
BLOCKS = tuple(x for x in IMPORTS if isinstance(x, Block))

# where each block's anchor comes from (test_imports holds them equal where the module imports)
ANCHOR_SRC = {
    "walk": "dnfw.rift.walk:WORDS", "ldwords": "dnfw.waverider.loader:LDS",
    "a2f": "dnfw.engines.analog2.filters.program:STATE", "perc": "dnfw.waverider.dsp:PERC_SCRATCH_DM",
    "clock": "dnfw.perc.guard:GUARD", "para": "dnfw.waverider.dsp:PARA_DM", "ins": "dnfw.waverider.dsp:INS_STATE_DM",
    "post": "dnfw.waverider.dsp:POST_STATE_DM", "bus": "dnfw.inserts.bus:FD_L1", "mnm": "dnfw.waverider.dsp:MNM_RENDER_DM",
    "fdn8": "dnfw.fdn8.program:STATE", "xdly": "dnfw.waverider.dsp:XDLY_STATE_DM", "mdstate": "dnfw.waverider.dsp:MD_STATE_DM",
    "percl2": "dnfw.waverider.dsp:MNM_SCRATCH_L2", "side": "dnfw.engines.drone.drone:SIDE_L2",
    "picurve": "dnfw.waverider.dsp:PI_CURVE_L2", "mdtables": "dnfw.waverider.dsp:MD_TABLES_DDR",
    "plaitsbig": "dnfw.engines.plaits.plk:BIG_DDR", "fdn8ring": "dnfw.fdn8.program:RING",
    "f2ddr": "dnfw.filter2.design:DDR_LO",
    "busrings": "dnfw.inserts.design:FDN8_RING_DDR",
    **({"vcright": "dnfw.voicechain.live:BLOCKS", "f2right": "dnfw.filter2.sides:DDR"} if "vcright" in {x.name for x in LATER} else {}),
    **({PERC_EXP2: "dnfw.waverider.dsp:PERC_EXP2_DM"} if PERC_EXP2 in {x.name for x in LATER} else {}),
    **({F2_L1: "dnfw.filter2.design:L1B2_LO", VC_L1: "dnfw.voicechain.live:WORK"} if F2_L1 in {x.name for x in LATER} else {}),
    **({SMP_VOICE: "dnfw.waverider.dsp:SMP_STATE_DM", SMP_SC: "dnfw.waverider.dsp:SMP_SCRATCH_DM", SMP_DEC: "dnfw.waverider.dsp:SMP_DEC_DM",
        SMP_TAB: "dnfw.waverider.dsp:SMP_TABLES_DM", PRE_TAB: "dnfw.inserts.program:PRE_TAB",
        ST_JOB: "dnfw.sampler.stretch:TEMPLATE", SMP_DIR: "dnfw.waverider.dsp:SMP_POOL_DDR"} if SMP_VOICE in {x.name for x in LATER} else {}),
    **({INS_LBUF: "dnfw.inserts.program:LBUF"} if INS_LBUF in {x.name for x in LATER} else {}),
    **({CMP3_TAB: "dnfw.cmp3.design:TAB", CMP3_L1: "dnfw.cmp3.design:PAR", CMP3_BUF: "dnfw.cmp3.design:BUFS"}
       if CMP3_L1 in {x.name for x in LATER} else {}),
}

NAMES = tuple(x.name for x in IMPORTS)
assert len(set(NAMES)) == len(NAMES) and len(NAMES) <= IDX_MAX and all(b.extent for b in BLOCKS)


def index(name: str) -> int:
    return NAMES.index(name)


def is_block(i: int) -> bool:
    return isinstance(IMPORTS[i], Block)


def block(i: int) -> Block:
    b = IMPORTS[i]
    assert isinstance(b, Block), b.name
    return b


def extents() -> list[int]:
    """each import's bytes in index order, 0 for code: how lamps.c (LD_IMPORT_EXT) tells the two kinds apart"""
    return [x.extent if isinstance(x, Block) else 0 for x in IMPORTS]


def link(i: int, off: int = 0) -> int:
    """import I's link value (+ OFF inside a block)"""
    if is_block(i):
        assert 0 <= off < DATA_SPAN
        return DATA_LINK + (i << DATA_SHIFT) + off
    assert off == 0
    return CODE_LINK + i


def word(i: int, at: int) -> int:
    """the import word of a reference to import I by the instruction at byte AT of the code"""
    assert 0 <= i <= IDX_MAX and 0 <= at <= OFF_MASK and at % 2 == 0
    return (IMP_DATA if is_block(i) else 0) | i << IDX_SHIFT | at


# -- this build's addresses -------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def _labels(span: str) -> dict[str, int]:
    from . import loader as LD
    spec = json.loads((SHARC / f"{span}.json").read_text(encoding="utf-8"))
    return LD._label_sw(span, int(spec["load_sw"], 16))


def code_address(c: Code) -> int:
    """the sw of routine C in this build: its span's one label C.name or C.name_NNN"""
    if not c.span:
        return c.fixed
    hit = [sw for lab, sw in _labels(c.span).items() if re.fullmatch(rf"{re.escape(c.name)}(_\d+)?", lab)]
    if len(hit) != 1:
        raise ImportError_(f"{c.name}: {len(hit)} labels of that name in {c.span}.asm, one expected")
    return hit[0]


def anchor_table() -> list[int]:
    """the blocks' addresses only (code entries 0): what classifying a data literal needs, without the base's labels"""
    return [x.anchor if isinstance(x, Block) else 0 for x in IMPORTS]


def base_table() -> list[int]:
    """this build's address of every import, in index order (lamps.c's LD_IMPORTS)"""
    return [x.anchor if isinstance(x, Block) else code_address(x) for x in IMPORTS]


# -- a unit's references ----------------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Ref:
    index: int
    off: int                                # inside the block (0 for code)
    at: int                                 # the instruction's byte offset in the code
    value: int                              # the literal as assembled (this build's address)
    how: str = "w"                          # "w" a word by its address (DM / PM, a JUMP / CALL); "p" a register load
    line: int = -1                          # its line in the unit's assembly (0-based)


_HEX = re.compile(r"(?<![\w-])0x([0-9a-fA-F]+)")
_CODE_INS = re.compile(r"\b(JUMP|CALL)\b")
_ABS = re.compile(r"\b[DP]M\(0x([0-9a-fA-F]+)\)")
_POOL_NOTE = re.compile(r"//\s*(-?0x[0-9a-fA-F]+) \(the pool\)")
_LOAD = re.compile(r"^\s*(?:IF\s+\w+\s+)?(?:[RIMLB]\d+|USTAT\d)\s*=\s*(-?0x[0-9a-fA-F]+)\s*;")


def _lit(s: str) -> int:
    """a literal as its 32-bit word (a negative one, -0x7e000000, is 0x82000000: the generators write DDR addresses so)"""
    return int(s, 16) & 0xFFFFFFFF


def classify(v: int, code: bool, table: list[int]) -> tuple[int, int] | None:
    """literal V (CODE: a JUMP / CALL target) -> (import index, offset), or None: no import has it"""
    if code:
        hit = [i for i, x in enumerate(IMPORTS) if isinstance(x, Code) and table[i] == v]
        return (hit[0], 0) if len(hit) == 1 else None
    if v in NOT_ADDRESSES:
        return None
    for i, x in enumerate(IMPORTS):
        if isinstance(x, Block) and table[i] <= v < table[i] + x.extent:
            return i, v - table[i]
    return None


def _field24(be: bytes, at: int) -> int:
    return int.from_bytes(be[at + 3:at + 6], "big")


def _field32(be: bytes, at: int) -> int:
    return int.from_bytes(be[at + 2:at + 6], "big")


NOT_ADDRESSES = frozenset({0x200000, 0x20000000, 0x80000000})   # numbers the generators load (2^21, Q31 0.25, the sign
                                                                 # bit), never an address
# (span -> values) numbers a unit loads that fall inside a block: FDN8's LFO phase steps, the Machinedrum ROM's 0x266666.
# A generator that changes one of them makes unit_refs refuse the unit until it is listed here again (or named an import)
CONSTANTS = {"u_fdn8": frozenset({0x2E41D8, 0x27801F, 0x21BB10}), "u_mde": frozenset({0x266666, 0x399999}),
             "u_plaits": frozenset({0x83C6B450}),          # (PLAITS' noise: x * 0x77520441 + 0x83c6b450)
             "thru": frozenset({0x390000})}                # (THRU's refused taps: srcsel MAIN, CHO, DEL, REV bits)


def address_like(v: int) -> bool:
    """a literal in a region the base keeps words or code in: L1 (0x200000..0x2FFFFF), L2 (0x20000000..), DDR, code sw"""
    return v not in NOT_ADDRESSES and (0x200000 <= v < 0x300000 or 0x20000000 <= v < 0x20100000 or 0x80000000 < v < 0x84000000
            or 0xB80000 <= v < 0xC00000)


# (span -> values) base addresses a unit holds with no import, pinned for all of lamp ABI 1.1 (the User, 2026-12-25: a lamp
# loads only on a base of its own ABI): a base that moves one fails test_imports. u_mde reads the pool's TABLE_AREA (the
# Machinedrum tables' copy) from PERC's constant pool; an import would need dnfw.perc.cpool to keep that load immediate. u_mdr
# reads 0x302000 (dsp.MD_DELAY_L1, the P-I lines) the same way: MD-E's own L1 area, whose size fits one place in lou.L1_POOL
# (loader.md_areas asserts it), so the units name it outright
PINNED = {"u_mde": frozenset({0x8BF60000}),                   # sampler.machines POOL_DDR + TABLE_AREA
          "u_mdr": frozenset({0x302000})}                     # dsp.MD_DELAY_L1 = lou.L1_POOL[1][0]
L1_B2 = (0x300000, 0x320000)                # L1 blocks 2 and 3 (block 1 ends at 0x2F0000; nothing is mapped between)
L1_B3 = (0x380000, 0x3A0000)
POOL_SPAN = (0x84000000, 0x9D000000)        # the sample pool in DDR (dnfw.sampler.machines POOL_DDR, + POOL_BYTES)


def import_scope(v: int) -> bool:
    """(2026-12-25, engines-lamp.md 3) a literal a unit may only hold through an import: address_like's regions, and L1 blocks 2
    and 3 and the sample pool, which address_like leaves out (the PERC packer's rule, dnfw.perc.packing.is_address, stays
    address_like: its output does not change). The area link window (reloc.AREA_LINK0 .., inside the pool's range) is a unit's
    own areas' link values (area relocations), never a base address"""
    from . import reloc
    if reloc.AREA_LINK0 <= v < reloc.AREA_LINK0 + (reloc.AREA_MAX << 24):
        return False
    return address_like(v) or (v not in NOT_ADDRESSES and (L1_B2[0] <= v < L1_B2[1] or L1_B3[0] <= v < L1_B3[1]
                                                          or POOL_SPAN[0] <= v < POOL_SPAN[1]))


def unit_refs(span: str, table: list[int] | None = None, sharc_dir: pathlib.Path = SHARC) -> list[Ref]:
    """every reference of unit SPAN (u_<slug>) to the base, in code order. Refused (ImportError_): a JUMP / CALL out of the
    unit to an address no code import has; a DM / PM address or a register load of an address-like value
    (import_scope) outside the unit that no block holds; a reference whose instruction does not hold it in its field"""
    spec = json.loads((sharc_dir / f"{span}.json").read_text(encoding="utf-8"))
    return refs_of(spec, (sharc_dir / f"{span}.asm").read_text(encoding="utf-8"), span, table)


def refs_of(spec: dict, asm: str, span: str, table: list[int] | None = None) -> list[Ref]:
    """unit_refs of a unit given as its object (SPEC: object_parcels_be, instruction_offsets, load_sw, as the generators'
    u_*.json) and its assembly text ASM (a lampised unit's, or another tool's: scripts/abi_entry.py --check-lamp). SPAN names
    it in errors and in CONSTANTS"""
    table = base_table() if table is None else table
    be = bytes.fromhex(spec["object_parcels_be"])
    offs = spec["instruction_offsets"]
    offs = json.loads(offs) if isinstance(offs, str) else list(offs)
    ends = offs[1:] + [len(be)]
    lo = int(spec["load_sw"], 16)
    hi = lo + len(be) // 2
    out: list[Ref] = []
    k = 0
    for li, ln in enumerate(asm.splitlines()):
        t = ln.split("//", 1)[0].strip()
        if not t or t.startswith("."):
            continue
        if t.endswith(":"):
            continue
        ins, k = k, k + 1
        if "(PC," in t.replace(" ", ""):
            continue
        pool = _POOL_NOTE.search(ln)
        if pool and "I6)" in t and classify(_lit(pool.group(1)), False, table) is not None:
            raise ImportError_(f"{span}: {ln.strip()!r}: a base address read from PERC's constant pool (dnfw.perc.cpool "
                               "keeps a unit's address loads immediate: generate it again)")
        if pool and "I6)" in t and import_scope(_lit(pool.group(1))) and _lit(pool.group(1)) not in PINNED.get(span, ()):
            raise ImportError_(f"{span}: {ln.strip()!r}: {_lit(pool.group(1)):#x}, a base address read from PERC's constant pool "
                               "that no import names and PINNED does not list")
        is_code = bool(_CODE_INS.search(t))
        cands: list[tuple[int, str]] = []
        if is_code:
            m = re.search(r"\b(?:JUMP|CALL)\s+0x([0-9a-fA-F]+)", t)
            if m:
                cands.append((int(m.group(1), 16), "w"))
        else:
            for rx, how in ((_ABS, "w"), (_LOAD, "p")):
                m = rx.search(t)
                if m:
                    cands.append((_lit(m.group(1)) if rx is _LOAD else int(m.group(1), 16), how))
        ext = [(v, how) for v, how in cands if not lo - 1 <= v <= hi]
        if not ext:
            continue
        if len(ext) > 1:
            raise ImportError_(f"{span}: {ln.strip()!r}: two literals out of the unit")
        v, how = ext[0]
        if not is_code and v in CONSTANTS.get(span, ()):
            continue
        hit = classify(v, is_code, table)
        if hit is None:
            if is_code or import_scope(v):
                raise ImportError_(f"{span}: {ln.strip()!r}: {v:#x} is outside the unit and no import names it")
            continue
        at = offs[ins]
        if ends[ins] - at != 6 or (_field24(be, at) if is_code else _field32(be, at)) != v:
            raise ImportError_(f"{span}: {ln.strip()!r}: its instruction (byte {at}) does not hold {v:#x} in its field")
        out.append(Ref(hit[0], hit[1], at, v, how, li))
    if k != len(offs):
        raise ImportError_(f"{span}: {k} instructions in the assembly, {len(offs)} in the object")
    return out


def unit_spans() -> list[str]:
    """every unit span this tree generates (u_*.json)"""
    return sorted(p.stem for p in SHARC.glob("u_*.json"))


def used_fields(spans: list[str] | None = None) -> dict[str, dict[tuple[int, str], set[str]]]:
    """block name -> (offset, how) -> the units that use it (the freeze's raw list); code: name -> {(0, "w"): units}"""
    table = base_table()
    out: dict[str, dict[tuple[int, str], set[str]]] = {}
    for s in unit_spans() if spans is None else spans:
        for r in unit_refs(s, table):
            out.setdefault(NAMES[r.index], {}).setdefault((r.off, r.how), set()).add(s[2:])
    return out


STOCK_BLOCKS = ("stock112", "stockddr")                # laid out by stock 1.12 itself: every offset holds while the base is 1.12


def pool_reads(spans: list[str] | None = None) -> dict[int, int]:
    """PERC's constant pool words units read (DM(k, I6) -> the value the generator noted)"""
    out: dict[int, int] = {}
    for s in unit_spans() if spans is None else spans:
        for ln in (SHARC / f"{s}.asm").read_text(encoding="utf-8").splitlines():
            m = _POOL_NOTE.search(ln)
            k = re.search(r"DM\((-?\d+),\s*I6\)", ln.split("//")[0])
            if m and k:
                v = _lit(m.group(1))
                if out.setdefault(int(k.group(1)), v) != v:
                    raise ImportError_(f"{s}: pool word {k.group(1)} read as {v:#x} and as {out[int(k.group(1))]:#x}")
    return out
