"""The build's own UI snapshot for the gate's emulator steps (2026-12-25, FIX21).

`ui800M-v014.snap` is not a fixed input: it is THIS build booted from stock's `boot400M.snap` and saved at the UI
(scripts/emu_install_snapshot.py --save-at 800000000), because some views are built once, early, from the build's own
lists (MACHINE SEL's rows: docs/design/machines/machine-list.md). Beside it, `ui800M-v014.snap.section_3_MAIN_OS.bin`
holds the section 3 it was booted from.

The trap (2026-12-25): a snapshot of another build, left in the folder from an earlier run (a 12-02 one), was used as is.
Its stock copy of the MACHINE SEL list had 23 rows where this build's msel_list has 24, so YES picked another row than
the one drawn and voices1 failed on a correct build. Nothing checked that the snapshot was the build's.

`ensure` makes that check: the saved section 3 must be byte for byte the build's, else (or when either file is missing)
the snapshot is made again from the build, under a lock (gate_parallel runs steps side by side on one snapshot folder),
written to a temporary name and moved into place, the section 3 last, so a half-made one never matches.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
SAVE_AT = 800_000_000                       # sandbox_crash_run.snap_cmd's, the snapshot's name says it
BOOT = "boot400M.snap"                      # stock 1.12's early snapshot, beside it


def section3_path(snap: pathlib.Path) -> pathlib.Path:
    return snap.with_name(snap.name + ".section_3_MAIN_OS.bin")


def matches(snap: pathlib.Path, sec3: bytes) -> bool:
    """SNAP is a snapshot of the build whose section 3 is SEC3"""
    saved = section3_path(snap)
    return snap.is_file() and saved.is_file() and saved.read_bytes() == sec3


@contextlib.contextmanager
def _locked(folder: pathlib.Path):
    with open(folder / ".ui800M-v014.lock", "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def ensure(snap: pathlib.Path, bdir: pathlib.Path, stock_sec3: pathlib.Path, log: pathlib.Path,
           python: str = sys.executable) -> tuple[bool, str]:
    """SNAP made the build's own (BDIR holds the build's section_3_MAIN_OS.bin; STOCK_SEC3 stock's): (ok, what was done)"""
    sec3 = (bdir / "section_3_MAIN_OS.bin").read_bytes()
    snap.parent.mkdir(parents=True, exist_ok=True)
    with _locked(snap.parent):
        if matches(snap, sec3):
            return True, f"{snap.name}: the build's own (its saved section 3 is the build's)"
        why = ("missing" if not snap.is_file() or not section3_path(snap).is_file()
               else "another build's (its saved section 3 differs from this build's)")
        boot = snap.parent / BOOT
        if not boot.is_file():
            return False, f"{snap.name} is {why} and cannot be made: no {boot}"
        tmp = snap.with_name(f".{snap.name}.{os.getpid()}.tmp.snap")
        cmd = [python, "-u", str(HERE / "emu_install_snapshot.py"), "--build", str(bdir), "--stock", str(stock_sec3),
               "--snapshot", str(boot), "--save-at", str(SAVE_AT), "--out", str(tmp)]
        print(f"  {snap.name} is {why}: made again from this build", flush=True)
        print(f"  $ {' '.join(cmd)}", flush=True)
        t = time.time()
        with open(log, "w") as out:
            rc = subprocess.run(cmd, cwd=HERE.parent, stdout=out, stderr=subprocess.STDOUT,
                                env={**os.environ, "DT2_MAIN_IMG": str(stock_sec3)}).returncode
        if rc != 0 or not tmp.is_file():
            tmp.unlink(missing_ok=True)
            return False, f"{snap.name} is {why}; making it again failed (rc {rc}, log {log})"
        saved = section3_path(snap)
        saved.unlink(missing_ok=True)       # (no match while the two are swapped)
        os.replace(tmp, snap)
        tmp3 = saved.with_name(f".{saved.name}.{os.getpid()}.tmp")
        tmp3.write_bytes(sec3)
        os.replace(tmp3, saved)
        print(f"    made in {time.time() - t:.0f} s, log {log}", flush=True)
        return True, f"{snap.name}: was {why}, made again from this build"
