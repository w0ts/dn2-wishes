#!/usr/bin/env python3
"""The crash tests (the brick-risk steps, CLAUDE.md rule 2) side by side on a Linux server: the server's half of
scripts/sandbox_crash.sh (2026-11-25). Runs ON the server, with its own python3 (standard library only).

    sandbox_crash_run.py RUN [--units a,b,...] [--mem-gb G] [--cpus N]

RUN holds tree/ (the tree, as on the Mac), build.syx, snap/ (stock 1.12's boot400M.snap and ui1200M.snap; the
build's own ui800M-v014.snap is made here first unless it is there already; one that is there is not trusted: ship_gate
checks its saved section 3 against the build's and makes it again when it differs, scripts/gate_snapshot.py). Each unit is ONE `ship_gate.py --only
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
import json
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
# 1336 s), each unit in its own container (cgroup memory.peak in GiB, page cache included). (safeboot left the crash
# steps on 2026-12-05, the User's cut of SAFE MODE's normal-boot half.)
UNITS = {
    "preflight": (PREFLIGHT, False, 110, 0.55, 1),
    "rammap": ("rammap", False, 15, 0.15, 1),
    "linkfast": ("linkfast", False, 145, 0.36, 1),
    "boot": ("boot", False, 70, 0.46, 1),
    "bootpoison": ("bootpoison", False, 70, 0.46, 1),   # 2026-12-02 brick-risk (the User); time/peak taken from boot, not measured here
    "machines": ("machines", False, 240, 2.1, 1),
    "engine": ("engine", False, 45, 0.31, 1),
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
    # the slice keys in order (v0.90, the upstream merge 2026-12-09): ColdFire emulator, gate_times.json 600 s, 4.0 GiB
    "slices-fold": ("slices-fold", True, 1200, 4.0, 1),
    # SLICE's and GRID's OCT (claude/slice-oct, 2026-12-25): ColdFire emulator, 2.0 GiB measured
    "sliceoct": ("sliceoct", True, 1200, 4.0, 1),
    # BARS 16 and 32 (claude/st-search, 2026-12-25): ColdFire emulator, 2.0 GiB measured
    "bars16": ("bars16", True, 1200, 4.0, 1),
    # STRETCH's ALGO (claude/st-algo, 2026-12-25): the same walks as bars16, on ALGO's words
    "algo": ("algo", True, 1200, 4.0, 1),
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
    "lfo4page": ("lfo4page", True, 900, 4.5, 1),
    "updown": ("updown", True, 600, 4.5, 1),
    "boostui": ("boostui", True, 600, 4.5, 1),
    "knobnotch": ("knobnotch", True, 600, 4.5, 1),
    "mixmeter": ("mixmeter", True, 600, 4.5, 1),
    "meter": ("meter", True, 40, 4.5, 1),
    "browserkeys": ("browserkeys", True, 840, 2.5, 1),   # (2026-12-25) the sample browser over every page (gate_times.json 420 s x 2)
    "longkeys": ("longkeys", True, 950, 2.1, 1),   # (measured on the server 2026-12-16, as preset2x and link16)
    "preset2x": ("preset2x", True, 1000, 2.2, 1),   # (2026-12-17: its YES part, gate_times.json)
    "link16": ("link16", True, 1150, 2.0, 1),
    "pvlamp": ("pvlamp", True, 840, 2.1, 1),   # (2026-12-16) the preset preview's genie (gate_times.json 420 s x 2)
    "presetload": ("presetload", True, 600, 2.0, 1),   # (2026-12-22) a preset sets the whole track (gate_times.json 300 s x 2)
    "meterkeys": ("meterkeys", True, 900, 2.5, 1),
    "ready": ("ready", True, 400, 2.5, 1),   # (2026-12-27) the READY page: one rig of ours and stock's (not measured yet)
    "lineonly": ("lineonly", True, 1200, 4.5, 1),   # (2026-12-16) the system meter's rows on the glass (bigmeter)
    "noexits": ("noexits", True, 600, 4.5, 1),
    # CUE to USB and the play mode dim on PTN / SONG (claude/modeled, 2026-12-02): on the stock-booted ui1200M (two
    # Rigs one after the other in emu_modeled.py); not measured here yet: 1200 s, 4.5 GiB
    "cue": ("cue", False, 1200, 4.5, 1),
    # the USB steps (2026-12-17, claude/usbtmp: 87 USB MODE): usbfs and usbtmp on the build's own snapshot (the usbfs rig),
    # usbnote on the stock-booted ui1200M; measured here 2026-12-17 in this runner (build 1f5539dd, all PASS, seven units at once):
    # usbfs 196 s 3.18 GiB, usbnote 1,766 s 1.97 GiB, usbtmp 78 s 3.18 GiB
    "usbfs": ("usbfs", True, 196, 3.2, 1),
    "usbnote": ("usbnote", False, 1766, 2.0, 1),
    "usbtmp": ("usbtmp", True, 78, 3.2, 1),
    # (2026-12-25) USB TRANSFER, the same rig: its six parts alone 14 + 8 + 69 + 33 + 33 + 66 s, 2 GiB each
    "usbxfer": ("usbxfer", True, 225, 3.2, 1),
    # (2026-12-02, sram-p0) the modulation step (gate_times.json: 191 s, 13.2 GB on the Mac) and the SRAM pool step
    # (boot, a 16-step UI fuzz at the interrupt's rate and three matrix scenarios under the SRAM watch: the matrix's peak)
    "modulation": ("modulation", True, 400, 13.2, 1),
    "srampool": ("srampool", True, 2400, 17.1, 1),
    # (2.0 stage 4, claude/lamp-fx: the effects leave the base) the steps the moved effects touch: the lamp ABI, the
    # loader and load on use, the insert pages and lists, and the SHARC runner's insert parts and stockout; times x 2 and
    # peaks from gate_times.json (abi, insovw, insmove, insowner not listed there: 600 s, 4.5 GiB)
    "abi": ("abi", False, 600, 4.5, 1),
    # ("link16" is 2.0's entry above: it waits for the build's own snapshot, 4064a5e5; lamp-fx's own, False, 544 s, would
    # have replaced it in this dict, the 2.0 + effects merge, 2026-12-17)
    "louisr": ("louisr", True, 290, 3.5, 1),
    "genietype": ("genietype", True, 48, 4.5, 1),
    "widesel": ("widesel", True, 640, 2.6, 1),    # (2026-12-18)
    "mselall": ("mselall", True, 1210, 2.6, 1),   # (2026-12-20: every lamp kind, MACHINE SEL up while they join)
    "riftsel": ("riftsel", True, 600, 3.5, 1),    # (2026-12-18: RIFT's lamp in MACHINE SEL)
    "riftpick": ("riftpick", True, 60, 2.5, 1),   # (2026-12-19: what picking a RIFT machine writes)
    "obmachine": ("obmachine", True, 90, 2.5, 1),   # (2026-12-19: a machine change from the host)
    "obrate": ("obrate", True, 210, 2.5, 1),      # (2026-12-20: the parameter reports at one rate)
    "poolpage": ("poolpage", True, 120, 2.5, 1),  # (2026-12-19: NOT LOADED on a refused machine's page)
    "riftvel": ("riftvel", True, 90, 4.0, 1),     # (2026-12-19: a RIFT knob on the velocity's slot)
    "sharc-rift-light": ("sharc:rift-light", False, 4484, 4.2, 1),
    "sharc-rift-heavy": ("sharc:rift-heavy", False, 6486, 3.6, 1),
    "sharc-rift-guard": ("sharc:rift-guard", False, 2456, 2.5, 1),
    "sharc-rift-fascia": ("sharc:rift-fascia", False, 1472, 2.5, 1),
    "sharc-rift-beside": ("sharc:rift-beside", False, 2478, 2.5, 1),
    "sharc-rift-turned": ("sharc:rift-turned", False, 1656, 2.5, 1),
    "sharc-rift-frame": ("sharc:rift-frame", False, 4394, 3.3, 1),
    "widetype": ("widetype", True, 120, 3.5, 1),   # (2026-12-18: measured there, the time x 2)
    "wishes": ("wishes", True, 36, 4.5, 1),
    "insovw": ("insovw", True, 600, 4.5, 1),
    "insmove": ("insmove", True, 600, 4.5, 1),
    "insowner": ("insowner", True, 600, 4.5, 1),
    "fineswap": ("fineswap", True, 46, 4.5, 1),
    "sharc-inserts": ("sharc:inserts", False, 5066, 3.12, 1),
    "sharc-insall": ("sharc:insall", False, 1984, 2.77, 1),
    "sharc-insstop": ("sharc:insstop", False, 2974, 2.63, 1),
    "sharc-insorder": ("sharc:insorder", False, 777, 2.8, 1),
    "sharc-stockout": ("sharc:stockout", False, 2191, 3.23, 1),
    # (stage 4 family 2) the post pass's genies and the chorus send's JUNO (times x 2 from gate_times.json)
    "sharc-inspost": ("sharc:inspost", False, 1434, 2.79, 1),
    "sharc-jsend": ("sharc:jsend", False, 711, 3.35, 1),
    "sharc-sendfx": ("sharc:sendfx", False, 2321, 2.91, 1),
    "sharc-mnm-para-juno": ("sharc:mnm-para-juno", False, 2124, 2.28, 1),
    # (stage 4 family 3, block C) XDLY moved below the side blocks: its send part and the bus inserts (x 2)
    "sharc-xdly": ("sharc:xdly", False, 2698, 5.2, 1),
    "sharc-insbus": ("sharc:insbus", False, 1446, 2.82, 1),
    # (stage 4 family 4) the A2 models as genies (a2f.asm's genie table, FILTER 2 runs the same units): the filter machines'
    # part, FILTER 2's runner steps and the A2 selection default (times x 2 and peaks from gate_times.json)
    "sharc-a2f": ("sharc:a2f", False, 626, 3.59, 1),
    "f2dsp": ("f2dsp", False, 1949, 2.71, 1),
    "f2env": ("f2env", False, 2436, 2.4, 1),
    "f2stock": ("f2stock", False, 283, 1.73, 1),
    "f2switch": ("f2switch", False, 384, 1.73, 1),
    "a2fdef": ("a2fdef", True, 1800, 4.5, 1),
    # (stage 4 family 6) FDN8 and XDLY as genies: the reverb send's part and the bus inserts in the main mix (x 2, peaks [E])
    "sharc-fdn8": ("sharc:fdn8", False, 1403, 5.53, 1),
    "sharc-mainmix": ("sharc:mainmix", False, 1475, 2.47, 1),
    # (the 2.0 + upstream v1.09 merge, 2026-12-17) the SHARC runner's guard, sample and Monomachine parts, upstream's new
    # scenes part and the slice step: times x 2 and peaks from gate_times.json; lockout, lateguard, pageslip, reserve,
    # smpcost and scenes are not listed there: 1200 s, 4.5 GiB
    "sharc-guard": ("sharc:decode+map+voice+guard", False, 2002, 7.09, 1),
    "sharc-lockout": ("sharc:lockout", False, 639, 1.93, 1),
    "sharc-lateguard": ("sharc:lateguard", False, 389, 1.94, 1),
    "sharc-pageslip": ("sharc:pageslip", False, 164, 1.91, 1),
    "sharc-reserve": ("sharc:reserve", False, 180, 2.24, 1),
    "sharc-scenes": ("sharc:scenes", False, 1200, 4.5, 1),
    "sharc-smp": ("sharc:smp", False, 1054, 2.26, 1),
    "sharc-smpcost": ("sharc:smpcost", False, 444, 2.25, 1),
    "sharc-link": ("sharc:link+rec+mainrec+pvmix+tdm", False, 2454, 3.76, 1),
    "sharc-drum-guard": ("sharc:drum-guard", False, 1521, 2.26, 1),
    "sharc-mnm-ma": ("sharc:mnm-ma+frame", False, 689, 3.19, 1),
    "sharc-mnm-mb": ("sharc:mnm-mb", False, 1421, 2.27, 1),
    "sharc-mnm-drone": ("sharc:mnm-drone", False, 1720, 2.26, 1),
    "sharc-mnm-a2": ("sharc:mnm-a2", False, 1291, 6.04, 1),
    "sharc-mnm-para-a2": ("sharc:mnm-para-a2", False, 2039, 7.3, 1),
    "sharc-mnm-plaits": ("sharc:mnm-plaits", False, 1496, 5.11, 1),
    "slice": ("slice", True, 190, 4.5, 1),
    # (claude/remoteturn, 2026-12-17) remote turns past stock's knob rest: the stock-booted ui1200M (gate_times.json: 473 s, 2.12 GB)
    "remoteturn": ("remoteturn", False, 480, 2.2, 1),
    # (2026-12-17, the v2-next batch: claude/mxedit and LC_APP) MATRIX EDIT's own step and the steps it and protocol 18 touch:
    # mxedit, livectl-chg and presettrack on the stock-booted ui1200M (as livectl), spreadmod on the build's own; times x 2
    # and peaks from gate_times.json (mxedit 120 s 2.6 GiB, livectl-chg 1,037 s 2.6 GiB; presettrack and spreadmod not
    # listed there: its default, 600 s, 4.0 GiB)
    "mxedit": ("mxedit", False, 240, 2.6, 1),
    "livectl-chg": ("livectl-chg", False, 2074, 2.6, 1),
    "presettrack": ("presettrack", False, 1200, 4.0, 1),
    "spreadmod": ("spreadmod", True, 1200, 4.0, 1),
    # (2026-12-17, claude/cpucut: the load-2.0 cuts) the sample pool's, identity's and planner's steps, on the build's
    # own snapshot; times x 2 and peaks from gate_times.json (banks and wsidecar not listed there: 600 s, 4.0 GiB)
    "pools": ("pools", True, 360, 4.5, 1),
    "banks": ("banks", True, 600, 4.0, 1),
    "linkread": ("linkread", True, 360, 4.5, 1),
    "stereo": ("stereo", True, 360, 4.5, 1),       # (2026-12-25: linkread's time and peak, not measured here)
    "samplist": ("samplist", True, 92, 4.5, 1),
    "keepsamp": ("keepsamp", True, 40, 4.5, 1),
    "drive": ("drive", True, 268, 4.5, 1),
    "wsidecar": ("wsidecar", False, 600, 4.0, 1),
    "mgsel": ("mgsel", True, 30, 2.1, 1),
    # (2026-12-17, claude/wedit) WISHES EDIT's own step, on the stock-booted ui1200M as mxedit; measured on the server
    # (build c69c1a8d: 21 s, container peak 1.97 GiB), the time x 2
    "wedit": ("wedit", False, 42, 2.0, 1),
    # (2026-12-17, the lanezero port) the table lock's steps, on the build's own snapshot as wishes; times x 2 and peaks
    # from gate_times.json (lockcache, lanezero: 25 s, 2.2 GB each, measured on the bench)
    "lockcache": ("lockcache", True, 50, 2.2, 1),
    "lanezero": ("lanezero", True, 50, 2.2, 1),
    "lmiss": ("lmiss", False, 636, 2.0, 1),
    # (2026-12-18, wide machine types) what their LOAD and SAVE touch; not listed in gate_times.json before: its default
    "mirror": ("mirror", True, 98, 2.0, 1),
    "wishitems": ("wishitems", True, 36, 4.5, 1),
    # (2026-12-18, the 2.0 batch) PARA's live chords and the ghost audit's third part (times x 2, peaks from gate_times.json)
    "paralive": ("paralive", True, 900, 3.3, 1),    # (2026-12-18, build 08c741ab)
    "sharc-ghost-h": ("sharc:ghost-h", False, 5800, 4.0, 1),
    # (2.0, LC_APP: protocol 18) the other live control steps, each LIVE ON / LIVE STATUS checks the protocol; times x 2
    # and peaks from gate_times.json
    "livectl-edit": ("livectl-edit", False, 1870, 2.6, 1),
    "livectl-rec": ("livectl-rec", False, 1404, 2.6, 1),
    "livectl-chain": ("livectl-chain", False, 1380, 2.6, 1),
    "livectl-jank": ("livectl-jank", False, 1272, 2.6, 1),
    "livectl-link": ("livectl-link", False, 3754, 2.6, 1),
    "livectl-pages": ("livectl-pages", False, 12762, 2.6, 1),
    "livectl-loops": ("livectl-loops", False, 4440, 2.6, 1),
    "livectl-lp15": ("livectl-lp15", False, 3060, 2.6, 1),     # (2.0) the missing-lamp box, from the stock-booted ui1200M (as usbnote); not in gate_times.json
    # (2.2.0, claude/mod22) GROOVE and the envelope followers' own steps and the steps they touch: times x 2 and peaks from
    # gate_times.json (groove 90 s, follow 120 s measured ~60 s / 3.2 GiB alone on this server; isrcold 127 s, recall 796 s)
    "groove": ("groove", True, 180, 2.5, 1),
    "follow": ("follow", True, 240, 3.5, 1),
    "isrcold": ("isrcold", True, 254, 2.1, 1),
    "recall": ("recall", True, 1592, 2.2, 1),
}
# (2026-12-17) the SHARC and FILTER 2 units' seconds and peaks: measured on the sandbox that day (run 081013, build
# cddf0683 of claude/v2-next, each unit in its own capped container, its memory.peak)
KNOWN = {**UNITS, **EXTRA}
SNAP_UNIT = ("snapshot", 116, 1.82, 1)


def known_units(tree: pathlib.Path) -> dict[str, tuple]:
    """KNOWN, and every other emulator step of the tree's gate (the loader's cases, recall's, 2026-12-18) as a unit of its own:
    one CPU, its time and peak from gate_times.json (its default for a step not in it), after the build's own snapshot unless
    it is a SHARC runner step"""
    times = json.loads((tree / "scripts/gate_times.json").read_text())
    emu = re.findall(r'^       \("([\w-]+)", "', (tree / "scripts/ship_gate.py").read_text(), re.M)
    steps = {**{n: times["default"] for n in emu}, **times["steps"]}
    return {**{n: (n, not n.startswith(("loader-", "sharc:")), t["expect_s"], t["mem_gb"], 1) for n, t in steps.items()}, **KNOWN}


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


def gate_cmd(steps: str) -> str:
    return f"python scripts/ship_gate.py {STOCK} /gf/build.syx --venv $(command -v python) --only '{steps}'"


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

    known = known_units(run / "tree")
    wanted = [u.strip() for u in a.units.split(",") if u.strip()]
    unknown = [u for u in wanted if u not in known]
    if unknown:
        raise SystemExit(f"no unit {unknown} (known: {', '.join(known)})")
    pending: list[Unit] = []
    have_snap = (run / "snap" / "ui800M-v014.snap").is_file()
    if not have_snap and any(known[u][1] for u in wanted):
        name, expect, peak, cpus = SNAP_UNIT
        pending.append(Unit(name, snap_cmd(), expect, peak, cpus, False))
    for u in wanted:
        steps, needs, expect, peak, cpus = known[u]
        pending.append(Unit(u, "", expect, peak, cpus, needs))
    for u in pending:
        if u.name != "snapshot":
            u.cmd = gate_cmd(known[u.name][0])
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
    for png in (copy / "out").glob("ship_gate_*/*/*.png"):      # (2026-12-18) the step's screenshots, to look at
        (keep / "png").mkdir(parents=True, exist_ok=True)
        shutil.copy2(png, keep / "png" / png.name)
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
