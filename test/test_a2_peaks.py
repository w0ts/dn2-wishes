"""ANALOG 2's sound picks (2026-11-21) never peak above the sound before them (the User: no digital clipping; B never
above A at any setting). The parts that can be checked without a render: DRV's degree-4 tanh never above the degree-8
curve before it, at any input (float32, as the DSP). (The WDTH side's filter and its trims went with ANALOG 2's own filter,
2026-12-20.)"""

from __future__ import annotations

import numpy as np

from dnfw.engines.analog2 import analog2 as A2


def _horner32(c, x):
    x = np.asarray(x, dtype=np.float32)
    s = x * x
    acc = np.full_like(x, np.float32(c[-1]))
    for ck in c[-2::-1]:
        acc = acc * s + np.float32(ck)
    return x * acc


def test_drive_tanh_never_above_the_old_curve():
    x = np.linspace(0.0, 2.0, 2_000_001, dtype=np.float32)
    new = _horner32(A2.TANH_P, x)
    old = _horner32(tuple(c * A2.TOP15 for c in A2.TANH_P8), x)
    assert float(np.max(new - old)) <= 0.0
    assert float(np.max(old - new)) < 1.1e-3                       # within 1.08e-3 of the old curve
    x64 = np.linspace(0.0, 2.0, 200_001)
    assert float(np.min(np.diff(x64 * np.polyval(A2.TANH_P[::-1], x64 * x64)))) > 0.0   # rising
    assert float(new[-1]) <= float(old[-1])                        # the clamp's top (x = 2): not louder


def test_drive_tanh_odd_and_small_signal_gain():
    x = np.float32(1e-3)
    assert _horner32(A2.TANH_P, -x) == -_horner32(A2.TANH_P, x)
    assert 0.99 < float(_horner32(A2.TANH_P, x) / x) <= 1.0
