"""Shim (ours, not vendored): DN2-Rift's `dnfw.perc.program` as RIFT's engines use it.

The frame's words, ORDER, RESTS, t146 and _shift_by are our PERC's (`dnfw.perc.program`: the same frame, the same
words), written out here (tests/test_rift_shims.py holds them equal). Added
from DN2-Rift 2fd901ac (AGPL-3.0, RIFT by De-Pattern), because our PERC does not have them:
- `RELS_OFF` (0x3180) and `quiet_rest`: a released voice rests once its track stays quiet. Our PERC keeps no RELS
  words, so the RIFT walk gives each genie its own (`dnfw.rift.walk`); `quiet_rest` reads whatever QUIET says.
- `half` with RIFT's HALF_LEAF (one leaf for a program's reads), and `_half_body`, the read itself (the same
  instructions as our `half`).
"""
from __future__ import annotations

from .dsl import Prog

# our PERC's words (dnfw.perc.program, dnfw.perc.machines), written out: importing ours reads the Machinedrum ROM,
# which a lamp build does not need. tests/test_rift_shims.py holds each equal to ours.
FRAME = 0x25C48C
MNM_SCRATCH = 0x200A4000
ORDER_OFF = 0x3080
ORDER = MNM_SCRATCH + ORDER_OFF
RESTS_OFF = 0x3100
STRIKES_OFF = 0x3140
MNM_QUIET_LEVEL = 2.0 ** -16
MNM_QUIET_BLOCKS = 64
RELS_OFF = 0x3180                          # DN2-Rift: 16 words, each slot's RELEASED word (RESTS_OFF + 0x80)


def t146(p: Prog, d: int, t: int) -> None:
    """Rd = 146 Rt (ours). Clobbers R12, R13."""
    p.lsh(12, t, 7)
    p.lsh(13, t, 4)
    p.iop(12, 12, "+", 13)
    p.lsh(13, t, 1)
    p.iop(d, 12, "+", 13)


def _shift_by(p: Prog, d: int, s: int) -> None:
    """Rd = LSHIFT Rd BY Rs, Rs a count in 0..31 (ours: all 32 bits of Rs, as the DSP reads it)."""
    p.e(f"R{d} = LSHIFT R{d} BY R{s};")
    if p.run:
        n = p.r[s] & 0xFFFFFFFF
        assert n < 32, hex(n)
        p.setR(d, p.r[d] << n)


def quiet_rest(p, quiet: int | None, slot_word, rest) -> None:
    """DN2-Rift's (RIFT v0.41): a RELEASED voice (its RELS word not 0) whose track's quiet count (QUIET + 4 t) reached
    MNM_QUIET_BLOCKS rests: REST(). QUIET None: nothing read. Clobbers R0, R12, I1."""
    if quiet is None:
        return
    slot_word(quiet + (RELS_OFF - RESTS_OFF))

    def held_or_quiet():
        slot_word(quiet)
        p.ldi(0, 0, 1)
        p.iconst(12, MNM_QUIET_BLOCKS)
        p.if_(0, "GE", 12, rest, kind="i")
    p.ldi(0, 0, 1)
    p.ifz(0, "NE", held_or_quiet)


def half(p: Prog, d: int, off: int, k146: int) -> None:
    """Rd = the frame copy's 16-bit word at offset OFF for this slot (Rk146 = 146 t). Clobbers R0, R1, R12, I1 (and I12
    where it is a leaf: a Prog with HALF_LEAF, RIFT v0.50)."""
    p.iconst(12, FRAME + off)
    p.iop(0, 12, "+", k146)
    if getattr(p, "HALF_LEAF", False) and not p.in_sub:
        def leaf():
            was, p.scr_on = getattr(p, "scr_on", False), False    # its constants never from the scratch's pool (I5)
            _half_body(p, 0)
            p.scr_on = was
        p.call("half", leaf)
        if d != 0:
            p.ipass(d, 0)
        return
    _half_body(p, d)


def _half_body(p: Prog, d: int) -> None:
    """half's read (our `half` after its address): R0 the word's byte address -> Rd. Clobbers R0, R1, R12, I1"""
    p.iconst(12, 2)
    p.iop(1, 0, "AND", 12)
    p.iconst(12, -4)
    p.iop(0, 0, "AND", 12)
    p.seti(1, 0)
    p.ldi(d, 0, 1)
    p.ifz(1, "NE", lambda: p.lsh(d, d, -16))
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


def raw_type(p: Prog, d: int) -> None:
    """Rd = this slot's machine type as the ColdFire sent it (the frame's header word 148 + 2 t). Needs the slot in
    R9; clobbers R0, R1, R10, R12, I1."""
    p.iop(10, 9, "+", 9)
    half(p, d, 148, 10)
