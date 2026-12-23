"""The plugin inventory (docs/design/dsp-load/plugins.md, branch claude/dsp-ondemand): what each machine, filter, insert
and swap of ours costs, measured from the build's own objects.

    python scripts/plugin_inventory.py OUTDIR [--cf]        # in the bench container, from the repository root
    DNFW_MOD_DATE=YYYY-MM-DD python scripts/plugin_inventory.py OUTDIR --cf-only   # the ColdFire part alone (cf.json)

  dsp_machines   each PERC machine's step bodies (render, trig: perc.asm; host: perc2a.asm; init: perc2b.asm) by their
                 labels' byte offsets (csrc/waverider/sharc/*.json instruction_offsets); a body another machine shares
                 (the dispatch tables' JUMPs) is counted once, at its first machine; each helper (wr_pk_sub_*) with the
                 machines whose bodies reach it (CALL / JUMP, transitively): one machine = its own, more = shared
  dsp_types      inserts, A2 filter models, FILTER 2: each type's bytes as the object's size with the type built minus
                 without it (the generators re-run with the type out of BUILT, resolved by selas): what leaving that
                 type out of the base saves. Not yet: the post inserts (CHOR, WIDE) and the bus inserts (FDN8, XDLY),
                 whose types are not in that set; TAPE's removal fails an assertion in the generator
  regions        every DSP memory area of ours (dnfw.waverider.dsp.regions), with its bytes
  cf (--cf)      the ColdFire C chunk linked again with a map (-Wl,-Map): every input section's bytes and its source

Writes OUTDIR/inventory.json (and cf.json) and prints the tables. Run it in a copy of the tree: it is not checked that
the generators it re-runs leave the tree untouched.
"""
from __future__ import annotations

import importlib
import json
import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
SHARC = ROOT / "csrc" / "waverider" / "sharc"
STEP_OBJ = {"render": "perc", "trig": "perc", "host": "perc2a", "init": "perc2b"}
REF = re.compile(r"//\s*-> (wr_\w+)\.")


def _object(name: str) -> tuple[str, list[int], int, dict[str, int]]:
    import sharc_resolve_jumps as R                               # noqa: PLC0415
    text = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    offs = spec["instruction_offsets"]
    size = len(bytes.fromhex(spec["object_parcels_be"]))
    lab = {k: (offs[i] if i < len(offs) else size) for k, i in R.labels(text).items()}
    return text, offs, size, lab


def _lines_by_offset(text: str, offs: list[int], size: int) -> list[tuple[int, int, str]]:
    """(start byte, end byte, line) of each instruction line"""
    out, k = [], 0
    for line in text.splitlines():
        t = line.split("//", 1)[0].strip()
        if not t or t.startswith(".") or t.endswith(":"):
            continue
        out.append((offs[k], offs[k + 1] if k + 1 < len(offs) else size, line))
        k += 1
    return out


def dsp_machines() -> dict:
    from dnfw.md import voice as V                                # noqa: PLC0415
    names = [M.NAME for M in V.ALL]
    objs = {n: _object(n) for n in ("perc", "perc2a", "perc2b") if (SHARC / f"{n}.json").exists()}
    anchor = re.compile(r"^wr_pk_(md_(render|trig|host|init)_(\d+|end|table)_\d+|sub_\w+)$")
    ranges: dict[tuple[str, str], tuple[int, int]] = {}            # (object, label) -> bytes
    for o, (text, offs, size, lab) in objs.items():
        marks = sorted((a, k) for k, a in lab.items() if anchor.match(k) or k.startswith(".wr_"))
        ends = [a for a, _k in marks[1:]] + [size]
        for (a, k), e in zip(marks, ends):
            if anchor.match(k):
                ranges[(o, k)] = (a, e)
    body = {}                                                      # (step, k) -> label of its own body
    table_targets: dict[str, list[str]] = {}
    for st in STEP_OBJ:                                            # the dispatch tables (in whichever span holds them)
        lines = next(ln for o in objs for ln in [objs[o][0].splitlines()]
                     if any(re.match(rf"^wr_pk_md_{st}_table_\d+\.:", x) for x in ln))
        i = next(j for j, ln in enumerate(lines) if re.match(rf"^wr_pk_md_{st}_table_\d+\.:", ln))
        tg = [REF.search(ln).group(1) for ln in lines[i + 1:i + 1 + len(names)]]
        table_targets[st] = tg
        for k, lab_k in enumerate(tg):
            body[(st, k)] = lab_k

    where = {k: o for (o, k) in ranges}

    def refs(o: str, a: int, e: int) -> set[str]:
        text, offs, size, _lab = objs[o]
        return {m.group(1) for s, _e, ln in _lines_by_offset(text, offs, size) if a <= s < e
                for m in [REF.search(ln)] if m and "_sub_" in m.group(1)}

    subs = {k: (o, ranges[(o, k)]) for (o, k) in ranges if "_sub_" in k}
    sub_refs = {k: refs(o, a, e) for k, (o, (a, e)) in subs.items()}
    machines = []
    owners: dict[str, set[str]] = {k: set() for k in subs}
    for k, nm in enumerate(names):
        row = {"index": k, "name": nm, "steps": {}, "shared_with": {}}
        reach: set[str] = set()
        for st in STEP_OBJ:
            lab_k = body[(st, k)]
            o = where[lab_k]
            first = table_targets[st].index(lab_k)
            a, e = ranges[(o, lab_k)]
            if first == k:
                row["steps"][st] = e - a
            else:
                row["steps"][st] = 0
                row["shared_with"][st] = names[first]
            reach |= refs(o, a, e)
        todo = list(reach)
        while todo:
            s = todo.pop()
            for t in sub_refs.get(s, ()):
                if t not in reach:
                    reach.add(t)
                    todo.append(t)
        row["helpers"] = sorted(reach)
        for s in reach:
            owners[s].add(nm)
        machines.append(row)
    helpers = []
    for s, (o, (a, e)) in sorted(subs.items(), key=lambda kv: -(kv[1][1][1] - kv[1][1][0])):
        helpers.append({"label": s, "object": o, "bytes": e - a, "owners": sorted(owners[s])})
    for row in machines:
        row["own_helpers"] = sum(h["bytes"] for h in helpers if h["owners"] == [row["name"]])
        row["code"] = sum(row["steps"].values()) + row["own_helpers"]
    totals = {o: objs[o][2] for o in objs}
    return {"machines": machines, "helpers": helpers, "objects": totals}


# -- leave one type out ------------------------------------------------------------------------------------------------

def _resolved_size(text: str, at: int) -> int:
    import sharc_resolve_jumps as R                               # noqa: PLC0415
    with tempfile.TemporaryDirectory() as tmp:
        _t, be, _offs = R.resolve(text, at, pathlib.Path(tmp))
    return len(be)


def _loo(label: str, design, attr: str, types: dict[int, str], make) -> dict:
    """each type of design.<attr>: the object's bytes with it minus without it"""
    full_set = tuple(getattr(design, attr))
    out = {"object": label, "full": None, "types": {}}
    try:
        out["full"] = _resolved_size(*make())
    except Exception as e:                                         # noqa: BLE001
        out["error"] = f"full: {e!r}"[:300]
        return out
    for t in full_set:
        setattr(design, attr, tuple(x for x in full_set if x != t))
        try:
            out["types"][types.get(t, str(t))] = out["full"] - _resolved_size(*make())
        except Exception as e:                                     # noqa: BLE001
            out["types"][types.get(t, str(t))] = f"error: {e!r}"[:200]
        finally:
            setattr(design, attr, full_set)
    return out


def dsp_types() -> list[dict]:
    from dnfw.waverider import dsp                                # noqa: PLC0415
    D = importlib.import_module("dnfw.inserts.design")
    P = importlib.import_module("dnfw.inserts.program")
    POST = importlib.import_module("dnfw.inserts.post")
    BUS = importlib.import_module("dnfw.inserts.bus")
    AD = importlib.import_module("dnfw.engines.analog2.filters.design")
    AP = importlib.import_module("dnfw.engines.analog2.filters.program")
    F2 = importlib.import_module("dnfw.filter2.design")
    ins_names = dict(enumerate("OFF FUZZ TAPE FOLD CHOR WIDE HARM FDN8 XDLY SUB DIST GATER RING JUNO RECT FLNG FILT".split()))
    out = [
        _loo("inserts.asm", D, "BUILT", ins_names,
             lambda: (P.program(dsp.A2F_SW if AD.BUILT_MODELS else dsp.PING_SW), dsp.INS_SW)),
    ]
    a2_names = {t: n for t, n in getattr(AD, "NAMES", {}).items()} if isinstance(getattr(AD, "NAMES", None), dict) else {}
    out.append(_loo("a2f.asm", AD, "BUILT_MODELS", a2_names,
                    lambda: (AP.program(F2.CAP_SW if F2.BUILT else dsp.PING_SW), dsp.A2F_SW)))
    return out


def regions() -> list[dict]:
    from dnfw.waverider import dsp                                # noqa: PLC0415
    out = []
    for r in dsp.regions():
        what, lo, hi = r[0], r[1], r[2]
        parent = r[3] if len(r) > 3 else ""
        mem = "L1" if lo < 0x400000 else "L2" if lo < 0x20100000 else "DDR"
        out.append({"what": what, "lo": lo, "hi": hi, "bytes": hi - lo, "mem": mem, "in": parent})
    return out


# -- the ColdFire C chunk, linked again with a map ------------------------------------------------------------------------

MAPLINE = re.compile(r"^\s*(\.[\w.$]+)?\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+\.o)\s*$")


def _parse_map(text: str) -> list[dict]:
    out, pend = [], None
    for line in text.splitlines():
        m = re.match(r"^\s(\.[\w.$]+)\s*$", line)
        if m:
            pend = m.group(1)
            continue
        m = MAPLINE.match(line)
        if m:
            sec = m.group(1) or pend
            pend = None
            n = int(m.group(3), 16)
            if sec and n and not sec.startswith((".debug", ".comment", ".rela", ".note")):
                obj = pathlib.Path(m.group(4)).name
                out.append({"section": sec, "addr": int(m.group(2), 16), "bytes": n,
                            "source": re.sub(r"^\d+_", "", obj)[:-2]})
            continue
        pend = None
    return out


def cf(outdir: pathlib.Path) -> dict:
    from dnfw.patch import cbuild                                 # noqa: PLC0415
    maps: list[pathlib.Path] = []
    run0 = cbuild.CToolchain.run

    def run(self, argv, arguments):
        args = list(arguments)
        if "-T" in args and any(str(a).endswith("out.elf") for a in args):
            mp = outdir / f"cf_{len(maps)}.map"
            maps.append(mp)
            args.append(f"-Wl,-Map={self.path_for(mp)}")
        return run0(self, argv, args)

    cbuild.CToolchain.run = run
    GW = importlib.import_module("gen_waverider_code")            # (its inputs: stock 1.12's section 3)
    CF = importlib.import_module("dnfw.waverider.coldfire")
    stock = GW.load(GW.read_image(GW.STOCK)).container.find(3).unpack()
    CF.compose(stock, GW.assemble, GW.cpage.compile_page)
    cbuild.CToolchain.run = run0
    out = {}
    for mp in maps:
        secs = _parse_map(mp.read_text(errors="replace"))
        if not secs:
            continue
        lo = min(s["addr"] for s in secs)
        by_src: dict[str, int] = {}
        for s in secs:
            by_src[s["source"]] = by_src.get(s["source"], 0) + s["bytes"]
        out[f"{lo:#x}"] = {"total": sum(s["bytes"] for s in secs), "by_source": dict(sorted(by_src.items(),
                           key=lambda kv: -kv[1])), "sections": secs}
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    outdir = pathlib.Path(argv[0])
    outdir.mkdir(parents=True, exist_ok=True)
    if "--cf-only" in argv:
        c = cf(outdir)
        (outdir / "cf.json").write_text(json.dumps(c, indent=1) + "\n", encoding="utf-8")
        for base, x in c.items():
            print("== cf", base, x["total"])
            for k, v in list(x["by_source"].items())[:80]:
                print(f"   {v:7} {k}")
        return 0
    inv = {"dsp_machines": dsp_machines()}
    m = inv["dsp_machines"]
    print("== machines (bytes): render trig host init own-helpers = code; shared")
    for r in sorted(m["machines"], key=lambda r: -r["code"]):
        s = r["steps"]
        print(f"{r['index']:3} {r['name']:12} {s['render']:6} {s['trig']:5} {s['host']:5} {s['init']:5} "
              f"{r['own_helpers']:5} = {r['code']:6}  {r['shared_with'] or ''}")
    print("== helpers shared by more than one machine")
    for h in m["helpers"]:
        if len(h["owners"]) != 1:
            print(f"{h['bytes']:5} {h['label']:32} {h['object']:7} {len(h['owners'])}: {', '.join(h['owners'])[:120]}")
    inv["regions"] = regions()
    inv["dsp_types"] = dsp_types()
    for t in inv["dsp_types"]:
        print("==", t["object"], t.get("full"), t.get("error", ""))
        for k, v in t["types"].items():
            print(f"   {k:8} {v}")
    (outdir / "inventory.json").write_text(json.dumps(inv, indent=1) + "\n", encoding="utf-8")
    if "--cf" in argv:
        inv["cf"] = cf(outdir)
        for base, c in inv["cf"].items():
            print("== cf", base, c["total"])
            for k, v in list(c["by_source"].items())[:60]:
                print(f"   {v:7} {k}")
    (outdir / "inventory.json").write_text(json.dumps(inv, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
