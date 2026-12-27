# SPDX-License-Identifier: AGPL-3.0-or-later
"""dnfw.perc.packing: the switches, the step adapter (packing_unit) and our forms (packing_forms) for RIFT's packer.

These run without the packer (dnfw.rift.packer, another session's module, not in the tree yet); the forms' test and the proof
come with it."""
from __future__ import annotations

import pytest

from dnfw.perc import packing as PK
from dnfw.perc import packing_unit as U

SPAN = """\
.GLOBAL wr_pk_u_toy_init_1.;
wr_pk_u_toy_init_1.:
      R0 = 0x2e5400;
      I0 = R0;
      JUMP 0x0;                          // -> wr_pk_md_init_end_7.
.GLOBAL wr_pk_u_toy_render_2.;
wr_pk_u_toy_render_2.:
      F0 = DM(0, I3);
      CALL 0x0;                          // -> wr_pk_sub_twice_3.
      DM(1, I3) = F0;
.GLOBAL wr_pk_loop_4.;
wr_pk_loop_4.:
      JUMP 0x0;                          // -> wr_pk_md_render_end_8.
"""
BASE = """\
.GLOBAL wr_pk_sub_twice_3.;
wr_pk_sub_twice_3.:
      F0 = F0 + F0;
      JUMP (M14, I12);
"""


def test_every_switch_starts_off_and_names_a_family() -> None:
    assert PK.SWITCH.keys() == PK.FAMILIES.keys()
    assert not any(PK.SWITCH.values())
    assert PK.spans({"perc": "", "u_drone": ""}) == {}


def test_the_steps_and_their_ends() -> None:
    st = U.steps("u_toy", SPAN)
    assert [(s.name, s.entry, s.end) for s in st] == [
        ("init", "wr_pk_u_toy_init_1", "wr_pk_md_init_end_7"),
        ("render", "wr_pk_u_toy_render_2", "wr_pk_md_render_end_8")]


def test_adapt_leaves_by_leave_and_copies_the_base_routine() -> None:
    text = U.adapt(SPAN, {"perc": BASE, "u_toy": SPAN})
    assert "md_init_end" not in text and "md_render_end" not in text
    assert text.count(f"// -> {U.LEAVE}.") == 2
    assert "wr_pk_sub_twice_3.:" in text and "F0 = F0 + F0;" in text
    assert text.rstrip().endswith("JUMP (M14, I12);")


def test_restore_gives_the_step_its_end_back() -> None:
    st = U.steps("u_toy", SPAN)[1]
    packed = ("\n".join([
        f".GLOBAL {st.entry}.;", f"{st.entry}.:",
        "      F0 = DM(0, I3);",
        ".GLOBAL wr_pk_loop_4.;", "wr_pk_loop_4.:",
        "      F0 = F0 + F0, R4 = DM(0x3f000000);",
        "      DM(1, I3) = F0, I12 = R4;",
        "      JUMP (M14, I12);"]) + "\n")
    out = U.restore(packed, st)
    assert "0x3f000000" not in out and "I12 = R4" not in out
    assert "      F0 = F0 + F0;" in out and "      DM(1, I3) = F0;" in out
    assert out.rstrip().endswith("// -> wr_pk_md_render_end_8.")
    assert f"{st.entry}.:" in out and "wr_pk_loop_4_qr.:" in out and "wr_pk_loop_4.:" not in out


def test_restore_refuses_a_return_address_from_elsewhere() -> None:
    st = U.steps("u_toy", SPAN)[1]
    packed = f"{st.entry}.:\n      R4 = DM(0x3f000000);\n      I12 = R5;\n      JUMP (M14, I12);\n"
    with pytest.raises(AssertionError):
        U.restore(packed, st)
