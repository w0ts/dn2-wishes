"""Plaits' SNARE DRUM (engine/snare_drum_engine.cc): OUT, the 808 model (drums/analog_snare_drum.h):
five shell modes (band-pass Svfs rung by the trigger pulse) through SoftClip, plus band-passed noise.
Triggered (sustain false), accent 0.8. HARM: snappy; TIMB: the tone (the modes' gains); MORP: the
decay.

The pulse times and the noise envelope's decay stay Plaits' in samples (9 % longer at 44.1 kHz).
AUX (the synthetic snare) is not rendered, but it draws 16 randoms a block from Plaits' one
stmlib::Random after OUT's 16: the voice's generator skips them (rng_skip), so OUT's noise is the
C++'s draw for draw.
"""

from __future__ import annotations

from . import plaits_drumkit as D
from . import plk as K
from ...perc import msched as MS
from ...perc.dsl import Prog, f32

MODEL = "SD"
NENV, NED, LEAK, SNAPPY, MODES, NOISE = 4, 5, 6, 7, 10, 40     # MODES: 5 x [g r h s1 s2 gain]
NU_USED = 45
BIG_USED = 0

PULSE_DECAY = f32(1.0 - f32(1.0 / D.ksr(0.1e-3)))
N_PULSE = int(D.ksr(1.0e-3))
HEIGHT = f32(3.0 + f32(7.0 * f32(K.ACCENT)))
RATIOS = (1.00, 2.00, 3.18, 4.16, 5.62)


def init(p: Prog, L) -> None:
    D.clear(p, L, NU_USED)


def _gain(i: int) -> int:
    return D.u(MODES + 6 * i + 5)


def _fq(p: Prog) -> None:
    """I1 = the filter at R6, R6 on to the next; F8 = tan_fast(f), F9 = 1 + f qk with
    f = min(f0 F4 x ratio F8, 0.499), qk in F9. Clobbers R10-R12, I12."""
    def body():
        p.seti(1, 6)
        p.iconst(12, 24)
        p.iop(6, 12, "+", 6)
        p.fop(10, 4, "*", 8)
        p.fconst(12, 0.499)
        p.fop(10, 10, "MIN", 12)
        p.fop(9, 10, "*", 9)
        K.addk(p, 9, 9, 1.0)
        D.tan_poly(p, 8, 10, 11, D.TAN_FAST)
    p.call("plsd_fq", body)


def _params(p: Prog, L) -> None:
    u = D.u
    K.ld(p, 1, K.S_NOTE)
    D.note_freq(p, 4, 1)                       # F4 f0
    K.par(p, 7, 0)                             # snappy
    K.par(p, 5, 1)                             # tone
    K.par(p, 6, 2)                             # decay
    K.addk(p, 8, 6, -1.0)
    p.fop(8, 6, "*", 8)
    K.addk(p, 8, 8, 1.0)
    p.fop(8, 6, "*", 8)                        # decay_xt
    K.mulk(p, 8, 8, 84.0)
    D.semis(p, 2, 8)
    K.mulk(p, 2, 2, 2000.0)                    # F2 q
    K.mulk(p, 3, 2, 0.25)                      # F3 q / 4
    K.mulk(p, 8, 7, 10.0)
    K.addk(p, 8, 8, 50.0)
    p.fop(8, 6, "*", 8)
    p.fconst(12, 0.0)
    p.fop(8, 12, "-", 8)
    D.semis(p, 9, 8)
    K.mulk(p, 9, 9, 0.0017)
    p.fconst(12, 1.0)
    p.fop(9, 12, "-", 9)
    K.sv(p, u(NED), 9)                         # noise_envelope_decay
    p.fconst(12, 2.0)
    p.fop(8, 12, "-", 7)
    p.fop(8, 7, "*", 8)
    K.mulk(p, 8, 8, 0.1)
    K.sv(p, u(LEAK), 8)                        # exciter_leak
    K.mulk(p, 7, 7, 1.1)
    K.addk(p, 7, 7, -0.05)
    K.clamp(p, 7, 0.0, 1.0)
    K.sv(p, u(SNAPPY), 7)
    # the six filters: the modes at f0 x ratio, Q q (mode 0) or q / 4, the noise's at 16 f0
    D.wbase(p, L, 6, MODES)
    for i, r in enumerate(RATIOS + (16.0,)):
        p.fconst(8, r)
        if i == 0:
            p.fpass(9, 2)
        elif i < 5:
            p.fpass(9, 3)
        else:
            p.fconst(9, 1.5)
        _fq(p)
        D.svfset(p)
    # the modes' gains
    p.fconst(12, f32(0.666667))

    def s808():
        K.mulk(p, 5, 5, 1.5)
        p.fconst(12, 1.0)
        p.fop(8, 12, "-", 5)
        p.fop(8, 8, "*", 8)
        K.mulk(p, 8, 8, 4.5)
        K.addk(p, 8, 8, 1.5)
        K.sv(p, _gain(0), 8)
        p.fop(8, 5, "+", 5)
        K.addk(p, 8, 8, 0.15)
        K.sv(p, _gain(1), 8)
        p.fconst(8, 0.0)
        for i in (2, 3, 4):
            K.sv(p, _gain(i), 8)

    def extra():
        K.addk(p, 5, 5, -0.666667)
        K.mulk(p, 5, 5, 3.0)
        K.mulk(p, 8, 5, 0.5)
        p.fconst(12, 1.5)
        p.fop(8, 12, "-", 8)
        K.sv(p, _gain(0), 8)
        K.mulk(p, 8, 5, 0.7)
        p.fconst(12, 2.15)
        p.fop(8, 12, "-", 8)
        K.sv(p, _gain(1), 8)
        for i in (2, 3, 4):
            K.sv(p, _gain(i), 5)
            if i < 4:
                p.fop(5, 5, "*", 5)
    p.if_(5, "LT", 12, s808, extra)


def _trig(p: Prog) -> None:
    u = D.u
    p.iconst(0, N_PULSE)
    K.sv(p, u(D.P_REM), 0)
    p.fconst(0, HEIGHT)
    K.sv(p, u(D.P_H), 0)
    p.fconst(0, 2.0)
    K.sv(p, u(NENV), 0)


def _mode(p: Prog) -> None:
    """One mode: shell F7 += gain (bp(exc F4) + exc leak F3); the filter at R6, R6 on."""
    p.seti(1, 6)
    p.fpass(8, 4)
    D.svf(p)
    p.fop(11, 4, "*", 3)
    p.fop(10, 10, "+", 11)
    p.ldi(11, 5, 1)
    p.fop(10, 11, "*", 10)
    p.fop(7, 7, "+", 10)
    p.fpass(4, 5)
    p.iconst(12, 24)
    p.iop(6, 12, "+", 6)


def _sample(p: Prog, L) -> None:
    u = D.u
    p.fconst(8, PULSE_DECAY)
    D.pulse(p)                                 # F9 pulse
    p.fconst(3, 0.75)
    D.one_pole(p, 5, D.P_LP, 9, 3)
    p.fop(4, 9, "-", 5)
    K.mulk(p, 6, 9, 0.006)
    p.fop(4, 4, "+", 6)                        # F4 mode 0's excitation
    K.mulk(p, 5, 9, 0.026)                     # F5 the others'
    K.ld(p, 3, u(LEAK))
    p.fconst(7, 0.0)
    D.wbase(p, L, 6, MODES)
    p.loop_r(2, 5, lambda: _mode(p))
    p.fpass(15, 7)
    D.soft(p)
    p.fpass(7, 15)                             # F7 shell
    K.rnd01(p, 8)
    p.fop(8, 8, "+", 8)
    K.addk(p, 8, 8, -1.0)
    p.fconst(12, 0.0)
    p.fop(8, 8, "MAX", 12)
    K.ld(p, 9, u(NENV))
    K.ld(p, 10, u(NED))
    p.fop(9, 9, "*", 10)
    K.sv(p, u(NENV), 9)
    K.ld(p, 10, u(SNAPPY))
    p.fop(9, 9, "*", 10)
    p.fop(9, 9, "+", 9)
    p.fop(8, 8, "*", 9)
    p.seti(1, 6)                               # the noise filter
    D.svf(p)
    K.ld(p, 11, u(SNAPPY))
    p.fconst(12, 1.0)
    p.fop(11, 12, "-", 11)
    p.fop(11, 7, "*", 11)
    p.fop(15, 10, "+", 11)
    p.stpost(4, 15)


# 2026-12-14 (opt16syn, the User: 16 voices on one track): the half mode by mode, not sample by sample, as MDAL's.
# 2026-12-25 (v16-b, 16 voices): the six filters (the five modes, the noise's) two at once, in SIMD (a pair()
# region: one filter on PEx, one on PEy), three passes: mode 0 with the noise filter, modes 1 and 2, modes 3 and 4.
# Pass A, sample by sample: the pulse, its low-pass, the two excitations, each times the leak (the same products
# _mode took), and the noise's input (its draw, its envelope: as _sample, draw for draw), into rows of the render
# scratch (L.XB), each pair's two inputs side by side. Pass B, pair by pair: each filter's coefficients and states in
# its lane's registers through the 16 samples (a hardware loop, its body placed by msched), each sample's two outputs
# (gain x (bp + excitation x leak); the noise's lane: 1.0 x (bp + -0.0) = its bp, the same bits) side by side.
# Pass C, sample by sample: the shell = 0.0 + mode 0 + mode 1 + .. + mode 4 (Plaits' order), SoftClip and the noise
# filter's bp, as before. The same operations on the same operands in the same order: bit for bit.
MODE_MAJOR = True
X0N_ROW, X12_ROW, O34_ROW, O12_ROW, O0N_ROW = 0, 64, 96, 128, 160   # L.XB + 4 x: mode 0's and the noise's inputs
# (4 words a sample: their excitations, their excitations x leak), modes 1-4's (2 words: the excitation, x leak),
# the outputs (2 words a sample each pair: PEx's, PEy's)
SPILL_ROW = 192                                                     # (L.YB) PEy's states after a pair: s1, s2
assert O0N_ROW + 32 == SPILL_ROW and O34_ROW - O12_ROW == -32


def _exc(p: Prog) -> None:
    """Pass A's sample (F7 the leak, F1 the noise envelope's decay, F2 snappy, F11 -0.0, F15 the noise envelope; I0
    mode 0's and the noise's row, I2 modes 1-4's, both on). Clobbers R3-R6, R8-R10, R12-R14, I12."""
    p.fconst(8, PULSE_DECAY)
    D.pulse(p)                                 # F9 pulse
    p.fconst(3, 0.75)
    D.one_pole(p, 5, D.P_LP, 9, 3)
    p.fop(4, 9, "-", 5)
    K.mulk(p, 6, 9, 0.006)
    p.fop(4, 4, "+", 6)                        # F4 mode 0's excitation
    p.fop(6, 4, "*", 7)
    p.sti(2, 0, 6)                             # x leak (mode 0's)
    p.sti(3, 0, 11)                            # (the noise's: -0.0)
    K.mulk(p, 5, 9, 0.026)                     # F5 the others'
    p.fop(6, 5, "*", 7)
    p.sti(1, 2, 6)                             # x leak (the others')
    p.stpost(2, 5, step=2)
    # the noise's input (_sample's, from its draw)
    K.rnd01(p, 8)
    p.fop(8, 8, "+", 8)
    K.addk(p, 8, 8, -1.0)
    p.fconst(12, 0.0)
    p.fop(8, 8, "MAX", 12)
    p.fop(15, 15, "*", 1)                      # the envelope
    p.fop(9, 15, "*", 2)
    p.fop(9, 9, "+", 9)
    p.fop(8, 8, "*", 9)
    p.sti(1, 0, 8)
    p.stpost(0, 4, step=4)


# a pair's sample (pass B), each lane its filter: F0 g, F1 r, F2 h, F3 gain, F4 s1, F15 s2; the inputs and outputs
# through I0..I2 (PAIR_0N: I0 the excitations, two words each, I2 the outputs; PAIR_BC: the excitation and its x leak
# broadcast through I1, I2 the outputs). As svf's body and _mode, operation for operation; bp twice (F7 for the
# multiplier, F11 for the adds: the same sum) so both units take it in multifunction instructions.
def _pair_ops(x, xl, out) -> list:
    return [
        x(8),                                                   # x
        ("mul", "*", ("F13",), ("F1", "F4"), None),             # r s1
        ("alu", "-", ("F9",), ("F8", "F13"), None),             # x - r s1
        ("mul", "*", ("F14",), ("F0", "F4"), None),             # g s1
        ("alu", "-", ("F10",), ("F9", "F14"), None),            # - g s1
        ("alu", "-", ("F5",), ("F10", "F15"), None),            # - s2
        ("mul", "*", ("F6",), ("F2", "F5"), None),              # hp = (..) h
        ("mul", "*", ("F12",), ("F0", "F6"), None),             # g hp
        ("alu", "+", ("F7",), ("F12", "F4"), None),             # bp = g hp + s1 (for the multiplier)
        ("alu", "+", ("F11",), ("F12", "F4"), None),            # bp (for the adds)
        ("alu", "+", ("F4",), ("F12", "F11"), None),            # s1 = g hp + bp
        ("mul", "*", ("F9",), ("F0", "F7"), None),              # g bp
        ("alu", "+", ("F13",), ("F9", "F15"), None),            # lp = g bp + s2
        ("alu", "+", ("F15",), ("F9", "F13"), None),            # s2 = g bp + lp
        xl(14),                                                 # x leak
        ("alu", "+", ("F6",), ("F11", "F14"), None),            # bp + x leak
        ("mul", "*", ("F12",), ("F3", "F6"), None),             # gain (..)
        out(12),
    ]


_PAIR_0N = _pair_ops(lambda d: ("mov", "ld2", (f"F{d}",), (), "I0"), lambda d: ("mov", "ld2", (f"F{d}",), (), "I0"),
                     lambda s: ("mov", "st2", (), (f"F{s}",), "I2"))
_PAIR_BC = _pair_ops(lambda d: ("mov", "ld", (f"F{d}",), (), "I1"), lambda d: ("mov", "ld", (f"F{d}",), (), "I1"),
                     lambda s: ("mov", "st2", (), (f"F{s}",), "I2"))


def _coefs(p: Prog, L, k: int, gain1: bool) -> None:
    """F0 g, F1 r, F2 h, F4 s1, F15 s2, F3 gain (1.0 if GAIN1: the noise's) of the filter at union word K; I1 at it.
    Clobbers R9, R12."""
    D.wbase(p, L, 9, k)
    p.seti(1, 9)
    p.ldi(0, 0, 1)                             # g
    p.ldi(1, 1, 1)                             # r
    p.ldi(2, 2, 1)                             # h
    p.ldi(4, 3, 1)                             # s1
    p.ldi(15, 4, 1)                            # s2
    if gain1:
        p.fconst(3, 1.0)
    else:
        p.ldi(3, 5, 1)                         # gain


def _pair(p: Prog, L, kx: int, ky: int, x_row: int, out_row: int) -> None:
    """One pass B pair: the filter at union word KX on PEx, KY's on PEy (KY the noise's: gain 1.0), the inputs at
    x_row (mode 0's: PAIR_0N; else broadcast: PAIR_BC), the outputs at out_row; then both filters' states back.
    Clobbers R0-R15, I0-I2."""
    noise = ky == NOISE
    _coefs(p, L, ky, noise)
    p.iconst(13, K.HALF)
    p.dup(0, 1, 2, 3, 4, 15, 13)
    _coefs(p, L, kx, False)
    p.iconst(12, L.XB + 4 * out_row)
    p.seti(2, 12)
    p.iconst(12, L.XB + 4 * x_row)
    if noise:
        p.seti(0, 12)
        sp = 2                                 # (I2 ends at the spill row: O0N_ROW + 32)
    else:
        p.seti(1, 12)
        p.iconst(12, L.XB + 4 * SPILL_ROW)
        p.seti(0, 12)
        sp = 0
    ops = _PAIR_0N if noise else _PAIR_BC

    def body():
        p.loop_hw(None, lambda: MS.emit(p, ops), cnt=13)
        p.sti(0, sp, 4)                        # s1: PEx's, PEy's
        p.sti(2, sp, 15)                       # s2
    p.pair(body, keep=(0, 1, 2, 3, 4, 15, 13))
    D.wbase(p, L, 9, kx)
    p.seti(1, 9)
    p.sti(3, 1, 4)
    p.sti(4, 1, 15)
    D.wbase(p, L, 9, ky)
    p.seti(1, 9)
    p.iconst(12, L.XB + 4 * SPILL_ROW)
    p.seti(0, 12)
    p.ldi(4, 1, 0)
    p.ldi(15, 3, 0)
    p.sti(3, 1, 4)
    p.sti(4, 1, 15)


def _modes(p: Prog, L) -> None:
    """Pass B: the six filters, two at once. Clobbers R0-R15, I0-I2."""
    _pair(p, L, MODES, NOISE, X0N_ROW, O0N_ROW)
    _pair(p, L, MODES + 6, MODES + 12, X12_ROW, O12_ROW)
    _pair(p, L, MODES + 18, MODES + 24, X12_ROW, O34_ROW)


def _shell(p: Prog, L) -> None:
    """Pass C's sample (F3 0.0, F2 1 - snappy; I0 mode 0's and the noise's outputs, I2 modes 1 and 2's, modes 3 and
    4's 32 words before, both on): the shell in Plaits' order, then _sample's rest from SoftClip."""
    p.ldpost(5, 0)                             # mode 0's
    p.fop(7, 3, "+", 5)                        # the shell: 0.0 + mode 0
    p.ldi(6, O34_ROW - O12_ROW, 2)             # mode 3's
    p.ldi(8, O34_ROW - O12_ROW + 1, 2)         # mode 4's
    p.ldpost(4, 2)                             # mode 1's
    p.fop(7, 7, "+", 4)
    p.ldpost(5, 2)                             # mode 2's
    p.fop(7, 7, "+", 5)
    p.fop(7, 7, "+", 6)
    p.fop(7, 7, "+", 8)
    p.ldpost(10, 0)                            # the noise filter's bp
    p.fpass(15, 7)
    D.soft(p)
    p.fpass(7, 15)                             # F7 shell
    p.fop(11, 7, "*", 2)
    p.fop(15, 10, "+", 11)
    p.stpost(4, 15)


def _half_mm(p: Prog, L) -> None:
    u = D.u
    p.iconst(0, L.XB + 4 * X0N_ROW)
    p.seti(0, 0)
    p.iconst(0, L.XB + 4 * X12_ROW)
    p.seti(2, 0)
    K.ld(p, 7, u(LEAK))                        # F7 the leak (pass A's products)
    K.ld(p, 1, u(NED))
    K.ld(p, 2, u(SNAPPY))
    p.fconst(11, -0.0)
    K.ld(p, 15, u(NENV))
    p.loop(L.W["n4"], K.HALF, lambda: _exc(p))
    K.sv(p, u(NENV), 15)
    _modes(p, L)
    K.ld(p, 11, u(SNAPPY))
    p.fconst(12, 1.0)
    p.fop(2, 12, "-", 11)                      # 1 - snappy (each sample's before)
    p.fconst(3, 0.0)
    p.iconst(0, L.XB + 4 * O0N_ROW)
    p.seti(0, 0)
    p.iconst(0, L.XB + 4 * O12_ROW)
    p.seti(2, 0)
    p.loop(L.W["n4"], K.HALF, lambda: _shell(p, L))


def half(p: Prog, L) -> None:
    D.on_trig(p, lambda: _trig(p))
    _params(p, L)
    if MODE_MAJOR:
        _half_mm(p, L)
    else:
        p.loop(L.W["n4"], K.HALF, lambda: _sample(p, L))
    D.rng_skip(p, K.HALF)                      # AUX's draws
