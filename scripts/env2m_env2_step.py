"""ENV2: the per-voice cost of one step, by PC region inside mx_eval, over a timeline that visits every stage.
usage: h3_env2.py BUILD SNAP OUT.json"""
import sys, struct, json, collections
from env2m_lib import *

build, snap, out = sys.argv[1:4]
m = MX.setup(build, snap)
sym = SYM
E2_START, E2_END = 0x46a4063a, 0x46a40912       # first instr of ENV2's step (after the route block), its eo[1] store
E1_START, E1_END = 0x46a403cc, 0x46a40594       # ENV1's
ENVS = 0x8000F990                                # struct mx_env env[16][2], 12 B each: level, hold, stage, on, off
KN = {  # per voice: (ATK, HOLD, DEC, SUS, REL, MODE(1=ADSR..0=AHD as the record: mode byte), RSET)
 0: (30, 127, 40, 64, 50, 1, 1), 1: (40, 127, 30, 64, 20, 1, 1), 2: (20, 127, 30, 64, 50, 0, 1), 3: (10, 0, 35, 64, 50, 0, 1),
 4: (10, 4, 35, 64, 50, 0, 1), 5: (0, 16, 35, 64, 50, 0, 1), 6: (30, 127, 40, 64, 50, 1, 0), 7: (0, 127, 1, 0, 1, 1, 1),
 8: (127, 127, 127, 127, 127, 1, 1), 9: (100, 60, 100, 30, 100, 0, 1), 10: (5, 127, 90, 100, 90, 1, 1), 11: (0, 0, 0, 0, 0, 1, 1),
 12: (64, 127, 64, 64, 64, 1, 0), 13: (20, 20, 20, 20, 20, 0, 0), 14: (1, 127, 127, 127, 127, 1, 1), 15: (127, 0, 1, 127, 1, 0, 1)}
import random
if len(sys.argv) > 5:
    rnd = random.Random(int(sys.argv[5]))
    KN = {v: tuple(rnd.choice((0, 1, 2, 5, 20, 64, 100, 127)) for _ in range(5)) + (rnd.randint(0, 1), rnd.randint(0, 1)) for v in range(16)}
for v in range(16):
    m.write(MX.VSOUND + 4 * v, struct.pack(">I", MX.sound(m, v)))
    for k in (1, 2, 3):
        MX.set_lfo(m, v, k, 0, 4, 0, MX.ATT_FULL)
    MX.set_cell(m, v, 60, 0x2000)
    MX.put_routes(m, sym, v, [(4, 60, MX.TOP)])
    MX.put_field(m, sym, v, MX.ENV_TAG, bytes(list(KN[v]) + [0]))
m.flush(); m.call(sym["mx_poll"])
w40 = m.alloc(4)
FR = int(sys.argv[4]) if len(sys.argv) > 4 else 500
rows = []   # (frame, voice, stage_before, on, off, instr, loads, stores, R, W, level_after, cell)
cell = lambda v: MO.u16(m, MO.OUT + 2 * MO.idx(v, 60))
for f in range(FR):
    for v in range(16):
        ph = f % 220
        if ph == (3 * v) % 40:                      # note-on, at a different frame for each voice
            m.call(sym["hold_len"], v, v, 100)
        if ph == 60 + (3 * v) % 40 or ph == 150 + (2 * v) % 30:   # note-off (and a second one)
            m.write(w40, bytes(4)); m.flush(); m.call(sym["hold_final"], 1 << v, w40)
        if ph == 110 + (5 * v) % 20:                # a second note-on (RSET on and off cases)
            m.call(sym["hold_len"], v, v, 100)
    before = []
    for v in range(16):
        raw = bytes(m.read(ENVS + 24 * v + 12, 12))
        lvl, hold, st, on, off, _ = struct.unpack(">iIBBBB", raw)
        before.append((st, on, off, lvl))
    m.call(MO.SMOOTHER, MO.SRC)
    pcs, mem = trace(m, sym["mx_eval"], MO.OUT)
    s2 = [i for i, p in enumerate(pcs) if p == E2_START]; e2 = [i for i, p in enumerate(pcs) if p == E2_END]
    s1 = [i for i, p in enumerate(pcs) if p == E1_START]; e1 = [i for i, p in enumerate(pcs) if p == E1_END]
    assert len(s2) == len(e2) == len(s1) == len(e1) == 16, (len(s2), len(e2), len(s1), len(e1))
    for v in range(16):
        c = count(pcs, mem, s2[v], e2[v] + 1)
        c1 = count(pcs, mem, s1[v], e1[v] + 1)
        st, on, off, lvl = before[v]
        rows.append(dict(f=f, v=v, st=st, on=on, off=off, lvl0=lvl, instr=c["instr"], loads=c["loads"], stores=c["stores"], R=c["R"], W=c["W"],
                         e1_instr=c1["instr"], cell=cell(v)))
    if f in (0, 1, 150):
        print("frame", f, "mx_eval", len(pcs), "cells", [cell(v) for v in range(16)], flush=True)
json.dump(rows, open(out, "w"))
by = collections.defaultdict(list)
for r in rows: by[(r["st"], r["on"], r["off"])].append(r)
names = {0: "REST", 1: "ATK", 2: "HOLD", 3: "DEC", 4: "REL", 5: "FALL"}
print("ENV2 step per voice, by (stage entering, note-on pending, note-off pending): n, instr min/mean/max, loads, stores")
for k in sorted(by):
    v = by[k]
    print(names[k[0]], "on" if k[1] else "-", "off" if k[2] else "-", len(v), min(x["instr"] for x in v), round(sum(x["instr"] for x in v) / len(v), 1), max(x["instr"] for x in v),
          "loads", min(x["loads"] for x in v), max(x["loads"] for x in v), "stores", min(x["stores"] for x in v), max(x["stores"] for x in v))
allr = [r["instr"] for r in rows]
print("ALL min/mean/max", min(allr), sum(allr) / len(allr), max(allr))
w = max(rows, key=lambda r: r["instr"]); print("worst", w)
print("ENV1 region control (same code): min/max", min(r["e1_instr"] for r in rows), max(r["e1_instr"] for r in rows))
print("distinct cell values", len({r["cell"] for r in rows}), "stages seen", sorted({names[r["st"]] for r in rows}))
