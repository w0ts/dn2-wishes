# SPDX-License-Identifier: AGPL-3.0-or-later
"""sharc_memmap's recorder: what a fixup does in a step's place, or after it, belongs to that step's instruction. (2026-12-25:
such accesses, every two-pass SIMD load and store among them, were counted as the harness's and left out of the map.)"""

import pathlib
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sharc_memmap as MM  # noqa: E402

PC = 0xBF2C0D


def _runner() -> SimpleNamespace:
    return SimpleNamespace(state=SimpleNamespace(pc_sw=PC))


def _pre(act):
    return MM.attributed(lambda self, runner, insn: act)


def test_a_replaced_step_runs_under_its_instruction():
    seen = []
    kind, run = _pre(("replace", lambda r: seen.append(MM.EXEC[0])))(None, _runner(), None)
    assert kind == "replace"
    run(_runner())
    assert seen == [PC] and MM.EXEC[0] is None


def test_what_follows_a_step_runs_under_the_steps_instruction():
    seen = []
    after = _runner()
    act = _pre(lambda r: seen.append(MM.EXEC[0]))(None, _runner(), None)
    after.state.pc_sw = PC + 3                   # the step has moved on
    act(after)
    assert seen == [PC] and MM.EXEC[0] is None


def test_no_fixup_stays_none():
    assert _pre(None)(None, _runner(), None) is None


def test_the_instruction_is_dropped_when_a_fixup_stops():
    def halt(_r):
        raise RuntimeError("halt")
    _, run = _pre(("replace", halt))(None, _runner(), None)
    with pytest.raises(RuntimeError):
        run(_runner())
    assert MM.EXEC[0] is None
