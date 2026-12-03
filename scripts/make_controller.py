#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make the Controller pages (a Launchpad X + jank as the Digitone II's controller): python3 scripts/make_controller.py OUTDIR

One page a part, as the Optimist manual does: controller.html (About), controller-manual.html, controller-install.html,
controller-hardware.html. Each has the site's header (<!--w0ts:header-->: the shared w0ts site builder fills it, Controller current), then the part's own row of text
links (nav.manual, right-aligned, the current one bold and underlined), then its text. The text is in
site/controller/<part>.html (HTML fragments: each part a <section>); a line <!--@lp NAME--> there is a Launchpad
drawing from scripts/controller_lp.py. make_site.sh runs this; an unknown drawing or fragment fails loudly."""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import controller_lp
from make_about import HEADER

FRAGMENTS = HERE.parent / "site/controller"
ASSETS = ()   # (the Ableton Link badge was removed, owner 2026-11-26: the page links jank instead)
# (output file, fragment, sub-navigation label, page title)
PARTS = (
    ("controller.html", "about", "About", "Ableton Link + Launchpad X"),
    ("controller-link.html", "link", "Ableton Link and jank", "Ableton Link + Launchpad X · Ableton Link and jank"),
    ("controller-manual.html", "manual", "Launchpad X", "Ableton Link + Launchpad X · Launchpad X"),
    ("controller-install.html", "install", "Install", "Ableton Link + Launchpad X · Install"),
    ("controller-hardware.html", "hardware", "Hardware", "Ableton Link + Launchpad X · Hardware"),
)
SUBNAV_STYLE = """nav.manual { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 6px 14px; font-size: 14px; margin: 0 0 var(--sp-3); }
nav.manual a { color: var(--accent-text); text-decoration: none; } nav.manual a:hover { text-decoration: underline; }
nav.manual a[aria-current="page"] { color: var(--ink); font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
table.map td:first-child { white-space: nowrap; }
/* About: Link + jank and the Launchpad side by side, equal (owner 2026-11-26); one column on a narrow screen */
div.pair { display: grid; grid-template-columns: 1fr 1fr; gap: var(--sp-4); align-items: start; }
@media (max-width: 760px) { div.pair { grid-template-columns: 1fr; } }
div.pair h2 { margin-top: 0; }
div.pair .lp-wrap { zoom: 0.62; }
img.board { display: block; width: 100%; max-width: 320px; height: auto; margin: var(--sp-2) 0; }   /* the XIAO: Seeed's picture, as on jank's site */
div.pair ul.lp-legend { display: none; }   /* About shows the drawing alone (owner 2026-11-26); the Manual keeps its legends */
div.dn2-screen { box-sizing: border-box; width: 100%; max-width: 380px; aspect-ratio: 2 / 1; display: flex; flex-direction: column; justify-content: space-between;
  background: #000; color: #e6f1ff; border: 12px solid #2b2b2b; border-radius: 6px; padding: 8px 10px; font: 600 13px/1 ui-monospace, Menlo, monospace; margin: 0 0 var(--sp-3); }
div.dn2-screen div { display: flex; justify-content: space-between; padding: 2px 4px; }
div.dn2-screen div.t { border-bottom: 1px solid #555; }
div.dn2-screen div.sel { background: #e6f1ff; color: #000; }
"""
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>w0ts / Wishes · {title}</title>
<meta name="description" content="A Novation Launchpad X as a controller for the Digitone II with Wishes, through jank, a small ESP32-S3 USB host.">
<link rel="icon" type="image/png" href="icons/wishes-192.png">
<link rel="apple-touch-icon" href="icons/wishes-180.png">
<link rel="stylesheet" href="https://w0ts.github.io/site-style/common.css">
<link rel="stylesheet" href="wishes.css">
<style>
/* the Controller pages' own: the part's row of links (as the Optimist manual's), the Launchpad drawings (scripts/controller_lp.py) */
{style}</style>
<!--w0ts:switcher-->
</head>
<body>
<main>
  {header}
{subnav}{body}</main>
</body>
</html>
"""


def subnav(current: str) -> str:
    links = "".join(f'<a href="{out}"' + (' aria-current="page"' if out == current else "") + f">{label}</a>"
                    for out, _, label, _ in PARTS)
    return f'<nav class="manual" aria-label="Ableton Link + Launchpad X pages">{links}</nav>\n'


def body(fragment: str) -> str:
    text = (FRAGMENTS / f"{fragment}.html").read_text(encoding="utf-8")
    text = re.sub(r"\A(\s*<!--(?!@lp).*?-->\s*)+", "", text, flags=re.S)

    def draw(m: re.Match) -> str:
        name = m.group(1)
        if name not in controller_lp.DIAGRAMS:
            raise SystemExit(f"site/controller/{fragment}.html: no drawing named {name}")
        return controller_lp.DIAGRAMS[name]()

    text = re.sub(r"^[ \t]*<!--@lp (\S+)-->[ \t]*$", draw, text, flags=re.M)
    if "<!--@" in text:
        raise SystemExit(f"site/controller/{fragment}.html: a marker left unexpanded")
    return text


def pages() -> dict[str, str]:
    style = SUBNAV_STYLE + controller_lp.css()
    return {out: PAGE.format(title=title, style=style, header=HEADER, subnav=subnav(out), body=body(frag))
            for out, frag, _, title in PARTS}


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1])
    for name, text in pages().items():
        (out / name).write_text(text, encoding="utf-8")
    for asset in ASSETS:                 # Ableton's own Link badge, unedited (Ableton Link Integration Guidelines: the white one on light backgrounds)
        shutil.copyfile(FRAGMENTS / asset, out / asset)


if __name__ == "__main__":
    main()
