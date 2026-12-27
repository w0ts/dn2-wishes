"""The voice chain's scheduled loops (dnfw.voicechain.kernel): each one is its stage's arithmetic, and the check sees a wrong one."""

from __future__ import annotations

import re

import pytest

from dnfw.perc import mf
from dnfw.voicechain import kernel as K, match, stages
from dnfw.voicechain.pairs import BLOCK, FRAME
from dnfw.voicechain.schedules import SCHEDULES


@pytest.mark.parametrize("name", sorted(stages.ALL))
def test_a_schedule_is_its_stage(name):
    K.replay(stages.ALL[name](), SCHEDULES[name])


@pytest.mark.parametrize("name", sorted(stages.ALL))
def test_a_schedule_is_code_a_build_may_carry(name):
    s = SCHEDULES[name]
    for line in s.lines:
        if not line.startswith(("TABLE", "RING")) and mf.classify(line):
            mf.check_line(line)
    assert 8 * len(s.slots) <= BLOCK - FRAME


@pytest.mark.parametrize("name", sorted(stages.ALL))
def test_a_changed_register_is_seen(name):
    """every register an instruction reads, changed to another one, one at a time"""
    spec, s = stages.ALL[name](), SCHEDULES[name]
    for k, line in enumerate(s.lines):
        if line.startswith("TABLE"):
            continue
        for m in re.finditer(r"(?<=[*+] F)\d+|(?<=CLIP F)\d+|(?<=AND R)\d+|(?<=PASS R)\d+|(?<=RING R)\d+|(?<=RING4 R)\d+", line):
            other = f"{line[:m.start()]}{(int(m[0]) + 1) % 16}{line[m.end():]}"
            bad = s._replace(lines=(*s.lines[:k], other, *s.lines[k + 1:]))
            try:
                K.replay(spec, bad)
            except (AssertionError, KeyError):
                continue
            pytest.fail(f"{other} passed for {line}")


def test_the_search_finds_a_schedule_and_the_check_sees_a_lost_ramp():
    spec = stages.dc()
    left = iter(range(400))
    s = K.search(spec, 3, lambda: next(left, None) is not None)
    assert s is not None and K.length(s) >= K.floor(spec)
    over = stages.over()
    lost = SCHEDULES["over"]
    k = next(i for i, ln in enumerate(lost.lines) if re.match(r"F(\d+) = F\1 \+ F", ln))
    with pytest.raises((AssertionError, KeyError)):
        K.replay(over, lost._replace(lines=(*lost.lines[:k], *lost.lines[k + 1:])))


@pytest.mark.parametrize("name", sorted(stages.ALL))
def test_what_a_loop_reads_first_is_what_it_needs(name):
    """each value starts in a register or in the frame, and one that is not there is missed"""
    s = SCHEDULES[name]
    needs = set(K.reads_first(s))
    assert needs | set(s.regs) == set(s.slots) - {K.PARK}
    assert not needs & set(s.regs)


def test_the_plan_matches_type_and_routing_first_then_routing():
    one, two = (1, 0, 0, 0), (3, 0, 0, 0)
    after, odd = (1, 1, 0, 0), (1, 2, 0, 0)
    assert match.plan([one, two, one, two], 0) == [(0, 2), (1, 3)]
    assert match.plan([one, two, after, odd, odd], 0) == [(0, 1), (2, 2), (3, 3), (4, 4)]
    assert match.plan([one, one, one], 0b010) == [(0, 2), (1, 1)]
    assert match.read([1 << 14 | 2 | 3 << match.SECOND, 1 << 14 | 1 | 1 << match.SECOND, 0, 5]) == [(1, 1), (2, 3)]


def test_the_check_sees_a_comb_that_mixes_up_its_delay():
    spec, s = stages.comb(), SCHEDULES["comb"]
    assert s.slots[:s.slots.index("bo") + 1] == SCHEDULES["comb_near"].slots[:s.slots.index("bo") + 1]     # one frame for both
    k = next(i for i, ln in enumerate(s.lines) if ln.startswith("RING"))
    i, a, b = re.findall(r"\d+", s.lines[k])
    for bad in ((f"RING R{i} -> R{b}, R{a};",), (), (s.lines[k], s.lines[k])):     # the two reads swapped, none, written twice
        with pytest.raises((AssertionError, KeyError)):
            K.replay(spec, s._replace(lines=(*s.lines[:k], *bad, *s.lines[k + 1:])))
