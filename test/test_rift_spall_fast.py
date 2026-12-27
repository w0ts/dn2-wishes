# SPDX-License-Identifier: AGPL-3.0-or-later
"""SPALL's faster samples (dnfw.rift.spall_fast) against DN2-Rift's own run_voice: every output word and every word the voice keeps,
block by block, with rubbish in the scratch memory before each block. A scenario is a seed: a panel (every knob at random or
at an end), its slot, notes, velocities, strikes over sounding notes, note-offs, knobs that move.

    python test/test_rift_spall_fast.py FIRST LAST      (more scenarios than the suite plays; prints each that differs)"""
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
from dnfw.rift import spall_fast as SF
from dnfw.rift import spall_graphs as SG
from dnfw.rift.spall import live as L
from dnfw.rift.spall import program as P

NAME = "SPALL"


def option(k: int, n: int) -> int:
    """a knob's value for choice K of N"""
    return (128 * k + 64) // n


class Pair:
    """the genie, and DN2-Rift's run_voice, on the same frames"""

    def __init__(self, slot: int, rng: random.Random) -> None:
        self.slot, self.rng = slot, rng
        self.dsps = (B.GenieDsp(NAME), B.GenieDsp(NAME, genie=False))
        self.steps = (0, 0)
        self.peak = 0.0

    def rubbish(self, d: B.GenieDsp) -> None:
        for a in range(d.L.scratch, d.L.scratch + GN.HOT_BYTES, 4):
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
        self.steps = (self.dsps[0].steps, self.dsps[1].steps)
        (a, va), (b, vb) = got
        self.peak = max(self.peak, float(np.abs(b.view("<f4")).max()))
        return [int(j) for j in np.flatnonzero(a != b)], [_word(j) for j in range(P.VOICE_WORDS) if va[j] != vb[j]]


def _word(j: int) -> str:
    first, name = max((o, n) for n, o in P.VOICE.off.items() if o <= j)
    return f"{name}+{j - first}"


def scenario(seed: int, blocks: int = 48) -> tuple[int, list[int], list[str]] | None:
    """None, or the first block that differs"""
    rng = random.Random(seed)
    ends = rng.random() < 0.35
    knobs = [rng.choice((0, 64, 127)) if ends else rng.randrange(128) for _ in range(P.NK)]
    knobs[P.CTRL.index("TYPE")] = option(seed % 4, 4)                  # (each type and algorithm as often)
    knobs[P.CTRL.index("ALG")] = option(seed // 4 % 3, 3)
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
def test_the_same_words(seed: int) -> None:
    assert scenario(seed, 24) is None


@pytest.mark.parametrize("alg", range(3))
@pytest.mark.parametrize("ty", range(4))
def test_it_costs_well_under_the_engines_own(ty: int, alg: int) -> None:
    """dense particles: a strike and steady blocks, in instructions"""
    pair, kn = Pair(0, random.Random(1)), B.panel(NAME, TYPE=option(ty, 4), ALG=option(alg, 3), DENS=127, GAP=0, CLMP=127)
    for k in range(4):
        assert pair.block(kn, 48.0, k == 0, 127, False) == ([], [])
        new, old = pair.steps
        assert new < 0.7 * old, (k, pair.steps)


@pytest.mark.parametrize("name", SG.ALL)
def test_a_wrong_schedule_is_caught(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """the last instruction with a sum or a product: a difference in its place: the words differ"""
    code = SG.code

    def wrong(which: str) -> tuple:
        c = code(which)
        if which != name:
            return c
        k = max(j for j, i in enumerate(c) if any(op[0] in ("add", "mul") for op in i.comp))
        ops = tuple(("sub", *op[1:]) if op[0] in ("add", "mul") else op for op in c[k].comp)
        return (*c[:k], c[k]._replace(comp=ops), *c[k + 1:])
    monkeypatch.setattr(SG, "code", wrong)
    ty = 3 if name == "tone_chip" else 2
    alg = {"tone_ring": 1, "tone_scan": 2}.get(name, 0)
    pair, kn = Pair(0, random.Random(1)), B.panel(NAME, TYPE=option(ty, 4), ALG=option(alg, 3), DENS=110, GAP=0)
    assert any(pair.block(kn, 48.0, k == 0, 127, False) != ([], []) for k in range(20))


def test_the_hot_area_is_the_genies() -> None:
    assert SF.HOT_BYTES == GN.HOT_BYTES and (L.TYPES[SF.DUST], L.ALGS[SF.SCAN]) == ("DUST", "SCAN")


if __name__ == "__main__":
    bad = 0
    for s in range(int(sys.argv[1]), int(sys.argv[2])):
        r = scenario(s)
        if r:
            bad += 1
            print("seed", s, "block", r[0], r[1][:6], r[2][:10], flush=True)
    print(f"{sys.argv[1]}..{sys.argv[2]}: {bad} differ", flush=True)
