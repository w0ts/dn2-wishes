"""A shift by a register reads all 32 bits of Ry (2026-12-10, dspaudit; scripts/sharc_dn2_fixups.py G18).

The manual (SHARC Processor Programming Reference rev 2.4, pp. 11-58..11-61): LSHIFT / ASHIFT / OR LSHIFT "by the 32-bit
value in register Ry or by the 8-bit immediate value in the instruction". digikit's runner reads Ry's signed low byte; the
User's DN2 did not (velpar: hook A's 1 << 0x00380018 bypassed the even slot in the runner, never on the DN2). G18 hands
the runner's handler an off-scale amount whenever Ry is outside -128..127, and notes the step."""
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
FX = __import__("sharc_dn2_fixups")


def _digikit_tools() -> pathlib.Path | None:
    """digikit's runner (tools/), when a checkout is at hand: the bench's, beside the tree, or the main checkout's"""
    common = ROOT / ".git"
    main = ROOT if common.is_dir() else ROOT.parents[1]          # a worktree under worktrees/NAME
    for d in (os.environ.get("DNFW_DIGIKIT_SHARC"), ROOT.parent / "digikit-wt-sharcemu",
              ROOT / "scratch/bench/digikit-wt-sharcemu", main / "scratch/bench/digikit-wt-sharcemu"):
        if d and (p := pathlib.Path(d) / "tools/sharc_core/compute_shift.py").exists():
            return p.parents[1]
    return None


def test_the_amount_handed_on():
    # inside the byte's range: Ry itself; outside: the off-scale end on its side
    assert FX.g18_amount(5) == 5 and FX.g18_amount(0xFFFFFFF8) == 0xFFFFFFF8
    assert FX.g18_amount(0x7F) == 0x7F and FX.g18_amount(0xFFFFFF80) == 0xFFFFFF80
    assert FX.g18_amount(0x80) == 0x7F                       # +128: off-scale left (the low byte read -128)
    assert FX.g18_amount(0x00380018) == 0x7F                 # hook A's word: two slots' types, 56 - 32 below
    assert FX.g18_amount(0xFFFF00F8) == 0x80                 # -65288: off-scale right (the low byte read -8)
    assert FX.g18_amount(0x80000000) == 0x80


@pytest.fixture(scope="module")
def shift_ops():
    tools = _digikit_tools()
    if tools is None:
        pytest.skip("no digikit checkout (tools/sharc_core)")
    FX.bind(str(tools))
    from sharc_core import compute_shift  # noqa: PLC0415
    return compute_shift.SHIFT_OPS


def _run(ops, code: int, x: int, ry: int, rn_before: int = 0) -> int:
    rn, value, _kind, _flags = ops[code](0, 1, 2, FX.Const(x), FX.Const(ry), {0: FX.Const(rn_before)}, {}, False)
    return value.value


def test_lshift_reads_all_of_ry(shift_ops):
    FX.G18_SITES.clear()
    assert _run(shift_ops, 0x00, 1, 24) == 1 << 24
    assert _run(shift_ops, 0x00, 1, 0x00380018) == 0           # the low byte alone gave 1 << 24 (velpar)
    assert _run(shift_ops, 0x00, 0x80000000, 0xFFFFFFFF) == 0x40000000
    assert _run(shift_ops, 0x00, 0x80000000, 0xFFFF00FF) == 0   # the low byte alone gave >> 1
    assert sum(FX.G18_SITES.values()) == 2


def test_ashift_reads_all_of_ry(shift_ops):
    assert _run(shift_ops, 0x04, 0x80000000, 0xFFFFFFF8) == 0xFF800000
    assert _run(shift_ops, 0x04, 0x80000000, 0xFFFF00F8) == 0xFFFFFFFF   # off-scale right: the sign
    assert _run(shift_ops, 0x04, 0x40000000, 0x00010001) == 0            # off-scale left


def test_or_lshift_reads_all_of_ry(shift_ops):
    assert _run(shift_ops, 0x20, 1, 0x00010004, rn_before=1) == 1        # the low byte alone gave 1 | 16
    assert _run(shift_ops, 0x20, 1, 4, rn_before=1) == 0x11


def test_wrapped_once(shift_ops):
    tools = _digikit_tools()
    FX.bind(str(tools))                                                  # a second bind wraps nothing again
    assert all(getattr(shift_ops[c], "g18", False) for c in FX.SHIFT_BY_RY)
    FX.G18_SITES.clear()
    assert _run(shift_ops, 0x00, 1, 0x100) == 0
    assert sum(FX.G18_SITES.values()) == 1
