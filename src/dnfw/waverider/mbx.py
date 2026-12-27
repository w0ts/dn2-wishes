"""The debug monitor's read-only DSP peek and stack read (2026-11-28, docs/design/system/debug-monitor.md section 5; csrc/devtest/monitor.c).

The ColdFire asks for 1..7 words of the DSP's memory (DM byte addresses, 4 a word), or for the DSP's stack; the DSP copies them once a
block into a buffer, and the sample link's idle packet carries them back (an MBX_MAGIC packet in place of one idle packet).
Read only: the code stores to its own words and the answer's buffer, nothing else.

  request   two words in the pool's READY page after FILTER 2's header (pool_off): word 0 = seq << 16 | kind << 8 | words (low 3 bits,
            1..7; 0: the seq alone), word 1 = the address. link.c sends them (the `mbx` packets, like AMP ON/OFF's word). The READY
            page is zeroed at every boot: word 0 = 0 is "nothing asked".
              kind 0  DM(address) ...                          the memory
              kind 1  DM(I7 + address) ...                     the software stack: I7 is the stack pointer at the service point
                                                               (M7 steps down: older frames are above it)
              kind 2  PCSTKP, PCSTK, I6, I7, I12, LADDR, CURLCNTR   the registers only READ (no pop, no PCSTKP write: the hardware PC
                                                               stack and the loop stack stay as they were); `words` is ignored
  service   `wr_mbx`, entered by entry_mark.asm's last JUMP (the per-block hook, our own code) and ending with the JUMP it displaced. A
            word 0 equal to the last one served: nothing. Otherwise the seq and the words go to MBX_UNITS (each word as its low and
            high 16 bits) and MBX_DUE = 1.
  answer    smp.asm's idle / link choice starts with a JUMP to `wr_mbx_pkt` (it replaces the load of LK_DUE: the same size): with MBX_DUE
            it builds the MBX_MAGIC packet from MBX_UNITS (units 1..15), clears DUE and goes to the packet's common end; else it does
            the displaced load and goes back. The ColdFire's smp_tdm hands the units to the monitor (mbx_in).

What it shows: the DSP AT THE SERVICE POINT only (the per-block call site in the per-frame handler), not a hung DSP's; the stack is the
handler's software stack (CALL (db) frames: the I6 chain, saved return words), the PC stack and loop stack registers as the hook sees them.

Its code is in L2's gap after jsend.asm (dsp.MBX_L2_LOAD). GENERATED text: `asm_text` here, written by scripts/gen_mbx.py; assembled with selas.
"""
from __future__ import annotations

import pathlib

from .. import switches

SAVE_R9, SAVE_R10, SAVE_R11, SAVE_I0, SAVE_I1, LAST = 0x2DE150, 0x2DE154, 0x2DE158, 0x2DE15C, 0x2DE160, 0x2DE164   # free words in the state block
RAW_WORDS = 7
SMP_LABELS = ("wr_smp_tx_done", "wr_smp_lk_back")      # smp.asm's two labels the answer packet's code goes to
RETURN_SW = 0x1C9FBC                 # the per-block call, where entry_mark's last JUMP went before
POOL_WORDS = 2
KINDS = {"memory": 0, "stack": 1, "regs": 2}
REGS = ("PCSTKP", "PCSTK", "I6", "I7", "I12", "LADDR", "CURLCNTR")


def pool_off() -> int:
    from ..filter2 import design as f2
    from ..sampler import machines as SM
    off = f2.pool_off() + 4 * f2.PKT_WORDS
    assert off + 4 * POOL_WORDS <= SM.TABLE_READY + 512
    return off


def pool_ddr() -> int:
    from . import dsp
    return dsp.SMP_POOL_DDR + pool_off()


def hook_sw() -> int:
    """where smp.asm's idle / link choice jumps: wr_mbx_pkt, from the committed object's own instruction offsets"""
    import json
    from . import dsp
    path = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "sharc" / "mbx.json"
    spec = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"instruction_offsets": []}
    offs, k = spec["instruction_offsets"], labels()["wr_mbx_pkt"]
    return dsp.MBX_SW + (offs[k] if k < len(offs) else 0) // 2        # (before the first round settles: the object's start)


def smp_label_sw(name: str) -> int:
    """a label of smp.asm as the committed object lays it out (0: not there yet)"""
    import json
    import re
    from . import dsp
    base = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "sharc"
    text = (base / "smp.asm").read_text(encoding="utf-8")
    k, pend, found = 0, [], None
    for line in text.splitlines():
        t = line.split("//", 1)[0].strip()
        if not t or t.startswith("."):
            continue
        if t.endswith(":"):
            if t[:-1].rstrip(".") == name:
                found = k
            continue
        k += 1
    if found is None:
        return 0
    spec = json.loads((base / "smp.json").read_text(encoding="utf-8"))
    offs = spec["instruction_offsets"]
    return dsp.SMP_SW + (offs[found] if found < len(offs) else 0) // 2


def _program() -> list[tuple[str | None, str, str | None]]:
    from ..perc import fresh as FRESH
    from ..sampler import machines as SM
    cell = f"0x{pool_ddr():x}"
    cell1 = f"0x{pool_ddr() + 4:x}"
    raw = SM.MBX_RAW
    prog: list[tuple[str | None, str, str | None]] = [
        ("wr_mbx", f"DM({SAVE_R9:#x}) = R9;", None),                        # R9, R10 are the caller's here (entry_mark restored them)
        (None, f"DM({SAVE_R10:#x}) = R10;", None),
        (None, f"DM({SAVE_R11:#x}) = R11;", None),
        (None, f"R9 = DM({cell});", None),                                  # request word 0
        (None, f"R10 = DM({LAST:#x});", None),                              # the last one served
        (None, "COMP(R9, R10);", None),
        (None, "IF EQ JUMP {t};", "wr_mbx_out"),                            # nothing new
        (None, f"DM({LAST:#x}) = R9;", None),
        (None, f"DM({SAVE_I0:#x}) = I0;", None),
        (None, f"DM({SAVE_I1:#x}) = I1;", None),
        (None, f"R10 = {SM.MBX_UNITS:#x};", None),                          # the answer's units
        (None, "I1 = R10;", None),
        (None, "R10 = LSHIFT R9 BY -16;", None),                            # the seq
        (None, "DM(I1, M6) = R10;", None),
        (None, "R10 = LSHIFT R9 BY 16;", None),                             # the kind: bits 8..15
        (None, "R10 = LSHIFT R10 BY -24;", None),
        (None, "R10 = R10 - 1;", None),
        (None, "R10 = R10 - 1;", None),                                     # (kind - 2: the 16-bit immediate forms are 1 only)
        (None, "IF EQ JUMP {t};", "wr_mbx_regs"),                           # kind 2: the registers
        (None, "R10 = R10 + 1;", None),                                     # kind 1 -> 0 (EQ), kind 0 -> -1 (NE)
        (None, f"R11 = DM({cell1});", None),                                # the address word
        (None, "IF NE JUMP {t};", "wr_mbx_addr"),
        (None, "R10 = I7;", None),                                          # kind 1: relative to the stack pointer
        (None, "R11 = R11 + R10;", None),
        ("wr_mbx_addr", "I0 = R11;", None),
        (None, "R11 = LSHIFT R9 BY 29;", None),                             # words: the low 3 bits, 0..7
        (None, "R11 = LSHIFT R11 BY -29;", None),
        (None, "R11 = PASS R11;", None),
        (None, "IF EQ JUMP {t};", "wr_mbx_due"),                            # 0 words: the seq alone
        ("wr_mbx_loop", "R9 = DM(I0, M6);", None),                          # each word as its two halves
        (None, "R10 = LSHIFT R9 BY 16;", None),
        (None, "R10 = LSHIFT R10 BY -16;", None),
        (None, "DM(I1, M6) = R10;", None),
        (None, "R10 = LSHIFT R9 BY -16;", None),
        (None, "DM(I1, M6) = R10;", None),
        (None, "R11 = R11 - 1;", None),
        (None, "IF NE JUMP {t};", "wr_mbx_loop"),
        (None, "JUMP {t};", "wr_mbx_due"),
        ("wr_mbx_regs", "R10 = PCSTKP;", None),                             # the registers, read only, to the raw words
    ]
    for k, reg in enumerate(REGS):
        if k:
            prog.append((None, f"R10 = {reg};", None))
        prog.append((None, f"DM({raw + 4 * k:#x}) = R10;", None))
    prog += [
        (None, f"R10 = {raw:#x};", None),
        (None, "I0 = R10;", None),
        (None, f"R11 = {RAW_WORDS};", None),
        (None, "JUMP {t};", "wr_mbx_loop"),
        ("wr_mbx_due", "R10 = 1;", None),
        (None, f"DM({SM.MBX_DUE:#x}) = R10;", None),                        # the next idle packet is the answer
        (None, f"I0 = DM({SAVE_I0:#x});", None),
        (None, f"I1 = DM({SAVE_I1:#x});", None),
        ("wr_mbx_out", f"R9 = DM({SAVE_R9:#x});", None),
        (None, f"R10 = DM({SAVE_R10:#x});", None),
        (None, f"R11 = DM({SAVE_R11:#x});", None),
        _exit(),                                                            # the per-block call, as entry_mark's last JUMP did
                                                                            # (2.0 probe: through the load gate, ldprobe)
        # smp.asm's idle / link choice, in place of its load of LK_DUE: R0, R6, R11, I1, I4 are free there (link_packet uses them)
        ("wr_mbx_pkt", f"R0 = DM({SM.MBX_DUE:#x});", None),
        (None, "R0 = PASS R0;", None),
        (None, "IF EQ JUMP {t};", "wr_mbx_lk"),
        (None, f"R6 = {SM.MBX_MAGIC:#x};", None),
        (None, f"DM({SM.LINK_BUF:#x}) = R6;", None),
        (None, f"R6 = {SM.MBX_UNITS:#x};", None),
        (None, "I1 = R6;", None),
        (None, f"R6 = {SM.LINK_BUF + 4:#x};", None),
        (None, "I4 = R6;", None),
        (None, "R11 = 15;", None),
        ("wr_mbx_ploop", "R6 = DM(I1, M6);", None),
        (None, "DM(I4, M6) = R6;", None),
        (None, "R11 = R11 - 1;", None),
        (None, "IF NE JUMP {t};", "wr_mbx_ploop"),
        (None, f"DM({SM.MBX_DUE:#x}) = R11;", None),                        # (R11: 0) taken
        (None, "JUMP {s0};", None),                                         # smp.asm: the packet's common end
        ("wr_mbx_lk", f"R0 = DM({FRESH.LK_DUE:#x});", None),                # the displaced load
        (None, "JUMP {s1};", None),                                         # smp.asm: the idle / link choice goes on
    ]
    return prog


PARK = switches.on("DN2_PARK")       # upstream v1.12 (audit F48): park.asm runs between this and the loader


def after_park() -> int:
    """where the chain goes on after park.asm (and after this, with no park): the per-block call; with the 2.0 load probe
    built, its gate (ldprobe.LDB_SW); with the 2.0 loader, wr_ld (loader.LDR_SW). Each jumps on to the call"""
    from . import ldprobe, loader          # (2.0 loader, stage 2: to wr_ld, which jumps there)
    return ldprobe.LDB_SW if ldprobe.ENABLED else loader.LDR_SW if loader.ENABLED else RETURN_SW


def _exit() -> tuple[str | None, str, str | None]:
    """the JUMP on: to park.asm (dsp.PARK_SW, upstream v1.12), which jumps to after_park(); with no park, there directly"""
    from . import dsp
    return (None, f"JUMP {(dsp.PARK_SW if PARK else after_park()):#x};", None)


def labels() -> dict[str, int]:
    """label -> instruction index (the program's own order)"""
    return {lab: k for k, (lab, _t, _j) in enumerate(_program()) if lab}


def asm_text(entry_sw: int = 0, offsets: list[int] | None = None) -> str:
    """the source, its jump targets resolved from OFFSETS (the assembler's own instruction offsets, bytes) when given
    (two passes: scripts/gen_mbx.py), placeholders otherwise"""
    from . import dsp
    entry_sw = entry_sw or dsp.MBX_SW
    prog = _program()
    idx = labels()
    lines = [
        "// mbx.asm -- the debug monitor's read-only DSP peek and stack read (dnfw.waverider.mbx, docs/design/system/debug-monitor.md).",
        "// GENERATED by scripts/gen_mbx.py from dnfw.waverider.mbx; do not edit by hand.",
        "//",
        "// Entered by entry_mark.asm's last JUMP; ends with the JUMP that went to the per-block call. The ColdFire's request is the two",
        "// words in the pool's READY page (word 0: seq << 16 | kind << 8 | words; word 1: the address): when word 0 is not the last one",
        "// served, the seq and `words` (low 3 bits) words go to MBX_BUF (kind 0: DM(address); kind 1: DM(I7 + address); kind 2: the",
        "// registers PCSTKP PCSTK I6 I7 I12 LADDR CURLCNTR, read only) and MBX_DUE = 1: the sample link's next idle packet carries them.",
        "// R9, R10, R11, I0, I1 are saved in the state block's free words and given back; nothing else is stored to.",
        "// PLACEMENT IS FIXED: in idle_load.asm's block, right after its code (dsp._raw_spans).",
        "",
        ".SECTION/PM seg_pmco;",
        "",
    ]
    for lab, text, tgt in prog:
        if lab:
            lines.append(f".GLOBAL {lab}.;")
            lines.append(f"{lab}.:")
        if tgt:
            sw = entry_sw + (offsets[idx[tgt]] // 2 if offsets else 0)
            lines.append(f"      {text.format(t=hex(sw))}                  // -> {tgt}.")
        else:
            lines.append(f"      {text.format(s0=hex(smp_label_sw(SMP_LABELS[0]) or 0x1), s1=hex(smp_label_sw(SMP_LABELS[1]) or 0x1)) if '{s' in text else text}")
    lines.append(".wr_mbx..end:")
    return "\n".join(lines) + "\n"
