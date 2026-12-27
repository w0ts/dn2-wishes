"""dnfw.waverider.abi1: a field our units no longer use stays in the ABI, kept with its reason, or the abi step fails"""
from __future__ import annotations

import copy

import pytest

from dnfw.waverider import abi1

LISTS = {"imports": [], "pool": [], "sites": [], "dsp_services": [], "formats": {}, "contract": {"sha256": "x"}}
WHY = "the render scratch, laid out by the base"
OLD = {"version": "1.0", "why": "", **LISTS, "blocks": {"mnm": {"fields": [[772, "w"], [2436, "w"]]}}}
TREE = {**LISTS, "blocks": {"mnm": {"fields": [[772, "p"], [772, "w"]]}}}


def test_a_lost_field_is_refused_until_it_is_kept():
    with pytest.raises(ValueError, match="2436"):
        abi1.entry("1.1", "new", OLD, tree=TREE)
    new = abi1.entry("1.1", "new", OLD, {("mnm", 2436, "w"): WHY}, TREE)
    assert new["blocks"]["mnm"] == {"fields": [[772, "p"], [772, "w"], [2436, "w"]], "kept": [[2436, "w", WHY]]}
    assert abi1.problems([OLD, new], TREE) == []


def test_a_lost_field_no_entry_keeps_still_fails():
    new = {**TREE, "version": "1.1", "why": ""}
    assert any("drops block mnm" in b for b in abi1.problems([OLD, new], TREE))
    held = copy.deepcopy(new)
    held["blocks"]["mnm"]["fields"].append([2436, "w"])
    assert any("no longer used" in b for b in abi1.problems([OLD, held], TREE))


def test_a_field_still_used_cannot_be_kept_by_mistake():
    with pytest.raises(ValueError):
        abi1.entry("1.1", "new", OLD, {("mnm", 2436, "w"): WHY, ("mnm", 772, "w"): WHY}, TREE)


@pytest.mark.parametrize("kept, said", (([2436, "w", " "], "reason"), ([2440, "w", WHY], "not one of its fields")))
def test_a_bad_kept_row_is_said(kept, said):
    new = abi1.entry("1.1", "new", OLD, {("mnm", 2436, "w"): WHY}, TREE)
    new["blocks"]["mnm"]["kept"] = [kept]
    assert any(said in b for b in abi1.problems([OLD, new], TREE))
