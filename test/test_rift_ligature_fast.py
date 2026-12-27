# SPDX-License-Identifier: AGPL-3.0-or-later
"""LIGATURE's faster block (dnfw.rift.ligature_fast, ligature_kernels) against DN2-Rift's own (ligature.program), bit for bit:
every output word and the voice's words, with garbage in the scratch before every block (dnfw.rift.pair). The 13 factory wirings,
and wirings drawn at random in their places in the tables: every block type with every kind of input."""
from __future__ import annotations

import contextlib
import random

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift import ligature_fast as LF
from dnfw.rift import ligature_kernels as LK
from dnfw.rift import pair as RP
from dnfw.rift.ligature import live as L
from dnfw.rift.ligature import program as P

NAME = "LIGATURE"
PLAYED = tuple(t for t in L.TYPES if t not in (L.TICK, L.CDIV, L.DUST, L.CHAOS, L.CRUSH, L.VCA, L.ENV, L.LISSA))    # Engine.unused
LAST = P.VOICE["rows"]                       # (the words after: the user's own wirings', not in a genie)


@contextlib.contextmanager
def theirs():
    """DN2-Rift's program on the genie's memory"""
    fast, LF.Faster = LF.Faster, type("Same", (), {})
    try:
        yield
    finally:
        LF.Faster = fast


def state(w: list[int]) -> list[tuple[str, int, int]]:
    return [(f"word {j}", j, w[j]) for j in range(LAST)]


def check(blocks: list[RP.Block], slot: int = 0, seed: int = 1) -> list[tuple[int, int]]:
    GN.layout(NAME)
    diff, steps = RP.compare(NAME, blocks, contextlib.nullcontext, theirs, state, slot, seed)
    assert diff is None, diff
    return steps


def knob(patch: int) -> int:
    ks = [k for k in range(128) if (k * L.NP) >> 7 == patch]
    return ks[len(ks) // 2]


def story(seed: int, blocks: int = 24) -> list[RP.Block]:
    """a wiring with its settings anywhere, moved under the voice, another wiring at times; notes, velocities, note-offs"""
    r = random.Random(seed)

    def panel() -> list[int]:
        near = r.random()
        base = B.panel(NAME)
        return [knob(r.randrange(L.NP))] + [b if r.random() < near else r.choice((0, 64, 127, r.randint(0, 127))) for b in base[1:]]
    kn, note, vel, out = panel(), 60.0, 100, []
    for k in range(blocks):
        trig = k == 1 or r.random() < 0.15
        if trig:
            note, vel = r.choice((12.0, 36.0, 48.5, 60.0, 72.0, 96.0, 120.0)), r.randint(1, 127)
        if r.random() < 0.2:
            j = r.randint(1, 31)
            kn = panel() if r.random() < 0.15 else [*kn[:j], r.randint(0, 127), *kn[j + 1:]]
        out.append(RP.Block(kn, note, trig, vel, r.random() < 0.08))
    return out


@pytest.mark.parametrize("patch", range(L.NP))
def test_every_factory_wiring(patch):
    kn = B.panel(NAME, PATCH=knob(patch))
    steps = check([RP.Block(kn[:8] + [(x + k * (j + 3)) % 128 for j, x in enumerate(kn[8:])] if k > 6 else kn, 40.0 + 3 * k,
                            k in (1, 5, 12), 100, k == 9) for k in range(18)], slot=patch)
    assert steps[3][0] < 0.6 * steps[3][1], steps[3]


@pytest.mark.parametrize("seed", range(20))
def test_stories(seed):
    check(story(seed), slot=seed % 16, seed=seed)


def drawn(seed: int, loud: bool = False):
    """13 wirings nobody made: any type, any source, any amount, BMOVE's bits. LOUD: the first three blocks add up to 8, 35 and
    140 or less than -2, and go anywhere: samples past every limit, exponents out of range, a wild voice"""
    r = random.Random(seed)

    def row() -> tuple:
        a, b = (r.choice((0, r.randint(1, 3 if loud else L.NB), r.randint(1, L.NB), r.randint(13, L.NSRC - 1))) for _ in range(2))
        return (r.choice((*PLAYED, 0)), a, r.choice((0, 30, 100, -100, r.randint(-100, 100))), b, r.randint(-100, 100), r.randint(0, 127),
                r.randint(0, 127))
    add = [(L.ADD, a, amount, a, amount, end, 127) for a, amount, end in
           ((L.S_GATE, 100, 127), (1, r.choice((100, -100)), r.choice((0, 127))), (2, 100, 64))] if loud else []
    patches = [(add + [row() for _ in range(L.NB - len(add))], r.randint(1, L.NB), r.getrandbits(12) & r.getrandbits(12)) for _ in range(L.NP)]
    return patches.__getitem__


@pytest.mark.parametrize("loud", (False, True))
@pytest.mark.parametrize("seed", range(20))
def test_wirings_drawn_at_random(seed, loud, monkeypatch):
    monkeypatch.setattr(L, "patch_rows", drawn(seed, loud))
    GN.layout(NAME)
    monkeypatch.setattr(B.GenieDsp, "_read", read_tables(B.GenieDsp._read, P.tables_bytes()))
    check(story(seed + 500), slot=seed % 16, seed=seed)


def read_tables(old, data: bytes):
    at = GN.layout(NAME).tables

    def read(self, a: int):
        return int.from_bytes(data[a - at:a - at + 4], "little") if 0 <= a - at < len(data) else old(self, a)
    return read


def test_a_released_voice_rests_and_wakes():
    steps = check([RP.Block(B.panel(NAME, PATCH=knob(8)), 48.0, k in (1, 330), 100, k == 3) for k in range(336)])
    assert steps[-7][0] < 1500


def test_a_wrong_kernel_is_caught(monkeypatch):
    right = LK.Kernels.filters
    monkeypatch.setattr(LK.Kernels, "filters", lambda g: [x.replace("F8 = F1 + F9", "F8 = F9 - F1") if isinstance(x, str) else x
                                                          for x in right(g)])
    diff, _ = RP.compare(NAME, [RP.Block(B.panel(NAME, PATCH=knob(0)), 60.0, k == 1) for k in range(4)], contextlib.nullcontext,
                         theirs, state)
    assert diff is not None
