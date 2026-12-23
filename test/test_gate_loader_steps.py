"""The DSP loader's gate steps (2026-12-18, one per case of scripts/sharc_loader_step.py): every case has its step, its time and
its memory peak, and a case that is compared with another run is one --own-refs knows how to make."""

import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                      # (a dataclass looks its module up there)
    spec.loader.exec_module(mod)
    return mod


LOADER = load("sharc_loader_step")
GATE = (ROOT / "scripts/ship_gate.py").read_text()
STEPS = re.findall(r'^    "(\w+)": "', GATE[GATE.index("\nLOADER_STEPS = {"):GATE.index("\nEMU = (")], re.M)


def test_every_case_is_a_step():
    assert tuple(STEPS) == LOADER.CASES


def test_every_step_has_its_measured_time_and_peak():
    steps = json.loads((ROOT / "scripts/gate_times.json").read_text())["steps"]
    for case in LOADER.CASES:
        assert steps[f"loader-{case}"]["expect_s"] > 0 and steps[f"loader-{case}"]["mem_gb"] > 0
    assert "loader" not in steps


def test_a_case_judged_against_a_reference_makes_it():
    """the names judge() compares with, read from its own text, are the ones own_refs has"""
    text = (ROOT / "scripts/sharc_loader_step.py").read_text()
    body = text[text.index("\ndef judge("):text.index("\ndef field32(")]
    blocks = re.split(r"\n    (?=if case (?:==|in) )", body)
    used = {"empty": set(), "built": set(), "pick": set()}
    for b in blocks[1:]:
        cases = [c for c in re.findall(r'"(\w+)"', b.split(":\n", 1)[0]) if c in LOADER.CASES]
        for what, mark in (("empty", 'refs["empty"]'), ("built", "tables_as_built("), ("pick", 'refs["pick"]')):
            if mark in b:
                used[what] |= set(cases)
    used["pick"] &= {"moved", "abi"}                         # (pick, moved, stale and abi share a block; moved and abi compared)
    used["empty"] |= {"areas"}                               # (judge_areas)
    assert used == {"empty": set(LOADER.AS_EMPTY), "built": set(LOADER.AS_BUILT), "pick": set(LOADER.AS_PICK)}


def test_a_load_is_given_the_blocks_its_phases_take():
    """copy's one request (every unit the pool holds) against the loader's phases, a block a step (dnfw.waverider.ldserve): take 1,
    MDMA1 1 and the 2 the model holds it, verify, relocations, the clear (each area's words, one block an area and the one that
    finds none left: ldareas x_aclr), the patches 1; and one block an AREA op. 2026-12-19: the areas' blocks were not in the bound"""
    from dnfw.waverider import loader as LD, lou, reloc
    need = 0
    for op in LOADER.copy_plan(LD, lou)[1].ops:
        if op.kind != lou.LOAD:
            need += 1
            continue
        areas, refs = LD.unit_areas(op.unit)
        clear = sum(-(-a.total() // (4 * LD.CHUNK)) for a in areas if a.kind != reloc.A_CONST and not a.flags & reloc.F_NOZERO)
        took = (1 + 3 + max(1, -(-LD.unit_record(op.unit)[3] // LD.CHUNK))
                + max(1, -(-(len(LD.relocs(op.unit)) + len(refs)) // lou.RCHUNK)) + clear + len(areas) + 1 + 1)
        assert took <= LOADER.load_blocks(op.unit), LD.all_units()[op.unit]
        need += took
    assert need <= LOADER.stuck_after(LOADER.copy_plan(LD, lou)[1].ops)
