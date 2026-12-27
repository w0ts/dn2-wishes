"""The Wishes builder page's bundle (site/builder.html; scripts/web_bundle.py --wishes).

    python scripts/web_bundle.py --wishes BUILD.syx RELEASE OUTDIR [--uncleared-test | --local-test SHA256 | --hidden-test]
    python scripts/web_bundle.py --wishes BUILD.syx RELEASE OUTDIR --from-tree
    python scripts/web_bundle.py --check-site OUTDIR

One build per release, the whole mod (there is nothing to choose: the User, 2026-11-19, "everything
fits"). BUILD.syx is a cleared OS 1.12 build of this tree (its BUILD.syx.gate.json beside it, CLEARED,
the same sha256). This builds it again the browser's way (tools/patcher/dn2patch.build with
noboot=True, the DN2's own section 7) from Elektron's files, noting every dnfw file it reads; zips
those, dn2patch.py and noboot.py; rebuilds from the zip ALONE in a clean interpreter; and only if
that gives BUILD.syx's sha256 writes OUTDIR/vRELEASE/code-<zip sha>.zip, the gate record (only its
verdicts: no paths) and the release's row in OUTDIR/wishes.json (newest first):

    {"release", "mod_version", "os": "1.12", "file", "sha256", "gate", "zip", "zip_sha256",
     "inputs", "dn2_sha256", "budgets"[, "lamp_abi", "lamps"]}

From 2.0 the row also carries the release's lamps (scripts/wishes_lamps.py: packed from this tree in the traced build's
process, their base key checked against the tree's lamp ABI record and the gate record; the page installs them after
Wishes). A release bundle without them is refused; a local test bundle goes on without them, with a warning.

--uncleared-test builds and checks the same pipeline for a build with no clearing record. Its
row has "gate": null: the page then offers no Save, and --check-site (the Pages workflow)
refuses the folder. It is for testing the route, never for publishing.

--local-test SHA256 is --uncleared-test for ONE named TEST build that passed the brick-risk steps (no
machine-readable record exists for it: the coordinator passes the sha256 from the build's .txt, and it is
printed). The build must have exactly that sha256. The row gets "local_test": {"brick_risk_sha256": ...};
the page honours it only on localhost, in a scripts/make_site.sh --preview site, and
make_site.sh without --preview and --check-site both refuse such a row. Never for publishing.

--from-tree (scripts/local_bundles.py only, the User 2026-12-03: "it is just not normal it takes over a minute to
build 2 pages"): the --local-test row for THIS tree, from ONE build: the traced build is written to BUILD.syx (an output
here) and its sha256 is the row's; the zip-alone rebuild (a second build, its planner as apopt.wasm under node) is
skipped. A local preview only; every bundle meant for a page that publishes keeps the zip-alone check.

--hidden-test (the User, 2026-11-22: "a secret key (like shift + click) on the web flasher ... just for me to
test flashing"): ONE TEST build that passed the brick-risk steps, for the public page's hidden entry (Shift+click on
Build). Its BUILD.syx.gate.json must have "scope": "brick-risk", its sha256, and every BRICK_RISK step passed. Its
row (ROW_KEYS + "test": true) goes to OUTDIR/wishes-test.json, never wishes.json, so the page lists nothing new; the
page offers it only after a Shift+click, with a red TEST warning, and saves/flashes only that exact sha256.
--check-site checks those rows the same way, and refuses a brick-risk record on a release row.

Elektron's files are read from: DN2_OS112 (the Digitone II OS 1.12 .syx or Elektron's .zip,
default ../Digitone_II_OS1.12.syx) and DN2_STOCK_DIR (searched for the Digitakt II OS 1.17 or
1.16, Machinedrum UW OS 1.63 and Monomachine OS 1.32B .syx files, default ../stock).
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Callable

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
STAMP = (2026, 1, 1, 0, 0, 0)
# what the build reads from the environment: never inherited by the clean rebuild
BUILD_ENV = ("DT2_SECTIONS", "DT2_SECTION7", "MD_OS_BIN", "MNM_OS", "DN2MK2_PARTS")
STOCK_NAMES = {"dt2": ("Digitakt_II_OS1.17.syx", "Digitakt_II_OS1.16.syx"),
               "md": ("Elektron_SPS1-1UW_OS1.63.syx",), "mnm": ("Elektron_SFX6-60_OS1.32B.syx",)}


def cleared(record: dict | None, sha: str) -> bool:
    sys.path.insert(0, str(ROOT / "scripts"))
    from web_bundle import cleared as rule
    return rule(record, sha)


def public_record(record: dict) -> dict:
    """What the site publishes of a gate record: the file, its sha256, the date and each gate's
    verdict word. Its logs and interpreters are local paths: never published."""
    known = record.get("known_issues") or {}
    return {"build": record.get("build"), "sha256": record["sha256"], "stock": record.get("stock"),
            "date": record.get("date"),
            "gates": {k: str(v).split(":")[0].split(" ")[0] for k, v in record["gates"].items()},
            "known_issues": sorted(known),        # the names only (their details hold local paths)
            **({"scope": record["scope"]} if "scope" in record else {})}


def stock_paths() -> dict[str, pathlib.Path]:
    dn2 = pathlib.Path(os.environ.get("DN2_OS112", ROOT.parent / "Digitone_II_OS1.12.syx"))
    stock = pathlib.Path(os.environ.get("DN2_STOCK_DIR", ROOT.parent / "stock"))
    out = {"dn2": dn2}
    for k, names in STOCK_NAMES.items():
        found = [p for n in names for p in sorted(stock.rglob(n))]
        if found:
            out[k] = found[0]
    return out


def _zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name, STAMP), files[name], compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


# the tree's folders whose files the build reads beside the package: csrc/ (2026-11-22, PERC's constant pool
# perc_pool.json, read by dnfw.waverider.dsp; 1.1.0: csrc/multitone's headers) and scripts/ (1.1.0, 2026-12-13: the
# preflight's guest check, dnfw.multitone.guestfit, loads the kit's scripts/mt_slot.py; without it the zip alone
# stopped at the preflight)
BESIDE = ("csrc", "scripts")


def _source_of(p: pathlib.Path) -> pathlib.Path:
    """a __pycache__/X.cpython-NNN.pyc -> its X.py; any other path as it is"""
    if p.parent.name == "__pycache__" and p.suffix == ".pyc":
        return pathlib.Path(importlib.util.source_from_cache(str(p)))
    return p


def beside_package(touched: set[str], is_file: Callable[[pathlib.Path], bool] = pathlib.Path.is_file
                   ) -> dict[str, pathlib.Path]:
    """the files the build read under BESIDE -> their names in the zip (_root/..., which the worker and ISOLATED
    copy to the code's parent, where the tree has them); never a __pycache__ file: one stands for its source, the
    only file Python opens when an earlier run left the cache (1.1.1, 2026-12-19: the zip missed scripts/mt_slot.py)"""
    out = {}
    for p in (_source_of(pathlib.Path(t)) for t in touched):
        top = next((d for d in BESIDE if str(p).startswith(str(ROOT / d) + os.sep)), None)
        if top is not None and "__pycache__" not in p.parts and is_file(p):
            out["_root/" + p.relative_to(ROOT).as_posix()] = p
    return out


def traced_build(paths: dict[str, pathlib.Path], work: pathlib.Path) -> tuple[str, dict[str, bytes], bool]:
    """The browser's route here, in this process -> (sha256, the zip's files, reads the Monomachine OS?)"""
    for k in BUILD_ENV:
        os.environ.pop(k, None)
    touched: set[str] = set()

    def hook(ev: str, args: tuple) -> None:
        if ev == "open" and isinstance(args[0], str):
            touched.add(os.path.abspath(args[0]))
    sys.path[:0] = [str(SRC), str(ROOT / "tools" / "patcher"), str(ROOT / "scripts")]
    sys.addaudithook(hook)
    import dn2patch
    dn2patch.WORK = work
    sha = dn2patch.build(str(paths["dn2"]), str(paths["dt2"]), str(paths["md"]), str(work / "out.syx"),
                         mnm=str(paths["mnm"]) if "mnm" in paths else None, noboot=True)
    from dnfw.mnm import tables
    files = {pathlib.Path(m.__file__).resolve() for k, m in list(sys.modules.items())
             if k.split(".")[0] == "dnfw" and getattr(m, "__file__", None)}
    files |= {pathlib.Path(p) for p in touched if p.startswith(str(SRC / "dnfw")) and "__pycache__" not in pathlib.Path(p).parts}
    out = {str(f.relative_to(SRC)): f.read_bytes() for f in files}
    out |= {name: f.read_bytes() for name, f in beside_package(touched).items()}
    out["dn2patch.py"] = (ROOT / "tools" / "patcher" / "dn2patch.py").read_bytes()
    out["noboot.py"] = (ROOT / "scripts" / "noboot.py").read_bytes()
    return sha, out, tables.mnm_os_on()


ISOLATED = """
import sys, pathlib
run = sys.argv[1]
sys.path.insert(0, run + '/code')
import os, shutil
if os.path.isdir(run + '/code/_root'):
    shutil.copytree(run + '/code/_root', run, dirs_exist_ok=True)
import dn2patch
dn2patch.WORK = pathlib.Path(run + '/work')
mnm = sys.argv[5] if len(sys.argv) > 5 else None
print('SHA=' + dn2patch.build(sys.argv[2], sys.argv[3], sys.argv[4], run + '/out.syx', mnm=mnm, noboot=True))
"""


def isolated_rebuild(zbytes: bytes, mod_version: str, paths: dict[str, pathlib.Path], inputs: list[str]) -> str:
    """the zip's build, run as builder-worker.js runs it (the zip in RUN/code, VERSION in RUN, nothing
    from this repository, no build variable inherited) -> its sha256, or the error's last line"""
    env = {k: v for k, v in os.environ.items() if k not in BUILD_ENV}
    # v0.65.1 (upstream's packer, docs/design/system/packer.md): the planner as the browser runs it, apopt.wasm (here under node),
    # not the native library: the zip must rebuild the cleared file through the WebAssembly the page uses
    env["DNFW_APOPT"] = "node"
    with tempfile.TemporaryDirectory() as td:
        run = pathlib.Path(td)
        with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
            z.extractall(run / "code")
        (run / "VERSION").write_text(mod_version + "\n")
        args = [str(paths[k]) for k in inputs]
        r = subprocess.run([sys.executable, "-I", "-c", ISOLATED, str(run), *args], cwd=td, env=env,
                           capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("SHA="):
            return line[4:]
    text = (r.stdout + r.stderr).strip()
    return text.splitlines()[-1] if text else "no output"


def budgets(built: bytes) -> dict:
    """the file's measured room: the DSP upload (section 7 unpacked) and, Wishes being a Multitone guest from 1.1.0
    (the User, 2026-12-12), what binds it in a slot (dnfw.multitone.guestfit, stage 1's limits from the C headers):
    the MAIN OS unpacked (guest_image) and the ranges the installer stages (guest_ranges). usb, the 2 MiB USB upgrade
    buffer, binds a flashed OS only: kept as information (the page draws it only for a row without guest figures)."""
    sys.path.insert(0, str(SRC))
    from dnfw import safety
    from dnfw.firmware.load import load
    from dnfw.multitone import guestfit
    dsp = load(built).container.find(7)
    lim, fit = guestfit.limits(), guestfit.measure(built)
    return {"dsp_upload": {"used": len(dsp.unpack()), "limit": safety.SHARC_MAX_UNPACKED},
            "guest_image": {"used": fit.img_len, "limit": lim["MT1_IMG_MAX"]},
            "guest_ranges": {"used": fit.staged, "limit": lim["MT1_V2_ROOM"]},
            "usb": {"used": safety.usb_upgrade_bytes(built), "limit": safety.USB_UPGRADE_BUFFER}}


# the brick-risk steps (CLAUDE.md, ship_gate.py FIRST + BRICK_EMU): a --hidden-test record names each as passed
BRICK_RISK = ("preflight", "rammap", "code-fresh", "rebuild", "dsp-identity", "hwrules", "symbols", "coldfire",
              "overbridge", "boot", "machines", "engine", "fuzz")
TEST_SCOPE = "brick-risk"


def test_cleared(record: dict | None, sha: str) -> bool:
    """a --hidden-test record: scope brick-risk, clears SHA, and every brick-risk step is in it (passed)"""
    return (isinstance(record, dict) and record.get("scope") == TEST_SCOPE and cleared(record, sha)
            and all(k in record["gates"] for k in BRICK_RISK))


ROW_KEYS = ("release", "mod_version", "os", "file", "sha256", "gate", "zip", "zip_sha256", "inputs",
            "dn2_sha256", "budgets")


def build_from_tree(build: pathlib.Path) -> tuple[str, dict[str, bytes], bool] | None:
    """--from-tree: this tree's traced build, written to BUILD -> traced_build's result (None: Elektron's files missing)"""
    paths = stock_paths()
    missing = [k for k in ("dn2", "dt2", "md") if k not in paths or not paths[k].is_file()]
    if missing:
        print(f"missing Elektron files: {', '.join(missing)} (set DN2_OS112 and DN2_STOCK_DIR)")
        return None
    traced, packed, err = traced_with_lamps(paths, LAMP_SCRATCH, build)
    LAMPS_PACKED.update(packed=packed, err=err)
    return traced


# (2.0, the User 2026-12-20: "Installer step, all lamps") the release's lamps (scripts/wishes_lamps.py), packed in the
# traced build's process while its inputs stand, into LAMP_SCRATCH (main's own temporary folder)
LAMP_SCRATCH = pathlib.Path(tempfile.gettempdir())
LAMPS_PACKED: dict = {"packed": None, "err": "not packed"}


def traced_with_lamps(paths: dict[str, pathlib.Path], lamp_dir: pathlib.Path, build_out: pathlib.Path | None = None
                      ) -> tuple[tuple[str, dict[str, bytes], bool], dict[str, pathlib.Path] | None, str | None]:
    """traced_build, then (its work folder and environment still there) the release's lamps packed into LAMP_DIR ->
    (traced, {id: file} or None, why not)"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import wishes_lamps as WL
    with tempfile.TemporaryDirectory() as td:
        traced = traced_build(paths, pathlib.Path(td))
        if build_out is not None:
            build_out.write_bytes((pathlib.Path(td) / "out.syx").read_bytes())
        try:
            return traced, WL.pack_release(lamp_dir), None
        except WL.LampError as e:
            return traced, None, str(e)


def lamp_fields(rel: pathlib.Path, release: str, record: dict | None, loose: bool) -> dict | None:
    """the row's "lamp_abi" and "lamps" (scripts/wishes_lamps.py publish) -> the fields; {} with a warning when LOOSE
    (a local preview: --from-tree, --uncleared-test, --local-test) cannot have them; None (refused) otherwise"""
    import wishes_lamps as WL
    why = LAMPS_PACKED["err"]
    if LAMPS_PACKED["packed"] is not None:
        try:
            return WL.publish(LAMPS_PACKED["packed"], rel, release, record)
        except WL.LampError as e:
            why = str(e)
    if loose:
        print(f"WARNING: no lamps in this local bundle ({why}); the page installs none")
        return {}
    print(f"REFUSED: the release's lamps: {why}")
    return None


def main(argv: list[str]) -> int:
    """the bundle, with a temporary folder for the release's lamps until they are checked and copied"""
    global LAMP_SCRATCH
    with tempfile.TemporaryDirectory(prefix="wishes-lamps-") as td:
        LAMP_SCRATCH = pathlib.Path(td)
        return _main(argv)


def _main(argv: list[str]) -> int:
    from_tree = "--from-tree" in argv
    argv = [a for a in argv if a != "--from-tree"]
    local_sha = None
    if "--local-test" in argv:
        i = argv.index("--local-test")
        local_sha = argv[i + 1].lower() if i + 1 < len(argv) else ""
        if len(local_sha) != 64 or any(c not in "0123456789abcdef" for c in local_sha):
            print("--local-test needs the build's full 64-hex sha256")
            return 2
        argv = argv[:i] + argv[i + 2:]
    hidden = "--hidden-test" in argv
    test = "--uncleared-test" in argv or local_sha is not None
    args = [a for a in argv if a not in ("--uncleared-test", "--hidden-test")]
    if len(args) != 3:
        print(__doc__)
        return 2
    build, release, outdir = pathlib.Path(args[0]), args[1], pathlib.Path(args[2])
    traced = None
    if from_tree:
        if local_sha is not None or hidden or "--uncleared-test" in argv:
            print("--from-tree builds its own local test: no other test flag")
            return 2
        traced = build_from_tree(build)
        if traced is None:
            return 1
        local_sha, test = traced[0], True
    want = hashlib.sha256(build.read_bytes()).hexdigest()
    if local_sha is not None:
        if want != local_sha:
            print(f"REFUSED: {build.name} has sha256 {want}, not the {local_sha} named for the local test")
            return 1
        print(f"LOCAL TEST bundle: {build.name} sha256 {want}, "
              + ("built from this tree" if from_tree else "the coordinator's word that its brick-risk steps passed")
              + " (not a release clearing). Page honours it on localhost, --preview site only.")
    rec_path = pathlib.Path(str(build) + ".gate.json")
    record = json.loads(rec_path.read_text()) if rec_path.is_file() else None
    if hidden and not test_cleared(record, want):
        print(f"REFUSED: {build.name} ({want[:16]}...): --hidden-test needs {rec_path.name} with scope {TEST_SCOPE}, "
              f"this sha256 and every brick-risk step passed ({', '.join(BRICK_RISK)})")
        return 1
    if not hidden and record is not None and record.get("scope"):
        print(f"REFUSED: {rec_path.name} is a {record['scope']} record, not a release clearing (use --hidden-test)")
        return 1
    if not cleared(record, want) and not test:
        print(f"REFUSED: {build.name} ({want[:16]}...) has no gate record that clears it "
              f"({'no ' + rec_path.name if record is None else rec_path.name + ' does not clear this sha256'}). "
              "Run scripts/ship_gate.py on it first.")
        return 1
    paths = stock_paths()
    missing = [k for k in ("dn2", "dt2", "md") if k not in paths or not paths[k].is_file()]
    if missing:
        print(f"missing Elektron files: {', '.join(missing)} (set DN2_OS112 and DN2_STOCK_DIR)")
        return 1
    mod_version = (ROOT / "VERSION").read_text().strip()
    if traced is None:
        traced, packed, err = traced_with_lamps(paths, LAMP_SCRATCH)
        LAMPS_PACKED.update(packed=packed, err=err)
    got, files, reads_mnm = traced
    if got != want:
        print(f"the browser's route here gives {got}, not {build.name}'s {want}")
        return 1
    inputs = ["dn2", "dt2", "md"] + (["mnm"] if reads_mnm else [])
    if reads_mnm and "mnm" not in paths:
        print("this build reads the Monomachine OS: set DN2_STOCK_DIR to a folder with it")
        return 1
    zbytes = _zip(files)
    iso = "not checked (--from-tree)" if from_tree else isolated_rebuild(zbytes, mod_version, paths, inputs)
    if not from_tree and iso != want:
        print(f"the zip alone does not rebuild {build.name}: {iso}")
        return 1
    from dn2patch import unzip
    dn2_sha = hashlib.sha256(unzip(paths["dn2"].read_bytes(), (".syx",))).hexdigest()
    zsha = hashlib.sha256(zbytes).hexdigest()
    rel = outdir / f"v{release}"
    lamps = lamp_fields(rel, release, record, loose=test)
    if lamps is None:
        return 1
    rel.mkdir(parents=True, exist_ok=True)
    zname = f"code-{zsha[:12]}.zip"
    (rel / zname).write_bytes(zbytes)
    fname = f"DN2wishes_v{release}{'_TEST' if hidden else ''}.syx"
    gate = None
    if cleared(record, want):
        gate = f"v{release}/{fname}.gate.json"
        (outdir / gate).write_text(json.dumps(public_record(record), indent=1) + "\n")
    row = {"release": release, "mod_version": mod_version, "os": "1.12", "file": fname, "sha256": want,
           "gate": gate, "zip": f"v{release}/{zname}", "zip_sha256": zsha, "inputs": inputs,
           "dn2_sha256": dn2_sha, "budgets": budgets(build.read_bytes()), **lamps}
    if local_sha is not None and gate is None:
        row["local_test"] = {"brick_risk_sha256": want}
    if hidden:
        row["test"] = True
    man = outdir / ("wishes-test.json" if hidden else "wishes.json")
    rows = json.loads(man.read_text()) if man.is_file() else []
    rows = [row] + [r for r in rows if r.get("release") != release]
    man.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"{zname}: {len(files)} files, {len(zbytes):,} bytes; "
          + (f"the zip alone rebuilds {want[:16]}...; " if not from_tree else "zip-alone rebuild not checked (--from-tree); ")
          + f"inputs {', '.join(inputs)}")
    if gate is None:
        print("NOT CLEARED: no gate record clears this file. The page will offer no Save, and "
              "--check-site refuses this folder.")
    return 0


def _check_rows(outdir: pathlib.Path, rows: list, test: bool) -> list[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    import wishes_lamps as WL
    bad = []
    keys = set(ROW_KEYS) | ({"test"} if test else set())
    for row in rows:
        what = f"v{row.get('release') if isinstance(row, dict) else row}{' (test)' if test else ''}"
        if not isinstance(row, dict) or set(row) - WL.LAMP_KEYS != keys or (test and row["test"] is not True):
            bad.append(f"{what}: not one build in this bundle's format ({', '.join(sorted(keys))}; lamps, lamp_abi)")
            continue
        bad += WL.check_row(outdir, row)
        z = outdir / str(row["zip"])
        if not z.is_file() or hashlib.sha256(z.read_bytes()).hexdigest() != row["zip_sha256"]:
            bad.append(f"{what}: its zip is missing or not the one listed")
        rec = outdir / str(row["gate"]) if row["gate"] else None
        record = json.loads(rec.read_text()) if rec is not None and rec.is_file() else None
        sha = str(row["sha256"])
        if test and not test_cleared(record, sha):
            bad.append(f"{what}: no brick-risk record clears {sha[:16]}...")
        elif not test and (not cleared(record, sha) or record.get("scope")):
            bad.append(f"{what}: no gate record clears {sha[:16]}...")
    return bad + WL.check_builds([r for r in rows if isinstance(r, dict)])   # (2.1) a changed lamp raised its build


def check_site(outdir: pathlib.Path) -> int:
    """the Pages workflow's check: wishes.json is a list (an empty list is allowed: the builder then says
    "No release published yet"); every row listed is one build in this format, its zip is there with its
    sha256, and it has a published gate record that clears its sha256 (a release clearing: a brick-risk
    record never clears a release). wishes-test.json (--hidden-test), if there, the same with a brick-risk
    record. Any miss: exit 1, publish nothing."""
    man = outdir / "wishes.json"
    if not man.is_file():
        print(f"no {man}: nothing cleared to publish")
        return 1
    rows = json.loads(man.read_text())
    bad = [] if isinstance(rows, list) else ["wishes.json is not a list of releases"]
    rows = rows if isinstance(rows, list) else []
    if not rows and not bad:
        print("no release listed yet: the builder will say so")
    bad += _check_rows(outdir, rows, test=False)
    tman = outdir / "wishes-test.json"
    if tman.is_file():
        trows = json.loads(tman.read_text())
        if not isinstance(trows, list):
            bad.append("wishes-test.json is not a list")
        else:
            bad += _check_rows(outdir, trows, test=True)
    for b in bad:
        print("REFUSED: " + b)
    if not bad:
        print(f"{man}: every release listed is cleared and every zip is the one listed")
    return 1 if bad else 0
