"""FILTER 2's own envelope against stock's filter envelope (2026-11-25, the User: "FILTER 2 like filter 1"; dnfw.filter2,
docs/design/effects/filter2.md): the gate's `f2env` step, the SHARC runner on this tree's DSP image (dnfw.waverider.dsp.section7).

FILTER 2's envelope is a clone of stock's filter envelope (section 7's step 0xb80896 and its stage handlers, read
2026-11-25; their tables in stock's L1, which wr_f2 reads). Here both run in the same blocks on the same knobs: the 16
voice slots play WaveTone (the frame's slot map s -> s), each with its own filter-envelope knobs (frame slots 70 DEL,
71 ATK, 72 DEC, 73 SUS, 74 REL, 75 RSET) and the same knobs in FILTER 2's words (dnfw.filter2.design.pack_slot, MAGIC;
every slot's envelope runs whether its FILTER 2 is ON or not: half of them ON). Each run has its own schedule of the
frame's masks: the trigger (34 + 38: a note and the filter envelope's start) and the gate off (36 + 40).

  E1  the attack and decay sweep: a trigger at block 2, a gate off at block 70
  E2  the delay and RSET: a trigger at 2, a gate off at 30, a retrigger at 45 (mid release), another at 60 (mid
      attack or decay, as the slot's knobs have it)
  E3  the release sweep and the gate off in the delay and in the attack: a trigger at 2, a gate off at 4, a retrigger
      at 20, a gate off at 21

Measured 2026-11-25 (held here as stock's): stock takes a frame's trigger and gate off one block after the frame reaches the
DSP (wr_f2 keeps the masks a block). Until 2026-12-25 a second one was held: an attack that starts on the trigger's own block
(DEL 0) took the whole step at once, whatever ATK. That was the runner's: it wrote stock's one-word store of the stage
(0xb808b3) as two words, the second over ATK (sharc_dn2_fixups G20).

PASS when, every block, for every slot: FILTER 2's envelope level after wr_f2 (its state, design.ELVL) == stock's
filter envelope level (0x2502A0 + 0x30 s + 0x18), bit for bit, and its stage == stock's (word 0); and stock's level ==
dnfw.filter2.live.Env (the law as read, in plain Python), bit for bit; and the stock level moves in every run (the
envelope ran). No run halts.

    DT2_SECTIONS=../sec112 python scripts/sharc_f2env_step.py --image STOCK.syx [--json OUT] [--blocks N] [--runs E1,E2]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track
TRIG, OFF = (34, 38), (36, 40)
SLOTS = {"DEL": 70, "ATK": 71, "DEC": 72, "SUS": 73, "REL": 74, "RSET": 75}
SLOT = dict(freq=60.0, res=20, model=1, mode=1, env=64, key=0, drive=0, mix=127)

# each run: (its schedule {block: "trig" | "off"}, 16 knob sets (atk, dec, sus, rel, dly, rset))
RUNS = {
    "E1": ({2: "trig", 70: "off"},
           [(0, 0, 0, 0, 0, 0), (1, 20, 64, 30, 0, 0), (9, 40, 64, 30, 0, 0), (13, 64, 0, 64, 0, 0),
            (18, 90, 100, 64, 0, 0), (26, 100, 127, 64, 0, 0), (36, 127, 64, 64, 0, 0), (52, 26, 30, 64, 0, 0),
            (60, 52, 52, 52, 0, 0), (72, 72, 72, 72, 0, 0), (90, 104, 104, 104, 0, 0), (104, 9, 9, 9, 0, 0),
            (110, 13, 120, 13, 0, 0), (120, 36, 1, 36, 0, 0), (126, 64, 126, 64, 0, 0), (127, 127, 127, 127, 0, 0)]),
    "E2": ({2: "trig", 30: "off", 45: "trig", 60: "trig"},
           [(0, 30, 64, 40, 1, 0), (0, 30, 64, 40, 1, 1), (5, 30, 64, 40, 2, 0), (5, 30, 64, 40, 2, 1),
            (20, 50, 90, 40, 9, 0), (20, 50, 90, 40, 9, 1), (40, 60, 40, 60, 18, 0), (40, 60, 40, 60, 18, 1),
            (60, 10, 20, 90, 26, 0), (60, 10, 20, 90, 26, 1), (3, 64, 64, 64, 36, 0), (3, 64, 64, 64, 36, 1),
            (12, 90, 0, 20, 0, 0), (12, 90, 0, 20, 0, 1), (30, 127, 127, 0, 13, 0), (30, 127, 127, 0, 13, 1)]),
    "E3": ({2: "trig", 4: "off", 20: "trig", 21: "off"},
           [(0, 64, 100, 0, 0, 0), (0, 64, 100, 1, 0, 0), (0, 64, 100, 9, 0, 0), (0, 64, 100, 13, 0, 0),
            (0, 64, 100, 26, 0, 0), (0, 64, 100, 52, 0, 0), (0, 64, 100, 72, 0, 0), (0, 64, 100, 104, 0, 0),
            (0, 64, 100, 127, 0, 0), (40, 64, 100, 60, 0, 0), (40, 64, 100, 60, 0, 1), (40, 64, 100, 60, 4, 0),
            (40, 64, 100, 60, 4, 1), (90, 64, 100, 90, 72, 0), (90, 64, 100, 90, 72, 1), (127, 64, 100, 30, 2, 1)]),
}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=90)
    p.add_argument("--runs", default=",".join(RUNS))
    p.add_argument("--json", default=None)
    p.add_argument("--stock-only", action="store_true", help="A2: no FILTER 2 words, stock's levels against live.Env")
    p.add_argument("--rev-map", action="store_true", help="(probe) the slot map reversed: slot s plays track 15 - s")
    p.add_argument("--trig-masks", default="34,38", help="(probe) the masks a trigger raises")
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.filter2 import design as D
    from dnfw.filter2 import live as L
    from dnfw.waverider import dsp
    FR, m2, fx = M.FR, M.m2, M.fx
    dk = M.m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    # (2.0 stage 4 family 4) the A2 models are genies: their units LIVE as the loader leaves them (dnfw.waverider.loader
    # preloaded, the wish-fx lamp installed), so FILTER 2's ANALOG types run them as before
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))
    if "f2" not in dsp.objects():
        print("FAIL: this tree's DSP image has no f2.asm")
        return 1
    sound, machines = M.m4.init_sound(a.image)
    pkt = D.pkt_ddr()

    def frame(b, sched, knobs):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, 15 - s if a.rev_map else s)
        ev = sched.get(b)
        for s in range(16):
            f.header(FR.MACHINE, s, 1)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00)
            atk, dec, sus, rel, dly, rset = knobs[s]
            for name, k in (("ATK", atk), ("DEC", dec), ("SUS", sus), ("REL", rel), ("DEL", dly), ("RSET", rset)):
                f.param(s, SLOTS[name], k << 8)
            if ev:
                f.trigger(s, masks=tuple(int(x) for x in a.trig_masks.split(",")) if ev == "trig" else OFF)
        return f.to_bytes()

    def words(knobs):
        out = [D.MAGIC | 1, 0x5555]                 # (half the slots ON: the envelope runs for every slot)
        for s in range(16):
            atk, dec, sus, rel, dly, rset = knobs[s]
            out += list(D.pack_slot(**SLOT, atk=atk, dec=dec, sus=sus, rel=rel, dly=dly, rset=rset))
        return out

    def run(sched, knobs, ours: bool):
        init = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        if ours:
            for k, w in enumerate(words(knobs)):    # (the header, then the slots' words in their own area)
                m2.poke(init.state, pkt + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
        rows, cur = [], {}

        def at_resume(r):
            st = r.state
            cur["stock"] = [[m2.word(st, D.ENV_STATE + D.ENV_STRIDE * s + 4 * k) or 0 for k in range(12)]
                            for s in range(16)]
            cur["ours"] = [[m2.word(st, D.STATE + D.SLOT_BYTES * s + 4 * k) or 0 for k in (D.ELVL, D.ESTG, D.ECNT)]
                           for s in range(16)]
            cur["dbg"] = {"pkt0": hex(m2.word(st, pkt) or 0), "pkt1": hex(m2.word(st, pkt + 4) or 0),
                          "trig": hex(m2.word(st, D.TRIG_WORD) or 0), "off": hex(m2.word(st, D.OFF_WORD) or 0),
                          **{n: hex(m2.word(st, D.C[n]) or 0) for n in ("mask", "tm", "pt", "om", "po", "s", "cnt")}}
        state, halt = init, None
        for b in range(a.blocks):
            cur.clear()
            res = M.run_blocks(state, lambda _b, b=b: frame(b, sched, knobs), 1, extra_hooks={D.RESUME_SW: at_resume})
            if not res.get("ok") or "stock" not in cur:
                halt = f"block {b}: {res.get('halt') or 'wr_f2 not reached'}"
                break
            state = res["state"]
            rows.append(dict(cur))
        return rows, halt

    checks, numbers = {}, {}
    pathlib.Path(M.OUT).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        for name in a.runs.split(","):
            sched, knobs = RUNS[name]
            rows, halt = run(sched, knobs, not a.stock_only)
            checks[f"{name}: every block returns"] = halt is None
            ref = [L.Env() for _ in range(16)]
            bad_ref, bad_ours, moved = [], [], set()
            for b, row in enumerate(rows):
                ev = sched.get(b - 1)                   # (stock takes a frame's masks a block after it arrives)
                for s in range(16):
                    atk, dec, sus, rel, dly, rset = knobs[s]
                    want = ref[s].step(ev == "trig", ev == "off", atk, dec, sus, rel, dly, bool(rset))
                    st = row["stock"][s]
                    lvl = struct.unpack("<f", struct.pack("<I", st[6]))[0]
                    if st[6] != 0:
                        moved.add(s)
                    if struct.pack("<f", want) != struct.pack("<I", st[6]) or ref[s].stage != st[0]:
                        bad_ref.append((b, s, lvl, want, st[0], ref[s].stage))
                    if not a.stock_only:
                        o = row["ours"][s]
                        if o[0] != st[6] or o[1] != st[0]:
                            bad_ours.append((b, s, hex(o[0]), hex(st[6]), o[1], st[0]))
            checks[f"{name}: stock's filter envelope == the law as read (live.Env), bit for bit, every slot and block"] = \
                not bad_ref and halt is None
            if not a.stock_only:
                checks[f"{name}: FILTER 2's envelope == stock's, bit for bit (level and stage), every slot and block"] = \
                    not bad_ours and halt is None
            checks[f"{name}: stock's envelope ran (a level moved on every slot with no DEL: a DEL cut by a gate off "
                   "never opens)"] = {t for t in range(16) if not knobs[t][4]} <= moved
            numbers[name] = {"halt": halt, "blocks": len(rows), "off-law": bad_ref[:12], "off-stock": bad_ours[:12],
                             "off-law count": len(bad_ref), "off-stock count": len(bad_ours),
                             "debug (blocks 0..5)": [r.get("dbg") for r in rows[:6]],
                             "slot 1 stock levels": [round(struct.unpack("<f", struct.pack("<I", r["stock"][1][6]))[0], 6)
                                                      for r in rows[:40]],
                             "stock states (blocks 2..5, every slot)": {b: [[hex(w) for w in rows[b]["stock"][t]] for t in range(16)]
                                                                        for b in range(2, min(6, len(rows)))}}
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    print(json.dumps(numbers, default=str)[:6000], flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: FILTER 2's envelope is stock's filter envelope, bit for bit ({a.blocks} blocks x {len(a.runs.split(','))} "
          f"runs x 16 slots)", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
