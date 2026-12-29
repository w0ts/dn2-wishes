# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2's DSP passes in the DSL (dnfw.perc.dsl), design in dnfw.filter2.design.

wr_f2 (the filter, at sw 0x1c99b4 through ampsw's hook A): every slot's envelope, then for each voice slot whose ON bit
is set in the ColdFire's words, its TYPE (2026-11-26, the User: "the same as filter 1, plus OFF"): 1..6 one of
Elektron's six, stock's own functions on FILTER 2's own state (dnfw.filter2.stock); 7..11 filter 1's ANALOG machine,
a2f.asm's slot work (dnfw.engines.analog2.filters.program.slot_work) on FILTER 2's record floats, state and block; over
the slot's block (SER) or the render copied at our chain's exit (PAR), then the crossfade into the block. wr_f2cap (at
our chain's exit, before PING): the PAR slots' blocks copied to F2_IN. Their run mode is the exact model
(dnfw.filter2.live) for the envelopes and the ANALOG types; the stock types are emit mode only (the f2stock step holds
them to filter 1 on the DSP).

Registers: the passes use R0-R15, I0-I4, I12, I13, M4 and the flags; wr_f2 is inside Elektron's chain, so it saves
and restores every one of them around it (M6 = M14 = 1, the CCES ABI's constants, as the chain keeps them).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..engines.analog2.filters import models as M
from ..engines.analog2.filters import program as AP
from ..perc import guard as G
from ..perc.dsl import Mem, Prog
from . import design as D

if TYPE_CHECKING:
    from .right import Right
    from .twos import Twos

C = D.C
# (no instruction: the f2stock step's hooks, X holding the slot's filtered block before the crossfade)
PREMIX_STOCK, PREMIX_A2 = "wr_f2_premix_stock", "wr_f2_premix_a2"


def ctx(models=None) -> M.Ctx:
    """a2f's own: wr_f2 runs a2f.asm's one copy of a slot's work (slot_copy, which runs the models' one copy), with its
    words and tables"""
    return AP.ctx(models)


def _field(p: Prog, d: int, w: int, shift: int, mask: int) -> None:
    """Rd = (Rw >> shift) & mask"""
    p.lsh(d, w, -shift)
    p.iconst(12, mask)
    p.iop(d, d, "AND", 12)


def _words(p: Prog, pkt: int) -> None:
    """C[mask] = the ON / PAR word, 0 without MAGIC"""
    p.ld(0, pkt)
    p.lsh(0, 0, -16)
    p.iconst(12, D.MAGIC >> 16)
    p.ld(1, pkt + 4)

    def none():
        p.iconst(1, 0)
    p.if_(0, "NE", 12, none, kind="i")
    p.st(C["mask"], 1)


def _bit(p: Prog, d: int, base: int) -> None:
    """Rd = bit (base + s) of the mask"""
    p.ld(0, C["mask"])
    p.ld(1, C["s"])
    if base:
        p.iconst(12, base)
        p.iop(1, 12, "+", 1)
    p.iconst(12, 0)
    p.iop(1, 12, "-", 1)
    AP.lshr(p, d, 0, 1)
    p.iconst(12, 1)
    p.iop(d, d, "AND", 12)


def _ptr(p: Prog, d: int, base: int, stride_log2: int) -> None:
    """Rd = base + (s << stride_log2)"""
    p.ld(0, C["s"])
    p.lsh(1, 0, stride_log2)
    p.iconst(12, base)
    p.iop(d, 12, "+", 1)


def _ptr3(p: Prog, d: int, base: int, unit_log2: int) -> None:
    """Rd = base + (3 s << unit_log2): a slot's 3 words (unit_log2 2) or 12 state words (4). Uses R0 R1 R9 R12"""
    p.ld(0, C["s"])
    p.lsh(1, 0, unit_log2 + 1)
    p.lsh(9, 0, unit_log2)
    p.iop(9, 9, "+", 1)
    p.iconst(12, base)
    p.iop(d, 12, "+", 9)


# -- wr_f2cap: PAR's input --------------------------------------------------------------------------------------------
def cap_body(p: Prog, pkt: int, right: Right | None = None) -> None:
    _words(p, pkt)
    p.lsh(0, 1, -16)                            # (R1: the mask, _words)

    def par() -> None:
        _cap_slots(p)
        if right is not None:
            from .right import capture
            capture(p, right)
    p.ifz(0, "NE", par)                         # (no PAR bit: nothing)


def _cap_slots(p: Prog) -> None:
    p.iconst(0, 0)
    p.st(C["s"], 0)
    p.iconst(0, 16)
    p.st(C["cnt"], 0)

    def each():
        _bit(p, 2, 16)                          # (PAR alone: wr_f2 reads F2_IN only for a slot ON too; 2026-11-23, the
                                                # DSP upload's room)

        def copy():
            _ptr(p, 8, D.BUFFERS, 2)
            p.seti(0, 8)
            p.ldi(8, 0, 0)                      # the slot's block
            p.seti(1, 8)
            _ptr(p, 8, D.F2_IN, 7)
            p.seti(2, 8)

            def word():
                p.ldpost(4, 1)
                p.stpost(2, 4)
            p.loop_r(11, 2 * M.N, word)
        p.ifz(2, "NE", copy)
        p.ld(8, C["s"])
        p.iconst(9, 1)
        p.iop(8, 8, "+", 9)
        p.st(C["s"], 8)
    M.mloop(p, C["cnt"], each)


# -- wr_f2: the filter ------------------------------------------------------------------------------------------------
def _drive(p: Prog) -> None:
    """F4 = 1 + DRIV x (DRIVE_MAX - 1) / 127 (R1: w1)"""
    _field(p, 2, 1, 14, 0x7F)
    p.float0(4, 2)
    p.fconst(12, (D.DRIVE_MAX - 1.0) / 127.0)
    p.fop(4, 4, "*", 12)
    p.fconst(12, 1.0)
    p.fop(4, 4, "+", 12)


def _input(p: Prog, par_reg: int) -> None:
    """X = (PAR ? F2_IN[s] : IN_GAIN x the block) x (1 + DRIV x (DRIVE_MAX - 1) / 127). R<par_reg>: PAR; R1: w1
    (_cutoff keeps it)"""
    _drive(p)

    def ser():
        p.ld(12, C["gis"])
        p.fop(4, 4, "*", 12)
        p.ld(8, C["bufb"])
        p.seti(1, 8)

    def par():
        p.ld(12, C["gip"])
        p.fop(4, 4, "*", 12)
        _ptr(p, 8, D.F2_IN, 7)
        p.seti(1, 8)
    p.ifz(par_reg, "NE", par, ser)
    p.iconst(8, D.X)
    p.seti(2, 8)

    def word():
        p.ldpost(0, 1)
        p.fop(0, 0, "*", 4)
        p.stpost(2, 0)
    p.loop_r(11, 2 * M.N, word)


def _mix_of(p: Prog) -> None:
    """F4 = MIX / 127"""
    p.ld(1, C["w1"])
    _field(p, 2, 1, 21, 0x7F)
    p.float0(4, 2)
    p.fconst(12, 1.0 / 127.0)
    p.fop(4, 4, "*", 12)


def _mix(p: Prog) -> None:
    """block = block + m (OUT_GAIN X - block), m = MIX / 127"""
    _mix_of(p)
    p.ld(5, C["gout"])
    p.ld(8, C["bufb"])
    p.seti(1, 8)
    p.iconst(8, D.X)
    p.seti(2, 8)

    def word():
        p.ldi(0, 0, 1)
        p.ldpost(6, 2)
        p.fop(6, 6, "*", 5)
        p.fop(6, 6, "-", 0)
        p.fop(6, 6, "*", 4)
        p.fop(0, 0, "+", 6)
        # 2026-12-10 (the User's DN2: one block of NaN on a track, then the whole unit silent: the send FX keep a NaN
        # for ever): a word that is not finite (x - x not 0: NaN or an infinity) leaves as 0.0, so nothing FILTER 2
        # writes reaches the sends as one. A finite word is untouched (x - x is 0.0, equal to itself; a NaN is not)
        p.fop(7, 0, "-", 0)
        p.e("COMP(F7, F7);")
        if p.run:
            if p.F(7) != p.F(7):                 # (a NaN: unequal to itself, as the SHARC's COMP leaves it)
                p.r[0] = 0
        else:
            p.e("IF NE R0 = R0 XOR R0;", "not finite: 0.0")
        p.stpost(1, 0)
    p.loop_r(11, 2 * M.N, word)


def body(p: Prog, X: M.Ctx, pkt: int, slots: int, slot_sw: int | None = None, right: Right | None = None,
         twos: Twos | None = None, half_sw: int | None = None) -> None:
    """SLOT_SW: the sw address of a2f.asm's wr_a2f_slot (emit mode). With MAGIC: every slot's envelope, then each ON
    slot's filter; without: nothing. PKT: the header's words, SLOTS: the slots' (design.slots_off). RIGHT: the stereo voices
    first, both sides (dnfw.filter2.right), then the others as ever. TWOS: of those, two of a TYPE at once (dnfw.filter2.twos).
    dnfw.filter2.sides says which a build has. HALF_SW: a2f.asm's wr_a2f_half, for the ANALOG types two at once (dnfw.filter2.analogs)"""
    assert (right is None and twos is None) or half_sw is not None, "two lanes of an ANALOG type need wr_a2f_half"
    _words(p, pkt)
    p.ld(0, pkt)
    p.lsh(0, 0, -16)
    p.iconst(12, D.MAGIC >> 16)
    p.if_(0, "EQ", 12, lambda: _envs(p, slots), kind="i")
    p.ld(1, C["mask"])

    def mono() -> None:
        if twos is None or slot_sw is None or half_sw is None:
            _slots(p, X, slots, slot_sw)
        else:
            from .twos import scan
            scan(p, twos, slots, lambda: _slots(p, X, slots, slot_sw), X, slot_sw, half_sw)

    def each() -> None:
        if right is None:
            mono()
        else:
            from .right import before
            before(p, right, mono)
    p.ifz(1, "NE", each)                         # (no ON or PAR bit: nothing more)


# -- the envelope: stock's filter envelope's law (design.py; section 7's 0xb80896 and its stage handlers) -------------
def _ek(p: Prog) -> None:
    """(leaf subroutine f2ek) R6 = DM(R8 + 4 idx): stock's own table at R8, idx the index of the 7-bit knob in R3 as
    stock makes it from the knob's record float: trunc(float(k << 8) x REC_SCALE x 127.0). Uses R0 R3 R8 R12, I3"""
    p.lsh(3, 3, 8)
    p.float0(0, 3)
    p.iconst(12, D.REC_SCALE_BITS)
    p.fop(0, 0, "*", 12)
    p.fconst(12, 127.0)
    p.fop(3, 0, "*", 12)
    p.trunc(3, 3)
    p.lsh(3, 3, 2)
    p.iop(8, 8, "+", 3)
    p.seti(3, 8)
    p.ldi(6, 0, 3)


def _lookup(p: Prog, w: int, shift: int, table: int) -> None:
    """R6 = TABLE[index of the knob at bit SHIFT of Rw] (f2ek)"""
    _field(p, 3, w, shift, 0x7F)
    p.iconst(8, table)
    p.call("f2ek", lambda: _ek(p))


def _envs(p: Prog, slots: int) -> None:
    """every slot's envelope, one step (stock's 0xb80896 for each slot): its trigger (the frame's +38, bit 16 + s) or
    else its gate off (+40, bit s), then its stage's step. State: ELVL, ESTG, ECNT in the slot's words (I2); knobs: the
    slot's w0 (DEL), w1 (RSET), w2 (ATK DEC SUS REL)"""
    # the frame's masks, slot 0 in bit 0 (shifted on a slot): the last block's (measured in the runner: stock's
    # envelope takes a frame's trigger and gate off a block after the frame reaches the DSP), this block's kept for next
    for raw, word, shift, last in (("tm", D.TRIG_WORD, D.TRIG_SHIFT, "pt"), ("om", D.OFF_WORD, D.OFF_SHIFT, "po"),
                                   ("tn", D.NOTE_WORD, D.NOTE_SHIFT, "pn")):
        p.ld(0, C[last])
        p.st(C[raw], 0)
        p.ld(0, word)
        if shift:
            p.lsh(0, 0, -shift)
        p.st(C[last], 0)
    p.iconst(0, 0)
    p.st(C["s"], 0)
    p.iconst(0, 16)
    p.st(C["cnt"], 0)

    def each():
        _ptr3(p, 8, D.STATE, 4)
        p.seti(2, 8)
        _ptr(p, 8, slots, 4)
        p.seti(1, 8)
        p.ldi(4, 3, 1)                           # R4: w3 (DEL in its bits 0..6)
        p.ldi(2, 2, 1)
        p.st(C["w2"], 2)
        p.ldi(2, 0, 1)
        p.st(C["w0"], 2)
        p.ldi(5, D.ESTG, 2)                      # R5: the stage
        p.iconst(12, 1)
        for w in ("om", "tm"):                   # this slot's gate off (R10), then its trigger (R11): bit 0, shifted on
            p.ld(0, C[w])
            p.iop(10 if w == "om" else 11, 0, "AND", 12)
            p.lsh(0, 0, -1)
            p.st(C[w], 0)

        def trig():
            _field(p, 3, 4, 0, 0x7F)             # DEL: stage 3 (delay) if not 0, else 2 (attack)
            p.iconst(5, 2)
            p.ifz(3, "NE", lambda: p.iconst(5, 3))
            p.iconst(0, 0)
            p.sti(D.ECNT, 2, 0)
            p.ld(1, C["w0"])
            p.lsh(1, 1, 2)
            p.ifz(1, "LT", lambda: p.sti(D.ELVL, 2, 0))     # RSET (w0 bit 29): from 0

        def off():
            p.ifz(10, "NE", lambda: p.iconst(5, 0))
        _held(p)
        p.ifz(11, "NE", trig, off)
        p.sti(D.ESTG, 2, 5)
        _step(p)
        p.ld(8, C["s"])
        p.iconst(9, 1)
        p.iop(8, 8, "+", 9)
        p.st(C["s"], 8)
    M.mloop(p, C["cnt"], each)


def _held(p: Prog) -> None:
    """(2026-12-29, F2ATK; design.TAG_SHIFT) the slot's trigger held while its words are not its note's: a trigger (R11)
    arms the hold (PEND = TRIG_WAIT + 1); a held trigger is taken (R11 = 1) on the block the words' tag is the track the
    frame gives the slot (untagged words: at once, as before), or when its wait runs out; held, the block's trigger is
    cleared (R11 = 0), and a gate off (R10) on a later block drops it (the note ended before its words). I2: the slot's state; R4: w3; keeps
    R4 R5 R10. Uses R0 R1 R3 R6 R7 R9 R12, I3"""
    p.ldi(9, D.PEND, 2)
    p.ifz(11, "NE", lambda: p.iconst(9, D.TRIG_WAIT + 1))

    def pending():
        p.iconst(12, 1)
        p.iop(9, 9, "-", 12)
        _tag_ok(p)
        p.ifz(9, "EQ", lambda: p.iconst(6, 1))     # its wait over: taken, as before the tags

        def take():
            p.iconst(11, 1)
            p.iconst(9, 0)

        def hold():
            p.iconst(11, 0)

            def dropped():                       # a gate off after the trigger's block (not one ending the last note)
                p.iconst(12, D.TRIG_WAIT)
                p.if_(9, "NE", 12, lambda: p.iconst(9, 0), kind="i")
            p.ifz(10, "NE", dropped)
        p.ifz(6, "NE", take, hold)
    p.ifz(9, "NE", pending)
    p.sti(D.PEND, 2, 9)


def _tag_ok(p: Prog) -> None:
    """R6 = 1 when the slot's words (R4: w3) are tagged with the track the frame's slot map gives slot C[s], or untagged;
    else 0. Uses R0 R1 R3 R7 R12, I3"""
    _field(p, 6, 4, D.TAG_SHIFT, 0x1F)

    def tagged():
        p.ld(0, C["s"])
        p.lsh(0, 0, 1)
        p.iconst(12, D.FRAME + D.TRACK_OF)
        p.iop(0, 12, "+", 0)
        p.iconst(12, 2)
        p.iop(1, 0, "AND", 12)                  # the halfword's place in its word (as perc.program.half)
        p.iconst(12, -4)
        p.iop(0, 0, "AND", 12)
        p.seti(3, 0)
        p.ldi(7, 0, 3)
        p.ifz(1, "NE", lambda: p.lsh(7, 7, -16))
        p.iconst(12, 15)
        p.iop(7, 7, "AND", 12)
        p.iconst(12, 1)
        p.iop(7, 12, "+", 7)
        p.if_(6, "EQ", 7, lambda: p.iconst(6, 1), lambda: p.iconst(6, 0), kind="i")
    p.ifz(6, "NE", tagged, lambda: p.iconst(6, 1))


def _neg(p: Prog, r: int) -> None:
    """Fr = -Fr, the sign bit flipped (stock's FNEG: -0.0 from 0.0, which a multiply by -1.0 need not give)"""
    p.iconst(12, 0x80000000)
    p.iop(r, r, "XOR", 12)


def _step(p: Prog) -> None:
    """the slot's stage step (I2: its words, R5: its stage, R4: w0, R11: a trigger this block): 3 delay, 2 attack, 1
    decay, 0 release; 4 or more
    (stock's: none of ours reaches it) the level 0"""
    p.ldi(7, D.ELVL, 2)                          # R7: the level (negated)

    def idle():
        p.iconst(7, 0)
        p.sti(D.ELVL, 2, 7)

    def delay():                                 # 0xb80969: the count on a block; its table reached: the attack
        _lookup(p, 4, 0, D.T_DEL)
        p.ldi(9, D.ECNT, 2)
        p.iconst(12, D.BLOCK)
        p.iop(9, 9, "+", 12)
        p.sti(D.ECNT, 2, 9)
        p.if_(6, "LE", 9, lambda: (p.iconst(0, 2), p.sti(D.ESTG, 2, 0)), kind="i")

    def attack():                                # 0xb80935: the level + the step; at -1.0 the decay
        p.ld(1, C["w2"])
        # (2026-12-25: with ATK on a trigger's own block too. Until then index 0 there, the whole step at once, as the
        # runner showed stock: stock's store of the stage at a trigger, 0xb808b3, is a 4b of one word, which the runner
        # wrote as two, the second over the ATK word (sharc_dn2_fixups G20))
        _lookup(p, 1, 0, D.T_ATK)
        p.fop(6, 7, "+", 6)
        p.fconst(12, -1.0)

        def on():
            p.sti(D.ELVL, 2, 6)

        def top():
            p.fconst(6, -1.0)
            p.sti(D.ELVL, 2, 6)
            p.iconst(0, 1)
            p.sti(D.ESTG, 2, 0)
        p.if_(6, "GT", 12, on, top)

    def decay():                                 # 0xb80908: level x (-t) - (t + 1) SUS
        p.ld(1, C["w2"])
        _lookup(p, 1, 7, D.T_CO)
        _field(p, 10, 1, 14, 0x7F)               # SUS: its record float
        p.lsh(10, 10, 8)
        p.float0(10, 10)
        p.iconst(12, D.REC_SCALE_BITS)
        p.fop(10, 10, "*", 12)
        p.fconst(12, 1.0)
        p.fop(0, 6, "+", 12)
        _neg(p, 6)
        p.fop(0, 0, "*", 10)
        p.fop(6, 7, "*", 6)
        p.fop(6, 6, "-", 0)
        p.sti(D.ELVL, 2, 6)

    def release():                               # 0xb808ec: level x (-t)
        p.ld(1, C["w2"])
        _lookup(p, 1, 21, D.T_CO)
        _neg(p, 6)
        p.fop(6, 7, "*", 6)
        p.sti(D.ELVL, 2, 6)

    p.iconst(12, 3)
    p.if_(5, "GT", 12, idle, lambda: p.if_(5, "EQ", 12, delay, lambda: _step_low(p, attack, decay, release),
                                            kind="i"), kind="i")


def _step_low(p: Prog, attack, decay, release) -> None:
    p.iconst(12, 2)
    p.if_(5, "EQ", 12, attack, lambda: p.ifz(5, "NE", decay, release), kind="i")


def _gains(p: Prog, gis: float, gip: float, gout: float) -> None:
    """the input's gain, SER and PAR, and the output's, for _input and _mix"""
    for n, x in (("gis", gis), ("gip", gip), ("gout", gout)):
        p.fconst(0, x)
        p.st(C[n], 0)


def _slot(p: Prog, slots: int) -> None:
    """slot C[s]'s words, state and block into C[w0..w3 typ sp bufb]; R5: its TYPE"""
    _ptr(p, 8, slots, 4)                         # the slot's words
    p.seti(1, 8)
    p.ldi(2, 3, 1)
    p.st(C["w3"], 2)
    p.ldi(2, 2, 1)
    p.st(C["w2"], 2)
    p.ldi(2, 0, 1)
    p.st(C["w0"], 2)
    p.ldi(2, 1, 1)
    p.st(C["w1"], 2)
    _field(p, 5, 2, 28, 0xF)                     # TYPE (w1)
    p.st(C["typ"], 5)
    _ptr3(p, 8, D.STATE, 4)
    p.st(C["sp"], 8)
    _ptr(p, 8, D.BUFFERS, 2)
    p.seti(0, 8)
    p.ldi(8, 0, 0)
    p.st(C["bufb"], 8)


def _slots(p: Prog, X: M.Ctx, slots: int, slot_sw) -> None:
    """each ON slot: its TYPE (w1 bits 28..31): 1..6 one of Elektron's six (dnfw.filter2.stock: emit mode only, the
    run-mode model leaves the slot as it is), 7..11 filter 1's ANALOG machine (a2f.asm's slot work, _analog); 0 and
    12..15 nothing. The record floats first (stock.floats), then the type's input, filter and crossfade"""
    from . import stock as ST
    p.iconst(0, 0)
    p.st(C["s"], 0)
    p.iconst(0, 16)
    p.st(C["cnt"], 0)

    def each():
        _bit(p, 2, 0)

        def on():
            _slot(p, slots)

            def typed():
                _admit(p, lambda: (ST.floats(p), _typed(p, X, slot_sw)))
            p.iconst(12, D.N_TYPES - 1)
            p.if_(5, "LE", 12, lambda: p.ifz(5, "NE", typed), kind="i")
        p.ifz(2, "NE", on)
        p.ld(8, C["s"])
        p.iconst(9, 1)
        p.iop(8, 8, "+", 9)
        p.st(C["s"], 8)
    M.mloop(p, C["cnt"], each)


def _add_back(p: Prog) -> None:
    """2026-12-11 (the User's DN2: two FILTER 2s lit !DSP at D 72 %, 1,395,370 blocks left dry since power-on; FILTER 2 off, no
    !DSP): INS_DEADLINE leaves room for the WHOLE stock tail (TAIL: everything after our voices but the inserts, FILTER 2 itself
    included), but FILTER 2 runs inside that tail, at ampsw's hook A, so the part already done was counted twice and two slots were
    refused at moderate load. As dnfw.perc.guard ins_start does for the inserts since 2026-11-11: R10 += the stock's time done since
    our voices (EMUCLK - OURS_END - INS_ACC), held to 0 .. TAIL - REST_OUT (the output stage is always to come). OURS_END not in
    this frame (before MARK0): no add-back. R6: EMUCLK, read once by _admit (the runner's clock moves on at every read). Clobbers
    R8, R11, R12."""
    nab = p.label("f2nab")
    p.ld(11, G.OURS_END)
    p.ld(12, G.MARK0)
    p.e("R8 = R11 - R12;", "our voices' end, into the frame")
    p.jump("LT", nab)
    p.e("R8 = R6 - R11;", "since our voices ..")
    p.ld(11, G.INS_ACC)
    p.e("R8 = R8 - R11;", ".. the stock's time done (not the inserts')")
    p.ld(11, G.REST_OUT)
    p.e("R8 = R8 + R11;")
    p.ld(11, G.TAIL)
    p.iop(8, 8, "MIN", 11)
    p.ld(11, G.REST_OUT)
    p.e("R8 = R8 - R11;", "held to TAIL - REST_OUT")
    p.iconst(11, 0)
    p.iop(8, 8, "MAX", 11)
    p.e("R10 = R10 + R8;", "no longer to come")
    p.place(nab)


def _admit(p: Prog, run, bounds: tuple[int, int] = (D.F2_BOUND_STOCK, D.F2_BOUND_ANALOG)) -> None:
    """2026-12-06 (issue #7; the User's DN2: FILTER 2 DIOD on 8 notes took D from 74 to 96 %, on 16 notes to 100 %, while a2f's and
    the inserts' passes, which had a deadline, were stripped to make room for it): RUN() for an ON slot expected to end before the
    frame's deadline (INS_DEADLINE plus the stock's time already done, _add_back: EMUCLK - MARK0 + the slot's bound, F2_BOUND_*), or no deadline known (the runner, a frame not
    measured: as before); else the slot is left as it came (INS_SKIPS + 1) and its hold set to F2_HOLD. A slot with a hold left
    that fits waits one block more (D.HOLD, the slot state's word 0), so a slot does not flip from block to block. The worst
    case decides, never the idle one: the bound is the slot's cost on the unit, not what it cost last. Clobbers R6..R12, I2."""
    if p.run:
        run()
        return
    fit, skip, go, done = p.label("f2fit"), p.label("f2skip"), p.label("f2go"), p.label("f2dn")
    p.ld(8, C["sp"])
    p.seti(2, 8)
    p.ldi(9, D.HOLD, 2)                          # R9: the slot's hold
    p.ld(10, G.INS_DEADLINE)                     # the whole frame's deadline, 0 when none is known
    p.e("R10 = PASS R10;")
    p.jump("EQ", fit)
    p.e("R8 = EMUCLK;", "now, read once (into R8: f2dsp's clock is fed there, M._after_emuclk)")
    p.e("R6 = PASS R8;")
    _add_back(p)                                 # R10 += the stock's time already done (2026-12-11)
    p.e("R8 = PASS R6;")
    p.ld(12, G.MARK0)
    p.e("R8 = R8 - R12;", "into the frame")
    p.ld(11, C["typ"])
    p.iconst(12, 7)
    p.iconst(7, bounds[0])
    p.iconst(6, bounds[1])
    p.e("COMP(R11, R12);")
    p.e("IF GE R7 = PASS R6;", "an ANALOG type's bound")
    p.e("R8 = R8 + R7;", "and this slot's bound")
    p.e("COMP(R8, R10);")
    p.jump("LE", fit)
    p.iconst(9, D.F2_HOLD)
    p.sti(D.HOLD, 2, 9)
    p.jump("", skip)
    p.place(fit)
    p.e("R9 = PASS R9;")
    p.jump("EQ", go)
    p.iconst(12, 1)
    p.e("R9 = R9 - R12;")
    p.sti(D.HOLD, 2, 9)
    p.place(skip)
    p.ld(8, G.INS_SKIPS)
    p.iconst(9, 1)
    p.e("R8 = R8 + R9;")
    p.st(G.INS_SKIPS, 8)
    p.jump("", done)
    p.place(go)
    run()
    p.place(done)


def _gains_of(p: Prog) -> None:
    """_gains of the type C[typ]"""
    p.ld(5, C["typ"])
    p.iconst(12, 7)
    p.if_(5, "GE", 12, lambda: _gains(p, D.IN_GAIN, 1.0, D.OUT_GAIN), lambda: _gains(p, 1.0, D.CHAIN_GAIN, 1.0),
          kind="i")


def _typed(p: Prog, X: M.Ctx, slot_sw) -> None:
    """an ON slot of TYPE 1..11 (its record floats made): its base-width band's setup (_band_setup), X = the input
    (SER: the block x (1 + DRIV) x the type's input gain; PAR: F2_IN x the type's PAR gain x (1 + DRIV)), the band on X
    when BW.RT is PRE, the type's filter on X (1..6 stock's, dnfw.filter2.stock, emit mode only; 7..11 filter 1's ANALOG
    machine, _analog), the band when BW.RT is POST, then the crossfade.
    2026-11-26 (the DSP upload's room): the input and the crossfade one copy for every type"""
    from . import stock as ST
    _band_setup(p)
    _gains_of(p)
    _bit(p, 11, 16)                              # PAR
    p.ld(1, C["w1"])
    _input(p, 11)
    _band_render(p, post=False)
    p.ld(5, C["typ"])
    p.iconst(12, 7)
    p.if_(5, "GE", 12, lambda: _analog(p, X, slot_sw), lambda: ST.run(p), kind="i")
    if p.run and p.mem.get(C["typ"]) < 7:
        return                                   # (run mode: stock's filters are not modelled; the slot as it is)
    if not p.run:
        p.place(PREMIX_STOCK)
        p.place(PREMIX_A2)
    _band_render(p, post=True)
    _mix(p)


# 2026-11-26 (the User: BASE / WDTH / BW.RT on FILTER 2, the same as filter 1's): stock's base-width band, its own
# functions on FILTER 2's own 8 words a slot (design.BW_DDR), as the chain runs filter 1's (measured in the SHARC runner,
# scratch probe_band.py: setup 0xb813e8 every block for every slot from 0x1c929b, (state, BASE, WDTH) as the record's
# floats; the render 0xb81368 (state, R8 in, R12 out: the chain's both the block, 32) before the type filter from 0x1c959f when BW.RT is PRE, after it
# from 0x1c9b7a when POST; reset 0xb8135a, words 6 and 7 zeroed, a block after a note (the boot's init 0xb81439 is that
# reset and a setup). FILTER 2 resets its band on a new TYPE too (its words are its own from then on)
BW_SETUP, BW_RENDER, BW_RESET = 0xB813E8, 0xB81368, 0xB8135A
BW_RET = {False: "wr_f2_bwret_pre", True: "wr_f2_bwret_post"}     # right after the band's render (X its output)


def _band_setup(p: Prog) -> None:
    """C[bw] = the slot's band words; reset on a new TYPE (TTAG not TYPE yet) or a note a block ago (C[tn] bit s), then
    the setup with BASE, WDTH (w3 bits 7..13, 14..20) as the unpack makes them (x 256 x 1/32512). Emit mode only"""
    from . import stock as ST
    if p.run:
        return
    p.ld(0, C["s"])
    p.lsh(8, 0, 5)
    p.iconst(12, D.BW_DDR)
    p.iop(8, 12, "+", 8)
    p.st(C["bw"], 8)
    p.ld(0, C["tn"])
    p.ld(1, C["s"])
    p.iconst(12, 0)
    p.iop(1, 12, "-", 1)
    from ..engines.analog2.filters import program as AP
    AP.lshr(p, 2, 0, 1)
    p.iconst(12, 1)
    p.iop(2, 2, "AND", 12)
    p.ld(8, C["sp"])
    p.seti(2, 8)
    p.ldi(9, D.TTAG, 2)
    p.ld(12, C["typ"])
    p.if_(9, "NE", 12, lambda: p.iconst(2, 1), kind="i")

    def reset():
        p.ld(4, C["bw"])
        ST._ccall(p, BW_RESET)
    p.ifz(2, "NE", reset)
    ST._rec(p, 1, "w3", 14, 0x7F, ST.REC_SCALE)  # WDTH
    ST._rec(p, 8, "w3", 7, 0x7F, ST.REC_SCALE)   # BASE
    p.fpass(12, 1)
    p.ld(4, C["bw"])
    ST._ccall(p, BW_SETUP)


def _band_render(p: Prog, post: bool) -> None:
    """the band on X when BW.RT (w0 bit 30) is POST (POST) or PRE (not POST): stock's render (the band's words, X, 32).
    Run mode: p.band_io[(slot, POST)] = (X in, X out), the DSP's (the f2dsp step): X checked against its input, then
    set to its output (p.band_bad counts a differing input); without it nothing"""
    from . import stock as ST
    p.ld(0, C["w0"])
    p.lsh(0, 0, -30)
    p.iconst(12, 1)
    p.iop(0, 0, "AND", 12)

    def render():
        if p.run:
            io = getattr(p, "band_io", None)
            key = (p.mem.get(C["s"]), post)
            if io is not None and key in io:
                win, wout = io[key]
                if [p.mem.get(D.X + 4 * i) for i in range(2 * M.N)] != list(win):
                    p.band_bad = getattr(p, "band_bad", 0) + 1
                for i, w in enumerate(wout):
                    p.mem.put(D.X + 4 * i, w)
            return
        p.ld(4, C["bw"])
        p.iconst(8, D.X)                         # (its input: R8; its output: R12, the chain's the same block)
        p.iconst(12, D.X)
        p.iconst(0, 2 * M.N)
        ST._ccall(p, BW_RENDER, pushes=(0,), reserve=True)
        p.place(BW_RET[post])                    # (the f2stock and f2dsp steps read X here)
    p.ifz(0, "NE" if post else "EQ", render)


def _analog(p: Prog, X: M.Ctx, slot_sw) -> None:
    """TYPE 7..11 (2026-11-26, the User): filter 1's ANALOG machine (SVF LADR OTA DIOD MS20), a2f.asm's slot work on
    FILTER 2's own record floats (design.REC_SH: G = MODE, FREQ, RESO, ATK DEC in w2, DEL in w3, ENV, KEY.T; one filter
    since 2026-12-20), its own state (design.A2_STATE + 64 s, a2f's layout: afresh on a new TYPE) and X (_typed: SER, the block x
    IN_GAIN x (1 + DRIV), out x OUT_GAIN; PAR, F2_IN x (1 + DRIV))"""
    _analog_ready(p)
    _analog_run(p, X, slot_sw)


def _analog_ready(p: Prog) -> None:
    """the slot's record floats, and its state afresh on a new TYPE"""
    from . import stock as ST
    ST.analog_floats(p)
    p.ld(8, C["sp"])
    p.seti(2, 8)
    p.ldi(9, D.TTAG, 2)
    p.ld(12, C["typ"])

    def fresh():                                 # (as a2f's _fresh: zeros, the last cutoff NONE)
        p.sti(D.TTAG, 2, 12)
        _ptr(p, 8, D.A2_STATE, 6)
        p.seti(3, 8)
        p.iconst(0, 0)
        p.loop_r(11, AP.SLOT_WORDS, lambda: p.stpost(3, 0))
        p.seti(3, 8)
        p.fconst(0, AP.NONE)
        p.sti(AP.C01, 3, 0)
    p.if_(9, "NE", 12, fresh, kind="i")


def _analog_run(p: Prog, X: M.Ctx, slot_sw, states: int = D.A2_STATE, block: int = D.X, model: int | None = None) -> None:
    """a2f's slot work on BLOCK, with the slot's state in STATES (64 bytes a slot). MODEL: not C[typ]'s"""
    p.ld(0, C["s"])                              # a2f's slot work's inputs
    p.st(AP.C["s"], 0)
    _ptr(p, 8, states, 6)
    p.st(AP.C["sp"], 8)
    p.iconst(0, D.REC_SH - D.REC_LO)
    p.st(AP.C["rec"], 0)
    p.iconst(0, block)
    p.st(AP.C["bufb"], 0)
    if model is None:
        p.ld(0, C["typ"])
        p.iconst(12, -7)
        p.iop(0, 12, "+", 0)
    else:
        p.iconst(0, model)
    p.st(X.C["model"], 0)
    AP.slot_call(p, X, slot_sw, "a2f.asm's one copy of a slot's work (wr_a2f_slot)")


def _save(p: Prog) -> list[str]:
    o = [f"      DM({D.SAVE_ASTAT:#x}) = ASTAT;", f"      DM({D.SAVE_M4:#x}) = M4;"]
    o += [f"      DM({D.SAVE_R + 4 * k:#x}) = R{k};" for k in range(15)]     # (R15: the displaced load sets it)
    o += [f"      DM({D.SAVE_I + 4 * j:#x}) = I{i};" for j, i in enumerate(D.SAVED_I)]
    return o


def _restore() -> list[str]:
    o = [f"      I{i} = DM({D.SAVE_I + 4 * j:#x});" for j, i in enumerate(D.SAVED_I)]
    o += [f"      R{k} = DM({D.SAVE_R + 4 * k:#x});" for k in range(15)]
    o += [f"      M4 = DM({D.SAVE_M4:#x});", f"      ASTAT = DM({D.SAVE_ASTAT:#x});"]
    return o


def _called_subs_only(p: Prog) -> None:
    """2026-11-24 (the User: FILTER 2's DSP code at least 492 B smaller, bit for bit): only the leaf subroutines a line
    of wr_f2 jumps to. M.half_call's trial emission of `half` (_half_bias_out: its lines dropped, for the biases it
    leaves) registers every subroutine `half` calls (a2rc, a2th, a2lad), and emit_subs emitted them, never reached:
    wr_f2 runs `half` through a2f.asm's copy. A subroutine that one of these tail-jumps to is still emitted (emit_subs)"""
    import re
    called = {m.group(1) for ln in p.lines for m in re.finditer(rf"wr_{p.prefix}_sub_(\w+)", ln)}
    for name in [n for n in p.subs if n not in called]:
        del p.subs[name]
        p.sub_bias.pop(name, None)


def program(slot_sw: int, pkt: int | None = None, slots: int | None = None) -> str:
    """f2.asm: wr_f2, entered from ampsw's hook A (sw 0x1c99b4, inside Elektron's per-slot chain): every register the
    pass uses saved, the pass, put back, the two displaced instructions replayed, then back to the chain. (2.0 stage 4
    family 5: with design.GENIE the pass is a unit, host_program and unit_program; this one object is the built-in form)"""
    from ..perc import flow as _FLOW
    pkt = D.pkt_ddr() if pkt is None else pkt
    slots = D.slots_ddr() if slots is None else slots
    p = Prog("emit", prefix="f2")
    _head(p, "f2.asm -- FILTER 2 (dnfw.filter2), after stock's filters.", "wr_f2")
    _entry(p)
    body(p, ctx(), pkt, slots, slot_sw)
    _exit(p)
    _called_subs_only(p)
    p.emit_subs()
    _tail(p, "wr_f2")
    return _base_text(_FLOW.fold_text(p.text()))


# -- 2.0 stage 4 family 5: FILTER 2 a genie (docs/design/dsp-load/plugins.md 10.4.5) ----------------------------------------
# f2.asm keeps the entry (I5 = BASE, every register saved), its genie table's one entry (wr_f2_gt_filter2_run, a 48-bit
# JUMP: to wr_f2_gnone as built, to the unit's entry once the loader made it LIVE), and wr_f2_gnone: the released voices'
# fade (dnfw.perc.fresh, a base pass, not FILTER 2's), the registers put back, the displaced instructions, back to the
# chain. The unit (u_filter2.asm, dnfw.waverider.loader F2_UNITS) is the pass itself and JUMPs to wr_f2_gnone when done.
# With no lamp FILTER 2 does nothing (no envelope steps, no slot filtered: the chain is stock's, as without the ColdFire's
# MAGIC); its state stays in the base's L1 (design.STATE), so a slot's state is made afresh by its TYPE tag (TTAG)
GNONE = "wr_f2_gnone"


def _head(p: Prog, title: str, entry: str) -> None:
    p.raw(f"// {title} GENERATED by scripts/gen_inserts_asm.py from")
    p.raw("// dnfw.filter2.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(f".GLOBAL {entry}.;")
    p.raw(f"{entry}.:")


def _tail(p: Prog, entry: str) -> None:
    p.raw(f".{entry}..end:")
    p.raw(f"      .type {entry}.,STT_FUNC;")


def _entry(p: Prog) -> None:
    p.raw(f"      I5 = {D.BASE:#x};".ljust(40) + "// FILTER 2's words as DM(k, I5) (_base_text)")
    for ln in _save(p):
        p.raw(ln)


def _exit(p: Prog, right: Right | None = None) -> None:
    p.place("wr_f2_out")
    from ..perc import fresh as _FRESH                 # 2026-11-26 (link-wd): our released voices faded, every block,
    _FRESH.fade(p, None if right is None else right.voice)    # after FILTER 2 (both its SER and PAR outputs), before stock's AMP
    for ln in _restore():
        p.raw(ln)
    p.raw(f"      {D.DISPLACED[0]}               // the two instructions ampsw's JUMP took the place of")
    p.raw(f"      {D.DISPLACED[1]}")
    p.jump_abs("", D.RESUME_SW, "back to the chain, before its AMP loop")


def host_program(right: Right | None = None) -> str:
    """(family 5) f2.asm as FILTER 2's genie host: the entry, the genie table (falls through to its one entry), wr_f2_gnone
    (= wr_f2_out: the fade, the registers back, the displaced instructions, back to the chain). RIGHT: the fade on a stereo
    voice's right block too"""
    from ..perc import flow as _FLOW
    from ..waverider import loader as LD
    p = Prog("emit", prefix="f2h")
    _head(p, "f2.asm -- FILTER 2's entry and genie table (dnfw.filter2; the pass is the unit u_filter2).", "wr_f2")
    _entry(p)
    pre = LD.HOSTS["f2"][0]
    p.place(f"wr_{pre}_gtab")
    for name, step in LD.gtab_order("f2"):
        p.place(LD.gtab_label(name, step))
        p.jump("", GNONE)
    p.place(GNONE)
    _exit(p, right)
    _called_subs_only(p)
    p.emit_subs()
    _tail(p, "wr_f2")
    return _base_text(_FLOW.fold_text(p.text()))


def unit_program(slot_sw: int, out_sw: int, pkt: int | None = None, slots: int | None = None,
                 right: Right | None = None, twos: Twos | None = None, half_sw: int | None = None) -> str:
    """(family 5) u_filter2.asm: the pass, entered from f2.asm's genie table with I5 = BASE and every register saved, then
    JUMP OUT_SW (f2.asm's wr_f2_gnone). SLOT_SW: a2f.asm's wr_a2f_slot. RIGHT: stereo voices too (dnfw.filter2.right).
    TWOS: two mono voices at once (dnfw.filter2.twos). HALF_SW: a2f.asm's wr_a2f_half (body)"""
    from ..perc import flow as _FLOW
    from ..waverider import loader as LD
    pkt = D.pkt_ddr() if pkt is None else pkt
    slots = D.slots_ddr() if slots is None else slots
    p = Prog("emit", prefix="f2")
    entry = LD.ins_entry_label(LD.F2_UNITS[0], "run")
    _head(p, "u_filter2.asm -- FILTER 2's pass as a genie's unit (dnfw.waverider.loader F2_UNITS).", entry)
    body(p, ctx(), pkt, slots, slot_sw, right, twos, half_sw)
    p.jump_abs("", out_sw, "f2.asm's wr_f2_gnone: the fade, the registers back, back to the chain")
    if right is not None and half_sw is not None:
        from .right import voices
        voices(p, ctx(), slots, slot_sw, right, half_sw)
    _called_subs_only(p)
    p.emit_subs()
    _tail(p, entry)
    return _base_text(_FLOW.fold_text(p.text()))


def _base_text(text: str) -> str:
    """2026-11-26 (the DSP upload's room): every DM(addr) of FILTER 2's own words inside design.BASE_LO..BASE_HI as
    DM((addr - BASE) / 4, I5) (I5 = BASE from wr_f2's entry; the displaced `I5 = DM(-24, I6)` sets the chain's back at
    its exit): the same word, the same access, 4 bytes instead of 6. Run mode reads the same words"""
    import re

    def sub(m: re.Match) -> str:
        a = int(m.group(1), 16)
        return f"DM({(a - D.BASE) // 4}, I5)" if D.BASE_LO <= a <= D.BASE_HI and a % 4 == 0 else m.group(0)
    dag1 = re.compile(r"^\s*[IM][0-7]\s*=|=\s*[IM][0-7]\s*;")   # (a DAG1 register itself moved: through I5, a DAG1
    out = []                                                    # address, the hardware rules forbid it, DAG-SAME)
    for ln in text.splitlines():
        code, sep, note = ln.partition("//")
        out.append((code if dag1.search(code) else re.sub(r"DM\((0x[0-9a-f]+)\)", sub, code)) + sep + note)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def cap_program(next_sw: int, pkt: int | None = None, right: Right | None = None) -> str:
    """f2cap.asm: wr_f2cap, between a2f and PING (our chain: no register to keep), then JUMP NEXT_SW. RIGHT: a stereo
    voice's right render too (dnfw.filter2.right)"""
    pkt = D.pkt_ddr() if pkt is None else pkt
    p = Prog("emit", prefix="f2c")
    p.raw("// f2cap.asm -- FILTER 2's PAR input (dnfw.filter2). GENERATED by scripts/gen_inserts_asm.py from")
    p.raw("// dnfw.filter2.program; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_f2cap.;")
    p.raw("wr_f2cap.:")
    cap_body(p, pkt, right)
    p.jump_abs("", next_sw, "ping.asm's wr_ping (it returns to the stock chain)")
    p.emit_subs()
    p.raw(".wr_f2cap..end:")
    p.raw("      .type wr_f2cap.,STT_FUNC;")
    from ..perc import flow as _FLOW
    return _FLOW.fold_text(p.text())


def run(mem: Mem, pkt: int, slots: int, models=None, band_io: dict | None = None) -> Prog:
    """the model on MEM; BAND_IO: the base-width band's (X in, X out) per (slot, POST) as the DSP ran it (_band_render)"""
    p = Prog("run", mem=mem)
    if band_io is not None:
        p.band_io = band_io
    body(p, ctx(models), pkt, slots)
    return p


def run_cap(mem: Mem, pkt: int) -> Prog:
    p = Prog("run", mem=mem)
    cap_body(p, pkt)
    return p
