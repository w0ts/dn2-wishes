"""2.0 stage 4 (docs/design/dsp-load/plugins.md 10.1): what each machine group costs as a lamp, measured from the build's
own objects. Static: it reads csrc/waverider/sharc/{perc,perc2a,perc2b}.{asm,json} (the PERC machines) and, for the L2 map,
every object's json; nothing is assembled.

    python scripts/lamp_groups.py [OUT.json]            # in the bench container (dnfw.md.voice needs the MD OS file)
    python scripts/lamp_groups.py --object DIR NAME...   # whole objects of another tree (e.g. DN2-Rift's fascia), no import

Per group (md, mnm, dn2mk2, wishes): the machines' step bodies (each body once) and the helpers only the group's machines
reach (plugin_inventory's attribution) = the unit's code; the helpers the group shares with machines outside it (they
stay in the base, or become a lib); the relocations the unit needs if it is moved as ONE unit: every literal in the moved
code that carries a label's note and whose address is moved code (a branch, a return address), as
dnfw.waverider.reloc.code_relocs finds them once the code is one span; the literals pointing at base code (absolute, bound
by the base id); literals inside the moved code without a label's note (code_relocs would stop on them). Not counted
here: the unit's own dispatcher (4 x machines JUMPs, 4 table addresses) and the patched table JUMPs: `relocs_est` adds
them as plugins.md 10.1 counts them.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
SHARC = ROOT / "csrc" / "waverider" / "sharc"
NOTE = re.compile(r"//\s*(->|return address)")
HEX = re.compile(r"0x([0-9a-fA-F]+)")


def obj_spec(d: pathlib.Path, name: str) -> tuple[int, int, list[int], str]:
    spec = json.loads((d / f"{name}.json").read_text(encoding="utf-8"))
    offs = spec["instruction_offsets"]
    offs = json.loads(offs) if isinstance(offs, str) else list(offs)
    return int(spec["load_sw"], 16), len(bytes.fromhex(spec["object_parcels_be"])), offs, (d / f"{name}.asm").read_text(
        encoding="utf-8")


def instr_lines(text: str, offs: list[int], size: int) -> list[tuple[int, int, str]]:
    out, k = [], 0
    for line in text.splitlines():
        t = line.split("//", 1)[0].strip()
        if not t or t.startswith(".") or t.endswith(":"):
            continue
        out.append((offs[k], offs[k + 1] if k + 1 < len(offs) else size, line))
        k += 1
    return out


def literal_census(objs: dict[str, tuple], moved: dict[str, list[tuple[int, int]]]) -> dict:
    """MOVED: object -> byte ranges that leave the base. Each literal of a moved instruction: inside the moved code (a
    relocation), base code (absolute), or inside moved code with no label's note"""
    spans = [(objs[o][0] + a // 2, objs[o][0] + e // 2) for o, rs in moved.items() for a, e in rs]
    code_lo = min(objs[o][0] for o in objs)
    code_hi = max(objs[o][0] + objs[o][1] // 2 for o in objs)

    def inside(v: int) -> bool:
        return any(lo - 1 <= v < hi for lo, hi in spans)

    rel = base = unnoted = 0
    for o, rs in moved.items():
        sw, size, offs, text = objs[o]
        for s, _e, ln in instr_lines(text, offs, size):
            if not any(a <= s < e for a, e in rs):
                continue
            code = ln.split("//", 1)[0]
            for m in HEX.finditer(code):
                v = int(m.group(1), 16)
                noted = bool(NOTE.search(ln))
                if inside(v):
                    if noted:
                        rel += 1
                    else:
                        unnoted += 1
                elif noted and code_lo - 1 <= v <= code_hi:
                    base += 1
                elif noted:
                    base += 1
    return {"relocs": rel, "base_refs": base, "unnoted_inside": unnoted}


GROUPS = {
    "md": lambda n: n.startswith(("TRX-", "EFM-", "GND-", "PI-")),
    "mnm": lambda n: n in ("SID 6581", "DPRO-WAVE", "DPRO-DDRW", "DPRO-DENS", "VO-6"),
    "dn2mk2": lambda n: n.startswith("FM+"),
    "wishes": lambda n: n in ("SOPHIE", "TB303", "DRONE", "ANALOG2", "PLAITS", "DRUM", "JUNO"),
}
# (2.0 stage 4, the `wishes` lamp: one genie an engine, plugins.md 10.6) `--engines`: each of the seven engines a group of its
# own (what it shares with another engine is a shared helper then: it stays in the base)
ENGINES = ("SOPHIE", "TB303", "DRONE", "ANALOG2", "PLAITS", "DRUM", "JUNO")
ENGINE_GROUPS = {e: (lambda n, e=e: n == e) for e in ENGINES}


def groups(picks: dict | None = None) -> dict:
    import plugin_inventory as P                                  # noqa: PLC0415
    inv = P.dsp_machines()
    objs = {n: obj_spec(SHARC, n) for n in ("perc", "perc2a", "perc2b")}
    names = [m["name"] for m in inv["machines"]]
    pobjs = {n: P._object(n) for n in objs}                       # (text, offs, size, labels)
    anchor = re.compile(r"^wr_pk_(md_(render|trig|host|init)_(\d+|end|table)_\d+|sub_\w+)$")
    ranges: dict[str, tuple[str, int, int]] = {}
    for o, (_t, _offs, size, lab) in pobjs.items():
        marks = sorted((a, k) for k, a in lab.items() if anchor.match(k) or k.startswith(".wr_"))
        ends = [a for a, _k in marks[1:]] + [size]
        for (a, k), e in zip(marks, ends):
            if anchor.match(k):
                ranges[k] = (o, a, e)
    tables = {}
    for st in P.STEP_OBJ:
        for o, (text, *_r) in pobjs.items():
            lines = text.splitlines()
            hit = [j for j, ln in enumerate(lines) if re.match(rf"^wr_pk_md_{st}_table_\d+\.:", ln)]
            if hit:
                tables[st] = [P.REF.search(ln).group(1) for ln in lines[hit[0] + 1:hit[0] + 1 + len(names)]]
    helpers = {h["label"]: h for h in inv["helpers"]}
    out = {"machines": len(names), "objects": inv["objects"], "groups": {}}
    claimed: set[str] = set()
    for g, pick in (picks or GROUPS).items():
        members = [k for k, n in enumerate(names) if pick(n)]
        mset = {names[k] for k in members}
        bodies = {tables[st][k] for st in tables for k in members}
        outside_bodies = sorted(b for b in bodies if any(tables[st][j] == b for st in tables for j in range(len(names))
                                                         if j not in members))
        reach = set()
        for k in members:
            reach |= set(inv["machines"][k]["helpers"])
        own = sorted(h for h in reach if set(helpers[h]["owners"]) <= mset)
        shared = sorted(h for h in reach if h not in own)
        moved: dict[str, list[tuple[int, int]]] = {}
        for lab in sorted(bodies - set(outside_bodies)) + own:
            o, a, e = ranges[lab]
            moved.setdefault(o, []).append((a, e))
        claimed |= bodies | set(own)
        code = sum(e - a for rs in moved.values() for a, e in rs)
        census = literal_census(objs, moved)
        est = census["relocs"] + 4 * len(members) + 4 + 4 if len(members) > 1 else census["relocs"] + 4
        out["groups"][g] = {
            "machines": [names[k] for k in members], "code": code, "by_object": {o: sum(e - a for a, e in rs)
                                                                                  for o, rs in moved.items()},
            "own_helpers": {h: helpers[h]["bytes"] for h in own},
            "shared_helpers": {h: [helpers[h]["bytes"], helpers[h]["owners"]] for h in shared},
            "bodies_shared_outside": outside_bodies, **census, "relocs_est": est,
            "ranges": {o: sorted([a, e] for a, e in rs) for o, rs in moved.items()},
            "lamp_bytes_est": 64 + 24 * 2 + 4 * 8 + code + 4 * est + 12 * 7 + 72,
        }
    moved = {o: sum(r["by_object"].get(o, 0) for r in out["groups"].values()) for o in objs}
    out["left_in_base"] = {o: objs[o][1] - moved[o] for o in objs}
    out["l2"] = l2_map()
    return out


def l2_map() -> dict:
    """every object of ours by memory (from its json), and dsp.regions()' L2 areas with the gaps between them"""
    objs = []
    for p in sorted(SHARC.glob("*.json")):
        spec = json.loads(p.read_text(encoding="utf-8"))
        if "load_sw" not in spec:
            continue
        sw, n = int(spec["load_sw"], 16), len(bytes.fromhex(spec["object_parcels_be"]))
        if sw >= 0xB80000:
            objs.append({"object": p.stem, "mem": "L2", "lo": 0x20000000 + (sw - 0xB80000) * 2, "bytes": n})
        elif sw >= 0x800000:
            objs.append({"object": p.stem, "mem": "DDR", "lo": 0x80A00000 + (sw - 0x800000) * 2, "bytes": n})
        else:
            objs.append({"object": p.stem, "mem": "L1", "lo": sw * 2, "bytes": n})
    from dnfw.waverider import dsp                                 # noqa: PLC0415
    l2 = sorted((r[1], r[2], r[0]) for r in dsp.regions() if 0x20000000 <= r[1] < 0x20100000)
    gaps, at = [], dsp.L2_IMAGE_END
    for lo, hi, _w in l2:
        if lo > at:
            gaps.append((at, lo))
        at = max(at, hi)
    if dsp.L2_NOCACHE > at:
        gaps.append((at, dsp.L2_NOCACHE))
    return {"objects": objs, "regions": [[hex(lo), hex(hi), hi - lo, w] for lo, hi, w in l2],
            "gaps": [[hex(lo), hex(hi), hi - lo] for lo, hi in gaps], "free": sum(hi - lo for lo, hi in gaps),
            "image_end": hex(dsp.L2_IMAGE_END), "nocache": hex(dsp.L2_NOCACHE)}


def whole_objects(d: pathlib.Path, names: list[str]) -> dict:
    objs = {n: obj_spec(d, n) for n in names}
    moved = {n: [(0, objs[n][1])] for n in names}
    return {"objects": {n: objs[n][1] for n in names}, "code": sum(objs[n][1] for n in names),
            **literal_census(objs, moved)}


def main(argv: list[str]) -> int:
    if argv[:1] == ["--object"]:
        print(json.dumps(whole_objects(pathlib.Path(argv[1]), argv[2:]), indent=1))
        return 0
    engines = argv[:1] == ["--engines"]
    argv = argv[1:] if engines else argv
    out = groups(ENGINE_GROUPS if engines else None)
    text = json.dumps(out, indent=1)
    if argv:
        pathlib.Path(argv[0]).write_text(text, encoding="utf-8")
    for g, r in out["groups"].items():
        print(f"{g:8} {len(r['machines']):2} machines  code {r['code']:7,} B  relocs {r['relocs']:5}  (est. with "
              f"dispatch {r['relocs_est']:5})  base refs {r['base_refs']:4}  unnoted {r['unnoted_inside']}  shared helpers "
              f"{sum(v[0] for v in r['shared_helpers'].values()):,} B  lamp ~{r['lamp_bytes_est']:,} B")
    print("left in the base after all four groups move:", out["left_in_base"])
    print(f"L2 free today (gaps between our areas, image end to the non-cacheable window): {out['l2']['free']:,} B")
    for gp in out["l2"]["gaps"]:
        print("  gap", *gp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
