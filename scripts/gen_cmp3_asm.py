"""Write CMP3's SHARC sources: csrc/waverider/sharc/cmp3.asm (the host) and u_cmp3.asm (the unit), docs/design/effects/cmp3.md.

    python scripts/gen_cmp3_asm.py [--no-resolve]

The programs are `dnfw.cmp3.program.host_program` and `unit_program`: the unit is the same calls that, run in Python, are
the model held bit for bit to dnfw.cmp3.ref (test/test_cmp3.py), and that the SHARC runner holds the assembled code to
(scripts/sharc_cmp3_step.py). The host goes at dnfw.waverider.dsp CMP3_SW, the unit at its link place in the lamp window
(dnfw.waverider.loader). This writes their assembly text, then fills in every branch target with selas's own layout
(scripts/sharc_resolve_jumps.py), unless --no-resolve. Assemble them with `scripts/gen_waverider_sharc.py --assemble`.
"""

from __future__ import annotations

import argparse
import importlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

P = importlib.import_module("dnfw.cmp3.program")
dsp = importlib.import_module("dnfw.waverider.dsp")
XG = importlib.import_module("gen_xdly_asm")

OUT = ROOT / "csrc" / "waverider" / "sharc" / "cmp3.asm"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-resolve", action="store_true")
    a = ap.parse_args(argv)
    from dnfw.waverider import loader as LD
    if not LD.CMP3_UNITS:
        print("CMP3 is not a genie in this build (dnfw.cmp3.design GENIE): nothing to write")
        return 0
    span = LD.span_name("CMP3")
    for text, at, out in ((P.host_program(), dsp.CMP3_SW, OUT),
                          (P.unit_program(), LD.cmp3_unit_spans()[span], OUT.with_name(f"{span}.asm"))):
        XG.write(text, at, out, a.no_resolve)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
