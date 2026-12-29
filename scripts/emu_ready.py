"""The READY page (csrc/meter/ready.c, docs/design/ui/ready-page.md; 2.1.1), in the ColdFire emulator: the gate step
`ready`.

    emu_ready.py --build BUILD.syx --snapshot SNAP --work DIR [--stock-snapshot SNAP]

The User (2026-12-27): "in cpu monitor, going right we would have a "live" readyness, with indications of what should be
reduced to gain"; then "Meter takes LEFT/RIGHT". One machine of ours from the SYN page, then stock 1.12:
 1. the meter off, RIGHT: nothing taken (mtr_pages), the screen as before (stock's arrows change nothing on SYN);
 2. the meter on ([TEMPO] tapped twice), RIGHT: the READY page (mtr_ready, drawn), the arrow's press and release dropped;
    its figures and gains exactly dnfw.load.ready's over what the page read (each voice from its parts and the
    calibration, the parts adding up to load.c's price, the sum, its tenths, the voices left out, the three gains);
 3. a knob turned on the READY page: dropped, the page unchanged; LEFT: the meter page back; (issue 10) LEFT again: the
    LAMPS page (mtr_lamps, drawn, its head as lamps_page.c's rows over the snapshot's pool), LEFT once more: kept, RIGHT:
    the meter page back; RIGHT again, then NO: the meter off, the screen pixel for pixel as before the meter;
 4. the meter on again: on its first page; FUNC + RIGHT: stock's (not taken); PTN's view up (covered): RIGHT stock's;
 5. RIGHT, then a page key (FLTR): the meter off, the READY page gone; on again: the meter page;
 6. FILTER 2 SVF on T3 (f2_type, f2_on as its page writes them): the sum up from the init project's, and the figures
    and gains as dnfw.load.ready's, a T3 FILTER 2 line among them (2.2.0: on the DN2's prices the snapshot's project
    with it reads 12.3, READY; on the model's it was OVER);
 7. stock 1.12 (ui1200M), [TEMPO] tapped twice then RIGHT: the same screen as ours with the meter off (the control).
Exit 0 and "READY PAGE OK" when every fact holds (WORK/ready.json, PNGs).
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
RD = importlib.import_module("dnfw.load.ready")
MS = importlib.import_module("dnfw.waverider.msel")
EM = importlib.import_module("dnfw.load")
PT = importlib.import_module("dnfw.load.points")
LDR = importlib.import_module("dnfw.waverider.loader")

LEFT, RIGHT, PTN = (1, 4), (1, 6), (2, 6)           # codes 13, 15, 23
F2_SVF, T3 = 7, 2                                   # FILTER 2's TYPE SVF; track 3
KIT_PTR = 0x800052A0
NEED = ("mtr_on", "mtr_big", "mtr_ready", "mtr_lamps", "lp_draws", "lp_polls", "lp_head", "lp_n", "mtr_pages", "mtr_dropped", "rdy_st", "rdy_v", "rdy_n", "rdy_k", "rdy_p",
        "rdy_polls", "rdy_draws", "rdy_d", "fxs_pick", "load_voice", "load_stock", "load_fx", "load_busins", "ins_sel", "f2_type", "f2_on",
        "rvt_state", "dlt_state", "mtr_start_done", "rdy_room", "lou_want", "smp_lamps_units", "smp_lamps_ucode",
        "smp_lamps_uarea", "smp_lamps_ukey")
WAIT = 300                                          # panel ticks: past a few REDRAWs (a quarter second each)
FACTS: dict[str, bool] = {}
MAX_UNITS, AREAS = LDR.MAX_UNITS, 4                 # lamps.c's tables: units, areas a unit (reloc.AREA_MAX)


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def b(r, name: str, n: int) -> bytes:
    return bytes(r.m.read(r.lay[name], n))


def sends(r) -> tuple[bool, bool, bool]:
    """FDN8, XDLY, JUNO on: the states load.c read; JUNO from load_fx's remainder (fxp_chorus_type is a call)"""
    t = EM.load()
    fdn8, xdly = r.long("rvt_state") == 1, r.long("dlt_state") == 1
    rest = r.long("load_fx") - r.long("load_busins") - (t["send"]["FDN8"] if fdn8 else 0) \
        - (t["send"]["XDLY"] if xdly else 0) - (t["f2_on"] if r.long("f2_on") else 0)
    return fdn8, xdly, rest == t["send"]["JUNO"]


def read(r) -> tuple[RD.Project, dict]:
    """what the page read and what it computed"""
    kit = r.m.long(KIT_PTR)
    stars = MS.machine_stars()
    types = [int.from_bytes(bytes(r.m.read(kit + 52 + 1163 * t + 0xDE, 1)), "big", signed=True) for t in range(16)]
    raw = b(r, "rdy_p", 160)
    parts = tuple(tuple(int.from_bytes(raw[10 * t + 2 * k:10 * t + 2 * k + 2], "big") for k in range(5)) for t in range(16))
    ins = b(r, "ins_sel", 32)
    sw, f2t = b(r, "fxs_pick", 48), b(r, "f2_type", 16)
    flt = [bytes(r.m.read(kit + 52 + 1163 * t + 0xDF, 1))[0] for t in range(16)]
    items = [(types[t], flt[t], ins[2 * t], sw[3 * t], sw[3 * t + 1], sw[3 * t + 2], f2t[t]) for t in range(16)]
    kinds = tuple(b(r, "rdy_k", 16))
    dn2 = tuple(RD.dn2_parts(items[t]) if kinds[t] else RD.NO_DN2 for t in range(16))
    pr = RD.Project(parts=parts, kinds=tuple(b(r, "rdy_k", 16)),
                    stars=tuple(stars.get(ty, 0) if 0 <= ty < 64 else RD.UNKNOWN for ty in types),
                    voices=tuple(b(r, "rdy_n", 16)), once=RD.pct(r.long("load_fx"), "once"),
                    ins=tuple((ins[2 * t], ins[2 * t + 1]) for t in range(16)), f2_type=tuple(b(r, "f2_type", 16)),
                    f2_on=r.long("f2_on"), sends=sends(r), dn2=dn2)
    fw = {"st": [r.long("rdy_st", k) for k in range(8)], "v": [r.long("rdy_v", k) for k in range(16)],
          "load_voice": [int.from_bytes(b(r, "load_voice", 32)[2 * t:2 * t + 2], "big") for t in range(16)],
          "load_stock": [int.from_bytes(b(r, "load_stock", 32)[2 * t:2 * t + 2], "big") for t in range(16)],
          "types": types, "d": tuple(tuple(r.long("rdy_d", 5 * t + k) for k in range(5)) for t in range(16))}
    return pr, fw


def figures(r, tag: str) -> dict:
    """fact: the firmware's page exactly dnfw.load.ready's over what it read"""
    pr, fw = read(r)
    want = RD.page(pr)
    st = fw["st"]
    priced = [t for t in range(16) if pr.kinds[t] and fw["types"][t] < 64 and not (fw["load_voice"][t] == 0 and
                                                                                    fw["load_stock"][t] == 0)]
    sums = all(sum(pr.parts[t]) == (fw["load_stock"][t] or fw["load_voice"][t]) for t in priced)
    fact(f"{tag}: every priced track's parts add up to load.c's price (load_voice / load_stock)", sums and bool(priced),
         f"{[(t, pr.parts[t], fw['load_voice'][t], fw['load_stock'][t]) for t in priced][:4]}")
    fact(f"{tag}: each voice's DN2 parts (rdy_d) as dnfw.load.ready.dn2_parts over its items (2.2.0)",
         fw["d"] == pr.dn2, f"{[(t, fw['d'][t], pr.dn2[t]) for t in range(16) if fw['d'][t] != pr.dn2[t]][:4]}")
    fact(f"{tag}: each voice from its parts, its DN2 parts, its kind, its DN2 count and the calibration",
         fw["v"] == want["v"], f"{fw['v']} vs {want['v']}")
    fact(f"{tag}: the sum, its tenths, the voices left out and the once-only part as dnfw.load.ready's",
         (st[6], st[0], st[1], st[7]) == (want["total"], want["tenths"], want["left"], want["once"]),
         f"fw {st[6]} {st[0]} {st[1]} {st[7]} vs {want['total']} {want['tenths']} {want['left']} {want['once']}")
    fact(f"{tag}: the three gains as dnfw.load.ready's, the largest first",
         st[2] == want["shown"] and st[3:6] == want["gains"],
         f"fw {st[2]} {[RD.unpack(g) for g in st[3:6]]} vs {want['shown']} {[RD.unpack(g) for g in want['gains']]}")
    return {"fw": fw, "want": want, "voices": list(pr.voices), "kinds": list(pr.kinds), "room": room(r, tag)}


def room(r, tag: str) -> dict:
    """(2.2.0) fact: the lamp line's figures (rdy_room) exactly dnfw.load.points.room_bytes over the units lou.c wants
    (lou_want) as lamps.c holds them (smp_lamps_ucode, smp_lamps_uarea, smp_lamps_ukey)"""
    nu = min(r.long("smp_lamps_units"), MAX_UNITS)
    want = b(r, "lou_want", nu)
    ks = [k for k in range(nu) if want[k]]
    units = [(r.long("smp_lamps_ucode", k), tuple(r.long("smp_lamps_uarea", AREAS * k + j) for j in range(AREAS)),
              tuple(int.from_bytes(b(r, "smp_lamps_ukey", 2 * AREAS * nu)[2 * (AREAS * k + j):2 * (AREAS * k + j) + 2],
                                   "big") for j in range(AREAS))) for k in ks]
    nbytes = PT.room_bytes(units)
    fw = [r.long("rdy_room", k) for k in range(3)]
    fact(f"{tag}: the lamp line (LAMPS n/31 ROOM p/100) as dnfw.load.points.room_bytes over the units lou.c wants",
         fw == [len(ks), nbytes, PT.room_points(nbytes)],
         f"fw {fw} vs {[len(ks), nbytes, PT.room_points(nbytes)]} (library units {nu})")
    return {"units": ks, "fw": fw, "line": PT.room_line(fw[0], fw[1])}


# (2.2.0) the snapshot has no lamp library (smp_lamps_units 0): the lamp line's sum is checked on three units written into
# lamps.c's tables for one poll, then the tables put back. Unit 0 and unit 2 share an L2 key (counted once, at its
# largest); unit 0's fallback area and unit 2's DDR area are not counted; unit 1 is not wanted. Over 100 points: the "!"
def aw(kind: int, words: int, fallback: bool = False) -> int:
    """lamps.c's area word (dnfw.waverider.lou area_word): its kind, its fallback bit, its words"""
    return kind << 28 | (1 << 27 if fallback else 0) | words


SYNTH = ((1000, (aw(1, 0x4000), aw(1, 0x8000, True), 0, 0), (9, 0, 0, 0), 1),
         (300, (aw(1, 0x100), 0, 0, 0), (0, 0, 0, 0), 0),
         (100000, (aw(1, 0x6000), aw(2, 0x40000), aw(1, 0x200), 0), (9, 0, 0, 0), 3))


def synth_room(r, lay) -> dict:
    n = len(SYNTH)
    keep = {k: b(r, k, size) for k, size in (("smp_lamps_units", 4), ("smp_lamps_ucode", 4 * n),
                                            ("smp_lamps_uarea", 4 * AREAS * n), ("smp_lamps_ukey", 2 * AREAS * n),
                                            ("lou_want", n))}
    before = r.shot("ready_room_before")
    try:
        for k, (code, words, keys, want) in enumerate(SYNTH):
            r.wlong(lay["smp_lamps_ucode"] + 4 * k, code)
            for j in range(AREAS):
                r.wlong(lay["smp_lamps_uarea"] + 4 * (AREAS * k + j), words[j])
                r.m.write(lay["smp_lamps_ukey"] + 2 * (AREAS * k + j), keys[j].to_bytes(2, "big"))
            r.m.write(lay["lou_want"] + k, bytes([want]))
        r.wlong(lay["smp_lamps_units"], n)
        r.ticks(WAIT)
        after = r.shot("ready_room")
        wanted = b(r, "lou_want", n)
        out = room(r, "8 three units written into lamps.c's tables")
        want = [len([u for u in SYNTH if u[3]]), PT.room_bytes([u[:3] for u in SYNTH if u[3]])]
        fact("8 the lamp line's sum: a shared key once, fallback and DDR areas left out, the unwanted unit left out; "
             "past 100 the line redrawn",
             list(wanted) == [u[3] for u in SYNTH] and out["fw"][:2] == want and out["fw"][2] > PT.ROOM_BUDGET
             and MO.diff(after, before) > 0,
             f"fw {out['fw']} want {want} lou_want {list(wanted)} {MO.diff(after, before)} px ({out['line']})")
    finally:
        for k, v in keep.items():
            r.m.write(lay[k], v)
        r.ticks(WAIT)
    return out


def lamps_page(r, D, meter: bytes, ready: bytes) -> None:
    """(issue 10) from the meter page: LEFT the LAMPS page, LEFT kept there, RIGHT the meter page back"""
    p0, w0, q0 = r.long("mtr_pages"), r.long("lp_draws"), r.long("lp_polls")
    LK.tap(r, LEFT, 60)
    r.ticks(WAIT)
    lamps = r.shot("lamps")
    head = [r.long("lp_head", i) for i in range(4)]
    fact("3 LEFT on the meter: the LAMPS page drawn (its rows polled), the arrow taken",
         (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_ready"), r.long("mtr_lamps")) == (1, 1, 0, 1)
         and r.long("mtr_pages") - p0 == 1 and r.long("lp_draws") > w0 and r.long("lp_polls") > q0
         and D(lamps, meter) > 0 and D(lamps, ready) > 0,
         f"on/big/ready/lamps {(r.long('mtr_on'), r.long('mtr_big'), r.long('mtr_ready'), r.long('mtr_lamps'))} "
         f"pages {r.long('mtr_pages') - p0} draws {r.long('lp_draws') - w0} polls {r.long('lp_polls') - q0} head {head} "
         f"rows {r.long('lp_n')} {D(lamps, meter)} px from the meter")
    LK.tap(r, LEFT, 60)
    r.ticks(WAIT)
    kept = r.shot("lamps_left")
    fact("3 LEFT on the LAMPS page: taken, the page kept",
         r.long("mtr_lamps") == 1 and r.long("mtr_pages") - p0 == 2 and D(kept, lamps) == 0,
         f"lamps {r.long('mtr_lamps')} pages {r.long('mtr_pages') - p0} {D(kept, lamps)} px")
    LK.tap(r, RIGHT, 60)
    r.ticks(WAIT)
    back = r.shot("lamps_right")
    fact("3 RIGHT on the LAMPS page: the meter page back (not READY)",
         (r.long("mtr_on"), r.long("mtr_ready"), r.long("mtr_lamps")) == (1, 0, 0) and D(back, meter) < D(back, lamps),
         f"on/ready/lamps {(r.long('mtr_on'), r.long('mtr_ready'), r.long('mtr_lamps'))} {D(back, meter)} px from the meter")


def ours(a, work, lay) -> dict:
    D = MO.diff
    r = LK.rig(a.build, a.snapshot, work / "ours", lay)
    r.m.write(lay["mtr_start_done"], (1).to_bytes(4, "big"))
    LK.to_syn(r)
    o: dict = {"pre": r.shot("pre")}
    p0 = r.long("mtr_pages")
    LK.tap(r, RIGHT, 60)
    r.ticks(LK.SETTLE)
    o["off_right"] = r.shot("off_right")
    fact("1 the meter off, RIGHT: not the meter's, the SYN page as before",
         r.long("mtr_pages") == p0 and r.long("mtr_ready") == 0 and D(o["off_right"], o["pre"]) == 0,
         f"pages {r.long('mtr_pages') - p0} ready {r.long('mtr_ready')} {D(o['off_right'], o['pre'])} px")
    LK.dtap(r)
    r.ticks(LK.SETTLE)
    meter = r.shot("meter")
    d0, p0, w0 = r.long("mtr_dropped"), r.long("mtr_pages"), r.long("rdy_draws")
    LK.tap(r, RIGHT, 60)
    r.ticks(WAIT)
    ready = r.shot("ready")
    fact("2 the meter on, RIGHT: the READY page drawn over the meter's box; the arrow's press and release dropped",
         (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_ready")) == (1, 1, 1) and r.long("mtr_pages") - p0 == 1
         and r.long("mtr_dropped") - d0 == 2 and r.long("rdy_draws") > w0 and D(ready, meter) > 0,
         f"on/big/ready {(r.long('mtr_on'), r.long('mtr_big'), r.long('mtr_ready'))} pages {r.long('mtr_pages') - p0} "
         f"dropped {r.long('mtr_dropped') - d0} draws {r.long('rdy_draws') - w0} {D(ready, meter)} px")
    o["init"] = figures(r, "2 the init project")
    d0 = r.long("mtr_dropped")
    r.m.pc = r.p.panelin.encoder(r.m.m, r.p.profile, 2, 1)   # (as emu_long_keys.py's turn)
    r.ticks(WAIT)
    turned = r.shot("ready_turned")
    fact("3 a knob turned on the READY page: dropped, the page unchanged",
         r.long("mtr_dropped") - d0 >= 1 and r.long("mtr_ready") == 1 and D(turned, ready) == 0,
         f"dropped {r.long('mtr_dropped') - d0} ready {r.long('mtr_ready')} {D(turned, ready)} px")
    LK.tap(r, LEFT, 60)
    r.ticks(WAIT)
    back = r.shot("left")
    fact("3 LEFT: the meter page back (not the READY page)",
         (r.long("mtr_on"), r.long("mtr_ready")) == (1, 0) and D(back, meter) < D(back, ready),
         f"on/ready {(r.long('mtr_on'), r.long('mtr_ready'))} {D(back, meter)} px from the meter, {D(back, ready)} from READY")
    lamps_page(r, D, meter, ready)
    LK.tap(r, RIGHT, 60)
    r.ticks(WAIT)
    LK.tap(r, LK.NO, 40)
    r.ticks(LK.SETTLE)
    after = r.shot("after_no")
    fact("3 RIGHT, then NO: the meter off, the screen pixel for pixel as before the meter",
         (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_ready")) == (0, 0, 0) and D(after, o["pre"]) == 0,
         f"{(r.long('mtr_on'), r.long('mtr_big'), r.long('mtr_ready'))} {D(after, o['pre'])} px")
    LK.dtap(r)
    r.ticks(LK.SETTLE)
    first = r.long("mtr_ready")
    p0 = r.long("mtr_pages")
    r.p.press_for(LK.FUNC, 10)
    LK.tap(r, RIGHT, 20)
    r.p.release_for(LK.FUNC, 60)
    r.ticks(LK.FUNC_SETTLE)
    func = (r.long("mtr_pages") - p0, r.long("mtr_ready"))
    LK.tap(r, PTN, 60)
    r.ticks(LK.SETTLE)
    LK.tap(r, RIGHT, 60)
    r.ticks(WAIT)
    covered = (r.long("mtr_pages") - p0, r.long("mtr_ready"))
    LK.tap(r, PTN, 60)
    r.ticks(LK.SETTLE)
    fact("4 on again: the meter page first; FUNC + RIGHT and RIGHT under PTN's view: stock's, not taken",
         first == 0 and func == (0, 0) and covered == (0, 0) and r.long("mtr_on") == 1,
         f"first {first} func {func} covered {covered} on {r.long('mtr_on')}")
    LK.tap(r, RIGHT, 60)
    r.ticks(WAIT)
    LK.tap(r, LK.FLTR, 40)
    r.ticks(LK.SETTLE)
    gone = (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_ready"))
    LK.dtap(r)
    r.ticks(LK.SETTLE)
    again = (r.long("mtr_on"), r.long("mtr_ready"))
    fact("5 RIGHT, then a page key (FLTR): the meter off, the READY page gone; on again: the meter page",
         gone == (0, 0, 0) and again == (1, 0), f"gone {gone} again {again}")
    LK.tap(r, RIGHT, 60)
    r.ticks(WAIT)
    r.m.write(lay["f2_type"] + T3, bytes([F2_SVF]))
    r.wlong(lay["f2_on"], r.long("f2_on") | 1 << T3)
    r.ticks(WAIT)
    r.shot("ready_svf")
    o["svf"] = figures(r, "6 FILTER 2 SVF on T3")
    gains = [RD.unpack(r.long("rdy_st", 3 + i)) for i in range(3)]
    before = o["init"]["fw"]["st"][0]
    fact("6 FILTER 2 SVF on T3: the sum up from the init project's, a T3 FILTER 2 SVF > OFF line among the gains",
         r.long("rdy_st") > before and any(g["kind"] == RD.G_F2 and g["track"] == T3 and g["a"] == F2_SVF and g["tenths"]
                                        for g in gains),
         f"tenths {r.long('rdy_st')} (before {before}) gains {gains}")
    o["room"] = synth_room(r, lay)
    del r
    gc.collect()
    return o


def stock(a, work, o) -> None:
    snap = a.stock_snapshot or str(pathlib.Path(a.snapshot).parent / "ui1200M.snap")
    D = MO.diff
    r = LK.rig(None, snap, work / "stock")
    LK.to_syn(r)
    LK.dtap(r)
    r.ticks(LK.SETTLE)
    LK.tap(r, RIGHT, 60)
    r.ticks(LK.SETTLE)
    g = r.shot("right")
    fact("7 stock 1.12 control, [TEMPO] tapped twice then RIGHT: the same screen as ours with the meter off",
         D(LK.no_dots(g), LK.no_dots(o["off_right"])) == 0, f"{D(LK.no_dots(g), LK.no_dots(o['off_right']))} px")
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
        print(f"READY PAGE FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    res = None
    try:
        res = ours(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ours ran to the end ({type(e).__name__}: {e})", False)
    gc.collect()
    if res:
        stock(a, work, res)
    good = bool(FACTS) and all(FACTS.values())
    keep = {k: v for k, v in (res or {}).items() if k in ("init", "svf", "room")}
    (work / "ready.json").write_text(json.dumps({"facts": FACTS, "figures": keep}, indent=1))
    print("READY PAGE OK" if good else "READY PAGE FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
