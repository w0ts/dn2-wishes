"""2026-12-14 (opt16-smp): the DT2 reader's block, a block at a time (docs/design/dsp-load/dsp-cost.md).

The reader (ONESHOT, REPITCH, GRID, SLICE, WERP: `program.render`) ran sample by sample: for each output sample
two 96 kHz ticks (a subroutine each, every voice word loaded and stored again, the taps' window tested tap by
tap), then the 2:1 decimator (a subroutine shifting its twelve words through memory). About 11,500 instructions
a voice a block in the SHARC runner, 14,000 on its memory clock: 16 voices did not fit the frame (the User's DN2,
2026-12-14: 14 at most). The Digitakt II's own reader (its section 7, 0x1c4f81 and the decimator at 0xb80000)
runs its 64 ticks in one loop into a work buffer, then the decimator once over the block: this is that shape.

Who makes a block's 64 ticks (`block`):
- this module's block path, when nothing in the block can reach the window's edge (`decide`): the voice sounds, its
  fraction is in [0, 1), its rate (frames a 96 kHz tick) is under RATE_MAX, and every tap of the 64 ticks, and the position
  after the last, stays inside the window without wrapping, inside the region (no end, no loop point);
- it too when the block's one trouble is a forward loop of 16 frames or more (pair.rounds; 2026-12-24): `copy` lays the frames in a
  row round the loop, from before its start as well;
- else the ticks one by one (`per_sample_ticks`: a backward or a very short loop's edge, a sample's end).
Both leave them in W, and one output loop follows. (Upstream's fast PCM reader, v1.08, made the ticks at steps 1/2, 1/4 and 1/8 until
2026-12-24: the packed ticks take 2,479..2,527 instructions a block there, it 3,247..3,763.) The block path:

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
from . import packed as PK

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


def decide(p: Prog, L, rate_max: float | None = None) -> None:
    """R13 = 0 when this block can take the block path (see the module), at a rate under rate_max (default RATE_MAX); R1 = K, R2 = the first frame the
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
    p.iconst(12, _bits(RATE_MAX if rate_max is None else rate_max))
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
    """BUF = the K + 6 frames from R2 on as floats (R1 = K), from the window's start again after its end; C['n'] = R2.
    Clobbers R0, R2..R15, I0, I1"""
    from . import pair
    from . import program as P
    p.st(L.C["n"], 2)
    P.v(p, 10, "base")
    p.ld(14, L.C["b"])
    p.ld(15, L.C["c"])
    p.iconst(12, L.fast + BUF_OFF)
    p.seti(0, 12)
    p.iconst(12, 6)
    p.iop(3, 12, "+", 1)
    p.iconst(5, 0x10000)
    p.iconst(6, 0xFFFF0000 - (1 << 32))
    p.iconst(7, -31)

    def i16():                               # whole words: a frame before the first one too when that is a word's upper half
        p.lsh(12, 2, 1)
        p.iop(12, 10, "+", 12)               # the first frame's byte address
        p.iconst(8, 2)
        p.iop(9, 12, "AND", 8)
        p.iconst(8, -4)
        p.iop(12, 12, "AND", 8)
        p.seti(1, 12)
        p.geti(13, 0)
        p.st(L.C["y"], 13)
        p.lsh(8, 11, 2)
        p.iop(8, 13, "+", 8)                 # where the next piece goes
        p.st(L.C["x"], 8)
        p.lsh(8, 9, 1)
        p.iop(13, 13, "-", 8)
        p.iconst(8, 4)
        p.iop(4, 13, "-", 8)
        p.lsh(9, 9, -1)
        p.iop(9, 9, "+", 11)
        p.inc(9)
        p.lsh(12, 9, -1)                     # words
        p.ldi(13, -1, 0)                     # the frame before this piece: back after it
        p.seti(0, 4)
        PK.frames(p, REGS, cnt=12)
        p.ld(9, L.C["y"])
        p.seti(0, 9)
        p.sti(-1, 0, 13)
        p.ld(8, L.C["x"])
        p.seti(0, 8)

    def f32():
        p.lsh(12, 2, 2)
        p.iop(12, 10, "+", 12)
        p.seti(1, 12)
        p.loop_r(11, None, lambda: (p.ldpost(0, 1), p.stpost(0, 0)), one=8)

    def piece():                             # to the window's end, or all that is left
        p.iop(11, 15, "-", 2)
        p.iop(11, 11, "MIN", 3)
        p.iop(3, 3, "-", 11)
        P.v(p, 8, "fmt")
        p.ifz(8, "NE", i16, f32)
        p.ipass(2, 14)
    pair._until_none(p, piece, 3)


def past_end(p: Prog) -> None:
    """R9, the position after a block's ticks: past a forward loop's end from its start again, once a round (program.advance's).
    Clobbers R7, R12, R14, R15"""
    from . import pair
    from . import program as P
    P.v(p, 7, "mode")
    p.iconst(12, 2)

    def on():
        P.v(p, 15, "hi")
        P.v(p, 14, "loop")
        p.iop(14, 15, "-", 14)

        def past():
            p.iop(9, 9, "-", 14)
            p.iconst(12, 0)
            p.if_(9, "GE", 15, lambda: p.iconst(12, 1), kind="i")
        p.if_(9, "GE", 15, lambda: pair._until_none(p, past, 12), kind="i")
    p.if_(7, "GE", 12, on, kind="i")


# the packed loops' index registers (dnfw.sampler.packed)
REGS = PK.Regs({"TAP": ("I0", "M4", 1), "ROW": ("I1", "M6", 1), "OUT": ("I3", "M6", 1), "W": ("I0", "M4", 1), "H": ("I1", "M6", 1),
                "SRC": ("I1", "M6", 1), "DST": ("I0", "M6", 1)})


def tick_consts(p: Prog, L) -> None:
    """packed.TICK's constants: F9 256.0, R5 a row's bytes, R13 the table, F4 32768.0, R15 -15, F0 2^-15"""
    p.iconst(9, _bits(256.0))
    p.iconst(5, POLY_ROW_BYTES)
    p.iconst(13, L.T["poly"])
    p.iconst(4, _bits(32768.0))
    p.iconst(15, -15)
    p.iconst(0, _bits(2.0 ** -15))


def taps_in(p: Prog, L, buf: int, words: int) -> None:
    """packed.TICK's own registers from the voice, the frames (WORDS words each) at BUF from f0 (C['n']) on: I0 the first tick's
    last tap (forward five frames after the position, backward the position itself), F10, F14, R8. C['n'] = the position a last tap
    at BUF stands for (taps_out's). Clobbers R7, R9, R12"""
    from . import program as P
    P.v(p, 9, "pos")
    p.ld(10, L.C["n"])
    P.v(p, 7, "mode")
    p.iconst(8, -words)
    p.iconst(12, 2)

    def fwd():
        p.iconst(12, 5)
        p.iop(10, 10, "-", 12)
        p.iconst(8, words)
    p.if_(7, "GE", 12, fwd, kind="i")
    p.st(L.C["n"], 10)
    p.iop(9, 9, "-", 10)
    p.lsh(9, 9, 1 + words)
    p.iconst(10, buf)
    p.iop(9, 9, "+", 10)
    p.seti(0, 9)
    P.v(p, 10, "frac")
    p.ld(14, L.C["rate"])


def taps_out(p: Prog, L, buf: int, words: int) -> None:
    """the fraction back into the voice; R9 = the position after the ticks (taps_in's I0 back). Clobbers R10"""
    from . import program as P
    P.vs(p, "frac", 10)
    p.geti(9, 0)
    p.iconst(10, buf)
    p.iop(9, 9, "-", 10)
    p.ash(9, 9, -1 - words)
    p.ld(10, L.C["n"])
    p.iop(9, 9, "+", 10)


def ticks(p: Prog, L) -> None:
    """the block's 64 ticks into W[8..72) (and rubbish into W[7], which `prefix` writes after); the position and the fraction back
    into the voice. f0 is in C['n']. Clobbers R0..R15, I0, I1, I3, M4."""
    from . import program as P
    taps_in(p, L, L.fast + BUF_OFF, 1)
    p.iconst(12, L.fast + W_OFF + 4 * 7)
    p.seti(3, 12)
    tick_consts(p, L)
    p.iconst(2, 64)
    PK.ticks(p, REGS)
    taps_out(p, L, L.fast + BUF_OFF, 1)
    past_end(p)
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


def outputs(p: Prog, L) -> None:
    """the block's 32 outputs into the track's buffer (I4), packed.DECIM_MONO's (program._decimate, then 0.5 and LEV), through the
    fades; a retrigger's second pass on top of what the old note left there. Clobbers R0..R15, I0, I1, I3, M4."""
    C = L.C
    p.geti(10, 4)
    # a second pass's go to W's start first: W[n] is read before sample n is written
    p.ld(9, C["add"])
    p.ifz(9, "NE", lambda: p.iconst(10, L.fast + W_OFF))
    p.st(C["n"], 10)
    p.seti(3, 10)
    p.iconst(12, L.T["decim"])
    p.seti(1, 12)
    for k, d in enumerate((1, 5, 0, 3)):
        p.ldi(d, k, 1)                       # c0..c3
    p.ld(8, C["tmp"])                        # LEV with its make-up (render)
    p.fconst(4, 0.5)
    p.iconst(12, L.fast + W_OFF)
    p.seti(0, 12)
    p.iconst(12, L.fast + H_OFF)
    p.seti(1, 12)
    PK.step(p, 4, 2)
    PK.samples(p, PK.DECIM_MONO, PK.MONO_H1, REGS, cnt=2, n=32)
    PK.step(p, 4, 1)
    shared(p, L, "tail", lambda: tail(p, L), here=True)


def shared(p: Prog, L, name: str, body, here: bool = False) -> None:
    """2026-12-25: BODY, which may call, in one copy (HERE: this is it) for the readers and STRETCH: its return address is in a word"""
    if p.run:
        body()
        return
    one, back = f"wr_{p.prefix}_{name}", p.label(f"{name}_back")
    p.ret_addr(12, back)
    p.st(L.C["tr0"], 12)
    if here:
        p.place(one)
        body()
        p.ld(12, L.C["tr0"])
        p.seti(12, 12)
        p.e("JUMP (M14, I12);")
        p.e("NOP;")                              # (what follows at BACK may be a branch: two need 3 short words, PRM 4-14)
    else:
        p.jump("", one)
    p.place(back)


def tail(p: Prog, L) -> None:
    """a mono block's end: its 32 samples at C['n'] (the track's buffer; a retrigger's second pass's at W) through the fades, the latter
    added to the buffer (I4). M4 is 1. Clobbers R0..R2, R4, R9, R10, R12, R13, I0, I3"""
    C = L.C

    def seat():
        p.ld(12, C["n"])
        p.seti(0, 12)
        p.seti(3, 12)
    fades(p, seat, lambda: p.call("ramp", lambda: PK.ramp(p, REGS, cnt=2)))
    p.ld(9, C["add"])

    def summed():
        p.iconst(12, L.fast + W_OFF)
        p.seti(0, 12)
        p.geti(12, 4)
        p.seti(3, 12)
        p.iconst(2, 16)
        PK.add(p, REGS, cnt=2)
    p.ifz(9, "NE", summed)


RAMPS = (("fade", "fg", -1.0 / 31.0, "MAX", 0.0),      # an end, or a retrigger's old note: 1 -> 0 over the block (program.faded)
         ("fin", "fig", 1.0 / 31.0, "MIN", 1.0))       # a note's first block: 0 -> 1


def fades(p: Prog, seat, loop) -> None:
    """program.per_sample's two fades on the block's samples, in its order: SEAT puts the loop's pointers at them, LOOP is packed.ramp
    over 32. Its gain steps without the clamp each sample has there: that acts only after the 32nd (test_sampler_packed).
    Clobbers R0..R2, R4, R9, R10, R12, R13 and what SEAT does"""
    from . import program as P
    for flag, word, step, clamp, end in RAMPS:
        def one(word=word, step=step, clamp=clamp, end=end):
            seat()
            P.v(p, 10, word)
            p.ipass(4, 10)
            p.fconst(13, step)
            p.iconst(2, 16)
            loop()
            p.fconst(12, end)
            p.fop(10, 10, clamp, 12)
            P.vs(p, word, 10)
        P.v(p, 9, flag)
        p.ifz(9, "NE", one)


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
    from . import pair
    decide(p, L)
    p.ifz(13, "NE", lambda: pair.rounds(p, L, RATE_MAX))         # a forward loop's end, or a start before its loop: no edge
    p.ifz(13, "EQ", lambda: (copy(p, L), ticks(p, L)), lambda: per_sample_ticks(p, L))
    prefix(p, L)
    outputs(p, L)
    suffix(p, L)
