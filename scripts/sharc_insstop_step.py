"""The SHARC runner's insstop step (2026-12-14, the User on a double STOP: "let's do as the stock does"): stock 1.12's
stop-all on our bus inserts, from the ColdFire's own packets to the DSP's output.

Stock's double STOP sets the stop-all word (0x4058f550); while it is not 0 stock's audio interrupt holds its send delay
at FEEDBACK 0, VOL 0 and its send reverb at DECAY 0, VOL x 127/128 a frame, and the next trig clears it (nothing cleared,
no message to the DSP). csrc/inserts/ins.c does the same to the inserts: XDLY FDBK and MIX 0, FDN8 SIZE 0 and MIX x
127/128 a frame (test/test_ins_live_c.py holds the packets to that). Here ins.c itself, compiled for the host
(dnfw.inserts.host_c), makes every block's packet; the DSP's pre pass would leave those records in its table, so they
are written there (as sharc_insbus_step does) and the build's bus pass runs on them in real blocks.

Track 1's INSERT 1 XDLY (FDBK 100), track 2's FDN8 (SIZE 100), both MIX 127; WARM silent blocks (a fresh FDN8's), a
noise burst in their bus blocks to BURST, then silence (stock's note-offs: the voices gone). From STOP the variant "stop" holds the word at 2, then
1 (stock's, after its first frame); "plain" (a single STOP: the word stays 0) is the control. At PLAY the word is 0 again.

1. Both variants: every track's block after the pass as dnfw.inserts.busref's, bit for bit (the DSP does what the
   reference does with ins.c's records).
2. "stop": from the block the stop's records reach the table, XDLY's track exact zeros to PLAY (the dry is silent, the
   wet x 0) and FDN8's track fading: windows of FADE_WIN blocks, the last under FADE_END of the first, none over
   FADE_STEP x the one before (a reverb's tail has grain), and the last under FADE_MAX of the control's.
3. "plain": both tracks still sounding at PLAY (the control: what the stop takes away is really there).
4. At PLAY: the records back to the kit's values (the same as before STOP), within 4 blocks.
"""

from __future__ import annotations

import ctypes
import pathlib
import random
import shutil
import struct
import tempfile

import numpy as np

from dnfw.inserts import bus as B
from dnfw.inserts import busref as R
from dnfw.inserts import design as D
from dnfw.inserts.host_c import build_lib
from dnfw.waverider import dsp

WARM, BURST, STOP, PLAY, N = 32, 40, 144, 256, 264   # blocks: a fresh FDN8 is silent its first 32 (dnfw.inserts.busref), its wet ~88 blocks after the burst (SIZE 100)
LAG = 4                                          # ins.c: every group packed within 4 blocks of a change
FADE_WIN = 16
FADE_MAX = 0.25                                  # FDN8's last stopped window against the control's (energy; measured 0.12)
FADE_END = 0.25                                  # its last window against its first (measured 0.066)
FADE_STEP = 1.1                                  # a window against the one before: the tail's grain (measured 1.045 at most)
XT, FT = 0, 1                                    # the tracks: XDLY, FDN8
RECS = {XT: [D.XDLY, 127, 20, 30, 100, 40, 90, 0], FT: [D.FDN8, 127, 10, 100, 30, 64, 0, 127]}


def bf(w) -> np.float32:
    return np.float32(struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0])


def fb(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def c_tables(variant: str) -> list[bytes]:
    """the DSP's table (64 records) at each block: the last packet ins.c sent, block by block (link.c sends a packet in
    the block ins_period made it due; here the same block)"""
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        raise RuntimeError("insstop: no host C compiler")
    with tempfile.TemporaryDirectory() as d:
        L = build_lib(pathlib.Path(d), cc)
        for t in range(16):
            for j in range(2):
                r = RECS.get(t, [0] * 8) if j == 0 else [0] * 8
                L.ins_set_record(t, j, (ctypes.c_uint8 * 8)(*r))
        L.ins_loaded()
        stop = ctypes.c_uint32.in_dll(L, "host_stop_all")
        cur, out = bytes(8 * D.RECORDS), []
        for b in range(-24, N):                  # 24 blocks before the first: every group packed, a packet sent
            stop.value = (2 if b == STOP else 1) if variant == "stop" and STOP <= b < PLAY else 0
            L.ins_period()
            if ctypes.c_int.in_dll(L, "ins_due").value:
                off = ctypes.c_uint32()
                p = L.ins_take(ctypes.byref(off))
                a = [p[k] for k in range(58)]
                p = L.ins_take(ctypes.byref(off))
                w = a[2:] + [p[k] for k in range(2, 58)]
                cur = bytes(D.unpack(w))
            if b >= 0:
                out.append(cur)
        return out


def inputs() -> list[tuple[list, list]]:
    rnd = random.Random(11)
    out = []
    for b in range(N):
        lo = [[0.0] * 32 for _ in range(16)]
        ro = [[0.0] * 32 for _ in range(16)]
        if WARM <= b < BURST:
            for t in (XT, FT):
                for j in range(32):
                    x = rnd.uniform(-1.0, 1.0)
                    lo[t][j], ro[t][j] = x, x * 0.7
        out.append(([[fb(np.float32(x)) for x in row] for row in lo], [[fb(np.float32(x)) for x in row] for row in ro]))
    return out


def reference(tables, ins) -> list[tuple[list, list]]:
    ref, out = R.BusRef(), []
    for par, (li, ri) in zip(tables, ins):
        lin = [[bf(w) for w in row] for row in li]
        rin = [[bf(w) for w in row] for row in ri]
        ref.block(par, lin, rin)
        out.append(([[fb(x) for x in row] for row in lin], [[fb(x) for x in row] for row in rin]))
    return out


def energy(outs, t, lo, hi) -> float:
    return float(sum(float(bf(w)) ** 2 for b in range(lo, hi) for side in outs[b] for w in side[t]))


def rec(tb: bytes, t: int) -> list[int]:
    """track T's INSERT 1 record in table TB"""
    return list(tb[8 * D.rec(t, 0):8 * D.rec(t, 0) + 8])


def judge(tables: dict, outs: dict) -> tuple[dict, dict]:
    """the checks 2..4 on each variant's output blocks (the DSP's, or the reference's)"""
    checks, numbers = {}, {}
    st, pl = outs["stop"], outs["plain"]
    on = next((b for b in range(STOP, PLAY) if rec(tables["stop"][b], XT)[1] == 0), None)
    numbers["the stop's records in the table at block (STOP = %d)" % STOP] = on
    checks["stop: the stop's records reach the DSP's table within %d blocks" % LAG] = on is not None and on - STOP <= LAG
    on = on if on is not None else STOP + LAG   # (none: judged from where they were due)
    x_nz = [b for b in range(on, PLAY) if any(st[b][0][XT]) or any(st[b][1][XT])]
    numbers["stop: XDLY's track, blocks not exact zeros while stopped"] = x_nz[:8]
    checks["stop: XDLY's track exact zeros from the stop's records to PLAY (MIX 0, FDBK 0)"] = not x_nz
    wins = [energy(st, FT, a, a + FADE_WIN) for a in range(on, PLAY - FADE_WIN + 1, FADE_WIN)]
    numbers["stop: FDN8's energy a window of %d blocks" % FADE_WIN] = ["%.4g" % e for e in wins]
    checks["stop: FDN8's track fading (sounding at the stop, its last window under %.2f of its first, none over %.2f x "
           "the one before)" % (FADE_END, FADE_STEP)] = (
        len(wins) >= 3 and wins[0] > 0 and wins[-1] < FADE_END * wins[0]
        and all(b < FADE_STEP * a for a, b in zip(wins, wins[1:])))
    last_c = energy(pl, FT, PLAY - FADE_WIN, PLAY)
    numbers["FDN8's last window before PLAY: stop, plain"] = ["%.4g" % wins[-1] if wins else None, "%.4g" % last_c]
    checks["stop: FDN8's last window under %.2f of the control's" % FADE_MAX] = bool(wins) and wins[-1] < FADE_MAX * last_c
    numbers["plain: XDLY's energy, the first window from the stop"] = "%.4g" % energy(pl, XT, on, on + FADE_WIN)
    x_c = energy(pl, XT, PLAY - FADE_WIN, PLAY)
    numbers["plain: XDLY's energy, the last window before PLAY"] = "%.4g" % x_c
    checks["plain (control): XDLY's and FDN8's tracks still sounding at PLAY"] = x_c > 0 and last_c > 0
    before = tables["stop"][STOP - 1]
    checks["PLAY: the records back to the kit's (as before STOP) within %d blocks" % LAG] = all(
        tables["stop"][b] == before for b in range(PLAY + LAG, N))
    checks["plain: the records never change"] = all(tb == tables["plain"][0] for tb in tables["plain"])
    return checks, numbers


def run(M5, snap, m2mach, m5img, sound, machines) -> dict:
    m2 = M5.m2
    checks, numbers = {}, {}
    ins = inputs()
    tables = {v: c_tables(v) for v in ("stop", "plain")}
    outs = {}

    def blocks_of(st):
        lo = [[m2.word(st, D.BUS_BLOCKS + 0x100 * t + 4 * j) or 0 for j in range(32)] for t in range(16)]
        ro = [[m2.word(st, D.BUS_BLOCKS + 0x100 * t + D.BUS_R + 4 * j) or 0 for j in range(32)] for t in range(16)]
        return lo, ro

    def frames(b):
        return M5.base_frame(sound, machines, overrides=M5.perc_words(1), trigger=False).to_bytes()

    for v in ("stop", "plain"):
        caps, cur = [], {}

        def at_bus(r, v=v):
            st, b = r.state, len(caps)
            li, ri = ins[b]
            for t in range(16):
                for j in range(32):
                    m2.poke(st, D.BUS_BLOCKS + 0x100 * t + 4 * j, li[t][j])
                    m2.poke(st, D.BUS_BLOCKS + 0x100 * t + D.BUS_R + 4 * j, ri[t][j])
            par = tables[v][b]
            for k, x in enumerate(par):
                m2.poke(st, D.TABLE + 4 * k, x)
            for k, x in enumerate(D.flags(par)):
                m2.poke(st, D.FLAGS + 4 * k, x)
            cur.clear()
            cur["in"] = True

        def at_out(r):
            if cur.get("in") and "out" not in cur:
                cur["out"] = blocks_of(r.state)
                caps.append(cur["out"])

        state = M5.init_on(snap, m2mach, m5img, warm=True)
        info = {"blocks": 0}
        for b in range(N):
            out = M5.run_blocks(state, lambda _b, b=b: frames(b), 1,
                                extra_hooks={dsp.INSBUS_SW: at_bus, B.RESUME_SW: at_out})
            if not out.get("ok"):
                info = {"halt": str(out.get("halt")), "block": b}
                break
            state = out["state"]
            info = {"blocks": len(caps)}
        numbers[f"{v}: run info"] = info
        want = reference(tables[v], ins)
        bad = next((b for b in range(len(caps)) if caps[b] != want[b]), None)
        checks[f"{v}: every track's block after the pass as dnfw.inserts.busref's with ins.c's records ({N} blocks)"] = (
            len(caps) == N and bad is None)
        numbers[f"{v}: first mismatch (block)"] = bad
        outs[v] = caps if len(caps) == N else want
    c2, n2 = judge(tables, outs)
    checks.update(c2)
    numbers.update(n2)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


def reference_only() -> dict:
    """the checks on the reference alone (no DSP): python scripts/sharc_insstop_step.py, a quick look on any machine"""
    ins = inputs()
    tables = {v: c_tables(v) for v in ("stop", "plain")}
    outs = {v: reference(tables[v], ins) for v in tables}
    checks, numbers = judge(tables, outs)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


if __name__ == "__main__":
    import json
    print(json.dumps(reference_only(), indent=1))
