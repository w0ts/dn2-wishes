"""The Wishes builder's source entries (the User, 2026-12-04: "add the option, with a warning to build from main, and
branches"; the branches pushed to GitHub): scripts/source_bundles.py, its check, and the page's rule for them
(site/wishes-verdict.js verdictSource, site/builder.html).

The rule under test: a source entry is NOT CLEARED. Its row carries no sha256, gate or test mark, the page never
offers Save for it (no .syx to flash as the OS), shows the build's own sha256 as not cleared, warns whenever it is
picked, and installs it into a Multitone slot only. Releases stay first and the default."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEB = ROOT / "site"
SHA = "bc9018e3280e263140246a4f372f8ca116cc7f865432ba5e77801645fa9aaece"


@pytest.fixture(scope="module")
def SB():
    spec = importlib.util.spec_from_file_location("source_bundles", ROOT / "scripts" / "source_bundles.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _make(SB, out: pathlib.Path, *refs: str) -> list[dict]:
    assert SB.main([str(out), *[x for r in refs for x in ("--ref", r)]]) == 0
    return json.loads((out / "src" / "sources.json").read_text())


def test_a_source_row_is_the_trees_code_and_never_marked_cleared(SB, tmp_path):
    rows = _make(SB, tmp_path, "HEAD")
    assert len(rows) == 1
    row = rows[0]
    assert tuple(row) == SB.SOURCE_KEYS and not {"sha256", "gate", "test", "local_test"} & set(row)
    assert row["source"] == "branch" and row["branch"] == "HEAD" and row["os"] == "1.12"
    assert row["commit"] == subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                                           text=True, check=True).stdout.strip()
    assert row["mod_version"] == subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:VERSION"], capture_output=True,
                                                text=True, check=True).stdout.strip()
    assert row["inputs"] == ["dn2", "dt2", "md", "mnm"] and row["dn2_sha256"] == SB.DN2_OS112_SHA256
    zb = (tmp_path / row["zip"]).read_bytes()
    assert hashlib.sha256(zb).hexdigest() == row["zip_sha256"] and row["zip"] == f"src/HEAD/code-{row['zip_sha256'][:12]}.zip"
    names = set(zipfile.ZipFile(tmp_path / row["zip"]).namelist())
    # what builder-worker.js runs: the package, dn2patch.py, noboot.py, and csrc beside the code (_root/)
    assert {"dnfw/__init__.py", "dn2patch.py", "noboot.py", "_root/csrc/waverider/sharc/perc_pool.json"} <= names
    assert all(n.startswith(("dnfw/", "_root/csrc/")) or n in ("dn2patch.py", "noboot.py") for n in names)
    assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
    assert SB.check(tmp_path) == 0
    again = tmp_path / "again"
    assert _make(SB, again, "HEAD")[0]["zip_sha256"] == row["zip_sha256"]     # the same tree, the same bytes


def test_the_list_is_made_afresh_and_leaves_out_what_is_not_a_source(SB, tmp_path):
    _make(SB, tmp_path, "HEAD")
    assert (tmp_path / "src" / "HEAD").is_dir()
    # a branch gone from GitHub: the next run does not list it and its folder goes; an unknown ref is left out
    rows = _make(SB, tmp_path, "main", "no-such-branch-here")
    assert [r["branch"] for r in rows] == ["main"] and rows[0]["source"] == "main"
    assert not (tmp_path / "src" / "HEAD").exists() and SB.check(tmp_path) == 0


def test_folder_names_never_meet(SB):
    names = SB.folder_names(["claude/a", "claude-a", "main", "x//y"])
    assert names["main"] == "main" and len(set(names.values())) == 4
    assert all("/" not in n and ".." not in n for n in names.values())


def test_the_check_refuses_anything_that_could_pass_for_cleared(SB, tmp_path):
    rows = _make(SB, tmp_path, "HEAD")
    man = tmp_path / "src" / "sources.json"
    for bad in ({**rows[0], "sha256": SHA}, {**rows[0], "gate": "x.gate.json"}, {**rows[0], "test": True},
                {**rows[0], "zip": "../wishes.json"}, {**rows[0], "commit": "abc"}, {**rows[0], "zip_sha256": "0" * 64},
                {**rows[0], "source": "main"}):
        man.write_text(json.dumps([bad]))
        assert SB.check(tmp_path) == 1, bad
    man.write_text(json.dumps(rows + rows))                                    # one row a branch
    assert SB.check(tmp_path) == 1
    man.write_text(json.dumps(rows))
    (tmp_path / rows[0]["zip"]).write_bytes(b"tampered")
    assert SB.check(tmp_path) == 1


def test_the_site_lays_them_out_in_the_workflow_only():
    site = json.loads((ROOT / "site.json").read_text())
    step = [a for a in site["build"] if "source_bundles.py" in a.get("run", "")]
    assert len(step) == 1 and step[0]["preview"] == "skip"
    assert "source_bundles.py --check" in step[0]["run"]
    order = [i for i, a in enumerate(site["build"]) if a.get("copy") == "wishes/" or a is step[0]]
    assert len(order) == 2 and site["build"][order[0]].get("copy") == "wishes/"     # after the releases' bundle


# -- the page (node) --

def _js(expr: str):
    if not shutil.which("node"):
        pytest.skip("no node")
    prog = f"const V = require({json.dumps(str(WEB / 'wishes-verdict.js'))});\nconsole.log(JSON.stringify({expr}));"
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


ROW = {"source": "branch", "branch": "claude/x", "commit": "44fc31a4e3b2b208c980a286df7c532b2eb5ba19", "date": "d",
       "mod_version": "1.0.0", "os": "1.12", "zip": "src/claude-x/code-0.zip", "zip_sha256": "0" * 64,
       "inputs": ["dn2", "dt2", "md", "mnm"], "dn2_sha256": "7" * 64}


def test_a_source_build_installs_only_and_is_never_saved():
    v = _js(f"V.verdictSource({json.dumps(ROW)}, {json.dumps(SHA)})")
    assert v["save"] is False and v["install"] is True and v["source"] is True and v["want"] is None
    assert v["text"] == ("Built from claude/x 44fc31a4e3b2, NOT CLEARED: no gate ran on this file. "
                         "Install it into a Multitone slot; do not flash it.")
    assert _js(f"V.verdictSource({json.dumps(ROW)}, 'nothing')")["install"] is False
    for extra in ({"sha256": SHA}, {"gate": "g"}, {"test": True}, {"local_test": {}}, {"source": "release"}):
        v = _js(f"V.verdictSource({json.dumps({**ROW, **extra})}, {json.dumps(SHA)})")
        assert v["save"] is False and v["install"] is False, extra
    # and a source row never passes the release's own verdict
    assert _js(f"V.verdict({json.dumps(ROW)}, null, {json.dumps(SHA)})")["save"] is False


def test_the_page_lists_sources_after_the_releases_and_warns():
    page = (WEB / "builder.html").read_text()
    script = page.split("<script>")[-1]
    assert 'const SRC_INDEX = DATA + "src/sources.json";' in script
    assert "r && r.source ? WishesVerdict.verdictSource(r, got)" in script
    assert "const srcName = (r) => `${r.branch} (not cleared)`;" in script
    # releases first and the default; with none, a first entry that picks nothing
    start = script.split("releases = rows.filter(", 1)[1]
    assert start.index("for (const r of releases)") < start.index("addSources(sel);                                     // after")
    assert "await loadRelease(releases[0]);" in start and 'o.textContent = "No release published yet"; o.disabled = true' in start
    # the warning, in the page's banner, whenever a source is picked
    assert ('"It never ran the release gate: it may not boot, and it may harm the instrument. " +' in script
            and "NOT CLEARED: this build comes from the source of ${r.branch} at ${r.commit.slice(0, 12)}. " in script)
    assert '$("#testBanner").textContent = r.source ? srcWarn(r)' in script
    assert "release.test || release.source" in script                         # testOn: the banner shows
    # no Save: only v.save enables it; the slot install asks again with the warning and the sha256
    assert "$(\"#save\").disabled = !v.save;" in script and script.count("$(\"#save\").disabled = false") == 0
    assert "built = v.save || v.install ?" in script
    assert "if (src && !confirm(`${srcWarn(built.r)}" in script and "I.mt.install(fw, mine.slot, name, srcNote(built.r))" in script
    assert "none: built from ${esc(r.branch)} ${esc(r.commit.slice(0, 12))}, not cleared" in script


def test_the_page_in_chrome_lists_and_warns(SB, tmp_path):
    """the laid-out preview site with source bundles of HEAD and main beside its releases (scripts/web_builder_sources_check.mjs)"""
    from test.web_site import build_site, run_check, served
    out = build_site(tmp_path / "site")
    _make(SB, out / "wishes", "HEAD", "main")
    assert SB.check(out / "wishes") == 0
    with served(out) as base:
        run_check("web_builder_sources_check.mjs", base)


def _git(*args: str, env: dict | None = None, repo: pathlib.Path = ROOT, data: bytes | None = None) -> str:
    import os
    return subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True, check=True,
                          env={**os.environ, **(env or {})}).stdout.decode().strip()


def test_the_kits_c_comes_through_the_links(SB, tmp_path):
    """2026-12-13 (the Multitone kit, b66d4af3): csrc/multitone, mtdata, devtest and four headers are links into
    third_party/multitone; the zip holds what they lead to, at the submodule commit the tree pins, under the links'
    own paths (git ls-tree used to skip links: the kit's C was missing)"""
    rows = _make(SB, tmp_path, "HEAD")
    z = zipfile.ZipFile(tmp_path / rows[0]["zip"])
    names = set(z.namelist())
    pin = _git("rev-parse", "HEAD:third_party/multitone")
    sub = ROOT / "third_party" / "multitone"
    links = [ln.split("\t") for ln in _git("ls-tree", "-r", "HEAD", "--", "csrc").splitlines() if ln.startswith("120000")]
    assert {p for _m, p in links} >= {"csrc/multitone", "csrc/mtdata", "csrc/devtest", "csrc/livectl/glyphw.h"}
    for meta, path in links:
        to = _git("cat-file", "-p", meta.split()[2])
        inner = str(pathlib.PurePosixPath("kit/csrc") / path[len("csrc/"):]) if "kit/csrc" in to else None
        assert inner is not None, (path, to)
        kit = [ln.split("\t")[1] for ln in _git("ls-tree", "-r", pin, "--", inner, repo=sub).splitlines()]
        assert kit, path
        for f in kit:
            name = "_root/" + path + f[len(inner):]
            assert name in names, name
            assert z.read(name) == subprocess.run(["git", "-C", str(sub), "show", f"{pin}:{f}"], capture_output=True,
                                                  check=True).stdout, name
    assert "_root/csrc/mtdata/ids.c" in names and "_root/csrc/multitone/guestrx.c" in names


def _commit_with(entries: list[tuple[str, str, str]], tmp_path: pathlib.Path) -> str:
    """HEAD's tree with ENTRIES (mode, object, path) put in, as a commit object (the work tree and the index untouched)"""
    env = {"GIT_INDEX_FILE": str(tmp_path / "index")}
    _git("read-tree", "HEAD", env=env)
    for mode, obj, path in entries:
        _git("update-index", "--add", "--cacheinfo", f"{mode},{obj},{path}", env=env)
    tree = _git("write-tree", env=env)
    return _git("commit-tree", tree, "-p", "HEAD", "-m", "test: a link control (never a branch)", env=env)


def test_a_link_that_leads_out_of_the_kit_leaves_the_branch_out(SB, tmp_path):
    """the controls: a link out of any pinned submodule, and a pin the submodule cannot give: never a zip without the
    files (the branch is left out, its reason said)"""
    out_link = _git("hash-object", "-w", "--stdin", data=b"../../VERSION")
    c = _commit_with([("120000", out_link, "csrc/waverider/out.h")], tmp_path)
    with pytest.raises(RuntimeError, match="does not lead into a pinned submodule"):
        SB.tree_files(c)
    c = _commit_with([("160000", "0123456789abcdef0123456789abcdef01234567", "third_party/multitone")], tmp_path)
    with pytest.raises(RuntimeError):
        SB.tree_files(c)
    assert _make(SB, tmp_path / "out", c) == []                                 # left out, not zipped without the kit
