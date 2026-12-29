# SPDX-License-Identifier: GPL-3.0-or-later
"""CMP3 (dnfw.cmp3, ported from Digiwerk's fx/mbcomp.c) in the SHARC runner: its assembled code in the master's
compressor slot, against its model and against the stock compressor.

The image: stock 1.12's section 7 with CMP3's code in L2 (CODE_L2) and the master's CJUMP at sw 0x1c215c
pointed at it (the same instruction, only the address changed); stock otherwise. Every call below is the master's own
CJUMP, run from the post-init snapshot to its return at sw 0x1c2163 (`fresh_call`, as the fdn8 step's calls).

1. **places**: the code, the parameter block, the state and the test's buffers lie where stock's stream loads nothing;
2. **master**: one real block (the engine's per-block routine from a frame): the master reaches the CJUMP with R12 the
   I/O descriptor (design.IO), its sidechain pointers the input's at SCS 0; with MAGIC, CMP3 runs and comes back to sw
   0x1c2163, its output the model's bit for bit;
3. **exact**: 48 blocks (noise, sines, silence, knob moves, a guard trip, the key path) with MAGIC: every output word,
   every state word and the meter word the model's (dnfw.cmp3.program run mode, on the runner's memory), every
   R register, I0-I4 and I5 back at the return; the instructions a block;
4. **off**: no MAGIC: every output word, every register at the return and every word written as the stock image's
   (but CMP3's `fresh` word), and the stock compressor's instructions a block (the same calls);
5. **stockout** (`--stockout`, ~30 min): scripts/sharc_stockout_step.py on this image (CMP3 off) against stock.

    python scripts/sharc_cmp3_step.py [--image ZIP] [--digikit DIR] [--stockout]
    python scripts/sharc_cmp3_step.py --render OUTDIR --mix A.wav B.wav [--seconds S]

`--render`: the same mix through the stock compressor (in the runner) and through CMP3 at three settings (the
reference, which the exact check holds to the code), 24-bit WAVs in OUTDIR.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import random
import struct
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from dnfw.cmp3 import design as D
from dnfw.cmp3 import program as PR
from dnfw.cmp3 import ref as RF
from dnfw.perc.dsl import Mem

N = D.BLOCK
TEST = 0x2DEC00                                   # the test's buffers and pointer pairs (L1, after the state)
INL, INR, SCL, SCR, OUTL, OUTR = (TEST + 0x80 * k for k in range(6))
PIN, POUT = TEST + 0x300, TEST + 0x320
TEST_END = TEST + 0x340
MARK = 0x7FC00001                                 # a NaN marker: every output word must be written
REGS = {f"R{k}": (0x01010101 * (k + 3)) & 0xFFFFFFFF for k in range(16)}
KEEP = {f"R{k}" for k in range(16)} | {"I0", "I1", "I2", "I3", "I4", "I5"}
# the stock compressor's struct (floats v = knob / 127; RAT v = index / 7; SCS an int)
# the code's place in this step's own image (stock's stream with the master's CJUMP retargeted, no lamp; main_checks
# checks it free there). A build places the unit in the L2 lamp pool instead (dnfw.waverider.loader CMP3_UNITS)
CODE_L2 = 0x200B0000
CODE_SW = 0xB80000 + (CODE_L2 - 0x20000000) // 2
STOCK_KNOBS = {"SCF": 64,"THR": 64, "RAT": 3, "ATK": 40, "REL": 44, "MUP": 48, "MIX": 127}
STOCK_OFF = {"SCF": 0x00, "THR": 0x04, "RAT": 0x08, "ATK": 0x0C, "REL": 0x10, "MUP": 0x14, "MIX": 0x18}
# the renders' CMP3 settings (names -> knobs; the rest design.DEFAULTS)
SETTINGS = {
    "cmp3-glue": {**{f"thr{b}": 85 for b in range(3)}, **{f"rat{b}": 2 for b in range(3)},
                  **{f"mup{b}": 16 for b in range(3)}},
    "cmp3-as-stock": {**{f"thr{b}": 64 for b in range(3)}, **{f"rat{b}": 4 for b in range(3)},
                      **{f"mup{b}": 48 for b in range(3)}},
    "cmp3-tight-low": {"thr0": 50, "rat0": 6, "atk0": 20, "rel0": 30, "mup0": 40, "thr1": 75, "rat1": 3,
                       "mup1": 20, "thr2": 90, "rat2": 2, "mup2": 10},
}


def fb(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def bf(w) -> float:
    return struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0]


def alias(a: int) -> int:
    """where the emulator puts a store through a modified pointer (sharc_fdn8_step.alias)"""
    return (0x28000000 + 4 * a) & 0xFFFFFFFF


# -- the image ---------------------------------------------------------------------------------------------------------

def assemble(work: pathlib.Path) -> tuple[str, bytes]:
    import sharc_resolve_jumps as RJ
    text = PR.unit_program()                 # (2.2.0) the unit's text, as u_cmp3.asm (here at a place of its own)
    done = RJ.resolve_many({"cmp3": (text, CODE_SW)}, work)
    return done["cmp3"][0], done["cmp3"][1]


def site_bytes(target: int) -> bytes:
    """the master's CJUMP (DB) with TARGET as its address (dnfw.waverider.dsp.reverb_cjump's form)"""
    assert not target >> 24
    return D.SITE_STOCK[:2] + struct.pack("<HH", target >> 16, target & 0xFFFF)


def hooked(stock: bytes, code: bytes) -> bytes:
    from dnfw.image import bootstream
    from dnfw.image.sharc_object import load_bytes
    load = 0x28000000 + 2 * D.SITE_SW
    if bootstream.read_span(stock, load, 6) != D.SITE_STOCK:
        raise SystemExit("the master's CJUMP is not stock 1.12's at sw 0x1c215c")
    out = bytearray(stock)
    bootstream.write_span(out, load, site_bytes(CODE_SW))
    return bootstream.insert_before_final(bytes(out), bootstream.block(CODE_L2, load_bytes(code)))


def unloaded(stream: bytes, address: int, length: int) -> bool:
    from dnfw.image import bootstream
    try:
        bootstream.spans(stream, address, length)
    except bootstream.SpanError:
        return True
    return False


# -- one call of the master's CJUMP --------------------------------------------------------------------------------------

def reg(r, name: str) -> int | None:
    import sharc_dn2_fixups as fx
    v = r.state.uregs.get(fx.UREG_CODES[name])
    return None if v is None else getattr(v, "value", v) & 0xFFFFFFFF


_FEED = {"par": None, "gen": 0, "blocks": 1000}   # what the ColdFire and block_count.asm last wrote (call)


def call(M5, r0, xl, xr, par: dict[int, int], kl=None, kr=None, stock: dict[str, int] | None = None, model: bool = False):
    """(runner after, status, (out L words, out R words), registers at entry, words written, model's Mem or None)"""
    m2, fx = M5.m2, M5.fx
    r = r0.fresh_call(D.SITE_SW, regs={**REGS, "R4": D.STOCK_STATE, "R8": D.STOCK_PAR, "R12": D.IO})
    for k in range(N):
        for base, xs in ((INL, xl), (INR, xr), (SCL, kl), (SCR, kr)):
            if xs is not None:
                m2.poke(r.state, base + 4 * k, fb(xs[k]))
        for base in (OUTL, OUTR):
            m2.poke(r.state, base + 4 * k, MARK)
            m2.poke(r.state, alias(base) + 4 * k, MARK)
    sides = (INL, INR, SCL if kl is not None else INL, SCR if kr is not None else INR)
    for a, v in ((D.IO, N), (D.IO + 4, PIN), (D.IO + 0xC, POUT), (POUT, OUTL), (POUT + 4, OUTR),
                 *((PIN + 4 * k, s) for k, s in enumerate(sides))):
        m2.poke(r.state, a, v)
    for name, v in {**STOCK_KNOBS, **(stock or {})}.items():
        m2.poke(r.state, D.STOCK_PAR + STOCK_OFF[name], fb(v / (7.0 if name == "RAT" else 127.0)))
    m2.poke(r.state, D.STOCK_PAR + 0x1C, 0)
    if par and par != _FEED["par"]:         # (2.2.0) the ColdFire's words: a new change word when they change
        _FEED.update(par=dict(par), gen=_FEED["gen"] + 1)
    for a, v in (D.ready_words(par, _FEED["gen"]) if par else {}).items():   # (no PAR: stock's image, no ColdFire part)
        m2.poke(r.state, a, v)
    _FEED["blocks"] += 1                     # (block_count.asm's count, one a block: no gap)
    m2.poke(r.state, D.BLOCKS, _FEED["blocks"])
    mem = None
    if model:
        mem = Mem(read=lambda a: m2.word(r.state, a) or 0)
        PR.run(mem, regs={12: D.IO})
    entry = dict(r.state.uregs)
    before = dict(r.state.overlay)
    how = fx.run(r, 3_000_000, fx.Fixups(), stop_at=[D.BACK_SW])

    def word(base, k):
        w = m2.word(r.state, base + 4 * k) or 0
        if w != MARK:
            return w
        v = m2.word(r.state, alias(base) + 4 * k)
        return MARK if v is None else v
    out = ([word(OUTL, k) for k in range(N)], [word(OUTR, k) for k in range(N)])
    wrote = {a for a in r.state.overlay if r.state.overlay.get(a) != before.get(a)}
    return r, how, out, entry, wrote, mem


def regs_back(r, entry) -> bool:
    return not any(r.state.uregs.get(k) != entry.get(k) for k in entry if str(k) in KEEP)


def own(a: int) -> bool:
    return any(lo <= x < hi for x in (a, a - 0x28000000) for lo, hi in (*D.SPANS, (D.PAR, D.PAR + D.PAR_BYTES), (TEST, TEST_END)))


# -- the script of blocks --------------------------------------------------------------------------------------------

def script(seed: int = 11) -> list[tuple]:
    """(knobs, in L, in R, key L or None, key R or None) a block"""
    g = random.Random(seed)
    knobs = {"thr0": 40, "thr1": 60, "thr2": 80, "rat0": 6, "rat1": 4, "rat2": 2, "mup0": 30, "mix1": 100}
    out = []
    for b in range(48):
        if b == 16:
            knobs = {**knobs, "xlo": 20, "xhi": 100, "atk0": 0, "rel0": 0, "mix0": 40}
        if b == 30:
            knobs = {**knobs, "rat1": 0, "thr2": 0, "mup2": 127}
        amp = (0.0, 0.05, 0.4, 0.9)[(b // 3) % 4]
        if b == 24:
            xs = [[1.0e30 * (1 if k % 2 else -1) for k in range(N)]] * 2     # the guard (through MIX 1's dry gain)
        else:
            xs = [[amp * (0.6 * math.sin(0.07 * (N * b + k) * (c + 1)) + 0.4 * g.uniform(-1, 1)) for k in range(N)]
                  for c in range(2)]
        key = b >= 40
        kl = [0.7 * math.sin(0.01 * (N * b + k)) for k in range(N)] if key else None
        kr = [0.2 * g.uniform(-1, 1) for _ in range(N)] if key else None
        out.append((dict(knobs), xs[0], xs[1], kl, kr))
    return out


# -- the checks --------------------------------------------------------------------------------------------------------

def check_master(M5, snap, m2mach, img) -> dict:
    """one real engine block: the master's own registers at the CJUMP, and CMP3 there against the model"""
    import sharc_waverider_m4 as m4
    from dnfw.waverider import frame as FR
    r0 = M5.init_on(snap, m2mach, img)
    for a, v in D.par_words({"thr0": 30, "thr1": 30, "thr2": 30, "rat0": 8, "rat1": 8, "rat2": 8}).items():
        M5.m2.poke(r0.state, a, v)
    for a, v in PR.init_words().items():
        M5.m2.poke(r0.state, a, v)
    r = m4.unpack_call(r0, FR.Frame().to_bytes())
    got = M5.fx.run(r, 40_000_000, M5.fx.Fixups(), stop_at=(CODE_SW,))      # (the CJUMP taken: at wr_cmp3)
    res = {"reached": got[0] == "stop"}
    if got[0] != "stop":
        return res
    m2 = M5.m2
    io = reg(r, "R12")
    pin = m2.word(r.state, io + 4) or 0
    sides = [m2.word(r.state, pin + 4 * k) or 0 for k in range(4)]
    res.update(R4=hex(reg(r, "R4") or 0), R8=hex(reg(r, "R8") or 0), R12=hex(io or 0), sides=[hex(s) for s in sides],
               scs=m2.word(r.state, D.STOCK_PAR + 0x1C))
    pout = m2.word(r.state, io + 0xC) or 0
    outs = [m2.word(r.state, pout + 4 * k) or 0 for k in range(2)]
    mem = Mem(read=lambda a: m2.word(r.state, a) or 0)
    how, _ = PR.run(mem, regs={12: io})
    got = M5.fx.run(r, 3_000_000, M5.fx.Fixups(), stop_at=(D.BACK_SW,))
    res["back"] = got[0] == "stop"
    res["model_ran"] = how
    res["exact"] = all((m2.word(r.state, o + 4 * k) or 0) == mem.get(o + 4 * k) for o in outs for k in range(N))
    res["in_peak"] = max(abs(bf(m2.word(r.state, sides[0] + 4 * k))) for k in range(N))
    return res


def check_exact(M5, snap, m2mach, img) -> dict:
    r = M5.init_on(snap, m2mach, img)
    for a, v in PR.init_words().items():
        M5.m2.poke(r.state, a, v)
    skip = {D.C[n] for n in D.C if n.startswith("sv") or n == "went"}
    exact = back = ok = True
    first, costs, trips, heard = None, [], 0, 0
    for b, (knobs, xl, xr, kl, kr) in enumerate(script()):
        r, how, out, entry, _w, mem = call(M5, r, xl, xr, D.par_words(knobs), kl, kr, model=True)
        ok &= how[0] == "stop"
        want = ([mem.get(OUTL + 4 * k) for k in range(N)], [mem.get(OUTR + 4 * k) for k in range(N)])
        bad = [a for a in mem.w if a not in skip and (M5.m2.word(r.state, a) or 0) != mem.w[a]]
        if out != want or bad:
            exact = False
            first = first or (b, [hex(w) for w in out[0][:3]], [hex(w) for w in want[0][:3]],
                              [(hex(a), hex(M5.m2.word(r.state, a) or 0), hex(mem.w[a])) for a in bad[:6]])
        back &= regs_back(r, entry)
        costs.append(how[2])
        trips += M5.m2.word(r.state, D.C["fresh"]) == 1
        heard += sum(1 for w in out[0] + out[1] if w & 0x7FFFFFFF)
    steady = costs[2:24] + costs[26:40]
    return {"ran": ok, "exact": exact, "regs back": back, "first mismatch": first, "guard trips": trips,
            "words not 0": heard, "own": {"min": min(steady), "mean": round(sum(steady) / len(steady)),
                                          "max": max(costs[:40])},
            "key": {"mean": round(sum(costs[40:]) / 8), "max": max(costs[40:])}, "fresh block": costs[0],
            "guard block": costs[24], "after guard (fresh)": costs[25]}


def check_off(M5, snap, m2mach, img, stock_img) -> dict:
    rs, rb = M5.init_on(snap, m2mach, stock_img), M5.init_on(snap, m2mach, img)
    for a, v in PR.init_words().items():
        M5.m2.poke(rb.state, a, v)
    same_out = same_regs = no_stray = ok = True
    cost_s, cost_b, stray, heard = [], [], set(), 0
    for b, (_k, xl, xr, _kl, _kr) in enumerate(script()[:24]):
        stock = {"THR": 20 + 4 * b, "MIX": 127 if b % 8 else 64}
        rs, hs, os_, _, ws, _ = call(M5, rs, xl, xr, {}, stock=stock)
        rb, hb, ob, _, wb, _ = call(M5, rb, xl, xr, D.par_words(on=False), stock=stock)
        ok &= hs[0] == "stop" and hb[0] == "stop"
        same_out &= os_ == ob and MARK not in os_[0] + os_[1]
        same_regs &= rs.state.uregs == rb.state.uregs
        s = {a for a in ws | wb if rs.state.overlay.get(a) != rb.state.overlay.get(a) and not own(a)}
        stray |= s
        no_stray &= not s
        cost_s.append(hs[2])
        cost_b.append(hb[2])
        heard += sum(1 for w in os_[0] + os_[1] if w & 0x7FFFFFFF)
    return {"ran": ok, "outputs as stock": same_out, "registers as stock": same_regs, "no other word": no_stray,
            "stray": [hex(a) for a in sorted(stray)[:8]], "words not 0": heard,
            "stock compressor": {"min": min(cost_s), "mean": round(sum(cost_s) / len(cost_s)), "max": max(cost_s)},
            "hooked, off": {"min": min(cost_b), "max": max(cost_b)}}


def points(instr: int) -> float:
    return round(instr / 18540.0, 2)


def harness(image: pathlib.Path, digikit: pathlib.Path, work: pathlib.Path):
    import sharc_waverider_m4 as m4
    import sharc_waverider_m5 as M5
    import sharc_waverider_render as m1
    dk = m1.Digikit(digikit)
    M5.fx.bind(str(digikit / "tools"))
    m4.IMAGE = image
    stock = m1.dn2_section7(image)
    _text, code = assemble(work)
    stream = hooked(stock, code)
    snap, m2mach = M5.snapshot_path(dk, stock, work)
    return M5, dk, stock, code, stream, snap, m2mach


def main_checks(a) -> int:
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        M5, dk, stock, code, stream, snap, m2mach = harness(a.image, a.digikit, work)
        img, stock_img = M5.Image(dk, stream), M5.Image(dk, stock)
        res = {"code bytes": len(code), "state bytes": D.STATE_BYTES + D.PAR_BYTES,
               "places free in stock": all(unloaded(stock, x, n) for x, n in (
                   (CODE_L2, len(code)), (0x28000000 + D.PAR, D.PAR_BYTES), *((0x28000000 + lo, hi - lo) for lo, hi in D.SPANS),
                   (0x28000000 + TEST, TEST_END - TEST)))}
        print(json.dumps(res), flush=True)
        res["master"] = check_master(M5, snap, m2mach, img)
        print("master", json.dumps(res["master"]), flush=True)
        res["exact"] = check_exact(M5, snap, m2mach, img)
        print("exact", json.dumps(res["exact"]), flush=True)
        res["off"] = check_off(M5, snap, m2mach, img, stock_img)
        print("off", json.dumps(res["off"]), flush=True)
        e, o = res["exact"], res["off"]
        res["points"] = {"cmp3 typical": points(e["own"]["mean"]), "cmp3 worst": points(max(e["own"]["max"], e["fresh block"])),
                         "stock typical": points(o["stock compressor"]["mean"]),
                         "stock worst": points(o["stock compressor"]["max"])}
        if a.stockout:
            import sharc_stockout_step as SO
            import sharc_waverider_m4 as m4
            sound, machines = m4.init_sound(a.image)
            res["stockout"] = SO.run(M5, snap, m2mach, img, stock_img, sound, machines)
            print("stockout", json.dumps(res["stockout"], default=str)[:4000], flush=True)
    res["seconds"] = round(time.time() - t0)
    ok = (res["places free in stock"] and res["master"].get("exact") and res["master"].get("back")
          and res["exact"]["exact"] and res["exact"]["regs back"] and res["exact"]["ran"]
          and res["off"]["outputs as stock"] and res["off"]["registers as stock"] and res["off"]["no other word"]
          and (not a.stockout or res["stockout"].get("ok")))
    print(json.dumps(res["points"]))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


# -- the renders ---------------------------------------------------------------------------------------------------------

def read_wav(path: pathlib.Path, frames: int):
    import wave
    import numpy as np
    with wave.open(str(path)) as w:
        assert w.getframerate() == D.FS and w.getnchannels() == 2 and w.getsampwidth() == 3, path
        raw = w.readframes(min(frames, w.getnframes()))
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    v = (b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16))
    v = np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / (1 << 23)
    return v.reshape(-1, 2)


def write_wav(path: pathlib.Path, lr) -> None:
    import wave
    import numpy as np
    v = np.clip(np.round(np.asarray(lr, dtype=np.float64) * ((1 << 23) - 1)), -(1 << 23), (1 << 23) - 1).astype(np.int32)
    b = np.stack([(v >> s) & 0xFF for s in (0, 8, 16)], axis=-1).astype(np.uint8)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(D.FS)
        w.writeframes(b.tobytes())


def the_mix(paths, seconds: float, peak: float = 0.35):
    import numpy as np
    n = int(seconds * D.FS) // N * N
    parts = [read_wav(p, n) for p in paths]
    n = min(len(x) for x in parts) // N * N
    mix = sum(x[:n] for x in parts)
    return (mix * (peak / np.max(np.abs(mix)))).astype(np.float32)


def render_cmp3(job) -> tuple[str, list]:
    name, mix, tables = job
    r = RF.Ref(tables)
    par = D.par_words(SETTINGS[name])
    out = []
    for b in range(len(mix) // N):
        x = mix[N * b:N * (b + 1)]
        ol, orr = r.block(par, x[:, 0].tolist(), x[:, 1].tolist())
        out += [(float(a), float(c)) for a, c in zip(ol, orr)]
    return name, out


def again(M5, r, xl, xr):
    """the next block on the same runner: the master's CJUMP again (its frame was put back by the return), the
    input written, the outputs marked (a fresh_call copies the whole memory: ~1 s a block)"""
    m2, fx = M5.m2, M5.fx
    for k in range(N):
        m2.poke(r.state, INL + 4 * k, fb(xl[k]))
        m2.poke(r.state, INR + 4 * k, fb(xr[k]))
        for base in (OUTL, OUTR):
            m2.poke(r.state, base + 4 * k, MARK)
            m2.poke(r.state, alias(base) + 4 * k, MARK)
    for name, v in {"R4": D.STOCK_STATE, "R8": D.STOCK_PAR, "R12": D.IO}.items():
        r.state.uregs[fx.UREG_CODES[name]] = fx.Const(v)
    r.state.pc_sw = D.SITE_SW
    how = fx.run(r, 3_000_000, fx.Fixups(), stop_at=[D.BACK_SW])

    def word(base, k):
        w = m2.word(r.state, base + 4 * k) or 0
        return (m2.word(r.state, alias(base) + 4 * k) or 0) if w == MARK else w
    return how, ([word(OUTL, k) for k in range(N)], [word(OUTR, k) for k in range(N)])


def render_stock(job) -> list:
    """blocks [lo, hi) of the mix through the stock compressor, from block lo - pre (its state settled, those dropped)"""
    a, mix, lo, hi, pre = job
    with tempfile.TemporaryDirectory() as tmp:
        M5, dk, stock, _code, _stream, snap, m2mach = harness(a.image, a.digikit, pathlib.Path(tmp))
        r = M5.init_on(snap, m2mach, M5.Image(dk, stock))
        out, t0 = [], time.time()
        start = max(0, lo - pre)
        x = mix[N * start:N * (start + 1)]
        r, how, o, _e, _w, _m = call(M5, r, x[:, 0].tolist(), x[:, 1].tolist(), {})
        for b in range(start, hi):
            if b > start:
                x = mix[N * b:N * (b + 1)]
                how, o = again(M5, r, x[:, 0].tolist(), x[:, 1].tolist())
            assert how[0] == "stop" and MARK not in o[0] + o[1], b
            if b >= lo:
                out += list(zip(map(bf, o[0]), map(bf, o[1])))
            if b % 500 == 0:
                print(f"stock block {b} of [{lo}, {hi}): {time.time() - t0:.0f} s", flush=True)
    return out


def main_render(a) -> int:
    from concurrent.futures import ProcessPoolExecutor
    out = a.render
    out.mkdir(parents=True, exist_ok=True)
    mix = the_mix(a.mix, a.seconds)
    write_wav(out / "0-input.wav", mix)
    import sharc_waverider_render as m1
    tables = D.stock_tables(m1.dn2_section7(a.image))
    blocks = len(mix) // N
    cuts = [blocks * k // a.chunks for k in range(a.chunks + 1)]
    pre = int(2.0 * D.FS) // N                      # 2 s before each piece: past the longest release (REL 44: ~0.4 s)
    if a.blocks_only:
        t0 = time.time()
        n = len(render_stock((a, mix, 0, a.blocks_only, 0)))
        print(f"{n} frames of the stock compressor in {time.time() - t0:.0f} s", flush=True)
        return 0
    with ProcessPoolExecutor(a.jobs) as pool:
        futs = [pool.submit(render_cmp3, (n, mix, tables)) for n in SETTINGS]
        pieces = [pool.submit(render_stock, (a, mix, cuts[k], cuts[k + 1], pre)) for k in range(a.chunks)]
        stock = [s for p in pieces for s in p.result()]
        write_wav(out / "1-stock-comp.wav", stock)
        print("stock", out / "1-stock-comp.wav", flush=True)
        for k, f in enumerate(futs, start=2):
            name, lr = f.result()
            write_wav(out / f"{k}-{name}.wav", lr)
            print(name, out / f"{k}-{name}.wav", flush=True)
    (out / "settings.json").write_text(json.dumps({"stock (struct knobs)": STOCK_KNOBS, **{
        n: {**D.DEFAULTS, **k} for n, k in SETTINGS.items()}, "input peak": 0.35, "seconds": a.seconds}, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, default=ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip")
    ap.add_argument("--digikit", type=pathlib.Path, default=pathlib.Path(os.environ.get(
        "DNFW_DIGIKIT_SHARC", ROOT.parent / "digikit-wt-sharcemu")))
    ap.add_argument("--stockout", action="store_true")
    ap.add_argument("--json", type=pathlib.Path)
    ap.add_argument("--render", type=pathlib.Path)
    ap.add_argument("--mix", type=pathlib.Path, nargs="+")
    ap.add_argument("--seconds", type=float, default=6.0)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--chunks", type=int, default=4, help="the stock render in this many pieces, side by side")
    ap.add_argument("--blocks-only", type=int, default=0, help="time this many stock blocks, write nothing else")
    a = ap.parse_args()
    return main_render(a) if a.render else main_checks(a)


if __name__ == "__main__":
    raise SystemExit(main())
