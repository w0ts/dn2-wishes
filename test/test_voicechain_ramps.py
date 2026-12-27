# SPDX-License-Identifier: AGPL-3.0-or-later
"""The packed ramps after the amp (dnfw.voicechain.ramps): two samples at once give stock's gains, each made by stock's own adds."""

from __future__ import annotations

import re
import struct

import pytest

from dnfw.perc import mf
from dnfw.perc.dsl import Prog
from dnfw.voicechain import design as D, driver, ramps as RA


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def stock(x: list[float], gain: float, step: float) -> list[float]:
    out = []
    for v in x:
        out.append(f32(gain * v))
        gain = f32(gain + step)
    return out


def play(lines: list[str], regs: dict[str, tuple[float, float]], mem: dict[str, list[float]]) -> dict[str, list[float]]:
    """LINES in dual-data mode: an instruction's reads are all before its writes; an index register is its own memory, a pair a step"""
    regs = dict(regs)
    at = dict.fromkeys(mem, 0)
    out: dict[str, list[float]] = {i: [] for i in mem}
    for line in lines:
        now: dict[str, tuple[float, float]] = {}
        for part in re.split(r", (?![^(]*\))", line.strip().rstrip(";")):
            if got := re.fullmatch(r"R(\d+) = DM\((I\d), M4\)", part):
                k = at[got[2]]
                pair = (mem[got[2]] + [0.0] * 4)[k:k + 2]
                now[got[1]], at[got[2]] = (pair[0], pair[1]), k + 2
            elif got := re.fullmatch(r"DM\((I\d), M4\) = R(\d+)", part):
                out[got[1]] += regs[got[2]]
            elif got := re.fullmatch(r"F(\d+) = F(\d+) ([+*]) F(\d+)", part):
                a, b = regs[got[2]], regs[got[4]]
                both = [f32(p + q if got[3] == "+" else p * q) for p, q in zip(a, b, strict=True)]
                now[got[1]] = both[0], both[1]
            else:
                assert part == "R15 = DM(0, I0)", part
        regs |= now
    return out


X = [f32(0.37 * k - 5.1) for k in range(D.BLOCK)]
LEFT, RIGHT = (f32(0.7), f32(-0.0123)), (f32(0.1), f32(0.00917))


def pan_lines(loop: tuple[str, ...]) -> list[str]:
    first = ["R4 = DM(I0, M4);", RA.PAN[0].split(",")[0] + ";", *RA.PAN[1:]]
    return [*first, *loop * (RA.PAIRS - 1), "DM(I3, M4) = R11;"]


def panned(loop: tuple[str, ...]) -> tuple[list[float], list[float]]:
    def pair(gain: float, step: float) -> tuple[float, float]:
        return gain, f32(gain + step)
    regs = {"1": pair(*LEFT), "2": pair(*RIGHT), "12": (LEFT[1],) * 2, "13": (RIGHT[1],) * 2, "9": (0.0, 0.0)}
    out = play(pan_lines(loop), regs, {"I0": X, "I2": [], "I3": []})
    return out["I2"], out["I3"]


def test_the_pan_is_stocks():
    assert panned(RA.PAN) == (stock(X, *LEFT), stock(X, *RIGHT))


def test_a_step_of_two_would_not_be_stocks():
    """why each unit adds the step twice: 2 d at once rounds otherwise"""
    gain, step = LEFT
    twice = [gain := f32(gain + f32(2 * step)) for _ in range(RA.PAIRS)]
    once = LEFT[0]
    seq = []
    for _ in range(RA.PAIRS):
        once = f32(f32(once + step) + step)
        seq.append(once)
    assert twice != seq


@pytest.mark.parametrize("line", RA.PAN)
def test_it_is_code_a_build_may_carry(line):
    assert "DM(" in line, "the last eleven instructions of a loop are long ones"
    if mf.classify(line):
        mf.check_line(line)


def test_only_a_chain_that_asks_has_it():
    at = D.Right(mask=0x2DE000, lanes=0x200B6000 + D.VOICES * D.LANE_BYTES, memory=0x2DF000, blocks=0x2DE100, rings=0x84800000,
                 work=0x2DE900, match=0x2DEB00)
    assert "wr_vp" not in driver.program(0x200B6000) and "wr_vp" not in driver.program(0x200B6000, at)
    assert "wr_vp.:" in driver.program(0x200B6000, at, pan=True)


def test_a_ramp_is_stocks():
    p = Prog("emit", prefix="t")
    RA.ramp(p)
    code = [ln.split("//")[0].strip() for ln in p.lines]
    code = [ln for ln in code if ln and not ln.startswith((".", "wr_"))]
    on, off = code.index(RA.SIMD_ON[0]), code.index(RA.SIMD_OFF[0])
    inside = code[on + 2:off]
    k = next(i for i, ln in enumerate(inside) if ln.startswith("LCNTR"))
    head, loop, end = inside[:k], inside[k + 1:k + 3], inside[k + 3:]
    regs = {"0": (LEFT[0], f32(sum(LEFT))), "12": (LEFT[1],) * 2}
    out = play([*[ln for ln in head if not ln.startswith("R10")], *loop * (RA.PAIRS - 1), *end], regs, {"I4": X, "I2": []})
    assert out["I2"] == stock(X, *LEFT)


@pytest.mark.parametrize("make", [RA.pan, RA.ramp])
def test_the_loops_count_is_not_written_over(make):
    """between `R = 15` and the loop that counts in it nothing else writes the register (the pan's first turn did)"""
    p = Prog("emit", prefix="t")
    make(p)
    code = [ln.split("//")[0].strip() for ln in p.lines]
    at = next(i for i, ln in enumerate(code) if ln.startswith("LCNTR"))
    got = re.match(r"LCNTR = R(\d+)", code[at])
    assert got
    written = [i for i, ln in enumerate(code[:at]) if re.search(rf"\b[RF]{got[1]} = ", ln)]
    assert written and code[written[-1]] == f"R{got[1]} = {RA.PAIRS - 1:#x};"
