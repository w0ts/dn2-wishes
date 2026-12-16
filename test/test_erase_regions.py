"""ERASE THIS FIRMWARE'S DATA (csrc/sampler/erase.c, mode 0; the User, 2026-12-10, after the rule of 2026-11-27: a
firmware erases only its own data): the ranges its jobs name, read from the C source, are exactly the gate step's
regions (scripts/emu_erase.py), and those are Wishes' records as the registry (dnfw.multitone.mtfw) names them: the
microtuning and PERFORM records among them; never the sample library, Multitone's root, stamps or slots, the move
marks, or another line's own formats."""

from __future__ import annotations

import ast
import importlib
import operator
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

E = importlib.import_module("emu_erase")             # scripts/ on the path above

C = (ROOT / "csrc" / "sampler" / "erase.c").read_text()
# POOL_BYTES comes from the build (dnfw.waverider.cpage); erase.c's static assert pins the end it gives
FIXED = {"POOL_STORE_END": 0x6C8001}


def defines() -> dict[str, str]:
    return {m.group(1): m.group(2) for m in re.finditer(r"^#define (\w+) ([^/\n]+?)\s*(?:/\*.*)?$", C, re.M)}


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.FloorDiv: operator.floordiv,
       ast.Div: operator.floordiv}


def value(expr: str, d: dict[str, str], seen: tuple[str, ...] = ()) -> int:
    """a #define's value: integers, names and + - * / (C's unsigned division)"""
    def ev(node: ast.AST) -> int:
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.Name):
            n = node.id
            if n in FIXED:
                return FIXED[n]
            if n in d and n not in seen:
                return value(d[n], d, seen + (n,))
            raise KeyError(n)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        raise ValueError(ast.dump(node))
    return ev(ast.parse(re.sub(r"\b(0x[0-9A-Fa-f]+|\d+)u\b", r"\1", expr), mode="eval").body)


def jobs() -> list[tuple[int, int]]:
    """mode 0's jobs, [first, end) each, the empty ones left out"""
    body = C[C.index("static void er_job("):C.index("static int er_inside(")]
    d = defines()
    out = []
    for m in re.finditer(r"case \d+:(?: case \d+:)* \*a = ([^;]+); \*b = ([^;]+); return;", body):
        a, b = value(m.group(1), d), value(m.group(2), d)
        if b > a:
            out.append((a, b))
    return out


def test_the_jobs_are_the_gate_steps_regions():
    assert E.joined(jobs()) == E.joined(E.regions(E.DEVICE))     # (a header job and its frames touch: one range)


def test_the_regions_are_wishes_records_and_nothing_else():
    assert E.registry_problems() == []


def test_the_tunings_and_perform_are_erased():
    got = jobs()
    for a, b in ((0x6E0400, 0x6E0500), (0x6E0500, 0x6E0600)):
        assert any(x <= a and b <= y for x, y in got)


def test_never_the_library_nor_the_marks():
    got = jobs()
    for a, b in ((0x6F0000, 0x6F0701), (0x6FF800, 0x6FF805), (0x700000, 1 << 40), (0x5FFC00, 0x5FFC01),
                 (0x5FF102, 0x5FF103), (0x4D8000, 0x5D8000)):
        assert not any(a < y and x < b for x, y in got), hex(a)
    inside = C[C.index("static int er_inside("):C.index("/* -- the cells' look")]
    assert "LIB_" not in inside and "smp_lib_ceil" not in inside


def test_a_regions_check_fails_without_the_tunings():
    old = [r for r in E.regions(E.DEVICE) if r[0] not in (E.TUNE, E.PERF)]
    assert any("DN2T" in p for p in E.registry_problems(old)) and any("DN2P" in p for p in E.registry_problems(old))


def test_the_own_identity_engine_may_read_the_identities_at_power_on():
    """2026-12-13 (MT_SV_OWN): Wishes' own identity engine reads DN2H (0x5EF100..0x5EF1FF, the registry's span) at
    power-on, as stage 1's did; a read inside it is not outside, a write there is, and so is a read past it"""
    assert E.identities_read("R", 0x5EF100, 128) and E.identities_read("R", 0x5EF180, 128)
    assert not E.identities_read("W", 0x5EF100, 1)
    assert not E.identities_read("R", 0x5EF180, 129)
    assert not E.identities_read("R", 0x5EF000, 1)
