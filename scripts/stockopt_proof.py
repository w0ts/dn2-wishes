"""The proof of a DN2_STOCKOPT saving (dnfw.waverider.stockopt; docs/research/sharc/stockopt-brief.md): stock section 7 against
stock section 7 with the saving's rewrites, in the SHARC runner, every output word compared, every block, many cases.

    python scripts/stockopt_proof.py --image Digitone_II_OS1.12.syx --digikit DIGIKIT --saving fmtone-mix \\
        [--machine "FM TONE"] [--case PREFIX] [--blocks 6] [--jobs 4] --out out/stockopt/fmtone-mix.json

Compared, as bit patterns, after each block: each voice's 32 samples as the machine leaves them (sw 0x1c9448, before the
track chain), then everything the stockout step compares (main mix, tracks A / B, FX returns, TDM 0..13, the Overbridge
records, the track buffers). Reported, not required: how many words of stock's L1 state (0x240000..0x2c0000) differ
after the last block.

Cases, 16 voices of one machine each (all four machines unless --machine): `default` (the machine's own page); `sweep N`
for every index N of the machine's page, the 16 voices taking 16 values of it (coarse 0..7 for the small enumerations,
then 0x1000 .. 0x7f00 and the middle 0x3f80: both ends and the middle); `random S` (every word of the sound's pages
random, one set a voice, the master tuning random, six words moved every block as p-locks and LFOs do). Notes: every voice
starts at block 1; at block 3 the even voices get their note-off and voices 1, 5, 9, 13 a new note; at block 4 the even
voices a new note. The frame can place a note only at a block's start: a note inside a block is not something the
ColdFire can send.

Instructions: each block's total for both images (the engine's whole block; only the rewritten code differs), and the
mean over blocks 2 on (every voice sounding) per case.

Two controls, which must DIFFER from stock (so a pass is known to mean something): the comparison control (one bit of
voice 0's sample 5 flipped at the machines' exit in block 2) and, for a saving with one, its broken variant (the new code
really runs), both on the default case or `--control-case`'s (it must be among the cases run). The runner has the stock machines'
corrections G20 to G23 in every run (sharc_dn2_fixups.py); both images start from the same post-init snapshot. The runner counts instructions, not cycles.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import pathlib
import random
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

MACHINES = {"FM TONE": 0, "WAVETONE": 1, "FM DRUM": 2, "SWARMER": 3}
VOICES, BLOCK = 16, 32
RENDERED = 0x1C9448                             # every machine has rendered: the track buffers hold their raw output
TRACK_BUFFERS = 0x254A60
SWEEP = (0, 0x100, 0x200, 0x300, 0x400, 0x500, 0x600, 0x700,
         0x1000, 0x2000, 0x3000, 0x3F80, 0x5000, 0x6000, 0x7000, 0x7F00)
NOTE_OFF_MASKS = (36, 40)                       # sharc_waverider_m5.let_go's note-off
FLIP_BLOCK, FLIP_WORD = 2, 5
G = {}                                          # what the forked workers share (made once, before the fork)


def case_list(machine: int, page: dict[int, int]) -> list[tuple[str, int]]:
    return [("default", machine)] + [(f"sweep {i}", machine) for i in sorted(page)] + \
        [(f"random {s}", machine) for s in (1, 2)]


def frames(case: str, machine: int, blocks: int) -> list[bytes]:
    """the case's frames, made once: the same bytes for both images"""
    import sharc_stockout_step as SO
    import sharc_voicechain_step as V

    from dnfw.waverider import frame as FR
    bench = G["bench"]
    base = {**bench.sound, **bench.machines.get(machine, {}), **V.AMP_OPEN}
    pages = [dict(base) for _ in range(VOICES)]
    moves: list[list] = [[] for _ in range(blocks)]
    tune = None
    if case.startswith("sweep"):
        i = int(case.split()[1])
        for t in range(VOICES):
            pages[t][i] = SWEEP[t]
    elif case.startswith("random"):
        rnd = random.Random(int(case.split()[1]))
        pages = [{**base, **{i: rnd.randrange(0, 0x7F01) for i in SO.INDICES}, **V.AMP_OPEN} for _ in range(VOICES)]
        tune = rnd.randrange(4000, 4801)
        moves = [[(rnd.randrange(VOICES), rnd.choice(sorted(bench.machines.get(machine, {}))), rnd.randrange(0, 0x7F01))
                  for _ in range(6)] for _ in range(blocks)]
    out = []
    for b in range(blocks):
        f = FR.Frame()
        if tune is not None:
            f.put(0xA58, tune)
        for t in range(VOICES):
            f.header(FR.MACHINE, t, machine)
            f.header(FR.FILTER, t, 0)
            f.header(FR.NOTE, t, (36 + 3 * t) << 8 | (37 * t & 0xFF))
            f.header(FR.LEVEL, t, 0x6400)
            f.sound(t, pages[t])
            if b == 1 or (b == 3 and t % 4 == 1) or (b == 4 and t % 2 == 0):
                f.trigger(t)
            if b == 3 and t % 2 == 0:
                f.trigger(t, masks=NOTE_OFF_MASKS)
        for t, i, v in moves[b]:
            pages[t][i] = v
        out.append(f.to_bytes())
    return out


def run(img_key: str, fb: list[bytes], flip: bool = False) -> dict:
    """the blocks of FB on image IMG_KEY: per block the outputs and the instructions"""
    import sharc_stockout_step as SO
    H, M5 = G["H"], G["H"].M5
    m2, bench = M5.m2, G["bench"]
    runner = M5.init_on(bench.snap, bench.m2mach, SO.fresh(G[img_key]))
    caps = []
    for b, frame in enumerate(fb):
        cur: dict = {}

        def rendered(r, cur=cur, b=b) -> None:
            if flip and b == FLIP_BLOCK:
                at = (m2.word(r.state, TRACK_BUFFERS) or 0) + 4 * FLIP_WORD
                m2.poke(r.state, at, (m2.word(r.state, at) or 0) ^ 1)
            cur["machine"] = tuple((m2.word(r.state, (m2.word(r.state, TRACK_BUFFERS + 4 * v) or 0) + 4 * k) or 0) & 0xFFFFFFFF
                                   for v in range(VOICES) for k in range(BLOCK))

        def at_out(r, cur=cur) -> None:
            cur["reply"] = m2.word_reg(r, "R12")
            SO.mark_tx(m2, r.state)
        runner = H.m4.unpack_call(runner, frame)
        res = H.fx.run(runner, 80_000_000, M5.fixups({RENDERED: rendered, SO.OUTPUT_CALL_SW: at_out}))
        if res[0] != "halt" or res[1].pc_sw != H.m4.UNPACK_RETURN:
            return {"halt": f"block {b}: {res[0]} {getattr(res[1], 'reason', res[1])}", "caps": caps}
        st = runner.state
        o = SO.outputs(m2, st, cur.get("reply"))
        o["machine"] = cur.get("machine")
        o["track buffers"] = tuple((m2.word(st, (m2.word(st, TRACK_BUFFERS + 4 * v) or 0) + 4 * k) or 0) & 0xFFFFFFFF
                                   for v in range(VOICES) for k in range(BLOCK))
        o["instructions"] = res[2]
        caps.append(o)
    caps[-1]["state"] = tuple((m2.word(runner.state, a) or 0) & 0xFFFFFFFF for a in range(*SO.STATE_L1, 4))
    return {"halt": None, "caps": caps}


def run_pair(fb: list[bytes]) -> tuple[dict, dict, dict]:
    """the blocks of FB on stock and the rewrite in lockstep: each stops at its next exit (G["exits"]), and the machine
    state there is compared (stockopt_exits.Pair). -> stock's run, the rewrite's (as run()), and the exits' record"""
    import sharc_stockout_step as SO
    import stockopt_exits as X
    H, M5 = G["H"], G["H"].M5
    m2, bench, fx = M5.m2, G["bench"], G["H"].fx
    runners = [M5.init_on(bench.snap, bench.m2mach, SO.fresh(G[k])) for k in ("stock", "opt")]
    pair = X.Pair(fx.UREG_CODES)
    runs: list[dict] = [{"halt": None, "caps": []}, {"halt": None, "caps": []}]
    ex: dict = {"compared": {}, "differ": {}}
    for b, frame in enumerate(fb):
        curs: list[dict] = [{}, {}]
        fixes = []
        for cur in curs:
            def rendered(r, cur=cur) -> None:
                cur["machine"] = tuple((m2.word(r.state, (m2.word(r.state, TRACK_BUFFERS + 4 * v) or 0) + 4 * k) or 0)
                                       & 0xFFFFFFFF for v in range(VOICES) for k in range(BLOCK))

            def at_out(r, cur=cur) -> None:
                cur["reply"] = m2.word_reg(r, "R12")
                SO.mark_tx(m2, r.state)
            fixes.append(M5.fixups({RENDERED: rendered, SO.OUTPUT_CALL_SW: at_out}))
        runners = [H.m4.unpack_call(r, frame) for r in runners]
        pair.start(runners[0].state, runners[1].state)
        counts, res = [0, 0], [None, None]
        while True:
            for i in (0, 1):
                res[i] = fx.run(runners[i], 80_000_000 - counts[i], fixes[i], stop_at=G["exits"])
                counts[i] += res[i][2]
            if not (res[0][0] == res[1][0] == "stop" and res[0][1] == res[1][1]):
                break
            at = res[0][1]
            ex["compared"][hex(at)] = ex["compared"].get(hex(at), 0) + 1
            for name, val in pair.compare(runners[0].state, runners[1].state).items():
                d = ex["differ"].setdefault(name, {"count": 0, "at": {}, "first": f"block {b} at {at:#x}: {short(name, val)}"})
                d["count"] += 1
                d["at"][hex(at)] = d["at"].get(hex(at), 0) + 1
        for i, (r, run_) in enumerate(zip(res, runs)):
            if r[0] != "halt" or r[1].pc_sw != H.m4.UNPACK_RETURN:
                what = f"{r[0]} {r[1]:#x}" if r[0] == "stop" else f"{r[0]} {getattr(r[1], 'reason', r[1])}"
                run_["halt"] = f"block {b}: {'stock' if i == 0 else 'rewrite'} {what} (exits out of step)"
        if runs[0]["halt"] or runs[1]["halt"]:
            return runs[0], runs[1], ex
        for i, (run_, cur) in enumerate(zip(runs, curs)):
            st = runners[i].state
            o = SO.outputs(m2, st, cur.get("reply"))
            o["machine"] = cur.get("machine")
            o["track buffers"] = tuple((m2.word(st, (m2.word(st, TRACK_BUFFERS + 4 * v) or 0) + 4 * k) or 0) & 0xFFFFFFFF
                                       for v in range(VOICES) for k in range(BLOCK))
            o["instructions"] = counts[i]
            run_["caps"].append(o)
    for run_, r in zip(runs, runners):
        run_["caps"][-1]["state"] = tuple((m2.word(r.state, a) or 0) & 0xFFFFFFFF for a in range(*SO.STATE_L1, 4))
    return runs[0], runs[1], ex


def short(name: str, val: object) -> str:
    """a difference, short: a register's two values, or memory's word addresses as runs"""
    import stockopt_exits as X
    if name.startswith("mem"):
        return f"{len(val)} words: {X.ranges(val)}"
    return f"stock {val[0]} vs {val[1]}"


OUTPUTS = ("machine", "main", "tracks A", "tracks B", "FX returns", "TDM", "records", "track buffers")


def compare(s: dict, d: dict) -> dict:
    """-> differing (output: blocks), words differing, and whether the stock run sounds"""
    diff: dict[str, list[int]] = {}
    words = 0
    for b, (x, y) in enumerate(zip(s["caps"], d["caps"])):
        for key in OUTPUTS:
            if x[key] != y[key]:
                diff.setdefault(key, []).append(b)
                words += sum(p != q for p, q in zip(x[key] or (), y[key] or ())) if x[key] and y[key] else 1
    return {"differ": diff, "words": words}


def heard(caps: list[dict]) -> int:
    """voices whose machine output is not all zero in some block"""
    def nonzero(w: int) -> bool:
        return (w & 0x7FFFFFFF) != 0
    return sum(any(any(nonzero(w) for w in c["machine"][BLOCK * v:BLOCK * (v + 1)]) for c in caps if c["machine"])
               for v in range(VOICES))


def one_case(job: tuple[str, int, int]) -> dict:
    case, machine, blocks = job
    t0 = time.perf_counter()
    fb = frames(case, machine, blocks)
    s, d, ex = run_pair(fb)
    rec = {"case": case, "machine": machine, "halts": {k: v["halt"] for k, v in (("stock", s), ("opt", d)) if v["halt"]}}
    rec["exits"] = ex
    rec["undeclared"] = sorted(n for n in ex["differ"] if n not in G["declared"])
    if not rec["halts"]:
        rec |= compare(s, d)
        rec["stock heard"] = heard(s["caps"])
        rec["instructions"] = {"stock": [c["instructions"] for c in s["caps"]], "opt": [c["instructions"] for c in d["caps"]]}
        rec["state words differing (reported)"] = sum(p != q for p, q in zip(s["caps"][-1]["state"], d["caps"][-1]["state"]))
        if case == G.get("control_case", "default"):
            fl = run("opt", fb, flip=True)
            rec["control flip"] = compare(s, fl)["differ"] if not fl["halt"] else {"halt": fl["halt"]}
            if "broken" in G:
                br = run("broken", fb)
                rec["control broken"] = compare(s, br)["differ"] if not br["halt"] else {"halt": br["halt"]}
    rec["wall_s"] = round(time.perf_counter() - t0, 1)
    print(f"   {case} ({machine}): {'HALT ' + str(rec['halts']) if rec['halts'] else ('DIFFER ' + str(rec['differ']) if rec['differ'] else 'same')}"
          f"  {rec['wall_s']} s; exits compared {sum(ex['compared'].values())}", flush=True)
    for n, v in sorted(ex["differ"].items()):
        tag = "UNDECLARED" if n in rec["undeclared"] else "declared"
        where = ", ".join(f"{k} x{c}" for k, c in sorted(v["at"].items()))
        print(f"      {tag} {n}: {v['count']} exits ({where}), first {v['first']}", flush=True)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--saving", action="append", default=[], help="a DN2_STOCKOPT name; more than one allowed (none: the "
                    "harness against itself, stock on both sides)")
    ap.add_argument("--machine", choices=sorted(MACHINES), action="append")
    ap.add_argument("--case", action="append", help="run only the cases whose name starts so")
    ap.add_argument("--blocks", type=int, default=6)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--control-case", default="default", help="the case both controls run on (default: default; a saving whose "
                    "code the default page leaves silent, e.g. FM DRUM's folder at FOLD 0, names another: random 1)")
    ap.add_argument("--exit", action="append", default=[], type=lambda x: int(x, 0),
                    help="also compare the state here (a stock address both images reach), e.g. further on, to see where a "
                         "difference ends")
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args()
    import prof_stock_hotspots as H
    import sharc_dn2_fixups as FX

    from dnfw.waverider import stockopt
    names = tuple(dict.fromkeys(a.saving))
    stockopt.chosen(",".join(names))
    bench = H.Bench(a.image, a.digikit)
    bench.undo()
    stock = H.M5.m1.dn2_section7(a.image)
    G.update(control_case=a.control_case, H=H, bench=bench, stock=bench.stock, opt=H.M5.Image(bench.dk, stockopt.stream(stock, names)))
    with_broken = tuple(n for n in names if stockopt.savings()[n].broken)
    if with_broken:
        G["broken"] = H.M5.Image(bench.dk, stockopt.stream(stock, names, broken=with_broken))
    rewrites = stockopt.patches(names)
    if inside := [hex(x) for x in a.exit if any(p.sw <= x < p.end for p in rewrites)]:
        raise SystemExit(f"--exit {', '.join(inside)}: inside a rewrite, stock never runs there")
    G["exits"] = tuple(sorted(set(stockopt.exits(names)) | set(a.exit)))
    G["declared"] = {k: f"{n}: {why}" for n in names for k, why in stockopt.savings()[n].declared.items()}
    print(f"savings {', '.join(names)}: {len(rewrites)} rewrites, {sum(len(p.new) for p in rewrites)} bytes; "
          f"{len(stockopt.spans(names))} spans; fixups {FX.INIT_REV}; "
          f"exits {', '.join(hex(x) for x in G['exits'])}", flush=True)
    for k, why in sorted(G["declared"].items()):
        print(f"   declared {k}: {why}", flush=True)
    jobs = [(c, m, a.blocks) for name in (a.machine or MACHINES) for c, m in case_list(MACHINES[name], bench.machines.get(MACHINES[name], {}))
            if not a.case or any(c.startswith(p) for p in a.case)]
    if a.jobs > 1:
        with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
            recs = pool.map(one_case, jobs, chunksize=1)
    else:
        recs = [one_case(j) for j in jobs]
    ok_cases = [r for r in recs if not r["halts"] and not r["differ"]]
    controls = [r for r in recs if r["case"] == a.control_case]
    checks = {
        "every case: both images return every block": all(not r["halts"] for r in recs),
        "every case: every output word equal, every block": len(ok_cases) == len(recs),
        "every case: the stock run sounds (a voice's machine output is nonzero)": all(r.get("stock heard", 0) > 0 for r in recs),
        "control: the flipped bit is seen": bool(controls) and all(r.get("control flip") for r in controls),
        "every case: the state at every exit is stock's, but for what the savings declare":
            all(not r.get("undeclared") for r in recs),
        "every exit is reached (some case)": all(any(r.get("exits", {}).get("compared", {}).get(hex(x)) for r in recs)
                                                 for x in G["exits"]),
    }
    if with_broken:
        checks["control: the broken variant differs from stock"] = bool(controls) and all(r.get("control broken") for r in controls)
    saved = {}
    for r in recs:
        if not r["halts"]:
            s_, o_ = r["instructions"]["stock"][2:], r["instructions"]["opt"][2:]
            saved[f"{r['machine']} {r['case']}"] = {"stock": round(sum(s_) / len(s_)), "opt": round(sum(o_) / len(o_)),
                                                    "saved": round((sum(s_) - sum(o_)) / len(s_))}
    out = {"savings": names, "checks": checks, "ok": all(checks.values()), "cases": recs, "instructions a block": saved}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out) + "\n", encoding="utf-8")
    for k, v in checks.items():
        print(f"{'PASS' if v else 'FAIL'}  {k}")
    if saved:
        least = min(saved.values(), key=lambda x: x["saved"])
        most = max(saved.values(), key=lambda x: x["saved"])
        print(f"instructions a block saved (blocks 2 on): {least['saved']} to {most['saved']} "
              f"(stock {least['stock']} -> {least['opt']} .. {most['stock']} -> {most['opt']})")
    print("STOCKOPT PROOF " + ("PASSED" if out["ok"] else "FAILED"))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
