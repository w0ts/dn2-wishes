# SPDX-License-Identifier: AGPL-3.0-or-later
"""Two versions of one RIFT genie side by side (the faster ones against DN2-Rift's own program): the same frames block by block on
two memories, the 32 output words and the voice's state compared after each. The hot scratch (shared by every RIFT voice) and the
cold words hold garbage before every block, the clock's deadline can be met inside one."""
from __future__ import annotations

import dataclasses
import random
from collections.abc import Callable

import numpy as np

from . import bench as B
from . import genie as GN
from .fascia import program as FP_
from .perc.dsl import Mem


class Clock(Mem):
    """a memory where the word DEAD reads 1 once CUT samples of the block are out (the voice's own test of the clock is emit only)"""

    def __init__(self, read, dead: int | None):
        super().__init__(read)
        self.dead, self.cut, self.out, self.buf = dead, None, 0, 0

    def get(self, a: int) -> int:
        if a == self.dead and self.cut is not None and self.out >= self.cut and not self.w.get(a):
            self.w[a] = 1
        return super().get(a)

    def put(self, a: int, v: int) -> None:
        if 0 <= a - self.buf < 128:
            self.out += 1
        super().put(a, v)


@dataclasses.dataclass
class Block:
    knobs: list[int]
    note: float = 60.0
    trig: bool = False
    vel: int = 127
    off: bool = False
    cut: int | None = None                 # the deadline met after this many samples (a multiple of 4)


class Side:
    """one version on its own memory; USING: a context the version's code is chosen in"""

    def __init__(self, name: str, slot: int, using: Callable, dead: int | None = None):
        self.g, self.slot, self.using = B.GenieDsp(name), slot, using
        self.g.mem = Clock(self.g._read, dead)
        self.g.mem.buf = B.BUF0 + 128 * slot
        L, e = self.g.L, GN.ENGINES[name]
        voices = L.state + GN.VOICES * e.stride
        self.scratch = [*range(L.fl.scratch, L.fl.hot_end, 4), *range(voices, voices + e.cold_bytes, 4)]
        self.home, self.words = L.state + slot * e.stride, e.stride // 4

    def block(self, f: B.Frame, cut: int | None, garbage: random.Random) -> np.ndarray:
        for a in self.scratch:
            self.g.mem.w[a] = garbage.getrandbits(32)
        self.g.mem.cut, self.g.mem.out = cut, 0
        with self.using():
            return self.g.block(f, [self.slot])[self.slot].view(np.uint32)

    def voice(self) -> list[int]:
        return [self.g.mem.get(self.home + 4 * j) for j in range(self.words)]


def compare(name: str, blocks: list[Block], ours: Callable, theirs: Callable, state: Callable, slot: int = 0, seed: int = 1,
            dead: int | None = None) -> tuple[str | None, list[tuple[int, int]]]:
    """-> (what differed first, or None; the steps of each block, ours and theirs). STATE(theirs' voice words) -> [(name, the word's
    place in ours, its value)], the words a later block reads"""
    a, b = Side(name, slot, ours, dead), Side(name, slot, theirs, dead)
    steps = []
    for k, q in enumerate(blocks):
        f = B.Frame()
        f.slot(slot, a.g.P.TYPE, B.rides(name), B.words(name, q.knobs), q.note, q.trig, q.vel)
        if q.off:
            f.half(GN.OFF_WORD - FP_.FRAME, 1 << slot)
        x, y = (s.block(f, q.cut, random.Random(seed * 1000 + k + 7 * j)) for j, s in enumerate((a, b)))
        steps.append((a.g.steps, b.g.steps))
        if not np.array_equal(x, y):
            j = int(np.nonzero(x != y)[0][0])
            return f"block {k} sample {j}: {x[j]:#x}, not {y[j]:#x}", steps
        mine = a.voice()
        for what, at, v in state(b.voice()):
            if mine[at] != v:
                return f"block {k} {what}: {mine[at]:#x}, not {v:#x}", steps
    return None, steps
