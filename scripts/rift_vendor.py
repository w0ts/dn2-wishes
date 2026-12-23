"""Copy RIFT's engine sources from a DN2-Rift checkout into src/dnfw/rift/ (docs/design/dsp-load/rift-lamp.md).

    python scripts/rift_vendor.py RIFT_TREE [--commit SHA]

RIFT is De-Pattern's DN2-Rift firmware, AGPL-3.0 (read from our fork w0ts/DN2-Rift). The packages below are copied
byte for byte (Python sources and their generated json), with RIFT's LICENSE and THIRD-PARTY.md, and VENDOR.json records
the source commit and every file's sha256. Our own shims for what they import from DN2-Rift's base (SHIMS) are never
overwritten. Run it again on a newer commit to take RIFT's changes; `--check` only compares. A tree without its git data
needs --commit SHA, which must be the recorded commit: every file VENDOR.json lists must still have its sha256.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEST = ROOT / "src" / "dnfw" / "rift"
PACKAGES = ("fascia", "organ", "silt", "ligature", "junction", "contour", "spall", "strata", "chorus", "contact", "mfx2",
            "shft")
FILES = ("perc/dsl.py",                        # DN2-Rift's SHARC DSL (its generators are written against it)
         "digidrum/live.py")                   # decay, t60 and sat: SPALL's model uses them
NOTICES = ("LICENSE", "THIRD-PARTY.md")
SHIMS = ("__init__.py", "perc/__init__.py", "perc/program.py", "perc/guard.py", "waverider/__init__.py",
         "waverider/dsp.py", "ping/__init__.py", "mnm/__init__.py", "mnm/rom.py", "route/__init__.py", "route/program.py",
         "sampler/__init__.py", "sampler/machines.py", "NOTICE.md")
SKIP = ("__pycache__", "bench.py")             # DN2-Rift's bench drivers need its private bench


def sources(tree: pathlib.Path) -> list[tuple[pathlib.Path, str]]:
    src = tree / "src" / "dnfw"
    out = []
    for pkg in PACKAGES:
        for f in sorted((src / pkg).rglob("*")):
            if f.is_file() and not any(s in f.parts or f.name == s for s in SKIP) and f.suffix in (".py", ".json"):
                out.append((f, str(f.relative_to(src))))
    out += [(src / rel, rel) for rel in FILES]
    out += [(tree / n, n) for n in NOTICES]
    return out


def exported_commit(tree: pathlib.Path, commit: str) -> str:
    """COMMIT, when TREE (no git data) is that commit's as far as VENDOR.json can tell"""
    had = json.loads((DEST / "VENDOR.json").read_text(encoding="utf-8"))
    if had["commit"] != commit:
        raise SystemExit(f"rift_vendor: VENDOR.json records {had['commit'][:8]}, not {commit[:8]}: give a git checkout")
    for f, rel in sources(tree):
        want = had["files"].get(rel)
        if want and hashlib.sha256(f.read_bytes()).hexdigest() != want:
            raise SystemExit(f"rift_vendor: {rel} is not {commit[:8]}'s")
    return commit


def main(argv: list[str]) -> int:
    check = "--check" in argv
    given = argv[argv.index("--commit") + 1] if "--commit" in argv else None
    tree = pathlib.Path([a for a in argv if not a.startswith("--") and a != given][0]).resolve()
    commit = exported_commit(tree, given) if given else subprocess.run(
        ["git", "-C", str(tree), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    record = {"source": "w0ts/DN2-Rift (fork of De-Pattern/DN2-Rift), AGPL-3.0", "commit": commit, "files": {}}
    bad = []
    for f, rel in sources(tree):
        if rel in SHIMS:
            raise SystemExit(f"rift_vendor: {rel} is one of our shims; it is never copied")
        data = f.read_bytes()
        record["files"][rel] = hashlib.sha256(data).hexdigest()
        out = DEST / rel
        if check:
            if not out.is_file() or out.read_bytes() != data:
                bad.append(rel)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, out)
    if check:
        print(f"rift_vendor: {len(bad)} files differ from {commit[:8]}" + (": " + ", ".join(bad[:10]) if bad else ""))
        return 1 if bad else 0
    (DEST / "VENDOR.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"rift_vendor: {len(record['files'])} files from {commit[:8]} into {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
