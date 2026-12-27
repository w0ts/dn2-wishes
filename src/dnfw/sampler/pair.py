"""2026-12-24: a stereo sample's block, left and right at once (docs/design/dsp-load/voice-chain.md, "The stereo reader").

A stereo sample is SM.FMT_I16S: one 32-bit word a frame, the left int16 in its low half, the right one in its high half (the
format De-Pattern's stereo builds use too). Its two sides share everything but the frames: the position, the fraction,
the interpolator's row, the decimator's coefficients, LEV, the fades. So one loop makes both in the SHARC's SIMD mode, the
left side on PEx and the right one on PEy (Prog.pair): the frames lie L, R, L, R, and a coefficient reaches both sides
by one broadcast load. The shape is fastread's, and so are the operations and their order on each side: a stereo sample whose two
sides are a mono sample gives that sample's block, bit for bit, on both (test_sampler_pair).

1. `copy`: the block's frames from the pool (DDR) into BUF (L1), as floats;
2. `kernel`: the 96 kHz ticks into W, after the decimator's own first words;
3. `outputs`: the decimator over W into OUT, LEV applied;
4. `split`: OUT into the track's buffer (left) and the right side's block, with the fades and a retrigger's sum.

A forward loop's end is no edge: `copy` reads on from the loop's start (`rounds`), so a short loop costs what a long note does.
Any other block whose ticks may reach the window's edge gathers each tick's six frames one by one (`edge_ticks`): the kernel then
runs once a tick. A mono sample that starts while a stereo note fades out renders as any mono one and is added to both sides (`over`).

What it needs of a build (Sides, Layout.right; None: no stereo reader, and the program's text is what it was): the right sides'
blocks, their decimators, and a word with a bit a voice that has one, cleared before each block's voices (`new_block`).
"""

from __future__ import annotations

from typing import NamedTuple

from ..perc.dsl import Prog
from . import fastread as FR
from . import packed as PK
from . import stereo


class Sides(NamedTuple):
    """the right sides' memory: MASK a word, bit T voice T's block has a right side; BLOCKS 32 words a voice; DEC the right
    decimators, laid out as the left ones"""
    mask: int
    blocks: int
    dec: int


# the scratch (Layout.fast, fastread's): everything L, R, L, R
W_OFF = 0
H_OFF = W_OFF + 8 * FR.W_WORDS
OUT_OFF = H_OFF + 8 * FR.H_WORDS
BUF_OFF = OUT_OFF + 8 * 32
NBUF = (FR.BYTES - BUF_OFF) // 8        # frames BUF holds
KMAX = NBUF - 6
RATE_MAX = (KMAX - 2) / 64.0            # frames a 96 kHz tick the block way
TICKS_AT = W_OFF + 8 * 8                # the first tick's pair in W


MIN_LOOP = 16                           # frames: a shorter loop goes tick by tick (as De-Pattern's reader)


def rounds(p: Prog, L, rate_max: float | None = None) -> None:
    """after a decide that said no (R13 = 1): R13 = 0, R1 = K, R2 = the position when the block's one trouble is a forward loop's
    end. The taps' window is then the loop itself, so `copy` lays the frames in a row round it and the ticks never see the
    edge. Clobbers R0..R2, R7, R9, R12..R15"""
    from . import program as P
    C = L.C
    bad = lambda: p.iconst(13, 1)                # noqa: E731
    p.iconst(13, 0)
    P.v(p, 0, "on")
    p.ifz(0, "EQ", bad)
    P.v(p, 0, "frac")                            # (as fastread.decide: a NaN or a negative fails as an integer)
    p.ifz(0, "LT", bad)
    p.iconst(12, FR._bits(1.0))
    p.if_(0, "GE", 12, bad, kind="i")
    p.ld(0, C["rate"])
    p.ifz(0, "LT", bad)
    p.iconst(12, FR._bits(RATE_MAX if rate_max is None else rate_max))
    p.if_(0, "GE", 12, bad, kind="i")
    p.fconst(12, 64.0)
    p.fop(1, 0, "*", 12)
    p.fconst(12, 2.0)
    p.fop(1, 1, "+", 12)
    p.trunc(1, 1)
    P.v(p, 7, "mode")
    p.iconst(12, 2)
    p.if_(7, "NE", 12, bad, kind="i")
    P.v(p, 2, "pos")
    p.ifz(2, "LT", bad)
    p.ld(14, C["b"])
    p.ld(15, C["c"])
    p.if_(2, "GE", 15, bad, kind="i")
    p.iop(9, 15, "-", 14)
    p.iconst(12, MIN_LOOP)
    p.if_(9, "LT", 12, bad, kind="i")


def _until_none(p: Prog, body, left: int) -> None:
    """BODY, again until R<left>, which it counts down to 0, is 0"""
    top = p.label("piece")
    p.place(top)
    if p.run:
        while True:
            body()
            if not p.r[left]:
                return
    body()
    p.ipass(left, left)
    p.jump("NE", top)


def copy(p: Prog, L) -> None:
    """BUF = the K + 6 frames from R2 on as float pairs (R1 = K), from the window's start again after its end; C['n'] = R2.
    Clobbers R0, R2..R7, R10..R12, R14, R15, I0, I1"""
    from . import program as P
    p.st(L.C["n"], 2)
    P.v(p, 10, "base")
    p.ld(14, L.C["b"])
    p.ld(15, L.C["c"])
    p.iconst(12, L.fast + BUF_OFF)
    p.seti(0, 12)
    p.iconst(12, 6)
    p.iop(3, 12, "+", 1)
    p.iconst(6, 0xFFFF0000 - (1 << 32))
    p.iconst(7, -31)
    p.iconst(5, 1)                       # the right side's int16 is on top already
    p.dup(5, 6, 7)
    p.iconst(5, 0x10000)                 # the left one goes there

    def frames():
        p.ldpost(4, 1)

        def one():
            p.par(("ssi", 0, 4, 5), ("ld", 4, 1))
            p.iop(0, 0, "AND", 6)
            p.float_(0, 0, 7)
            p.stpost(0, 0, step=2)
        p.loop_hw(None, one, cnt=11)

    def piece():                         # to the window's end, or all that is left
        p.iop(11, 15, "-", 2)
        p.iop(11, 11, "MIN", 3)
        p.iop(3, 3, "-", 11)
        p.lsh(12, 2, 2)
        p.iop(12, 12, "+", 10)
        p.seti(1, 12)
        p.dup(11)
        p.pair(frames, keep=(5, 6, 7, 11))
        p.ipass(2, 14)
    _until_none(p, piece, 3)


# the loops' index registers (dnfw.sampler.packed); I1 broadcasts, so H is I2 here
REGS = PK.Regs({"TAP": ("I0", "M4", 2), "ROW": ("I1", "M6", 1), "OUT": ("I3", "M3", 2), "W": ("I0", "M4", 2), "H": ("I2", "M3", 2)})


def kernel(p: Prog, L) -> None:
    """R2 ticks, the last tap of the first one at I0, the fraction F10, the rate F14, R8 the words a frame (negative backward): a
    pair of samples each to I3 (M3 on), after ONE PAIR of rubbish. After it I0 and F10 are the next tick's, F1 (S1) the last sample.
    One copy (a leaf subroutine). fastread's tick on both sides (packed.TICK). Clobbers R0..R15, I1, I12, M4."""
    p.call("pair_kernel", lambda: _kernel(p, L))


def _kernel(p: Prog, L) -> None:
    FR.tick_consts(p, L)
    keep = (0, 2, 4, 5, 8, 9, 10, 13, 14, 15)
    p.dup(*keep)
    p.pair(lambda: PK.ticks(p, REGS), keep=keep)


def ticks(p: Prog, L) -> None:
    """the block's 64 ticks from BUF (f0 in C['n']), the position and the fraction back into the voice"""
    from . import program as P
    FR.taps_in(p, L, L.fast + BUF_OFF, 2)
    p.iconst(12, L.fast + TICKS_AT - 8)          # (the kernel's rubbish: the decimator's last pair, which `prefix` writes after)
    p.seti(3, 12)
    PK.step(p, 3, 2)
    p.iconst(2, 64)
    kernel(p, L)
    FR.taps_out(p, L, L.fast + BUF_OFF, 2)
    FR.past_end(p)
    P.vs(p, "pos", 9)


def edge_ticks(p: Prog, L) -> None:
    """the 64 ticks one by one, as program.tick and program.advance make them: six frames in order from the pool round the
    window's edge into BUF, then the kernel once."""
    from . import program as P
    C = L.C
    p.iconst(12, L.fast + TICKS_AT)
    p.seti(3, 12)
    PK.step(p, 3, 0)                             # the kernel's rubbish and its one pair to the same place, the pair last

    def gather():
        P.v(p, 9, "pos")
        p.ld(14, C["b"])
        p.ld(15, C["c"])
        p.iop(6, 15, "-", 14)                    # the window's length
        P.v(p, 0, "mode")
        p.iconst(12, 2)

        def back():                              # backward: the six frames up to pos
            p.iconst(12, -5)
            p.iop(9, 9, "+", 12)
            p.if_(9, "LT", 14, lambda: p.iop(9, 9, "+", 6), kind="i")
            p.iop(9, 9, "MAX", 14)               # (a window under five frames)
        p.if_(0, "LT", 12, back, kind="i")
        P.v(p, 10, "base")
        p.iconst(12, L.fast + BUF_OFF)
        p.seti(0, 12)

        def frame():
            p.lsh(12, 9, 2)
            p.iop(12, 12, "+", 10)
            p.seti(1, 12)
            p.ldi(1, 0, 1)
            p.lsh(0, 1, 16)
            p.iconst(12, 0xFFFF0000 - (1 << 32))
            p.iop(1, 1, "AND", 12)
            p.iconst(12, -31)
            p.float_(0, 0, 12)
            p.float_(1, 1, 12)
            p.stpost(0, 0)
            p.stpost(0, 1)
            p.iconst(12, 1)
            p.iop(9, 9, "+", 12)
            p.if_(9, "GE", 15, lambda: p.iop(9, 9, "-", 6), kind="i")
        p.loop_r(11, 6, frame)
        P.v(p, 10, "frac")
        p.ld(14, C["rate"])
        p.iconst(9, L.fast + BUF_OFF + 8 * 5)
        p.seti(0, 9)
        p.iconst(8, 2)
        p.iconst(2, 1)
        kernel(p, L)
        p.ldpost(1, 3, step=2)                   # (I3 on to the next tick's)
        P.advance(p, L)

    def one():
        P.v(p, 0, "on")
        p.ifz(0, "NE", gather, lambda: (p.iconst(0, 0), p.stpost(3, 0), p.stpost(3, 0)))
    p.loop(C["count"], 64, one)


def _right_dec(p: Prog, L) -> None:
    """I5 = the right side's decimator words (I5 the left's before)"""
    p.geti(12, 5)
    p.iconst(13, L.right.dec - L.dec)
    p.iop(12, 12, "+", 13)
    p.seti(5, 12)


def _sides(p: Prog, L, w: int, h: int, step: int, side) -> None:
    """SIDE once for the left (I0 at W + w bytes, I1 at H + h) and once for the right, a word on; I5 the left's again after"""
    from . import program as P
    for lane in (0, 1):
        p.iconst(12, L.fast + W_OFF + w + 4 * lane)
        p.seti(0, 12)
        p.iconst(12, L.fast + H_OFF + h + 4 * lane)
        p.seti(1, 12)
        if lane:
            _right_dec(p, L)
        p.call(f"pair_{side.__name__}", lambda: side(p, step))
    P.dec_at(p, L)


def _before(p: Prog, step: int) -> None:
    """fastread.prefix for one side: every other word"""
    p.geti(12, 5)
    p.iconst(13, 12)
    p.iop(12, 12, "+", 13)
    p.seti(3, 12)

    def one():
        p.ldi(1, 8, 3)
        p.ldi(2, 4, 3)
        p.ldm(0, 3)
        p.stpost(0, 0, step=step)
        p.stpost(0, 1, step=step)
        p.stpost(1, 2, step=step)
    p.loop_r(13, 4, one, one=12)


def _after(p: Prog, step: int) -> None:
    """fastread.suffix for one side: every other word, downward"""
    p.geti(12, 5)
    p.seti(3, 12)

    def one():
        p.ldpost(1, 0, step=step)
        p.ldpost(0, 0, step=step)
        p.ldpost(2, 1, step=step)
        p.sti(8, 3, 1)
        p.sti(4, 3, 2)
        p.stpost(3, 0)
    p.loop_r(13, 4, one, one=12)


def prefix(p: Prog, L) -> None:
    """W's and H's first pairs from the voice's two decimators"""
    _sides(p, L, 0, 0, 2, _before)


def suffix(p: Prog, L) -> None:
    """the two decimators' words back from the block's last pairs"""
    _sides(p, L, 8 * (FR.W_WORDS - 1), 8 * (FR.H_WORDS - 1), -2, _after)


def outputs(p: Prog, L) -> None:
    """the block's 32 output pairs into OUT (fastread.outputs' samples on both sides; 0.5 and LEV one factor: a power of two)"""
    p.iconst(12, L.T["decim"])
    p.seti(1, 12)
    for k, d in enumerate((1, 5, 4, 0)):
        p.ldi(d, k, 1)
    p.ld(2, L.C["tmp"])
    p.fconst(12, 0.5)
    p.fop(2, 2, "*", 12)
    p.geti(12, 2)                                # I2, the voice, comes back after
    p.st(L.fast + BUF_OFF, 12)
    for i, off in ((0, W_OFF), (2, H_OFF), (3, OUT_OFF)):
        p.iconst(12, L.fast + off)
        p.seti(i, 12)
    PK.step(p, 3, 2)
    PK.step(p, 4, 4)
    p.iconst(6, 32)
    keep = (0, 1, 2, 4, 5, 6)
    p.dup(*keep)
    p.pair(lambda: PK.samples(p, PK.DECIM_PAIR, PK.PAIR_H1, REGS, cnt=6), keep=keep)
    p.ld(12, L.fast + BUF_OFF)
    p.seti(2, 12)


def right_block(p: Prog, L, i: int) -> None:
    """Ii = this voice's right block. Clobbers R9, R12"""
    p.ld(9, L.C["t"])
    p.lsh(9, 9, 7)
    p.iconst(12, L.right.blocks)
    p.iop(12, 12, "+", 9)
    p.seti(i, 12)


def bit(p: Prog, L, d: int) -> None:
    """Rd = this voice's bit of the mask. Clobbers R12"""
    from ..perc import program as PP
    p.iconst(d, 1)
    p.ld(12, L.C["t"])
    PP._shift_by(p, d, 12)


def if_right(p: Prog, L, body) -> None:
    """BODY when this voice's block has a right side. Clobbers R0, R1, R12 (R9 in right_block)"""
    bit(p, L, 1)
    p.ld(0, L.right.mask)
    p.iop(0, 0, "AND", 1)
    p.ifz(0, "NE", body)


def split(p: Prog, L) -> None:
    """OUT into the track's buffer (I4) and the right block, through fastread._tail's fades; on a retrigger's second pass added
    to what the old note left (a mono one left its block for both sides). The voice's mask bit set. A voice whose right side
    has no path (stereo.allowed) plays (left + right) / 2 and leaves its bit clear; its right block is then no one's."""
    from . import program as P
    C = L.C
    stereo.allowed(p, L)
    bit(p, L, 1)
    p.ld(0, L.right.mask)
    p.iop(2, 0, "AND", 1)
    p.iop(8, 8, "OR", 2)                         # (the old note's block has two sides: so has the sum)

    def old_mono():                              # the right side starts as the old note's one block
        p.geti(12, 4)
        p.seti(0, 12)
        p.loop_r(11, 32, lambda: (p.ldpost(0, 0), p.stpost(3, 0)))

    def two():
        p.iop(0, 0, "OR", 1)
        p.st(L.right.mask, 0)
        right_block(p, L, 3)
        p.ld(9, C["add"])
        p.ifz(9, "NE", lambda: p.ifz(2, "EQ", old_mono))
    p.ifz(8, "NE", two, lambda: mix(p, L))
    right_block(p, L, 3)
    p.iconst(12, L.fast + OUT_OFF)
    p.seti(0, 12)
    P.v(p, 9, "fin")
    P.v(p, 10, "fade")
    p.iop(9, 9, "OR", 10)

    def gains():                                 # both sides at once, in place; then the pointers again
        def seat():
            p.iconst(12, L.fast + OUT_OFF)
            p.seti(0, 12)
            p.seti(3, 12)
        FR.fades(p, seat, lambda: p.call("pair_ramp", lambda: _ramp(p)))
        seat()
        right_block(p, L, 3)
    p.ifz(9, "NE", gains)
    p.ld(9, C["add"])

    def plain():
        p.ldpost(0, 0)
        p.ldpost(1, 0)
        p.stpost(4, 0)
        p.stpost(3, 1)

    def summed():
        p.ldpost(0, 0)
        p.ldi(12, 0, 4)
        p.par(("+", 8, 0, 12), ("ld", 1, 0))
        p.ldi(13, 0, 3)
        p.fop(9, 1, "+", 13)
        p.stpost(4, 8)
        p.stpost(3, 9)
    p.ifz(9, "EQ", lambda: p.loop_hw(32, plain), lambda: p.loop_hw(32, summed, cnt=2))


def _ramp(p: Prog) -> None:
    """packed.ramp over OUT's 32 pairs"""
    PK.step(p, 3, 2)
    PK.step(p, 4, 2)
    keep = (2, 4, 10, 13)
    p.dup(*keep)
    p.pair(lambda: PK.ramp(p, REGS, cnt=2), keep=keep)


def mix(p: Prog, L) -> None:
    """OUT's pairs = (left + right) / 2 on both sides. Clobbers R0, R1, R9, R10, R12, I0, I3"""
    p.iconst(12, L.fast + OUT_OFF)
    p.seti(0, 12)
    p.seti(3, 12)
    p.fconst(10, 0.5)

    def one():
        p.ldpost(0, 0)
        p.ldpost(1, 0)
        p.fop(0, 0, "+", 1)
        p.fop(0, 0, "*", 10)
        p.stpost(3, 0)
        p.stpost(3, 0)
    p.loop_r(9, 32, one)


# -- a block's start, and a mono note over a stereo one's fade ------------------------------------------------------------
def out_of_line(p: Prog, stem: str, body, where: str = stereo.SPAN) -> None:
    """BODY in the span WHERE: jumped to, and back. (2.1, dnfw.sampler.dt2lamp) with the engines in their lamp, the stereo
    reader's and STRETCH's spans are the unit's: BODY goes inline, where it is called"""
    from . import dt2lamp
    if p.run or p.cur_span == where or dt2lamp.folded(where):
        body()
        return
    there, back = p.label(stem), p.label(stem + "_back")
    p.jump("", there)
    with p.span(where):
        p.place(there)
        body()
        p.jump("", back)
    p.place(back)


def new_block(p: Prog, L) -> None:
    """before any voice: no voice has a right side yet, no note is over another's fade. Clobbers R0"""
    p.iconst(0, 0)
    p.st(L.right.mask, 0)
    p.st(kept(), 0)


def left_kept() -> int:
    """the old note's left side while a mono note renders"""
    return stereo.KEPT_L1


def kept() -> int:
    """the word that says left_kept holds one"""
    return left_kept() + 4 * 32


def over(p: Prog, L, render) -> None:
    """RENDER the pass's note. A mono one added to a stereo note's fade (C['add'], the voice's bit set) renders alone, as any mono
    note does, then is added to each side: the sums the mono reader makes, at a mono note's cost. (2026-12-24: such a note's
    first block went frame by frame through the pair's kernel, 638,000 cycles with 16 of them.)"""
    from . import program as P
    C = L.C

    def keep():                                  # the old left side aside, and no add
        P.buffer(p, L)
        p.iconst(12, left_kept())
        p.seti(0, 12)
        p.loop_r(11, 32, lambda: (p.ldpost(0, 4), p.stpost(0, 0)))
        p.iconst(0, 1)
        p.st(kept(), 0)
        p.iconst(0, 0)
        p.st(C["add"], 0)

    def mono():
        P.v(p, 0, "fmt")
        p.iconst(12, P.SM.FMT_I16S)
        p.if_(0, "NE", 12, keep, kind="i")

    def both_sides():
        P.buffer(p, L)
        right_block(p, L, 3)
        p.iconst(12, left_kept())
        p.seti(0, 12)

        def one():
            p.ldi(0, 0, 4)
            p.ldpost(1, 0)
            p.ldi(2, 0, 3)
            p.fop(1, 1, "+", 0)
            p.fop(2, 2, "+", 0)
            p.stpost(4, 1)
            p.stpost(3, 2)
        p.loop_r(11, 32, one)
        p.iconst(0, 0)
        p.st(kept(), 0)
    p.ld(0, C["add"])
    p.ifz(0, "NE", lambda: out_of_line(p, "over", lambda: if_right(p, L, mono)))
    render()
    p.ld(0, kept())
    p.ifz(0, "NE", lambda: out_of_line(p, "sum", both_sides))


def block(p: Prog, L) -> None:
    """a stereo voice's block (I5 its left decimator, I4 its buffer)"""
    FR.decide(p, L, RATE_MAX)
    p.ifz(13, "NE", lambda: rounds(p, L))

    def in_a_row():
        copy(p, L)
        ticks(p, L)
    p.ifz(13, "EQ", in_a_row, lambda: edge_ticks(p, L))
    prefix(p, L)
    outputs(p, L)
    suffix(p, L)
    FR.shared(p, L, "split", lambda: split(p, L), here=True)


def reset(p: Prog, L) -> None:
    """a note: the right decimator cleared too (I5 the left's, and again after). Clobbers R0, R12, R13"""
    _right_dec(p, L)
    p.iconst(0, 0)
    for k in range(12):
        p.sti(k, 5, 0)
    p.iconst(13, L.dec - L.right.dec)
    p.geti(12, 5)
    p.iop(12, 12, "+", 13)
    p.seti(5, 12)
