# SPDX-License-Identifier: AGPL-3.0-or-later
"""The proof that a packed engine step does what its model does, word for word (scripts/packing_proof.py runs it).

The model (dnfw.perc.live's harness, the run mode the SHARC runner holds the DSP to) plays an engine through
scripts/engine_identity.py's cases: its defaults and random settings of every record, notes and retriggers. Each time it enters
one of the engine's steps, its registers and memory are taken (a snapshot); after the step, again. From the snapshot, the step's
text is run (dnfw.rift.packer.execute, our forms added: packing_forms): first its unit span as generated (OLD), then as packed
(NEW). Each must leave every word the model left, and the registers the base reads after the step (LIVE_OUT). NEW's own words
(the packer's named words, packing.Family.slots) hold garbage before each run and are not compared.

A run of the text also counts the instructions carried out, the packed cost of a block next to the generated one."""
from __future__ import annotations

import dataclasses
import random
from collections.abc import Callable, Iterator
from typing import Any

from . import packing_unit as U

POISON = 0xDEADBEEF


@dataclasses.dataclass
class Snap:
    step: str
    r: list[int]
    i: list[int]
    w: dict[int, int]
    read: Callable[[int], int]


@dataclasses.dataclass
class Done:
    r: list[int]
    i: list[int]
    w: dict[int, int]


class _Mem:
    """the model's memory as the executor reaches it: what was written, else what the model's memory reads"""

    def __init__(self, w: dict[int, int], read: Callable[[int], int]):
        self.w, self.read = dict(w), read

    def get(self, a: int) -> int:
        a &= 0xFFFFFFFF
        return self.w[a] if a in self.w else (self.read(a) or 0) & 0xFFFFFFFF

    def put(self, a: int, v: int) -> None:
        self.w[a & 0xFFFFFFFF] = v & 0xFFFFFFFF


def machine(text: str, entry: str, watch=None):
    from . import packing_forms  # (the packer's modules: only what runs text needs them)
    packing_forms.install()
    from ..rift.packer import execute as X
    return X.Machine(text, entry, watch=watch)


def run_text(mc, snap: Snap, garbage: tuple[tuple[int, int], ...] = (), rnd: random.Random | None = None) -> tuple[_Mem, list, list, int]:
    """MC (a step's adapted text) from SNAP -> (its memory, R, I, the instructions carried out less LEAVE's own)"""
    from ..rift.packer import execute as X
    mem = _Mem(snap.w, snap.read)
    for lo, hi in garbage:
        for a in range(lo, hi, 4):
            mem.put(a, (rnd or random.Random(0)).getrandbits(32))
    mem.put(U.RET_WORD, X.LEAVE)
    R, I, S = list(snap.r), list(snap.i) + [0] * 8, [0]
    fns = mc.make(R, I, [], mem.get, mem.put, S)
    size = [len(c) for c in mc.code]
    at = {X.RETURN + k: mc.at[n] for n, k in mc.number.items()}
    b, count = mc.at[mc.entry], 0
    for _ in range(50_000_000):
        count += size[b]
        mc.visits[b] = mc.visits.get(b, 0) + 1
        b = fns[b]()
        if b < 0:
            to = -1 - b
            if to == X.LEAVE:
                return mem, R, I, count
            b = at[to]
    raise RuntimeError("the step never leaves")


def differ(snap: Snap, done: Done, mem: _Mem, R: list, I: list, live_out: tuple,
           skip: tuple[tuple[int, int], ...] = ()) -> list[str]:
    """what the text left that the model did not (memory words, then the registers in LIVE_OUT)"""
    def skipped(a: int) -> bool:
        return a == U.RET_WORD or any(lo <= a < hi for lo, hi in skip)
    out = []
    model = _Mem(done.w, snap.read)
    for a in sorted(set(done.w) | set(mem.w)):
        if not skipped(a) and model.get(a) != mem.get(a):
            out.append(f"word {a:#x}: model {model.get(a):#010x}, text {mem.get(a):#010x}")
    for x in live_out:
        got, want = (I[x[1]], done.i[x[1]]) if isinstance(x, tuple) else (R[x], done.r[x])
        if got & 0xFFFFFFFF != want & 0xFFFFFFFF:
            out.append(f"{x}: model {want:#x}, text {got:#x}")
    return out


@dataclasses.dataclass
class Case:
    name: str
    setting: int


def cases(name: str, settings: int) -> list[Case]:
    return [Case(name, k) for k in range(settings)]


def play(case: Case, blocks: int, hook: Callable[[Snap, Done], None], engine: str) -> None:
    """CASE in the model, BLOCKS blocks (engine_identity's notes); HOOK told of every step of machine ENGINE it runs"""
    import dsp_cost as DC
    import engine_identity as EI

    from ..md import core as MDK
    from ..md import voice as MDV
    from ..mnm import dpro as MNP
    from . import live as PL
    setups = {n: (f, s) for n, f, s in DC.cases()}
    fam, setup = setups[case.name]
    M = next(m for m in MDV.ALL if m.NAME == engine)
    was = {st: getattr(M, st) for st in U.STEPS if hasattr(M, st)}

    def wrap(st: str, fn):
        def step(p, L):
            snap = Snap(st, list(p.r), list(p.i), dict(p.mem.w), p.mem.read)
            fn(p, L)
            hook(snap, Done(list(p.r), list(p.i), dict(p.mem.w)))
        return step
    for st, fn in was.items():
        setattr(M, st, wrap(st, fn))
    try:
        rnd = random.Random(f"engine_identity/{case.name}/{case.setting}")
        h = PL.Harness()
        h.words[h.L.md.C["fill"]] = MDK.Z_N
        h.words.update(MNP.bench_words(h.L.md.mnm))
        setup(h)
        if case.setting:
            EI._vary(h, fam, rnd)
        note = 60.0
        for blk in range(blocks):
            note = EI.NOTES.get(blk % EI.BLOCKS, note)
            h.block(note=note, trig=blk % EI.BLOCKS in EI.NOTES)
    finally:
        for st, fn in was.items():
            setattr(M, st, fn)


def live_after(case: Case, blocks: int, engine: str, regs: list) -> bool:
    """does the model's output stay the same when REGS hold garbage right after each of ENGINE's steps? (then the base
    reads none of them before writing it)"""
    import dsp_cost as DC
    import engine_identity as EI

    from ..md import core as MDK
    from ..md import voice as MDV
    from ..mnm import dpro as MNP
    from . import live as PL

    def outputs(scramble: bool) -> list:
        setups = {n: (f, s) for n, f, s in DC.cases()}
        fam, setup = setups[case.name]
        M = next(m for m in MDV.ALL if m.NAME == engine)
        was = {st: getattr(M, st) for st in U.STEPS if hasattr(M, st)}
        g = random.Random(7)

        def wrap(fn):
            def step(p, L):
                fn(p, L)
                if scramble:
                    for x in regs:
                        if isinstance(x, tuple):
                            p.i[x[1]] = g.getrandbits(32)
                        else:
                            p.r[x] = g.getrandbits(32)
            return step
        for st, fn in was.items():
            setattr(M, st, wrap(fn))
        try:
            rnd = random.Random(f"engine_identity/{case.name}/{case.setting}")
            h = PL.Harness()
            h.words[h.L.md.C["fill"]] = MDK.Z_N
            h.words.update(MNP.bench_words(h.L.md.mnm))
            setup(h)
            if case.setting:
                EI._vary(h, fam, rnd)
            note, out = 60.0, []
            for blk in range(blocks):
                note = EI.NOTES.get(blk % EI.BLOCKS, note)
                out.append(h.block(note=note, trig=blk % EI.BLOCKS in EI.NOTES))
                out.append(sorted(h.mem.w.items()))
            return out
        finally:
            for st, fn in was.items():
                setattr(M, st, fn)
    return outputs(False) == outputs(True)


def snaps(case: Case, blocks: int, engine: str) -> Iterator[tuple[Snap, Done]]:
    got: list[tuple[Snap, Done]] = []
    play(case, blocks, lambda s, d: got.append((s, d)), engine)
    yield from got


def check(texts: dict[str, Any], case: Case, blocks: int, engine: str, live_out: tuple,
          garbage: tuple[tuple[int, int], ...] = (), seed: int = 1) -> tuple[list[str], dict[str, list[int]]]:
    """TEXTS: step -> (its Machine, skip: words not compared) -> (the first faults, step -> instructions a run)"""
    rnd = random.Random(seed)
    faults: list[str] = []
    cost: dict[str, list[int]] = {}
    for snap, done in snaps(case, blocks, engine):
        if snap.step not in texts:
            continue
        mc = texts[snap.step]
        mem, R, I, n = run_text(mc, snap, garbage, rnd)
        cost.setdefault(snap.step, []).append(n)
        bad = differ(snap, done, mem, R, I, live_out, garbage)
        if bad and len(faults) < 8:
            faults.append(f"{case.name}/{case.setting} {snap.step} run {len(cost[snap.step])}: {len(bad)} differ; " + "; ".join(bad[:3]))
    return faults, cost
