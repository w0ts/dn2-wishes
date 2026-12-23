"""scripts/guard_clock.py: a guard scene whose clock is not fed fails (2026-12-19: on the 2.0 line the end mark had moved to
rift.asm, the scenes' list had not, and they passed without leaving a voice out)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import guard_clock as GC  # noqa: E402

P = 666_667
END = 0x2DE028
SHARC = ROOT / "csrc" / "waverider" / "sharc"


def test_the_committed_end_mark_is_found_in_the_walk():
    assert GC.end_mark_files(SHARC, END) == ["rift"]


def test_the_address_is_the_guards():
    text = (ROOT / "src/dnfw/perc/guard.py").read_text(encoding="utf-8")
    assert "GUARD = 0x2DE000" in text and "OURS_END = GUARD + 0x28" in text


def test_a_list_without_the_marks_file_fails():
    GC.check_files(("block_count", "perc", "smp", "rift", "ping"), ["rift"])
    with pytest.raises(SystemExit, match="rift.asm"):
        GC.check_files(("block_count", "perc", "smp", "ping"), ["rift"])
    with pytest.raises(SystemExit, match="no file"):
        GC.check_files(("perc",), [])


def test_a_mark_that_is_never_hit_fails():
    never = [(0 - (b + 1) * P) & 0xFFFFFFFF for b in range(5)]         # the word 0, as the scenes read it on 2.0
    with pytest.raises(SystemExit, match="not hit in block 0"):
        GC.check_rows(never, [0] * 5, P)


def test_a_mark_that_stops_moving_fails():
    stale = [300_000 - b * P & 0xFFFFFFFF for b in range(5)]           # hit in block 0 alone
    with pytest.raises(SystemExit, match="not hit in block 1"):
        GC.check_rows(stale, [1] * 5, P)


def test_a_tail_of_0_over_the_case_fails_and_a_fed_case_passes():
    with pytest.raises(SystemExit, match="tail of 0"):
        GC.check_rows([300_000] * 5, [0] * 5, P)
    GC.check_rows([300_000] * 5, [0, 0, 150_000, 150_000, 150_000], P)


def test_every_dsp_object_is_under_the_hardware_rules():
    """2026-12-19: rift.asm, jsend.asm and page_slip.asm were in no range of scripts/gate_hwrules.py"""
    import gate_hwrules as HW
    from dnfw.waverider import dsp
    whats = [w for _a, _b, w in HW.ranges()]
    assert HW.uncovered((*dsp.objects(), "ldr2", "ldrt"), whats) == []
    assert HW.uncovered(dsp.objects(), [w for w in whats if not w.startswith("rift.asm")]) == ["rift"]
    assert HW.uncovered(("slip_jump",), [w for w in whats if "page word's check" not in w]) == ["slip_jump"]
