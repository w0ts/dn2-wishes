# SPDX-License-Identifier: AGPL-3.0-or-later
"""A stereo sample through FILTER 2 in the build's own DSP image, in the SHARC runner (docs/design/dsp-load/voice-chain.md, "FILTER 2 in
stereo"): whole blocks, from the frame to the output, with nothing patched in: the sampler, wr_f2cap, the voice chain, FILTER 2's unit as
the loader places it.

Sixteen tracks: twelve play a stereo sample through FILTER 2, one plays one without it, three play a mono one (two of them through FILTER 2).
Three runs of the same frames: the pool as it is, its stereo samples' left sides as mono ones, their right sides. Where FILTER 2 gives the
chain back its registers, each block: a stereo voice's buffer is the left run's, word for word, and its right block the right run's buffer;
a mono voice's buffer is the same in all three. The right run is a mono voice through today's mono FILTER 2.

serial, parallel   each voice its type and settings, all eleven types; a second note at block NOTE
moves              types, settings, series or parallel and ON change every two blocks
release            the frames stop: every voice of ours fades out and is held silent (dnfw.perc.fresh, in wr_f2's exit); half of them get
                   a note while they fade, the others from silence, some a mono sample over a stereo one or the reverse
control            (serial) one frame of one right side changed: it must be seen, on that voice only
acts               (serial) the same with FILTER 2 OFF: every voice through FILTER 2 must differ, on both sides

    python scripts/sharc_f2play_step.py --image STOCK.syx --digikit DIR [--case NAME ...] [--jobs N]

(on code generated with both switches)."""

from __future__ import annotations

import argparse
import math
import pathlib
import random
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import sharc_f2stereo_step as F2S               # noqa: E402

from dnfw.sampler import machines as SM         # noqa: E402

VOICES, NOTE, BLOCKS, FRAMES = 16, 5, 9, 4000
COUNTER = 42                                    # the frame's counter (dnfw.perc.fresh.CNT_WORD's high half)
PLAIN, MONO = 12, (13, 14, 15)                  # the stereo track without FILTER 2; the mono ones (13 without it)
CASES = ("serial", "parallel", "moves", "release")
STALL, STEAL, BACK, LONG = 4, 9, 21, 25          # release: the last frame repeated from STALL to STEAL (16 blocks to silence), the two notes, its blocks
AGAIN = {1: 13, 14: 2, 15: 0}                    # the sample a track's second note plays there (others: their neighbour's)
HEARD = 1e-5


def stereo(t: int) -> bool:
    return t not in MONO


def blocks(case: str) -> int:
    return LONG if case == "release" else BLOCKS


def back(t: int) -> int:
    """release: the block of track T's second note"""
    return BACK if t & 1 else STEAL


def slot(case: str, b: int, t: int) -> int:
    """the pool's sample that track T plays in block B"""
    return AGAIN.get(t, t ^ 1) if case == "release" and b >= back(t) else t


def knobs(case: str, b: int, t: int) -> tuple[dict[str, Any], bool, bool]:
    """(FILTER 2's settings, ON, PAR) of track T in block B"""
    on = t not in (PLAIN, 13)
    if case != "moves":
        return F2S.fixed(t), on, case == "parallel"
    rnd = random.Random(f"f2play {b // 2} {t}")
    k = {**F2S.anyknobs(rnd, rnd.randrange(1, 12)), "mix": 100, "freq": rnd.uniform(60, 127)}
    return k, on and rnd.random() < 0.8, rnd.random() < 0.5


def sample(t: int, side: int) -> list[float]:
    g = random.Random(f"{t} {side}")
    w = (0.02 + 0.004 * t) * (1.0 + 1.3 * side)
    return [0.5 * math.sin(w * k) + 0.1 * g.uniform(-1, 1) for k in range(FRAMES)]


def pool(side: str, wrong: bool) -> bytes:
    """track T's sample in slot T. SIDE "both": the stereo ones as they are; "left", "right": that side of them, mono"""
    from dnfw.sampler import live as SL
    out: list[Any] = []
    fmts = []
    for t in range(VOICES):
        left, right = sample(t, 0), sample(t, 1)
        if stereo(t) and side == "both":
            if wrong and t == 0:
                right = right[:70] + [right[70] + 1 / 256] + right[71:]
            out.append(list(zip(left, right, strict=True)))
        else:
            out.append(right if stereo(t) and side == "right" else left)
        fmts.append(SM.FMT_I16S if stereo(t) and side == "both" else SM.FMT_I16)
    return SL.pool_bytes(out, SM.POOL_DDR, [1.0] * VOICES, fmts)


def frame(H, bench, case: str, b: int) -> bytes:
    M5 = H.M5
    release = case == "release"
    if release and STALL <= b < STEAL:
        b = STALL - 1                           # (the same frame, its counter too)
    kind = SM.TYPE_OF["ONESHOT"]
    f = M5.base_frame(bench.sound, bench.machines, t0=kind, overrides=M5.smp_words({SM.SAMP_REC: slot(case, b, 0) + 1}),
                      trigger=b == 1 or b == NOTE and not release, others=dict.fromkeys(range(1, VOICES), kind), trigger_others=True)
    for t in range(VOICES):
        f.put(F2S.ROUTE_FRAME + 2 * t, t)
        if t:
            f.header(M5.FR.NOTE, t, 0x3C00 + 0x100 * (t % 5))
            for at, w in M5.smp_words({SM.SAMP_REC: slot(case, b, t) + 1}).items():
                f.param(t, at, w)
        if release and b == back(t):
            f.trigger(t)
    if release:
        f.put(COUNTER, b + 1)
    return bytes(f.to_bytes())


def play(job: tuple[pathlib.Path, pathlib.Path, str, str, bool, bool]) -> dict[str, Any]:
    """{"blocks": [(the mask, each voice's buffer, each voice's right block, the released voices)]} where wr_f2 ends, or {"halt": why}"""
    image, digikit, case, side, wrong, off = job
    import prof_stock_hotspots as H

    from dnfw.filter2 import design as D
    from dnfw.perc import fresh
    from dnfw.voicechain import live as VC
    from dnfw.waverider import dsp, loader as LD
    bench = H.Bench(image, digikit)
    M5, m2, m4, fx = H.M5, H.M5.m2, H.m4, H.fx
    state = M5.init_on(bench.snap, bench.m2mach, M5.Image(bench.dk, LD.preloaded(dsp.section7(M5.m1.dn2_section7(image)))))

    def put(r, at: int, words) -> None:
        for k, w in enumerate(words):
            m2.poke(r.state, at + 4 * k, w)

    def words(r, at: int) -> list[int]:
        return [(m2.word(r.state, at + 4 * k) or 0) & 0xFFFFFFFF for k in range(32)]
    data = pool(side, wrong)
    out = []
    for b in range(blocks(case)):
        fix = M5.fixups({})
        r = m4.unpack_call(state, frame(H, bench, case, b))
        if case == "release" and b == STALL:
            put(r, fresh.CNT_RUN, [fresh.T_BLOCKS - 1])      # (as if it had stood still for that long)
        for stop in (dsp.SMP_SW, D.RESUME_SW):
            got = fx.run(r, 40_000_000, fix, stop_at=(stop,))
            if got[0] != "stop":
                return {"halt": f"block {b}, before {stop:#x}: {got[0]} {getattr(got[1], 'reason', got[1])} at {r.state.pc_sw:#x}"}
            if stop == dsp.SMP_SW:
                if b == 0:
                    put(r, SM.POOL_DDR, struct.unpack(f"<{len(data) // 4}I", data))
                ks = [knobs(case, b, t) for t in range(VOICES)]
                bits = sum((on and not off) << t | par << 16 + t for t, (_k, on, par) in enumerate(ks))
                put(r, D.pkt_ddr(), [D.MAGIC | b + 1, bits])
                for t, (k, _on, _par) in enumerate(ks):
                    put(r, D.slots_ddr() + 4 * D.SLOT_PKT * t, D.pack_slot(**k))
        out.append((m2.word(r.state, VC.MASK), [words(r, m2.word(r.state, D.BUFFERS + 4 * v) or 0) for v in range(VOICES)],
                    [words(r, VC.BLOCKS + 0x80 * v) for v in range(VOICES)], m2.word(r.state, fresh.FADE_MASK) or 0))
        got = fx.run(r, 40_000_000, fix)
        if not (got[0] == "halt" and got[1].pc_sw == m4.UNPACK_RETURN):
            return {"halt": f"block {b}, after FILTER 2: {got[0]} {getattr(got[1], 'reason', got[1])}"}
        state = r
    return {"blocks": out}


def compare(case: str, both: dict, left: dict, right: dict) -> list[tuple[int, int, str]]:
    """(block, voice, what) that is not as it must be"""
    bad = []
    for b, (x, lo, hi) in enumerate(zip(both["blocks"], left["blocks"], right["blocks"], strict=True)):
        for v in range(VOICES):
            now, before, bit = stereo(slot(case, b, v)), stereo(slot(case, b - 1, v)), x[0] >> v & 1
            if stereo(v) or now:
                bad += [(b, v, "left")] * (x[1][v] != lo[1][v])
                if bit:                         # (a mono note's first block has a stereo note's fade under it)
                    bad += [(b, v, "right")] * (x[2][v] != hi[1][v]) + [(b, v, "a mono voice's mask bit")] * (not now and not before)
                elif now and b >= 1:
                    bad.append((b, v, "its mask bit is clear"))
            else:
                bad += [(b, v, "mono")] * (not x[1][v] == lo[1][v] == hi[1][v]) + [(b, v, "a mono voice's mask bit")] * bit
    return bad


def fades(run: dict) -> list[str]:
    """release: what does not show that every voice was released, both sides silent at the fade's end, and came back at its note"""
    bad = []
    for v in range(VOICES):
        for side in (0, 1):
            if side and not stereo(v):
                continue
            loud = [any(w & 0x7FFFFFFF for w in x[1 + side][v]) for x in run["blocks"]]
            released = [x[3] >> v & 1 for x in run["blocks"]]
            if released != [int(STALL <= b < back(v)) for b in range(LONG)]:
                bad.append(f"voice {v}: released in blocks {[b for b, r in enumerate(released) if r]}")
            if not loud[STALL - 1] or (v & 1 and any(loud[BACK - 2:BACK])):
                bad.append(f"voice {v} {'right' if side else 'left'}: sounds in blocks {[b for b, x in enumerate(loud) if x]}")
        if not any(w & 0x7FFFFFFF for w in run["blocks"][-1][1][v]):
            bad.append(f"voice {v}: not back")
    return bad


def heard(run: dict, side: int) -> set[int]:
    level = struct.unpack("<I", struct.pack("<f", HEARD))[0]
    return {v for x in run["blocks"] for v in range(VOICES) if (not side or stereo(v)) and any(w & 0x7FFFFFFF > level for w in x[1 + side][v])}


def acts(on: dict, off: dict) -> list[str]:
    """the voices FILTER 2 is ON for that it does not change, and those it is not ON for that it does"""
    bad = []
    for v in range(VOICES):
        for side in (0, 1) if stereo(v) else (0,):
            differ = any(x[1 + side][v] != y[1 + side][v] for x, y in zip(on["blocks"], off["blocks"], strict=True))
            if differ != knobs("serial", 0, v)[1]:
                bad.append(f"voice {v} {'right' if side else 'left'}: {'changed' if differ else 'not changed'}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", action="append", choices=CASES)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    from dnfw.filter2 import sides
    if not sides.on():
        raise SystemExit("not a build with DN2_CHAIN=1 and DN2_STEREO=1")
    cases = a.case or list(CASES)
    jobs = {(c, s): (a.image, a.digikit, c, s, False, False) for c in cases for s in ("both", "left", "right")}
    if "serial" in cases:
        jobs |= {("serial", "wrong"): (a.image, a.digikit, "serial", "both", True, False),
                 ("serial", "off"): (a.image, a.digikit, "serial", "both", False, True)}
    with ProcessPoolExecutor(a.jobs) as ex:
        res = dict(zip(jobs, ex.map(play, jobs.values()), strict=True))
    halts = [f"{' '.join(k)}: {r['halt']}" for k, r in res.items() if "halt" in r]
    if halts:
        print("\n".join(f"FAIL {h}" for h in halts))
        return 1
    ok = True

    def say(good: bool, what: str) -> None:
        nonlocal ok
        ok &= good
        print(f"{'PASS' if good else 'FAIL'} {what}")
    for c in cases:
        bad = compare(c, *(res[c, s] for s in ("both", "left", "right")))
        n = [len(heard(res[c, "both"], side)) for side in (0, 1)]
        say(not bad and n == [VOICES, VOICES - len(MONO)], f"{c}: {blocks(c)} blocks, {n[0]} voices heard, {n[1]} right sides, {len(bad)} differences {bad[:6]}")
    if "release" in cases:
        still = fades(res["release", "both"])
        say(not still, f"release: {still[:6] or 'every voice faded to silence and back, both sides'}")
    if "serial" in cases:
        bad = compare("serial", res["serial", "wrong"], res["serial", "left"], res["serial", "right"])
        say(bool(bad) and {(v, what) for _b, v, what in bad} == {(0, "right")}, f"control: {len(bad)} differences {bad[:3]}")
        still = acts(res["serial", "both"], res["serial", "off"])
        say(not still, f"acts: {still or 'every voice FILTER 2 is ON for, both sides'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
