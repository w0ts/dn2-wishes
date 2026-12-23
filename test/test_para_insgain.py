"""2026-12-22 (the User: a PARA chord drove FOLD much harder than one note; "the level in of insert should take -3db per
voice (and we re up by +3db after the inserts)"): dnfw.inserts.paragain in the pre pass's model (dnfw.inserts.program),
against dnfw.inserts.ref with the leader's block times the ramp in and out. The SHARC runner's step `parains`
(scripts/sharc_parains_step.py) holds the assembled code to the same on this build's DSP."""

from __future__ import annotations

import math

import numpy as np

from dnfw.engines.analog2 import para as PARA
from dnfw.inserts import design as D
from dnfw.inserts import paragain as PG
from dnfw.inserts import ref as R

from . import test_inserts as TI

SLOT = 0
FOLD = [D.field0_of(D.FOLD), 127, 80, 64, 0, 100, 100, 0]   # ins.c's power-on FOLD, MIX 127
NOTES = (60, 64, 67, 71)
AMP = 0.5                                       # each note's level (the chord: summed at full level)


def chord(b: int, n: int) -> list[float]:
    """block B of the sum of the chord's first N notes"""
    out = []
    for j in range(D.BLOCK):
        k = D.BLOCK * b + j
        out.append(sum(AMP * math.sin(2 * math.pi * 440 * 2 ** ((m - 69) / 12) * k / 48000) for m in NOTES[:n]))
    return out


def own_of(n: int) -> int:
    """OWN with N - 1 playing shadows (places 1 ..)"""
    return sum(1 << k for k in range(1, n))


def put(m, role: int, own: int) -> None:
    for s in range(16):
        m.put(PARA.ROLE + 4 * s, role if s == SLOT else 0)
        m.put(PARA.OWN + 4 * s, own if s == SLOT else 0)


def play(plan, roles: bool = True):
    """PLAN: per block (n notes in the leader's sum, n counted). Returns (model words, reference words, insert inputs)"""
    m, ref = TI.mem0(), R.Ref()
    par = TI.par_of({0: FOLD})
    got, want, ins, prev = [], [], [], 1
    for b, (notes, counted) in enumerate(plan):
        put(m, PARA.LEADER << PARA.ROLE_SHIFT if roles and counted > 1 else 0, own_of(counted) if roles else 0)
        bufs = [chord(b, notes)] + [[0.0] * D.BLOCK for _ in range(15)]
        x = [[TI.fval(TI.fbits(v)) for v in row] for row in bufs]
        gi, go = PG.ramp(prev, counted) if roles else ([1.0] * D.BLOCK, [1.0] * D.BLOCK)
        x[SLOT] = [np.float32(v) * np.float32(g) for v, g in zip(x[SLOT], gi)]
        ins.append([float(v) for v in x[SLOT]])
        ref.block(par, x, list(range(16)))
        x[SLOT] = [np.float32(v) * np.float32(g) for v, g in zip(x[SLOT], go)]
        want.append([TI.fbits(v) for v in x[SLOT]])
        got.append(TI.call(m, par, bufs)[SLOT])
        prev = counted if roles else 1
    return got, want, ins


def rms(blocks) -> float:
    v = [x for blk in blocks for x in blk]
    return math.sqrt(sum(x * x for x in v) / len(v))


def test_one_note_leading_plays_as_before():
    """a chord of one (LEADER, no shadow) and no chord at all: the same words, bit for bit"""
    plan = [(1, 1)] * 24
    m, par = TI.mem0(), TI.par_of({0: FOLD})
    a, b = [], []
    for k, role in ((0, PARA.LEADER << PARA.ROLE_SHIFT), (1, 0)):
        m = TI.mem0()
        put(m, role, 0)
        out = [TI.call(m, par, [chord(i, 1)] + [[0.0] * D.BLOCK] * 15)[SLOT] for i in range(len(plan))]
        (a if k == 0 else b).append(out)
    assert a == b


def test_a_four_note_chord_drives_fold_as_one_note_does():
    held = [(4, 4)] * 40
    got, want, ins = play(held)
    assert got == want                          # the model is the reference with the ramp
    one = rms(play([(1, 1)] * 40)[2][8:])
    four = rms(ins[8:])
    off = rms(play(held, roles=False)[2][8:])   # PARA OFF's level into FOLD: the sum as it is
    print(f"RMS into FOLD: one note {one:.4f}, the chord {four:.4f}, the chord unscaled {off:.4f}")
    assert abs(four / one - 1) < 0.25 and off / one > 1.6


def test_a_change_of_n_has_no_step():
    """1 -> 4 -> 1 counted while the input stays the same chord (the gain alone moves): the largest step of the
    output across the changes is no larger than the steady chord's own (x 1.1)"""
    plan = [(4, 1)] * 10 + [(4, 4)] * 20 + [(4, 1)] * 20
    got, want, _ = play(plan)
    assert got == want
    y = [TI.fval(w) for blk in got for w in blk]
    steps = [abs(float(y[k + 1]) - float(y[k])) for k in range(len(y) - 1)]
    edge = max(steps[32 * 9:32 * 12] + steps[32 * 29:32 * 32])
    steady = max(steps[32 * 14:32 * 28])
    print(f"largest sample step: at the changes {edge:.4f}, steady chord {steady:.4f}")
    assert edge <= 1.1 * max(steady, max(steps[32 * 2:32 * 8]))


def test_count_rule():
    lead = PARA.LEADER << PARA.ROLE_SHIFT
    assert PG.count(0, 0) == 1
    assert PG.count(lead, own_of(4)) == 4
    assert PG.count(lead | 3 << PARA.FADE_SHIFT, own_of(4)) == 3          # its own note fading: not counted
    assert PG.count(lead, 0x3FE) == PG.N_MAX                              # at most 8
    assert PG.ramp(1, 1) == ([1.0] * 32, [1.0] * 32)
    gi, go = PG.ramp(4, 4)
    assert gi[0] == PG.gain_in(4) and abs(gi[0] - 0.5) < 1e-6 and abs(go[0] - 2.0) < 1e-5
