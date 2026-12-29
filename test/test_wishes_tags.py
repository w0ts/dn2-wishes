"""The wishes record's tags (csrc/wishes/wish.h, docs/design/system/wishes-record.md): one field, one tag, never
reused. 2026-12-10: MOD SETUP's marks (csrc/matrix/setup.c, its own #define) and FILTER 2 (wish.h WT_FLT2) had both
taken 0x0015 in the sound's record, so each overwrote and misread the other; this test reads every tag the C uses."""

from __future__ import annotations

import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSRC = ROOT / "csrc"
WISH_H = CSRC / "wishes" / "wish.h"
FLAGS = {"WT_MUST", "WT_MACHINE"}                  # bits 15 and 14 of a tag, not fields
# tags of another item's record (wish_item): the kit's, keyed by the kit's own address, never a sound's
OTHER_RECORDS = {"CHR_TAG": ("csrc/fxpage/fxp.c", 0x0101),      # the chorus send's TYPE
                 "RVB_TAG": ("csrc/fxpage/fxp.c", 0x0102)}      # the send reverb's BOOST (6133e9e0)
CALL = re.compile(r"\bwish_(?:get|put)\s*\(([^;]*?),\s*([A-Za-z_][A-Za-z0-9_]*|0x[0-9A-Fa-f]+|\d+)\s*,", re.S)


def _sources() -> list[pathlib.Path]:
    return [p for p in sorted(pathlib.Path(d, n) for d, _, ns in os.walk(CSRC, followlinks=True) for n in ns) if p.suffix in (".c", ".h", ".S")]   # (follows the kit symlinks)


def _defines() -> dict[str, list[tuple[str, int]]]:
    """every `#define WT_NAME 0x....` in csrc -> [(file, value)]"""
    out: dict[str, list[tuple[str, int]]] = {}
    for p in _sources():
        for m in re.finditer(r"^#define\s+(WT_[A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+)u?\b", p.read_text(errors="replace"), re.M):
            out.setdefault(m.group(1), []).append((str(p.relative_to(ROOT)), int(m.group(2), 16)))
    return out


def test_every_field_tag_is_defined_once_in_wish_h():
    defs = _defines()
    assert defs, "no WT_ tag found"
    for name, places in defs.items():
        assert [f for f, _ in places] == ["csrc/wishes/wish.h"], f"{name} defined at {places}: tags live in wish.h only"


def test_no_two_fields_share_a_tag():
    seen: dict[int, str] = {}
    for name, places in _defines().items():
        if name in FLAGS:
            continue
        for _, v in places:
            assert v & 0xC000 == 0, f"{name} {v:#06x}: a field's number carries no flag bit"
            assert v not in seen, f"{name} and {seen[v]} share the tag {v:#06x}"
            seen[v] = name
    for name, (_, v) in OTHER_RECORDS.items():
        assert v not in seen, f"{name} {v:#06x} (another item's record) and {seen[v]} share a number"
        seen[v] = name


def test_other_records_are_their_defines():
    """each OTHER_RECORDS tag is #defined once, in its file, with the number listed"""
    for name, (rel, v) in OTHER_RECORDS.items():
        got = re.findall(rf"^#define\s+{name}\s+(0x[0-9A-Fa-f]+)u?\b", (ROOT / rel).read_text(), re.M)
        assert [int(x, 16) for x in got] == [v], f"{rel}: {name} {got}"


def test_every_get_and_put_names_a_wish_h_tag():
    """a wish_get / wish_put in csrc names its tag by a WT_ name of wish.h (or another record's, listed above): a field
    cannot take a number of its own outside the list again"""
    names = set(_defines())
    for p in _sources():
        rel = str(p.relative_to(ROOT))
        if rel.startswith("csrc/wishes/tlv.c"):
            continue                                  # the definitions themselves (tag is a parameter there)
        for m in CALL.finditer(p.read_text(errors="replace")):
            tag = m.group(2)
            if tag in OTHER_RECORDS:
                assert rel == OTHER_RECORDS[tag][0], f"{rel}: {tag}"
                continue
            assert tag in names, f"{rel}: wish_get/put with tag {tag!r}, not a wish.h WT_ name"


def test_the_marks_left_0x0015_and_filter_2_kept_it():
    """FILTER 2 keeps 0x0015 (its values are in every saved FILTER 2 sound, dnfw.filter2.design.TAG); MOD SETUP's marks
    are 0x0018; a 0x0015 field saved before is read by what its bytes are (tlv.c wish_old_marks)"""
    defs = {k: v[0][1] for k, v in _defines().items()}
    assert defs["WT_FLT2"] == 0x0015 and defs["WT_MX_SETUP"] == 0x0018
    from dnfw.filter2 import design
    assert design.TAG == defs["WT_FLT2"]
    setup = (CSRC / "matrix" / "setup.c").read_text()
    assert setup.count("wish_marks_get(") == 2 and "wish_marks_out(" in setup
    f2 = (CSRC / "filter2" / "f2.c").read_text()
    assert "wish_old_marks(" in f2 and "wish_marks_out(" in f2
