"""2026-12-09 (issue #7): FILTER 2's cost a voice slot, by TYPE, in the SHARC runner on this tree's DSP image.

    python scripts/sharc_f2_cost.py --image STOCK.syx [--types 1,2,..] [--silent] [--json OUT]

Slots 0..3 play WaveTone on tracks 0..3 (the slot map, as sharc_f2dsp_step.py's frames), a note on START_B and on
TRIG_B (stock's filter-envelope masks 34, 38). Each block is counted on dsp_cost's scale (instructions + 4 L2 + 10
DDR accesses, scripts/sharc_cost.py's way: the whole block, sw 0x1c2712 and all it calls). Every run sends
FILTER 2's words with the MAGIC and the same slot words (PAR, RES 127, DRIV 127, ENV 127, MIX 64: the dear side of
the knobs); only the ON bits differ:

  base      no slot ON (FILTER 2's fixed pass: the 16 envelopes, as a running DN2 sends its words)
  TYPE k    slots 0..3 ON at TYPE k                -> (block - base) / 4 = one voice slot of TYPE k
  --silent  slots 4..7 ON (DIOD), WaveTone, never triggered, against the same frames with nothing ON: what an ON
            slot costs with no note (wr_f2 runs on every ON slot: its ON bit is its track's, csrc/filter2/f2.c)

`steady` = the mean of STEADY_B, `trig` = the max of the blocks after the second note (its reset: a block after the
note, filter2.md), `start` = the max after the first. (2026-12-26, the 2.1 price: each TYPE at its worst corner) --freq
sets FILTER 2's cutoff (50 until then), --hold N plays the second note N blocks later: the held note's blocks 4..N+3 are
`steady` (a resonant note held long, its states grown), `held_max` their max. The combs (TYPE 4, 6) clear their 32 KB ring for 16 blocks
after a new TYPE (the slot dry meanwhile): their schedule starts WARM blocks later. Nothing is judged: numbers for
scripts/dsp_cost_fx.py's F2 rows (gen_load_table.py, dnfw.load "f2").
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track (sharc_f2dsp_step)
SOUNDING = range(4)
SILENT = range(4, 8)
NOTES = (1, 8)                                  # relative to the schedule's start
START_B, STEADY_B, TRIG_B = (1, 2, 3), (4, 5, 6, 7), (8, 9, 10)
BLOCKS = 11
COMB_WARM = 18                                  # (> the 16 blocks of ring clear a comb took until 2026-12-10)
COMBS = (4, 6)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    ap.add_argument("--digikit", type=pathlib.Path,
                    default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    ap.add_argument("--types", default="1,2,3,4,5,6,7,8,9,10,11")
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--ser", action="store_true", help="SER instead of PAR on the ON slots")
    ap.add_argument("--g", type=int, default=32, help="the type's third knob (ANALOG: MODE; 32 LP24)")
    ap.add_argument("--res", type=int, default=127)
    ap.add_argument("--freq", type=float, default=50.0, help="FILTER 2's cutoff, 0..127 (50 until 2026-12-26)")
    ap.add_argument("--hold", type=int, default=4, help="blocks between the notes' held part (4: as before)")
    ap.add_argument("--fixed", action="store_true", help="also slot 0 alone ON: splits FILTER 2 ON's once-a-block part "
                                                          "from a slot's (4 ON = FIXED + 4 s, 1 ON = FIXED + s)")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    global NOTES, STEADY_B, TRIG_B, BLOCKS
    if a.hold != 4:                             # (the second note later: the held note's blocks grow)
        NOTES, STEADY_B = (1, 4 + a.hold), tuple(range(4, 4 + a.hold))
        TRIG_B, BLOCKS = tuple(range(5 + a.hold, 8 + a.hold)), 8 + a.hold
    import dsp_cost as DC
    import sharc_waverider_m5 as M
    from dnfw.filter2 import design as D
    from dnfw.waverider import dsp
    FR, m2 = M.FR, M.m2
    DC._install()
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    # (2026-12-21) FILTER 2's pass and the A2 models are genies since 2.0 (loader F2_UNITS): their units LIVE as the loader
    # leaves them (dnfw.waverider.loader preloaded), as sharc_f2dsp_step's runs; on the bare image every slot left wr_f2 as
    # it came, so every TYPE measured the same few hundred instructions
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))
    if "f2" not in dsp.objects():
        print("FAIL: this tree's DSP image has no f2.asm")
        return 1
    sound, machines = M.m4.init_sound(a.image)
    pkt = D.pkt_ddr()
    t0 = time.time()

    def frame_of(warm, silent):
        def frame(b):
            f = M.base_frame(sound, machines, t0=4, trigger=False)
            for s in range(16):
                f.put(ROUTE_FRAME + 2 * s, s)
            for s in (list(SOUNDING) + (list(SILENT) if silent else [])):
                f.header(FR.MACHINE, s, 1)
                for i, w in machines.get(1, {}).items():
                    f.param(s, i, w)
                f.header(FR.NOTE, s, 0x3000 + 0x300 * s)
                if s in SOUNDING and b - warm in NOTES:
                    f.trigger(s, masks=(34, 38))
            return f.to_bytes()
        return frame

    def words(on, typ):
        knobs = dict(freq=a.freq, res=a.res, typ=typ, g=a.g, env=127, key=64, drive=127, mix=64, sus=90, rel=60)
        par = 0 if a.ser else on
        out = [D.MAGIC | 1, (on & 0xFFFF) | (par & 0xFFFF) << 16]     # (PAR on every ON slot unless --ser)
        for s in range(16):
            out += list(D.pack_slot(**knobs))
        return out

    M.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        counts, undo = M._count_memory()

        def run(ws, warm, silent=False):
            init = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
            for k, w in enumerate(ws):
                m2.poke(init.state, pkt + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
            state, out, fb = init, [], frame_of(warm, silent)
            for b in range(warm + BLOCKS):
                for k in ("L1", "L2", "DDR"):
                    counts[k] = 0
                counts["on"] = True
                rr = M.run_blocks(state, lambda _b, b=b: fb(b), 1)
                counts["on"] = False
                if not rr.get("ok"):
                    raise RuntimeError(f"block {b}: {rr.get('halt')}")
                out.append(DC.est([rr["instructions"], counts["L2"], counts["DDR"]]))
                state = rr["state"]
            return out[warm:]

        def row(d, n):
            per = [x / n for x in d]
            return {"steady": round(sum(per[b] for b in STEADY_B) / len(STEADY_B)),
                    "held_max": round(max(per[b] for b in STEADY_B)),
                    "trig": round(max(per[b] for b in TRIG_B)), "start": round(max(per[b] for b in START_B)),
                    "blocks": [round(x) for x in per]}
        rep = {"image_section7": img.sha, "slots": len(SOUNDING), "rows": {}, "base": {},
           "knobs": {"par": not a.ser, "g": a.g, "res": a.res, "freq": a.freq, "hold": a.hold}}
        try:
            types = [int(x) for x in a.types.split(",") if x.strip()]
            for warm in sorted({COMB_WARM if t in COMBS else 0 for t in types}):
                base = run(words(0, 10), warm)
                rep["base"][str(warm)] = [round(x) for x in base]
                for t in types:
                    if (COMB_WARM if t in COMBS else 0) != warm:
                        continue
                    d4 = [x - q for x, q in zip(run(words(0xF, t), warm), base)]
                    r = row(d4, len(SOUNDING))
                    name = D_name(t)
                    if a.fixed:
                        d1 = [x - q for x, q in zip(run(words(0x1, t), warm), base)]
                        slot = [(x4 - x1) / 3 for x4, x1 in zip(d4, d1)]
                        r = {**row(slot, 1), "fixed": round(sum(x1 - s_ for x1, s_ in zip(d1, slot)) / len(d1)),
                             "with_fixed_over_4": r}
                    rep["rows"][f"F2 {t} {name}"] = r
                    print(f"  TYPE {t:2d} {name:14s} steady {r['steady']:6,d}  trig {r['trig']:6,d}  start {r['start']:6,d}"
                          + (f"  fixed {r['fixed']:6,d}" if a.fixed else "")
                          + f"   ({round(time.time() - t0)} s)", flush=True)
            if a.silent:
                off = run(words(0, 10), 0, silent=True)
                on = run(words(0xF0, 10), 0, silent=True)
                r = row([x - q for x, q in zip(on, off)], len(SILENT))
                rep["rows"]["silent DIOD (ON, no note)"] = r
                print(f"  silent DIOD ON, no note: steady {r['steady']:6,d}  trig {r['trig']:6,d}", flush=True)
        finally:
            undo()
    rep["seconds"] = round(time.time() - t0)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    print(f"done, {rep['seconds']} s")
    return 0


def D_name(t: int) -> str:
    """FILTER 2's TYPE t -> its name (filter 1's type, or filter 1's ANALOG machine's model)"""
    from dnfw.engines.analog2.filters import design as A2D
    from dnfw.filter2 import design as F2D
    from dnfw.waverider.msel import FILTER_NAMES
    if t in F2D.STOCK_TYPES:
        return FILTER_NAMES[F2D.cf_type(t)]
    return A2D.TYPES[F2D.cf_type(t)] if t in F2D.A2_TYPES else "OFF"


if __name__ == "__main__":
    sys.exit(main())
