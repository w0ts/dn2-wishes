"""Build a Wishes test file from this tree, named with its version and date (the User, 2026-11-26: "can you wishes
builds always include version and date please ?").

    python scripts/build_wishes.py OUTDIR [--commit SHA8] [--label NAME] [--stock STOCK_1.12.syx]

The build is the gate's rebuild (NOBOOT, the shipped mods: scripts/noboot.py, `dnfw mods apply`); its file is

    OUTDIR/DN2wishes_v<VERSION>_<MM-DD>[_<LABEL>][_<SHA8>]_TEST.syx

where VERSION is the tree's VERSION and MM-DD the month and day of the source date compiled into the build
(src/dnfw/mods/waverider_code.json "mod_date", YYYY-MM-DD since 2026-11-28, dnfw.modversion: the date the build names
itself with on Multitone's slot list and boot screen). SHA8 is the source commit (given: the bench container has no
git). It prints the path and its sha256.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
STOCK = pathlib.Path("/scratch/os112/dl/Digitone_II_OS1.12.syx")


def file_name(version: str, date: str, label: str = "", sha8: str = "") -> str:
    parts = [f"DN2wishes_v{version}", date] + ([label] if label else []) + ([sha8] if sha8 else [])
    return "_".join(parts) + "_TEST.syx"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("outdir", type=pathlib.Path)
    ap.add_argument("--commit", default="", help="the source commit's first 8 hex digits")
    ap.add_argument("--label", default="", help="a short name for the build (letters, digits, - and .)")
    ap.add_argument("--stock", type=pathlib.Path, default=STOCK)
    a = ap.parse_args(argv)
    for what, v, pat in (("--commit", a.commit, r"[0-9a-f]{8}"), ("--label", a.label, r"[A-Za-z0-9.-]{1,24}")):
        if v and not re.fullmatch(pat, v):
            raise SystemExit(f"{what} {v!r}: not {pat}")
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
    from dnfw import modversion
    date = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["mod_date"][-5:]   # MM-DD
    out = a.outdir / file_name(modversion.mod_version(), date, a.label, a.commit)
    a.outdir.mkdir(parents=True, exist_ok=True)
    import noboot
    noboot.install()
    from dnfw.cli.main import main as dnfw_main
    from dnfw.mods import SHIPPED
    mods = [x for m in SHIPPED for x in ("--mod", m)]
    rc = dnfw_main(["mods", "apply", str(a.stock), *mods, "-o", str(out)])
    if rc:
        return rc
    print(f"{out}\n  sha256 {hashlib.sha256(out.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
