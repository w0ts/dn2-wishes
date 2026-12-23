"""Our machines with their own filter skip stock's filter 1 (2026-11-29, the User; dnfw.waverider.ownfilter,
docs/design/machines/own-filter.md): the gate's `ownfilter` step, the SHARC runner on this tree's DSP image.

Each of TB-303, JUNO and ANALOG 2 (those in the build) plays on voice slots 0..5 (each slot its own track, the slot
map), a note on blocks 1 and 8, slot s on the ColdFire filter type s (stock's six). The same frames are run again
with every slot on filter type 6 (the unpack's "no filter"). A last run puts WaveTone on slots 0..5 (types 0..5) and
the three machines on slots 6..8 (type 3, COMB-). PASS when:

  1. from block 1 on (the unpack maps the frame copy of the block before: one block late, as stock's own mapping),
     every slot's buffer at the AMP stage's input (sw 0x1c99b8) and the main mix are, bit for bit, the type-6 run's;
  2. every slot's DSP filter number (record +0x1dc) is 0 from block 1 on;
  3. the WaveTone slots keep stock's filter: their DSP filter number is stock's mapping of their type (1 3 2 4 5 6)
     every block, their frame copy's FILTER header is their type; the machines' slots 6..8 read 0 from block 1;
  4. control: in the WaveTone run, slot 0 (MULTI-MODE) sounds and differs from the same run on type 6 (the filter acts);
  5. no run halts.

    DT2_SECTIONS=../sec112 python scripts/sharc_ownfilter_step.py --image STOCK.syx [--json OUT] [--blocks N]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track
NOTES = (1, 8)
MAIN = (0x268438, 64)                           # the main mix after the block (scripts/sharc_stockout_step.py)
REC_FILTER = 0x1DC                              # the record's DSP filter number (dnfw.waverider.frame.FILTER)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=10)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from sharc_f32 import sounds
    from dnfw.mnm import machines as MM
    from dnfw.filter2 import design as D
    from dnfw.waverider import dsp
    from dnfw.waverider import ownfilter as OF
    FR, m2, V = M.FR, M.m2, M.V
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))   # (2.0 stage 4) the wishes lamp's engines LIVE (dnfw.waverider.loader)
    sound, machines = M.m4.init_sound(a.image)
    names = [n for n in OF.OWN_FILTER_NAMES if n in MM.NAMES]
    if not names or not OF.built_types():
        print("FAIL: none of the own-filter machines is in this build")
        return 1
    wave = (1, machines.get(1, {}))

    def mach(n):
        k = MM.NAMES.index(n)
        return MM.TYPES[k], M.mnm_words(k)

    def frame(b, slots):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s, ((ty, words), cf) in slots.items():
            f.header(FR.MACHINE, s, ty)
            for i, w in words.items():
                f.param(s, i, w)
            f.header(FR.FILTER, s, cf)
            f.header(FR.NOTE, s, 0x3C00)
            if b in NOTES:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    def run(slots):
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        rows = []
        for b in range(a.blocks):
            cur = {}

            def at_amp(r):                     # (FILTER 2's return: the AMP stage's input, every slot)
                if "bufs" in cur:
                    return
                bp = [m2.word(r.state, V.TRACK_BUFFERS + 4 * s) or 0 for s in range(16)]
                cur["bufs"] = [[m2.word(r.state, bp[s] + 4 * i) or 0 for i in range(M.BLOCK)] for s in range(16)]
                cur["dspf"] = [m2.word(r.state, V.track_record(s) + REC_FILTER) for s in range(16)]
            res = M.run_blocks(state, lambda _b, b=b: frame(b, slots), 1, extra_hooks={D.RESUME_SW: at_amp})
            if not res.get("ok") or "bufs" not in cur:
                return {"halt": f"block {b}: {res.get('halt') or 'the AMP stage not reached'}", "rows": rows}
            state = res["state"]
            cur["main"] = [m2.word(state.state, MAIN[0] + 4 * i) or 0 for i in range(MAIN[1])]
            cur["fhdr"] = [M.frame_word(state.state, FR.header_offset(FR.FILTER, s)) for s in range(16)]
            rows.append(cur)
        return {"halt": None, "rows": rows}

    checks, numbers = {}, {}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        for n in names:
            t = mach(n)
            ra = run({s: (t, s) for s in range(6)})
            rb = run({s: (t, OF.NO_FILTER) for s in range(6)})
            checks[f"5. {n}: every block returns"] = ra["halt"] is None and rb["halt"] is None
            if ra["halt"] or rb["halt"]:
                numbers[n] = {"halt": ra["halt"] or rb["halt"]}
                continue
            A, B = ra["rows"], rb["rows"]
            diff = [(b, s) for b in range(1, a.blocks) for s in range(6) if A[b]["bufs"][s] != B[b]["bufs"][s]]
            mdiff = [b for b in range(1, a.blocks) if A[b]["main"] != B[b]["main"]]
            notzero = [(b, s, A[b]["dspf"][s]) for b in range(1, a.blocks) for s in range(6) if A[b]["dspf"][s] != 0]
            loud = [s for s in range(6) if any(sounds(A[b]["bufs"][s]) for b in range(a.blocks))]
            checks[f"1. {n}, types 0..5: every slot at the AMP stage == type 6's, bit for bit, from block 1"] = not diff
            checks[f"1. {n}: the main mix == type 6's, from block 1"] = not mdiff
            checks[f"1. {n}: every slot sounds (not a silent pass)"] = len(loud) == 6
            checks[f"2. {n}: the DSP filter number is 0 from block 1"] = not notzero
            numbers[n] = {"differing (block, slot)": diff[:12], "main differing": mdiff, "dsp filter not 0": notzero[:12],
                          "block 0 dsp filter": A[0]["dspf"][:6], "sounding slots": loud}
        mixed = {s: (wave, s) for s in range(6)}
        mixed.update({6 + k: (mach(n), 3) for k, n in enumerate(names)})
        rw = run(mixed)
        rc = run({**{s: (wave, OF.NO_FILTER) for s in range(6)}, **{6 + k: (mach(n), 3) for k, n in enumerate(names)}})
    checks["5. WaveTone + the machines: every block returns"] = rw["halt"] is None and rc["halt"] is None
    if rw["halt"] is None and rc["halt"] is None:
        W, C = rw["rows"], rc["rows"]
        want = [FR.FILTER_TO_DSP[s] for s in range(6)]
        bad_w = [(b, W[b]["dspf"][:6]) for b in range(a.blocks) if W[b]["dspf"][:6] != want]
        bad_h = [(b, W[b]["fhdr"][:6]) for b in range(a.blocks) if W[b]["fhdr"][:6] != list(range(6))]
        bad_m = [(b, W[b]["dspf"][6:6 + len(names)]) for b in range(1, a.blocks)
                 if any(x != 0 for x in W[b]["dspf"][6:6 + len(names)])]
        acts = [b for b in range(a.blocks) if W[b]["bufs"][0] != C[b]["bufs"][0]]
        snd = [b for b in range(a.blocks) if sounds(W[b]["bufs"][0])]
        checks["3. WaveTone, types 0..5: the DSP filter number is stock's mapping, every block"] = not bad_w
        checks["3. WaveTone: the frame copy's FILTER header untouched, every block"] = not bad_h
        checks["3. the machines beside them (COMB-): the DSP filter number 0 from block 1"] = not bad_m
        checks["4. control: WaveTone's MULTI-MODE sounds and differs from type 6 (the filter acts)"] = (
            len(acts) >= a.blocks // 2 and len(snd) >= a.blocks // 2)
        numbers["WaveTone"] = {"dsp filter wrong": bad_w[:5], "header wrong": bad_h[:5], "machines not 0": bad_m[:5],
                               "slot 0 acting blocks": acts, "slot 0 sounding blocks": snd}
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: {', '.join(names)} on stock's six filters play as on no filter, bit for bit, from the next block; "
          f"WaveTone keeps its filter ({a.blocks} blocks)", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
