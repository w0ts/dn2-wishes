"""The gate's `srampool` step (2026-12-02, sram-p0; docs/design/system/sram-pool.md 4.3, 7.5): the on-chip SRAM the
frame borrows from stock (csrc/include/sram_pool.h: O, the link's dead overflow source, and P0, the free tail) is ours
alone, in the build's image and in the emulator.

    python scripts/emu_srampool.py --build BUILD.syx --build-dir BDIR --stock-sec3 STOCK_SEC3 --snapshot SNAP
                                   [--venv PY] [--json OUT]

1. static: scripts/check_sram_pool.py on the build's MAIN OS against stock's (the link sends 2,688 B from its two
   callers, the overflow source is used only past 2,800 B, stock names O / P0 at the same sites);
2. under the SRAM watch (scripts/emulib/srampool.py, DNFW_SRAMPOOL), every access to O and P0 classed by its pc:
   a. boot from reset (scripts/emu_boot_check.py): stock's reset copy and clear only;
   b. the UI fuzz with the audio interrupt at its real rate (scripts/emu_fuzz_ui.py, one seed): the frame's lfo_fast
      and mx_eval, the UI pass's mx_poll and mx_zero, stock's own code everywhere else;
   c. the matrix's routes laid out and heard (scripts/emu_matrix.py exact, env, relay).
   Any access by a stock pc (other than the reset copy and clear) or by the emulator's DMA models fails; and runs b
   and c must show our own reads and writes of both O and P0 (else the watch saw nothing and proves nothing).
   F (the DSP frame above its header words, the matrix's scratch at the frame's order 4): inside the audio interrupt,
   a byte render (mx_eval, f2_prep, f2_frame) wrote must not be read by anyone else and must be rewritten by stock (the
   build, order 5) before the interrupt's rte and the next entry's send; our other code never writes F. Run b must show
   interrupts, render's writes inside them and stock's rewrite (else it proves nothing).
   MK (2026-12-02, round 2 B), the live tables' mode-keyed homes A and B in the USB area (scripts/emulib/srampool.py):
   our code writes a home only in its mode, stock and the DMA models never read what our code put there, and our code
   reads nothing of a home they wrote over until it lays the home out again. Run c includes emu_matrix's mkswap (stock's
   USB setup clear, every mode switch; the frames heard as from the DDR tables) and must show our writes of both homes.
   K (2026-12-02, sram-r2a: the top 512 B of F, order 4's own stack, hooks.S mod_eval): while the SP is in K its
   accesses are the stack's; a stack write into K's guard fails, and so does a stack byte read outside order 4 or left
   for the send. Run b must show the stack used inside the interrupt, and its depth (K's top - the lowest byte
   written) must leave K_ROOM bytes above the guard for a level-6 and a level-7 handler's frames on top of it (their
   static bound, docs/design/system/sram-pool-round2.md section 10).
Last line PASS or FAIL.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
K_BYTES, K_GUARD = 512, 16                  # csrc/include/sram_pool.h SP_K_BYTES; the guard below the stack
K_ROOM = 160                                # a level-6 handler (USB 0x40005e10 + its callback: 124 B) under a level-7
                                            # one (0x40001a10: 20 B), with their exception frames, rounded up


def run(cmd: list, env: dict, log: pathlib.Path) -> int:
    with open(log, "w") as f:
        return subprocess.call([str(x) for x in cmd], env=env, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True, help="the build's .syx (emu_matrix)")
    p.add_argument("--build-dir", required=True, type=pathlib.Path, help="the build's section_3_MAIN_OS.bin's folder")
    p.add_argument("--stock-sec3", required=True, type=pathlib.Path)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--venv", default=sys.executable)
    p.add_argument("--fuzz-seed", default="3")
    p.add_argument("--json", type=pathlib.Path)
    a = p.parse_args()

    work = pathlib.Path(tempfile.mkdtemp(prefix="srampool_", dir=os.environ.get("TMPDIR")))
    rep: dict = {"runs": {}, "fail": []}
    sec3 = a.build_dir / "section_3_MAIN_OS.bin"

    rc = run([a.venv, "-u", "scripts/check_sram_pool.py", a.stock_sec3, sec3], dict(os.environ), work / "static.log")
    last = (work / "static.log").read_text().strip().splitlines()
    rep["static"] = last[-1] if last else ""
    print("  static: " + rep["static"][:300], flush=True)
    if rc != 0:
        rep["fail"].append("static: " + "\n".join(last[-6:]))

    gate_trace = str(ROOT / "scripts" / "gate_trace")
    syms = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    starts = sorted(set(syms.values()))
    render = []
    for name in ("mx_eval", "f2_prep", "f2_frame"):
        lo = syms[name]
        hi = next(x for x in starts if x > lo)
        render.append(f"{lo:x}-{hi:x}")
    rep["render"] = render
    build = []
    for name in ("wish_voice_copy", "wish_memcpy_stock", "wish_post_copy"):   # our hooks inside stock's order-5 build of the frame
        if name in syms:
            lo = syms[name]
            build.append(f"{lo:x}-{next(x for x in starts if x > lo):x}")
    rep["build"] = build
    lay = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    lo = lay["mod_eval"]
    kguard = f"{lo:x}-{min(x for x in starts + [v for v in lay.values() if isinstance(v, int)] if x > lo):x}"
    rep["kguard"] = kguard
    runs = {
        "boot": [a.venv, "-u", "scripts/emu_boot_check.py", sec3],
        "fuzz": [a.venv, "-u", "scripts/emu_fuzz_ui.py", a.build_dir, a.fuzz_seed, "--steps", "16", "--venv", a.venv,
                 "--snapshot", a.snapshot, "--isr-frame", "75000", "--no-scenario"],
        "matrix": [a.venv, "-u", "scripts/emu_matrix.py", "--build", a.build, "--snapshot", a.snapshot,
                   "--scenario", "exact,env,relay,mkswap"],
    }
    for name, cmd in runs.items():
        rec = work / f"{name}.jsonl"
        pp = os.environ.get("PYTHONPATH", "")
        env = {**os.environ, "DNFW_SRAMPOOL": str(rec), "DNFW_SRAMPOOL_RENDER": ",".join(render), "DNFW_SRAMPOOL_BUILD": ",".join(build),
               "DNFW_SRAMPOOL_KGUARD": kguard,
               "PYTHONPATH": os.pathsep.join([gate_trace] + [x for x in pp.split(os.pathsep) if x and x != gate_trace])}
        if name == "fuzz":
            env["PYTHONPATH"] = os.pathsep.join([gate_trace, str(ROOT / "src")] + [x for x in pp.split(os.pathsep) if x])
        rc = run(cmd, env, work / f"{name}.log")
        counts: dict[str, int] = {}
        viol, nviol, procs = [], 0, 0
        vkinds: dict[str, int] = {}
        if rec.exists():
            for line in rec.read_text().splitlines():
                r = json.loads(line)
                procs += 1
                nviol += r["nviol"]
                for k, n in r.get("vkinds", {}).items():
                    vkinds[k] = vkinds.get(k, 0) + n
                viol += r["violations"]
                for k, n in r["counts"].items():
                    if k in ("K depth", "K irq depth"):     # (the deepest of the processes, not a sum)
                        counts[k] = max(counts.get(k, 0), n)
                    elif k in ("K low", "K irq low"):
                        counts[k] = min(counts.get(k, n), n)
                    else:
                        counts[k] = counts.get(k, 0) + n
        tail = (work / f"{name}.log").read_text().strip().splitlines()[-1:] or [""]
        rep["runs"][name] = {"rc": rc, "processes": procs, "counts": counts, "violations": nviol, "kinds": vkinds,
                             "first": viol[:10], "last": tail[0][:200]}
        print(f"  {name}: rc {rc}, {procs} process(es) watched, {nviol} violation(s), counts {counts}; {tail[0][:160]}",
              flush=True)
        if rc != 0:
            rep["fail"].append(f"{name}: exit {rc}: {tail[0][:200]}")
        if procs == 0:
            rep["fail"].append(f"{name}: no process watched (DNFW_SRAMPOOL not installed)")
        if nviol:
            rep["fail"].append(f"{name}: {nviol} violation(s) of the SRAM pool's rules {vkinds}: {viol[:6]}")
        if name in ("fuzz", "matrix"):
            need = ("O r ours", "O w ours", "P0 r ours", "P0 w ours")
            if not all(counts.get(k) for k in need):
                rep["fail"].append(f"{name}: our own use of O and P0 not seen ({counts}): the watch proves nothing")
        if name == "matrix" and not (counts.get("MK A w ours") and counts.get("MK B w ours")):
            rep["fail"].append(f"{name}: our writes of the homes A and B not seen ({counts}): mkswap proves nothing")
        if name == "fuzz":
            need = ("isr entries", "F w render", "F r render", "F w stock")
            if not all(counts.get(k) for k in need):
                rep["fail"].append(f"{name}: F's scratch use inside the interrupt not seen ({counts}): proves nothing")
            if not counts.get("K w stack") or not counts.get("K depth"):
                rep["fail"].append(f"{name}: order 4 on K not seen ({counts}): proves nothing")
            elif counts["K depth"] > K_BYTES - K_GUARD - K_ROOM:
                rep["fail"].append(f"{name}: order 4's stack {counts['K depth']} B deep: under {K_ROOM} B left above "
                                   f"K's guard for a level-6/7 handler")
            if counts.get("K irq depth", 0) > K_BYTES - K_GUARD:   # (2026-12-15) order 4 + an injected handler
                rep["fail"].append(f"{name}: order 4 with an emulator-injected handler on top reached "
                                   f"{counts['K irq depth']} B: into K's guard")
    if a.json:
        a.json.write_text(json.dumps(rep, indent=1) + "\n")
    if rep["fail"]:
        for f in rep["fail"]:
            print("  FAIL " + f)
        print(f"FAIL {len(rep['fail'])} problem(s) (logs in {work})")
        return 1
    tot = {k: sum(r["counts"].get(k, 0) for r in rep["runs"].values()) for k in ("O r ours", "O w ours", "P0 r ours",
                                                                                   "P0 w ours")}
    kd = rep["runs"].get("fuzz", {}).get("counts", {}).get("K depth", 0)
    kq = rep["runs"].get("fuzz", {}).get("counts", {}).get("K irq depth", 0)
    print(f"PASS O and P0 ours alone: static checks; boot, the UI fuzz at the real interrupt rate and the matrix's "
          f"routes with no access by stock or DMA; ours {tot}; order 4's stack in K {kd} B deep of "
          f"{K_BYTES - K_GUARD} ({K_ROOM} kept for a level-6/7 handler; with an emulator-injected handler on top {kq} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
