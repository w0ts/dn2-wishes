"""fascia_dn2_test.py: the DN2 test of docs/design/dsp-load/fascia-dn2.md section 4 (M1-M4), notes and DSP peeks only, and the fit.

Device steps (the Mac's DN2 tools' Python, REMOTE CONTROL ON, the BENCH kit loaded; nothing is written to the DN2's storage):
    PYTHONPATH=tools/dn2tools/src scratch/remoteui/venv/bin/python -B scripts/fascia_dn2_test.py run M1 LAYOUT.json OUTDIR --ch 4
    ... run M2 / M3 (FASCIA, its track's channel) ... run M4 ... --ch 9 --engine CONTOUR (then --ch 10 --engine SPALL)
    ... run FRAME ... --ch N: the frame's stamps and the walk 10 times with no note, then 10 with one FASCIA note held
    ... run MMR ... --ch 1: the cache's configuration and range registers; run TWO ... --ch 4: FASCIA's second voice in a block
The fit (any Python; the model's rows from rift_cache_model.py --json):
    python scripts/fascia_dn2_test.py fit OUTDIR MODELDIR
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOTE, VEL = 72, 100


def open_dsp():
    sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "src"), str(ROOT / "tools/dn2tools/src")]
    import dn2rift as R
    import dn2storeprobe as SP
    from dn2tools import channel as C
    from dn2tools import unit as U
    unit = U.MidoUnit("Elektron Digitone II")
    dsp = SP.Dsp.__new__(SP.Dsp)
    dsp.errors, dsp.ch = (U.StatusError, TimeoutError), C.TestChannel(unit)
    ident = dsp.ch.identity()
    print(f"the build: version {ident.mod_version}, code CRC {ident.crc:08x}" if ident else "the build: NO IDENTITY")
    return R, unit, dsp


def slot_of(R, dsp, lay, engine: str, before: dict) -> dict | None:
    """the walk's slot now playing ENGINE: its strikes changed since BEFORE, else its dearest"""
    w = R.walk(dsp, lay)
    mine = [s for s in w["slots"] if s["machine"] == engine and s["cost"] > 0]
    new = [s for s in mine if before.get(s["track"]) != s["strikes"]] or mine
    return max(new, key=lambda s: s["cost"]) if new else None


def strikes(R, dsp, lay) -> dict:
    return {s["track"]: s["strikes"] for s in R.walk(dsp, lay)["slots"]}


def m_held(R, unit, dsp, lay, engine: str, ch: int, times: int, full: bool) -> dict:
    """one note held: the slot's COST (walk) and, for FASCIA, its own LAST/WAS words, TIMES reads; FULL: dn2rift read once too"""
    eng = lay["engines"][engine]
    lou = __import__("dnfw.waverider.lou", fromlist=["lou"])
    before = strikes(R, dsp, lay)
    at = R.find(dsp, lou, eng)
    n = eng["stride"] // 4

    def own(t: int) -> list[int]:                     # FASCIA's WAS, LAST, quiet-rest words of voice slot T
        return dsp.words(at[2][0] + eng["stride"] * t + 4 * (n - 3), 3)
    was = [own(t) for t in range(16)] if engine == "FASCIA" and at else []
    d0 = unit.tlm().d_pm
    unit.note_on(ch - 1, NOTE, VEL)
    try:
        time.sleep(1.2)
        if was:   # FASCIA keeps its own room: the walk's COST is not its cost; the playing slot's quiet rest reads 0
            now = [own(t) for t in range(16)]
            moved = [t for t in range(16) if now[t][2] == 0 and now[t] != was[t]] or [t for t in range(16) if now[t][2] == 0]
            s = {"track": moved[0] + 1} if moved else None
        else:
            s = slot_of(R, dsp, lay, engine, before)
        if s is None:
            return {"engine": engine, "error": "no slot plays it (refused? the wrong channel?)"}
        t = s["track"] - 1
        rows = []
        for _ in range(times):
            w = R.walk(dsp, lay)
            cost = next(x["cost"] for x in w["slots"] if x["track"] == s["track"])
            row = {"cost": cost, "d_pm": unit.tlm().d_pm, "skips": w["SKIPS"], "limit": w["LIMIT"]}
            if was:
                w_, last, rest = own(t)
                row.update(LAST=last, WAS=w_, REST=rest)
            rows.append(row)
            time.sleep(0.25)
        out = {"engine": engine, "slot": s["track"], "code": at[1] if at else None, "areas": [hex(a) for a in at[2]] if at else None,
               "idle_d_pm": d0, "rows": rows, "cost_mid": statistics.median(r["cost"] for r in rows)}
        if engine == "FASCIA":
            out["LAST_mid"] = statistics.median(r["LAST"] for r in rows)
        if full:
            out["read"] = R.read(dsp, lay, engine, t)
    finally:
        unit.note_off(ch - 1, NOTE)
    time.sleep(2.5)
    return out


def m_strikes(R, unit, dsp, lay, ch: int, n: int) -> dict:
    """N single strikes, 3 s apart: the walk's newest strike block (LAST_STRIKE) after each"""
    got = []
    for _ in range(n):
        unit.note_on(ch - 1, NOTE, VEL)
        time.sleep(0.4)
        f = R.frame(dsp, lay)
        got.append({k: f[k] for k in ("STRUCK", "STRUCK_SLOT", "KILLS", "B", "TAIL")})
        unit.note_off(ch - 1, NOTE)
        time.sleep(3.0)
    return {"engine": "FASCIA", "strikes": got, "struck_mid": statistics.median(g["STRUCK"] for g in got)}


def m_frame(R, unit, dsp, lay, ch: int) -> dict:
    """the fresh project: frame stamps + walk, 10 with no note, then 10 with one FASCIA note held (and its strike)"""
    def take(n: int) -> list:
        rows = []
        for _ in range(n):
            f, w = R.frame(dsp, lay), R.walk(dsp, lay)
            rows.append({"frame": f, "LIMIT": w["LIMIT"], "PERIOD": w["PERIOD"], "walk_starts_at": w["walk_starts_at"],
                         "last_asks_at": w["last_asks_at"], "SKIPS": w["SKIPS"],
                         "fascia": [s for s in w["slots"] if s["machine"] == "FASCIA" and s["cost"] > 0]})
        return rows
    quiet = take(3)
    unit.note_on(ch - 1, NOTE, VEL)
    try:
        time.sleep(0.4)
        struck = R.frame(dsp, lay)
        time.sleep(0.8)
        held = take(10)
    finally:
        unit.note_off(ch - 1, NOTE)
    time.sleep(2.5)
    return {"quiet": quiet, "struck": struck, "held": held}


CACHE_MMRS = (("SHL1C_CFG", 0x3E000), ("SHL1C_CFG2", 0x3E002), *((f"RANGE{k}", 0x3E010 + k) for k in range(16)))


def m_mmr(R, unit, dsp, lay, ch: int) -> dict:
    """the SHARC's cache configuration and range registers (core MMRs; the peek service runs from L1, where the PRM allows
    cache-MMR reads), each word read alone, twice"""
    return {name: [dsp.words(addr, 1)[0] for _ in range(2)] for name, addr in CACHE_MMRS}


def own_words(dsp, lay, at, t: int) -> list[int]:
    eng = lay["engines"]["FASCIA"]
    n = eng["stride"] // 4
    return dsp.words(at[2][0] + eng["stride"] * t + 4 * (n - 3), 3)


def m_two(R, unit, dsp, lay, ch: int) -> dict:
    """FASCIA: note 72 alone, 73 alone, then both struck together: every sounding slot's LAST (going blocks), 4 reads each;
    a second voice in the same block cheaper than alone = the I-cache's misses are real (fix 4)"""
    lou = __import__("dnfw.waverider.lou", fromlist=["lou"])
    at = R.find(dsp, lou, lay["engines"]["FASCIA"])
    out = {}
    for name, notes in (("72", (72,)), ("73", (73,)), ("72+73", (72, 73)), ("72+73 again", (72, 73))):
        for n in notes:
            unit.note_on(ch - 1, n, VEL)
        time.sleep(0.25)
        rows = []
        for _ in range(4):
            words = [own_words(dsp, lay, at, t) for t in range(16)]
            rows.append({t + 1: w[1] for t, w in enumerate(words) if w[2] == 0})
        for n in notes:
            unit.note_off(ch - 1, n)
        out[name] = rows
        print(name, rows)
        time.sleep(2.5)
    return out


def run(a) -> int:
    lay = json.loads(pathlib.Path(a.layout).read_text())
    out = pathlib.Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    R, unit, dsp = open_dsp()
    try:
        if a.step == "M1":
            res = m_held(R, unit, dsp, lay, "FASCIA", a.ch, 3, True)
        elif a.step == "M2":
            res = m_held(R, unit, dsp, lay, "FASCIA", a.ch, 10, False)
        elif a.step == "M3":
            res = m_strikes(R, unit, dsp, lay, a.ch, 3)
        elif a.step == "FRAME":
            res = m_frame(R, unit, dsp, lay, a.ch)
        elif a.step == "MMR":
            res = m_mmr(R, unit, dsp, lay, a.ch)
        elif a.step == "TWO":
            res = m_two(R, unit, dsp, lay, a.ch)
        else:
            res = m_held(R, unit, dsp, lay, a.engine, a.ch, 8, False)
    finally:
        unit.all_notes_off()
        unit.close()
    name = f"{a.step}-{a.engine if a.step == 'M4' else 'FASCIA'}.json"
    if a.step == "MMR":
        for k, v in res.items():
            print(f"  {k:11} {v[0]:#010x} {v[1]:#010x}")
    (out / name).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("read", "rows")}, indent=1)[:6000])
    for r in res.get("rows", []):
        print("  ", r)
    return 0


HAZ = ("float1", "loaduse1", "loaduse2")


def model_row(mdir: pathlib.Path, engine: str, strike: bool) -> dict:
    rows = json.loads((mdir / f"model-{engine}.json").read_text())
    return rows[1] if strike else rows[-1]


def fit(a) -> int:
    """E = DN2 - (instructions + cold I and D misses) against one hazard count at a time: the price per pair, and the rms"""
    d, mdir = pathlib.Path(a.outdir), pathlib.Path(a.modeldir)
    pts = []
    m2 = json.loads((d / "M2-FASCIA.json").read_text())
    pts.append(("FASCIA held (LAST)", m2["LAST_mid"], model_row(mdir, "FASCIA", False)))
    pts.append(("FASCIA held (COST)", m2["cost_mid"], model_row(mdir, "FASCIA", False)))
    m3 = json.loads((d / "M3-FASCIA.json").read_text())
    pts.append(("FASCIA strike", m3["struck_mid"], model_row(mdir, "FASCIA", True)))
    for e in ("CONTOUR", "SPALL"):
        p = d / f"M4-{e}.json"
        if p.exists():
            pts.append((f"{e} held", json.loads(p.read_text())["cost_mid"], model_row(mdir, e, False)))
    print(f"{'point':22} {'DN2':>8} {'model':>8} {'excess':>8} " + " ".join(f"{h:>9}" for h in HAZ + ("loops", "taken")))
    for name, dn2, m in pts:
        print(f"{name:22} {dn2:8,.0f} {m['dn2_model']:8,} {dn2 - m['dn2_model']:8,.0f} "
              + " ".join(f"{m['hazards'].get(h, 0):9,}" for h in HAZ) + f" {m['loop_backs']:9,} {m['taken']:9,}")
    fitpts = [p for p in pts if p[0] != "FASCIA held (COST)"]
    cand = {h: (lambda m, h=h: m["hazards"].get(h, 0)) for h in HAZ}
    cand["loops"] = lambda m: m["loop_backs"]
    cand["taken"] = lambda m: m["taken"]
    cand["instr"] = lambda m: m["instr"]
    print("\none price at a time (least squares through 0, over the points but COST):")
    for h, f in cand.items():
        xs, ys = [f(m) for _, _, m in fitpts], [dn2 - m["dn2_model"] for _, dn2, m in fitpts]
        k = sum(x * y for x, y in zip(xs, ys)) / max(1, sum(x * x for x in xs))
        rms = (sum((y - k * x) ** 2 for x, y in zip(xs, ys)) / len(xs)) ** 0.5
        print(f"  {h:9} {k:7.2f} cycles each   rms {rms:8,.0f}   per point: "
              + ", ".join(f"{n.split()[0]} {y - k * x:+,.0f}" for (n, _, _), x, y in zip(fitpts, xs, ys)))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("step", choices=("M1", "M2", "M3", "M4", "FRAME", "MMR", "TWO"))
    r.add_argument("layout")
    r.add_argument("outdir")
    r.add_argument("--ch", type=int, required=True, help="the track's MIDI channel, 1..16")
    r.add_argument("--engine", default="FASCIA", type=str.upper)
    f = sub.add_parser("fit")
    f.add_argument("outdir")
    f.add_argument("modeldir")
    a = p.parse_args()
    return run(a) if a.cmd == "run" else fit(a)


if __name__ == "__main__":
    raise SystemExit(main())
