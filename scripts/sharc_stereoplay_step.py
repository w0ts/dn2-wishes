# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stereo samples from the tracks (dnfw.sampler.stereo) in the build's own DSP image, in the SHARC runner: 16 voices, wr_smp entered from
PERC and left for the RIFT walk, as on the DSP.

sides    sixteen tracks over every sample machine and every pool format, a note on all at block 1, at block NOTE a second one with
         some of the pool's entries rewritten to another format. Three runs of the same frames: the pool as it is, its stereo samples'
         left sides as mono ones, their right sides. Each block: the mask is exactly the voices with a right side; such a voice's
         buffer is the left run's word for word, its right block the right run's; a voice with no right path has the sides' mean; a
         mono sample's voice is the same in all three.
whole    the same three runs, after the voice chain, stock's amp and pan (the engine's end): such a track's left output is the left
         run's, its right output the right run's, word for word; a mono sample's track is the same in all three.
control  the same with one frame of one right side changed: it must be seen, in the reader and after the chain.
cost     the block's instructions and memory reads, wr_smp's entry to its end, for sixteen equal voices.

    python scripts/sharc_stereoplay_step.py --image STOCK.syx --digikit DIR [--save F] [--against F]

(on code generated with both switches). --save writes the mono pool's buffers to a file, --against compares them with such a file:
made by an image without the switches, it shows that a mono sample's words are not changed by them."""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from dnfw.sampler import machines as SM          # noqa: E402

NOTE, BLOCKS, FRAMES = 4, 7, 9000
PANNED = 0x258F68                               # the tracks after chain and pan, 0x100 bytes each: 32 left, 32 right (sharc_stockout_step.TRACKS_A)
F32, I16, I16S = 0, SM.FMT_I16, SM.FMT_I16S
A2_FILTER = 8
# a track: (machine, its format, its format from block NOTE on, controls, "insert" / "filter" / "")
TRACKS: tuple[tuple[str, int, int, dict, str], ...] = (
    ("ONESHOT", I16S, I16S, {}, ""), ("SLICE", I16S, I16S, {"SLICE": 6}, ""), ("GRID", I16S, I16S, {}, ""),
    ("WERP", I16S, I16S, {}, ""), ("REPITCH", I16S, I16S, {}, ""), ("STRETCH", I16S, I16S, {}, ""),
    ("ONESHOT", I16S, I16S, {}, "filter"), ("ONESHOT", I16S, I16S, {}, "insert"), ("ONESHOT", F32, F32, {}, ""),
    ("ONESHOT", I16, I16, {}, ""), ("ONESHOT", I16S, I16, {}, ""), ("ONESHOT", I16, I16S, {}, ""),
    ("ONESHOT", I16S, F32, {}, ""), ("ONESHOT", I16S, I16S, {"LEN": 2, "PLAY": 80}, ""), ("STRETCH", I16, I16, {}, ""),
    ("ONESHOT", I16S, I16, {}, "insert"))
EQUAL = {"ONESHOT mono": ("ONESHOT", I16, I16, {}, ""), "ONESHOT stereo": ("ONESHOT", I16S, I16S, {}, ""),
         "mono over stereo": ("ONESHOT", I16S, I16, {}, ""), "stereo over mono": ("ONESHOT", I16, I16S, {}, ""),
         "stereo, no right path": ("ONESHOT", I16S, I16S, {}, "filter"), "STRETCH mono": ("STRETCH", I16, I16, {}, ""),
         "STRETCH stereo": ("STRETCH", I16S, I16S, {}, ""),
         "loop of 100 frames, stereo": ("ONESHOT", I16S, I16S, {"LEN": 2, "PLAY": 80}, "")}


BROADCAST = "broadcast load (G19)"


def stereo_frames(tracks, b: int) -> int:
    """the frames the stereo reader copies in block B at note 60: 64 half steps and the 6 taps, once a stereo note that sounds"""
    notes = sum((1 <= b <= NOTE and t[1] == I16S) + (b >= NOTE and t[2] == I16S) for t in tracks)
    return notes * (32 + 2 + 6)


def two_sides(seed: int):
    g = random.Random(seed)
    w = 0.01 + 0.003 * seed
    return tuple([0.5 * math.sin(f * w * k) + 0.1 * g.uniform(-1, 1) for k in range(FRAMES)] for f in (1.0, 2.3))


def pool(tracks, side: str, wrong: bool) -> tuple[bytes, list[bytes]]:
    """(the pool: track T's sample in slot T, its later one in slot 16 + T, the directory entries of those). SIDE "both": the stereo
    ones stereo; "left", "right": mono, that side"""
    from dnfw.sampler import live as SL
    samples, fmts = [], []
    for later in (0, 1):
        for t, track in enumerate(tracks):
            left, right = two_sides(t + 16 * later)
            fmt = track[1 + later]
            if fmt == I16S and side == "both":
                if wrong and t == 0:
                    right = right[:70] + [right[70] + 1 / 256] + right[71:]
                samples.append(list(zip(left, right, strict=True)))
            else:
                samples.append(right if fmt == I16S and side == "right" else left)
                fmt = I16 if fmt == I16S else fmt
            fmts.append(fmt)
    slices = [[(1000 * k, 1000 * (k + 1), 1000 * k) for k in range(8)]] * 32
    data = SL.pool_bytes(samples, SM.POOL_DDR, [1.0] * 32, fmts, slices=slices)
    return data, [data[8 + 16 * k:24 + 16 * k] for k in range(16, 32)]


def frames(H, bench, tracks):
    """b -> the frame's bytes"""
    M5 = H.M5
    words = [M5.smp_words({SM.SAMP_REC: t + 1, **{getattr(SM, k + "_REC"): v for k, v in track[3].items()}})
             for t, track in enumerate(tracks)]
    types = [SM.TYPE_OF[track[0]] for track in tracks]

    def fb(b):
        f = M5.base_frame(bench.sound, bench.machines, t0=types[0], overrides=words[0], trigger=b in (1, NOTE),
                          others=dict(enumerate(types[1:], 1)), trigger_others=True)
        for t in range(1, 16):
            f.header(M5.FR.NOTE, t, 0x3C00)
            for slot, w in words[t].items():
                f.param(t, slot, w)
        return f.to_bytes()
    return fb


def play(image, digikit, tracks, side: str, wrong: bool = False) -> dict:
    """{"blocks": [(mask, [each slot's buffer], [each slot's right block])], "costs": [(instructions, L2, DDR)]} or {"halt": why}"""
    import prof_stock_hotspots as H

    from dnfw.engines.analog2.filters import program as A2F
    from dnfw.inserts import program as INS
    from dnfw.perc import program as PP
    from dnfw.sampler import live as SL
    from dnfw.waverider import dsp
    bench = H.Bench(image, digikit)
    M5, m2, m4, fx, prof = H.M5, H.M5.m2, H.m4, H.fx, bench.prof
    state = M5.init_on(bench.snap, bench.m2mach, M5.Image(bench.dk, dsp.section7(M5.m1.dn2_section7(image))))
    right, fb = SL.layout().right, frames(H, bench, tracks)
    data, later = pool(tracks, side, wrong)
    out: list[tuple] = []
    costs: list[tuple] = []
    panned: list[list] = []

    def put(r, at, raw):
        for k in range(0, len(raw), 4):
            m2.poke(r.state, at + k, struct.unpack_from("<I", raw, k)[0])

    def before(r, b):
        if b == 0:
            put(r, SM.POOL_DDR, data)
        if b == NOTE:
            for t in range(16):
                put(r, SM.POOL_DDR + 8 + 16 * t, later[t])
        for t in range(16):
            m2.poke(r.state, INS.PRE_TAB + 4 * t, int(tracks[t][4] == "insert"))
        for k in range(0, 16, 2):
            m2.poke(r.state, A2F.ROUTE + 2 * k, k | (k + 1) << 16)      # slot k plays track k (the runner's frames leave zeros)
            m2.poke(r.state, A2F.FTYPE + 2 * k, sum((A2_FILTER if tracks[k + h][4] == "filter" else 1) << 16 * h for h in (0, 1)))

    for b in range(BLOCKS):
        fix = M5.fixups({})
        r = m4.unpack_call(state, fb(b))
        got = fx.run(r, 40_000_000, fix, stop_at=(dsp.SMP_SW,))
        if got[0] != "stop":
            return {"halt": f"block {b}, before wr_smp: {got[0]} {getattr(got[1], 'reason', got[1])}"}
        before(r, b)
        prof.mem.clear()
        twice = fix.counts[BROADCAST]
        prof.on = True
        got = fx.run(r, 40_000_000, fix, stop_at=(dsp.RIFT_SW,))
        prof.on = False
        if got[0] != "stop":
            return {"halt": f"block {b}, in wr_smp: {got[0]} {getattr(got[1], 'reason', got[1])} at {r.state.pc_sw:#x}"}
        l2, ddr = (sum(v[k] for v in prof.mem.values()) for k in (1, 2))
        shared = fix.counts[BROADCAST] - twice               # (one read on the DSP, two in the runner: the frames' in DDR, the rest L2)
        frames_read = min(shared, stereo_frames(tracks, b))
        l2, ddr = l2 - (shared - frames_read), ddr - frames_read
        costs.append((got[2], l2, ddr, round(got[2] + 0.9 * (4 * l2 + 10 * ddr))))

        def words(a, r=r):
            return [(m2.word(r.state, a + 4 * k) or 0) & 0xFFFFFFFF for k in range(32)]
        out.append((m2.word(r.state, right.mask) if right else 0,
                    [words(m2.word(r.state, PP.BUFFERS + 4 * s)) for s in range(16)],
                    [words(right.blocks + 0x80 * s) if right else [] for s in range(16)]))
        got = fx.run(r, 40_000_000, fix)
        if not (got[0] == "halt" and got[1].pc_sw == m4.UNPACK_RETURN):
            return {"halt": f"block {b}, after wr_smp: {got[0]} {getattr(got[1], 'reason', got[1])}"}
        panned.append([[(m2.word(r.state, PANNED + 0x100 * s + 0x80 * side_ + 4 * k) or 0) & 0xFFFFFFFF for k in range(32)]
                       for s in range(16) for side_ in (0, 1)])
        state = r
    return {"panned": panned, "blocks": out, "costs": costs}


def _floats(words):
    return struct.unpack(f"<{len(words)}f", struct.pack(f"<{len(words)}I", *words))


def sounding(track, b: int) -> set:
    """the formats of the notes that sound in block B"""
    return ({track[1]} if 1 <= b <= NOTE else set()) | ({track[2]} if b >= NOTE else set())


def compare(both: dict, left: dict, right: dict) -> list[str]:
    """what is not as it must be"""
    bad = []
    for b, (x, lo, hi) in enumerate(zip(both["blocks"], left["blocks"], right["blocks"], strict=True)):
        want = 0
        for t, track in enumerate(TRACKS):
            stereo = I16S in sounding(track, b)
            path = not track[4]                 # (STRETCH too since 2026-12-25: its splices, shared by the sides, come after BLOCKS)
            a, l2, r2 = x[1][t], lo[1][t], hi[1][t]
            if stereo and path:
                want |= 1 << t
                if a != l2 or x[2][t] != r2:
                    bad.append(f"block {b} track {t} {track[0]}: a side is not the mono reader's")
            elif stereo:
                if any(abs(p - 0.5 * (q + s)) > 1e-6 for p, q, s in zip(*map(_floats, (a, l2, r2)), strict=True)):
                    bad.append(f"block {b} track {t} {track[0]}: not the two sides' mean")
            elif not a == l2 == r2:
                bad.append(f"block {b} track {t} {track[0]}: a mono sample's voice changed")
            if b in (2, NOTE, BLOCKS - 1) and track[0] != "WERP" and not any(w & 0x7FFFFFFF for w in a):
                bad.append(f"block {b} track {t} {track[0]}: silent")
        if x[0] != want:
            bad.append(f"block {b}: the mask is {x[0]:#x}, not {want:#x}")
    return bad


def compare_whole(both: dict, left: dict, right: dict) -> list[str]:
    """the tracks' outputs that are not as they must be"""
    bad = []
    for b, (x, lo, hi) in enumerate(zip(both["panned"], left["panned"], right["panned"], strict=True)):
        for t, track in enumerate(TRACKS):
            stereo = I16S in sounding(track, b)
            if stereo and track[4]:
                continue                        # the mean of the sides: in neither run
            for side, run in ((0, lo), (1, hi if stereo else lo)):
                if x[2 * t + side] != run[2 * t + side]:
                    n = sum(p != q for p, q in zip(x[2 * t + side], run[2 * t + side], strict=True))
                    bad.append(f"block {b} track {t} {track[0]} {'LR'[side]}: {n} words are not the mono run's")
            if b in (NOTE - 1, BLOCKS - 1) and track[0] != "WERP" and not all(any(w & 0x7FFFFFFF for w in x[2 * t + s]) for s in (0, 1)):
                bad.append(f"block {b} track {t} {track[0]}: silent after the pan")
    return bad


def one(job):
    image, digikit, tracks, side, wrong = job
    return play(image, digikit, tracks, side, wrong)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--save", type=pathlib.Path)
    ap.add_argument("--against", type=pathlib.Path)
    ap.add_argument("--only", choices=("sides", "mono", "cost"))
    a = ap.parse_args()
    from dnfw.sampler import stereo
    names = {"sides": ("both", "left", "right", "wrong"), "mono": ("left",), "cost": ()}.get(a.only or "", ("both", "left", "right", "wrong"))
    equal = {n: t for n, t in EQUAL.items() if a.only in (None, "cost") and (stereo.on() or I16S not in t[1:3])}
    if not stereo.on() and names != ("left",) and a.only != "cost":
        raise SystemExit("not a build with DN2_CHAIN=1 and DN2_STEREO=1 (only --only mono and cost run without)")
    jobs = [(a.image, a.digikit, TRACKS, "both" if n == "wrong" else n, n == "wrong") for n in names]
    jobs += [(a.image, a.digikit, (t,) * 16, "both", False) for t in equal.values()]
    with ProcessPoolExecutor(a.jobs) as ex:
        res = dict(zip([*names, *equal], ex.map(one, jobs), strict=True))
    halts = {n: r["halt"] for n, r in res.items() if "halt" in r}
    for n, why in halts.items():
        print(f"FAIL {n}: {why}")
    if halts:
        return 1
    ok = True
    if "both" in res:
        for name, run in (("sides", "both"), ("control", "wrong")):
            bad = compare(res[run], res["left"], res["right"])
            good = bool(bad) == (name == "control") and all("track 0 " in x for x in bad)
            ok &= good
            print(f"{'PASS' if good else 'FAIL'} {name}: {len(bad)} differences {bad[:4]}")
            bad = compare_whole(res[run], res["left"], res["right"])
            good = bool(bad) == (name == "control") and all("track 0 " in x for x in bad)
            ok &= good
            print(f"{'PASS' if good else 'FAIL'} {name}, whole path: {len(bad)} differences {bad[:6]}")
    if "left" in res:
        words = [x[1] for x in res["left"]["blocks"]]
        if a.save:
            a.save.write_text(json.dumps(words), encoding="utf-8")
        if a.against:
            same = json.loads(a.against.read_text(encoding="utf-8")) == words
            ok &= same
            print(f"{'PASS' if same else 'FAIL'} the mono pool's buffers against {a.against.name}: {'every word' if same else 'they differ'}")
    for n in equal:
        rows = res[n]["costs"]
        print(f"cost, 16 x {n} (instructions, L2, DDR, estimate a block): held {rows[NOTE - 1]}, the second note's block {rows[NOTE]}, worst "
              f"{max(rows)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
