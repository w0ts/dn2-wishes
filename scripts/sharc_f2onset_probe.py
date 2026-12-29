"""FILTER 2 at a note's start (2026-12-26, the User's DN2: 20-50 ms of a note UNFILTERED, then FILTER 2 engages; rc2 and
main): a probe in the SHARC runner on this tree's DSP image, FILTER 2 LOWPASS 4 at a low cutoff on a stock machine.

Slots (slot s plays track s, all the same machine, one note at block NOTE):
  0  FILTER 2 LP4 FREQ F, ON from block 0 (the words there long before the note)
  1  FILTER 2 OFF, filter 1 LP4 FREQ F (the reference: filtered from the first sample)
  2  FILTER 2 OFF, filter 1 open (the reference: unfiltered)
  3  FILTER 2 LP4, ON from block NOTE (the words with the note)
  4  FILTER 2 LP4, ON from block NOTE + 2
  5  FILTER 2 LP4, ON from block NOTE + 8
Printed per block from the note: each slot's RMS at wr_f2's exit, and the samples of slots 0, 3, 4, 5 that are nearer the
unfiltered reference (slot 2) than the filtered one (slot 1).

    DT2_SECTIONS=../sec112 python scripts/sharc_f2onset_probe.py --image STOCK.syx [--machine 0] [--freq 20] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A
LP4 = 2
PARAM_FREQ = 67
NOTE = 4
ON_AT = {0: 0, 3: NOTE, 4: NOTE + 2, 5: NOTE + 8}
SLOTS = (0, 1, 2, 3, 4, 5)


def f32(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--machine", type=int, default=0, help="the stock machine type (0 FM TONE, 1 WAVETONE)")
    p.add_argument("--freq", type=int, default=20)
    p.add_argument("--blocks", type=int, default=NOTE + 60)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.filter2 import design as D
    from dnfw.waverider import dsp
    from dnfw.waverider import loader as LD
    FR, m2, fx = M.FR, M.m2, M.fx
    dk = M.m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))
    sound, machines = M.m4.init_sound(a.image)

    def frame(b):
        f = M.base_frame(sound, machines, t0=a.machine, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s in SLOTS:
            f.header(FR.MACHINE, s, a.machine)
            for i, w in machines.get(a.machine, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00)
            if s == 1:
                f.header(FR.FILTER, s, D.cf_type(LP4))
                f.param(s, PARAM_FREQ, a.freq << 8)
            if b == NOTE:
                f.trigger(s)
        return f.to_bytes()

    def words(b):
        on = sum(1 << s for s, at in ON_AT.items() if b >= at)
        w = [D.MAGIC | (b & 0xFFFF), on]
        for s in range(16):
            if s in ON_AT and b >= ON_AT[s]:
                w += list(D.pack_slot(freq=float(a.freq), res=0, env=64, key=0, drive=0, mix=127, typ=LP4, g=0))
            else:
                w += [0] * D.SLOT_PKT
        return w

    rows = []
    near = {s: 0 for s in ON_AT}
    first_ok = {}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        bufp = [m2.word(state.state, D.BUFFERS + 4 * s) or 0 for s in range(16)]
        for b in range(a.blocks):
            for k, w in enumerate(words(b)):
                m2.poke(state.state, D.pkt_ddr() + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
            cur = {}

            def at_end(r):
                cur["out"] = {s: [f32(m2.word(r.state, bufp[s] + 4 * i) or 0) for i in range(32)] for s in SLOTS}
                cur["hold"] = {s: [m2.word(r.state, D.STATE + D.SLOT_BYTES * s + 4 * k) or 0 for k in (D.HOLD, D.TTAG)] for s in ON_AT}
            rr = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={D.RESUME_SW: at_end})
            if not rr.get("ok") or "out" not in cur:
                print(f"block {b}: halt {rr.get('halt')}", flush=True)
                break
            state = rr["state"]
            o = cur["out"]
            rms = {s: math.sqrt(sum(x * x for x in o[s]) / 32) for s in SLOTS}
            row = {"block": b, "rms": {s: float(f"{v:.4g}") for s, v in rms.items()}, "hold": cur["hold"]}
            if b >= NOTE:
                for s in ON_AT:
                    n = sum(1 for i in range(32) if abs(o[s][i] - o[2][i]) < abs(o[s][i] - o[1][i]))
                    near[s] += n
                    row[f"near_dry_{s}"] = n
                    if s not in first_ok and rms[2] > 0 and abs(rms[s] - rms[1]) <= 0.1 * rms[1] + 1e-9 and n == 0:
                        first_ok[s] = b
            rows.append(row)
            print(json.dumps(row), flush=True)
    res = {"machine": a.machine, "freq": a.freq, "note_block": NOTE, "on_at": ON_AT,
           "samples nearer the dry reference than the filtered one, from the note": near,
           "first block like the filtered reference": first_ok, "rows": rows}
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
