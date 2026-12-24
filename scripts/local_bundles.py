"""Local test bundles from this checkout's source, for `make serve` in w0ts.github.io (preview sites only).

    python3 scripts/local_bundles.py wishes OUTDIR      Wishes, built from this tree: its row in OUTDIR/wishes.json
    python3 scripts/local_bundles.py multitone OUTDIR   Multitone's stage 1 from this tree: its row in OUTDIR/multitone.json

The User, 2026-11-26: "make should build it when i start it for multitone and wishes", "let me test locally". Each run
builds and bundles this tree in ONE build, the browser's way (tools/patcher/dn2patch.py): scripts/web_bundle.py
--wishes / --multitone ... --from-tree (no zip-alone rebuild: the User, 2026-12-03, "it is just not normal it takes over
a minute to build 2 pages"), and lays the bundle into OUTDIR beside what is there (its row first).
Such a row is a LOCAL TEST: no gate cleared it. The Wishes page offers Save and Flash for it only on localhost, in a
preview site (site/wishes-verdict.js); the repositories' site.json run this only when PREVIEW=1, so
it never reaches GitHub Pages.

Cache: ~/.cache/w0ts-local/bundles/<kind>/<key>/ (W0TS_LOCAL_BUNDLES to move it); the key hashes every file the build
can read in this tree (src/dnfw, csrc, tools/patcher, the bundle scripts, VERSION) and the stock files, so a second
start with nothing changed takes no build. The three newest keys of each kind are kept.

Elektron's files: DN2_OS112 and DN2_STOCK_DIR, else this Mac's usual places (scratch/os112, scratch/stock, in this
checkout or the main one). None found, or any step failing: a WARNING, exit 0, and the site is laid out without it.
Python: the first of this interpreter, <checkout>/.venv/bin/python, <main checkout>/.venv/bin/python that has numpy.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
KINDS = ("wishes", "multitone")
MANIFEST = {"wishes": "wishes.json", "multitone": "multitone.json"}
KEEP = 3
HASHED = ("src/dnfw", "csrc", "tools/patcher", "scripts/noboot.py", "scripts/wishes_bundle.py",
          "scripts/multitone_bundle.py", "scripts/web_bundle.py", "scripts/local_bundles.py", "VERSION")
STOCK_DIR_NAMES = {"dt2": ("Digitakt_II_OS1.17.syx", "Digitakt_II_OS1.16.syx"),
                   "md": ("Elektron_SPS1-1UW_OS1.63.syx",), "mnm": ("Elektron_SFX6-60_OS1.32B.syx",)}


def say(msg: str) -> None:
    print(f"local_bundles: {msg}", flush=True)


def main_checkout() -> pathlib.Path:
    """the main checkout (this tree when it is one; its parent repository's when this is a worktree)"""
    try:
        common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, check=True).stdout.strip()
        return pathlib.Path(common).parent
    except (OSError, subprocess.CalledProcessError):
        return ROOT


def has_numpy(python: str) -> bool:
    r = subprocess.run([python, "-c", "import numpy"], capture_output=True, check=False)
    return r.returncode == 0


def python_with_numpy() -> str | None:
    for p in (sys.executable, ROOT / ".venv/bin/python", main_checkout() / ".venv/bin/python"):
        if pathlib.Path(p).is_file() and has_numpy(str(p)):
            return str(p)
    return None


def stock_files() -> dict[str, pathlib.Path]:
    """Elektron's files: {"dn2": ..., "dt2": ..., "md": ..., "mnm": ...}, those found"""
    homes = [ROOT, main_checkout()]
    dn2_cands = ([pathlib.Path(os.environ["DN2_OS112"])] if "DN2_OS112" in os.environ else []) + \
        [h / p for h in homes for p in ("scratch/os112/dl/Digitone_II_OS1.12.syx",
                                        "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip")] + \
        [ROOT.parent / "Digitone_II_OS1.12.syx"]
    out = {}
    dn2 = next((p for p in dn2_cands if p.is_file()), None)
    if dn2:
        out["dn2"] = dn2
    dirs = ([pathlib.Path(os.environ["DN2_STOCK_DIR"])] if "DN2_STOCK_DIR" in os.environ else []) + \
        [h / "scratch/stock" for h in homes] + [ROOT.parent / "stock"]
    for k, names in STOCK_DIR_NAMES.items():
        for d in (d for d in dirs if d.is_dir()):
            found = [p for n in names for p in sorted(d.rglob(n))]
            if found:
                out[k] = found[0]
                break
    return out


def file_sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def source_key(kind: str, stock: dict[str, pathlib.Path]) -> str:
    h = hashlib.sha256(kind.encode())
    for rel in HASHED:
        base = ROOT / rel
        paths = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file()
                                                     and "__pycache__" not in p.parts and p.suffix != ".pyc")
        for p in paths:
            h.update(str(p.relative_to(ROOT)).encode() + b"\0" + p.read_bytes() + b"\0")
    for k in sorted(stock):
        h.update(f"{k}={file_sha(stock[k])}".encode())
    return h.hexdigest()[:20]


def run(cmd: list[str], log: pathlib.Path) -> int:
    env = {k: v for k, v in os.environ.items() if k not in ("DT2_SECTIONS", "DT2_SECTION7", "MD_OS_BIN", "MNM_OS",
                                                             "DN2MK2_PARTS", "PYTHONPATH")}
    with open(log, "a", encoding="utf-8") as f:
        f.write("$ " + " ".join(cmd) + "\n")
        f.flush()
        return subprocess.call(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)


def make_bundle(kind: str, python: str, stock: dict, cache: pathlib.Path) -> bool:
    """build this tree and bundle it into CACHE/bundle; True when CACHE/ok was written"""
    log = cache / "build.log"
    build = cache / "build.syx"
    t0 = time.monotonic()
    env_stock = {"DN2_OS112": str(stock["dn2"])}
    if kind == "wishes":
        env_stock["DN2_STOCK_DIR"] = str(pathlib.Path(os.path.commonpath([str(stock[k]) for k in ("dt2", "md", "mnm")])))
        release = (ROOT / "VERSION").read_text().strip() + "-local"
        cmd = [python, str(ROOT / "scripts/web_bundle.py"), "--wishes", str(build), release, str(cache / "bundle"),
               "--from-tree"]
    else:   # the version names the tree, not the build: the build exists only once the bundler has made it
        cmd = [python, str(ROOT / "scripts/web_bundle.py"), "--multitone", str(build), f"local-{cache.name[:8]}",
               str(cache / "bundle"), "--from-tree"]
    os.environ.update(env_stock)
    if run(cmd, log) != 0 or not build.is_file() or not (cache / "bundle" / MANIFEST[kind]).is_file():
        return False
    sha = file_sha(build)
    say(f"{kind}: built and bundled {sha[:16]}... from this tree ({time.monotonic() - t0:.0f} s)")
    (cache / "ok").write_text(sha + "\n")
    return True


def lay_out(kind: str, bundle: pathlib.Path, outdir: pathlib.Path) -> str:
    """BUNDLE's files into OUTDIR, its rows first in OUTDIR's manifest -> the first row's sha256"""
    outdir.mkdir(parents=True, exist_ok=True)
    for p in bundle.rglob("*"):
        if p.is_file() and p.name != MANIFEST[kind]:
            dest = outdir / p.relative_to(bundle)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
    built = json.loads((bundle / MANIFEST[kind]).read_text())
    man = outdir / MANIFEST[kind]
    old = json.loads(man.read_text()) if man.is_file() else []
    # a released row of the same build wins over the local one: it carries the gate record and the lamps
    cleared = {r.get("sha256") for r in old if r.get("gate") and "local_test" not in r}
    new = [r for r in built if r.get("sha256") not in cleared]
    shas = {r.get("sha256") for r in new}
    man.write_text(json.dumps(new + [r for r in old if r.get("sha256") not in shas], indent=1) + "\n")
    return built[0]["sha256"]


def prune(base: pathlib.Path, keep: pathlib.Path) -> None:
    done = sorted((d for d in base.iterdir() if d.is_dir() and (d / "ok").is_file()),
                  key=lambda d: (d / "ok").stat().st_mtime, reverse=True)
    for d in done[KEEP:]:
        if d != keep:
            shutil.rmtree(d, ignore_errors=True)


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in KINDS:
        print(__doc__)
        return 2
    kind, outdir = argv[0], pathlib.Path(argv[1]).resolve()
    need = ("dn2",) if kind == "multitone" else ("dn2", "dt2", "md", "mnm")
    stock = stock_files()
    missing = [k for k in need if k not in stock]
    if missing:
        say(f"WARNING: no local {kind} build: Elektron's files not found ({', '.join(missing)}; "
            "set DN2_OS112 and DN2_STOCK_DIR)")
        return 0
    python = python_with_numpy()
    if python is None:
        say(f"WARNING: no local {kind} build: no Python with numpy (make .venv in {main_checkout()})")
        return 0
    stock = {k: stock[k] for k in need}
    base = pathlib.Path(os.environ.get("W0TS_LOCAL_BUNDLES", pathlib.Path.home() / ".cache/w0ts-local/bundles")) / kind
    cache = base / source_key(kind, stock)
    cache.mkdir(parents=True, exist_ok=True)
    with open(cache / "lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)              # two serves at once: one builds, the other waits and reuses
        if not (cache / "ok").is_file():
            for stale in ("bundle", "work", "build.syx", "build.log"):
                p = cache / stale
                shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
            if not make_bundle(kind, python, stock, cache):
                say(f"WARNING: no local {kind} build: a step failed (all of it: {cache / 'build.log'})")
                return 0
        else:
            say(f"{kind}: this tree's bundle is cached ({cache.name})")
    sha = lay_out(kind, cache / "bundle", outdir)
    (cache / "ok").touch()
    prune(base, cache)
    say(f"{kind}: LOCAL TEST build {sha[:16]}... laid out in {outdir} (not cleared by a gate)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
