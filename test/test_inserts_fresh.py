"""A fresh AUTO instance's first block (2026-12-07, fix5auto; GitHub issue #5: FX 1 / FX 3 swap FUZZ + DIST, "some voices
sound like they are not / differently processed").

AUTO scales the wet by c = T x sqrt(Pin / Pout), Pin and Pout one-pole powers (about 50 ms) of the blocks before. A voice
slot not used for about a second has both at their floor, so its next note's first block got c = T: un-levelled (FUZZ at
amount 64: +24 dB over its dry in the runner; on the DN2 the first 20 ms of a note were at full scale on slow notes and
18 dB lower on fast ones, where the slot still carried the last note's ratio). Now a FUZZ, DIST, FOLD or HARM with AUTO on
whose block has an input power over 4 x its Pin (a note from silence, and one that comes again while the slot still carries
the last note's powers: there the stale ratio of a quiet tail sat 17 dB low) runs once over a copy from zero powers, takes
the block's own means as its powers, and runs for real: c = T x sqrt(Pin / Pout) of that very block (ref.Ref.seed_auto,
program.passes), so fresh and warm first blocks level alike. A block within 4 x its Pin (steady play), AUTO off and silence
are bit for bit as before.
"""

from __future__ import annotations

import numpy as np
import pytest

from dnfw.fdn8.ref import F
from dnfw.inserts import design as D
from dnfw.inserts import program as P
from dnfw.inserts import ref as R

from . import test_inserts as TI

B = D.BLOCK
REC = {"FUZZ": bytes([D.FUZZ | D.FZ_AUTO_BIT, 127, 64, 90, 0, 30, 0, 127]),
       "DIST": bytes([D.DIST, 127, 64, 90, 20, 64, 64, 127]),
       "FOLD": bytes([D.FOLD, 127, 64, 64, 64, 64, 127, 127]),
       "HARM": bytes([D.HARM, 127, 64, 64, 64, 64, 127, 127])}
FIRST_VS_DRY_DB = 6.0        # the first 4 blocks' peak over the dry's: at most (control: FUZZ 13 dB here, 24 dB on the runner)
FRESH_VS_WARM_DB = 8.0       # a fresh slot's first block against a warm slot's: within (control: FUZZ 14 dB here)


def _note(n: int, amp: float = 0.25) -> np.ndarray:
    t = np.arange(n) / 48000.0
    e = np.exp(-3 * t)
    return (amp * np.sin(2 * np.pi * 220 * t) * e + 0.5 * amp * (2 * ((t * 330) % 1.0) - 1) * e).astype(np.float32)


def _db(x) -> float:
    return float(20 * np.log10(max(float(x), 1e-9)))


def _play(rec: bytes, sig: np.ndarray, seed: bool) -> np.ndarray:
    r = R.Ref()
    r.auto_seed = seed
    out = sig.copy()
    for b in range(len(sig) // B):
        buf = sig[b * B:(b + 1) * B].copy()
        r.one(0, 0, rec, buf, 0)
        out[b * B:(b + 1) * B] = buf
    return out


def _first_blocks(rec: bytes, warm: bool, seed: bool, gap: int = 24) -> tuple[float, float, float]:
    """(first 4 blocks' peak over the dry's, dB; the first block's peak, dBFS), the note from silence (fresh) or GAP blocks
    after another note (warm: the powers still carry it)"""
    note = _note(60 * B)
    sig = np.concatenate([note, np.zeros(gap * B, np.float32), note]) if warm else np.concatenate([np.zeros(10 * B, np.float32), note])
    s0 = len(sig) - len(note)
    out = _play(rec, sig, seed)
    return (_db(np.abs(out[s0:s0 + 4 * B]).max()) - _db(np.abs(sig[s0:s0 + 4 * B]).max()),
            _db(np.abs(out[s0:s0 + B]).max()), _db(np.abs(sig[s0:s0 + B]).max()))


@pytest.mark.parametrize("name", REC)
def test_fresh_first_blocks_are_levelled(name):
    over, fresh0, _ = _first_blocks(REC[name], False, True)
    _, warm0, _ = _first_blocks(REC[name], True, True)
    assert over <= FIRST_VS_DRY_DB, (name, over)
    assert abs(fresh0 - warm0) <= FRESH_VS_WARM_DB, (name, fresh0, warm0)


@pytest.mark.parametrize("name", REC)
@pytest.mark.parametrize("gap", (2, 6, 24, 48, 200))
def test_warm_first_blocks_are_levelled_like_fresh(name, gap):
    """a note that comes again while the slot carries the last one's powers (a gap of 1.3 ms to 130 ms): its first 4 blocks
    over the dry within 6 dB, and within 3 dB of a fresh slot's"""
    over_w, _, _ = _first_blocks(REC[name], True, True, gap)
    over_f, _, _ = _first_blocks(REC[name], False, True)
    assert over_w <= FIRST_VS_DRY_DB, (name, gap, over_w)
    assert abs(over_w - over_f) <= 3.0, (name, gap, over_w, over_f)


def test_control_old_first_block_is_unlevelled():
    over, fresh0, _ = _first_blocks(REC["FUZZ"], False, False)
    _, warm0, _ = _first_blocks(REC["FUZZ"], True, False)
    assert over > FIRST_VS_DRY_DB and abs(fresh0 - warm0) > FRESH_VS_WARM_DB, (over, fresh0, warm0)


def test_steady_and_auto_off_are_bit_for_bit_as_before():
    """steady play (powers at the blocks' own level: no block over 4 x its Pin), AUTO off (FUZZ without its bit; K6 0),
    silence: the same words with the seed or without"""
    rnd = np.random.RandomState(4)
    ins = [(rnd.uniform(-0.5, 0.5, B) * (0 if b == 3 else 1)).astype(F) for b in range(6)]
    cases = [(REC["FUZZ"], [F(0.08), F(0.08)]), (REC["DIST"], [F(0.08), F(0.08)]), (REC["FOLD"], [F(0.08), F(0.08)]),
             (REC["HARM"], [F(0.08), F(0.08)]), (bytes([D.FUZZ]) + REC["FUZZ"][1:], [F(0), F(0)]),
             (bytes([D.FOLD, 127, 64, 64, 64, 64, 127, 0]), [F(0), F(0)])]
    for rec, au in cases:
        outs = []
        for seed in (True, False):
            r = R.Ref()
            r.auto_seed = seed
            r.one(0, 0, rec, np.zeros(B, F), 0)                       # (type, track) taken: no restart
            r.au[0] = list(au)
            row = []
            for x in ins:
                buf = x.copy()
                r.one(0, 0, rec, buf, 0)
                row.append(buf)
            outs.append(row)
        assert all(np.array_equal(a, b) for a, b in zip(*outs)), rec


def _poke(m, r, i: int, v: float) -> None:
    m.put(D.AUTO_L2 + 16 * i, TI.fbits(v))
    m.put(D.AUTO_L2 + 16 * i + 4, TI.fbits(v))
    r.au[i] = [F(v), F(v)]


def test_model_is_the_reference_on_fresh_notes():
    """the DSL program's model against the reference, bit for bit: notes from silence (zero powers), a note after the
    powers decayed to under the floor, a loud block over a quiet one (a warm slot's new note), quiet notes (own power under the floor: no extra pass), on INSERT 1 and the swaps;
    the types without AUTO (SUB, GATER, RING) and AUTO off (FUZZ without its bit, FOLD with K6 0) run the pass too and give
    the reference's words; TAPE is left out of it"""
    rnd = np.random.RandomState(9)
    rows = {(2, 0): REC["FUZZ"], (3, 1): REC["DIST"], (4, 2): REC["FOLD"], (5, 3): REC["HARM"], (6, 1): REC["FUZZ"],
            (7, 0): bytes([D.SUB, 127, 100, 85, 59, 0, 0, 0]), (8, 0): bytes([D.GATER, 127, 127, 40, 90, 60, 100, 0]),
            (9, 1): bytes([D.RING, 64, 10, 127, 0, 64, 0, 0]), (10, 0): bytes([D.TAPE | D.FZ_AUTO_BIT, 127, 64, 100, 90, 100, 60, 40]),
            (11, 1): bytes([D.FUZZ, 127, 64, 90, 0, 30, 0, 127]), (12, 2): bytes([D.FOLD, 127, 64, 64, 64, 64, 127, 0])}
    m, r = TI.mem0(), R.Ref()
    for b in range(60):
        par = bytearray(8 * D.RECORDS)
        for (t, j), v in rows.items():
            par[8 * D.rec(t, j):8 * D.rec(t, j) + 8] = v
        if b == 30:                                              # the powers decayed to the floor, a note from there
            for (t, j) in rows:
                _poke(m, r, D.rec(t, j), 1e-9)
        amp = 0.0 if b < 8 or 24 <= b < 30 else (1e-5 if 30 <= b < 33 or b == 50 else (0.01 if 36 <= b < 40 else 0.4))
        bufs = [list((rnd.uniform(-amp, amp, B)).astype(np.float32)) for _ in range(D.TRACKS)]
        want = [[np.float32(x) for x in buf] for buf in bufs]
        r.block(bytes(par), want)
        got = TI.call(m, bytes(par), bufs)
        assert got == [[TI.fbits(x) for x in w] for w in want], f"block {b}"
    # the instances ended on the same powers
    for (t, j) in rows:
        i = D.rec(t, j)
        assert [TI.fval(m.get(D.AUTO_L2 + 16 * i + 4 * k)) for k in (0, 1)] == [r.au[i][0], r.au[i][1]], (t, j)


def test_room():
    """the scratch the extra pass uses is inside L1 block 2's free part"""
    assert P.XBUF + 4 * D.BLOCK <= 0x31B000
