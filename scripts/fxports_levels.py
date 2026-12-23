"""The FX 1/3 swaps' levels of RECT, FLNG and FILT (2026-12-12, fx-ports): inserts.md "FX 1/3's swaps" table, measured as
the other eight are (the reference, which the SHARC inserts step holds to the DSP bit for bit; a -12 dBFS saw, 220 Hz,
band-limited to 8 kHz; the swap's record as ins.c swap_fields makes it): output minus input in dB at knob 1 / 64 / 127.
RECT and FILT over 300 blocks after 600 (AUTO's powers settled); FLNG over one whole sweep of its LFO (0.256 Hz: 5,860
blocks) after 900, its comb's level moving with the delay.

    python3 scripts/fxports_levels.py
"""

from __future__ import annotations

import importlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "test"))

T = importlib.import_module("test_inserts_fxports")
D = importlib.import_module("dnfw.inserts.design")

SWEEP = 5860                                   # one sweep of FLNG's LFO at 0.256 Hz, in 32-sample blocks at 48 kHz


def main() -> int:
    for typ in (D.RECT, D.FLNG, D.FILT):
        if typ == D.FLNG:
            got = [T.swap_level_db(typ, a, blocks=900 + SWEEP, last=SWEEP) for a in (1, 64, 127)]
        else:
            got = [T.swap_level_db(typ, a) for a in (1, 64, 127)]
        print(f"| {D.NAMES[typ]} | {' / '.join(f'{g:+.1f}' for g in got)} dB |", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
