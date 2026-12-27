"""The stock machines' runner corrections and tuning (scripts/sharc_dn2_fixups.py G20 to G23; docs/research/sharc/
stock-machines.md section 1): on in every run, each left out only by DNFW_FIXUPS_OFF, which names its own snapshot."""

from __future__ import annotations

import importlib
import pathlib
import struct
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
ONE_WORD = {"l": 1, "x": 1, "w": 1}


def _fixups(monkeypatch, off: str = ""):
    monkeypatch.setenv("DNFW_FIXUPS_OFF", off)
    monkeypatch.delenv("DNFW_FIXUPS_ON", raising=False)
    import sharc_dn2_fixups as FX  # noqa: PLC0415
    return importlib.reload(FX)


@pytest.fixture(autouse=True)
def _back(monkeypatch):
    yield
    monkeypatch.undo()
    import sharc_dn2_fixups as FX  # noqa: PLC0415
    importlib.reload(FX)


def _fields(FX, monkeypatch):
    monkeypatch.setattr(FX, "F", lambda f, name: f[name])
    return FX


def test_on_by_default(monkeypatch):
    FX = _fields(_fixups(monkeypatch), monkeypatch)
    assert FX.INIT_REV == "_g23"
    assert FX.one_word_4b("4b", ONE_WORD)
    assert FX.BY_WIDTH == {"3d", "4d", "4b"}
    assert struct.unpack_from("<H", FX.tuned(bytes(2688)), 0xA58)[0] == 4400


def test_the_old_way_is_asked_for_by_name(monkeypatch):
    FX = _fields(_fixups(monkeypatch, "G20,G21,G23"), monkeypatch)
    assert FX.INIT_REV == "_g23_off_G20_G21_G23"
    assert not FX.one_word_4b("4b", ONE_WORD)
    assert FX.BY_WIDTH == {"3d", "4d"}
    frame = bytes(2688)
    assert FX.tuned(frame) is frame


def test_the_variable_that_named_them_is_refused(monkeypatch):
    FX = _fixups(monkeypatch)
    monkeypatch.setenv("DNFW_FIXUPS_ON", "G20")
    with pytest.raises(SystemExit, match="DNFW_FIXUPS_ON is gone"):
        importlib.reload(FX)


def test_g20_is_that_form_only(monkeypatch):
    FX = _fields(_fixups(monkeypatch), monkeypatch)
    assert not FX.one_word_4b("3b", ONE_WORD)
    assert not any(FX.one_word_4b("4b", {**ONE_WORD, k: 0}) for k in ONE_WORD)


def test_g22_steps_normal_words(monkeypatch):
    FX = _fixups(monkeypatch)
    assert FX.g22_index(0x266490, 2) == 0x266498                 # L1: + 2 long words is + 8 bytes, not 16
    assert FX.g22_index(0x266490, 0xFFFFFFFE) == 0x266488         # a negative step
    assert FX.g22_index(0x80001000, 1) == 0x80001004              # DDR too
    assert FX.g22_index(0x20001000, 1) is None                    # L2: the runner's own step stays


def test_g23_tunes_a_frame_at_zero_only(monkeypatch):
    FX = _fixups(monkeypatch)
    frame = bytes(2688)
    other = bytearray(frame)
    struct.pack_into("<H", other, 0xA58, 4321)
    assert FX.tuned(bytes(other)) == bytes(other)
    assert FX.tuned(frame)[:0xA58] == frame[:0xA58] and FX.tuned(frame)[0xA5A:] == frame[0xA5A:]
