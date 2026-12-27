"""2026-12-26 (abcfast): the tables of scripts/prof_abc_runner.py's results (out/abc/*.json): per voice and % of the DSP frame.

    python scripts/prof_abc_report.py out/abc/*.json
"""

from __future__ import annotations

import json
import pathlib
import sys

FRAME = 666_667
VOICES = 16


def load(paths):
    runs = {}
    for p in paths:
        d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
        for r in d["runs"]:
            runs[(d["which"], r["case"])] = r
    return runs


def part(r, prefixes, key):
    return sum(v[key] for k, v in r["buckets"].items() if k.startswith(prefixes))


def stage(r, name, key):
    return part(r, (f"vc:{name}", f"vc-call:{name}"), key)


def pct(x):
    return f"{100 * x / FRAME:.2f} %"


def main() -> None:
    runs = load(sys.argv[1:])
    print("## Stock 1.12 image: Elektron's stages, per call (site to return), 16 voices")
    print("| case | stage | calls a block | table / call | unit / call | 16 voices, unit | of the frame |")
    for case in ("bare", "br", "srr", "over", "srr_post", "over_post"):
        r = runs.get(("stock", case))
        if not r:
            continue
        for k, v in sorted(r["buckets"].items()):
            if not k.startswith("stock:") or k.split(":", 1)[1] not in (
                    "bit reduction", "overdrive", "overdrive (post)", "rate reduction", "rate reduction (post)"):
                continue
            n = r["calls_a_block"].get(k.split(":", 1)[1], 0)
            print(f"| {case} | {k[6:]} | {n:.0f} | {v['table'] / n:.0f} | {v['unit'] / n:.0f} | {v['unit']:.0f} | {pct(v['unit'])} |")
    print()
    print("## 2.1 build: our chain's stages (DN2_CHAIN), 16 voices (two lanes at a time)")
    print("| case | BR table | BR unit | OVER table | OVER unit | SRR table | SRR unit | block unit | block - bare |")
    bare = runs.get(("build", "bare"))
    for case in ("bare", "br", "srr", "over", "srr_post", "over_post"):
        r = runs.get(("build", case))
        if not r:
            continue
        row = [stage(r, s, k) for s in ("bits", "over", "rate") for k in ("table", "unit")]
        d = r["block"]["unit"] - bare["block"]["unit"]
        print(f"| {case} | " + " | ".join(f"{x:.0f}" for x in row) + f" | {r['block']['unit']:.0f} | {d:+.0f} |")
    print()
    print("## 2.1 build: the swaps (the inserts' pass less the bare pass), 16 voices on track 0, slot A")
    print("| swap | amount | pass table | pass unit | per voice side, unit | voice sides | 16 voices, of the frame | block - bare (unit) |")
    ins = ("ins:", "ins-call:", "unit:")
    for (w, case), r in sorted(runs.items()):
        if w != "build" or "@" not in case:
            continue
        t = part(r, ins, "table") - part(bare, ins, "table")
        u = part(r, ins, "unit") - part(bare, ins, "unit")
        sides = r.get("pass_voice_runs", 0)
        d = r["block"]["unit"] - bare["block"]["unit"]
        typ, amount = case.split("@")
        print(f"| {typ} | {amount} | {t:.0f} | {u:.0f} | {u / sides if sides else 0:.0f} | {sides} | {pct(u)} | {d:+.0f} |")
    print()
    print("bare pass (no insert, no swap):", {k: round(part(bare, (k,), 'unit')) for k in ins},
          "stereo mask", bare.get("stereo_mask"))


if __name__ == "__main__":
    main()
