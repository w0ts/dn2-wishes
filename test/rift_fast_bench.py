# SPDX-License-Identifier: AGPL-3.0-or-later
"""A RIFT engine's faster version beside DN2-Rift's own program, block by block: every output word and what the voice keeps, with the
scratch memory full of garbage before each block (test_rift_strata_fast.py)."""
from __future__ import annotations

import random
from collections.abc import Callable

import numpy as np

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift.fascia import program as FP

Kept = Callable[["B.GenieDsp", int], dict[str, int]]


def garbage(r: random.Random, d: B.GenieDsp) -> None:
    """D's hot area as another machine's voice may have left it: any words, the bit patterns floats dislike among them"""
    for a in range(d.L.scratch, d.L.fl.hot_end, 4):
        d.mem.put(a, r.choice((0x7F800000, 0xFFC00001, 0xFFFFFFFF, r.getrandbits(32), r.getrandbits(32), r.getrandbits(32))))


class Pair:
    """the two on slot SLOT; HOT: where the shared area lies (it is placed on 4 bytes)"""

    def __init__(self, name: str, slot: int = 0, hot: int | None = None, kept: Kept | None = None, seed: int = 1) -> None:
        self.name, self.slot, self.kept = name, slot, kept
        places = {0: 0x200EA000, 1: hot, 2: 0x81600000} if hot else None
        self.ours, self.rift = B.GenieDsp(name, True, places), B.GenieDsp(name, False, places)
        self.r, self.most, self.peak = random.Random(seed), 0, 0.0

    def block(self, knobs: list[int], note: float, trig: bool, vel: int = 127, off: bool = False) -> str:
        """one block -> what differs ("" when nothing does)"""
        out = []
        for d in (self.ours, self.rift):
            f = B.Frame()
            f.slot(self.slot, GN.ENGINES[self.name].program.TYPE, B.rides(self.name), B.words(self.name, knobs), note, trig, vel)
            if off:
                f.half(GN.OFF_WORD - FP.FRAME, 1 << self.slot)
            garbage(self.r, d)
            out.append(d.block(f, [self.slot])[self.slot])
        a, b = out
        self.most, self.peak = max(self.most, self.ours.steps), max(self.peak, float(np.abs(b).max()))
        bad = np.flatnonzero(a.view(np.uint32) != b.view(np.uint32))
        if len(bad):
            return f"sample {bad[0]}: {a[bad[0]]!r}, RIFT's {b[bad[0]]!r}"
        if self.kept:
            mine, his = self.kept(self.ours, self.slot), self.kept(self.rift, self.slot)
            return next((f"the voice's {k}: {v:#x}, RIFT's {his[k]:#x}" for k, v in mine.items() if v != his[k]), "")
        return ""


def play(pair: Pair, knobs_of: Callable[[int], list[int]], events: dict[int, tuple[float, int]], blocks: int,
         offs: tuple[int, ...] = ()) -> str:
    """BLOCKS blocks, EVENTS: block -> (note, velocity) -> the first difference"""
    note, vel = 60.0, 127
    for k in range(blocks):
        note, vel = events.get(k, (note, vel))
        bad = pair.block(knobs_of(k), note, k in events, vel, k in offs)
        if bad:
            return f"block {k}: {bad}"
    return ""
