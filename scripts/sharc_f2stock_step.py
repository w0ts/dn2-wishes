"""FILTER 2 = a full copy of filter 1 (2026-11-26, the User; dnfw.filter2.stock, docs/design/effects/filter2.md): the gate's `f2stock`
step, the SHARC runner on this tree's DSP image (dnfw.waverider.dsp.section7).

One run, every voice slot a case: slot s plays WaveTone on track s (a note at block 1, stock's filter envelope
triggered), filter 1 = a filter type with knob values of its own, and FILTER 2 ON on the same slot with the same TYPE
and the same values (MIX 127, DRIV 0):

  slots 0..7   Elektron's types, SER: MULTI-MODE, LOWPASS 4, EQUALIZER, COMB -, LEGACY LP/HP (its TYPE 0, 1, 2),
               COMB +. Each block, at wr_f2's entry the slot's block is set to what filter 1's render took on that
               block, so FILTER 2's X is the same input; at the crossfade (wr_f2_premix_stock) X == filter 1's output
               (after LEGACY's crossfade), bit for bit; FILTER 2's state == filter 1's (the type's state words; LEGACY
               also its crossfade words, stock's at engine +0x13e9c + 0x38 s). The combs' rings are zero from the DSP
               image's load (as stock's); IGNORED: the state words left out.
  slots 8..12  TYPE 7..11, filter 1's ANALOG machine (SVF LADR OTA DIOD MS20), PAR: F2_IN set to what a2f's slot work
               took for filter 1 on that block; at wr_f2_premix_a2 X == a2f's output for the slot, bit for bit; FILTER
               2's ANALOG state (design.A2_STATE, words 0..11) == a2f's.
  slot 13      COMB - taken on block 0 (filter 1: MULTI-MODE): the comb runs from its first block, never a dry block
               (2026-12-10, the User's DN2: the slot was left dry 16 blocks, 10.7 ms, while its ring was cleared, a
               click on each voice's first comb note; the rings are now zero from the DSP image's load, as stock's,
               test_f2_rings): from block 2 on (its note at block 1) its ring changes every block with sound (a dry
               slot writes none).

2026-11-26 (claude/f2open): FILTER 2 runs its own base-width band (BASE WDTH BW.RT) as filter 1 runs its (stock's
setup 0xb813e8 and render 0xb81368, before the filter when BW.RT is PRE, after it when POST). Each slot has a band of
its own (BAND, filter 1's and FILTER 2's the same): X is set to filter 1's filter input at FILTER 2's filter's entry
(the type's render, a2f's slot work) instead of only at wr_f2's entry (FILTER 2's PRE band runs on X before it), and
the band is a check of its own: FILTER 2's band render gets the input filter 1's band got that block; its output and
its 8 words after it == filter 1's, bit for bit, every block, at the same place (PRE / POST); not on slot 13.

2026-12-25: with our voice chain in the image (dnfw.voicechain, the default) filter 1 and its band run inside wr_vc, two
voices at once on one block of pairs: what they take and give is read there (sharc_chain_taps), their words where stock
keeps them (the chain does too). FILTER 2 runs two slots with the same loop and BW.RT at once too (dnfw.filter2.twos: here
3 + 7, 4 + 6): the same is done on its pairs. Every slot's filter 1 must have been seen, every block. A build without the chain is
watched at stock's own functions, as before.

PASS when every check holds every block and no run halts.

    DT2_SECTIONS=../sec112 python scripts/sharc_f2stock_step.py --image STOCK.syx [--json OUT] [--blocks N]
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
RET_ALL = 0x1C98B9                              # the chain's render loop: every slot's filter arm ends here
LEG_XF_STOCK, LEG_XF_STRIDE = 0x13E9C, 0x38     # LEGACY's crossfade words (engine offset, a slot)
LEG_XF_WORDS = (0, 1, 2, 7, 8, 9)               # (a start, a, a's step, b start, b, b's step)
# state words left out of the comparison (measured 2026-11-26): the combs' 16 (the ring: ours) and 17 (filter 1's 1,
# ours 0); LEGACY's 1 (filter 1's holds 20 s, written outside the four Legacy functions, which FILTER 2 runs: its own
# differs; the output is equal bit for bit every block without it)
IGNORED = {4: (16, 17), 6: (16, 17), 5: (1,)}
CLEAR_SLOT = 13
# slot -> (FILTER 2 TYPE, its knobs over BASE); filter 1's ColdFire type is design.cf_type(TYPE)
BASE = dict(freq=80, res=70, g=40, env=96, key=50, atk=10, dec=70, sus=30, rel=60, dly=0, rset=0)
CASES = {0: (1, dict(g=40)), 1: (2, dict(res=100)), 2: (3, dict(g=70, res=90)), 3: (4, dict(g=40)),
         4: (5, dict(g=0)), 5: (5, dict(g=1, freq=60)), 6: (5, dict(g=2, freq=50)), 7: (6, dict(g=90, res=110)),
         8: (7, dict(g=0, sus=100, rel=40, dly=0)), 9: (8, dict(g=32, sus=90, rel=80, dly=40, atk=0)),
         10: (9, dict(g=64, sus=127, rel=20, dly=70)), 11: (10, dict(g=90, sus=110, rel=60, dly=100, res=120)),
         12: (11, dict(g=127, sus=70, rel=100, dly=127, key=100)), CLEAR_SLOT: (4, dict(g=60))}
# the frame's record indices (dnfw.waverider.frame.RECORD_FIELDS) of each knob
PARAM = dict(g=66, freq=67, res=68, env=69, dly=70, atk=71, dec=72, sus=73, rel=74, key=79)
# 2026-11-26 (the User: BASE / WDTH / BW.RT on FILTER 2): each slot's base-width band (BASE, WDTH, BW.RT: 0 PRE, 1 POST),
# filter 1's (records 76, 77, 78) and FILTER 2's the same
BANDS = ((0, 127, 0), (40, 60, 0), (40, 60, 1), (90, 20, 1), (127, 0, 0), (10, 100, 1), (64, 64, 0), (0, 127, 1))
BAND = {s: BANDS[s % len(BANDS)] for s in range(16)}
F1_BW, F1_BW_STRIDE = 0x2533E0, 0x20            # filter 1's band words a slot (engine 0x241298 + 0x12148 + 0x20 s)
F1_BW_RET = {0x1C95A6: False, 0x1C9B81: True}   # where filter 1's band render returns: before its filter, after it
# (2026-12-29, F2ATK) LOWPASS 4's setup's cutoff (state word ST.LP4_CUT) follows the slot's cutoff 24 samples a step from
# where it was: stock's boot leaves filter 1's at 1.0 (wide open), and FILTER 2's init starts it at the slot's own cutoff
# (dnfw.filter2.stock._init: a slot taking LOWPASS 4 on a note let ~5 blocks through nearly open). So filter 1's word is
# set to the one FILTER 2 starts from before block 0 (a one-block pass first reads it at the setup's last entry on block 0:
# stock's init runs the setup once itself, still at 1.0, then FILTER 2 stores the cutoff, measured 0x3f2b7431 for slot 1);
# every other word and slot as ever, bit for bit
LP4 = 2


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=19)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import gen_inserts_asm as GEN
    import sharc_chain_taps as CT
    import sharc_waverider_m5 as M
    from dnfw.engines.analog2.filters import program as AP
    from dnfw.filter2 import design as D
    from dnfw.filter2 import program as P
    from dnfw.filter2 import stock as ST
    from dnfw.voicechain import design as VD
    from dnfw.voicechain import live as VC
    from dnfw.waverider import dsp
    FR, m2, fx = M.FR, M.m2, M.fx
    if "f2" not in dsp.objects() or "a2f" not in dsp.objects():
        print("FAIL: this tree's DSP image has no f2.asm or a2f.asm")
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
    premix_stock, premix_a2, a2_slot = (sw_of("f2", P.PREMIX_STOCK), sw_of("f2", P.PREMIX_A2), sw_of("a2f", AP.SLOT))
    f2_bw_ret = {sw_of("f2", P.BW_RET[post]): post for post in (False, True)}
    dk = M.m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    # (2.0 stage 4 family 4) the A2 models are genies: their units LIVE as the loader leaves them (dnfw.waverider.loader
    # preloaded, the wish-fx lamp installed), so FILTER 2's ANALOG types run them as before
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))
    sound, machines = M.m4.init_sound(a.image)
    kn = {s: dict(BASE, **over) for s, (_, over) in CASES.items()}
    typ = {s: t for s, (t, _) in CASES.items()}
    cf = {s: (0 if s == CLEAR_SLOT else D.cf_type(t)) for s, t in typ.items()}
    taps = CT.taps() if VC.chain_on() else None      # None: stock's own chain runs filter 1
    # with the chain filter 1 is its loops: MULTI-MODE's does not write the three words where stock's function (still
    # FILTER 2's for one slot alone) leaves its last sample's inner values, and which nothing reads
    ignored = {**IGNORED, 1: VD.MM_SCRATCH} if taps else IGNORED
    renders = {ST.TYPES[t]["render"] for t in ST.TYPES}

    pair_at = {}                                    # FILTER 2's two slots at once: label's role -> sw
    if taps:
        unit = (sharc / f"{_LD.span_name(_LD.F2_UNITS[0]) if _LD.F2_UNITS else 'f2'}.asm").read_text()
        pair_at = {role: sw_of("f2", label) for role, label in CT.twos_labels(unit)._asdict().items()}

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s in CASES:
            f.header(FR.MACHINE, s, 1)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00 + 0x100 * (s % 7))
            if b == 1:
                f.trigger(s, masks=(34, 38))
            f.header(FR.FILTER, s, cf[s])
            for k, idx in PARAM.items():
                f.param(s, idx, kn[s][k] << 8)
            f.param(s, 75, kn[s]["rset"])
            bs, wd, rt = BAND[s]
            f.param(s, 76, bs << 8)
            f.param(s, 77, wd << 8)
            f.param(s, 78, rt)
        return f.to_bytes()

    par = sum(1 << s for s, t in typ.items() if t >= 7)
    words = [D.MAGIC | 1, sum(1 << s for s in CASES) | par << 16]
    for s in range(16):
        if s in CASES:
            k = kn[s]
            words += list(D.pack_slot(freq=float(k["freq"]), res=k["res"], env=k["env"], key=k["key"], drive=0, mix=127,
                                      atk=k["atk"], dec=k["dec"], sus=k["sus"], rel=k["rel"], dly=k["dly"],
                                      rset=k["rset"], typ=typ[s], g=k["g"], base=BAND[s][0], wdth=BAND[s][1],
                                      bwrt=BAND[s][2]))
        else:
            words += [0] * D.SLOT_PKT

    def rd(st, adr, n):
        return [m2.word(st, adr + 4 * i) or 0 for i in range(n)]

    def stock_state(s):
        return D.STOCK_DDR + D.STOCK_STRIDE * s

    checks, numbers = {}, {"premix_stock": hex(premix_stock), "premix_a2": hex(premix_a2), "a2f slot": hex(a2_slot)}
    bad = {s: [] for s in CASES}
    band_bad = {s: [] for s in CASES if s != CLEAR_SLOT}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        f1_lp4 = {s: ST.ENGINE + ST.TYPES[LP4]["state"] + ST.TYPES[LP4]["stride"] * s for s in CASES if typ[s] == LP4}
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        for k, w in enumerate(words):
            m2.poke(state.state, D.pkt_ddr() + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
        inited = {}

        def at_setup(r):
            st = m2.word_reg(r, "R4")
            for s in f1_lp4:
                if st == stock_state(s):        # the last entry of the block: init may run one itself
                    inited.setdefault(s, []).append(m2.word(r.state, st + 4 * ST.LP4_CUT) or 0)
        rr = M.run_blocks(state, lambda _b: frame(0), 1, extra_hooks={ST.TYPES[LP4]["setup"]: at_setup})
        if not rr.get("ok") or set(inited) != set(f1_lp4):
            print(f"FAIL the LOWPASS 4 pass: halt {rr.get('halt')}, FILTER 2's inits seen {sorted(inited)}")
            return 1
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        for s, adr in f1_lp4.items():
            numbers[f"LOWPASS 4 slot {s}: filter 1's cutoff word (the boot's), set to FILTER 2's start"] = (
                hex(m2.word(state.state, adr + 4 * ST.LP4_CUT) or 0), [hex(v) for v in inited[s]])
            m2.poke(state.state, adr + 4 * ST.LP4_CUT, inited[s][-1])
        for k, w in enumerate(words):
            m2.poke(state.state, D.pkt_ddr() + 4 * k if k < D.PKT_WORDS else D.slots_ddr() + 4 * (k - D.PKT_WORDS), w)
        bufp = [m2.word(state.state, D.BUFFERS + 4 * s) or 0 for s in range(16)]
        slot_of = {b: s for s, b in enumerate(bufp)}
        ring13 = ()
        for b in range(a.blocks):
            cur = {"in1": {}, "out1": {}, "st1": {}, "a2in": {}, "x": {}, "last": None, "bw": {}, "bwlast": None,
                   "chain band": set(), "pair band": set()}

            def f2_slot(r):
                return m2.word(r.state, D.C["s"]) or 0

            def put_x(r, words):
                for i, w in enumerate(words):
                    m2.poke(r.state, D.X + 4 * i, w)

            def at_render(r):
                if m2.word_reg(r, "R8") == D.X:          # FILTER 2's filter: X its input = filter 1's filter's input
                    s = f2_slot(r)                       # (FILTER 2's band PRE ran on X before: the band has its own
                    if s in cur["in1"]:                  # check, at_bw)
                        put_x(r, cur["in1"][s])
                    return
                if taps:                                 # (one of the chain's own calls: chain_filter_in has it)
                    return
                s = slot_of.get(m2.word_reg(r, "R8"))
                if s is not None and s in CASES and typ[s] <= 6 and s not in cur["in1"]:
                    cur["in1"][s] = rd(r.state, bufp[s], 32)
                    cur["st1"][s] = m2.word_reg(r, "R4")
                    cur["last"] = s

            def at_ret(r):
                s = cur["last"]
                if s is not None:
                    cur["out1"][s] = rd(r.state, bufp[s], 32)
                    cur["last"] = None

            def chain_lanes(r):
                """the block of pairs of our chain's job: the cases' slots in it -> their samples"""
                got = CT.lanes(lambda adr, n: rd(r.state, adr, n))
                return {s: x for s, x in got.items() if s in CASES}

            def chain_filter_in(r):
                for s, x in chain_lanes(r).items():
                    if typ[s] <= 6 and s != CLEAR_SLOT:
                        cur["in1"][s] = x
                        cur["st1"][s] = CT.filter_state(ST.TYPES[typ[s]]["render"], s)

            def chain_filter_out(r):
                for s, x in chain_lanes(r).items():
                    if s in cur["in1"]:
                        cur["out1"][s] = x

            def chain_band_in(r):
                for s, x in chain_lanes(r).items():
                    cur["bw"].setdefault(s, {})["in"] = x
                    cur["chain band"].add(s)

            def chain_band_out(post):
                def hook(r):                             # (also passed when the job has no band here)
                    for s, x in chain_lanes(r).items():
                        if s in cur["chain band"]:
                            cur["chain band"].discard(s)
                            cur["bw"][s] |= {"out1": x, "st1": rd(r.state, F1_BW + F1_BW_STRIDE * s, 8), "post1": post}
                return hook

            def at_a2(r):
                if m2.word(r.state, AP.C["bufb"]) == D.X:    # FILTER 2's ANALOG: X = a2f's input for filter 1
                    s = f2_slot(r)
                    if s in cur["a2in"]:
                        put_x(r, cur["a2in"][s])
                    return
                s = slot_of.get(m2.word(r.state, AP.C["bufb"]))
                if s is not None and s in CASES:
                    cur["a2in"][s] = rd(r.state, bufp[s], 32)

            def at_bw(r):                                # the base-width band's render: filter 1's or FILTER 2's
                st, buf = m2.word_reg(r, "R4"), m2.word_reg(r, "R8")
                if F1_BW <= st < F1_BW + 16 * F1_BW_STRIDE:
                    s = (st - F1_BW) // F1_BW_STRIDE
                    if s in CASES:
                        cur["bw"].setdefault(s, {})["in"] = rd(r.state, buf, 32)
                        cur["bwlast"] = (1, s, st, buf)
                elif D.BW_DDR <= st < D.BW_DDR + 16 * D.BW_STRIDE and buf == D.X:
                    s = (st - D.BW_DDR) // D.BW_STRIDE
                    put_x(r, cur["bw"].get(s, {}).get("in", [0] * 32))      # the same input as filter 1's band
                    cur["bwlast"] = (2, s, st, buf)

            def at_bw_ret(post):
                def hook(r):
                    if cur["bwlast"] is None:
                        return
                    who, s, st, buf = cur["bwlast"]
                    cur["bwlast"] = None
                    e = cur["bw"].setdefault(s, {})
                    e[f"out{who}"] = rd(r.state, buf, 32)
                    e[f"st{who}"] = rd(r.state, st, 8)
                    e[f"post{who}"] = post
                return hook

            def at_cap(r):
                for s in CASES:
                    if typ[s] >= 7:
                        cur["out1"][s] = rd(r.state, bufp[s], 32)

            def at_f2(r):
                for s in CASES:
                    if s == CLEAR_SLOT:
                        cur["pre13"] = rd(r.state, bufp[s], 32)
                    elif typ[s] <= 6:
                        for i, w in enumerate(cur["in1"].get(s, [0] * 32)):
                            m2.poke(r.state, bufp[s] + 4 * i, w)
                    else:
                        for i, w in enumerate(cur["a2in"].get(s, [0] * 32)):
                            m2.poke(r.state, D.F2_IN + 128 * s + 4 * i, w)

            def pair_slots(r):
                return enumerate(CT.twos_lanes(lambda adr, n: rd(r.state, adr, n)))

            def put_lane(r, side, words):
                for adr, w in zip(CT.lane_words(side), words, strict=True):
                    m2.poke(r.state, adr, w)

            def lane(r, side):
                return [m2.word(r.state, adr) or 0 for adr in CT.lane_words(side)]

            def pair_filter_out(r):                      # (before the band POST, as at_premix)
                cur["x"] |= {s: lane(r, side) for side, s in pair_slots(r)}

            def pair_band_in(r):                         # the same inputs as filter 1's band and filter
                for side, s in pair_slots(r):
                    put_lane(r, side, cur["bw"].get(s, {}).get("in", [0] * 32))
                    cur["pair band"].add(s)

            def pair_filter_in(r):
                for side, s in pair_slots(r):
                    if s in cur["in1"]:
                        put_lane(r, side, cur["in1"][s])

            def pair_band_out(post):
                def hook(r):                             # (also passed when the pair has no band here)
                    for side, s in pair_slots(r):
                        if s in cur["pair band"]:
                            cur["pair band"].discard(s)
                            cur["bw"][s] |= {"out2": lane(r, side), "post2": post,
                                             "st2": rd(r.state, D.BW_DDR + D.BW_STRIDE * s, 8)}
                return hook

            def at_premix(r):
                cur["x"][m2.word(r.state, D.C["s"]) or 0] = rd(r.state, D.X, 32)

            def at_end(r):
                cur["post13"] = rd(r.state, bufp[CLEAR_SLOT], 32)
                cur["ring13"] = tuple(rd(r.state, D.ring(CLEAR_SLOT), D.RING_WORDS))
                cur["s2"], cur["s1"] = {}, {}
                for s in CASES:
                    t = typ[s]
                    if s == CLEAR_SLOT:
                        continue
                    if t <= 6:
                        n = ST.TYPES[t]["stride"] // 4
                        cur["s1"][s] = rd(r.state, cur["st1"].get(s, 0), n)
                        cur["s2"][s] = rd(r.state, stock_state(s), n)
                        if t == 5:               # (the crossfade's six words; stock's 3..6 are other types')
                            xf1 = rd(r.state, ST.ENGINE + LEG_XF_STOCK + LEG_XF_STRIDE * s, 10)
                            xf2 = rd(r.state, stock_state(s) + D.LEG_XF, 10)
                            cur["s1"][s] += [xf1[k] for k in LEG_XF_WORDS]
                            cur["s2"][s] += [xf2[k] for k in LEG_XF_WORDS]
                        for k in ignored.get(t, ()):
                            for c in (cur["s1"][s], cur["s2"][s]):
                                c[k] = 0
                    else:
                        cur["s1"][s] = rd(r.state, AP.STATE + AP.SLOT_BYTES * s, 12)
                        cur["s2"][s] = rd(r.state, D.A2_STATE + D.A2_SLOT_BYTES * s, 12)
            hooks = {fn: at_render for fn in renders}
            hooks.update({RET_ALL: at_ret, a2_slot: at_a2, D.CAP_SW: at_cap, D.F2_SW: at_f2, premix_stock: at_premix,
                          premix_a2: at_premix, D.RESUME_SW: at_end, P.BW_RENDER: at_bw})
            hooks.update({adr: at_bw_ret(post) for adr, post in {**F1_BW_RET, **f2_bw_ret}.items()})
            if taps:
                before_end, filter_in = chain_band_out(False), chain_filter_in

                def at_filter(r):                        # (the band before the filter ends where the filter starts)
                    before_end(r)
                    filter_in(r)
                assert taps.before.end == taps.filter_in
                hooks.update({taps.before.start: chain_band_in, taps.filter_in: at_filter, taps.filter_out: chain_filter_out,
                              taps.after.start: chain_band_in, taps.after.end: chain_band_out(True),
                              pair_at["band"]: pair_band_in, pair_at["filters"]: pair_filter_in,
                              pair_at["filtered"]: pair_filter_out,
                              pair_at["before"]: pair_band_out(False), pair_at["after"]: pair_band_out(True)})
            rr = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks=hooks)
            if not rr.get("ok") or "post13" not in cur:
                checks["every block returns"] = False
                numbers["halt"] = f"block {b}: {rr.get('halt') or 'a hook not reached'}"
                break
            state = rr["state"]
            for s in CASES:
                if s == CLEAR_SLOT:
                    continue
                why = []
                if cur["x"].get(s) is None or cur["x"].get(s) != cur["out1"].get(s):
                    got, want = cur["x"].get(s) or [], cur["out1"].get(s) or []
                    why.append(("output", [(i, hex(x), hex(y)) for i, (x, y) in enumerate(zip(want, got)) if x != y][:3]
                                or (len(want), len(got))))
                sd = [i for i, (x, y) in enumerate(zip(cur["s1"][s], cur["s2"][s])) if x != y]
                if sd:
                    why.append(("state words (i, filter 1, FILTER 2)",
                                [(i, hex(cur["s1"][s][i]), hex(cur["s2"][s][i])) for i in sd[:6]]))
                if why:
                    bad[s].append((b, why))
                if s in band_bad:                    # the band: FILTER 2's == filter 1's, the same input, every block
                    e = cur["bw"].get(s, {})
                    want = (BAND[s][2] == 1,) * 2
                    got = (e.get("post1"), e.get("post2"))
                    if got != want or e.get("out1") is None or e.get("out1") != e.get("out2") or \
                            e.get("st1") != e.get("st2"):
                        band_bad[s].append((b, {"where (filter 1, FILTER 2; want)": (got, want),
                                                "output": [(i, hex(x), hex(y)) for i, (x, y) in
                                                           enumerate(zip(e.get("out1") or [], e.get("out2") or []))
                                                           if x != y][:3],
                                                "state": [(i, hex(x), hex(y)) for i, (x, y) in
                                                          enumerate(zip(e.get("st1") or [], e.get("st2") or []))
                                                          if x != y][:4]}))
            # a comb that runs writes into its ring every sample (wrapping at its delay): from block 2 (its note at block
            # 1) its ring changes every block whose input has sound, and holds sound (a dry slot writes none). Its output
            # is its input until the delay has passed, so an unchanged slot is not a dry slot
            if b >= 2 and any(cur["pre13"]) and (cur["ring13"] == ring13 or not any(cur["ring13"])):
                bad[CLEAR_SLOT].append((b, "the slot left dry: its ring did not change"))
            ring13 = cur["ring13"]
            print(f"block {b}: off {[s for s in CASES if bad[s] and bad[s][-1][0] == b]}; slot {CLEAR_SLOT}: input "
                  f"{sum(1 for w in cur['pre13'] if w)}/32 words, ring {sum(1 for w in ring13 if w)} words not zero, "
                  f"out == in {cur['post13'] == cur['pre13']}", flush=True)
        checks.setdefault("every block returns", True)
    names = {s: (ST.TYPES[t]["name"] if t <= 6 else f"ANALOG TYPE {t}") + f" (slot {s}, G {kn[s]['g']})"
             for s, t in typ.items()}
    for s in CASES:
        what = ("a comb taken runs at once: never a dry block" if s == CLEAR_SLOT else
                "FILTER 2 == filter 1, output and state, bit for bit, every block")
        checks[f"{names[s]}: {what}"] = not bad[s] and checks["every block returns"]
        if bad[s]:
            numbers[names[s]] = bad[s][:4]
    for s, why in band_bad.items():
        c = (f"{names[s]}: its base-width band (BASE {BAND[s][0]} WDTH {BAND[s][1]} {'POST' if BAND[s][2] else 'PRE'}) "
             "== filter 1's, output and state, bit for bit, every block")
        checks[c] = not why and checks["every block returns"]
        if why:
            numbers[f"band slot {s}"] = why[:3]
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    print(json.dumps(numbers, default=str)[:4000], flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    failed = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(failed)) if failed else
          f"PASS: FILTER 2 == filter 1 bit for bit, Elektron's six (LEGACY's three), the five ANALOG machines and the "
          f"base-width band; the "
          f"comb taken runs at once ({a.blocks} blocks)", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
