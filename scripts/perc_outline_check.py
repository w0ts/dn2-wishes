"""Proof of dnfw.perc.outline's text (2026-11-28; 2026-12-11: the render pass's calls in perc.asm, `_sub_olr*`, too):
the outlined build's PERC objects are the base's, instruction for instruction, once every outlined call is expanded
(in both); I12 is dead where each call returns; and from PERC's exit every path writes I12 before reading it.

    python scripts/perc_outline_check.py BASE_REF        (a git ref, e.g. main, or a folder holding the base's three .asm files)

1. perc.asm, perc2a.asm and perc2b.asm at BASE_REF and in the working tree: the same instruction bodies in the same
   order (jump and return-address operands are the resolver's: compared by the label their note names), with each
   `I12 = ..; JUMP sub` call of the new text replaced by the sub's body (`wr_pk_sub_ol*`, up to its `JUMP (M14, I12)`).
2. at each call's return label, I12 is dead (every path writes it before it reads it; the program's one exit, the
   JUMP to wr_smp, counts as dead because of 3.).
3. from wr_smp (smp.asm) every path, through the objects it jumps to (inserts.asm, ping.asm ...), writes I12 before it
   reads it: nothing downstream reads PERC's I12.
Exit status 0 only if all three hold.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dnfw.perc import flow as F        # noqa: E402
from dnfw.waverider import dsp         # noqa: E402

SHARC = "csrc/waverider/sharc/"
OUT_NAMES = ("perc", "perc2a", "perc2b")
ABS = re.compile(r"JUMP (0x[0-9a-f]+);")
LABEL_NOTE = re.compile(r"//\s*(?:->|return address - 1:)\s*([A-Za-z_]\w*)\.")


def instrs(lines: list[str]) -> list[tuple[str, str]]:
    """(body, label named by its note, '' if none) of every instruction; a jump or return-address operand is the
    resolver's, so it is blanked when the note names a label"""
    out = []
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith(("//", ".")) or re.match(r"^[A-Za-z_]\w*\.:$", s):
            continue
        body = ln.split("//")[0].strip()
        m = LABEL_NOTE.search(ln)
        out.append((re.sub(r"0x[0-9a-f]+;", "ADDR;", body) if m else body, m.group(1) if m else ""))
    return out


def expand(lines: list[str]) -> list[str]:
    """LINES with every outlined call replaced by its sub's body, the subs themselves and the call's return labels dropped"""
    subs: dict[str, list[str]] = {}
    cur = None
    rest: list[str] = []
    for ln in lines:
        m = re.match(r"^(wr_\w+_sub_olr?\d+)\.:$", ln.strip())
        if m:
            cur = m.group(1)
            subs[cur] = []
            continue
        if cur:
            if ln.strip() == "JUMP (M14, I12);":
                cur = None
            elif not ln.strip().startswith("."):
                subs[cur].append(ln)
            continue
        rest.append(ln)
    out: list[str] = []
    k = 0
    while k < len(rest):
        ln = rest[k]
        m = re.search(r"return address - 1: (wr_\w+_ret_or?\d+)\.", ln)
        if m and k + 1 < len(rest):
            call = re.search(r"-> (wr_\w+_sub_olr?\d+)\.", rest[k + 1])
            if not call:
                raise SystemExit(f"a return-address load of {m.group(1)} is not followed by its JUMP")
            out += subs[call.group(1)]
            k += 2
            continue
        out.append(ln)
        k += 1
    return out


def check_expansion(base_ref: str) -> bool:
    ok = True
    for name in OUT_NAMES:
        folder = pathlib.Path(base_ref)
        if folder.is_dir():                     # a folder holding the base's three files (no git in the bench's container)
            base = (folder / f"{name}.asm").read_text().splitlines()
        else:
            base = subprocess.run(["git", "show", f"{base_ref}:{SHARC}{name}.asm"], cwd=ROOT, capture_output=True,
                                  text=True, check=True).stdout.splitlines()
        new = (ROOT / SHARC / f"{name}.asm").read_text().splitlines()
        a, b = instrs(expand(base)), instrs(expand(new))   # (2026-12-11: both expanded: the base has calls too)
        same = a == b
        print(f"{'PASS' if same else 'FAIL'}: {name}: {len(a)} base instructions, {len(b)} after expanding the calls")
        if not same:
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    print(f"   first difference at instruction {i}: base {x} / new {y}")
                    break
        ok &= same
    return ok


def objects() -> dict[int, tuple[str, list[str]]]:
    objs = {}
    for j in (ROOT / SHARC).glob("*.json"):
        d = json.loads(j.read_text())
        if "load_sw" in d:
            objs[int(d["load_sw"], 16)] = (j.stem, (ROOT / SHARC / f"{j.stem}.asm").read_text().splitlines())
    return objs


def _exit_flow(lines: list[str], objs, seen: set[str]):
    class Flow(F._Flow):
        def _next(self, i):
            b = F._body(self.lines[self.ins[i]])
            m = ABS.fullmatch(b) if "->" not in self.lines[self.ins[i]] else None
            if m and int(m.group(1), 16) in objs:
                return []                       # into another object: checked on its own
            return super()._next(i)
    return Flow(lines)


def check_exit(objs) -> bool:
    ok, todo, seen = True, [dsp.SMP_SW], set()
    while todo:
        sw = todo.pop()
        name, lines = objs[sw]
        if name in seen:
            continue
        seen.add(name)
        flow = _exit_flow(lines, objs, seen)
        good = flow.dead(0, F._use_i12)
        print(f"{'PASS' if good else 'FAIL'}: I12 dead on every path from the start of {name}.asm")
        ok &= good
        for ln in lines:
            m = ABS.search(ln.split("//")[0])
            if m and "->" not in ln and int(m.group(1), 16) in objs:
                todo.append(int(m.group(1), 16))
    return ok


def check_returns(objs) -> bool:
    class Flow(F._Flow):
        def _next(self, i):
            b = F._body(self.lines[self.ins[i]])
            if b == f"JUMP {dsp.SMP_SW:#x};":
                return []                       # the exit: 3.
            return super()._next(i)
    lines: list[str] = []
    for name in OUT_NAMES:
        lines += (ROOT / SHARC / f"{name}.asm").read_text().splitlines()
    flow = Flow(lines)
    sites = [k for k, ln in enumerate(lines) if re.match(r"^wr_\w+_ret_or?\d+\.:$", ln.strip())]
    bad = 0
    for k in sites:
        nxt = next(i for i, x in enumerate(flow.ins) if x > k)
        if not flow.dead(nxt, F._use_i12):
            bad += 1
            print(f"   I12 live after {lines[k].strip()}")
    print(f"{'PASS' if not bad else 'FAIL'}: I12 dead at all {len(sites)} return labels of the outlined calls")
    return not bad


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    objs = objects()
    results = [check_expansion(sys.argv[1]), check_returns(objs), check_exit(objs)]
    print("PASS: perc_outline_check" if all(results) else "FAIL: perc_outline_check")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
