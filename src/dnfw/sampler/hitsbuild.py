# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' table of a sample built on the DSP (docs/design/sampling/stretch-capicola.md section 15), the DSL's way.

dnfw.sampler.hitstab is what it builds, in numpy. One job at a time for all voices (`block`, run in a STRETCH voice's block after its
output, so the voice's L1 scratch is free): each block does one fixed step of it.

1. FILTER (state F_FILTER): CHUNK frames a block, their sides' mean M; the order-4 low-pass at 2,500 Hz (LP) and high-pass at 5,000 (H5)
   at the full rate; every DOWN-th frame of LP (Q) through the order-4 low- and high-pass at 150 Hz and the order-2 low-pass at 200 (at
   12 kHz). Each millisecond: the seven bands' powers into the rings, then the expander's three 20 ms levels (a word: the table's level
   word) and the finder's four 5 ms ones (a word of bytes: the finder's scratch), the finder bands' loudest, and the peak rule's test.
2. FIND and 3. HITS: dnfw.sampler.hitsfind.

A table (TABLE words from its address, in DDR): FRAMES, HITS, MS, HITS_AT, KEYS_AT, PEAKS (the peak rule's hits), two zeros; the level
words (MS of them) from word HEADER; the finder words (MS) after them; the peak rule's candidates (CANDS_MAX), the hits (HIT_WORDS each),
then ONSET's keyframe counts (dnfw.sampler.hitskeys: frames // 64 + 2), at KEYS_AT, counted with the filter.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from ..perc.dsl import Prog
from . import hitskeys as HK
from . import hitstab as HT
from . import machines as SM

CHUNK = 96                                      # frames a block (2 ms)
Q_CHUNK = CHUNK // HT.DOWN
MS_CHUNK = CHUNK // HT.MS
F_IDLE, F_FILTER, F_FIND, F_HITS, F_READY = 0, 1, 2, 3, 4

# the L1 scratch (words from L.fast): the chunk's buffers
M_AT, LP_AT, H5_AT = 0, CHUNK, 2 * CHUNK
Q_AT, FL_AT, FM_AT, EL_AT = 3 * CHUNK, 3 * CHUNK + Q_CHUNK, 3 * CHUNK + 2 * Q_CHUNK, 3 * CHUNK + 3 * Q_CHUNK
KEEP_AT = 3 * CHUNK + 4 * Q_CHUNK               # (two words: hitskeys' frame and slope)
L1_WORDS = KEEP_AT + 2

# the job's words (L2), in order
BIQUADS = ("lp_a", "lp_b", "h5_a", "h5_b", "fl_a", "fl_b", "fm_a", "fm_b", "el")
FULL = ("m", "h5", "x")                         # the full rate's bands: M, over 5,000 Hz, M - LP (the expander's high band)
QUART = ("fl", "fm", "el", "ed")                # the quarter rate's: under 150, 150-2,500, under 200, Q - under 200
KEPT = ("state", "base", "frames", "fmt", "table")    # the words a new job keeps (its caller wrote them)
JOB_WORDS = (*KEPT, "pos", "ms", "nms", "ncand", "r5", "r20", "r21", "lastcand", "jloop", "jms",
             *(f"{b}_{s}" for b in BIQUADS for s in ("s1", "s2")),
             *(f"e_{b}" for b in FULL + QUART), "top0", "top1", "top2",
             # the finder (F_FIND): the next candidate, the hits so far, the last kept, each band's last and its 30 ms before
             "pc", "nh", "lasthit", "last0", "last1", "last2", "sum0", "sum1", "sum2", "hits_at", "dk",
             # the hits (F_HITS): the hit, its stage, its frames, the tonal test's means, lags and best
             "seg", "stage", "hstart", "hend", "ha", "hatt", "tend", "nv", "top", "lag", "aa", "bb", "best", "blag", "baa", "bbb",
             *HK.WORDS)
FIND_RING = HT.FIND_MS                          # a millisecond's powers, the finder's four bands (fl, fm, h5, m), the last 5
EXP_RING = HT.EXP_MS                            # and the expander's three (el, ed, x), the last 20
PEAK_RING = HT.PEAK_PAST
JOB_RING_AT = len(JOB_WORDS)                    # the rings, after the words: finder [5][4], expander [20][3], peaks [21]
V_AT = JOB_RING_AT + 4 * FIND_RING + 3 * EXP_RING + PEAK_RING   # the tonal test's means (words from the job), and zeros after them
V_WORDS = HT.TONAL_FRAMES // HT.TONAL_MEAN + 8      # (copied whole into the L1 scratch for the lags: hitsseg._to_l1)
assert V_WORDS % 4 == 0 and 4 * V_WORDS <= 0xCC0
JOB_BYTES = 4 * (V_AT + V_WORDS)
HEADER = 8
H_FRAMES, H_HITS, H_MS, H_HITS_AT, H_KEYS_AT, H_PEAKS = range(6)
TINY = 1e-12


class Where(NamedTuple):
    job: int                                    # the job's words (L2), JOB_BYTES
    fast: int                                   # the L1 scratch (the voice's, L.fast)

    def j(self, w: str) -> int:
        return self.job + 4 * JOB_WORDS.index(w)

    def ring(self, which: str, k: int) -> int:
        at = {"find": 0, "exp": 4 * FIND_RING, "peak": 4 * FIND_RING + 3 * EXP_RING}[which]
        return self.job + 4 * (JOB_RING_AT + at + k)

    def l1(self, k: int) -> int:
        return self.fast + 4 * k


def cands_max(frames: int) -> int:
    """the peak rule's candidates a table has room for: one a MIN_GAP, and one"""
    return frames // HT.MIN_GAP + 2


def table_words(frames: int) -> int:
    """a table's words, at most: the header, two words a millisecond, the candidates, the hits, the keyframe counts"""
    return keys_word(frames) + HK.count_words(frames)


def keys_word(frames: int) -> int:
    """the word the keyframe counts begin at"""
    return HEADER + 2 * (frames // HT.MS) + (1 + HT.HIT_WORDS) * cands_max(frames)


def coefs(hz: float, q: float, high: bool, fs: float) -> tuple[float, float, float, float, float]:
    """(b0, b1, b2, -a1, -a2): hitstab.biquad's"""
    w = 2.0 * math.pi * hz / fs
    c, a = math.cos(w), math.sin(w) / (2.0 * q)
    b = ((1 + c) / 2, -(1 + c), (1 + c) / 2) if high else ((1 - c) / 2, 1 - c, (1 - c) / 2)
    return (b[0] / (1 + a), b[1] / (1 + a), b[2] / (1 + a), 2 * c / (1 + a), -(1 - a) / (1 + a))


QFS = HT.FS / HT.DOWN
COEFS = {"lp_a": coefs(HT.FIND_HZ[1], HT.BUTTER4[0], False, HT.FS), "lp_b": coefs(HT.FIND_HZ[1], HT.BUTTER4[1], False, HT.FS),
         "h5_a": coefs(HT.FIND_HZ[2], HT.BUTTER4[0], True, HT.FS), "h5_b": coefs(HT.FIND_HZ[2], HT.BUTTER4[1], True, HT.FS),
         "fl_a": coefs(HT.FIND_HZ[0], HT.BUTTER4[0], False, QFS), "fl_b": coefs(HT.FIND_HZ[0], HT.BUTTER4[1], False, QFS),
         "fm_a": coefs(HT.FIND_HZ[0], HT.BUTTER4[0], True, QFS), "fm_b": coefs(HT.FIND_HZ[0], HT.BUTTER4[1], True, QFS),
         "el": coefs(HT.EXP_HZ[0], HT.BUTTER2[0], False, QFS)}


# -- the frames ----------------------------------------------------------------------------------------------------------------
def frames_in(p: Prog, w: Where) -> None:
    """M (CHUNK words at M_AT) = the sides' mean of the frames from the job's POS, R15 of them (1..CHUNK), zeros after. Clobbers R0..R14,
    I0, I3"""
    p.iconst(12, w.l1(M_AT))
    p.seti(3, 12)
    p.fconst(0, 0.0)
    p.loop_r(13, CHUNK, lambda: p.stpost(3, 0), one=13)
    p.iconst(12, w.l1(M_AT))
    p.seti(3, 12)
    p.ld(8, w.j("base"))
    p.ld(9, w.j("pos"))
    p.ld(1, w.j("fmt"))

    # an int16 half as the top of a signed word (the low one shifted up, the high one masked) times 2^R14: exact, no shift of the sign
    p.iconst(11, -0x10000)

    def halves():
        p.ldpost(0, 0)
        p.lsh(2, 0, 16)
        p.iop(3, 0, "AND", 11)
        p.float_(2, 2, 14)
        p.float_(3, 3, 14)

    def stereo():                                # a word a frame: (L + R) / 65536
        p.lsh(9, 9, 2)
        p.iop(8, 8, "+", 9)
        p.seti(0, 8)
        p.iconst(14, -32)
        p.ipass(12, 15)
        p.loop_r(12, None, lambda: (halves(), p.fop(2, 2, "+", 3), p.stpost(3, 2)))

    def mono16():                                # two frames a word (POS and CHUNK are even): low half first, / 32768
        p.lsh(9, 9, 1)
        p.iop(8, 8, "+", 9)
        p.seti(0, 8)
        p.iconst(14, -31)
        p.iconst(12, 1)
        p.ipass(13, 15)
        p.iop(13, 13, "+", 12)
        p.lsh(12, 13, -1)
        p.loop_r(12, None, lambda: (halves(), p.stpost(3, 2), p.stpost(3, 3)))

    def flt():
        p.lsh(9, 9, 2)
        p.iop(8, 8, "+", 9)
        p.seti(0, 8)
        p.ipass(12, 15)
        p.loop_r(12, None, lambda: (p.ldpost(2, 0), p.stpost(3, 2)))

    def other():
        p.iconst(12, SM.FMT_I16)
        p.if_(1, "EQ", 12, mono16, flt, kind="i")
    p.iconst(12, SM.FMT_I16S)
    p.if_(1, "EQ", 12, stereo, other, kind="i")
    # (mono16 wrote one frame past an odd count: the zeros after it are put back)
    p.iconst(12, CHUNK)
    p.iop(13, 12, "-", 15)

    def tail():
        p.iconst(12, w.l1(M_AT))
        p.lsh(14, 15, 2)
        p.iop(12, 12, "+", 14)
        p.seti(3, 12)
        p.fconst(0, 0.0)
        p.ipass(12, 13)
        p.loop_r(12, None, lambda: p.stpost(3, 0))
    p.ifz(13, "GT", tail)


# -- the filters ---------------------------------------------------------------------------------------------------------------
def _biquad(p: Prog, w: Where, name: str, src: int, dst: int, n: int, step: int = 1) -> None:
    """the job's biquad NAME over N words at L1 SRC (every STEP-th) into DST (one after another), its two states from and back to its
    job words. Clobbers R0..R10, R12, I0, I3"""
    b0, b1, b2, na1, na2 = COEFS[name]
    for d, v in ((4, b0), (5, b1), (6, b2), (7, na1), (8, na2)):
        p.fconst(d, v)
    p.ld(2, w.j(f"{name}_s1"))
    p.ld(3, w.j(f"{name}_s2"))
    p.iconst(12, w.l1(src))
    p.seti(0, 12)
    p.iconst(12, w.l1(dst))
    p.seti(3, 12)

    def one():
        p.ldpost(0, 0, step=step)
        p.fop(1, 4, "*", 0)
        p.fop(1, 1, "+", 2)
        p.fop(9, 5, "*", 0)
        p.fop(10, 7, "*", 1)
        p.fop(2, 9, "+", 10)
        p.fop(2, 2, "+", 3)
        p.fop(9, 6, "*", 0)
        p.fop(10, 8, "*", 1)
        p.fop(3, 9, "+", 10)
        p.stpost(3, 1)
    p.loop_r(12, n, one)
    p.st(w.j(f"{name}_s1"), 2)
    p.st(w.j(f"{name}_s2"), 3)


def _filters(p: Prog, w: Where) -> None:
    for name, src, dst in (("lp_a", M_AT, LP_AT), ("lp_b", LP_AT, LP_AT), ("h5_a", M_AT, H5_AT), ("h5_b", H5_AT, H5_AT)):
        _biquad(p, w, name, src, dst, CHUNK)
    p.iconst(12, w.l1(LP_AT))                    # Q: every DOWN-th of LP
    p.seti(0, 12)
    p.iconst(12, w.l1(Q_AT))
    p.seti(3, 12)
    p.loop_r(12, Q_CHUNK, lambda: (p.ldpost(0, 0, step=HT.DOWN), p.stpost(3, 0)))
    for name, src, dst in (("fl_a", Q_AT, FL_AT), ("fl_b", FL_AT, FL_AT), ("fm_a", Q_AT, FM_AT), ("fm_b", FM_AT, FM_AT), ("el", Q_AT, EL_AT)):
        _biquad(p, w, name, src, dst, Q_CHUNK)


# -- a millisecond -------------------------------------------------------------------------------------------------------------
def _level(p: Prog) -> None:
    """R0 = the level of the power F0 (hitstab.level: 1/8 dB from -128 dB, 0..1023). Clobbers R0..R3, R12, R14"""
    p.fconst(12, TINY)
    p.fop(0, 0, "MAX", 12)
    p.lsh(1, 0, -23)
    p.iconst(12, 0x7FFFFF)
    p.iop(2, 0, "AND", 12)
    p.iconst(14, -23)
    p.float_(2, 2, 14)
    p.fconst(12, 0.3466)
    p.fop(3, 2, "*", 12)
    p.fconst(12, 1.3466)
    p.fop(3, 12, "-", 3)
    p.fop(3, 3, "*", 2)
    p.iconst(12, 127)
    p.iop(1, 1, "-", 12)
    p.float0(1, 1)
    p.fop(1, 1, "+", 3)
    p.fconst(12, HT.LOG2_FLOOR)
    p.fop(1, 1, "+", 12)
    p.fconst(12, HT.LEVEL_SCALE)
    p.fop(1, 1, "*", 12)
    p.trunc(0, 1)
    p.iconst(12, 0)
    p.iop(0, 0, "MAX", 12)
    p.iconst(12, (1 << HT.LEVEL_BITS) - 1)
    p.iop(0, 0, "MIN", 12)


def _energies(p: Prog, w: Where) -> None:
    """the job's e_* = the seven bands' powers summed over millisecond JMS of the chunk (the quarter rate's times DOWN), and R11 the
    millisecond's peak |M| (as a float). Clobbers R0..R15, I0..I3"""
    p.ld(8, w.j("jms"))
    p.iconst(12, 4 * HT.MS)
    p.mul_ssi(9, 8, 12)
    for i, at in ((0, M_AT), (1, LP_AT), (3, H5_AT)):
        p.iconst(12, w.l1(at))
        p.iop(12, 12, "+", 9)
        p.seti(i, 12)
    for d in (8, 9, 10, 11):
        p.fconst(d, 0.0)

    def full():
        p.ldpost(0, 0)
        p.ldpost(1, 1)
        p.ldpost(2, 3)
        p.fop(3, 0, "*", 0)
        p.fop(8, 8, "+", 3)
        p.fop(3, 2, "*", 2)
        p.fop(9, 9, "+", 3)
        p.fop(3, 0, "-", 1)
        p.fop(3, 3, "*", 3)
        p.fop(10, 10, "+", 3)
        p.fabs_(3, 0)
        p.fop(11, 11, "MAX", 3)
    p.loop_r(12, HT.MS, full)
    for name, d in (("m", 8), ("h5", 9), ("x", 10)):
        p.st(w.j(f"e_{name}"), d)
    p.ld(8, w.j("jms"))
    p.iconst(12, 4 * (HT.MS // HT.DOWN))
    p.mul_ssi(10, 8, 12)
    for i, at in ((0, FL_AT), (1, FM_AT), (2, EL_AT), (3, Q_AT)):
        p.iconst(12, w.l1(at))
        p.iop(12, 12, "+", 10)
        p.seti(i, 12)
    for d in (5, 6, 7, 9):
        p.fconst(d, 0.0)

    def quart():
        p.ldpost(0, 0)
        p.ldpost(1, 1)
        p.ldpost(2, 2)
        p.ldpost(3, 3)
        p.fop(4, 0, "*", 0)
        p.fop(5, 5, "+", 4)
        p.fop(4, 1, "*", 1)
        p.fop(6, 6, "+", 4)
        p.fop(4, 2, "*", 2)
        p.fop(7, 7, "+", 4)
        p.fop(4, 3, "-", 2)
        p.fop(4, 4, "*", 4)
        p.fop(9, 9, "+", 4)
    p.loop_r(12, HT.MS // HT.DOWN, quart)
    p.fconst(12, float(HT.DOWN))
    for name, d in (("fl", 5), ("fm", 6), ("el", 7), ("ed", 9)):
        p.fop(d, d, "*", 12)
        p.st(w.j(f"e_{name}"), d)


def _ring_sum(p: Prog, w: Where, which: str, width: int, slots: int, c: int) -> None:
    """F0 = band C's powers summed over the ring's SLOTS, each WIDTH words; divided by their frames. Clobbers R0, R1, R12, I0"""
    p.iconst(12, w.ring(which, c))
    p.seti(0, 12)
    p.fconst(0, 0.0)
    p.loop_r(12, slots, lambda: (p.ldpost(1, 0, step=width), p.fop(0, 0, "+", 1)))
    p.fconst(12, 1.0 / (slots * HT.MS))
    p.fop(0, 0, "*", 12)


def _put_ring(p: Prog, w: Where, which: str, width: int, slots: int, index: str, names: tuple[str, ...]) -> None:
    """the job's e_NAMES into the ring's slot INDEX (its job word), then INDEX one on, modulo SLOTS. Clobbers R0, R1, R8, R9, R12, I0"""
    p.ld(8, w.j(index))
    p.iconst(12, 4 * width)
    p.mul_ssi(9, 8, 12)
    p.iconst(12, w.ring(which, 0))
    p.iop(12, 12, "+", 9)
    p.seti(0, 12)
    for k, name in enumerate(names):
        p.ld(0, w.j(f"e_{name}"))
        p.sti(k, 0, 0)
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.iconst(12, slots)
    p.comp_iop_if(8, 12, "GE", 8, 8, "-", 12)
    p.st(w.j(index), 8)


def _peak(p: Prog, w: Where) -> None:
    """the peak rule on the millisecond's peak F11: a candidate (its millisecond) when it is PEAK_RISE x the mean of the PEAK_PAST before
    it plus PEAK_ADD, and the last one more than MIN_GAP frames before; then it goes into the ring. Clobbers R0..R2, R8..R14, I0"""
    p.iconst(12, w.ring("peak", 0))
    p.seti(0, 12)
    p.fconst(0, 0.0)
    p.loop_r(12, PEAK_RING, lambda: (p.ldpost(1, 0), p.fop(0, 0, "+", 1)))
    p.fconst(12, HT.PEAK_RISE / PEAK_RING)
    p.fop(0, 0, "*", 12)
    p.fconst(12, HT.PEAK_ADD)
    p.fop(0, 0, "+", 12)

    def rose():
        p.ld(8, w.j("ms"))
        p.ld(9, w.j("lastcand"))
        p.iop(9, 8, "-", 9)
        p.iconst(12, HT.MIN_GAP // HT.MS)
        p.ld(10, w.j("ncand"))

        def take():
            p.st(w.j("lastcand"), 8)
            p.ld(13, w.j("table"))
            p.ld(14, w.j("nms"))
            p.lsh(14, 14, 3)                     # (two words a millisecond)
            p.iop(13, 13, "+", 14)
            p.lsh(14, 10, 2)
            p.iop(13, 13, "+", 14)
            p.seti(0, 13)
            p.sti(HEADER, 0, 8)
            p.iconst(12, 1)
            p.iop(10, 10, "+", 12)
            p.st(w.j("ncand"), 10)
        p.ifz(10, "EQ", take, lambda: p.if_(9, "GT", 12, take, kind="i"))
    p.if_(11, "GT", 0, rose)
    # the ring: this millisecond's peak in the oldest one's slot
    p.ld(8, w.j("r21"))
    p.lsh(9, 8, 2)
    p.iconst(12, w.ring("peak", 0))
    p.iop(12, 12, "+", 9)
    p.seti(0, 12)
    p.sti(0, 0, 11)
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.iconst(12, PEAK_RING)
    p.comp_iop_if(8, 12, "GE", 8, 8, "-", 12)
    p.st(w.j("r21"), 8)


def _millisecond(p: Prog, w: Where) -> None:
    """millisecond JMS of the chunk, when it lies inside the sample: its powers, the rings, its two words, the finder's loudest, the
    peak rule; MS one on. Clobbers every register, I0..I3"""
    _energies(p, w)
    _peak(p, w)
    _put_ring(p, w, "find", 4, FIND_RING, "r5", ("fl", "fm", "h5", "m"))
    _put_ring(p, w, "exp", 3, EXP_RING, "r20", ("el", "ed", "x"))
    # the level word: the expander's three 20 ms levels
    p.iconst(15, 0)
    for c in range(3):
        _ring_sum(p, w, "exp", 3, EXP_RING, c)
        p.call("hb_level", lambda: _level(p))
        p.lsh(0, 0, HT.LEVEL_BITS * c)
        p.iop(15, 15, "OR", 0)
    p.ld(8, w.j("table"))
    p.ld(9, w.j("ms"))
    p.lsh(9, 9, 2)
    p.iop(8, 8, "+", 9)
    p.seti(3, 8)
    p.sti(HEADER, 3, 15)
    # the finder word: the four 5 ms levels, a byte each (0.5 dB); the three bands' loudest
    p.iconst(15, 0)
    for c in range(4):
        _ring_sum(p, w, "find", 4, FIND_RING, c)
        p.call("hb_level", lambda: _level(p))
        p.lsh(0, 0, -HT.FIND_SHIFT)
        if c < 3:
            p.ld(1, w.j(f"top{c}"))
            p.iop(1, 1, "MAX", 0)
            p.st(w.j(f"top{c}"), 1)
        p.lsh(0, 0, 8 * c)
        p.iop(15, 15, "OR", 0)
    p.ld(8, w.j("nms"))
    p.lsh(8, 8, 2)
    p.geti(9, 3)
    p.iop(8, 8, "+", 9)
    p.seti(3, 8)
    p.sti(HEADER, 3, 15)
    p.ld(8, w.j("ms"))
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.st(w.j("ms"), 8)


def filter_step(p: Prog, w: Where) -> None:
    """state F_FILTER: the next CHUNK frames (fewer at the end), their milliseconds; past the last frame, F_FIND"""
    p.ld(8, w.j("frames"))
    p.ld(9, w.j("pos"))
    p.iop(15, 8, "-", 9)
    p.iconst(12, CHUNK)
    p.iop(15, 15, "MIN", 12)

    def chunk():
        frames_in(p, w)
        HK.chunk(p, w, M_AT, KEEP_AT)
        _filters(p, w)
        p.iconst(0, 0)
        p.st(w.j("jms"), 0)

        def one():
            p.ld(8, w.j("ms"))
            p.ld(9, w.j("nms"))
            p.if_(8, "LT", 9, lambda: _millisecond(p, w), kind="i")
            p.ld(8, w.j("jms"))
            p.iconst(12, 1)
            p.iop(8, 8, "+", 12)
            p.st(w.j("jms"), 8)
        p.loop(w.j("jloop"), MS_CHUNK, one)
        p.ld(8, w.j("pos"))
        p.iconst(12, CHUNK)
        p.iop(8, 8, "+", 12)
        p.st(w.j("pos"), 8)

    def done():                                  # (the finder starts on its first block: nh is 0 until then)
        HK.finish(p, w, KEEP_AT)
        p.ld(12, w.j("table"))
        p.seti(3, 12)
        p.ld(0, w.j("ncand"))
        p.sti(H_PEAKS, 3, 0)
        p.iconst(0, 0)
        p.st(w.j("ms"), 0)
        p.iconst(0, F_FIND)
        p.st(w.j("state"), 0)
    p.ifz(15, "GT", chunk, done)


def start(p: Prog, w: Where) -> None:
    """a new job for the slot in the job's base, frames and fmt, its table at the job's table (KEPT, its first words): every other
    word and the rings 0, the table's header written. Clobbers R0..R2, R8, R9, R12, R13, I0, I3"""
    p.iconst(12, w.job + 4 * len(KEPT))
    p.seti(0, 12)
    p.iconst(0, 0)
    p.loop_r(12, (JOB_BYTES // 4) - len(KEPT), lambda: p.stpost(0, 0))
    p.ld(8, w.j("frames"))
    divide(p, 9, 8, HT.MS)
    p.st(w.j("nms"), 9)
    p.iconst(0, -HT.MIN_GAP)
    p.st(w.j("lastcand"), 0)
    p.ld(12, w.j("table"))
    p.seti(3, 12)
    p.iconst(0, 0)
    for k in range(HEADER):
        p.sti(k, 3, 0)
    p.sti(H_FRAMES, 3, 8)
    p.sti(H_MS, 3, 9)
    _keys_at(p, w)
    p.iconst(0, F_FILTER)
    p.st(w.j("state"), 0)


def _keys_at(p: Prog, w: Where) -> None:
    """the counts' address (keys_word) into the header (I3 the table) and the job. Clobbers R0, R1, R8..R10, R12, R13"""
    p.ld(8, w.j("frames"))
    divide(p, 9, 8, HT.MIN_GAP)
    p.iconst(12, 2)
    p.iop(9, 9, "+", 12)                         # cands_max
    p.iconst(12, 4 * (1 + HT.HIT_WORDS))
    p.mul_ssi(9, 9, 12)
    p.ld(10, w.j("nms"))
    p.lsh(10, 10, 3)
    p.iop(10, 10, "+", 9)
    p.iconst(12, 4 * HEADER)
    p.iop(10, 10, "+", 12)
    p.ld(8, w.j("table"))
    p.iop(10, 10, "+", 8)
    p.sti(H_KEYS_AT, 3, 10)
    p.st(w.j("k_ptr"), 10)


def divide(p: Prog, d: int, a: int, by: int) -> None:
    """Rd = Ra // BY (Ra >= 0, below 2^24, d not a): a float's guess, then one up or down by the product. Clobbers R0, R1, R12, R13"""
    p.float0(0, a)
    p.fconst(12, 1.0 / by)
    p.fop(0, 0, "*", 12)
    p.trunc(d, 0)
    p.iconst(12, by)
    p.mul_ssi(1, d, 12)                          # d x BY: over Ra, one down
    p.iconst(13, 1)
    p.comp_iop_if(1, a, "GT", d, d, "-", 13)
    p.mul_ssi(1, d, 12)
    p.iop(1, 12, "+", 1)                         # (d + 1) x BY: not over Ra, one up
    p.iconst(12, 1)
    p.comp_iop_if(1, a, "LE", d, 12, "+", d)


