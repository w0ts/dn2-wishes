"""Build the tree's Wishes file as the gate's `rebuild` step does (NOBOOT, dnfw mods apply with SHIPPED): MDUI, 2026-12-28.

    python -B bld.py STOCK.syx OUT.syx        (run in the tree, in the bench image: its MD_OS_BIN, MNM_OS, DT2_SECTION7)
"""

from __future__ import annotations

import sys

sys.path.insert(0, "scripts")
sys.path.insert(0, "src")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    import noboot

    noboot.install()
    from dnfw.cli.main import main as cli
    from dnfw.mods import SHIPPED

    rc = cli(["mods", "apply", argv[0], *[x for m in SHIPPED for x in ("--mod", m)], "-o", argv[1]])
    return 0 if rc in (0, None) else int(rc)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
