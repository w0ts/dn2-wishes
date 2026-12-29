# SPDX-License-Identifier: AGPL-3.0-or-later
"""(2.2) The source selector LOOP, THRU and the envelope followers share: which of the DSP's taps a machine listens to,
as one MASK word, and one DSL routine (dnfw.perc.dsl) that sums the chosen taps' stereo blocks into a block of the
caller's, each tap at its unity level x the caller's GAIN. Emit mode gives its assembly (inlined where it is called),
run mode its exact model; `reference` is the same sum in numpy.

The MASK (bit k: tap k, TAPS' order):
  bits 0..15  T1..T16: track t's panned stereo block at the output stage (TRK_BUF + 0x100 t, R at + 0x80), the block
              before; x TRK_UNITY / TRK_GAIN, the level a FLEX take of the track plays at (dnfw.sampler.machines)
  bit 16      MAIN: the whole mix, the block before (MAIN_TAP, R at + 0x80); x 10^(MAIN_PLAY_DB / 20)
  bit 17      IN: the inputs (IN_BUF, R at + 0x80); x 10^(MAIN_PLAY_DB / 20)
  bit 18      USB: the host's stereo pair, this block (USB_BUF: RX slots 0 / 1 as stock's cmd-3 input stage converts them,
              sw 0x1c9f38, the same convert as IN's, float_by -31); x IN's gain. USB AUDIO streams its pair into slots
              0x80005367 / 0x80005368 = 0 / 1 (docs/research/sharc/dsp-control-block.md), Overbridge its inputs into
              slots 0..7 (this pair the first)
  bits 19..21 CHO, DEL, REV: the chorus's, delay's and reverb's own output pair (RET_CHORUS, RET_DELAY, RET_REVERB, R at
              + 0x80: each FX's I/O descriptor's out pair, 0x257E6C + 0xc, at its return), the block before, as the output
              stage leaves it: scaled in place there (sw 0x1c2596..0x1c25ae: chorus and delay x 0x42B924DD 92.57, reverb x
              0x423924DD 46.29), as it scales the track taps' blocks in place (x 0x413A068E, TRK_GAIN), and then both go to
              the mix through the same channel-table gain (k 34..39 and 2..33, 1.4286). So x the track taps' gain: a return
              at the level against the tracks it has in the mix. (The output stage plays B, these, or the copy at + 0x100,
              A, by the frame word at 0xa7a; at the FX's return A was B x one constant a block, 0.37 / 0.56 / 0.20 for
              delay / reverb / chorus on the kit words tried.)
  bits 22..31 reserved; mix skips them
(2026-12-28, RAM22: the runner's proof of bits 18..21, a known word in every slot and frame of the receive window, and
each FX alone sent a note, is in docs/design/dsp-load/dsp-room-2026-12-17.md section 13.)
The SRC knob's choices (CHOICES): OFF, T1..T16, MAIN, IN, CUST, USB, CHO, DEL, REV (one tap each but CUST, a mask of
several taps). USB..REV came after CUST (2.2, RAM22's taps), so CUST keeps its number 19.
CUST's mask, on a machine: four knobs of its own labelled CST1..CST4 (CUST_LABELS), saved with the sound as any knob:
CST1 bits 0..5 (T1..T6), CST2 bits 6..11 (T7..T12), CST3 bits 12..17 (T13..T16, MAIN, IN), each 0..63; CST4 bits
18..21 (USB, CHO, DEL, REV), 0..15 (CUST_TOPS). The ColdFire's CUST picker (csrc/srcsel/pick.c) finds them by these
labels and tops, and the SRC knob by its label and its len(CHOICES) choices.
"""
from __future__ import annotations

import numpy as np

from .perc.dsl import Prog, f32, s32

TRK_BUF, TRK_STRIDE = 0x259F68, 0x100
MAIN_TAP = 0x200A9000
IN_BUF = 0x268538
USB_BUF = 0x268638
RET_DELAY, RET_REVERB, RET_CHORUS = 0x25B068, 0x25B368, 0x25B668     # each FX block 0x300: send in, out (here), x level
RIGHT = 0x80                               # a tap's right half, bytes after its left
BLOCK = 32
TRK_GAIN = 11.627
TRK_UNITY = 0.1696 / 0.0725 * 10.0 ** (24.0 / 20.0)    # machines.TRK_UNITY at TRK_HW_DB 24
MAIN_PLAY = 10.0 ** (24.0 / 20.0)                       # machines.MAIN_PLAY_DB 24
G_TRK, G_MAIN = f32(TRK_UNITY / TRK_GAIN), f32(MAIN_PLAY)
TRACK_BITS, MAIN_BIT, IN_BIT = 0xFFFF, 16, 17
USB_BIT, CHO_BIT, DEL_BIT, REV_BIT = 18, 19, 20, 21
ONE_BITS = (MAIN_BIT, IN_BIT, USB_BIT, CHO_BIT, DEL_BIT, REV_BIT)     # mix's taps after the tracks, in this order
USED_BITS = TRACK_BITS | sum(1 << b for b in ONE_BITS)
TAPS = tuple([(TRK_BUF + TRK_STRIDE * t, G_TRK) for t in range(16)]
             + [(MAIN_TAP, G_MAIN), (IN_BUF, G_MAIN), (USB_BUF, G_MAIN),
                (RET_CHORUS, G_TRK), (RET_DELAY, G_TRK), (RET_REVERB, G_TRK)])
CHOICES = ("OFF", *(f"T{k}" for k in range(1, 17)), "MAIN", "IN", "CUST", "USB", "CHO", "DEL", "REV")
CUST = CHOICES.index("CUST")                # 19: the choices after it are bits 18.. (choice - 2)
CUST_LABELS = ("CST1", "CST2", "CST3", "CST4")
CUST_BITS = 6
CUST_TOP = (1 << CUST_BITS) - 1
CUST_TOPS = (CUST_TOP, CUST_TOP, CUST_TOP, (1 << (len(TAPS) - 3 * CUST_BITS)) - 1)    # CST4: bits 18..21, 0..15
CUST_MASK = (1 << len(TAPS)) - 1
assert CUST_MASK == USED_BITS


def cust_split(mask: int) -> tuple[int, ...]:
    """MASK (bits 0..21) as the four CST knobs' values"""
    return tuple(mask >> (CUST_BITS * k) & top for k, top in enumerate(CUST_TOPS))


def cust_join(values) -> int:
    """the four CST knobs' values as the MASK (each kept to its own bits)"""
    return sum((v & top) << (CUST_BITS * k) for k, (v, top) in enumerate(zip(values, CUST_TOPS)))


def cust_of_knobs(p: Prog, d: int, regs: tuple[int, ...]) -> None:
    """Rd = the MASK of the four CST knobs' values in REGS (each 0..127; kept to its own bits). Rd not in REGS, not
    R12. Clobbers R12 and REGS[1:]"""
    assert len(regs) == len(CUST_TOPS) and d not in regs and 12 not in regs and d != 12
    p.iconst(12, CUST_TOPS[0])
    p.iop(d, regs[0], "AND", 12)
    for k in range(1, len(regs)):
        p.iconst(12, CUST_TOPS[k])
        p.iop(regs[k], regs[k], "AND", 12)
        p.lsh(regs[k], regs[k], CUST_BITS * k)
        p.iop(d, d, "OR", regs[k])


# OUT's room: a transient L1 area every user of the selector may share (reloc F_SHARED, one grant for all of them: mix writes
# OUT before anything reads it, every call). In L1 the sum's read-modify-write costs no L2 access: in LOOP's 16-track case
# of 18 taps a slot, 185,322 cycles against 321,718 in L2 [M, the runner's clock model]
MIX_KEY = 0x5353                            # 'SS' (RIFT's hot scratch is 0x5249, PARA's 0x5056)
MIX_BYTES = 4 * 2 * BLOCK


def mix_area():
    """the area a unit names for OUT: L1, falling back to L2, shared under MIX_KEY, never cleared (dnfw.waverider.reloc)"""
    from .waverider import reloc as R
    return R.Area(R.A_L1, R.F_SHARED | R.F_NOZERO | R.F_FALLBACK, 2, MIX_BYTES, key=MIX_KEY)


def choice_mask(i: int, cust: int = 0) -> int:
    """SRC choice I (CHOICES' index) -> its MASK; CUST: the caller's mask CUST; past CUST: bit I - 2"""
    return cust if i == CUST else 0 if i == 0 else 1 << (i - 1) if i < CUST else 1 << (i - 2)


def mask_of_choice(p: Prog, d: int, i: int, cust: int) -> None:
    """Rd = choice_mask(Ri, Rcust) (Ri 0..len(CHOICES) - 1; Rcust the caller's CUST mask). D, I, CUST differ, none
    R12. Clobbers R12"""
    assert len({d, i, cust, 12}) == 4
    p.iconst(d, 1)
    p.dec(12, i)
    p.e(f"R{d} = LSHIFT R{d} BY R12;", "OFF: by -1, so 0")
    if p.run:
        n = s32(p.r[12])
        p.setR(d, (p.r[d] << n) if n >= 0 else (p.r[d] >> -n))
    p.iconst(12, CUST)

    def past() -> None:
        p.lsh(d, d, -1)                         # past CUST: one bit lower (CUST takes no bit)
    p.if_(i, "GT", 12, past, kind="i")
    p.iconst(12, CUST)
    p.if_(i, "EQ", 12, lambda: p.ipass(d, cust), kind="i")


def _add_tap(p: Prog, src: int, gain: float, out: int) -> None:
    """the tap at Rsrc (L, R at + RIGHT) x F5 x GAIN stored in OUT (R13 = 0: the first tap) or added to it; R13 = 1"""
    p.fconst(12, gain)
    p.fop(6, 5, "*", 12)                        # F6 = GAIN x the tap's unity
    p.seti(0, src)
    p.iconst(12, RIGHT)
    p.iop(12, 12, "+", src)
    p.seti(1, 12)
    p.iconst(12, out)
    p.seti(2, 12)
    p.iconst(12, out + RIGHT)
    p.seti(3, 12)

    def store():
        def frame():
            p.ldpost(0, 0)
            p.fop(0, 0, "*", 6)
            p.stpost(2, 0)
            p.ldpost(1, 1)
            p.fop(1, 1, "*", 6)
            p.stpost(3, 1)
        p.loop_r(11, BLOCK, frame, one=11)

    def accumulate():
        def frame():
            p.ldpost(0, 0)
            p.fop(0, 0, "*", 6)
            p.ldi(2, 0, 2)
            p.fop(2, 2, "+", 0)
            p.stpost(2, 2)
            p.ldpost(1, 1)
            p.fop(1, 1, "*", 6)
            p.ldi(3, 0, 3)
            p.fop(3, 3, "+", 1)
            p.stpost(3, 3)
        p.loop_r(11, BLOCK, frame, one=11)
    p.ifz(13, "EQ", store, accumulate)
    p.iconst(13, 1)


def _tracks(p: Prog, out: int) -> None:
    """the track taps of R4: a scan of its low 16 bits that stops at the last one set (R8 what is left, R9 the track)"""
    p.iconst(12, TRACK_BITS)
    p.iop(8, 4, "AND", 12)
    p.iconst(9, 0)

    def one() -> None:
        p.iconst(12, 1)
        p.iop(10, 8, "AND", 12)

        def on() -> None:
            p.lsh(7, 9, 8)                      # x 0x100
            p.iconst(12, TRK_BUF)
            p.iop(7, 12, "+", 7)
            _add_tap(p, 7, G_TRK, out)
        p.ifz(10, "NE", on)
        p.inc(9)
        p.lsh(8, 8, -1)
    p.e("R8 = PASS R8;")
    if p.run:
        while p.r[8]:
            one()
        return
    top, end = p.label("ssel"), p.label("ssed")
    p.jump("EQ", end)
    p.place(top)
    one()
    p.e("R8 = PASS R8;")                        # (a shift sets SZ, not AZ)
    p.jump("NE", top)
    p.place(end)


def mix(p: Prog, out: int) -> None:
    """the taps of MASK (R4) summed into OUT (a DM address: 64 words, L 32 then R 32), each x its unity gain x GAIN (F5).
    No tap: OUT is zeros. Keeps R4, R5 and R14, R15. Clobbers R0..R3, R6..R13, I0..I3"""
    p.iconst(13, 0)                             # R13: a tap is in OUT
    _tracks(p, out)
    for bit in ONE_BITS:
        at, g = TAPS[bit]
        p.iconst(12, 1 << bit)
        p.iop(10, 4, "AND", 12)

        def on(at: int = at, g: float = g) -> None:
            p.iconst(7, at)
            _add_tap(p, 7, g, out)
        p.ifz(10, "NE", on)

    def zeros() -> None:
        p.iconst(12, out)
        p.seti(2, 12)
        p.iconst(0, 0)
        p.loop_r(11, 2 * BLOCK, lambda: p.stpost(2, 0), one=11)
    p.ifz(13, "EQ", zeros)


def reference(mask: int, gain: float, blocks: dict[int, np.ndarray]) -> np.ndarray:
    """numpy: MASK's taps (BLOCKS: tap k -> (2, 32) float32, L and R) summed as mix sums them -> (2, 32) float32"""
    out, first = np.zeros((2, BLOCK), np.float32), True
    for k, (_at, g) in enumerate(TAPS):
        if mask >> k & 1:
            term = blocks[k].astype(np.float32) * np.float32(np.float32(gain) * np.float32(g))
            out = term if first else (out + term).astype(np.float32)
            first = False
    return out
