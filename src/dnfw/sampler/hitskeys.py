# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: ONSET's keyframe counts in a sample's table (docs/design/sampling/stretch-capicola.md section 15), built with HITS' table.

The keyframes are the leash's (scripts/stretch_capicola_proto.keyframes, after M. Nielsen's "Keyframe Time Stretching via Extrema
Sampling"): the extrema of the B-spline of the sides' mean M whose value moved more than EPS from the last one kept, never two within a
frame, and a flat part longer than QUIET held to its end. ONSET needs only how many there are up to a frame: the table keeps COUNT[b],
the keyframes at or before frame STEP x b, a word each (b = 0 .. frames // STEP + 1, COUNTS_EXTRA more than the steps).

`counts` is the reference (one pass, in order, as the DSP does it; it gives what proto.keyframes gives, test_hits_keys). `chunk`,
`first` and `finish` are the DSP's (dnfw.sampler.hitsbuild's filter step, CHUNK frames a block): the state between two frames in
registers (F4 .. F8, R9 .. R11), between two blocks in the job's words; the extremum's place by a reciprocal (three Newton steps), so the
counts come within a few of the reference's, not to the keyframe.
"""

from __future__ import annotations

import numpy as np

from ..perc import machines as PM
from ..perc.dsl import Prog

EPS = 0.001                                     # the paper's threshold
QUIET = 64                                      # frames: a flat part longer than this gets a keyframe at its end
STEP = 64                                       # frames between two counts
COUNTS_EXTRA = 2
TINY = 1e-30

# the job's words (dnfw.sampler.hitsbuild.JOB_WORDS): the last three frames and the last slope, the last keyframe's value, the next frame,
# the first frame whose spline left that value (-1 none), the first frame that may, the last keyframe's place, the keyframes so far, the
# next count and its address
STATE = ("k_x3", "k_x2", "k_x1", "k_dp", "k_vl", "k_k", "k_away", "k_lo")
WORDS = (*STATE, "k_tl", "k_nk", "k_bin", "k_ptr")
REGS = (4, 5, 6, 7, 8, 9, 10, 11)               # STATE's registers in the frames' loop


def count_words(frames: int) -> int:
    return frames // STEP + COUNTS_EXTRA


# -- the reference ---------------------------------------------------------------------------------------------------------------
def counts(m: np.ndarray, eps: float = EPS) -> np.ndarray:
    """COUNT of the frames M (a side, or the sides' mean): the keyframes at or before each STEP-th frame"""
    x = np.asarray(m, np.float64)
    n = len(x)
    e = np.pad(x, 2, mode="edge")
    out = np.zeros(count_words(n), np.int64)
    st = {"nk": 0, "bin": 0}

    def emit(t: float) -> None:
        top = int(np.ceil(t / STEP))
        while st["bin"] < top:
            out[st["bin"]] = st["nk"]
            st["bin"] += 1
        st["nk"] += 1
    tl, vl, away, lo = 0.0, (e[1] + 4 * e[2] + e[3]) / 6, -1, 1
    emit(0.0)
    for j in range(n - 1):                      # the extremum between frames j and j + 1 (e[j + 2] is frame j)
        s = (e[j + 1] + 4 * e[j + 2] + e[j + 3]) / 6
        if away < 0 and j >= lo and abs(s - vl) > eps:
            away = j
        dp, dn = (e[j + 3] - e[j + 1]) / 2, (e[j + 4] - e[j + 2]) / 2
        if (dp >= 0) == (dn >= 0):
            continue
        a = abs(dp) / (abs(dp) + abs(dn) + TINY)
        c = e[j + 1], e[j + 2], e[j + 3], e[j + 4]
        v = ((1 - a) ** 3 * c[0] + (3 * a ** 3 - 6 * a ** 2 + 4) * c[1] + (-3 * a ** 3 + 3 * a ** 2 + 3 * a + 1) * c[2] + a ** 3 * c[3]) / 6
        t = j + a
        if abs(v - vl) <= eps or t - tl < 1.0:
            continue
        if t - tl > QUIET:
            end = away - 1 if away >= 0 else j
            if end - tl > QUIET and t - end >= 1.0:
                emit(float(end))
        emit(t)
        tl, vl, away, lo = t, v, -1, j + 1
    emit(float(n - 1) if n - 1 > tl else tl + 1)
    while st["bin"] < len(out):
        out[st["bin"]] = st["nk"]
        st["bin"] += 1
    return out


# -- the DSP's ---------------------------------------------------------------------------------------------------------------------
def _load(p: Prog, w) -> None:
    for name, r in zip(STATE, REGS, strict=True):
        p.ld(r, w.j(name))


def _save(p: Prog, w) -> None:
    for name, r in zip(STATE, REGS, strict=True):
        p.st(w.j(name), r)


def _emit(p: Prog, w, t: int) -> None:
    """a keyframe at Ft: the counts it is not in written (to the bin of ceil(Ft / STEP)), one keyframe more. Clobbers R0, R12, R14, R15,
    I0"""
    p.fconst(12, 1.0 / STEP)
    p.fop(0, t, "*", 12)
    p.trunc(14, 0)
    p.float0(15, 14)
    p.iconst(12, 1)
    p.if_(15, "LT", 0, lambda: p.iop(14, 14, "+", 12))
    p.ld(0, w.j("k_bin"))
    p.iop(15, 14, "-", 0)

    def write():
        p.st(w.j("k_bin"), 14)
        p.ld(0, w.j("k_ptr"))
        p.seti(0, 0)
        p.ld(14, w.j("k_nk"))
        p.loop_r(15, None, lambda: p.stpost(0, 14), one=15)
        p.geti(0, 0)
        p.st(w.j("k_ptr"), 0)
    p.ifz(15, "GT", write)
    p.ld(0, w.j("k_nk"))
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.st(w.j("k_nk"), 0)


def _value(p: Prog) -> None:
    """F1 = the spline between frames k - 2 and k - 1 at F3 = a (F4 .. F6 and F0 the frames k - 3 .. k). Clobbers F0, F12, F14, F15"""
    p.fop(14, 3, "*", 3)                         # F14 a^2
    p.fop(15, 14, "*", 3)                        # F15 a^3
    p.fop(1, 15, "*", 0)                         # F1 the sum: a^3 x(k)
    p.fconst(12, 3.0)
    p.fop(0, 15, "*", 12)
    p.fconst(12, 6.0)
    p.fop(12, 14, "*", 12)
    p.fop(0, 0, "-", 12)
    p.fconst(12, 4.0)
    p.fop(0, 0, "+", 12)                         # 3 a^3 - 6 a^2 + 4
    p.fop(0, 0, "*", 5)
    p.fop(1, 1, "+", 0)
    p.fop(0, 14, "-", 15)
    p.fop(0, 0, "+", 3)
    p.fconst(12, 3.0)
    p.fop(0, 0, "*", 12)
    p.fconst(12, 1.0)
    p.fop(0, 0, "+", 12)                         # -3 a^3 + 3 a^2 + 3 a + 1
    p.fop(0, 0, "*", 6)
    p.fop(1, 1, "+", 0)
    p.fconst(12, 1.0)
    p.fop(0, 12, "-", 3)
    p.fop(14, 0, "*", 0)
    p.fop(0, 14, "*", 0)                         # (1 - a)^3
    p.fop(0, 0, "*", 4)
    p.fop(1, 1, "+", 0)
    p.fconst(12, 1.0 / 6.0)
    p.fop(1, 1, "*", 12)                         # F1 the value


def _candidate(p: Prog, w, keep: int) -> None:
    """the extremum between frames k - 2 and k - 1 (F7 the slope before, F1 after; F4 .. F6 the frames k - 3 .. k - 1, frame k in the
    L1 word KEEP): kept when it is a frame after the last keyframe and its value EPS from that one's (F8). Keeps F4 .. F7, R9; may change
    F8, R10, R11. Clobbers R0 .. R3, R12, R14, R15, I0"""
    p.fabs_(3, 7)
    p.fabs_(14, 1)
    p.fop(14, 14, "+", 3)
    p.fconst(12, TINY)
    p.fop(14, 14, "+", 12)
    PM._recip_inline(p, 15, 14, 2)
    p.fop(3, 3, "*", 15)                         # F3 a
    p.iconst(12, 2)
    p.iop(2, 9, "-", 12)                         # R2 the frame before it
    p.float0(15, 2)
    p.fop(2, 15, "+", 3)                         # F2 its place (R2 no longer)
    p.ld(0, w.j("k_tl"))
    p.fop(0, 2, "-", 0)
    p.fconst(12, 1.0)

    def later():                                 # (the value only then: most of a noise's extrema are within a frame)
        p.ld(0, w.l1(keep))
        _value(p)
        p.fop(0, 1, "-", 8)
        p.fabs_(0, 0)
        p.fconst(12, EPS)
        p.if_(0, "GT", 12, kept)

    def kept():
        p.ld(3, w.j("k_tl"))
        p.fop(3, 2, "-", 3)                     # F3 its distance from the last keyframe
        p.fconst(12, float(QUIET))
        p.if_(3, "GT", 12, quiet)
        _emit(p, w, 2)
        p.st(w.j("k_tl"), 2)
        p.fpass(8, 1)
        p.iconst(12, 1)
        p.iop(11, 9, "-", 12)
        p.iconst(10, -1)

    def quiet():                                 # a flat part: a keyframe where the spline left the last one's value
        p.iconst(12, 2)
        p.iop(3, 9, "-", 12)
        p.iconst(12, 1)
        p.ifz(10, "GE", lambda: p.iop(3, 10, "-", 12))
        p.float0(3, 3)                           # F3 the flat part's end
        p.ld(0, w.j("k_tl"))
        p.fop(0, 3, "-", 0)
        p.fconst(12, float(QUIET))

        def held():
            p.fop(0, 2, "-", 3)
            p.fconst(12, 1.0)
            p.if_(0, "GE", 12, lambda: _emit(p, w, 3))
        p.if_(0, "GT", 12, held)
    p.if_(0, "GE", 12, later)


def _frame(p: Prog, w, keep: int) -> None:
    """frame k (F0): the spline at k - 2 against the last keyframe's value, the extremum before k - 1, the frames on. Clobbers R0 .. R3,
    R12, R14, R15, I0; the state's registers move on. KEEP: two L1 words for F0 and F1 while a candidate is looked at"""
    p.fop(1, 0, "-", 5)
    p.fconst(12, 0.5)
    p.fop(1, 1, "*", 12)                         # F1 the slope at k - 1

    def left():
        p.iconst(12, 2)
        p.iop(3, 9, "-", 12)

        def moved():
            p.fop(2, 4, "+", 6)
            p.fconst(12, 4.0)
            p.fop(14, 5, "*", 12)
            p.fop(2, 2, "+", 14)
            p.fconst(12, 1.0 / 6.0)
            p.fop(2, 2, "*", 12)                 # F2 the spline at k - 2
            p.fop(2, 2, "-", 8)
            p.fabs_(2, 2)
            p.fconst(12, EPS)
            p.if_(2, "GT", 12, lambda: p.ipass(10, 3))
        p.if_(3, "GE", 11, moved, kind="i")
    p.ifz(10, "LT", left)
    p.xor1(3, 7, 1)                              # (the slopes' signs differ: R3 < 0)

    def turned():
        p.st(w.l1(keep), 0)
        p.st(w.l1(keep + 1), 1)
        p.call("hk_cand", lambda: _candidate(p, w, keep))
        p.ld(0, w.l1(keep))
        p.ld(1, w.l1(keep + 1))
    p.ifz(3, "LT", turned)
    p.fpass(4, 5)
    p.fpass(5, 6)
    p.fpass(6, 0)
    p.fpass(7, 1)
    p.iconst(12, 1)
    p.iop(9, 9, "+", 12)


def chunk(p: Prog, w, m_at: int, keep: int) -> None:
    """the keyframes of the chunk's R15 frames (at L1 M_AT, the first the job's POS). The first chunk begins the state from its first two
    frames. Clobbers R0 .. R15, I0, I3"""
    p.iconst(12, w.l1(m_at))
    p.seti(3, 12)

    def begin():                                 # frames -1 and 0 are frame 0's (the spline's edge), 1 the next
        p.ldpost(4, 3)
        p.ldpost(6, 3)
        p.fpass(5, 4)
        p.fop(7, 6, "-", 4)
        p.fconst(12, 0.5)
        p.fop(7, 7, "*", 12)
        p.fconst(12, 5.0)
        p.fop(8, 4, "*", 12)
        p.fop(8, 8, "+", 6)
        p.fconst(12, 1.0 / 6.0)
        p.fop(8, 8, "*", 12)
        p.iconst(9, 2)
        p.iconst(10, -1)
        p.iconst(11, 1)
        p.iconst(0, 1)                           # the keyframe at frame 0: in every count
        p.st(w.j("k_nk"), 0)
        p.iconst(12, 2)
        p.iop(15, 15, "-", 12)
    p.ld(0, w.j("pos"))
    p.ifz(0, "EQ", begin, lambda: _load(p, w))
    p.ipass(13, 15)

    def frames():
        p.loop_r(13, None, lambda: (p.ldpost(0, 3), _frame(p, w, keep)), one=13)
    p.ifz(13, "GT", frames)
    _save(p, w)


def finish(p: Prog, w, keep: int) -> None:
    """after the last frame: the last extremum (the frame after the last is the last's), the keyframe at the last frame, the counts to
    the end. Clobbers R0 .. R15, I0"""
    _load(p, w)
    p.fpass(0, 6)
    _frame(p, w, keep)
    p.ld(8, w.j("frames"))
    p.iconst(12, 1)
    p.iop(0, 8, "-", 12)
    p.float0(2, 0)                               # the last frame, if it is after the last keyframe; else that one's place + 1
    p.ld(3, w.j("k_tl"))

    def after():
        p.fconst(12, 1.0)
        p.fop(2, 3, "+", 12)
    p.if_(2, "LE", 3, after)
    _emit(p, w, 2)
    p.ld(8, w.j("frames"))
    p.lsh(8, 8, -6)                              # (STEP = 64)
    p.iconst(12, COUNTS_EXTRA)
    p.iop(8, 8, "+", 12)
    p.ld(0, w.j("k_bin"))
    p.iop(15, 8, "-", 0)

    def rest():
        p.st(w.j("k_bin"), 8)
        p.ld(0, w.j("k_ptr"))
        p.seti(0, 0)
        p.ld(14, w.j("k_nk"))
        p.loop_r(15, None, lambda: p.stpost(0, 14), one=15)
        p.geti(0, 0)
        p.st(w.j("k_ptr"), 0)
    p.ifz(15, "GT", rest)


assert STEP == 1 << 6
