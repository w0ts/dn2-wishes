#!/usr/bin/env python3
"""The envelope followers in the emulator (2.2.0, csrc/follow, docs/design/modulation/followers.md): the gate's `follow`.

The build's own frame (the evaluator call, hooks.S mod_eval: fol_pre = mod_eval_pre + fol_frame, stock's evaluator, mx_eval) with
FOL1 / FOL2 routes in a sound's record and the followers' field in the same sound (every SRC choice, CUST masks too), the
DSP's levels given as a levels packet's units through the build's own fol_lvl_in each frame (exact), or every 4th frame
through mix_lvl_in, link.c's call (packet). Every frame: each follower's value is dnfw.follow's model,
each voice's row is its track's, and each routed cell is the matrix's route of that value (as ENV1's: not negated).
A track whose followers are OFF hears nothing from its FOL routes. The frame's cost: the same with every follower on as
with none (constant cost), fol_frame's own instructions, and fol_lvl_in's (a levels packet, in the TDM interrupt) at
its worst: every follower CUST with all 22 taps.

--control: the model reads FOL1's taps one tap off; the run must FAIL (the comparison means something).
--no-feed (packet): no levels packet comes; nothing may move, so the run must FAIL.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_matrix as MX                 # its machine, cells and routes (after the path: scripts/)
import emu_modulation as MO

from dnfw import follow

VTRACK = 0x80005308                     # the track each voice slot belongs to (matrix.c VTRACK)
FOL_COST_BOUND = 2500                   # fol_frame's instructions a frame (32 followers, 16 rows) [M: 1,137]
LVL_COST_BOUND = 4000                   # fol_lvl_in's, a packet, whatever the masks (six lookups a follower) [M: 3,215]
SECOND_SRC = (17, 18, 19, 20, 21, 22, 23)   # FOL2's SRC by track: MAIN, IN, CUST, USB, CHO, DEL, REV


def rig(a, sym, label):
    m = MX.setup(a.build, a.snapshot)
    for v in range(16):
        m.write(MX.VSOUND + 4 * v, struct.pack(">I", MX.sound(m, v)))
        m.write(VTRACK + 4 * v, struct.pack(">I", v))
        for k in (1, 2, 3):
            MX.set_lfo(m, v, k, 0, 4, 0, MX.ATT_FULL)
    fols = {}
    if label != "none":
        for t in range(16):
            f1 = follow.Follower(1 + t, 0 if t % 2 else 6, 24 + t, 0 if t < 8 else 16)
            src2 = SECOND_SRC[t % len(SECOND_SRC)]
            f2 = follow.Follower(src2, 12, 0 if t % 3 else 40, 4 * t, 0x2C0000 | 0x1111 << (t % 4) if src2 == follow.CUST else 0)
            if label == "cust":
                f1 = f2 = follow.Follower(follow.CUST, 6, 24, 4, follow.MASK)
            if label == "routes" and t == 1:
                continue                                            # track 1: routes, no field = OFF
            r = MX.put_field(m, sym, t, follow.TAG, follow.encode(f1, f2))
            MX.check(f"{label}: track {t}'s followers put", r == 0, f"{r:#x}")
            fols[t] = (f1, f2)
        for t in range(16):
            r = MX.put_routes(m, sym, t, [(5, 40, 0x6000 + 0x100 * t), (6, 41, MX.TOP)])
            MX.check(f"{label}: track {t}'s FOL1 / FOL2 routes put", r == 0, f"{r:#x}")
    for v in range(16):
        MX.set_cell(m, v, 40, 0x1000)
        MX.set_cell(m, v, 41, 0x3000)
    m.flush()
    m.call(sym["mx_poll"])
    m.call(sym["fol_poll"])
    return m, fols


def units_at(f: int) -> list[int]:
    """a levels packet's 25 units at frame F (1.0 = 0x4000): bursts per channel, some over full scale"""
    out = []
    for k in range(25):
        phase = (f + 11 * k) % 160
        out.append(0x4800 - 40 * k if phase < 24 else (0x0900 + 200 * k if 64 <= phase < 100 else 0))
    return out


def scenario_exact(a, report, sym, packet=False):
    """PACKET: the levels come as the DSP sends them, a levels packet every 4th frame (375 a second) through the
    build's own mix_lvl_in (link.c's call), never written into fol_tap; --no-feed (the control) sends none"""
    m, fols = rig(a, sym, "routes")
    rate = m.long(MO.RATE)
    o1, o2 = m.alloc(256), m.alloc(256)
    ubuf = m.alloc(64)
    level = {(t, k): 0 for t in range(16) for k in range(2)}
    bad_out = bad_row = bad_cell = moved = bad_tap = 0
    first = []
    seen = set()
    tv = [0] * follow.TAPS
    for f in range(a.frames):
        if not packet:
            u = units_at(f)
            m.write(ubuf, struct.pack(">25H", *u))
            m.flush()
            m.call(sym["fol_lvl_in"], ubuf)
            tv = follow.taps_of(u)
        elif f % 4 == 0 and not a.no_feed:
            u = units_at(f)
            m.write(ubuf, struct.pack(">25H", *u))
            m.flush()
            m.call(sym["mix_lvl_in"], ubuf)
            tv = follow.taps_of(u)
            bad_tap += list(struct.unpack(f">{follow.TAPS}H", m.read(sym["fol_tap"], 2 * follow.TAPS))) != tv
        m.flush()
        m.call(MO.SMOOTHER, MO.SRC)
        m.call(sym["mod_eval"], MO.OUT, rate, 1, 1, o1, o2, 0, limit=4_000_000)
        outs = struct.unpack(">32i", m.read(sym["fol_out"], 128))
        for t in range(16):
            want = []
            for k in range(2):
                fo = fols.get(t, (follow.Follower(), follow.Follower()))[k]
                mt = tv[1:] + [0] if a.control and k == 0 else tv
                level[(t, k)], w = follow.step(fo, level[(t, k)], follow.level_of(fo, mt))
                want.append(w)
                if outs[16 * k + t] != w:
                    bad_out += 1
                    first.append(("out", f, t, k, outs[16 * k + t], w))
            row = struct.unpack(">2i", m.read(sym["fol_rows"] + 32 * t, 8))
            bad_row += row != (outs[t], outs[16 + t])
            for k, (slot, dep, base) in enumerate(((40, 0x6000 + 0x100 * t, 0x1000), (41, MX.TOP, 0x3000))):
                d1 = (dep - MX.NONE) * 2
                wc = max(0, min(MX.TOP, base + ((d1 * want[k]) >> 31)))
                got = MO.u16(m, MO.OUT + 2 * MO.idx(t, slot))
                seen.add((t, slot, got))
                if got != wc:
                    bad_cell += 1
                    first.append(("cell", f, t, slot, got, wc))
                moved += got != base
    off1 = {got for t, slot, got in seen if t == 1}
    MX.check("each follower every frame as dnfw.follow's model", bad_out == 0,
             f"{bad_out} differ, first {first[:3]}" if bad_out else f"{a.frames} frames x 32 followers")
    MX.check("each voice's row is its track's two values", bad_row == 0, f"{bad_row} rows differ")
    MX.check("each FOL route's cell is the matrix's route of its follower (as ENV1's)", bad_cell == 0,
             f"{bad_cell} differ, first {[x for x in first if x[0] == 'cell'][:3]}" if bad_cell else "every frame")
    MX.check("the followers moved the cells (the comparison means something)", moved > a.frames * 8, str(moved))
    MX.check("track 1, no field (OFF): its FOL routes add nothing", off1 == {0x1000, 0x3000}, str(sorted(off1)))
    if packet:
        MX.check("each levels packet's units as the followers' taps (dnfw.follow.taps_of)", bad_tap == 0, f"{bad_tap} differ")
        MX.check("fol_want: a follower with a source asks the DSP's levels (mixer.c sends LV_WANT)",
                 m.long(sym["fol_want"]) == 1, str(m.long(sym["fol_want"])))
    report["packet" if packet else "exact"] = {"frames": a.frames, "out_differ": bad_out, "row_differ": bad_row, "cell_differ": bad_cell,
                       "moved": moved, "layouts": m.long(sym["fol_layouts"]), "frames_run": m.long(sym["fol_frames"])}


def scenario_cost(a, report, sym):
    rep = {}
    for label in ("none", "all", "cust"):
        m, _ = rig(a, sym, label)
        rate = m.long(MO.RATE)
        o1, o2 = m.alloc(256), m.alloc(256)
        ubuf = m.alloc(64)
        worst_eval = worst_fol = worst_lvl = 0
        for f in range(8):
            m.write(ubuf, struct.pack(">25H", *[0x3FFF - 64 * k for k in range(25)]))
            m.flush()
            _, li = m.cost(sym["fol_lvl_in"], ubuf)
            m.call(MO.SMOOTHER, MO.SRC)
            _, n = m.cost(sym["mod_eval"], MO.OUT, rate, 0xFFFF, 0, o1, o2, 0)
            _, k = m.cost(sym["fol_frame"])
            worst_eval, worst_fol, worst_lvl = max(worst_eval, n), max(worst_fol, k), max(worst_lvl, li)
        rep[label] = {"mod_eval": worst_eval, "fol_frame": worst_fol, "fol_lvl_in": worst_lvl}
        print(f"    {label}: the evaluator call {worst_eval} instructions, fol_frame {worst_fol}, fol_lvl_in {worst_lvl}",
              flush=True)
    d = abs(rep["all"]["fol_frame"] - rep["none"]["fol_frame"])
    MX.check("constant cost: fol_frame the same with every follower on as with none", d <= 64,
             f"none {rep['none']['fol_frame']}, all {rep['all']['fol_frame']} (the THR branch: one a follower)")
    MX.check(f"fol_frame under {FOL_COST_BOUND:,} instructions a frame", rep["all"]["fol_frame"] < FOL_COST_BOUND,
             f"{rep['all']['fol_frame']} ({rep['all']['fol_frame'] * 1500:,} a second at 1,500 frames)")
    worst = max(r["fol_lvl_in"] for r in rep.values())
    MX.check(f"a levels packet's fol_lvl_in under {LVL_COST_BOUND:,} instructions at its worst (every follower CUST, "
             "22 taps; the same for any masks)", worst < LVL_COST_BOUND and worst - min(r["fol_lvl_in"] for r in rep.values()) <= 64,
             f"{worst} ({worst * 375:,} a second at 375 packets)")
    report["cost"] = rep


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", default=MO.SNAP)
    p.add_argument("--scenario", default="exact,cost")
    p.add_argument("--frames", type=int, default=240)
    p.add_argument("--control", action="store_true")
    p.add_argument("--no-feed", action="store_true", help="packet: send no levels packet (the control: nothing moves)")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    spec = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    sym = {**spec["c_text_symbols"], **spec["layout"]}
    MX.LFO_SYM.update(sym)
    report = {}
    for sc in a.scenario.split(","):
        print(f"  --- {sc} ---", flush=True)
        {"exact": lambda: scenario_exact(a, report, sym), "cost": lambda: scenario_cost(a, report, sym),
         "packet": lambda: scenario_exact(a, report, sym, packet=True)}[sc]()
    report["ok"] = not MX.FAILS
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    print(("FAIL: " + "; ".join(MX.FAILS[:6])) if MX.FAILS else "PASS: follow (" + a.scenario + ")")
    return 1 if MX.FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
