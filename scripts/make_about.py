#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make the site's About page: python3 scripts/make_about.py [--tab NAME] site/about.md OUT/about.html [ICONS_URL_PREFIX]
(--tab: another page in the same layout, its title "w0ts / Wishes · NAME": site/glitches.md for the No Glitches tab)

site/about.md is the About page's one source (the users' page: what the mod is, its machines, effects and
filters, install, credits; README.md is the developers' page and links to the site), turned into the About page of
the Wishes site in the shared style (site/wishes.css on top of https://w0ts.github.io/site-style/common.css).
Its links and icon paths are written from the repository's root (CHANGELOG.md, docs/img/icons/...).
Only the Markdown about.md uses is handled: # ## ### headings, paragraphs, - lists (a line indented under an item
continues it), `code`, **bold**, *italic*, [text](url), and raw HTML blocks (the icon tables), whose
docs/img/icons/ paths are moved to ICONS_URL_PREFIX (default about-icons/), where make_site.sh copies the icons.
The first paragraph is the page's lead, the rest before the first "## " a box; each "## " part is a box (<section>), as on the other pages.
Anything else in it fails loudly instead of being published half-formed."""
import html
import re
import sys
from pathlib import Path

REPO = "https://github.com/w0ts/dn2-wishes"
# the w0ts header and the site's tabs: the shared w0ts site builder fills <!--w0ts:header--> from site.json's "nav"
HEADER = "<!--w0ts:header-->"
# files the page links to that are on the site (make_site.sh copies them); any other relative link goes to the repository on GitHub
SITE_FILES = {"LICENSE", "THIRD-PARTY.md"}   # with every page.html of the site: links kept as they are


SHOT = re.compile(r"\s*\{shot: ?(img/[\w.-]+\.(?:png|webp))\}$")


def item(text: str) -> str:
    """a list item; one ending in {shot:img/NAME.png} shows that DN2 screen while the pointer is on it (or it has focus)"""
    m = SHOT.search(text)
    if not m:
        return inline(text)
    return '<span class="shot" tabindex="0">%s<img src="%s" alt="" width="512" height="256" loading="lazy"></span>' % (
        inline(text[:m.start()]), html.escape(m.group(1)))


def inline(text: str) -> str:
    out, pos = [], 0
    for m in re.finditer(r"`([^`]+)`|\*\*([^*]+)\*\*|\*([^*]+)\*|\[([^\]]+)\]\(([^)]+)\)", text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        code, bold, ital, label, url = m.groups()
        if code is not None:
            out.append("<code>%s</code>" % html.escape(code, quote=False))
        elif bold is not None:
            out.append("<b>%s</b>" % html.escape(bold, quote=False))
        elif ital is not None:
            out.append("<i>%s</i>" % html.escape(ital, quote=False))
        else:
            if not re.match(r"https?://", url) and url not in SITE_FILES and not re.match(r"[\w./-]+\.html(#[\w-]*)?$", url):
                url = "%s/blob/main/%s" % (REPO, url)
            out.append('<a href="%s">%s</a>' % (html.escape(url), inline(label)))
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def anchor(heading: str) -> str:
    """A heading's id, so other pages can link to it: "Playing without glitches" -> playing-without-glitches."""
    return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")


def convert(md: str, icons: str) -> tuple[str, str]:
    title, body = "About", []
    closer = ""            # the box open at this point: the lead under the title (in its own box), then one <section> per "## " part
    in_lead = [0]          # blocks already in the lead: its opening paragraphs; the first other block (a list, a table) starts a new box

    def add(html: str) -> None:
        nonlocal closer
        if closer == "</div></section>":
            if in_lead[0] and not html.startswith("<p>"):
                body.append("</div></section><section>")   # the lead's paragraphs end; the rest gets its own box
                closer = "</section>"
            in_lead[0] += 1
        body.append(html)

    lines = md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            m = re.match(r"(#+) (.*)", line)
            if not m or len(m.group(1)) > 3:
                raise SystemExit("make_about: unsupported heading: %r" % line)
            if len(m.group(1)) == 1:
                title = m.group(2)
                body.append(HEADER)
                body.append('<section><div class="lead">')     # (the lead in a box too, as every part)
                closer = "</div></section>"
            else:
                if len(m.group(1)) == 2:
                    body.append(closer + "<section>")
                    closer = "</section>"
                tag = "h%d" % len(m.group(1))
                body.append('<%s id="%s">%s</%s>' % (tag, anchor(m.group(2)), inline(m.group(2)), tag))
            i += 1
        elif line.startswith("<"):
            block = []
            while i < len(lines) and lines[i].strip():
                block.append(lines[i])
                i += 1
            add("\n".join(block).replace("docs/img/icons/", icons))
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip() and (lines[i].startswith("- ") or lines[i].startswith("  ")):
                if lines[i].startswith("- "):
                    items.append(lines[i][2:])
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            add("<ul>%s</ul>" % "".join("<li>%s</li>" % item(t) for t in items))
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "<", "- ")):
                para.append(lines[i].strip())
                i += 1
            add("<p>%s</p>" % inline(" ".join(para)))
    body.append(closer)
    return title, "\n".join(body)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>w0ts / Wishes · %(tab)s</title>
<link rel="icon" type="image/png" href="icons/wishes-192.png">
<link rel="apple-touch-icon" href="icons/wishes-180.png">
<link rel="stylesheet" href="https://w0ts.github.io/site-style/common.css">
<link rel="stylesheet" href="wishes.css">
<style>
/* the About page's own layout: the README's intro as the lead, each "## " part a box (common.css does the column) */
td { padding: 6px 10px 6px 0; }
td:first-child { width: 64px; }
td img { display: block; image-rendering: pixelated; }
.shot { position: relative; text-decoration: underline dotted; text-underline-offset: 3px; cursor: help; }
.shot img { display: none; position: absolute; left: 0; top: 1.6em; z-index: 5; width: 512px; max-width: none; height: auto; border-radius: 6px; box-shadow: 0 4px 16px rgba(0,0,0,.35); }
.shot:hover img, .shot:focus img { display: block; }
.shot img[src*="/shot-"], .shot img[src*="cue-screen"] { image-rendering: pixelated; }
</style>
<!--w0ts:switcher-->
</head>
<body>
<main>
%(body)s
</main>
</body>
</html>
"""


def main() -> None:
    args = sys.argv[1:]
    tab = "About"
    if len(args) >= 2 and args[0] == "--tab":      # another page in the same layout (the Glitches tab: site/glitches.md)
        tab, args = args[1], args[2:]
    if len(args) not in (2, 3):
        raise SystemExit(__doc__)
    src, dst = Path(args[0]), Path(args[1])
    icons = args[2] if len(args) == 3 else "about-icons/"
    _, body = convert(src.read_text(encoding="utf-8"), icons)
    dst.write_text(PAGE % {"body": body, "tab": html.escape(tab)}, encoding="utf-8")


if __name__ == "__main__":
    main()
