# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which voices run as a pair, worked out each block (docs/design/dsp-load/voice-chain.md, section 14): a list of jobs for
pairs.py.

A stereo voice is a job of its own. Mono voices: two with the same filter type and routing; of what is left, two with the
same routing; a voice still left, with itself. A voice's state never moves, so its partner may change every block.

A voice's record, and a job (its first voice's record and the second voice's fields):
bits 0..3 the voice, 8..11 the second one, 12 STEREO, 13 ALONE, 14 always set (no record is 0), 16..18 the stages that come
after the filter (over, SRR, BW), 19..21 those that do not come before it, 24..26 the filter's type (7: none), 28..30 the
second voice's.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import design as D

SECOND, STEREO, ALONE, RECORD, AFTER, NOT_BEFORE, TYPE, TYPE_2 = 8, 12, 13, 14, 16, 19, 24, 28
ROUTED = {"OVER": 0, "SRR": 1, "BW": 2}         # a stage's bit in AFTER and NOT_BEFORE
NO_FILTER = 7
# the memory: a place a (routing, type), one a routing, the places that were used, the jobs and a 0 after them
WAITING, LEFT, PLACES, JOBS, MATCH_BYTES = 0x000, 0x100, 0x120, 0x160, 0x1A4
assert (D.OVER_ROUTE - D.SRR_ROUTE, D.BW_ROUTE - D.SRR_ROUTE) == (16, 32)
EACH = 0x01010101


def _nonzero(p: Prog, d: int, src: int) -> None:
    """Rd = 1 in each byte of Rsrc that is not 0. Uses R3"""
    p.e(f"R{d} = PASS R{src};")
    for by in (4, 2, 1):                        # (what crosses into the next byte lands above the bits still to be read)
        p.e(f"R3 = LSHIFT R{d} BY -{by};")
        p.e(f"R{d} = R{d} OR R3;")
    p.e(f"R3 = {EACH:#x};")
    p.e(f"R{d} = R{d} AND R3;")


def _odd(p: Prog) -> None:
    """R6 = four voices' AFTER and NOT_BEFORE bits from their routing bytes (R4 over, R5 SRR, R6 BW), whatever these hold"""
    p.e("R8 = R6 - R6;")
    for k, r in ((2, 6), (0, 4), (1, 5)):
        _nonzero(p, 1, r)
        p.e(f"R1 = LSHIFT R1 BY {3 + k};")
        p.e("R8 = R8 OR R1;")
        p.e(f"R3 = {EACH:#x};")
        p.e(f"R{r} = R{r} XOR R3;")
        _nonzero(p, 1, r)
        p.e("R1 = R1 XOR R3;", "1 where the byte is 1")
        if k:
            p.e(f"R1 = LSHIFT R1 BY {k};")
        p.e("R8 = R8 OR R1;")
    p.e("R6 = PASS R8;")


def _job(p: Prog, first: int, voice: int, kind: int, bit: int | None = None) -> None:
    """the job of Rfirst (a record) and the voice Rvoice of the type Rkind. Uses R1 R2"""
    p.e(f"R1 = LSHIFT R{voice} BY {SECOND};")
    p.e(f"R1 = R1 OR R{first};")
    p.e(f"R2 = LSHIFT R{kind} BY {TYPE_2};")
    p.e("R1 = R1 OR R2;")
    if bit is not None:
        p.e(f"R1 = BSET R1 BY {bit};")
    p.e("DM(I5, M6) = R1;")


def _with(p: Prog, first: int, second: int) -> None:
    """the job of two records. Uses R0 R1 R2"""
    p.e(f"R1 = FEXT R{second} BY 0:4;")
    p.e(f"R0 = FEXT R{second} BY {TYPE}:3;")
    _job(p, first, 1, 0, ALONE if first == second else None)


def _voices(p: Prog, at: D.Right) -> None:
    """the stereo voices' jobs, the pairs of one type and routing; R9 = how many voices are left in their places"""
    group, voice, plain = p.label("group"), p.label("voice"), p.label("plain")
    stereo, alone, pair, nxt = p.label("stereo"), p.label("alone"), p.label("pair"), p.label("next")
    for i, a in ((1, D.SRR_ROUTE), (2, at.memory + D.R_TYPE), (3, D.FILTER_TYPES), (5, at.match + JOBS), (0, at.match + PLACES)):
        p.e(f"I{i} = {a:#x};")
    p.e(f"M4 = {D.R_BYTES // 4:#x};")
    p.e(f"R10 = DM({at.mask:#x});", "the stereo voices")
    p.e(f"R14 = {at.match + WAITING:#x};")
    for r, k in ((15, 0xFE * EACH), (13, NO_FILTER), (12, 0xFFFFFFF8), (11, 0), (9, 0), (7, 0)):
        p.e(f"R{r} = {k:#x};")
    p.place(group)
    p.e(f"R4 = DM({(D.OVER_ROUTE - D.SRR_ROUTE) // 4}, I1);", "four voices' routing bytes")
    p.e(f"R6 = DM({(D.BW_ROUTE - D.SRR_ROUTE) // 4}, I1);")
    p.e("R5 = DM(I1, M6);")
    p.e("R0 = R4 OR R5;")
    p.e("R0 = R0 OR R6;")
    p.e("R0 = R0 AND R15;")
    p.jump("EQ", plain)
    _odd(p)
    p.jump("", voice)
    p.place(plain)                              # each 0 or 1: what is not before the filter is after it
    p.e("R5 = LSHIFT R5 BY 1;")
    p.e("R4 = R4 OR R5;")
    p.e("R6 = LSHIFT R6 BY 2;")
    p.e("R4 = R4 OR R6;")
    p.e("R5 = LSHIFT R4 BY 3;")
    p.e("R6 = R4 OR R5;")
    p.place(voice)
    p.e("R8 = DM(I3, M6);", "the filter's type")
    p.e("R0 = R8 AND R12;")
    p.e("IF NE R8 = R13;")
    p.e("R1 = FEXT R6 BY 0:8;")
    p.e("R6 = LSHIFT R6 BY -8;")
    p.e(f"R3 = LSHIFT R1 BY {AFTER};")
    p.e("R3 = R3 OR R7;")
    p.e(f"R0 = LSHIFT R8 BY {TYPE};")
    p.e("R3 = R3 OR R0;")
    p.e(f"R3 = BSET R3 BY {RECORD};")
    p.e("R0 = FEXT R10 BY 0:1;")
    p.e("R10 = LSHIFT R10 BY -1;")
    p.e("R0 = PASS R0;")
    p.jump("NE", stereo)
    p.e("DM(I2, M4) = R11;", "mono: a right side starts again from the left's state")
    p.e("R0 = FEXT R1 BY 0:3;")
    p.e("R2 = FEXT R1 BY 3:3;")
    p.e("COMP(R0, R2);")
    p.jump("NE", alone)
    p.e("R0 = LSHIFT R0 BY 5;")
    p.e("R2 = LSHIFT R8 BY 2;")
    p.e("R0 = R2 + R0;")
    p.e("R0 = R14 + R0;")
    p.e("I4 = R0;", "the place of its routing and type")
    p.e("R4 = DM(0, I4);")
    p.e("R4 = PASS R4;")
    p.jump("NE", pair)
    p.e("DM(0, I4) = R3;", "it waits there")
    p.e("DM(I0, M6) = R0;")
    p.e("R9 = R9 + 1;")
    p.jump("", nxt)
    p.place(pair)
    p.e("DM(0, I4) = R11;")
    p.e("R9 = R9 - 1;")
    _job(p, 4, 7, 8)
    p.jump("", nxt)
    p.place(stereo)
    p.e("R0 = DM(I2, M4);", "(to the next voice's)")
    _job(p, 3, 7, 8, STEREO)
    p.jump("", nxt)
    p.place(alone)
    _job(p, 3, 7, 8, ALONE)
    p.place(nxt)
    p.e("R7 = R7 + 1;")
    p.e("R0 = FEXT R7 BY 0:2;")
    p.e("R0 = PASS R0;")
    p.jump("NE", voice)
    p.e(f"R0 = {D.VOICES:#x};")
    p.e("COMP(R7, R0);")
    p.jump("LT", group)


def _leftover(p: Prog, at: D.Right) -> None:
    """the voices still in their places (R9: how many): two of one routing, then each alone. Every place is 0 again after"""
    place, hold, alone, none, done = p.label("place"), p.label("hold"), p.label("self"), p.label("none"), p.label("matched")
    p.e("R9 = PASS R9;")
    p.jump("EQ", done)
    p.e(f"I0 = {at.match + PLACES:#x};")
    p.e(f"R14 = {at.match + LEFT:#x};")
    p.place(place)
    p.e("R0 = DM(I0, M6);")
    p.e("I4 = R0;")
    p.e("R4 = DM(0, I4);")
    p.e("R4 = PASS R4;")
    p.jump("EQ", place)                         # (paired since; R9 counts those that are there)
    p.e("DM(0, I4) = R11;")
    p.e(f"R0 = FEXT R4 BY {AFTER}:3;")
    p.e("R0 = LSHIFT R0 BY 2;")
    p.e("R0 = R14 + R0;")
    p.e("I4 = R0;", "its routing's")
    p.e("R3 = DM(0, I4);")
    p.e("R3 = PASS R3;")
    p.jump("EQ", hold)
    p.e("DM(0, I4) = R11;")
    _with(p, 3, 4)
    skip = p.label("skip")
    p.jump("", skip)
    p.place(hold)
    p.e("DM(0, I4) = R4;")
    p.place(skip)
    p.e("R9 = R9 - 1;")
    p.jump("NE", place)
    p.e("I4 = R14;")
    p.e("R9 = 0x8;")
    p.place(alone)
    p.e("R3 = DM(I4, M6);")
    p.e("R3 = PASS R3;")
    p.jump("EQ", none)
    p.e("DM(-1, I4) = R11;")
    _with(p, 3, 3)
    p.place(none)
    p.e("R9 = R9 - 1;")
    p.jump("NE", alone)
    p.place(done)


def jobs(p: Prog, at: D.Right) -> None:
    """the block's jobs at AT.match + JOBS, a 0 after the last"""
    _voices(p, at)
    _leftover(p, at)
    p.e("DM(I5, M6) = R11;")


def plan(rows: list[tuple[int, int, int, int]], stereo: int) -> list[tuple[int, int]]:
    """what `jobs` must find, for the checks: ROWS the voices' (type, over, SRR, BW routing bytes), STEREO the mask -> (voice,
    second voice) a job, a stereo voice or one alone with itself, sorted"""
    out: list[tuple[int, int]] = []
    places: dict[tuple, int] = {}
    waited: list[tuple] = []                    # the places in the order they were used, some twice
    for v, (kind, *route) in enumerate(rows):
        key = (kind if 0 <= kind < NO_FILTER else NO_FILTER, *route)
        if stereo >> v & 1 or max(route) > 1:
            out.append((v, v))
        elif key in places:
            out.append((places.pop(key), v))
        else:
            places[key] = v
            waited.append(key)
    left: dict[tuple, int] = {}
    for key, v in ((k, places[k]) for k in dict.fromkeys(waited) if k in places):
        if key[1:] in left:
            out.append((left.pop(key[1:]), v))
        else:
            left[key[1:]] = v
    return sorted([*out, *((v, v) for v in left.values())])


def read(words: list[int]) -> list[tuple[int, int]]:
    """the jobs in memory, as `plan` gives them"""
    out = []
    for w in words:
        if not w:
            break
        out.append((w & 15, w >> SECOND & 15))
    return sorted(out)
