# SPDX-License-Identifier: AGPL-3.0-or-later
"""STRATA's faster voice (dnfw.rift.strata_fast) against DN2-Rift's own program: every output word and what the voice keeps, bit for bit.
And the parts it stands on: the branch-free forms, the packed loops' arithmetic, dual-data mode's checks."""
from __future__ import annotations

import pathlib
import random
import sys

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import dual as D
from dnfw.rift import genie as GN
from dnfw.rift import modulo as K
from dnfw.rift import strata_fast as SF
from dnfw.rift import strata_loops as S
from dnfw.rift.perc.dsl import Prog
from dnfw.rift.strata import program as TP
from dnfw.rift.strata_plan import PLAN

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rift_fast_bench import Pair, play  # the tests' own folder

NAME, F = "STRATA", np.float32
CONTROLS = GN.ENGINES[NAME].machines.CONTROLS
LOUD = dict(SIZE=90, DENS=127, MASS=127, COHE=100, TURB=100, EROD=90, LEV=127, MRPH=70, BLUR=100, FORM=100, WARP=20, BED=110,
            RING=90, FLOW=80, SETL=110, SEED=33, DRV=110, VELS=100, DETH=60, BRTH=0, SPRD=0)
ALL = dict(DENS=127, MASS=127, BRTH=0, SPRD=0)      # all twelve partials from the first block (the defaults' come one by one, in seconds)
KEEPS = {"ph": "ph", "amp": "amp", "sp": "s", "walk": "walk", "lvl": "lvl"}       # RIFT's name of a partial's word -> ours
SCALARS = [w for w in ("on", "rng", "eseed", "t", "flow", "se", "vel")]


def kept(d: B.GenieDsp, slot: int) -> dict[str, int]:
    """what a later block of a voice that sounds reads (the first partial's walk is read by neither)"""
    at = d.L.state + slot * GN.ENGINES[NAME].stride
    if not d.genie:
        at = d.L.state + slot * TP.STRIDE if slot < 8 else d.L.state2 + (slot - 8) * TP.STRIDE

    def word(k: int) -> int:
        return d.mem.get(at + 4 * k)
    if not word(TP.VOICE["on"]):
        return {"on": 0}
    out = {n: word(TP.VOICE[n]) for n in SCALARS} | {f"ap{j}": word(TP.VOICE["ap"] + j) for j in range(8)}
    for his, ours in KEEPS.items():
        for j in range(his == "walk", TP.N):
            k = S.state(ours, j % S.PAIRS) + j // S.PAIRS if d.genie else TP.REC0 + j * TP.RW + TP.PR[his]
            out[f"{his}{j}"] = word(k)
    return out


def same(knobs_of, events: dict, blocks: int, slot: int = 0, hot: int | None = None, seed: int = 1, offs: tuple[int, ...] = ()) -> Pair:
    pair = Pair(NAME, slot, hot, kept, seed)
    bad = play(pair, knobs_of if callable(knobs_of) else lambda k: knobs_of, events, blocks, offs)
    assert not bad, bad
    return pair


@pytest.mark.parametrize("knob", CONTROLS)
def test_each_knob_at_its_ends_and_between(knob):
    """on the defaults with all partials and on everything: each held for two blocks under one note, then struck again"""
    for base in (ALL, LOUD):
        values = (0, 1, 63, 64, 65, 126, 127)
        same(lambda k, base=base, values=values: B.panel(NAME, **{**base, knob: values[k // 2 % 7]}), {1: (57.0, 90), 14: (64.0, 40)}, 16)


@pytest.mark.parametrize("seed", range(8))
def test_random_panels_notes_and_velocities(seed):
    r = random.Random(7000 + seed)
    panels = [[r.choice((0, 127, 64, r.randrange(128), r.randrange(128))) for _ in CONTROLS] for _ in range(4)]
    if seed % 2:                               # (else most of their partials wait to be born)
        panels = [[ALL.get(c, x) for c, x in zip(CONTROLS, q)] for q in panels]
    events = {k: (r.uniform(0.0, 127.0), r.randrange(1, 128)) for k in (1, 4, 5, 9, 13)}
    same(lambda k: panels[k // 4], events, 16, slot=seed, hot=(0x31A940, 0x31A944)[seed // 2 % 2], seed=seed, offs=(7,))


@pytest.mark.parametrize("slot", (4, 13))
def test_every_knob_moving(slot):
    base = B.panel(NAME, **ALL, DETH=40)
    pair = same(lambda k: [(base[j] + 7 * k * (j + 1)) % 128 for j in range(len(base))], {1: (60.0, 100), 10: (62.0, 127)}, 20, slot=slot)
    assert pair.peak > 0.01


def test_all_twelve_partials_are_heard():
    """what the other cases stand on: ALL's partials all have a level, so a wrong one is heard"""
    pair = same(B.panel(NAME, **ALL), {1: (60.0, 127)}, 4)
    assert all(B.flt(kept(pair.ours, 0)[f"amp{j}"]) > 0.0 for j in range(TP.N))


def test_births_over_seconds():
    """the defaults: the partials come one after the other"""
    pair = same(B.panel(NAME, SPRD=40), {1: (60.0, 127)}, 400)
    assert sum(B.flt(kept(pair.ours, 0)[f"amp{j}"]) > 0.0 for j in range(TP.N)) > 3


def test_a_death_and_the_rest_after_it():
    """the levels fall to the end, the voice stops, is struck again"""
    pair = same(B.panel(NAME, DETH=0, SPRD=0, BRTH=0), {1: (72.0, 127), 130: (50.0, 60)}, 140)
    assert pair.peak > 0.01


def test_the_dearest_block_is_cheaper():
    """instructions, the host's run mode: a strike with everything on, and at the defaults (61,986 and 47,641 cycles before, with memory)"""
    for knobs, most in ((B.panel(NAME, **LOUD), 13_000), (B.panel(NAME), 9_000)):
        assert same(knobs, {1: (60.0, 127), 4: (60.0, 127)}, 6).most < most


# -- a wrong one is caught ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("part, kw", (("wrap", dict(RING=90)), ("term", dict(BED=90)), ("keep", {}), ("partners", dict(COHE=90)), ("clocks", dict(SETL=100))))
def test_a_part_left_out_is_caught(monkeypatch, part, kw):
    monkeypatch.setattr(SF.Fast, part, lambda self: None)
    assert play(Pair(NAME, kept=kept), lambda k: B.panel(NAME, **{**ALL, **kw}), {1: (60.0, 127)}, 8)


def test_the_sums_order_matters(monkeypatch):
    monkeypatch.setattr(SF.Fast, "add", lambda self, j, add=SF.Fast.add: add(self, j ^ 1))
    assert play(Pair(NAME, kept=kept), lambda k: B.panel(NAME, **ALL), {1: (60.0, 127)}, 6)


@pytest.mark.parametrize("loop", list(S.SPECS))
def test_a_schedule_computes_its_spec(loop):
    K.replay(S.SPECS[loop](), PLAN[loop], S.PASSES[loop], S.place(loop))


def test_a_wrong_schedule_is_caught():
    """an add made a subtract; an operation a cycle early, before its operand is there"""
    s = PLAN["plain"]
    n = next(k for k, (_, x) in enumerate(s.lines) if x[0] == "+")
    when, part = s.lines[n]
    for bad in ((when, ("-", *part[1:])), (when - 1, part)):
        broken = s._replace(lines=(*s.lines[:n], bad, *s.lines[n + 1:]))
        with pytest.raises((AssertionError, KeyError)):
            K.replay(S.SPECS["plain"](), broken, S.PASSES["plain"], S.place("plain"))


# -- the forms without a jump --------------------------------------------------------------------------------------------------
def _floats(lo: float, hi: float, step: int) -> np.ndarray:
    a, b = (int(np.array(F(x)).view(np.uint32)) for x in (lo, hi))
    return np.arange(a, b, step, dtype=np.uint32).view(F)


def test_the_fold_without_a_jump():
    """dnfw.rift.strata_loops sine's first step against RIFT's two compares"""
    x = np.concatenate([_floats(2.0 ** -14, 1.5, 37), _floats(0.2499, 0.2501, 1), _floats(0.4999, 0.5001, 1), _floats(0.7499, 0.7501, 1)])
    for v in (x, -x[x <= 0.5]):
        y = v - np.floor(v + F(0.5))
        want = np.where(y > F(0.25), F(0.5) - y, np.where(y < F(-0.25), F(-0.5) - y, y))
        z = v - np.trunc(v + F(0.5))
        got = np.maximum(np.minimum(z, F(0.5) - z), F(-0.5) - z)
        assert np.array_equal(want, got)


def test_the_clip_without_a_jump():
    edge, big = np.nextafter(F(3), F(0)), F(2.0 ** 23)

    def middle(x: np.ndarray) -> np.ndarray:
        d = F(27) + F(9) * (x * x)
        r = (np.uint32(0x7EF311C7) - d.view(np.uint32)).view(F)
        for _ in range(3):
            r = r * (F(2) - d * r)
        return (x * (F(27) + x * x)) * r
    x = np.concatenate([_floats(2.0 ** -20, 2.0 ** 40, 331), _floats(2.9999, 3.0001, 1)])
    for v in (x, -x):
        want = np.where(v >= 3, F(1), np.where(v <= -3, F(-1), middle(np.clip(v, F(-3), F(3)))))
        got = np.maximum(middle(np.clip(v, F(-3), F(3))), np.minimum((v - edge) * big, F(1)))
        got = np.minimum(got, np.maximum((v + edge) * big, F(-1)))
        assert np.array_equal(want.view(np.uint32), got.view(np.uint32))


# -- dual-data mode ----------------------------------------------------------------------------------------------------------------
def _at(where: int) -> Prog:
    p = Prog("run")
    p.i[0] = where
    return p


def test_dual_needs_pairs_on_eight_bytes_and_lanes_of_their_own():
    p = _at(0x1000)
    for k in range(4):
        p.mem.put(0x1000 + 4 * k, B.struct.unpack("<I", B.struct.pack("<f", float(k + 1)))[0])
    D.dual(p, lambda: (D.one(p, ("ldk", 1, 0, 0)), D.one(p, ("+", 1, 1, 1)), D.one(p, ("stk", 2, 0, 1))))
    assert [B.flt(p.mem.get(0x1008 + 4 * k)) for k in range(2)] == [2.0, 4.0]
    with pytest.raises(AssertionError, match="8 bytes"):
        q = _at(0x1004)
        D.dual(q, lambda: D.one(q, ("ldk", 1, 0, 0)))
    q = Prog("emit")
    with pytest.raises(AssertionError, match="dual-data"):
        D.dual(q, lambda: q.iconst(1, 5))


@pytest.mark.parametrize("parts", (
    (("*", 1, 1, 2),) + (("+", 2, 8, 12),),                         # the multiply's second factor is not in R4..R7
    (("lsh", 1, 1, 3), ("ldk", 2, 0, 0)),                           # an immediate shift beside a move
    (("ldk", 1, 0, 0), ("stk", 1, 0, 2)),                           # two moves
    (("+", 1, 2, 3), ("ldk", 4, 40, 0)),                            # out of the short offset's reach
    (("+", 1, 2, 3), ("ldk", 4, 0, 4))))                            # through I4
def test_an_instruction_the_dsp_has_not_is_refused(parts):
    with pytest.raises(AssertionError):
        D.one(Prog("emit"), *parts)
