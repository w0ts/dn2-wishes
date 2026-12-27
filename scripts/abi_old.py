#!/usr/bin/env python3
"""The gate's abi-old step (docs/design/dsp-load/plugins.md 12.3 F; 2.1's meaning, the User 2026-12-25): the lamps earlier
Wishes releases shipped share the +Drive with this build's own, and this build loads only its own lamp ABI's.

    python3 scripts/abi_old.py [--bundle wishes] [--lamps DIR]

The User: "refuse. wrong abi. why make it more complexe that it needs to be", and "at power we load the lamps we can. we
should not display an error if we have lamps for an old version of wishes. for instance we will for sure have 1.0 and 1.1
version when we build 2.1 !" Different Multitone slots run different Wishes, so 2.0.0's ABI 1.0 lamps stay on the +Drive
beside 2.1's 1.1 ones. So, with lamp.py's intake (= csrc/sampler/lamps.c's, held to it on the emulator by link16's lamps
scenario):

- every published lamp of ANOTHER lamp ABI (each row of the bundle's wishes.json, default wishes/, whose "lamp_abi" is
  1.x and not this build's, its files in the tree, each file once by its sha256) is skipped quietly: state LS_OTHER ("for
  another Wishes version"), no unit of it in, never an error state;
- this build's own lamps (wishes_lamps.pack_release, as the abi step packs them) all load whole (LS_OK) with those beside
  them, whichever comes first in LAMP ORDER (an old lamp of an id never stands in for ours: LS_DUP counts lamps that are
  in only), and the library is the one they make alone: the old lamps add nothing;
- a published lamp of THIS build's lamp ABI (an earlier release of the same ABI) loads whole here, alone.

--lamps DIR: the .lamp files of DIR as the published ones instead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))


def published(bundle: pathlib.Path) -> list[tuple[str, str, pathlib.Path]]:
    """(release, its lamp ABI "X.Y", file) of every row with ABI 1.x lamps whose files are all in BUNDLE, each file once
    (by its sha256: 2.0.1's 9 lamps are 2.0.0's byte for byte)"""
    rows = json.loads((bundle / "wishes.json").read_text(encoding="utf-8"))
    seen: dict[str, int] = {}
    out: list[tuple[str, str, pathlib.Path]] = []
    for row in rows:                                     # (newest first)
        abi = str(row.get("lamp_abi", ""))
        if not abi or int(abi.split(".")[0]) < 1:
            continue
        files = [bundle / x["file"] for x in row.get("lamps", [])]
        if not files or not all(f.is_file() for f in files):
            continue
        rel = str(row.get("release", "?"))
        for f in files:
            sha = hashlib.sha256(f.read_bytes()).hexdigest()
            if sha not in seen:
                seen[sha] = len(out)
                out.append((rel, abi, f))
            else:                                        # (the same file in an older row: named with it)
                r0, a0, f0 = out[seen[sha]]
                out[seen[sha]] = (r0 if rel in r0.split(" + ") else f"{r0} + {rel}", a0, f0)
    return out


def file_abi(data: bytes) -> str | None:
    """an ABI lamp's lamp ABI ("X.Y", header +40), None for a keyed lamp"""
    import struct
    from dnfw.waverider import lamp as L
    fmt, (key, need) = struct.unpack_from("<H", data, 4)[0], struct.unpack_from("<II", data, 36)
    return f"{need >> 16}.{need & 0xFFFF}" if fmt == L.FORMAT_ABI and key == 0 else None


def check(old: list[tuple[str, str, pathlib.Path]], ours: dict[str, pathlib.Path]) -> tuple[list[str], str]:
    """-> (problems, what was held)"""
    from dnfw.waverider import abirec as A
    from dnfw.waverider import lamp as L
    tables, key, room = A.build_tables(), L.base_key(), L.room()
    base = "%d.%d" % L.abi()
    bad: list[str] = []
    other = [(rel, f, f.read_bytes()) for rel, _abi, f in old if file_abi(f.read_bytes()) != base]
    same = [(rel, f, f.read_bytes()) for rel, _abi, f in old if file_abi(f.read_bytes()) == base]
    for rel, f, data in same:                            # an earlier release of this ABI: in whole, alone
        st = L.library([(data, 0)], key, room, tables=tables)[1][0]
        if st.state != L.LS_OK:
            bad.append(f"v{rel} {f.name} (lamp ABI {base}, this build's): {L.STATE_TEXT.get(st.state, st.state)}")
    mine = [(lid, p.read_bytes()) for lid, p in ours.items()]
    alone = L.library([(d, i) for i, (_lid, d) in enumerate(mine)], key, room, tables=tables)[0]
    n = len(mine)
    for first in ("old", "ours"):                        # both LAMP ORDERs: the old lamps before ours, then after
        files = ([(d, i) for i, (_r, _f, d) in enumerate(other)] + [(d, len(other) + i) for i, (_l, d) in enumerate(mine)]
                 if first == "old" else
                 [(d, n + i) for i, (_r, _f, d) in enumerate(other)] + [(d, i) for i, (_l, d) in enumerate(mine)])
        lib, st = L.library(files, key, room, tables=tables)
        for (rel, f, _d), s in zip(other, st[:len(other)]):
            if s.state != L.LS_OTHER or s.accepted:
                bad.append(f"({first} first) v{rel} {f.name}: {L.STATE_TEXT.get(s.state, s.state)}, not skipped quietly "
                           f"({L.STATE_TEXT[L.LS_OTHER]})")
        for (lid, _d), s in zip(mine, st[len(other):]):
            if s.state != L.LS_OK:
                bad.append(f"({first} first) this build's {lid}: {L.STATE_TEXT.get(s.state, s.state)} "
                           f"({[L.WHY_TEXT.get(g.why, g.why) for g in s.genie_list if g.why]})")
        if lib != alone:
            bad.append(f"({first} first) the library is not the one this build's lamps make alone")
    rels = sorted({r for rel, _a, _f in old for r in rel.split(" + ")})
    held = (f"{len(other)} lamps of another lamp ABI ({', '.join('v' + r for r in rels) or 'none'}) skipped quietly, "
            f"{len(same)} of {base} in, this build's {n} lamps all in beside them")
    return bad, held


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(ROOT / "wishes"))
    ap.add_argument("--lamps")
    a = ap.parse_args()
    if a.lamps:
        old = [(a.lamps, file_abi(p.read_bytes()) or "keyed", p) for p in sorted(pathlib.Path(a.lamps).glob("*.lamp"))]
    else:
        old = published(pathlib.Path(a.bundle))
    import wishes_lamps as WL
    with tempfile.TemporaryDirectory(prefix="abiold-") as d:
        bad, held = check(old, WL.pack_release(pathlib.Path(d)))
    for b in bad:
        print(f"  FAIL {b}")
    print(f"{'FAIL' if bad else 'PASS'}: {held if not bad else str(len(bad)) + ' problems'}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
