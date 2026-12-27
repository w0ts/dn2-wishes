"""The Manager page (manager.html): Multitone's manager (third_party/multitone, docs/embedding.md) in Wishes' header,
laid out by scripts/make_site.sh with Multitone's components (and its DNX), clicked in a real headless Chrome.

The checks are Multitone's own (third_party/multitone/scripts/web_manager_tabs_check.mjs): every tab with a real mouse
event, its panel and only its panel, also while one DNX module or the manager's module never answers (2026-11-25, the
User: "none of the tabs work"). The Firmwares tab is there as on Multitone's own page. Its header check is
Multitone's site's header,
which Wishes' page does not carry. Nothing opens a MIDI port. Needs node and Chrome (else it says so and skips).
"""
from __future__ import annotations

import pytest

from test.web_site import ROOT, build_site, run_check, served

CHECK = ROOT / "third_party" / "multitone" / "scripts" / "web_manager_tabs_check.mjs"
LAMPS_CHECK = CHECK.with_name("web_lamps_check.mjs")
HEADER = ("the header:",)        # Multitone's site's header; this page carries Wishes'


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if not CHECK.is_file():
        pytest.skip("third_party/multitone is empty (git submodule update --init --recursive third_party/multitone)")
    out = build_site(tmp_path_factory.mktemp("site") / "site")
    if not (out / "wishes" / "wishes.json").is_file():       # the repository's wishes/ bundle when it has one, else
        (out / "wishes").mkdir(exist_ok=True)              # a site with nothing published yet (no 404 for the flag)
        (out / "wishes" / "wishes.json").write_text("[]")
    with served(out) as base:
        yield base + "manager.html", (out / "mt" / "manager" / "dnx").is_dir()


def test_every_tab_shows_its_panel(site):
    """each tab, clicked at once after the load, shows its panel; with DNX each DNX tab fills it; no error, no 404"""
    url, has_dnx = site
    rep = run_check(CHECK, url, *(["--dnx"] if has_dnx else []), ignore=HEADER)
    names = {c["name"] for c in rep["checks"]}
    assert {f"click {t}: its panel shows" for t in ("firmware", "projects", "presets", "kits", "backup", "samples")} <= names


def test_tabs_switch_while_dnx_never_answers(site):
    url, _ = site
    run_check(CHECK, url, "--hang", "manager/dnx/web/src/devicesource.js", ignore=HEADER)


def test_tabs_switch_while_the_manager_module_never_answers(site):
    url, _ = site
    run_check(CHECK, url, "--hang", "manager/dnx.js", ignore=HEADER)


def test_the_lamps_tab(site):
    """Multitone's Lamps tab (1.1.1 on) in Wishes' page, against its fake sample link: hidden until LAMPS STATUS answers"""
    url, _ = site
    names = {c["name"] for c in run_check(LAMPS_CHECK, url)["checks"]}
    assert "no LAMPS STATUS (command 84 unknown): the Lamps tab stays hidden" in names
    assert "LAMPS STATUS answers: the Lamps tab shows" in names
    assert "2.0's lamp: for another Wishes, shown neutrally, never as an error" in names     # (2026-12-25, several versions)
