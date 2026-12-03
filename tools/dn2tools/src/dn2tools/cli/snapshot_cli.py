"""dn2test snapshot: everything we can learn about a DN2's state in one command (docs/guides/tools/snapshot.md).

    dn2test snapshot [--out DIR] [--only a,b] [--profile SECONDS] [--ours waverider_code.json|DIR ...]
    dn2test snapshot --diff A.json B.json
    dn2test snapshot --watch SECONDS [--for TOTAL_S] [--out DIR]      one snapshot every N seconds into DIR
    dn2test snapshot --list                                           the collectors

Writes snapshot.json (all collectors, timestamps, tool version, anomalies) and snapshot.txt (short summary, anomalies
first). Read only (the protocol's read-only set); --profile adds a CPU profile (PROFILE). Works with --sim.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import time

from .. import snapshot as SN
from ..channel import TestChannel
from ..snapenv import build_env
from ..unit import NoTestChannel, StatusError
from .common import add_target_args, open_unit


def write(snap: dict, out: pathlib.Path, stem: str = "snapshot") -> tuple[pathlib.Path, pathlib.Path]:
    out.mkdir(parents=True, exist_ok=True)
    j, t = out / f"{stem}.json", out / f"{stem}.txt"
    j.write_text(json.dumps(snap, indent=1, default=str))
    t.write_text(SN.summary_text(snap))
    return j, t


def watch(env, a, out: pathlib.Path, target: str, only: list[str] | None) -> int:
    """a snapshot every a.watch seconds (the unit's clock) until --for seconds or Ctrl-C; one line each"""
    u = env.ch.unit
    t_end = None if a.duration is None else u.clock() + a.duration
    n = 0
    try:
        while t_end is None or u.clock() < t_end:
            snap = SN.take(env, only, a.bb_wait, target)
            n += 1
            write(snap, out, f"snapshot_{time.strftime('%Y%m%d_%H%M%S')}_{n:04d}")
            worst = snap["anomalies"][0]["message"] if snap["anomalies"] else "no anomalies"
            print(f"[{n}] {snap['time']}  {len(snap['anomalies'])} anomaly(ies): {worst}", flush=True)
            u.wait(a.watch)
    except KeyboardInterrupt:
        pass
    print(f"{n} snapshot(s) in {out}/")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="dn2test snapshot", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_target_args(ap)
    ap.add_argument("--out", default="snapshot")
    ap.add_argument("--only", default="", help="comma separated collector names")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--diff", nargs=2, metavar=("A.json", "B.json"))
    ap.add_argument("--watch", type=float, default=None, metavar="SECONDS")
    ap.add_argument("--for", dest="duration", type=float, default=None, metavar="TOTAL_S")
    ap.add_argument("--profile", type=float, default=0.0, metavar="SECONDS")
    ap.add_argument("--ours", action="append", default=[], help="a waverider_code.json or a folder (repeatable)")
    ap.add_argument("--layout", default=None, help="a waverider_code.json used as given (not checked against the unit)")
    ap.add_argument("--layouts", default=None, help="more named layouts (layouts.py)")
    ap.add_argument("--regions", default=None, help="more PEEK regions (data/snapshot_regions.json's shape)")
    ap.add_argument("--bb-wait", type=float, default=5.0, help="black box waits older than this many seconds are anomalies")
    a = ap.parse_args(argv)
    if a.list:
        for c in SN.COLLECTORS:
            print(f"{c.name:13s} needs {c.needs or '-':8s} {c.about}")
        return 0
    if a.diff:
        ch = SN.diff(*(json.loads(pathlib.Path(p).read_text()) for p in a.diff))
        print(SN.diff_text(ch), end="")
        return 0
    only = [n for n in a.only.split(",") if n] or None
    bad = [n for n in (only or []) if n not in SN.names()]
    if bad:
        print(f"no collector {', '.join(bad)} (have: {', '.join(SN.names())})")
        return 2
    unit = open_unit(a)
    ch = TestChannel(unit)
    out = pathlib.Path(a.out)
    try:
        env = build_env(ch, [pathlib.Path(h) for h in a.ours] or None, a.layout, a.layouts, a.regions, a.profile)
        target = "simulator" if a.sim else getattr(unit, "name", a.port)
        if a.watch:
            return watch(env, a, out, target, only)
        snap = SN.take(env, only, a.bb_wait, target)
    except (NoTestChannel, StatusError, TimeoutError) as e:
        print(e)
        return 1
    finally:
        unit.close()
    j, t = write(snap, out)
    print(SN.summary_text(snap) + f"files: {j}, {t}")
    return 0
