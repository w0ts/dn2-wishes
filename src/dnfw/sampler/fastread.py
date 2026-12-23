"""2026-12-14 (opt16-smp): the DT2 reader's block, a block at a time (docs/design/dsp-load/dsp-cost.md).

The reader (ONESHOT, REPITCH, GRID, SLICE, WERP: `program.render`) ran sample by sample: for each output sample
two 96 kHz ticks (a subroutine each, every voice word loaded and stored again, the taps' window tested tap by
tap), then the 2:1 decimator (a subroutine shifting its twelve words through memory). About 11,500 instructions
a voice a block in the SHARC runner, 14,000 on its memory clock: 16 voices did not fit the frame (the User's DN2,
2026-12-14: 14 at most). The Digitakt II's own reader (its section 7, 0x1c4f81 and the decimator at 0xb80000)
runs its 64 ticks in one loop into a work buffer, then the decimator once over the block: this is that shape.

Who makes a block's 64 ticks (`block`; 2026-12-19, Wishes 2.0):
- upstream's fast PCM reader (v1.08, from kittito's fork: program._batch_i16) at the steps where it is the faster, exactly
  1/2, 1/4 and 1/8 frames a tick, for a forward int16 sample with its whole read inside the window;
- else this module's block path, when nothing in the block can reach the window's edge (`decide`): the voice sounds, its
  fraction is in [0, 1), its rate (frames a 96 kHz tick) is under RATE_MAX, and every tap of the 64 ticks, and the position
  after the last, stays inside the window without wrapping, inside the region (no end, no loop point);
- else the ticks one by one (`per_sample_ticks`: a loop's or a WERP segment's edge, a sample's end).
All three leave them in W, and one output loop follows. The block path:

1. `copy`: the frames the block can read, from the pool (DDR) into BUF (L1) as the floats the reader multiplies
   (an int16 frame / 32768, exactly as program.fetch makes it; a float32 as it is), each frame read once;
2. `ticks`: the 64 ticks, the voice's words in registers: the coefficient row from the fraction, the six taps
   from BUF against it (the moves riding on the multiplies), the MAC's floor to whole 16-bit steps, the advance;
   each tick's sample into W after the decimator's eight input words;
3. `outputs`: the decimator over W, 32 outputs, its all-pass outputs into H after its four, then the half and
   LEV, into the track's buffer;
4. the voice's words back: the position, the fraction, the decimator's twelve.

Code room: render was emitted twice (a WERP branch ran the same code as the other readers); one copy now.

The same operations in the same order on the same values as the per-sample path, which every other block still
takes (program.per_sample, kept for the tests): the output and every word of the voice's state are bit-identical (test_sampler_fast: the model, this
path against the per-sample path, block by block). The two float sums are taken in the per-sample path's order;
x + y and y + x (and x * y, y * x) are the same IEEE result. The MAC's first term starts the sum instead of
0.0 + it: they differ only in the sign of a zero, which the floor that follows never sees.

Memory: W, H and BUF are in the Monomachine render scratch (dsp.MNM_RENDER_DM, L1), transient: every voice that
uses it writes it before reading it within its own render, and the sample voices render alone after PERC's loop. The runner's
step `scratch` (scripts/sharc_scratch_step.py) overwrites all of it but the last four words around every voice and finds
no block changed; those four (the wave bank's cursor, mnm/core.py DG_AT) last from block to block, and BUF ends before them.
"""

from __future__ import annotations

import struct

from ..perc.dsl import Prog

W_WORDS = 8 + 64                 # the decimator's inputs: e4 r3 e3 r2 e2 r1 e1 r0, then the block's 64 ticks
H_WORDS = 4 + 32                 # its all-pass outputs: h4 h3 h2 h1, then the block's 32
W_OFF = 0
H_OFF = W_OFF + 4 * W_WORDS
BUF_OFF = H_OFF + 4 * H_WORDS + 16
# to the wave bank's cursor (dnfw.mnm.core DG_AT, the scratch's last four words), which DPRO-DDRW and DPRO-DENS keep from block to
# block; dsp.py asserts it. (opt16-smp: 0xD00, 720 frames: a step of 10.88..10.97 wrote over it)
BYTES = 0xCC0
NBUF = (BYTES - BUF_OFF) // 4    # frames BUF holds (704)
# the most frames a block's ticks move: K = trunc(64 rate + 2) <= KMAX, and a block reads K + 6 frames (+ 1 when an
# int16 block starts on a word's upper half), which BUF holds
KMAX = NBUF - 16
RATE_MAX = (KMAX - 2) / 64.0     # frames a 96 kHz tick (~11: 4 octaves above a 48 kHz sample's own rate)

POLY_ROW_BYTES = 24


def _bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def decide(p: Prog, L) -> None:
    """R13 = 0 when this block can take the block path (see the module); R1 = K, R2 = the first frame the
    block reads (st0). Clobbers R0..R3, R7, R9..R15."""
    from . import program as P
    C = L.C

    def bad():
        p.iconst(13, 1)
    p.iconst(13, 0)
    P.v(p, 0, "on")
    p.ifz(0, "EQ", bad)
    # the fraction in [0, 1) and the rate in [0, RATE_MAX), on their bits: a NaN or a negative fails as an integer
    P.v(p, 0, "frac")
    p.ifz(0, "LT", bad)
    p.iconst(12, _bits(1.0))
    p.if_(0, "GE", 12, bad, kind="i")
    p.ld(0, C["rate"])
    p.ifz(0, "LT", bad)
    p.iconst(12, _bits(RATE_MAX))
    p.if_(0, "GE", 12, bad, kind="i")
    p.fconst(12, 64.0)
    p.fop(1, 0, "*", 12)
    p.fconst(12, 2.0)
    p.fop(1, 1, "+", 12)
    p.trunc(1, 1)                            # K: at least the frames 64 ticks move (the fraction < 1)
    P.v(p, 9, "pos")
    p.ld(14, C["b"])
    p.ld(15, C["c"])
    P.v(p, 10, "hi")
    P.v(p, 11, "low")
    P.v(p, 7, "mode")
    p.iconst(12, 2)

    def fwd():                               # taps pos .. pos + K + 5, all in [b, c); the position under hi
        p.if_(9, "LT", 14, bad, kind="i")
        p.iconst(12, 5)
        p.iop(12, 12, "+", 9)
        p.iop(12, 12, "+", 1)
        p.if_(12, "GE", 15, bad, kind="i")
        p.if_(12, "GE", 10, bad, kind="i")
        p.ipass(2, 9)

    def rev():                               # taps pos - K - 5 .. pos, all in [b, c); the position from low on
        p.if_(9, "GE", 15, bad, kind="i")
        p.if_(9, "GE", 10, bad, kind="i")
        p.ipass(12, 9)
        p.iop(12, 12, "-", 1)
        p.if_(12, "LT", 11, bad, kind="i")
        p.iconst(3, 5)
        p.iop(12, 12, "-", 3)
        p.if_(12, "LT", 14, bad, kind="i")
        p.ipass(2, 12)
    p.if_(7, "GE", 12, fwd, rev, kind="i")


def copy(p: Prog, L) -> None:
    """BUF = the frames from f0 on as floats (R2 = st0, R1 = K on entry); C['n'] = f0, the frame BUF's first
    word is. Clobbers R0, R2, R5, R8, R10..R14, I0, I1."""
    from . import program as P
    C = L.C
    buf = L.fast + BUF_OFF
    P.v(p, 10, "base")
    P.v(p, 8, "fmt")

    def i16():
        p.lsh(12, 2, 1)
        p.iop(12, 10, "+", 12)               # st0's byte address
        p.iconst(13, 2)
        p.iop(13, 12, "AND", 13)             # 2: st0 is its word's upper half
        p.iconst(14, -4)
        p.iop(12, 12, "AND", 14)
        p.seti(1, 12)
        p.lsh(13, 13, -1)
        p.iop(2, 2, "-", 13)                 # f0: the frame at the word's lower address
        p.iconst(11, 8)
        p.iop(11, 11, "+", 1)
        p.lsh(11, 11, -1)                    # words: (K + 6 + 2) / 2
        p.iconst(12, buf)
        p.seti(0, 12)
        p.iconst(14, 0xFFFF0000 - (1 << 32))
        p.iconst(13, -31)

        def word():
            p.ldpost(0, 1)
            p.lsh(5, 0, 16)                  # the lower half (program.fetch's two forms, each / 2^31)
            p.iop(0, 0, "AND", 14)           # the upper half
            p.float_(5, 5, 13)
            p.float_(0, 0, 13)
            p.stpost(0, 5)
            p.stpost(0, 0)
        p.loop_r(11, None, word, one=8)

    def f32():
        p.lsh(12, 2, 2)
        p.iop(12, 10, "+", 12)
        p.seti(1, 12)
        p.iconst(11, 6)
        p.iop(11, 11, "+", 1)                # K + 6 frames
        p.iconst(12, buf)
        p.seti(0, 12)
        p.loop_r(11, None, lambda: (p.ldpost(0, 1), p.stpost(0, 0)), one=8)
    p.ifz(8, "NE", i16, f32)
    p.st(C["n"], 2)


PAD_OFF = H_OFF + 4 * H_WORDS     # a word: the taps' step a frame (+4 / -4 bytes)
STEP_OFF = PAD_OFF


def _tick(p: Prog, L) -> None:
    """one 96 kHz tick (program._tick's fast path, then program.advance), the taps at R9 (BUF), the fraction F10,
    the rate F11; the sample to W through I0. Clobbers R0..R8, R12..R14, I1, I3."""
    p.iconst(14, _bits(256.0))
    p.fop(12, 10, "*", 14)
    p.trunc(12, 12)                          # the row (the fraction in [0, 1): 0..255, no clamp needed)
    p.iconst(13, POLY_ROW_BYTES)
    p.mul_ssi(12, 12, 13)
    p.iconst(14, L.T["poly"])
    p.iop(12, 14, "+", 12)
    p.seti(3, 12)
    p.seti(1, 9)
    # the six taps against the row, the sum in F8 (the per-sample path's order); the advance rides on the moves
    p.ldpost(0, 1)
    p.fop(10, 10, "+", 11)                   # advance: frac + rate
    p.ldi(4, 0, 3)
    p.trunc(13, 10)                          # its whole frames
    p.ldpost(1, 1)
    p.float0(13, 13)
    p.par(("*", 8, 0, 4), ("ldk", 5, 1, 3))
    p.par(("op", 10, 10, "-", 13), ("ld", 2, 1))
    p.par(("*", 12, 1, 5), ("ldk", 6, 2, 3))
    p.trunc(13, 13)                          # (the whole frames again, from their float: exact)
    p.par(("*", 12, 2, 6), ("+", 8, 8, 12), ("ld", 3, 1))
    p.ldi(7, 3, 3)
    p.ld(14, L.fast + STEP_OFF)
    p.par(("*", 12, 3, 7), ("+", 8, 8, 12), ("ld", 0, 1))
    p.ldi(4, 4, 3)
    p.mul_ssi(13, 13, 14)                    # the frames in bytes, by the direction
    p.par(("*", 12, 0, 4), ("+", 8, 8, 12), ("ld", 1, 1))
    p.ldi(5, 5, 3)
    p.iop(9, 9, "+", 13)
    p.par(("*", 12, 1, 5), ("+", 8, 8, 12))
    p.par(("op", 8, 8, "+", 12))
    # the DT2's MAC keeps whole 16-bit steps toward -inf: floor(32768 y) / 32768 (program._tick's tail)
    p.iconst(14, _bits(32768.0))
    p.fop(8, 8, "*", 14)
    p.trunc(12, 8)
    p.float0(13, 12)
    p.iconst(14, 1)
    _dec_if_lt(p, 8, 13, 12, 14)
    p.iconst(14, -15)
    p.float_(8, 12, 14)
    p.stpost(0, 8)


def _dec_if_lt(p: Prog, a: int, b: int, d: int, one: int) -> None:
    """`COMP(Fa, Fb); IF LT Rd = Rd - Rone;`: the per-sample path's `if Fa < Fb: Rd -= 1` without its jump"""
    p.e(f"COMP(F{a}, F{b});")
    p.e(f"IF LT R{d} = R{d} - R{one};")
    if p.run and p._cmp(a, b, "f") < 0:
        p.setR(d, p.r[d] - p.r[one])


def ticks(p: Prog, L) -> None:
    """the block's 64 ticks into W[8..72); the position and the fraction back into the voice. f0 is in C['n'].
    Clobbers R0..R15, I0, I1, I3."""
    from . import program as P
    C = L.C
    buf = L.fast + BUF_OFF
    P.v(p, 9, "pos")
    p.ld(12, C["n"])
    p.iop(9, 9, "-", 12)
    P.v(p, 7, "mode")
    p.iconst(12, 4)
    p.iconst(13, 2)

    def rev():
        p.iconst(12, -4)
        p.iconst(13, 5)
        p.iop(9, 9, "-", 13)                 # backward the taps start 5 frames back
    p.if_(7, "LT", 13, rev, kind="i")
    p.st(L.fast + STEP_OFF, 12)
    p.lsh(9, 9, 2)
    p.iconst(12, buf)
    p.iop(9, 12, "+", 9)                     # R9: the taps in BUF
    P.v(p, 10, "frac")
    p.ld(11, C["rate"])
    p.iconst(12, L.fast + W_OFF + 4 * 8)
    p.seti(0, 12)
    p.loop_r(15, 64, lambda: _tick(p, L), one=12)
    P.vs(p, "frac", 10)
    p.iconst(12, buf)
    p.iop(9, 9, "-", 12)
    p.ash(9, 9, -2)                          # (R9 - BUF) / 4
    p.ld(12, C["n"])
    p.iop(9, 12, "+", 9)
    P.v(p, 7, "mode")
    p.iconst(12, 2)
    p.if_(7, "LT", 12, lambda: (p.iconst(12, 5), p.iop(9, 12, "+", 9)), kind="i")
    P.vs(p, "pos", 9)


# the decimator's twelve words at I5 (program._decimate): e1..e4 0..3, h1..h4 4..7, r0..r3 8..11


def prefix(p: Prog, L) -> None:
    """W's and H's first words from the voice's decimator (I5): W[0..8) = e4 r3 e3 r2 e2 r1 e1 r0, H[0..4) = h4 h3
    h2 h1. Clobbers R0..R2, R12, R13, I0, I1, I3."""
    p.iconst(12, L.fast + W_OFF)
    p.seti(0, 12)
    p.iconst(12, L.fast + H_OFF)
    p.seti(1, 12)
    p.geti(12, 5)
    p.iconst(13, 12)
    p.iop(12, 12, "+", 13)
    p.seti(3, 12)                            # I3: e4, then down a word a pass

    def one():
        p.ldi(1, 8, 3)                       # r
        p.ldi(2, 4, 3)                       # h
        p.ldm(0, 3)                          # e
        p.stpost(0, 0)
        p.stpost(0, 1)
        p.stpost(1, 2)
    p.loop_r(13, 4, one, one=12)


def suffix(p: Prog, L) -> None:
    """the decimator's twelve words back (I5) from the block's last: e1..e4 = x31..x28 (W[70], W[68], ..), r0..r3 =
    y31..y28 (W[71], W[69], ..), h1..h4 = H[35..32]. Clobbers R0..R2, R12, R13, I0, I1, I3."""
    p.iconst(12, L.fast + W_OFF + 4 * (W_WORDS - 1))
    p.seti(0, 12)
    p.iconst(12, L.fast + H_OFF + 4 * (H_WORDS - 1))
    p.seti(1, 12)
    p.geti(12, 5)
    p.seti(3, 12)

    def one():
        p.ldm(1, 0)                          # y
        p.ldm(0, 0)                          # x
        p.ldm(2, 1)                          # h
        p.sti(8, 3, 1)
        p.sti(4, 3, 2)
        p.stpost(3, 0)
    p.loop_r(13, 4, one, one=12)


def _output(p: Prog, tail=None) -> None:
    """one output sample (program._decimate, then render's tail: TAIL, if given, the end fade, the fade in and the
    sum, else none of them): W at I0 (W[2n]), H at I1 (H[n]); the decimator's c0..c3 in F4..F7, LEV in F15.
    Clobbers R0..R3, R8, R11..R13 (and TAIL's R9, R10)."""
    p.ldpost(13, 0)                          # e4 (x n-4)
    p.ldpost(11, 0)                          # r3 (y n-4): I0 at W[2n + 2]
    p.ldi(0, 6, 0)                           # xe
    p.ldi(1, 4, 0)                           # e1
    p.par(("*", 8, 0, 7), ("ldk", 2, 2, 0))                      # xe c3 | e2
    p.par(("*", 12, 1, 6), ("ldk", 3, 0, 0))                     # e1 c2 | e3
    p.par(("*", 12, 2, 5), ("+", 8, 8, 12), ("ld", 0, 1))        # e2 c1, + e1 c2 | h4: I1 at H[n + 1]
    p.par(("*", 12, 3, 4), ("+", 8, 8, 12), ("ldk", 1, 2, 1))    # e3 c0, + e2 c1 | h1
    p.par(("op", 8, 8, "+", 12), ("ldk", 2, 1, 1))               # + e3 c0 | h2
    p.par(("*", 12, 1, 4), ("+", 8, 8, 13), ("ldk", 3, 0, 1))    # h1 c0, + e4 | h3
    p.par(("*", 12, 2, 5), ("-", 8, 8, 12))                      # h2 c1, - h1 c0
    p.par(("*", 12, 3, 6), ("-", 8, 8, 12))                      # h3 c2, - h2 c1
    p.par(("*", 12, 0, 7), ("-", 8, 8, 12))                      # h4 c3, - h3 c2
    p.par(("op", 8, 8, "-", 12))                                 # - h4 c3: the all-pass's output
    p.par(("op", 8, 8, "+", 11), ("stk", 3, 1, 8))               # + the odd one | the output to H[n + 4]
    p.fconst(12, 0.5)
    p.fop(8, 8, "*", 12)
    p.fop(8, 8, "*", 15)                     # LEV
    if tail is not None:
        tail()
    p.stpost(4, 8)


def outputs(p: Prog, L) -> None:
    """the block's 32 outputs into the track's buffer (I4). Clobbers R0..R15, I0, I1."""
    C = L.C
    p.iconst(12, L.T["decim"])
    p.seti(1, 12)
    for k in range(4):
        p.ldi(4 + k, k, 1)                   # c0..c3
    p.ld(15, C["tmp"])                       # LEV with its make-up (render)
    p.iconst(12, L.fast + W_OFF)
    p.seti(0, 12)
    p.iconst(12, L.fast + H_OFF)
    p.seti(1, 12)
    from . import program as P
    P.v(p, 9, "fin")
    P.v(p, 10, "fade")
    p.iop(9, 9, "OR", 10)
    p.ld(10, C["add"])
    p.iop(9, 9, "OR", 10)
    # 2026-12-14 (opt16-smp, stage 2): a note's first block (its fade in), its end fade and a retrigger's two passes
    # (the old note's fade, the new one's sum) take this loop: program.per_sample's tail, in its order
    p.ifz(9, "EQ", lambda: p.loop_r(14, 32, lambda: _output(p), one=12),
          lambda: p.loop_r(14, 32, lambda: _output(p, lambda: _tail(p, L)), one=12))


def _tail(p: Prog, L) -> None:
    """F8 (LEV applied) through program.per_sample's tail: x fg stepping 1 -> 0 (the end fade, program.faded),
    x fig stepping 0 -> 1 (the fade in), + the buffer's sample (a retrigger's second pass, program.out). Clobbers
    R9, R10, R12."""
    from . import program as P
    C = L.C
    P.v(p, 9, "fade")

    def fade():
        P.v(p, 10, "fg")
        p.fop(8, 8, "*", 10)
        p.fconst(12, 1.0 / 31.0)
        p.fop(10, 10, "-", 12)
        p.fconst(12, 0.0)
        p.fop(10, 10, "MAX", 12)
        P.vs(p, "fg", 10)
    p.ifz(9, "NE", fade)
    P.v(p, 9, "fin")

    def fade_in():
        P.v(p, 10, "fig")
        p.fop(8, 8, "*", 10)
        p.fconst(12, 1.0 / 31.0)
        p.fop(10, 10, "+", 12)
        p.fconst(12, 1.0)
        p.fop(10, 10, "MIN", 12)
        P.vs(p, "fig", 10)
    p.ifz(9, "NE", fade_in)
    p.ld(9, C["add"])
    p.ifz(9, "NE", lambda: (p.ldi(10, 0, 4), p.fop(8, 8, "+", 10)))


def per_sample_ticks(p: Prog, L) -> None:
    """2026-12-14 (opt16-smp, stage 2): the per-sample path's 64 ticks (program.tick and program.advance: the
    window's wrap, the region's end and loop, the line) into W[8..72), a silent voice's as 0.0; the outputs then
    as the block path's. Clobbers R0..R15, I0, I1, I3, I12."""
    from . import program as P
    C = L.C
    p.iconst(12, L.fast + W_OFF + 4 * 8)
    p.seti(0, 12)

    def one():
        P.v(p, 0, "on")

        def play():
            p.call("tick", lambda: P._tick(p, L))
            p.stpost(0, 7)
            P.advance(p, L)
        p.ifz(0, "NE", play, lambda: (p.fconst(0, 0.0), p.stpost(0, 0)))
    p.loop(C["count"], 64, one)


def block(p: Prog, L) -> None:
    """the reader's block (I5 the voice's decimator, I4 its buffer): W's and H's first words, then the 64 ticks
    a block at a time (decide: nothing reaches the window's edge) or sample by sample, the 32 outputs, the
    decimator's words back"""
    prefix(p, L)
    # upstream's reader (kittito's fork, v1.08) at steps 1/2, 1/4 and 1/8: its 64 ticks straight into W[8..72)
    from . import program as P
    P._batch_i16(p, L, L.fast + W_OFF + 4 * 8)

    def ours():
        decide(p, L)
        p.ifz(13, "EQ", lambda: (copy(p, L), ticks(p, L)), lambda: per_sample_ticks(p, L))
    p.ifz(8, "EQ", ours)
    outputs(p, L)
    suffix(p, L)
