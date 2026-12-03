"""Multitone's installer bundle (Multitone's site/installer.html, multitone-install.js, install-worker.js).

    python scripts/web_bundle.py --multitone BUILD.syx VERSION OUTDIR [--local-test | --from-tree]

Multitone's stage 1 is built in the browser from the user's own Elektron OS 1.12 file alone (Elektron's OS is never
shipped): Pyodide runs tools/patcher/dn2patch.build(DN2, None, None, OUT, mods=["multitone"]), which is
`dnfw mods apply DN2 --mod multitone` (scripts/gate_stage1.py's rebuild). This builds BUILD.syx again that way here,
noting every dnfw file it reads; zips those and dn2patch.py; rebuilds from the zip ALONE in a clean interpreter; and only
if that gives BUILD.syx's sha256 writes OUTDIR/stage1/code-<zip sha>.zip and the build's row, first, in
OUTDIR/multitone.json (the installer takes the first row: the newest):

    {"version", "file", "sha256", "zip", "zipSha", "dn2_sha256"}

BUILD.syx must be cleared: its BUILD.syx.gate.json (scripts/gate_stage1.py) clears this sha256.

--local-test (the User, 2026-11-26: "make should build it when i start it", for local tests): no record needed; the row
gets "local_test": true. Only scripts/local_bundles.py makes such rows, into a local preview site (`make serve` in
w0ts.github.io), never into a repository's site/ folder.

--from-tree (scripts/local_bundles.py only, the User 2026-12-03: "it is just not normal it takes over a minute to
build 2 pages"): a --local-test from ONE build: the traced build is written to BUILD.syx (an output here) and the
zip-alone rebuild (a second build, its planner as apopt.wasm under node) is skipped. Every other bundle keeps it.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import zipfile

import wishes_bundle as wb

ROOT, SRC = wb.ROOT, wb.SRC
MODS = ["multitone"]
ROW_KEYS = ("version", "file", "sha256", "zip", "zipSha", "dn2_sha256")


def traced_build(dn2: pathlib.Path, work: pathlib.Path) -> tuple[str, dict[str, bytes]]:
    """stage 1 the browser's way, in this process -> (sha256, the zip's files)"""
    for k in wb.BUILD_ENV:
        os.environ.pop(k, None)
    touched: set[str] = set()

    def hook(ev: str, args: tuple) -> None:
        if ev == "open" and isinstance(args[0], str):
            touched.add(os.path.abspath(args[0]))
    sys.path[:0] = [str(SRC), str(ROOT / "tools" / "patcher")]
    sys.addaudithook(hook)
    import dn2patch
    dn2patch.WORK = work
    sha = dn2patch.build(str(dn2), None, None, str(work / "out.syx"), mods=MODS)
    files = {pathlib.Path(m.__file__).resolve() for k, m in list(sys.modules.items())
             if k.split(".")[0] == "dnfw" and getattr(m, "__file__", None)}
    files |= {pathlib.Path(p) for p in touched if p.startswith(str(SRC / "dnfw")) and "__pycache__" not in pathlib.Path(p).parts}
    out = {str(f.relative_to(SRC)): f.read_bytes() for f in files}
    extra = {pathlib.Path(p) for p in touched if p.startswith(str(ROOT / "csrc") + os.sep) and pathlib.Path(p).is_file()}
    if extra:   # install-worker.js has no _root/ step (builder-worker.js has): a stage 1 reading csrc/ is not bundled
        raise SystemExit(f"stage 1 reads files beside the package ({', '.join(sorted(str(p) for p in extra))}); "
                         "install-worker.js would not have them")
    out["dn2patch.py"] = (ROOT / "tools" / "patcher" / "dn2patch.py").read_bytes()
    return sha, out


ISOLATED = """
import sys, pathlib
run = sys.argv[1]
sys.path.insert(0, run + '/code')
import dn2patch
dn2patch.WORK = pathlib.Path(run + '/work')
print('SHA=' + dn2patch.build(sys.argv[2], None, None, run + '/out.syx', mods=['multitone']))
"""


def isolated_rebuild(zbytes: bytes, version: str, dn2: pathlib.Path) -> str:
    """the zip's build, as install-worker.js runs it (the zip in RUN/code, VERSION in RUN, nothing from this
    repository, no build variable inherited) -> its sha256, or the error's last line"""
    env = {k: v for k, v in os.environ.items() if k not in wb.BUILD_ENV}
    with tempfile.TemporaryDirectory() as td:
        run = pathlib.Path(td)
        with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
            z.extractall(run / "code")
        (run / "VERSION").write_text(version + "\n")
        r = subprocess.run([sys.executable, "-I", "-c", ISOLATED, str(run), str(dn2)], cwd=td, env=env,
                           capture_output=True, text=True, check=False)
    for line in r.stdout.splitlines():
        if line.startswith("SHA="):
            return line[4:]
    text = (r.stdout + r.stderr).strip()
    return text.splitlines()[-1] if text else "no output"


def write_row(outdir: pathlib.Path, row: dict) -> None:
    """ROW first in OUTDIR/multitone.json, replacing a row of the same version"""
    man = outdir / "multitone.json"
    rows = json.loads(man.read_text()) if man.is_file() else []
    if not isinstance(rows, list):
        raise SystemExit(f"{man} is not a list")
    man.write_text(json.dumps([row] + [r for r in rows if r.get("version") != row["version"]], indent=1) + "\n")


def main(argv: list[str]) -> int:
    from_tree = "--from-tree" in argv
    local = "--local-test" in argv or from_tree
    args = [a for a in argv if a not in ("--local-test", "--from-tree")]
    if len(args) != 3:
        print(__doc__)
        return 2
    build, version, outdir = pathlib.Path(args[0]), args[1], pathlib.Path(args[2])
    dn2 = wb.stock_paths()["dn2"]
    if not dn2.is_file():
        print(f"missing Elektron's Digitone II OS 1.12 file ({dn2}; set DN2_OS112)")
        return 1
    traced = None
    if from_tree:
        with tempfile.TemporaryDirectory() as td:
            traced = traced_build(dn2, pathlib.Path(td))
            build.write_bytes((pathlib.Path(td) / "out.syx").read_bytes())
    want = hashlib.sha256(build.read_bytes()).hexdigest()
    rec_path = pathlib.Path(str(build) + ".gate.json")
    record = json.loads(rec_path.read_text()) if rec_path.is_file() else None
    if not local and not wb.cleared(record, want):
        print(f"REFUSED: {build.name} ({want[:16]}...) has no gate record that clears it; run scripts/gate_stage1.py")
        return 1
    if traced is None:
        with tempfile.TemporaryDirectory() as td:
            traced = traced_build(dn2, pathlib.Path(td))
    got, files = traced
    if got != want:
        print(f"the browser's route here gives {got}, not {build.name}'s {want}")
        return 1
    zbytes = wb._zip(files)
    iso = want if from_tree else isolated_rebuild(zbytes, version, dn2)   # --from-tree: not checked
    if iso != want:
        print(f"the zip alone does not rebuild {build.name}: {iso}")
        return 1
    from dn2patch import unzip
    zsha = hashlib.sha256(zbytes).hexdigest()
    zname = f"stage1/code-{zsha[:12]}.zip"
    (outdir / "stage1").mkdir(parents=True, exist_ok=True)
    (outdir / zname).write_bytes(zbytes)
    row = {"version": version, "file": f"Multitone_{version}.syx", "sha256": want, "zip": zname, "zipSha": zsha,
           "dn2_sha256": hashlib.sha256(unzip(dn2.read_bytes(), (".syx",))).hexdigest()}
    if local:
        row["local_test"] = True
    write_row(outdir, row)
    print(f"{zname}: {len(files)} files, {len(zbytes):,} bytes; "
          + ("zip-alone rebuild not checked (--from-tree)" if from_tree else f"the zip alone rebuilds {want[:16]}...")
          + (" (LOCAL TEST: not a clearing)" if local else ""))
    return 0
