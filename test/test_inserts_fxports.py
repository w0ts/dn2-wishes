"""RECT, FLNG, FILT (types 14..16) and WIDE's AP mode (2026-12-12, fx-ports; docs/design/effects/fx-ports-plan.md): the
DSL programs' models against the references, bit for bit (the SHARC runner's inserts and inspost steps hold the assembled
code to the same references); FILT at 64 the dry bit for bit; type 16 sent as field 0 = 16; the swaps' levels."""

from __future__ import annotations

import math
import random

import numpy as np

from dnfw.inserts import design as D
from dnfw.inserts import post as Q
from dnfw.inserts import postref as QR
from dnfw.inserts import ref as R
from dnfw.perc import guard as G
from dnfw.perc.dsl import Mem

from test_inserts import call, fbits, mem0, par_of


def f0(typ: int) -> int:
    return D.field0_of(typ)


def test_type_16_is_sent_as_field_0_16_and_read_back():
    assert (D.RECT, D.FLNG, D.FILT) == (14, 15, 16) and D.NAMES[14:] == ("RECT", "FLNG", "FILT")
    assert f0(D.FILT) == 16 and D.type_of(16) == D.FILT and D.type_of(D.FLNG) == D.FLNG
    for t in range(D.FILT + 1):
        assert D.type_of(f0(t)) == t
    assert D.type_of(D.FUZZ | D.FZ_AUTO_BIT) == D.FUZZ          # a nibble's own bits stay its own
    assert all(t in D.BUILT for t in (D.RECT, D.FLNG, D.FILT))


def _script(rows_at, blocks: int, seed: int, slot: int = 0):
    rnd = random.Random(seed)
    out = []
    rows: dict = {}
    for b in range(blocks):
        rows.update(rows_at.get(b, {}))
        loud = 3.0 if 20 <= b < 23 else 0.6
        bufs = [[rnd.uniform(-loud, loud) * (0.0 if 60 <= b < 66 else 1.0) for _ in range(32)] for _ in range(D.TRACKS)]
        par = par_of(rows) if slot == 0 else _par_slot(rows, slot)
        out.append((par, bufs))
    return out


def _par_slot(rows: dict, j: int) -> bytes:
    b = bytearray(8 * D.RECORDS)
    for t, v in rows.items():
        b[8 * (4 * t + j):8 * (4 * t + j) + 8] = bytes(v)
    return bytes(b)


def _check(script, touched) -> int:
    m, r = mem0(), R.Ref()
    changed = 0
    for b, (par, bufs) in enumerate(script):
        want = [[np.float32(x) for x in buf] for buf in bufs]
        r.block(par, want)
        got = call(m, par, bufs)
        assert got == [[fbits(x) for x in w] for w in want], f"block {b}"
        changed += sum(1 for t in touched for j in range(32) if got[t][j] != fbits(np.float32(bufs[t][j])))
    return changed


RECT_ROWS = {0: {1: [D.RECT, 127, 127, 19, 90, 64, 64, 0], 2: [D.RECT, 127, 64, 60, 30, 20, 100, 127],
                 3: [D.RECT, 90, 0, 127, 127, 127, 0, 0], 4: [D.FUZZ, 127, 90, 70, 20, 40, 0, 100],
                 5: [D.DIST, 127, 64, 90, 64, 64, 64, 127]},
             40: {1: [D.RECT, 127, 30, 100, 64, 64, 64, 127]},
             70: {3: [D.DIST, 90, 0, 127, 127, 127, 0, 0]}, 80: {3: [D.RECT, 90, 0, 127, 127, 127, 0, 0]}}

FLNG_ROWS = {0: {1: [D.FLNG, 127, 127, 127, 45, 64, 0, 0], 2: [D.FLNG, 100, 30, 10, 127, 127, 0, 0],
                 3: [D.FLNG, 127, 127, 0, 0, 0, 0, 0], 6: [D.TAPE, 127, 80, 100, 90, 100, 60, 40]},
             30: {1: [D.FLNG, 127, 60, 127, 100, 20, 0, 0]},
             50: {6: [D.FLNG, 127, 127, 127, 45, 64, 0, 0]},         # TAPE -> FLNG on one instance: its ring cleared
             75: {2: [D.TAPE, 127, 80, 100, 90, 100, 60, 40]}, 85: {2: [D.FLNG, 100, 30, 10, 127, 127, 0, 0]}}


def _filt(k1: int, reso: int = 36, mix: int = 127) -> list:
    return [f0(D.FILT), mix, k1, reso, 0, 0, 0, 0]


FILT_ROWS = {0: {1: _filt(64), 2: _filt(10), 3: _filt(120, 127), 4: _filt(0, 0), 5: _filt(64, 36, 64)},
             10: {1: _filt(30)},                                   # off -> LP: from open, seeded
             25: {1: _filt(100)},                                  # LP -> HP across 64: from open
             40: {1: _filt(64)},                                   # back: glides open, then off (the dry)
             45: {2: _filt(64)}, 90: {2: _filt(20, 90)}}


def test_rect_model_is_the_reference_and_fuzz_dist_stay():
    assert _check(_script(RECT_ROWS, 100, 5), (1, 2, 3)) > 2000


def test_rect_in_a_swap_record_is_the_reference():
    assert _check(_script(RECT_ROWS, 60, 6, slot=2), (1, 2, 3)) > 1000


def test_flng_model_is_the_reference():
    assert _check(_script(FLNG_ROWS, 100, 7), (1, 2, 3, 6)) > 2000


def test_flng_in_a_swap_record_is_the_reference():
    assert _check(_script(FLNG_ROWS, 60, 8, slot=1), (1, 2, 3, 6)) > 1000


def test_filt_model_is_the_reference():
    assert _check(_script(FILT_ROWS, 110, 9), (1, 2, 3, 4)) > 2000


def test_filt_in_a_swap_record_is_the_reference():
    assert _check(_script(FILT_ROWS, 60, 10, slot=3), (1, 2, 3, 4)) > 1000


def test_filt_at_64_is_the_dry_bit_for_bit_and_after_it_glides_back():
    m, r = mem0(), R.Ref()
    rows = {1: _filt(64)}
    back = None
    for b, (par, bufs) in enumerate(_script({0: rows, 10: {1: _filt(20)}, 30: {1: _filt(64)}}, 90, 11)):
        want = [[np.float32(x) for x in buf] for buf in bufs]
        r.block(par, want)
        got = call(m, par, bufs)
        dry = [fbits(np.float32(x)) for x in bufs[1]]
        if b < 10:
            assert got[1] == dry, b
        if b >= 30 and got[1] == dry and back is None:
            back = b
        if back is not None:
            assert got[1] == dry, b                 # off once open: the dry from then on
    assert back is not None and back - 30 <= math.ceil(64 * D.FT_IDX_K / D.FT_GLIDE) + 1


def _prow(typ, *k):
    v = [typ] + list(k)
    return bytes(v + [0] * (8 - len(v)))


def test_wide_ap_model_is_the_reference_and_a_mode_switch_starts_fresh():
    from test_inserts_post import call as pcall
    from test_inserts_post import expand
    rnd = random.Random(12)
    m, r = Mem(), QR.PostRef()
    route = list(range(16))
    rows = {1: _prow(D.WIDE, 127, 100, 64, 30, 64, 127, 0), 2: _prow(D.WIDE, 100, 127, 20, 64, 30, 0, 0)}
    changed = 0
    for b in range(90):
        if b == 30:
            rows[2] = _prow(D.WIDE, 100, 127, 20, 64, 30, 127, 0)   # HAAS -> AP
        if b == 60:
            rows[1] = _prow(D.WIDE, 127, 100, 64, 30, 64, 0, 0)     # AP -> HAAS
        par = bytearray(128)
        for t, v in rows.items():
            par[8 * t:8 * t + 8] = v
        left = [[rnd.uniform(-0.5, 0.5) for _ in range(32)] for _ in range(16)]
        right = [[x * 0.5 + rnd.uniform(-0.2, 0.2) for x in row] for row in left]
        wl = [[np.float32(x) for x in row] for row in left]
        wr = [[np.float32(x) for x in row] for row in right]
        blocks = 1000 + 7 * b
        r.block(expand(bytes(par)), wl, wr, route, blocks)
        m.put(G.BLOCKS, blocks)
        lo, ro, _ = pcall(m, bytes(par), left, right, route)
        for t in (1, 2):
            assert lo[t] == [fbits(x) for x in wl[t]] and ro[t] == [fbits(x) for x in wr[t]], (b, t)
            changed += sum(1 for j in range(32) if lo[t][j] != fbits(np.float32(left[t][j])))
    assert changed > 2000


def test_wide_ap_coefficient_sweeps_as_optimists():
    cs = [float(QR.ap_coef(b)) for b in range(0, 2 ** 32 // (D.BLOCK * D.WD_AP_INC), 97)]
    tab = D.wd_ap_table()
    assert min(cs) >= tab[0] - 1e-6 and max(cs) <= tab[16] + 1e-6
    assert min(cs) < tab[1] and max(cs) > tab[15]                  # the whole quarter, both ends
    period = 2 ** 32 / (D.BLOCK * D.WD_AP_INC) * D.BLOCK / D.FS
    assert abs(1 / period - D.WD_AP_HZ) < 0.002


def test_the_post_claim_holds_the_ap_table():
    import struct
    from dnfw.inserts import paragain as PG
    sb = Q.state_bytes()
    n = len(Q.WD_WORDS)
    at = Q.WD_TAB - Q.STATE                     # (2026-12-22) then the PARA gain area (inserts.paragain) after it
    assert struct.unpack(f"<{n}f", sb[at:at + 4 * n]) == tuple(np.float32(x) for x in Q.WD_WORDS)
    assert sb[at + 4 * n:] == PG.state_bytes() and Q.STATE + at + 4 * n == PG.AREA
    assert Q.STATE + len(sb) <= 0x2E4050 and Q.STATE == D.PRE_CLAIM_END


# -- the swaps' levels (docs/design/effects/inserts.md "FX 1/3's swaps"): a -12 dBFS saw (220 Hz, band-limited 100 Hz ..
# 8 kHz), output minus input at knob 1 / 64 / 127, through the reference, the swap's record as ins.c swap_fields sends it

def _saw(n: int) -> np.ndarray:
    t = np.arange(n) / D.FS
    x = sum(np.sin(2 * np.pi * 220 * k * t) / k for k in range(1, int(8000 / 220) + 1))
    x = x / np.max(np.abs(x)) * 10 ** (-12 / 20)
    return x.astype(np.float32)


def swap_rec(typ: int, amt: int) -> list:
    if typ == D.RECT:
        return [typ, 127 if amt else 0, amt, 19, 90, 64, 64, 127]
    if typ == D.FLNG:
        return [typ, 127 if amt else 0, amt, 127, 45, 64, 0, 0]
    return [f0(D.FILT), 127, amt, 36, 0, 0, 0, 0]


def swap_level_db(typ: int, amt: int, blocks: int = 900, last: int = 300) -> float:
    """the output's power over the input's in the LAST blocks (AUTO's powers settled: its one-pole, 75 blocks, from the
    first block's seed)"""
    r = R.Ref()
    x = _saw(D.BLOCK * blocks)
    par = _par_slot({0: swap_rec(typ, amt)}, 1)
    si = so = 0.0
    for b in range(blocks):
        buf = [np.float32(v) for v in x[D.BLOCK * b:D.BLOCK * (b + 1)]]
        bufs = [list(buf)] + [[np.float32(0)] * D.BLOCK for _ in range(D.TRACKS - 1)]
        r.block(par, bufs)
        if b >= blocks - last:
            si += float(np.sum(np.square(np.array(buf, np.float64))))
            so += float(np.sum(np.square(np.array(bufs[0], np.float64))))
    return 10 * math.log10(so / si)


def test_rect_swap_sits_at_unity():
    for amt in (1, 64, 127):
        assert abs(swap_level_db(D.RECT, amt)) < 0.5, amt


def test_filt_swap_is_0_db_at_64_and_cuts_away_from_it():
    assert swap_level_db(D.FILT, 64) == 0.0
    assert swap_level_db(D.FILT, 1) < -3 and swap_level_db(D.FILT, 127) < -3
