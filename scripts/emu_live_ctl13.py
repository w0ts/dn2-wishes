"""Live control's stage 12 on the emulator (csrc/livectl/chg.c, hooks.S lc_edit_trk / lc_edit_pat; docs/design/live-control/live-control.md
"Stage 12", "Stage 13"): the change signals in LIVE STATUS, protocol 13, 125 bytes: 119 edit counter, 120 active track, 121 mute / solo counter,
122 loop / length counter, 123 UI pattern index, 124 mixer counter (stage 13: VOL, PAN, DEL, REV, CHR, LEVEL of any track).

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot. After every action LIVE STATUS is read
and the six bytes compared with the read before it:

    controls     nothing done (stopped, then playing with no edit): no byte changes, the track byte is the active track
    edit counter STEP (48) set a trig / change its note / clear it (the note change writes past stock's notice: edit.c bumps it);
                 stock's own trig toggle 0x40054850 and its step byte setter 0x40051c34 called directly; the panel's GRID
                 RECORDING [TRIG]; a UI pattern change (PTN + TRIG, the UI pass sees it) and back
    mute / solo  MUTE SET (57) mute (its solo is refused since protocol 24: nothing moves), and stock's own setters 0x40049746 /
                 0x400498ee called directly: byte 121 only
    loop/length  PAGES (67), LOOP (68, set and clear), LENGTH (69): byte 122 (and not 121)
    mixer        MIXER SET (56) of each of the 6 params (VOL PAN DEL REV CHR LEVEL), the panel's own VOL encoder: byte 124 only; the
                 mute / solo and step edits above must not move it
    track        TRACK (49) to track 4, then 7: byte 120 follows, no counter moves
    cost         the instructions of our code in the UI pass (lc_chg_poll) and in the two hooks, counted

Usage (bench): python -u scripts/emu_live_ctl13.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")
FRAMES = L1.FRAMES
APP, TRK_BASE, TRIG_SET = 0x4018AC5A, 0x4003EFA8, 0x40054850
STEP_BYTE = 0x40051C34                                  # (track model, step, value): a step's entry byte, then its change notice
MUTE_SET, SOLO_SET = 0x40049746, 0x400498EE             # (app + 48, track, on, MIDI echo)
K_RECORD, K_PLAY, K_STOP, K_TRIG1 = 19, 20, 21, 25
NAMES = ("edit", "track", "mix", "len", "ui", "fad")
K_AMP, ENC_H = 4, 7                                     # the AMP page key and its VOL encoder (emu_live_ctl6.MIX_KEYS)
P0 = 119                                                # LIVE STATUS byte of the first new field


def main() -> int:  # noqa: C901, PLR0915
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    c, uc = r.c, r.uc
    from unicorn import UC_HOOK_CODE
    fails: list[str] = []
    rows: list[dict] = []
    syms = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    order = sorted(syms.items(), key=lambda x: x[1])

    def span(name):
        lo = syms[name]
        return lo, next(v for k, v in order if v > lo)

    cost = {"poll_calls": 0, "poll_instr": 0, "poll_max": 0, "poll_cur": 0, "hook_calls": 0, "hook_instr": 0}
    lo, hi = span("lc_chg_poll")

    def on_poll_ins(uc_, address, size, user):
        cost["poll_instr"] += 1
        cost["poll_cur"] += 1
    uc.hook_add(UC_HOOK_CODE, on_poll_ins, begin=lo, end=hi - 1)

    def on_poll_in(uc_, address, size, user):
        cost["poll_max"] = max(cost["poll_max"], cost["poll_cur"])
        cost["poll_cur"] = 0
        cost["poll_calls"] += 1
    uc.hook_add(UC_HOOK_CODE, on_poll_in, begin=lo, end=lo)
    for name in ("lc_edit_trk", "lc_edit_pat"):
        hlo = syms[name]

        def on_hook(uc_, address, size, user):
            cost["hook_calls"] += 1
            cost["hook_instr"] += 3
        uc.hook_add(UC_HOOK_CODE, on_hook, begin=hlo, end=hlo)

    c.machine.flush()

    def status() -> tuple:
        s, d = r.rx(44, bytes([0]))
        r.lease = c.long(FRAMES)
        if s != 0 or len(d) != 131 or d[0] != 24:
            fails.append(f"LIVE STATUS: status {s}, {len(d)} bytes, protocol {d[:1].hex()} (24, 131 bytes expected)")
            return (0,) * 6
        return tuple(d[P0:P0 + 6])

    last = {"v": None}

    def check(label: str, act, must: set, mustnot: set = frozenset(), wait: int = 14) -> tuple:
        """ACT, wait for the UI pass, read LIVE STATUS: the fields in MUST changed, in MUSTNOT did not"""
        before = last["v"]
        act()
        c.periods(wait)
        now = status()
        changed = {NAMES[i] for i in range(6) if now[i] != before[i]}
        row = {"label": label, "before": before, "after": now, "changed": sorted(changed)}
        rows.append(row)
        print(f"  {label}: {before} -> {now} changed {sorted(changed)}", flush=True)
        for f in must - changed:
            fails.append(f"{label}: {f} did not change ({before} -> {now})")
        for f in mustnot & changed:
            fails.append(f"{label}: {f} changed ({before} -> {now})")
        last["v"] = now
        return now

    app = r.app
    s, d = r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    if s != 0 or len(d) != 131 or d[0] != 24:
        fails.append(f"LIVE ON: status {s}, {len(d)} bytes (131), protocol {d[:1].hex()} (24)")
    c.periods(20)
    last["v"] = status()
    pat = c.long(0x42C5B9A0)

    def tobj(t):
        return (c.call(TRK_BASE, app)[0] & 0xFFFFFFFF) + 112 + 132 * t

    def step(trk, st, op, note=60, vel=100, ln=10):
        s_, d_ = r.rx(48, bytes([trk, st, op, note, vel, ln]))
        if s_ != 0:
            fails.append(f"STEP {trk} {st} {op}: status {s_}")

    # a clean start: the track-1 trigs of the snapshot's pattern are not needed; the steps used are 1, 2 and 3 of track 5
    T = 4
    ALL = set(NAMES)
    # -- controls: nothing asked
    check("control: stopped, 30 periods", lambda: c.periods(30), set(), ALL - {"ui"} | {"ui"})
    s0 = last["v"]
    if s0[1] != c.read(0x42432A6C, 1)[0] & 15:
        fails.append(f"the track byte {s0[1]} is not the active track")
    # -- the edit counter
    check("STEP track 5 step 1: set a trig", lambda: step(T, 1, 1), {"edit"}, {"mix", "len", "track", "fad"})
    check("STEP track 5 step 1: its note changed (the trig exists)", lambda: step(T, 1, 2, 64, 90, 20), {"edit"}, {"mix", "len", "track", "fad"})
    check("STEP track 5 step 2: a trig with its note, one STEP", lambda: step(T, 2, 2, 67, 80, 12), {"edit"}, {"mix", "len", "track", "fad"})
    check("STEP track 5 step 1: cleared", lambda: step(T, 1, 0), {"edit"}, {"mix", "len", "track", "fad"})
    check("control: stopped, 30 periods", lambda: c.periods(30), set(), ALL)
    check("stock's trig toggle 0x40054850 called (track 6 step 3 on)", lambda: c.call(TRIG_SET, tobj(5), 3, 1), {"edit"}, {"mix", "len", "track", "fad"})
    check("stock's step byte setter 0x40051c34 (track 6 step 3, note 70)", lambda: c.call(STEP_BYTE, tobj(5), 3, 70), {"edit"}, {"mix", "len", "track", "fad"})
    check("stock's trig toggle (track 6 step 3 off)", lambda: c.call(TRIG_SET, tobj(5), 3, 0), {"edit"}, {"mix", "len", "track", "fad"})

    def panel_trig():
        r.tap(K_RECORD)
        c.periods(6)
        r.keys(K_TRIG1 + 6, True, 6)
        r.keys(K_TRIG1 + 6, False, 6)
        c.periods(6)
        r.tap(K_RECORD)
    check("panel: GRID RECORDING [TRIG 7]", panel_trig, {"edit"}, {"mix", "len", "fad"}, wait=20)
    # -- mute / solo
    check("MUTE SET mute track 3", lambda: r.rx(57, bytes([0, 0, 4])), {"mix"}, {"edit", "len", "track", "fad"})
    check("MUTE SET solo track 4: refused since protocol 24, nothing moves", lambda: r.rx(57, bytes([1, 0, 8])), set(),
          {"mix", "edit", "len", "track", "fad"})
    check("MUTE SET cleared", lambda: (r.rx(57, bytes([0, 0, 0])), r.rx(57, bytes([1, 0, 0]))), {"mix"}, {"edit", "len", "track", "fad"}, wait=20)
    check("stock's mute setter 0x40049746 (track 2 on)", lambda: c.call(MUTE_SET, app + 48, 1, 1, 0), {"mix"}, {"edit", "len", "track", "fad"})
    check("stock's solo setter 0x400498ee (track 5 on)", lambda: c.call(SOLO_SET, app + 48, 4, 1, 0), {"mix"}, {"edit", "len", "track", "fad"})
    check("stock's solo + mute off", lambda: (c.call(SOLO_SET, app + 48, 4, 0, 0), c.call(MUTE_SET, app + 48, 1, 0, 0)), {"mix"},
          {"edit", "len", "track", "fad"}, wait=20)
    check("control: stopped, 30 periods", lambda: c.periods(30), set(), ALL)
    # -- loop / length
    s_, st = r.rx(46, bytes([0, 0]))
    cur_len = st[3] if s_ == 0 else 64
    new_len = 48 if cur_len == 32 else 32
    check("LOOP 8 8", lambda: r.rx(68, bytes([8, 8])), {"len"}, {"mix", "track", "fad"})
    check("LOOP 8 8 again (no change)", lambda: r.rx(68, bytes([8, 8])), set(), {"mix", "track", "len"})
    check("LOOP 0 8 (the same page byte as 8 8: a loop change alone)", lambda: r.rx(68, bytes([0, 8])), {"len"}, {"mix", "track", "fad"})
    check("PAGES 0x02", lambda: r.rx(67, bytes([2])), {"len"}, {"mix", "track", "fad"})
    check("PAGES 0 (every page)", lambda: r.rx(67, bytes([0])), {"len"}, {"mix", "track", "fad"})
    check(f"LENGTH 255 {new_len} (was {cur_len})", lambda: r.rx(69, bytes([255, new_len])), {"len"}, {"mix", "track", "fad"})
    check(f"LENGTH 255 {cur_len} (back)", lambda: r.rx(69, bytes([255, cur_len])), {"len"}, {"mix", "track", "fad"})
    check("LOOP cleared", lambda: r.rx(68, bytes([0, 0])), set(), {"mix", "track", "fad"})
    check("control: stopped, 30 periods", lambda: c.periods(30), set(), ALL)
    # -- the mixer counter (byte 124): each param through MIXER SET, then the panel's own encoder
    NOFAD = {"edit", "mix", "len", "track"}
    mt = 6
    for prm, nm in enumerate(("VOL", "PAN", "DEL", "REV", "CHR", "LEVEL")):
        s_, mx = r.rx(45, b"")
        cur = mx[10 + 6 * mt + prm] if s_ == 0 and len(mx) >= 106 else 0
        new = (cur + 9) % 128
        check(f"MIXER SET track 7 {nm} {cur} -> {new}", lambda prm=prm, new=new: r.rx(56, bytes([mt, prm, new])), {"fad"}, NOFAD)
        s_, mx = r.rx(45, b"")
        if s_ != 0 or mx[10 + 6 * mt + prm] != new:
            fails.append(f"MIXER after MIXER SET {nm}: {mx[10 + 6 * mt + prm] if s_ == 0 else s_} (wanted {new})")
        check(f"MIXER SET track 7 {nm} {new} again (no change)", lambda prm=prm, new=new: r.rx(56, bytes([mt, prm, new])), set(), ALL)
    check("MIXER SET track 1 VOL changed (another track)", lambda: r.rx(56, bytes([0, 0, 33])), {"fad"}, NOFAD)
    kit = c.long(0x800052A0)
    uiT = c.read(0x42432A6C, 1)[0] & 15
    va = kit + 52 + 1163 * uiT + 0x14 + 2 * 90

    def panel_vol():
        r.tap(K_AMP)
        c.periods(6)
        pn = c.panel
        for _ in range(3):
            pn.m.pc = pn.panelin.encoder(pn.m.m, pn.profile, ENC_H, 12)
            pn.settle(5_000_000)
            c.periods(4)
        r.tap(K_AMP)
    v0 = c.read(va, 1)[0]
    check("panel: AMP page, the VOL encoder turned up", panel_vol, {"fad"}, NOFAD, wait=20)
    if c.read(va, 1)[0] == v0:
        fails.append(f"panel VOL: the kit's volume did not move ({v0})")
    check("control: stopped, 30 periods (mixer)", lambda: c.periods(30), set(), ALL)
    # -- the active track
    now = check("TRACK 4", lambda: r.rx(49, bytes([3])), {"track"}, {"edit", "mix", "len", "fad"})
    if now[1] != 3:
        fails.append(f"TRACK 4: the track byte is {now[1]}, not 3")
    now = check("TRACK 8", lambda: r.rx(49, bytes([7])), {"track"}, {"edit", "mix", "len", "fad"})
    if now[1] != 7:
        fails.append(f"TRACK 8: the track byte is {now[1]}, not 7")
    # -- the UI pattern
    ui0 = last["v"][4]
    now = check("UI pattern change (PTN + TRIG 2)", lambda: (r.ptn_trig(1), c.periods(40), r.keep()), {"edit", "ui"}, {"mix"}, wait=10)
    if now[4] == ui0:
        fails.append("the UI pattern byte did not change")
    check("UI pattern back (PTN + TRIG 1)", lambda: (r.ptn_trig(0), c.periods(40), r.keep()), {"edit", "ui"}, {"mix"}, wait=10)
    # -- playing, no edit
    check("control: playing, 120 periods", lambda: (r.tap(K_PLAY), c.periods(120)), set(), {"edit", "mix", "track", "ui", "fad"})
    check("control: playing, 120 periods more", lambda: (r.keep(), c.periods(120)), set(), {"edit", "mix", "track", "ui", "fad"})
    check("control: stopped again", lambda: (r.tap(K_STOP), c.periods(40)), set(), {"edit", "mix", "track", "ui", "fad"})
    # -- wrap: the counter is a u8
    before = last["v"][0]
    for k in range(256):
        c.call(TRIG_SET, tobj(7), 5, 1 if k % 2 == 0 else 0)
    c.periods(10)
    after = status()[0]
    rows.append({"label": "256 toggles: the u8 wraps", "before": before, "after": after})
    print(f"  256 toggles: edit {before} -> {after}", flush=True)
    if after == before and cost["hook_calls"] == 0:
        fails.append("256 toggles: the counter did not move")
    print(f"  cost: lc_chg_poll {cost['poll_calls']} calls, {cost['poll_instr']} instructions "
          f"({cost['poll_instr'] // max(1, cost['poll_calls'])} a call, at most {cost['poll_max']}); hooks {cost['hook_calls']} calls", flush=True)
    rep = {"rows": rows, "cost": cost, "fails": fails}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    for f in fails:
        print("FAIL", f)
    print("PASS" if not fails else "FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
