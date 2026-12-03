"""The USB link's notes and live control without a Launchpad on the emulator (csrc/usbfs/usbnote.c, csrc/livectl/live.c
protocol 15): the gate's `usbnote` check.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot, the build installed. The
emulator has no USB host: live control's requests go to lc_rx directly (as every live-control check), the automatic switch
is its word usbfs_saved (and the mode word) set by hand, the USB clock is 0xF8 written into the USB parser's real-time ring
at each un_poll, and a stock dialog is un_poll's argument forced to 1.

    role       LIVE ON {1, 2} (protocol 15, jank as the DAC): status 0, LIVE STATUS protocol 15 with byte 1 = 2, a MIXER request
               answered (not status 4: live control on without a Launchpad), no note push; {1, 8}: status 2; {1, 0}: off
               as before (an older jank)
    jank       each transition shows its text once in live control's MESSAGE box (msg.c lc_msg_local called with it, and
               the box on the glass: its frame, the text's columns its width in the font, centred; one screen of each
               text, usbnote_box_*): JANK ON, LAUNCHPAD (LIVE ON 1), JANK ON again (LIVE ON 2), JANK OFF (LIVE OFF,
               after 2 s); none again while nothing changes
    debounce   LIVE OFF then LIVE ON within 0.2 s: nothing; the switch word set, cleared and set again within 0.1 s: one
    audio      the automatic switch: USB AUDIO+MIDI once; back to the saved mode: USB OVERBRIDGE (6) / USB MIDI (2) once;
               the menu's own choice afterwards: nothing
    clock      clock bytes coming in over USB: USB CLOCK IN once, none while it goes on, none when it stops, once again
               when it starts after 2 s; active sensing (0xFE) alone: nothing
    dialog     a stock dialog up: a change waits (no note); the dialog gone: shown once
    menu       SETTINGS > SYSTEM > USB CONFIG (csrc/devtest/usbcfg.S dt_usb_audio_label): the switch off, USB AUDIO/MIDI's
               label is stock's ("USB AUDIO/MIDI"); on, "AUDIO+MIDI (JANK)", ending 2 px or more before its box; only that
               label's pixels change, the boxes (the saved setting) stay, the setting and the switch are never written
               by the menu; off again, the screen as before; the switch's note box over the open list. Screens
               usbnote_menu_off / _note / _switched / _back (out/coupled)

Usage (bench): python -u scripts/emu_usb_notice.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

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
L9 = importlib.import_module("emu_live_ctl9")          # its SETTINGS walk (keys, the menu view)

MODE = 0x4058F2A8                                       # stock's USB mode word
RT_NEXT, RT_RING = 0x445090A4, 0x4664C404               # the USB MIDI parser's real-time ring: next slot, 256 x 4 bytes
KINDS = ("", "JANK ON", "LAUNCHPAD", "JANK OFF", "USB AUDIO+MIDI", "USB OVERBRIDGE", "USB MIDI", "USB CLOCK IN")
STR_CTOR = 0x401CEAB8                                   # std::string(s, alloc): the labels build theirs with it
STOCK_LABELS = (0x40104782, 0x401047FA)                 # USB CONFIG's three label invokers (OVERBRIDGE, USB MIDI, USB AUDIO/MIDI)
SETTING_GET = 0x400BB798                                # USB CONFIG's saved setting: 0 MIDI, 1 OVERBRIDGE, 2 AUDIO/MIDI
USB_REBUILD = 0x40104F42                                # UsbConfigMenuView::rebuild (view): its items made again
OB_DRAW = 0x40104C88                                    # OVERBRIDGE's box draw (functor, item, bitmap, x, y): **functor = the view
ROW3 = (26, 37)                                         # USB AUDIO/MIDI's row on the glass (y), its label from x 42, its box
LABEL_X, BOX_X = 40, 111                                           # from x 111 (measured 2026-12-02: the box's pixels 112..118)


def box_on_glass(c, lay, mk, text):
    """live control's MESSAGE box on the glass (msg.c lc_msg_draw, glass y = 63 - canvas y): its frame (x 2..125,
    y 25..41), and inside it only the text: its columns from (128 - w) / 2, w its width in the font"""
    g = mk.glass()
    frame = all((x, 25) in g and (x, 41) in g for x in range(2, 126)) and \
        all((2, y) in g and (125, y) in g for y in range(25, 42))
    xs = sorted({x for x, y in g if 3 <= x <= 124 and 26 <= y <= 40})
    w = L9.adv(text.encode("latin-1")) - 1
    x0 = (128 - w) // 2
    ok = c.read(lay["lc_msg_up"], 1)[0] == 1 and frame and bool(xs) and xs[0] == x0 and xs[-1] == x0 + w - 1
    return ok, f"box up {c.read(lay['lc_msg_up'], 1)[0]}, frame {frame}, text columns {[xs[0], xs[-1]] if xs else None} " \
               f"(its width: {x0}..{x0 + w - 1})"


class MenuKeys(L9.Rig):
    """emu_live_ctl9's keys and view lookups on this run's emulator (its constructor not run: no second emulator)"""

    def __init__(self, r):                          # (L9.Rig's own constructor would make a second emulator)
        self.a, self.c, self.m, self.masks, self.lease = r.a, r.c, r.m, {}, 0


def menu_part(r, check, report) -> None:
    """SETTINGS > SYSTEM > USB CONFIG: USB AUDIO/MIDI's label with the automatic switch off, on, off again"""
    c, lay = r.c, r.lay
    mk = MenuKeys(r)
    ours = lay["dt_usb_audio_label"]
    made: list[str] = []

    def on_ctor(uc_, address, size, user):
        """the strings USB CONFIG's labels are built from (the caller one of the three, or ours)"""
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        ret, _dest, s = struct.unpack(">3I", bytes(uc_.mem_read(sp, 12)))
        if STOCK_LABELS[0] <= ret < STOCK_LABELS[1] or ours <= ret < ours + 0x40:
            made.append(bytes(uc_.mem_read(s, 32)).split(b"\0")[0].decode("latin-1"))
    from unicorn import UC_HOOK_CODE
    c.uc.hook_add(UC_HOOK_CODE, on_ctor, begin=STR_CTOR, end=STR_CTOR)
    view = {"at": 0}

    def on_draw(uc_, address, size, user):
        """the view a choice's functor holds (usbcfg.c view_of): what rebuild is called with"""
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        store = struct.unpack(">I", bytes(uc_.mem_read(sp + 4, 4)))[0]
        view["at"] = c.long(c.long(store))
    c.uc.hook_add(UC_HOOK_CODE, on_draw, begin=OB_DRAW, end=OB_DRAW)
    c.machine.flush()

    def labels():
        out = list(made)
        made.clear()
        return out

    def drawn(ls, want):                                # every draw of the list (DOWN and UP draw it once each)
        return bool(ls) and len(ls) % 3 == 0 and all(ls[k:k + 3] == want for k in range(0, len(ls), 3))

    def row(g, y0, y1):
        return {(x, y) for x, y in g if y0 <= y <= y1}

    def redraw():                                       # DOWN then UP: the cursor where it was, every row drawn again
        mk.tap(L9.K_DOWN, 16)
        mk.tap(L9.K_UP, 16)
        c.periods(60)

    def setting():
        return c.call(SETTING_GET)[0] & 0xFF

    r.rx(44, bytes([2]))                                # live control off, its JANK OFF note come and gone first (2 + 2 s)
    r.run(6600)
    m0 = struct.unpack(">I", c.read(MODE, 4))[0]
    saved = m0 if m0 in (2, 6) else 6
    fails: list = []
    if not L9.open_settings(mk, fails):
        check("menu: SETTINGS opened", False, str(fails))
        return
    for _ in range(12):
        mk.tap(L9.K_UP, 16)
    for _ in range(7):
        mk.tap(L9.K_DOWN, 16)
    mk.tap(L9.K_YES, 16)                                # SYSTEM, its list on USB CONFIG
    c.periods(200)
    labels()
    mk.tap(L9.K_YES, 16)                                # USB CONFIG
    c.periods(200)
    # the snapshot was booted by stock: USB CONFIG's items (their label functions) are stock's; the build's own rebuild
    # makes them at boot on the unit, so it is asked once here, the list open (as emu_live_ctl9 asks SETTINGS')
    cur = c.call(c.long(c.long(view["at"]) + 0x24), view["at"])[0] & 0xFFFFFFFF if view["at"] else None
    if view["at"]:
        c.call(USB_REBUILD, view["at"])
    c.periods(60)
    cur1 = c.call(c.long(c.long(view["at"]) + 0x24), view["at"])[0] & 0xFFFFFFFF if view["at"] else None
    check("menu: USB CONFIG's own rebuild asked (the build's items), the cursor kept, no fault",
          bool(view["at"]) and cur == cur1 and not c.faults(), f"view {view['at']:#x}, cursor {cur} -> {cur1}")
    labels()
    redraw()
    off_labels, set0 = labels(), setting()
    g_off = mk.glass()
    r.c.panel.screen("usbnote_menu_off")
    check("menu: USB CONFIG drawn, switch off: stock's three labels", drawn(off_labels, ["OVERBRIDGE", "USB MIDI", "USB AUDIO/MIDI"]),
          f"labels {off_labels}, setting {set0}, mode {m0}")
    # the switch on (as usbfs.c makes it: the saved mode kept, the mode word 5); its note comes and goes first
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    c.poke(MODE, struct.pack(">I", 5))
    c.machine.flush()
    r.run(1200)                                         # its note: 0.5 s settled, then 2 s in the box, over the list
    note_ok, note_how = box_on_glass(c, lay, mk, "USB AUDIO+MIDI")
    r.c.panel.screen("usbnote_menu_note")
    check("menu: the switch's note box drawn over the open USB CONFIG list", note_ok, note_how)
    r.run(3000)
    report["menu_redrawn_by_itself"] = labels()
    check("menu: switched while the list is open: redrawn by itself (the note's box up and gone), the label says it",
          "AUDIO+MIDI (JANK)" in report["menu_redrawn_by_itself"], f"labels drawn {report['menu_redrawn_by_itself']}")
    redraw()
    on_labels = labels()
    g_on = mk.glass()
    r.c.panel.screen("usbnote_menu_switched")
    check("menu: switched: USB AUDIO/MIDI's label says AUDIO+MIDI (JANK), the others stock's",
          drawn(on_labels, ["OVERBRIDGE", "USB MIDI", "AUDIO+MIDI (JANK)"]), f"labels {on_labels}")
    xs = sorted(x for x, y in row(g_on, *ROW3) if LABEL_X <= x < BOX_X)
    report["menu_label_cols"] = [xs[0], xs[-1]] if xs else None
    check("menu: the switched label fits its row (ends 2 px or more before the box)", bool(xs) and xs[-1] <= BOX_X - 2,
          f"columns {report['menu_label_cols']}, box from {BOX_X}")
    changed = g_on ^ g_off
    outside = {(x, y) for x, y in changed if not (ROW3[0] <= y <= ROW3[1] and LABEL_X <= x < BOX_X)}
    check("menu: only that label's pixels changed (the boxes, the saved setting's, as before)", bool(changed) and not outside,
          f"{len(changed)} pixels differ, {len(outside)} outside the label")
    check("menu: the menu wrote neither the setting nor the switch",
          setting() == set0 and c.long(lay["usbfs_saved"]) == saved and c.long(MODE) == 5,
          f"setting {setting()} (was {set0}), saved {c.long(lay['usbfs_saved'])}, mode {c.long(MODE)}")
    # off again: the saved mode back (as usbfs_unplug does)
    c.poke(lay["usbfs_saved"], bytes(4))
    c.poke(MODE, struct.pack(">I", m0))
    c.machine.flush()
    r.run(4200)
    labels()
    redraw()
    back_labels = labels()
    g_back = mk.glass()
    r.c.panel.screen("usbnote_menu_back")
    check("menu: switch off again: stock's label, the screen as before",
          drawn(back_labels, ["OVERBRIDGE", "USB MIDI", "USB AUDIO/MIDI"]) and g_back == g_off,
          f"labels {back_labels}, {len(g_back ^ g_off)} pixels differ")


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
    lay = r.lay
    need = [n for n in ("un_poll", "un_count", "un_last", "usbfs_saved", "lc_on", "lc_rx", "dt_usb_audio_label")
            if n not in lay]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1
    fails: list[str] = []
    report: dict = {"facts": {}}

    def check(what: str, ok: bool, detail: str = "") -> None:
        print(f"  {'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""), flush=True)
        report["facts"][what] = bool(ok)
        if not ok:
            fails.append(what)

    def rd32(va):
        return struct.unpack(">I", c.read(va, 4))[0]

    def counts():
        return [rd32(lay["un_count"] + 4 * k) for k in range(len(KINDS))]

    sim = {"clock": 0, "dialog": False}

    def on_poll(uc_, address, size, user):
        """un_poll's entry: the simulated USB clock into the ring, the simulated stock dialog into its argument"""
        if sim["clock"]:
            nx = struct.unpack(">I", bytes(uc_.mem_read(RT_NEXT, 4)))[0] & 255
            uc_.mem_write(RT_RING + 4 * nx, bytes([sim["clock"], 0, 0, 1]))
            uc_.mem_write(RT_NEXT, struct.pack(">I", (nx + 1) & 255))
        if sim["dialog"]:
            sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
            uc_.mem_write(sp + 4, struct.pack(">I", 1))
    uc.hook_add(UC_HOOK_CODE, on_poll, begin=lay["un_poll"], end=lay["un_poll"])
    shown: list[str] = []

    def on_note(uc_, address, size, user):
        """msg.c lc_msg_local(text, dur_100ms): the text, as it is asked to show"""
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        arg = struct.unpack(">I", bytes(uc_.mem_read(sp + 4, 4)))[0]
        shown.append(bytes(uc_.mem_read(arg, 24)).split(b"\0")[0].decode("latin-1"))
    uc.hook_add(UC_HOOK_CODE, on_note, begin=lay["lc_msg_local"], end=lay["lc_msg_local"])
    c.machine.flush()
    mk = MenuKeys(r)
    pictured: set = set()

    def box(text):
        return box_on_glass(c, lay, mk, text)

    def run(n):
        r.run(n)

    def step(what, n, kind, more=1):
        """N periods, then: kind KIND shown MORE more times than before, every other kind as before, the notice's text its"""
        before, n0 = counts(), len(shown)
        run(n)
        after, texts = counts(), shown[n0:]
        want = list(before)
        if kind:
            want[kind] += more
        ok = after == want and texts == [KINDS[kind]] * (more if kind else 0)
        drawn, how = box(KINDS[kind]) if kind else (True, "")
        if kind and kind not in pictured:
            pictured.add(kind)
            c.panel.screen("usbnote_box_" + KINDS[kind].lower().replace(" ", "_").replace("+", "_"))
        check(what, ok and drawn, f"counts {after[1:]} (wanted {want[1:]}), notes {texts}" + (f"; {how}" if kind else ""))

    # -- role: LIVE ON's bit 1 (protocol 15)
    run(400)
    check("quiet: no note at start", sum(counts()) == 0, str(counts()))
    s, d = r.rx(44, bytes([1, 2]))
    check("role: LIVE ON {1, 2} accepted, protocol 15 or later, byte 1 = 2", s == 0 and len(d) >= 3 and d[0] >= 15 and d[1] == 2,
          f"status {s}, {d[:3].hex()}")
    s2, _ = r.rx(45, b"")
    check("role: live control on without a Launchpad (MIXER answered)", s2 == 0, f"status {s2}")
    head0 = rd32(lay["lc_head"])
    step("jank: JANK ON once", 1100, 1)
    check("role: no note push with the DAC role alone", rd32(lay["lc_head"]) == rd32(lay["lc_tail"]),
          f"head {rd32(lay['lc_head'])} (was {head0}), tail {rd32(lay['lc_tail'])}")
    step("jank: nothing more while nothing changes", 2000, 0)
    s, _ = r.rx(44, bytes([1, 8]))
    check("role: LIVE ON {1, 8} refused (status 2: bit 3 is no role)", s == 2, f"status {s}")
    s, _ = r.rx(44, bytes([1, 1]))
    step("jank: LAUNCHPAD once (LIVE ON 1)", 1100, 2)
    s, _ = r.rx(44, bytes([1, 2]))
    step("jank: JANK ON again (LIVE ON 2, the Launchpad gone)", 1100, 1)
    r.rx(44, bytes([2]))
    run(300)
    r.rx(44, bytes([1, 2]))
    step("debounce: LIVE OFF and LIVE ON again within 0.2 s: nothing", 3500, 0)
    r.rx(44, bytes([2]))
    step("jank: JANK OFF once (2 s after LIVE OFF)", 3500, 3)
    s, d = r.rx(44, bytes([1, 0]))
    check("role: LIVE ON {1, 0} (an older jank alone) leaves live control off", s == 0 and d[1] == 0 and
          c.read(lay["lc_on"], 1)[0] == 0, f"status {s}, byte 1 {d[1] if len(d) > 1 else None}")
    step("jank: nothing for it", 1100, 0)

    # -- audio: the automatic switch's word
    m0 = rd32(MODE)
    saved = m0 if m0 in (2, 6) else 6
    report["mode0"] = m0
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    c.machine.flush()
    step(f"audio: USB AUDIO+MIDI once (switched from mode {saved})", 1100, 4)
    c.poke(lay["usbfs_saved"], bytes(4))
    run(100)
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    step("debounce: the switch word cleared and set again within 0.1 s: nothing", 1100, 0)
    c.poke(MODE, struct.pack(">I", saved))
    c.poke(lay["usbfs_saved"], bytes(4))
    back = 5 if saved == 6 else 6
    step(f"audio: back to mode {saved}: {KINDS[back]} once", 1100, back)
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    step("audio: switched again: USB AUDIO+MIDI once more", 1100, 4)
    c.poke(MODE, struct.pack(">I", 2 if saved == 6 else 6))
    c.poke(lay["usbfs_saved"], bytes(4))
    step("audio: the menu's own choice: nothing", 1100, 0)
    c.poke(MODE, struct.pack(">I", m0))

    # -- clock
    sim["clock"] = 0xFE
    step("clock: active sensing alone: nothing", 1100, 0)
    sim["clock"] = 0xF8
    step("clock: USB CLOCK IN once", 1100, 7)
    step("clock: nothing more while it goes on", 2000, 0)
    sim["clock"] = 0
    step("clock: nothing when it stops", 3500, 0)
    sim["clock"] = 0xF8
    step("clock: USB CLOCK IN once again when it starts", 1100, 7)
    sim["clock"] = 0

    # -- dialog
    sim["dialog"] = True
    r.rx(44, bytes([1, 2]))
    step("dialog: a stock dialog up: the change waits", 1500, 0)
    sim["dialog"] = False
    step("dialog: gone: JANK ON once", 300, 1)

    menu_part(r, check, report)
    report["counts"] = dict(zip(KINDS[1:], counts()[1:]))
    report["shown"] = shown
    report["fails"] = fails
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    print(f"{'PASS' if not fails else 'FAIL'}: usbnote, {len(report['facts']) - len(fails)} of {len(report['facts'])} facts")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
