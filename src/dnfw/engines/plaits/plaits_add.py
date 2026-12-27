"""PLAITS' ADD: Mutable Instruments Plaits' ADDITIVE engine's OUT (plaits/dsp/engine/additive_engine.cc,
oscillator/harmonic_oscillator.h; MIT, Emilie Gillet).

24 integer harmonics: UpdateAmplitudes (TIMBRE the centroid, MORPH the slope, HARMONICS the
bumps; each amplitude one-pole smoothed, then the sum normalised), then two banks of 12 by
HarmonicOscillator's recurrence (current = 2 sin(phase) current - previous), each harmonic's
amplitude interpolated over the half and tamed towards Nyquist. Plaits' two oscillators share
their phase and frequency (the same Init, the same f0: they stay equal), so one phase drives both.
The organ harmonics (oscillator 2) only feed AUX: left out. Sines by plk.sinp (Plaits: lut_sine).

Memory (2026-11-10, poly16: DDR until then): harmonic i's interpolator value in the slot's host
word W[16 + i] and its smoothed amplitude in W[40 + i] (the Monomachine's host writes W[1..8]
only; L1 since the slots moved there), its step for the half in the render scratch's row (L1).
The same arithmetic in the same order: the output is bit for bit as before.

2026-12-25 (v16-b, 16 voices): the two banks run side by side in SIMD (harmonics 1..12 on PEx, 13..24 on PEy), so
harmonic i's value is at W[16 + 2 (i % 12) + i // 12] (and its step likewise in the row: _word); the amplitude
update two harmonics at once (SIMD), its sum after in Plaits' order; bank 2's two start sines as one SIMD sine.
No other code reads these words (ColdFire, the guard, telemetry, the lamp ABI: checked 2026-12-25). Bit for bit.
"""

from __future__ import annotations

from ...mnm import core as C
from . import plk as K
from ...perc.dsl import Prog

MODEL = "ADD"
NU_USED = 4
BIG_USED = 0
N_H = 24
from ...md import core as _MDK
V_W, A_W = 16, 40                                # slot words (I3): the values W[16..39], the amplitudes W[40..63]
assert A_W + N_H <= _MDK.NW

PHASE, FREQ, IFREQ, BASE = (K.U0 + k for k in range(NU_USED))


def init(p: Prog, L: C.Layout) -> None:
    """Init + Reset: the phase, the frequency, the amplitudes and their interpolators at 0."""
    p.iconst(0, 0)
    for k in (PHASE, FREQ):
        K.sv(p, k, 0)
    _ptr(p, 1, V_W)

    def clear():
        p.iconst(1, 0)
        p.stpost(1, 1)
    p.loop_r(8, 2 * N_H, clear)


def _ptr(p: Prog, i: int, w: int) -> None:
    """Ii = this slot's host word W[w] (I3 + 4 w). Clobbers R0, R12."""
    p.geti(0, 3)
    p.iconst(12, p.ioff(3, 4 * w))
    p.iop(0, 12, "+", 0)
    p.seti(i, 0)


def _steps(p: Prog, L, i: int) -> None:
    """Ii = the steps' row (the render scratch, L1). Clobbers R0."""
    p.iconst(0, L.XB)
    p.seti(i, 0)


# 2026-11-14 (plaits16, r52): the sample's and the harmonics' update's constants (their sines' too) from a pool in
# the render scratch (plk.KTab): each load rides on the compute before it. The same values, the same operations.
# 2026-12-25 (v16-b): each word twice (KTab twice), so that SIMD lanes read the same constants; in the steps' row from
# its word POOL_W (32), through I0 in the sample, I2 in the update; 2.0 for the update's count.
KT_VALUES = (1.0, 0.5, 0.0, 12.0, 0.25, 13.0, 0.001, 2.0) + K.SIN_KTAB


def _kt(L: C.Layout, i: int) -> K.KTab:
    return K.KTab(L.XB + 4 * 32, i, KT_VALUES, twice=True)          # (POOL_W: the steps' row, words 32..)


def _fabs(p: Prog, kt: K.KTab, d: int, x: int) -> None:
    """Fd = |Fx| as plk.fabs (0 - x, MAX), its 0.0 from the pool (a SIMD region takes no constant load).
    Clobbers R12."""
    kt.ld(p, 12, 0.0)
    p.fop(12, 12, "-", x)
    p.fop(d, x, "MAX", 12)


def _update(p: Prog, kt: K.KTab) -> None:
    """UpdateAmplitudes(centroid F2 -> center, slope F3, bumps F4) over the 24 harmonics: F5 = the sum; I2 the
    constants' pool (KT, twice). 2026-12-25 (v16-b): two harmonics at once, i on PEx and i + 1 on PEy (a pair()
    region, a hardware loop of 12), each amplitude through I0 (PEy's the word after PEx's), i counted by 2.0 (exact
    integers: the same values); then the sum over the 24 in Plaits' order. The same operations on each value, in
    the same order. Clobbers R0, R1, R6-R15 (S too), I0, I12."""
    _ptr(p, 0, A_W)                               # (pair(): I1 only broadcasts; I0 walks the amplitudes)
    kt.ld(p, 6, 1.0)
    p.iconst(11, N_H // 2)
    p.dup(2, 3, 4, 6, 11)                         # PEy: i = 1, the count
    kt.ld(p, 6, 0.0)                              # PEx: i = 0

    def one():
        p.fop(7, 6, "-", 2)
        _fabs(p, kt, 7, 7)
        p.fop(7, 7, "*", 3)                       # order
        kt.ld(p, 12, 1.0)
        p.fop(9, 12, "-", 7)
        _fabs(p, kt, 10, 9)
        p.fop(9, 9, "+", 10)
        p.fop(9, 9, "*", 9)                       # gain
        p.fop(15, 7, "*", 4)
        kt.addk(p, 15, 15, 0.25)
        K.sinp_body(p, kt)
        kt.addk(p, 15, 15, 1.0)
        p.fop(9, 9, "*", 15)
        p.fop(9, 9, "*", 9)
        p.fop(9, 9, "*", 9)
        p.ldi(10, 0, 0)
        p.fop(9, 9, "-", 10)
        kt.mulk(p, 9, 9, 0.001)
        p.fop(10, 10, "+", 9)
        p.stpost(0, 10, step=2)
        kt.addk(p, 6, 6, 2.0)
    p.pair(lambda: p.loop_hw(None, one, cnt=11), keep=(2, 3, 4, 6, 11))
    _ptr(p, 0, A_W)                               # the sum: 0.001, then each amplitude in turn
    p.fconst(5, 0.001)
    for _ in range(N_H):
        p.ldpost(10, 0)
        p.fop(5, 5, "+", 10)


def _params(p: Prog, L: C.Layout) -> None:
    _ptr(p, 1, A_W)
    K.par(p, 4, 0)                                # raw_bumps
    K.par(p, 2, 1)                                # centroid
    K.par(p, 3, 2)                                # morph
    K.mulk(p, 5, 4, 0.6)
    p.fconst(12, 1.0)
    p.fop(5, 12, "-", 5)
    p.fop(5, 5, "*", 3)                           # raw_slope
    K.mulk(p, 3, 5, 1.99)
    p.fop(3, 3, "*", 5)
    p.fop(3, 3, "*", 5)
    K.addk(p, 3, 3, 0.01)                         # slope
    K.mulk(p, 5, 4, 16.0)
    p.fop(4, 5, "*", 4)                           # bumps
    # margin = (1 / slope - 1) / (1 + bumps); center = centroid (23 + margin) - margin / 2
    K.recip(p, 6, 3)
    K.addk(p, 6, 6, -1.0)
    K.addk(p, 7, 4, 1.0)
    K.div(p, 5, 6, 7)
    K.addk(p, 6, 5, float(N_H - 1))
    p.fop(6, 2, "*", 6)
    K.mulk(p, 5, 5, 0.5)
    p.fop(2, 6, "-", 5)
    kt = _kt(L, 2)
    kt.write(p)                                   # (R0, R12: free here)
    _update(p, kt)
    K.recip(p, 5, 5)                              # 1 / sum
    # the oscillators: f = min(f0, 0.5); harmonic k's amplitude target A_k (1 - 2 min(k f, 0.5))
    K.ld(p, 6, K.S_NOTE)
    K.note_freq(p, 7, 6)
    p.fconst(12, 0.5)
    p.fop(2, 7, "MIN", 12)
    K.interp_start(p, IFREQ, FREQ, 2)
    _ptr(p, 1, A_W)
    p.fconst(6, 1.0)                              # k

    def one():
        p.fop(7, 2, "*", 6)
        p.fconst(12, 0.5)
        p.fop(7, 7, "MIN", 12)
        p.fop(7, 7, "+", 7)
        p.fconst(12, 1.0)
        p.fop(7, 12, "-", 7)
        p.ldi(9, 0, 1)
        p.fop(9, 9, "*", 5)
        p.stpost(1, 9)
        p.fop(9, 9, "*", 7)
        p.ldpost(10, 2, step=2)
        p.fop(9, 9, "-", 10)
        K.mulk(p, 9, 9, 1.0 / K.HALF)
        p.stpost(0, 9, step=2)
        K.addk(p, 6, 6, 1.0)
    # 2026-12-25 (v16-b): harmonic k's value and step at word 2 ((k - 1) % 12) + (k - 1) // 12 (_word): the two banks
    # side by side for the sample's SIMD; the same operations in the same order, k = 1..24
    for bank in range(2):
        _ptr(p, 2, V_W + bank)
        p.iconst(0, L.XB + 4 * bank)
        p.seti(0, 0)
        p.loop_r(8, N_H // 2, one)


# 2026-12-25 (v16-b): the steps' row (L.XB) as the sample's one window through I0, at XB + 4 POOL_W: the steps (words
# 0..23), the banks' two sums (SUM_W, SUM_W + 1), the banks' starts (PREV_W, CUR_W: PEx's, PEy's), the constants'
# pool from POOL_W (each word twice: KTab twice; the update reads it through I2)
SUM_W, PREV_W, CUR_W, POOL_W = 24, 26, 28, 32


def _o(w: int) -> int:
    """the row's word W as an offset from I0 (XB + 4 POOL_W)"""
    return w - POOL_W


def _word(i: int) -> int:
    """harmonic i + 1's (i 0..23) word among the values (from V_W) and the steps (from the steps' row): bank 1's 12 and
    bank 2's 12 side by side, i's at 2 (i % 12) + i // 12, as PEx and PEy read them in _banks"""
    return 2 * (i % 12) + i // 12


assert sorted(_word(i) for i in range(N_H)) == list(range(N_H)) and N_H <= SUM_W and CUR_W + 2 <= POOL_W
assert -32 <= _o(0) and POOL_W + 2 * len(K.KTab(0, 0, KT_VALUES).words) <= 64


def _banks(p: Prog, kt: K.KTab) -> None:
    """Both banks of 12 at once (2026-12-25, v16-b): harmonics 1..12 on PEx, 13..24 on PEy (a pair() region), each
    lane's F5 += amplitude Next() x current; current = F2 current - previous (F4 current, F3 previous: each lane's from
    the row's PREV_W / CUR_W pairs; F5 0.0 from the pool), I2 the values, I0 the row (each harmonic's two words side by
    side: _word). The operations of the old pladd_bank on each lane, in its order: 5 instructions a harmonic for both
    banks. The sums to the row's SUM_W (PEx) and SUM_W + 1 (PEy). Clobbers R3-R9 (S too)."""
    def body():
        p.ldi(3, _o(PREV_W), 0)
        p.ldi(4, _o(CUR_W), 0)
        kt.ld(p, 5, 0.0)
        p.ldi(6, 0, 2)
        p.ldi(7, _o(0), 0)
        cur, prev, nxt = 4, 3, 9
        for h in range(12):
            last = h == 11
            p.fop(6, 6, "+", 7)                               # value += step
            p.par(("op", 8, 6, "*", cur), ("stk", 2 * h, 2, 6))   # its product; the value kept
            p.par(("op", 5, 5, "+", 8), *(() if last else (("ldk", 6, 2 * h + 2, 2),)))
            p.par(("op", nxt, 2, "*", cur), *(() if last else (("ldk", 7, _o(2 * h + 2), 0),)))
            p.fop(nxt, nxt, "-", prev)
            cur, prev, nxt = nxt, cur, prev
        p.sti(_o(SUM_W), 0, 5)
    p.pair(body, keep=(2,))


def _sample(p: Prog, L) -> None:
    kt = _kt(L, 0)                                # (I0: the row, set by half; I2 the values: half)
    K.interp_next(p, 6, FREQ, IFREQ)
    K.ld(p, 11, PHASE)
    p.fop(11, 11, "+", 6)
    kt.ld(p, 12, 1.0)
    p.if_(11, "GE", 12, lambda: p.fop(11, 11, "-", 12))
    K.sv(p, PHASE, 11)
    p.fpass(15, 11)
    K.sinp_body(p, kt)
    p.fpass(2, 15)
    p.fop(2, 2, "+", 2)                           # two_x
    # bank 2's start (v16-b): sin(12 x + 1/4) on PEx and sin(13 x) on PEy, one sine for both (a pair() region); PEy's
    # to the row's CUR_W + 1 there, PEx's to PREV_W + 1 after it (PEy's previous); PEx's own start beside them
    kt.mulk(p, 15, 11, 13.0)
    p.dup(15)
    kt.mulk(p, 15, 11, 12.0)
    kt.addk(p, 15, 15, 0.25)

    def sine():
        K.sinp_body(p, kt)
        p.sti(_o(CUR_W), 0, 15)                   # (PEx's word is set again below)
    p.pair(sine, keep=(15,))
    p.sti(_o(PREV_W + 1), 0, 15)
    kt.mulk(p, 4, 2, 0.5)
    p.sti(_o(CUR_W), 0, 4)
    p.dup(2)
    _banks(p, kt)                                 # harmonics 1..12 (PEx) and 13..24 (PEy)
    p.ldi(10, _o(SUM_W), 0)                       # bank 1's sum
    p.ldi(5, _o(SUM_W + 1), 0)                    # bank 2's
    p.fop(10, 10, "+", 5)
    p.stpost(4, 10)


def half(p: Prog, L: C.Layout) -> None:
    """AdditiveEngine::Render(16 samples) at I4 (OUT)."""
    _params(p, L)
    _ptr(p, 2, V_W)                               # the values (2026-12-25: once a half; I0..I3 for the moves)
    p.iconst(0, L.XB + 4 * POOL_W)                # the row: steps, sums, starts, the pool (written by _params)
    p.seti(0, 0)
    _kt(L, 0).ld(p, 12, 1.0)
    p.sti(_o(PREV_W), 0, 12)                      # bank 1's previous: 1.0 (PEx's)
    p.loop(L.W["n4"], K.HALF, lambda: _sample(p, L))
