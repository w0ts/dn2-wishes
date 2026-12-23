"""Re-resolve the absolute jump targets in one of our SHARC sources from selas's layout.

    python scripts/sharc_resolve_jumps.py SOURCE.asm LOAD_SW [--check]

Our sources write every branch target as an absolute short-word address, with the
target named in the comment after it, in one of these forms:

    IF NE JUMP 0x16ee14;              // -> wr_t5v_next.
    DM(I7, M7) = 0x16ee13;            // return address - 1: wr_t5v_next. - 1

A unit with more relocations than the loader takes (dnfw.waverider.reloc RELOC_MAX) writes its jumps relative to
themselves instead, the same 6 bytes and nothing to move (2026-12-19, RIFT's FASCIA):

    IF NE JUMP (PC, 0x1c);            // -> wr_t5v_next.

This assembles SOURCE with selas (WSL), reads where each named label lands (LOAD_SW
plus its byte offset / 2), rewrites the literals, and repeats until the layout is
stable (a literal's width can move later code). `--check` only reports mismatches.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

JUMP = re.compile(r"(JUMP\s+)(0x[0-9a-fA-F]+)(;\s*//\s*->\s*)([A-Za-z_][\w]*)\.")
NEAR = re.compile(r"(JUMP\s+\(PC,\s*)(-?0x[0-9a-fA-F]+)(\);\s*//\s*->\s*)([A-Za-z_][\w]*)\.")
RET = re.compile(r"(=\s*)(0x[0-9a-fA-F]+)(;\s*//\s*return address - 1:\s*)([A-Za-z_][\w]*)\.\s*-\s*1")


def labels(text: str) -> dict[str, int]:
    """label -> index of the next instruction line (the rule m3._selas numbers by)."""
    out, k, pend = {}, 0, []
    for line in text.splitlines():
        t = line.split("//", 1)[0].strip()
        if not t or t.startswith("."):
            continue
        if t.endswith(":"):
            pend.append(t[:-1].rstrip("."))
            continue
        for p in pend:
            out[p] = k
        pend = []
        k += 1
    return out


def near_jumps(src: str, load_sw: int, offs: list[int], addr: dict[str, int]) -> str:
    """SRC with each `JUMP (PC, n)` to a label counted from its own place (short words)"""
    if not NEAR.search(src):
        return src
    out, k = [], 0
    for line in src.split("\n"):
        t = line.split("//", 1)[0].strip()
        if t and not t.startswith(".") and not t.endswith(":"):
            here = load_sw + offs[k] // 2
            k += 1

            def fix(m, here=here):
                if m.group(4) not in addr:
                    raise SystemExit(f"no label {m.group(4)!r}")
                d = addr[m.group(4)] - here
                return f"{m.group(1)}{'-' if d < 0 else ''}{abs(d):#x}{m.group(3)}{m.group(4)}."
            line = NEAR.sub(fix, line)
        out.append(line)
    return "\n".join(out)


def resolve(src: str, load_sw: int, work: pathlib.Path) -> tuple[str, bytes, list[int]]:
    import sharc_waverider_m3 as m3  # noqa: PLC0415  (WSL + selas)
    lab = labels(src)
    for _ in range(6):
        (work / "r.asm").write_text(src, encoding="utf-8", newline="\n")
        be, offs = m3._selas(work / "r.asm", work)
        addr = {name: load_sw + offs[k] // 2 for name, k in lab.items() if k < len(offs)}

        def fix(m, minus=0):
            name = m.group(4)
            if name not in addr:
                raise SystemExit(f"no label {name!r}")
            tail = m.group(0)[m.end(3) - m.start(0):]
            return f"{m.group(1)}{addr[name] - minus:#x}{m.group(3)}{tail}"

        new = JUMP.sub(lambda m: fix(m), src)
        new = near_jumps(RET.sub(lambda m: fix(m, 1), new), load_sw, offs, addr)
        if new == src:
            return src, be, offs
        src = new
    raise SystemExit("jump targets did not settle")


def resolve_many(srcs: dict[str, tuple[str, int]], work: pathlib.Path) -> dict[str, tuple[str, bytes, list[int]]]:
    """2026-11-12 (perc-layout): resolve() over several sources that jump into each other (PERC's spans):
    NAME -> (text, load_sw); one label map over all of them, rebuilt each pass until no literal changes."""
    import sharc_waverider_m3 as m3  # noqa: PLC0415  (WSL + selas)
    srcs = dict(srcs)
    labs = {name: labels(text) for name, (text, _sw) in srcs.items()}
    for _ in range(6):
        built, addr = {}, {}
        for name, (text, sw) in srcs.items():
            (work / f"{name}.asm").write_text(text, encoding="utf-8", newline="\n")
            be, offs = m3._selas(work / f"{name}.asm", work)
            built[name] = (be, offs)
            for lab, k in labs[name].items():
                if k < len(offs):
                    if lab in addr:
                        raise SystemExit(f"label {lab!r} in two sources")
                    addr[lab] = sw + offs[k] // 2

        def fix(m, minus=0):
            name = m.group(4)
            if name not in addr:
                raise SystemExit(f"no label {name!r}")
            tail = m.group(0)[m.end(3) - m.start(0):]
            return f"{m.group(1)}{addr[name] - minus:#x}{m.group(3)}{tail}"
        changed = False
        for name, (text, sw) in list(srcs.items()):
            new = near_jumps(RET.sub(lambda m: fix(m, 1), JUMP.sub(lambda m: fix(m), text)), sw, built[name][1], addr)
            changed |= new != text
            srcs[name] = (new, sw)
        if not changed:
            return {name: (text, *built[name]) for name, (text, _sw) in srcs.items()}
    raise SystemExit("jump targets did not settle")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", type=pathlib.Path)
    ap.add_argument("load_sw", type=lambda s: int(s, 0))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    src = a.source.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        out, be, offs = resolve(src, a.load_sw, pathlib.Path(tmp))
    if out == src:
        print(f"{a.source.name}: every target already resolved ({len(offs)} instructions, {len(be)} bytes)")
        return 0
    if a.check:
        print(f"{a.source.name}: targets are stale")
        return 1
    a.source.write_text(out, encoding="utf-8", newline="\n")
    print(f"{a.source.name}: targets rewritten ({len(offs)} instructions, {len(be)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
