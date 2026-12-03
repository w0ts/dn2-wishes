"""The play mode on the [PTN] / [SONG] keys' LEDs (csrc/modeled/led.c, docs/research/coldfire/leds.md): part of the
gate's `cue` step (the LED step on the coupled emulator).

    emu_modeled.py --build BUILD.syx --stock-image STOCK.syx --snapshot S [--json OUT]

The same key sequence runs twice from the same snapshot: stock 1.12 alone (the control), then the build. In each state
the LedManager's PATTERN (id 4) and SONG (id 5) entries (mode, palette) and the panel driver's last values sent (phys 3
and 4) are read. Stock leaves the key of the mode unclaimed (the backlight, (1, 1)) in a state: the build must show
(2, 102) there, steady dim white, and send it. Everywhere else, both keys exactly stock's, and the other key of the mode
always stock's. The states:

    pattern       the main screen, pattern mode
    ptn held      [PTN] held (the pattern select view up), then let go
    song held     [SONG] held, then let go
    song tapped   [SONG] tapped, then [NO]
    song mode     stock's setter (app + 48, 1), the UI loop alone (no compose asked by the check): ml_marks counts one
    ptn/song held in song mode
    chain mode    stock's setter (2): PTN dim, as pattern mode
    pattern again stock's setter (0)

Prints PASS or FAIL with each check; --json writes the numbers.
"""

from __future__ import annotations

import argparse
import gc
import importlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L8 = importlib.import_module("emu_live_ctl8")

LED_PTN, LED_SONG = 4, 5
DIM = [2, 102]
BACKLIGHT = [1, 1]
LAST_SENT = 0x466B8420                                  # the driver's last value per phys (phys = id - 1)
MODE_SET, MODE_WORD = 0x40047320, 0x42432A91
K_NO, K_PTN, K_SONG = 12, 23, 24
SETTLE = 30


def walk(a: argparse.Namespace, stock: bool) -> dict:
    """the key sequence on stock (the control) or the build -> {state: {leds, sent, mode, marks}}"""
    a.stock = stock
    r = L8.Rig(a)
    c = r.c
    lay = r.lay
    out: dict = {}

    def mode() -> int:
        b = c.read(MODE_WORD, 4)
        return b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]

    def rec(label: str) -> None:
        lv = r.leds()
        out[label] = {"leds": [lv[LED_PTN], lv[LED_SONG]], "sent": list(c.read(LAST_SENT + LED_PTN - 1, 2)),
                      "mode": mode(), "marks": c.long(lay["ml_marks"]) if lay else None,
                      "claims": c.long(lay["ml_claims"]) if lay else None}

    c.periods(SETTLE)
    rec("pattern")
    r.keys(K_PTN, True, SETTLE)
    rec("ptn held")
    r.keys(K_PTN, False, SETTLE)
    rec("ptn let go")
    r.keys(K_SONG, True, 2 * SETTLE)
    rec("song held")
    r.keys(K_SONG, False, SETTLE)
    rec("song let go")
    r.tap(K_SONG)
    c.periods(SETTLE)
    rec("song tapped")
    r.tap(K_NO)
    c.periods(SETTLE)
    rec("song tapped, NO")
    marks0 = c.long(lay["ml_marks"]) if lay else None
    c.call(MODE_SET, r.app + 48, 1)
    c.periods(SETTLE)
    rec("song mode")
    out["song mode"]["marks_before"] = marks0
    c.periods(SETTLE)
    rec("song mode, unchanged")
    r.keys(K_PTN, True, SETTLE)
    rec("song mode: ptn held")
    r.keys(K_PTN, False, SETTLE)
    rec("song mode: ptn let go")
    r.keys(K_SONG, True, 2 * SETTLE)
    rec("song mode: song held")
    r.keys(K_SONG, False, SETTLE)
    rec("song mode: song let go")
    c.call(MODE_SET, r.app + 48, 2)
    c.periods(SETTLE)
    rec("chain mode")
    c.call(MODE_SET, r.app + 48, 0)
    c.periods(SETTLE)
    rec("pattern again")
    del r, c
    gc.collect()
    return out


def main() -> int:  # noqa: C901
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = [n for n in ("ml_led", "ml_poll", "ml_marks", "ml_claims") if n not in lay]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1
    fails: list[str] = []

    def check(what: str, ok: bool, detail: str = "") -> None:
        print(f"  {'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""), flush=True)
        if not ok:
            fails.append(what)

    stock = walk(a, True)
    build = walk(a, False)
    print("stock 1.12 measured (PATTERN id 4, SONG id 5: (mode, palette); driver values sent phys 3, 4; mode word):")
    for k, v in stock.items():
        print(f"    {k:24s} PTN {v['leds'][0]} SONG {v['leds'][1]} sent {v['sent']} mode {v['mode']}", flush=True)
    dim_seen = {LED_PTN: 0, LED_SONG: 0}
    for k, s in stock.items():
        b = build.get(k)
        if b is None:
            check(f"{k}: the build reached the state", False)
            continue
        check(f"{k}: mode word as stock's ({s['mode']})", b["mode"] == s["mode"], str(b["mode"]))
        ours = LED_SONG if s["mode"] == 1 else LED_PTN
        for i, led in enumerate((LED_PTN, LED_SONG)):
            name = "PTN" if led == LED_PTN else "SONG"
            st, bl = s["leds"][i], b["leds"][i]
            if led == ours and st == BACKLIGHT:
                ok = bl == DIM and b["sent"][i] == DIM[1]
                dim_seen[led] += ok
                check(f"{k}: {name} (the mode's key, unlit by stock) dim {DIM}, {DIM[1]} sent", ok,
                      f"build {bl} sent {b['sent'][i]}")
            else:
                check(f"{k}: {name} exactly stock's {st}", bl == st and b["sent"][i] == s["sent"][i],
                      f"build {bl} sent {b['sent'][i]}, stock sent {s['sent'][i]}")
    check("the dim seen on PTN in pattern mode and on SONG in song mode", dim_seen[LED_PTN] > 0 and dim_seen[LED_SONG] > 0,
          str(dim_seen))
    sm = build.get("song mode", {})
    step = int(stock["song tapped, NO"]["mode"] != 1)       # the setter changed the mode: one compose
    check(f"song mode by stock's setter: {step} compose asked (ml_marks + {step})",
          sm.get("marks") is not None and sm.get("marks") == (sm.get("marks_before") or 0) + step,
          f"{sm.get('marks_before')} -> {sm.get('marks')}")
    un = build.get("song mode, unchanged", {})
    check("nothing changed: no compose asked", un.get("marks") == sm.get("marks"), f"{sm.get('marks')} -> {un.get('marks')}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"stock": stock, "build": build, "fails": fails}, indent=1))
    print("PASS: the play mode dim on PTN / SONG, stock's lights kept" if not fails else f"FAIL: {len(fails)}: {fails}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
