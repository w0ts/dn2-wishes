"""ANALOG2 (machine 51; 22 until 2026-11-18) held for 3 s (4,500 blocks) in the model (the program the SHARC runs bit for bit):
finite and audible to the end, at the defaults and at three notes (2026-11-10: the User: ANALOG 2 works badly on the
unit; the runner's steps run tens of blocks). 2026-12-20 (the User): its own filter is gone; a sound saved with its old
records (CUT RES KTR on page 1, FLT2 on page 2) plays exactly as one with them at 0: they are read by nothing."""

from __future__ import annotations

import math

import pytest

from dnfw.md import core as MDK
from dnfw.engines.analog2 import analog2 as A2
from dnfw.mnm import machines as MM
from dnfw.perc import live as PL
from dnfw.perc import machines as PM
from dnfw.perc import program as PP
from dnfw.perc.dsl import bits

TYPE = next(t for t, k in PP.MNM_TYPES.items() if MM.NAMES[k] == "ANALOG2")


OLD = (4, 5, 7)                                          # page 1's CUT RES KTR until 2026-12-20 (page 2's FLT2: 6)


def _render(blocks, note=60.0, old=None):
    """the output words, a block a list; OLD: (CUT, RES, KTR, FLT2) knobs in the records the filter had"""
    h = PL.Harness()
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    for k, v in enumerate(A2.table_words()):             # the coordinator loads the filters' KC table
        h.words[A2.tables_at() + 4 * k] = bits(v)
    p1, p2 = list(A2.DEFAULTS), list(A2.DEFAULTS2)
    if old is not None:
        for j, x in zip(OLD, old):
            p1[j] = x
        p2[6] = old[3]
    h.set_mnm(TYPE, p1)
    for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, p2):
        h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
    return [h.block(note=note, trig=b == 0) for b in range(blocks)]


def _held(blocks, note=60.0):
    peaks = []
    for b, out in enumerate(_render(blocks, note)):
        assert all(math.isfinite(x) for x in out), f"non-finite in block {b}"
        peaks.append(max(abs(x) for x in out))
    return peaks


def test_three_seconds_at_the_defaults():
    peaks = _held(4500)
    assert max(peaks[-300:]) > 0.05


@pytest.mark.parametrize("note", (36.0, 60.0, 84.0))
def test_sounds_at_the_end(note):
    peaks = _held(300, note)
    assert max(peaks[-60:]) > 0.01


@pytest.mark.parametrize("old", ((90, 30, 64, 0), (0, 127, 127, 124), (127, 0, 0, 55)))
def test_old_filter_records_are_ignored(old):
    """a sound saved before 2026-12-20 with its filter set (Optimist's defaults CUT 90 RES 30 KTR 64, and corners):
    bit for bit the sound with those records at 0"""
    assert [[bits(x) for x in b] for b in _render(12, old=old)] == [[bits(x) for x in b] for b in _render(12)]
