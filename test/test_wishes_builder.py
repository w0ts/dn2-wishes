"""The Wishes builder page (site/builder.html, builder-worker.js, wishes-verdict.js) and its bundle
(scripts/web_bundle.py --wishes, scripts/wishes_bundle.py).

The rule under test: only a file that a gate record CLEARS can leave the page or the bundler. The
bundler refuses a build without such a record, the site check refuses a folder with any uncleared
file, and the page offers Save only when its build's sha256 is the cleared one.

One build per release (the User, 2026-11-19: no customisation, everything fits): a release's row in
wishes.json is that build, with nothing to choose."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEB = ROOT / "site"
SHA = "bc9018e3280e263140246a4f372f8ca116cc7f865432ba5e77801645fa9aaece"     # DN2wishes_v0.56.1.syx
OTHER = "b6641ca4" + "0" * 56


def _load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def WB():
    return _load("wishes_bundle", ROOT / "scripts" / "wishes_bundle.py")


def _record(sha: str, **gates: str) -> dict:
    return {"build": "x.syx", "sha256": sha, "date": "2026-11-16T00:00:00",
            "gates": gates or {"preflight": "PASS: ok", "unit": "PASS: 1 passed", "boot": "n/a: NOBOOT"},
            "logs": "/home/someone/logs", "interpreters": {"ColdFire steps": "/home/someone/.venv"}}


# -- the rule, in Python (the bundler, the site check) --

def test_cleared_needs_the_same_sha_and_every_gate_passed(WB):
    assert WB.cleared(_record(SHA), SHA)
    assert not WB.cleared(_record(SHA), OTHER)                       # another file
    assert not WB.cleared(_record(SHA, unit="PASS", emu="FAIL: 3 failed"), SHA)
    assert not WB.cleared({**_record(SHA), "gates": {}}, SHA)        # no gate ran
    assert not WB.cleared(None, SHA)
    assert not WB.cleared(_record(""), "")


def test_a_feature_steps_known_issue_clears_only_when_the_record_names_it(WB):
    """2026-11-20: ship_gate's CLEARED TO FLASH with a feature step's KNOWN ISSUE (FEATURE_STEPS) clears for the
    bundle and the page too; KNOWN on a gate the record's known_issues does not name, or a FAIL, never"""
    rec = {**_record(SHA, unit="PASS", slides="KNOWN ISSUE (a feature step: does not block): 2 px"),
           "known_issues": {"slides": "2 px"}}
    assert WB.cleared(rec, SHA)
    assert not WB.cleared({**rec, "known_issues": {}}, SHA)
    assert not WB.cleared({**rec, "known_issues": {"other": "x"}}, SHA)
    assert not WB.cleared({**rec, "gates": {**rec["gates"], "boot": "FAIL: x"}}, SHA)
    pub = WB.public_record(rec)
    assert pub["known_issues"] == ["slides"] and pub["gates"]["slides"] == "KNOWN" and WB.cleared(pub, SHA)


def test_the_published_record_carries_no_local_paths(WB):
    pub = WB.public_record(_record(SHA))
    assert set(pub) == {"build", "sha256", "stock", "date", "gates", "known_issues"}
    assert "/home/" not in json.dumps(pub)
    assert WB.cleared(pub, SHA) and pub["gates"]["boot"] == "n/a"


@pytest.mark.parametrize("record", [None, _record(OTHER), _record(SHA, unit="FAIL")])
def test_the_bundler_refuses_a_build_no_record_clears(WB, tmp_path, record, capsys):
    build = tmp_path / "DN2wishes_v0.56.1.syx"
    build.write_bytes(b"\xf0 not cleared \xf7")
    sha = hashlib.sha256(build.read_bytes()).hexdigest()
    if record is not None:
        rec = {**record, "sha256": sha} if record["sha256"] == SHA else record
        pathlib.Path(str(build) + ".gate.json").write_text(json.dumps(rec))
    out = tmp_path / "site"
    assert WB.main([str(build), "0.56.1", str(out)]) == 1
    assert "REFUSED" in capsys.readouterr().out
    assert not out.exists()                                          # nothing written


def _row(gate: str | None, zb: bytes) -> dict:
    return {"release": "0.56.1", "mod_version": "0.56", "os": "1.12", "file": "DN2wishes_v0.56.1.syx",
            "sha256": SHA, "gate": gate, "zip": "v0.56.1/code-0123456789ab.zip",
            "zip_sha256": hashlib.sha256(zb).hexdigest(), "inputs": ["dn2", "dt2", "md", "mnm"],
            "dn2_sha256": OTHER, "budgets": {"dsp_upload": {"used": 1, "limit": 2}, "usb": {"used": 1, "limit": 2}}}


def _site(tmp_path: pathlib.Path, gate: bool, tamper: bool = False) -> pathlib.Path:
    out = tmp_path / "wishes"
    (out / "v0.56.1").mkdir(parents=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("dn2patch.py", "x = 1\n")
    zb = buf.getvalue()
    (out / "v0.56.1" / "code-0123456789ab.zip").write_bytes(zb + (b"!" if tamper else b""))
    row = _row(None, zb)
    if gate:
        row["gate"] = "v0.56.1/DN2wishes_v0.56.1.syx.gate.json"
        (out / row["gate"]).write_text(json.dumps(_record(SHA)))
    assert set(row) == set(WB_ROW_KEYS)
    (out / "wishes.json").write_text(json.dumps([row]))
    return out


WB_ROW_KEYS = ("release", "mod_version", "os", "file", "sha256", "gate", "zip", "zip_sha256", "inputs",
               "dn2_sha256", "budgets")


def test_the_zip_carries_the_files_the_build_reads_beside_the_package(WB):
    """1.1.0 (2026-12-13): the preflight's guest check (dnfw.multitone.guestfit) loads the kit's scripts/mt_slot.py
    and reads csrc/multitone's headers. The zip held csrc/ only, so the zip alone (the browser's build) stopped at
    the preflight. Every file read under csrc/ or scripts/ goes under _root/; nothing else, no __pycache__."""
    root = WB.ROOT
    touched = {str(root / "csrc" / "multitone" / "mt.h"), str(root / "scripts" / "mt_slot.py"),
               str(root / "scripts" / "__pycache__" / "mt_slot.cpython-315.pyc"), str(root / "src" / "dnfw" / "x.py"),
               str(root.parent / "elsewhere.py"), str(root / "csrc")}
    names = WB.beside_package(touched, is_file=lambda p: p.suffix in (".h", ".py", ".pyc"))
    assert names == {"_root/csrc/multitone/mt.h": root / "csrc" / "multitone" / "mt.h",
                     "_root/scripts/mt_slot.py": root / "scripts" / "mt_slot.py"}


def test_a_file_read_from_its_bytecode_cache_is_zipped(WB):
    """1.1.1, 2026-12-19: with scripts/__pycache__ filled by an earlier run Python opens only mt_slot's .pyc, and the zip
    came without mt_slot.py. The cached file stands for its source; a .pyc whose source is gone gives nothing."""
    root = WB.ROOT
    cache = root / "scripts" / "__pycache__"
    names = WB.beside_package({str(cache / "mt_slot.cpython-315.pyc"), str(cache / "gone.cpython-315.pyc")},
                              is_file=lambda p: p.name in ("mt_slot.py", "mt_slot.cpython-315.pyc"))
    assert names == {"_root/scripts/mt_slot.py": root / "scripts" / "mt_slot.py"}


def test_the_guest_checks_files_are_zipped(WB):
    """what guestfit reads outside the package (the kit, the headers) is what beside_package keeps"""
    sys.path.insert(0, str(ROOT / "src"))
    from dnfw.multitone import guestfit
    wanted = [guestfit.KIT, *guestfit.HEADERS]
    names = WB.beside_package({str(p) for p in wanted}, is_file=lambda p: True)
    assert sorted(names.values()) == sorted(wanted)


def test_the_row_format_is_the_bundlers(WB):
    assert tuple(WB.ROW_KEYS) == WB_ROW_KEYS


def test_the_site_check_publishes_only_cleared_files(WB, tmp_path):
    assert WB.check_site(_site(tmp_path / "a", gate=True)) == 0
    assert WB.check_site(_site(tmp_path / "b", gate=False)) == 1     # an --uncleared-test bundle
    assert WB.check_site(_site(tmp_path / "c", gate=True, tamper=True)) == 1
    assert WB.check_site(tmp_path / "none") == 1


def test_the_site_check_allows_no_release_and_refuses_the_old_preset_rows(WB, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "wishes.json").write_text("[]")
    assert WB.check_site(empty) == 0                                 # none yet: the page says so (wishes-pages.yml)
    old = _site(tmp_path / "old", gate=True)
    row = json.loads((old / "wishes.json").read_text())[0]
    preset = {k: row[k] for k in ("file", "sha256", "zip", "zip_sha256", "inputs", "gate")}
    (old / "wishes.json").write_text(json.dumps([{"release": "0.56.1", "mod_version": "0.56", "os": "1.12",
                                                  "presets": [{"name": "Full", **preset}]}]))
    assert WB.check_site(old) == 1                                   # the presets format is gone


def test_web_bundle_dispatches_the_check(tmp_path):
    site = _site(tmp_path, gate=False)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "web_bundle.py"), "--check-site", str(site)],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "REFUSED" in r.stdout


# -- the rule, in the page (node) --

def _verdict(js: str):
    if not shutil.which("node"):
        pytest.skip("no node")
    prog = f"const V = require({json.dumps(str(WEB / 'wishes-verdict.js'))});\nconsole.log(JSON.stringify({js}));"
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_the_page_saves_only_the_cleared_file():
    rec = json.dumps(_record(SHA))
    pre = json.dumps({"sha256": SHA, "gate": "v0.56.1/x.gate.json"})         # a release's row
    ok = _verdict(f"V.verdict({pre}, {rec}, {json.dumps(SHA)})")
    assert ok["save"] is True
    differs = _verdict(f"V.verdict({pre}, {rec}, {json.dumps(OTHER)})")
    assert differs["save"] is False and differs["got"] == OTHER and differs["want"] == SHA
    assert differs["text"].startswith("Not the cleared file; do not install")
    # no record ("gate": null: an --uncleared-test bundle), or one that does not clear: no Save, whatever the build gives
    for row, record in ((json.dumps({"sha256": SHA, "gate": None}), "null"),
                        (pre, json.dumps(_record(OTHER))),
                        (pre, json.dumps(_record(SHA, unit="FAIL: 1 failed"))),
                        (pre, json.dumps({**_record(SHA), "gates": {}}))):
        v = _verdict(f"V.verdict({row}, {record}, {json.dumps(SHA)})")
        assert v["save"] is False and "do not install" in v["text"], (row, record)
    # 2026-11-20: a feature step's KNOWN ISSUE, named in the published known_issues, clears; unnamed, it does not
    known = {**_record(SHA, slides="KNOWN"), "known_issues": ["slides"]}
    assert _verdict(f"V.verdict({pre}, {json.dumps(known)}, {json.dumps(SHA)})")["save"] is True
    unnamed = {**known, "known_issues": []}
    assert _verdict(f"V.verdict({pre}, {json.dumps(unnamed)}, {json.dumps(SHA)})")["save"] is False


def test_the_page_builds_the_release_with_no_choices():
    """sections (the shared style's builder, 2026-11-22): 1 the stock files (only the release's inputs), 2 build (Save
    under it), 3 flash (with SAFE MODE's stock sound); Multitone is its own site (only a flag-gated link here); a release picker only with more than one release; no release published: a plain note, not an error"""
    page = (WEB / "builder.html").read_text()
    heads = re.findall(r"<h2>(.*?)</h2>", page)
    assert heads == ["1 · Stock files (.syx or .zip)", "2 · Build", "3 · Install"]                  # never a Flash (the User, 2026-11-25)
    assert "WishesMultitone" not in page and "wishes-multitone.js" not in page   # Multitone's own components only (mt/)
    body = re.sub(r'<nav class="site".*?</nav>', "", page, flags=re.S)      # the tabs name the presets page
    for gone in ("preset", "What goes in", "details class=\"parts\"", "chips"):
        assert gone not in body, gone
    assert '$("#verRow").hidden = releases.length + sources.length < 2;' in page   # the source entries count (2026-12-04)
    assert "el.hidden = !need.includes(el.dataset.k)" in page and "release ? release.inputs : KEYS" in page
    assert '`<p class="note">No release published yet.</p>`' in page          # neutral, not .bad
    assert "if (e.status === 404) rows = [];" in page                           # a missing wishes.json is no error
    assert 'msg err">Could not load the builder\'s data' in page                # a real load error stays red
    assert "MultitoneFw.createManager(" in page and "WishesFlash" not in page     # into a Multitone slot, never flashed


def test_the_page_wires_save_to_the_verdict_only():
    page = (WEB / "builder.html").read_text()
    assert '<script src="wishes-verdict.js"></script>' in page
    assert page.count("$(\"#save\").disabled = false") == 0           # never enabled outside the verdict
    assert "$(\"#save\").disabled = !v.save;" in page
    assert "if (!v.save) { $(\"#save\").disabled = true; return; }" in page   # checked again at Save
    assert '<link rel="stylesheet" href="wishes.css">' in page and (WEB / "wishes.css").is_file()
    worker = (WEB / "builder-worker.js").read_text()
    assert "pyodide/v0.27.7" in worker and 'loadPackage(["numpy", "lzma"])' in worker
    assert "fetchChecked(d.zip, d.zipSha" in worker and "noboot=True" in worker and "DN2SHA" in worker
    assert "selas" not in worker


def test_the_workflow_runs_on_main_and_by_hand_and_checks_the_site():
    """wishes-pages runs on every push to main, like the other w0ts sites (2026-11-24), and by hand; never on a
    schedule. A push to another branch (2026-12-04, the source entries) only starts it through wishes-sources
    (workflow_run: main's workflow, main's site), and so does a deleted branch. Upstream's pages.yml stays manual."""
    wf = (ROOT / ".github" / "workflows" / "wishes-pages.yml").read_text()
    on = wf.split("\non:", 1)[1].split("\npermissions:", 1)[0]
    assert "workflow_dispatch" in on and "schedule" not in on
    assert re.search(r"\n  push:\n    branches: \[main\]\n", on) and on.count("branches") == 1
    assert re.search(r"\n  workflow_run:\n    workflows: \[wishes-sources\]\n    types: \[completed\]\n", on)
    assert "\n  delete:\n" in on and "github.event.workflow_run.conclusion == 'success'" in wf
    assert "'+refs/heads/*:refs/remotes/origin/*'" in wf                    # every branch's tip, for source_bundles.py
    assert "web_bundle.py --check-site wishes" in wf
    src = (ROOT / ".github" / "workflows" / "wishes-sources.yml").read_text()
    son = src.split("\non:", 1)[1].split("\npermissions:", 1)[0]
    assert re.search(r"\n  push:\n    branches-ignore: \[main\]\n", son) and "permissions: {}" in src
    assert "uses:" not in src and "environment:" not in src                  # it deploys nothing itself
    pages = (ROOT / ".github" / "workflows" / "pages.yml").read_text()
    assert "push" not in pages.split("\non:", 1)[1].split("\npermissions:", 1)[0]


# -- the 1.12 route: the DN2's own section 7 --

def _dn2_112() -> pathlib.Path | None:
    for p in (os.environ.get("DN2_OS112"), ROOT / "00_Resources" / "00_Firmware" / "Digitone_II_OS1.12_dist.zip",
              ROOT.parent / "Digitone_II_OS1.12.syx"):
        if p and pathlib.Path(p).is_file():
            return pathlib.Path(p)
    return None


def test_dn2patch_takes_section_7_from_the_dn2_file(tmp_path):
    dn2 = _dn2_112()
    if dn2 is None:
        pytest.skip("no Digitone II OS 1.12 file beside the repository (DN2_OS112)")
    P = _load("dn2patch", ROOT / "tools" / "patcher" / "dn2patch.py")
    data = P.unzip(dn2.read_bytes(), (".syx",))
    d = P.dn2_sections(data, tmp_path / "sec")
    body = (d / "section_7_BLOB.bin").read_bytes()
    # scratch/sec112/section_7_BLOB.bin, the folder the gate passes as DT2_SECTIONS
    assert hashlib.sha256(body).hexdigest() == "336e340aa0cdcd34e314cfa44849f709a3134f6bd4cd57dfc7e15702c83115e2"
    with pytest.raises(P.PatchError):
        P.dn2_sections(b"\xf0 not an OS \xf7", tmp_path / "bad")


# -- the hidden TEST entry (the User, 2026-11-22: Shift+click; wishes-test.json; a brick-risk record) --

def _brick(sha: str) -> dict:
    return {**_record(sha, **{k: "PASS" for k in ("preflight", "rammap", "code-fresh", "rebuild", "dsp-identity",
            "hwrules", "symbols", "coldfire", "overbridge", "boot", "machines", "engine", "fuzz")}), "scope": "brick-risk"}


def _test_site(tmp_path: pathlib.Path, record: dict | None) -> pathlib.Path:
    out = _site(tmp_path, gate=True)
    (out / "wishes.json").write_text("[]")
    zb = (out / "v0.56.1" / "code-0123456789ab.zip").read_bytes()
    row = {**_row("v0.56.1/t.gate.json", zb), "test": True}
    (out / "v0.56.1" / "t.gate.json").write_text(json.dumps(record))
    (out / "wishes-test.json").write_text(json.dumps([row]))
    return out


def test_the_site_check_takes_a_test_row_only_with_a_brick_risk_record(WB, tmp_path):
    assert WB.test_cleared(_brick(SHA), SHA) and not WB.test_cleared(_record(SHA), SHA)
    assert WB.check_site(_test_site(tmp_path / "a", _brick(SHA))) == 0
    assert WB.check_site(_test_site(tmp_path / "b", _record(SHA))) == 1          # not a brick-risk record
    assert WB.check_site(_test_site(tmp_path / "c", _brick(OTHER))) == 1         # another sha256
    short = _brick(SHA)
    del short["gates"]["fuzz"]
    assert WB.check_site(_test_site(tmp_path / "d", short)) == 1                 # a brick-risk step missing
    # a brick-risk record never clears a release row
    rel = _site(tmp_path / "e", gate=True)
    (rel / "v0.56.1" / "DN2wishes_v0.56.1.syx.gate.json").write_text(json.dumps(_brick(SHA)))
    assert WB.check_site(rel) == 1


def test_the_page_saves_a_test_entry_only_as_that_exact_file():
    rec, row = _brick(SHA), {"sha256": SHA, "gate": "g", "test": True}
    assert _verdict(f"V.verdictTest({json.dumps(row)}, {json.dumps(rec)}, {json.dumps(SHA)})")["save"] is True
    assert _verdict(f"V.verdictTest({json.dumps(row)}, {json.dumps(rec)}, {json.dumps(OTHER)})")["save"] is False
    assert _verdict(f"V.verdictTest({json.dumps(row)}, {json.dumps(_record(SHA))}, {json.dumps(SHA)})")["save"] is False
    assert _verdict(f"V.verdictTest({json.dumps({**row, 'test': False})}, {json.dumps(rec)}, {json.dumps(SHA)})")["save"] is False
    # and a brick-risk record does not clear a release row
    assert _verdict(f"V.verdict({json.dumps({**row, 'test': False})}, {json.dumps(rec)}, {json.dumps(SHA)})")["save"] is False


def test_the_page_offers_the_test_entry_only_after_a_shift_click():
    page = (WEB / "builder.html").read_text()
    script = page.split("<script>")[-1]
    assert script.count('"wishes-test.json"') == 1
    hidden = script.split('addEventListener("click", async (e) => {', 1)[1]
    assert hidden.index("if (!e.shiftKey") < hidden.index('"wishes-test.json"')
    assert "TEST build: checked for brick risks only, not a release; for testing." in script
    assert "r && r.test ? WishesVerdict.verdictTest(" in script
