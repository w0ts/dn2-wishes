"""scripts/sharc_resolve_jumps.py near_jumps: a unit's jumps counted from their own place, and what FASCIA's unit keeps to move."""
from __future__ import annotations

import pathlib
import re
import sys

import pytest

from dnfw.rift import genie as GN
from dnfw.waverider import reloc

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sharc_resolve_jumps as R

SRC = """.SECTION/PM seg_pmco;
wr_a.:
      R0 = 0x1;
      IF EQ JUMP (PC, 0x0);                  // -> wr_b.
      JUMP (PC, 0x0);                        // -> wr_a.
      JUMP 0x0;                              // -> wr_b.
wr_b.:
      R0 = 0x2;
"""


def test_a_near_jump_counts_from_itself():
    offs = [0, 4, 10, 16, 22]                                    # bytes: 4, then three of 6
    lo = 0x828800
    out = R.near_jumps(SRC, lo, offs, {"wr_a": lo, "wr_b": lo + 11})
    assert re.findall(r"JUMP (\(PC, [^)]*\)|0x\w+);", out) == ["(PC, 0x9)", "(PC, -0x5)", "0x0"]
    assert R.near_jumps(out, lo + 64, offs, {"wr_a": lo + 64, "wr_b": lo + 75}) == out      # it moves with the unit


def test_a_label_it_does_not_have_stops_it():
    with pytest.raises(SystemExit, match="no label 'wr_b'"):
        R.near_jumps(SRC, 0, [0, 4, 10, 16, 22], {"wr_a": 0})


def test_fascia_is_within_the_loaders_relocations():
    u = GN.unit("FASCIA")
    code = [ln.split("//")[0] for ln in u.text.splitlines()]
    moved = sum(bool(re.search(r"JUMP 0x|I12 = 0x", c)) for c in code) + len(GN.text_refs(u.text, u.areas))
    assert not any("JUMP 0x" in c for c in code) and 400 < moved + 1 <= reloc.RELOC_MAX      # (+ 1: the walk's JUMP to it)
