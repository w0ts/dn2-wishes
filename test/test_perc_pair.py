"""dnfw.perc.pair (2026-12-25, v16; upstream's test_pair, with our limits): random straight-line programs give the same
registers, memory, word accesses and flags after pairing; a compute's move goes through I0..I3 only (dsl.PAR_I)."""
from __future__ import annotations

import random
import re

from dnfw.perc import dsl
from dnfw.perc import pair as P


def _run(text: str, seed: int):
    g = random.Random(seed)
    r = [round(g.uniform(-4, 4), 3) for _ in range(16)]
    i = [100 + 40 * k for k in range(8)]
    mem = {a: round(g.uniform(-4, 4), 3) for a in range(0, 600)}
    order, flag = [], None
    for ln in text.splitlines():
        ln = ln.split("//")[0].strip().rstrip(";")
        if not ln or ln.endswith(":"):
            continue
        parts = [x.strip() for x in re.split(r", (?=[RF]\d+ =|DM\()(?![^()]*\))", ln)]
        w = []
        for t in parts:
            if m := re.match(r"[RF](\d+) = DM\(I(\d+), M6\)", t):
                w += [("r", int(m[1]), mem[i[int(m[2])]]), ("i", int(m[2]), i[int(m[2])] + 1)]
                order.append(("l", i[int(m[2])]))
            elif m := re.match(r"DM\(I(\d+), M6\) = [RF](\d+)", t):
                w += [("m", i[int(m[1])], r[int(m[2])]), ("i", int(m[1]), i[int(m[1])] + 1)]
                order.append(("s", i[int(m[1])]))
            elif m := re.match(r"[RF](\d+) = DM\((-?\d+), I(\d+)\)", t):
                a = i[int(m[3])] + int(m[2])
                w.append(("r", int(m[1]), mem.get(a, 0)))
                order.append(("l", a))
            elif m := re.match(r"DM\((-?\d+), I(\d+)\) = [RF](\d+)", t):
                a = i[int(m[2])] + int(m[1])
                w.append(("m", a, r[int(m[3])]))
                order.append(("s", a))
            elif m := re.match(r"F(\d+) = F(\d+) ([*+-]) F(\d+)", t):
                x, y = r[int(m[2])], r[int(m[4])]
                v = max(-1e6, min(1e6, {"*": x * y, "+": x + y, "-": x - y}[m[3]]))
                w.append(("r", int(m[1]), v))
                flag = v
            elif m := re.match(r"F(\d+) = MAX\(F(\d+), F(\d+)\)", t):
                v = max(r[int(m[2])], r[int(m[3])])
                w.append(("r", int(m[1]), v))
                flag = v
            elif m := re.match(r"R(\d+) = (-?\d+)$", t):
                w.append(("r", int(m[1]), int(m[2])))
            elif m := re.match(r"COMP\(F(\d+), F(\d+)\)", t):
                flag = r[int(m[1])] - r[int(m[2])]
            else:
                raise AssertionError(t)
        assert len({(a, b) for a, b, _ in w}) == len(w), ln
        for kind, k, v in w:
            {"r": r, "i": i, "m": mem}[kind][k] = v
    return r, i, mem, order, flag


def _program(g: random.Random, n: int, regs: int = 8) -> str:
    out = []
    for _ in range(n):
        d, a, b, k = g.randrange(16), g.randrange(16), g.randrange(16), g.randrange(regs)
        out.append(g.choice([f"F{d} = F{a} {g.choice('*+-')} F{b};"] * 4 + [
            f"F{d} = F{g.randrange(4)} * F{4 + g.randrange(4)};", f"F{d} = F{8 + g.randrange(4)} + F{12 + g.randrange(4)};",
            f"F{d} = MAX(F{a}, F{b});", f"R{d} = DM(I{k}, M6);", f"DM(I{k}, M6) = F{a};",
            f"R{d} = DM({g.randrange(-40, 40)}, I{k});", f"DM({g.randrange(-40, 40)}, I{k}) = R{a};", f"R{d} = {g.randrange(9)};",
            f"COMP(F{a}, F{b});"]))
    return "\n".join("      " + x for x in out) + "\n"


def test_random_programs_keep_every_register_word_access_and_flag():
    g, was, now = random.Random(1), 0, 0
    for k in range(3000):
        t = _program(g, g.randrange(1, 28), regs=4)
        u = P.pair(t)
        assert _run(t, k) == _run(u, k), (t, u)
        was += t.count("\n")
        now += u.count("\n")
    assert now < 0.85 * was                                      # (it pairs: 3000 programs, measured 0.75)


def test_the_control_a_broken_pairing_is_seen():
    """the check bites: a pairing that lets a load move before the store it follows changes what is read"""
    t = "      DM(1, I1) = R2;\n      F3 = F4 * F5;\n      R6 = DM(1, I1);\n      F7 = F6 + F6;\n"
    bad = "      F3 = F4 * F5, R6 = DM(1, I1);\n      DM(1, I1) = R2;\n      F7 = F6 + F6;\n"
    assert _run(t, 5) == _run(P.pair(t), 5)
    assert _run(t, 5) != _run(bad, 5)


def test_a_move_through_i4_to_i7_never_joins_a_compute():
    assert dsl.PAR_I == (0, 1, 2, 3) and P.PAR_I == tuple(str(x) for x in dsl.PAR_I)
    for i in range(4, 8):
        for mv in (f"R4 = DM(I{i}, M6);", f"R4 = DM(2, I{i});", f"DM(2, I{i}) = R5;"):
            t = f"      R1 = R3 + R2;\n      {mv}\n"
            assert P.pair(t) == t
    assert P.pair("      R1 = R3 + R2;\n      R4 = DM(2, I3);\n").count(";") == 1


def test_nothing_crosses_a_label_a_branch_or_an_unknown_line():
    for wall in ("top.:", "      IF NE JUMP 0x1;", "      IF LT R1 = R2 + 1;", "      R3 = EMUCLK;", "      // ---- a comment ----"):
        t = f"      F1 = F2 * F3;\n{wall}\n      R4 = DM(I1, M6);\n"
        assert P.pair(t) == t


def test_a_call_and_its_return_address_stay_by_their_jump():
    t = ("      F1 = F2 * F3;\n      I12 = 0x0;                        // return address - 1: wr_t_ret_1. - 1\n"
         "      R4 = DM(I1, M6);\n      JUMP 0x0;                         // -> wr_t_sub.\n")
    assert P.pair(t) == t


def test_a_simd_region_and_a_hardware_loop_body_are_left_as_written():
    simd = ("      BIT SET MODE1 0x200000;\n      NOP;\n      F1 = F2 * F3;\n      R4 = DM(I1, M6);\n"
            "      BIT CLR MODE1 0x200000;\n")
    assert P.pair(simd) == simd
    hw = ("      LCNTR = R12, DO wr_t_hwend_1. UNTIL LCE;\n      F1 = F2 * F3;\n      R4 = DM(I1, M6);\n"
          ".GLOBAL wr_t_hwend_1.;\nwr_t_hwend_1.:\n      F5 = F6 + F7, DM(I2, M6) = F5;\n")
    assert P.pair(hw) == hw
    after = hw + "      F1 = F2 * F3;\n      R4 = DM(I1, M6);\n"
    assert P.pair(after).count(";") == hw.count(";") + 1          # (after the body's last instruction: paired again)


def test_the_computes_keep_their_order():
    """ours: a later branch reads the last ALU operation's flags, which need not be the stretch's last compute"""
    t = "      R9 = DM(I1, M6);\n      R1 = R9 - R3;\n      R4 = R5 + R6;\n      F8 = F0 * F4;\n"
    u = P.pair(t)
    assert [x.split("=")[0].strip() for x in re.findall(r"[RF]\d+ = (?!DM)[^,;]+", u)] == ["R1", "R4", "F8"], u


def test_a_shift_by_a_number_and_a_pass_with_an_offset_never_join_a_move():
    for first in ("R1 = LSHIFT R2 BY 3;", "R1 = PASS R2;"):          # (PASS: the second disassembler drops it)
        t = f"      {first}\n      R4 = DM(2, I1);\n"
        assert P.pair(t) == t
    t = "      R1 = LSHIFT R2 BY 3;\n      R4 = DM(I1, M6);\n"
    assert P.pair(t) == t


def test_offset_0_never_joins():
    t = "      R1 = R3 + R2;\n      R4 = DM(0, I1);\n"
    assert P.pair(t) == t
    assert P.pair(t.replace("DM(0,", "DM(1,")).count(";") == 1
