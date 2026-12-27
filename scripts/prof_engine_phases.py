"""Where the DSP's block goes with 16 voices, in THIS tree's ordinary build and in stock 1.12: instructions and memory accesses a
block by phase (measuring only). docs/design/dsp-load/voice-chain.md section 20.

    python scripts/prof_engine_phases.py --image Digitone_II_OS1.12.syx --digikit DIGIKIT_CHECKOUT --out out/chain/phases.json

A phase starts at each of MARKS (the engine's own order; an address of the stock code, so both images have it, but for the hooks of
ours marked so). `pcs`: how often each address ran, by phase; `two`: instructions run in dual-data mode. Blocks from --skip on are counted. The runner counts
instructions; est = instructions + 0.9 x (4 L2 + 10 DDR) as docs/design/dsp-load/dsp-cost.md: no stalls, no instruction fetch.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

# the start of each phase, by the address that runs first there
MARKS = {0x1C3044: "dispatch: settings", 0x1C9448: "our machines (PERC, samples)", 0x1C944C: "chain",
         0x1C99B2: "hook: inserts, FILTER 2", 0x1C99B8: "amp, volume, fade, pan", 0x1C9B33: "dispatch: the rest",
         0x1C3054: "sends and the FX", 0x1C305D: "routing", 0x1C307B: "output, Overbridge"}
RENDER, SETTINGS = "stock machines' render", "dispatch: settings"
RENDERS = (0x1C9627, 0x1C95E1, 0x1C95F9, 0x1C9611)     # the calls of the four stock machines (prof_voice_chain.SITES); back 7 later
FIRST = "unpack"
PEYEN = 1 << 21
CASES = {"FM TONE": 0, "WAVETONE": 1, "FM DRUM": 2, "SWARMER": 3, "mixed, sends up": None}
SENDS = (88, 86, 87)


def frames(case: str, sound, machines):
    import random

    import sharc_stockout_step as SO
    import sharc_voicechain_step as V

    from dnfw.waverider import frame as FR
    rnd = random.Random(5)
    pages = [{i: rnd.randrange(0, 0x7F01) for i in SO.INDICES} for _ in range(16)]

    def frame(b: int) -> bytes:
        f = FR.Frame()
        for o in SO.FX_TYPE_OFFSETS:
            f.put(o, 0x1000)
        for t in range(16):
            typ = CASES[case] if CASES[case] is not None else 1 + t % 3
            f.header(FR.MACHINE, t, typ)
            f.header(FR.FILTER, t, 0)
            f.header(FR.NOTE, t, (40 + 2 * t) << 8)
            f.header(FR.LEVEL, t, 0x6400)
            f.sound(t, {**machines.get(typ, {}), **pages[t], **V.AMP_OPEN, **dict.fromkeys(V.EFFECTS, 0), V.FREQ: 0x5000,
                        **dict.fromkeys(SENDS, 0x6000 if CASES[case] is None else 0)})
            if b in (1, 3):
                f.trigger(t)
        return f.to_bytes()
    return frame


def run(job: tuple) -> dict:
    image, digikit, case, which, blocks, skip = job
    import prof_stock_hotspots as H

    from dnfw.waverider import dsp
    b = H.Bench(image, digikit)
    img = b.stock if which == "stock" else H.M5.Image(b.dk, dsp.section7(b.stock.stream))
    st, prof, make, n = H.M5.init_on(b.snap, b.m2mach, img, warm=which == "build"), b.prof, frames(case, b.sound, b.machines), 0

    two: dict[str, int] = {}                    # instructions run with the second computation unit on (MODE1's PEYEN)

    class Last:
        def append(self, pc: int) -> None:
            prof.append(pc)
            if prof.on and int(H.M5.m2.word_reg(st, "MODE1") or 0) & PEYEN:
                two[prof.phase] = two.get(prof.phase, 0) + 1

    def mark(name: str):
        def hook(_r) -> None:
            prof.phase = name
        return hook
    hooks = {at: mark(name) for at, name in MARKS.items()}
    hooks |= {at: mark(RENDER) for at in RENDERS} | {at + 7: mark(SETTINGS) for at in RENDERS}
    for k in range(blocks):
        prof.on, prof.phase = k >= skip, FIRST
        st = H.m4.unpack_call(st, make(k))
        fix = H.M5.fixups(hooks)
        fix.last = Last()
        res = H.fx.run(st, 60_000_000, fix)
        if res[0] != "halt" or res[1].pc_sw != H.m4.UNPACK_RETURN:
            raise SystemExit(f"{case}, {which}, block {k}: {res[0]} {getattr(res[1], 'reason', res[1])}")
        n += prof.on
    m2 = H.M5.m2
    heard = sum(any((m2.word(st.state, (m2.word(st.state, 0x254A60 + 4 * v) or 0) + 4 * i) or 0) & 0x7FFFFFFF for i in range(32)) for v in range(16))
    rows: dict[str, list[float]] = {}
    pcs: dict[str, dict[str, float]] = {}
    for (ph, pc), c in prof.instr.items():
        rows.setdefault(ph, [0.0] * 4)[0] += c / n
        pcs.setdefault(ph, {})[f"{pc:#x}"] = c / n
    for (ph, _pc), mem in prof.mem.items():
        for g in range(3):
            rows.setdefault(ph, [0.0] * 4)[1 + g] += mem[g] / n
    return {"case": case, "which": which, "heard": heard, "phases": {k: [round(x) for x in v] for k, v in rows.items()}, "pcs": pcs,
            "two": {k: round(v / n) for k, v in two.items()}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", choices=sorted(CASES), action="append")
    ap.add_argument("--blocks", type=int, default=6)
    ap.add_argument("--skip", type=int, default=4)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args()
    jobs = [(a.image, a.digikit, c, w, a.blocks, a.skip) for c in a.case or CASES for w in ("build", "stock")]
    out = []
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(run, jobs):
            out.append(r)
            print(f"== {r['case']}, {r['which']}: {r['heard']} voices heard at the block's end, {sum(v[0] for v in r['phases'].values())} instructions", flush=True)
            for ph in (FIRST, SETTINGS, RENDER, *list(MARKS.values())[1:]):
                if ph in r["phases"]:
                    i, l1, l2, dd = r["phases"][ph]
                    print(f"   {ph:36s} {i:8d} instr  {l1:7d} L1 {l2:6d} L2 {dd:6d} DDR  est {round(i + 0.9 * (4 * l2 + 10 * dd)):8d}  two at once {100 * r['two'].get(ph, 0) // i:3d} %")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
