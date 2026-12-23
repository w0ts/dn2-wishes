"""[TRK] red while TRK SELECT is SILENT (csrc/modeled/led.c, docs/research/coldfire/leds.md): gate step `trkred`.

    emu_trkred.py --build BUILD.syx --stock-image STOCK.syx --snapshot S [--json OUT]

The same key sequence runs twice from the same stock-booted snapshot: stock 1.12 alone (the control), then the build. In
each state the LedManager's TRACK entry (id 1: mode, palette), the panel driver's last value sent for it (phys 0) and
the whole LED list are read; every value the driver records for TRACK is logged as it is written. The User (2026-12-23):
"when track select is in silent mode, can the track button be red (unless set to another color by a mode like mutes
etc)". The checks:

    NORMAL      every LED, the driver's 54 last values and the TRACK writes exactly stock's (the play mode dim on
                PATTERN / SONG counts as stock's backlight, as the livectl comparisons)
    SILENT      where stock leaves TRACK unlit (the backlight (1, 1)): (2, 17), steady red, and 17 sent; where stock
                lights it (held, mute mode, ...): stock's, value and bytes. At least one such stock-lit state is seen
    toggle      the double tap on [TRK] (csrc/livectl/pagefill.c) from NORMAL: red sent before the UI loop's second
                ml_poll after the key is let go (one UI pass); a double tap back: stock's backlight again, as fast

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

LED_TRK = 1
RED = [2, 17]
BACKLIGHT = [1, 1]
MODE_LED_IDS, MODE_LED_DIM = (4, 5), [2, 102]          # the play mode dim (csrc/modeled), stock's backlight elsewhere
LAST_SENT = 0x466B8420                                  # the driver's last value per phys (phys = id - 1), 54 bytes
TSL, TSL_SET = 0x405CE8A9, 0x400BBB2E                   # stock's TRK SELECT byte, its setter (PERSONALIZE's)
NORMAL, SILENT = 0, 1
K_TRK, K_FUNC, K_TRIG1 = 16, 17, 25
SETTLE = 30


def norm_leds(leds: list) -> list:
    return [BACKLIGHT if i in MODE_LED_IDS and list(v) == MODE_LED_DIM else list(v) for i, v in enumerate(leds)]


def norm_sent(sent: list) -> list:
    return [1 if i + 1 in MODE_LED_IDS and v == MODE_LED_DIM[1] else v for i, v in enumerate(sent)]


def walk(a: argparse.Namespace, stock: bool) -> dict:  # noqa: C901
    """the key sequence on stock (the control) or the build -> {"states": {...}, "toggles": [...]}"""
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
    a.stock = stock
    r = L8.Rig(a)
    c = r.c
    lay = r.lay
    writes: list[int] = []
    polls = [0]

    def on_sent(uc_, access, address, size, value, user):
        writes.append(value & 0xFF)
    r.uc.hook_add(UC_HOOK_MEM_WRITE, on_sent, begin=LAST_SENT + LED_TRK - 1, end=LAST_SENT + LED_TRK - 1)
    if lay:
        def on_poll(uc_, address, size, user):
            polls[0] += 1
        r.uc.hook_add(UC_HOOK_CODE, on_poll, begin=lay["ml_poll"], end=lay["ml_poll"])
    states: dict = {}

    def rec(label: str, tsl: int) -> None:
        lv = r.leds()
        states[label] = {"tsl": tsl, "byte": c.read(TSL, 1)[0], "trk": list(lv[LED_TRK]), "leds": [list(x) for x in lv],
                         "sent": list(c.read(LAST_SENT, 54)), "writes": list(writes)}
        writes.clear()

    def setter(v: int) -> None:
        c.call(TSL_SET, v)
        c.periods(SETTLE)

    def sequence(tsl: int) -> None:
        p = "SILENT" if tsl else "NORMAL"
        rec(f"{p}: main screen", tsl)
        r.keys(K_TRK, True, SETTLE)
        rec(f"{p}: [TRK] held", tsl)
        r.keys(K_TRK, False, SETTLE)
        rec(f"{p}: [TRK] let go", tsl)
        r.keys(K_FUNC, True, SETTLE)
        rec(f"{p}: [FUNC] held", tsl)
        r.keys(K_TRK, True, SETTLE)
        rec(f"{p}: [FUNC] + [TRK] held", tsl)
        r.keys(K_TRK, False, SETTLE)
        r.keys(K_FUNC, False, SETTLE)
        rec(f"{p}: [FUNC] + [TRK] let go", tsl)
        r.tap(K_TRIG1)
        c.periods(SETTLE)
        rec(f"{p}: then [TRIG] 1", tsl)
        r.keys(K_FUNC, True, 4)
        r.keys(K_TRK, True, 4)
        r.keys(K_TRK, False, 4)
        r.keys(K_FUNC, False, SETTLE)
        rec(f"{p}: [FUNC] + [TRK] again", tsl)
        r.tap(K_TRIG1)
        c.periods(SETTLE)
        rec(f"{p}: then [TRIG] 1 again", tsl)

    c.poke(TSL, bytes([NORMAL]))
    c.periods(SETTLE)
    writes.clear()
    sequence(NORMAL)
    setter(SILENT)
    rec("SILENT by stock's setter", SILENT)
    sequence(SILENT)
    setter(NORMAL)
    rec("NORMAL by stock's setter", NORMAL)

    toggles = []

    def double_tap(label: str, tsl_after: int) -> None:
        r.keys(K_TRK, True, 4)
        r.keys(K_TRK, False, 4)
        r.keys(K_TRK, True, 4)
        writes.clear()
        r.keys(K_TRK, False, 0)
        p0 = polls[0]
        seq = []
        for n in range(80):                             # period by period after the release: the driver's TRACK value
            c.periods(1)
            seq.append([n + 1, polls[0] - p0, c.read(LAST_SENT + LED_TRK - 1, 1)[0]])
        toggles.append({"label": label, "seq": seq, "byte": c.read(TSL, 1)[0]})
        c.periods(SETTLE)
        rec(label, tsl_after)
    if not stock:                                       # stock: a double tap is two track-select presses, nothing more
        double_tap("double tap: NORMAL -> SILENT", SILENT)
        double_tap("double tap: SILENT -> NORMAL", NORMAL)
    counters = {n: c.long(lay[n]) for n in ("ml_claims", "ml_marks", "tsl_toggles")} if lay else {}
    del r, c
    gc.collect()
    return {"states": states, "toggles": toggles, "counters": counters}


def main() -> int:  # noqa: C901
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = [n for n in ("ml_led", "ml_poll", "ml_claims", "ml_marks", "tsl_toggles") if n not in lay]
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
    print("stock 1.12 measured (TRACK id 1: (mode, palette); driver value sent phys 0; TRK SELECT byte):")
    for k, v in stock["states"].items():
        print(f"    {k:34s} TRK {v['trk']} sent {v['sent'][0]} byte {v['byte']} writes {v['writes']}", flush=True)
    lit_seen = red_seen = 0
    prev_same = True                                    # the state before had TRACK's value sent the same in both runs
    for k, s in stock["states"].items():
        b = build["states"].get(k)
        if b is None:
            check(f"{k}: the build reached the state", False)
            continue
        check(f"{k}: TRK SELECT byte as stock's ({s['byte']})", b["byte"] == s["byte"], str(b["byte"]))
        others = [i for i in range(54) if i != LED_TRK]
        check(f"{k}: every other LED and its bytes stock's",
              [norm_leds(b["leds"])[i] for i in others] == [norm_leds(s["leds"])[i] for i in others]
              and [norm_sent(b["sent"])[i] for i in range(54) if i != LED_TRK - 1]
              == [norm_sent(s["sent"])[i] for i in range(54) if i != LED_TRK - 1])
        if s["tsl"] == SILENT and s["trk"] == BACKLIGHT:
            ok = b["trk"] == RED and b["sent"][LED_TRK - 1] == RED[1]
            red_seen += ok
            check(f"{k}: TRACK (unlit by stock) red {RED}, {RED[1]} sent", ok, f"build {b['trk']} sent {b['sent'][0]}")
        else:
            lit_seen += s["tsl"] == SILENT and s["trk"][0] >= 2
            ok = b["trk"] == s["trk"] and b["sent"][0] == s["sent"][0]
            if s["tsl"] == NORMAL and prev_same:        # (back from SILENT the build sends the backlight once)
                ok = ok and b["writes"] == s["writes"]
            check(f"{k}: TRACK exactly stock's {s['trk']}" + (", the same writes" if s["tsl"] == NORMAL else ""), ok,
                  f"build {b['trk']} sent {b['sent'][0]} writes {b['writes']}, stock sent {s['sent'][0]} writes {s['writes']}")
        prev_same = b["sent"][LED_TRK - 1] == s["sent"][LED_TRK - 1]
    check("SILENT: red seen where stock leaves [TRK] unlit", red_seen > 0, str(red_seen))
    check("SILENT: a state stock lights [TRK] itself seen (and kept stock's)", lit_seen > 0, str(lit_seen))
    for t in build["toggles"]:
        want = RED[1] if "-> SILENT" in t["label"] else BACKLIGHT[1]
        hit = next((x for x in t["seq"] if x[2] == want), None)
        check(f"{t['label']}: TRK SELECT byte {int('-> SILENT' in t['label'])}", t["byte"] == int("-> SILENT" in t["label"]),
              str(t["byte"]))
        check(f"{t['label']}: {want} sent within one UI pass of the release (before the second ml_poll)",
              hit is not None and hit[1] <= 1, f"first at {hit} [period, ml_polls, value]" if hit else str(t["seq"][-1]))
        print(f"    {t['label']}: {[x for x in t['seq'] if x[1] or x[2] == want][:6]}", flush=True)
    st = build["states"]
    for k in ("double tap: NORMAL -> SILENT", "double tap: SILENT -> NORMAL"):
        want = RED if "-> SILENT" in k else stock["states"]["NORMAL: main screen"]["trk"]
        check(f"{k}: then TRACK {want}", st.get(k, {}).get("trk") == want, str(st.get(k, {}).get("trk")))
    print(f"    counters {build['counters']}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"stock": stock, "build": build, "fails": fails}, indent=1))
    print("PASS: [TRK] red while TRK SELECT is SILENT, stock's lights kept" if not fails else f"FAIL: {len(fails)}: {fails}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
