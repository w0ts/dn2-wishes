"""U11 (docs/design/multitone/multiboot.md 1.6): which code in a MAIN OS image can reach its SPI NOR program/erase routines.

    python scripts/nor_reach.py MAIN.dis MAIN.bin [--base 0x40000400] [--roots-only]

MAIN.dis is `objdump -D -b binary -m m68k:cfv4e --adjust-vma=BASE MAIN.bin`. Static and conservative:

- the NOR command sites are the DSPI0 push words `0x8402_00CC` (CONT, CTCNT, PCS1, command CC) for the write and
  erase commands (0x02 page program, 0x20/0xD8 erase, 0x42/0x44 security registers, 0xC7/0x60 chip erase);
- a "routine" starts at every target of a call, a branch more than 0x200 bytes away (a tail call), a `lea`/`pea`/`move.l #` of a
  code address, and every 32-bit word of the image that holds a code address (vtables, tables); the routine holding
  an address is the nearest start at or below it;
- an edge runs from the routine holding a reference to the routine it references (calls, tail branches, address
  loads, data words count alike: a function pointer taken anywhere may be called from anywhere).

It prints, for each command site, every routine that reaches it (upwards breadth first) with the shortest chain,
and the roots (routines nothing in the image references: entry points, interrupt handlers, task bodies).
"""

from __future__ import annotations

import argparse
import bisect
import collections
import re
import struct

WRITE_CMDS = {0x02: "page program", 0x20: "erase 4K", 0xD8: "erase 64K", 0x52: "erase 32K", 0x42: "program sec reg",
              0x44: "erase sec reg", 0xC7: "chip erase", 0x60: "chip erase"}
INSN = re.compile(r"^([0-9a-f]{8}):\t(?:[0-9a-f]{4} ?)+\s*\t(\S+)\s*(.*)$")
ADDR = re.compile(r"0x([0-9a-f]{8})")
IMM = re.compile(r"#(-?\d+)")


def parse(dis: str):
    insns = []
    for line in dis.splitlines():
        m = INSN.match(line)
        if m:
            insns.append((int(m.group(1), 16), m.group(2), m.group(3)))
    return insns


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dis")
    ap.add_argument("bin")
    ap.add_argument("--base", type=lambda x: int(x, 0), default=0x40000400)
    a = ap.parse_args()
    insns = parse(open(a.dis).read())
    blob = open(a.bin, "rb").read()
    lo, hi = a.base, a.base + len(blob)
    code_addrs = {x[0] for x in insns}
    refs = []                                         # (site, target)
    sites = []
    for addr, op, args in insns:
        for t in (int(x, 16) for x in ADDR.findall(args)):
            if not (lo <= t < hi and t in code_addrs):
                continue
            far_branch = op.startswith("b") and not op.startswith(("bset", "bclr", "btst", "bchg")) and abs(t - addr) > 0x200
            if op.startswith(("jsr", "jmp", "bsr", "lea", "pea", "move")) or far_branch:
                refs.append((addr, t))
        if op.startswith("move"):
            for v in (int(x) & 0xFFFFFFFF for x in IMM.findall(args)):
                if lo <= v < hi and v in code_addrs:
                    refs.append((addr, v))
                if v >> 16 == 0x8402 and (v & 0xFF00) == 0 and (v & 0xFF) in WRITE_CMDS:
                    sites.append((addr, v & 0xFF))
    for off in range(0, len(blob) - 3, 2):            # data words holding a code address
        v = struct.unpack_from(">I", blob, off)[0]
        if lo <= v < hi and v in code_addrs and v & 1 == 0:
            refs.append((lo + off, v))
    starts = sorted({t for _, t in refs} | {lo})
    def owner(x):
        return starts[bisect.bisect_right(starts, x) - 1]
    up = collections.defaultdict(set)
    for s, t in refs:
        up[owner(t)].add(owner(s))
    roots = set()
    for site, cmd in sites:
        f = owner(site)
        prev = {f: None}
        q = collections.deque([f])
        while q:
            x = q.popleft()
            ups = up.get(x, set()) - {x}
            if not ups:
                roots.add(x)
            for y in ups:
                if y not in prev:
                    prev[y] = x
                    q.append(y)
        print(f"site {site:#x} cmd {cmd:#04x} ({WRITE_CMDS[cmd]}) in {f:#x}: reached from {len(prev) - 1} routines")
        print("   reached from:", " ".join(f"{x:#x}" for x in sorted(prev) if x != f))
        for r in sorted(x for x in prev if not (up.get(x, set()) - {x})):
            chain, x = [], r
            while x is not None:
                chain.append(f"{x:#x}")
                x = prev[x]
            print("   root", " -> ".join(chain))
    print("roots reaching any write/erase site:", " ".join(hex(r) for r in sorted(roots)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
