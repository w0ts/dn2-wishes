"""LFO step cost per LFO per voice inside lfo_fast (today's evaluator, the stock 3-LFO loop; an LFO 4 = one more pass of it).
usage: h4_lfo.py BUILD SNAP OUT.json"""
import sys, struct, json, collections
from env2m_lib import *

build, snap, out = sys.argv[1:4]
base = SYM["lfo_fast"]
H1, H2 = 0x46a41f4a, 0x46a420d6          # the LFO loop's top (every pass) / the step body (a turn voice's pass)
span_end = base + 0x2400


def configure(m, wave, mode, spd, mult, fade, dep=MX.ATT_FULL):
    for v in range(16):
        m.write(MX.VSOUND + 4 * v, struct.pack(">I", MX.sound(m, v)))
        for k in (1, 2, 3):
            for f, val in (("SPD", spd + 0x100 * v), ("MULT", mult << 8), ("FADE", fade), ("DEST", (59 + k) << 8),
                           ("WAVE", wave << 8), ("SPH", 0x4000), ("MODE", mode << 8), ("DEP", dep)):
                MX.set_cell(m, v, MO.slot(k, f), val)
    m.flush()
    m.call(SYM["mx_poll"])


def passes(pcs, mem):
    """the LFO passes of one lfo_fast call, in order: (turn?, instr, loads, stores, R, W)"""
    heads = [i for i, p in enumerate(pcs) if p in (H1, H2)]
    inl = [i for i, p in enumerate(pcs) if base <= p < span_end]
    end = inl[-1] + 1
    segs = []
    for a, b in zip(heads, heads[1:] + [end]):
        segs.append((pcs[a], a, b))
    res, i = [], 0
    while i < len(segs):
        pc, a, b = segs[i]
        if pc == H1 and i + 1 < len(segs) and segs[i + 1][0] == H2:
            c = count(pcs, mem, a, segs[i + 1][2]); res.append((True, c)); i += 2
        else:
            res.append((False, count(pcs, mem, a, b))); i += 1
    return res


m = MX.setup(build, snap)
rate = m.long(MO.RATE); o1, o2 = m.alloc(256), m.alloc(256)
cellv = lambda v, k: MO.u16(m, MO.OUT + 2 * MO.idx(v, 59 + k))
rep = {"configs": []}
worst = None
grid = [(w, md, spd, mult, fade) for w in range(14) for md in range(5) for spd, mult, fade in ((0x7000, 23, 0x2000), (0x2400, 4, 0x4000))]
if len(sys.argv) > 4: grid = [(9, 2, 0x7000, 23, 0x2000)]
for (w, md, spd, mult, fade) in grid:
    configure(m, w, md, spd, mult, fade)
    tcost, ncost, cells = [], [], []
    for f in range(4):
        m.call(MO.SMOOTHER, MO.SRC)
        pcs, mem = trace(m, SYM["mod_eval"], MO.OUT, rate, 0xFFFF, 0xFFFF if f % 7 == 0 else 0, o1, o2, 0)
        ps = passes(pcs, mem)
        assert len(ps) == 48, len(ps)
        # total mod_eval and lfo_fast
        lfo_all = sum(c["instr"] for _, c in ps)
        for t, c in ps: (tcost if t else ncost).append(c)
        if len(sys.argv) > 4:
            agg = collections.defaultdict(lambda: collections.Counter())
            for t, c in ps:
                for k in ('R', 'W'):
                    for rg, n in c[k].items(): agg[(t, k)][rg] += n
            print('frame', f, {('turn' if k[0] else 'non') + k[1]: {a: b / 24 for a, b in v.items()} for k, v in agg.items()})
        cells.append([cellv(v, 1) for v in (0, 5, 11)])
    mean = lambda xs, key: sum(x[key] for x in xs) / len(xs)
    r = dict(wave=w, mode=md, spd=spd, mult=mult, turn_n=len(tcost), turn_instr=mean(tcost, "instr"), turn_max=max(c["instr"] for c in tcost),
             turn_loads=mean(tcost, "loads"), turn_stores=mean(tcost, "stores"), non_instr=mean(ncost, "instr"), non_max=max(c["instr"] for c in ncost),
             non_loads=mean(ncost, "loads"), non_stores=mean(ncost, "stores"), cells=cells)
    rep["configs"].append(r)
    if worst is None or r["turn_max"] > worst[0]["turn_max"]:
        worst = (r, tcost[[c["instr"] for c in tcost].index(r["turn_max"])])
    print(f"w{w:2d} m{md} spd{spd:#x} turn {r['turn_instr']:.0f} (max {r['turn_max']}) ld {r['turn_loads']:.0f} st {r['turn_stores']:.0f} | non {r['non_instr']:.0f} (max {r['non_max']}) ld {r['non_loads']:.0f} st {r['non_stores']:.0f} | cells {cells[1]}", flush=True)
rep["worst"] = {"cfg": worst[0], "pass": worst[1]}
json.dump(rep, open(out, "w"))
cf = rep["configs"]
print("TURN pass per LFO: min of means", min(c["turn_instr"] for c in cf), "max of means", max(c["turn_instr"] for c in cf), "overall max", max(c["turn_max"] for c in cf))
print("NON-turn pass: min", min(c["non_instr"] for c in cf), "max of means", max(c["non_instr"] for c in cf), "overall max", max(c["non_max"] for c in cf))
print("worst pass:", worst[1])
