"""Bytes of code and data md_page.c compiles to, in the tree it runs in (MDUI agent, 2026-12-28).

    python /gf/mdsize.py STOCK_SECTION3.bin

Runs the tree's own CF.compose once, with dnfw.patch.cbuild.build wrapped: when the page link (the one with
csrc/waverider/md_page.c among its sources) is built, md_page.c is also compiled alone with exactly that link's
flags (CFLAGS, its -I and -D), and the sizes of the object's sections are printed (text, rodata, data, bss).
Read-only: writes only in TMPDIR.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path.cwd()
sys.path.insert(0, str(ROOT / "src"))

from dnfw.patch import cbuild  # noqa: E402
from dnfw.patch.assemble import assemble  # noqa: E402
from dnfw.waverider import coldfire as CF  # noqa: E402
from dnfw.waverider import cpage  # noqa: E402

SRC = ROOT / "csrc/waverider/md_page.c"
RESULT: list[str] = []


def measure(include, defines) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        obj = pathlib.Path(tmp) / "md_page.o"
        cmd = ["m68k-linux-gnu-gcc", *cbuild.CFLAGS, *(f"-I{p}" for p in include),
               *(f"-D{k}={v}" for k, v in (defines or {}).items()), "-c", str(SRC), "-o", str(obj)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            return "compile failed: " + r.stderr[-1500:]
        out = subprocess.run(["m68k-linux-gnu-size", "-A", str(obj)], capture_output=True, text=True,
                             check=True).stdout
    tot = {"text": 0, "rodata": 0, "data": 0, "bss": 0}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            for k in tot:
                if parts[0].startswith("." + k):
                    tot[k] += int(parts[1])
    return "md_page.c: " + ", ".join(f"{k} {v:,} B" for k, v in tot.items()) + f" | total {sum(tot.values()):,} B"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    stock = pathlib.Path(argv[0]).read_bytes()
    real = cbuild.build

    def wrapped(sources, **kw):
        if any(pathlib.Path(s).resolve() == SRC.resolve() for s in sources) and not RESULT:
            RESULT.append(measure([*kw.get("include", ()), SRC.parent], kw.get("defines")))
        return real(sources, **kw)

    cbuild.build = wrapped
    CF.compose(stock, assemble, cpage.compile_page)
    print(RESULT[0] if RESULT else "md_page.c was not in any link")
    return 0 if RESULT else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
