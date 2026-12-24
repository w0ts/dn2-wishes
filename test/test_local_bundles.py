"""scripts/local_bundles.py, scripts/multitone_bundle.py and dn2patch.build's mod list: the local test bundles that
`make serve` (w0ts.github.io) lays into a preview site, and the registry `dnfw mods` imports lazily."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import local_bundles as lb  # noqa: E402
import multitone_bundle as mb  # noqa: E402


def _dn2patch():
    spec = importlib.util.spec_from_file_location("dn2patch_t", ROOT / "tools" / "patcher" / "dn2patch.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_lay_out_puts_the_bundle_rows_first_and_keeps_the_others(tmp_path):
    bundle, out = tmp_path / "bundle", tmp_path / "out"
    (bundle / "stage1").mkdir(parents=True)
    (bundle / "stage1" / "code-1.zip").write_bytes(b"zip")
    (bundle / "multitone.json").write_text(json.dumps([{"version": "local-aa", "sha256": "aa"}]))
    out.mkdir()
    (out / "multitone.json").write_text(json.dumps([{"version": "1.0", "sha256": "bb"},
                                                    {"version": "old-aa", "sha256": "aa"}]))
    assert lb.lay_out("multitone", bundle, out) == "aa"
    rows = json.loads((out / "multitone.json").read_text())
    assert [r["version"] for r in rows] == ["local-aa", "1.0"]      # same sha256 replaced, others kept, new first
    assert (out / "stage1" / "code-1.zip").read_bytes() == b"zip"


def test_lay_out_keeps_a_released_row_of_the_same_build(tmp_path):
    bundle, out = tmp_path / "bundle", tmp_path / "out"
    bundle.mkdir()
    (bundle / "wishes.json").write_text(json.dumps([{"release": "2.0.0-local", "sha256": "aa", "gate": None,
                                                     "local_test": {"brick_risk_sha256": "aa"}}]))
    out.mkdir()
    (out / "wishes.json").write_text(json.dumps([{"release": "2.0.0", "sha256": "aa", "gate": "g.json",
                                                  "lamps": [{"id": "wishes"}]},
                                                 {"release": "1.1.1", "sha256": "bb", "gate": "h.json"}]))
    assert lb.lay_out("wishes", bundle, out) == "aa"
    rows = json.loads((out / "wishes.json").read_text())
    assert [r["release"] for r in rows] == ["2.0.0", "1.1.1"]          # the released row and its lamps stay
    assert rows[0]["lamps"] == [{"id": "wishes"}]


def test_lay_out_into_an_empty_folder(tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "wishes.json").write_text(json.dumps([{"release": "1-local", "sha256": "cc"}]))
    assert lb.lay_out("wishes", bundle, tmp_path / "new") == "cc"
    assert json.loads((tmp_path / "new" / "wishes.json").read_text())[0]["release"] == "1-local"


def test_source_key_follows_the_stock_files(tmp_path):
    a, b = tmp_path / "a.syx", tmp_path / "b.syx"
    a.write_bytes(b"one")
    b.write_bytes(b"two")
    k1 = lb.source_key("multitone", {"dn2": a})
    assert k1 == lb.source_key("multitone", {"dn2": a})
    assert k1 != lb.source_key("multitone", {"dn2": b})
    assert k1 != lb.source_key("wishes", {"dn2": a})


def test_usage_and_unknown_kind_exit_2(capsys):
    assert lb.main([]) == 2
    assert lb.main(["other", "x"]) == 2


def test_missing_stock_is_a_warning_not_a_failure(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(lb, "stock_files", lambda: {})
    assert lb.main(["multitone", str(tmp_path)]) == 0
    assert "WARNING" in capsys.readouterr().out
    assert not (tmp_path / "multitone.json").exists()


def test_multitone_row_replaces_its_version_and_goes_first(tmp_path):
    (tmp_path / "multitone.json").write_text(json.dumps([{"version": "v1"}, {"version": "v2"}]))
    mb.write_row(tmp_path, {"version": "v2", "sha256": "new"})
    rows = json.loads((tmp_path / "multitone.json").read_text())
    assert rows == [{"version": "v2", "sha256": "new"}, {"version": "v1"}]


def test_multitone_bundle_refuses_an_uncleared_build_without_local_test(tmp_path, capsys):
    build = tmp_path / "s1.syx"
    build.write_bytes(b"not cleared")
    assert mb.main([str(build), "v", str(tmp_path / "out")]) == 1
    assert "REFUSED" in capsys.readouterr().out


def test_dn2patch_wishes_build_needs_dt2_and_md(tmp_path, monkeypatch):
    m = _dn2patch()
    m.WORK = tmp_path / "work"
    monkeypatch.setattr(m, "dn2_sections", lambda data, into: into)
    dn2 = tmp_path / "dn2.syx"
    dn2.write_bytes(b"\xf0\xf7")
    with pytest.raises(m.PatchError, match="Digitakt II and Machinedrum"):
        m.build(str(dn2), None, None, str(tmp_path / "out.syx"))


def test_dn2patch_empty_mod_list_is_refused(tmp_path, monkeypatch):
    m = _dn2patch()
    m.WORK = tmp_path / "work"
    monkeypatch.setattr(m, "dn2_sections", lambda data, into: into)
    dn2 = tmp_path / "dn2.syx"
    dn2.write_bytes(b"\xf0\xf7")
    with pytest.raises(m.PatchError, match="no mod"):
        m.build(str(dn2), None, None, str(tmp_path / "out.syx"), mods=[])


def test_registry_imports_a_mod_only_when_asked(monkeypatch):
    from dnfw.cli import mods
    assert list(mods.REGISTRY) == list(mods.MOD_IDS)
    assert len(mods.REGISTRY) == len(mods.MOD_IDS)
    assert mods.REGISTRY["multitone"].ID == "multitone"
    with pytest.raises(KeyError):
        mods.REGISTRY["nothing"]
