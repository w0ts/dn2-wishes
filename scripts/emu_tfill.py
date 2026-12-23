"""Per-track FILL on the emulator (csrc/livectl/tfill.c, tfill.S; docs/design/live-control/live-control.md "94 TRACK FILL").

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot livectl uses. Two runs, the gate
compares them (gate step `tfill`):

    (build)  `tfill`:
      cond     stock's trig condition test 0x401369cc(track 3, step 0, cond 100 (none), fill, prob -1, flag 0) called directly,
               fill -1 / 0 / 1 x stock's global fill (0x4463fcb9) x stock's latched byte of track 3 (0x4463fca9 + 3) x our
               byte tf_on[3]: 1 (the trig held back) exactly when fill 1 and the track is not filling, or fill 0 and it is;
               filling = global | latched | ours. The same with ours set on track 5 only (track 3 must not fill).
      ui       stock's UI fill state 0x40136d6a(t) = (global | latched | ours) + 2 x pending, each combination
      cc       MIDI CC through stock's channel router 0x40120f38 (a 3-byte message, as the MIDI task hands it): CC 15 127 on
               track 4's channel sets tf_on[3] only; 64 / 63 the edges; 0 clears it; CC 15 on the AUTO channel sets the
               active track's; on the FX channel nothing; CC 15 never reaches stock's per-machine dispatch 0x4003f0ec; CC 16
               reaches it with its arguments as stock's; CC 94 (mute) still calls stock's mute setter 0x40049746 for track 4
      clears   STOP ([STOP] while playing), a pattern switch while playing (PTN + TRIG), a pattern switch while stopped, and
               [PAGE] held and let go: before each, tf_on[5] and stock's latched byte of track 6 set; tf_on must be cleared
               exactly when stock clears its latched byte, but kept when [PAGE] is let go (stock clears its own there)
      live     94 TRACK FILL through lc_rx: before LIVE ON a write is refused (4), READ answers; SET / ON / OFF / READ and the
               reply's fields (ours, latched, pending, global, filling, the counters); bad op and short request status 2;
               LIVE STATUS protocol 24; once through link.c smp_rx (reply 0xDE, status 0)
    --stock  `tfillref`: the stock image:
      unused   CC 15 does nothing on 1.12: for each stock machine type (0 FM TONE .. 4 MIDI) on track 4, stock's per-machine
               dispatch 0x4003f0ec(app, 15, value, track, 0) called directly writes nothing outside the call's stack (127
               and 0); a mapped CC (the first of CC 16..40 that writes) as the control that the watch sees writes; and CC 15
               through the router changes neither the kit nor the fill bytes
      cond, cc, clears   as above with no tf_on (filling = global | latched), so the build's stock behaviour is compared
    both runs `trk` (2026-12-22, csrc/livectl/pagefill.c: [TRK] tapped twice puts SETTINGS > PERSONALIZE > TRK SELECT, stock's
               byte 0x405ce8a9 (0 NORMAL, 1 SILENT, 2 MANUAL, 3 INVERTED), to SILENT, or from SILENT to NORMAL, with "TRACK
               SELECT: <value>" in our message box): from NORMAL, [TRK] held + [TRIG] 3 selects track 3 (stock's
               TrackSelectionView up 4 periods after the press, its key handler 0x40072510 seeing the release); two taps
               further apart than 0.3 s, a long first press, a [TRIG] tap between the two: nothing changes; a quick
               double tap: the build SILENT (stock's getter 0x400bbb0e says 1, put by stock's setter 0x400bbb2e, the
               message up), its second press still stock's (the view up, [TRIG] 5 selects track 5), again:
               NORMAL; from MANUAL: SILENT. The stock image's run is the control: the same keys change nothing but the track

Usage (bench): python -u scripts/emu_tfill.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock] [--json OUT]"""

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
SCRATCH, FRAMES = L1.SCRATCH, L1.FRAMES

COND, UI_FILL, ROUTER, DISPATCH, MUTE_SET = 0x401369CC, 0x40136D6A, 0x40120F38, 0x4003F0EC, 0x40049746
CLEAR, RESET = 0x40136D00, 0x40136C9E                 # stock's clear of every fill (arg), its trig-condition reset (arg)
COMMIT = 0x40031880                                     # MACHINE SEL's commit (app + 0xf4, track, type, 1, 1)
F_GLOBAL, F_LATCHED, F_PENDING, F_COND = 0x4463FCB9, 0x4463FCA9, 0x4463FC99, 0x4463FC89
CH_AUTO, CH_TRACK, CH_FX, CC_RX = 0x42432AB9, 0x42432ABD, 0x42432AFD, 0x42432B39
UI_TRACK, KIT_PTR, SX_ON = 0x42432A6C, 0x800052A0, 0x446488D0
K_PLAY, K_STOP, K_PAGE = 20, 21, 22
TICK = 0x466768B0                                       # the panel tick (u32, 0..4095, 121 a second)
STACK_LO, STACK_HI = 0x469E0000, 0x46A20500             # the harness's call stack and its sentinel (emu_coupled STACK_TOP)
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])
T = 3                                                   # track 4: the CC and condition tests' track


class Checks:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.fails: list[str] = []

    def expect(self, label: str, cond: bool, detail: str = "") -> None:
        self.rows.append({"label": label, "ok": bool(cond), "detail": detail})
        print(f"  {'ok  ' if cond else 'FAIL'} {label} {detail}", flush=True)
        if not cond:
            self.fails.append(f"{label} {detail}".strip())


class Fill:
    """stock's fill bytes and ours, read and written"""

    def __init__(self, r, stock: bool):
        self.r, self.c, self.stock = r, r.c, stock
        self.ours = None if stock else r.lay["tf_on"]

    def b(self, va, t=0) -> int:
        return self.c.read(va + t, 1)[0]

    def setb(self, va, t, v) -> None:
        self.c.poke(va + t, bytes([v]))

    def on(self) -> list[int]:
        return [0] * 16 if self.stock else list(self.c.read(self.ours, 16))

    def set_ours(self, t, v) -> None:
        if not self.stock:
            self.setb(self.ours, t, v)

    def clear_all(self) -> None:
        self.setb(F_GLOBAL, 0, 0)
        self.c.poke(F_LATCHED, bytes(16))
        self.c.poke(F_PENDING, bytes(16))
        if not self.stock:
            self.c.poke(self.ours, bytes(16))

    def mask(self) -> int:
        return sum(1 << t for t, v in enumerate(self.on()) if v)


def part_cond(r, f: Fill, k: Checks) -> list:
    c = r.c
    keep = (c.read(F_COND, 16), c.read(F_LATCHED, 16), f.b(F_GLOBAL), f.on())
    out = []
    for tri in (-1, 0, 1):
        for g in (0, 1):
            for lat in (0, 1):
                for ours in ((0,) if f.stock else (0, 1)):
                    f.clear_all()
                    f.setb(F_GLOBAL, 0, g)
                    f.setb(F_LATCHED, T, lat)
                    f.set_ours(T, ours)
                    got = c.call(COND, T, 0, 100, tri, -1, 0)[0] & 0xFF
                    filling = g or lat or ours
                    want = 1 if (tri == 1 and not filling) or (tri == 0 and filling) else 0
                    out.append([tri, g, lat, ours, got])
                    k.expect(f"cond: fill {tri:+d}, global {g}, latched {lat}, ours {ours} -> {want}", got == want, f"got {got}")
    if not f.stock:
        for tri in (0, 1):                              # ours on another track: track 4 not filling
            f.clear_all()
            f.set_ours(5, 1)
            got = c.call(COND, T, 0, 100, tri, -1, 0)[0] & 0xFF
            k.expect(f"cond: ours on track 6 only, fill {tri:+d} on track 4 -> {1 if tri == 1 else 0}", got == (1 if tri == 1 else 0),
                     f"got {got}")
    f.clear_all()
    c.poke(F_COND, keep[0])
    c.poke(F_LATCHED, keep[1])
    f.setb(F_GLOBAL, 0, keep[2])
    if not f.stock:
        c.poke(f.ours, bytes(keep[3]))
    return out


def part_ui(r, f: Fill, k: Checks) -> None:
    c = r.c
    for g in (0, 1):
        for lat in (0, 1):
            for ours in ((0,) if f.stock else (0, 1)):
                for pend in (0, 1):
                    f.clear_all()
                    f.setb(F_GLOBAL, 0, g)
                    f.setb(F_LATCHED, T, lat)
                    f.setb(F_PENDING, T, pend)
                    f.set_ours(T, ours)
                    got = c.call(UI_FILL, T, 0)[0] & 0xFF
                    want = (1 if (g or lat or ours) else 0) + 2 * pend
                    k.expect(f"ui: global {g}, latched {lat}, ours {ours}, pending {pend} -> {want}", got == want, f"got {got}")
                    other = c.call(UI_FILL, 9, 0)[0] & 0xFF
                    k.expect(f"ui: track 10 beside it -> {1 if g else 0}", other == (1 if g else 0), f"got {other}")
    f.clear_all()


class Watch:
    """every write outside the harness's stack while installed; and the per-machine dispatch's entries"""

    def __init__(self, r):
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        from unicorn import m68k_const as K
        self.uc, self.K = r.uc, K
        self.writes: list = []
        self.dispatch: list = []
        self.on = False

        def wrote(uc, access, address, size, value, user):
            if self.on and not STACK_LO <= address < STACK_HI:
                self.writes.append([uc.reg_read(K.UC_M68K_REG_PC), address, size])
        self.uc.hook_add(UC_HOOK_MEM_WRITE, wrote)

        def disp(uc, address, size, user):
            if self.on:
                sp = uc.reg_read(K.UC_M68K_REG_A7)
                self.dispatch.append(list(struct.unpack(">5I", bytes(uc.mem_read(sp + 4, 20)))))
        self.uc.hook_add(UC_HOOK_CODE, disp, begin=DISPATCH, end=DISPATCH)
        self.mutes: list = []

        def mute(uc, address, size, user):
            if self.on:
                sp = uc.reg_read(K.UC_M68K_REG_A7)
                self.mutes.append(list(struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))))
        self.uc.hook_add(UC_HOOK_CODE, mute, begin=MUTE_SET, end=MUTE_SET)
        self.clr: list = []

        def clr(uc, address, size, user):
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            self.clr.append([address, struct.unpack(">I", bytes(uc.mem_read(sp + 4, 4)))[0]])
        for va in (CLEAR, RESET):
            self.uc.hook_add(UC_HOOK_CODE, clr, begin=va, end=va)

    def run(self, fn):
        self.writes, self.dispatch, self.mutes = [], [], []
        self.on = True
        try:
            res = fn()
        finally:
            self.on = False
        return res


def cc(r, ch: int, num: int, val: int):
    r.c.poke(SCRATCH, bytes([0xB0 | ch, num, val, 0]))
    return r.c.call(ROUTER, SCRATCH)


def channels(r, k: Checks) -> dict:
    c = r.c
    cfg = {"rx": c.long(CC_RX), "auto": c.long(CH_AUTO), "fx": c.long(CH_FX),
           "tracks": [c.long(CH_TRACK + 4 * t) for t in range(16)], "sx": c.long(SX_ON)}
    print("  channels", cfg, flush=True)
    if cfg["rx"] == 0:
        c.put32(CC_RX, 1)                               # (the router's own gate: CC receive on)
    if cfg["sx"] == 0:
        c.put32(SX_ON, 1)                               # (the CC handler's: 0x446488d0 set)
    for t in range(16):
        c.put32(CH_TRACK + 4 * t, t)                    # track t on channel t + 1 (the DN2's default)
    c.put32(CH_FX, 0xFFFFFFFF)
    c.put32(CH_AUTO, 0xFFFFFFFF)
    return cfg


def part_cc(r, f: Fill, w: Watch, k: Checks) -> dict:
    c = r.c
    cfg = channels(r, k)
    f.clear_all()
    res = {}
    w.run(lambda: cc(r, T, 15, 127))
    res["cc15_dispatch"] = len(w.dispatch)
    if f.stock:
        k.expect("cc: CC 15 reaches stock's per-machine dispatch 0x4003f0ec (stock: nothing takes it before)",
                 len(w.dispatch) == 1 and w.dispatch[0][1:4] == [15, 127, T], f"{w.dispatch}")
    else:
        k.expect("cc: CC 15 127 on track 4's channel: tf_on = track 4 only", f.on() == [1 if t == T else 0 for t in range(16)],
                 f"{f.on()}")
        k.expect("cc: CC 15 not passed on to stock's dispatch", not w.dispatch, f"{w.dispatch}")
        for v, want in ((0, 0), (64, 1), (63, 0), (127, 1), (0, 0)):
            cc(r, T, 15, v)
            k.expect(f"cc: CC 15 {v} -> tf_on[3] = {want}, the others 0", f.on() == [want if t == T else 0 for t in range(16)],
                     f"{f.on()}")
        cc(r, 9, 15, 100)
        k.expect("cc: CC 15 on track 10's channel: track 10 only", f.mask() == 1 << 9, f"{f.mask():#06x}")
        f.clear_all()
        ui = c.read(UI_TRACK, 1)[0] & 15
        c.put32(CH_AUTO, 13)                            # AUTO on channel 14, also track 14's: the active track only
        cc(r, 13, 15, 127)
        k.expect(f"cc: CC 15 on the AUTO channel: the active track ({ui + 1}) only", f.mask() == 1 << ui, f"{f.mask():#06x}")
        c.put32(CH_AUTO, 0xFFFFFFFF)
        f.clear_all()
        c.put32(CH_FX, 15)
        c.put32(CH_TRACK + 4 * 15, 0xFFFFFFFF)          # channel 16: the FX channel alone
        w.run(lambda: cc(r, 15, 15, 127))
        k.expect("cc: CC 15 on the FX channel: no tf_on, stock's dispatch gets it (track 16)",
                 f.mask() == 0 and len(w.dispatch) == 1 and w.dispatch[0][3] == 16, f"{f.mask():#06x} {w.dispatch}")
        c.put32(CH_FX, 0xFFFFFFFF)
        c.put32(CH_TRACK + 4 * 15, 15)
    w.run(lambda: cc(r, T, 16, 99))
    res["cc16"] = [d[1:] for d in w.dispatch]
    k.expect("cc: CC 16 99 reaches stock's dispatch (cc 16, value 99, track 4)",
             len(w.dispatch) == 1 and w.dispatch[0][1:4] == [16, 99, T], f"{w.dispatch}")
    w.run(lambda: cc(r, T, 94, 127))
    res["cc94"] = w.mutes
    k.expect("cc: CC 94 127 calls stock's mute setter for track 4, on", len(w.mutes) == 1 and w.mutes[0][1:3] == [T, 1],
             f"{w.mutes}")
    w.run(lambda: cc(r, T, 94, 0))
    k.expect("cc: CC 94 0: unmuted", len(w.mutes) == 1 and w.mutes[0][1:3] == [T, 0], f"{w.mutes}")
    res["tf_on_after"] = f.on()
    k.expect("cc: CC 16 / 94 left tf_on alone", f.mask() == 0, f"{f.mask():#06x}")
    for t in range(16):
        c.put32(CH_TRACK + 4 * t, cfg["tracks"][t])
    c.put32(CH_AUTO, cfg["auto"])
    c.put32(CH_FX, cfg["fx"])
    return res


def part_unused(r, f: Fill, w: Watch, k: Checks) -> dict:
    """stock only: CC 15 does nothing on any stock machine type"""
    c = r.c
    app = r.app
    kit = c.long(KIT_PTR)
    out = {"types": {}}
    ctl = None
    for cn in range(16, 41):
        w.run(lambda cn=cn: c.call(DISPATCH, app, cn, 100, T, 0))
        if w.writes:
            ctl = [cn, len(w.writes)]
            break
    out["control"] = ctl
    k.expect("unused: a mapped CC writes (the watch sees writes)", ctl is not None, f"{ctl}")
    for ty in range(5):
        c.call(COMMIT, app + 0xF4, T, ty, 1, 1)
        c.periods(20)
        got = struct.unpack(">b", c.read(c.long(KIT_PTR) + 52 + 1163 * T + 0xDE, 1))[0]
        rows = []
        for v in (127, 0, 64):
            w.run(lambda v=v: c.call(DISPATCH, app, 15, v, T, 0))
            rows.append([v, len(w.writes), w.writes[:6]])
        out["types"][ty] = {"type": got, "rows": rows}
        k.expect(f"unused: machine type {ty} (track 4 reads {got}): CC 15 127 / 0 / 64 write nothing",
                 got == ty and all(n == 0 for _, n, _ in rows), f"{rows}")
    kit = c.long(KIT_PTR)
    before = (c.read(kit, 52 + 1163 * 16), c.read(F_COND, 0x44))
    channels(r, k)
    for v in (127, 0):
        cc(r, T, 15, v)
        c.periods(30)
    after = (c.read(kit, 52 + 1163 * 16), c.read(F_COND, 0x44))
    diff = [i for i in range(len(before[0])) if before[0][i] != after[0][i]]
    k.expect("unused: CC 15 127 then 0 through the router, 60 periods: the kit and the fill bytes unchanged",
             not diff and before[1] == after[1], f"kit bytes {diff[:12]}")
    return out


def wait_running(r, want: bool, n=400) -> bool:
    for _ in range(n // 10):
        if ((r.c.long(0x42C5B994) | r.c.long(0x42C5B918)) == 1) == want:
            return True
        r.c.periods(10)
    return False


def part_clears(r, f: Fill, w: Watch, k: Checks) -> list:
    """each event with tf_on[5] set just before it; the calls stock made to its clear 0x40136d00(arg) and its reset
    0x40136c9e(arg) during it recorded (both runs, compared by the gate). tf_on must be cleared exactly when one of them
    ran with 0 (STOP, the tick's pattern switch), and kept otherwise ([PAGE] let go: 0x40136d00(1))"""
    c = r.c
    out = []

    def event(label, act, want_zero_call: bool | None):
        w.clr.clear()
        f.set_ours(5, 1)
        r.keep()
        act()
        zero = any(arg == 0 for _, arg in w.clr)
        row = {"label": label, "calls": list(w.clr), "ours5": f.on()[5], "global": f.b(F_GLOBAL)}
        out.append(row)
        print(f"  {row}", flush=True)
        if want_zero_call is not None:
            k.expect(f"clears: {label}: stock {'clears' if want_zero_call else 'does not clear'} with 0", zero == want_zero_call,
                     f"{row['calls']}")
        if not f.stock:
            k.expect(f"clears: {label}: tf_on {'cleared' if zero else 'kept'}", row["ours5"] == (0 if zero else 1), f"{row}")
        return row

    f.clear_all()
    wait_running(r, False)
    # both runs: A01..A16 4 steps long (as emu_live_ctl8's stage 8): the snapshot's A01 is 128 steps, and a switch cued
    # with PTN + TRIG while playing is taken at the playing pattern's end
    for n in range(16):
        c.poke(L8.P0 + L8.PS * n + L8.P_LEN, struct.pack(">H", 4))
        c.poke(L8.P0 + L8.PS * n + L8.P_MODE, bytes([0]))
    event("idle 40 periods", lambda: c.periods(40), False)
    held = {}

    def page():
        # 2026-12-21 (the fill mode on [PAGE], csrc/livectl/pagefill.c): the build holds PAGE's press back until it is a
        # hold (PFL_HOLD_TICKS), so the global fill is waited for (up to 200 periods) and the wait recorded, in periods
        # and panel ticks (stock: at once)
        t0 = r.c.long(TICK) & 0xFFF
        r.keys(K_PAGE, True, 2)
        n = 2
        while f.b(F_GLOBAL) == 0 and n < 200:
            r.c.periods(2)
            n += 2
        held["global"] = f.b(F_GLOBAL)
        held["periods"], held["ticks"] = n, ((r.c.long(TICK) & 0xFFF) - t0) & 0xFFF
        print(f"  [PAGE] held: global fill {held['global']} after {n} periods, {held['ticks']} panel ticks", flush=True)
        r.c.periods(8)
        r.keys(K_PAGE, False, 20)
    row = event("[PAGE] held and let go, stopped", page, False)
    k.expect("clears: [PAGE] held: stock's global fill on; let go: 0x40136d00(1) called",
             held.get("global") == 1 and [0x40136D00, 1] in row["calls"], f"{held} {row['calls']}")
    f.clear_all()
    r.tap(K_PLAY)
    k.expect("clears: [PLAY] starts the sequencer", wait_running(r, True), "")
    r.run(40)
    event("[PAGE] held and let go, playing", page, False)

    def switch():
        n0 = len(r.switches)
        r.ptn_trig(1)
        r.after_switch(extra=40)
        print(f"  switches during it: {r.switches[n0:]}", flush=True)
    event("pattern switch while playing (PTN + TRIG 2)", switch, True)

    def stop():
        r.tap(K_STOP)
        wait_running(r, False)
        c.periods(20)
    event("[STOP] while playing", stop, True)
    r.tap(K_PLAY)
    k.expect("clears: [PLAY] starts the sequencer again", wait_running(r, True), "")
    r.run(40)

    def stop_other():
        # stock's other STOP (0x400d854e, reached from 0x401383fe): it clears stock's fill at 0x400d8616, not hooked
        # (in Overbridge's path); the build's tf_poll clears ours at the next UI pass
        c.call(0x400D854E)
        c.periods(40)
        r.keep()
    event("STOP 0x400d854e called while playing (the other STOP)", stop_other, True)

    def switch_stopped():
        r.ptn_trig(0)
        c.periods(60)
        r.keep()
    event("pattern switch while stopped (PTN + TRIG 1)", switch_stopped, None)
    f.clear_all()
    return out


TSL, TSL_GET, TSL_SET = 0x405CE8A9, 0x400BBB0E, 0x400BBB2E     # stock's TRK SELECT byte, its getter, its setter (PERSONALIZE's)
TSV_KEYS = 0x40072510                                   # TrackSelectionView's key handler (view, event: +12 code, +16 flags)
TSV_VT = 0x401E2B68                                     # its vtable (the constructor 0x400714c0 writes it)
UI_TRACK, MAIN_VIEW = 0x42432A6C, 0x44648980
K_TRK, K_TRIG1 = 16, 25


def ram(a: int) -> bool:
    return 0x40000000 <= a < 0x48000000 and not a & 3


def views(r) -> list[int]:
    """the vtables of the screen's views, top first (emu_live_ctl9.Rig.views)"""
    c = r.c
    mv = c.long(MAIN_VIEW)
    s = c.long(mv + 44) if ram(mv) else 0
    n = c.long(s + 28) if ram(s) else 0
    out = []
    while ram(n) and n != s + 20 and len(out) < 32:
        v = c.long(n + 8)
        out.append(c.long(v) if ram(v) else 0)
        n = c.long(n)
    return out


def part_trk(r, f: Fill, k: Checks) -> dict:
    from unicorn import UC_HOOK_CODE
    c, stock = r.c, f.stock
    seen: list = []

    def tsv(uc, address, size, user):
        sp = uc.reg_read(r.K.UC_M68K_REG_A7)
        ev = struct.unpack(">I", bytes(uc.mem_read(sp + 8, 4)))[0]
        seen.append(list(struct.unpack(">2I", bytes(uc.mem_read(ev + 12, 8)))))
    r.uc.hook_add(UC_HOOK_CODE, tsv, begin=TSV_KEYS, end=TSV_KEYS)
    sets: list = []

    def setter(uc, address, size, user):
        sp = uc.reg_read(r.K.UC_M68K_REG_A7)
        sets.append(struct.unpack(">I", bytes(uc.mem_read(sp + 4, 4)))[0])
    r.uc.hook_add(UC_HOOK_CODE, setter, begin=TSL_SET, end=TSL_SET)

    def tick() -> int:
        return c.long(TICK) & 0xFFF

    def wait_ticks(t0: int, n: int) -> None:
        for _ in range(400):
            if (tick() - t0) & 0xFFF >= n:
                return
            c.periods(4)

    t0 = tick()
    c.periods(40)
    per = ((tick() - t0) & 0xFFF) / 40
    print(f"  trk: {per:.3f} panel ticks a period", flush=True)
    out: dict = {"ticks_per_period": per, "cases": []}
    msgs = (lambda: c.long(r.lay["lc_msgs_shown"])) if not stock else (lambda: 0)
    toggles = (lambda: c.long(r.lay["tsl_toggles"])) if not stock else (lambda: 0)

    def case(label, start, act, want_build, want_track=None):
        c.poke(TSL, bytes([start]))
        r.keep()
        seen.clear()
        sets.clear()
        m0, g0, tr0 = msgs(), toggles(), c.read(UI_TRACK, 1)[0]
        info = act() or {}
        c.periods(40)
        v = c.read(TSL, 1)[0]
        got = c.call(TSL_GET)[0] & 0xFF
        want = start if stock else want_build
        row = {"label": label, "start": start, "value": v, "getter": got, "setter": list(sets), "msgs": msgs() - m0,
               "toggles": toggles() - g0, "track": c.read(UI_TRACK, 1)[0], "track_before": tr0, "tsv": list(seen), **info}
        out["cases"].append(row)
        print(f"  {row}", flush=True)
        changed = want != start
        k.expect(f"trk: {label}: TRK SELECT {start} -> {want}", v == want and got == want, f"byte {v}, getter {got}")
        k.expect(f"trk: {label}: stock's setter 0x400bbb2e called {'once with ' + str(want) if changed else 'never'}",
                 sets == ([want] if changed else []), f"{sets}")
        if not stock:
            k.expect(f"trk: {label}: {1 if changed else 0} toggle, {1 if changed else 0} message",
                     row["toggles"] == int(changed) and row["msgs"] == int(changed), f"{row['toggles']} {row['msgs']}")
        if want_track is not None:
            k.expect(f"trk: {label}: track {want_track + 1} selected (stock's track select)", row["track"] == want_track,
                     f"track {row['track'] + 1}")
        return row

    def press_view() -> bool:
        r.keys(K_TRK, True, 4)                          # stock's view up 4 periods after the press: no delay
        return any(v == TSV_VT for v in views(r))

    def hold_select(t):
        up = press_view()
        r.keys(K_TRIG1 + t, True, 4)
        r.keys(K_TRIG1 + t, False, 4)
        r.keys(K_TRK, False, 8)
        return {"view_on_press": up, "views_after": [hex(x) for x in views(r)[:4]]}

    def tap():
        r.keys(K_TRK, True, 4)
        r.keys(K_TRK, False, 4)

    def double(t=None):
        tap()
        t1 = tick()
        info = {"view_on_second": press_view(), "gap_ticks": (tick() - t1) & 0xFFF}
        if t is not None:
            r.keys(K_TRIG1 + t, True, 4)
            r.keys(K_TRIG1 + t, False, 4)
        r.keys(K_TRK, False, 8)
        if not stock:
            info["msg_up"] = c.read(r.lay["lc_msg_up"], 1)[0]
            info["png"] = c.panel.screen(f"trk_double_{len(out['cases'])}")
        return info

    def slow():
        tap()
        wait_ticks(tick(), 60)                          # 0.5 s: past the 0.3 s window
        tap()

    def long_first():
        r.keys(K_TRK, True, 4)
        wait_ticks(tick(), 60)                          # held 0.5 s: not a tap
        r.keys(K_TRK, False, 4)
        tap()

    def trig_between():
        tap()
        r.keys(K_TRIG1 + 1, True, 4)
        r.keys(K_TRIG1 + 1, False, 4)
        tap()

    c.poke(UI_TRACK, bytes([0]))
    row = case("[TRK] held + [TRIG] 3", 0, lambda: hold_select(2), 0, 2)
    k.expect("trk: [TRK] held: stock's TrackSelectionView up 4 periods after the press, its handler sees the release",
             row["view_on_press"] and [K_TRK, 0] in [[a, b & 1] for a, b in row["tsv"]], f"{row['tsv']}")
    case("one tap", 0, tap, 0)
    case("two taps 0.5 s apart", 0, slow, 0)
    case("a long first press, then a tap", 0, long_first, 0)
    case("a [TRIG] tap between the two", 0, trig_between, 0)
    row = case("a double tap, [TRIG] 5 on the second press", 0, lambda: double(4), 1, 4)
    k.expect("trk: the double tap's second press is stock's too (the view up 4 periods after it)", row["view_on_second"],
             f"{row}")
    if not stock:
        k.expect("trk: the message box up after the double tap", row.get("msg_up") == 1, f"{row.get('msg_up')}")
    case("a double tap again", 1, double, 0)
    case("a double tap from MANUAL", 2, double, 1)
    case("a double tap from INVERTED", 3, double, 1)
    c.poke(TSL, bytes([0]))
    if not stock:
        out["counters"] = {n: c.long(r.lay[n]) for n in ("tsl_toggles", "tsl_taps")}
    return out


def lrx(r, args: bytes):
    s, d = r.rx(94, args)
    return s, d


def reply(d: bytes) -> dict:
    if len(d) < 22:
        return {"short": d.hex()}
    op, ours, lat, pend, glob, fill = struct.unpack(">BHHHBH", d[:10])
    ccs, stops, sw = struct.unpack(">3I", d[10:22])
    return {"op": op, "ours": ours, "latched": lat, "pending": pend, "global": glob, "filling": fill, "ccs": ccs,
            "stops": stops, "switches": sw, "len": len(d)}


def part_live(r, f: Fill, k: Checks) -> None:
    c = r.c
    f.clear_all()
    c.poke(r.lay["lc_on"], b"\0")
    s, d = lrx(r, bytes([0, 0, 9]))
    k.expect("live: SET before LIVE ON: status 4, nothing changed", s == 4 and f.mask() == 0, f"status {s} {f.mask():#06x}")
    s, d = lrx(r, bytes([255]))
    k.expect("live: READ before LIVE ON: status 0, 22 bytes", s == 0 and len(d) == 22, f"status {s} {d.hex()}")
    s, d = r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    k.expect("live: LIVE ON: protocol 24, 131 bytes", s == 0 and len(d) == 131 and d[0] == 24, f"status {s} {d[:1].hex()} {len(d)}")
    s, d = lrx(r, bytes([0, 0, 9]))
    k.expect("live: SET 0x0009: tracks 1 and 4", s == 0 and f.mask() == 0x0009 and reply(d).get("ours") == 9, f"{s} {reply(d)}")
    s, d = lrx(r, bytes([1, 0, 0x10]))
    k.expect("live: ON 0x0010: tracks 1, 4, 5", s == 0 and f.mask() == 0x0019, f"{s} {f.mask():#06x}")
    s, d = lrx(r, bytes([2, 0, 0x01]))
    k.expect("live: OFF 0x0001: tracks 4, 5", s == 0 and f.mask() == 0x0018, f"{s} {f.mask():#06x}")
    got = c.call(COND, T, 0, 100, 1, -1, 0)[0] & 0xFF
    k.expect("live: track 4 set by 94: a FILL trig plays (cond test 0)", got == 0, f"got {got}")
    f.setb(F_LATCHED, 0, 1)
    f.setb(F_PENDING, 8, 1)
    s, d = lrx(r, bytes([255]))
    rp = reply(d)
    k.expect("live: READ: ours 0x0018, latched 0x0001, pending 0x0100, global 0, filling 0x0019",
             s == 0 and rp.get("ours") == 0x18 and rp.get("latched") == 1 and rp.get("pending") == 0x100 and rp.get("global") == 0
             and rp.get("filling") == 0x19 and rp.get("op") == 255, f"{s} {rp}")
    f.setb(F_GLOBAL, 0, 1)
    s, d = lrx(r, bytes([255]))
    rp = reply(d)
    k.expect("live: READ with the global fill: global 1, filling 0xffff", rp.get("global") == 1 and rp.get("filling") == 0xFFFF, f"{rp}")
    k.expect("live: the counters are tf_ccs, tf_stops, tf_switches",
             [rp.get("ccs"), rp.get("stops"), rp.get("switches")] == [c.long(r.lay[n]) for n in ("tf_ccs", "tf_stops", "tf_switches")],
             f"{rp}")
    s, _ = lrx(r, bytes([3, 0, 1]))
    k.expect("live: op 3: status 2", s == 2, f"status {s}")
    s, _ = lrx(r, bytes([0, 1]))
    k.expect("live: SET without its whole mask: status 2", s == 2, f"status {s}")
    s, _ = lrx(r, b"")
    k.expect("live: no op: status 2", s == 2, f"status {s}")
    s, d = lrx(r, bytes([0, 0xFF, 0xFF]))
    k.expect("live: SET 0xffff: every track", s == 0 and f.mask() == 0xFFFF, f"{f.mask():#06x}")
    s, d = lrx(r, bytes([0, 0, 0]))
    k.expect("live: SET 0: none", s == 0 and f.mask() == 0, f"{f.mask():#06x}")
    msg = HDR + L1.pack7(bytes([0x12, 0x34, 94, 1, 0, 4])) + b"\xF7"
    out = b""
    c.poke(SCRATCH, msg)
    n0 = len(r.sent)
    c.call(r.lay["smp_rx"], SCRATCH, len(msg), 2)
    if len(r.sent) > n0:
        out = L1.unpack7(bytes(r.sent[-1][6:-1]))
    k.expect("live: ON 0x0004 through link.c smp_rx: reply 0xDE, status 0, track 3 set",
             len(out) >= 4 and out[2] == 0xDE and out[3] == 0 and f.mask() == 4, f"{bytes(out[:8]).hex()} {f.mask():#06x}")
    f.clear_all()
    r.rx(44, bytes([2]))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    r = L8.Rig(a)
    k = Checks()
    f = Fill(r, a.stock)
    w = Watch(r)
    r.c.machine.flush()
    rep: dict = {"stock": a.stock}
    if a.stock:
        rep["unused"] = part_unused(r, f, w, k)
    rep["cond"] = part_cond(r, f, k)
    part_ui(r, f, k)
    rep["cc"] = part_cc(r, f, w, k)
    rep["clears"] = part_clears(r, f, w, k)
    rep["trk"] = part_trk(r, f, k)
    if not a.stock:
        part_live(r, f, k)
        rep["counters"] = {n: r.c.long(r.lay[n]) for n in ("tf_ccs", "tf_stops", "tf_switches")}
        print("counters", rep["counters"], flush=True)
    rep["rows"], rep["fails"] = k.rows, k.fails
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    for x in k.fails:
        print("FAIL", x)
    print("PASS" if not k.fails else "FAIL")
    return 1 if k.fails else 0


if __name__ == "__main__":
    sys.exit(main())
