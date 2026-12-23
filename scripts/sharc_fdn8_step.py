"""The SHARC runner's fdn8 step (docs/design/effects/fdn8.md): the FX bus's reverb call, sw 0x1c1d11 to its
return at 0x1c1d18, run on the stock section 7 and on the build, block after block.

1. TYPE = stock (k 48 not 0): the build runs the stock reverb, and every block's output,
   every register at the return and every word written are the stock image's, but FDN8's own
   state words (its save area); the stock reverb's writes stay inside its sample buffers and
   a few control words (counted).
2. TYPE = FDN8: after the 32 clearing blocks (the wet silent), each block's output is
   dnfw.fdn8.ref's, bit for bit, over noise, an impulse, knob moves and SIZE 127; the ring
   at the end is the reference's word for word; every register the bus left is back at the
   return; the instructions per block (the DSP cost in the emulator, which charges every
   access alike).
3. The switches: FDN8 -> stock clears the stock reverb's buffers (22 blocks, silent), after
   which the stock reverb on silence gives exactly what a stock reverb that never had input
   gives (2026-12-17: the last clearing block also clears its other words that hold sound and S9,
   dnfw.fdn8.ref.STOCK_SOUND), and the clear changes no other word of its state; stock -> FDN8 again
   clears the ring, after which FDN8 on silence gives exact zeros.
4. TYPE = LONG (2, the longer lines): from FDN8 (the ring cleared, its table copied), each
   block's output is the reference's, bit for bit, and the ring word for word.
"""

from __future__ import annotations

import random
import struct

import numpy as np

from dnfw.fdn8 import design as FD
from dnfw.fdn8 import program as FP
from dnfw.fdn8 import ref as FR
from dnfw.waverider import dsp
import sharc_f32 as F32

SITE, BACK = dsp.REVERB_SITE_SW, 0x1C1D18
PAR, IO = 0x257918, 0x257E6C
BUF = 0x83F00000                 # the test's own buffers (DDR, used by nothing)
INL, INR, OUTL, OUTR, PAIRI, PAIRO = (BUF + k * 0x100 for k in range(6))
MARK = 0x7FC00001                # a NaN marker: every output word must be written
ALIAS = 0x28000000
# (2026-12-17, family 6) the stock reverb stores its output pair through modified pointers, which the emulator puts at the
# byte-scaled alias (alias() below, as the stock delay's: sharc_xdly_step.alias). Until then call() read only OUTL / OUTR:
# every "stock reverb" word it compared was the marker itself. STOCK_FILL: the pair before a stock call (as the delay's)
STOCK_FILL = 0
REGS = {f"R{k}": (0x01010101 * (k + 3)) & 0xFFFFFFFF for k in range(16)}


def alias(a: int) -> int:
    """where the emulator puts what the stock reverb stores at A (measured 2026-12-17: 32 words at 0x37c00800 for OUTL
    0x83f00200, at 0x37c00c00 for OUTR; on the unit both are the one place)"""
    return (ALIAS + 4 * a) & 0xFFFFFFFF


def fb(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def bf(w) -> float:
    return struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0]


def script(n_stock=40, n_fdn=230, seed=7):
    """(TYPE word, in L, in R, six parameters 0..1) per block"""
    rnd = random.Random(seed)
    par = [0.15, 0.6, 0.3, 0.5, 0.05, 0.95]
    out = []
    for b in range(n_stock + n_fdn):
        tw = 0x12340100 if b < n_stock else 0x56780000      # the high half is k 49: not ours
        k = b if b < n_stock else b - n_stock
        noisy = 2 <= k < 8 or (b >= n_stock and 40 <= k < 46)          # (after FDN8's 32 clearing blocks)
        imp = k == (30 if b < n_stock else 50)
        inl = [rnd.uniform(-0.5, 0.5) if noisy else (1.0 if imp and j == 5 else 0.0) for j in range(32)]
        inr = [rnd.uniform(-0.5, 0.5) if noisy else inl[j] for j in range(32)]
        if b >= n_stock and k in (150, 151, 152):
            par = [min(1.0, x + 0.05) for x in par]
        if b >= n_stock and k == 190:
            par = [0.0, 1.0, 0.0, 1.0, 1.0, 0.0]
        if b < n_stock and k == 20:
            par = [0.3, 0.8, 0.6, 0.4, 0.2, 0.7]
        out.append((tw, inl, inr, [float(np.float32(x)) for x in par]))
    return out


def call(M5, r0, tw, inl, inr, par, pokes=None, fill=MARK):
    m2, fx = M5.m2, M5.fx
    r = r0.fresh_call(SITE, regs={**REGS, "R4": FR.STOCK_STATE, "R8": PAR, "R12": IO})
    m2.poke(r.state, FP.TYPE_WORD, tw & 0xFFFFFFFF)
    for k in range(32):
        m2.poke(r.state, INL + 4 * k, fb(inl[k]))
        m2.poke(r.state, INR + 4 * k, fb(inr[k]))
        for base in (OUTL, OUTR):
            m2.poke(r.state, base + 4 * k, fill)
            m2.poke(r.state, alias(base) + 4 * k, fill)
    for a, v in ((IO, 32), (IO + 4, PAIRI), (IO + 12, PAIRO), (PAIRI, INL), (PAIRI + 4, INR),
                 (PAIRO, OUTL), (PAIRO + 4, OUTR)):
        m2.poke(r.state, a, v)
    for k, x in enumerate(par):
        m2.poke(r.state, PAR + 4 * k, fb(x))
    m2.poke(r.state, PAR + 0x18, fb(1.0))                 # the bus writes 1.0 there before its call
    for a, v in (pokes or {}).items():
        m2.poke(r.state, a, v)
    entry = dict(r.state.uregs)
    before = dict(r.state.overlay)
    how = fx.run(r, 3_000_000, fx.Fixups(), stop_at=[BACK])

    def word(base, k):
        w = m2.word(r.state, base + 4 * k) or 0
        if w != fill:
            return w
        v = m2.word(r.state, alias(base) + 4 * k)       # (0 is a value written there: never `or MARK`)
        return fill if v is None else v
    out = ([word(OUTL, k) for k in range(32)], [word(OUTR, k) for k in range(32)])
    wrote = {a for a in r.state.overlay if r.state.overlay.get(a) != before.get(a)}
    return r, how, out, entry, wrote


def own(a: int) -> bool:
    """FDN8's own words (DM byte address or load address)"""
    for x in (a, a - dsp.LOAD_ALIAS):
        if FP.STATE <= x < FP.STATE + FP.STATE_BYTES:
            return True
    return False


def in_test_io(a: int) -> bool:
    return any(BUF <= x < BUF + 0x600 for x in (a, a - dsp.LOAD_ALIAS))


def run(M5, snap, m2mach, m5img, stock_img) -> dict:
    checks, numbers = {}, {}
    seq = script()
    n_stock = 40
    # 1. TYPE = stock: build vs stock image
    rs, rb = M5.init_on(snap, m2mach, stock_img), M5.init_on(snap, m2mach, m5img)
    same_out = same_regs = no_stray = ok = True
    stock_ddr, stray, stock_ear = set(), set(), F32.Ear()
    cost_stock = []
    for b in range(n_stock):
        tw, inl, inr, par = seq[b]
        rs, hs, os_, _, ws = call(M5, rs, tw, inl, inr, par, fill=STOCK_FILL)
        rb, hb, ob, _, wb = call(M5, rb, tw, inl, inr, par, fill=STOCK_FILL)
        stock_ear.hear(os_[0] + os_[1])
        ok &= hs[0] == "stop" and hb[0] == "stop"
        same_out &= os_ == ob
        same_regs &= rs.state.uregs == rb.state.uregs
        diff = {a for a in ws | wb if rs.state.overlay.get(a) != rb.state.overlay.get(a)}
        s = {a for a in diff if not own(a)}
        stray |= s
        no_stray &= not s
        cost_stock.append((hs[2], hb[2]))
        for a in ws:
            x = a if a >= 0x80000000 else a - dsp.LOAD_ALIAS
            if FR.STOCK_STATE <= x < FR.STOCK_STATE + 0x59114:
                stock_ddr.add(x - FR.STOCK_STATE)
    outside = sorted(o for o in stock_ddr if not any(lo <= o < hi for lo, hi in FR.STOCK_BUFS))
    checks["TYPE stock: both images make the call and come back to the bus"] = ok
    checks["TYPE stock: every output word as the stock reverb's (40 blocks: noise, an impulse, knobs moved)"] = same_out
    checks["TYPE stock: the stock reverb is heard (over 200 words not 0), finite"] = stock_ear.ok(200)
    numbers["TYPE stock: the stock reverb's words"] = repr(stock_ear)
    checks["TYPE stock: every register at the return as stock's"] = same_regs
    checks["TYPE stock: every word written as stock's, but FDN8's own state words"] = no_stray
    numbers["stock: instructions per block (stock image, build): min, max"] = (
        min(c[0] for c in cost_stock), max(c[0] for c in cost_stock),
        min(c[1] for c in cost_stock), max(c[1] for c in cost_stock))
    numbers["stock reverb: words it wrote in its DDR state outside the four sample buffers (offsets)"] = (
        [hex(o) for o in outside[:24]], len(outside))
    numbers["stray words (first 8)"] = [hex(a) for a in sorted(stray)[:8]]
    checks["stock reverb: no sample-buffer write outside the four buffers the switch clears "
           "(its other writes are control words below 0x38 or between the buffers)"] = all(
        o < 0x38 or any(FR.STOCK_BUFS[k][1] <= o < FR.STOCK_BUFS[k + 1][0] for k in range(3)) or o >= 0x58588
        for o in outside)

    # 2. TYPE = FDN8 on the build, against the reference (which also saw the stock blocks)
    ref = FR.Ref()
    for b in range(n_stock):
        tw, inl, inr, par = seq[b]
        ref.block(tw, inl, inr, [np.float32(x) for x in par])
    exact, regs_back, heard = True, True, F32.Ear()
    first_bad = None
    cost_run, cost_clear = [], []
    for b in range(n_stock, len(seq)):
        tw, inl, inr, par = seq[b]
        rb, hb, ob, entry, wb = call(M5, rb, tw, inl, inr, par)
        want = ref.block(tw, inl, inr, [np.float32(x) for x in par])
        wbits = ([fb(x) for x in want[0]], [fb(x) for x in want[1]])
        if hb[0] != "stop" or ob != wbits:
            exact = False
            first_bad = first_bad or (b, hb[0], [hex(w) for w in ob[0][:4]], [hex(w) for w in wbits[0][:4]])
        keep = {f"R{k}" for k in range(16)} | {"I0", "I1", "I2", "I3", "I5"}
        if any(rb.state.uregs.get(k) != entry.get(k) for k in entry if str(k) in keep):
            regs_back = False
        heard.hear(wbits[0] + wbits[1])
        (cost_clear if b - n_stock < FD.RING_WORDS // FR.CHUNK else cost_run).append(hb[2])
    checks["TYPE FDN8: every output word as dnfw.fdn8.ref's (230 blocks: 32 clearing, noise, an impulse, "
           "knob moves, SIZE 127)"] = exact
    checks["TYPE FDN8: the tail is heard (not a run of zeros), finite"] = heard.ok(3000)
    checks["TYPE FDN8: every R, I0-I3 and I5 register the bus left is back at the return"] = regs_back
    ring = FP.ring_view(lambda a: M5.m2.word(rb.state, a), dsp.FDN8_RING_DDR,
                        M5.m2.word(rb.state, FP.C["p4"]) or 0, FP.DIFF_SEND_L2)   # (2026-11-13: diffusers in L2)
    checks["TYPE FDN8: the ring, word for word, as the reference's (its diffusers' words from their L2 ring)"] = (
        ring == [fb(x) for x in ref.ring])
    if FP.QUIET_GATE:
        # 2026-11-11 (perf): the quiet gate's skip path, on the state after the run (qn set as if QUIET_BLOCKS
        # silent blocks had passed; the tail in the ring is left as it is): the wet is zeros, only the LFOs'
        # phases move, the ring is untouched; a block with an input runs again (qn back to 0)
        tw_q, _, _, par_q = seq[-1]
        ph0 = [M5.m2.word(rb.state, FP.C[f"ph{k}"]) or 0 for k in range(8)]
        ddr0 = [M5.m2.word(rb.state, dsp.FDN8_RING_DDR + 4 * k) or 0 for k in range(FD.RING_WORDS)]
        l2_0 = [M5.m2.word(rb.state, FP.DIFF_SEND_L2 + 4 * k) or 0 for k in range(FP.DIFF_WORDS)]
        rq, hq, oq, entry_q, _ = call(M5, rb, tw_q, [0.0] * 32, [0.0] * 32, par_q, {FP.C["qn"]: FP.QUIET_BLOCKS})
        ph1 = [M5.m2.word(rq.state, FP.C[f"ph{k}"]) or 0 for k in range(8)]
        ring_q = [M5.m2.word(rq.state, dsp.FDN8_RING_DDR + 4 * k) or 0 for k in range(FD.RING_WORDS)]
        l2_q = [M5.m2.word(rq.state, FP.DIFF_SEND_L2 + 4 * k) or 0 for k in range(FP.DIFF_WORDS)]
        keep_q = {f"R{k}" for k in range(16)} | {"I0", "I1", "I2", "I3", "I5"}
        checks["FDN8 quiet gate: a silent block with qn at QUIET_BLOCKS writes a wet of zeros, moves only the "
               "LFOs' phases (by LFO_INC), leaves the ring word for word"] = (
            hq[0] == "stop" and all(w == 0 for w in oq[0] + oq[1])
            and ph1 == [(a + FD.LFO_INC[k]) & 0xFFFFFFFF for k, a in enumerate(ph0)]
            and ring_q == ddr0 and l2_q == l2_0)            # (the ring and, 2026-11-13, the diffusers' L2 ring)
        checks["FDN8 quiet gate: the skip path gives back every R, I0-I3 and I5 register as it came"] = not any(
            rq.state.uregs.get(k) != entry_q.get(k) for k in entry_q if str(k) in keep_q)
        rq2, hq2, oq2, _, _ = call(M5, rb, tw_q, [0.3] * 32, [0.2] * 32, par_q, {FP.C["qn"]: FP.QUIET_BLOCKS})
        checks["FDN8 quiet gate: a block with an input runs (the wet sounds, finite) and qn goes back to 0"] = (
            hq2[0] == "stop" and F32.sounds(oq2[0] + oq2[1]) and F32.finite(oq2[0] + oq2[1])
            and (M5.m2.word(rq2.state, FP.C["qn"]) or 0) == 0)
    numbers["FDN8: first mismatch"] = first_bad
    numbers["FDN8: instructions per block while running: min, mean, max"] = (
        min(cost_run), round(sum(cost_run) / len(cost_run)), max(cost_run))
    numbers["FDN8: instructions per clearing block: min, max"] = (min(cost_clear), max(cost_clear))

    # 2b. the second page's knobs (DIFF, WDTH, FREZ) against the reference, each from a fresh start (the 32 clearing blocks,
    # noise, an impulse, the tail): the assembled code is the reference's bit for bit at other values than the defaults
    # (at the defaults section 2 above is today's)
    ex_exact, ex_heard, ex_bad = True, F32.Ear(), None
    for knobs in ((20, 40, 127), (64, 0, 60)):
        exv = (1, *FD.derive(*knobs))
        pokes = {FD.EX: exv[0], **{FD.EX + 4 * (k + 1): fb(v) for k, v in enumerate(exv[1:5])}}
        rx = M5.init_on(snap, m2mach, m5img)
        rref = FR.Ref()
        for b in range(n_stock, n_stock + 175):
            tw, inl, inr, par = seq[b]
            rx, hx, ox, _, _ = call(M5, rx, tw, inl, inr, par, pokes)
            want = rref.block(tw, inl, inr, [np.float32(x) for x in par], exv)
            wbits = ([fb(x) for x in want[0]], [fb(x) for x in want[1]])
            if hx[0] != "stop" or ox != wbits:
                ex_exact = False
                ex_bad = ex_bad or (knobs, b, hx[0])
            ex_heard.hear(wbits[0] + wbits[1])
    checks["TYPE FDN8, second page: every output word as dnfw.fdn8.ref's at two settings of DIFF WDTH FREZ "
           "(175 blocks each), heard, finite"] = ex_exact and ex_heard.ok(1000)
    numbers["FDN8 second page: first mismatch"] = ex_bad

    # 3. the switches, on silence
    z = [0.0] * 32
    par = seq[-1][3]
    after, fresh, clear_blocks, cost_sw, stray_sw = [], [], 0, [], set()
    S0 = FR.STOCK_STATE
    STOCK_END = 0x8005912C                       # (the stock delay's state starts there: dnfw.xdly.design.STOCK_STATE)
    allowed = [(S0 + lo, S0 + hi) for lo, hi in FR.STOCK_BUFS] + [(S0 + o, S0 + o + 4 * n) for o, n in FR.STOCK_SOUND]
    for b in range(60):
        want = ref.block(0x100, z, z, [np.float32(x) for x in par])     # (the model first: which fill)
        rb, hb, ob, _, wb = call(M5, rb, 0x100, z, z, par, fill=MARK if want != "stock" else STOCK_FILL)
        if want != "stock":
            clear_blocks += 1
            cost_sw.append(hb[2])
            # 2026-12-17 (fdn8clear): the clear changes no word of the stock reverb's state but its buffers and the
            # words that hold sound (ref.STOCK_SOUND): never a coefficient, length or pointer
            stray_sw |= {a & ~3 for a in wb if S0 <= a < STOCK_END and not any(lo <= a < hi for lo, hi in allowed)}
            checks.setdefault("switch to stock: silent while its buffers clear", True)
            checks["switch to stock: silent while its buffers clear"] &= all(w == 0 for w in ob[0] + ob[1])
        else:
            after.extend(bf(w) for w in ob[0] + ob[1])
    rf = M5.init_on(snap, m2mach, stock_img)
    for b in range(60 - clear_blocks):
        rf, hf, of, _, _ = call(M5, rf, 0x100, z, z, par, fill=STOCK_FILL)
        fresh.extend(bf(w) for w in of[0] + of[1])
    # NaN in either run fails (M5.V.peak is NaN on any non-finite sample; NaN <= x is False)
    peak_after, fresh_peak = M5.V.peak(after), M5.V.peak(fresh)
    numbers["switch to stock: clearing blocks; then the stock reverb's peak on silence (build, a stock "
            "reverb that never had input)"] = (clear_blocks, peak_after, fresh_peak)
    checks["switch to stock: 22 clearing blocks, then no old tail (the peak on silence as a fresh stock "
           "reverb's)"] = clear_blocks == FR.STOCK_WORDS // FR.CHUNK and peak_after <= fresh_peak
    checks["switch to stock: the clear changes only the stock reverb's buffers and its words that hold sound"] = (
        not stray_sw)
    numbers["switch to stock: stock state words the clear changed outside those (first 8)"] = sorted(map(hex, stray_sw))[:8]
    numbers["switch to stock: instructions per clearing block: min, max, the last (it clears STOCK_SOUND and S9)"] = (
        min(cost_sw), max(cost_sw), cost_sw[-1])
    numbers["switch to stock: the reference's sound clears, S9 zeroed"] = (len(ref.sound_cleared), ref.s9_zeroed)
    zeros = True
    for b in range(40):
        rb, hb, ob, _, _ = call(M5, rb, 0, z, z, par)
        ref.block(0, z, z, [np.float32(x) for x in par])
        zeros &= hb[0] == "stop" and all(w == 0 for w in ob[0] + ob[1])
    checks["switch back to FDN8: its ring cleared (32 blocks), then exact zeros on silence"] = zeros

    # 4. LONG (TYPE 2): from FDN8 (the ring cleared again, the variant's table copied), noise,
    # its tail (its shortest line is 185 blocks), against the reference; the ring word for word
    rnd = random.Random(23)
    exact, heard, cost_long, first_bad = True, F32.Ear(), [], None
    for b in range(300):
        noisy = 40 <= b < 46
        inl = [rnd.uniform(-0.5, 0.5) if noisy else 0.0 for _ in range(32)]
        inr = [rnd.uniform(-0.5, 0.5) if noisy else 0.0 for _ in range(32)]
        rb, hb, ob, _, _ = call(M5, rb, 0x9ABC0200, inl, inr, par)
        want = ref.block(0x9ABC0200, inl, inr, [np.float32(x) for x in par])
        wbits = ([fb(x) for x in want[0]], [fb(x) for x in want[1]])
        if hb[0] != "stop" or ob != wbits:
            exact = False
            first_bad = first_bad or (b, hb[0])
        heard.hear(wbits[0] + wbits[1])
        if b >= FD.RING_WORDS // FR.CHUNK:
            cost_long.append(hb[2])
    checks["TYPE LONG: every output word as dnfw.fdn8.ref's (300 blocks: 32 clearing from FDN8, noise, "
           "the tail)"] = exact
    checks["TYPE LONG: the tail is heard, finite"] = heard.ok(3000)
    ring = [M5.m2.word(rb.state, dsp.FDN8_RING_DDR + 4 * k) or 0 for k in range(FD.RING_WORDS)]
    checks["TYPE LONG: the ring, word for word, as the reference's"] = ring == [fb(x) for x in ref.ring]
    numbers["LONG: first mismatch"] = first_bad
    numbers["LONG: instructions per block while running: min, mean, max"] = (
        min(cost_long), round(sum(cost_long) / len(cost_long)), max(cost_long))
    checks_n, numbers_n = no_lamp(M5, snap, m2mach, m5img, stock_img, seq[:n_stock][:40])
    checks.update(checks_n)
    numbers.update(numbers_n)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


def no_lamp(M5, snap, m2mach, m5img, stock_img, seq) -> tuple[dict, dict]:
    """(2.0 stage 4 family 6) FDN8 a genie with no lamp (its host's genie table as built: loader.unloaded): TYPE FDN8 plays
    the stock reverb (the User's default), every output word and register as the stock image's. Then the unit gone while
    FDN8 was the send's type (its word cur 1, the stock reverb's buffers holding the tail just played): the buffers cleared,
    silent, then the stock reverb on silence as one that never had input"""
    from dnfw.waverider import loader as LD
    if "FDN8" not in LD.BUS_UNITS:
        return {}, {}
    import sharc_inserts_step as INS
    rs, rb = M5.init_on(snap, m2mach, stock_img), M5.init_on(snap, m2mach, INS.bare_image(M5, m5img))
    ok = same_out = same_regs = True
    stray, heard = set(), F32.Ear()
    for _tw, inl, inr, par in seq:
        rs, hs, os_, _, ws = call(M5, rs, 0x56780000, inl, inr, par, fill=STOCK_FILL)
        rb, hb, ob, _, wb = call(M5, rb, 0x56780000, inl, inr, par, fill=STOCK_FILL)
        ok &= hs[0] == "stop" and hb[0] == "stop"
        same_out &= os_ == ob
        same_regs &= rs.state.uregs == rb.state.uregs
        stray |= {a for a in ws | wb if rs.state.overlay.get(a) != rb.state.overlay.get(a) and not own(a)}
        heard.hear(ob[0] + ob[1])
    checks = {f"TYPE FDN8, no lamp: the calls come back to the bus ({len(seq)} blocks)": ok,
              "TYPE FDN8, no lamp: every output word as the stock reverb's": same_out,
              "TYPE FDN8, no lamp: the stock reverb is heard (over 200 words not 0), finite": heard.ok(200),
              "TYPE FDN8, no lamp: every register at the return as stock's": same_regs,
              "TYPE FDN8, no lamp: every word written as stock's, but FDN8's own state words": not stray}
    z, par, n = [0.0] * 32, seq[-1][3], FR.STOCK_WORDS // FR.CHUNK
    silent, after, fresh = True, [], []
    M5.m2.poke(rb.state, FP.C["cur"], 1)
    for b in range(n + 30):
        rb, hb, ob, _, _ = call(M5, rb, 0x56780000, z, z, par, fill=MARK if b < n else STOCK_FILL)
        ok = hb[0] == "stop"
        if b < n:
            silent &= ok and all(w == 0 for w in ob[0] + ob[1])
        else:
            silent &= ok
            after.extend(bf(w) for w in ob[0] + ob[1])
    rf = M5.init_on(snap, m2mach, stock_img)
    for b in range(30):
        rf, _hf, of, _, _ = call(M5, rf, 0x100, z, z, par, fill=STOCK_FILL)
        fresh.extend(bf(w) for w in of[0] + of[1])
    peak, fresh_peak = M5.V.peak(after), M5.V.peak(fresh)       # (a NaN fails the comparison)
    cur = M5.m2.word(rb.state, FP.C["cur"]) or 0
    checks[f"the unit gone while TYPE FDN8 played: {n} silent clearing blocks, then the stock reverb on silence as a fresh "
           "one (no old tail)"] = silent and peak <= fresh_peak and cur == 0
    return checks, {"no lamp: stray words (first 8)": [hex(a) for a in sorted(stray)[:8]],
                    "no lamp: words heard": repr(heard), "no lamp: the peak after the clear (build, fresh)": (peak, fresh_peak)}
