"""Make the Machinedrum golden vectors (test/data/md_golden) from UPSTREAM's port.

The vectors test_md.py and test_perc_live.py hold our Machinedrum machines to were first
recorded from DSP2's own code in a DSP56300 emulator; those files are lost (2026-12-02). This
script makes new ones from upstream's port (De-Pattern/dn2mk2-firmware, `src/dnfw/md`) in run
mode, with its "bit for bit" switches on (trx2.EXACT, trx2.WMUL_EXACT, efm.EXACT: the
Machinedrum's 56300 arithmetic as v0.17..v0.71 held it to the emulator's output). They prove
that our port has not drifted from upstream's validated one; they do not prove it against
the Machinedrum itself (docs/design/md-mnm/md.md).

    MD_OS_BIN=PATH python3 scripts/make_md_golden.py [--ref v0.80] [--out test/data/md_golden]
                                                     [--jobs 4] [--tree CHECKOUT] [NAMES...]

Without --tree, a detached worktree of REF is made under worktrees/ and removed at the end.
MD_OS_BIN is the owner's Machinedrum OS 1.63 file (the port reads its tables from it; never
in this repository). Each machine is one gzipped JSON file (`TRXBD.json.gz`):
{"machine", "source": {...}, "cases": [{"name", "nblocks", "events": [[block, [8 inputs],
trig], ...], "outz"}]}, `outz` = base64(zlib(int32 LE, the output in 2^-23 units, 32 samples
a 44.1 kHz block)); dnfw.md.bench.golden() reads it. The cases are defined here (CASES),
deterministic: same ref + same OS file = same files.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import os
import pathlib
import random
import subprocess
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
UPSTREAM = "De-Pattern/dn2mk2-firmware"
SWITCHES = {"trx2.EXACT": True, "trx2.WMUL_EXACT": True, "efm.EXACT": True}
SEED = 20261202


def knobs_to_inputs(knobs) -> list[int]:
    """eight knobs 0..127 -> the eight 14-bit inputs the host scales (knob << 7)"""
    return [int(k) << 7 for k in knobs]


def cases_for(name: str, defaults) -> list[dict]:
    """Every case for machine NAME: [{"name", "nblocks", "events": [[block, inputs, trig]]}].
    The first is 'default' (test_perc_live reads it); PI-ML's 'second_hit' is the default note twice."""
    d = list(defaults)
    rnd = random.Random(f"{SEED}-{name}")
    out = [{"name": "default", "nblocks": 256, "events": [[0, knobs_to_inputs(d), True]]},
           {"name": "second_hit", "nblocks": 128,
            "events": [[0, knobs_to_inputs(d), True], [48, knobs_to_inputs(d), True]]}]
    for k in range(8):
        for v, tag in ((0, "min"), (127, "max")):
            kn = list(d)
            kn[k] = v
            out.append({"name": f"knob{k + 1}_{tag}", "nblocks": 48, "events": [[0, knobs_to_inputs(kn), True]]})
    motion = [[0, knobs_to_inputs(d), True]]
    for blk in (12, 24, 36, 48, 60):                 # knobs turned mid-note, no new note
        kn = list(d)
        for k in rnd.sample(range(8), 3):
            kn[k] = rnd.randrange(128)
        motion.append([blk, knobs_to_inputs(kn), False])
    out.append({"name": "motion", "nblocks": 96, "events": motion})
    for r in range(3):                               # random knobs, a second note with others
        a = [rnd.randrange(128) for _ in range(8)]
        b = [rnd.randrange(128) for _ in range(8)]
        out.append({"name": f"random{r + 1}", "nblocks": 96,
                    "events": [[0, knobs_to_inputs(a), True], [40, knobs_to_inputs(b), True]]})
    out.append({"name": "retrig", "nblocks": 64,
                "events": [[blk, knobs_to_inputs(d), True] for blk in range(0, 64, 6)]})
    return out


def _pack(samples: list[float]) -> tuple[str, float]:
    """-> (outz, the largest rounding error): each sample to the nearest 2^-23"""
    import struct
    ints, worst = [], 0.0
    for x in samples:
        i = max(-2 ** 31, min(2 ** 31 - 1, round(x * 2.0 ** 23)))
        worst = max(worst, abs(x - i * 2.0 ** -23))
        ints.append(i)
    raw = struct.pack(f"<{len(ints)}i", *ints)
    return base64.b64encode(zlib.compress(raw, 9)).decode("ascii"), worst


def worker(tree: pathlib.Path, out: pathlib.Path, names: list[str], source: dict) -> None:
    """Runs upstream's port (TREE/src, never ours) for NAMES and writes their files."""
    sys.path.insert(0, str(tree / "src"))
    import dnfw                                       # upstream's, from TREE
    if pathlib.Path(dnfw.__file__).resolve().parents[1] != (tree / "src").resolve():
        raise SystemExit(f"dnfw imported from {dnfw.__file__}, not from {tree}")
    from dnfw.md import bench as B, efm, machines as MM, rom, trx2
    if not rom.available():
        raise SystemExit("MD_OS_BIN (the Machinedrum OS 1.63 file) is needed: its tables")
    for key, val in SWITCHES.items():
        mod, attr = key.split(".")
        mod = {"trx2": trx2, "efm": efm}[mod]
        if not hasattr(mod, attr):
            raise SystemExit(f"{key} does not exist at this ref")
        setattr(mod, attr, val)
    for name in names:
        M = MM.BY_NAME[name]
        cases, worst = [], 0.0
        for case in cases_for(name, MM.DEFAULTS[name]):
            ours, _ = B.run_case(M, {**case, "out": ""})
            z, w = _pack(ours)
            worst = max(worst, w)
            cases.append({**case, "outz": z})
        doc = {"machine": name, "source": {**source, "max_rounding": worst}, "cases": cases}
        path = out / f"{name.replace('-', '')}.json.gz"
        path.write_bytes(gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), 9, mtime=0))
        print(f"{name}: {len(cases)} cases, {path.stat().st_size} bytes, rounding {worst:.2e}", flush=True)


def _names(tree: pathlib.Path) -> list[str]:
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from dnfw.md import machines as MM; "
            "print(' '.join(MM.NAMES))")
    return subprocess.run([sys.executable, "-I", "-c", code, str(tree / "src")], check=True,
                          capture_output=True, text=True).stdout.split()


def _run(tree: pathlib.Path, ref: str, out: pathlib.Path, jobs: int, want: list[str]) -> None:
    commit = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"], check=True,
                            capture_output=True, text=True).stdout.strip()
    os_bin = pathlib.Path(os.environ.get("MD_OS_BIN", str(ROOT.parent / "md163" / "md_uw_os1.63.bin")))
    if not os_bin.is_file():
        raise SystemExit("MD_OS_BIN (the Machinedrum OS 1.63 file) is needed: its tables")
    source = {"upstream": UPSTREAM, "ref": ref, "commit": commit, "switches": SWITCHES,
              "md_os_sha256": hashlib.sha256(os_bin.read_bytes()).hexdigest(),
              "generator": "scripts/make_md_golden.py"}
    names = want or _names(tree)
    out.mkdir(parents=True, exist_ok=True)
    groups = [names[k::jobs] for k in range(jobs) if names[k::jobs]]
    procs = [subprocess.Popen(["nice", "-n", "19", sys.executable, "-I", __file__, "--worker",
                               "--tree", str(tree), "--out", str(out), "--source", json.dumps(source), *g])
             for g in groups]
    bad = [p.args for p in procs if p.wait() != 0]
    if bad:
        raise SystemExit(f"{len(bad)} worker(s) failed")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default="v0.80", help="upstream tag or commit (default v0.80)")
    ap.add_argument("--out", default=str(ROOT / "test" / "data" / "md_golden"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--tree", help="an existing checkout of REF (else a temporary worktree)")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--source", help=argparse.SUPPRESS)
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if a.worker:
        worker(pathlib.Path(a.tree), out, a.names, json.loads(a.source))
        return
    if a.tree:
        _run(pathlib.Path(a.tree), a.ref, out, a.jobs, a.names)
        return
    tree = ROOT / "worktrees" / f"md-golden-src-{os.getpid()}"
    subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--detach", str(tree), a.ref], check=True)
    try:
        _run(tree, a.ref, out, a.jobs, a.names)
    finally:
        subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(tree)], check=True)


if __name__ == "__main__":
    main()
