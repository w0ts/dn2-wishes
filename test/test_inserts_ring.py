"""A ring is cleared only in a block its insert runs in, and that block is charged for it (2026-12-19).

16 TAPEs that started in one block had each cleared their 512-word ring before the guard was asked, and were then
refused: 16 x 6,050 cycles for nothing, 1.013 to 1.054 of the frame (the SHARC runner). TAPE and FLNG share that ring;
the post pass (CHOR, WIDE, JUNO) had the same order with its 1,024-word rings.
"""

from __future__ import annotations

import pytest
import test_inserts as TI
import test_inserts_post as TP

from dnfw.inserts import design as D
from dnfw.perc import guard as G
from dnfw.perc.dsl import Mem

DEADLINE = 100_000
DIRT = 0x3F000000                                # 0.5: what another track's sound left there
SLOT = 2


def _pre(typ: int):
    m, par = TI.mem0(), TI.par_of({SLOT: [typ, 127, 100, 60, 20, 40, 64, 30]})

    def block() -> None:
        TI.call(m, par, [[0.1] * D.BLOCK for _ in range(D.TRACKS)])
    return m, block, D.TP_RING_DDR + 2048 * 4 * SLOT, D.TP_RING, D.RING_COST


def _post(typ: int):
    m, par = Mem(), bytearray(128)
    par[:8] = bytes([typ, 127, 110, 60, 20, 0, 0, 0])

    def block() -> None:
        side = [[0.1] * D.BLOCK] + [[0.0] * D.BLOCK] * 15
        TP.call(m, bytes(par), side, side, [0] + [0xFFFF] * 15)
    return m, block, D.POST_RING_DDR + 4 * D.POST_MIRROR, D.POST_RING, D.POST_RING_COST


def _old_words(typ: int, rooms: list[int]) -> list[int]:
    """a block for each of ROOMS (the cycles left to the deadline as the guard is asked) -> the ring's old words after each"""
    m, block, at, words, _ = (_pre if typ in (D.TAPE, D.FLNG) else _post)(typ)
    m.put(G.INS_DLP, DEADLINE)
    for k in range(words):
        m.put(at + 4 * k, DIRT)
    left = []
    for room in rooms:
        m.put(G.INS_TESTCLK, DEADLINE - room)
        block()
        left.append(sum(m.get(at + 4 * k) == DIRT for k in range(words)))
    return left


def _costs(typ: int) -> tuple[int, int, int]:
    """(the type's bound, its ring's, the ring's words)"""
    ring, words = (D.RING_COST, D.TP_RING) if typ in (D.TAPE, D.FLNG) else (D.POST_RING_COST, D.POST_RING)
    return D.COST[typ], D.COST[typ] + ring, words


TYPES = {"TAPE": D.TAPE, "FLNG": D.FLNG, "CHOR": D.CHOR, "WIDE": D.WIDE, "JUNO": D.JUNO}


@pytest.mark.parametrize("typ", TYPES.values(), ids=TYPES)
def test_a_refused_start_leaves_the_ring(typ):
    _, start, words = _costs(typ)
    assert _old_words(typ, [start - 1]) == [words]


@pytest.mark.parametrize("typ", TYPES.values(), ids=TYPES)
def test_a_start_with_room_clears_it(typ):
    _, start, _ = _costs(typ)
    assert _old_words(typ, [start]) == [0]


@pytest.mark.parametrize("typ", TYPES.values(), ids=TYPES)
def test_a_return_clears_it_and_needs_the_room_for_it(typ):
    run, start, words = _costs(typ)
    held = [run] * (G.INS_HOLD - 1)              # fits for its own bound, still held out
    assert _old_words(typ, [0, *held, start]) == [words] * G.INS_HOLD + [0]
    assert _old_words(typ, [0, *held, start - 1]) == [words] * (G.INS_HOLD + 1)
