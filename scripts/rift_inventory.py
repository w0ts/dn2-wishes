"""2.0, the `rift` lamp's stage 1 (docs/design/dsp-load/plugins.md 10.6): what RIFT's machines are on the DSP, measured
from DN2-Rift's own generated objects. Static: it reads DN2-Rift's csrc/waverider/sharc/{fascia,smear,...}.{asm,json};
nothing is assembled and nothing of DN2-Rift is imported.

    python scripts/rift_inventory.py RIFT_TREE [OUT.json]

RIFT_TREE is a checkout of DN2-Rift (w0ts/DN2-Rift, branch multitone-112, 2fd901ac). fascia.asm is ONE program, `wr_fsc`
(DN2-Rift's dnfw.fascia.program.program): a walk over the 16 voice slots that dispatches on the slot's machine type to
ten engines, each inside DN2-Rift's frame guard (`perc.guard.around`), then GLASS's walk, the A2 filters' call, the
sanitizer, and a JUMP to the shared tail. Its labels name the parts:

- the walk: `wr_fsc.` .. the routines; inside it one block per engine, from its dispatch label (`wr_fs_organ_N.`,
  `wr_fs_silt_N.` ...) to the next one; FASCIA's own guard block is the walk's code between the dispatch and ORGAN's;
- the routines (`wr_fs_rt_<name>.`), by prefix: none (FASCIA's), o_ ORGAN, s_ SILT, l_ LIGATURE, j_ JUNCTION,
  c_ CONTOUR, st_ STRATA, sp_ SPALL, cn_ CONTACT, ch_ CHORUS, g_ GLASS;
- the leaves (`wr_fs_sub_<name>.`): owned by every engine whose code reaches them (transitive CALL / JUMP).

Per engine: its own code (walk block + routines + the leaves only it reaches), the leaves it shares, the jumps out of
fascia.asm (into DN2-Rift's base: the shared tail, a2f), the literals that would need relocation if the engine's code
moved as one unit (a branch or a return address into its own code: `// ->` or `// return address` notes), and every
data address it names, by area (DN2-Rift's layout: dsp.py's L1 REGION, the L2 state, the MNM scratch, DDR).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

NOTE = re.compile(r"//\s*(->|return address)")
TARGET = re.compile(r"//\s*->\s*(\S+?)\.?$")
RETADDR = re.compile(r"return address - 1:\s*(\S+?)\.?\s*-\s*1")
LABEL = re.compile(r"^([A-Za-z_.][A-Za-z0-9_.]*)\.?:\s*$")
HEX = re.compile(r"(-?)0x([0-9a-fA-F]+)")

ENGINES = {                                  # name: (machine type on multitone-112, walk dispatch label, routine prefix)
    "FASCIA": (36, None, "rt_"),
    "ORGAN": (37, "organ", "rt_o_"),
    "SILT": (38, "silt", "rt_s_"),
    "LIGATURE": (39, "lig", "rt_l_"),
    "JUNCTION": (40, "res", "rt_j_"),
    "CONTOUR": (41, "ctr", "rt_c_"),
    "SPALL": (42, "spl", "rt_sp_"),
    "STRATA": (47, "stra", "rt_st_"),
    "CONTACT": (43, "cnt", "rt_cn_"),
    "CHORUS": (44, "chr", "rt_ch_"),
}
WALK_ORDER = ["organ", "silt", "lig", "res", "ctr", "spl", "stra", "cnt", "chr", "gskipped"]


def obj(d: pathlib.Path, name: str) -> tuple[int, int, list[int], list[str]]:
    spec = json.loads((d / f"{name}.json").read_text(encoding="utf-8"))
    offs = spec["instruction_offsets"]
    offs = json.loads(offs) if isinstance(offs, str) else list(offs)
    return (int(spec["load_sw"], 16), len(bytes.fromhex(spec["object_parcels_be"])), offs,
            (d / f"{name}.asm").read_text(encoding="utf-8").splitlines())


def parse(lines: list[str], offs: list[int], size: int) -> tuple[list[dict], dict[str, int]]:
    """every instruction: its byte span, its text; every label: the index of the next instruction"""
    ins, labels, k = [], {}, 0
    for ln in lines:
        t = ln.split("//", 1)[0].strip()
        m = LABEL.match(ln.strip())
        if m:
            labels[m.group(1).rstrip(".")] = k
            continue
        if not t or t.startswith("."):
            continue
        ins.append({"a": offs[k], "e": offs[k + 1] if k + 1 < len(offs) else size, "line": ln})
        k += 1
    return ins, labels


def base_name(label: str) -> str:
    return re.sub(r"_\d+$", "", label)


def area(v: int) -> str:
    """DN2-Rift's areas (its dsp.py): what an engine's data address names"""
    if v < 0:
        v &= 0xFFFFFFFF
    if 0x2DD600 <= v < 0x2E7000:
        return "L1 REGION (DN2-Rift's shared L1 words: guard, scratch, tables)"
    if 0x200000 <= v < 0x300000:
        return "L1 other"
    if 0x20098400 <= v < 0x20098400 + 8 * 0xF80 or 0x200A9400 <= v < 0x200A9400 + 8 * 0xF80:
        return "L2 FASCIA voice state (16 x 3,968 B)"
    if 0x200A4000 <= v < 0x200A8000:
        return "L2 MNM scratch (DN2-Rift's PERC words: ORDER, RESTS, cost, strikes)"
    if 0x20000000 <= v < 0x20100000:
        return "L2 other"
    if 0x80000000 <= v < 0x90000000 or 0x8B000000 <= v:
        return "DDR"
    return ""


def main(argv: list[str]) -> int:
    tree = pathlib.Path(argv[0])
    d = tree / "csrc" / "waverider" / "sharc"
    sw, size, offs, lines = obj(d, "fascia")
    ins, labels = parse(lines, offs, size)
    by_base: dict[str, list[str]] = {}
    for lab in labels:
        by_base.setdefault(base_name(lab), []).append(lab)
    starts = sorted((labels[lab], lab) for lab in labels)

    # the parts, as instruction index ranges
    rt_first = min(labels[lab] for lab in labels if lab.startswith("wr_fs_rt_"))
    sub_first = min(labels[lab] for lab in labels if lab.startswith("wr_fs_sub_"))
    walk_marks = {w: labels[by_base[f"wr_fs_{w}"][0]] for w in WALK_ORDER}
    disp_last = walk_marks["organ"]
    parts: dict[str, list[tuple[int, int]]] = {e: [] for e in ENGINES}
    order = sorted((v, k) for k, v in walk_marks.items())
    for (a, w), (b, _w2) in zip(order, order[1:] + [(rt_first, "")]):
        eng = next((e for e, (_t, lab, _p) in ENGINES.items() if lab == w), None)
        if eng:
            parts[eng].append((a, b))
    # FASCIA's guard block: from the dispatch's last JUMP (to `other`) to ORGAN's label
    other_jump = max(i for i in range(disp_last) if "-> wr_fs_other" in ins[i]["line"])
    parts["FASCIA"].append((other_jump + 1, disp_last))
    walk_shared = [(0, other_jump + 1), (walk_marks["gskipped"], rt_first)]
    rts = sorted((labels[lab], lab) for lab in labels if lab.startswith("wr_fs_rt_") and labels[lab] >= rt_first
                 and re.match(r"^wr_fs_rt_[a-z0-9_]+$", lab) and not re.search(r"_\d+$", lab))
    rt_ends = [a for a, _l in rts[1:]] + [sub_first]
    rt_owner: dict[str, str] = {}
    for (a, lab), e in zip(rts, rt_ends):
        name = lab[len("wr_fs_"):]
        eng = max((x for x in ENGINES if name.startswith(ENGINES[x][2])), key=lambda x: len(ENGINES[x][2]))
        if name.startswith("rt_g_"):
            eng = "GLASS"
        parts.setdefault(eng, []).append((a, e))
        rt_owner[lab] = eng
    subs = sorted((labels[lab], lab) for lab in labels if lab.startswith("wr_fs_sub_") and not re.search(r"_\d+$", lab))
    sub_ends = [a for a, _l in subs[1:]] + [len(ins)]
    sub_rng = {lab: (a, e) for (a, lab), e in zip(subs, sub_ends)}

    def label_at(i: int) -> str:
        return max(((a, lab) for a, lab in starts if a <= i), default=(0, ""))[1]

    def targets(rng: list[tuple[int, int]]) -> set[str]:
        out = set()
        for a, b in rng:
            for i in range(a, b):
                m = TARGET.search(ins[i]["line"])
                if m:
                    out.add(m.group(1).rstrip("."))
        return out

    def sub_of(lab: str) -> str | None:
        if lab in sub_rng:
            return lab
        i = labels.get(lab)
        if i is None:
            return None
        return next((s for s, (a, e) in sub_rng.items() if a <= i < e), None)

    reach: dict[str, set[str]] = {}
    for eng, rng in parts.items():
        seen, todo = set(), list(targets(rng))
        while todo:
            s = sub_of(todo.pop())
            if s and s not in seen:
                seen.add(s)
                todo += list(targets([sub_rng[s]]))
        reach[eng] = seen
    owners = {s: sorted(e for e in reach if s in reach[e]) for s in sub_rng}

    def nbytes(rng: list[tuple[int, int]]) -> int:
        return sum(ins[b - 1]["e"] - ins[a]["a"] for a, b in rng if b > a)

    lo_sw, hi_sw = sw, sw + size // 2
    out: dict = {"tree": str(tree), "fascia_bytes": size, "fascia_sw": hex(sw), "engines": {}}
    for eng, rng in parts.items():
        own = sorted(s for s in reach[eng] if owners[s] == [eng])
        shared = sorted(s for s in reach[eng] if len(owners[s]) > 1)
        full = rng + [sub_rng[s] for s in own]
        rel = base = 0
        ext: dict[str, int] = {}
        data: dict[str, set[int]] = {}
        for a, b in full:
            for i in range(a, b):
                ln = ins[i]["line"]
                code = ln.split("//", 1)[0]
                noted = bool(NOTE.search(ln))
                for m in HEX.finditer(code):
                    v = int(m.group(2), 16) * (-1 if m.group(1) else 1)
                    if noted:
                        if lo_sw - 1 <= v < hi_sw:
                            rel += 1
                        else:
                            base += 1
                    elif re.search(r"\bJUMP\b|\bCALL\b", code) and not noted:
                        ext[hex(v)] = ext.get(hex(v), 0) + 1
                    else:
                        ar = area(v)
                        if ar:
                            data.setdefault(ar, set()).add(v & 0xFFFFFFFF)
        out["engines"][eng] = {
            "type": ENGINES.get(eng, (None,))[0], "code_own": nbytes(full),
            "walk_block": nbytes([r for r in rng if r[0] < rt_first]),
            "routines": nbytes([r for r in rng if r[0] >= rt_first]),
            "leaves_own": {s: nbytes([sub_rng[s]]) for s in own},
            "leaves_shared": {s: nbytes([sub_rng[s]]) for s in shared},
            "relocs_inside_fascia": rel, "base_code_refs": base, "jumps_out": ext,
            "data_areas": {k: len(v) for k, v in sorted(data.items())},
            "data_spans": {k: [hex(min(v)), hex(max(v))] for k, v in sorted(data.items())},
        }
    shared_all = {s: [nbytes([sub_rng[s]]), owners[s]] for s in sub_rng if len(owners[s]) > 1}
    out["leaves_shared"] = shared_all
    out["leaves_shared_bytes"] = sum(v[0] for v in shared_all.values())
    out["leaves_unowned"] = {s: nbytes([sub_rng[s]]) for s in sub_rng if not owners[s]}
    out["walk_shared_bytes"] = nbytes(walk_shared)
    others = {}
    for name in ("smear", "mverb", "route", "pvmix", "perc", "smp", "a2f", "ping"):
        if (d / f"{name}.json").exists():
            s2, n2, _o, _l = obj(d, name)
            others[name] = {"bytes": n2, "sw": hex(s2)}
    out["other_objects"] = others
    text = json.dumps(out, indent=1, default=sorted)
    if len(argv) > 1:
        pathlib.Path(argv[1]).write_text(text, encoding="utf-8")
    print(f"fascia.asm {size:,} B at sw {sw:#x}; the walk's shared code {out['walk_shared_bytes']:,} B; "
          f"leaves shared by 2+ engines {out['leaves_shared_bytes']:,} B")
    for eng, r in out["engines"].items():
        print(f"{eng:9} type {str(r['type']):>4}  own {r['code_own']:7,} B (walk {r['walk_block']:6,}, routines "
              f"{r['routines']:7,}, own leaves {sum(r['leaves_own'].values()):5,})  shared leaves "
              f"{sum(r['leaves_shared'].values()):5,} B  relocs {r['relocs_inside_fascia']:5}  out {r['jumps_out']}  "
              f"data {r['data_areas']}")
    print("unowned leaves:", out["leaves_unowned"])
    print("other objects:", others)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
