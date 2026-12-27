"""FILTER 2 in Elektron's own DSP code (2026-11-22, the User; dnfw.filter2, docs/design/effects/filter2.md): the gate's `f2dsp` step,
the SHARC runner on this tree's DSP image (dnfw.waverider.dsp.section7).

Voice slots 0 and 1 play WaveTone on tracks 0 and 1 (the slot map), both triggered with stock's filter envelope
(masks 34, 38). The same frames run with only FILTER 2's words in the pool (dnfw.filter2.design.pool_off) differing:

  R0  no words                                (the build as it plays a project with FILTER 2 OFF everywhere)
  R1  MAGIC, slot 0 ON, SER (TYPE 10: filter 1's ANALOG machine DIOD, LP24)
  R2  MAGIC, slot 0 ON, PAR (TYPE 7: SVF, BP, MIX 64)
  R3  slot 0 ON and PAR bits, no MAGIC        (nothing)
  R4  MAGIC, all 16 slots ON, DIOD at RES 127 and RES2 127, DRIV 127, MIX 127 (the worst case: finite, and its cost)

(2026-11-26: the model of TYPE 7..11 is a2f.asm's slot work in run mode, the code filter 1's ANALOG machine runs; the
f2stock step holds FILTER 2's ANALOG output to filter 1's on the DSP itself.)

2026-11-25: every slot's envelope (FILTER 2's own, stepped for every slot whatever its ON bit) is part of the model too:
its state after wr_f2 == the model's, every slot, every block (the trigger at block 1 starts slots 0 and 1).

  R5  (2026-12-06, issue #7) all 16 slots sounding and ON (DIOD), the clock fed: EMUCLK inside wr_f2 reads T0 + 20,000 a slot,
      the frame's deadline (INS_DEADLINE) admits 5 slots a block for 3 blocks, then every slot: only slots 0..4 are filtered,
      the rest leave as they came; the refused slots then wait D.F2_HOLD blocks of fitting before they run again (TAIL 0: no
      stock time to add back)
  R6  (2026-12-11, two FILTER 2s lit !DSP at D 72 % on the User's DN2) the add-back: OURS_END 0, the deadline the bound + 1,000
      cycles, the stock's time done since our voices (EMUCLK) added back but held to TAIL, T0 + 4 steps for 3 blocks, then
      1e9: the same plan as R5 (slots 0..4, the hold, then every slot)
  R7  (2.0 stage 4 family 5) FILTER 2's pass a genie (dnfw.waverider.loader F2_UNITS): every other run on the image the loader
      leaves (loader.preloaded: its unit LIVE); R7 R1's words on the image with no lamp (loader.unloaded: f2.asm's genie
      table as built): every slot leaves wr_f2 as it reached it, the main mix == R0's (check 7)

PASS when, every block:
  1. R0, R3: every slot's buffer leaves wr_f2 as it reached it (sw 0x1c99b4 -> 0x1c99b8), and the main mix == R0's;
  2. R1, R2: slot 0's buffer after wr_f2 == the model (dnfw.filter2.program run on the DSP's memory at wr_f2's entry),
     bit for bit; R2's PAR input (F2_IN, written by wr_f2cap) == the model of wr_f2cap at its entry, bit for bit;
     slot 1 untouched; slot 0 differs from R0's (the filter acts); 2026-11-26: the base-width band (stock's own code,
     held to filter 1's by the f2stock step) is in the model as the DSP ran it: R1, R2 and R4 run twice, the first run
     gives the band's output each block, the second holds the model to the DSP with it, and the band's input on the
     DSP == the model's X there, every block;
  3. wr_f2 gives back every register it uses (R0-R14, I0-I4, I12, ASTAT: at sw 0x1c99b8 as at its entry; R15 and I5
     as the two displaced loads set them), and the chain's M6 = M14 = 1, L0-L4 = L12 = 0 at its entry (the DSL's
     assumption);
  4. R4: every slot's buffer finite every block; no run halts.

    DT2_SECTIONS=../sec112 python scripts/sharc_f2dsp_step.py --image STOCK.syx [--json OUT] [--blocks N]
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
MAIN = (0x268438, 64)                           # the main mix after the block (scripts/sharc_stockout_step.py)
KEEP_R = [f"R{k}" for k in range(15)]
KEEP_I = ["I0", "I1", "I2", "I3", "I4", "I12", "ASTAT"]
ABI = {"M6": 1, "M14": 1, "L0": 0, "L1": 0, "L2": 0, "L3": 0, "L4": 0, "L12": 0}


def _f(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=12)
    p.add_argument("--json", default=None)
    p.add_argument("--dump", default=None, help="(2026-11-23) sha256 of each run's slot buffers after wr_f2 and main "
                                                 "mix, block by block: two builds' outputs compared (FILE, JSON)")
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.filter2 import design as D
    from dnfw.filter2 import program as P
    from dnfw.perc.dsl import Mem
    from dnfw.waverider import dsp
    FR, m2, V, fx = M.FR, M.m2, M.V, M.fx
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

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s in (0, 1):
            f.header(FR.MACHINE, s, 1)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00 + 0x300 * s)
            if b == 1:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    def frame_all(b):                           # (2026-12-06) every slot sounds: slot s plays track s on WaveTone, its own note
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
            f.header(FR.MACHINE, s, 1)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3000 + 0x200 * s)
            if b == 1:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    def words(on, par, slots, magic=True):
        out = [(D.MAGIC if magic else 0) | 1, (on & 0xFFFF) | (par & 0xFFFF) << 16]
        for s in range(16):
            out += list(D.pack_slot(**slots[s])) if s in slots else [0] * D.SLOT_PKT
        return out

    def regs(r, names):
        return {n: getattr(r.state.uregs.get(fx.UREG_CODES.get(n, -1)), "value", "?") for n in names}

    def bufs_of(st):
        ptr = [m2.word(st, V.TRACK_BUFFERS + 4 * t) or 0 for t in range(16)]
        return [[m2.word(st, ptr[t] + 4 * i) or 0 for i in range(M.BLOCK)] for t in range(16)]

    def envs(get):
        return [[get(D.STATE + D.SLOT_BYTES * t + 4 * k) for k in (D.ELVL, D.ESTG, D.ECNT)] for t in range(16)]

    def model(st, fn):
        """the model run on a copy of the DSP's memory as it is now: -> (16 slot buffers, F2_IN, the envelopes)"""
        mem = Mem(lambda adr, st=st: m2.word(st, adr) or 0)
        fn(mem)
        ptr = [mem.get(D.BUFFERS + 4 * t) for t in range(16)]
        return ([[mem.get(ptr[t] + 4 * i) for i in range(M.BLOCK)] for t in range(16)],
                [[mem.get(D.F2_IN + 128 * t + 4 * i) for i in range(M.BLOCK)] for t in range(16)], envs(mem.get))

    sharc = HERE.parent / "csrc" / "waverider" / "sharc"
    import gen_inserts_asm as GEN
    # (stage 4 family 5) FILTER 2's pass is a unit (loader F2_UNITS): its labels where loader.preloaded runs it
    f2span = LD.span_name(LD.F2_UNITS[0]) if LD.F2_UNITS else "f2"
    meta = json.loads((sharc / f"{f2span}.json").read_text())
    bw_ret = {LD.preloaded_sw(f2span, GEN.label_sw((sharc / f"{f2span}.asm").read_text(), meta["instruction_offsets"],
                                                   int(meta["load_sw"], 16) if isinstance(meta["load_sw"], str)
                                                   else meta["load_sw"], P.BW_RET[post])): post for post in (False, True)}

    def run(ws, band=None, guard=None, stream=None):
        """one case; BAND (2026-11-26): the base-width band's (X in, X out) per block and (slot, POST), as a first run
        of the same case had the DSP run it (stock's own band: the model takes its output, and checks its input)"""
        init = M.init_on(snap, m2mach, M.Image(dk, stream or img.stream), warm=True)
        for k, w in enumerate(ws or []):         # (the header, then the slots' words in their own area)
            m2.poke(init.state, pkt + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
        rec = {"pre": [], "post": [], "model": [], "cap_dsp": [], "cap_model": [], "main": [], "regs_in": [],
               "regs_out": [], "abi": [], "instr": [], "env_model": [], "env_dsp": [], "band": [], "band_bad": []}
        cur = {}

        def at_cap(r):
            cur["cap_model"] = model(r.state, lambda mem: P.run_cap(mem, pkt))[1]

        def at_bw(r):                            # FILTER 2's band render (its words in design.BW_DDR): X in
            st = m2.word_reg(r, "R4")
            if D.BW_DDR <= st < D.BW_DDR + 16 * D.BW_STRIDE:
                cur["bwin"] = ((st - D.BW_DDR) // D.BW_STRIDE, [m2.word(r.state, D.X + 4 * i) or 0 for i in range(32)])

        def at_bw_ret(post):
            def hook(r):
                if "bwin" not in cur:                # (the label is also the band's skip target: no render ran)
                    return
                s, xin = cur.pop("bwin")
                cur.setdefault("band", {})[(s, post)] = (xin, [m2.word(r.state, D.X + 4 * i) or 0 for i in range(32)])
            return hook

        def at_f2(r):
            cur["pre"] = bufs_of(r.state)
            if guard is not None:                # (2026-12-06, issue #7) the deadline test's inputs, as the frame's guard leaves them
                from dnfw.perc import guard as G
                for adr, w in ((G.MARK0, 0), (G.OURS_END, 0), (G.INS_ACC, 0), (G.REST_OUT, 0), (G.TAIL, guard["tail"](cur["b"])),
                               (G.INS_DEADLINE, guard["deadline"](cur["b"]))):
                    m2.poke(r.state, adr, w)

            def fn(mem):
                prog = P.run(mem, pkt, D.slots_ddr(), band_io=band[cur["b"]] if band else None)
                cur["band_bad"] = getattr(prog, "band_bad", 0)
            res_ = model(r.state, fn)
            cur["model"], cur["env_model"] = res_[0], res_[2]
            cur["cap_dsp"] = [[m2.word(r.state, D.F2_IN + 128 * t + 4 * i) or 0 for i in range(M.BLOCK)]
                              for t in range(16)]
            cur["regs_in"] = regs(r, KEEP_R + KEEP_I)
            cur["abi"] = regs(r, list(ABI))

        def at_resume(r):
            cur["post"] = bufs_of(r.state)
            cur["env_dsp"] = envs(lambda adr: m2.word(r.state, adr) or 0)
            cur["regs_out"] = regs(r, KEEP_R + KEEP_I)

        def clock(r):                            # EMUCLK inside wr_f2: T0 + STEP x the slots it has filtered so far this block
            # (until 2026-12-25 x the reads before: the same while every slot was admitted alone, not since dnfw.filter2.twos
            # asks for two slots at once, then again for each slot of a pair it did not let in)
            k = sum(now != was for now, was in zip(bufs_of(r.state), cur["pre"], strict=True))
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(guard["t0"] + guard["step"] * k)

        state, halt = init, None
        hooks = {D.CAP_SW: at_cap, D.F2_SW: at_f2, D.RESUME_SW: at_resume, P.BW_RENDER: at_bw}
        hooks.update({adr: at_bw_ret(post) for adr, post in bw_ret.items()})
        if guard is not None:
            hooks.update({LD.preloaded_sw(f2span, adr): clock for adr in M._after_emuclk(f2span)})
        for b in range(guard["blocks"] if guard is not None else a.blocks):
            cur.clear()
            cur["b"] = b
            res = M.run_blocks(state, lambda _b, b=b: (frame_all if guard is not None else frame)(b), 1, extra_hooks=hooks)
            if not res.get("ok") or "post" not in cur or "pre" not in cur:
                halt = f"block {b}: {res.get('halt') or 'a hook not reached'}"
                break
            state = res["state"]
            for k in ("pre", "post", "model", "cap_dsp", "regs_in", "regs_out", "abi", "env_model", "env_dsp"):
                rec[k].append(cur[k])
            rec["cap_model"].append(cur.get("cap_model"))
            rec["band"].append(cur.get("band", {}))
            rec["band_bad"].append(cur.get("band_bad", 0))
            rec["instr"].append(res.get("instructions", res.get("instr")))
            rec["main"].append(tuple((m2.word(state.state, MAIN[0] + 4 * i) or 0) for i in range(MAIN[1])))
        rec["halt"] = halt
        return rec

    def check5(runs, checks, numbers, name="R5"):
        r5 = runs[name]
        n5 = len(r5["post"])
        acts5 = [[s_ for s_ in range(16) if r5["post"][b][s_] != r5["pre"][b][s_]] for b in range(n5)]
        want = [list(range(k_ok)) if b < 3 + D.F2_HOLD else list(range(16)) for b in range(n5)]
        bad5 = [b for b in range(n5) if acts5[b] != want[b]]
        what = "the deadline" if name == "R5" else "the add-back held to TAIL"
        checks[f"5. {name} (16 slots DIOD, {what} admits 5 a block): only slots 0..4 are filtered, the rest as they came"] = \
            all(acts5[b] == want[b] for b in range(3))
        checks[f"5. {name}: {what} relaxed, the refused slots wait F2_HOLD blocks, then run again"] = \
            all(acts5[b] == want[b] for b in range(3, n5))
        numbers[f"{name} filtered slots a block"] = acts5
        numbers[f"{name} off-plan blocks"] = bad5

    # 2026-11-26: TYPE 7..11 = filter 1's ANALOG machine (a2f.asm's slot work): G = MODE (32 LP24, 64 BP); SUS REL DEL,
    # FRQ2 RES2 MOD2 until 2026-12-20, read by nothing since (one filter; its own sweep against filter 1: f2stock)
    ser = {0: dict(freq=60.0, res=90, typ=10, g=32, env=100, key=64, drive=20, mix=127, sus=110, rel=30, dly=0)}
    par = {0: dict(freq=70.0, res=60, typ=7, g=64, env=90, key=0, drive=0, mix=64, sus=127, rel=0, dly=40)}
    worst = {s: dict(freq=40.0, res=127, typ=10, g=32, env=127, key=127, drive=127, mix=127, sus=60, rel=127)
             for s in range(16)}
    checks, numbers = {}, {}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        def twice(ws):                           # (2026-11-26: the band's output from a first run, then the run)
            first = run(ws)
            return run(ws, first["band"]) if first["halt"] is None else first
        step, k_ok = 20_000, 5                  # (2026-12-06, issue #7) R5: the deadline admits k_ok slots a block, then all, after 3 blocks
        tight = (k_ok - 1) * step + D.F2_BOUND_ANALOG + 1000
        relaxed = 16 * step + D.F2_BOUND_ANALOG + 1000
        g5 = {"t0": 300_000, "step": step, "blocks": 3 + D.F2_HOLD + 3,
              "deadline": lambda b: 300_000 + (tight if b < 3 else relaxed), "tail": lambda b: 0}
        g6 = dict(g5, deadline=lambda b: D.F2_BOUND_ANALOG + 1000,      # (2026-12-11) R6: the add-back, held to TAIL
                  tail=lambda b: 300_000 + (k_ok - 1) * step if b < 3 else 1_000_000_000)
        only5 = os.environ.get("F2DSP_ONLY") == "R5"     # (a development run of the deadline test alone)
        runs = {} if only5 else {"R0": run(None), "R1": twice(words(1, 0, ser)), "R2": twice(words(1, 1, par)),
                "R3": run(words(1, 1, ser, magic=False)), "R4": twice(words(0xFFFF, 0, worst)),
                "R5": None}
        runs["R5"] = run(words(0xFFFF, 0, worst), guard=g5)
        runs["R6"] = run(words(0xFFFF, 0, worst), guard=g6)
        if LD.F2_UNITS and not only5:            # (stage 4 family 5) R7: no lamp (f2.asm's genie table as built), R1's words
            runs["R7"] = run(words(1, 0, ser), stream=LD.unloaded(img.stream))
    if a.dump:
        import hashlib
        dig = {name: {k: [hashlib.sha256(repr(b).encode()).hexdigest()[:16] for b in r[k]] for k in ("post", "main")}
               for name, r in runs.items()}
        pathlib.Path(a.dump).write_text(json.dumps(dig, indent=1))
    for name, r in runs.items():
        checks[f"4. {name}: every block returns"] = r["halt"] is None
        numbers[name] = {"halt": r["halt"], "blocks": len(r["post"]), "instructions": r["instr"]}
    if only5 and runs["R5"]["halt"] is None and runs["R6"]["halt"] is None:
        check5(runs, checks, numbers)
        check5(runs, checks, numbers, "R6")
    elif all(r["halt"] is None for r in runs.values()):
        r0, r1, r2, r3, r4 = (runs[n] for n in ("R0", "R1", "R2", "R3", "R4"))
        n = len(r0["post"])
        for name, r in (("R0", r0), ("R3", r3)):
            moved = [b for b in range(n) if r["post"][b] != r["pre"][b]]
            checks[f"1. {name}: every slot leaves wr_f2 as it reached it, every block"] = not moved
            numbers[f"{name} moved blocks"] = moved
        checks["1. R3 (no MAGIC): the main mix == R0's, every block"] = r3["main"] == r0["main"]
        if "R7" in runs:                         # (stage 4 family 5) no lamp: FILTER 2 does nothing, the chain is stock's
            r7 = runs["R7"]
            moved7 = [b for b in range(n) if r7["post"][b] != r7["pre"][b]]
            checks["7. R7 (no lamp, slot 0 ON as R1): every slot leaves wr_f2 as it reached it, every block"] = not moved7
            checks["7. R7: the main mix == R0's (no FILTER 2 at all), every block"] = r7["main"] == r0["main"]
            numbers["R7 moved blocks"] = moved7
        for name, r in (("R1", r1), ("R2", r2)):
            off = [b for b in range(n) if r["post"][b][0] != r["model"][b][0]]
            checks[f"2. {name}: slot 0 after wr_f2 == the model, bit for bit, every block"] = not off
            other = [b for b in range(n) if r["post"][b][1:] != r["pre"][b][1:]]
            checks[f"2. {name}: every other slot untouched, every block"] = not other
            acts = [b for b in range(n) if r["post"][b][0] != r0["post"][b][0]]
            checks[f"2. {name}: slot 0 differs from R0's (the filter acts)"] = len(acts) >= n // 2
            numbers[f"{name} off-model blocks"] = off
            bb = [b for b in range(n) if r["band_bad"][b] or not r["band"][b]]
            checks[f"2. {name}: the base-width band ran on the model's X, every block (its input as the model's)"] = not bb
            numbers[f"{name} band off blocks"] = bb
            numbers[f"{name} acting blocks"] = acts
        for name in ("R1", "R2", "R4"):
            r = runs[name]
            envoff = [b for b in range(n) if r["env_dsp"][b] != r["env_model"][b]]
            checks[f"2. {name}: every slot's envelope after wr_f2 == the model, bit for bit, every block"] = not envoff
            numbers[f"{name} envelope off-model blocks"] = envoff
        moved = [b for b in range(n) if r1["env_dsp"][b][0][0] != 0]
        checks["2. R1: slot 0's envelope runs (its level moved after the trigger)"] = bool(moved)
        still = [b for b in range(n) if any(e != [0, 0, 0] for e in r3["env_dsp"][b])]
        checks["1. R3 (no MAGIC): no envelope runs"] = not still
        capoff = [b for b in range(n) if r2["cap_model"][b] is None or r2["cap_dsp"][b][0] != r2["cap_model"][b][0]]
        checks["2. R2: PAR's input (F2_IN, slot 0) == the model of wr_f2cap, bit for bit, every block"] = not capoff
        numbers["R2 cap off blocks"] = capoff
        regbad = {}
        for name, r in runs.items():
            for b in range(len(r["regs_in"])):
                diff = [k for k in KEEP_R + KEEP_I if r["regs_in"][b][k] != r["regs_out"][b][k]]
                if diff:
                    regbad.setdefault(name, []).append((b, diff))
        checks["3. wr_f2 gives back R0-R14, I0-I4, I12 and ASTAT, every run, every block"] = not regbad
        abibad = [(name, b, r["abi"][b]) for name, r in runs.items() for b in range(len(r["abi"]))
                  if any(r["abi"][b][k] != v for k, v in ABI.items())]
        checks["3. the chain at wr_f2's entry: M6 = M14 = 1, L0-L4 = L12 = 0 (the DSL's assumption)"] = not abibad
        numbers.update({"register differences": regbad, "abi differences": abibad[:4],
                        "abi at entry (R0, block 0)": r0["abi"][0] if r0["abi"] else None})
        nonfinite = [(b, t) for b in range(n) for t in range(16)
                     if any(not math.isfinite(_f(w)) for w in r4["post"][b][t])]
        checks["4. R4 (16 slots DIOD RES 127, RES2 127): every slot finite, every block"] = not nonfinite
        peak = max((abs(_f(w)) for b in range(n) for t in range(16) for w in r4["post"][b][t]
                    if math.isfinite(_f(w))), default=0.0)
        numbers.update({"R4 non-finite": nonfinite[:8], "R4 peak": peak})
        check5(runs, checks, numbers)
        check5(runs, checks, numbers, "R6")
        if all(r["instr"][0] is not None for r in (r0, r4)):
            numbers["R4 - R0 instructions a block (mean)"] = (sum(r4["instr"]) - sum(r0["instr"])) / n
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    print(json.dumps(numbers, default=str)[:4000], flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: FILTER 2 OFF leaves the chain as it is, ON is the model bit for bit ({a.blocks} blocks x 5 runs)",
          flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
