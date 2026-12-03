"""CUE to USB on the emulator (csrc/cue/cue.c; docs/design/sampling/cue-usb.md): the gate's `cue` check.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot, the build installed.

    none       keys that are not the cue's (FUNC tapped alone, [TRIG] alone, FUNC + FX, knob A outside cue mode): the cue
               never on, nothing of the cue's writes 0x80005374 or a send cell, cue_usb off; FUNC held + [TRIG 3] with no
               click before is stock's quick mute (mutes, unmutes)
    jank       (2026-12-01, cue mode only with jank as the DAC: full-speed mode 5 with its IN stream, live control's
               host, no Launchpad) the click and a half refused with no live-control host, with no USB audio (usbfs_on
               0, and usbfs_on with the stream stopped), with a Launchpad (LIVE ON 1, and 3): no cue mode, FUNC held +
               [TRIG] stock's quick mute; accepted with all of them, jank declared as the DAC (LIVE ON 2, protocol 15)
               and an older jank alone (LIVE ON 0, the rest of the check). The emulator has no USB host: the
               stream is in_pkts moved at each cue_poll, the host's keepalive lc_at = FRAMES there
    mode       FUNC clicked, then pressed and held: cue mode, the 16 [TRIG] LEDs all very dim magenta (83)
    dim        [TRIG 3] tapped: DIM on 3: TO MAIN and the frame as with no cue, the sends untouched, cue_usb (main + 6 / 7
               at balance 64), [TRIG 3] bright magenta 97, the other 15 dim (83)
    bright     [TRIG 3] held 0.4 s: BRIGHT: 0x80005374 and the frame's +0x2c bit 2, the slot's cells 86..88 = 0 (voice
               slots 5, 6 made track 3's), the others untouched
    knobs      A +10, B -20 in cue mode: volume 110, balance 44, the gains follow
    leave      FUNC let go: cue mode off, the cue kept, the [TRIG] LEDs stock's (as with no cue: no purple); a [TRIG]
               afterwards is stock's
    off        BRIGHT held again: no cue, every word back; moved: DIM on 5 then a tap on 2: DIM on 2 alone
    late       a second press after a second: plain FUNC (stock's quick mute)
    drop       cue mode held with BRIGHT on 3 made by the keys, then jank goes (usbfs_on 0, the stream stops): cue mode
               left, the keys' cue cleared (0x80005374, the frame, cue_usb back), no purple; FUNC still held + [TRIG]
               stock's quick mute; a cue made by CUE SET stays when jank goes
    usb        mode 5, a known pattern in the receive halves: B 0 main exactly, B 127 the track exactly, B 64 the blend;
               the cue off: stock's USB OUT again
    live       LIVE STATUS protocol 15, 131 bytes, 125..130 (cue mode, mode, mask, A, B); CUE SET 76 forms, refusals
    cost       the instructions of cue_frame a frame (no cue, BRIGHT) and of cue_key an item

Usage (bench): python -u scripts/emu_cue.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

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

L8 = importlib.import_module("emu_live_ctl8")

SETTINGS = 0x42432A61
SET_TO_MAIN = SETTINGS + 264
MUTE = 0x42432A85
ISR_TO_MAIN, USB_BYTES = 0x80005374, 0x80005362
FRAME = 0x80005E60
KIT_PTR, VOICE_SOUND = 0x800052A0, 0x800052A8
MIRROR, TARGET = 0x800068E4 + 34, 0x80003AF0 + 34
SENDS = (86, 87, 88)
REC_OBJ, RO_GRID, GRID_SET = 0x446488C8, 624, 0x40055D48
K_FUNC, K_FX, K_TRIG1 = 17, 5, 25
LED_TRIG0 = 26
LED_CUED = 97                                           # cue mode: the cued track's [TRIG], magenta brightest
LED_IDLE = 83                                           # ... the other 15 (all 16 with no cue), magenta level 2


def trig_purple(lv, t):
    """cue mode's [TRIG] LEDs: track t's (2, 97), the other 15 (2, 83)"""
    return all(lv[LED_TRIG0 + k] == [2, LED_CUED if k == t else LED_IDLE] for k in range(16))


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
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
    lay = r.lay
    need = [n for n in ("cue_key", "cue_frame", "cue_state", "cue_rx", "cue_led_claims") if n not in lay]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1
    syms = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    order = sorted(syms.items(), key=lambda x: x[1])

    def span(name):
        lo = syms[name]
        return lo, next(v for k, v in order if v > lo)

    fails: list[str] = []
    report: dict = {}

    def check(what: str, ok: bool, detail: str = "") -> None:
        print(f"  {'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""), flush=True)
        if not ok:
            fails.append(what)

    def rd32(va):
        return struct.unpack(">I", c.read(va, 4))[0]

    def rd16(va):
        return struct.unpack(">H", c.read(va, 2))[0]

    # the cue's code: its writes to stock's words, its instructions, the items it dropped
    cue_lo = min(syms[n] for n in syms if n.startswith("cue_"))
    cue_hi = max(span(n)[1] for n in syms if n.startswith("cue_"))
    writes: list = []

    def on_write(uc_, access, address, size, value, user):
        pc = uc_.reg_read(r.K.UC_M68K_REG_PC)
        if cue_lo <= pc < cue_hi:
            writes.append((address, size, value))
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=ISR_TO_MAIN, end=ISR_TO_MAIN + 3)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=USB_BYTES, end=USB_BYTES + 3)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=MIRROR, end=MIRROR + 202 * 16)
    cost = {"frame_calls": 0, "frame_instr": 0, "frame_max": 0, "cur": 0, "key_calls": 0, "key_instr": 0, "key_max": 0,
            "kcur": 0}
    flo, fhi = span("cue_frame")
    klo, khi = span("cue_key")

    def on_frame_ins(uc_, address, size, user):
        cost["frame_instr"] += 1
        cost["cur"] += 1

    def on_frame_in(uc_, address, size, user):
        cost["frame_max"] = max(cost["frame_max"], cost["cur"])
        cost["cur"] = 0
        cost["frame_calls"] += 1

    def on_key_ins(uc_, address, size, user):
        cost["key_instr"] += 1
        cost["kcur"] += 1

    def on_key_in(uc_, address, size, user):
        cost["key_max"] = max(cost["key_max"], cost["kcur"])
        cost["kcur"] = 0
        cost["key_calls"] += 1
    uc.hook_add(UC_HOOK_CODE, on_frame_ins, begin=flo, end=fhi - 1)
    uc.hook_add(UC_HOOK_CODE, on_frame_in, begin=flo, end=flo)
    uc.hook_add(UC_HOOK_CODE, on_key_ins, begin=klo, end=khi - 1)
    uc.hook_add(UC_HOOK_CODE, on_key_in, begin=klo, end=klo)
    # jank as the DAC, simulated (no USB host on the emulator): at each cue_poll the IN stream's packet counter moves
    # and the host's keepalive refreshes the lease
    IN_PKTS = lay["usbfs_rec"] + 0x64
    sim = {"stream": False, "host": False}

    def on_poll(uc_, address, size, user):
        if sim["stream"]:
            n = struct.unpack(">I", bytes(uc_.mem_read(IN_PKTS, 4)))[0]
            uc_.mem_write(IN_PKTS, struct.pack(">I", (n + 1) & 0xFFFFFFFF))
        if sim["host"]:
            uc_.mem_write(lay["lc_at"], bytes(uc_.mem_read(L8.FRAMES, 4)))
    plo, _ = span("cue_poll")
    uc.hook_add(UC_HOOK_CODE, on_poll, begin=plo, end=plo)
    c.machine.flush()

    def jank(usbfs=None, stream=None, host=None, live=None):
        """usbfs: usbfs_on; stream: the IN stream; host: live control's keepalive (off: lc_at 0); live: LIVE ON's byte
        (0 jank alone, 1 with a Launchpad)"""
        if usbfs is not None:
            c.poke(lay["usbfs_on"], struct.pack(">I", int(usbfs)))
        if stream is not None:
            sim["stream"] = stream
        if host is not None:
            sim["host"] = host
            if not host:
                c.poke(lay["lc_at"], bytes(4))
        if live is not None:
            r.rx(44, bytes([1, live]))
        c.machine.flush()
        c.periods(1600 if stream is False else 20)

    def lc_on():
        return c.read(lay["lc_on"], 1)[0]

    def cue():
        st = rd16(lay["cue_state"])
        return st >> 8 & 3, st & 15

    def usb():
        return tuple(c.read(USB_BYTES, 4))

    def leds():
        return r.leds()

    def voices_of(t):
        snd = rd32(KIT_PTR) + 52 + 1163 * t
        return [b for b in range(16) if rd32(VOICE_SOUND + 4 * b) == snd]

    def cells(b, base):
        return [rd16(base + 202 * b + 2 * s) for s in SENDS]

    def snapshot_state():
        return {"isr": rd32(ISR_TO_MAIN), "f2c": rd16(FRAME + 0x2C), "f2e": rd16(FRAME + 0x2E), "usb": usb(),
                "set": struct.unpack(">I", c.read(SET_TO_MAIN, 4))[0], "mute": rd32(MUTE)}

    def cost_snap():
        return dict(cost)

    def usbw():
        return [rd32(lay["cue_usb"] + 4 * k) for k in range(5)]

    def vol_bal():
        return c.read(lay["cue_vol"], 1)[0], c.read(lay["cue_bal"], 1)[0]

    def on_():
        return c.read(lay["cue_on"], 1)[0]

    def knob(enc, delta, n=4):
        r.m.pc = r.c.panel.panelin.encoder(r.m.m, r.c.panel.profile, enc, delta)
        c.periods(n)

    def enter():
        """the click and a half: FUNC pressed and let go, pressed again and held"""
        r.keys(K_FUNC, True, 4)
        r.keys(K_FUNC, False, 20)
        r.keys(K_FUNC, True, 8)

    def tap(t):
        r.keys(K_TRIG1 + t, True, 6)
        r.keys(K_TRIG1 + t, False, 10)

    def hold(t):
        r.keys(K_TRIG1 + t, True, 700)
        r.keys(K_TRIG1 + t, False, 10)

    def leave():
        r.keys(K_FUNC, False, 30)

    def gains(b):
        g = lambda v: 0x80000000 if v == 127 else (-(v * 16909320)) & 0xFFFFFFFF   # noqa: E731
        return g(127 - b), g(b)

    # ---- none: keys that are not the cue's, stock's quick mute
    c.periods(20)
    base = snapshot_state()
    report["base"] = {k: (v if not isinstance(v, int) else hex(v)) for k, v in base.items()}
    leds0 = leds()
    writes.clear()
    k0 = cost_snap()
    r.keys(K_FUNC, True, 4)
    r.keys(K_FUNC, False, 30)                           # FUNC tapped alone (armed a second, nothing follows)
    c.periods(1600)
    r.keys(K_TRIG1 + 4, True, 4)                        # [TRIG 5] alone: stock's
    r.keys(K_TRIG1 + 4, False, 20)
    r.keys(K_FUNC, True, 4)                             # FUNC + FX: stock's
    r.keys(K_FX, True, 4)
    r.keys(K_FX, False, 4)
    r.keys(K_FUNC, False, 20)
    vb0 = vol_bal()
    knob(0, 5)                                          # knob A outside cue mode: stock's
    c.periods(300)
    after = snapshot_state()
    check("none: the cue stays off, cue mode never entered", cue() == (0, 0) and on_() == 0, str(cue()))
    check("none: nothing of the cue's writes 0x80005374 or a send cell", not writes, str(writes[:6]))
    check("none: cue_usb off", usbw()[0] == 0, str(usbw()))
    check("none: 0x80005374, the frame's +0x2c/+0x2e, stock's USB OUT bytes as before", all(
        after[k] == base[k] for k in ("isr", "f2c", "f2e", "usb")), f"{base} -> {after}")
    check("none: knob A outside cue mode is not the cue's", vol_bal() == vb0, f"{vb0} -> {vol_bal()}")
    lv = leds()
    check("none: [TRIG 5] reached stock (its LED lit as stock lights the active track)",
          lv[LED_TRIG0 + 4] != leds0[LED_TRIG0 + 4] or lv[LED_TRIG0 + 4][0] == 2,
          f"{leds0[LED_TRIG0 + 4]} -> {lv[LED_TRIG0 + 4]}")
    report["cost_none_frame"] = {"calls": cost["frame_calls"] - k0["frame_calls"],
                                 "instr": cost["frame_instr"] - k0["frame_instr"], "max": cost["frame_max"]}
    mq = rd32(MUTE)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 2, True, 6)
    m_on = rd32(MUTE)
    r.keys(K_TRIG1 + 2, False, 6)
    r.keys(K_FUNC, False, 30)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 2, True, 6)
    m_off = rd32(MUTE)
    r.keys(K_TRIG1 + 2, False, 6)
    r.keys(K_FUNC, False, 30)
    check("quick mute: FUNC held + [TRIG 3] (no click before) mutes and unmutes track 3 as stock; no cue",
          m_on == mq | 4 and m_off == mq and cue() == (0, 0), f"{mq:#x} -> {m_on:#x} -> {m_off:#x}, cue {cue()}")

    # ---- jank: the click and a half refused unless jank is the DAC (full-speed mode 5 streaming, the host, no Launchpad)
    def refused(what, t):
        n0 = rd32(lay["cue_refused"])
        mq = rd32(MUTE)
        enter()                                         # the click and a half, FUNC held
        on = on_()
        r.keys(K_TRIG1 + t, True, 6)                    # FUNC held + [TRIG]: stock's quick mute
        m_on = rd32(MUTE)
        r.keys(K_TRIG1 + t, False, 6)
        lv = leds()
        r.keys(K_FUNC, False, 30)
        r.keys(K_FUNC, True, 6)                         # again: unmuted
        r.keys(K_TRIG1 + t, True, 6)
        r.keys(K_TRIG1 + t, False, 6)
        r.keys(K_FUNC, False, 30)
        check(f"jank: {what}: the click and a half refused (no cue mode, no purple), FUNC held + [TRIG {t + 1}] stock's "
              "quick mute (mutes, unmutes), no cue", on == 0 and rd32(lay["cue_refused"]) == n0 + 1 and
              m_on == mq | 1 << t and rd32(MUTE) == mq and cue() == (0, 0) and [2, LED_IDLE] not in lv[LED_TRIG0:LED_TRIG0 + 16],
              f"on {on} refused {n0}->{rd32(lay['cue_refused'])} mute {mq:#x}->{m_on:#x}->{rd32(MUTE):#x} cue {cue()} "
              f"lc_on {lc_on()}")
    jank(usbfs=1, stream=True, host=False)
    refused("full-speed audio streaming, no live-control host", 3)
    jank(usbfs=0, stream=True, host=True, live=0)
    refused("live control's host alone (LIVE ON 0), no USB audio (usbfs_on 0)", 3)
    jank(usbfs=1, stream=False)
    refused("the host, full-speed mode 5, the IN stream stopped a second", 3)
    jank(stream=True, live=1)
    lp = lc_on()
    refused(f"the host with a Launchpad (LIVE ON 1, lc_on {lp})", 3)
    jank(live=3)
    refused(f"the host with a Launchpad that also says DAC (LIVE ON 3, lc_on {lc_on()})", 3)
    # protocol 15 (2026-12-02): jank declares the role, LIVE ON 2 = jank is the DAC, no Launchpad: cue mode is entered
    jank(live=2)
    lp2 = lc_on()
    enter()
    on2 = on_()
    r.keys(K_FUNC, False, 30)
    check("jank: jank declared as the DAC (LIVE ON 2, protocol 15): live control on (lc_on 2) and the click and a half "
          "enters cue mode", lp2 == 2 and on2 == 1 and on_() == 0, f"lc_on {lp2} cue mode {on2} then {on_()}")
    jank(live=0)
    pk0 = rd32(IN_PKTS)
    c.periods(20)
    now, pk1, at = rd32(L8.FRAMES), rd32(IN_PKTS), rd32(lay["lc_at"])
    check("jank: jank alone (LIVE ON 0): lc_on 0, usbfs_on 1, REMOTE CONTROL ON, the stream (in_pkts moves) and the "
          "lease (lc_at) fresh", lc_on() == 0 and rd32(lay["usbfs_on"]) == 1 and lp == 1 and pk1 != pk0 and
          0 <= now - at < 1500 and c.read(lay["set_remote"], 1)[0] == 1,
          f"lc_on {lc_on()} (Launchpad {lp}) in_pkts {pk0}->{pk1} FRAMES {now} lc_at {at} "
          f"remote {c.read(lay['set_remote'], 1)[0]} usbfs_on {rd32(lay['usbfs_on'])}")

    # ---- cue mode: entered, the LEDs, DIM by a tap
    snd3 = rd32(KIT_PTR) + 52 + 1163 * 2
    vs_saved = {b: rd32(VOICE_SOUND + 4 * b) for b in (5, 6)}
    for b in (5, 6):                                    # voice slots 5 and 6 made track 3's (the snapshot is stopped)
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", snd3))
    c.periods(10)
    check("sends: before the cue, track 3's slots carry sends (cells 86..88 not all 0)",
          all(any(cells(b, MIRROR)) for b in (5, 6)), str([cells(b, MIRROR) for b in (5, 6)]))
    mute0 = rd32(MUTE)
    enter()
    lv = leds()
    check("mode: the click and a half -> cue mode, no cue yet: all 16 [TRIG] LEDs dim magenta (2, 83)", on_() == 1 and
          all(lv[LED_TRIG0 + k] == [2, LED_IDLE] for k in range(16)), f"on {on_()} {[lv[LED_TRIG0 + k] for k in range(16)]}")
    tap(2)
    c.periods(10)
    st = snapshot_state()
    check("dim: [TRIG 3] tapped in cue mode -> DIM on track 3, stock's mute unchanged", cue() == (1, 2) and
          rd32(MUTE) == mute0, f"{cue()} mute {rd32(MUTE):#x}")
    check("dim: 0x80005374 and the frame as with no cue; track 3's sends untouched", st["isr"] == base["isr"] and
          st["f2c"] == base["f2c"] and all(cells(b, MIRROR) == cells(b, TARGET) for b in (5, 6)), str(st))
    d3, d4 = gains(64)
    check("dim: cue_usb on, main and channels 6 / 7 at balance 64", usbw() == [1, d3, d4, 6, 7],
          f"{[hex(x) for x in usbw()]}")
    lv = leds()
    check("dim: [TRIG 3] (cued) bright magenta (2, 97), the other 15 dim magenta (2, 83) (cue mode)",
          trig_purple(lv, 2), str([lv[LED_TRIG0 + k] for k in range(16)]))
    # ---- BRIGHT by a hold, the knobs
    k1 = cost_snap()
    hold(2)
    c.periods(10)
    st = snapshot_state()
    check("bright: [TRIG 3] held 0.4 s -> BRIGHT on track 3", cue() == (2, 2), str(cue()))
    check("bright: 0x80005374 = settings + 264 | bit 2, the frame's +0x2c too, the settings untouched",
          st["isr"] == base["set"] | 4 and st["f2c"] == (base["f2c"] | 4) and st["set"] == base["set"], str(st))
    check("bright: track 3's slots: cells 86..88 = 0; the others' = the target's", all(
        cells(b, MIRROR) == [0, 0, 0] for b in (5, 6)) and all(cells(b, MIRROR) == cells(b, TARGET)
                                                              for b in range(16) if b not in (5, 6)),
          str([cells(b, MIRROR) for b in (5, 6)]))
    report["cost_bright_frame"] = {"calls": cost["frame_calls"] - k1["frame_calls"],
                                   "instr": cost["frame_instr"] - k1["frame_instr"]}
    knob(0, 10)
    knob(1, -20)
    vb = vol_bal()
    d3, d4 = gains(vb[1])
    c.periods(4)
    check("knobs: in cue mode A +10 -> volume 110, B -20 -> balance 44, the gains follow B",
          vb == (110, 44) and usbw()[1:3] == [d3, d4], f"{vb} {[hex(x) for x in usbw()]}")
    lv = leds()
    check("bright: in cue mode [TRIG 3] (cued) bright magenta (2, 97), the other 15 dim magenta (2, 83)",
          trig_purple(lv, 2), str([lv[LED_TRIG0 + k] for k in range(16)]))
    leave()
    c.periods(10)
    lv = [leds()[LED_TRIG0 + k] for k in range(16)]
    claims = rd32(lay["cue_led_claims"])
    c.periods(20)
    # 2026-12-01 (the User on the DN2): the purple only while cue mode is held; outside it the [TRIG] LEDs are stock's.
    # The control: the same moment with no cue at all (CUE SET off: nothing of the cue's draws), where the build's
    # [TRIG] LEDs are stock's own; then BRIGHT on 3 again by CUE SET (the cue itself stays set, as designed)
    r.rx(76, bytes([0, 0, 0]))
    c.periods(20)
    lv_none = [leds()[LED_TRIG0 + k] for k in range(16)]
    r.rx(76, bytes([2, 0, 4]))
    c.periods(20)
    lv_again = [leds()[LED_TRIG0 + k] for k in range(16)]
    check("leave: FUNC let go -> cue mode off, the cue kept (BRIGHT on 3); no purple: every [TRIG] LED as with no cue "
          "(stock's), the cue's LED walk idle",
          on_() == 0 and cue() == (2, 2) and lv == lv_none == lv_again and [2, LED_CUED] not in lv
          and [2, LED_IDLE] not in lv
          and rd32(lay["cue_led_claims"]) == claims,
          f"on {on_()} cue {cue()} ours {lv[:4]} no cue {lv_none[:4]} again {lv_again[:4]} claims {claims} -> "
          f"{rd32(lay['cue_led_claims'])}")
    tap(5)
    check("after: [TRIG 6] out of cue mode is stock's (the cue unchanged)", cue() == (2, 2), str(cue()))
    # ---- off
    enter()
    hold(2)
    leave()
    c.periods(20)
    st = snapshot_state()
    check("off: held again on the BRIGHT track -> no cue; 0x80005374, the frame, cue_usb, the sends back",
          cue()[0] == 0 and st["isr"] == base["isr"] and st["f2c"] == base["f2c"] and usbw()[0] == 0 and
          all(cells(b, MIRROR) == cells(b, TARGET) for b in (5, 6)), f"{cue()} {st} {usbw()}")
    for b, v in vs_saved.items():
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", v))
    # ---- moved
    enter()
    tap(4)
    tap(1)
    leave()
    check("moved: DIM on 5, then a tap on 2 -> DIM on track 2 alone", cue() == (1, 1), str(cue()))
    # ---- late: a second press 1,600 frames after the click is a plain FUNC: [TRIG 7] is stock's quick mute
    r.keys(K_FUNC, True, 4)
    r.keys(K_FUNC, False, 20)
    c.periods(1600)
    m0 = rd32(MUTE)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 6, True, 6)
    m1 = rd32(MUTE)
    r.keys(K_TRIG1 + 6, False, 6)
    r.keys(K_FUNC, False, 20)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 6, True, 6)
    r.keys(K_TRIG1 + 6, False, 6)
    r.keys(K_FUNC, False, 20)
    check("late: a second press after a second is no cue mode ([TRIG 7] stock's quick mute, the cue unchanged)",
          cue() == (1, 1) and m1 == m0 | 0x40 and rd32(MUTE) == m0, f"{cue()} {m0:#x} {m1:#x}")

    # ---- drop: jank goes while cue mode is held
    for b in (5, 6):
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", snd3))
    c.periods(10)
    enter()
    hold(2)
    c.periods(10)
    held = (on_(), cue(), snapshot_state()["isr"])
    d0 = rd32(lay["cue_drops"])
    jank(usbfs=0)
    st = snapshot_state()
    lv = leds()
    check("drop: cue mode held with BRIGHT on 3 (the keys'), jank goes (usbfs_on 0) -> cue mode left, the cue cleared; "
          "0x80005374, the frame, cue_usb, the sends back; no purple",
          held[0] == 1 and held[1] == (2, 2) and held[2] == base["set"] | 4 and on_() == 0 and cue() == (0, 0) and
          rd32(lay["cue_drops"]) == d0 + 1 and st["isr"] == base["isr"] and st["f2c"] == base["f2c"] and
          usbw()[0] == 0 and all(cells(b, MIRROR) == cells(b, TARGET) for b in (5, 6)) and
          [2, LED_IDLE] not in lv[LED_TRIG0:LED_TRIG0 + 16] and [2, LED_CUED] not in lv[LED_TRIG0:LED_TRIG0 + 16],
          f"held {held} -> on {on_()} cue {cue()} drops {d0}->{rd32(lay['cue_drops'])} {st} {usbw()}")
    mq = rd32(MUTE)
    r.keys(K_TRIG1 + 7, True, 6)                        # FUNC still held: [TRIG 8] stock's quick mute
    m_on = rd32(MUTE)
    r.keys(K_TRIG1 + 7, False, 6)
    r.keys(K_FUNC, False, 30)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 7, True, 6)
    r.keys(K_TRIG1 + 7, False, 6)
    r.keys(K_FUNC, False, 30)
    check("drop: FUNC still held after the drop + [TRIG 8] -> stock's quick mute (mutes, unmutes), no cue",
          m_on == mq | 0x80 and rd32(MUTE) == mq and cue() == (0, 0), f"{mq:#x} {m_on:#x} {rd32(MUTE):#x} {cue()}")
    for b, v in vs_saved.items():
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", v))
    jank(usbfs=1, stream=True)
    r.rx(76, bytes([2, 0, 4]))                          # the host's cue (CUE SET): BRIGHT on 3
    c.periods(10)
    jank(usbfs=0, stream=False)
    check("drop: a cue made by CUE SET stays when jank goes (the host's)", cue() == (2, 2), str(cue()))
    r.rx(76, bytes([0, 0, 0]))
    c.periods(10)
    jank(host=False)

    # ---- the USB pair in mode 5: a known pattern in the receive halves, the headphone mix read back
    MODE, RXB, OUT1 = 0x4058F2A8, 0x4E6E7100, 0x4664C074
    vals = {0: 0x100000, 1: 0x080000, 4: 0x040000, 5: 0x020000}
    mode0 = rd32(MODE)
    saved_rx = c.read(RXB, 0x1000)
    for h in range(2):
        for i in range(32):
            for ch, v in vals.items():
                c.poke(RXB + 4 * (ch + 16 * (i + 32 * h)), struct.pack(">I", v))
    c.poke(MODE, struct.pack(">I", 5))
    c.machine.flush()
    usbrows = {}
    for bal in (0, 127, 64):
        s_, _ = r.rx(76, bytes([1, 0, 2, 100, bal]))     # DIM on track 2 (channels 4, 5), B = bal
        c.periods(6)
        lr = struct.unpack(">ii", c.read(OUT1, 8))
        usbrows[bal] = lr
    s0 = {k: v << 8 for k, v in vals.items()}
    exp64 = ((s0[0] * 63 + s0[4] * 64) // 127, (s0[1] * 63 + s0[5] * 64) // 127)
    check("usb: B 0 -> main exactly, B 127 -> the track exactly, B 64 -> the blend (within 4 LSB)",
          usbrows.get(0) == (s0[0], s0[1]) and usbrows.get(127) == (s0[4], s0[5]) and
          all(abs(usbrows[64][k] - exp64[k]) <= 4 for k in (0, 1)),
          f"{ {k: tuple(hex(x) for x in v) for k, v in usbrows.items()} } want B64 {tuple(hex(x) for x in exp64)}")
    report["usb"] = {k: list(v) for k, v in usbrows.items()}
    r.rx(76, bytes([0, 0, 0, 100, 64]))
    c.periods(6)
    lr_off = struct.unpack(">ii", c.read(OUT1, 8))
    check("usb: the cue off -> stock's USB OUT (MAIN here) again", lr_off == (s0[0], s0[1]) or base["usb"] != (1, 0, 0, 1),
          f"{tuple(hex(x) for x in lr_off)} usb bytes {base['usb']}")
    c.poke(MODE, struct.pack(">I", mode0))
    c.poke(RXB, saved_rx)
    c.machine.flush()
    c.periods(10)

    # ---- live control
    s, d = r.rx(44, bytes([1, 1]))
    r.lease = c.long(L8.FRAMES)
    c.periods(20)

    def status():
        return r.rx(44, bytes([0]))
    r.rx(76, bytes([2, 0, 2, 90, 30]))
    c.periods(10)
    s, d = status()
    check("live: LIVE STATUS protocol 15, 131 bytes, 125..130 = (0, BRIGHT, 0x0002, 90, 30)",
          s == 0 and len(d) == 131 and d[0] == 15 and tuple(d[125:131]) == (0, 2, 0, 2, 90, 30),
          f"{s} {len(d)} {d[:1].hex()} {d[125:131].hex()}")
    mix = d[121] if len(d) > 121 else 0
    for args, want in ((bytes([2, 0, 8]), (2, 3)), (bytes([1, 1, 0]), (1, 8)), (bytes([0, 0, 0]), (0, 0))):
        s, dd = r.rx(76, args)
        c.periods(14)
        _s, d = status()
        ok = s == 0 and cue()[0] == want[0] and (want[0] == 0 or cue()[1] == want[1]) and d[121] != mix
        check(f"live: CUE SET {args.hex()} -> {want}, the answer and LIVE STATUS agree, the mix counter moved",
              ok and dd[:6] == d[125:131], f"st {s} cue {cue()} ans {dd.hex()} live {d[125:131].hex()} mix {mix}->{d[121]}")
        mix = d[121]
    s, dd = r.rx(76, b"")
    check("live: CUE SET read (no data) -> the state", s == 0 and dd[1:4] == bytes(3), f"{s} {dd.hex()}")
    for bad in (bytes([2, 0, 3]), bytes([3, 0, 1]), bytes([2, 0]), bytes([1, 0, 1, 128, 0])):
        s, _ = r.rx(76, bad)
        check(f"live: CUE SET {bad.hex()} refused (status 2)", s == 2, str(s))
    c.periods(20)
    st = snapshot_state()
    check("live: after CUE SET off, 0x80005374 as before any cue, cue_usb off",
          st["isr"] == base["isr"] and usbw()[0] == 0, str(st))

    report["cost"] = {k: v for k, v in cost.items() if k not in ("cur", "kcur")}
    print(f"cost: {report['cost']}; none {report['cost_none_frame']}; bright {report['cost_bright_frame']}", flush=True)
    report["fails"] = fails
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str))
    print("PASS" if not fails else f"FAIL: {len(fails)}: {fails}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
