"""FILTER 2 through both processors (emu_coupled.py, the DSP on), OS 1.12: does the DSP keep making blocks with
FILTER 2 ON on every voice slot, at the settings the DN2 stopped at (2026-11-22, scratch/unit-now/f2/LOG.md: DRIV 90
KEY.T 100 FREQ 40 RES 110 ENV 100 MIX 50, MODL stepped through every model, H's SER / PAR)? 2026-11-26: every FILTER 2
TYPE (filter 1's 11 types), SER and PAR.

    python -u scripts/emu_coupled_f2.py --build X.syx --stock STOCK.syx --snapshot S [--periods-each 24] [--json OUT]

The ColdFire resumes the build's own UI snapshot; the DSP runs the build's section 7 from the runner's warm state with
a clock (dsp_clock, calibrated to the DN2's idle D 71.7 %), so the frame guard and the rooms run. FILTER 2's field
(WT_FLT2) is written on every track's sound (direct: wish_put, as the page's put()), then each model in turn, SER then
PAR, PERIODS_EACH periods each, with a KEYBOARD note held on track 2 and a short note every 4 periods.

Checked every period: the DSP's block returns (no halt, no instruction limit), its transmit packet arrives (the
ColdFire's telemetry moves), wr_f2 saw MAGIC and the ON bits the ColdFire sent (its mask word), the frame's end under
the frame (d < 1), every track buffer finite; at the end no ColdFire fault. Reported: d per model, the peak."""

from __future__ import annotations

import argparse
import importlib
import json
import math
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
Coupled = importlib.import_module("emu_coupled").Coupled
SN = importlib.import_module("emu_coupled_stocknote")

KIT, STRIDE = 0x800052A0, 1163
TRK, KEYBOARD, TRIG1, NOTE_KEY = 16, 18, 25, 33
WT_FLT2 = 0x0015
# the field (csrc/filter2/f2.h V_*, 2026-11-26: 20 bytes): TYPE G DRIV KEY.T ENV MIX PAR RES FREQ(hi, lo) ATK DEC SUS REL
# DEL RSET BASE WDTH BW.RT VERSION. MODEL is FILTER 2's TYPE (1..11: filter 1's types, design.cf_type); KEY.T 100 its top
UNIT = dict(mode=38, drive=90, key=100, env=100, mix=50, res=110, freq=40)


def field(model: int, par: int) -> bytes:
    u = UNIT
    g = 1 if model == 5 else u["mode"]                         # (LEGACY's TYPE 0..2)
    return bytes([model, g, u["drive"], u["key"], u["env"], u["mix"], par, u["res"], u["freq"], 0, 0, 64, 0, 64, 0, 0, 0,
                  127, 0, 3])                                   # (version 3: f2.h F2_VERSION since 2026-12-20)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--periods-each", type=int, default=24)
    p.add_argument("--models", default="1,2,3,4,5,6,7,8,9,10,11")   # FILTER 2's TYPEs
    p.add_argument("--idle", type=float, default=0.717, help="the DN2's idle D (LOG.md: 71.7 at the first probe)")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    D = importlib.import_module("dnfw.filter2.design")
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    SN.install_smoother_model(c)
    P = c.panel.panelin
    rep: dict = {"runs": [], "halt": None}
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""), flush=True)

    def held(code, on, n=2):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *divmod(code - 1, 8))
        c.periods(n)

    def tap(code):
        held(code, True)
        held(code, False)

    ck = c.dsp_clock()
    c.periods(4)
    idle_end = c.clock_calibrate(a.idle)
    print(f"  clock: {ck['sites']} sites, idle end {idle_end:.0f} cycles, extra {ck['extra']}", flush=True)
    tables = struct.unpack(">i", c.read(lay["smp_tables"], 4))[0]
    if tables != 2:                             # (direct) the warm DSP side never asks for the tables here, so the
        c.poke(lay["smp_tables"], struct.pack(">i", 2))   # link would never send FILTER 2's words (para-onevoice's trap)
    rep["smp_tables_was"] = tables
    held(TRK, True)
    tap(TRIG1 + 1)
    held(TRK, False)
    if not c.read(SN.KB_ON, 1)[0]:
        tap(KEYBOARD)
    buf = c.machine.alloc(16) if hasattr(c.machine, "alloc") else None
    kit = c.long(KIT)

    def put_all(model: int, par: int) -> None:
        data = field(model, par)
        for t in range(16):
            c.poke(buf, data)
            c.call(lay["wish_put"], kit + 52 + STRIDE * t, WT_FLT2, buf, len(data))

    held(NOTE_KEY, True, 4)                     # a note held on track 2 throughout
    peak_d, ok_all = 0.0, True
    mask_at = D.C["mask"]
    for model in [int(x) for x in a.models.split(",")]:
        for par in (0, 1):
            put_all(model, par)
            pk0, ds = c.dsp_packets, []
            masks, nonfinite, halted = set(), 0, None
            for k in range(a.periods_each):
                if k % 4 == 3:
                    held(NOTE_KEY + 1, True, 1)
                    held(NOTE_KEY + 1, False, 1)
                if not c.period():
                    halted = c.halt
                    break
                ds.append(ck["d"])
                masks.add(c.dsp_word(mask_at))
                nonfinite += sum(1 for t in range(16) for x in c.last_bufs[t] if not math.isfinite(x))
            on = struct.unpack(">I", c.read(lay["f2_pkt"] + 4, 4))[0]
            run = {"model": model, "par": par, "d_max": max(ds) if ds else None, "d_mean": sum(ds) / len(ds) if ds else None,
                   "packets": c.dsp_packets - pk0, "masks": sorted(hex(x) for x in masks), "pkt_on": hex(on),
                   "nonfinite": nonfinite, "halt": halted}
            rep["runs"].append(run)
            print(f"  MODL {model} {'PAR' if par else 'SER'}: {json.dumps(run)}", flush=True)
            peak_d = max(peak_d, run["d_max"] or 0.0)
            ok = (halted is None and run["packets"] >= a.periods_each // 2 and nonfinite == 0 and ds and max(ds) < 1.0
                  and any(x & 0xFFFF for x in masks))
            check(f"MODL {model} {'PAR' if par else 'SER'}: the DSP's blocks return, its packets arrive, wr_f2 sees the ON "
                  f"bits, every buffer finite, the frame's end under the frame", ok, json.dumps(run))
            ok_all &= ok
            if halted:
                rep["halt"] = halted
                break
        if rep["halt"]:
            break
    held(NOTE_KEY, False, 2)
    rep["peak_d"] = peak_d
    check("no ColdFire fault", not c.faults(), str(c.faults()[:3]))
    failed = [n for n, ok in results if not ok]
    rep["results"] = results
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print(("FILTER 2 COUPLED OK" if not failed else "FILTER 2 COUPLED FAIL") + f": {len(results) - len(failed)}/{len(results)}"
          f", peak d {peak_d:.3f}", flush=True)
    return len(failed)


if __name__ == "__main__":
    raise SystemExit(main())
