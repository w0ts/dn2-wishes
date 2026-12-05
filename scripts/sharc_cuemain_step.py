"""The SHARC runner's cuemain step (2026-12-04, cue BRIGHT on the DN2 left the track on main out): does the DSP's main
bus lose a track when the frame's TO MAIN word carries its bit, as the cue's BRIGHT sends it (csrc/cue/cue.c)?

The ColdFire's cue (BRIGHT on track T, and DIM since v1.0.1: the User, 2026-12-04, "audio goes to USB OR main out")
sends, every frame: the frame's +0x2c = the settings' AUDIO ROUTING TO MAIN | bit T (stock's own word, copied by
stock's frame build from 0x80005374), and 0 in the send cells 86 / 87 / 88 of every voice slot playing T (the same
words for both modes: the DSP cannot tell them apart, so the scenarios below hold DIM as they hold BRIGHT). The gate's `cue` step (scripts/emu_cue.py) holds those ColdFire words. This step holds what the DSP does
with them: the main bus (sw 0x1c2038, the sum of the tracks' blocks skipping bit t of DM(0x257aa8), loaded from the frame's
+0x2c at sw 0x1c3024) and track T's own block and TDM pair (its Overbridge / USB channel, which must keep it).

Each scenario runs on the stock image and on the build. Slot s plays track s (the frame's slot map 0xa5a + 2 s); a known
sound is written into the sounding slots' stereo blocks at the sends' entry (sw 0x1c1738: the sends and the routing both
read them after it), as sharc_mainmix_step does at the routing:

- **solo, no cue**: track T alone sounds, its sends up, TO MAIN 0: the main bus carries it (the control);
- **solo, BRIGHT**: the same with the cue's words (bit T, T's sends 0): DM(0x257aa8) = bit T at the main-bus loop, the
  main bus silent every block; T's block and its TDM pair (its own channel) as in the control;
- **solo, TO MAIN only**: bit T with the sends still up: the main bus silent;
- **mix, BRIGHT**: tracks 0..5 sound (sends up, T's 0), bit T: the main bus is the sum of the other tracks' blocks, T's
  block left out (float32, loop order); the run without the bit has T in it.

And the build's main bus, the engine's mix word block, tracks A and TDM 0..13 are the stock image's, bit for bit, in every
scenario: no code of ours bypasses the masked loop.

The runner's engine does not write the master mix (0x268438: its caller's R8 is not the unit's, sharc_stockout_step) nor
TDM 0 / 1 from it, so the master chain's output, MAIN OUT, the headphones and USB / Overbridge main are held by the coupled
step `cuebus` (scripts/emu_coupled_cue.py), where both processors run. TDM words are 24-bit integers in the top of 32.
"""

from __future__ import annotations

import struct

import numpy as np

import sharc_stockout_step as SO
from sharc_f32 import finite, sounds

T = 2                                           # the cued track (track 3, as scripts/emu_cue.py)
MIX_TRACKS = (0, 1, 2, 3, 4, 5)
SENDS_SW = 0x1C1738                             # the sends' entry: they and the routing read the slot blocks after it
MAINLOOP_SW = 0x1C2038                          # the main-bus loop (R4 = DM(0x257aa8) just loaded at sw 0x1c2035)
MASTER_CALL_SW = 0x1C215C                       # the master chain's call: the main bus is summed by here
TO_MAIN = 0x257AA8                              # the DSP's TO MAIN mask (bit set: off main)
VOICES = 0x257EE8                               # voice slot s's stereo block: + 0x100 s, R at + 0x80
TRACK_A = 0x258F68                              # track t's block: + 0x100 t, R at + 0x80
MAIN_BUS = 0x25BB68                             # L 32 floats, R at + 0x80
FRAME_TO_MAIN = 0x2C                            # the frame's TO MAIN halfword (tracks; +0x2e the returns)
ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track
SEND_CELLS = (86, 87, 88)                       # DEL, REV, CHR (stock's setter ids 68, 69, 67)
SEND_UP = 0x6000
WAVETONE = 1
BLOCKS = 24
SOUND_FROM = 2                                  # the injected sound: blocks 2.. (block 1 has the trigs)
TX_MAIN = (0, 1)
TX_T = (2 + 2 * T, 3 + 2 * T)                   # tracks 1-6 own TX slots 2..13


def bf(w) -> float:
    return float(np.float32(struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0]))


def fb(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(np.float32(x))))[0]


def make_frames(M5, sound, machines, tracks, mask: int, sends_off: tuple):
    """frame(b): TRACKS on WAVETONE, each slot s on track s, trigs at block 1, every send up but SENDS_OFF's; the TO
    MAIN word MASK"""
    def build(b):
        f = M5.base_frame(sound, machines, t0=WAVETONE, trigger=b == 1,
                          others={t: WAVETONE for t in tracks if t}, trigger_others=True)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for t in range(16):
            for c in SEND_CELLS:
                f.param(t, c, 0 if t in sends_off else SEND_UP)
        f.put(FRAME_TO_MAIN, mask & 0xFFFF)
        return f.to_bytes()
    frames = [build(b) for b in range(BLOCKS)]
    return lambda b: frames[b]


def sample(t: int, b: int, j: int) -> float:
    return 0.02 * (t + 1) * np.sin(0.3 * (t + 1) * (32 * b + j) + t) if b >= SOUND_FROM else 0.0


def run_one(M5, snap, m2mach, img, fr, tracks) -> dict:
    m2 = M5.m2
    caps, halt = [], None
    state = M5.init_on(snap, m2mach, SO.fresh(img))

    def floats(st, at, n=32):
        return [bf(m2.word(st, at + 4 * j)) for j in range(n)]

    def words(st, at, n):
        return tuple((m2.word(st, at + 4 * k) or 0) & 0xFFFFFFFF for k in range(n))

    for b in range(BLOCKS):
        cur = {}

        def at_sends(r, b=b, cur=cur):
            if "sent" in cur:
                return
            cur["sent"] = 1
            for s in range(16):
                for j in range(32):
                    x = sample(s, b, j) if s in tracks else 0.0
                    m2.poke(r.state, VOICES + 0x100 * s + 4 * j, fb(x))
                    m2.poke(r.state, VOICES + 0x100 * s + 0x80 + 4 * j, fb(-0.5 * x))

        def at_loop(r, cur=cur):
            cur.setdefault("mask", (m2.word(r.state, TO_MAIN) or 0) & 0xFFFFFFFF)

        def at_master(r, cur=cur):
            if "bus" not in cur:
                st = r.state
                cur["bus"] = (floats(st, MAIN_BUS), floats(st, MAIN_BUS + 0x80))
                cur["bus_bits"] = words(st, MAIN_BUS, 64)
                cur["A"] = [(floats(st, TRACK_A + 0x100 * t), floats(st, TRACK_A + 0x100 * t + 0x80))
                            for t in range(16)]

        def at_out(r, cur=cur):
            SO.mark_tx(m2, r.state)

        hooks = {SENDS_SW: at_sends, MAINLOOP_SW: at_loop, MASTER_CALL_SW: at_master, SO.OUTPUT_CALL_SW: at_out}
        res = M5.run_blocks(state, lambda _b, b=b: fr(b), 1, extra_hooks=hooks)
        if not res.get("ok"):
            halt = f"block {b}: {res.get('halt')}"
            break
        state = res["state"]
        o = SO.outputs(m2, state.state, None)
        cur["master"] = o["main"]
        cur["tracksA"] = o["tracks A"]
        cur["tdm"] = o["TDM"]
        caps.append(cur)
    return {"caps": caps, "halt": halt}


def tdm(cap, slots) -> list:
    return [cap["tdm"][f * SO.TX_SLOTS + s] for f in range(32) for s in slots]


def ipeak(words) -> float:
    """the largest |word| of TDM words (signed 32-bit, full scale 1.0), the marker words left out"""
    out = 0.0
    for w in words:
        if w == SO.TX_MARK:
            continue
        v = w - (1 << 32) if w & 0x80000000 else w
        out = max(out, abs(v) / float(1 << 31))
    return out


def peak(xs) -> float:
    return max((abs(x) for x in xs), default=0.0)


def sum_skip(cap, tracks, skip: int):
    """the main bus as the loop makes it from TRACKS' blocks, SKIP left out: float32 adds in track order"""
    out = []
    for side in (0, 1):
        acc = [np.float32(0.0)] * 32
        for t in range(16):
            if t == skip or t not in tracks:
                continue
            acc = [np.float32(a + np.float32(cap["A"][t][side][j])) for j, a in enumerate(acc)]
        out.append([float(a) for a in acc])
    return out


def bus_err(cap, ref) -> float:
    return max(abs(cap["bus"][side][j] - ref[side][j]) for side in (0, 1) for j in range(32))


def run(M5, snap, m2mach, m5img, stockimg, sound, machines) -> dict:
    checks, numbers = {}, {}
    bit = 1 << T
    plan = (("solo, no cue", (T,), 0, ()),
            ("solo, BRIGHT", (T,), bit, (T,)),
            ("solo, TO MAIN only", (T,), bit, ()),
            ("mix, no cue", MIX_TRACKS, 0, (T,)),
            ("mix, BRIGHT", MIX_TRACKS, bit, (T,)))
    runs = {}
    for name, tracks, mask, off in plan:
        fr = make_frames(M5, sound, machines, tracks, mask, off)
        for which, img in (("stock", stockimg), ("build", m5img)):
            runs[(name, which)] = run_one(M5, snap, m2mach, img, fr, tracks)
            print(f"   cuemain: {name} / {which}: {len(runs[(name, which)]['caps'])} blocks, "
                  f"halt {runs[(name, which)]['halt']}", flush=True)

    halts = {f"{n} / {w}": r["halt"] for (n, w), r in runs.items() if r["halt"]}
    checks["every scenario returns every block, both images"] = not halts
    if halts:
        return {"ok": False, "checks": checks, "numbers": {"halts": halts}}

    def caps(name, which="build"):
        return runs[(name, which)]["caps"]

    heard = range(SOUND_FROM + 1, BLOCKS)
    for name, _tracks, mask, _off in plan:
        ms = sorted({c["mask"] for c in caps(name)})
        checks[f"{name}: DM(0x257aa8) at the main-bus loop = the frame's TO MAIN word ({mask:#x}), every block"] = (
            ms == [mask])
        numbers[f"{name}: DM(0x257aa8) seen"] = [hex(m) for m in ms]
        diff = {}
        for key in ("bus_bits", "master", "tracksA", "tdm"):
            bad = [b for b, (x, y) in enumerate(zip(caps(name, "stock"), caps(name))) if x[key] != y[key]]
            if bad:
                diff[key] = bad
        checks[f"{name}: the build's main bus, mix words (0x268438), tracks A and TDM 0..13 = the stock image's, bit for bit"] = (
            not diff)
        if diff:
            numbers[f"{name}: differing (output: blocks)"] = diff
        checks[f"{name}: the main bus finite every block"] = all(finite(c["bus_bits"]) for c in caps(name))

    ctl, brt, tom = caps("solo, no cue"), caps("solo, BRIGHT"), caps("solo, TO MAIN only")
    numbers["solo: peaks per block (no cue: bus, T's TDM pair; BRIGHT: bus, T's TDM pair; TO MAIN only: bus)"] = [
        (round(peak(ctl[b]["bus"][0] + ctl[b]["bus"][1]), 6), round(ipeak(tdm(ctl[b], TX_T)), 6),
         round(peak(brt[b]["bus"][0] + brt[b]["bus"][1]), 6), round(ipeak(tdm(brt[b], TX_T)), 6),
         round(peak(tom[b]["bus"][0] + tom[b]["bus"][1]), 6)) for b in range(BLOCKS)]
    checks["solo, no cue (the control): track T sounds on the main bus every block it plays"] = all(
        sounds(ctl[b]["bus_bits"]) for b in heard)
    checks["solo, BRIGHT: the main bus silent, every block"] = not any(sounds(c["bus_bits"]) for c in brt)
    checks["solo, BRIGHT: track T's block and its TDM pair as with no cue, and sounding (its own channel keeps it)"] = (
        all(brt[b]["tracksA"] == ctl[b]["tracksA"] and tdm(brt[b], TX_T) == tdm(ctl[b], TX_T) for b in range(BLOCKS))
        and all(ipeak(tdm(brt[b], TX_T)) > 1e-4 for b in heard))
    checks["solo, TO MAIN only: the main bus silent every block"] = not any(sounds(c["bus_bits"]) for c in tom)

    mix0, mix1 = caps("mix, no cue"), caps("mix, BRIGHT")
    err_skip = [bus_err(mix1[b], sum_skip(mix1[b], MIX_TRACKS, T)) for b in range(BLOCKS)]
    err_all = [bus_err(mix0[b], sum_skip(mix0[b], MIX_TRACKS, -1)) for b in range(BLOCKS)]
    t_size = [peak(mix1[b]["A"][T][0] + mix1[b]["A"][T][1]) for b in range(BLOCKS)]
    numbers["mix: |bus - sum without T| (BRIGHT), |bus - sum of all| (no cue), T's block peak, per block"] = [
        (f"{a:.3g}", f"{c:.3g}", round(p, 6)) for a, c, p in zip(err_skip, err_all, t_size)]
    checks["mix, BRIGHT: the main bus = the other tracks' blocks summed, track T left out, every block"] = all(
        e <= 1e-6 for e in err_skip)
    checks["mix, no cue: the main bus = every sounding track's block summed (the model holds)"] = all(
        e <= 1e-6 for e in err_all)
    checks["mix, BRIGHT: track T sounds in its own block while out of the main bus"] = all(
        t_size[b] > 1e-3 for b in heard)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}
