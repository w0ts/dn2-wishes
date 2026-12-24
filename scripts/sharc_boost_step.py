"""The SHARC runner's boost step (2026-12-23, dnfw.fdn8.boost): the send reverb's BOOST, the Reverb page's H, 0 .. +12 dB
in 3 dB steps on the reverb's wet output, for each reverb TYPE (STOCK, FDN8, LONG), inside full engine blocks.

Two runs of the build per TYPE, the same frames (sendfx's: one voice on track 0, every send up, a note every 12
blocks; the kit's FX words stock-valid, the Reverb TYPE set):

- **ref**: the Reverb engine's change word (dnfw.fdn8.design.EX) poked to 1 at each call of the reverb (step 0, "words
  received"), the four second-page words at their defaults (FDN8 then plays exactly its constants);
- **boost**: the same, the change word's high byte the step (0, 1, 2, 3, 4, cycling a block at a time).

At the reverb's call (sw 0x1c1d11) the input pair, at wr_rvboost's return from the reverb (label wr_rvboost_back) the
raw output pair, at the bus's return point (sw 0x1c1d18) the pair the bus goes on with and the registers. Checks, per
TYPE:

1. the reverb's input pair, every block, the ref run's (nothing of the boost reaches the sends);
2. step 0 blocks: wr_rvboost_back not reached (the step-0 path, a JUMP to wr_fdn8), the bus's pair the ref run's word
   for word;
3. steps 1..4: the raw pair the ref run's word for word (the boost does not feed back into the reverb), the bus's pair
   exactly the raw x the step's float32 gain (dnfw.fdn8.boost.apply), and, over the blocks that sound, its RMS over
   the raw's within 0.1 dB of 3 x step dB;
4. every register the C convention keeps (R3 R5-R7 R9-R11 R13-R15, I0-I3 I5-I7) at the bus's return as in the ref run;
5. the wet sounds (> FLOOR in >= MIN_SOUNDING boosted blocks), finite.
Also numbers: the instructions of a boosted block over its ref block (the cost), held to dnfw.fdn8.boost.GATE_COST.

A control: the boost run's raw pair with one bit flipped in one boosted block must fail check 3.
"""

from __future__ import annotations

import math
import os
import struct

import numpy as np

from dnfw.fdn8 import boost as BO
from dnfw.waverider import dsp
from dnfw.waverider import loader as LD

import sharc_sendfx_step as SF

SITE, BACK = dsp.REVERB_SITE_SW, 0x1C1D18
IO = BO.IO
TYPES = {"STOCK": 0x100, "FDN8": 0x000, "LONG": 0x200}         # the frame's k 48 (Reverb FX Routing)
# (2026-12-23: 90 blocks were too few: FDN8's and LONG's wet had not come out yet, silent in both runs; sendfx's 176 for
# FDN8 (its 31 clearing blocks and its lines), LONG past its shortest line, 185 blocks, after the clear)
BLOCKS = {"STOCK": 40, "FDN8": 176, "LONG": 264}
FLOOR, MIN_SOUNDING = 1e-5, 6
F_ONE, F_ZERO = 0x3F800000, 0
KEEP = tuple(f"R{k}" for k in (3, 5, 6, 7, 9, 10, 11, 13, 14, 15)) + ("I0", "I1", "I2", "I3", "I5", "I6", "I7")
CONTROL_TYPE, CONTROL_BLOCK = "STOCK", 31   # (31 % 5 = 1: a boosted block)


def step_at(b: int) -> int:
    return b % BO.STEPS


def frames(M5, sound, machines, reverb_type: int, blocks: int):
    """sendfx's ours frames (PI-SD on track 0, every send up) with the Reverb TYPE set; the delay on XDLY"""
    from dnfw.perc import machines as PM
    glob = SF.tail_words(13, ours=True)
    glob[SF.FX_TYPE_OFFSETS[0]] = reverb_type
    words = {**M5.perc_words(PM.NAMES.index("PI-SD")), **{s: 0x7F00 for s in SF.SEND_SLOTS}}

    def build(b):
        f = M5.base_frame(sound, machines, t0=5, overrides=words, trigger=b % 12 == 1)
        for o, v in glob.items():
            f.put(o, v)
        return f.to_bytes()
    fr = [build(b) for b in range(blocks)]
    return lambda b: fr[b]


def run_type(M5, init, fb, blocks: int, boosted: bool, flip_at: int | None = None) -> dict:
    m2 = M5.m2
    back_label = LD._label_sw("xdly", dsp.XDLY_SW)[f"{BO.LABEL}_back"]
    state, caps = init, []

    def pair(st):
        p = m2.word(st, IO + 12) or 0
        a_l, a_r = m2.word(st, p) or 0, m2.word(st, p + 4) or 0
        return tuple((m2.word(st, a + 4 * k) or 0) & 0xFFFFFFFF for a in (a_l, a_r) for k in range(32))

    def pair_in(st):
        p = m2.word(st, IO + 4) or 0
        a_l, a_r = m2.word(st, p) or 0, m2.word(st, p + 4) or 0
        return tuple((m2.word(st, a + 4 * k) or 0) & 0xFFFFFFFF for a in (a_l, a_r) for k in range(32))

    for b in range(blocks):
        cur = {}
        step = step_at(b) if boosted else 0

        def at_site(r, step=step):
            m2.poke(r.state, BO.EX, step << BO.SHIFT | 1)
            for k, w in enumerate((F_ONE, F_ZERO, F_ONE, F_ZERO)):      # the second page's defaults (sd f wl wr)
                m2.poke(r.state, BO.EX + 4 * (k + 1), w)
            cur["in"] = pair_in(r.state)

        def at_raw(r):
            if flip_at == b:
                p = m2.word(r.state, IO + 12) or 0
                a = m2.word(r.state, p) or 0
                m2.poke(r.state, a, (m2.word(r.state, a) or 0) ^ 0x00400000)
            cur["raw"] = pair(r.state)

        def at_back(r):
            cur["out"] = pair(r.state)
            cur["regs"] = {k: r.state.uregs.get(k) for k in KEEP}

        hooks = {SITE: at_site, back_label: at_raw, BACK: at_back}
        res = M5.run_blocks(state, lambda _b, b=b: fb(b), 1, extra_hooks=hooks)
        if not res.get("ok"):
            return {"caps": caps, "halt": f"block {b}: {res.get('halt')}"}
        state = res["state"]
        if "in" not in cur or "out" not in cur:
            return {"caps": caps, "halt": f"block {b}: the reverb's call or return not reached"}
        cur["step"] = step
        cur["cost"] = res.get("instructions")
        caps.append(cur)
    return {"caps": caps, "halt": None}


def f32s(words) -> np.ndarray:
    return np.frombuffer(struct.pack(f"<{len(words)}I", *words), dtype=np.float32)


def check_type(name: str, ref: dict, bst: dict) -> tuple[dict, dict]:
    checks, numbers = {}, {}
    ok = ref["halt"] is None and bst["halt"] is None
    checks[f"{name}: both runs return every block, the reverb called and returned"] = ok
    if not ok:
        numbers[name] = {"halts": [ref["halt"], bst["halt"]]}
        return checks, numbers
    same_in = same0 = raw_same = exact = regs = True
    no_raw0 = True
    db_err, sounding, finite = [], 0, True
    first_bad = None
    for b, (x, y) in enumerate(zip(ref["caps"], bst["caps"])):
        same_in &= x["in"] == y["in"]
        regs &= x["regs"] == y["regs"]
        s = y["step"]
        if s == 0:
            no_raw0 &= "raw" not in y
            same0 &= y["out"] == x["out"]
            continue
        raw = y.get("raw")
        if raw is None or raw != x["out"]:
            raw_same = False
            first_bad = first_bad or (b, "raw")
            continue
        want = BO.apply(list(f32s(raw)), s)
        got = f32s(y["out"])
        if not np.array_equal(np.asarray(want, dtype=np.float32).view(np.uint32), got.view(np.uint32)):
            exact = False
            first_bad = first_bad or (b, "out")
        r = f32s(raw).astype(np.float64)
        finite &= bool(np.all(np.isfinite(got)))
        if np.sqrt(np.mean(r * r)) > FLOOR:
            sounding += 1
            g = got.astype(np.float64)
            db = 20 * math.log10(np.sqrt(np.mean(g * g)) / np.sqrt(np.mean(r * r)))
            db_err.append(abs(db - BO.DB_STEP * s))
    checks[f"{name}: the reverb's input pair the ref run's, every block"] = same_in
    checks[f"{name}: step 0: the step-0 path (wr_rvboost_back not reached), the bus's pair the ref run's"] = same0 and no_raw0
    checks[f"{name}: steps 1..4: the reverb's raw output the ref run's (no feedback)"] = raw_same
    checks[f"{name}: steps 1..4: the bus's pair exactly the raw x the step's float32 gain"] = exact
    checks[f"{name}: steps 1..4: RMS gain within 0.1 dB of 3 x step dB, every sounding block"] = (
        bool(db_err) and max(db_err) <= 0.1)
    checks[f"{name}: every register the C convention keeps as in the ref run at the bus's return"] = regs
    checks[f"{name}: the wet sounds (> {FLOOR:g} in >= {MIN_SOUNDING} boosted blocks), finite"] = (
        sounding >= MIN_SOUNDING and finite)
    costs = [y["cost"] - x["cost"] for x, y in zip(ref["caps"], bst["caps"])
             if y["step"] and x.get("cost") is not None and y.get("cost") is not None]
    if costs:
        checks[f"{name}: a boosted block's cost <= {BO.GATE_COST} instructions over the ref's"] = max(costs) <= BO.GATE_COST
    numbers[name] = {"blocks": len(bst["caps"]), "sounding boosted blocks": sounding,
                     "max |dB error|": round(max(db_err), 6) if db_err else None,
                     "boosted block cost over ref (instructions)": [min(costs), max(costs)] if costs else None,
                     "first difference": first_bad}
    return checks, numbers


def run(M5, snap, m2mach, m5img, stockimg, sound, machines) -> dict:
    import sharc_stockout_step as SO
    only = os.environ.get("BOOST_ONLY")                 # a TYPE's name: run it alone (while the step is built)
    checks, numbers = {}, {}
    for name, tw in TYPES.items():
        if only and name != only:
            continue
        fb = frames(M5, sound, machines, tw, BLOCKS[name])
        ref = run_type(M5, M5.init_on(snap, m2mach, SO.fresh(m5img), warm=True), fb, BLOCKS[name], boosted=False)
        bst = run_type(M5, M5.init_on(snap, m2mach, SO.fresh(m5img), warm=True), fb, BLOCKS[name], boosted=True)
        c, n = check_type(name, ref, bst)
        checks.update(c)
        numbers.update(n)
        if name == CONTROL_TYPE:
            ctl = run_type(M5, M5.init_on(snap, m2mach, SO.fresh(m5img), warm=True), fb, CONTROL_BLOCK + 1,
                           boosted=True, flip_at=CONTROL_BLOCK)
            cut = {"halt": ref["halt"], "caps": ref["caps"][:CONTROL_BLOCK + 1]}
            cc, _ = check_type("control", cut, ctl)
            checks[f"control: one bit of the raw output flipped in block {CONTROL_BLOCK} fails the exact gain check"] = (
                ctl["halt"] is None and not cc["control: steps 1..4: the reverb's raw output the ref run's (no feedback)"])
    return {"ok": bool(checks) and all(checks.values()), "checks": checks, "numbers": numbers}
