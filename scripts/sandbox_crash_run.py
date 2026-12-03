#!/usr/bin/env python3
"""The crash tests (the brick-risk steps, CLAUDE.md rule 2) side by side on a Linux server: the server's half of
scripts/sandbox_crash.sh (2026-11-25). Runs ON the server, with its own python3 (standard library only).

    sandbox_crash_run.py RUN [--units a,b,...] [--mem-gb G] [--cpus N] [--safeboot-jobs N]

RUN holds tree/ (the tree, as on the Mac), build.syx, snap/ (stock 1.12's boot400M.snap and ui1200M.snap; the
build's own ui800M-v014.snap is made here first unless it is there already). Each unit is ONE `ship_gate.py --only
STEPS` in its own copy of the tree (RUN/copies/UNIT, mounted at the tree's path, so its reuse records name the
tree's files) in its own capped container (scripts/sandbox_bench.sh: `docker run --cpus --memory` inside
`systemd-run --user --scope -p MemoryMax`, nice 19). Nothing is judged here: each unit's verdict is ship_gate's own
(its exit status and its [PASS]/[FAIL] lines), and this is never a gate pass (--only never is).

Budget: the units' memory caps together stay under G GiB (default, measured every 30 s: half of what would be
available without this bench's runs, less the caps of its other runs on the server: another crash run, a measuring
run, any container named gf-*), and their CPUs under N (default: half of the CPUs the load leaves free at the start). A unit's
cap is 2 x its measured peak (UNITS, measured on this server). A minute after each start, and every 30 s, if the
load passes the server's CPU count or the memory available falls under 15 % of the total, the unit started last is
stopped (`systemctl --user stop` of its own scope, never a kill by pattern) and queued again.

Writes RUN/results.tsv (unit, rc, seconds, container peak GiB, verdict), RUN/logs/UNIT.log, and each unit's
ship_gate logs and reuse records under RUN/kept/UNIT/. Prints one line per unit, then CRASH_STEPS PASS or FAIL.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
STOCK = "/scratch/os112/dl/Digitone_II_OS1.12.syx"
SN = "/root/dn2-snapshots/Digitone_II_OS1.11"
PREFLIGHT = "preflight,code-fresh,rebuild,dsp-identity,hwrules,symbols,coldfire,overbridge,safeboot-table"
# unit -> (ship_gate steps, needs the build's own snapshot, measured seconds and container peak GiB on the server,
# CPUs). The peaks and times: 2026-11-25 on the server, v0.72.1-vb2 (7af7c25d), the whole crash run at once (wall
# 1336 s), each unit in its own container (cgroup memory.peak in GiB, page cache included). safeboot: its 13 parts side by side (--safeboot-jobs), the parts'
# measured peaks (gate_times.json "parts") at once kept under its peak here (ship_gate --mem-gb), its cap twice that.
UNITS = {
    "preflight": (PREFLIGHT, False, 110, 0.55, 1),
    "rammap": ("rammap", False, 15, 0.15, 1),
    "linkfast": ("linkfast", False, 145, 0.36, 1),
    "boot": ("boot", False, 70, 0.46, 1),
    "bootpoison": ("bootpoison", False, 70, 0.46, 1),   # 2026-12-02 brick-risk (the User); time/peak taken from boot, not measured here
    "machines": ("machines", False, 240, 3.18, 1),
    "engine": ("engine", False, 45, 0.31, 1),
    "safeboot": ("safeboot", False, 1330, 5.40, 13),
    "fuzz": ("fuzz", True, 1129, 2.49, 1),
    "paravoice": ("paravoice", True, 25, 1.96, 1),
    "dronehold": ("dronehold", True, 25, 1.96, 1),
    "drumamp": ("drumamp", True, 35, 1.96, 1),
}
# Other steps that need the build's own snapshot (2026-11-26, the v0.75 merge: ship_gate reads it from a fixed path,
# which only this runner mounts), run only when named in --units, never by default: not crash steps. Times and peaks
# from gate_times.json (the Mac's; f2seq's peak measured on this server with the build's own snapshot, 3.19 GiB), the times x 2 for this server.
EXTRA = {
    "slides": ("slides", True, 132, 4.5, 1),
    "f2seq": ("f2seq", True, 272, 3.2, 1),
    # erase: on the stock-booted ui1200M (ship_gate.py, claude/mt-main), measured here 2026-11-26 on fae57a98 with the
    # snapshot machines collected (emulib/machine.py): 3.20 GiB, 1,143 s (10.04 GiB before, killed at a 9 GiB cap first)
    "erase": ("erase", False, 1143, 3.20, 1),
    # the Multitone merge's own steps (claude/mt-main): measured here 2026-11-26 for the guest fae57a98, each in its own
    # container (this script's run 20261126-112411): seconds, cgroup memory.peak GiB
    "wsguard": ("wsguard", False, 395, 3.06, 1),
    "slotchk": ("slotchk", False, 48, 3.17, 1),
    "jump": ("jump", False, 2168, 1.97, 1),
    "livectl": ("livectl", False, 3813, 1.97, 1),
    "saver": ("saver", True, 130, 2.03, 1),
    "usbstall": ("usbstall", True, 77, 2.04, 1),
    # FX page 1 custom FX (claude/fx1-swap): a UI step like drumamp; time/peak from gate_times.json (600 s, 4.5 GiB)
    "fx1swap": ("fx1swap", True, 600, 4.5, 1),
    # the lists in two columns at stock's SETTINGS rate (claude/lists2col): its own step and the list steps it touches,
    # times and peaks from gate_times.json (lists: 2026-11-30 on the Mac, 8 s and 2.0 GiB against the stock snapshot)
    "lists": ("lists", True, 120, 4.5, 1),
    # the page dots (claude/uipages, 2026-12-01): one lit, the page's; on the Mac 2.0 GiB, ~60 s
    "pagedots": ("pagedots", True, 120, 4.5, 1),
    "msel": ("msel", True, 600, 4.5, 1),
    "insel": ("insel", True, 600, 4.5, 1),
    "livesel": ("livesel", True, 900, 4.5, 1),
    "f2page": ("f2page", True, 900, 4.5, 1),
    # MACROS (claude/macros, 2026-12-01): a UI step like f2page (26 s and 2.0 GiB on the Mac)
    "macros": ("macros", True, 300, 4.5, 1),
    "colsw": ("colsw", True, 600, 4.5, 1),
    # the keys of our pages (claude/uikeys, 2026-12-01): the steps it touches; times x 2 and peaks from gate_times.json
    # (matrix 553 s, 17.1 GB; destpop 250 s, setuprows 300 s, 6.5 GB; meter 20 s), the new or unlisted ones 600 s, 4.5 GB
    "matrix": ("matrix", True, 1106, 17.1, 1),
    "destpop": ("destpop", True, 500, 6.5, 1),
    "setuprows": ("setuprows", True, 600, 6.5, 1),
    "meter": ("meter", True, 40, 4.5, 1),
    "longkeys": ("longkeys", True, 600, 4.5, 1),
    "noexits": ("noexits", True, 600, 4.5, 1),
    # CUE to USB and the play mode dim on PTN / SONG (claude/modeled, 2026-12-02): on the stock-booted ui1200M (two
    # Rigs one after the other in emu_modeled.py); not measured here yet: 1200 s, 4.5 GiB
    "cue": ("cue", False, 1200, 4.5, 1),
    # (2026-12-02, sram-p0) the modulation step (gate_times.json: 191 s, 13.2 GB on the Mac) and the SRAM pool step
    # (boot, a 16-step UI fuzz at the interrupt's rate and three matrix scenarios under the SRAM watch: the matrix's peak)
    "modulation": ("modulation", True, 400, 13.2, 1),
    "srampool": ("srampool", True, 2400, 17.1, 1),
}
KNOWN = {**UNITS, **EXTRA}
SNAP_UNIT = ("snapshot", 116, 1.82, 1)


def mem_info() -> tuple[float, float]:
    """(MemAvailable, MemTotal) in GiB"""
    v = {}
    for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
        k, rest = line.split(":", 1)
        v[k] = int(rest.split()[0]) / 2 ** 20
    return v["MemAvailable"], v["MemTotal"]


def load1() -> float:
    return float(pathlib.Path("/proc/loadavg").read_text().split()[0])


def ncpu() -> int:
    """the server's CPU limit (os.cpu_count() and /proc/cpuinfo say it; nproc and affinity do not)"""
    return os.cpu_count() or 1


UNITS_GIB = {"b": 2 ** -30, "kib": 2 ** -20, "mib": 2 ** -10, "gib": 1, "tib": 2 ** 10, "kb": 1e3 / 2 ** 30,
             "mb": 1e6 / 2 ** 30, "gb": 1e9 / 2 ** 30}


def bench_containers(tag: str) -> tuple[float, float]:
    """this bench's containers on the server (named gf-*): (their memory in use now, every one of them, GiB; the caps
    of those that are not this run's, GiB). Another crash run, or a measuring run, counts against our budget"""
    names = subprocess.run(["docker", "ps", "--filter", "name=^gf-", "--format", "{{.Names}}"], capture_output=True,
                           text=True, check=False).stdout.split()
    if not names:
        return 0.0, 0.0
    used = caps = 0.0
    stats = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.Name}}\t{{.MemUsage}}", *names],
                           capture_output=True, text=True, check=False).stdout
    for line in stats.splitlines():
        name, _, usage = line.partition("\t")
        m = re.match(r"\s*([\d.]+)\s*([A-Za-z]+)\s*/\s*([\d.]+)\s*([A-Za-z]+)", usage)
        if not m:
            continue
        used += float(m.group(1)) * UNITS_GIB.get(m.group(2).lower(), 1)
        if not name.startswith(f"gf-{tag}-"):
            caps += float(m.group(3)) * UNITS_GIB.get(m.group(4).lower(), 1)
    return used, caps


class Unit:
    def __init__(self, name: str, cmd: str, expect: float, peak: float, cpus: int, needs_snap: bool):
        self.name, self.cmd, self.expect, self.peak, self.cpus = name, cmd, expect, peak, cpus
        self.needs_snap = needs_snap
        self.cap = max(1, round(2 * peak + 0.49))           # GiB: 2 x the measured peak
        self.proc: subprocess.Popen | None = None
        self.start = 0.0
        self.rc: int | None = None
        self.scope = ""


def gate_cmd(steps: str, jobs: int, mem: float, split: bool = True) -> str:
    extra = f" --jobs {jobs} --mem-gb {mem:g}" if steps == "safeboot" and jobs > 1 and split else ""
    return (f"python scripts/ship_gate.py {STOCK} /gf/build.syx --venv $(command -v python) --only '{steps}'"
            + extra)


def snap_cmd() -> str:
    main = "/scratch/sec112/section_3_MAIN_OS.bin"
    return (f"python scripts/export_sections_for_digikit.py /gf/build.syx -o {SN}/sec"
            f" && DT2_MAIN_IMG={main} python -u scripts/emu_install_snapshot.py --build {SN}/sec --stock {main}"
            f" --snapshot {SN}/boot400M.snap --save-at 800000000 --out {SN}/ui800M-v014.snap"
            f" && cp {SN}/sec/section_3_MAIN_OS.bin {SN}/ui800M-v014.snap.section_3_MAIN_OS.bin && rm -r {SN}/sec")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=pathlib.Path)
    p.add_argument("--units", default=",".join(UNITS), help="the units to run (default: every crash step; EXTRA ones only by name)")
    p.add_argument("--mem-gb", type=float, default=0.0, help="our caps together (default: half of MemAvailable)")
    p.add_argument("--cpus", type=int, default=0, help="our CPUs together (default: half of the free CPUs)")
    p.add_argument("--safeboot-jobs", type=int, default=13, help="safeboot's parts side by side")
    a = p.parse_args()
    run = a.run.resolve()
    tag = re.sub(r"[^A-Za-z0-9_-]", "-", run.name)[:40]
    for d in ("logs", "copies", "kept"):
        (run / d).mkdir(exist_ok=True)
    avail, total = mem_info()
    used_bench, others = bench_containers(tag)

    def mem_room(avail: float, used_bench: float, others: float) -> float:
        """our caps together: half of what would be available without this bench's runs, less the other runs' caps"""
        return a.mem_gb or max(0.0, (avail + used_bench) / 2 - others)

    mem_budget = mem_room(avail, used_bench, others)
    cpu_budget = a.cpus or max(1, int((ncpu() - load1()) / 2))
    say(f"server: load {load1():.1f}/{ncpu()}, {avail:.0f} of {total:.0f} GiB available"
        + (f", other runs of this bench capped at {others:.0f} GiB" if others else "")
        + f"; budget {mem_budget:.0f} GiB of caps, {cpu_budget} CPUs")

    wanted = [u.strip() for u in a.units.split(",") if u.strip()]
    unknown = [u for u in wanted if u not in KNOWN]
    if unknown:
        raise SystemExit(f"no unit {unknown} (known: {', '.join(KNOWN)})")
    sb_jobs = max(1, min(a.safeboot_jobs, cpu_budget))
    pending: list[Unit] = []
    have_snap = (run / "snap" / "ui800M-v014.snap").is_file()
    if not have_snap and any(KNOWN[u][1] for u in wanted):
        name, expect, peak, cpus = SNAP_UNIT
        pending.append(Unit(name, snap_cmd(), expect, peak, cpus, False))
    for u in wanted:
        steps, needs, expect, peak, cpus = KNOWN[u]
        if u == "safeboot":
            cpus = sb_jobs
        pending.append(Unit(u, "", expect, peak, cpus, needs))
    # a tree whose ship_gate.py runs safeboot in one process (before 2026-11-25): its parts one after another, about
    # 6,300 s here (5,876 s for emu_safeboot.py in one process on vb2), its peak the STOP harness's (5.7 GB)
    split = "SAFEBOOT_PARTS" in (run / "tree" / "scripts" / "ship_gate.py").read_text()
    for u in pending:
        if u.name == "safeboot" and not split:
            u.cpus, u.expect = 1, 6300
            say("this tree's ship_gate.py runs safeboot's parts in one process: about 1 h 45 here")
        if u.name != "snapshot":
            u.cmd = gate_cmd(KNOWN[u.name][0], sb_jobs, u.peak, split)
    too_big = [u.name for u in pending if u.cap > (a.mem_gb or total / 2) or u.cpus > cpu_budget]
    if too_big:
        say(f"no room on the server for {', '.join(too_big)} ({total / 2:.0f} GiB at most, {cpu_budget} CPUs): "
            "nothing started")
        return 2
    if mem_budget < min(u.cap for u in pending):
        say(f"waiting for room: other runs of this bench hold {others:.0f} GiB of caps")
    pending.sort(key=lambda u: (u.name != "snapshot", -u.expect))     # the snapshot first, then longest first
    running: list[Unit] = []
    done: list[Unit] = []
    results = run / "results.tsv"
    results.write_text("unit\trc\tseconds\tpeak_gib\tverdict\n")
    t0 = time.time()
    last_check = 0.0

    while pending or running:
        for u in list(running):
            if u.proc.poll() is None:
                continue
            running.remove(u)
            u.rc = u.proc.returncode
            done.append(u)
            finish(run, u)
            if u.name == "snapshot" and u.rc != 0:
                for q in [q for q in pending if q.needs_snap]:
                    pending.remove(q)
                    q.rc = 97
                    done.append(q)
                    report(run, q, 0, "?", "NOT RUN: the build's snapshot failed")
        now = time.time()
        if now - last_check >= 30:
            last_check = now
            avail, total = mem_info()
            used_bench, others = bench_containers(tag)
            mem_budget = mem_room(avail, used_bench, others)
        if running and now - last_check < 1:
            newest = max(running, key=lambda u: u.start)
            if now - newest.start >= 60 and (load1() > ncpu() or avail < 0.15 * total):
                say(f"server too busy (load {load1():.1f}/{ncpu()}, {avail:.0f} of {total:.0f} GiB available): "
                    f"stopping our newest unit {newest.name} ({newest.scope}); it will start again")
                subprocess.run(["systemctl", "--user", "stop", newest.scope + ".scope"], check=False)
                newest.proc.wait()
                running.remove(newest)
                pending.insert(0, newest)
                time.sleep(60)
                continue
        snap_ok = (run / "snap" / "ui800M-v014.snap.section_3_MAIN_OS.bin").is_file() and not any(
            u.name == "snapshot" for u in running + pending)
        used_mem = sum(u.cap for u in running)
        used_cpu = sum(u.cpus for u in running)
        for u in list(pending):
            if u.needs_snap and not snap_ok:
                continue
            if used_mem + u.cap > mem_budget or used_cpu + u.cpus > cpu_budget:
                continue
            start(run, u, tag)
            pending.remove(u)
            running.append(u)
            used_mem += u.cap
            used_cpu += u.cpus
        time.sleep(5)

    wall = round(time.time() - t0)
    bad = [u for u in done if u.rc != 0]
    say(f"wall {wall} s; " + ("every unit passed" if not bad else "FAILED: " + ", ".join(u.name for u in bad)))
    print(f"CRASH_STEPS {'PASS' if not bad else 'FAIL'} wall={wall}s", flush=True)
    return 0 if not bad else 1


def say(msg: str) -> None:
    print(f"[sandbox_crash {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def start(run: pathlib.Path, u: Unit, tag: str) -> None:
    copy = run / "copies" / u.name
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(run / "tree", copy, symlinks=True)
    (copy / "out").mkdir(exist_ok=True)         # ship_gate's work folder (its logs) goes there, not in TMPDIR
    u.scope = f"gf-{tag}-{u.name}"[:60]
    log = open(run / "logs" / f"{u.name}.log", "w")
    u.proc = subprocess.Popen(["bash", str(HERE / "sandbox_bench.sh"), u.scope, str(u.cpus), str(u.cap), str(copy),
                               str(run), u.cmd], stdout=log, stderr=subprocess.STDOUT)
    u.start = time.time()
    avail, total = mem_info()
    say(f"start {u.name}: {u.cpus} CPU(s), cap {u.cap} GiB (2 x {u.peak:g}); load {load1():.1f}, "
        f"{avail:.0f} GiB available")


def finish(run: pathlib.Path, u: Unit) -> None:
    secs = round(time.time() - u.start)
    text = (run / "logs" / f"{u.name}.log").read_text(errors="replace")
    m = re.search(r"CONTAINER_MEM_PEAK (\d+)", text)
    peak = f"{int(m.group(1)) / 2 ** 30:.2f}" if m else "?"
    lines = [ln for ln in text.splitlines() if ln.startswith(("[PASS]", "[FAIL]", "[KNOWN ISSUE]"))]
    if u.name == "snapshot":
        verdict = "made" if u.rc == 0 and "Traceback" not in text else "FAILED"
    elif u.rc == 0 and lines and not [ln for ln in lines if ln.startswith("[FAIL]")]:
        verdict = f"PASS ({len(lines)} checks)"
    else:
        bad = [ln for ln in lines if ln.startswith("[FAIL]")]
        verdict = "FAIL: " + (bad[0][:200] if bad else f"rc {u.rc}, no verdict line")
        if u.rc == 0:
            u.rc = 98                                   # an exit 0 without a pass line is no pass
    keep = run / "kept" / u.name
    shutil.rmtree(keep, ignore_errors=True)
    copy = run / "copies" / u.name
    for w in (copy / "out").glob("ship_gate_*/logs"):
        shutil.copytree(w, keep / "logs", dirs_exist_ok=True)
    if (copy / "out" / "gate_cache").is_dir():
        shutil.copytree(copy / "out" / "gate_cache", keep / "gate_cache", dirs_exist_ok=True)
    if u.rc == 0:
        shutil.rmtree(copy, ignore_errors=True)
    report(run, u, secs, peak, verdict)


def report(run: pathlib.Path, u: Unit, secs: int, peak: str, verdict: str) -> None:
    with open(run / "results.tsv", "a") as f:
        f.write(f"{u.name}\t{u.rc}\t{secs}\t{peak}\t{verdict}\n")
    print(f"STEP {u.name:10s} {'PASS' if u.rc == 0 else 'FAIL'} {secs:5d} s peak {peak} GiB  {verdict}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
