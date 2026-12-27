"""dnfw.perc.regs (2026-12-25, v16; upstream's test_loop_regs, with our program's shapes): a loop's count goes to a register
only where the whole program leaves one free, and what the loop left after it is put back where something reads it."""
from __future__ import annotations

import re

from dnfw.perc.regs import counts, whole

LOOP = """      R0 = 0x20;
      DM(0x2ddee0) = R0;
.GLOBAL wr_t_loop_1.;
wr_t_loop_1.:
{body}
      R0 = DM(0x2ddee0);
      R0 = R0 - 1;
      DM(0x2ddee0) = R0;
      IF NE JUMP 0x0;                   // -> wr_t_loop_1.
"""


def go(body: str, after: str = "      JUMP 0x1c9000;\n", before: str = "", fences: tuple[int, ...] = ()):
    stats: dict = {}
    out = counts(before + LOOP.format(body=body) + after, stats, fences)
    return stats["moved"], out


# the program after the loop, reading nothing of ours: every register is written before it is read
CLEAN = "".join(f"      R{r} = 0x1;\n" for r in range(16)) + "      DM(0x2ddee0) = R0;\n      JUMP 0x1c9000;\n"
COPY = "      R4 = DM(I5, M6);\n      DM(I4, M6) = R4;"


def test_a_free_register_takes_the_count():
    moved, out = go(COPY, CLEAN)
    assert moved == 1
    head = out.split("wr_t_loop_1.:")[1].split("JUMP")[0]
    assert "0x2ddee0" not in head
    r = re.search(r"R(\d+) = R\1 - 1;", head)[1]
    assert r != "4" and f"R{r} = 0x20;" in out.split("wr_t_loop_1.:")[0]
    assert "DM(0x2ddee0) = R0;\n.GLOBAL wr_t_loop_1" not in out


def test_the_control_the_same_loop_with_its_count_read_keeps_it():
    """the check bites: the one difference, the body reading its count's word, and nothing moves"""
    assert go(COPY, CLEAN)[0] == 1
    assert go(COPY + "\n      R4 = DM(0x2ddee0);", CLEAN)[0] == 0


def test_no_register_is_free_when_the_code_after_reads_them_all():
    assert go(COPY)[0] == 0                                    # (a jump out of the program reads everything)


def test_only_the_register_nobody_reads_is_taken():
    after = "".join(f"      R{r} = 0x1;\n" for r in (0, 9)) + "      DM(0x2ddee0) = R0;\n      JUMP 0x1c9000;\n"
    moved, out = go("      F4 = F4 * F5;", after)
    assert moved == 1 and "R9 = R9 - 1;" in out


def test_a_body_that_reads_the_count_keeps_it():
    assert go("      R4 = DM(0x2ddee0);\n      DM(I4, M6) = R4;", CLEAN)[0] == 0
    assert go("      DM(I4, M6) = R0;", CLEAN)[0] == 0                      # (the count, left in R0)


def test_a_word_read_after_the_loop_gets_its_0_back():
    """ours (upstream kept such a loop): the count's 0 is stored after the loop, once, where something reads it"""
    moved, out = go("      F4 = F4 * F5;", "      R4 = DM(0x2ddee0);\n" + CLEAN)
    r = re.search(r"R(\d+) = R\1 - 1;", out)[1]
    assert moved == 1 and f"// -> wr_t_loop_1.\n      DM(0x2ddee0) = R{r};\n      R4 = DM(0x2ddee0);" in out
    moved, out = go("      F4 = F4 * F5;", CLEAN)
    assert moved == 1 and out.count("DM(0x2ddee0) = R") == 1                  # (CLEAN's own store: nothing reads it)


def test_r0_read_after_the_loop_gets_its_0_back():
    after = "      R4 = R0 + R4;\n" + CLEAN
    moved, out = go("      F4 = F4 * F5;", after)
    assert moved == 1 and "// -> wr_t_loop_1.\n      R0 = 0x0;\n      R4 = R0 + R4;" in out


def test_an_unknown_line_in_the_loop_keeps_it():
    assert go("      R4 = BSET R4 BY 3;", CLEAN)[0] == 0


def test_a_way_out_of_the_loop_keeps_it():
    out = "      IF EQ JUMP 0x0;                   // -> wr_t_out_2."
    assert go("      F4 = F4 * F5;\n" + out, ".GLOBAL wr_t_out_2.;\nwr_t_out_2.:\n" + CLEAN)[0] == 0


CALL = ("      I12 = 0x0;                    // return address - 1: wr_t_ret_{k}. - 1\n"
        "      JUMP 0x0;                     // -> wr_t_sub_x.\n.GLOBAL wr_t_ret_{k}.;\nwr_t_ret_{k}.:\n")


def test_a_routine_called_in_the_loop_keeps_its_registers():
    sub = ".GLOBAL wr_t_sub_x.;\nwr_t_sub_x.:\n" + "".join(f"      R{r} = R{r} - 1;\n" for r in range(1, 15)) + "      JUMP (M14, I12);\n"
    moved, out = go(CALL.format(k=3), CLEAN + sub)
    assert moved == 1 and "R15 = R15 - 1;" in out                                # (the only one the routine leaves)
    full = sub.replace("      JUMP (M14", "      R15 = R15 - 1;\n      R0 = 0x1;\n      JUMP (M14")
    assert go(CALL.format(k=3), CLEAN + full)[0] == 0


def test_what_one_call_needs_after_it_does_not_leak_to_another():
    """ours: a routine's call is its summary, so R9 read after its second call keeps R9 only there"""
    sub = ".GLOBAL wr_t_sub_x.;\nwr_t_sub_x.:\n      F4 = F4 * F5;\n      JUMP (M14, I12);\n"
    after = (CALL.format(k=4) + "      R9 = 0x1;\n" + "".join(f"      DM({0x2de000 + 4 * r:#x}) = R{r};\n" for r in range(16) if r != 9)
             + CALL.format(k=5) + "      DM(0x2de100) = R9;\n" + CLEAN + sub)
    moved, out = go(COPY, after)
    assert moved == 1 and "R9 = R9 - 1;" in out                                  # (R9: the only one free after the loop)


def test_a_loop_in_a_dispatched_body_is_seen_to_its_end():
    """ours: `I12 = R0; JUMP (M14, I12)` after `R12 = <TABLE - 1>` goes to its table's entries, not out of the program"""
    disp = ("      R12 = 0x0;                        // return address - 1: wr_t_table_1. - 1\n      R0 = R12 + R0;\n"
            "      I12 = R0;\n      JUMP (M14, I12);\n      NOP;\n.GLOBAL wr_t_table_1.;\nwr_t_table_1.:\n"
            "      JUMP 0x0;                         // -> wr_t_body_a.\n      JUMP 0x0;                         // -> wr_t_body_b.\n"
            ".GLOBAL wr_t_body_b.;\nwr_t_body_b.:\n      R4 = R4 + R4;\n      JUMP 0x0;                         // -> wr_t_end.\n"
            ".GLOBAL wr_t_body_a.;\nwr_t_body_a.:\n")
    tail = "      JUMP 0x0;                         // -> wr_t_end.\n.GLOBAL wr_t_end.;\nwr_t_end.:\n" + CLEAN
    stats: dict = {}
    counts(disp + LOOP.format(body=COPY) + tail, stats)
    assert stats["moved"] == 1


def test_two_loops_one_in_the_other_take_two_registers():
    inner = ("      R0 = 0x8;\n      DM(0x2ddee4) = R0;\n.GLOBAL wr_t_loop_9.;\nwr_t_loop_9.:\n      F4 = F4 * F5;\n"
             "      R0 = DM(0x2ddee4);\n      R0 = R0 - 1;\n      DM(0x2ddee4) = R0;\n      IF NE JUMP 0x0;                   // -> wr_t_loop_9.")
    moved, out = go(inner, CLEAN.replace("      JUMP 0x1c9000", "      DM(0x2ddee4) = R0;\n      JUMP 0x1c9000"))
    assert moved == 2 and len(set(re.findall(r"(R\d+) = \1 - 1;", out))) == 2


def test_a_hardware_loop_in_the_body_keeps_its_count_register():
    hw = ("      R12 = 0x4;\n      LCNTR = R12, DO wr_t_hwend_1. UNTIL LCE;\n      F4 = F4 * F5;\n.GLOBAL wr_t_hwend_1.;\n"
          "wr_t_hwend_1.:\n      DM(I4, M6) = F4;")
    moved, out = go(hw, CLEAN)
    assert moved == 1 and not re.search(r"R12 = R12 - 1;", out)


def test_a_jump_into_the_loop_from_outside_refuses_it():                           # upstream's audit F71
    body = "      R4 = DM(I5, M6);\n.GLOBAL wr_t_in.;\nwr_t_in.:\n      DM(I4, M6) = R4;"
    assert go(body, CLEAN)[0] == 1
    assert go(body, CLEAN, "      IF EQ JUMP 0x0;                   // -> wr_t_in.\n")[0] == 0


def test_an_address_an_index_could_take_to_the_count_refuses_it_but_not_across_a_fence():   # F71
    assert go(COPY, CLEAN, "      I5 = 0x2dded4;\n")[0] == 0
    assert go(COPY, CLEAN, "      I5 = 0x2ddee0;\n")[0] == 0
    assert go(COPY, CLEAN, "      I5 = 0x2ddee4;\n")[0] == 1
    assert go(COPY, CLEAN, "      I5 = 0x2dded4;\n", fences=(0x2ddee0,))[0] == 1
    assert go(COPY, CLEAN, "      I5 = 0x2ddee0;\n", fences=(0x2ddee0,))[0] == 0      # (on the fence: inside the words)


def test_a_count_that_is_not_a_constant_stays_in_memory():                         # F71: PASS would set the flags
    src = LOOP.format(body=COPY).replace("R0 = 0x20;", "R0 = R4 AND R0;")
    assert counts(src + CLEAN) == src + CLEAN


def test_whole_keeps_each_span_its_lines():
    a = (LOOP.format(body=COPY) + "      JUMP 0x0;                         // -> wr_t_b.\n").splitlines()
    b = [".GLOBAL wr_t_b.;", "wr_t_b.:", *CLEAN.splitlines()]
    stats: dict = {}
    out = whole({"perc": a, "u_x": b}, stats)
    assert stats["moved"] == 1 and out["u_x"] == b and len(out["perc"]) == len(a) - 3
