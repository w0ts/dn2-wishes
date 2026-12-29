# SPDX-License-Identifier: AGPL-3.0-or-later
"""THRU's words (dnfw.thru.genie): the base's words the genie reads, its knobs, levels, area layout and tables, and the
frame words the bench and the tests give it. The source's words (the taps, their levels) are the shared source
selector's (dnfw.srcsel)."""
from __future__ import annotations

import dataclasses
import struct

from .. import srcsel as S
from ..perc.dsl import f32

# -- the base's words (the walk's contract; each is inside a lamp ABI import block, which abipack finds) -----------------
FRAME = 0x25C48C                     # the frame copy (dnfw.waverider; perc.machines FRAME)
BUFFERS = 0x254A60                   # a pointer a slot to its 32-sample buffer (dnfw.rift.walk BUFFERS)
T_WORD, RET_WORD, FRESH_WORD = 0x26FC04, 0x26FC08, 0x26FC0C       # dnfw.rift.walk
BLOCKS = 0x2DE118                    # block_count.asm's counter (dnfw.rift.walk BLOCKS)
TRIG_WORD = 0x25C4AC                 # the frame's note triggers, high half, bit 16 + slot (fascia.program)
TRACK_OF = 0xA5A                     # the frame's slot -> track halves (rift.contact.program TRACK_OF)
# the stereo path (dnfw.sampler.stereo.allowed's list; the voice chain: dnfw.voicechain.live)
VC_MASK = 0x301C80                   # live.MASK: bit v, voice v plays a stereo block
VC_BLOCKS = 0x200E8800               # live.BLOCKS: the right sides, 128 B a voice
PRE_TAB = 0x31A880                   # inserts.program.PRE_TAB: a word a track, an insert before the chain
A2_FTYPE = FRAME + 180               # analog2.filters.program FTYPE: 16 x s16, the ColdFire filter type
A2_ROUTE = 0x257898                  # analog2.filters.program ROUTE: 16 x s16, the track each slot plays
A2_TYPES = (7, 11)                   # analog2.filters.design TYPES: min, max
BLOCK = 32
TRACKS = 16

# -- the knobs: name -> (frame slot, its choices or (), its rest k) -------------------------------------------------------
# SRC: the shared selector's 24 choices (srcsel.CHOICES: OFF, T1..T16, MAIN, IN, CUST, USB, CHO, DEL, REV), so the
# ColdFire's CUST picker (csrc/srcsel/pick.c) finds the machine. MAIN and the three send returns are refused: each can hold
# THRU's own output (MAIN always; CHO, DEL, REV when THRU's track sends to them), a loop back that grows with GAIN. SRC at
# one of them is silent, and CUST's bits for them are taken out. CUST's mask is the four CST knobs' (srcsel.CUST_LABELS)
SRC_NAMES = S.CHOICES
REFUSED_BITS = sum(1 << b for b in (S.MAIN_BIT, S.CHO_BIT, S.DEL_BIT, S.REV_BIT))   # never mixed into THRU (CUST's too)
GAIN_DB = tuple(range(-24, 25, 2))   # 25 steps of 2 dB
GAIN_NAMES = tuple(f"{d:+d}" if d else "0" for d in GAIN_DB)
MONO_NAMES = ("OFF", "ON")
LAYR_NAMES = ("OFF", "ON")


def middle(i: int, n: int) -> int:
    """choice I of N as the middle k of its span (lampdesc's rule: names[min((k * n) >> 7, n - 1)])"""
    ks = [k for k in range(128) if min((k * n) >> 7, n - 1) == i]
    return (ks[0] + ks[-1]) // 2


def choice_of(k: int, n: int) -> int:
    return min((k * n) >> 7, n - 1)


KNOBS = {
    "SRC": (26, SRC_NAMES, middle(1, len(SRC_NAMES))),             # T1
    "GAIN": (27, GAIN_NAMES, middle(GAIN_DB.index(0), len(GAIN_DB))),   # 0 dB
    "MIX": (28, (), 127),                                         # processed only: the source heard through THRU alone
    "MONO": (29, MONO_NAMES, middle(0, 2)),                       # stereo
    "LAYR": (30, LAYR_NAMES, middle(1, 2)),                       # a trig on either track plays both
    # CUST's mask, the shared selector's four knobs (srcsel CUST_LABELS, tops CUST_TOPS); the CUST picker sets them
    **{name: (31 + k, (), 0) for k, name in enumerate(S.CUST_LABELS)},
}
PAGE = ("SRC", "GAIN", "MIX", "MONO", "LAYR", *S.CUST_LABELS)
TOPS = dict(zip(S.CUST_LABELS, S.CUST_TOPS))                # a knob's top when not 127
J_SRC, J_MIX, J_LAYR = (PAGE.index(n) for n in ("SRC", "MIX", "LAYR"))

# -- the area words --------------------------------------------------------------------------------------------------------
C_WORDS = ("t", "k146", "trk", "src", "mask", *(f"cst{k}" for k in range(len(S.CUST_LABELS))), "gnew", "mono", "out",
           "right", "stereo", "vba", "twa", "mode", "mblk", "mcur", "mprev")    # (cst*: the CST knobs, CUST's mask in parts)
TW = ("own", "ownb")                 # a track's: the slot + 1 that plays it (0 none), the block it last played in
TW_WORDS = 4
VW = ("g", "was")                    # a slot's: the gain it last played at, 1 when it played its track the call before
VW_WORDS = 4
MODE_SILENT, MODE_PLAY, MODE_FADE = 0, 1, 2
# the const area: GAIN's factors
T_GAIN = 0
CONST_BYTES = 4 * 32


def gain_of(i: int) -> float:
    return f32(10.0 ** (GAIN_DB[i] / 20.0))


def const_bytes() -> bytes:
    gains = [gain_of(i) for i in range(len(GAIN_DB))] + [0.0] * (32 - len(GAIN_DB))
    out = struct.pack("<32f", *gains)
    assert len(out) == CONST_BYTES
    return out


@dataclasses.dataclass(frozen=True)
class Layout:
    a0: int                              # area 0's place (DM address)
    a1: int                              # area 1's (the tables)
    a2: int = 0                          # area 2's: the selector's summed block (srcsel.mix_area, L1, shared)

    @property
    def C(self) -> dict[str, int]:
        return {n: self.a0 + 4 * k for k, n in enumerate(C_WORDS)}

    @property
    def tw(self) -> int:                 # the tracks' words
        return self.a0 + 4 * ((len(C_WORDS) + 3) & ~3)

    @property
    def vw(self) -> int:                 # the slots' words
        return self.tw + 4 * TW_WORDS * TRACKS

    @property
    def blk(self) -> int:                # the source's block, as srcsel.mix sums it: L 32 floats, R 32 (area 2)
        return self.a2

    @property
    def end(self) -> int:
        return self.vw + 4 * VW_WORDS * 16


def area0_bytes() -> int:
    return Layout(0, 0).end


def frame_words(slots: dict[int, dict], trig_mask: int = 0) -> dict[int, int]:
    """the frame copy's words for SLOTS (slot -> {"track", knob name: k}), the trig bits"""
    halves: dict[int, int] = {}
    for t, s in slots.items():
        halves[TRACK_OF + 2 * t] = s.get("track", t)
        for name, (slot, _c, rest) in KNOBS.items():
            halves[168 + 2 * slot + 146 * t] = s.get(name, rest) << 8
    words: dict[int, int] = {}
    for off, h in halves.items():
        a = FRAME + off
        w = a & ~3
        sh = 16 * ((a & 2) >> 1)
        words[w] = (words.get(w, 0) & ~(0xFFFF << sh)) | (h & 0xFFFF) << sh
    words[TRIG_WORD] = (trig_mask & 0xFFFF) << 16
    return words
