"""TAPE at a note's start (2026-11-30, tapeclick; the User: "tape FX clicks like hell on start of note").

TAPE's wet is the saturation read 2.7 ms (128 samples, 4 blocks) back from its ring. AUTO measured its out power on
that delayed output, so a note from silence fed Pin for 4 blocks while Pout stayed at its floor: AUTO's gain went to
its x 64 limit (AUTO_R_MAX 2^12) and the note's first delayed samples came out at up to 62 on a -12 dBFS saw (a
steady output of 0.2..0.26). Every FX 1/3 swap's TAPE has AUTO on, so every note through a TAPE swap clicked; INSERT
1's TAPE only with AUTO on. AUTO now measures the saturation before the delay (ref.Ref.tape, program.tape_out_sum).

The check: the output's largest sample-to-sample step and its peak over the note's first 16 blocks are at most 1.25 x
those of the same note's steady part (blocks 40..60), from fresh state and after a second of silence, for the swap's
record at three amounts and for INSERT 1 with and without AUTO. The control: the old measure
(Ref.tape_auto_late) fails it wherever AUTO is on.
"""

from __future__ import annotations

import numpy as np
import pytest

from dnfw.inserts import design as D
from dnfw.inserts.ref import Ref

B = D.BLOCK
BOUND = 1.25
SWAP_KNOBS = (30, 20, 25, 50, 10)              # ins.c swap_knob for TAPE: its DEFAULT K2..K6


def _saw(n: int) -> np.ndarray:
    t = np.arange(n) / 48000.0
    return (0.25 * (2 * ((t * 220.0) % 1.0) - 1)).astype(np.float32)     # -12 dBFS, its own reset steps 0.5


def _run(rec: bytes, sig: np.ndarray, late: bool) -> np.ndarray:
    r = Ref()
    r.tape_auto_late = late
    out = np.zeros_like(sig)
    for b in range(len(sig) // B):
        buf = sig[b * B:(b + 1) * B].copy()
        r.one(0, 0, rec, buf, 0)
        out[b * B:(b + 1) * B] = buf
    return out


def _onset(rec: bytes, gap: bool, late: bool) -> tuple[float, float]:
    """(the onset's largest step / the steady part's, the onset's peak / the steady part's)"""
    note = _saw(64 * B)
    sig = np.concatenate([note, np.zeros(1500 * B, np.float32), note]) if gap else note
    s0 = len(sig) - len(note)
    o = _run(rec, sig, late)
    on, st = o[max(s0 - 1, 0):s0 + 16 * B], o[s0 + 40 * B:s0 + 60 * B]
    return (float(np.abs(np.diff(on)).max() / np.abs(np.diff(st)).max()),
            float(np.abs(on).max() / np.abs(st).max()))


CASES = [("swap amount 1", bytes([D.TAPE | D.FZ_AUTO_BIT, 127, 1, *SWAP_KNOBS]), True),
         ("swap amount 64", bytes([D.TAPE | D.FZ_AUTO_BIT, 127, 64, *SWAP_KNOBS]), True),
         ("swap amount 127", bytes([D.TAPE | D.FZ_AUTO_BIT, 127, 127, *SWAP_KNOBS]), True),
         ("INSERT AUTO on", bytes([D.TAPE | D.FZ_AUTO_BIT, 100, 90, 30, 20, 25, 50, 10]), True),
         ("INSERT AUTO off", bytes([D.TAPE, 127, 127, 30, 20, 25, 50, 10]), False)]


@pytest.mark.parametrize("name,rec,auto", CASES, ids=[c[0] for c in CASES])
@pytest.mark.parametrize("gap", (False, True), ids=("fresh", "after 1 s"))
def test_tape_note_start_has_no_click(name, rec, auto, gap):
    step, peak = _onset(rec, gap, late=False)
    assert step <= BOUND and peak <= BOUND, (name, step, peak)


@pytest.mark.parametrize("name,rec,auto", [c for c in CASES if c[2]], ids=[c[0] for c in CASES if c[2]])
def test_control_old_measure_clicks(name, rec, auto):
    step, peak = _onset(rec, False, late=True)
    assert step > 10 * BOUND and peak > 10 * BOUND, (name, step, peak)
