"""DN2_GUARD=0 (2026-12-25, a measuring build): the frame guard's entry sets LIMIT and INS_DEADLINE out of reach; unset or "1"
emits nothing more, so the guarded build stays as it was, byte for byte"""
from __future__ import annotations

import pathlib

import pytest

from dnfw.perc import dsl
from dnfw.perc import guard as G


def _entry_text() -> str:
    p = dsl.Prog("emit")
    G.entry(p)
    return p.text()


@pytest.mark.parametrize("value", (None, "", "1"))
def test_the_guarded_entry_is_unchanged(monkeypatch, value):
    monkeypatch.delenv("DN2_GUARD", raising=False)
    plain = _entry_text()
    if value is not None:
        monkeypatch.setenv("DN2_GUARD", value)
    assert not G.guard_off()
    assert _entry_text() == plain
    assert f"{G.OFF_LINE:#x}" not in plain.lower()


def test_guard_off_puts_the_line_out_of_reach(monkeypatch):
    monkeypatch.delenv("DN2_GUARD", raising=False)
    plain = _entry_text().splitlines()
    monkeypatch.setenv("DN2_GUARD", "0")
    assert G.guard_off()
    off = _entry_text().splitlines()
    assert len(off) - len(plain) == 3
    words = [line.split("//")[0].strip().lower() for line in off]
    at = words.index(f"r8 = {G.OFF_LINE:#x};")
    assert words[at + 1:at + 3] == [f"dm({G.LIMIT:#x}) = r8;", f"dm({G.INS_DEADLINE:#x}) = r8;"]
    assert off[:at] + off[at + 3:] == plain


def test_the_off_line_leaves_room_for_every_sum():
    """clock (under a frame) + any ask (under a frame) stays far below the line, and the line far below 2^31: no compare overflows"""
    assert G.OFF_LINE > 100 * G.FRAME_CYCLES
    assert G.OFF_LINE + 4 * G.FRAME_CYCLES < 1 << 31


def test_the_coldfire_build_turns_the_voice_budget_off(monkeypatch):
    """DN2_GUARD=0 adds the C define; the setting's reads go through BUDGET_OFF_NOW, which is the setting without it"""
    src = (pathlib.Path(__file__).resolve().parents[1] / "csrc/load/load.c").read_text()
    assert "#ifdef DN2_GUARD_OFF" in src and "load_off = (u8)BUDGET_OFF_NOW();" in src and "return !BUDGET_OFF_NOW();" in src
    assert "set_flag(SET_BUDGET_OFF)" not in src.replace("#define BUDGET_OFF_NOW() set_flag(SET_BUDGET_OFF)", "")
