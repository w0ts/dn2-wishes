# SPDX-License-Identifier: AGPL-3.0-or-later
"""THRU (2.2): another track heard through this track's chain, a genie on the RIFT walk's contract (dnfw.rift.walk), after
the behaviour of Overtone's THRU (Overtone 2.3, complex-ping, AGPL-3.0; its THRU has no source in its repository, so nothing
of theirs is here: the idea and the knob names only, credited in THIRD-PARTY.md). Written once in PERC's DSL
(dnfw.perc.dsl): emit mode is the unit's assembly, run mode is its exact model (scripts/thru_genie_check.py holds the SHARC
runner to it, bit for bit).

What the DSP side does (docs/design/sampling/thru.md):
- **The voice is the source.** Each block the slot's 32 samples are the source's last block (SRC through the shared
  source selector, dnfw.srcsel: a track's panned block, or IN, summed by srcsel.mix at the level a FLEX take of the same
  source plays at) x GAIN x MIX. Then this track's own chain (overdrive, filter, amp, pan, insert) works on it, as on any machine's voice. The voice
  renders before the output stage fills the taps, so THRU hears the block before: 32 samples, 0.67 ms.
- **Refused, silent:** SRC OFF; SRC this track; SRC a track that is itself THRU (this block or the one before: a mask of
  THRU's tracks, one bit a track); MAIN, never in THRU's list (it holds THRU's own output) and taken out of any mask
  (CUST's too: the CST knobs' mask).
- **One voice a track.** The track's slot that took the last trig plays; another slot of the track that played the block
  before fades out over one block (a new note fades the old one out), then stays silent.
- **GAIN and MIX** move smoothly: a block's gain goes from the last block's to the new one, sample by sample.
- **Stereo**: left into the slot's buffer, right into the voice chain's right block with the slot's MASK bit set, where the
  track has a right path (dnfw.sampler.stereo.allowed's three rules) and MONO is OFF; else (left + right) / 2.

The ColdFire side (csrc/thru/th_frame.c, the lamp's kind 3 module) does MIX's other half (the source's own LEVEL and
sends down by MIX) and the layering (LAYR: a trig on either track plays both).

Memory: area 0 (L2, falls back to DDR): the call's words, a track's two (OWN, OWNB), a slot's two (G, WAS); area 1
(const): GAIN's factors; area 2: the source's summed block (64 words), srcsel.mix_area (L1, falls back to L2, one grant
shared with LOOP and the followers: written whole by srcsel.mix before it is read, in the same call)."""
from __future__ import annotations

import dataclasses
import re
import struct

from .. import srcsel as S
from ..perc.dsl import Mem, Prog
from .ops import _choice, _half, _knob, _shift_by, _table, _unit
from .words import (A2_FTYPE, A2_ROUTE, A2_TYPES, BLOCK, BLOCKS, BUFFERS, CONST_BYTES, FRAME, FRESH_WORD, Layout,
    MODE_FADE, MODE_PLAY, MODE_SILENT, PRE_TAB, REFUSED_BITS, RET_WORD, TRACK_OF, TRIG_WORD, T_GAIN, T_WORD,
    VC_BLOCKS, VC_MASK, area0_bytes, const_bytes)


def read(p: Prog, L: Layout) -> None:
    """the slot, its track, its words, its knobs: C['src'], C['mono'], C['gnew'] = GAIN x MIX"""
    C = L.C
    p.ld(9, T_WORD)
    p.st(C["t"], 9)
    p.lsh(12, 9, 7)                              # 146 t
    p.lsh(13, 9, 4)
    p.iop(12, 12, "+", 13)
    p.lsh(13, 9, 1)
    p.iop(12, 12, "+", 13)
    p.st(C["k146"], 12)
    p.iop(10, 9, "+", 9)                         # 2 t
    _half(p, 4, FRAME + TRACK_OF, 10)
    p.iconst(12, 15)
    p.iop(4, 4, "AND", 12)
    p.st(C["trk"], 4)
    p.lsh(5, 4, 4)                               # the track's words: TW + 16 trk
    p.iconst(12, L.tw)
    p.iop(5, 12, "+", 5)
    p.st(C["twa"], 5)
    p.ld(9, C["t"])
    p.lsh(5, 9, 4)                               # the slot's words: VW + 16 t
    p.iconst(12, L.vw)
    p.iop(5, 12, "+", 5)
    p.st(C["vba"], 5)
    _choice(p, L, 4, "SRC")
    p.st(C["src"], 4)
    _choice(p, L, 4, "MONO")
    p.st(C["mono"], 4)
    _choice(p, L, 4, "GAIN")
    _table(p, L, 5, T_GAIN, 4)
    _knob(p, L, 4, "MIX")
    _unit(p, L, 6, 4, 1.0 / 127.0)
    p.fop(5, 5, "*", 6)
    p.st(C["gnew"], 5)


def mask(p: Prog, L: Layout) -> None:
    """the THRU tracks' mask: on a new block MCUR goes to MPREV; this slot's track joins MCUR"""
    C = L.C
    p.ld(0, BLOCKS)
    p.ld(1, C["mblk"])
    p.iop(2, 0, "-", 1)

    def new_block():
        p.st(C["mblk"], 0)
        p.ld(3, C["mcur"])
        p.st(C["mprev"], 3)
        p.iconst(3, 0)
        p.st(C["mcur"], 3)
    p.ifz(2, "NE", new_block)
    p.ld(9, C["trk"])
    p.iconst(1, 1)
    _shift_by(p, 1, 9)
    p.ld(3, C["mcur"])
    p.iop(3, 3, "OR", 1)
    p.st(C["mcur"], 3)


def source(p: Prog, L: Layout) -> None:
    """C['mask'] = SRC's taps (the shared selector's mask of its choice; CUST: the CST knobs') less the refused ones: MAIN and the send returns, and
    every track that is THRU (this block or the one before; this one among them); then srcsel.mix sums them into L.blk
    (64 words, L then R) at their unity level: what this slot plays, before GAIN and MIX"""
    C = L.C
    for k, name in enumerate(S.CUST_LABELS):
        _knob(p, L, 4, name)
        p.st(C[f"cst{k}"], 4)
    regs = (4, 5, 6, 7)[:len(S.CUST_LABELS)]
    for k, r in enumerate(regs):
        p.ld(r, C[f"cst{k}"])
    S.cust_of_knobs(p, 8, regs)                 # the CUST mask (clobbers R12, R5..R7)
    p.ld(4, C["src"])                            # (SRC's index is the selector's own)
    S.mask_of_choice(p, 7, 4, 8)
    p.ld(0, C["mcur"])
    p.ld(1, C["mprev"])
    p.iop(0, 0, "OR", 1)
    p.iconst(1, REFUSED_BITS)
    p.iop(0, 0, "OR", 1)
    p.iop(1, 7, "AND", 0)
    p.iop(7, 7, "-", 1)                         # mask AND NOT refused
    p.st(C["mask"], 7)
    p.ipass(4, 7)
    p.fconst(5, 1.0)
    S.mix(p, L.blk)


def owner(p: Prog, L: Layout) -> None:
    """FRESH: the slot's words reset (G = GNEW, WAS 0). The track's slot: the one with this block's trig, or this one when
    the track has none or its slot did not play the block before. C['mode']: PLAY (this slot plays the track), FADE (it
    played it the call before), SILENT"""
    C = L.C
    p.ld(12, C["vba"])
    p.seti(2, 12)

    def fresh():
        p.ld(4, C["gnew"])
        p.sti(0, 2, 4)
        p.iconst(4, 0)
        p.sti(1, 2, 4)
    p.ld(0, FRESH_WORD)
    p.ifz(0, "NE", fresh)
    p.ld(12, C["twa"])
    p.seti(3, 12)
    p.ld(0, TRIG_WORD)
    p.lsh(0, 0, -16)
    p.ld(9, C["t"])
    p.iconst(1, 1)
    _shift_by(p, 1, 9)
    p.iop(0, 0, "AND", 1)                        # R0: this slot's trig
    p.ldi(4, 0, 3)                               # OWN
    p.ldi(5, 1, 3)                               # OWNB
    p.inc(9)                                     # R9: t + 1
    p.iconst(6, 0)
    p.ifz(0, "NE", lambda: p.iconst(6, 1))
    p.ifz(4, "EQ", lambda: p.iconst(6, 1))
    p.ld(7, BLOCKS)
    p.iop(7, 7, "-", 5)
    p.iconst(12, 1)
    p.if_(7, "GT", 12, lambda: p.if_(4, "NE", 9, lambda: p.iconst(6, 1), kind="i"), kind="i")

    def take():
        p.sti(0, 3, 9)
        p.ipass(4, 9)
    p.ifz(6, "NE", take)
    p.ldi(8, 1, 2)                               # WAS

    def plays():
        p.ld(7, BLOCKS)
        p.sti(1, 3, 7)                           # OWNB
        p.iconst(0, MODE_PLAY)
        p.iconst(1, 1)

    def not_ours():
        p.iconst(0, MODE_SILENT)
        p.ifz(8, "NE", lambda: p.iconst(0, MODE_FADE))
        p.iconst(1, 0)
    p.if_(4, "EQ", 9, plays, not_ours, kind="i")
    p.st(C["mode"], 0)
    p.sti(1, 2, 1)                               # WAS


def stereo(p: Prog, L: Layout) -> None:
    """C['stereo'] = 1 where the slot's track has a right path (sampler.stereo.allowed's three rules: a slot some track
    plays, no insert before the chain on it, no ANALOG 2 filter in the stock filter's place) and MONO is OFF; the slot's
    MASK bit set then. C['out'], C['right']: the slot's buffer, its right block"""
    C = L.C
    p.iconst(8, 0)

    def half_of(base: int) -> None:              # R9 = the slot's 16 bits at BASE + 2 t (stereo._half)
        p.ld(0, C["t"])
        p.lsh(1, 0, -1)
        p.lsh(1, 1, 2)
        p.iconst(12, base)
        p.iop(12, 12, "+", 1)
        p.seti(1, 12)
        p.ldi(9, 0, 1)
        p.iconst(12, 1)
        p.iop(1, 0, "AND", 12)
        p.ifz(1, "NE", lambda: p.lsh(9, 9, -16))
        p.iconst(12, 0xFFFF)
        p.iop(9, 9, "AND", 12)

    def stock_filter():
        half_of(A2_FTYPE)
        p.iconst(8, 1)
        p.iconst(12, A2_TYPES[0])
        p.iconst(13, A2_TYPES[1])
        p.if_(9, "GE", 12, lambda: p.if_(9, "LE", 13, lambda: p.iconst(8, 0), kind="i"), kind="i")

    def track():
        p.iconst(12, PRE_TAB)
        p.lsh(9, 9, 2)
        p.iop(12, 12, "+", 9)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.ifz(0, "EQ", stock_filter)
    half_of(A2_ROUTE)
    p.iconst(12, 15)
    p.if_(9, "LE", 12, track, kind="i")
    p.ld(0, C["mono"])
    p.ifz(0, "NE", lambda: p.iconst(8, 0))
    p.st(C["stereo"], 8)

    def two():
        p.ld(9, C["t"])
        p.iconst(1, 1)
        _shift_by(p, 1, 9)
        p.ld(0, VC_MASK)
        p.iop(0, 0, "OR", 1)
        p.st(VC_MASK, 0)
    p.ifz(8, "NE", two)
    p.ld(9, C["t"])
    p.lsh(12, 9, 2)
    p.iconst(13, BUFFERS)
    p.iop(12, 13, "+", 12)
    p.seti(1, 12)
    p.ldi(4, 0, 1)
    p.st(C["out"], 4)
    p.lsh(12, 9, 7)
    p.iconst(13, VC_BLOCKS)
    p.iop(12, 13, "+", 12)
    p.st(C["right"], 12)


def render(p: Prog, L: Layout) -> None:
    """the slot's block: SILENT zeros (left and right); PLAY the source x a gain from G to GNEW, FADE from G to 0, a step a
    sample; stereo: left and right, else (left + right) / 2; then G = GNEW"""
    C = L.C

    def pointers():
        p.iconst(12, L.blk)
        p.seti(0, 12)
        p.iconst(12, L.blk + S.RIGHT)
        p.seti(1, 12)
        p.ld(12, C["out"])
        p.seti(2, 12)
        p.ld(12, C["right"])
        p.seti(3, 12)

    def silent():
        p.ld(12, C["out"])
        p.seti(2, 12)
        p.ld(12, C["right"])
        p.seti(3, 12)
        p.iconst(4, 0)
        p.loop_r(12, BLOCK, lambda: (p.stpost(2, 4), p.stpost(3, 4)), one=12)

    def sounding():
        p.ld(12, C["vba"])
        p.seti(5, 12)
        p.ldi(2, 0, 5)                           # F2: G, the gain the block starts from
        p.ld(4, C["gnew"])
        p.ld(0, C["mode"])
        p.iconst(12, MODE_FADE)
        p.if_(0, "EQ", 12, lambda: p.fconst(4, 0.0), kind="i")
        p.fop(1, 4, "-", 2)
        p.fconst(12, 1.0 / BLOCK)
        p.fop(1, 1, "*", 12)                     # F1: the step a sample
        pointers()

        def two():
            def frame():
                p.fop(2, 2, "+", 1)
                p.ldpost(3, 0)
                p.ldpost(4, 1)
                p.fop(3, 3, "*", 2)
                p.stpost(2, 3)
                p.fop(4, 4, "*", 2)
                p.stpost(3, 4)
            p.loop_r(12, BLOCK, frame, one=12)

        def one():
            p.fconst(5, 0.5)

            def frame():
                p.fop(2, 2, "+", 1)
                p.ldpost(3, 0)
                p.ldpost(4, 1)
                p.fop(3, 3, "+", 4)
                p.fop(3, 3, "*", 5)
                p.fop(3, 3, "*", 2)
                p.stpost(2, 3)
            p.loop_r(12, BLOCK, frame, one=12)
        p.ld(0, C["stereo"])
        p.ifz(0, "NE", two, one)
    p.ld(0, C["mode"])
    p.ifz(0, "EQ", silent, sounding)
    p.ld(12, C["vba"])
    p.seti(5, 12)
    p.ld(4, C["gnew"])
    p.sti(0, 5, 4)                               # G


def program(p: Prog, L: Layout) -> None:
    read(p, L)
    mask(p, L)
    source(p, L)
    owner(p, L)
    stereo(p, L)
    render(p, L)


PREFIX = "th"
ENTRY = "th_entry"


@dataclasses.dataclass(frozen=True)
class Built:
    text: str
    places: dict
    sizes: dict
    layout: Layout


def build(places: dict) -> Built:
    """the unit with area 0 (the words) at PLACES[0], area 1 (the tables) at PLACES[1], area 2 (the selector's block)
    at PLACES[2]"""
    L = Layout(places[0], places[1], places[2])
    p = Prog("emit", prefix=PREFIX)
    p.raw("// THRU as a Wishes genie (dnfw.thru.genie). GENERATED; do not edit by hand.")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw(f"{ENTRY}:")
    program(p, L)
    # back to the walk as dnfw.rift.walk.genie_return does, the jump in the compressed (VISA) form: selas writes the
    # 48-bit Type 9a with its I register and (DB) bits in the wrong fields (docs/guides/tools/selas-encoding.md,
    # "Register-indirect CALL"; measured 2026-12-28: `.NOCOMPRESS` `JUMP (M14, I12);` decodes as a delayed jump through
    # I8, in the runner's ISA as on the DSP), while its 32-bit word, 0x083F303F, is the walk's own
    p.ld(12, RET_WORD)
    p.e("I12 = R12;")
    p.raw(".COMPRESS;")
    p.e("JUMP (M14, I12);", "back to the RIFT walk")
    p.raw(".NOCOMPRESS;")
    return Built(near(p.text()), dict(places), {0: area0_bytes(), 1: CONST_BYTES, 2: S.MIX_BYTES}, L)


_LABEL = re.compile(r"^(\w+)\.:")
_JUMP0 = re.compile(r"^(\s*(?:IF \w+ )?)JUMP 0x0;(\s*// -> )")


def near(text: str) -> str:
    """the DSL's branches (`JUMP 0x0; // -> label.`) in the lamp resolver's near form (`JUMP (PC, 0x0); // -> label.`,
    dnfw.lampise.resolve), its labels without the DSL's dot, its .GLOBAL lines dropped (a unit exports nothing): the unit
    holds no address of its own (as dnfw.loop.genie.near)"""
    out = []
    for ln in text.splitlines():
        if ln.lstrip().startswith(".GLOBAL"):
            continue
        ln = _LABEL.sub(r"\1:", ln)
        out.append(_JUMP0.sub(r"\1JUMP (PC, 0x0);\2", ln))
    return "\n".join(out) + "\n"


def areas(b: Built) -> list:
    """area 0: L2, falls back to DDR, zeroed by the loader; area 1: the tables (const); area 2: the selector's block (L1,
    shared with LOOP and the followers, srcsel.mix_area)"""
    from ..waverider import reloc as R
    return [R.Area(R.A_L2, R.F_FALLBACK, 6, b.sizes[0]), R.Area(R.A_CONST, 0, 2, b.sizes[1], data=const_bytes()),
            S.mix_area()]


# -- the model: the same program in run mode -------------------------------------------------------------------------------
class Model:
    """the genie's model on a memory of its own: the frame, the buffers' pointers, the sources' blocks; area 0 at A0, the
    tables at A1 (as the bench places them)"""

    def __init__(self, a0: int, a1: int, outbuf: int, a2: int):
        self.L = Layout(a0, a1, a2)
        self.mem = Mem()
        self.outbuf = outbuf
        for k, w in enumerate(struct.unpack(f"<{CONST_BYTES // 4}I", const_bytes())):
            self.mem.put(a1 + 4 * k, w)
        for t in range(16):
            self.mem.put(BUFFERS + 4 * t, outbuf + 128 * t)

    def poke(self, words: dict[int, int]) -> None:
        for a, w in words.items():
            self.mem.put(a, w)

    def call(self, t: int, fresh: int) -> tuple[list[int], list[int]]:
        """slot T's call -> its 32 output words (left) and its right block's"""
        self.mem.put(T_WORD, t)
        self.mem.put(FRESH_WORD, fresh)
        p = Prog("run", mem=self.mem, prefix=PREFIX)
        p.m = [0] * 5 + [0, 1, -1]
        program(p, self.L)
        out = [self.mem.get(self.outbuf + 128 * t + 4 * k) for k in range(BLOCK)]
        right = [self.mem.get(VC_BLOCKS + 128 * t + 4 * k) for k in range(BLOCK)]
        return out, right
