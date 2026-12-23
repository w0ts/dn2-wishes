"""RECT, FLNG, FILT and WIDE AP's references held to Optimist's own C (2026-12-12, fx-ports): test/data/fxports_golden.npz,
written by scripts/gen_fxports_golden.py (Optimist's functions compiled on the host, 44.1 kHz, its integers). The
references run at 44.1 kHz for this (design's rate constants set to Optimist's: the delay in samples, the rates as its
phase steps, the DC blocker's and the glide's steps a block); they differ from it by its fixed point and by design
(the sweep's delay moved a block at a time, not a sample; FILT's exact tan, not its table), within the bounds below."""

from __future__ import annotations

import math
import pathlib

import numpy as np
import pytest

from dnfw.fdn8.ref import F
from dnfw.inserts import design as D
from dnfw.inserts import postref as QR
from dnfw.inserts import ref as R

ROOT = pathlib.Path(__file__).resolve().parent.parent
G = np.load(ROOT / "test" / "data" / "fxports_golden.npz")
FL_SH, FILT_SH, WD_SH, WD_BLOCK0, WD_INC, FL_INC, FL_PH0 = (int(x) for x in G["consts"])


def snr_db(want: np.ndarray, got: np.ndarray) -> float:
    e = np.sum(np.square(want - got))
    return math.inf if e == 0 else 10 * math.log10(np.sum(np.square(want)) / e)


def _flng(fbk_q15: int, monkeypatch) -> tuple[np.ndarray, np.ndarray]:
    monkeypatch.setattr(D, "FL_D_MIN", 11.0)
    monkeypatch.setattr(D, "FL_D_SPAN", 209.0)
    monkeypatch.setattr(D, "FL_DC_K", 1 / 512)
    monkeypatch.setattr(D, "FL_FB_MAX", fbk_q15 / 32768)
    monkeypatch.setattr(D, "LOG2_FL_SPAN", 0.0)            # RATE: exactly Optimist's phase step a block
    monkeypatch.setattr(D, "PH_PER_HZ", 1.0)
    monkeypatch.setattr(D, "FL_RATE_LO", 32 * FL_INC + 0.25)
    scale = float(32768 << FL_SH)
    x = G["fl_in"] / scale
    r = R.Ref()
    s = [FL_PH0, 0, F(0), F(0), 0, 0, 0, 0]
    p = [F(1.0), F(1.0), F(1.0), F(1.0), F(1.0), F(0), F(0)]       # MIX, DPTH, DLY, RATE (exp2(0)), FDBK
    out = np.empty_like(x, dtype=np.float32)
    for b in range(len(x) // 32):
        buf = [F(v) for v in x[32 * b:32 * b + 32]]
        r.flng(0, s, p, buf)
        out[32 * b:32 * b + 32] = buf
    return G[f"fl_out_{fbk_q15}"] / scale, out


@pytest.mark.parametrize("fbk", [0, 14144])
def test_flng_follows_optimists_flanger(fbk, monkeypatch):
    want, got = _flng(fbk, monkeypatch)
    skip = 32 * 4                                          # (Optimist's line starts empty as ours)
    assert snr_db(want[skip:], got[skip:]) > 40, snr_db(want[skip:], got[skip:])


def _filt(reso_raw: int, monkeypatch) -> tuple[np.ndarray, np.ndarray]:
    monkeypatch.setattr(D, "FT_GLIDE", 1.5)
    monkeypatch.setattr(D, "FT_PH_PER_HZ", 2 ** 31 / 44100)
    scale = float(32768 << FILT_SH)
    x = G["ft_in"] / scale
    knobs = G["ft_knobs"]
    r = R.Ref()
    s = [F(0)] * D.STATE_WORDS
    reso = F((reso_raw - D.FT_RESO_LO) / D.FT_RESO_SPAN)
    out = np.empty_like(x, dtype=np.float32)
    for b in range(len(x) // 32):
        buf = [F(v) for v in x[32 * b:32 * b + 32]]
        r.filt(s, [F(1.0), F(int(knobs[b]) + 64) * F(1 / 127), reso], buf)
        out[32 * b:32 * b + 32] = buf
    return G[f"ft_out_{reso_raw}"] / scale, out


@pytest.mark.parametrize("reso", [40, 60])
def test_filt_follows_optimists_dj_filter(reso, monkeypatch):
    want, got = _filt(reso, monkeypatch)
    knobs = G["ft_knobs"]
    off = np.repeat(knobs == 0, 32)
    assert np.array_equal(got[:320], np.float32(G["ft_in"][:320] / float(32768 << FILT_SH)))   # off: the dry
    for v in (-34, 36):                                    # LP, HP: each run as a whole (the glide in)
        sel = np.repeat(knobs == v, 32)
        assert snr_db(want[sel], got[sel]) > 30, (v, snr_db(want[sel], got[sel]))
    tail = off & (np.arange(len(off)) > 32 * 150)          # back at 0: open, then off: the dry in both
    assert np.allclose(want[tail], got[tail], atol=2.0 / (32768 << FILT_SH) * 8)


def test_wide_ap_follows_optimists_difference(monkeypatch):
    monkeypatch.setattr(D, "WD_AP_INC", WD_INC)
    monkeypatch.setattr(QR, "WD_TAB", np.array(D.wd_ap_table(44100), F))
    scale = float(32768 << WD_SH)
    x = G["wd_in"] / scale
    want = G["wd_d"] / scale
    ap = [F(0)] * 4
    got = np.empty_like(x, dtype=np.float32)
    for b in range(len(x) // 32):
        c = QR.ap_coef(WD_BLOCK0 + b)
        for j in range(32):
            m = F(x[32 * b + j])
            got[32 * b + j] = QR.PostRef.ap4(c, ap, m) - m
    skip = 32 * 8                                          # (Optimist's share ramps in over 128 samples)
    assert snr_db(want[skip:], got[skip:]) > 50, snr_db(want[skip:], got[skip:])


def test_rect_blend_is_optimists():
    # Optimist's RECT: u + r (|u| - u) / 2, r = min(a, 64) / 32 (0 .. 2); ours max(u, c u), c = 1 - r: the same line
    us = np.arange(-32767, 32768, 127)
    for a in range(65):
        rr = min(a, 64) / 32
        c = F(1.0 - rr)
        ours = np.array([max(F(u), c * F(u)) for u in us], np.float64)
        assert np.max(np.abs(ours - G["rect"][a])) <= 1.0, a     # (its integer rounding)


def test_rect_at_127_is_the_octave_up_without_dc():
    # the chain in shape: a sine through RECT 127 (the full wave) comes out at twice its frequency, its mean blocked
    r = R.Ref()
    f = 187.5                                              # (256 samples a period at 48 kHz)
    n = 32 * 400
    x = (0.3 * np.sin(2 * np.pi * f * np.arange(n) / D.FS)).astype(np.float32)
    s = [F(0)] * D.STATE_WORDS
    p = [F(1.0), F(1.0), F(19) * F(1 / 127), F(127) * F(1 / 127), F(0), F(64) * F(1 / 127), F(0)]   # LOW 0: 20 Hz
    r.k, r.fz_auto = 0, False
    out = np.empty(n, np.float32)
    for b in range(n // 32):
        buf = [F(v) for v in x[32 * b:32 * b + 32]]
        r.rect(s, p, buf)
        out[32 * b:32 * b + 32] = buf
    tail = out[n // 2:].astype(np.float64)
    spec = np.abs(np.fft.rfft(tail * np.hanning(len(tail))))
    k1 = round(f * len(tail) / D.FS)
    assert spec[2 * k1] > 2 * spec[k1]                     # 2 f over f (the low band, below 20 Hz, comes back dry and
    #                                                        the band's edge leaves some f: 7.8 dB measured)
    assert abs(np.mean(tail)) < 0.01 * np.sqrt(np.mean(tail ** 2))
