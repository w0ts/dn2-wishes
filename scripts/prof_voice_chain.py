"""What each stage of Elektron's voice chain (sw 0x1c8ef1) costs a voice, a block: the STOCK image in the SHARC runner
(measuring only: it changes nothing in any build). docs/design/dsp-load/voice-chain.md.

    python scripts/prof_voice_chain.py --image Digitone_II_OS1.12.syx --digikit DIGIKIT_CHECKOUT --out out/chain/stages.json

Sixteen voices sound at once (the frames of scripts/sharc_voicechain_step.py), their filter types spread over the slots. Every call the
chain's body makes is a call site; everything executed from that call to its return is put down to the site (inclusive:
the helpers a stage calls count as the stage's). The rest of the chain is "body". Two cases: `plain` (bit reduction,
rate reduction and overdrive at 0) and `full` (all three up, before or after the filter by the voice).
Cost clock as docs/design/dsp-load/dsp-cost.md: cycles = instructions + 0.9 x (4 L2 + 10 DDR). The runner does not
model DMA waits, instruction fetch or cache misses: those are not in the numbers.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import prof_stock_hotspots as H

VOICES, BLOCK_CYCLES = 16, 666_667
CHAIN, CHAIN_END = 0x1C8EF1, 0x1C9C80
# call site (sw) -> (what it runs, its group). The return address is the site + 7 (checked in the hooks: a site whose
# return is never seen leaves its counts open and the run fails)
SITES: dict[int, tuple[str, str]] = {
    0x1C9151: ("filter envelope", "setup"), 0x1C9268: ("multi-mode setup", "setup"),
    0x1C929B: ("base-width setup", "setup"), 0x1C92B0: ("amp setup", "setup"),
    0x1C9733: ("equalizer setup", "setup"), 0x1C975E: ("lowpass 4 setup", "setup"),
    0x1C97B7: ("comb- setup", "setup"), 0x1C9831: ("legacy setup", "setup"), 0x1C988B: ("comb+ setup", "setup"),
    0x1C9459: ("bit reduction", "audio"), 0x1C94FD: ("DC blocker", "audio"), 0x1C959F: ("base-width", "audio"),
    0x1C9B7A: ("base-width (post)", "audio"), 0x1C95B4: ("rate reduction", "audio"),
    0x1C9B8F: ("rate reduction (post)", "audio"), 0x1C95C9: ("overdrive", "audio"),
    0x1C9935: ("overdrive (post)", "audio"), 0x1C98AF: ("multi-mode", "audio"), 0x1C9BB6: ("equalizer", "audio"),
    0x1C9BD1: ("lowpass 4", "audio"), 0x1C9BE9: ("comb", "audio"), 0x1C9C4F: ("comb (2nd site)", "audio"),
    0x1C9C08: ("legacy", "audio"), 0x1C99CC: ("amp", "audio"),
    0x1C9627: ("FM TONE render", "machine"), 0x1C95E1: ("SWARMER render", "machine"),
    0x1C95F9: ("FM DRUM render", "machine"), 0x1C9611: ("WAVETONE render", "machine"),
}
RETURN = 7
EVERY_VOICE = ("bit reduction", "DC blocker", "amp")    # called once a voice, every block
BR, SRR, OVER, BASE, WIDTH, BW_ROUTE = 95, 96, 98, 76, 77, 78
CASES = {"plain": {}, "full": {BR: 0x4000, SRR: 0x4000, OVER: 0x4000, BASE: 0x2000, WIDTH: 0x4000}}


Row = tuple[int, int, int, int]                 # instructions, L1, L2 and DDR accesses


class Calls:
    """per call: instructions and L1 / L2 / DDR accesses between a site and its return"""

    def __init__(self, prof: H.Prof) -> None:
        self.prof = prof
        self.open: tuple[int, Row] | None = None
        self.done: list[tuple[int, Row]] = []

    def _now(self) -> Row:
        l1, l2, ddr = self.prof.regions
        return self.prof.total, l1, l2, ddr

    def enter(self, site: int):
        def hook(_runner) -> None:
            if self.prof.on:                        # the blocks before --skip are not measured
                self.open = (site, self._now())
        return hook

    def leave(self, site: int):
        def hook(_runner) -> None:
            if self.open is None or self.open[0] != site:
                return                              # reached by a jump, not by this site's return
            now, before = self._now(), self.open[1]
            self.done.append((site, (now[0] - before[0], now[1] - before[1], now[2] - before[2], now[3] - before[3])))
            self.open = None
        return hook


class Totals(H.Prof):
    """H.Prof with running totals, so that a hook reads them at once"""

    def __init__(self) -> None:
        super().__init__()
        self.total, self.regions, self.in_chain = 0, [0, 0, 0], 0

    def append(self, pc: int) -> None:
        self.cur = pc
        if self.on:
            self.total += 1
            if CHAIN <= pc < CHAIN_END:
                self.in_chain += 1


class Region:
    """the memory counter's row (H.count_memory adds to prof.mem[...][region]): straight to the totals"""

    def __init__(self, prof: Totals) -> None:
        self.prof = prof

    def __getitem__(self, _key) -> list[int]:
        return self.prof.regions


def cycles(row: tuple[float, float, float, float]) -> float:
    ins, _l1, l2, ddr = row
    return ins + H.S * (4 * l2 + 10 * ddr)


def frame_fn(bench: H.Bench, case: str):
    """the frames of scripts/sharc_voicechain_step.py: 16 voices that sound (plain; full: every effect on, the routings
    spread over the voices)"""
    import sharc_voicechain_step as VC
    return VC.frames("routes" if case == "full" else "plain", bench.sound, bench.machines, 0)


def measure(bench: H.Bench, case: str, blocks: int, skip: int) -> dict:
    calls = Calls(bench.prof)
    hooks = {site: calls.enter(site) for site in SITES} | {site + RETURN: calls.leave(site) for site in SITES}
    state, whole = bench.init, []
    make = frame_fn(bench, case)
    for block in range(blocks):
        bench.prof.on = block >= skip
        before = (bench.prof.total, *bench.prof.regions)
        runner = H.m4.unpack_call(state, make(block))
        fix = H.M5.fixups(dict(hooks))
        fix.last = bench.prof
        result = H.fx.run(runner, 40_000_000, fix)
        if result[0] != "halt" or result[1].pc_sw != H.m4.UNPACK_RETURN:
            raise SystemExit(f"block {block} did not finish: {result[:1]}")
        if bench.prof.on:
            whole.append(tuple(a - b for a, b in zip((bench.prof.total, *bench.prof.regions), before, strict=True)))
        print(f"  block {block}: {result[2]} instructions", flush=True)
        state = runner
    everywhere = {s for s, (name, _g) in SITES.items() if name in EVERY_VOICE}
    for site in everywhere:
        n = sum(1 for s, _r in calls.done if s == site)
        if n != VOICES * len(whole):
            raise SystemExit(f"{SITES[site][0]}: {n} calls in {len(whole)} blocks, not {VOICES} a block")
    stages: dict[str, dict] = {}
    for site, (name, group) in SITES.items():
        rows = [r for s, r in calls.done if s == site]
        if rows:
            stages[name] = {"site": f"{site:#x}", "group": group, "calls_a_block": len(rows) / len(whole),
                            "cycles_a_call": round(statistics.mean(map(cycles, rows))),
                            "max_a_call": round(max(map(cycles, rows))),
                            "instr": round(statistics.mean(r[0] for r in rows)),
                            "L2": round(statistics.mean(r[2] for r in rows)),
                            "DDR": round(statistics.mean(r[3] for r in rows)),
                            "cycles_a_block": round(sum(map(cycles, rows)) / len(whole))}
    return {"block_cycles": round(statistics.mean(map(cycles, whole))), "stages": stages,
            "body_instr": round(bench.prof.in_chain / len(whole)), "blocks": len(whole)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", choices=sorted(CASES), action="append")
    ap.add_argument("--blocks", type=int, default=5)
    ap.add_argument("--skip", type=int, default=3)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args()
    H.Prof = Totals                                  # Bench makes its own: with the running totals
    bench = H.Bench(a.image, a.digikit)
    bench.prof.mem = Region(bench.prof)
    out = {}
    for case in a.case or list(CASES):
        print(case, flush=True)
        bench.prof.total, bench.prof.regions[:], bench.prof.in_chain = 0, [0, 0, 0], 0
        out[case] = measure(bench, case, a.blocks, a.skip)
        for name, r in sorted(out[case]["stages"].items(), key=lambda kv: -kv[1]["cycles_a_block"]):
            print(f"   {name:22s} {r['calls_a_block']:5.1f} calls  {r['cycles_a_call']:6d} cycles "
                  f"({r['instr']} instr, {r['L2']} L2, {r['DDR']} DDR)  {r['cycles_a_block']:7d} a block")
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
