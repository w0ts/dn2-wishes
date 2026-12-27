"""DN2_STOCKOPT swarm-osc (dnfw.waverider.stockopt.swarm): its encoders give stock's own words, the rewrite fills stock's
loop region exactly, and its stock bytes are section 7's. Its output is proven by scripts/stockopt_proof.py, not here."""

from __future__ import annotations

import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from dnfw.waverider.stockopt import swarm as S  # noqa: E402

STOCK_FN = 0x1c3daf


def _stock_words(sw: int, nsw: int) -> bytes:
    off = 2 * (sw - S.START)
    return S.STOCK[off:off + 2 * nsw]


def _enc(form) -> bytes:
    return S._words(form[1], form[0])


@pytest.mark.parametrize("sw, form", [
    (0x1c3e1d, S.load16(S.I1, S.M6, 2)),                                 # R2 = DM(I1, M6)
    (0x1c3e1e, S.c32(S.mul_ssi(2, 13, 2))),                              # R2 = R13 * R2 (SSI)
    (0x1c3e20, S.c32(S.add(2, 1, 2))),                                   # R2 = R1 + R2
    (0x1c3e22, S.shf(S.fext(10, 2, 0, 26))),                             # R10 = fext R2 by 0:26
    (0x1c3e25, S.shf(S.lshift(2, 10, -16))),                             # R2 = lshift R10 by -16
    (0x1c3e2a, S.shf(S.fext(2, 10, 0, 16))),                             # R2 = fext R10 by 0:16
    (0x1c3e2d, S.shf(S.lshift(6, 2, 15))),                               # R6 = lshift R2 by 15
    (0x1c3e30, S.r10_max()),                                             # R10 = 0x7fffffff
    (0x1c3e33, S.cmod_i2(S.sub(7, 10, 6))),                              # R7 = R10 - R6; I0 = MODIFY(I2, M4)
    (0x1c3e36, S.cmem(S.dec(9, 15), S.I0, S.M5, 2, False)),              # R9 = R15 - 1; R2 = DM(I0, M5)
    (0x1c3e39, S.shf(S.fext_se(15, 2, 0, 16))),                          # R15 = fext R2 by 0:16 (SE)
    (0x1c3e3c, S.cmod_i3(S.mrf_ssf(15, 7))),                             # MRF = R15 * R7; I0 = MODIFY(I3, M4)
    (0x1c3e3f, S.shf_mem(S.ashift(2, 2, -16), S.I0, S.M5, 15, False)),   # R2 = ashift R2 by -16; R15 = DM(I0, M5)
    (0x1c3e5b, (1, 0x9bb2 << 32)),                                       # (the 3c store, for the byte order)
    (0x1c3e5f, S.cmem(S.add(2, 1, 11), S.I1, S.M6, 1, False)),           # R2 = R1 + R11; R1 = DM(I1, M6)
    (0x1c3e79, S.cmod_i2(S.add(12, 12, 14))),                            # R12 = R12 + R14; I0 = MODIFY(I2, M4)
    (0x1c3ea6, S.cmem(0, S.I5, S.M6, 2, True)),                          # DM(I5, M6) = R2
])
def test_encoders_give_stocks_words(sw, form):
    assert _enc(form) == _stock_words(sw, form[0])


def test_ureg_move_and_mac_encodings():
    # 0x1c3dc9 (outside the region): F8 = float(F15); I4 = R4, the Type 5a form
    assert S.cmove(0x0ca8f0, 0x14, 4)[1] == 0x707e0a0ca8f0
    # stock's MRF = MRF + R2 * R6 (SSF) is op 0xbc; the register result form used here is 0xb8, same operands
    assert S._mul(0xbc, 0, 2, 6) == 0x1bc026 and S.rn_mac_ssf(0, 2, 6) == 0x1b8026


def test_branch_frames_match_stock():
    do = S.do_lce(9, "x")
    assert do[2] | 0x4a == 0x0d090080004a                                 # 0x1c3e5c: LCNTR = R9, DO +0x4a UNTIL LCE
    jeq = S.jump(S.EQ, "x")
    assert jeq[2] | 0x53 == 0x070004000053                                # 0x1c3e56: IF EQ JUMP +0x53 (DB)
    jmp = S.jump(S.TRUE, "x")
    assert jmp[2] | (-0xd8 & 0xffffff) == 0x073e04ffff28                  # 0x1c3ee1: JUMP 0x1c3e09 (DB)


def test_the_rewrite_fills_the_region():
    new = S.assemble()
    assert len(new) == len(S.STOCK) == 2 * (S.END - S.START)
    assert new != S.STOCK


def test_the_broken_variant_differs_in_two_words_only():
    new, bad = S.assemble(), S.assemble(broken=True)
    differing = [i for i in range(0, len(new), 2) if new[i:i + 2] != bad[i:i + 2]]
    assert len(differing) == 2


def test_the_saving_is_registered():
    from dnfw.waverider import stockopt as SO
    s = SO.savings()["swarm-osc"]
    (p,) = s.patches()
    assert (p.sw, p.stock, p.new) == (S.START, S.STOCK, S.assemble())
    assert s.broken()[0].new == S.assemble(broken=True)


@pytest.mark.skipif(not os.environ.get("DT2_SECTIONS"), reason="DT2_SECTIONS (stock 1.12's sections) not set")
def test_stock_bytes_are_section_7s():
    from dnfw.image import bootstream
    from dnfw.waverider import stockopt as SO
    data = (pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_7_BLOB.bin").read_bytes()
    assert bootstream.read_span(data, SO.load_address(S.START), len(S.STOCK)) == S.STOCK


def test_the_loop_body_is_all_48_bit():
    """PRM 4-42: a hardware loop's last 11 instructions must be 48-bit (scripts/gate_hwrules.py's LOOP-ISA); the body is
    20 instructions, all of them 48-bit"""
    prog = S._program(False)
    start = next(i for i, x in enumerate(prog) if not isinstance(x, str) and len(x) == 3 and x[2] >> 40 == 0x0d) + 1
    last = prog.index("last") + 1
    body = [x for x in prog[start:last + 1] if not isinstance(x, str)]
    assert len(body) == 20 and all(x[0] == 3 for x in body)
