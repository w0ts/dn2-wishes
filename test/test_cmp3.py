# SPDX-License-Identifier: GPL-3.0-or-later
"""CMP3 (dnfw.cmp3): the DSL program's run mode against the reference, bit for bit, block after block; the crossover's
bands sum to an allpass (flat); RAT 0 leaves every band's gain at exactly 1; with no MAGIC the program goes to the
stock compressor and touches nothing but its `fresh` word. Tables: stand-ins with the stock laws' shapes (the SHARC
runner, scripts/sharc_cmp3_step.py, reads stock 1.12's own)."""

from __future__ import annotations

import math
import random
import struct

import numpy as np
import pytest

from dnfw.cmp3 import design as D
from dnfw.cmp3 import program as PR
from dnfw.cmp3 import ref as R
from dnfw.perc.dsl import Mem

N = D.BLOCK
IN_L, IN_R, SC_L, SC_R, OUT_L, OUT_R = (0x2E0000 + 0x100 * k for k in range(6))
PTRS_IN, PTRS_OUT = 0x2E0800, 0x2E0820


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def tables() -> dict[int, int]:
    """the stock table block's shapes: 1/r, the one-poles' coefficients over their ms ranges, MIX, SCF 64"""
    t = {D.TAB + 4 * k: 0 for k in range(D.TAB_WORDS)}
    for k, r in enumerate((1.5, 2, 3, 4, 6, 8, 16, 20)):
        t[D.TAB_RINV + 4 * k] = fbits(1.0 / r)
    for k in range(128):
        atk = 0.1 * 1000.0 ** (k / 127.0)
        rel = 10.0 * 200.0 ** (k / 127.0)
        t[D.TAB_ATK + 4 * k] = fbits(math.exp(-1.0 / (atk * 1e-3 * 1500.0)))
        t[D.TAB_REL + 4 * k] = fbits(math.exp(-1.0 / (rel * 1e-3 * 48000.0)))
        t[D.TAB_MIX + 4 * k] = fbits((k / 127.0) ** 2)
        t[D.TAB_SCF + 4 * k] = fbits(-0.9973854 if k == 64 else -0.5)
    return t


def memory(tab: dict[int, int], par: dict[int, int], state: dict[int, int], xl, xr, kl=None, kr=None,
           blocks: int | None = None, gen: int | None = None) -> Mem:
    """BLOCKS: block_count.asm's count (none: 0); GEN: PAR sent as the ColdFire does, in the READY page under that change
    word (none: PAR put in place, the READY page empty)"""
    m = Mem()
    if gen is not None:
        par = D.ready_words(par, gen)
    if blocks is not None:
        m.put(D.BLOCKS, blocks)
    for src in (tab, par, state):
        for a, v in src.items():
            m.put(a, v)
    io = 0x2E0900
    m.put(io, N)
    m.put(io + 4, PTRS_IN)
    m.put(io + 0xC, PTRS_OUT)
    for k, a in enumerate((IN_L, IN_R, SC_L if kl is not None else IN_L, SC_R if kr is not None else IN_R)):
        m.put(PTRS_IN + 4 * k, a)
    m.put(PTRS_OUT, OUT_L)
    m.put(PTRS_OUT + 4, OUT_R)
    for base, xs in ((IN_L, xl), (IN_R, xr), (SC_L, kl), (SC_R, kr)):
        for k, v in enumerate(xs or ()):
            m.put(base + 4 * k, fbits(v))
    m.put(0, io)                       # (R12's value, read back below)
    return m


def run_dsl(m: Mem) -> tuple[str, list[int], list[int]]:
    how, _ = PR.run(m, regs={12: m.get(0)})
    return how, [m.get(OUT_L + 4 * k) for k in range(N)], [m.get(OUT_R + 4 * k) for k in range(N)]


def state_of(m: Mem) -> dict[int, int]:
    return {a: m.get(a) for a in (*D.P.values(), *D.state_addrs())}    # (the parameter block stays in L1 too)


def signal(rng: random.Random, n: int, amp: float) -> list[float]:
    return [amp * (rng.random() * 2 - 1) * (1 + math.sin(k / 40.0)) / 2 for k in range(n)]


@pytest.mark.parametrize("seed,knobs,key", [
    (1, {}, False),
    (2, {"thr0": 20, "thr1": 50, "thr2": 90, "rat0": 8, "rat1": 4, "rat2": 1, "mup1": 64, "mix2": 60}, False),
    (3, {"xlo": 0, "xhi": 127, "atk0": 0, "rel0": 0, "atk2": 127, "rel2": 127, "rat0": 0}, True),
    (4, {"xlo": 127, "xhi": 0, "mix0": 0, "mix1": 127, "mup2": 127, "rat2": 8, "thr2": 0, "scf": 20}, False),
    (5, {"scf": 127, "thr0": 40}, True),
])
def test_program_matches_ref(seed: int, knobs: dict[str, int], key: bool) -> None:
    rng = random.Random(seed)
    tab = tables()
    ref = R.Ref(tab)
    state = PR.init_words()
    for blk in range(6):
        if blk == 3:                    # the knobs move mid-run: the glides and the MIX one-poles
            knobs = {**knobs, "xlo": rng.randrange(128), "mix0": rng.randrange(128), "thr1": rng.randrange(128)}
        par = D.par_words(knobs)
        amp = 0.9 if blk % 2 else 0.05
        xl, xr = signal(rng, N, amp), signal(rng, N, amp * 0.7)
        kl = signal(rng, N, 0.8) if key else None
        kr = signal(rng, N, 0.3) if key else None
        m = memory(tab, par, state, xl, xr, kl, kr, blocks=1000 + blk, gen=1 + (blk >= 3))
        how, ol, orr = run_dsl(m)
        assert how == "ours"
        el, er = ref.block(par, xl, xr, kl, kr)
        assert ol == [R.bits(v) for v in el], f"block {blk}: L"
        assert orr == [R.bits(v) for v in er], f"block {blk}: R"
        assert m.get(D.STOCK_Y2) == R.bits(ref.y2db)
        state = state_of(m)
        for n in D.PERSIST:
            assert state[D.C[n]] == R.bits(ref.s[n]), f"block {blk}: {n}"


def test_off_goes_to_stock() -> None:
    tab = tables()
    state = PR.init_words()
    state[D.C["fresh"]] = 0
    m = memory(tab, D.par_words(on=False), state, [0.1] * N, [0.1] * N, gen=1)
    before = dict(m.w)
    how, p = PR.run(m, regs={12: m.get(0)})
    assert how == "stock"
    changed = {a for a in set(m.w) | set(before) if m.w.get(a) != before.get(a)}
    assert changed <= {D.C[n] for n in ("fresh", "went", "sv0", "sv1", "sva", "pgen")} | set(D.P.values())
    assert m.get(D.C["fresh"]) == 1
    assert R.Ref(tab).block(D.par_words(on=False), [0.0] * N, [0.0] * N) == "stock"


def test_bands_sum_flat() -> None:
    """RAT 0 everywhere, MIX wet: the output is the bands' sum, an allpass of the input: its level is the input's at
    100 Hz, 1 kHz and 8 kHz within 0.1 dB (over 1,920 samples: whole periods of each), after the start (the fade-in of the MIX one-poles) has settled"""
    tab = tables()
    knobs = {f"rat{b}": 0 for b in range(3)}
    for hz in (100.0, 1000.0, 8000.0):
        ref = R.Ref(tab)
        out = []
        for blk in range(120):
            x = [0.25 * math.sin(2 * math.pi * hz * (N * blk + k) / D.FS) for k in range(N)]
            ol, _ = ref.block(D.par_words(knobs), x, x)
            out += [float(v) for v in ol]
        level = np.sqrt(np.mean(np.square(out[-1920:]))) / (0.25 / math.sqrt(2))
        assert abs(20 * math.log10(level)) < 0.1, (hz, level)


def test_layout() -> None:
    assert sum(h - l for l, h in D.SPANS) == D.STATE_BYTES and D.PAR + D.PAR_BYTES <= D.STATE
    assert len(set(D.C.values())) == len(D.C)
    text = PR.program()
    assert f"JUMP {D.STOCK_COMP:#x};" in text and "RFRAME;" in text


def test_gap_starts_fresh_and_words_copy_on_change() -> None:
    """(2.2.0) a block CMP3 did not run (block_count.asm's count not its last + 1) starts it fresh; the parameter block is
    copied from the READY page only when its change word moved"""
    tab = tables()
    rng = random.Random(7)
    state = PR.init_words()
    m = memory(tab, D.par_words(), state, signal(rng, N, 0.5), signal(rng, N, 0.5), blocks=50, gen=1)
    assert run_dsl(m)[0] == "ours" and m.get(D.C["fresh"]) == 0 and m.get(D.C["seen"]) == 50
    assert m.get(D.C["pgen"]) == 1 and all(m.get(a) == v for a, v in D.par_words().items())
    state = state_of(m)
    m = memory(tab, D.par_words({"thr0": 3}), state, [0.0] * N, [0.0] * N, blocks=51, gen=1)
    for a in D.par_words():
        m.put(a, D.par_words()[a])     # (the copy the last block made)
    run_dsl(m)
    assert m.get(D.P["thr0"]) == D.DEFAULTS["thr0"], "the same change word: no copy"
    nxt = state_of(m)
    assert nxt[D.C["fresh"]] == 0 and nxt[D.C["seen"]] == 51
    m = memory(tab, D.par_words({"thr0": 3}), nxt, [0.0] * N, [0.0] * N, blocks=60, gen=2)
    for a in D.par_words():
        m.put(a, D.par_words()[a])
    run_dsl(m)
    assert m.get(D.P["thr0"]) == 3 and m.get(D.C["pgen"]) == 2, "a new change word: copied"
    ref = R.Ref(tab)
    ref.block(D.par_words({"thr0": 3}), [0.0] * N, [0.0] * N)
    for n in D.PERSIST:                # the gap (51 -> 60): fresh, as the reference's first block
        assert m.get(D.C[n]) == R.bits(ref.s[n]), n


def test_nothing_sent_yet_reads_the_page_every_block() -> None:
    """(2.2.0) change word 0 (K_READY's zeros, nothing sent since the boot): whatever L1 held at power-on (here a stale
    MAGIC and pgen 0), the page's zeros are copied, so the stock compressor plays"""
    tab = tables()
    state = PR.init_words()
    m = memory(tab, D.par_words(), state, [0.1] * N, [0.1] * N, blocks=5)
    assert m.get(D.P["magic"]) == D.MAGIC and m.get(D.C["pgen"]) == 0
    how, _o1, _o2 = run_dsl(m)
    assert how == "stock" and m.get(D.P["magic"]) == 0
