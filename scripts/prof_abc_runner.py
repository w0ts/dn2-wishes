"""2026-12-26 (abcfast, measuring only): FX 1/3's swaps and the stages they replace, both counted the same way: real
blocks of the DSP code in the SHARC runner, every instruction and every data access, on the kit load check's scale
(instructions + 4 L2 + 10 DDR, docs/design/dsp-load/dsp-cost.md).

    python scripts/prof_abc_runner.py --image STOCK.syx --digikit DIR --which build|stock --cases LIST --out FILE

16 voices sounding (WAVETONE, FM DRUM, SWARMER: FM TONE renders silence in the runner), the six filter types spread
over them, notes on blocks 1 and 3, every voice slot on track 0 (the slot map), as one track playing 16 voices.

Cases (--cases, comma separated; "all" = every one):
- bare: BR, SRR, OVER at 0, no swap.
- br, srr, over, srr_post, over_post: that stage at 127 (0x7F00) on every voice, before the filter or after it (_post).
- INS:<TYPE>: INSERT 1 of track 0 (instance 0), MIX and every knob at 127 (the bus types FDN8 XDLY too).
- <TYPE>@<amount>[:<slot>]: the swap TYPE in FX 1/3 slot A (0), B (1) or C (2) of track 0 at AMOUNT (0..127), the record
  ins.c swap_fields sends (scripts/abc_swap_model.py swap_record on claude/abccost); stock's cells at 0, as fxs_frame holds them.

Every instruction is put in a bucket by where it runs:
- build: "vc:<stage>" our voice chain (csrc/waverider/sharc/voicechain.asm), its stages found by generating the chain
  again with a mark before each stage (dnfw.voicechain.pairs), the instruction count checked against the committed
  object; a call out of the chain (stock's C) counts to the stage that made it. "ins:<label>" the inserts' pass
  (dsp.INS_SW to dsp.PING_SW) in inserts.asm, "unit:<name>" a genie's unit (dnfw.waverider.loader.preloaded places),
  "ins-call:<bucket>" another place the pass calls. Everything else "rest".
- stock: "stock:<stage>" each call of Elektron's stage from its site to its return (prof_voice_chain.SITES), "rest".
Voice buffers' DDR accesses (the runner keeps them in DDR; trackbuf.asm puts them in L1 on the DN2) are counted apart
("tb"), so each figure is given on the table's scale and on the unit's (tb accesses as L1).
"""

from __future__ import annotations

import argparse
import bisect
import collections
import json
import pathlib
import re
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import prof_stock_hotspots as H  # noqa: E402
import prof_voice_chain as P  # noqa: E402

from dnfw.inserts import design as D  # noqa: E402
from dnfw.waverider import dsp  # noqa: E402

FRAME = 666_667
VALUE = 0x7F00
BR_I, SRR_I, OVER_I, BASE_I, WIDTH_I = 95, 96, 98, 76, 77
BW_ROUTE_I, SRR_ROUTE_I, OVER_ROUTE_I = 78, 97, 99
SLOTMAP = 0xA5A
STAGE_FUNCS = ("_bits", "_over", "_dc", "_rate", "_bw", "_filter", "_deal", "_begin", "_frame")
MARK = "//@@"


def swap_record(typ: int, amount: int) -> list[int]:
    """ins.c swap_fields for a swap of TYP at AMOUNT (0..127): f0 (FUZZ / TAPE with AUTO), MIX (127, 0 at amount 0
    but FILT), K1 the amount, K2..K6 swap_knob's (DEFAULT with AUTO on and LEV at unity; RECT FLNG FILT their lamp's)"""
    k = {D.FUZZ: [90, 0, 30, 0, 127], D.TAPE: [30, 20, 25, 50, 10], D.FOLD: [64, 0, 100, 127, 127],
         D.HARM: [70, 64, 80, 127, 127], D.SUB: [85, 59, 0, 127, 0], D.DIST: [90, 20, 64, 64, 127],
         D.GATER: [64, 64, 20, 0, 0], D.RING: [0, 0, 127, 0, 0], D.RECT: [19, 90, 64, 64, 127],
         D.FLNG: [127, 45, 64, 0, 0], D.FILT: [36, 0, 0, 0, 0]}[typ]
    f0 = D.field0_of(typ) | (D.FZ_AUTO_BIT if typ in (D.FUZZ, D.TAPE) else 0)
    mix = 127 if amount or typ == D.FILT else 0
    return [f0, mix, amount, *k]


class Case:
    def __init__(self, name: str) -> None:
        self.name = name
        self.values = {BR_I: 0, SRR_I: 0, OVER_I: 0}
        self.route = {SRR_ROUTE_I: 0, OVER_ROUTE_I: 0, BW_ROUTE_I: 0}
        self.swap: tuple[int, int, int] | None = None
        self.ins: int | None = None
        stage = {"br": BR_I, "srr": SRR_I, "over": OVER_I}
        if name == "bare":
            return
        base = name.removesuffix("_post")
        if base in stage:
            self.values[stage[base]] = VALUE
            if name.endswith("_post"):
                self.route[{"srr": SRR_ROUTE_I, "over": OVER_ROUTE_I}[base]] = 0x100
            return
        m = re.fullmatch(r"INS:([A-Z0-9]+)", name)
        if m:                                   # INSERT 1 of track 0, instance 0, MIX and every knob at 127
            self.ins = D.NAMES.index(m.group(1))
            return
        m = re.fullmatch(r"([A-Z]+)@(\d+)(?::(\d))?", name)
        if not m:
            raise SystemExit(f"unknown case {name}")
        typ = D.NAMES.index(m.group(1))
        self.swap = (typ, int(m.group(2)), int(m.group(3) or 0))

    def records(self) -> bytes:
        recs = bytearray(8 * D.RECORDS)
        if self.swap:
            typ, amount, slot = self.swap
            r = D.rec(0, 1 + slot)
            recs[8 * r:8 * r + 8] = bytes(swap_record(typ, amount))
        if self.ins is not None:
            r = D.rec(0, 0)
            recs[8 * r:8 * r + 8] = bytes([D.field0_of(self.ins), 127, 127, 127, 127, 127, 127, 127])
        return bytes(recs)


SWAPS = ("DIST", "FILT", "FLNG", "FOLD", "FUZZ", "GATER", "HARM", "RECT", "RING", "SUB", "TAPE")
ALL = ["bare", "br", "srr", "over", "srr_post", "over_post"] + [f"{t}@{a}" for t in SWAPS for a in (0, 64, 127)]


def frames(case: Case, sound, machines):
    import random

    import sharc_stockout_step as SO
    import sharc_voicechain_step as VC

    from dnfw.waverider import frame as FR
    rnd = random.Random(5)
    pages = [{i: rnd.randrange(0, 0x7F01) for i in SO.INDICES} for _ in range(P.VOICES)]

    def frame(b: int) -> bytes:
        f = FR.Frame()
        for o in SO.FX_TYPE_OFFSETS:
            f.put(o, 0x1000)
        for t in range(P.VOICES):
            f.header(FR.MACHINE, t, 1 + t % 3)
            f.header(FR.FILTER, t, (t + t // 6) % len(FR.FILTER_NAMES))
            f.header(FR.NOTE, t, (40 + 2 * t) << 8)
            f.header(FR.LEVEL, t, 0x6400)
            f.sound(t, {**machines.get(1 + t % 3, {}), **pages[t], **VC.AMP_OPEN, **dict.fromkeys(VC.EFFECTS, 0),
                        VC.FREQ: 0x5000, BASE_I: 0x2000, WIDTH_I: 0x4000, **case.values, **case.route})
            f.put(SLOTMAP + 2 * t, 0)
            if b in (1, 3):
                f.trigger(t)
        return f.to_bytes()
    return frame


# ---- where an instruction is ----------------------------------------------------------------------------------------

def _instr_lines(text: str) -> list[tuple[int, str | None]]:
    """(instruction index, the mark before it) by loader._label_sw's rule (a line that is not blank, a directive or a label)"""
    out, k, mark = [], 0, None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(MARK):
            mark = s[len(MARK):].strip()
            continue
        t = s.split("//", 1)[0].strip()
        if not t or t.startswith(".") or t.endswith(":"):
            continue
        out.append((k, mark))
        k += 1
    return out


def chain_map() -> tuple[int, int, list[int], list[str]]:
    """our voice chain: (first sw, end sw, each instruction's sw, its stage), the stages from a second generation of the
    program with a mark before and after each stage function of dnfw.voicechain.pairs"""
    from dnfw.voicechain import driver, live, pairs
    stack: list[str] = []
    saved = {}
    for name in STAGE_FUNCS:
        fn = getattr(pairs, name)
        saved[name] = fn

        def wrap(p, *a, _fn=fn, _name=name, **k):
            stack.append(_name.lstrip("_"))
            p.lines.append(f"{MARK} {'/'.join(stack)}")
            try:
                return _fn(p, *a, **k)
            finally:
                stack.pop()
                p.lines.append(f"{MARK} {'/'.join(stack) or 'glue'}")
        setattr(pairs, name, wrap)
    try:
        text = driver.program(live.LANES, live.right(), pan=True)
    finally:
        for name, fn in saved.items():
            setattr(pairs, name, fn)
    marks = _instr_lines(text)
    sharc = ROOT / "csrc/waverider/sharc"
    spec = json.loads((sharc / "voicechain.json").read_text(encoding="utf-8"))
    committed = _instr_lines((sharc / "voicechain.asm").read_text(encoding="utf-8"))
    offs = spec["instruction_offsets"]
    if not (len(marks) == len(committed) == len(offs)):
        raise SystemExit(f"the chain generated again has {len(marks)} instructions, the committed {len(committed)} / {len(offs)}")
    code = json.loads((ROOT / "src/dnfw/waverider/sharc_code.json").read_text(encoding="utf-8"))["voicechain"]
    sw0 = int(code["load_sw"], 0) if isinstance(code["load_sw"], str) else code["load_sw"]
    sws = [sw0 + o // 2 for o in offs]
    end = sw0 + len(spec["object_parcels_be"]) // 4
    return sw0, end, sws, [(m or "entry").split("/")[0] for _, m in marks]     # a stage inside another: the outer one's


def inserts_map() -> tuple[list[int], list[str]]:
    from dnfw.waverider import loader as LD
    labs = LD._label_sw("inserts", dsp.INS_SW)
    items = sorted((sw, re.sub(r"_\d+$", "", lab)) for lab, sw in labs.items())
    return [s for s, _ in items], [n for _, n in items]


def units_map() -> list[tuple[int, int, str]]:
    from dnfw.waverider import loader as LD
    out = []
    for k, place in LD.preload_places().items():
        n = LD.unit_record(k)[3]
        sw = 0xB80000 + (place - 0x20000000) // 2
        out.append((sw, sw + 2 * n, LD.all_units()[k]))
    return sorted(out)


# ---- the counter ------------------------------------------------------------------------------------------------------

class Where:
    def __init__(self, which: str) -> None:
        self.which = which
        self.cache: dict[int, str | None] = {}
        if which == "build":
            self.c0, self.c1, sws, stages = chain_map()
            self.chain = dict(zip(sws, stages))
            self.ins_sw, self.ins_lab = inserts_map()
            self.ins_end = dsp.INS_SW + 0x4000
            self.units = units_map()
            self.unit_lo = [u[0] for u in self.units]

    def of(self, pc: int, in_pass: bool) -> str | None:
        """the bucket of PC, or None: not a place of its own (a call, counted to its caller)"""
        key = pc << 1 | in_pass
        b = self.cache.get(key, "?")
        if b != "?":
            return b
        b = None
        if self.which == "build":
            if self.c0 <= pc < self.c1:
                b = "vc:" + self.chain.get(pc, "?")
            else:
                i = bisect.bisect_right(self.unit_lo, pc) - 1
                if i >= 0 and pc < self.units[i][1]:      # a unit in or out of the pass (the post pass's: CHOR, JUNO, WIDE)
                    b = "unit:" + self.units[i][2]
                elif dsp.POST_SW <= pc < dsp.POST_SW + 0x800:
                    b = "ip"                               # inspost.asm (inside stock's FX-sends call)
                elif in_pass and self.ins_sw[0] <= pc < self.ins_end:
                    j = bisect.bisect_right(self.ins_sw, pc) - 1
                    b = "ins:" + self.ins_lab[max(j, 0)]
        self.cache[key] = b
        return b


class Prof(H.Prof):
    """Fixups.last: every pc before its step. Buckets: [instructions, L1, L2, DDR, tb]; per pc counts inside the pass"""

    def __init__(self) -> None:
        super().__init__()
        self.where: Where | None = None
        self.bucket = "rest"
        self.home = "rest"           # the bucket a call out of a place of ours counts to
        self.in_pass = False
        self.in_chain = False
        self.stock_open: str | None = None
        self.b: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
        self.pcs: collections.Counter = collections.Counter()
        self.tb = (0, 0)

    def append(self, pc: int) -> None:
        self.cur = pc
        if not self.on:
            return
        if self.stock_open is not None:
            bk = self.stock_open
        elif self.in_pass or self.in_chain:
            bk = self.where.of(pc, self.in_pass)
            if bk is None:
                bk = ("ins-call:" if self.in_pass else "vc-call:") + self.home.split(":", 1)[1]
            else:
                self.home = bk
        else:
            bk = self.where.of(pc, False) or "rest"     # the post pass and its units (in stock's FX-sends call)
        self.bucket = bk
        self.b[bk][0] += 1
        if self.in_pass or bk != "rest":
            self.pcs[(bk, pc)] += 1


def count_memory(prof: Prof):
    conc = sys.modules["sharc_core.memory"]._concrete_address
    orig_r, orig_w = H.fx._dm_read, H.fx._dm_write

    def note(address):
        if prof.on:
            a = conc(address)
            if a is None:
                return
            row = prof.b[prof.bucket]
            if a >= 0x80000000:
                row[3] += 1
                if prof.tb[0] <= a < prof.tb[1]:
                    row[4] += 1
            else:
                row[2 if 0x20000000 <= a < 0x20200000 else 1] += 1

    def rd(state, address, width, *a, **k):
        note(address)
        return orig_r(state, address, width, *a, **k)

    def wr(state, address, width, value):
        note(address)
        return orig_w(state, address, width, value)
    patched = []
    for m in list(sys.modules.values()):
        for name, new, o in (("_dm_read", rd, orig_r), ("_dm_write", wr, orig_w)):
            if getattr(m, name, None) is o:
                patched.append((m, name, o))
                setattr(m, name, new)

    def undo():
        for m, name, o in patched:
            setattr(m, name, o)
    return undo


def scale(row, unit: bool) -> float:
    ins, _l1, l2, ddr, tb = row
    return ins + 4 * l2 + 10 * (ddr - tb if unit else ddr)


# ---- a case -----------------------------------------------------------------------------------------------------------

def post_static(r, sites: list[int], back: int = 0x600) -> dict:
    """(2026-12-26, abcfast: may the post pass run a DO loop?) for each SITE (the engine's CJUMP to the post pass, and the
    return addresses on the PC stack there): stock's instructions from BACK words before it, decoded by the runner, the
    hardware loops (Type 12/13) among them with their spans, and whether one spans the site; the scan starts after the
    last RTS before the site (the function's start)"""
    out = {}
    for site in sites:
        pc, insns = site - back, []
        while pc <= site:
            try:
                insn = r._decode(pc)
            except Exception as e:              # (data between functions)
                insns.append((pc, f"?{type(e).__name__}", None))
                pc += 1
                continue
            end = None
            if insn.type_name.startswith(("12", "13")):
                f = insn.fields
                rel = (f.get("reladdr[22:16]", 0) << 16) | f.get("reladdr[15:0]", f.get("reladdr", 0))
                end = pc + (rel - (1 << 23) if rel & (1 << 22) else rel)
            insns.append((pc, insn.type_name, end))
            pc += max(1, (insn.length_bytes or 6) // 2)
        rts = [k for k, (a, t, _e) in enumerate(insns) if t.startswith("11") and a < site]
        body = insns[rts[-1] + 1:] if rts else insns
        loops = [(hex(a), t, hex(e)) for a, t, e in body if e is not None]
        out[hex(site)] = {"from": hex(body[0][0]) if body else None, "loops": loops,
                          "spans_site": any(int(a, 16) <= site <= int(e, 16) for a, _t, e in loops)}
    return out


def hooks_for(prof: Prof, which: str) -> dict:
    def on(attr, value):
        def h(_r):
            setattr(prof, attr, value)
        return h
    if which == "build":
        from dnfw.voicechain import design as VD, live
        vc_entry = json.loads(live.JSON.read_text(encoding="utf-8"))["labels"]["wr_vc"]
        prof.post_entry = collections.Counter()

        def at_post(r):                          # (2026-12-26, abcfast) the sequencer's stacks where the post pass starts
            st = r.state
            prof.post_entry[(len(st.loops), len(st.call_stack))] += 1
            if not getattr(prof, "post_static", None):
                prof.post_static = post_static(r, [dsp.SENDS_SITE_SW] + [int(x) for x in st.call_stack])
        return {dsp.INS_SW: on("in_pass", True), dsp.PING_SW: on("in_pass", False),
                vc_entry: on("in_chain", True), VD.GIVE_SW: on("in_chain", False), dsp.POST_SW: at_post}
    calls = collections.Counter()
    prof.calls = calls

    def enter(name):
        def h(_r):
            if prof.on and prof.stock_open is None:
                prof.stock_open = "stock:" + name
                calls[name] += 1
        return h

    def leave(name):
        def h(_r):
            if prof.stock_open == "stock:" + name:
                prof.stock_open = None
        return h
    want = {s: n for s, (n, g) in P.SITES.items() if g == "audio"}
    return {s: enter(n) for s, n in want.items()} | {s + P.RETURN: leave(n) for s, n in want.items()}


def run_case(bench, prof: Prof, case: Case, which: str, blocks: int, skip: int) -> dict:
    m2 = H.M5.m2
    frame = frames(case, bench.sound, bench.machines)
    prof.b.clear()
    prof.pcs.clear()
    hooks = hooks_for(prof, which)
    state, per_block, t0 = bench.init, [], time.perf_counter()
    for block in range(blocks):
        prof.on = block >= skip
        prof.in_pass = prof.in_chain = False
        prof.stock_open = None
        if which == "build":
            for at, ws in D.areas(case.records(), 1 + block):
                for k, w in enumerate(ws):
                    m2.poke(state.state, at + 4 * k, w)
        before = {k: list(v) for k, v in prof.b.items()}
        runner = H.m4.unpack_call(state, frame(block))
        if prof.tb == (0, 0):
            ptr = [m2.word(runner.state, D.BUFFERS + 4 * t) or 0 for t in range(16)]
            prof.tb = (min(ptr), max(ptr) + 128)
        fix = H.M5.fixups(dict(hooks))
        fix.last = prof
        result = H.fx.run(runner, 60_000_000, fix)
        if result[0] != "halt" or result[1].pc_sw != H.m4.UNPACK_RETURN:
            raise SystemExit(f"{case.name}: block {block} did not finish: {result[:2]}")
        if prof.on:
            per_block.append({k: [a - b for a, b in zip(v, before.get(k, [0] * 5))] for k, v in prof.b.items()})
        state = runner
    n = len(per_block)
    buckets = {}
    for k in sorted(prof.b):
        row = [x / n for x in prof.b[k]]
        buckets[k] = {"instr": round(row[0], 1), "L1": round(row[1], 1), "L2": round(row[2], 1), "DDR": round(row[3], 1),
                      "tb": round(row[4], 1), "table": round(scale(row, False), 1), "unit": round(scale(row, True), 1)}
    whole = [[sum(b[k][i] for k in b) for i in range(5)] for b in per_block]
    out = {"case": case.name, "blocks": n, "wall_s": round(time.perf_counter() - t0, 1), "tb": [hex(x) for x in prof.tb],
           "block": {"instr": statistics.mean(r[0] for r in whole), "table": statistics.mean(scale(r, False) for r in whole),
                     "unit": statistics.mean(scale(r, True) for r in whole),
                     "max_table": max(scale(r, False) for r in whole)},
           "buckets": buckets}
    if which == "build":    # voicechain.asm's "the stereo voices" word (DM 0x301c80), as the last block left it
        out["stereo_mask"] = hex(m2.word(state.state, 0x301C80) or 0)
    if which == "stock":
        out["calls_a_block"] = {k: v / n for k, v in prof.calls.items()}
    if which == "build" and getattr(prof, "post_entry", None):
        out["post_entry_loops_calls"] = {f"loops {k[0]} pc-stack {k[1]}": v for k, v in prof.post_entry.items()}
        out["post_static"] = getattr(prof, "post_static", None)
    if which == "build" and prof.pcs:
        hot = collections.defaultdict(lambda: [0, 0])     # bucket -> [instructions run >= 16 x 32 a block (a loop), the rest]
        for (bk, _pc), c in prof.pcs.items():
            hot[bk][0 if c / n >= 16 * 32 * 0.9 else 1] += c / n
        out["pass_loop_split"] = {k: {"per_sample_loop": round(v[0], 1), "setup": round(v[1], 1)} for k, v in hot.items()}
        top = sorted(((c / n, bk, pc) for (bk, pc), c in prof.pcs.items()), reverse=True)[:60]
        out["pass_voice_runs"] = round(top[0][0] / 32, 2)      # the hottest instruction's runs / 32: the voice sides run
        out["pass_top_pcs"] = [[hex(pc), bk, round(c, 1)] for c, bk, pc in top]
        out["pass_pcs"] = {hex(pc): round(c / n, 2) for (bk, pc), c in sorted(prof.pcs.items(), key=lambda kv: kv[0][1])
                           if bk.startswith(("ins:", "unit:", "ip"))}   # every pc of inserts.asm, inspost.asm and the units
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--which", choices=("stock", "build"), required=True)
    ap.add_argument("--cases", default="all")
    ap.add_argument("--blocks", type=int, default=6)
    ap.add_argument("--skip", type=int, default=3)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--map-only", action="store_true", help="check the chain's stage map and stop")
    a = ap.parse_args()
    if a.map_only:
        _c0, _c1, _sws, stages = chain_map()
        print(collections.Counter(stages))
        return
    H.Prof = Prof
    H.count_memory = count_memory
    bench = H.Bench(a.image, a.digikit)
    prof = bench.prof
    prof.where = Where(a.which)
    if a.which == "build":
        from dnfw.waverider import loader as LD
        stream = dsp.section7(bench.stock.stream)
        if LD.ENABLED and LD.INS_UNITS:
            stream = LD.preloaded(stream)
        bench.stock = H.M5.Image(bench.dk, stream)
        bench.init = H.M5.init_on(bench.snap, bench.m2mach, bench.stock, warm=True)
    cases = ALL if a.cases == "all" else a.cases.split(",")
    out = {"which": a.which, "section7_sha256": bench.stock.sha, "runs": []}
    for name in cases:
        r = run_case(bench, prof, Case(name), a.which, a.blocks, a.skip)
        out["runs"].append(r)
        top = {k: v["table"] for k, v in r["buckets"].items() if k != "rest"}
        print(f"{name:12s} block {r['block']['table']:.0f} (unit {r['block']['unit']:.0f}) {r['wall_s']} s  {top}", flush=True)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
