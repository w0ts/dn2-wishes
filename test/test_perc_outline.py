"""dnfw.perc.outline (2026-11-28, DSP room): repeated straight-line runs of the event spans become leaf calls, only
where I12 is dead, never across a label, never out of a leaf subroutine's body."""
from __future__ import annotations

from dnfw.perc import outline as OL

RUN = ["      R0 = DM(10, I3);", "      R1 = R0 + R0;", "      F2 = FLOAT R1;", "      F3 = F2 * F2;",
       "      R4 = TRUNC F3;", "      DM(11, I3) = R4;", "      R5 = DM(12, I3);", "      R6 = R5 + R4;"]
EXIT = ["      JUMP 0x1000;                     // smp.asm's wr_smp"]


def _body(i: int) -> list[str]:
    return [f"      R9 = 0x{i:x};", *RUN, f"      R10 = 0x{i + 1:x};"]


def _spans(*parts: list[str]) -> dict[str, list[str]]:
    lines: list[str] = []
    for p in parts:
        lines += p
    return {"perc2a": lines}


def _apply(spans):
    return OL.apply(spans, min_gain=1, exit_sw=0x1000)


def _count_calls(out) -> int:
    return sum(1 for ln in out["perc2a"] if "// -> wr_pk_sub_ol" in ln)


def test_a_repeated_run_before_the_exit_becomes_a_call_and_expands_back():
    out, rep = _apply(_spans(_body(1), _body(2), _body(3), EXIT))
    assert rep["sites"] >= 2 and _count_calls(out) == rep["sites"]
    assert len(out["perc2a"]) < 3 * len(_body(1)) + 1


def test_a_run_in_a_leaf_subroutine_body_is_kept():
    sub = [".GLOBAL wr_pk_sub_x.;", "wr_pk_sub_x.:", *RUN, "      JUMP (M14, I12);"]
    sub2 = [".GLOBAL wr_pk_sub_y.;", "wr_pk_sub_y.:", *RUN, "      JUMP (M14, I12);"]
    out, rep = _apply(_spans(sub, sub2, EXIT))
    assert rep["sites"] == 0 and out["perc2a"] == sub + sub2 + EXIT


def test_a_label_inside_a_run_splits_it():
    half = len(RUN) // 2
    broken = [*RUN[:half], ".GLOBAL wr_pk_mid.;", "wr_pk_mid.:", *RUN[half:]]
    out, rep = OL.apply(_spans(broken, EXIT, broken, EXIT), min_gain=1, exit_sw=0x1000)
    for _length, _sites, _b in rep["runs"]:
        assert _length <= half + 1          # no run spans the label


def test_a_path_ending_in_an_unknown_absolute_jump_is_live():
    live = ["      JUMP 0x2000;                     // somewhere"]
    out, rep = _apply(_spans(RUN, live, RUN, live))
    assert rep["sites"] == 0


def test_a_call_writes_i12_so_a_run_before_another_call_is_dead():
    call = ["      I12 = 0x0;                        // return address - 1: wr_pk_ret_9. - 1",
            "      JUMP 0x0;                         // -> wr_pk_sub_z.", ".GLOBAL wr_pk_ret_9.;", "wr_pk_ret_9.:"]
    sub = [".GLOBAL wr_pk_sub_z.;", "wr_pk_sub_z.:", "      R7 = 0x5;", "      JUMP (M14, I12);"]
    out, rep = _apply(_spans(_body(1), call, _body(2), call, EXIT, sub))
    assert rep["sites"] >= 2


def test_sizes_follow_the_encodings_selas_gave():
    assert OL._size("R12 = 0x7f;") == 4 and OL._size("R12 = 0x42a00000;") == 6
    assert OL._size("R0 = DM(10, I3);") == 4 and OL._size("R0 = DM(140, I3);") == 6
    assert OL._size("R1 = R1 + R2;") == 2 and OL._size("R1 = R2 + R1;") == 4
    assert OL._size("F4 = F4 * F12, R1 = DM(3, I3);") == 6
