"""The Wishes site in its one mode: Wishes is never flashed; it goes into a Multitone slot (the User, 2026-11-25:
"wishes does not recommend to flash multitone. we force it"; "we dont offer to flash wishes, only to drive+";
"Remove it now"; "we will release everything at once"). No flag, no off state.

The sources (no page loads wishes-flash.js or links Multitone's site; no box) and the laid-out site in a real headless
Chrome (scripts/web_one_mode_check.mjs): the builder's Install section and no Flash section, the Manager's Firmwares tab
first with Send to the +Drive only, samples.html on the Manager's Samples tab. The install flow itself:
test_web_flash.py.
"""
from __future__ import annotations

from test.web_site import ROOT, build_site, run_check, served

WEB = ROOT / "site"


# The one Multitone page a Wishes page may link: its step-by-step guide (installing into slots fits the one mode;
# the User, 2026-12-21: "Allow that link").
MT_GUIDE = "https://w0ts.github.io/multitone/guide.html"


def test_no_page_source_flashes_or_links_multitone():
    for page in ("builder.html", "manager.html", "help.html", "presets.html"):
        html = (WEB / page).read_text(encoding="utf-8")
        assert "wishes-flash.js" not in html and "wishes-mtflag.js" not in html and "data-mt-box" not in html, page
        assert 'href="multitone.html"' not in html, page
        assert "w0ts.github.io/multitone/" not in html.replace(MT_GUIDE, ""), page
    assert not (WEB / "wishes-mtflag.js").exists()
    assert "wishes-flash.js" not in (ROOT / "scripts" / "make_site.sh").read_text()


def test_the_site_in_its_one_mode(tmp_path):
    out = build_site(tmp_path / "site")
    assert not (out / "wishes-flash.js").exists() and not (out / "wishes-mtflag.js").exists()
    with served(out) as base:
        run_check("web_one_mode_check.mjs", base)
