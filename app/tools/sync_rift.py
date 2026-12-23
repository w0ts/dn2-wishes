#!/usr/bin/env python3
"""Copy the facts of RIFT's ten machines (dn2-wishes 2.0's test lamps) into design/rift.json, which the app embeds.

Read from dn2-wishes' build code: each knob's record, range, default, label, long name and a choice's names, and the page
titles. No code and no drawing is copied. Ids and sound slots come from our own design/params.json, by record. Their
type numbers change when the machines are published: run this again then (obclient's machines.rs RIFT too).

    python3 tools/sync_rift.py [path/to/a dn2-wishes tree that has src/dnfw/rift]
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F_MIDDLE, F_UNUSED, F_GAIN = 1, 2, 4        # dnfw.rift.pagetab's flags


def ids_by_record() -> dict[int, tuple[str, int]]:
    d = json.loads((ROOT / "design/params.json").read_text())
    out: dict[int, tuple[str, int]] = {}
    for m in d["machines"].values():
        for p in m["params"]:
            got = out.setdefault(p["record"], (p["id"], p["slot"]))
            if got != (p["id"], p["slot"]):
                raise ValueError(f"record {p['record']}: two ids, {got} and {p['id']}")
    return out


def record_value(knob: int, top: int) -> int:
    """the record's value for a knob 0..127 over 0..top: the one that reads back nearest to it"""
    return min(range(top + 1), key=lambda v: (abs((v * 254 + top) // (2 * top) - knob), v))


def machine(desc, module, controls, ids) -> dict:
    pages = list(module.PAGES.values())
    place = {c: (n, k) for n, p in enumerate(pages) for k, c in enumerate(p)}
    params = []
    for k, (ctl, label, _glyph, flags) in zip(desc.knobs, controls, strict=True):
        if label == "-":            # a place without a knob (CHORUS)
            continue
        pid, slot = ids[k.record]
        page, at = place[ctl]
        p = {"id": pid, "record": k.record, "slot": slot, "short": label, "name": module.LONG_NAMES.get(ctl, label),
             "min": 0, "max": k.top, "default": record_value(k.default, k.top), "knob": f"{page + 1}{'ABCDEFGH'[at % 8]}"}
        if k.choices:
            p["choices"] = list(k.choices)
        for bit, word in ((F_MIDDLE, "middle"), (F_UNUSED, "unused"), (F_GAIN, "gain")):
            if flags & bit:
                p[word] = True
        params.append(p)
    return {"name": module.LONG, "whose": "RIFT (De-Pattern), in Wishes", "pages": [t.split(" ", 1)[1] for t in module.PAGES], "params": params}


def relabelled(m: dict, at: int, names: list[tuple[str, str]]) -> list[dict]:
    """M's knobs with other labels and long names from knob AT on"""
    out = [dict(p) for p in m["params"]]
    for p, (short, name) in zip(out[at:], names):
        p["short"], p["name"] = short, name
    return out


def selector(m: dict, by: dict[str, list[dict]]) -> None:
    first = m["params"][0]
    m["selector"] = {"id": first["id"], "short": first["short"], "choices": list(by)}
    m["params_by_type"] = by


def main() -> int:
    wishes = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "dn2-wishes/worktrees/rift10")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(wishes / "src"))
    from dnfw.rift import desc, pagetab
    from dnfw.rift.ligature import wire
    ids, mods, out = ids_by_record(), pagetab.modules(), {}
    for d in desc.all_descs():
        out[d.type] = machine(d, mods[d.engine], pagetab.controls(d.engine), ids)
    J, L = mods["junction"], mods["ligature"]
    jm, lm = out[J.TYPE], out[L.TYPE]
    selector(jm, {t: relabelled(jm, 4, [(o, J.OWN_LONG[o]) for o in J.OWN[t]]) for t in J.TYPES})
    by = {}
    for name, words in zip(L.PATCH_NAMES, wire.factory(), strict=True):
        labels = []
        for b in range(wire.NB):
            kind = wire.TYPE_NAMES.get(words[2 * b] & 0xFF)
            for s in (0, 1):
                setting = L.TYPE_SETS[kind][s] if kind else "---"
                labels.append((L.BLOCK_CHARS[b] + setting, f"Block {b + 1}: {L.TYPE_LONG[kind]} {setting}" if kind else f"Block {b + 1}: empty"))
        by[name] = relabelled(lm, 8, labels)
    selector(lm, by)
    head = subprocess.run(["git", "-C", str(wishes), "log", "-1", "--format=%h %cs"], capture_output=True, text=True, check=True).stdout.strip()
    text = json.dumps({"source": f"dn2-wishes src/dnfw/rift ({head})", "machines": out}, indent=1, ensure_ascii=True)
    (ROOT / "design/rift.json").write_text(text + "\n")
    print(f"design/rift.json: {len(out)} machines, {sum(len(m['params']) for m in out.values())} knobs, {len(text)} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
