# SPDX-License-Identifier: AGPL-3.0-or-later
"""JUNCTION's faster block and strike (dnfw.rift.junction_fast) against DN2-Rift's own (junction.program), bit for bit: every output
word and the voice's words a later block reads, with garbage in the scratch before every block (dnfw.rift.pair)."""
from __future__ import annotations

import contextlib
import random

import pytest

from dnfw.rift import genie as GN
from dnfw.rift import junction_edges as JE
from dnfw.rift import junction_fast as JF
from dnfw.rift import pair as RP
from dnfw.rift.junction import live as L
from dnfw.rift.junction import program as P

NAME = "JUNCTION"
V, REC = P.VOICE, JE.REC


@contextlib.contextmanager
def theirs():
    """DN2-Rift's program on the genie's memory"""
    fast, JF.Faster = JF.Faster, type("Same", (), {})
    try:
        yield
    finally:
        JF.Faster = fast


def state(w: list[int]) -> list[tuple[str, int, int]]:
    """DN2-Rift's voice words W -> what they are in ours: the scalars, the nodes', each branch's; METAL's words after them"""
    n, e_n = min(w[V["N"]], 8), min(w[V["E"]], 12)
    out = [(nm, V[nm], w[V[nm]]) for nm in ("on", "pending", "fading", "magic", "rng", "n", "e0", "E", "N", "ilen", "trans", "pf",
                                            "sat", "n_sat", "gain", "w_inj", "dcx", "dcy")]
    out += [(f"v{i}", V["v"] + i, w[V["v"] + i]) for i in range(8)]
    out += [(f"{nm}{i}", V[nm] + i, w[V[nm] + i]) for nm in ("sh", "inj", "pv") for i in range(n)]
    for nm in ("j", "cond", "cc", "ss", "damp", "th", "tl", "tr", "jit", "diode", "pj", "rate", "drop"):
        count = 12 if nm in ("j", "cond", "cc", "ss") else e_n
        out += [(f"{nm}{i}", JE.RECORDS + JE.STRIDE * i + REC[nm], w[V[nm] + i]) for i in range(count)]
    return out + [(f"METAL's {i}", P.VOICE_WORDS + i, w[P.VOICE_WORDS + i]) for i in range(P.MET_WORDS)]


def check(blocks: list[RP.Block], slot: int = 0, seed: int = 1) -> list[tuple[int, int]]:
    GN.layout(NAME)
    diff, steps = RP.compare(NAME, blocks, contextlib.nullcontext, theirs, state, slot, seed, dead=P._ml1() + 4 * P.MET["dead"])
    assert diff is None, diff
    return steps


def panel(ty: str, **kw) -> list[int]:
    return [int(x) for x in L.knobs(ty, **kw)]


def random_panel(r: random.Random) -> list[int]:
    kn = [r.choice((0, 64, 127, r.randint(0, 127), r.randint(0, 127))) for _ in range(32)]
    base = panel(r.choice(L.TYPES))
    keep = r.random()                          # from a drum's defaults with a few knobs moved to all of them anywhere
    kn = [b if r.random() < keep else x for b, x in zip(base, kn)]
    kn[0] = r.randrange(6) * 128 // 6 + 5
    return kn


def story(seed: int, blocks: int = 24) -> list[RP.Block]:
    """notes struck again (the same, so the last hit's words are kept, or another), velocities, note-offs, a knob moved under the
    voice, the clock's deadline"""
    r = random.Random(seed)
    kn, note, vel, out = random_panel(r), 60.0, 100, []
    for k in range(blocks):
        trig = k == 1 or r.random() < 0.2
        if trig and r.random() < 0.6:
            note, vel = r.choice((24.0, 36.0, 48.0, 60.0, 72.5, 84.0, 108.0)), r.randint(1, 127)
        if r.random() < 0.15:
            kn = random_panel(r) if r.random() < 0.3 else [*kn[:(j := r.randint(1, 31))], r.randint(0, 127), *kn[j + 1:]]
        out.append(RP.Block(kn, note, trig, vel, r.random() < 0.06, r.randrange(8) * 4 if r.random() < 0.05 else None))
    return out


@pytest.mark.parametrize("ty", L.TYPES)
def test_a_drum_struck_new_and_again(ty):
    kn = panel(ty, LAYER=127, DIFF=127)
    steps = check([RP.Block(kn, 60.0 + 2 * (k >= 6), k in (1, 6, 9), 100) for k in range(12)], slot=3)
    assert steps[1][0] < 0.7 * steps[1][1] and steps[3][0] < 0.7 * steps[3][1] and steps[9][0] < steps[6][0]


@pytest.mark.parametrize("seed", range(24))
def test_stories(seed):
    check(story(seed), slot=seed % 16, seed=seed)


@pytest.mark.parametrize("junc", range(5))
def test_every_junction_of_page_4_moving(junc):
    for ty in ("CYMBAL", "SNARE"):
        kn = panel(ty, LAYER=127, DIFF=127)
        kn[24 + 2] = junc * 128 // 5 + 12
        check([RP.Block(kn, 60.0 + k, k in (1, 7), 120, cut=8 if k == 11 else None) for k in range(14)], slot=9)


@pytest.mark.parametrize("ty", L.TYPES)
def test_past_the_samples_a_voice_may_end_after(ty):
    """4,800 samples on: METAL's network rests, a voice that is quiet ends (the CLAP does), and is struck again"""
    steps = check([RP.Block(panel(ty), 60.0, k in (1, 172), 90) for k in range(176)])
    assert ty != "CLAP" or steps[170][0] < 1500


def test_a_wrong_branch_is_caught(monkeypatch):
    right = JE.on
    monkeypatch.setattr(JE, "on", lambda form, at: [x.replace("CLIP F2 BY F9", "CLIP F9 BY F2") for x in right(form, at)])
    diff, _ = RP.compare(NAME, [RP.Block(panel("CYMBAL"), 60.0, k == 1) for k in range(4)], contextlib.nullcontext, theirs, state)
    assert diff is not None
