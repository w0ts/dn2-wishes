"""Which owners of the loader's pools were ever resident together on one word (the 2.1.0 memmap review, 2026-12-27).

    python scripts/memmap_pools.py out/memmap/part_*.json [--log NAME=STEP.log ...] [--json OUT]

The memory map's merge (scripts/sharc_memmap.py --merge) ORs every record's owners on a word. In the loader's pools
(lou.blocks in L2, lou.DDR_POOL, lou.L1_POOL) a place is granted to one unit at a time: the rift and scratch steps
build an image per case or kit and place its units as the device's planner does, so units that other images placed at
the same address meet in the merge without ever meeting in memory. This script judges the pools' words record by
record and image by image, and says which meetings are such cross-image ones and which are not.

* A rift part's log (`--log rift-heavy=.../sharc_m5_rift-heavy.log`) prints each image's placements, a line
  `rift: NAME at PLACE (N B, ...), areas [A0, A1, ...]` a unit, the lines of one image together (sharc_rift_step
  image_of). Each unit's grants in that image: its code [PLACE, PLACE + N + 64) and each area j from its place Aj, of
  the size dnfw.rift.genie.unit(NAME) gives it (area 1 is L1's hot scratch, shared by every RIFT unit by design:
  F_SHARED, docs/memmap.json's own entry; area 2 the tables, their bytes; the rest their total()).
* Checks, for every pool word a record's RIFT unit touches: (1) the word is in one of that unit's grants in some image
  of the record (else OUTSIDE: it touched pool memory nobody granted it); (2) two RIFT units on one word are TOGETHER
  when one image grants the word to both, else APART.
* A scratch part's kits build one image each with one RIFT engine (sharc_scratch_step: S.build(..., (engine,), ...)):
  its RIFT units are APART from each other; (1) is not checked there (the step prints no placements).
* Every other owner (stock, our fixed objects, the preloaded units u_NAME) is counted as resident in every image of its
  record: its meeting with anyone on a pool word is TOGETHER unless docs/memmap.json declares it (never by the pool
  entries that name this script, which this output backs).

Only APART meetings are the pools' cross-image artefacts. A TOGETHER or OUTSIDE word is reviewed as a real overlap (a
write of ours into another resident owner's word is a clash). Read-only; no gate part reads it. Exit 1 on any.
"""

from __future__ import annotations

import argparse
import collections
import functools
import itertools
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

PLACED = re.compile(r"^\s+rift: ([A-Z0-9_]+) at (0x[0-9a-f]+) \((\d+) B.*areas \[([^\]]*)\]")
ONE_ENGINE = ("scratch-",)                         # parts whose every image holds one RIFT engine
POOL_ENTRY = "scripts/memmap_pools.py"             # docs/memmap.json's pool entries name this script: never their own proof
CODE_ROOM = 64                                     # sharc_rift_step.place_unit: grant(size + 64)
SHARED_AREA = 1                                    # the hot scratch (F_SHARED, HOT_KEY): every RIFT unit's, by design


def pools() -> list[tuple[int, int]]:
    from dnfw.waverider import lou
    return sorted(list(lou.blocks()) + list(lou.DDR_POOL) + list(lou.L1_POOL))


@functools.lru_cache(maxsize=None)
def area_sizes(name: str) -> tuple[int, ...]:
    from dnfw.rift import genie as GN
    u = GN.unit(name)
    return tuple(len(a.data) if k == 2 else a.total() for k, a in enumerate(u.areas))


def images_of(log: pathlib.Path) -> list[dict[str, list[tuple[int, int]]]]:
    """each image's grants: {r_NAME: [(lo, hi), ...]} (area 1 left out: shared by design), in the order the log built them"""
    out: list[dict] = []
    cur: dict = {}
    prev = False
    for ln in log.read_text(errors="replace").splitlines():
        m = PLACED.match(ln)
        if m:
            if not prev and cur:
                out.append(cur)
                cur = {}
            name, place, n = m.group(1), int(m.group(2), 16), int(m.group(3))
            at = [int(x.strip().strip("'"), 16) for x in m.group(4).split(",") if x.strip()]
            sizes = area_sizes(name)
            spans = [(place, place + n + CODE_ROOM)]
            spans += [(a, a + sizes[k]) for k, a in enumerate(at) if k != SHARED_AREA and k < len(sizes) and sizes[k]]
            cur[f"r_{name}"] = spans
            prev = True
        elif not ln.lstrip().startswith("rift: "):
            prev = False
    if cur:
        out.append(cur)
    return out


def granted(images: list[dict], o: str, w: int) -> set[int]:
    return {i for i, im in enumerate(images) if any(lo <= w < hi for lo, hi in im.get(o, ()))}


def overlapping_grants(images: list[dict]) -> list[tuple[int, str, str]]:
    """(2) in one image, two units' grants over one byte (the step's placement itself): (image, a, b)"""
    out = []
    for i, im in enumerate(images):
        for a, b in itertools.combinations(sorted(im), 2):
            if any(l1 < h2 and l2 < h1 for l1, h1 in im[a] for l2, h2 in im[b]):
                out.append((i, a, b))
    return out


def main(argv=None) -> int:
    import sharc_memmap as M
    p = argparse.ArgumentParser()
    p.add_argument("parts", nargs="+", type=pathlib.Path)
    p.add_argument("--log", action="append", default=[], help="NAME=LOG: a rift part's step log (its placements)")
    p.add_argument("--json", type=pathlib.Path)
    a = p.parse_args(argv)
    logs = dict(x.split("=", 1) for x in a.log)
    pl = pools()
    shared = [e for e in M.shared_list() if POOL_ENTRY not in e[2]]

    def in_pool(w: int) -> tuple[int, int] | None:
        return next(((lo, hi) for lo, hi in pl if lo <= w < hi), None)

    def declared(w: int, owners: set) -> bool:
        return any(lo <= w < hi and owners <= ok for lo, hi, _n, ok in shared)

    apart = collections.Counter()
    owners_apart: dict = collections.defaultdict(set)
    bad: list = []                                 # (part, word, owners, why)
    clashing_grants = []
    for f in a.parts:
        name = f.stem.removeprefix("part_")
        rec = json.loads(f.read_text())
        imgs = images_of(pathlib.Path(logs[name])) if name in logs else None
        one = name.startswith(ONE_ENGINE)
        if imgs is not None:
            clashing_grants += [(name, *g) for g in overlapping_grants(imgs)]
        for lo, hi, d in rec["raw"]:
            rift = [o for o in d if o.startswith("r_")]
            if not rift and (len(d) < 2 or not M.clash(d)):
                continue
            for w in range(lo, hi, 4):
                blk = in_pool(w)
                if blk is None or declared(w, set(d)):     # (outside the pools, or a share declared for its own reason)
                    continue
                at ={o: granted(imgs, o, w) for o in rift} if imgs is not None else {}
                outside = [o for o in rift if imgs is not None and not at[o]]
                if outside and not declared(w, set(d)):
                    bad.append((name, w, dict(d), f"OUTSIDE its grants: {outside}"))
                    continue
                if len(d) < 2 or not M.clash(d):
                    continue
                writers = {o for o, b in d.items() if o != "stock" and b & 2}
                met = []
                for x, y in itertools.combinations(sorted(d), 2):
                    if x not in writers and y not in writers:
                        continue
                    if x.startswith("r_") and y.startswith("r_") and (one or (imgs is not None and not at[x] & at[y])):
                        continue
                    met.append((x, y))
                if met and not declared(w, {o for pr in met for o in pr}):
                    bad.append((name, w, dict(d), f"TOGETHER: {met}"))
                elif not met:
                    apart[blk] += 1
                    owners_apart[blk] |= set(d)
    print(f"memmap_pools: {len(a.parts)} records, {len(logs)} placement logs; pools "
          + ", ".join(f"[{lo:#x}, {hi:#x})" for lo, hi in pl))
    print(f"  grants over one byte in one image (the step's own placement): {len(clashing_grants)} {clashing_grants[:8]}")
    for blk in sorted(apart):
        print(f"  [{blk[0]:#x}, {blk[1]:#x}): {apart[blk]} word meetings APART (never granted to both in one image), "
              f"owners {sorted(owners_apart[blk])}")
    print(f"  TOGETHER or OUTSIDE, undeclared: {len(bad)} words")
    for name, w, d, why in bad[:80]:
        print(f"    {name} {w:#x} {d} {why}")
    if a.json:
        a.json.write_text(json.dumps({
            "grant_overlaps": clashing_grants,
            "apart": [{"pool": [f"{b[0]:#x}", f"{b[1]:#x}"], "words": apart[b], "owners": sorted(owners_apart[b])}
                      for b in sorted(apart)],
            "bad": [{"part": n, "word": f"{w:#x}", "owners": d, "why": why} for n, w, d, why in bad]}, indent=1))
    return 1 if bad or clashing_grants else 0


if __name__ == "__main__":
    raise SystemExit(main())
