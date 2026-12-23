"""MIDI voices (2026-12-14, csrc/wishes/hooks.S wish_voice_type): the gate's `midivdsp` step, the SHARC runner on this
tree's DSP image (dnfw.waverider.dsp.section7, which dsp-identity ties to the build).

While every track of the playing kit is MIDI, the ColdFire sends type 4 (MIDI) as every voice's type; the voices'
stored sounds keep their synth (no note reaches a voice on a MIDI track). When a track goes off MIDI again (MACHINE
SEL, a kit loaded) each voice's type comes back with the next frame, and a note on the track starts on a voice whose
DSP state is what the synth left before the MIDI stretch, where stock would have rendered it all along.

Voice slot 0 on WAVETONE (FM TONE renders nothing in this runner, its stock run included: measured 2026-12-14, peak
0.0 in every block, so it proves nothing here; the coupled step `midiv` plays FM TONE), every other slot MIDI. Three
frame series, identical but slot 0's type word over the stretch:
  stock   WAVETONE all along (stock's ColdFire);
  midiv   4 over the stretch (this build);
  change  FM TONE over the stretch: stock's own machine change at a note (a voice that held another synth's sound,
          taken by a WAVETONE track's note: the type and the note in one frame, as stock sends them).

  A  fresh: never played; the stretch is blocks 0..A_FLIP-1, then WAVETONE with a note in the same block (A_FLIP).
  B  stale: a note at 1 off at 4 (AMP REL 0: silent long before), the stretch B_MASK, then a note at B_NOTE.
  C  tail (reported, not checked: the edge the hook leaves): a note held from block 1 (no note-off), the stretch
     C_MASK (the last synth track to MIDI while its note sounds), back to WAVETONE at C_MASK[1] with no note.

The DSP takes a type change one block late (measured: the block a type changes in is rendered by the type before).

PASS when no run halts, every slot 0 and main mix block is finite, and for A and B: midiv's slot 0 silent over the
stretch, its note sounds, every block from the note on is bit for bit the `change` run's (a voice back from MIDI plays
its note exactly as stock plays a note that changes a voice's machine), and every block after the note's first is bit
for bit the `stock` run's (the stale state changes nothing a note plays; the note's first block is the change's own
one-block latency, reported with its size).

    DT2_SECTIONS=../sec112 python scripts/sharc_midiv_step.py --image STOCK.syx [--json OUT]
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
AMP_REL = 85                                    # frame index (dnfw.waverider.frame RECORD_FIELDS)
MAIN = (0x268438, 64)                           # the main mix after the block (scripts/sharc_stockout_step.py)
WAVETONE, FM_TONE, MIDI = 1, 0, 4
A_FLIP, A_OFF, A_BLOCKS = 8, 20, 30
B_ON, B_OFF, B_MASK, B_NOTE, B_NOTE_OFF, B_BLOCKS = 1, 4, (12, 22), 22, 32, 40
C_ON, C_MASK, C_BLOCKS = 1, (8, 16), 26


def scenario(name: str):
    """-> (blocks, events(b) -> trig masks or None, in_stretch(b) -> bool, AMP REL 0?, the note's block or None)"""
    if name == "A":
        return (A_BLOCKS, lambda b: (34, 38) if b == A_FLIP else (36, 40) if b == A_OFF else None,
                lambda b: b < A_FLIP, False, A_FLIP)
    if name == "B":
        return (B_BLOCKS, lambda b: ((34, 38) if b in (B_ON, B_NOTE) else (36, 40) if b in (B_OFF, B_NOTE_OFF)
                                     else None), lambda b: B_MASK[0] <= b < B_MASK[1], True, B_NOTE)
    return C_BLOCKS, lambda b: (34, 38) if b == C_ON else None, lambda b: C_MASK[0] <= b < C_MASK[1], False, None


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from sharc_f32 import finite, sounds
    from dnfw.waverider import dsp
    FR, m2 = M.FR, M.m2
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    img = M.Image(dk, dsp.section7(stock))
    sound, machines = M.m4.init_sound(a.image)

    def frames(name, stretch_type):
        """the scenario's frames, slot 0's type word STRETCH_TYPE over the stretch (None: WAVETONE all along)"""
        n, ev, in_stretch, rel0, _ = scenario(name)

        def frame(b):
            f = FR.init_frame(sound, WAVETONE)
            for s in range(16):
                f.put(ROUTE_FRAME + 2 * s, s)
            for i, w in machines.get(WAVETONE, {}).items():
                f.param(0, i, w)
            if rel0:
                f.param(0, AMP_REL, 0)
            if stretch_type is not None and in_stretch(b):
                f.header(FR.MACHINE, 0, stretch_type)
            m = ev(b)
            if m:
                f.trigger(0, masks=m)
            return f.to_bytes()
        return [frame(b) for b in range(n)]

    def run(snap, m2mach, blocks):
        state, slot0, mains, halt = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True), [], [], None
        for b, fb in enumerate(blocks):
            res = M.run_blocks(state, lambda _b, fb=fb: fb, 1)
            if not res.get("ok"):
                halt = f"block {b}: {res.get('halt')}"
                break
            state = res["state"]
            slot0.append(tuple((w or 0) & 0xFFFFFFFF for w in res["buffer_bits"][0][0]))
            mains.append(tuple((m2.word(state.state, MAIN[0] + 4 * i) or 0) & 0xFFFFFFFF for i in range(MAIN[1])))
        return {"slot0": slot0, "main": mains, "halt": halt}

    def f32(w):
        return M.V.bits_f32(w)

    def peak(blocks):
        return max((abs(f32(w)) for blk in blocks for w in blk), default=0.0)

    def differ(x, y, n):
        return [b for b in range(n) if x["slot0"][b] != y["slot0"][b] or x["main"][b] != y["main"][b]]

    def detail(x, y, blocks):
        """per block: (b, slot 0's max |x - y|, its first differing sample, x's and y's slot 0 peak, main's max)"""
        return [(b, max(abs(f32(u) - f32(v)) for u, v in zip(x["slot0"][b], y["slot0"][b])),
                 next((k for k, (u, v) in enumerate(zip(x["slot0"][b], y["slot0"][b])) if u != v), None),
                 peak([x["slot0"][b]]), peak([y["slot0"][b]]),
                 max(abs(f32(u) - f32(v)) for u, v in zip(x["main"][b], y["main"][b]))) for b in blocks]

    checks, numbers = {}, {}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        for name in ("A", "B", "C"):
            n, _, in_stretch, _, note = scenario(name)
            runs = {"stock": run(snap, m2mach, frames(name, None)), "midiv": run(snap, m2mach, frames(name, MIDI))}
            if note is not None:
                runs["change"] = run(snap, m2mach, frames(name, FM_TONE))
            halts = {k: r["halt"] for k, r in runs.items() if r["halt"]}
            checks[f"{name}: every run returns every block"] = not halts
            if halts:
                numbers[name] = {"halts": halts}
                continue
            s, d = runs["stock"], runs["midiv"]
            checks[f"{name}: slot 0 and the main mix finite, every block, every run"] = all(
                finite(x) for r in runs.values() for x in r["slot0"] + r["main"])
            stretch = [b for b in range(n) if in_stretch(b)]
            after = [b for b in range(n) if b > stretch[-1]]
            ds = differ(s, d, n)
            num = {"midiv vs stock: blocks differing": ds,
                   "midiv vs stock (b, slot0 max |diff|, first k, stock peak, midiv peak, main max |diff|)":
                       detail(s, d, ds),
                   "stock peak after the stretch": peak(s["slot0"][b] for b in after),
                   "midiv peak after the stretch": peak(d["slot0"][b] for b in after),
                   "midiv peak over the stretch but its first block": peak(d["slot0"][b] for b in stretch[1:])}
            if note is not None:
                c = runs["change"]
                dc = differ(c, d, n)
                num["midiv vs change: blocks differing"] = dc
                num["change vs stock: blocks differing"] = differ(s, c, n)
                num["change vs stock (b, slot0 max |diff|, first k, stock peak, change peak, main max |diff|)"] = (
                    detail(s, c, differ(s, c, n)))
                checks[f"{name}: midiv's slot 0 silent over the stretch (from its second block: the type's latency)"] = (
                    all(not sounds(d["slot0"][b]) for b in stretch[1:]))
                checks[f"{name}: the note sounds"] = any(sounds(d["slot0"][b]) for b in range(note, min(n, note + 4)))
                checks[f"{name}: from the note on, bit for bit stock's own machine change at a note (the change run)"] = (
                    not [b for b in dc if b >= note])
                checks[f"{name}: after the note's first block, bit for bit stock's (the synth all along)"] = (
                    not [b for b in ds if b > note])
            else:
                num["the cut: slot 0's last sample before the stretch, its first in midiv's stretch"] = (
                    f32(s["slot0"][stretch[0]][-1]), f32(d["slot0"][stretch[1]][0]))
                num["midiv sounds again after the stretch (no note)"] = any(sounds(d["slot0"][b]) for b in after)
                num["stock sounds after the stretch"] = any(sounds(s["slot0"][b]) for b in after)
                num["midiv vs stock after the stretch: max |diff| slot 0"] = max(
                    (abs(f32(x) - f32(y)) for b in after for x, y in zip(s["slot0"][b], d["slot0"][b])), default=0.0)
            numbers[name] = num
            print(f"  {name}: {json.dumps(num, default=str)}", flush=True)
    for c_, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c_, flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c_ for c_, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          "PASS: a voice back from MIDI plays its note bit for bit as stock's own machine change at a note, "
          "and as stock's after the note's first block (fresh and stale)", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
