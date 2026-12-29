"""FILTER 2's slow attack at a note's start (2026-12-29, F2ATK): the gate's `f2atk` step, the SHARC runner on this tree's
DSP image (dnfw.waverider.dsp.section7).

The User's DN2 on 2.1.0 (project 005, track 2; FILTER 2 LOWPASS 4, FREQ 16, ENV 127, ATK 100, DEC 64, SUS 127, REL 40, DEL
0): the filter opened slowly as it should, but every note began with a burst of -39 to -48 dBFS (the filter opening from
-94) for about 150 ms, and one recording of three was not filtered at all. Two causes, both measured here on main 418a7c9c:

  - a slot taking LOWPASS 4 afresh (a voice's first FILTER 2 note): stock's init leaves the setup's cutoff (state word 15)
    at 1.0, wide open (stock's boot), and the setup follows the slot's cutoff from there 24 samples a step (0.26 a block):
    ~5 blocks got through nearly open, which at a low cutoff rang out for ~150 ms (on FM TONE its loudest 10 ms -50.6
    dBFS against the settled slot's -64.3). Now that word starts at the slot's own cutoff (dnfw.filter2.stock._init).
  - a voice's words reach the DSP a block after its note at best; a later word meant the filter envelope's trigger ran on
    the voice's old words (another track's, ATK 0): the level at 1.0 at once, held there by SUS 127: not filtered at all.
    Now the words carry the voice's track (design.TAG_SHIFT) and the DSP holds a trigger until they match the frame's
    slot map (at most design.TRIG_WAIT blocks; program._held).

Every slot plays FM TONE (slot s = track s from the note on; a slot whose words come late played track 15, a MIDI track,
before it, its words that track's: FILTER 2 OFF, tagged 16), the note at block NOTE. Slots:
  0   FILTER 2, its words (tagged) from block 0: the reference
  1   filter 1 LOWPASS 4 with the same knobs, FILTER 2 OFF (the stock control)
  2   no filter (the dry reference)
  3, 4, 5   FILTER 2's words from NOTE + 1, + 2, + 4 (each slot takes LOWPASS 4 afresh then)
  6   its words never come: the held trigger is taken when its wait runs out
  7   as 4 with UNTAGGED words (the words before the tags): taken at once on the old words (the negative control)
  8   a gate off at NOTE + 3, its words at NOTE + 6: the held trigger is dropped
  10  no track's words (TAG_NONE, the rest zero) until NOTE + 2

PASS when: slots 3, 4, 5 and 10 have the reference's envelope level bit for bit, a block later for each block their words
came after NOTE + 1; from their first filtered block on, no 10 ms window of their first 150 ms is more than OVER dB over the
reference's (slot 3, its words a block after the note as the DN2's urgent packet delivers them, emu_f2_onset.py's one dry
block: 0.5, the burst gone; 4 and 10, two blocks after: 6; 5: 30) and slot 5's at least 20 dB under the dry slot's; the reference's loudest 10 ms of the first 150 ms is within 6 dB of filter 1's; slot 7 is at least 20 dB over
the reference (the harness sees the fault); slot 6's envelope leaves its release exactly TRIG_WAIT blocks after the trigger
was taken in; slot 8's envelope never leaves its release; no run halts.

    DT2_SECTIONS=../sec112 python scripts/sharc_f2atk_step.py --image STOCK.syx [--json OUT]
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

ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track
LP4 = 2
NOTE = 20
WIN = 15                                        # blocks: 10 ms
WINDOWS = 15                                    # 150 ms
KN = dict(freq=16, res=0, env=127, atk=100, dec=64, sus=127, rel=40, dly=0)
PARAM = dict(freq=67, res=68, env=69, dly=70, atk=71, dec=72, sus=73, rel=74)
BEFORE = 15                                     # the track a late slot played before its note (a MIDI track)
OFFTRACK = dict(freq=127.0, res=0, env=64, key=0, drive=0, mix=127, atk=0, dec=64, sus=0, rel=64, dly=0, typ=0, g=0)
# slot -> (its words from block (None: never), old words "off" | "none", tagged, gate off at)
F2 = {0: (0, "off", True, None), 3: (NOTE + 1, "off", True, None), 4: (NOTE + 2, "off", True, None),
      5: (NOTE + 4, "off", True, None), 6: (None, "off", True, None), 7: (NOTE + 2, "off", False, None),
      8: (NOTE + 6, "off", True, NOTE + 3), 10: (NOTE + 2, "none", True, None)}
F1, DRY = (1,), (2,)
SLOTS = tuple(sorted(set(F2) | set(F1) | set(DRY)))
LATE = (3, 4, 5, 10)
# (from a slot's first filtered block; the blocks before it play dry: its FILTER 2 words not there yet. Slot 3 is the DN2's
# own timing with the urgent packet, one dry block (emu_f2_onset.py). A later slot's filter starts on a note already
# sounding, its envelope behind the reference's: measured 2026-12-29, +5.3 dB at most two blocks after, +19.2 four after)
OVER = {3: (0.5, "its words a block after the note, as the DN2's urgent packet delivers them"),
        4: (6.0, "its words two blocks after the note, as 2.1.0 delivered them"),
        10: (6.0, "no track's words, then its own two blocks after the note"),
        5: (30.0, "its words four blocks after the note")}


def f32(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def db(x: float) -> float:
    return 20 * math.log10(x) if x > 0 else -240.0


def plays(s: int, b: int) -> int:
    """the track slot S plays on block B"""
    late = s in F2 and F2[s][0] != 0
    return BEFORE if late and b < NOTE else s


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--machine", type=int, default=0, help="the stock machine type (0 FM TONE)")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.filter2 import design as D
    from dnfw.waverider import dsp
    from dnfw.waverider import loader as LD
    FR, m2, fx = M.FR, M.m2, M.fx
    if "f2" not in dsp.objects():
        print("FAIL: this tree's DSP image has no f2.asm")
        return 1
    dk = M.m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))
    sound, machines = M.m4.init_sound(a.image)
    blocks = NOTE + WIN * WINDOWS + 2

    def frame(b: int) -> bytes:
        f = M.base_frame(sound, machines, t0=a.machine, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, plays(s, b) if s in SLOTS else s)
        for s in SLOTS:
            f.header(FR.MACHINE, s, a.machine)
            for i, w in machines.get(a.machine, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3000)
            if s in F1:
                f.header(FR.FILTER, s, D.cf_type(LP4))
                for k, i in PARAM.items():
                    f.param(s, i, KN[k] << 8)
            if b == NOTE:
                f.trigger(s, masks=(34, 38))
            if s in F2 and F2[s][3] == b:
                f.trigger(s, masks=(36, 40))
        return f.to_bytes()

    def ours(s: int) -> list[int]:
        return list(D.pack_slot(freq=float(KN["freq"]), res=KN["res"], env=KN["env"], key=0, drive=0, mix=127,
                                atk=KN["atk"], dec=KN["dec"], sus=KN["sus"], rel=KN["rel"], dly=KN["dly"], typ=LP4, g=0,
                                tag=s + 1 if F2[s][2] else 0))

    def words(b: int) -> list[int]:
        new = {s for s, c in F2.items() if c[0] is not None and b >= c[0]}
        w = [D.MAGIC | (b & 0xFFFF), sum(1 << s for s in new)]
        for s in range(16):
            if s in new:
                w += ours(s)
            elif s in F2 and F2[s][1] == "none":
                w += [0, 0, 0, D.TAG_NONE << D.TAG_SHIFT]
            else:
                # (the voice's old words: the track it played before its note, as the DSP still holds them)
                w += list(D.pack_slot(**OFFTRACK, tag=(BEFORE if s in F2 else s) + 1 if s not in F2 or F2[s][2] else 0))
        return w

    rows = []
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        bufp = [m2.word(state.state, D.BUFFERS + 4 * s) or 0 for s in range(16)]
        for b in range(blocks):
            for k, w in enumerate(words(b)):
                m2.poke(state.state, D.pkt_ddr() + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
            cur = {}

            def at_end(r):
                cur["out"] = {s: [f32(m2.word(r.state, bufp[s] + 4 * i) or 0) for i in range(32)] for s in SLOTS}
                cur["env"] = {s: (m2.word(r.state, D.STATE + D.SLOT_BYTES * s + 4 * D.ELVL) or 0,
                                  m2.word(r.state, D.STATE + D.SLOT_BYTES * s + 4 * D.ESTG) or 0) for s in F2}
            rr = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={D.RESUME_SW: at_end})
            if not rr.get("ok") or "out" not in cur:
                print(f"FAIL block {b}: halt {rr.get('halt')}", flush=True)
                return 1
            state = rr["state"]
            rows.append({"ms": {s: sum(x * x for x in cur["out"][s]) / 32 for s in SLOTS}, "env": cur["env"]})
            if b % 25 == 0:
                print(f"block {b}", flush=True)

    def win(s: int, b0: int) -> float:
        v = [rows[b]["ms"][s] for b in range(b0, min(b0 + WIN, len(rows)))]
        return db(math.sqrt(sum(v) / len(v))) if v else -240.0

    def lvl(s: int, b: int) -> int:
        return rows[b]["env"][s][0]

    def stage(s: int, b: int) -> int:
        return rows[b]["env"][s][1]

    checks, numbers = {}, {}
    for s in SLOTS:
        numbers[f"slot {s} per 10 ms from the note (dBFS)"] = [round(win(s, NOTE + WIN * k), 1) for k in range(WINDOWS)]
    for s in LATE:
        lag = F2[s][0] - (NOTE + 1)
        same = all(lvl(s, b) == lvl(0, b - lag) for b in range(NOTE + 1 + lag, blocks))
        checks[f"slot {s}: its words {lag} block(s) late: the reference's envelope level bit for bit, {lag} block(s) later"] = same
        first = F2[s][0]
        over = [round(win(s, b0) - win(0, b0), 1) for b0 in range(first, NOTE + WIN * WINDOWS - WIN + 1, WIN)]
        numbers[f"slot {s}: dB over the reference, 10 ms windows from its first filtered block"] = over
        top, why = OVER[s]
        checks[f"slot {s} ({why}): from its first filtered block no 10 ms window of the first 150 ms more than {top:g} dB "
               "over the reference"] = bool(over) and max(over) <= top
    dry = [round(win(2, b0) - win(5, b0), 1) for b0 in range(F2[5][0], NOTE + WIN * WINDOWS - WIN + 1, WIN)]
    numbers["slot 5: dB under the dry slot, 10 ms windows from its first filtered block"] = dry
    checks["slot 5 (its words four blocks after the note): filtered from its first filtered block on, every 10 ms window at least "
           "20 dB under the dry slot"] = bool(dry) and min(dry) >= 20.0
    loud = {s: max(win(s, NOTE + WIN * k) for k in range(WINDOWS)) for s in SLOTS}
    numbers["loudest 10 ms of the first 150 ms (dBFS)"] = {s: round(v, 1) for s, v in loud.items()}
    checks["the reference's loudest 10 ms within 6 dB of filter 1's (the stock control)"] = abs(loud[0] - loud[1]) <= 6.0
    neg = min(win(7, b0) - win(0, b0) for b0 in range(NOTE + WIN, NOTE + WIN * WINDOWS - WIN + 1, WIN))
    numbers["slot 7 (untagged words 2 blocks late): least dB over the reference, windows 2..15"] = round(neg, 1)
    checks["slot 7, untagged words 2 blocks late: at least 20 dB over the reference (the harness sees the fault)"] = neg >= 20
    taken = NOTE + 1 + D.TRIG_WAIT
    checks[f"slot 6, its words never come: the envelope leaves its release at block {taken} (its wait), not before"] = (
        all(stage(6, b) == 0 for b in range(NOTE, taken)) and stage(6, taken) != 0)
    checks["slot 8, a gate off before its words: the held trigger dropped (the envelope stays in its release)"] = all(
        stage(8, b) == 0 for b in range(NOTE, blocks))
    for name, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + name, flush=True)
    for name, v in numbers.items():
        print(f"  {name}: {v}", flush=True)
    good = all(checks.values())
    over = {s: max(numbers[f"slot {s}: dB over the reference, 10 ms windows from its first filtered block"]) for s in LATE}
    print(("PASS " if good else "FAIL ") + f"f2atk: {sum(checks.values())}/{len(checks)} checks; at most dB over the settled "
          f"reference in a 10 ms window of 150 ms after the dry blocks: words a block after the note {over[3]:+.1f}, two "
          f"{over[4]:+.1f}, four "
          f"{over[5]:+.1f} (>= {min(dry):.0f} dB under dry); untagged late words {neg:+.1f} dB (open)", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1))
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
