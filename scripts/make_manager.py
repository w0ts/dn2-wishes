#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make Wishes' Manager page: python3 scripts/make_manager.py OUT/manager.html

The manager is Multitone's, every tab and all its code, the Samples and Lamps tabs included (the User, 2026-12-11):
Wishes imports it through the submodule third_party/multitone and keeps none of it. site/manager.html is only the page
around it (Wishes' header, the mt/ paths, the cleared Wishes builds named in the Firmwares tab), filled by Multitone's
own scripts/make_page.py with Multitone's own site/parts/samples.html and lamps.html, exactly as Multitone's site does."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MT = ROOT / "third_party" / "multitone"
SAMPLES = MT / "site" / "parts" / "samples.html"
LAMPS = MT / "site" / "parts" / "lamps.html"                # the Lamps tab (Multitone 1.1.1 on)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    if not all(p.is_file() for p in (MT / "scripts" / "make_page.py", SAMPLES, LAMPS)):
        raise SystemExit("make_manager: third_party/multitone is empty or too old (no site/parts/samples.html or lamps.html): "
                         "git submodule update --init --recursive third_party/multitone")
    sys.path.insert(0, str(MT / "scripts"))
    make_page = importlib.import_module("make_page")             # the submodule's own script, on the path only here
    page = make_page.build((ROOT / "site" / "manager.html").read_text(encoding="utf-8"),
                           SAMPLES.read_text(encoding="utf-8"), LAMPS.read_text(encoding="utf-8"))
    Path(argv[1]).write_text(page, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
