# SPDX-License-Identifier: AGPL-3.0-or-later
"""SILT's faster samples (dnfw.rift.silt_fast) against DN2-Rift's own run_voice: every output word and every word the voice keeps,
block by block, with rubbish in the scratch memory before each block. A scenario is a seed: a panel (every knob at random or
at an end), its slot, notes, velocities, strikes over sounding notes, note-offs, knobs that move, now and then another material.

    python test/test_rift_silt_fast.py FIRST LAST      (more scenarios than the suite plays; prints each that differs)"""
from __future__ import annotations

import pathlib
import random
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift import silt_graphs as SG
from dnfw.rift import walk as W
from dnfw.rift.own import CLEAN_BACK
from dnfw.rift.silt import live as L
from dnfw.rift.silt import program as P
from dnfw.rift.silt_fast import Samples

NAME = "SILT"
STRIDE, COLD = GN.ENGINES[NAME].stride, GN.ENGINES[NAME].cold_bytes
CONTROLS = GN.ENGINES[NAME].machines.CONTROLS
GRAINS = {"PART": 47, "PRESS": 64, "SPEED": 127, "DENS": 64, "GRAIN": 127, "GEST": "LEGNO"}         # SILT's grains strike its modes often


def panel(**kw: int | str) -> list[int]:
    return B.panel(NAME, **{c: (L.option_knob(L.CHOICES[c].index(v), len(L.CHOICES[c])) if isinstance(v, str) else v) for c, v in kw.items()})


class Pair:
    """the genie, and DN2-Rift's run_voice, on the same frames"""

    def __init__(self, slot: int, rng: random.Random) -> None:
        self.slot, self.rng = slot, rng
        self.dsps = (B.GenieDsp(NAME), B.GenieDsp(NAME, genie=False))
        g, v = self.dsps
        g.mem.put(g.L.state + STRIDE * (slot + 1) - 4 * CLEAN_BACK, 0xFFFFFFFF)     # (the lines are clear: no 24 blocks' wait)
        v.mem.put(W.SILT_CLEAN, 0xFFFFFFFF)
        self.steps = (0, 0)

    def rubbish(self, d: B.GenieDsp) -> None:
        cold = GN.links_of()[0] + 16 * STRIDE
        for lo, n in ((d.L.scratch, GN.HOT_BYTES), (cold, COLD)):
            for a in range(lo, lo + n, 4):
                d.mem.put(a, self.rng.getrandbits(32))

    def block(self, knobs: list[int], note: float, trig: bool, vel: int, off: bool) -> tuple[list[int], list[str]]:
        """the output words and the voice's words that differ"""
        got = []
        for d in self.dsps:
            f = B.Frame()
            f.slot(self.slot, P.TYPE, B.rides(NAME), B.words(NAME, knobs), note, trig, vel)
            if off:
                f.half(GN.OFF_WORD - B.FP_.FRAME, 1 << self.slot)
            self.rubbish(d)
            out = d.block(f, [self.slot])[self.slot].view("<u4").copy()
            voice = d.mem.get(d.L.C["vba"])
            got.append((out, [d.mem.get(voice + 4 * j) for j in range(P.VOICE_WORDS)]))
        self.steps = tuple(d.steps for d in self.dsps)
        (a, va), (b, vb) = got
        return [int(j) for j in np.flatnonzero(a != b)], [_word(j) for j in range(P.VOICE_WORDS) if va[j] != vb[j]]


def _word(j: int) -> str:
    first, name = max((o, n) for n, o in P.VOICE.off.items() if o <= j)
    return f"{name}+{j - first}"


def scenario(seed: int, blocks: int = 48) -> tuple[int, list[int], list[str]] | None:
    """None, or the first block that differs"""
    rng = random.Random(seed)
    ends = rng.random() < 0.35
    knobs = [rng.choice((0, 64, 127)) if ends else rng.randrange(128) for _ in range(P.NK)]
    knobs[CONTROLS.index("MAT")] = L.option_knob(seed % 4, 4)          # (each material as often)
    pair, moving = Pair(rng.randrange(16), rng), rng.random() < 0.5
    note, vel = rng.uniform(12, 100), rng.randint(1, 127)
    for k in range(blocks):
        trig = k == 0 or rng.random() < 0.06
        if trig and k:
            note, vel = rng.uniform(12, 100), rng.randint(1, 127)
        if moving and rng.random() < 0.3:
            j = rng.randrange(P.NK)
            knobs = [rng.randrange(128) if i == j else x for i, x in enumerate(knobs)]
        words, voice = pair.block(knobs, note, trig, vel, off=rng.random() < 0.04)
        if words or voice:
            return k, words, voice
    return None


@pytest.mark.parametrize("seed", range(24))
def test_the_same_words(seed):
    assert scenario(seed, 24) is None


@pytest.mark.parametrize("material", L.CHOICES["MAT"])
@pytest.mark.parametrize("stop", (8, 16, 24))
def test_a_stopped_voice(monkeypatch, material, stop):
    """the clock past the guard's limit after STOP samples (the model has no clock: both told so here): the same fade, the same state"""
    def dies(gen, last: int) -> None:
        mem, C = gen.p.mem, gen.L.C
        mem.put(C["dead"], 1)
        mem.put(C["dl"], mem.get(last))

    def clock(self) -> None:
        if self.p.mem.get(self.L.C["cnt0"]) == P.BLOCK - stop:
            dies(self, self.p.mem.get(self.L.C["outp"]) - 4)
    tail = P.SG.s_tail

    def s_tail(self) -> None:
        tail(self)
        if self.p.mem.get(self.L.C["si"]) == stop - 1:
            dies(self, self.p.mem.get(self.L.C["outp"]) - 4)
    monkeypatch.setattr(Samples, "clock", clock)
    monkeypatch.setattr(P.SG, "s_tail", s_tail)
    pair, kn = Pair(5, random.Random(stop)), panel(MAT=material, MODE="MASS", DENS=100)
    for k in range(6):
        assert pair.block(kn, 50.0, k == 0, 100, False) == ([], []), k


@pytest.mark.parametrize("material", L.CHOICES["MAT"])
def test_it_costs_little_more_than_half(material):
    """the voice's dearest strike and its steady blocks, in instructions"""
    pair, kn = Pair(0, random.Random(1)), panel(MAT=material, MODE="MASS", VOICES=127, DENS=127, PRESS=127)
    for k in range(4):
        assert pair.block(kn, 48.0, k == 0, 127, False) == ([], [])
        new, old = pair.steps
        assert new < 0.6 * old, (k, pair.steps)


@pytest.mark.parametrize("name, material", (("noise0", "FIBER"), ("fib40", "FIBER"), ("ply4b0", "FIBER"), ("body", "FIBER"), ("tail", "FIBER"),
                                            ("hits", "SILT"), ("grit0", "SILT"), ("skin1", "SKIN"), ("fluid1", "FLUID")))
def test_a_wrong_schedule_is_caught(monkeypatch, name, material):
    """the first instruction with a sum: a difference in its place: the words differ"""
    code = SG.code

    def wrong(which: str):
        c = code(which)
        if which != name:
            return c
        k = next(j for j, i in enumerate(c) if any(op[0] == "add" for op in i.comp))
        ops = tuple(("sub", *op[1:]) if op[0] == "add" else op for op in c[k].comp)
        return (*c[:k], c[k]._replace(comp=ops), *c[k + 1:])
    monkeypatch.setattr(SG, "code", wrong)
    pair, kn = Pair(0, random.Random(1)), panel(MAT=material, MODE="MASS", **(GRAINS if material == "SILT" else {"GEST": "BOW"}))
    assert any(pair.block(kn, 48.0, k == 0, 127, False) != ([], []) for k in range(20))


@pytest.mark.parametrize("voices, modes", ((0, 2), (32, 3), (64, 4), (96, 5)))
def test_fewer_modes_than_six(monkeypatch, voices, modes):
    """SILT strikes only some of its modes: the same random word and the same modes; not so when the others stay struck"""
    fewer, seen = Samples._fewer, set()

    def counted(self) -> None:
        seen.add(self.p.r[9])
        fewer(self)

    def same() -> bool:
        pair, kn = Pair(2, random.Random(1)), panel(MAT="SILT", MODE="MASS", VOICES=voices, **GRAINS)
        return all(pair.block(kn, 48.0, k == 0, 127, False) == ([], []) for k in range(8))
    monkeypatch.setattr(Samples, "_fewer", counted)
    assert same() and seen == {modes}
    monkeypatch.setattr(Samples, "_fewer", lambda self: None)
    assert not same()


if __name__ == "__main__":
    bad = 0
    for s in range(int(sys.argv[1]), int(sys.argv[2])):
        r = scenario(s)
        if r:
            bad += 1
            print("seed", s, "block", r[0], r[1][:6], r[2][:10], flush=True)
    print(f"{sys.argv[1]}..{sys.argv[2]}: {bad} differ", flush=True)
