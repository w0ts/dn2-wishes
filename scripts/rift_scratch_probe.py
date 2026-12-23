"""RIFT's L1 scratch traffic per voice block, from DN2-Rift's own run-mode models (its bench Dsp).

Every Mem.get / Mem.put of the run mode is one data-memory access of the SHARC code (ld, st, par's halves).
Counts by address class per block: SCR (the L1 work area 0x2E4000..0x2E7000: scratch, pool, arrays, T, rets,
JUNCTION's metal), L2, DDR, other L1 (the frame, buffers), and the run's steps (instructions).
Moving SCR to L2 costs about 0.95 x 4 = 3.8 cycles an access on the unit's cost model (rcost:
instructions + 0.95 x (4 L2 + 10 DDR)).
    PYTHONPATH=RIFT/src python scripts/rift_scratch_probe.py OUT.json   (DN2-Rift's tree; needs numpy and its MD ROM: the sandbox bench container)
"""
from __future__ import annotations

import json
import sys
import traceback

from dnfw.perc import dsl as D

C = {"SCR": 0, "L2": 0, "DDR": 0, "L1": 0}


def klass(a: int) -> str:
    a &= 0xFFFFFFFF
    if 0x2E4000 <= a < 0x2E7000:
        return "SCR"
    if 0x20000000 <= a < 0x20200000:
        return "L2"
    if a >= 0x80000000:
        return "DDR"
    return "L1"


_get, _put = D.Mem.get, D.Mem.put


H: dict[int, int] = {}                           # SCR accesses by word, over one engine's run


def count(a: int) -> None:
    k = klass(a)
    C[k] += 1
    if k == "SCR":
        w = a & 0xFFFFFFFC
        H[w] = H.get(w, 0) + 1


def get(self, a):
    count(a)
    return _get(self, a)


def put(self, a, v):
    count(a)
    return _put(self, a, v)


D.Mem.get, D.Mem.put = get, put


def per_block(dsp_cls):
    """wrap Dsp.block: each call's counts and steps (the bench reads the output buffer after: not counted)"""
    rows = []
    orig = dsp_cls.block

    def block(self, frame, slots):
        for k in C:
            C[k] = 0
        out = orig(self, frame, slots)
        n = len(slots)
        rows.append({k: v - 32 * n * (k == "L1") for k, v in C.items()} | {"steps": self.steps})
        return out
    dsp_cls.block = block
    return rows


def summary(rows):
    keys = ("SCR", "L2", "DDR", "L1", "steps")
    worst = max(rows, key=lambda r: r["steps"] + 3.8 * r["L2"] + 9.5 * r["DDR"])
    return {"blocks": len(rows), "worst_block": worst,
            "mean": {k: round(sum(r[k] for r in rows) / len(rows), 1) for k in keys},
            "max": {k: max(r[k] for r in rows) for k in keys},
            "worst_extra_cycles_scr_in_l2": round(3.8 * worst["SCR"]),
            "max_extra_cycles_scr_in_l2": round(3.8 * max(r["SCR"] for r in rows))}


def run(name, fn):
    H.clear()
    try:
        out = summary(fn())
        tot = sum(H.values()) or 1
        hot = sorted(H.values(), reverse=True)
        out["scr_words_touched"] = len(H)
        out["scr_span"] = [hex(min(H)), hex(max(H) + 4)] if H else None
        out["hottest_432_words_share"] = round(sum(hot[:432]) / tot, 3)       # 1,728 B, best case
        out["prefix_1728B_share"] = round(sum(v for a, v in H.items() if 0x2E6400 <= a < 0x2E6400 + 1728) / tot, 3)
        return out
    except Exception as e:                       # one engine's failure is reported, the others still run
        return {"error": repr(e), "trace": traceback.format_exc()[-1500:]}


def contour():
    from dnfw.contour import bench as B
    rows = per_block(B.Dsp)
    heavy = B.panel_knobs(SURF=4 * 16 + 3, MORPH=90, FOLD=60, GRIT=0, FM=80, FDBK=50, WARP=70, DRFT=100, ROT=40)
    B.compare(lambda k: heavy, {1: 84.0}, 24, stop_at_first=False)
    return rows


def fascia():
    from dnfw.fascia import bench as B
    rows = per_block(B.Dsp)
    B.compare_voice({}, [(0.001, 60.0, 1.0)], 24)
    return rows


def generic(mod, knobs_kw=None):
    def f():
        B = __import__(f"dnfw.{mod}.bench", fromlist=["bench"])
        rows = per_block(B.Dsp)
        kn = B.panel_knobs(**(knobs_kw or {}))
        B.compare(lambda k: kn, {1: 60.0}, 24)
        return rows
    return f


def organ():
    from dnfw.organ import bench as B
    rows = per_block(B.Dsp)
    B.compare(lambda k: {}, {1: 60.0}, 24)
    return rows


def main(out):
    res = {"contour": run("contour", contour), "fascia": run("fascia", fascia), "organ": run("organ", organ)}
    for m in ("silt", "ligature", "junction", "spall", "strata"):
        res[m] = run(m, generic(m))
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    for k, v in res.items():
        print(k, json.dumps({x: v[x] for x in v if x != "trace"})[:600], flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
