#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make Wishes' Manager page: python3 scripts/make_manager.py OUT/manager.html

site/manager.html is Multitone's manager page (third_party/multitone/site/manager.html, docs/embedding.md) in
Wishes' header. Its Samples tab is Wishes' own Sample import: site/index.html's marked parts, taken exactly as
Multitone's own site takes them (third_party/multitone/scripts/vendor_samples.py), then filled in by Multitone's
scripts/make_page.py. Nothing of the manager is Wishes' own."""
from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MT = ROOT / "third_party" / "multitone"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    if not (MT / "scripts" / "make_page.py").is_file():
        raise SystemExit("make_manager: third_party/multitone is empty: git submodule update --init --recursive third_party/multitone")
    sys.path.insert(0, str(MT / "scripts"))
    make_page = importlib.import_module("make_page")             # the submodule's own scripts, on the path only here
    vendor_samples = importlib.import_module("vendor_samples")

    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False)
    parts = vendor_samples.vendor((ROOT / "site" / "index.html").read_text(encoding="utf-8"),
                                  rev.stdout.strip() or "this tree")
    page = make_page.build((ROOT / "site" / "manager.html").read_text(encoding="utf-8"), parts)
    Path(argv[1]).write_text(page, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
