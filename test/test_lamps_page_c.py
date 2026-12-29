"""The LAMPS page (csrc/meter/lamps_page.c; issue 10), compiled for the host (LP_HOST) and driven through ctypes, over a
stub of what it reads from lou.c: the record of the DSP's refusals (lp_answer: each refused LOAD's unit, its reason, its
refusals in a row; a LOAD gone LIVE clears them) and the rows (lp_poll: refused first, POOL FULL, loading, not in, in;
what is shown changed or not). The drawing is the emulator's check (gate step ready, LEFT on the meter)."""

from __future__ import annotations

import ctypes
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "meter" / "lamps_page.c"
LOAD, UNLOAD, AREA_OP = 1, 2, 3                 # dnfw.waverider.lou LOAD, UNLOAD, AREA_OP
W_PLACE, W_SUM, W_AREA, LATER = 8, 13, 18, 0xFF
NO, FULL, NOSLOT, LOADING, NOANS, NOTIN, IN = range(7)

STUB = r"""
typedef unsigned int u32; typedef unsigned short u16; typedef unsigned char u8;
u32 st_state[192], st_room[192], st_noslot[192]; int st_slot[192]; u8 lou_want[192]; u16 u_key[192];
u32 lou_st = 5, lou_resent = 0, lou_req_n = 0, smp_lamps_units = 0; int st_pct = 9;
u32 lou_unit_state(u32 k) { return st_state[k]; }
u32 lou_unit_noslot(u32 k) { return st_noslot[k]; }
int lou_unit_slot(u32 k) { return st_slot[k]; }
u32 lou_unit_room(u32 k) { return st_room[k]; }
const u8 *lou_unit_name(u32 k, u32 *n) { (void)k; *n = 0; return 0; }
int lou_pool_pct(void) { return st_pct; }
"""


@pytest.fixture()
def C(tmp_path):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    stub = tmp_path / "stub.c"
    stub.write_text(STUB)
    out = tmp_path / "liblp.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-DLP_HOST", str(SRC),
                        str(stub), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    lib = ctypes.CDLL(str(out))
    lib.lp_answer.argtypes = [ctypes.POINTER(ctypes.c_uint32)] + [ctypes.c_uint32] * 3
    lib.lp_poll.restype = ctypes.c_int
    for k in range(192):
        arr(lib, "st_slot", ctypes.c_int)[k] = -1
    return lib


def arr(lib, name: str, t=ctypes.c_uint32, n: int = 192):
    return (t * n).in_dll(lib, name)


def word(lib, name: str) -> ctypes.c_uint32:
    return ctypes.c_uint32.in_dll(lib, name)


def answer(lib, ops: list[tuple[int, int, int]], live: int, refd: int, why: int) -> None:
    """ops: (kind, slot, unit) in their order j"""
    req = (ctypes.c_uint32 * (4 + 2 * len(ops)))()
    req[2] = len(ops)
    for j, (kind, slot, unit) in enumerate(ops):
        req[4 + 2 * j] = kind << 24 | slot << 16 | unit
    lib.lp_answer(req, live, refd, why)


def why_nos(lib, k: int) -> tuple[int, int]:
    return arr(lib, "lp_why", ctypes.c_uint8)[k], arr(lib, "lp_nos", ctypes.c_uint8)[k]


def test_a_refused_load_keeps_its_reason_and_counts_in_a_row(C):
    ops = [(AREA_OP, 1, 0), (LOAD, 1, 45)]
    for n in (1, 2, 3):
        answer(C, ops, live=0, refd=1 << 1, why=1 | W_SUM << 8)      # (the first refused op: 1, the LOAD)
        assert why_nos(C, 45) == (W_SUM, n)
    answer(C, ops, live=1 << 1, refd=0, why=0)                      # it went LIVE
    assert why_nos(C, 45) == (0, 0)


def test_an_area_op_refused_is_its_loads_reason(C):
    answer(C, [(AREA_OP, 3, 1), (LOAD, 3, 40)], live=0, refd=0b11, why=0 | W_AREA << 8)
    assert why_nos(C, 40) == (W_AREA, 1)


def test_a_later_refusal_of_another_slot_has_no_code_of_its_own(C):
    answer(C, [(LOAD, 0, 6), (LOAD, 1, 45)], live=0, refd=0b11, why=0 | W_PLACE << 8)
    assert why_nos(C, 6) == (W_PLACE, 1)
    assert why_nos(C, 45) == (LATER, 1)


def test_unloads_and_other_units_are_left_alone(C):
    answer(C, [(LOAD, 0, 6)], live=0, refd=1, why=W_SUM << 8)
    answer(C, [(UNLOAD, 0, 6), (LOAD, 2, 7)], live=1 << 2, refd=1, why=W_SUM << 8)   # (an UNLOAD refused: not a LOAD)
    assert why_nos(C, 6) == (W_SUM, 1)
    assert why_nos(C, 7) == (0, 0)
    assert word(C, "lp_answers").value == 2


def rows(lib) -> list[tuple[int, int, int, int, int]]:
    """(unit, kind, slot + 1, why, owner) of each row shown"""
    out = []
    for i in range(word(lib, "lp_n").value):
        r = arr(lib, "lp_row", n=8)[i]
        out.append((r & 0xFF, r >> 8 & 15, r >> 12 & 63, r >> 18 & 0xFF, r >> 26 & 31))
    return out


def test_rows_refused_first_then_full_loading_not_in_in(C):
    word(C, "smp_lamps_units").value = 51
    state, slot, want = arr(C, "st_state"), arr(C, "st_slot", ctypes.c_int), arr(C, "lou_want", ctypes.c_uint8)
    state[6], slot[6], want[6] = 2, 0, 1                    # JUNO-SYN: in, slot 0, T1
    state[45], want[45] = 0, 3                              # FASCIA: wanted by T3, the DSP refused it
    state[38], want[38] = 3, 4                              # ORGAN: POOL FULL
    state[43], want[43] = 1, 5                              # SILT: being copied in
    want[39] = 6                                            # STRATA: wanted, not asked yet
    state[20], slot[20] = 2, 4                              # a unit leaving: held, wanted by none
    answer(C, [(LOAD, 1, 45)], live=0, refd=2, why=0 | W_SUM << 8)   # (op 0's code; a LATER refusal of op 1)
    answer(C, [(AREA_OP, 1, 0), (LOAD, 1, 45)], live=0, refd=2, why=1 | W_SUM << 8)
    assert C.lp_poll() == 1
    assert rows(C) == [(45, NO, 0, W_SUM, 3), (38, FULL, 0, 0, 4), (43, LOADING, 0, 0, 5), (39, NOTIN, 0, 0, 6),
                       (6, IN, 1, 0, 1), (20, IN, 5, 0, 0)]
    head = arr(C, "lp_head", n=4)
    assert list(head) == [10, 2, 4, 5]                      # 9 % + 1; 2 in, 4 not; ST 5
    assert C.lp_poll() == 0                                 # nothing changed: not drawn again
    word(C, "lou_resent").value = 1
    assert C.lp_poll() == 1 and rows(C)[2][1] == NOANS      # the request went again: NO ANSWER


def test_a_genie_with_no_slot_free_reads_no_slot_not_pool_full(C):
    """(2026-12-29, the DN2: 31 slots LIVE, TB-303 on T16 silent, wr_ld's REFUSED 0) refused by the plan for want of a slot:
    its own row kind after POOL FULL's, counted out; one refused for room stays POOL FULL"""
    word(C, "smp_lamps_units").value = 51
    state, slot, want = arr(C, "st_state"), arr(C, "st_slot", ctypes.c_int), arr(C, "lou_want", ctypes.c_uint8)
    noslot = arr(C, "st_noslot")
    state[30], want[30], noslot[30] = 3, 16, 1              # TB-303 on T16: every lamp slot held
    state[38], want[38] = 3, 4                              # ORGAN: no room
    state[6], slot[6], want[6] = 2, 0, 1
    assert C.lp_poll() == 1
    assert rows(C) == [(38, FULL, 0, 0, 4), (30, NOSLOT, 0, 0, 16), (6, IN, 1, 0, 1)]
    assert list(arr(C, "lp_head", n=4))[1:3] == [1, 2]
    noslot[30] = 0                                          # the same refusal for room: POOL FULL
    assert C.lp_poll() == 1 and rows(C)[:2] == [(30, FULL, 0, 0, 16), (38, FULL, 0, 0, 4)]   # (a kind's rows by unit)


def test_rows_past_eight_are_counted_not_listed(C):
    word(C, "smp_lamps_units").value = 20
    state, slot, want = arr(C, "st_state"), arr(C, "st_slot", ctypes.c_int), arr(C, "lou_want", ctypes.c_uint8)
    for k in range(12):
        state[k], slot[k], want[k] = 2, k, 1
    C.lp_poll()
    assert word(C, "lp_n").value == 8 and word(C, "lp_more").value == 4


def test_not_serving_reads_zero_in_the_head(C):
    ctypes.c_int.in_dll(C, "st_pct").value = -1
    word(C, "lou_st").value = 6
    C.lp_poll()
    assert list(arr(C, "lp_head", n=4)) == [0, 0, 0, 6]
