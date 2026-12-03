# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2's passes in run mode (dnfw.filter2.program): the contract f2.asm is held to, bit for bit, by the SHARC
runner's f2dsp step. `Image` builds a synthetic memory for the host tests: the 16 slots' blocks and pointers, their
notes, the envelopes' levels (negated, as the DSP keeps them), stock's filter-envelope tables, the frame's trigger and
gate-off masks and its note triggers, the A2 mix tables, the ColdFire's words. `Env` is the envelope's law in plain Python (stock's 0xb80896,
design.py), the reference the f2env runner step holds stock's and ours to."""

from __future__ import annotations

import os
import pathlib
import struct

from ..engines.analog2.filters import live as A2L
from ..perc.dsl import Mem, Prog, bits
from . import design as D
from . import program as P

BUF_AT = 0x2D0000                               # the slots' blocks in the test memory (as the A2 pass's tests)
PKT = 0x2C0000                                  # the ColdFire's header words in the test memory
SLOTS = 0x2C1000                                # its slot words (design.slots_off on the DSP)


class Image:
    def __init__(self):
        self.mem = Mem()
        for a, v in A2L.state_words().items():      # the A2 mix tables (and the A2 pass's zeros), shared
            self.mem.put(a, v)
        for s in range(16):
            self.mem.put(D.BUFFERS + 4 * s, BUF_AT + 128 * s)
            self.note(s, 60.0)                  # (the envelopes' state: zeros, as the DSP's fill block leaves it)
        for base, words in zip((D.T_ATK, D.T_CO, D.T_DEL), tables()):
            for k, w in enumerate(words):
                self.mem.put(base + 4 * k, w)
        self.masks(0, 0)
        self.notes(0)
        self.mem.put(PKT, 0)

    def masks(self, trig: int, off: int) -> None:
        """the frame's filter-envelope trigger (+38) and gate-off (+40) masks this block, bit s = slot s"""
        self.mem.put(D.TRIG_WORD, (trig & 0xFFFF) << D.TRIG_SHIFT)
        self.mem.put(D.OFF_WORD, (off & 0xFFFF) << D.OFF_SHIFT)

    def notes(self, trig: int) -> None:
        """the frame's note trigger mask (+34) this block, bit s = slot s (filter 1's ANALOG machine's envelope: a2f)"""
        self.mem.put(D.NOTE_WORD, (trig & 0xFFFF) << D.NOTE_SHIFT)

    def note(self, s: int, semis: float) -> None:
        self.mem.put(D.NOTES + 4 * s, bits(semis))

    def env(self, s: int, level: float) -> None:
        """slot s's envelope level (0..1), stored negated as the DSP keeps it (its stage as it is)"""
        self.mem.put(D.STATE + D.SLOT_BYTES * s + 4 * D.ELVL, bits(-level))

    def env_state(self, s: int) -> tuple[float, int, int]:
        """slot s's envelope: (level negated, stage, delay count)"""
        b = D.STATE + D.SLOT_BYTES * s
        return (struct.unpack("<f", struct.pack("<I", self.mem.get(b + 4 * D.ELVL)))[0], self.mem.get(b + 4 * D.ESTG),
                self.mem.get(b + 4 * D.ECNT))

    def buffer(self, s: int, xs) -> None:
        for i, x in enumerate(xs):
            self.mem.put(BUF_AT + 128 * s + 4 * i, bits(x))

    def read(self, s: int) -> list[float]:
        return [struct.unpack("<f", struct.pack("<I", self.mem.get(BUF_AT + 128 * s + 4 * i)))[0] for i in range(32)]

    def words(self, on: int, par: int, slots: dict, magic: bool = True) -> None:
        """the ColdFire's words: ON and PAR bits, slots {s: design.pack_slot(...) args as a dict}"""
        self.mem.put(PKT, (D.MAGIC if magic else 0) | 1)
        self.mem.put(PKT + 4, (on & 0xFFFF) | (par & 0xFFFF) << 16)
        for s in range(16):
            ws = D.pack_slot(**slots[s]) if s in slots else (0,) * D.SLOT_PKT
            for k, w in enumerate(ws):
                self.mem.put(SLOTS + 4 * (D.SLOT_PKT * s + k), w)


def run(mem: Mem) -> Prog:
    return P.run(mem, PKT, SLOTS)


def cap(mem: Mem) -> Prog:
    return P.run_cap(mem, PKT)


# -- the envelope's law, in plain Python ----------------------------------------------------------------------------

def _f(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def _fb(b: int) -> float:
    return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]


def record_float(k: int) -> float:
    """the record's float of knob K (0..127) as stock's unpack makes it: float(k << 8) x 1/32512 (one rounding)"""
    return _f(float(k << 8) * _fb(D.REC_SCALE_BITS))


def index(k: int) -> int:
    """a knob's table index, stock's: trunc(record float x 127.0)"""
    import math
    return int(math.trunc(_f(record_float(k) * 127.0)))


_TABLES: list = []


def tables() -> tuple[list[int], list[int], list[int]]:
    """stock 1.12's T_ATK, T_CO, T_DEL (128 words each) from its section 7 (DT2_SECTIONS); without it (a host test with
    no image) stand-ins of the same shape: an attack step -1/(1 + k(k+1)/2), a coefficient -(1 - 2^(-1 - k/8)),
    a delay 32 k samples"""
    if _TABLES:
        return _TABLES[0]
    sec = os.environ.get("DT2_SECTIONS")
    if sec and (pathlib.Path(sec) / "section_7_BLOB.bin").exists():
        from ..image import bootstream as BS
        from ..waverider import dsp
        data = (pathlib.Path(sec) / "section_7_BLOB.bin").read_bytes()
        out = tuple(list(struct.unpack("<128I", BS.read_span(data, dsp.dm_to_load(t), 512)))
                    for t in (D.T_ATK, D.T_CO, D.T_DEL))
    else:
        def fb(x: float) -> int:
            return struct.unpack("<I", struct.pack("<f", x))[0]
        out = ([fb(-1.0 / (1 + k * (k + 1) / 2)) for k in range(128)],
               [fb(-(1.0 - 2.0 ** (-1 - k / 8.0))) if k else 0 for k in range(128)],
               [32 * k for k in range(128)])
    _TABLES.append(out)
    return out


class Env:
    """one slot's envelope, stock's law (0xb80896): step(trig, off, knobs) once a block, TRIG and OFF the masks stock
    takes this block (the frame's of the block before: wr_f2 keeps them a block)"""

    def __init__(self, level: float = 0.0, stage: int = 0, count: int = 0):
        self.level, self.stage, self.count = _f(level), stage, count

    def step(self, trig: bool, off: bool, atk: int, dec: int, sus: int, rel: int, dly: int, rset: bool) -> float:
        t_atk, t_co, t_del = tables()
        if trig:
            self.stage = 3 if dly else 2
            self.count = 0
            if rset:
                self.level = 0.0
        elif off:
            self.stage = 0
        if self.stage >= 4:
            self.level = 0.0
        elif self.stage == 3:
            self.count += D.BLOCK
            if t_del[index(dly)] <= self.count:
                self.stage = 2
        elif self.stage == 2:
            # (a trigger's own block: stock's ATK word holds the slot's number, a float ~0: index 0)
            x = _f(self.level + _fb(t_atk[index(0 if trig else atk)]))
            if x > -1.0:
                self.level = x
            else:
                self.level, self.stage = -1.0, 1
        elif self.stage == 1:
            t = _fb(t_co[index(dec)])
            self.level = _f(_f(self.level * _f(-t)) - _f(_f(t + 1.0) * record_float(sus)))
        else:
            self.level = _f(self.level * _f(-_fb(t_co[index(rel)])))
        return self.level
