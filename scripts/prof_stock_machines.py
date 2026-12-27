"""What each function of Elektron's machines costs, 16 voices of one machine a block: the STOCK image in the SHARC runner (measuring
only). docs/research/sharc/stock-machines.md.

    python scripts/prof_stock_machines.py --image Digitone_II_OS1.12.syx --digikit DIGIKIT_CHECKOUT --out out/stock/machines.json

Needs the runner's corrections G20 to G23, which every run has (G21 and G22 are the two of stock-machines.md section 1, G23 the
master tuning), and the post-init snapshot in out/waverider. The frame carries the master tuning (MASTER_TUNE, 440.0 Hz): without it every
oscillator pitch is 0 Hz, and FM TONE and FM DRUM are silent.
An instruction is put down to the function whose address range holds it (exclusive), a data access to the instruction that
makes it. A store is "dead" when the same address is written again before anything has read it, "same" when it stores the value that was
there. Counted: the machine's render calls and its settings calls, not the rest of the dispatch. The runner counts instructions,
not cycles.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import pathlib
import random
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

MASTER_TUNE, TUNE_440 = 0xA58, 4400             # the frame's word: tenths of a hertz (stock-machines.md, section 1)
VOICES = 16
PEYEN = 1 << 21
RETURN = 7                                      # a call site's return is 7 short words on
MACHINES = {"FM TONE": 0, "WAVETONE": 1, "FM DRUM": 2, "SWARMER": 3}
# the dispatch's call sites (sw 0x1c8ef1), by machine: what it calls every block for a voice, and at a note's start
RENDER = {0x1C9627: 0, 0x1C9634: 0, 0x1C9611: 1, 0x1C95F9: 2, 0x1C95E1: 3}
SETTINGS = {0x1C90BA: 0, 0x1C91D2: 0, 0x1C91E6: 1, 0x1C91F7: 1, 0x1C9201: 1, 0x1C9213: 2, 0x1C9225: 2, 0x1C9237: 3, 0x1C9249: 3}
RENDERED = 0x1C9448                             # every machine has rendered: the track buffers are their raw output
TRACK_BUFFERS = 0x254A60
# (start, end, name) of the functions on the machines' call trees; end is exclusive
FUNCTIONS = (
    (0x1C06BA, 0x1C070A, "divide (float)"),
    (0x1C07CC, 0x1C07E4, "round (float)"),
    (0x1C0C76, 0x1C0DF6, "power (float)"),
    (0x1C0DF6, 0x1C0E32, "random number (64-bit)"),
    (0x1C3554, 0x1C355F, "wave operator: set the input buffers"),
    (0x1C35A7, 0x1C36ED, "FM operator, self-feedback, harmonics"),
    (0x1C36ED, 0x1C37B4, "FM operator, self-feedback"),
    (0x1C37B4, 0x1C3911, "FM operator, 2 inputs, harmonics"),
    (0x1C3911, 0x1C3A0F, "FM operator, 2 inputs"),
    (0x1C3A0F, 0x1C3B2E, "wave operator, self-feedback"),
    (0x1C3B2E, 0x1C3C43, "wave operator, 1 input"),
    (0x1C3C43, 0x1C3DAF, "wave operator (third form)"),
    (0x1C3DAF, 0x1C3EE7, "swarm oscillator, 1 input"),
    (0x1C3EE7, 0x1C4012, "swarm main oscillator"),
    (0x1C4012, 0x1C413E, "wave operator, 2 inputs"),
    (0x1C413E, 0x1C41CB, "wavetable oscillator: helpers"),
    (0x1C41CB, 0x1C43CA, "wavetable oscillator settings"),
    (0x1C43CA, 0x1C44AE, "wavetable oscillator 2"),
    (0x1C44AE, 0x1C45BF, "wavetable oscillator 1"),
    (0x1C45BF, 0x1C4AAC, "wavetable oscillator: note start"),
    (0x1C4AAC, 0x1C4B54, "choose a wave table"),
    (0x1C4B54, 0x1C4BA0, "noise, sparse"),
    (0x1C4BA0, 0x1C4BE1, "noise: one number"),
    (0x1C4BE1, 0x1C4E16, "noise, pitched"),
    (0x1C4E5C, 0x1C4E78, "FM TONE note start"),
    (0x1C4F04, 0x1C54C7, "FM TONE settings"),
    (0x1C54C7, 0x1C6664, "FM TONE render"),
    (0x1C6757, 0x1C694A, "WAVETONE settings: helpers"),
    (0x1C694A, 0x1C6C13, "WAVETONE settings"),
    (0x1C6C13, 0x1C6D4A, "WAVETONE note start"),
    (0x1C6D4A, 0x1C705B, "WAVETONE render"),
    (0x1C705B, 0x1C731A, "FM DRUM note start"),
    (0x1C731A, 0x1C778B, "FM DRUM settings"),
    (0x1C778B, 0x1C8110, "FM DRUM render"),
    (0x1C8110, 0x1C8120, "transient sample: address"),
    (0x1C82C0, 0x1C8560, "SWARMER settings"),
    (0x1C8560, 0x1C85AD, "SWARMER note start"),
    (0x1C85AD, 0x1C87D4, "SWARMER render"),
    (0x1C87D4, 0x1C8832, "wave folder settings"),
    (0x1C8832, 0x1C8AA4, "wave folder"),
    (0x1C8AA4, 0x1C8AC4, "wave folder note start"),
    (0xB8028C, 0xB80345, "amp envelope settings"),
    (0xB80345, 0xB80546, "amp envelope"),
    (0xB8135A, 0xB81368, "base-width filter clear"),
    (0xB81368, 0xB813E8, "base-width filter"),
    (0xB813E8, 0xB81439, "base-width filter settings"),
    (0xB82728, 0xB827D8, "halve the rate (half-band)"),
    (0xB827D8, 0xB8286B, "halve the rate, fixed point: clear"),
    (0xB8286B, 0xB82958, "halve the rate, fixed point"),
    (0xB8B526, 0xB8B538, "power: helper"),
)


def named(pc: int, starts: list[int]) -> str:
    i = bisect.bisect_right(starts, pc) - 1
    if i >= 0 and FUNCTIONS[i][0] <= pc < FUNCTIONS[i][1]:
        return FUNCTIONS[i][2]
    return f"{pc:#x}"


class Count:
    """stands in for Fixups.last: every pc before its step; data accesses by region and direction"""

    def __init__(self) -> None:
        self.on, self.part, self.cur, self.state = False, None, 0, None
        self.instr: collections.Counter = collections.Counter()
        self.two: collections.Counter = collections.Counter()
        self.mem: collections.Counter = collections.Counter()       # (part, pc, "L1 read" ...)
        self.dead: collections.Counter = collections.Counter()      # (part, pc of the store never read)
        self.same: collections.Counter = collections.Counter()      # (part, pc of a store that changes nothing)
        self.unread: dict[int, tuple] = {}                          # address -> (part, pc) of its last store, not read yet
        self.held: dict[int, object] = {}                           # address -> the value of its last store
        self.pages: collections.Counter = collections.Counter()     # (part, pc, address >> 8)

    def append(self, pc: int) -> None:
        self.cur = pc
        if self.on and self.part:
            self.instr[self.part, pc] += 1

    def stored(self, address: int | None, value: object) -> None:
        if address is None:
            return
        old = self.unread.pop(address, None)
        if self.on and old:
            self.dead[old] += 1
        if self.part:
            self.unread[address] = (self.part, self.cur)
            if self.on and address in self.held and self.held[address] == value:
                self.same[self.part, self.cur] += 1
        self.held[address] = value

    def access(self, address: int | None, kind: str) -> None:
        if self.on and self.part and address is not None:
            region = "DDR" if address >= 0x80000000 else "L2" if 0x20000000 <= address < 0x20200000 else "L1"
            self.mem[self.part, self.cur, f"{region} {kind}"] += 1
            self.pages[self.part, self.cur, address >> 8] += 1


def watch_memory(fx, count: Count) -> None:
    concrete = sys.modules["sharc_core.memory"]._concrete_address
    read, write = fx._dm_read, fx._dm_write

    def rd(state, address, width, *a, **k):
        at = concrete(address)
        count.unread.pop(at, None)
        count.access(at, "read")
        return read(state, address, width, *a, **k)

    def wr(state, address, width, value):
        at = concrete(address)
        count.access(at, "write")
        count.stored(at, getattr(value, "value", None))
        return write(state, address, width, value)
    for m in list(sys.modules.values()):
        if getattr(m, "_dm_read", None) is read:
            setattr(m, "_dm_read", rd)
        if getattr(m, "_dm_write", None) is write:
            setattr(m, "_dm_write", wr)


def frames(bench, machine: int, case: str):
    """frame(block): 16 voices of MACHINE, a note each at blocks 1 and 3. `init`: the machine's default page; `random N`: every
    word of the sound's pages random, one set a voice"""
    import sharc_stockout_step as SO
    import sharc_voicechain_step as V

    from dnfw.waverider import frame as FR
    pages: list[dict[int, int]] = [{} for _ in range(VOICES)]
    if case.startswith("random"):
        rnd = random.Random(int(case.split()[1]))
        pages = [{i: rnd.randrange(0, 0x7F01) for i in SO.INDICES} for _ in range(VOICES)]

    def frame(b: int) -> bytes:
        f = FR.Frame()
        f.put(MASTER_TUNE, TUNE_440)
        for t in range(VOICES):
            f.header(FR.MACHINE, t, machine)
            f.header(FR.FILTER, t, 0)
            f.header(FR.NOTE, t, (40 + 2 * t) << 8)
            f.header(FR.LEVEL, t, 0x6400)
            f.sound(t, {**bench.sound, **bench.machines.get(machine, {}), **pages[t], **V.AMP_OPEN})
            if b in (1, 3):
                f.trigger(t)
        return f.to_bytes()
    return frame


def run(bench, count: Count, name: str, case: str, blocks: int, skip: int) -> dict:
    H, machine = sys.modules["prof_stock_hotspots"], MACHINES[name]
    m2, st, make = H.M5.m2, bench.init, frames(bench, machine, case)
    for kept in (count.instr, count.two, count.mem, count.pages, count.dead, count.same, count.unread, count.held):
        kept.clear()
    heard: list[float] = []

    def part(p):
        def hook(_r) -> None:
            count.part = p
        return hook

    def rendered(r) -> None:
        heard[:] = [max(abs(struct.unpack("<f", struct.pack("<I", (m2.word(r.state, (m2.word(r.state, TRACK_BUFFERS + 4 * v) or 0) + 4 * i)
                                                                   or 0) & 0xFFFFFFFF))[0]) for i in range(32)) for v in range(VOICES)]
    hooks = {RENDERED: rendered}
    for sites, what in ((RENDER, "render"), (SETTINGS, "settings")):
        hooks |= {at: part(what) for at in sites} | {at + RETURN: part(None) for at in sites}

    class Step:
        def append(self, pc: int) -> None:
            count.append(pc)
            if count.on and count.part and int(m2.word_reg(st, "MODE1") or 0) & PEYEN:
                count.two[count.part, pc] += 1
    for b in range(blocks):
        count.on, count.part = b >= skip, None
        st = H.m4.unpack_call(st, make(b))
        fix = H.M5.fixups(dict(hooks))
        fix.last = Step()
        res = H.fx.run(st, 60_000_000, fix)
        if res[0] != "halt" or res[1].pc_sw != H.m4.UNPACK_RETURN:
            raise SystemExit(f"{name}, {case}, block {b}: {res[0]} {getattr(res[1], 'reason', res[1])}")
    n, starts = blocks - skip, [f[0] for f in FUNCTIONS]
    rows: dict[str, collections.Counter] = {}
    for (p, pc), c in count.instr.items():
        rows.setdefault(f"{p}: {named(pc, starts)}", collections.Counter())["instr"] += c
    for (p, pc), c in count.two.items():
        rows[f"{p}: {named(pc, starts)}"]["two at once"] += c
    for (p, pc, kind), c in count.mem.items():
        rows[f"{p}: {named(pc, starts)}"][kind] += c
    for what, stores in (("dead", count.dead), ("same", count.same)):
        for (p, pc), k in stores.items():
            rows.setdefault(f"{p}: {named(pc, starts)}", collections.Counter())[what] += k
    return {"machine": name, "case": case, "heard": sum(h > 1e-4 for h in heard), "peaks": [round(h, 4) for h in heard],
            "functions": {k: {x: round(y / n, 1) for x, y in v.items()} for k, v in rows.items()},
            "pcs": {f"{p} {pc:#x}": c / n for (p, pc), c in count.instr.items()},
            "dead": {f"{p} {pc:#x}": c / n for (p, pc), c in count.dead.items()},
            "same": {f"{p} {pc:#x}": c / n for (p, pc), c in count.same.items()},
            "pages": {f"{pc:#x} {page << 8:#x}": round(sum_ / n, 1) for (_p, pc, page), sum_ in count.pages.items()}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--machine", choices=sorted(MACHINES), action="append")
    ap.add_argument("--case", action="append", help="init, or `random SEED`; more than one allowed")
    ap.add_argument("--blocks", type=int, default=6)
    ap.add_argument("--skip", type=int, default=4)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args()
    import prof_stock_hotspots as H
    bench, count, out = H.Bench(a.image, a.digikit), Count(), []
    bench.undo()                                # its counter; ours tells reads from writes
    watch_memory(H.fx, count)
    kinds = ("L1 read", "L1 write", "L2 read", "L2 write", "DDR read", "DDR write", "dead", "same")
    for name in a.machine or MACHINES:
        for case in a.case or ("init", "random 1", "random 2"):
            r = run(bench, count, name, case, a.blocks, a.skip)
            out.append(r)
            total = sum(v["instr"] for v in r["functions"].values())
            print(f"== {name}, {case}: {r['heard']} voices sound, {total:.0f} instructions a block, {total / VOICES:.0f} a voice", flush=True)
            for k, v in sorted(r["functions"].items(), key=lambda kv: -kv[1].get("instr", 0)):
                if v.get("instr", 0) >= 0.002 * total:
                    print(f"   {k:55s}{v['instr']:9.0f} {100 * v['instr'] / total:5.1f} %  two {100 * v.get('two at once', 0) / v['instr']:3.0f} %  "
                          + "  ".join(f"{x} {v[x]:.0f}" for x in kinds if x in v), flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
