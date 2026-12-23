# SPDX-License-Identifier: AGPL-3.0-or-later
"""A PARA chord's level into the pre pass's inserts (2026-12-22, the User on the DN2: FOLD on a PARA track "sounds very
different", turning FOLD off cured it; "the FX should be driven somewhat the same whether we have 1 or more voice in
para or normal", "the level in of insert should take -3db per voice (and we re up by +3db after the inserts)").

A PARA chord plays on one voice slot, its leader, summed at full level ("louder with more notes", the User's 2026-11-15
choice: docs/design/dsp-load/paraphonic.md). The pre pass (dnfw.inserts.program: INSERT 1 and the FX swaps, FUZZ, FOLD,
TAPE, DIST ...) runs on the leader's block, so a chord of n notes drove them about sqrt(n) times harder than one note.
Now, on a slot whose block the pass takes into L1 (block_in, a track with a record the pre pass runs):

  gain_in(n) = 10^(-DB x log2(n) / 20) before the slot's inserts (DB = 3 dB a doubling: 1 / sqrt(n) exactly),
  gain_out(n) = 1 / gain_in(n) after them (block_out), so the dry and any insert that is linear in level are as before.

n (`count`): the notes the leader renders this block that are not fading: the places with a playing shadow (para OWN,
which PARA's prepass sets earlier in the same block, a new shadow in its first block too), plus the leader's own note
while it does not fade (its ROLE FADE bits 0); at least 1, at most N_MAX (para.PITCHES: the ColdFire keeps 8). A note
that fades out (dropped for a newer one, its chord gone: 6 halves, ~2 ms) no longer counts; a held chord's count does
not move when its keys are let go (HOLD keeps the note-offs back until the last). A slot with no chord (PARA OFF, any
other engine, no PARA lamp loaded: OWN and ROLE zero) counts 1.

A change of n is ramped across the block (no step): the slot's n of the last block (N_PREV, one word a slot) to this
block's, as a geometric ramp (an even step in dB): sample k gets gain_in(prev) x r^k in, gain_out(prev) x r^-k out,
r = (gain_in(n) / gain_in(prev))^(1/32). A note-on on the slot (the frame's note-on bit, PERC's TRIG_WORD) starts at
its own n (no ramp from the slot's last note, which is cut). n 1 and the last block's 1: no multiply at all, the plain
copies, so one note, PARA OFF and every other engine are bit for bit as before (the stockout step).

Cost: a slot with no chord pays the count (~40 instructions) once a block in each pass that takes its block; a PARA
leader with n > 1 also two multiplies a sample in (the sample and the ramp) and two out (~140 a block). The post pass
(CHOR, WIDE, JUNO: linear in level) is unchanged: a gain in and back out would only add rounding.

Memory: AREA, after the post pass's WIDE table in its L1 claim (dnfw.inserts.post.state_bytes appends state_bytes()
here, loaded with the code, so zeros after every DSP load): N_PREV[16], the block's out gain and ratio, then four
tables of N_MAX + 1 float32 (index n; 0 and 1 are 1.0).
"""

from __future__ import annotations

import math
import struct

from ..engines.analog2 import para as PARA
from ..perc.dsl import Prog

DB = 10.0 * math.log10(2.0)      # "3 dB" a doubling of the chord's notes (3.0103: 1 / sqrt(n) exactly); tune here
N_MAX = PARA.PITCHES             # a chord's notes that play (8)
BLOCK = 32

AREA = 0x2E3EE4                  # dnfw.inserts.post: WD_TAB's end (post.py asserts it)
N_PREV = AREA                    # [16]: the slot's n last block (0: none yet, as 1)
GO = N_PREV + 4 * 16             # block_out's first gain (float), 0: no gain this slot (the plain copy)
RO = GO + 4                      # block_out's ratio a sample
TAB = RO + 4
ROWS = N_MAX + 1                 # each table's entries, index n = 0 .. N_MAX
T_GI, T_GO, T_E, T_EI = 0, ROWS, 2 * ROWS, 3 * ROWS   # word offsets from TAB: gain_in, gain_out, their 32nd roots
END = TAB + 4 * 4 * ROWS
assert END <= 0x2E4044           # (the bus FDN8 stores start at 0x2E4050: dnfw.inserts.bus.FD_L1)


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def gain_in(n: int) -> float:
    """the float32 gain into the inserts for N notes (1.0 for 0 and 1)"""
    return 1.0 if n <= 1 else f32(10.0 ** (-DB * math.log2(n) / 20.0))


def gain_out(n: int) -> float:
    return 1.0 if n <= 1 else f32(1.0 / gain_in(n))


def tables() -> list[float]:
    gi = [gain_in(n) for n in range(ROWS)]
    go = [gain_out(n) for n in range(ROWS)]
    return gi + go + [f32(g ** (1.0 / BLOCK)) for g in gi] + [f32(g ** (1.0 / BLOCK)) for g in go]


def state_bytes() -> bytes:
    """AREA's payload: N_PREV, GO and RO zero, then the tables"""
    t = tables()
    return bytes(TAB - AREA) + struct.pack(f"<{len(t)}f", *t)


def put_tables(mem) -> None:
    """the tables into a model's memory (on the DSP: state_bytes, loaded with the post pass's claim)"""
    for k, x in enumerate(tables()):
        mem.put(TAB + 4 * k, struct.unpack("<I", struct.pack("<f", x))[0])


def _count(p: Prog, t_word: int) -> None:
    """R4 = n this block for the slot in T_WORD, R5 = the n its ramp starts from (N_PREV, or n after a note-on on the
    slot); N_PREV[slot] = n. Clobbers R0..R3, R8, R9, R12, I4"""
    from ..perc import program as PP
    p.ld(8, t_word)
    p.lsh(1, 8, 2)                               # 4 slot
    p.iconst(12, PARA.ROLE)
    p.iop(2, 12, "+", 1)
    p.seti(4, 2)
    p.ldi(0, 0, 4)                               # ROLE[slot]
    p.lsh(0, 0, -PARA.FADE_SHIFT)
    p.iconst(12, 7)
    p.iop(0, 0, "AND", 12)
    p.iconst(9, 0)
    p.ifz(0, "EQ", lambda: p.iconst(9, 1))       # R9: its own note plays (no fade)
    p.iconst(12, PARA.OWN)
    p.iop(2, 12, "+", 1)
    p.seti(4, 2)
    p.ldi(0, 0, 4)                               # OWN[slot]: the places with a playing shadow (bits 1..9)
    p.lsh(3, 0, -1)                              # the set bits, by halves (10 bits)
    p.iconst(12, 0x155)
    p.iop(3, 3, "AND", 12)
    p.iop(0, 0, "-", 3)
    p.lsh(3, 0, -2)
    p.iconst(12, 0x333)
    p.iop(3, 3, "AND", 12)
    p.iop(0, 0, "AND", 12)
    p.ipass(12, 3)
    p.iop(0, 12, "+", 0)
    p.lsh(3, 0, -4)
    p.ipass(12, 3)
    p.iop(0, 12, "+", 0)
    p.iconst(12, 0x0F0F)
    p.iop(0, 0, "AND", 12)
    p.lsh(3, 0, -8)
    p.ipass(12, 3)
    p.iop(0, 12, "+", 0)
    p.iconst(12, 0x1F)
    p.iop(0, 0, "AND", 12)
    p.iop(4, 9, "+", 0)                          # n = own note + playing shadows
    p.iconst(12, 1)
    p.iop(4, 4, "MAX", 12)
    p.iconst(12, N_MAX)
    p.iop(4, 4, "MIN", 12)
    p.iconst(12, N_PREV)
    p.iop(2, 12, "+", 1)
    p.seti(4, 2)
    p.ldi(5, 0, 4)                               # its n last block (0 at power-on: as 1)
    p.iconst(12, 1)
    p.iop(5, 5, "MAX", 12)
    p.sti(0, 4, 4)
    p.ld(0, PP.TRIG_WORD)                        # a note-on on the slot this block: no ramp from its last note
    p.lsh(0, 0, -16)
    p.iconst(3, 1)
    p.float_(3, 3, 8)
    p.trunc(3, 3)                                # 1 << slot
    p.iop(0, 0, "AND", 3)
    p.ifz(0, "NE", lambda: p.ipass(5, 4))


def _table(p: Prog, d: int, n: int, off: int) -> None:
    """Rd = table word OFF + Rn. Clobbers R12, R13, I4"""
    p.lsh(13, n, 2)
    p.iconst(12, TAB + 4 * off)
    p.iop(13, 12, "+", 13)
    p.seti(4, 13)
    p.ldi(d, 0, 4)


def _scaled(p: Prog, g: int, r: int) -> None:
    """32 words from I0 to I1, each times Fg, Fg times Fr after each. Clobbers R0, R11, I0, I1, Fg"""
    def one():
        p.ldpost(0, 0)
        p.fop(0, 0, "*", g)
        p.stpost(1, 0)
        p.fop(g, g, "*", r)
    p.loop_r(11, BLOCK, one)


def copy_in(p: Prog, t_word: int, copy32) -> None:
    """block_in's copy (I0 the slot's DDR block, I1 LBUF): the plain COPY32 while n is 1 and was 1; else the block times
    the ramp to gain_in(n), and GO, RO set for copy_out. Clobbers R0..R6, R8, R9, R11..R13, I0, I1, I4"""
    _count(p, t_word)
    p.iconst(12, 1)
    p.iop(6, 4, "-", 12)
    p.iop(3, 5, "-", 12)
    p.iop(6, 6, "OR", 3)                         # 0: n 1 and 1 last block

    def plain():
        p.iconst(0, 0)
        p.st(GO, 0)
        copy32()

    def gained():
        _table(p, 1, 5, T_GI)                    # gain_in(prev)
        _table(p, 6, 5, T_GO)
        p.st(GO, 6)                              # gain_out(prev)
        p.fconst(2, 1.0)
        p.fconst(3, 1.0)

        def ramp():
            _table(p, 2, 4, T_E)
            _table(p, 0, 5, T_EI)
            p.fop(2, 2, "*", 0)                  # r in: (gain_in(n) / gain_in(prev))^(1/32)
            _table(p, 3, 4, T_EI)
            _table(p, 0, 5, T_E)
            p.fop(3, 3, "*", 0)                  # r out
        p.if_(4, "NE", 5, ramp, kind="i")
        p.st(RO, 3)
        _scaled(p, 1, 2)
    p.ifz(6, "EQ", plain, gained)


def copy_out(p: Prog, copy32) -> None:
    """block_out's copy (I0 LBUF, I1 the slot's DDR block): COPY32 when copy_in left no gain, else the block times the
    ramp to gain_out(n). Clobbers R0..R2, R11, I0, I1"""
    p.ld(1, GO)

    def gained():
        p.ld(2, RO)
        _scaled(p, 1, 2)
    p.ifz(1, "EQ", copy32, gained)


# -- the reference (tests) ----------------------------------------------------------------------------------------------

def count(role: int, own: int) -> int:
    """n for a slot's ROLE and OWN words"""
    fade = (role >> PARA.FADE_SHIFT) & 7
    return max(1, min(N_MAX, (fade == 0) + bin(own & 0x3FF).count("1")))


def ramp(prev: int, n: int) -> tuple[list[float], list[float]]:
    """the 32 gains in and out for a block from PREV to N, as the DSP's float32 steps make them"""
    if prev == 1 and n == 1:
        return [1.0] * BLOCK, [1.0] * BLOCK
    t = tables()
    gi, go = t[T_GI + prev], t[T_GO + prev]
    ri = ro = 1.0
    if n != prev:
        ri, ro = f32(t[T_E + n] * t[T_EI + prev]), f32(t[T_EI + n] * t[T_E + prev])
    ins, outs = [], []
    for _ in range(BLOCK):
        ins.append(gi)
        outs.append(go)
        gi, go = f32(gi * ri), f32(go * ro)
    return ins, outs
