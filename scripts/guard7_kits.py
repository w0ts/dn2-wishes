"""guard7_kits.py: one-track panels for the DN2 check's phase 2 (claude/guard7, 2026-12-26).

For each of the seven machines, its dearest strike (S) and dearest held (H) setting from worst_settings.json (family mnm),
written as a one-track kit for worktrees/bench-plan/setup_nrpn.py (--tracks N --no-machine): the bench kit's own track
loaded first (it sets MODL / TYPE / ENGN), then every free knob of the setting turned.

    .venv/bin/python -B scripts/guard7_kits.py WORST.json BENCH_KITS_DIR OUTDIR
"""
from __future__ import annotations

import json
import pathlib
import sys

# machine -> (bench kit, track): the kits phase 1 measured
WHERE = {"SOPHIE STAK": ("bench-01", "11"), "SOPHIE KICK": ("bench-01", "16"), "PLAITS MDAL": ("bench-02", "9"),
         "VO-6": ("bench-03", "13"), "MD TRX-S2": ("bench-04", "14"), "MD EFM-SD": ("bench-04", "16"),
         "MD EFM-CB": ("bench-05", "4")}
FIXED = {"MODL", "TYPE", "ENGN"}


def panel_of(bench: dict, setting: dict) -> dict:
    out = {}   # MODL / TYPE / ENGN: the bench kit's KIT LOAD already set them
    for k in setting["knobs"]:
        if k["knob"] in FIXED or k["knob"].startswith("-"):
            continue
        out[k["knob"]] = {"page": k["page"], "enc": k["enc"], "value": int(k["value"])}
    return out


def main(argv: list[str]) -> int:
    worst = json.loads(pathlib.Path(argv[0]).read_text())["machines"]
    kits, outdir = pathlib.Path(argv[1]), pathlib.Path(argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    for name, (kit, track) in WHERE.items():
        if name not in worst:
            print(f"{name}: not in the worst settings")
            continue
        bench = json.loads((kits / f"{kit}.json").read_text())["tracks"][track]
        w = worst[name]
        for tag, key in (("S", "dearest_strike"), ("H", "dearest_held")):
            s = w[key][0]
            t = {**bench, "machine": f"{name} {tag}", "panel": panel_of(bench, s), "base_note": int(s["note"])}
            slug = name.replace(" ", "_").replace("-", "")
            doc = {"name": f"GUARD7 {name} {tag}", "about": f"worst {key} #1: strike {s['strike']}, held {s['held']} "
                   f"(host model; default {w['default']['strike']} / {w['default']['held']})", "tracks": {track: t}}
            (outdir / f"{slug}-{tag}.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
            print(f"{name} {tag}: T{track} on {kit}, note {s['note']:.0f}, strike {s['strike']:,} held {s['held']:,} "
                  f"(default {w['default']['strike']:,} / {w['default']['held']:,})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
