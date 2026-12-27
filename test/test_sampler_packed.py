"""dnfw.sampler.packed: the reader's packed loops alone (whole blocks: test_sampler_fast, test_sampler_pair)."""

from __future__ import annotations

import math
import random

import pytest

from dnfw.perc import mf
from dnfw.perc.dsl import Prog, bits, f32, flt
from dnfw.sampler import fastread as FR
from dnfw.sampler import packed as PK
from dnfw.sampler import pair as PR

ULP, TABLE, TAPS, OUT, W, H = 2.0 ** -15, 0x1000, 0x8000, 0xA000, 0xB000, 0xC000
LOOPS = ((PK.TICK, FR.REGS), (PK.TICK, PR.REGS), (PK.DECIM_MONO, FR.REGS), (PK.DECIM_PAIR, PR.REGS))


def _prog() -> Prog:
    return Prog("run")


def _put(p: Prog, at: int, words) -> None:
    for k, x in enumerate(words):
        p.mem.put(at + 4 * k, bits(x))


@pytest.mark.parametrize("loop,regs", LOOPS)
def test_every_line_is_one_the_dsp_has(loop, regs):
    for line in PK.rows(loop, (0, 1), regs):
        assert line, "an empty instruction"
        assert sum(" * F" in part for part in line) <= 1, f"two multiplies: {line}"
        assert sum("DM(" in part for part in line) <= 1, f"two moves: {line}"
        if mf.classify(", ".join(line) + ";"):
            mf.check_line(", ".join(line) + ";")


def test_a_line_the_dsp_has_not_is_refused():
    with pytest.raises(AssertionError):
        PK.issue(_prog(), ("F14 = F0 * F4", "F9 = F2 * F7"))              # one multiplier
    with pytest.raises(AssertionError):
        PK.issue(_prog(), ("F1 = F0 * F4", "F8 = F1 + F12"))              # an add's operand outside F8..F11


def test_a_lone_move_through_m3_has_a_compute_beside_it():
    p = Prog("emit")
    PK.issue(p, ("DM(I3, M3) = F1",))
    PK.issue(p, ("F7 = DM(I0, M4)",))
    text = [ln.strip() for ln in p.lines if "DM(" in ln]
    assert text == ["R2 = PASS R2, DM(I3, M3) = F1;", "F7 = DM(I0, M4);"]


def _floor(x: float) -> float:
    return math.floor(f32(x) * 32768.0) * ULP


@pytest.mark.parametrize("forward", (True, False))
@pytest.mark.parametrize("rate", (0.0, 0.31, 1.0, 1.25, 3.7))
def test_ticks_are_the_plain_arithmetic(forward, rate):
    rng = random.Random(7)
    rows = [[f32(rng.uniform(-0.4, 0.4)) for _ in range(6)] for _ in range(256)]
    frames = [f32(rng.randrange(-32768, 32768) * ULP) for _ in range(300)]
    p = _prog()
    _put(p, TABLE, [c for row in rows for c in row])
    _put(p, TAPS, frames)
    pos, frac, want = (5 if forward else 290), f32(0.4), []
    p.i[0], p.i[3] = TAPS + 4 * pos, OUT
    p.r[10], p.r[14], p.r[8] = bits(frac), bits(f32(rate)), (1 if forward else -1) & 0xFFFFFFFF
    p.r[9], p.r[5], p.r[13] = bits(256.0), 24, TABLE
    p.r[4], p.r[15], p.r[0], p.r[2] = bits(32768.0), -15 & 0xFFFFFFFF, bits(ULP), 64
    PK.ticks(p, FR.REGS)
    for _ in range(64):
        row, total = rows[math.trunc(f32(frac * 256.0))], None
        for k in range(6):
            term = f32(frames[pos - 5 + k] * row[k])
            total = term if total is None else f32(total + term)
        want.append(_floor(total))
        step = f32(frac + f32(rate))
        frac = f32(step - math.trunc(step))
        pos += math.trunc(step) * (1 if forward else -1)
    assert [flt(p.mem.get(OUT + 4 + 4 * k)) for k in range(64)] == want
    assert len(set(want)) == 1 if rate == 0 else min(want) < 0 < max(want)      # (rate 0 holds one value)
    assert (p.i[0], flt(p.r[10])) == (TAPS + 4 * pos, frac) and flt(p.r[1]) == want[-1]


def test_the_floor_takes_the_step_down_only_where_the_cut_went_up():
    """one tap, a coefficient of 1: the tick's floor alone, on both sides of whole steps and at tiny values"""
    for x in (0.0, ULP, -ULP, 0.5 * ULP, -0.5 * ULP, -1.5 * ULP, 2.0 ** -40, -(2.0 ** -40), 0.75, -1.0):
        p = _prog()
        _put(p, TABLE, [0.0] * 5 + [1.0])
        _put(p, TAPS, [0.0] * 5 + [x])
        p.i[0], p.i[3] = TAPS + 20, OUT
        p.r[10], p.r[14], p.r[8], p.r[9], p.r[5], p.r[13] = 0, 0, 1, bits(256.0), 24, TABLE
        p.r[4], p.r[15], p.r[0], p.r[2] = bits(32768.0), -15 & 0xFFFFFFFF, bits(ULP), 1
        PK.ticks(p, FR.REGS)
        assert flt(p.mem.get(OUT + 4)) == _floor(x), x


@pytest.mark.parametrize("seed", (1, 2))
def test_the_decimator_is_the_plain_arithmetic(seed):
    rng = random.Random(seed)
    c, lev = [f32(x) for x in (0.48101, -0.098467, 0.033187, -0.011871)], f32(0.7)
    x = [f32(rng.uniform(-1, 1)) for _ in range(73)]
    h = [f32(rng.uniform(-1, 1)) for _ in range(4)]
    p = _prog()
    _put(p, W, x)
    _put(p, H, h + [0.0] * 32)
    p.i[0], p.i[1], p.i[3], p.m[4] = W, H, OUT, 2
    for r, v in zip((1, 5, 0, 3, 4, 8), (*c, 0.5, lev)):
        p.r[r] = bits(v)
    PK.samples(p, PK.DECIM_MONO, PK.MONO_H1, FR.REGS, cnt=2, n=32)
    want = []
    for k in range(32):
        e4, r3, e3, _r2, e2, _r1, e1, _r0, new = x[2 * k:2 * k + 9]
        h4, h3, h2, h1 = h[k:k + 4]
        y = f32(f32(new * c[3]) + f32(e1 * c[2]))
        y = f32(f32(f32(y + f32(e2 * c[1])) + f32(e3 * c[0])) + e4)
        for a, b in ((h1, c[0]), (h2, c[1]), (h3, c[2]), (h4, c[3])):
            y = f32(y - f32(a * b))
        h.append(y)
        want.append(f32(f32(f32(y + r3) * 0.5) * lev))
    assert [flt(p.mem.get(OUT + 4 * k)) for k in range(32)] == want
    assert [flt(p.mem.get(H + 4 * k)) for k in range(36)] == h


def test_the_packed_edges_are_lines_the_dsp_has():
    for loop in (PK.FRAMES, PK.RAMP, PK.SUM):
        for line in (tuple(PK._address(t, FR.REGS) for t in row) for row in loop):
            assert sum(" * " in part for part in line) <= 1 and sum("DM(" in part for part in line) <= 1, line
            if mf.classify(", ".join(line) + ";"):
                mf.check_line(", ".join(line) + ";")


def test_frames_are_each_int16_over_32768_and_leave_the_word_before():
    rng = random.Random(3)
    raw = [rng.choice((-32768, 32767, 0, -1, rng.randrange(-32768, 32768))) for _ in range(40)]
    p = _prog()
    for k in range(20):
        p.mem.put(TAPS + 4 * k, raw[2 * k] & 0xFFFF | (raw[2 * k + 1] & 0xFFFF) << 16)
    p.mem.put(TAPS + 80, 0xFFFFFFFF)                                       # (read, never written)
    p.mem.put(OUT, 0x12345678)
    p.i[0], p.i[1], p.r[2] = OUT, TAPS, 20
    p.r[5], p.r[6], p.r[7] = 0x10000, 0xFFFF0000, -31 & 0xFFFFFFFF
    PK.frames(p, FR.REGS, cnt=2)
    assert p.mem.get(OUT) == 0x12345678
    assert [flt(p.mem.get(OUT + 4 + 4 * k)) for k in range(40)] == [x / 32768 for x in raw]
    assert OUT + 4 * 41 not in p.mem.w


@pytest.mark.parametrize("_flag,_word,step,clamp,end", FR.RAMPS)
def test_a_ramp_needs_its_clamp_only_after_the_block(_flag, _word, step, clamp, end):
    """each gain of the block is the clamped one's, bit for bit; the last one, for the voice's word, once clamped too"""
    rng = random.Random(5)
    x = [f32(rng.uniform(-1, 1)) for _ in range(33)]
    p = _prog()
    _put(p, OUT, x)
    p.i[0], p.i[3], p.m[4], p.r[2] = OUT, OUT, 1, 16
    p.r[4] = p.r[10] = bits(1.0 - end)
    p.r[13] = bits(f32(step))
    PK.ramp(p, FR.REGS, cnt=2)
    gain, want, to = 1.0 - end, [], {"MAX": max, "MIN": min}[clamp]
    for k in range(32):
        want.append(f32(x[k] * gain))
        gain = to(f32(gain + f32(step)), end)
    assert [flt(p.mem.get(OUT + 4 * k)) for k in range(33)] == [*want, x[32]]
    assert to(flt(p.r[10]), end) == gain == end


def test_a_second_pass_is_added_to_the_first():
    rng = random.Random(6)
    x, y = ([f32(rng.uniform(-1, 1)) for _ in range(33)] for _ in range(2))
    p = _prog()
    _put(p, W, x)
    _put(p, OUT, y)
    p.i[0], p.i[3], p.m[4], p.r[2] = W, OUT, 1, 16
    PK.add(p, FR.REGS, cnt=2)
    assert [flt(p.mem.get(OUT + 4 * k)) for k in range(33)] == [*(f32(a + b) for a, b in zip(x[:32], y)), y[32]]
