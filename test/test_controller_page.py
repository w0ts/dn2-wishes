"""The Controller pages (scripts/make_controller.py from site/controller/, drawings from scripts/controller_lp.py): one
page a part, as the Optimist manual: the site's header with Controller current, the part's own row of links (nav.manual)
with the open one marked, the Launchpad drawings in jank's colours, the install links, and the parts that wait for the
Digitone's live control stage 8 said as such. Also make_site.sh lays out all four."""
from __future__ import annotations

import pathlib
import json
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import controller_lp  # the drawings
import make_controller  # the pages

PAGES = make_controller.pages()
FILES = ["controller.html", "controller-link.html", "controller-manual.html", "controller-install.html", "controller-hardware.html"]
LABELS = ["About", "Ableton Link and jank", "Launchpad X", "Install", "Hardware"]


def _main(name: str) -> str:
    return PAGES[name].split("<!--w0ts:header-->", 1)[1]


def test_four_pages_each_with_the_site_header_and_controller_current():
    assert list(PAGES) == FILES
    for name in FILES:
        html = PAGES[name]
        assert html.count("<!--w0ts:header-->") == 1 and html.count("<!--w0ts:switcher-->") == 1, name
        assert 'href="wishes.css"' in html and "<title>w0ts / Wishes · Ableton Link + Launchpad X" in html, name
    # the builder marks Controller current on every controller page (test_help_page.py checks the laid-out pages)
    nav = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))["nav"]
    assert {"href": "controller.html", "label": "Ableton Link + Launchpad X", "match": ["controller*.html"]} in nav


def test_the_sub_navigation_marks_the_open_page():
    for name, label in zip(FILES, LABELS):
        sub = re.search(r'<nav class="manual" aria-label="Ableton Link \+ Launchpad X pages">(.*?)</nav>', PAGES[name], re.S)
        assert sub, name
        links = re.findall(r'<a href="([a-z-]+\.html)"( aria-current="page")?>([^<]+)</a>', sub.group(1))
        assert [(h, t) for h, _, t in links] == list(zip(FILES, LABELS)), name
        assert [t for _, cur, t in links if cur] == [label], name
        assert "nav.manual { display: flex; flex-wrap: wrap; justify-content: flex-end;" in PAGES[name]
        assert 'nav.manual a[aria-current="page"] { color: var(--ink); font-weight: 600; text-decoration: underline;' in PAGES[name]
    assert "<script>" not in "".join(_main(n) for n in FILES), "no JavaScript tabs: one page a part"


def test_the_manual_draws_every_screen():
    manual = _main("controller-manual.html")
    for name in ["note", "note-chromatic", "note-trigger", "note-select", "scale", "step-melodic", "step-drum", "mixer",
                 "mixer-volume", "mixer-mutesolo", "session"]:
        assert name in controller_lp.DIAGRAMS
    tables = re.findall(r'<table class="launchpad" aria-label="([^"]+)">(.*?)</table>', manual, re.S)
    assert len(tables) == len(controller_lp.DIAGRAMS)
    for label, t in tables:
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)
        assert len(rows) == 9, label
        assert len(re.findall(r"<td", rows[0])) == 9 and 'class="logo"' in rows[0], label
        for r in rows[1:]:
            assert len(re.findall(r"<td", r)) == 9 and re.search(r'<td class="c\d+ side">', r), label
    assert "<!--@" not in manual


def test_the_drawings_use_jank_s_colours():
    used = {int(c) for c in re.findall(r'<td class="c(\d+)', _main("controller-manual.html"))}
    assert used <= set(controller_lp.PALETTE)
    # jank's indexes (core/jank_lpnote.h, jank_lpapp.h, jank_lpstep.h, jank_lpmix.h, jank_lpsess.h)
    for idx in [49, 37, 38, 43, 21, 23, 5, 7, 9, 13, 15, 3, 1, 45, 47, 25, 17, 60, 29, 31, 55]:
        assert idx in used, idx
    css = controller_lp.css()
    for cls, rgb, _, _ in controller_lp.PALETTE.values():
        assert f"td.{cls}, .sw.{cls} {{ background: radial-gradient(ellipse at center, {rgb}" in css
    assert "prefers-reduced-motion" in css
    session = controller_lp.session()
    assert '<td class="c21 pulse">A01</td>' in session and '<td class="c21 flash">A05</td>' in session


def test_install_links():
    page = _main("controller-install.html")
    assert 'href="builder.html"' in page
    assert 'href="https://w0ts.github.io/jank/install.html?flavour=jank-dn2-launchpadx"' in page
    assert "REMOTE CONTROL" in page and "lp7" in page and "stage 8" in page


def test_what_waits_for_stage_8_says_so():
    manual = _main("controller-manual.html")
    assert "<b>Cue</b> (waits for the Digitone's stage 8)" in manual and "<b>Chains</b> (waits for stage 8)" in manual
    assert "Before stage 8" in manual
    about = _main("controller.html")
    assert "What works today" not in about   # the owner took that section out (2026-11-25)
    assert "Note mode at a glance" not in about and 'class="launchpad' in about   # the Note mode drawn in the About box itself (owner 2026-11-25)
    halves = re.findall(r'<div class="half">', about)   # Link + jank and the Launchpad, equal halves (owner 2026-11-26)
    assert len(halves) == 2 and 'class="dn2-screen"' in about and about.index('class="dn2-screen"') < about.index('class="launchpad')


def test_hardware_names_what_to_get():
    hw = _main("controller-hardware.html")
    # jank on a jank usbusb (owner 2026-11-27): the XIAO, the 4-in-1 hub and the U adapter, each linked, with the colour to pick
    for need in ["jank usbusb", "XIAO ESP32S3", "4-in-1 USB-C hub", "TYPE C PD 60W", "U-shaped USB-C adapter", "C-Type-c",
                 "USB-C charger", "powered USB hub", "laptop dock", "Launchpad X", "Cables", "Digitone II", "battery pads"]:
        assert need in hw, need
    for item in ["1005006987905528", "1005006955083287", "1005009174100984"]:
        assert f'href="https://www.aliexpress.com/item/{item}.html"' in hw, item
    assert 'href="https://w0ts.github.io/jank/devices.html#usbusb"' in hw


def test_plain_wording_and_no_upstream_named():
    low = "".join(PAGES.values()).lower()
    for word in ["amazing", "seamless", "powerful", "revolutionary", "best-in-class", "effortless", "ultimate"]:
        assert word not in low, word
    assert "de-pattern" not in low and "dn2mk2" not in low


def test_make_site_lays_out_the_four_pages(tmp_path: pathlib.Path):
    out = tmp_path / "site"
    subprocess.run(["bash", str(ROOT / "scripts/make_site.sh"), str(out), "--preview"], check=True, capture_output=True)
    for name in FILES:
        page = (out / name).read_text(encoding="utf-8")
        assert '<a href="controller.html" aria-current="page">Ableton Link + Launchpad X</a>' in page, name   # the builder's header
        # everything but the w0ts header and the switcher (the builder fills those marks) is make_controller's page
        page = re.sub(r'<header class="site">.*?</header>', "<!--w0ts:header-->", page, count=1, flags=re.S)
        page = page.replace('<script src="https://w0ts.github.io/site-style/switcher.js" defer></script>', "<!--w0ts:switcher-->", 1)
        assert page == PAGES[name], name


def test_the_link_page_links_jank():
    link = _main("controller-link.html")
    assert "link-badge" not in link and "Ableton Link" in link   # no badge (owner 2026-11-26)
    assert 'href="https://w0ts.github.io/jank/"' in link and "jank/blob/main/docs/air.md" in link   # jank's site and its air.md
    assert "AbletonLink" not in "".join(PAGES.values()) and "ABLETON LINK" not in "".join(PAGES.values())   # the guidelines: two words, never all capitals
