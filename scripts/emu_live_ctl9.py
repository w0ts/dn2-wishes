"""Live control's stage 9 on the emulator (csrc/livectl/jank.c, jank.S, linkmode.c; docs/design/live-control/live-control.md "Stage 9"):
JANK MENU and LINK MODE.

The ColdFire alone on the coupled emulator (as emu_live_ctl8.py: the UI, the audio ISR, the sequencer), from the
stock-booted snapshot (ui1200M: its SETTINGS menu was built by stock's code at boot, so every run asks the menu's own
rebuild 0x4009fbe0 once, with SETTINGS open, as its listener 0x4009ffa4 does). Every SysEx handed to stock's sender is
captured (the pushes). Runs:

    --part menu          (build) the JANK row, the page, its keys, its pushes, its closings:
                         - protocol 23 (2026-12-22): the row only while a menu host is connected (LIVE ON's bit 6,
                           LC_MENU). No host: the rebuild adds nothing (jk_rows 0), the walk is stock's, pixel for pixel;
                           LIVE ON {1, 0x01}: still no row (no rebuild asked); LIVE ON {1, 0x41} with SETTINGS open: the
                           menu's rebuild asked once at once (jk_rebuilds 1, jk_rows 1), the cursor kept, one more DOWN
                           reaches JANK (index 8), the menu's last row;
                         - live control on: YES opens, an OPEN push (open 1, reason 0); a second on: "WAITING FOR JANK...",
                           OPEN pushed again; 62 JANK PAGE draws: the title and its rule, the selected line inverted
                           (no cursor), a line past column 126 cut, no title / no selection; bad pages refused (2),
                           before LIVE ON (4);
                         - stage 9b's line alignment (the len byte's bits 6 / 7): a centred line, a split line (its
                           right part ending at x 126), a split line too long (the left part cut, the right part
                           whole, 2 dark columns at least between), a split line with no double space (as a plain
                           line), bit 5 or both bits refused (2); the cursor: only its character cell inverted (the
                           line not), past the end, on a split line's right part and on its double space, on a centred
                           line, on a character not drawn (nothing), the selection without a cursor (the line);
                         - UP, DOWN, LEFT, RIGHT, YES, FUNC, the push of A: one KEY push each press and release, in
                           order (kind, code); A turned +1 then -2: turns with their deltas; a held DOWN one down, one up;
                           the menu's cursor never moved; a [TRIG] key stays stock's (the page stays open, nothing pushed);
                         - NO (live control on too): the page closes here (reason 1), one OPEN push (0, 1), NO never pushed,
                           the SETTINGS list back, its cursor on JANK (the User 2026-12-01, "no should exit");
                         - every push's seq follows the last one's (47, 63, 64 share it);
                         - a page key closes the page (reason 1, pushed) and reaches stock (SETTINGS leaves the screen);
                           62 CLOSE (reason 2); LIVE OFF while open: the page closed (reason 3, nothing pushed), the row
                           gone at once (the cursor on SYSTEM, the list stock's pixel for pixel); LIVE ON {1, 0x41}: the row
                           back, nothing pushed; the bit dropped (LIVE ON {1, 0x01}) while open: closed, OPEN (0, 3)
                           pushed, the row gone; the lease run out (FRAMES moved 10 s) while open: closed, the row gone;
                           SETTINGS closed while the host comes: the row added when it next opens; the screen saver:
                           closed (reason 4), the glass black, a key wakes it onto the SETTINGS list.
    --part menu --stock  the stock image: the same SETTINGS walk (the rebuild asked the same way): the cursor indexes and
                         the rows' pixels (the scroll bar aside) must equal the build's for PROJECT .. SYSTEM.
    --part link          (build) LINK MODE, each row of its table run twice from the same state, link mode off (the
                         control: stock's own [PLAY] / [STOP]) and on: a row the host takes makes exactly its 66 push
                         (op, flags, transport, id) and nothing of stock's runs (start 0x400d806a, stop 0x400d97ca, pause
                         0x400d929c, live recording 0x40055e06 not called; the running words unchanged); a row that stays
                         stock's ends exactly as with link mode off and pushes nothing. Then: the PLAY LED claimed blinking
                         (mode 3) while a start is pending, and its value read at the driver over time; stock's notice
                         "LINK: START AT BAR"; one re-send 500 ms on and no more; PENDING / ACK / CANCEL / the transport
                         moving as asked end the re-sends; MIDI START (stock's handler) ends the pending start and the LED;
                         the pending start ends after 10 s; 65 refusals; LIVE OFF clears link mode: [PLAY] is stock's.

Usage (bench): python -u scripts/emu_live_ctl9.py --build X.syx --stock-image STOCK.syx --snapshot S --part menu|link
              [--stock] [--json OUT]"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import pathlib
import re
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L2 = importlib.import_module("emu_live_ctl2")
Paced, SCRATCH, FRAMES = L1.Paced, L1.SCRATCH, L1.FRAMES

MAIN_VIEW = 0x44648980                                  # MainScreenView; its + 44 the screen (emu_safemode_question)
MENU_VT, MENU_VIEW_VT = 0x401EC7C8, 0x401EC864          # DigisharcSettingsMenu (0x4009ffb2) and its View at + 56
REBUILD = 0x4009FBE0
W918, W994 = 0x42C5B918, 0x42C5B994
REC_OBJ_FN = 0x4018B2A4
SEQ_START, SEQ_STOP, SEQ_PAUSE, LIVE_SET, LIVE_GET = 0x400D806A, 0x400D97CA, 0x400D929C, 0x40055E06, 0x40055DEC
GRID_SET, STEP_SET = 0x40055D48, 0x40055E48             # (obj, on): GRID / STEP RECORDING (stage 7's)
MIDI_START, MIDI_STOP, RX_TRANSPORT = 0x40120CC2, 0x40120DFE, 0x42432B25
LM_PTR = 0x446488E0
LED_LAST = 0x466B8420                                   # the driver's last value sent, per physical LED (1.12)
LED_PLAY = 11
K_TRIGPAGE, K_SETTINGS, K_YES, K_UP, K_NO, K_LEFT, K_DOWN, K_RIGHT = 1, 8, 10, 11, 12, 13, 14, 15
K_FUNC, K_RECORD, K_PLAY, K_STOP, K_TRIG1, K_ENC_A = 17, 19, 20, 21, 25, 41
PUSHED_KEYS = (K_UP, K_DOWN, K_LEFT, K_RIGHT, K_YES, K_FUNC, K_ENC_A)  # pushed to jank; NO closes here, never pushed
SAVER_VT, IDLE, LIMIT = 0x40205C94, 228, 240             # emu_saver.py's
PUSH_NOTES, PUSH_KEY, PUSH_OPEN, PUSH_LINK = 0xAF, 0xBF, 0xC0, 0xC2


def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def ram(a: int) -> bool:
    return 0x40000000 <= a < 0x48000000 and not a & 3


class Rig:
    def __init__(self, a):
        self.a = a
        self.c = c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False,
                           png_dir=a.shots)
        self.m = c.machine
        self.sent, self.syms = L2.setup(c, a.stock)
        self.lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
        self.masks: dict[int, int] = {}
        self.lease = 0
        self.seen = 0                                   # pushes already looked at
        self.calls = {"start": 0, "stop": 0, "pause": 0, "live": 0}
        from unicorn import UC_HOOK_CODE

        for name, va in (("start", SEQ_START), ("stop", SEQ_STOP), ("pause", SEQ_PAUSE), ("live", LIVE_SET)):
            def on(uc_, address, size, user, name=name):
                self.calls[name] += 1
            c.uc.hook_add(UC_HOOK_CODE, on, begin=va, end=va)
        self.shown: list[str] = []                      # msg.c lc_msg_local's texts: our MESSAGE box (2026-12-03)
        if "lc_msg_local" in self.lay:
            from unicorn.m68k_const import UC_M68K_REG_A7

            def on_msg(uc_, address, size, user):
                sp = uc_.reg_read(UC_M68K_REG_A7)
                arg = struct.unpack(">I", bytes(uc_.mem_read(sp + 4, 4)))[0]
                self.shown.append(bytes(uc_.mem_read(arg, 24)).split(b"\0")[0].decode("latin-1"))
            c.uc.hook_add(UC_HOOK_CODE, on_msg, begin=self.lay["lc_msg_local"], end=self.lay["lc_msg_local"])
        c.periods(8)
        self.obj = c.call(REC_OBJ_FN)[0] & 0xFFFFFFFF

    # -- keys
    def keys(self, code, on, n=4):
        ch, b = divmod(code - 1, 8)
        mk = self.masks.get(ch, 0)
        mk = mk | (1 << b) if on else mk & ~(1 << b)
        self.masks[ch] = mk
        self.m.pc = self.c.panel.panelin.buttons(self.m.m, self.c.panel.profile, ch, mk)
        self.c.periods(n)

    def tap(self, code, n=12):
        self.keys(code, True)
        self.keys(code, False, n)

    def turn(self, enc, d):
        p = self.c.panel
        p.m.pc = p.panelin.encoder(p.m.m, p.profile, enc, d)
        p.settle(5_000_000)                             # (as emu_live_ctl6's turns: the panel's flush)
        self.c.periods(6)

    # -- requests
    def rx(self, cmd, args: bytes):
        c = self.c
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        r, _pc = c.call(self.lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, r)
        return out[3], out[4:]

    def keep(self):
        if not self.a.stock and self.c.long(FRAMES) - self.lease > 6000:
            self.rx(44, bytes([0]))
            self.lease = self.c.long(FRAMES)

    def run(self, n):
        for _ in range(n // 50):
            self.c.periods(50)
            self.keep()
        self.c.periods(n % 50)
        self.keep()

    def b(self, name):
        return self.c.read(self.lay[name], 1)[0]

    def w(self, name):
        return self.c.long(self.lay[name])

    # -- what was pushed since the last look: (seq, cmd, status, data)
    def pushes(self):
        out = []
        for msg in self.sent[self.seen:]:
            if msg[:6] == bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01]) and msg[-1] == 0xF7:
                b = L1.unpack7(msg[6:-1])
                out.append((b[0] << 8 | b[1], b[2], b[3], b[4:]))
        self.seen = len(self.sent)
        return out

    # -- the screen
    def glass(self):
        f = self.c.panel.capture.frames
        return frozenset(self.c.panel.panel.lit(bytes(f[-1]))) if f else frozenset()

    def shot(self, name):
        return self.c.panel.screen(name)

    def screen(self):
        mv = self.c.long(MAIN_VIEW)
        s = self.c.long(mv + 44) if ram(mv) else 0
        return s if ram(s) else 0

    def views(self):
        s, out = self.screen(), []
        n = self.c.long(s + 28) if s else 0
        while ram(n) and n != s + 20 and len(out) < 32:
            v = self.c.long(n + 8)
            out.append(self.c.long(v) if ram(v) else 0)
            n = self.c.long(n)
        return out

    def top(self):
        s = self.screen()
        n = self.c.long(s + 28) if s else 0
        return self.c.long(n + 8) if ram(n) and n != s + 20 else 0

    def menu(self):
        """the SETTINGS menu when it is the screen's top view (its View at + 56), else 0"""
        v = self.top()
        if ram(v) and self.c.long(v) == MENU_VIEW_VT and self.c.long(v - 56) == MENU_VT:
            return v - 56
        return 0

    def cursor(self, menu):
        return self.c.call(self.c.long(self.c.long(menu) + 0x24), menu)[0] & 0xFFFFFFFF

    def transport(self):
        a, b = self.c.long(W918), self.c.long(W994)
        return 1 if (a | b) == 1 else 2 if 2 in (a, b) else 0

    def live(self):
        return self.c.call(LIVE_GET, self.obj)[0] & 0xFF

    def notice(self):
        """the last notice shown: our MESSAGE box (msg.c lc_msg_local; linkmode.c since 2026-12-03), None before any"""
        return self.shown[-1] if self.shown else None

    def led(self):
        lm = self.c.long(LM_PTR)
        return [self.c.long(lm + 40 + 4 * LED_PLAY), self.c.long(lm + 256 + 4 * LED_PLAY)]


def glyph_widths() -> list[int]:
    """the font's measured widths of 0x21..0x7e (csrc/livectl/glyphw.h GLYPH_W, msg.c's and jank.c's table since 7888c8ab)"""
    src = (HERE.parent / "csrc/livectl/glyphw.h").read_text()
    body = re.search(r"GLYPH_W\[94\] = \{(.*?)\};", src, re.S).group(1)
    nums = [int(x) for x in re.findall(r"\d+", re.sub(r"/\*.*?\*/", "", body, flags=re.S))]
    if len(nums) != 94:
        raise SystemExit(f"GLYPH_W: {len(nums)} widths, not 94")
    return nums


GW = glyph_widths()


def adv(s: bytes) -> int:
    """the advance of S: each character's width + 1, a space 2"""
    return sum(GW[ch - 0x21] + 1 if 0x21 <= ch <= 0x7E else 2 for ch in s)


def band(g, y0, y1, x0=0, x1=127):
    return sum(1 for x, y in g if y0 <= y <= y1 and x0 <= x <= x1)


def gy(cy):
    """a canvas row (y up from the bottom) -> the glass's (y down from the top)"""
    return 63 - cy


def note_passed(r: Rig, fails: list, rep: dict) -> None:
    """usbnote.c (2026-12-02): a change of live control's state is said 0.5 s after it in live control's MESSAGE box, for
    2 s, over whatever page is up (msg.c lc_msg_local). Wait for that note to come and go (lc_msg_up 1, then 0), so the
    screens after it show the page alone. A build without usbnote.c: nothing to wait for."""
    if "un_count" not in r.lay:
        return
    up = r.lay["lc_msg_up"]
    f0 = r.c.long(FRAMES)
    for _ in range(150):                                # its settle time, 750 frames, and the next UI pass
        if r.c.read(up, 1)[0]:
            break
        r.run(10)
    seen = r.c.read(up, 1)[0]
    for _ in range(450):                                # its 2 s
        if not r.c.read(up, 1)[0]:
            break
        r.run(10)
    rep["note"] = {"up": seen, "gone_after": r.c.long(FRAMES) - f0}
    print(f"  LIVE ON's note: {rep['note']}", flush=True)
    if not seen or r.c.read(up, 1)[0]:
        fails.append(f"LIVE ON's note in the MESSAGE box: {rep['note']} (up, then gone after 2 s, expected)")


def open_settings(r: Rig, fails: list) -> int:
    r.tap(K_SETTINGS, 20)
    for _ in range(60):
        r.c.periods(10)
        m = r.menu()
        if m:
            r.c.periods(40)
            return m
    fails.append("SETTINGS never came up")
    return 0


def menu_walk(r: Rig, fails: list, rep: dict) -> int:
    """SETTINGS open, the menu's own rebuild asked, DOWN to the end: the cursor and the rows (both images)"""
    menu = open_settings(r, fails)
    rep["menu"] = hex(menu)
    if not menu:
        return 0
    rows0 = r.w("jk_rows") if not r.a.stock else None
    cur0 = r.cursor(menu)
    r.c.call(REBUILD, menu)
    r.c.periods(30)
    cur1 = r.cursor(menu)
    rep["rebuild"] = {"rows_before": rows0, "rows_after": r.w("jk_rows") if not r.a.stock else None,
                      "cursor": [cur0, cur1], "faults": len(r.c.faults())}
    print(f"  rebuild: {rep['rebuild']}", flush=True)
    if cur1 != cur0 or r.c.faults():
        fails.append(f"the rebuild: {rep['rebuild']}")
    if not r.a.stock and (rows0 != 0 or rep["rebuild"]["rows_after"] != 0 or r.b("jk_built") != 0):
        fails.append(f"the JANK row with no host: {rows0} before the rebuild (stock-built), {rep['rebuild']['rows_after']} "
                     f"after, built {r.b('jk_built')} (none: protocol 23, no menu host)")
    for _ in range(12):                                 # to the top
        r.tap(K_UP, 16)
    walk = []
    for k in range(10):
        g = r.glass()
        walk.append([r.cursor(menu), h(bytes(sorted(x * 64 + y for x, y in g if x < 120).__repr__(), "ascii"))])
        r.shot(f"lc9_menu_{k}")
        r.tap(K_DOWN, 16)
    rep["walk"] = walk
    print(f"  walk: {[x[0] for x in walk]}", flush=True)
    want = list(range(8)) + [7, 7]                      # (protocol 23: no host, no JANK row: the build's walk is stock's)
    if [x[0] for x in walk] != want:
        fails.append(f"the walk's cursor {[x[0] for x in walk]}, not {want}")
    return menu


def list_hash(r: Rig) -> str:
    """the SETTINGS list's pixels, the scroll bar (x >= 120) aside (as menu_walk's)"""
    return h(bytes(sorted(x * 64 + y for x, y in r.glass() if x < 120).__repr__(), "ascii"))


def quiet(r: Rig, fs: int = 4500, cap: int = 30000) -> None:
    """usbnote.c's notes (a live control change) come and go: run until the MESSAGE box has been down for FS frames"""
    up = r.lay.get("lc_msg_up")
    f0 = last = r.c.long(FRAMES)
    while up:
        r.run(10)
        now = r.c.long(FRAMES)
        if r.c.read(up, 1)[0]:
            last = now
        if now - last >= fs or now - f0 > cap:
            break


def row_state(r: Rig, menu: int) -> dict:
    return {"built": r.b("jk_built"), "rows": r.w("jk_rows"), "rebuilds": r.w("jk_rebuilds"), "cursor": r.cursor(menu),
            "settings": r.menu() == menu, "open": r.b("jk_open"), "reason": r.b("jk_reason")}


def bottom(r: Rig, menu: int) -> int:
    """DOWN to the menu's last row -> its index"""
    for _ in range(10):
        r.tap(K_DOWN, 16)
    return r.cursor(menu)


def host_cases(r: Rig, fails: list, rep: dict, menu: int) -> None:
    """protocol 23: no row with a host without LC_MENU; with it, the row at once (SETTINGS open), the cursor kept"""
    c = r.c
    s, d = r.rx(44, bytes([1, 0x01]))
    r.lease = c.long(FRAMES)
    if s != 0 or d[0] != 24 or len(d) != 131 or d[1] != 0x01:
        fails.append(f"LIVE ON {{1, 0x01}}: status {s}, protocol {d[:1].hex()} (24), byte 1 {d[1:2].hex()}, {len(d)} bytes (131)")
    note_passed(r, fails, rep)                          # LAUNCHPAD, over the list
    r.run(100)
    a = row_state(r, menu)
    a["bottom"] = bottom(r, menu)
    rep["host01"] = a
    print(f"  LIVE ON {{1, 0x01}}: {a}", flush=True)
    if (a["built"], a["rows"], a["rebuilds"], a["bottom"], a["settings"]) != (0, 0, 0, 7, True):
        fails.append(f"a host without LC_MENU (0x01): {a} (no row, no rebuild, the last row SYSTEM 7)")
    s, d = r.rx(44, bytes([1, 0x41]))
    r.lease = c.long(FRAMES)
    r.c.periods(30)
    b = row_state(r, menu)
    if s != 0 or d[0] != 24 or d[1] != 0x41:
        fails.append(f"LIVE ON {{1, 0x41}}: status {s}, {d[:2].hex()} (protocol 24, byte 1 0x41)")
    quiet(r)
    b["bottom"] = bottom(r, menu)
    b["faults"] = len(c.faults())
    rep["host41"] = b
    print(f"  LIVE ON {{1, 0x41}}: {b}", flush=True)
    if (b["built"], b["rows"], b["rebuilds"], b["cursor"], b["bottom"], b["settings"], b["faults"]) != (1, 1, 1, 7, 8, True, 0):
        fails.append(f"a host with LC_MENU (0x41), SETTINGS open: {b} (the row at once by one rebuild, the cursor kept "
                     f"on SYSTEM, then JANK the last row 8)")


def menu_part(r: Rig, fails: list, rep: dict) -> None:
    c = r.c
    if r.a.stock:
        menu_walk(r, fails, rep)
        return
    s, _ = r.rx(62, bytes([0, 255, 255, 0]))
    if s != 4:
        fails.append(f"JANK PAGE before LIVE ON: status {s}, not 4")
    s, _ = r.rx(64, b"")
    if s != 4:
        fails.append(f"JANK OPEN read before LIVE ON: status {s}, not 4")
    menu = menu_walk(r, fails, rep)
    if not menu:
        return
    rep["list7"] = rep["walk"][7][1]                    # the list with no row, the cursor on SYSTEM (stock's)
    host_cases(r, fails, rep, menu)
    for bad in (bytes([4, 255, 255, 0]), bytes([0, 255, 255, 8]), bytes([0, 255, 255, 1, 32]) + b"A" * 32,
                bytes([0, 255, 255, 1, 1, 0x7F]), bytes([0, 255, 255, 1, 1, 0x1F]), bytes([0, 1, 255, 1, 1, 0x41]),
                bytes([0, 255, 32, 1, 1, 0x41]), bytes([0, 255, 255, 1, 1, 0x41, 0x41]), bytes([0, 255, 255, 2, 1, 0x41]),
                bytes([0, 255, 255])):
        s, _ = r.rx(62, bad)
        if s != 2:
            fails.append(f"JANK PAGE {bad.hex()}: status {s}, not 2")
    for cmd in (63, 66):
        s, _ = r.rx(cmd, b"")
        if s != 2:
            fails.append(f"request {cmd} (a push's number): status {s}, not 2")
    r.pushes()
    r.tap(K_YES, 20)
    p = r.pushes()
    rep["open"] = {"pushes": [(q[0], q[1], q[3].hex()) for q in p], "open": r.b("jk_open")}
    if [(q[1], q[3]) for q in p] != [(PUSH_OPEN, bytes([1, 0, 0, 0]))]:
        fails.append(f"the OPEN push: {rep['open']}")
    r.shot("lc9_open_blank")
    r.run(1600)                                         # a second: WAITING, OPEN again
    g = r.glass()
    r.shot("lc9_waiting")
    p = r.pushes()
    rep["waiting"] = {"text": band(g, gy(34), gy(28)), "else": len(g) - band(g, gy(34), gy(28)),
                      "pushes": [(q[1], q[3].hex()) for q in p]}
    print(f"  waiting: {rep['waiting']}", flush=True)
    if rep["waiting"]["text"] < 20 or rep["waiting"]["else"] or [(q[1], q[3]) for q in p] != [(PUSH_OPEN, bytes([1, 0, 0, 0]))]:
        fails.append(f"WAITING FOR JANK...: {rep['waiting']}")
    # the page: a title, five lines, the third selected (no cursor); one line too long
    lines = [b"JANK MENU", b"TRACK 1", b"SCALE MAJOR", b"ROOT C", b"@" * 31, b"1" * 31, b"END"]
    body = bytes([2, 2, 255, len(lines)]) + b"".join(bytes([len(x)]) + x for x in lines)
    s, d = r.rx(62, body)
    r.c.periods(6)
    g = r.glass()
    r.shot("lc9_page")
    p = r.pushes()
    y = [56 - 9 * i for i in range(7)]
    sel = (gy(y[2] + 6), gy(y[2] - 1))
    sel_lit = band(g, *sel, 1, 126)
    rep["page"] = {"status": s, "drawn": r.c.read(r.lay["jk_drawn"], 2).hex(),
                   "rule": band(g, gy(y[0] - 2), gy(y[0] - 2)), "title_lit": band(g, gy(y[0] + 6), gy(y[0])),
                   "sel_fraction": round(sel_lit / (126 * 8), 2),
                   "sel_edges": band(g, *sel, 0, 0) + band(g, *sel, 127, 127),
                   "row1_lit": band(g, gy(y[1] + 6), gy(y[1] - 1)),
                   "long_max_x": max((x for x, yy in g if gy(y[4] + 6) <= yy <= gy(y[4] - 1)), default=None),
                   "ones_max_x": max((x for x, yy in g if gy(y[5] + 6) <= yy <= gy(y[5] - 1)), default=None),
                   "col127": band(g, 0, 63, 127, 127), "pushes": len(p)}
    print(f"  page: {rep['page']}", flush=True)
    pg = rep["page"]
    if s != 0 or pg["rule"] != 128 or pg["title_lit"] < 10 or pg["sel_fraction"] < 0.6 or pg["sel_edges"] \
            or pg["row1_lit"] < 10 or not pg["long_max_x"] or not 120 <= pg["long_max_x"] <= 126 \
            or not pg["ones_max_x"] or not 120 <= pg["ones_max_x"] <= 126 or pg["col127"] > 1 or pg["pushes"]:
        fails.append(f"the page drawn: {pg}")
    # no title, no selection
    s, _ = r.rx(62, bytes([0, 255, 255, 2, 5]) + b"PLAIN" + bytes([5]) + b"LINES")
    r.c.periods(6)
    g = r.glass()
    r.shot("lc9_page_plain")
    rep["plain"] = {"status": s, "rule": band(g, gy(54), gy(54)), "row0": band(g, gy(62), gy(55)),
                    "row1": band(g, gy(53), gy(46)), "rest": band(g, gy(45), 63)}
    if s != 0 or rep["plain"]["rule"] > 20 or rep["plain"]["row0"] < 10 or rep["plain"]["row0"] > 200 or rep["plain"]["rest"]:
        fails.append(f"the plain page: {rep['plain']}")
    align_part(r, fails, rep)
    # the keys: each press and release pushed, in order; the menu's cursor never moves
    r.pushes()
    cur = r.cursor(menu)
    r.turn(0, 1)                                        # (turns first: a turn right after A's push is that push's
    r.turn(0, -2)                                       # wobble, held back by the routes popup's mxp_seen)
    for k in PUSHED_KEYS:
        r.tap(k, 10)
    r.keys(K_DOWN, True, 400)                           # held: one down, one up whatever repeats stock makes
    r.keys(K_DOWN, False, 10)
    r.tap(K_TRIG1, 10)                                  # stock's: the page stays, nothing pushed
    r.c.periods(10)
    p = r.pushes()
    ev = []
    for q in p:
        if q[1] == PUSH_KEY:
            n = q[3][0]
            ev += [list(q[3][1 + 3 * k:4 + 3 * k]) for k in range(n)]
    want = [[3, 1, 1], [3, 1, 254]]
    for k in PUSHED_KEYS:
        want += [[1, k, 0], [2, k, 0]]
    want += [[1, K_DOWN, 0], [2, K_DOWN, 0]]
    turns = [e for e in ev if e[0] == 3]
    rep["keys"] = {"events": ev, "cursor": [cur, r.cursor(menu)], "open": r.b("jk_open"),
                   "others": [(q[1], q[3].hex()) for q in p if q[1] != PUSH_KEY], "lost": r.w("jk_klost")}
    print(f"  keys: {rep['keys']}", flush=True)
    keys_only = [e for e in ev if e[0] != 3]
    want_keys = [e for e in want if e[0] != 3]
    turn_sum = sum((x[2] - 256 if x[2] > 127 else x[2]) for x in turns)
    if keys_only != want_keys or turn_sum != -1 or not turns or rep["keys"]["cursor"][0] != rep["keys"]["cursor"][1] \
            or rep["keys"]["open"] != 1 or rep["keys"]["others"]:
        fails.append(f"the keys: {rep['keys']} (keys {want_keys}, turns summing to -1)")
    # NO with live control on (the User 2026-12-01, "no should exit"): the page closes here (reason 1), one OPEN push
    # (open 0, reason 1), NO itself never pushed, the SETTINGS list back with its cursor on JANK
    r.tap(K_NO, 30)
    p = r.pushes()
    rep["no"] = {"open": r.b("jk_open"), "reason": r.b("jk_reason"), "pushes": [(q[1], q[3].hex()) for q in p],
                 "cursor": r.cursor(menu), "settings": bool(r.menu())}
    print(f"  NO: {rep['no']}", flush=True)
    if rep["no"]["open"] or rep["no"]["reason"] != 1 or [(q[1], q[3][:2]) for q in p] != [(PUSH_OPEN, bytes([0, 1]))] \
            or rep["no"]["cursor"] != cur or not rep["no"]["settings"]:
        fails.append(f"NO with live control on: {rep['no']}")
    r.tap(K_YES, 20)                                    # open again for the page key
    r.rx(62, bytes([0, 255, 255, 1, 4]) + b"MENU")
    r.c.periods(6)
    r.pushes()
    # a page key: closed (reason 1), pushed, and stock's
    r.tap(K_TRIGPAGE, 40)
    p = r.pushes()
    rep["pagekey"] = {"open": r.b("jk_open"), "reason": r.b("jk_reason"), "pushes": [(q[1], q[3].hex()) for q in p],
                      "settings_still": bool(r.menu())}
    print(f"  page key: {rep['pagekey']}", flush=True)
    if rep["pagekey"]["open"] or rep["pagekey"]["reason"] != 1 or [(q[1], q[3][:2]) for q in p] != [(PUSH_OPEN, bytes([0, 1]))] \
            or rep["pagekey"]["settings_still"]:
        fails.append(f"a page key: {rep['pagekey']}")
    # host CLOSE
    menu = open_settings(r, fails)
    if not menu:
        return
    while r.cursor(menu) < 8:
        r.tap(K_DOWN, 16)
    r.tap(K_YES, 20)
    s, _ = r.rx(62, bytes([1]))
    r.run(30)
    p = r.pushes()
    rep["close"] = {"status": s, "open": r.b("jk_open"), "reason": r.b("jk_reason"), "pushes": [(q[1], q[3].hex()) for q in p]}
    print(f"  host CLOSE: {rep['close']}", flush=True)
    if s or rep["close"]["open"] or rep["close"]["reason"] != 2 or [(q[1], q[3][:2]) for q in p] != \
            [(PUSH_OPEN, bytes([1, 0])), (PUSH_OPEN, bytes([0, 2]))]:
        fails.append(f"62 CLOSE: {rep['close']}")
    # LIVE OFF while open: closed (reason 3), nothing pushed, the row gone at once; LIVE ON {1, 0x41}: the row back
    r.tap(K_YES, 20)
    r.rx(62, bytes([0, 255, 255, 1, 4]) + b"MENU")
    r.c.periods(6)
    r.pushes()
    rb = r.w("jk_rebuilds")
    r.rx(44, bytes([2]))
    r.run(30)
    off = row_state(r, menu)
    off["pushes"] = len(r.pushes())
    quiet(r)
    off["list"] = list_hash(r) == rep["list7"]
    r.shot("lc9_host_off")
    off["rebuilds"] -= rb
    rep["host_off"] = off
    print(f"  LIVE OFF while open: {off}", flush=True)
    if (off["open"], off["reason"], off["pushes"], off["built"], off["rebuilds"], off["cursor"], off["settings"], off["list"]) \
            != (0, 3, 0, 0, 1, 7, True, True):
        fails.append(f"LIVE OFF while open: {off} (closed, reason 3, nothing pushed, the row gone, the cursor on SYSTEM, "
                     f"the list stock's)")
    r.rx(44, bytes([1, 0x41]))
    r.lease = c.long(FRAMES)
    r.run(30)
    back = row_state(r, menu)
    back["pushes"] = [bytes([q[1]]).hex() + q[3].hex() for q in r.pushes()]
    back["rebuilds"] -= rb
    quiet(r)
    back["bottom"] = bottom(r, menu)
    rep["host_back"] = back
    print(f"  LIVE ON again: {back}", flush=True)
    if (back["open"], back["built"], back["rebuilds"], back["bottom"]) != (0, 1, 2, 8) \
            or any(x.startswith("c0") for x in back["pushes"]):
        fails.append(f"LIVE ON {{1, 0x41}} again: {back} (the row back, the page closed, no OPEN push)")
    # the bit dropped while open (LIVE ON {1, 0x01}): closed, OPEN (0, 3) pushed (live control still on), the row gone
    r.tap(K_YES, 20)
    r.rx(62, bytes([0, 255, 255, 1, 4]) + b"MENU")
    r.c.periods(6)
    r.pushes()
    rb = r.w("jk_rebuilds")
    r.rx(44, bytes([1, 0x01]))
    r.lease = c.long(FRAMES)
    r.run(30)
    drop = row_state(r, menu)
    drop["pushes"] = [bytes([q[1]]).hex() + q[3].hex() for q in r.pushes()]
    drop["rebuilds"] -= rb
    rep["host_drop"] = drop
    print(f"  bit 6 dropped while open: {drop}", flush=True)
    if (drop["open"], drop["reason"], drop["built"], drop["rebuilds"], drop["cursor"], drop["settings"]) != (0, 3, 0, 1, 7, True) \
            or [x[:6] for x in drop["pushes"] if x.startswith("c0")] != ["c00003"]:
        fails.append(f"LC_MENU dropped while open: {drop} (closed, OPEN (0, 3) pushed, the row gone)")
    # the lease run out while open: closed, the row gone
    r.rx(44, bytes([1, 0x41]))
    r.lease = c.long(FRAMES)
    r.run(30)
    quiet(r)
    bottom(r, menu)
    r.tap(K_YES, 20)
    r.rx(62, bytes([0, 255, 255, 1, 4]) + b"MENU")
    r.c.periods(6)
    r.pushes()
    lease = {"was_open": r.b("jk_open")}
    c.put32(FRAMES, c.long(FRAMES) + 15001)             # ten seconds with no request: the lease runs out
    r.c.periods(8)
    lease.update(row_state(r, menu))
    lease["lc_on"] = r.c.read(r.lay["lc_on"], 1)[0]
    lease["pushes"] = len(r.pushes())
    rep["lease"] = lease
    print(f"  lease: {lease}", flush=True)
    if (lease["was_open"], lease["lc_on"], lease["open"], lease["reason"], lease["built"], lease["cursor"], lease["pushes"]) \
            != (1, 0, 0, 3, 0, 7, 0):
        fails.append(f"the lease run out while open: {lease} (closed, reason 3, the row gone, nothing pushed)")
    # SETTINGS closed while the host comes: no rebuild then; the row added when SETTINGS next opens
    r.tap(K_NO, 30)
    quiet(r)
    gone = not r.menu()
    rb = r.w("jk_rebuilds")
    r.rx(44, bytes([1, 0x41]))
    r.lease = c.long(FRAMES)
    r.run(60)
    later = {"closed": gone, "rebuilds_closed": r.w("jk_rebuilds") - rb, "built_closed": r.b("jk_built")}
    quiet(r)
    menu = open_settings(r, fails)
    if not menu:
        return
    later.update(row_state(r, menu))
    later["rebuilds"] -= rb
    later["bottom"] = bottom(r, menu)
    rep["reopen"] = later
    print(f"  the host came with SETTINGS closed: {later}", flush=True)
    if (later["closed"], later["rebuilds_closed"], later["built_closed"], later["built"], later["rebuilds"], later["bottom"]) \
            != (True, 0, 0, 1, 1, 8):
        fails.append(f"the host came with SETTINGS closed: {later} (no rebuild then, the row when it opens)")
    # the screen saver closes it (the cursor on JANK, the host on)
    r.tap(K_YES, 20)
    r.rx(62, bytes([0, 255, 255, 1, 4]) + b"MENU")
    r.c.periods(6)
    r.pushes()
    ui = r.screen() - 64
    limit = c.long(ui + LIMIT)
    if limit <= 0 or limit > 100_000:
        c.put32(ui + LIMIT, 2)
        limit = 2
    c.put32(ui + IDLE, limit * 30 - 4)
    r.run(60)
    g = r.glass()
    r.shot("lc9_saver")
    p = r.pushes()
    sv = {"saver": SAVER_VT in r.views(), "open": r.b("jk_open"), "reason": r.b("jk_reason"), "lit": len(g),
          "pushes": [bytes([q[1]]).hex() + q[3].hex() for q in p]}
    r.run(600)
    sv["later"] = len(r.glass())
    r.tap(K_NO, 120)
    sv["woken"] = [bool(r.menu()), r.b("jk_open"), len(r.glass())]
    rep["saver"] = sv
    print(f"  saver: {sv}", flush=True)
    if not sv["saver"] or sv["open"] or sv["reason"] != 4 or sv["lit"] or sv["later"] or \
            [x[:6] for x in sv["pushes"]] != ["c00004"] or sv["woken"][1] != 0 or not sv["woken"][2]:
        fails.append(f"the screen saver: {sv}")
    r.seen = 0
    seqs = rep["seqs"] = [q[0] for q in r.pushes()]
    if not seqs or any(b != (a + 1) & 0xFFFF for a, b in zip(seqs, seqs[1:])):
        fails.append(f"the push seqs: {seqs}")
    r.shot("lc9_end")


# -- stage 9b: the lines' alignment and the cursor cell ------------------------------------------------------------

def page_body(lines, sel=255, cur=255, flags=0) -> bytes:
    """62's body; LINES: (len byte's bits 6 / 7, text)"""
    return bytes([flags, sel, cur, len(lines)]) + b"".join(bytes([al | len(t)]) + t for al, t in lines)


def show(r: Rig, body: bytes):
    s, _ = r.rx(62, body)
    r.c.periods(6)
    return s, r.glass()


def row_px(g, i):
    """line I's pixels (x, y from its band's top row)"""
    y = 56 - 9 * i
    return {(x, yy - gy(y + 6)) for x, yy in g if gy(y + 6) <= yy <= gy(y - 1)}


def cell(i, x0, x1):
    """the glass pixels of line I's band, columns x0..x1 (an inverted cell or line)"""
    y = 56 - 9 * i
    return {(x, yy) for x in range(x0, x1 + 1) for yy in range(gy(y + 6), gy(y - 1) + 1)}


def align_part(r: Rig, fails: list, rep: dict) -> None:
    CEN, SPL = 0x40, 0x80
    for bad in (bytes([0, 255, 255, 1, 0x21, 0x41]), bytes([0, 255, 255, 1, 0xC1, 0x41]),
                bytes([0, 255, 255, 1, 0xE1, 0x41]), bytes([0, 255, 255, 1, 0x60 | 1, 0x41])):
        s, _ = r.rx(62, bad)
        if s != 2:
            fails.append(f"JANK PAGE {bad.hex()} (bit 5, or bits 6 and 7): status {s}, not 2")
    # the layouts
    long_left = b"@" * 22
    lines = [(CEN, b"CENTRE"), (SPL, b"LINK TRANSPORT  BOTH"), (SPL, long_left + b"  VAL"),
             (SPL, b"NO DOUBLE SPACE"), (0, b"NO DOUBLE SPACE"), (SPL, b"A  B  C")]
    s, g = show(r, page_body(lines))
    r.shot("lc9b_align")
    cols = [sorted({x for x, _ in row_px(g, i)}) for i in range(len(lines))]
    w_c = adv(b"CENTRE") - 1
    x_c = 1 + (126 - w_c) // 2
    rx1 = 128 - adv(b"BOTH")
    rx2 = 128 - adv(b"VAL")
    n_left = 0                                          # the '@' that fit by rx2 - 3 (whole characters)
    while n_left < len(long_left) and 2 + adv(long_left[:n_left + 1]) - 2 <= rx2 - 3:
        n_left += 1
    rx5 = 128 - adv(b"B  C")
    al = rep["align"] = {
        "status": s,
        "centre": [cols[0][0], cols[0][-1]] if cols[0] else None, "centre_want": [x_c, x_c + w_c - 1],
        "split_left": [min(cols[1]), max(x for x in cols[1] if x < rx1)] if cols[1] else None,
        "split_left_want": [2, 2 + adv(b"LINK TRANSPORT") - 2],
        "split_right": [min(x for x in cols[1] if x >= rx1), max(cols[1])] if cols[1] else None,
        "split_right_want": [rx1, 126],
        "long_right": [min(x for x in cols[2] if x >= rx2), max(cols[2])] if cols[2] else None,
        "long_right_want": [rx2, 126],
        "long_left_max": max((x for x in cols[2] if x < rx2), default=None),
        "long_left_want": 2 + adv(long_left[:n_left]) - 2, "long_left_chars": n_left,
        "long_gap": [x for x in range(2 + adv(long_left[:n_left]) - 1, rx2) if x in cols[2]],
        "nodouble_same": row_px(g, 3) == row_px(g, 4),
        "first_split": [min(x for x in cols[5] if x >= rx5), max(cols[5]), [x for x in cols[5] if x < rx5]],
        "first_split_want": [rx5, 126, [2, 3, 4]],
        "col127": band(g, 0, 63, 127, 127)}
    print(f"  alignment: {al}", flush=True)
    a_ok = s == 0 and al["centre"] == al["centre_want"] and al["split_left"] == al["split_left_want"] \
        and al["split_right"] == al["split_right_want"] and al["long_right"] == al["long_right_want"] \
        and al["long_left_max"] == al["long_left_want"] and n_left > 0 and al["long_left_want"] <= rx2 - 3 \
        and not al["long_gap"] and al["nodouble_same"] and al["first_split"][:2] == al["first_split_want"][:2] \
        and al["first_split"][2] and max(al["first_split"][2]) == 2 + adv(b"A") - 2 and not al["col127"]
    if not a_ok:
        fails.append(f"the lines' alignment: {al}")
    # the cursor: the line not inverted, only the cell (glass with the cursor) ^ (glass with no selection)
    lines = [(0, b"SCALE MAJOR"), (0, b"ROOT C"), (SPL, b"LINK TRANSPORT  BOTH"), (CEN, b"CENTRE"), (0, b"@" * 31)]
    _, ref = show(r, page_body(lines))
    x_lt = 2 + adv(b"LINK TRANSPORT")
    cases = (   # (name, sel, cur, the inverted columns or None)
        ("plain", 0, 3, (2 + adv(b"SCA") - 1, 2 + adv(b"SCAL") - 2)),
        ("past end", 1, 6, (2 + adv(b"ROOT C") - 1, 2 + adv(b"ROOT C") + 2)),
        ("split right", 2, 17, (rx1 + adv(b"B") - 1, rx1 + adv(b"BO") - 2)),
        ("double space 1", 2, 14, (x_lt - 1, x_lt + 2)),
        ("double space 2", 2, 15, (x_lt - 1, x_lt + 2)),
        ("split left", 2, 0, (1, 2 + adv(b"L") - 2)),
        ("centred", 3, 0, (x_c - 1, x_c + adv(b"C") - 2)),
        ("not drawn", 4, 30, None),
        ("no cursor", 0, 255, (1, 126)),
    )
    res = rep["cursor"] = {}
    for name, sel, cur, want in cases:
        s, g = show(r, page_body(lines, sel, cur))
        if name in ("plain", "double space 1"):
            r.shot(f"lc9b_cursor_{name.replace(' ', '_')}")
        diff = set(ref) ^ set(g)
        exp = cell(sel, *want) if want else set()
        xs = sorted({x for x, _ in diff})
        res[name] = {"status": s, "cols": [xs[0], xs[-1]] if xs else None, "want": list(want) if want else None,
                     "px": len(diff), "px_want": len(exp), "exact": diff == exp}
        if s or diff != exp:
            fails.append(f"the cursor, {name} (line {sel}, column {cur}): {res[name]}")
    print(f"  cursor: {res}", flush=True)


# -- LINK MODE --------------------------------------------------------------------------------------------------

def to_state(r: Rig, st: str):
    """stopped / playing / paused / liverec, through TRANSPORT 61 and RECORD 58 (the build's own, checked in stage 8 / 7)"""
    r.rx(65, bytes([3]))                                # (nothing pending from an earlier row)
    r.rx(61, bytes([0]))
    r.run(30)
    r.c.call(GRID_SET, r.obj, 0)                        # (a [RECORD] press toggles GRID RECORDING, RECORD + STOP leaves
    r.c.call(STEP_SET, r.obj, 0)                        # STEP RECORDING on: every row starts with both off)
    r.run(10)
    if st in ("playing", "paused", "liverec"):
        r.rx(61, bytes([1]))
        r.run(40)
    if st == "paused":
        r.rx(61, bytes([2]))
        r.run(30)
    if st == "liverec":
        r.rx(58, bytes([1]))
        r.run(30)
    r.run(700)                                          # past 400 ms: no second STOP from the row before
    r.pushes()


def gesture(r: Rig, g: str):
    hold = {"PLAY": [], "STOP": [], "STOP STOP": [], "REC+PLAY": [K_RECORD], "FUNC+PLAY": [K_FUNC],
            "FUNC+STOP": [K_FUNC], "REC+STOP": [K_RECORD]}[g]
    for k in hold:
        r.keys(k, True, 6)
    for name in g.split("+")[-1].split():
        r.tap(K_PLAY if name == "PLAY" else K_STOP, 10)
    for k in hold:
        r.keys(k, False, 6)
    r.run(20)


ROWS = (   # (state, gesture, the push expected with link mode on (op, flags) or None: stock's)
    ("stopped", "PLAY", (1, 0)),
    ("paused", "PLAY", (1, 4)),
    ("stopped", "REC+PLAY", (1, 1)),
    ("paused", "REC+PLAY", (1, 5)),
    ("playing", "PLAY", (0, 0)),
    ("playing", "STOP", (0, 0)),
    ("paused", "STOP", (0, 4)),
    ("playing", "STOP STOP", (0, 2)),
    ("stopped", "STOP", None),
    ("liverec", "PLAY", None),
    ("playing", "REC+PLAY", None),
    ("playing", "FUNC+PLAY", None),
    ("playing", "FUNC+STOP", None),
    ("playing", "REC+STOP", None),
)
ST = {"stopped": 0, "playing": 1, "paused": 2, "liverec": 1}


def row_run(r: Rig, st: str, g: str) -> dict:
    to_state(r, st)
    calls0 = dict(r.calls)
    words0 = [r.c.long(W918), r.c.long(W994)]
    live0 = r.live()
    rec0 = r.c.read(r.obj + 616, 12).hex()
    gesture(r, g)
    p = r.pushes()
    return {"words0": words0, "words": [r.c.long(W918), r.c.long(W994)], "live0": live0, "live": r.live(),
            "rec0": rec0, "rec": r.c.read(r.obj + 616, 12).hex(), "calls": {k: r.calls[k] - calls0[k] for k in r.calls},
            "pushes": [list(q[3]) for q in p if q[1] == PUSH_LINK],
            "others": [q[1] for q in p if q[1] not in (PUSH_LINK, PUSH_NOTES)]}


def link_part(r: Rig, fails: list, rep: dict) -> None:
    c = r.c
    for args in (bytes([1]), bytes([255])):
        s, _ = r.rx(65, args)
        if s != 4:
            fails.append(f"LINK MODE {args.hex()} before LIVE ON: status {s}, not 4")
    s, d = r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    if s != 0 or d[0] != 24 or len(d) != 131:
        fails.append(f"LIVE ON: status {s}, protocol {d[:1].hex()} (24), {len(d)} bytes (131)")
    for bad in (bytes([5]), bytes([2, 0, 1]), bytes([4]), bytes([1, 0]), b""):
        s, _ = r.rx(65, bad)
        if s != 2:
            fails.append(f"LINK MODE {bad.hex()}: status {s}, not 2")
    s, d = r.rx(65, bytes([255]))
    if s != 0 or d != bytes([0, 0, 0]):
        fails.append(f"LINK MODE READ, off: status {s}, {d.hex()}")
    rows = rep["rows"] = []
    for st, g, want in ROWS:
        r.rx(65, bytes([0]))
        r.c.periods(4)
        off = row_run(r, st, g)
        r.rx(65, bytes([1]))
        r.c.periods(4)
        on = row_run(r, st, g)
        ids = [x[3] for x in on["pushes"]]
        rows.append({"state": st, "gesture": g, "off": off, "on": on})
        print(f"  {st:8} {g:10} off {off}\n  {'':8} {'':10} on  {on}", flush=True)
        if on["others"] or off["others"] or off["pushes"]:
            fails.append(f"{st} {g}: other pushes {off['others']} {on['others']}, link off pushed {off['pushes']}")
        if want is None:
            same = {k: on[k] for k in ("words", "live", "rec", "calls")} == {k: off[k] for k in ("words", "live", "rec", "calls")}
            if on["pushes"] or not same:
                fails.append(f"{st} {g} (stock's): link on {on}, link off {off}")
            continue
        op, fl = want
        n = 2 if g == "STOP STOP" else 1
        got = [x[:3] for x in on["pushes"]]
        exp = [[op, 0 if (n == 2 and k == 0) else fl, ST[st]] for k in range(n)]
        if got != exp or on["calls"]["start"] or on["calls"]["stop"] or on["calls"]["pause"] or on["live"] != on["live0"] \
                or on["words"] != on["words0"] \
                or len(set(ids)) != len(ids):
            fails.append(f"{st} {g}: pushes {on['pushes']} (op, flags, state {exp}), stock's calls {on['calls']}, "
                         f"words {on['words0']} -> {on['words']}")
    # a start pending: the LED, the notice, one re-send, then PENDING acks; MIDI START ends it
    to_state(r, "stopped")
    r.tap(K_PLAY, 10)
    r.run(10)
    p0 = r.pushes()
    pend = {"pend": r.b("lk_pend"), "led": r.led(), "notice": r.notice(), "claims": r.w("lk_claims")}
    seen = []
    for _ in range(60):
        r.c.periods(15)
        seen.append(r.c.read(LED_LAST + LED_PLAY - 1, 1)[0])
    pend["driver_values"] = sorted(set(seen))
    pend["driver_changes"] = sum(1 for a, b in zip(seen, seen[1:]) if a != b)
    r.run(100)
    p1 = r.pushes()                                     # (the re-send came during the 900 periods above)
    r.run(900)
    p2 = r.pushes()
    pend["pushes"] = [[list(q[3]) for q in x if q[1] == PUSH_LINK] for x in (p0, p1, p2)]
    print(f"  pending: {pend}", flush=True)
    if pend["pend"] != 1 or pend["led"] not in ([2, 33], [1, 1]) or pend["driver_values"] != [1, 33] \
            or pend["driver_changes"] < 2 or pend["notice"] != "LINK: START AT BAR" or not pend["claims"] \
            or len(pend["pushes"][0]) != 1 or pend["pushes"][1] != pend["pushes"][0] or pend["pushes"][2]:
        fails.append(f"a start pending: {pend}")
    rep["pending"] = pend
    r.tap(K_PLAY, 10)                                   # again: a new request; the host acks it with PENDING
    r.run(10)
    p = [q for q in r.pushes() if q[1] == PUSH_LINK]
    rid = p[0][3][3] if p else 0
    r.rx(65, bytes([2, 0x04, 0xB0, rid]))
    r.run(1000)
    ack = {"resent": [list(q[3]) for q in r.pushes() if q[1] == PUSH_LINK], "acked": r.b("lk_acked"), "ms": r.c.read(r.lay["lk_ms"], 2).hex()}
    c.poke(RX_TRANSPORT, struct.pack(">I", 1))          # the User's TRANSPORT RECEIVE (the harness's, as stage 6 / 7)
    c.call(MIDI_START, 0, 0, 1)
    r.run(60)
    ack["after_start"] = [r.transport(), r.b("lk_pend"), r.led()]
    c1 = r.w("lk_claims")
    r.run(300)
    ack["claims_after"] = r.w("lk_claims") - c1             # (playing: stock composes the LEDs every beat)
    print(f"  PENDING, MIDI START: {ack}", flush=True)
    if ack["resent"] or ack["acked"] != 1 or ack["ms"] != "04b0" or ack["after_start"][:2] != [1, 0] \
            or ack["claims_after"]:
        fails.append(f"PENDING then MIDI START: {ack}")
    rep["ack"] = ack
    # playing: STOP pushed; ACK with its id: no re-send; then the transport moving as asked ends another's
    r.tap(K_STOP, 10)
    r.run(10)
    p = [list(q[3]) for q in r.pushes() if q[1] == PUSH_LINK]
    rid = p[0][3] if p else 0
    r.rx(65, bytes([4, rid]))
    r.run(1000)
    stop = {"first": p, "resent": [list(q[3]) for q in r.pushes() if q[1] == PUSH_LINK], "acked": r.b("lk_acked")}
    r.tap(K_PLAY, 10)                                   # (still playing: PLAY asks a stop too)
    r.run(10)
    r.pushes()
    c.call(MIDI_STOP, 0, 0, 1)
    r.rx(61, bytes([0]))
    r.run(1000)
    stop["moved"] = [r.transport(), r.b("lk_acked"), [list(q[3]) for q in r.pushes() if q[1] == PUSH_LINK]]
    print(f"  stop requests: {stop}", flush=True)
    if len(stop["first"]) != 1 or stop["resent"] or stop["acked"] != 1 or stop["moved"] != [0, 1, []]:
        fails.append(f"stop requests: {stop}")
    rep["stop"] = stop
    # CANCEL; STOP while pending; the 10 s end
    to_state(r, "stopped")
    r.tap(K_PLAY, 10)
    r.run(10)
    r.rx(65, bytes([3]))
    r.run(1000)
    cancel = {"pushes": len([q for q in r.pushes() if q[1] == PUSH_LINK]), "pend": r.b("lk_pend"), "led": r.led()}
    r.tap(K_PLAY, 10)
    r.run(10)
    r.pushes()
    r.tap(K_STOP, 10)
    r.run(10)
    cancel["stop_while_pending"] = [[list(q[3]) for q in r.pushes() if q[1] == PUSH_LINK], r.b("lk_pend")]
    r.rx(65, bytes([3]))
    r.run(20)                                           # (CANCEL is applied at the next UI pass)
    r.tap(K_PLAY, 10)
    r.run(10)
    c.put32(FRAMES, c.long(FRAMES) + 14000)
    r.rx(44, bytes([0]))
    r.lease = c.long(FRAMES)
    r.c.periods(6)
    mid = r.b("lk_pend")
    c.put32(FRAMES, c.long(FRAMES) + 1500)
    r.rx(44, bytes([0]))
    r.lease = c.long(FRAMES)
    r.c.periods(6)
    cancel["timeout"] = [mid, r.b("lk_pend")]
    print(f"  cancel: {cancel}", flush=True)
    sp = cancel["stop_while_pending"]
    if cancel["pushes"] != 1 or cancel["pend"] or len(sp[0]) != 1 or sp[0][0][:3] != [0, 0, 0] \
            or sp[1] or cancel["timeout"] != [1, 0]:
        fails.append(f"CANCEL / STOP while pending / 10 s: {cancel}")
    rep["cancel"] = cancel
    # live control ends: link mode off, [PLAY] stock's again
    r.rx(65, bytes([3]))
    to_state(r, "stopped")
    r.rx(44, bytes([2]))
    r.c.periods(6)
    calls0 = dict(r.calls)
    r.tap(K_PLAY, 10)
    r.run(40)
    off = {"on": r.b("lk_on"), "transport": r.transport(), "start": r.calls["start"] - calls0["start"],
           "pushes": len([q for q in r.pushes() if q[1] == PUSH_LINK])}
    r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    off["after_on"] = r.rx(65, bytes([255]))[1].hex()
    print(f"  live control off: {off}", flush=True)
    if off["on"] or off["transport"] != 1 or off["start"] != 1 or off["pushes"] or off["after_on"][:2] != "00":
        fails.append(f"live control ended: {off}")
    rep["off"] = off
    s, d = r.rx(44, bytes([0]))
    rep["status_tail"] = d[89:].hex() if s == 0 else None


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--part", choices=("menu", "link"), required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
    p.add_argument("--shots", default="out/lc9")
    a = p.parse_args()
    if a.stock and a.part != "menu":
        p.error("--stock: the menu walk only")
    r = Rig(a)
    fails: list[str] = []
    rep: dict = {"part": a.part, "stock": a.stock, "fails": fails}
    if a.part == "menu":
        menu_part(r, fails, rep)
    else:
        link_part(r, fails, rep)
    rep["halt"] = r.c.halt
    rep["faults"] = len(r.c.faults())
    if r.c.halt:
        fails.append(f"halt: {r.c.halt}")
    if r.c.faults():
        fails.append(f"faults: {r.c.faults()[:3]}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl9 --part {a.part}{' --stock' if a.stock else ''}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, default=str))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
