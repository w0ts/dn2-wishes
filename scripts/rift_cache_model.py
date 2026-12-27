"""rift_cache_model.py: where a RIFT genie's DN2 cycles go that the SHARC runner does not count (docs/design/dsp-load/fascia-dn2.md).

The unit's text runs on the host (dnfw.rift.packer.execute, the same run test_rift_packer holds bit for bit to the program), block
by block, with every basic block it enters and every word it moves recorded. Then:
  - instructions: the runner's count (1 cycle each);
  - the host model: instructions + 0.95 x (4 L2 + 10 DDR data accesses) (rift-lamp.md "The ten machines faster");
  - the I-cache: the instructions' byte offsets (csrc/waverider/sharc/u_<pkg>.json, the assembled unit), 16 KiB, two ways,
    64 B lines, LRU; a line from L2 costs 27 cycles (probe 4 on the DN2: 3.66 against 1.12 cycles a 6-byte NOP, on-demand.md 8.3);
  - the D-cache: the data words, 16 KiB, two ways, 64 B lines, LRU, write-allocate; a miss 27 cycles to L2, 112 to DDR
    (the cache study of rift-lamp.md "Where the states lie"); L1 (area 1, stock's words) costs nothing;
  - the control flow: taken jumps, indirect jumps (JUMP (M14, I12), the leaves' and routines' returns) and loop entries.
Every number it prints is a model [E] unless the DN2 measures it.

    PYTHONPATH=src python -B scripts/rift_cache_model.py FASCIA --blocks 12 --note 72 [--voices 2] [--json OUT]
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dnfw.rift import bench as B  # noqa: E402
from dnfw.rift import genie as GN  # noqa: E402
from dnfw.rift import walk as W  # noqa: E402
from dnfw.rift.packer import execute as X  # noqa: E402
from dnfw.rift.packer import text as T  # noqa: E402


def _more_forms() -> None:
    """forms the packer never meets (it reads FASCIA's and CONTOUR's text only) but the other units have; for this count only"""
    import re
    from dnfw.rift.perc.dsl import bits, f32, s32
    NUM = T.NUM
    X.DO.update({"ixor": lambda a, b: a ^ b, "float0": lambda a: bits(f32(float(s32(a)))),
                 "fabs": lambda a: a & 0x7FFFFFFF, "fneg": lambda a: a ^ 0x80000000, "ineg": lambda a: (-s32(a)) & X.M,
                 "inot": lambda a: ~a & X.M, "fixs": X._trunc})
    extra = [
        (r"R(\d+) = R(\d+) XOR R(\d+)", lambda m: T.Op("ixor", int(m[1]), (int(m[2]), int(m[3])))),
        (r"F(\d+) = FLOAT R(\d+)", lambda m: T.Op("float0", int(m[1]), (int(m[2]),))),
        (r"F(\d+) = ABS F(\d+)", lambda m: T.Op("fabs", int(m[1]), (int(m[2]),))),
        (r"F(\d+) = -F(\d+)", lambda m: T.Op("fneg", int(m[1]), (int(m[2]),))),
        (r"R(\d+) = -R(\d+)", lambda m: T.Op("ineg", int(m[1]), (int(m[2]),))),
        (r"R(\d+) = NOT R(\d+)", lambda m: T.Op("inot", int(m[1]), (int(m[2]),))),
        (r"R(\d+) = FIX F(\d+)", lambda m: T.Op("fixs", int(m[1]), (int(m[2]),))),
    ]
    T.RX.extend((re.compile("^" + rx + "$"), make) for rx, make in extra)
    one, mem = T._one, T._mem

    def _one(t: str) -> T.Op:                    # any operation under a condition
        if m := re.match(r"^IF (\w+) (.+)$", t):
            return one(m[2])._replace(cond=m[1])
        return one(t)

    def _mem(t: str) -> T.Mem:                   # DM(In, k): a post-modify by a number
        if m := re.fullmatch(r"I(\d+), (-?\d+)", t):
            return T.Mem(int(m[1]), int(m[2]), True)
        return mem(t)
    T._one, T._mem = _one, _mem


LINE, WAYS, KB = 64, 2, 16
I_MISS_L2 = 27                     # (3.66 - 1.12) x 64 / 6
D_MISS = {"L2": 27, "DDR": 112}
AREA = {0x90: "L2", 0x91: "L1", 0x92: "DDR", 0x93: "DDR"}
# where the planner may put the areas on the DN2 (any 64 B-aligned place gives the same self-conflicts up to a shift of
# the sets): L2 state, DDR tables
PLACE = {0x90: 0x20080000, 0x92: 0x8A000000, 0x93: 0x8B000000}


class Cache:
    def __init__(self, kb: int = KB, ways: int = WAYS, line: int = LINE):
        self.nsets = kb * 1024 // (ways * line)
        self.ways, self.line = ways, line
        self.s: list[list[int]] = [[] for _ in range(self.nsets)]

    def touch(self, a: int) -> bool:
        ln = a // self.line
        st = self.s[ln % self.nsets]
        if ln in st:
            if st[-1] != ln:
                st.remove(ln)
                st.append(ln)
            return False
        st.append(ln)
        if len(st) > self.ways:
            st.pop(0)
        return True

    def flush(self) -> None:
        self.s = [[] for _ in range(self.nsets)]


def where(a: int) -> str:
    return AREA.get(a >> 24, "L1" if a < 0x400000 else "?")


def real(a: int, shift: dict[int, int]) -> int:
    top = a >> 24
    return PLACE[top] + shift.get(top, 0) + (a & 0xFFFFFF) if top in PLACE else a


class Traced(X.Machine):
    """execute.Machine that also records the blocks it enters and their instructions' indexes in the unit's text"""

    def __init__(self, text: str, entry: str, watch):
        super().__init__(text, entry, watch=watch)
        index, k = [[]], 0
        ends = set()
        last = False
        for it in self.items:                      # (the same walk as Machine._blocks)
            if isinstance(it, T.Label):
                if index[-1]:
                    index.append([])
                last = it.name in ends
                continue
            index[-1].append(k)
            k += 1
            if it[0].op == "do":
                ends.add(it[0].target)
            if last or it[0].op in ("jump", "ret", "do"):
                index.append([])
                last = False
        if not index[-1]:
            index.pop()
        assert [len(c) for c in index] == [len(c) for c in self.code]
        self.index, self.ninstr = index, k
        self.trace: list[int] = []

    def run(self, mem, ret_word, regs=None, index=None) -> int:
        mem.put(ret_word, X.LEAVE)
        R, I, S = regs or [0xFFFFFFFF] * 16, [*(index or []), *[0] * 16][:16], [0]
        fns = self.make(R, I, [], mem.get, mem.put, S)
        size = [len(c) for c in self.code]
        at = {X.RETURN + k: self.at[n] for n, k in self.number.items()}
        b, count = self.at[self.entry], 0
        tr = self.trace
        while True:
            count += size[b]
            tr.append(b)
            b = fns[b]()
            if b < 0:
                to = -1 - b
                if to == X.LEAVE:
                    return count
                b = at[to]


def offsets(name: str) -> list[int]:
    pkg = GN.ENGINES[name].package
    j = json.loads((ROOT / "csrc/waverider/sharc" / f"u_{pkg}.json").read_text())
    return j["instruction_offsets"]


class Run:
    def __init__(self, name: str, seed: int = 9):
        self.name = name
        u = GN.unit(name)
        self.data: list[int] = []
        self.mc = Traced(u.text, GN.entry_label(name), lambda o, a: self.data.append(a | (o.op == "st")))
        self.d = B.GenieDsp(name)
        self.rnd = random.Random(seed)
        self.off = offsets(name)
        assert len(self.off) == self.mc.ninstr, (len(self.off), self.mc.ninstr)
        self.hot = GN.area_link(1)

    def block(self, frame: B.Frame, t: int) -> dict:
        d = self.d
        d.frame = frame.w
        d.mem.w[W.T_WORD], d.mem.w[W.FRESH_WORD] = t, 0
        for k in range(GN.HOT_BYTES // 4):
            d.mem.w[self.hot + 4 * k] = self.rnd.getrandbits(32)
        self.mc.trace, self.data = [], []
        n = self.mc.run(d.mem, W.RET_WORD, *([self.rnd.getrandbits(32) for _ in range(k)] for k in (16, 6)))
        return {"instr": n, "trace": self.mc.trace, "data": self.data}

    def frame_start(self, frame: B.Frame) -> None:
        d = self.d
        d.base[W.BLOCKS] += 1
        for a in (*frame.w, W.BLOCKS):
            d.mem.w.pop(a, None)


def control(mc: Traced, trace: list[int]) -> dict:
    """taken jumps, indirect jumps, loop iterations, from the blocks' sequence"""
    last_op = []
    for n, c in enumerate(mc.code):
        last_op.append(c[-1][0].op if c else "")
    taken = ind = loops = calls = 0
    for i, b in enumerate(trace[:-1]):
        nxt = trace[i + 1]
        op = last_op[b]
        if op == "ret":
            ind += 1
        elif b in mc.loop_end and nxt == mc.loop_end[b]:
            loops += 1                              # (a hardware loop's back edge: no branch cost on the SHARC+)
        elif nxt != b + 1:
            taken += 1
        if op == "jump" and any(o.op == "ret_addr" for line in mc.code[b] for o in line):
            calls += 1
    return {"taken": taken, "indirect": ind, "loop_backs": loops, "calls": calls}


def measure(r: Run, blk: dict, ic: Cache, dc: Cache, shift: dict[int, int]) -> dict:
    mc, off = r.mc, r.off
    ifetch = imiss = 0
    for b in blk["trace"]:
        for k in mc.index[b]:
            ifetch += 1
            a0 = off[k]
            a1 = off[k + 1] - 1 if k + 1 < len(off) else a0 + 5
            if ic.touch(a0):
                imiss += 1
            if a1 // LINE != a0 // LINE and ic.touch(a1):
                imiss += 1
    acc = collections.Counter()
    miss = collections.Counter()
    for v in blk["data"]:
        a = v & ~3
        kind = where(a)
        acc[kind] += 1
        if kind in D_MISS and dc.touch(real(a, shift)):
            miss[kind] += 1
    host = blk["instr"] + 0.95 * (4 * acc["L2"] + 10 * acc["DDR"])
    dmiss = sum(D_MISS[k] * miss[k] for k in D_MISS)
    return {"instr": blk["instr"], "host_model": round(host), "acc": dict(acc), "dmiss_lines": dict(miss),
            "dmiss_cycles": dmiss, "imiss_lines": imiss, "imiss_cycles": imiss * I_MISS_L2,
            "dn2_model": blk["instr"] + dmiss + imiss * I_MISS_L2, **control(mc, blk["trace"])}


FLOAT_OPS = {"fadd", "fsub", "fmul", "fmin", "fmax", "float", "fpass", "trunc"}


def _reads(line: list) -> tuple[set, set]:
    """(the data registers, the index registers) an instruction reads"""
    rr, ii = set(), set()
    for o in line:
        for s in o.s:
            (ii if isinstance(s, tuple) else rr).add(s[1] if isinstance(s, tuple) else s)
        if o.mem is not None and o.mem.reg is not None:
            ii.add(o.mem.reg)
        if o.op == "do" and o.s:
            rr.update(s for s in o.s if not isinstance(s, tuple))
    return rr, ii


def hazards(mc: Traced, trace: list[int]) -> dict:
    """the dynamic instruction stream's dependences (counted, not priced): a register loaded from memory and read by the next
    instruction or the one after (load-use 1, 2), by area of the load; an index register written (by a load, a move from a data
    register or a constant) and used to address within the next four (dag 1..4); a float result read by the next instruction"""
    out = collections.Counter()
    prev: list = []                             # the last four instructions' (ops)
    for b in trace:
        for line in mc.code[b]:
            rr, ii = _reads(line)
            for back, p in enumerate(reversed(prev), start=1):
                for o in p:
                    d = o.d
                    if d is None:
                        continue
                    if isinstance(d, tuple):
                        if d[1] in ii:
                            out[f"dag{back}_{o.op}"] += 1
                    elif d in rr and back <= 2:
                        if o.op == "ld":
                            out[f"loaduse{back}"] += 1
                        elif back == 1 and o.op in FLOAT_OPS:
                            out["float1"] += 1
            prev.append(line)
            if len(prev) > 4:
                prev.pop(0)
            out["lines"] += 1
            out["loads"] += sum(o.op == "ld" for o in line)
            out["stores"] += sum(o.op == "st" for o in line)
            out["multi"] += len(line) > 1
    return dict(out)


def code_profile(r: Run, trace: list[int]) -> dict:
    """the code a block runs: distinct 64 B lines, and the bytes of each hardware loop's body run per entry"""
    mc, off = r.mc, r.off
    lines = set()
    for b in set(trace):
        for k in mc.index[b]:
            lines.add(off[k] // LINE)
    return {"distinct_lines": len(lines), "distinct_bytes": len(lines) * LINE}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--blocks", type=int, default=12)
    ap.add_argument("--note", type=float, default=72.0)
    ap.add_argument("--vel", type=int, default=100)
    ap.add_argument("--voices", type=int, default=1)
    ap.add_argument("--knob", action="append", default=[], help="NAME=VALUE (a control of the panel)")
    ap.add_argument("--warm", action="store_true", help="keep both caches across blocks (nothing else runs between them)")
    ap.add_argument("--json")
    a = ap.parse_args()
    _more_forms()
    kw = {k: int(v) for k, v in (s.split("=") for s in a.knob)}
    r = Run(a.name)
    e = GN.ENGINES[a.name]
    knobs = B.panel(a.name, **kw)
    ic, dc = Cache(), Cache()
    rows = []
    for blk in range(a.blocks):
        f = B.Frame()
        slots = list(range(a.voices))
        for t in slots:
            f.slot(t, e.program.TYPE, B.rides(a.name), B.words(a.name, knobs), a.note + t, blk == 1, a.vel)
        r.frame_start(f)
        if not a.warm:
            ic.flush()
            dc.flush()
        for t in slots:
            out = r.block(f, t)
            m = measure(r, out, ic, dc, {})
            m.update(code_profile(r, out["trace"]))
            m["hazards"] = hazards(r.mc, out["trace"])
            m["block"], m["slot"] = blk, t
            rows.append(m)
            print(f"block {blk:2d} slot {t}: instr {m['instr']:7,d}  host {m['host_model']:7,d}  L2 {m['acc'].get('L2', 0):5d} "
                  f"DDR {m['acc'].get('DDR', 0):5d} L1 {m['acc'].get('L1', 0):5d}  dmiss {m['dmiss_cycles']:6,d}  "
                  f"imiss {m['imiss_lines']:5d} lines = {m['imiss_cycles']:6,d}  code {m['distinct_bytes']:6,d} B  "
                  f"taken {m['taken']:5d} ind {m['indirect']:5d} loops {m['loop_backs']:6d}  model {m['dn2_model']:7,d}")
            print("      hazards " + " ".join(f"{k} {v}" for k, v in sorted(m["hazards"].items())))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
