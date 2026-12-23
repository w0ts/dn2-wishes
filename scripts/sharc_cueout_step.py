"""The SHARC runner's cueout step (2026-12-21, the cue screen's OUT = HP MIX; dnfw.sampler.program.cue_out,
csrc/cue/cue.c cue_out_poll; docs/design/sampling/cue-usb.md section 15): what the analog outputs get from the main mix
at the driver's master-mix call (wr_pvmix), stock and build, with the cue output's words in each state.

Each case is one block from the driver's call site (sw 0x1c9fd2) to the end of the negate (sw 0x1c9e43), as dacover:
the main mix in MIX_BUF, every track's A block (0x258f68 + 0x100 t, post fader: T3, T6 loud, the rest quiet), the
command block (the pool's
CMD_OFFSET) and the cue output's words (sampler.machines.CUEOUT_DM) set; the DAC page's 64 words read after the negate.
The expected words come from an independent float32 model of the blend (below), not from the program's own model:
  idle         no command, the words idle (zeros, as every DSP load leaves them): the page stock's, word for word
  bad magic    a CMD_CUEOUT with the wrong magic, and one whose check word is not ~src: ignored, stock's, still idle
  off          OUT = MAIN sent from idle: stock's page (x 1 + track x 0), and idle again after the block
  on           OUT = HP MIX, T3 cued, MIX 64 (both full), VOL 127, from idle: the cue's gain 0 -> 0.25 over the block's
               32 frames, main at 1: the model's words
  steady       on, MIX 80, VOL 100, the gains already there, no command in the block: main x M + T3 x C, each frame
  moved        on, the command now T6, the gains at M and 0.5 on T3: T3 fades (0.5 -> 0.25), T6 not yet in; then
               with T3's gain at 0: T6 comes in (0 -> 0.25)
  going off    OUT = MAIN while on (gains 0.4 / 1.0): main 0.4 -> 0.65, the cue 1.0 -> 0.75, still active; then from
               0.9 / 0.1: back at 1 / 0 in the block, idle after it
In every build run TX slots 0 and 1 of the block's page (Overbridge / USB main) are left as they were: Overbridge keeps
the true main mix. The block's instructions from the call site to the stock call are counted, idle and active (the
cost; instructions, not cycles: the runner counts no stalls).
"""

from __future__ import annotations

import struct

from dnfw.sampler import machines as SM
from dnfw.sampler import program as SP
from dnfw.sampler import live as SL
from dnfw.waverider import dsp

DAC_BASE, PAGE_WORD = 0x2C0478, 0x268A38
NEGATE_END = 0x1C9E43
CALL_TARGET, BACK_IN_DRIVER = 0x1C9D3F, 0x1C9FDB
TRK_A = 0x258F68
W = SP.CUEOUT_W


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def ffrom(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def s32(w: int) -> int:
    w &= 0xFFFFFFFF
    return w - (1 << 32) if w >= 1 << 31 else w


def stock_word(x: float) -> int:
    v = round(x * 2.0 ** 31)
    v = -1 if not -(1 << 31) <= v <= (1 << 31) - 1 else v
    return (-v) & 0xFFFFFFFF


def vol_of(g: int, v: int) -> int:                 # cue.c's vol_of
    return g if v >= 127 else (g // 127) * v + (g % 127) * v // 127


def gains(b: int, v: int, cued: bool) -> tuple[int, int]:
    """cue.c cue_out_poll's chan / thres words: M, C in Q30"""
    gm = vol_of(0x80000000 if b <= 64 else (127 - b) * 34087042, v)
    gc = vol_of(0x80000000 if b >= 63 else b * 34087042, v) if cued else 0
    return gm >> 1, gc >> 1


def q30(w: int) -> float:
    return f32(s32(w) * 2.0 ** -30)


def src_word(on: bool, track: int, magic: int = SM.CUEOUT_MAGIC) -> int:
    return magic | ((0x100 | track) if on else 0)


def mixes():
    main = [f32(0.3 * ((k * 7) % 13 - 6) / 6.0) for k in range(64)]
    t3 = [f32(0.4 * ((k * 5) % 11 - 5) / 5.0) for k in range(64)]
    t6 = [f32(-0.35 * ((k * 3) % 7 - 3) / 3.0) for k in range(64)]
    quiet = [f32(0.01 * ((k * 11) % 5 - 2)) for k in range(64)]   # every other track: small, never NaN
    return main, {t: {2: t3, 5: t6}.get(t, quiet) for t in range(16)}


def model(state: dict, cmd: dict | None, main: list, trk: dict) -> tuple[list, dict]:
    """the blend as specified (program.cue_out's comment), in float32: -> (the mix after it, the words after it).
    state: cw, cm, cc, cur and the gains gm, gc (the words hold u = 1 - gm)"""
    st = dict(state)
    st["gm"], st["gc"] = f32(1.0 - f32(1.0 - st["gm"])), f32(st["gc"])   # as the word u = 1 - gm gives it back
    if cmd and cmd["cmd"] == SM.CMD_CUEOUT and (cmd["src"] & SM.CUEOUT_MASK) == SM.CUEOUT_MAGIC \
            and cmd["dest"] == (~cmd["src"]) & 0xFFFFFFFF:
        st.update(cw=cmd["src"], cm=cmd["chan"], cc=cmd["thres"])
    if not st["cw"]:
        return list(main), st
    on = st["cw"] >> 8 & 1
    g0m, g0c = st["gm"], st["gc"]
    tm, tc = 1.0, 0.0
    if on:
        tm, tc = q30(st["cm"]), q30(st["cc"])
        new = (st["cw"] & 15) << 8
        if new != st["cur"]:
            if g0c == 0.0:
                st["cur"] = new
            else:
                tc = 0.0
    tm = min(max(tm, f32(g0m - 0.25)), f32(g0m + 0.25))
    tc = min(max(tc, f32(g0c - 0.25)), f32(g0c + 0.25))
    dm, dc = f32(f32(tm - g0m) * (1.0 / 32.0)), f32(f32(tc - g0c) * (1.0 / 32.0))
    t = trk[st["cur"] >> 8]
    out = list(main)
    g, c = g0m, g0c
    for k in range(32):
        g, c = f32(g + dm), f32(c + dc)
        for i in (32 + k, k):
            out[i] = f32(f32(main[i] * g) + f32(t[i] * c))
    u = f32(1.0 - tm)
    st.update(gm=f32(1.0 - u), gc=tc, u=u)
    if not on and u == 0.0 and tc == 0.0:
        st["cw"] = 0
    return out, st


def run(M5, snap, m2mach, m5img, stockimg) -> dict:
    m2, fx = M5.m2, M5.fx
    L = SL.layout()
    C = L.C
    cmd_at = L.pool + SM.CMD_OFFSET
    regs = {f"R{k}": 0x01010101 * (k + 1) for k in range(16)}
    regs.update({"I1": 0x2DF000, "R2": 0x00C0FFEE})
    main, trk = mixes()

    def one(image, state: dict | None, cmd: dict | None, build: bool):
        page = DAC_BASE + (1 << 8)
        r = M5.init_on(snap, m2mach, image).fresh_call(dsp.PVMIX_SITE_SW, regs={**regs, "R4": page, "R13": 4})
        for k in range(64):
            m2.poke(r.state, SM.MIX_BUF + 4 * k, fbits(main[k]))
        for t, blk in trk.items():
            for k in range(64):
                m2.poke(r.state, TRK_A + 0x100 * t + 4 * k, fbits(blk[k]))
        m2.poke(r.state, C["pvn"], 0)
        m2.poke(r.state, SM.REC_MON, 0)
        m2.poke(r.state, PAGE_WORD, 1)
        tx = SM.TDM_TX + (1 << 11)                       # the block's TX page (DM(0x268a38) = 1)
        for k in range(32):
            m2.poke(r.state, tx + 64 * k, 0x0B0B0000 + k)
            m2.poke(r.state, tx + 64 * k + 4, 0x0C0C0000 + k)
        for k in range(64):
            m2.poke(r.state, page + 4 * k, 0x5EED0000 + k)
        c = cmd or {"cmd": 0, "src": 0, "chan": 0, "thres": 0, "dest": 0}
        for off, key in ((4, "cmd"), (8, "src"), (12, "chan"), (16, "thres"), (20, "dest")):
            m2.poke(r.state, cmd_at + off, c[key] & 0xFFFFFFFF)
        if state is not None and build:
            for key in ("cw", "cm", "cc", "cur"):
                m2.poke(r.state, W[key], state[key] & 0xFFFFFFFF)
            m2.poke(r.state, W["u"], fbits(f32(1.0 - state["gm"])))
            m2.poke(r.state, W["gc"], fbits(state["gc"]))
        fxs = fx.Fixups()
        how = fx.run(r, 400000, fxs, stop_at=[CALL_TARGET])
        n_call = how[2]
        if how[0] == "stop" and build:
            if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                r.state.call_stack[-1] = BACK_IN_DRIVER
        if how[0] == "stop":
            how = fx.run(r, 400000, fxs, stop_at=[NEGATE_END])
        words = [(m2.word(r.state, page + 4 * k) or 0) & 0xFFFFFFFF for k in range(64)]
        dac = words[0::2] + words[1::2]                  # L then R, as MIX_BUF
        tx_ok = all((m2.word(r.state, tx + 64 * k) or 0) & 0xFFFFFFFF == 0x0B0B0000 + k and
                    (m2.word(r.state, tx + 64 * k + 4) or 0) & 0xFFFFFFFF == 0x0C0C0000 + k for k in range(32))
        after = {}
        if build:
            after = {key: (m2.word(r.state, W[key]) or 0) & 0xFFFFFFFF for key in ("cw", "cur")}
            after["gm"] = f32(1.0 - ffrom(m2.word(r.state, W["u"]) or 0))
            after["gc"] = ffrom(m2.word(r.state, W["gc"]) or 0)
        return how, dac, tx_ok, after, n_call

    idle = {"cw": 0, "cm": 0, "cc": 0, "gm": 1.0, "gc": 0.0, "cur": 0x700}

    def cmd_of(on, track, b=64, v=127, magic=SM.CUEOUT_MAGIC, bad_check=False):
        src = src_word(on, track, magic)
        cm, cc = gains(b, v, True) if on else (0, 0)
        return {"cmd": SM.CMD_CUEOUT, "src": src, "chan": cm, "thres": cc,
                "dest": ((~src) ^ (1 if bad_check else 0)) & 0xFFFFFFFF}

    m80 = gains(80, 100, True)
    w3, w6 = src_word(True, 2), src_word(True, 5)
    on3 = {"cw": w3, "cm": m80[0], "cc": m80[1], "cur": 0x200, "gm": q30(m80[0]), "gc": q30(m80[1])}
    cases = [
        ("idle", idle, None),
        ("bad magic", idle, cmd_of(True, 2, magic=0xC0D00000)),
        ("bad check word", idle, cmd_of(True, 2, bad_check=True)),
        ("off", idle, cmd_of(False, 0)),
        ("on", idle, cmd_of(True, 2)),
        ("steady", on3, None),
        ("moved, the old track fading", {**on3, "cw": w6, "gc": 0.5}, None),
        ("moved, the new track coming in", {**on3, "cw": w6, "gc": 0.0}, None),
        ("going off", {**on3, "cw": src_word(False, 0), "gm": 0.4, "gc": 1.0}, None),
        ("home", {**on3, "cw": src_word(False, 0), "gm": 0.9, "gc": 0.1}, None),
    ]
    checks, numbers = {}, {}
    hs, ds, txs, _, n_stock = one(stockimg, None, None, False)
    want_stock = [stock_word(min(max(x, -SM.DAC_TOP), SM.DAC_TOP)) for x in main]
    checks["stock reaches the end of the negate; its page the PRM's words"] = hs[0] == "stop" and ds == want_stock
    for name, state, cmd in cases:
        hb, db, tx_ok, after, n_call = one(m5img, state, cmd, True)
        out, st = model(state, cmd, main, trk)
        want = [stock_word(min(max(x, -SM.DAC_TOP), SM.DAC_TOP)) for x in out]
        checks[f"{name}: the build reaches the end of the negate"] = hb[0] == "stop"
        checks[f"{name}: the DAC page is the model's, word for word"] = hb[0] == "stop" and db == want
        checks[f"{name}: TX slots 0, 1 (Overbridge main) untouched"] = tx_ok
        got = {k: after.get(k) for k in ("cw", "cur", "gm", "gc")}
        exp = {k: st.get(k) for k in ("cw", "cur", "gm", "gc")}
        checks[f"{name}: the words after the block are the model's"] = got == exp
        if name in ("idle", "bad magic", "bad check word", "off"):
            checks[f"{name}: the page is stock's, word for word"] = db == ds
        numbers[name] = {"instructions to the stock call": n_call, "after": {k: (f"{v:.6g}" if isinstance(v, float)
                                                                                    else v) for k, v in got.items()}}
        if db != want:
            bad = [k for k in range(64) if db[k] != want[k]][:4]
            numbers[name]["first differences"] = [(k, f"{db[k]:#010x}", f"{want[k]:#010x}") for k in bad]
    idle_n = numbers["idle"]["instructions to the stock call"]
    act_n = max(numbers[n]["instructions to the stock call"] for n, _, _ in cases)
    numbers["cost"] = {"idle": idle_n, "active (the most)": act_n, "added while active": act_n - idle_n,
                       "of LOAD_AVAIL 298,615 a block": f"{100.0 * (act_n - idle_n) / 298615:.2f} %"}
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}
