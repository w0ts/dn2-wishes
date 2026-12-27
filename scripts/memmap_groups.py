"""Group a merged DSP memory map's findings for review (dn2-wishes, the 2.0 memmap review, 2026-12-23).

    python scripts/memmap_groups.py MERGED.json [--detail GROUP_PREFIX] [--json OUT]

MERGED.json is `sharc_memmap.py --merge ... --out MERGED.json`'s output. Two tables:

* clashes (overlaps not covered by docs/memmap.json), grouped by (the shared entry over them, or the 4 KB page when
  none; the owners the entry does not list; the writers): ranges, bytes, writers with their PCs, readers;
* NEW memory (outside docs/memmap-footprint.json), grouped by (object; the shared entry listing that object over the
  range, else any shared entry over it, else the 4 KB page): ranges, bytes, the object's own kind (r/w) and PCs.

Read-only: it never writes docs/. A group is reviewed from the code, never listed because it is in this table.
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def shared_entries() -> list[tuple[int, int, str, frozenset]]:
    d = json.loads((ROOT / "docs/memmap.json").read_text())
    return [(int(e["lo"], 16), int(e["hi"], 16), e["name"], frozenset(e["owners"])) for e in d["shared"]]


def who_parse(who: str) -> dict[str, str]:
    out = {}
    for part in who.split(", "):
        o, k = part.rsplit(" ", 1)
        out[o] = k
    return out


def covering(lo: int, hi: int, sh, prefer: str | None = None):
    hits = [e for e in sh if e[0] <= lo and hi <= e[1]]
    if prefer:
        own = [e for e in hits if prefer in e[3]]
        if own:
            return own[0]
    return min(hits, key=lambda e: e[1] - e[0]) if hits else None


def pcs(raw_where: dict, lo: int, hi: int, who: str | None = None, kind: str | None = None, cap: int = 6) -> list[str]:
    seen: list[str] = []
    for w in range(lo, hi, 4):
        for o, k, pc in raw_where.get(f"{w:#x}", ()):
            if (who is None or o == who) and (kind is None or k == kind):
                h = f"{pc:#x}" if isinstance(pc, int) else pc
                s = f"{o}:{k}:{h}" if who is None else f"{k}:{h}"
                if s not in seen:
                    seen.append(s)
                    if len(seen) >= cap:
                        return seen
    return seen


def label(e, lo: int) -> str:
    return f"[{e[0]:#x}..{e[1]:#x}] {e[2][:60]}" if e else f"UNLISTED page {lo & ~0xFFF:#x}"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("merged", type=pathlib.Path)
    p.add_argument("--detail", help="print every range of the groups whose key starts with this")
    p.add_argument("--json", type=pathlib.Path, help="write the groups (with every range) here")
    a = p.parse_args(argv)
    res = json.loads(a.merged.read_text())
    sh = shared_entries()
    rw = res.get("raw_where", {})

    cg = collections.OrderedDict()
    for c in res["clashes"]:
        lo, hi = int(c["lo"], 16), int(c["hi"], 16)
        who = who_parse(c["who"])
        e = covering(lo, hi, sh)
        extra = sorted(set(who) - (e[3] if e else set()))
        writers = sorted(o for o, k in who.items() if "w" in k)
        key = (label(e, lo), ",".join(extra), ",".join(writers))
        g = cg.setdefault(key, {"ranges": [], "bytes": 0, "readers": set(), "wpcs": collections.OrderedDict()})
        g["ranges"].append((lo, hi))
        g["bytes"] += hi - lo
        g["readers"] |= {o for o, k in who.items() if k == "r"}
        for o in writers:
            if o in extra or not e:
                for s in pcs(rw, lo, hi, o, "w", 3):
                    g["wpcs"].setdefault(o, [])
                    if s not in g["wpcs"][o] and len(g["wpcs"][o]) < 4:
                        g["wpcs"][o].append(s)
        for o in extra:
            if o not in writers:
                for s in pcs(rw, lo, hi, o, "r", 2):
                    g["wpcs"].setdefault(o, [])
                    if s not in g["wpcs"][o] and len(g["wpcs"][o]) < 3:
                        g["wpcs"][o].append(s)

    print(f"CLASHES: {len(res['clashes'])} ranges in {len(cg)} groups")
    for i, (k, g) in enumerate(cg.items()):
        rs = g["ranges"]
        print(f"C{i:03d} {k[0]}\n     extra=[{k[1]}] writers=[{k[2]}] ranges={len(rs)} bytes={g['bytes']} "
              f"span={rs[0][0]:#x}..{rs[-1][1]:#x} readers={sorted(g['readers'])}\n     pcs={dict(g['wpcs'])}")
        if a.detail and (f"C{i:03d}".startswith(a.detail) or k[0].startswith(a.detail)):
            for lo, hi in rs:
                print(f"       {lo:#x}..{hi:#x}")

    ng = collections.OrderedDict()
    for o, rs in sorted(res["new_footprint"].items()):
        for slo, shi in rs:
            lo, hi = int(slo, 16), int(shi, 16)
            e = covering(lo, hi, sh, prefer=o)
            mine = bool(e and o in e[3])
            key = (o, ("own-entry " if mine else "other-entry " if e else "") + label(e, lo))
            g = ng.setdefault(key, {"ranges": [], "bytes": 0, "pcs": []})
            g["ranges"].append((lo, hi))
            g["bytes"] += hi - lo
            for s in pcs(rw, lo, hi, o, None, 3):
                if s not in g["pcs"] and len(g["pcs"]) < 5:
                    g["pcs"].append(s)
    print(f"\nNEW: {sum(len(v) for v in res['new_footprint'].values())} ranges in {len(ng)} groups")
    for i, (k, g) in enumerate(ng.items()):
        rs = g["ranges"]
        print(f"N{i:03d} {k[0]:10s} {k[1]}\n     ranges={len(rs)} bytes={g['bytes']} span={rs[0][0]:#x}..{rs[-1][1]:#x} "
              f"pcs={g['pcs']}")
        if a.detail and (f"N{i:03d}".startswith(a.detail) or k[0] == a.detail):
            for lo, hi in rs:
                print(f"       {lo:#x}..{hi:#x}")
    if a.json:
        a.json.write_text(json.dumps({
            "clashes": [{"key": list(k), "ranges": [[f"{lo:#x}", f"{hi:#x}"] for lo, hi in g["ranges"]],
                         "bytes": g["bytes"], "readers": sorted(g["readers"]), "pcs": g["wpcs"]} for k, g in cg.items()],
            "new": [{"key": list(k), "ranges": [[f"{lo:#x}", f"{hi:#x}"] for lo, hi in g["ranges"]],
                     "bytes": g["bytes"], "pcs": g["pcs"]} for k, g in ng.items()]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
