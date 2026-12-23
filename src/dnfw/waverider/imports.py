"""The lamp ABI 1.0's imports (docs/design/dsp-load/plugins.md 12.2): what a lamp's DSP unit uses of the base, by number.

A unit refers to the base in two ways that the base may move from build to build:
  code   a JUMP or CALL to one of the base's routines (24-bit field: bytes 4, 5, 2 of the 48-bit instruction);
  block  a data word of one of the base's blocks (32-bit field: bytes 4, 5, 2, 3), DM(addr) or a register load.
Each one is an entry of ABI_IMPORTS: code entries first, then blocks, numbered in the order of IMPORTS. The list is
append-only in lamp_abi.json's "1.0" entry; what an entry means is frozen: a routine's contract (its registers in and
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


# -- the list, in index order (code entries, then blocks). APPEND ONLY once 1.0 is released ------------------------------
CODE = (                    # (2026-12-22, the shrink pass: no unit calls service 0, kept: the services are CODE[:8] in ABI_DSP order)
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

BLOCKS = (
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
    Block("picurve", 0x200B5600, 0x800, "the P-I curve (dnfw.waverider.dsp PI_CURVE_L2)"),
)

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
}

NAMES = tuple(c.name for c in CODE) + tuple(b.name for b in BLOCKS)
assert len(set(NAMES)) == len(NAMES) and len(NAMES) <= IDX_MAX


def index(name: str) -> int:
    return NAMES.index(name)


def is_block(i: int) -> bool:
    return i >= len(CODE)


def block(i: int) -> Block:
    return BLOCKS[i - len(CODE)]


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
    return [0] * len(CODE) + [b.anchor for b in BLOCKS]


def base_table() -> list[int]:
    """this build's address of every import, in index order (lamps.c's LD_IMPORTS)"""
    return [code_address(c) for c in CODE] + [b.anchor for b in BLOCKS]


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
        hit = [i for i, c in enumerate(CODE) if table[i] == v]
        return (hit[0], 0) if len(hit) == 1 else None
    if v in NOT_ADDRESSES:
        return None
    for k, b in enumerate(BLOCKS):
        i = len(CODE) + k
        if table[i] <= v < table[i] + b.extent:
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
CONSTANTS = {"u_fdn8": frozenset({0x2E41D8, 0x27801F, 0x21BB10}), "u_mde": frozenset({0x266666}),
             "u_plaits": frozenset({0x83C6B450})}           # (PLAITS' noise: x * 0x77520441 + 0x83c6b450)


def address_like(v: int) -> bool:
    """a literal in a region the base keeps words or code in: L1 (0x200000..0x2FFFFF), L2 (0x20000000..), DDR, code sw"""
    return v not in NOT_ADDRESSES and (0x200000 <= v < 0x300000 or 0x20000000 <= v < 0x20100000 or 0x80000000 < v < 0x84000000
            or 0xB80000 <= v < 0xC00000)


def unit_refs(span: str, table: list[int] | None = None, sharc_dir: pathlib.Path = SHARC) -> list[Ref]:
    """every reference of unit SPAN (u_<slug>) to the base, in code order. Refused (ImportError_): a JUMP / CALL out of the
    unit to an address no code import has; a DM / PM address or a register load of an address-like value
    (address_like) outside the unit that no block holds; a reference whose instruction does not hold it in its field"""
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
            if is_code or address_like(v):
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
