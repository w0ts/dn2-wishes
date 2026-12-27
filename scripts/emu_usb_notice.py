"""The USB link's notes and live control without a Launchpad on the emulator (csrc/usbfs/usbnote.c, csrc/livectl/live.c
protocol 15): the gate's `usbnote` check.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot, the build installed. The
emulator has no USB host: live control's requests go to lc_rx directly (as every live-control check), the automatic switch
is its word usbfs_saved (and the mode word) set by hand, the USB clock is 0xF8 written into the USB parser's real-time ring
at each un_poll, and a stock dialog is un_poll's argument forced to 1.

    role       LIVE ON {1, 2} (protocol 15, jank as the DAC): status 0, LIVE STATUS protocol 15 with byte 1 = 2, a MIXER request
               answered (not status 4: live control on without a Launchpad), no note push; {1, 16}: status 2 (bit 4 is no role; bit 3 is
               LC_DACVOL since protocol 17); {1, 128}: status 2 (bit 7; bit 6 is LC_MENU since protocol 23); {1, 0}: off
               as before (an older jank)
    jank       each transition shows its text once in live control's MESSAGE box (msg.c lc_msg_local called with it, and
               the box on the glass: its frame, the text's columns its width in the font, centred; one screen of each
               text, usbnote_box_*): HOST CONNECTED, LAUNCHPAD (LIVE ON 1), HOST CONNECTED again (LIVE ON 2), HOST DISCONNECTED (LIVE OFF,
               after 2 s); none again while nothing changes
    app        LIVE ON {1, 0x10} (LC_APP, protocol 18: the User's own app): status 0, protocol 18, byte 1 = 0x10, a write
               (MUTE SET) allowed (status 4 before, live control off), no note push; no note when it comes, with other
               bits beside it (0x11, 0x1E), nor when it ends (LIVE OFF)
    debounce   LIVE OFF then LIVE ON within 0.2 s: nothing; the switch word set, cleared and set again within 0.1 s: one
    audio      the automatic switch: USB CUE once; back to the saved mode: USB OVERBRIDGE (6) / USB MIDI (2) once;
               the menu's own choice afterwards: nothing; switched from a saved USB AUDIO/MIDI (5, the mode word kept):
               USB CUE once, back: USB AUDIO/MIDI once
    clock      clock bytes coming in over USB: USB CLOCK IN once, none while it goes on, none when it stops, once again
               when it starts after 2 s; active sensing (0xFE) alone: nothing
    dialog     a stock dialog up: a change waits (no note); the dialog gone: shown once
    menu       SETTINGS > SYSTEM > USB CONFIG (2026-12-05, USB CUE; csrc/devtest/usbcfg.c): the build's own rebuild makes
               five rows (OVERBRIDGE, USB MIDI, USB AUDIO/MIDI, USB CUE, REMOTE CONTROL); in each state the labels and
               the ONE ticked box (the active row, read on the glass): saved MIDI / OVERBRIDGE / AUDIO/MIDI tick their
               row; USB CUE chosen (setting 2 + WSET bit 12) ticks USB CUE; the automatic switch (from 6, and from 5)
               ticks "USB CUE (AUTO)" and writes nothing; the host gone, the saved row again; the switch's note box over
               the open list; hook S (stock's setter, as a row's YES calls it) forgets the switch and clears bit 12;
               USB CUE's own choice (usbcue_choose) sets 2 + bit 12. Screens usbnote_menu_* (out/coupled)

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
KINDS = ("", "HOST CONNECTED", "LAUNCHPAD", "HOST DISCONNECTED", "USB CUE", "USB OVERBRIDGE", "USB MIDI", "USB CLOCK IN", "USB AUDIO/MIDI")
STR_CTOR = 0x401CEAB8                                   # std::string(s, alloc): the labels build theirs with it
STOCK_LABELS = (0x40104782, 0x401047FA)                 # USB CONFIG's three label invokers (OVERBRIDGE, USB MIDI, USB AUDIO/MIDI)
SETTING_GET = 0x400BB798                                # USB CONFIG's saved setting: 0 MIDI, 1 OVERBRIDGE, 2 AUDIO/MIDI
SETTING_PUT = 0x400BB7BA                                # its setter (the rows' YES / turn; hook S at its entry)
SETTING_BYTE = 0x405CE898                               # the saved byte itself
SET_USBCUE = 0x1000                                     # WSET bit 12: USB CUE (jump.c set_bits)
USB_REBUILD = 0x40104F42                                # UsbConfigMenuView::rebuild (view): its items made again
OB_DRAW = 0x40104C88                                    # OVERBRIDGE's box draw (functor, item, bitmap, x, y): **functor = the view
ROW_H = 13                                              # USB CONFIG's rows on the glass: row k y 13k .. 13k + 12, its box
BOX_X = 111                                             # from x 111 (measured 2026-12-02: the box's frame x 112..118)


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
    """SETTINGS > SYSTEM > USB CONFIG (2026-12-05, USB CUE): the five rows, the tick on the ACTIVE row in each state, the
    labels, hook S (a row chosen by hand) and USB CUE's own choice"""
    c, lay = r.c, r.lay
    mk = MenuKeys(r)
    cue_label = lay["dt_usb_cue_label"]
    made: list[str] = []

    def on_ctor(uc_, address, size, user):
        """the strings USB CONFIG's labels are built from (the caller one of stock's three, or USB CUE's)"""
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        ret, _dest, s = struct.unpack(">3I", bytes(uc_.mem_read(sp, 12)))
        if STOCK_LABELS[0] <= ret < STOCK_LABELS[1] or cue_label <= ret < cue_label + 0x40:
            made.append(bytes(uc_.mem_read(s, 32)).split(b"\0")[0].decode("latin-1"))
    from unicorn import UC_HOOK_CODE
    c.uc.hook_add(UC_HOOK_CODE, on_ctor, begin=STR_CTOR, end=STR_CTOR)
    view = {"at": 0}

    def on_draw(uc_, address, size, user):
        """the view a choice's functor holds (usbcfg.c view_of): what rebuild is called with"""
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        store = struct.unpack(">I", bytes(uc_.mem_read(sp + 4, 4)))[0]
        view["at"] = c.long(c.long(store))
    for va in (OB_DRAW, lay["dt_usb_draw_ob"]):        # stock's (the snapshot's items), then ours
        c.uc.hook_add(UC_HOOK_CODE, on_draw, begin=va, end=va)
    c.machine.flush()

    def labels():
        out = list(made)
        made.clear()
        return out

    def drawn(ls, want):                                # every draw of the list (each key draws it once)
        n = len(want)
        return bool(ls) and len(ls) % n == 0 and all(ls[k:k + n] == want for k in range(0, len(ls), n))

    def redraw():                                       # UP then DOWN: the cursor back on USB CUE, every row drawn
        mk.tap(L9.K_UP, 16)
        mk.tap(L9.K_DOWN, 16)
        c.periods(60)

    def ticks():
        """the boxes of rows 0..3 (measured on the stage-1 screens, the list unscrolled with the cursor on row 3: the frame
        x 112..118, y 13k + 2 .. 13k + 8; the cursor's row inverted, x 110 lit): the pixels inside the frame (x 113..117,
        y 13k + 3 .. 13k + 7) that differ from the row's ground: none in an empty box, its tick in a ticked one"""
        g = mk.glass()
        n = []
        for k in range(4):
            inv = (BOX_X - 1, ROW_H * k + 5) in g
            n.append(sum(1 for x in range(BOX_X + 2, BOX_X + 7) for y in range(ROW_H * k + 3, ROW_H * k + 8)
                         if ((x, y) in g) != inv))
        return [k for k in range(4) if n[k]], n

    def setting():
        return c.call(SETTING_GET)[0] & 0xFF

    def put(saved=None, mode=None, byte=None, bit=None):
        if saved is not None:
            c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
        if mode is not None:
            c.poke(MODE, struct.pack(">I", mode))
        if byte is not None:
            c.poke(SETTING_BYTE, bytes([byte]))
        if bit is not None:
            b = c.long(lay["set_bits"])
            c.poke(lay["set_bits"], struct.pack(">I", b | SET_USBCUE if bit else b & ~SET_USBCUE))
        c.machine.flush()

    def state(name, want_labels, want_tick, what):
        r.run(4200)                                     # a switch note (0.5 s settled, 2 s shown) up and gone
        labels()
        redraw()
        ls = labels()
        tk, n = ticks()
        png = r.c.panel.screen("usbnote_menu_" + name)
        report["menu_" + name] = {"labels": ls[:4], "ticked": tk, "box_pixels": n, "png": png}
        check(f"menu: {what}: labels {want_labels}, the tick on row {want_tick} alone",
              drawn(ls, want_labels) and tk == [want_tick], f"labels {ls[:4]}, ticked {tk}, box pixels {n}")

    r.rx(44, bytes([2]))                                # live control off, its HOST DISCONNECTED note come and gone first (2 + 2 s)
    r.run(6600)
    m0 = c.long(MODE)
    set0, bits0 = setting(), c.long(lay["set_bits"])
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
    # the snapshot was booted by stock: USB CONFIG's items are stock's; the build's own rebuild makes them at boot on the
    # unit, so it is asked once here, the list open (as emu_live_ctl9 asks SETTINGS')
    if view["at"]:
        c.call(USB_REBUILD, view["at"])
    c.periods(60)
    check("menu: USB CONFIG's own rebuild asked (the build's five items), no fault",
          bool(view["at"]) and c.long(lay["dt_usb_items"]) >= 2 and not c.faults(),
          f"view {view['at']:#x}, items added {c.long(lay['dt_usb_items'])}")
    for _ in range(5):
        mk.tap(L9.K_UP, 16)                             # the top row, then down to USB CUE (row 3: the list unscrolled)
    for _ in range(3):
        mk.tap(L9.K_DOWN, 16)
    c.periods(60)
    stock4 = ["OVERBRIDGE", "USB MIDI", "USB AUDIO/MIDI", "USB CUE"]
    auto4 = ["OVERBRIDGE", "USB MIDI", "USB AUDIO/MIDI", "USB CUE (AUTO)"]
    put(saved=0, mode=2, byte=0, bit=False)
    state("midi", stock4, 1, "saved USB MIDI (setting 0)")
    put(mode=6, byte=1)
    state("off", stock4, 0, "saved OVERBRIDGE (setting 1)")
    put(mode=5, byte=2)
    state("audio", stock4, 2, "saved USB AUDIO/MIDI (setting 2, WSET bit 12 off)")
    put(bit=True)
    state("cue", stock4, 3, "USB CUE chosen (setting 2 + WSET bit 12)")
    put(bit=False, byte=1, mode=5, saved=6)
    r.run(1200)                                         # its note: 0.5 s settled, then 2 s in the box, over the list
    note_ok, note_how = box_on_glass(c, lay, mk, "USB CUE")
    r.c.panel.screen("usbnote_menu_note")
    check("menu: the switch's note box (USB CUE) drawn over the open USB CONFIG list", note_ok, note_how)
    state("switched", auto4, 3, "the automatic switch on, saved OVERBRIDGE (mode 5, usbfs_saved 6): USB CUE (AUTO)")
    check("menu: the menu wrote neither the setting nor the switch",
          setting() == 1 and c.long(lay["usbfs_saved"]) == 6 and c.long(MODE) == 5,
          f"setting {setting()}, saved {c.long(lay['usbfs_saved'])}, mode {c.long(MODE)}")
    put(saved=0, mode=6)
    state("back", stock4, 0, "the host gone (usbfs_saved 0, mode 6): OVERBRIDGE again")
    put(byte=2, mode=5, saved=5)
    state("switched5", auto4, 3, "the automatic switch on a saved USB AUDIO/MIDI (usbfs_saved 5)")
    # hook S: stock's setter (as the rows' YES / turn call it) forgets the switch and clears the bit; the mode word is not
    # touched by the setter itself (the YES's own mode switch follows it in stock's code)
    hands0 = c.long(lay["usbcue_hands"])
    put(bit=True)
    c.call(SETTING_PUT, 1)
    c.periods(20)
    check("menu: hook S: stock's setter (a row by hand, OVERBRIDGE) -> setting 1, the switch forgotten, WSET bit 12 off",
          setting() == 1 and c.long(lay["usbfs_saved"]) == 0 and not c.long(lay["set_bits"]) & SET_USBCUE and
          c.long(lay["usbcue_hands"]) == hands0 + 1,
          f"setting {setting()} saved {c.long(lay['usbfs_saved'])} bits {c.long(lay['set_bits']):#x} hands "
          f"{c.long(lay['usbcue_hands']) - hands0}")
    # USB CUE's own choice (its YES): stock's setter 2 (hook S), the bit, mode 5: with the mode already 5 stock's switch
    # does nothing (no new enumeration), so it is called here directly
    put(mode=5, saved=6)
    c.call(lay["usbcue_choose"])
    c.periods(20)
    check("menu: USB CUE's YES (usbcue_choose, mode 5 already) -> setting 2, WSET bit 12 on, the switch forgotten, mode 5",
          setting() == 2 and c.long(lay["set_bits"]) & SET_USBCUE and c.long(lay["usbfs_saved"]) == 0 and c.long(MODE) == 5
          and not c.faults(), f"setting {setting()} bits {c.long(lay['set_bits']):#x} saved {c.long(lay['usbfs_saved'])} "
          f"mode {c.long(MODE)}")
    state("chosen", stock4, 3, "after USB CUE's YES")
    # back as the snapshot was
    put(saved=0, mode=m0, byte=set0)
    c.poke(lay["set_bits"], struct.pack(">I", bits0))
    c.machine.flush()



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
    need = [n for n in ("un_poll", "un_count", "un_last", "usbfs_saved", "lc_on", "lc_rx", "dt_usb_cue_label", "usbcue_choose", "usbcue_hands", "set_bits")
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
            c.panel.screen("usbnote_box_" + KINDS[kind].lower().replace(" ", "_").replace("+", "_").replace("/", "_"))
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
    step("jank: HOST CONNECTED once", 1100, 1)
    check("role: no note push with the DAC role alone", rd32(lay["lc_head"]) == rd32(lay["lc_tail"]),
          f"head {rd32(lay['lc_head'])} (was {head0}), tail {rd32(lay['lc_tail'])}")
    step("jank: nothing more while nothing changes", 2000, 0)
    s, _ = r.rx(44, bytes([1, 128]))
    check("role: LIVE ON {1, 128} refused (status 2: bit 7 is no role; bit 3 is LC_DACVOL since protocol 17, bit 4 LC_APP "
          "since 18, bit 5 LC_OBCUE since 21, bit 6 LC_MENU since 23)", s == 2, f"status {s}")
    s, _ = r.rx(44, bytes([1, 1]))
    step("jank: LAUNCHPAD once (LIVE ON 1)", 1100, 2)
    s, _ = r.rx(44, bytes([1, 2]))
    step("jank: HOST CONNECTED again (LIVE ON 2, the Launchpad gone)", 1100, 1)
    r.rx(44, bytes([2]))
    run(300)
    r.rx(44, bytes([1, 2]))
    step("debounce: LIVE OFF and LIVE ON again within 0.2 s: nothing", 3500, 0)
    r.rx(44, bytes([2]))
    step("jank: HOST DISCONNECTED once (2 s after LIVE OFF)", 3500, 3)
    s, d = r.rx(44, bytes([1, 0]))
    check("role: LIVE ON {1, 0} (an older jank alone) leaves live control off", s == 0 and d[1] == 0 and
          c.read(lay["lc_on"], 1)[0] == 0, f"status {s}, byte 1 {d[1] if len(d) > 1 else None}")
    step("jank: nothing for it", 1100, 0)

    # -- app: LIVE ON's bit 4 (LC_APP, protocol 18, 2026-12-17, the User: "No popup for the app")
    s_off, _ = r.rx(57, bytes([0, 0, 0]))               # MUTE SET with live control off: refused (status 4)
    s, d = r.rx(44, bytes([1, 0x10]))
    check("app: LIVE ON {1, 0x10} accepted: status 0, LIVE STATUS protocol 24, byte 1 = 0x10",
          s == 0 and len(d) >= 3 and d[0] == 24 and d[1] == 0x10, f"status {s}, {d[:3].hex()}")
    s_w, _ = r.rx(57, bytes([0, 0, 0]))                 # MUTE SET {mute, mask 0}: a write, needs live control on
    check("app: a write allowed with LC_APP alone (MUTE SET status 0; refused with live control off: status 4)",
          s_off == 4 and s_w == 0, f"off {s_off}, on {s_w}")
    step("app: no note when the app turns live control on", 1100, 0)
    check("app: no note push with LC_APP alone", rd32(lay["lc_head"]) == rd32(lay["lc_tail"]),
          f"head {rd32(lay['lc_head'])}, tail {rd32(lay['lc_tail'])}")
    r.rx(44, bytes([1, 0x11]))
    step("app: none with another bit beside it (LIVE ON 0x11: LC_APP + the note push)", 1100, 0)
    r.rx(44, bytes([1, 0x1E]))
    step("app: none with every other role bit beside it (LIVE ON 0x1E)", 1100, 0)
    r.rx(44, bytes([2]))
    step("app: no note when the app's live control ends (LIVE OFF, 2 s and more)", 3500, 0)
    s, d = r.rx(44, bytes([0]))
    check("app: live control off after it (LIVE STATUS byte 1 = 0)", s == 0 and len(d) > 1 and d[1] == 0,
          f"status {s}, {d[:2].hex()}")

    # -- audio: the automatic switch's word
    m0 = rd32(MODE)
    saved = m0 if m0 in (2, 6) else 6
    report["mode0"] = m0
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    c.machine.flush()
    step(f"audio: USB CUE once (switched from mode {saved})", 1100, 4)
    c.poke(lay["usbfs_saved"], bytes(4))
    run(100)
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    step("debounce: the switch word cleared and set again within 0.1 s: nothing", 1100, 0)
    c.poke(MODE, struct.pack(">I", saved))
    c.poke(lay["usbfs_saved"], bytes(4))
    back = 5 if saved == 6 else 6
    step(f"audio: back to mode {saved}: {KINDS[back]} once", 1100, back)
    c.poke(lay["usbfs_saved"], struct.pack(">I", saved))
    step("audio: switched again: USB CUE once more", 1100, 4)
    c.poke(MODE, struct.pack(">I", 2 if saved == 6 else 6))
    c.poke(lay["usbfs_saved"], bytes(4))
    step("audio: the menu's own choice: nothing", 1100, 0)
    # (2026-12-05) a saved USB AUDIO/MIDI made USB CUE (AUTO) too: the mode word stays 5; back says USB AUDIO/MIDI
    c.poke(MODE, struct.pack(">I", 5))
    c.poke(lay["usbfs_saved"], struct.pack(">I", 5))
    step("audio: USB CUE once (switched from a saved USB AUDIO/MIDI, mode 5 kept)", 1100, 4)
    c.poke(lay["usbfs_saved"], bytes(4))
    step(f"audio: back to the saved USB AUDIO/MIDI: {KINDS[8]} once", 1100, 8)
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
    step("dialog: gone: HOST CONNECTED once", 300, 1)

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
