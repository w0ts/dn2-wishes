"""FILTER 2's TYPE switched on a slot, as FILTER 2 SEL's live preview does it (2026-12-10, the User's DN2: the cursor
OFF -> MULTI-MODE -> LOWPASS 4 -> LEGACY LP/HP -> COMB - on FM TONE's track, no note playing; then the whole unit silent,
the three FX returns and the analog outputs stamping a clip every block until a restart): the SHARC runner on this
tree's DSP image (dnfw.waverider.dsp.section7), no NaN or infinity anywhere FILTER 2 writes, and none in the sends.

Each case is a voice slot of its own (slot s plays track s), with FILTER 2's TYPE stepping through a list, HOLD blocks a
TYPE (the preview's pace is slower; a type's first blocks are the ones that matter), its knobs the type's defaults
(csrc/filter2/f2.c f2_g_def, f2_res_def; FREQ 127, ENV 64, MIX 127, the rest 0), with or without a note:

  0  OFF, MULTI-MODE, LOWPASS 4, LEGACY LP/HP, COMB -   no note (the DN2's path)
  1  the same                                           a note at block 1
  2  COMB - alone                                       no note
  3  LEGACY LP/HP alone                                 no note
  4  LOWPASS 4, LEGACY LP/HP                            no note
  5  EQUALIZER, COMB -                                  no note
  6  EQUALIZER, LEGACY LP/HP, MULTI-MODE, COMB +        a note at block 1
  7  COMB - alone                                       notes at NOTES_AT (the signal check)
  8  COMB + alone                                       notes at NOTES_AT (the signal check)
  9  OFF, filter 1 COMB - with FILTER 2's knobs          notes at NOTES_AT (slot 7's reference)
 10  OFF, filter 1 COMB + with FILTER 2's knobs          notes at NOTES_AT (slot 8's reference)

2026-12-10 (the User's DN2: FILTER 2 COMB - and COMB + on FM TONE exactly -180 dBFS, every note; the comb arm kept its
FDBK in the output gain's word, so the comb's output was X x FDBK): finite is not enough. Slots 7 and 8 must make real
sound: from SIGNAL_FROM on (the comb's delay passed), their RMS at wr_f2's exit at least SIGNAL_MIN x filter
1's same comb's on the same notes (slots 9 and 10).

--fill sets FILTER 2's DDR words (the stock types' states, LEGACY's scratch, the bands, PAR's input; not the comb rings,
zero from the DSP image's load since 2026-12-10) before block 0, as a unit's memory may hold them: zero (the runner's), nan (every word 0xffffffff), or rand (seeded
words). Checked every block: each case's slot block at wr_f2's exit, FILTER 2's X at the crossfade, the three send
returns (both blocks, A and B), every finite; where the first non-finite word appears: at which of stock's calls on the
slot (init, setup, reset, render entry; the state's words then) or at the crossfade. PASS when none appears.

    DT2_SECTIONS=../sec112 python scripts/sharc_f2switch_step.py --image STOCK.syx [--fill nan] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track
OFF, MULTI, LP4, EQ, COMBM, LEG, COMBP = 0, 1, 2, 3, 4, 5, 6
CASES = {0: ((OFF, MULTI, LP4, LEG, COMBM), False), 1: ((OFF, MULTI, LP4, LEG, COMBM), True), 2: ((COMBM,), False),
         3: ((LEG,), False), 4: ((LP4, LEG), False), 5: ((EQ, COMBM), False), 6: ((EQ, LEG, MULTI, COMBP), True),
         7: ((COMBM,), True), 8: ((COMBP,), True), 9: ((OFF,), True), 10: ((OFF,), True)}
# 2026-12-10 (the User's DN2, FM TONE's track: COMB - and COMB + exactly -180 dBFS, every note): the slots that must
# make sound. FILTER 2 COMB - / COMB + on slots 7 / 8, filter 1 COMB - / COMB + (FILTER 2 OFF) on slots 9 / 10 with
# the same knobs: the reference. Notes at NOTES_AT; measured from SIGNAL_FROM (the comb's delay passed)
SIGNAL = {7: 9, 8: 10}                          # FILTER 2's comb slot -> filter 1's comb slot (the reference)
F1_COMB = {9: COMBM, 10: COMBP}
NOTES_AT = (1, 20, 30)
SIGNAL_FROM = 18
SIGNAL_MIN = 0.25                               # FILTER 2's comb's RMS at least this x filter 1's comb's
PARAM = dict(g=66, freq=67, res=68, env=69, key=79)    # filter 1's knobs' record indices (sharc_f2stock_step.py)
G_DEF = (0, 0, 0, 0, 127, 0, 127)               # f2.c f2_g_def, f2_res_def (TYPE 0..6)
RES_DEF = (0, 0, 0, 64, 0, 0, 0)
RET_A, RET_B, RET_STRIDE = 0x25B168, 0x25B068, 0x300     # the send returns' blocks (program.LV_RET_*)


def finite(w: int) -> bool:
    return (w >> 23) & 0xFF != 0xFF


def f32(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w))[0]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--hold", type=int, default=3, help="blocks a TYPE")
    p.add_argument("--tail", type=int, default=24, help="blocks after the last TYPE's first block")
    p.add_argument("--fill", choices=("zero", "nan", "rand", "legxf", "ring2", "rings"), default="zero",
                   help="legxf: only LEGACY's crossfade words of every slot's state 0xffffffff, the rest zero")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import gen_inserts_asm as GEN
    import sharc_waverider_m5 as M
    from dnfw.filter2 import design as D
    from dnfw.filter2 import program as P
    from dnfw.filter2 import stock as ST
    from dnfw.waverider import dsp
    FR, m2, fx = M.FR, M.m2, M.fx
    if "f2" not in dsp.objects():
        print("FAIL: this tree's DSP image has no f2.asm")
        return 1
    sharc = HERE.parent / "csrc" / "waverider" / "sharc"

    from dnfw.waverider import loader as _LD

    def sw_of(name: str, label: str) -> int:
        """(stage 4 family 5) FILTER 2's pass is a unit (loader F2_UNITS): its labels where loader.preloaded runs it"""
        if name == "f2" and _LD.F2_UNITS:
            name = _LD.span_name(_LD.F2_UNITS[0])
        meta = json.loads((sharc / f"{name}.json").read_text())
        return _LD.preloaded_sw(name, GEN.label_sw((sharc / f"{name}.asm").read_text(), meta["instruction_offsets"],
                                int(meta["load_sw"], 16) if isinstance(meta["load_sw"], str) else meta["load_sw"], label))
    premix = sw_of("f2", P.PREMIX_STOCK)
    dk = M.m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    # (2.0 stage 4 family 4) the A2 models are genies: their units LIVE as the loader leaves them (dnfw.waverider.loader
    # preloaded, the wish-fx lamp installed), so FILTER 2's ANALOG types run them as before
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))
    sound, machines = M.m4.init_sound(a.image)
    blocks = a.hold * max(len(t) for t, _ in CASES.values()) + a.tail

    def typ_at(s: int, b: int) -> int:
        seq = CASES[s][0]
        return seq[min(b // a.hold, len(seq) - 1)]

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s, (_, note) in CASES.items():
            f.header(FR.MACHINE, s, 1)           # (WaveTone: the runner renders it; FM TONE's render is not run there)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00 if s >= 7 else 0x3C00 + 0x100 * (s % 7))
            if note and (b == 1 if s < 7 else b in NOTES_AT):
                f.trigger(s, masks=(34, 38))
            if s in F1_COMB:                     # filter 1 = the comb with FILTER 2's knobs (FREQ 127, ENV 64, LPF 127)
                t = F1_COMB[s]
                f.header(FR.FILTER, s, D.cf_type(t))
                for k, v in dict(g=G_DEF[t], freq=127, res=RES_DEF[t], env=64, key=0).items():
                    f.param(s, PARAM[k], v << 8)
        return f.to_bytes()

    def words(b):
        on = sum(1 << s for s in CASES if typ_at(s, b))
        w = [D.MAGIC | (b & 0xFFFF), on]
        for s in range(16):
            if s in CASES:
                t = typ_at(s, b)
                w += list(D.pack_slot(freq=127.0, res=RES_DEF[t], env=64, key=0, drive=0, mix=127, typ=t, g=G_DEF[t]))
            else:
                w += [0] * D.SLOT_PKT
        return w

    calls = {}                                   # stock's entry -> (type name, what)
    for t, d in ST.TYPES.items():
        for k in ("init", "setup", "reset", "render"):
            calls.setdefault(d[k], (d["name"] if t not in (4, 6) else "COMB", k))
    calls.setdefault(ST.COMB_UPDATE, ("COMB", "init's update (b80e82)"))
    first: dict[int, object] = {}
    at_render: dict[tuple, object] = {}          # (slot, type) -> the state words not finite at its first render entry
    bad = {s: [] for s in CASES}
    returns_bad: list = []
    premix_bad: list = []                        # (block, slot, type, X's words not finite at the crossfade)
    numbers: dict = {"fill": a.fill, "blocks": blocks, "hold": a.hold}
    energy: dict = {}                            # slot -> each block's sum of squares at wr_f2's exit
    sums: dict = {}                              # slot -> that sum from SIGNAL_FROM on
    st_bad: dict = {}                            # a signal slot's comb state: its first non-finite words
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        if a.fill != "zero":
            rng = random.Random(a.seed)
            # (2026-12-10: the comb rings, DDR_LO's first 16 x RING_STRIDE, are the DSP image's zeros at power-on,
            # dsp._f2_rings, as stock's: not the unit's memory, so not filled; the rest of FILTER 2's DDR is)
            fill_lo, fill_hi = D.RING_DDR + 16 * D.RING_STRIDE, D.DDR_HI
            assert D.RING_DDR == D.DDR_LO
            if a.fill == "legxf":
                adrs = [D.STOCK_DDR + D.STOCK_STRIDE * s + D.LEG_XF + 4 * k for s in range(16) for k in range(10)]
            elif a.fill in ("ring2", "rings"):          # (a diagnosis) slot 2's comb ring alone, or every other slot's
                adrs = [D.RING_DDR + D.RING_STRIDE * s + 4 * k for s in range(16) if (s == 2) == (a.fill == "ring2")
                        for k in range(D.RING_WORDS)]
            else:
                adrs = range(fill_lo, fill_hi, 4)
            for adr in adrs:
                m2.poke(state.state, adr, 0xFFFFFFFF if a.fill != "rand" else rng.getrandbits(32))
        bufp = [m2.word(state.state, D.BUFFERS + 4 * s) or 0 for s in range(16)]
        for b in range(blocks):
            for k, w in enumerate(words(b)):
                m2.poke(state.state, D.pkt_ddr() + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
            cur = {"x": {}, "end": None}

            def slot(r):
                return m2.word(r.state, D.C["s"]) or 0

            def at_call(adr):
                def hook(r):
                    st = m2.word_reg(r, "R4") or 0
                    if not (D.STOCK_DDR <= st < D.STOCK_DDR + 16 * D.STOCK_STRIDE):
                        return                   # (filter 1's own call: stock's)
                    s = (st - D.STOCK_DDR) // D.STOCK_STRIDE
                    if s not in CASES:
                        return
                    sw = [m2.word(r.state, st + 4 * i) or 0 for i in range(D.STOCK_STRIDE // 4)]
                    nx = [i for i, w in enumerate(sw) if not finite(w)]
                    xin = [m2.word(r.state, D.X + 4 * i) or 0 for i in range(32)]
                    nxin = sum(1 for w in xin if not finite(w))
                    if calls[adr][1] == "render" and (s, typ_at(s, b)) not in at_render:
                        at_render[(s, typ_at(s, b))] = {"block": b, "state words not finite": nx, "X not finite": nxin,
                                                        "state": [hex(w) for w in sw[:18]]}
                    if s in first:
                        return
                    if nx or (calls[adr][1] == "render" and nxin):
                        first[s] = {"block": b, "type": typ_at(s, b), "at the entry of": calls[adr],
                                    "state words not finite": nx[:12], "of them": len(nx),
                                    "X not finite (render's input)": nxin}
                return hook

            def at_premix(r):
                s = slot(r)
                x = [m2.word(r.state, D.X + 4 * i) or 0 for i in range(32)]
                cur["x"][s] = sum(1 for w in x if not finite(w))
                if s in CASES and cur["x"][s] and len(premix_bad) < 12:
                    premix_bad.append((b, s, typ_at(s, b), cur["x"][s]))
                if s in CASES and s not in first and cur["x"][s]:
                    first[s] = {"block": b, "type": typ_at(s, b), "at": "the crossfade (X, the type's output)",
                                "X not finite": cur["x"][s]}

            def at_end(r):
                cur["end"] = {s: sum(1 for i in range(32) if not finite(m2.word(r.state, bufp[s] + 4 * i) or 0))
                              for s in CASES}
                cur["out"] = {s: [m2.word(r.state, bufp[s] + 4 * i) or 0 for i in range(32)]
                              for s in (*SIGNAL, *SIGNAL.values())}
                cur["st"] = {s: [m2.word(r.state, D.STOCK_DDR + D.STOCK_STRIDE * s + 4 * i) or 0 for i in range(18)]
                             for s in SIGNAL}
            hooks = {adr: at_call(adr) for adr in calls}
            hooks.update({premix: at_premix, D.RESUME_SW: at_end})
            rr = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks=hooks)
            if not rr.get("ok") or cur["end"] is None:
                numbers["halt"] = f"block {b}: {rr.get('halt') or 'wr_f2 not reached'}"
                break
            state = rr["state"]
            for s, w in cur["out"].items():
                e = sum(f32(x) ** 2 for x in w if finite(x))
                energy.setdefault(s, []).append(e)
                if b >= SIGNAL_FROM:
                    sums[s] = sums.get(s, 0.0) + e
            for s, w in cur["st"].items():
                nx = [i for i, x in enumerate(w) if not finite(x)]
                if nx and s not in st_bad:
                    st_bad[s] = {"block": b, "state words not finite": nx, "state": [hex(x) for x in w]}
            for s, n in cur["end"].items():
                if n:
                    bad[s].append((b, typ_at(s, b), n))
                    if s not in first:
                        first[s] = {"block": b, "type": typ_at(s, b), "at": "wr_f2's exit (the slot's block)",
                                    "not finite": n}
            rets = {}
            for name, base in (("A", RET_A), ("B", RET_B)):
                for k in range(3):
                    n = sum(1 for i in range(64) if not finite(m2.word(state.state, base + RET_STRIDE * k + 4 * i) or 0))
                    if n:
                        rets[f"{name}{k}"] = n
            if rets:
                returns_bad.append((b, rets))
            print(f"block {b}: types {[typ_at(s, b) for s in CASES]}; not finite at the exit "
                  f"{ {s: n for s, n in cur['end'].items() if n} }; returns {rets}", flush=True)
    checks = {"every block returns": "halt" not in numbers}
    for s, (seq, note) in CASES.items():
        name = " -> ".join(ST.TYPES[t]["name"] if t else "OFF" for t in seq) + (" (a note)" if note else " (no note)")
        checks[f"slot {s} {name}: every word FILTER 2 writes finite"] = not bad[s]
        if s in first:
            numbers[f"slot {s} first"] = first[s]
        if bad[s]:
            numbers[f"slot {s} blocks"] = bad[s][:6]
    checks["the send returns finite every block"] = not returns_bad
    for s, ref in SIGNAL.items():
        got, want = sums.get(s, 0.0), sums.get(ref, 0.0)
        name = ST.TYPES[CASES[s][0][0]]["name"]
        checks[f"slot {s} FILTER 2 {name} (notes): real signal, RMS >= {SIGNAL_MIN} x filter 1's {name}'s"] = (
            want > 0.0 and got >= SIGNAL_MIN ** 2 * want)
        numbers[f"slot {s} {name} RMS / filter 1's"] = (round((got / want) ** 0.5, 4) if want else None)
        numbers[f"slot {s} energy a block"] = [f"{e:.3g}" for e in energy.get(s, [])]
        numbers[f"slot {ref} (filter 1) energy a block"] = [f"{e:.3g}" for e in energy.get(ref, [])]
        if s in st_bad:
            numbers[f"slot {s} comb state first not finite"] = st_bad[s]
    if premix_bad:
        numbers["X not finite at the crossfade (block, slot, type, words)"] = premix_bad
    numbers["at the first render"] = {f"slot {s} type {t}": v for (s, t), v in at_render.items()
                                      if v["state words not finite"] or v["X not finite"] or bad.get(s)}
    if returns_bad:
        numbers["returns"] = returns_bad[:6]
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    print(json.dumps(numbers, default=str)[:6000], flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    failed = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(failed)) if failed else
          f"PASS: FILTER 2's TYPE switched as the preview does, fill {a.fill}: every word finite ({blocks} blocks)",
          flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
