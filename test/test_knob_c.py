"""Knob notches and our popups' slow turns (csrc/knobs/notch.c, docs/design/ui/knob-notch.md), compiled for the host and driven
through ctypes: a knob item (rec.c smp_ui_pop -> kn_item), then the writes it drives (kn_value), against the rules
of knob.h. The stock paths (the setters' writes, LOCK_SET) are the emulator's check (scripts/emu_knobnotch.py)."""

from __future__ import annotations

import ctypes
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "knobs" / "notch.c"
H = (ROOT / "csrc" / "knobs" / "knob.h").read_text()
K = {m.group(1): int(m.group(2)) for m in re.finditer(r"#define (KN_\w+)\s+(\d+)u?\b", H)}
HOLD, PASS, HOLD_END = K["KN_HOLD"], K["KN_PASS"], K["KN_HOLD_END"]
SLOW, DIV, FAST, MUL = K["KN_POP_SLOW"], K["KN_POP_DIV"], K["KN_POP_FAST"], K["KN_POP_FAST_MUL"]
FTOP = K["KN_DEP_TOP"]
N = 0x4000


@pytest.fixture(scope="module")
def L(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("knob")
    out = d / "libknob.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(SRC), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    lib = ctypes.CDLL(str(out))
    lib.kn_value.restype = ctypes.c_int32
    lib.kn_value.argtypes = [ctypes.c_uint32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32]
    lib.kn_units.restype = ctypes.c_int
    lib.kn_whole.restype = ctypes.c_int32
    lib.kn_whole.argtypes = [ctypes.c_int32, ctypes.c_int, ctypes.c_int32]
    lib.kn_centre.restype = ctypes.c_int32
    lib.kn_func_rec.restype = ctypes.c_int32
    lib.kn_func_rec.argtypes = [ctypes.c_uint32] + [ctypes.c_int32] * 5
    lib.kn_func_dep.restype = ctypes.c_int32
    lib.kn_func_dep.argtypes = [ctypes.c_int32] * 2
    lib.kn_funcing.restype = ctypes.c_int
    return lib


class Knob:
    """one knob's items and the value they drive, as stock's step would (VALUE += STEP a count)"""

    def __init__(self, L, code=8, value=N + 0x500, step=0x100, key=83):
        self.L, self.code, self.v, self.step, self.key = L, code, value, step, key
        self.clock = ctypes.c_uint32.in_dll(L, "kn_host_frames")
        self.clock.value += 100_000                     # a fresh knob: any old hold long gone

    def item(self, d, gap=100, write=True):
        self.clock.value += gap
        it = bytes([1, 0, 0, 0, 0, 0, 0, self.code, d & 0xFF, 0, 0, 0])
        self.L.kn_item(ctypes.c_char_p(it))
        if write and d:
            self.v = self.L.kn_value(self.key, self.v, self.v + d * self.step, N)
        return self.v


def test_a_slow_turn_across_lands_on_the_notch_and_holds(L):
    k = Knob(L)
    vals = [k.item(-2) for _ in range(3)]               # 0x4500 -> 0x4300 -> 0x4100 -> (0x3f00) caught
    assert vals == [N + 0x300, N + 0x100, N]
    held = [k.item(-1) for _ in range(HOLD + 1)]        # the hold: HOLD counts more the same way stay on it
    assert held == [N] * HOLD + [N - 0x100]             # then it moves on


def test_a_hold_is_counted_in_counts_whatever_the_records(L):
    k = Knob(L, value=N + 0x100)
    assert k.item(-2) == N
    assert k.item(-(HOLD - 1)) == N and k.item(-1) == N  # HOLD counts in two records: still there
    assert k.item(-2) == N - 0x200


def test_a_turn_back_releases_at_once(L):
    k = Knob(L, value=N + 0x200)
    assert k.item(-3) == N
    assert k.item(+1) == N + 0x100                      # back: free


def test_a_fast_turn_passes(L):
    k = Knob(L, value=N + 0x300)
    assert k.item(-PASS) == N + 0x300 - PASS * 0x100    # a record of PASS counts goes through
    k2 = Knob(L, value=N + 0x300)
    assert k2.item(-(PASS - 1)) == N                    # one count less is caught


def test_from_the_notch_it_moves_at_once(L):
    k = Knob(L, value=N)
    assert k.item(+1) == N + 0x100                      # D2: free from rest


def test_a_pause_ends_the_hold(L):
    k = Knob(L, value=N + 0x100)
    assert k.item(-2) == N
    assert k.item(-1, gap=HOLD_END + 1) == N - 0x100


def test_another_value_under_the_knob_is_not_held(L):
    k = Knob(L, value=N + 0x100)
    assert k.item(-2) == N
    k.key, k.v = 84, N + 0x500                          # another page: another record on this knob
    assert k.item(-1) == N + 0x400


def test_outside_a_knob_item_nothing_changes(L):
    k = Knob(L, value=N + 0x100)
    L.kn_item(ctypes.c_char_p(bytes([2, 0, 0, 0, 0, 0, 0, 10, 1, 0, 0, 0])))   # a key's item (or a MIDI one)
    assert L.kn_value(83, N + 0x100, N - 0x100, N) == N - 0x100


def test_the_popups_slow_turns(L):
    k = Knob(L, code=4)

    def units(d):
        k.item(d, write=False)                          # (the knob item being handled: D's)
        return L.kn_units(d)
    assert [units(1) for _ in range(6)] == [0, 0, 1, 0, 0, 1]               # 1 unit every DIV counts
    assert units(1) == 0 and units(-1) == 0             # a turn back drops the leftover
    assert units(SLOW + 1) == SLOW + 1                  # 1 a count above SLOW
    assert units(-FAST) == -FAST * MUL                  # MUL a count from FAST
    L.kn_item(ctypes.c_char_p(bytes(12)))               # no knob item: the counts as they are
    assert L.kn_units(2) == 2


def test_whole_units_and_the_top(L):
    assert L.kn_whole(0x7FFE, -1, 0x7FFE) == 0x7E00     # the fraction dropped
    assert L.kn_whole(0x7F00, +1, 0x7FFE) == 0x7FFE     # the top end
    assert L.kn_whole(0x40FE, +1, 0x7FFE) == 0x4100
    assert L.kn_whole(0x0000, -1, 0x7FFE) == 0
    assert L.kn_whole(0x7FFE, 0, 0x7FFE) == 0x7FFE      # no unit: as it was


def test_stock_centres(L):
    assert L.kn_centre(71) == N and L.kn_centre(83) == N and L.kn_centre(204) == 0x3F00
    assert L.kn_centre(37) == -1                        # RESO: unipolar


# (2026-11-30) stock's list rate, as measured on stock 1.12's SETTINGS list (docs/design/ui/popups.md "The list rate")
LK = {m.group(1): int(m.group(2)) for m in re.finditer(r"#define (KN_LIST_\w+)\s+(\d+)u?\b", H)}


class Lst:
    """one list's turns: records of D counts, GAP frames apart (the host's model of stock's step: notch.c kl_step)"""

    def __init__(self, L):
        self.L = L
        self.clock = ctypes.c_uint32.in_dll(L, "kn_host_frames")
        self.clock.value += 100_000
        L.kn_list_open()

    @property
    def rest(self):
        return ctypes.c_int32.in_dll(self.L, "kl_rest").value

    @rest.setter
    def rest(self, v):
        ctypes.c_int32.in_dll(self.L, "kl_rest").value = v

    @property
    def rem(self):
        return ctypes.c_int32.in_dll(self.L, "kl_rem").value

    def rows(self, d, gap=0):
        self.clock.value += gap
        return self.L.kn_list_rows(d)


def test_list_constants_are_stocks():
    assert (LK["KN_LIST_DIV"], LK["KN_LIST_GUARD"], LK["KN_LIST_COST"], LK["KN_LIST_REST"]) == (6, 24, 3, 48)


def test_list_one_count_records_from_rest(L):
    s = Lst(L)
    got = [s.rows(1) for _ in range(40)]
    # 8 records eat the rest down to 24 (3 a count), 6 more make the first row; then the rest is 72: 16 eaten, 6 more
    assert [i for i, r in enumerate(got) if r] == [13, 35]
    assert sum(got) == 2


def test_list_big_records(L):
    s = Lst(L)
    assert [s.rows(8) for _ in range(5)] == [0, 1, 0, 0, 1]       # stock's +8 run: 48->24, a row, 72->48->24, a row
    s = Lst(L)
    assert [s.rows(30) for _ in range(4)] == [0, 5, 0, 5]          # stock's +30 run: eaten, then 30 / 6, no acceleration
    s = Lst(L)
    assert [s.rows(-12) for _ in range(3)] == [0, -2, 0]           # either way


def test_list_turn_back_and_leftover(L):
    s = Lst(L)
    s.rows(8)                                                      # rest 24
    assert s.rows(5) == 0 and s.rows(-5) == 0                      # a turn back starts from nothing
    assert s.rows(-1) == -1                                        # -5 - 1: one row back
    s = Lst(L)
    s.rows(8)
    assert s.rows(11) == 1 and s.rem == 0                         # the leftover (5) dropped with the move


def test_list_rest_refills_at_the_knob_tick(L):
    s = Lst(L)
    s.rows(30)                                                     # rest 0
    tick = LK["KN_LIST_TICK"]
    assert s.rows(0, gap=10 * tick) == 0 and s.rest == 10        # 1 a tick
    assert s.rows(0, gap=100 * tick) == 0 and s.rest == LK["KN_LIST_REST"]   # up to the rest of a knob left alone
    s.rest = 60
    assert s.rows(0, gap=100 * tick) == 0 and s.rest == 60       # above it: as it is (stock's tick adds only below)


# (2026-12-10, the User: "i want our pages to work as stock!") FUNC held while turning: stock's own jump of a stock
# record's kind (notch.c kn_func_rec, measured in the emulator: emu_knobnotch.py func, funcdest, funcenv2). The host has no
# stock kinds; what it checks is the guard: knob-driven only, FUNC held only (the same guard as the notch).
class Func:
    """a knob item handled, FUNC held or not"""

    def __init__(self, L, held=True, code=3):
        self.L = L
        ctypes.c_int.in_dll(L, "smp_func_held").value = int(held)
        Knob(L, code=code)                              # (a fresh knob: the clock moved, no hold left)
        L.kn_item(ctypes.c_char_p(bytes([1, 0, 0, 0, 0, 0, 0, code, 3, 0, 0, 0])))


@pytest.fixture
def held(L):
    yield Func(L)
    ctypes.c_int.in_dll(L, "smp_func_held").value = 0


def test_func_held_on_a_knob_item_takes_over_the_turn(L, held):
    assert L.kn_funcing()
    assert L.kn_func_rec(71, 10, 11, 0, 127, 64) == 10  # (the host: no stock kind, no jump; the turn is not as it came)
    assert L.kn_func_dep(0x2000, 0x2100) == 0x2000


def test_func_the_delay_turns_as_ever(L, held):
    assert L.kn_func_rec(44, 10, 11, 0, 127, 0) == 11   # FILTER 2's DEL (stock's DEL with FUNC: its own turn)
    assert L.kn_func_rec(321, 10, 11, 0, 127, 0) == 11  # (no stock record: as it came)


def test_func_with_func_held_the_notch_has_no_hold(L, held):
    k = Knob(L, value=N + 0x100)                        # the notch's own case: down across the centre, slow
    L.kn_item(ctypes.c_char_p(bytes([1, 0, 0, 0, 0, 0, 0, 8, 0xFE, 0, 0, 0])))
    assert L.kn_value(83, k.v, k.v - 2 * 0x100, N) == N - 0x100      # not caught on C (FUNC held)
    ctypes.c_int.in_dll(L, "smp_func_held").value = 0
    L.kn_item(ctypes.c_char_p(bytes([1, 0, 0, 0, 0, 0, 0, 8, 0xFE, 0, 0, 0])))
    assert L.kn_value(83, k.v, k.v - 2 * 0x100, N) == N              # FUNC released: caught again


def test_func_release_returns_to_single_values(L):
    Func(L, held=False)
    assert not L.kn_funcing()
    assert L.kn_func_rec(71, 10, 11, 0, 127, 64) == 11  # a plain turn: as it is
    assert L.kn_func_dep(0, 0x100) == 0x100


def test_func_only_a_knob_item_of_this_task_jumps(L, held):
    L.kn_item(ctypes.c_char_p(bytes([2, 0, 0, 0, 0, 0, 0, 10, 1, 0, 0, 0])))   # a key's item: no knob item handled
    assert not L.kn_funcing()
    assert L.kn_func_rec(71, 10, 11, 0, 127, 64) == 11 and L.kn_func_dep(0, 5) == 5   # a CC, NRPN, a load: as sent
    ctypes.c_uint32.in_dll(L, "kn_cur").value = 0
    assert L.kn_func_rec(71, 10, 30, 0, 127, 64) == 30


def test_func_dep_top_is_the_routes():
    assert FTOP == 0x7FFE
