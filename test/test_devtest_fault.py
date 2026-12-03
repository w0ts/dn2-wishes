"""The fault record's one stock edit (csrc/devtest/fault.S, fault.c; 2026-11-28): OS 1.12's exception reporter 0x4011ed4a
has its first three instructions replaced by a jmp to dt_fault_hook, which replays exactly them and goes on after them."""

from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODE = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
FAULT_S = (ROOT / "csrc/devtest/fault.S").read_text()
SITE = 0x4011ED4A


def test_the_reporters_first_three_instructions_are_replaced_by_a_jmp_to_the_hook():
    found = [e for e in CODE["edits"] if e["va"] == SITE]
    assert len(found) == 1
    assert found[0]["stock"] == "4fefffc848d73c0c246f003c"          # lea -56(%sp),%sp ; movem.l %d2-%d3/%a2-%a5,(%sp) ; movea.l 60(%sp),%a2
    assert found[0]["new"] == "4ef9" + f"{CODE['c_text_symbols']['dt_fault_hook']:08x}" + "4e714e714e71"
    assert "dt_fault_hook" in CODE["layout"]


def test_the_hook_replays_those_instructions_and_goes_on_after_them():
    body = FAULT_S[FAULT_S.index("dt_fault_hook:"):]
    lines = [" ".join(l.split("|")[0].split()) for l in body.splitlines()[1:] if l.split("|")[0].strip()]
    assert lines[-4:] == ["lea -56(%sp), %sp", "movem.l %d2-%d3/%a2-%a5, (%sp)", "movea.l 60(%sp), %a2", "jmp 0x4011ED56"]
    assert int(re.search(r"jmp\s+(0x[0-9A-Fa-f]+)", body).group(1), 16) == SITE + 12


def test_no_other_edit_touches_the_reporter():
    for e in CODE["edits"]:
        if e["va"] == SITE:
            continue
        lo, hi = e["va"], e["va"] + len(e["new"]) // 2
        assert hi <= SITE or lo >= SITE + 12, hex(e["va"])


def test_the_record_stays_inside_the_profilers_extent_and_below_the_monitors_state():
    hdr = (ROOT / "csrc/devtest/monitor.h").read_text()
    at = int(re.search(r"#define FAULT_AT (0x[0-9A-Fa-f]+)u", hdr).group(1), 16)
    mon = int(re.search(r"#define MON_AT (0x[0-9A-Fa-f]+)u", hdr).group(1), 16)
    assert at >= 64 * 4 + 65536 * 12 and at + (24 + 64) * 4 <= mon
    assert "FAULT_AT >=" in hdr                                      # the header holds the same as a _Static_assert
