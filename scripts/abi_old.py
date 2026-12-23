#!/usr/bin/env python3
"""The gate's abi-old step (docs/design/dsp-load/plugins.md 12.3 F): the lamps the previous Wishes release shipped load on
this build and play as they did.

    python3 scripts/abi_old.py [--bundle wishes] [--lamps DIR]

The previous release: the newest row of the bundle's wishes.json (default wishes/) whose "lamp_abi" is 1.x and whose lamp
files are in the tree (wishes/vX.Y.Z/lamps/). --lamps DIR checks the .lamp files of DIR instead. Each lamp must:

- fit this build's lamp ABI (its major, a minor up to this build's) and load whole here (lamp.py's intake = lamps.c's);
- have every unit, resolved at this build, carry this build's own unit's code word for word: the same code with this
  build's imports and sites plays the same. A unit whose code is no longer this build's is named: it needs the SHARC
  runner on the old lamp (the render compared with the release's), which this step does not run, so it fails.

No release has shipped ABI 1.x lamps yet (Wishes 2.0 is the first): then the step says so and passes, with nothing held.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def previous_lamps(bundle: pathlib.Path) -> tuple[str, list[pathlib.Path]] | None:
    """(the release, its lamp files) of the newest row with ABI 1.x lamps whose files are in BUNDLE, or None"""
    rows = json.loads((bundle / "wishes.json").read_text(encoding="utf-8"))
    for row in rows:                                     # (newest first)
        abi = str(row.get("lamp_abi", ""))
        if not abi or int(abi.split(".")[0]) < 1:
            continue
        files = [bundle / x["file"] for x in row.get("lamps", [])]
        if files and all(f.is_file() for f in files):
            return row.get("release", "?"), files
    return None


def check(files: list[pathlib.Path]) -> list[str]:
    """each file's problems on this build"""
    from dnfw.waverider import abipack
    from dnfw.waverider import abirec as A
    from dnfw.waverider import lamp as L
    tables = A.build_tables()
    ours = abipack.build_sources()
    bad = []
    for f in files:
        data = f.read_bytes()
        _lib, st = L.library([(data, 0)], L.base_key(), L.room(), tables=tables)
        if st[0].state != L.LS_OK:
            bad.append(f"{f.name}: {L.STATE_TEXT.get(st[0].state, st[0].state)} "
                       f"({[L.WHY_TEXT.get(g.why, g.why) for g in st[0].genie_list if g.why]})")
            continue
        _h, libs, ents = struct.unpack_from("<BBH", data, 32)
        for j in range(ents):
            kind, _z, genie, _v, ni, off, ln, _c, _z3 = struct.unpack_from("<BBHHHIIII", data, L.HDR + L.LIB * libs + L.ENTRY * j)
            if kind != L.KIND_UNIT:
                continue
            ws = list(struct.unpack(f"<{ln // 4}I", data[off:off + ln]))
            back = A.resolve(ws[:len(ws) - ni], ws[len(ws) - ni:], *tables)
            if back is None or tuple(back[8:8 + back[3]]) not in ours:
                bad.append(f"{f.name}: entry {j} (genie {genie:#x}): its code is not this build's unit's: it needs the "
                           "SHARC runner on the old lamp (not run by this step)")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(ROOT / "wishes"))
    ap.add_argument("--lamps")
    a = ap.parse_args()
    if a.lamps:
        rel, files = a.lamps, sorted(pathlib.Path(a.lamps).glob("*.lamp"))
    else:
        prev = previous_lamps(pathlib.Path(a.bundle))
        if prev is None:
            print("PASS: no earlier release shipped ABI 1.x lamps (2.0 is the first): nothing to hold")
            return 0
        rel, files = prev
    bad = check(files)
    for b in bad:
        print(f"  FAIL {b}")
    print(f"{'FAIL' if bad else 'PASS'}: {len(files)} lamps of {rel}: "
          f"{'every one loads here, its units this build' + chr(39) + 's code' if not bad else str(len(bad)) + ' problems'}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
