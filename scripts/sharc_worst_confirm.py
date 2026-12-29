# SPDX-License-Identifier: AGPL-3.0-or-later
"""2026-12-29 (2.2.0): the host model's dearest settings measured again in the SHARC runner (worst_settings.py's mnm family).

    python scripts/sharc_worst_confirm.py --image STOCK.syx --digikit DIGIKIT [--only NAME,..] [--file worst_settings.json]

For each machine of the mnm family in FILE: its default, its dearest strike and its dearest held setting (the first of
each list), each run in the runner on the section 7 the build ships (sharc_cost.py's set-up, Meter and cost: instructions
+ 4 x L2 + 10 x DDR accesses, docs/design/dsp-load/dsp-cost.md). The setting reaches the runner as the frame words the
model's harness wrote for it (worst_settings._mnm_setup, recorded slot by slot), the machine's type in the frame header,
the setting's note. Blocks 0..9, the note struck on block 1 and again on block 8 (sharc_cost.py's schedule):
strike = the dearer of blocks 1 and 2, held = the dearest of blocks 4..7. Each row gets "runner": {strike, held} beside the
model's, written back into FILE (the model ranks settings, the runner checks the model kept its rank; the DN2 decides).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

DC = __import__("dsp_cost")                # (after the path above: the scripts' own modules)
SC = __import__("sharc_cost")
W = __import__("worst_settings")

ROWS = ("default", "dearest_strike", "dearest_held")
HELD_B = SC.STEADY_B


def harness_words(name: str, knobs: list[int]) -> tuple[dict[int, int], int]:
    """the frame slot -> word the model's harness writes for NAME at KNOBS, and the machine's type"""
    from dnfw.md import voice as MDV
    from dnfw.mnm import machines as MM
    from dnfw.perc import live as PL
    from dnfw.perc import machines as PMx
    wrote: dict[int, int] = {}
    orig = PL.Harness._half

    def rec(self, off: int, value: int) -> None:
        orig(self, off, value)
        if self.t == 0 and off >= PMx.frame_offset(0) and (off - PMx.frame_offset(0)) % 2 == 0:
            wrote[(off - PMx.frame_offset(0)) // 2] = value & 0xFFFF
    PL.Harness._half = rec
    try:
        W._mnm_setup(name, knobs)
    finally:
        PL.Harness._half = orig
    eng = W.MNM[name][0]
    ty = 5 if eng == "MD" else MM.TYPES[MM.NAMES.index(eng)]
    assert eng != "MD" or len(MDV.MM.MACHINES) == PMx.N
    return wrote, ty


def measure(R, warm, sound, machines, counts, words: dict[int, int], ty: int, note: float) -> dict:
    meter = SC.Meter(R, counts)

    def fb(b):
        f = R.base_frame(sound, machines, t0=ty, note=int(round(note * 256)), trigger=b in SC.NOTES)
        for slot, w in words.items():
            f.param(0, slot, w)
        return f.to_bytes()
    rr = R.run_blocks(warm, fb, SC.BLOCKS, extra_hooks=meter.hooks())
    if not rr.get("ok", True):
        return {"error": str(rr.get("halt", "a block did not return"))}

    def cost(b: int) -> int:
        v = meter.blocks[b].get("voices", {}).get(0) if b < len(meter.blocks) else None
        return round(DC.est(v["total"])) if v else 0
    return {"strike": max(cost(b) for b in SC.START_B), "held": max(cost(b) for b in HELD_B)}


def _defaults(R, warm, sound, machines, counts, names: list[str], out: pathlib.Path, sha: str) -> int:
    """(--defaults) each machine at its defaults, note 60: the model's (strike, held) and the runner's, into OUT"""
    rows = json.loads(out.read_text()) if out.is_file() else {}
    for name in names:
        knobs = W.mnm_defaults(name)
        ms, mh = W.mnm_cost(name, knobs)
        words, ty = harness_words(name, knobs)
        got = measure(R, warm, sound, machines, counts, words, ty, W.NOTE)
        rows[name] = {"model": {"strike": ms, "held": mh}, "runner": got, "section7_sha256": sha}
        print(f"{name:14s} default model/runner  strike {ms:7,}/{got.get('strike', 0):7,}  held {mh:7,}/{got.get('held', 0):7,}",
              flush=True)
        out.write_text(json.dumps(rows, indent=1) + "\n")
    bad = [n for n, r in rows.items() if "error" in r["runner"]]
    print(("FAIL: " + ", ".join(bad)) if bad else f"PASS: {len(rows)} defaults measured", flush=True)
    return 1 if bad else 0


def main(argv=None) -> int:
    import sharc_waverider_m5 as R
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--file", type=pathlib.Path, default=W.FILE)
    ap.add_argument("--only", default="")
    ap.add_argument("--defaults", type=pathlib.Path, default=None,
                    help="measure only each --only machine at its defaults (note 60; no entry needed), the model beside, into this json")
    a = ap.parse_args(argv)
    doc = json.loads(a.file.read_text())
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    if a.defaults:
        names = [n for n in W.MNM if n in only]
    else:
        names = [n for n, e in doc["machines"].items() if e["family"] == "mnm" and (not only or n in only)]
    if only - set(names):
        raise SystemExit(f"not mnm machines of {a.file}: {sorted(only - set(names))}")
    DC._install()
    W._MNM_READY.append(True)
    dk = R.m1.Digikit(a.digikit)
    R.fx.bind(str(a.digikit / "tools"))
    R.m4.IMAGE = a.image
    stock = R.m1.dn2_section7(a.image)
    sound, machines = R.m4.init_sound(a.image)
    from dnfw.waverider import loader as LD
    img = R.Image(dk, LD.preloaded(R.dsp.section7(stock)))
    bad = []
    R.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, m2mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
        warm = R.init_on(snap, m2mach, R.Image(dk, img.stream), warm=True)
        counts, undo = R._count_memory()
        try:
            if a.defaults:
                return _defaults(R, warm, sound, machines, counts, names, a.defaults, img.sha)
            for name in names:
                t0 = time.time()
                e = doc["machines"][name]
                for key in ROWS:
                    row = e[key] if key == "default" else e[key][0]
                    words, ty = harness_words(name, [k["value"] for k in row["knobs"]])
                    got = measure(R, warm, sound, machines, counts, words, ty, row["note"])
                    row["runner"] = {**got, "section7_sha256": img.sha}
                    if "error" in got:
                        bad.append(f"{name} {key}: {got['error']}")
                ds, dh = e["dearest_strike"][0], e["dearest_held"][0]
                d = e["default"]
                print(f"{name:14s} model/runner  default {d['strike']:7,}/{d['runner'].get('strike', 0):7,} "
                      f"{d['held']:7,}/{d['runner'].get('held', 0):7,}   strike {ds['strike']:7,}/{ds['runner'].get('strike', 0):7,}"
                      f"   held {dh['held']:7,}/{dh['runner'].get('held', 0):7,}   ({time.time() - t0:.0f} s)", flush=True)
                a.file.write_text(json.dumps(doc, indent=1) + "\n")
        finally:
            undo()
    print(("FAIL: " + "; ".join(bad)) if bad else f"PASS: {len(names)} machines measured in the runner", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
