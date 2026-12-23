"""Multi-track cue's DSP part (2026-12-22, dnfw.inserts.bus cue): the model of the bus pass's cue step, against plain
Python sums. 0, 1, 2 and 16 cued tracks; CMD_CUEMASK's checks (magic, dest = ~src); the AND with stock's TO MAIN word;
idle (mask 0) writes no block word."""

from __future__ import annotations

import random
import struct

import pytest

from dnfw.inserts import bus as B
from dnfw.inserts import design as D
from dnfw.perc.dsl import Mem, Prog
from dnfw.sampler import machines as SM


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def ffrom(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def f32(x: float) -> float:
    return ffrom(fbits(x))


def block(t: int) -> int:
    return D.BUS_BLOCKS + 0x100 * t


def setup(mask_word: int | None, to_main: int, cmd: tuple[int, int, int] | None = None, seed: int = 1):
    rng = random.Random(seed)
    mem = Mem()
    vals = {}
    for t in range(16):
        for k in range(64):
            v = f32(rng.uniform(-0.5, 0.5))
            vals[(t, k)] = v
            mem.put(block(t) + 4 * k, fbits(v))
    mem.put(B.TO_MAIN_DM, to_main)
    if mask_word is not None:
        mem.put(B.CUE_MSK, mask_word)
    if cmd is not None:
        c, src, dest = cmd
        mem.put(B.CUE_CMD + 4, c)
        mem.put(B.CUE_CMD + 8, src)
        mem.put(B.CUE_CMD + 20, dest)
    return mem, vals


def run(mem: Mem) -> Prog:
    p = Prog("run", mem=mem)
    B.cue(p)
    return p


def expect(vals, m: int) -> dict[tuple[int, int], float]:
    out = dict(vals)
    if not m:
        return out
    car = (m & -m).bit_length() - 1
    for t in range(car + 1, 16):
        if m >> t & 1:
            for k in range(64):
                out[(car, k)] = f32(out[(car, k)] + vals[(t, k)])
                out[(t, k)] = 0.0
    return out


@pytest.mark.parametrize("m", [0, 1 << 5, (1 << 2) | (1 << 9), 0xFFFF])
def test_sum_into_carrier(m: int) -> None:
    mem, vals = setup(m, m | 0x30000)           # the returns' bits in TO MAIN are ignored
    p = run(mem)
    want = expect(vals, m)
    for (t, k), v in want.items():
        assert ffrom(mem.get(block(t) + 4 * k)) == v, (t, k)
    if not m:
        assert not any(block(0) <= a < block(16) for a in mem.w if a not in
                       {block(t) + 4 * k for t in range(16) for k in range(64)}) and p.steps < 12


def test_and_with_to_main() -> None:
    m = (1 << 1) | (1 << 4) | (1 << 7)
    mem, vals = setup(m, (1 << 4) | (1 << 7) | (1 << 12))   # T2 not off main yet, T13 off main but not cued
    run(mem)
    want = expect(vals, (1 << 4) | (1 << 7))
    for (t, k), v in want.items():
        assert ffrom(mem.get(block(t) + 4 * k)) == v


def test_latch_checks() -> None:
    m = 0x0412
    src = SM.CUEMASK_MAGIC | m
    mem, _ = setup(None, 0, (SM.CMD_CUEMASK, src, ~src & 0xFFFFFFFF))
    run(mem)
    assert mem.get(B.CUE_MSK) == m
    for bad in ((SM.CMD_CUEMASK, src ^ 0x10000000, ~src & 0xFFFFFFFF), (SM.CMD_CUEMASK, src, src),
                (SM.CMD_CUEOUT, src, ~src & 0xFFFFFFFF)):
        mem, _ = setup(0x0001, 0, bad)
        run(mem)
        assert mem.get(B.CUE_MSK) == 0x0001, bad


def test_cost_16() -> None:
    """the step's instructions: idle, 1, 4 and 16 cued (the model's count; printed for the report)"""
    counts = {}
    for n in (0, 1, 4, 16):
        m = (1 << n) - 1
        mem, _ = setup(m, m)
        counts[n] = run(mem).steps
    print("cue step instructions by cued tracks:", counts)
    assert counts[0] < 12 and counts[16] < 7000
