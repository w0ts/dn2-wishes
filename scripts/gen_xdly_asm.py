"""Write XDLY's SHARC source, csrc/waverider/sharc/xdly.asm (docs/design/effects/xdly.md).

    python scripts/gen_xdly_asm.py [--no-resolve]

The program is `dnfw.xdly.program.program`: the same calls that, run in Python, are the
model held bit for bit to dnfw.xdly.ref (test/test_xdly.py), and that the SHARC runner holds
the assembled code to (scripts/sharc_waverider_m5.py, step xdly). This writes its assembly
text, then fills in every branch target with selas's own layout at its L2 load address
(scripts/sharc_resolve_jumps.py), unless --no-resolve. Assemble it with
`scripts/gen_waverider_sharc.py --assemble`.
"""

from __future__ import annotations

import argparse
import importlib
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

P = importlib.import_module("dnfw.xdly.program")
dsp = importlib.import_module("dnfw.waverider.dsp")

OUT = ROOT / "csrc" / "waverider" / "sharc" / "xdly.asm"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-resolve", action="store_true")
    a = ap.parse_args(argv)
    from dnfw.waverider import loader as LD
    genie = "XDLY" in LD.BUS_UNITS              # (2.0 stage 4 family 6) xdly.asm the host, the engine a unit (u_xdly.asm)
    jobs = [(P.host_program() if genie else P.program(), dsp.XDLY_SW, OUT)]
    if genie:
        span = LD.span_name("XDLY")
        jobs.append((P.unit_program(), LD.bus_unit_spans()[span], OUT.with_name(f"{span}.asm")))
    for text, at, out in jobs:
        write(text, at, out, a.no_resolve)
    return 0


def write(text: str, at: int, out: pathlib.Path, no_resolve: bool) -> None:
    if not no_resolve:
        R = importlib.import_module("sharc_resolve_jumps")      # (selas)
        with tempfile.TemporaryDirectory() as tmp:
            text, be, offs = R.resolve(text, at, pathlib.Path(tmp))
        print(f"resolved at sw {at:#x}: {len(offs)} instructions, {len(be)} bytes")
    out.write_text(text, encoding="utf-8", newline="\n")
    n = sum(1 for ln in text.splitlines() if ln.startswith("      ") and not ln.strip().startswith("//"))
    print(f"wrote {out.relative_to(ROOT)}: {n} instructions")


if __name__ == "__main__":
    raise SystemExit(main())
