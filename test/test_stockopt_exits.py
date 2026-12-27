"""scripts/stockopt_exits.py (the proof's state comparison at each exit) and the savings' exits, on made-up states."""

from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import stockopt_exits as X

from dnfw.waverider import stockopt as SO

CODES = {"R0": 0, "R1": 1, "I7": 2, "PC": 3, "ASTATX": 4}


class C:
    """a constant register value, as the runner's Const"""

    def __init__(self, value: int) -> None:
        self.value = value


def _state(**regs: int) -> SimpleNamespace:
    return SimpleNamespace(uregs={CODES[k]: C(v) for k, v in regs.items()}, special={}, loops=[], status_stack=[],
                           call_stack=[], pending=None, mmrs={}, overlay={0x100: 1, 0x101: 2},
                           concrete=SimpleNamespace(read=lambda at, n: bytes([at & 0xFF]) if at < 0x1000 else None))


def test_tracked_notes_every_write():
    t = X.Tracked({1: 1})
    t[2] = 5
    t.update(zip(range(10, 12), (7, 8)))
    t.pop(1)
    assert t.dirty == {2, 10, 11, 1} and t == {2: 5, 10: 7, 11: 8}


def test_equal_states_compare_equal_but_the_program_counter():
    a, b = _state(R0=1, R1=2, PC=10), _state(R0=1, R1=2, PC=99)
    pair = X.Pair(CODES)
    pair.start(a, b)
    assert pair.compare(a, b) == {}


def test_a_register_and_a_byte_written_differently_are_seen():
    a, b = _state(R0=1, R1=2), _state(R0=1, R1=3)
    pair = X.Pair(CODES)
    pair.start(a, b)
    a.overlay[0x200] = 9
    b.overlay[0x200] = 8
    diff = pair.compare(a, b)
    assert set(diff) == {"R1", "mem"} and diff["mem"] == (0x200,)
    b.overlay[0x200] = 9                       # written equal again: the difference is gone
    b.uregs[CODES["R1"]] = C(2)
    assert pair.compare(a, b) == {}


def test_a_flag_known_in_one_image_only_differs():
    a, b = _state(R0=1), _state(R0=1)
    a.uregs[CODES["ASTATX"]] = SimpleNamespace(mask=0xFF, bits=1)
    b.uregs[CODES["ASTATX"]] = SimpleNamespace(mask=0xF0, bits=0)
    pair = X.Pair(CODES)
    pair.start(a, b)
    assert set(pair.compare(a, b)) == {"ASTATX"}


def test_every_savings_exits_lie_outside_every_rewrite():
    names = tuple(sorted(SO.savings()))
    ex = SO.exits(names)
    rewrites = SO.patches(names)
    assert ex and not [x for x in ex if any(p.sw <= x < p.end for p in rewrites)]


def test_word_runs_read_as_ranges():
    assert X.ranges((0x10, 0x14, 0x18, 0x30)) == "0x10-0x18, 0x30"


def test_a_store_of_the_value_already_there_is_no_difference():
    a, b = _state(R0=1), _state(R0=1)
    pair = X.Pair(CODES)
    pair.start(a, b)
    a.overlay[0x234] = 0x34                    # stock writes back what memory holds; the rewrite does not write
    assert pair.compare(a, b) == {}
    a.overlay[0x235] = 0x99                    # a new value is a difference
    assert pair.compare(a, b) == {"mem": (0x234,)}
