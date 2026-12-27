# SPDX-License-Identifier: AGPL-3.0-or-later
"""ORGAN's faster voice (dnfw.rift.organ_fast) against DN2-Rift's own program: every output word and every word of the voice, bit for bit."""
from __future__ import annotations

import pathlib
import random
import struct
import sys

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift import organ_fast as OF
from dnfw.rift import organ_loops as O
from dnfw.rift import modulo as K
from dnfw.rift.fascia.program import STRIDE
from dnfw.rift.organ import program as OP
from dnfw.rift.organ_plan import PLAN

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rift_fast_bench import Pair, play  # the tests' own folder

NAME, F = "ORGAN", np.float32
CONTROLS = GN.ENGINES[NAME].machines.CONTROLS
DEFAULTS = dict(zip(CONTROLS, B.panel(NAME)))
RANKS = ("R16", "R8", "R4", "R223", "R2", "R135", "R1")
LOUD = {**dict.fromkeys(RANKS, 127), **dict(CHIFF=127, AIR=127, WIND=90, TREM=100, CELESTE=90, PERC=110, PDEC=80, MTUN=80, KCLK=100, MCHR=70,
                                            MIXT=100, ROTR=100, RSPD=90, BRTH=110, TURB=90, BREK=100, BDEP=80, PRES=90, BLOM=70, EDGE=90, PVEL=80)}


def kept_at(d: B.GenieDsp, slot: int) -> int:
    if d.genie:
        return d.L.state + slot * GN.ENGINES[NAME].stride
    return d.L.state + slot * STRIDE if slot < 8 else d.L.state2 + (slot - 8) * STRIDE


def kept(d: B.GenieDsp, slot: int) -> dict[str, int]:
    at = kept_at(d, slot)
    return {f"word {k}": d.mem.get(at + 4 * k) for k in range(OP.VOICE_WORDS)}


def same(knobs_of, events: dict, blocks: int, slot: int = 0, hot: int | None = None, seed: int = 1, offs: tuple[int, ...] = ()) -> Pair:
    pair = Pair(NAME, slot, hot, kept, seed)
    bad = play(pair, knobs_of if callable(knobs_of) else lambda k: knobs_of, events, blocks, offs)
    assert not bad, bad
    return pair


@pytest.mark.parametrize("knob", CONTROLS)
def test_each_knob_at_its_ends_and_between(knob):
    """on the defaults and on everything: each held for two blocks under one note, then struck again"""
    for base in ({}, LOUD):
        values = (0, 1, 63, 64, 65, 126, 127)
        same(lambda k, base=base, values=values: B.panel(NAME, **{**base, knob: values[k // 2 % 7]}), {1: (57.0, 90), 14: (88.0, 40)}, 16)


@pytest.mark.parametrize("seed", range(10))
def test_random_panels_notes_and_velocities(seed):
    r = random.Random(8000 + seed)
    panels = [[r.choice((0, 127, 64, r.randrange(128), r.randrange(128))) for _ in CONTROLS] for _ in range(4)]
    events = {k: (r.uniform(0.0, 127.0), r.randrange(1, 128)) for k in (1, 4, 5, 9, 13)}
    same(lambda k: panels[k // 4], events, 16, slot=seed, hot=(0x31A940, 0x31A944)[seed // 2 % 2], seed=seed, offs=(7,))


@pytest.mark.parametrize("slot", (4, 13))
def test_every_knob_moving(slot):
    base = B.panel(NAME)
    pair = same(lambda k: [(base[j] + 7 * k * (j + 1)) % 128 for j in range(len(base))], {1: (60.0, 100), 10: (62.0, 127)}, 20, slot=slot)
    assert pair.peak > 0.01


@pytest.mark.parametrize("stop", range(5))
@pytest.mark.parametrize("note", (24.0, 60.0, 84.0, 108.0, 127.0))
def test_each_stop_over_the_keys(stop, note):
    """each stop's three tables and what lies between two of them, by pitch; and MCHR's"""
    same(B.panel(NAME, **{**LOUD, "STOP": 26 * stop + 10, "MCHR": 60}), {1: (note, 127)}, 6)


def test_a_level_over_the_bound(monkeypatch):
    """some samples of a block folded, others not (the percussion's envelope set too high in both voices: a panel seldom gets there)"""
    folded = []
    stage = OF.Fast.stage
    monkeypatch.setattr(OF.Fast, "stage", lambda self, loop, *a: (folded.append(loop), stage(self, loop, *a))[1])
    pair = Pair(NAME, kept=kept)
    knobs = B.panel(NAME, PERC=127, PDEC=127, MIXT=100)
    assert not play(pair, lambda k: knobs, {1: (60.0, 127)}, 3) and "bound" not in folded
    for level in (2.0, 6.0, 1e6):
        for d in (pair.ours, pair.rift):
            d.mem.put(kept_at(d, 0) + 4 * OP.VOICE["pe"], B.struct.unpack("<I", B.struct.pack("<f", level))[0])
        for _ in range(6):
            bad = pair.block(knobs, 60.0, False)
            assert not bad, (level, bad)
    assert folded.count("bound") >= 12 and 0.9 < pair.peak <= 1.0


def test_a_long_note():
    """the decays to their floors, the turns past their ends"""
    same(B.panel(NAME, PERC=110, PDEC=0, KCLK=100, ROTR=100, RSPD=127, BRTH=90, BREK=90), {1: (45.0, 127)}, 500)


def test_a_voice_that_blew_up_ends_alike():
    pair = Pair(NAME, kept=kept)
    knobs = B.panel(NAME)
    assert not play(pair, lambda k: knobs, {1: (60.0, 127)}, 4)
    for d in (pair.ours, pair.rift):
        d.mem.put(d.L.state + 4 * OP.VOICE["air_lp"], 0x7F800000)
    assert not pair.block(knobs, 60.0, False) and kept(pair.ours, 0)["word 0"] == 0
    assert not play(pair, lambda k: knobs, {2: (60.0, 127)}, 5)


def test_the_strike_and_the_held_note_are_cheaper():
    """instructions, the host's run mode (LIMITS)"""
    for knobs, note, strike, held in LIMITS:
        pair = Pair(NAME, kept=kept)
        assert not play(pair, lambda k, knobs=knobs: knobs, {1: (note, 127), 4: (note, 127)}, 6) and pair.most < strike
        assert not pair.block(knobs, note, False) and pair.ours.steps < held


LIMITS = ((B.panel(NAME), 60.0, 5_700, 5_000), (B.panel(NAME, **LOUD), 100.0, 15_300, 14_600))


# -- a wrong one is caught ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("loop", [n for n in O.SPECS if n != "bound"])
def test_a_stage_left_out_is_caught(monkeypatch, loop):
    stage = OF.Fast.stage
    monkeypatch.setattr(OF.Fast, "stage", lambda self, name, *a: None if name == loop else stage(self, name, *a))
    assert play(Pair(NAME, kept=kept), lambda k: B.panel(NAME, **LOUD), {1: (90.0, 127)}, 8)


def test_a_table_one_word_off_is_caught(monkeypatch):
    monkeypatch.setattr(OF, "TABLE", OP.LV.ORG_N)
    assert play(Pair(NAME, kept=kept), lambda k: B.panel(NAME, STOP=127), {1: (60.0, 127)}, 6)


@pytest.mark.parametrize("loop", list(O.SPECS))
def test_a_schedule_computes_its_spec(loop):
    K.replay(O.SPECS[loop](), PLAN[loop], O.PASSES[loop], O.place(loop))


@pytest.mark.parametrize("loop", list(O.SPECS))
def test_a_stepped_loop_goes_to_the_same_places(loop):
    def places(body: list) -> list:
        at, out = 0, []
        for line in body:
            for kind, *rest in line:
                if kind == "ldk" and rest[2] == 1:
                    out.append(("load", at + rest[1]))
                elif kind == "stk" and rest[1] == 1:
                    out.append(("store", at + rest[0]))
                elif kind in ("ld2", "st2"):
                    out.append(("load" if kind == "ld2" else "store", at))
                    at += 2
        return [*out, at]
    flat = K.lines(PLAN[loop], O.BLOCK, O.place(loop))
    assert places(OF.body_of(loop)) == [*places(flat)[:-1], 2 * O.BLOCK]


def test_the_tables_are_rifts():
    ours, his = (struct.unpack(f"<{len(d) // 4}I", d) for d in (OF.tables(), OP.tables_bytes()))
    for t in range(15):
        assert ours[257 * t:257 * t + 257] == (*his[256 * t:256 * t + 256], his[256 * t])
    assert ours[OF.GAIN_AT:] == his[OP.GAIN_AT:]


# -- the forms without a jump --------------------------------------------------------------------------------------------------
def test_the_bound_without_a_jump():
    """every seventh float up to 2 ^ 20 and all beside the bound: K + R (u / (1 + u)) over it, itself up to it"""
    one, two = F(1), F(2)
    k, ir, r = (F(x) for x in (OP.LV.BOUND_K, OP.LV.BOUND_IR, OP.LV.BOUND_R))

    def fold(u: np.ndarray) -> np.ndarray:
        d = one + u
        q = (np.uint32(0x7EF311C7) - d.view(np.uint32)).view(F)
        for _ in range(3):
            q = q * (two - d * q)
        return r * (u * q)
    lo, hi, near = (int(np.array(x, F).view(np.uint32)) for x in (2.0 ** -30, 2.0 ** 20, k))
    x = np.concatenate([np.arange(lo, hi, 7, dtype=np.uint32), np.arange(near - 5000, near + 5000, dtype=np.uint32)]).view(F)
    want, over = x.copy(), x > k
    want[over] = k + fold((x[over] - k) * ir)
    got = np.minimum(x, k) + fold(np.maximum((x - k) * ir, F(0)))
    assert want.dtype == got.dtype == F and np.array_equal(want.view(np.uint32), got.view(np.uint32))
