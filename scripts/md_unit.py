"""2.0 stage 4, the `md` lamp's stage 1 (docs/design/dsp-load/plugins.md 10.4): what MACHINEDRUM's unit is, measured from
this build's own objects. Static, nothing assembled; in the bench container (dnfw.md.voice needs the MD OS file).

    python scripts/md_unit.py [OUT.json]

From lamp_groups' `md` group (the 34 machines' step bodies and the helpers only they reach, by object):
  - the unit by object and by step (render / trig in perc, host in perc2a, init in perc2b);
  - every literal that points INTO the moved code, by where it sits: inside the moved code (a relocation; by source and
    target object, so a split by object can be costed), in a dispatch table's entry (replaced by the genie's stub), in
    other base code (would break: must be zero), in another unit (u_trxsd: TRX-SD's genie on type 58 jumps into helpers
    that leave with MD);
  - every literal in the moved code that points at base code, by the base label it names (bound by the base id);
  - MACHINEDRUM's machine indices in dnfw.md.voice.ALL (one 34-entry table in the unit if they are contiguous);
  - the L2 pool's blocks today and after the move (PERC's code shrinks by the unit's perc part; perc2a and perc2b keep
    the rest of their code).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
SHARC = ROOT / "csrc" / "waverider" / "sharc"
NOTE = re.compile(r"//\s*(?:->\s*|return address - 1:\s*)(\.?[\w.$]+?)\.?(?:\s|$)")
HEX = re.compile(r"0x([0-9a-fA-F]+)")
TABLE = re.compile(r"^wr_pk_md_(render|trig|host|init)_table_\d+\.:")


def code_objects() -> dict[str, tuple[int, int, list[int], str]]:
    """every code object of ours: name -> (load sw, bytes, instruction offsets, text)"""
    import lamp_groups as G
    out = {}
    for p in sorted(SHARC.glob("*.json")):
        spec = json.loads(p.read_text(encoding="utf-8"))
        if "load_sw" not in spec or not (SHARC / f"{p.stem}.asm").exists():
            continue
        out[p.stem] = G.obj_spec(SHARC, p.stem)
    return out


def table_lines(text: str) -> set[int]:
    """the line numbers of the md dispatch tables' entries (the JUMPs right after each table's label)"""
    out, inside = set(), False
    for i, ln in enumerate(text.splitlines()):
        t = ln.split("//", 1)[0].strip()
        if TABLE.match(t):
            inside = True
        elif inside and t.startswith("JUMP"):
            out.add(i)
        elif t and not t.startswith("."):
            inside = False
    return out


def is_instr(line: str) -> bool:
    t = line.split("//", 1)[0].strip()
    return bool(t) and not t.startswith(".") and not t.endswith(":")


def census(objs, spans_sw: dict[str, list[tuple[int, int]]]) -> dict:
    """the literals pointing into the moved code, and the moved code's literals pointing at base code"""
    flat = [(o, lo, hi) for o, rs in spans_sw.items() for lo, hi in rs]

    def where(v: int) -> str | None:
        for o, lo, hi in flat:
            if lo - 1 <= v < hi:
                return o
        return None

    code_lo = min(sw for sw, *_r in objs.values() if sw >= 0xB80000)
    code_hi = max(sw + n // 2 for sw, n, *_r in objs.values() if sw >= 0xB80000)
    internal: Counter = Counter()
    tables: Counter = Counter()
    inbound: dict[str, list[str]] = defaultdict(list)
    base_refs: Counter = Counter()
    for o, (sw, size, offs, text) in objs.items():
        tl = table_lines(text)
        rs = [(a, e) for a, e in ((2 * (lo - sw), 2 * (hi - sw)) for oo, lo, hi in flat if oo == o)]
        lines = text.splitlines()
        instr = [i for i, ln in enumerate(lines) if is_instr(ln)]
        idx = {ln_no: k for k, ln_no in enumerate(instr)}
        for i, ln in enumerate(lines):
            if i not in idx:
                continue
            s = offs[idx[i]]
            code = ln.split("//", 1)[0]
            moved_here = any(a <= s < e for a, e in rs)
            m = NOTE.search(ln)
            for h in HEX.finditer(code):
                v = int(h.group(1), 16)
                tgt = where(v)
                if tgt is not None and m:
                    if moved_here:
                        internal[(o, tgt)] += 1
                    elif i in tl:
                        tables[o] += 1
                    else:
                        inbound[o].append(f"{ln.strip()}")
                elif moved_here and m and code_lo - 1 <= v <= code_hi:
                    base_refs[re.sub(r"_\d+$", "_N", m.group(1))] += 1
    return {"internal": {f"{a}->{b}": n for (a, b), n in sorted(internal.items())},
            "relocs": sum(internal.values()), "table_entries": dict(tables),
            "inbound": {o: v for o, v in inbound.items()}, "base_refs": dict(base_refs.most_common()),
            "base_refs_total": sum(base_refs.values())}


def steps_by_object(md: dict) -> dict:
    """bytes of step bodies and helpers in each object"""
    import plugin_inventory as P
    out: dict = {}
    for o, rs in md["ranges"].items():
        _t, _offs, _size, lab = P._object(o)
        inv = {a: k for k, a in lab.items()}
        for a, e in rs:
            k = inv.get(a, "?")
            kind = "helper" if "_sub_" in k else next((st for st in ("render", "trig", "host", "init")
                                                       if f"_md_{st}_" in k), "other")
            out.setdefault(o, Counter())[kind] += e - a
    return {o: dict(c) for o, c in out.items()}


def pool(md: dict) -> dict:
    from dnfw.waverider import dsp, lou, loader as LD
    now = lou.blocks()
    perc = json.loads(dsp.CODE.read_text(encoding="utf-8"))
    sizes = {n: len(perc[n]["object_parcels_be"]) // 2 for n in ("perc", "perc2a", "perc2b")}
    moved = {o: sum(e - a for a, e in rs) for o, rs in md["ranges"].items()}
    left = {n: sizes[n] - moved.get(n, 0) for n in sizes}
    perc_end = dsp.PERC_L2_LOAD + left["perc"]
    lo_b = -(-(perc_end + lou.TAIL) // lou.PLACE_ALIGN) * lou.PLACE_ALIGN
    after_b = (lo_b, LD.LDR_DM)
    a2 = dsp.PERC_SPANS["perc2a"]
    # block A could grow over perc2a's span if perc2a's remaining code sat at its top (or moved into PERC's span)
    a_ext = (now[0][0], a2[0] + a2[1] - left["perc2a"] - lou.TAIL)
    return {"blocks_now": [[hex(lo), hex(hi), hi - lo] for lo, hi in now],
            "objects": sizes, "moved": moved, "left": left,
            "block_b_after": [hex(after_b[0]), hex(after_b[1]), after_b[1] - after_b[0]],
            "block_a_over_perc2a": [hex(a_ext[0]), hex(a_ext[1]), a_ext[1] - a_ext[0]],
            "perc2a_span": [hex(a2[0]), a2[1]], "perc2b_span": [hex(dsp.PERC_SPANS["perc2b"][0]), dsp.PERC_SPANS["perc2b"][1]],
            "unit_span_bytes": lou.span((sum(moved.values()) + 3) // 4)}


def trxsd(objs, spans_sw) -> dict:
    """u_trxsd's literals that point into the moved code: the helpers TRX-SD's genie would lose"""
    import plugin_inventory as P
    sw, size, offs, text = objs["u_trxsd"]
    flat = [(o, lo, hi) for o, rs in spans_sw.items() for lo, hi in rs]
    hits: Counter = Counter()
    for ln in text.splitlines():
        m = NOTE.search(ln)
        for h in HEX.finditer(ln.split("//", 1)[0]):
            v = int(h.group(1), 16)
            if m and any(lo - 1 <= v < hi for _o, lo, hi in flat) and not (sw - 1 <= v < sw + size // 2):
                hits[m.group(1)] += 1
    inv = P.dsp_machines()
    helpers = {h["label"]: h for h in inv["helpers"]}
    subs = {k for k in hits if "_sub_" in k}
    reach, todo = set(subs), list(subs)
    while todo:                                       # their own callees (moved too)
        s = todo.pop()
        o = helpers[s]["object"]
        t, offs2, size2, lab = P._object(o)
        a = lab[s]
        e = a + helpers[s]["bytes"]
        for st, _e, ln in P._lines_by_offset(t, offs2, size2):
            r = P.REF.search(ln)
            if a <= st < e and r and "_sub_" in r.group(1) and r.group(1) not in reach:
                reach.add(r.group(1))
                todo.append(r.group(1))
    return {"refs": dict(hits), "helpers_reached": {s: helpers[s]["bytes"] for s in sorted(reach)},
            "helper_bytes": sum(helpers[s]["bytes"] for s in reach), "u_trxsd_bytes": size}


def indices() -> dict:
    from dnfw.md import voice as V
    import lamp_groups as G
    names = [M.NAME for M in V.ALL]
    md = [k for k, n in enumerate(names) if G.GROUPS["md"](n)]
    return {"n_all": len(names), "md": md, "contiguous": md == list(range(md[0], md[-1] + 1)),
            "names": [names[k] for k in md], "genies": [getattr(g, "NAME", str(g)) for g in getattr(V, "GENIES", ())]}


def main(argv: list[str]) -> int:
    import lamp_groups as G
    g = G.groups()
    md = g["groups"]["md"]
    objs = code_objects()
    spans_sw = {o: [(objs[o][0] + a // 2, objs[o][0] + e // 2) for a, e in rs] for o, rs in md["ranges"].items()}
    out = {"code": md["code"], "by_object": md["by_object"], "by_step": steps_by_object(md),
           "own_helpers": md["own_helpers"], "shared_helpers": md["shared_helpers"],
           "bodies_shared_outside": md["bodies_shared_outside"], "lamp_groups_relocs": md["relocs"],
           "census": census(objs, spans_sw), "pool": pool(md), "trxsd": trxsd(objs, spans_sw), "indices": indices()}
    text = json.dumps(out, indent=1)
    if argv:
        pathlib.Path(argv[0]).write_text(text, encoding="utf-8")
    c = out["census"]
    print(f"md unit {out['code']:,} B by object {out['by_object']}  by step {out['by_step']}")
    print(f"relocations inside {c['relocs']} {c['internal']}; table entries {c['table_entries']}; "
          f"base refs {c['base_refs_total']}")
    print("inbound from other base code:", {o: len(v) for o, v in c["inbound"].items()})
    print("pool:", json.dumps(out["pool"]))
    print("u_trxsd into md:", json.dumps(out["trxsd"]))
    print("indices:", json.dumps(out["indices"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
