"""The keys with the system meter on do what they do on any page (csrc/meter/meter.c mtr_key, covered), in the ColdFire
emulator: the gate step `meterkeys`.

    emu_meter_keys.py --build BUILD.syx --snapshot SNAP --work DIR [--stock-snapshot SNAP]

The User (2026-12-16): "the keys dont work while in the cpu/dsp meter, can we fix please? (the trk, ptn, song, the 16
pads, the keyboard button etc)"; how they should behave: "like on other pages. this page should not be special". Until
then mtr_key dropped every key but the page keys, [TEMPO], PLAY and STOP while the meter was up (measured on c28bea10:
each of the keys below dropped, press and release, stock's state unchanged).

Since 2026-12-27 (2.1.1, the User: "Meter takes LEFT/RIGHT") plain LEFT and RIGHT are the meter's (its READY page):
the gate step `ready` (scripts/emu_ready.py) checks them; every other key stays stock's, as below.

Each key from the SYN page, on a fresh machine each time, the meter off and then on ([TEMPO] tapped twice):
 1. TRK + TRIG 3, TRIG 5, KEYBOARD: with the meter on nothing dropped, the meter still up; stock's state words (the
    active track 0x42432a6c and the word after it, 0x42432a9c) and the screen's views as with the meter off; NO: the
    meter off and the screen pixel for pixel the meter-off one;
 2. PTN (pattern select) and SONG: with the meter on nothing dropped; stock's view on the screen's list as with the
    meter off, and the glass pixel for pixel the meter-off one (the meter gave way: mtr_covers); the same key again: the
    view gone, the meter back over the page (mtr_on, mtr_big);
 3. stock 1.12 (ui1200M), [TEMPO] tapped twice then the same key: the same screen and active track as ours (the control).
Exit 0 and "METER KEYS OK" when every fact holds (WORK/meterkeys.json, PNGs).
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
LK = importlib.import_module("emu_long_keys")       # its taps, keys and rig
MO = importlib.import_module("emu_mix_overview")

TRK, KEYB, PTN, SONG, PAD3, PAD5 = (1, 7), (2, 1), (2, 6), (2, 7), (3, 2), (3, 4)   # codes 16, 18, 23, 24, 27, 29
STATE = (0x42432A6C, 0x42432A70, 0x42432A9C)   # the active track and the word after it; KEYBOARD's (measured: the words
                                               # those keys change from the SYN page, c28bea10 and stock 1.12 alike)
NEED = ("mtr_on", "mtr_big", "mtr_dropped", "mtr_covers", "mtr_no_offs", "mtr_start_done", "wr_screen_obj")
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def trk_pad3(r) -> None:
    r.p.press_for(TRK, 10)
    LK.tap(r, PAD3, 20)
    r.p.release_for(TRK, 60)


# name -> (what it does, does stock put a view of its own on the screen)
KEYS = {
    "TRK + TRIG 3": (trk_pad3, False),
    "TRIG 5": (lambda r: LK.tap(r, PAD5, 60), False),
    "KEYBOARD": (lambda r: LK.tap(r, KEYB, 60), False),
    "PTN": (lambda r: LK.tap(r, PTN, 60), True),
    "SONG": (lambda r: LK.tap(r, SONG, 60), True),
}


def views(r) -> list[int]:
    """the classes of the screen's views, in the list's order (meter.c views)"""
    s = r.long("wr_screen_obj")
    out: list[int] = []
    node = r.m.long(s + 28) if s else 0
    for _ in range(32):
        if not node or node == s + 20:
            break
        out.append(r.m.long(r.m.long(node + 8)))
        node = r.m.long(node)
    return out


def state(r) -> list[int]:
    return [r.m.long(a) for a in STATE]


def tag_of(name: str) -> str:
    return name.lower().replace(" + ", "_").replace(" ", "")


def ours_key(a, work, lay, name: str, meter: bool) -> dict:
    act, own_view = KEYS[name]
    tag = f"{tag_of(name)}_{'on' if meter else 'off'}"
    r = LK.rig(a.build, a.snapshot, work / "ours" / tag, lay)
    r.m.write(lay["mtr_start_done"], (1).to_bytes(4, "big"))
    LK.to_syn(r)
    o: dict = {"views_pre": views(r), "pre": r.shot("pre"), "state_pre": state(r)}
    if meter:
        LK.dtap(r)
        r.ticks(LK.SETTLE)
        o["on"] = (r.long("mtr_on"), r.long("mtr_big"))
        o["views_pre"] = views(r)
    d0, c0 = r.long("mtr_dropped"), r.long("mtr_covers")
    act(r)
    r.ticks(LK.SETTLE)
    o.update(shot=r.shot("key"), state=state(r), views=views(r), dropped=r.long("mtr_dropped") - d0,
             covers=r.long("mtr_covers") - c0, up=(r.long("mtr_on"), r.long("mtr_big")))
    if meter and own_view:
        act(r)                           # the same key again: stock's view gone, the meter back
        r.ticks(LK.SETTLE)
        o.update(again_views=views(r), again_up=(r.long("mtr_on"), r.long("mtr_big")))
    elif meter:
        n0 = r.long("mtr_no_offs")
        LK.tap(r, LK.NO, 40)
        r.ticks(LK.SETTLE)
        o.update(after_no=r.shot("after_no"), no_off=(r.long("mtr_no_offs") - n0, r.long("mtr_on"), r.long("mtr_big")))
    del r
    gc.collect()
    return o


def ours(a, work, lay) -> dict:
    D = MO.diff
    res = {}
    for name, (_, own_view) in KEYS.items():
        off = ours_key(a, work, lay, name, False)
        on = ours_key(a, work, lay, name, True)
        res[name] = off
        fact(f"{name}, the meter off: the key's stock effect (the screen and its state words or views changed)",
             D(off["shot"], off["pre"]) > 0 and (off["state"] != off["state_pre"] or off["views"] != off["views_pre"]),
             f"{D(off['shot'], off['pre'])} px, state {off['state_pre']} -> {off['state']}")
        fact(f"{name}, the meter on: nothing dropped, stock's state words and views as with the meter off",
             on["on"] == (1, 1) and on["dropped"] == 0 and on["state"] == off["state"] and on["views"] == off["views"],
             f"on {on['on']} dropped {on['dropped']} state {on['state']} vs {off['state']} views {len(on['views'])} vs "
             f"{len(off['views'])}")
        if own_view:
            fact(f"{name}, the meter on: stock's view of its own on the glass pixel for pixel as with the meter off "
                 "(the meter gave way)", len(off["views"]) > len(off["views_pre"]) and on["covers"] > 0
                 and on["up"] == (1, 0) and D(on["shot"], off["shot"]) == 0,
                 f"views {len(off['views_pre'])} -> {len(off['views'])} covers {on['covers']} up {on['up']} "
                 f"{D(on['shot'], off['shot'])} px")
            fact(f"{name} again: stock's view gone, the meter back over the page",
                 on["again_views"] == on["views_pre"] and on["again_up"] == (1, 1),
                 f"views {len(on['again_views'])} vs {len(on['views_pre'])} up {on['again_up']}")
        else:
            fact(f"{name}, the meter on: the meter up over the page after the key (TRK held: stock's view of its own over "
                 "it while held, measured: mtr_covers)", on["up"] == (1, 1), f"up {on['up']} covers {on['covers']}")
            fact(f"{name}, then NO: the meter off, the screen pixel for pixel the meter-off one",
                 on["no_off"] == (1, 0, 0) and D(on["after_no"], off["shot"]) == 0,
                 f"{on['no_off']} {D(on['after_no'], off['shot'])} px")
    return res


def stock(a, work, res) -> None:
    snap = a.stock_snapshot or str(pathlib.Path(a.snapshot).parent / "ui1200M.snap")
    D = MO.diff
    for name, (act, _) in KEYS.items():
        r = LK.rig(None, snap, work / "stock" / tag_of(name))
        LK.to_syn(r)
        pre = r.shot("pre")
        LK.dtap(r)
        r.ticks(LK.SETTLE)
        act(r)
        r.ticks(LK.SETTLE)
        g = r.shot("key")
        st = state(r)
        o = res[name]
        fact(f"stock 1.12 control, [TEMPO] tapped twice then {name}: the key's effect, the same screen and state words as "
             "ours with the meter off", D(g, pre) > 0 and D(LK.no_dots(g), LK.no_dots(o["shot"])) == 0 and st == o["state"],
             f"{D(g, pre)} px changed, {D(LK.no_dots(g), LK.no_dots(o['shot']))} px from ours, state {st} vs {o['state']}")
        del r
        gc.collect()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock-snapshot", default=None)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    missing = [k for k in NEED if k not in lay]
    if missing:
        print(f"METER KEYS FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        res = ours(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ours ran to the end ({type(e).__name__}: {e})", False)
        res = None
    gc.collect()
    if res:
        stock(a, work, res)
    good = bool(FACTS) and all(FACTS.values())
    (work / "meterkeys.json").write_text(json.dumps({"facts": FACTS}, indent=1))
    print("METER KEYS OK" if good else "METER KEYS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
