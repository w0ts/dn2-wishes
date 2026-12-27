#!/usr/bin/env python3
"""Write the lamp ABI record's 1.x entry from this tree (dnfw.waverider.abi1, docs/design/dsp-load/plugins.md 12).

    python3 scripts/abi_entry.py --check            what the abi step says of the record and the tree
    python3 scripts/abi_entry.py 1.1 "why"          append a 1.x entry with this tree's lists
    python3 scripts/abi_entry.py 1.0 "why" --replace   rewrite the last entry (only before its version is released)
    ... --keep mnm+2436:w="why"                     a field of the entry before that this tree's units no longer use and the
                                                    base still lays out (one --keep each; without it the entry is refused)
    python3 scripts/abi_entry.py --check-lamp FILE.lamp [--source UNIT.json ...]
                                                    an ABI lamp against this build: it loads (lamp.py = lamps.c), and
                                                    every unit's import words cover every base reference its assembly
                                                    makes (the left-out import word). A lamp built by other tools gives
                                                    each unit's object (JSON: object_parcels_be, instruction_offsets,
                                                    load_sw, as csrc/waverider/sharc/u_*.json) with its .asm beside it
    python3 scripts/abi_entry.py --check-release    every lamp of the release packed here (scripts/wishes_lamps.py),
                                                    each held to --check-lamp (the gate's abi step; needs the bench: selas)

An entry is append-only once a release carries it: --replace is for an entry no release has yet.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dnfw.waverider import abi1, lamp  # noqa: E402

ABOUT = ("The base's lamp ABI (docs/design/dsp-load/plugins.md 5 and 12). Entries are only appended. Up to 0.x a lamp fits "
         "only the base key it names (the tables' checksum), so every change of the key was a new version. From 1.0 on an "
         "entry names no key: it lists what a lamp of that ABI may use of the base (imports, the blocks' fields, PERC's "
         "pool words, the patch sites, the DSP services, the formats and the registers' contract), and lamps.c writes this "
         "build's addresses into the lamp at power-on. Within a major each entry extends the one before; a change or a "
         "removal is a new major (dnfw.waverider.abi1). The gate's abi step holds the tree to the last entry; LAMPS STATUS "
         "reports the last version.")


def dump_entry(e: dict) -> str:
    """one 1.x entry: its keys one a line, each import, block, site and pool word on one line"""
    out = ["    {"]
    items = list(e.items())
    for i, (k, v) in enumerate(items):
        end = "," if i < len(items) - 1 else ""
        if k in ("imports", "sites") or (k == "pool" and v):
            rows = [json.dumps(x) for x in v]
            out.append(f"      {json.dumps(k)}: [")
            out += [f"        {r}{',' if j < len(rows) - 1 else ''}" for j, r in enumerate(rows)]
            out.append(f"      ]{end}")
        elif k == "blocks":
            out.append(f"      {json.dumps(k)}: {{")
            names = list(v)
            out += [f"        {json.dumps(n)}: {json.dumps(v[n])}{',' if j < len(names) - 1 else ''}"
                    for j, n in enumerate(names)]
            out.append(f"      }}{end}")
        else:
            out.append(f"      {json.dumps(k)}: {json.dumps(v)}{end}")
    out.append("    }")
    return "\n".join(out)


_FIRST1 = re.compile(r'\n    \{\n      "version": "[1-9]')


def write(entries: list[dict]) -> None:
    """the record with ENTRIES' 1.x entries: the 0.x entries' text kept byte for byte"""
    raw = lamp.ABI_RECORD.read_text(encoding="utf-8")
    m = _FIRST1.search(raw)
    head = raw[:m.start()].rstrip().rstrip(",") if m else raw[:raw.rindex("\n  ]")]
    head = re.sub(r'^  "about": .*$', lambda _m: f'  "about": {json.dumps(ABOUT)},', head, count=1, flags=re.M)
    ones = [dump_entry(e) for e in entries if abi1._major_minor(e["version"])[0] >= 1]
    lamp.ABI_RECORD.write_text(head + ",\n" + ",\n".join(ones) + "\n  ]\n}\n", encoding="utf-8")


def check_lamp_files(paths: list[pathlib.Path], sources: list[str]) -> int:
    """--check-lamp: each lamp's problems printed; 1 when any"""
    from dnfw.waverider import abipack
    src = dict(abipack.source_refs(p) for p in sources)
    rc = 0
    for p in paths:
        bad, notes = abipack.check_lamp(p.read_bytes(), src)
        print(f"{p.name}: {'; '.join(notes)}")
        for b in bad:
            print(f"  FAIL {b}")
        print(f"  {'REFUSED' if bad else 'OK'}: {'a problem' if len(bad) == 1 else str(len(bad)) + ' problems' if bad else 'loads here, every reference imported'}")
        rc |= 1 if bad else 0
    return rc


def check_release() -> list[str]:
    """--check-release: every lamp of the release, packed in this process, held to check_lamp -> the problems"""
    import tempfile
    sys.path.insert(0, str(ROOT / "scripts"))
    import wishes_lamps as WL
    from dnfw.waverider import abipack
    out = []
    with tempfile.TemporaryDirectory(prefix="abirel-") as d:
        files = WL.pack_release(pathlib.Path(d))
        for lid, path in files.items():
            bad, notes = abipack.check_lamp(path.read_bytes())
            print(f"{lid}: {'; '.join(notes)}: {'OK' if not bad else 'REFUSED'}")
            out += [f"{lid}: {b}" for b in bad]
            for b in bad:
                print(f"  FAIL {b}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("version", nargs="?")
    ap.add_argument("why", nargs="?")
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--keep", action="append", default=[], metavar="BLOCK+OFFSET:HOW=WHY")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--check-lamp", metavar="FILE")
    ap.add_argument("--source", action="append", default=[], metavar="UNIT.json")
    ap.add_argument("--check-release", action="store_true")
    a = ap.parse_args()
    if a.check_lamp:
        return check_lamp_files([pathlib.Path(a.check_lamp)], a.source)
    if a.check_release:
        bad = check_release()
        return 1 if bad else 0
    if a.check:
        bad = lamp.abi_problems(lamp.base_key())
        print("\n".join(bad) or f"lamp ABI {'%d.%d' % lamp.abi()}: the record and the tree agree")
        return 1 if bad else 0
    if not (a.version and a.why):
        ap.error("a version and a why")
    entries = json.loads(lamp.ABI_RECORD.read_text(encoding="utf-8"))["versions"]
    if a.replace:
        if abi1._major_minor(entries[-1]["version"])[0] < 1:
            ap.error("--replace rewrites a 1.x entry only")
        entries = entries[:-1]
    keep = {}
    for k in a.keep:
        m = re.fullmatch(r"(\w+)\+(\d+):([wp])=(.+)", k)
        if not m:
            ap.error(f"--keep {k!r}: BLOCK+OFFSET:HOW=WHY")
        keep[m[1], int(m[2]), m[3]] = m[4]
    before = entries[-1] if entries and abi1._major_minor(entries[-1]["version"])[0] == abi1._major_minor(a.version)[0] else None
    try:
        entries.append(abi1.entry(a.version, a.why, before, keep))
    except ValueError as e:
        ap.error(str(e))
    write(entries)
    json.loads(lamp.ABI_RECORD.read_text(encoding="utf-8"))
    print(f"wrote {a.version} to {lamp.ABI_RECORD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
