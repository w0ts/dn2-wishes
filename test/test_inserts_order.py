"""Slot order (2026-11-28, fx1-swap, the User): four slots a track, INSERT 1 (j 0, any type) then FX 1/3's swaps of BR,
OVER and SRR (j 1..3, voice inserts). Every voice insert runs per voice in the pre pass, before the filter (stock's
place), in slot order, even when INSERT 1 is a post or bus type: nothing moves to the bus any more (2026-11-11..11-28:
a slot 2 under a slot 1 of design.MOVERS ran on the track's bus). The pre pass's model against dnfw.inserts.ref, the
bus pass's against dnfw.inserts.busref, bit for bit."""

from __future__ import annotations

import random

import numpy as np

from dnfw.inserts import busref as BR
from dnfw.inserts import design as D
from dnfw.inserts import program as P
from dnfw.inserts import ref as R

from . import test_inserts as TI
from . import test_inserts_bus as TB

CHOR = TB.rec(D.CHOR, 0, 127, 64, 64, 64, 64, 64)
FDN8 = TB.rec(D.FDN8, 0, 64, 10, 90, 30, 64, 0, 127)


def rows_at(b: int) -> dict:
    """track 1: CHOR then TAPE (A) and FUZZ (C); track 2: FDN8 then FOLD (B); track 3: OFF then all three swaps;
    track 9 (area 2): FUZZ then HARM (A)"""
    rows = {(0, 0): CHOR, (0, 1): TB.rec(D.TAPE, 0, 127, 100, 90, 64, 30, 0),
            (0, 3): TB.rec(D.FUZZ, 0, 127, 90, 70, 20, 40, 0, 100),
            (1, 0): FDN8, (1, 2): TB.rec(D.FOLD, 0, 127, 90, 40, 0, 100, 100),
            (2, 1): TB.rec(D.SUB, 0, 127, 100, 85, 59, 0, 0), (2, 2): TB.rec(D.DIST, 0, 127, 64, 90, 20, 64, 64),
            (2, 3): TB.rec(D.RING, 0, 127, 64, 0, 0, 100),
            (8, 0): TB.rec(D.FUZZ, 0, 127, 127, 60, 0, 0, 0, 127), (8, 1): TB.rec(D.HARM, 0, 127, 100, 60, 64, 90)}
    if b >= 30:
        rows[(0, 1)] = TB.rec(0, 0, 0)          # A back to stock: its slot OFF
    return rows


def test_layout():
    assert (D.SLOTS, D.RECORDS) == (4, 64) and all(D.rec(t, j) == 4 * t + j for t in range(16) for j in range(4))
    assert D.TP_RING_DDR + D.RECORDS * 4 * D.TP_RING <= 0x82600000     # dnfw.engines.plaits.plk.BIG_DDR
    assert P.STATE + P.STATE_BYTES <= 0x31B000 and P.CLAIM == D.TABLE


def test_swaps_run_per_voice_in_slot_order_under_any_insert_1():
    rnd = random.Random(5)
    m, r = TI.mem0(), R.Ref()
    for b in range(50):
        par = TB.table(rows_at(b))
        bufs = [[rnd.uniform(-0.8, 0.8) for _ in range(32)] for _ in range(D.TRACKS)]
        want = [[np.float32(x) for x in buf] for buf in bufs]
        r.block(par, want)
        got = TI.call(m, par, bufs)
        assert got == [[TI.fbits(x) for x in w] for w in want], f"block {b}"
        if b == 10:
            for t in (0, 1, 2, 8):
                assert got[t] != [TI.fbits(np.float32(x)) for x in bufs[t]], f"track {t + 1}: its swaps ran"


def test_the_bus_pass_reads_insert_1_alone():
    rnd = random.Random(6)
    m, ref = TB.mem0(), BR.BusRef()
    TB.load(m, P.CLAIM, P.state_bytes())
    regs = {k: rnd.getrandbits(32) for k in range(16)}
    for b in range(12):
        rows = rows_at(b)
        rows[(3, 1)] = TB.rec(D.XDLY, 0, 127, 20, 30, 100, 40, 90)    # a bus type in a swap's slot: never run
        par = TB.table(rows)
        left = [[rnd.uniform(-1.0, 1.0) for _ in range(32)] for _ in range(16)]
        right = [[x * 0.5 for x in row] for row in left]
        wl = [[np.float32(x) for x in row] for row in left]
        wr = [[np.float32(x) for x in row] for row in right]
        ref.block(par, wl, wr)
        lo, ro, _p = TB.call(m, par, left, right, regs)
        assert lo == [[TI.fbits(x) for x in row] for row in wl], f"block {b} left"
        assert ro == [[TI.fbits(x) for x in row] for row in wr], f"block {b} right"
        assert lo[3] == [TI.fbits(np.float32(x)) for x in left[3]], f"block {b}: track 4 untouched"
