"""A Wishes lamp's ColdFire module absent (or refused) leaves the unit usable: stock's pages, no crash (2.2.0, POOL22;
docs/design/system/cf-lamps-migration.md, dnfw.waverider.cfparts).

    python scripts/emu_cf_absent.py --build BUILD.syx --snapshot SNAP --json OUT [--jobs N]

First the build as it ships, on its own UI snapshot (SNAP: every module in), walked once: its glass after the walk is
the reference. Then for each lamp with a module (cfparts.PARTS), and for all of them at once, the build booted from
stock's early snapshot (boot400M.snap, beside SNAP) with that lamp left out of what the power-on loader leaves (env
DNFW_EMU_CF_ABSENT, dnfw.mods.platform.emu_runtime) and saved at the UI (emu_install_snapshot.py, as the gate makes the
build's own; N at a time), as on a DN2 where the lamp is not installed or its module was refused (W_CF_KEY,
W_CF_ROOM, ...): nothing of the module ever ran, so no pointer to it was ever left anywhere (a snapshot made with the
modules in keeps such pointers, which no DN2 can have). Checks, each case:

1. every hook the lamp's module would take (its moved routines' trampolines and its fixed hooks) holds the stub, and
   cf_mods_in counts only the modules in;
2. the walk through the lamps' pages, as a person does it: the SYN page; the track FX page (FX 1/3) and A held 0.6 s
   (FX 1/3's swap list: none without its module), NO; FUNC + FX's send pages (Delay, Reverb) with TYPE turned right
   and FUNC tapped; FUNC + [MOD] (the Compressor page) with FUNC tapped twice; SYN held past a second (its overview:
   with wish-ins absent none opens, ovw_up 0; with it in it opens); back to SYN;
3. no exception reached stock's default handler, the emulator recorded no fault, and the UI still answers: SYN's page
   after the walk is the reference's (below the title bar).
"ABSENT OK" ends a pass.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import pathlib
import subprocess
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
UD = importlib.import_module("emu_updown_pages")
EM = importlib.import_module("emu_modulation")

DEFAULT_HANDLER = 0x40001252                # stock 1.12's default exception handler (emulib.machine _bitrev_shim)
LONG_TICKS = 75                             # 0.62 s of panel ticks: FX 1/3's long push (emu_fx1_swap.py)
ENC_TYPE = 6                                # G: the send pages' TYPE
OVERVIEW_TICKS = 150                        # 1.24 s of panel ticks: a page key held, its overview (ovw.c)
MOD_KEY = UD.KEYS["MOD"]
BOOT = "boot400M.snap"                      # stock 1.12's early snapshot (gate_snapshot.BOOT)
SAVE_AT = 800_000_000                       # where the gate saves a build's UI snapshot (gate_snapshot.SAVE_AT)


def lamp_hooks(lamp: str) -> list[int]:
    """the hook words LAMP's module takes: its moved routines' ids and its fixed hooks"""
    from dnfw.waverider import cflamp, cfparts
    p = cfparts.part(lamp)
    return [cfparts.hook_id(n) for n in p.hooks] + [getattr(cflamp, h) for h, _e in p.fixed]


def walk(r) -> int:
    """the pages of every lamp with a module, touched as a person does -> ovw_up while SYN was held"""
    r.tap(UD.KEYS["SYN"])
    r.settled()
    UD.enter(r, "FX")
    r.settled()
    r.hold_for(UD.ENC_A, LONG_TICKS)
    r.settled()
    r.tap(UD.NO)
    UD.enter(r, "SEND")
    r.tap(UD.UP)
    r.tap(UD.UP)
    for page in range(2):
        for _ in range(3):
            r.turn(ENC_TYPE, 20)
        r.p.run_ticks(250)
        r.tap(UD.FUNC)
        r.settled()
        r.tap(UD.FUNC)
        if not page:
            r.tap(UD.DOWN)
    r.tap(UD.KEYS["SYN"])
    r.settled()
    r.down(UD.FUNC, 4)
    r.tap(MOD_KEY)
    r.up(UD.FUNC, UD.AFTER_TICKS)
    r.settled()
    for _ in range(2):
        r.tap(UD.FUNC)
        r.settled()
    r.tap(UD.NO)
    r.down(UD.KEYS["SYN"], OVERVIEW_TICKS)      # SYN held past a second: its overview (ovw.c; drawn by wish-ins)
    up = r.m.long(r.lay["ovw_up"]) if "ovw_up" in r.lay else -1
    r.up(UD.KEYS["SYN"], UD.AFTER_TICKS)
    r.settled()
    return up


def case_name(absent: tuple[str, ...]) -> str:
    from dnfw.waverider import cfparts
    if not absent:
        return "none"
    return "all" if set(absent) >= {p.lamp for p in cfparts.PARTS} else ",".join(absent)


def snapshots(a, cases: list[tuple[str, ...]], work: pathlib.Path) -> dict[tuple[str, ...], pathlib.Path]:
    """each case's UI snapshot: the build installed over stock's boot400M with the case's lamps left out, saved at the
    UI, JOBS at a time (emu_install_snapshot.py; beside each, the build's section 3, as gate_snapshot leaves it)"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    sec3 = load(read_image(pathlib.Path(a.build))).container.find(3).unpack()
    bdir = work / "build"
    bdir.mkdir(parents=True, exist_ok=True)
    (bdir / "section_3_MAIN_OS.bin").write_bytes(sec3)
    boot = pathlib.Path(a.snapshot).parent / BOOT
    if not boot.is_file():
        raise SystemExit(f"no {boot}: the absent cases cannot be booted")
    stock3 = pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_3_MAIN_OS.bin"
    out, todo = {}, list(cases)
    running: list[tuple[tuple[str, ...], subprocess.Popen, pathlib.Path]] = []
    while todo or running:
        while todo and len(running) < a.jobs:
            case = todo.pop(0)
            snap = work / f"ui_{case_name(case).replace(',', '_')}.snap"
            log = snap.with_suffix(".log")
            cmd = [sys.executable, "-u", str(HERE / "emu_install_snapshot.py"), "--build", str(bdir), "--stock", str(stock3),
                   "--snapshot", str(boot), "--save-at", str(SAVE_AT), "--out", str(snap)]
            env = {**os.environ, "DT2_MAIN_IMG": str(stock3), "DNFW_EMU_CF_ABSENT": ",".join(case)}
            with open(log, "w") as f:
                running.append((case, subprocess.Popen(cmd, cwd=HERE.parent, stdout=f, stderr=subprocess.STDOUT, env=env),
                                snap))
        case, proc, snap = running.pop(0)
        rc = proc.wait()
        if rc or not snap.is_file():
            raise SystemExit(f"{case_name(case)}: its UI snapshot could not be made (rc {rc}, {snap.with_suffix('.log')})")
        pathlib.Path(str(snap) + ".section_3_MAIN_OS.bin").write_bytes(sec3)
        print(f"  {case_name(case)}: its UI snapshot made ({snap.name})", flush=True)
        out[case] = snap
    return out


def one(a, absent: tuple[str, ...], snap: str, ref: list[str] | None) -> tuple[dict, list[str]]:
    """one case on SNAP -> (its record, SYN's page after the walk as text below the title bar)"""
    from dnfw.waverider import cfparts
    from unicorn import UC_HOOK_CODE
    os.environ["DNFW_EMU_CF_ABSENT"] = ",".join(absent)
    r = UD.Rig(types.SimpleNamespace(build=a.build, snapshot=snap, json=a.json))
    lay, m = r.lay, r.m
    name = case_name(absent)
    stub = lay["cf_stub"]
    hooks = sorted({h for lamp in absent for h in lamp_hooks(lamp)})
    words = {h: m.long(lay["cf_hook"] + 4 * h) for h in hooks}
    inside = sum(1 for p in cfparts.PARTS if p.lamp not in absent)
    EM.check(f"{name} absent: its hooks hold the stub", all(v == stub for v in words.values()),
             " ".join(f"{h}:{v:#x}" for h, v in words.items() if v != stub))
    EM.check(f"{name} absent: cf_mods_in counts the modules in", m.long(lay["cf_mods_in"]) == inside,
             f"{m.long(lay['cf_mods_in'])} != {inside}")
    hits = {"n": 0}

    def on_handler(_uc, _a, _s, _u):
        hits["n"] += 1
    m.uc.hook_add(UC_HOOK_CODE, on_handler, begin=DEFAULT_HANDLER, end=DEFAULT_HANDLER)
    faults0 = len(getattr(m.m, "faults", []) or [])
    ovw_up = walk(r)
    r.tap(UD.KEYS["SYN"])
    syn = r.settled()
    page = r.P.ascii_art(syn)[UD.TITLE_ROWS:]
    faults = (getattr(m.m, "faults", []) or [])[faults0:]
    fxs_open = m.long(lay["fxs_open"]) if "fxs_open" in lay else 0
    if "wish-fx" in absent:
        EM.check(f"{name} absent: FX 1/3's long push opened no list (stock's page)", fxs_open == 0, f"fxs_open {fxs_open}")
    if "wish-ins" in absent:
        EM.check(f"{name} absent: SYN held opened no overview (its drawing is the lamp's)", ovw_up == 0, f"ovw_up {ovw_up}")
    else:
        EM.check(f"{name}: SYN held opened its overview (wish-ins in)", ovw_up > 0, f"ovw_up {ovw_up}")
    EM.check(f"{name} absent: no exception reached stock's default handler", hits["n"] == 0, f"{hits['n']} times")
    EM.check(f"{name} absent: the emulator recorded no fault", not faults, f"{faults[:3]}")
    if ref is not None:
        EM.check(f"{name} absent: the UI still answers (SYN's page after the walk is the build's)", page == ref)
    r.png(syn, f"syn_after_{name.replace(',', '_')}")
    return ({"absent": name, "hooks": {h: hex(v) for h, v in words.items()}, "handler": hits["n"],
             "faults": [str(f) for f in faults[:5]], "fxs_open": fxs_open, "ovw_up": ovw_up}, page)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", required=True)
    p.add_argument("--jobs", type=int, default=3, help="UI snapshots made at once")
    a = p.parse_args()
    from dnfw.waverider import cfparts
    lamps = [x.lamp for x in cfparts.PARTS]
    cases = [(x,) for x in lamps] + ([tuple(lamps)] if len(lamps) > 1 else [])
    work = pathlib.Path(a.json).with_suffix("")
    out = []
    res, ref = one(a, (), a.snapshot, None)       # the build as it ships: the reference
    print(f"  {json.dumps(res)}", flush=True)
    out.append(res)
    snaps = snapshots(a, cases, work)
    for case in cases:
        res, _page = one(a, case, str(snaps[case]), ref)
        print(f"  {json.dumps(res)}", flush=True)
        out.append(res)
        snaps[case].unlink(missing_ok=True)      # (large: the record keeps the verdicts)
    pathlib.Path(a.json).write_text(json.dumps({"cases": out, "fails": EM.FAILS}, indent=1))
    print("ABSENT OK" if not EM.FAILS else f"ABSENT FAILED: {len(EM.FAILS)}")
    return 0 if not EM.FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
