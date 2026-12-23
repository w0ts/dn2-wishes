"""The fast PLAY menu in the emulator (csrc/multitone/menu.c; docs/design/multitone/multitone-list.md, section 9): the PLAY
cases of scripts/emu_multitone_s1.py. Emulator only.

PLAY held from reset: stage 1 scans the +Drive at the decision point and draws the FIRMWARE list itself. The emulator
runs no panel interrupt, no timer and no eDMA completion at the decision point (dspboot raises only a scheduler tick at
the idle spin), so this module stands in for the three, and only for them:

  the clock     DMA timer 0's counter (0xFC07000C) moves by STEP_TICKS (0.25 ms) at each read stage 1's own code makes
                (the menu reads it once a poll); a read by stock's code sees it where it stands. Time is the menu's polls,
                not the emulator's instruction rate;
  the keys      the case's script writes stock's button state (0x445A2E30: channel 1 YES/UP/NO/DOWN, channel 2 PLAY)
                when the clock passes each event, as stock's panel interrupt (0x4011fc8c) would;
  the UART ring each time stage 1 reads the clock, and each time stock's panel sender waits for room (its loop head
                0x4000221c), a DMA in flight completes as stock's TX-done interrupt 0x40001e7c does it: the sent index
                to the in-flight end, then the queued bytes started (their count into CITER and BITER, the in-flight
                end moved on) or the ring idle.

Each case is a card (its valid slots, the root's pick, damaged and unnamed headers, and optionally the guest's real
container in one slot) and a key script; what the menu must show after each update (render_menu: the same layout as
menu.c, from the chunk's own font) follows from the script (model).
"""

from __future__ import annotations

import pathlib
import struct
import zlib

import mt_label
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.m68k_const import UC_M68K_REG_PC, UC_M68K_REG_SR

DRV_BASE, PART = 0x4D8000, 0x4000
KEYS = 0x445A2E30
YES, UP, NO, DOWN, PLAY, STOP = 0x02, 0x04, 0x08, 0x20, 0x08, 0x10   # channel 1: YES UP NO DOWN; channel 2: PLAY STOP
DTCN0 = 0xFC07000C
TICKS_MS = 132_000
STEP_TICKS = TICKS_MS // 4
MT_LOAD, MT_TOP = 0x47F00000, 0x47F10000
RING_WAIT = 0x4000221C                                            # stock's sender: its wait-for-room loop head
R_BUSY, R_INFLIGHT_END, R_QUEUED, R_SENT, R_BASE = 0x4058E5BC, 0x4058E5D0, 0x4058E5D8, 0x4058E5DC, 0x4058E5C4
T_SADDR, T_CITER, T_BITER = 0xFC045460, 0xFC045474, 0xFC04547C
VISIBLE, NAME = 6, 64                                             # s1.h MT1_NAME
END = ["none", "slot", "stock", "no", "timeout", "held", "write_fail", "spin"]
FM_FIELDS = ["state", "end", "rows", "cursor", "top", "picked", "wrote", "cleared", "polls", "presses", "moves",
             "shows", "pages", "deferred", "t_open", "t_release", "t_end"]
LONG = "FIRMWARE {:02d} WITH A LONG NAME"                         # the header's stored name: never shown (2026-11-28)
ID_NAME = "FIRMWARE {:02d} LONG"                                  # the MTID name: 16 characters, the field's whole room


DATE = b"2026-11-28"                                              # the cards' MTID build date


def mtid(slot: int) -> bytes:
    """slot SLOT's MTID record on the cards: its label "FIRMWARE nn LONG 1.2.3 11-28", 28 characters (the list cuts
    it); an unnamed slot has none (its stored name stays, and must not show: SLOT nn)"""
    return mt_label.mtid_record(ID_NAME.format(slot).encode(), (1, 2, 3, 0), DATE)


def label(slot: int) -> bytes:
    """the label stage 1 makes of slot SLOT's record (mt_label.slot_label, stage1.c's twin)"""
    return mt_label.slot_label(mtid(slot))


def label_text(slot: int) -> str:
    return label(slot).split(b"\0", 1)[0].decode("latin-1")


RELEASE = 300                                                     # ms: PLAY let go


def press(key: str, at: int, hold: int = 100) -> list[tuple[int, str, bool]]:
    return [(at, key, True), (at + hold, key, False)]


def presses(keys: list[str], start: int, every: int = 200) -> list[tuple[int, str, bool]]:
    out = []
    for i, k in enumerate(keys):
        out += press(k, start + i * every)
    return out


# the cases: slots (valid headers), pick (the root's, None: no root), bad (a header whose CRC fails), unnamed (no MTID
# record: its stored name must not show; its note if it has one, else "SLOT nn"), guest (the slot holding the guest's real container: a chain), the key script after PLAY's release (RELEASE ms;
# "release": None = PLAY never let go), the menu's end, and whether stock is run on to its UI after the menu
SCAN = {"play": ([1], 1, [], []), "play0": ([], None, [], []), "play1": ([3], 3, [], [3]),
        "play3": ([1, 2, 5], 2, [], []), "play62": (list(range(1, 63)), 62, [], []),
        "playbad": ([1, 2, 5], 1, [4], [])}
CASES: dict[str, dict] = {k: {"slots": s, "pick": p, "bad": b, "unnamed": u, "keys": press("NO", 600), "end": "no"}
                          for k, (s, p, b, u) in SCAN.items()}
# the slots' notes (protocol 7, MTNT at the header sector's 192; the User, 2026-11-29: "we should have comment/name for
# slots"): shown after the identity (its date kept since 2026-12-02), its words already in the row left out (list.c name_row);
# a note whose CRC fails shows nothing (BAD_NOTES)
NOTES = {"play3": {2: b"1.2.3 usbfs2 5932e5", 5: b"Firmware test of the long note"},
         "play1": {3: b"stock 1.12 by hand"},
         "playbad": {2: b"never shown"},
         "fm_move": {1: b"a", 4: b"4 four", 9: b"long 1.2.3 nine"}}
BAD_NOTES = {"playbad": {2}}
CASES.update({
    "fm_move": {"slots": list(range(1, 13)), "pick": 3, "keys": presses(["DOWN"] * 6 + ["UP"] * 9 + ["NO"], 600),
                "end": "no"},
    "fm_pick": {"slots": [1, 2, 5], "pick": 2, "guest": 5, "keys": presses(["DOWN", "YES"], 600), "end": "slot"},
    "fm_stock": {"slots": [1, 2, 5], "pick": 2, "keys": presses(["UP", "UP", "YES"], 600), "end": "stock"},
    "fm_no": {"slots": [1, 2, 5], "pick": 2, "keys": presses(["DOWN", "DOWN", "NO"], 600), "end": "no",
              "boot_on": True},
    "fm_timeout": {"slots": [1, 2, 5], "pick": 2, "keys": [], "end": "timeout", "boot_on": True},
    "fm_held": {"slots": [1, 2, 5], "pick": 2, "keys": [], "release": None, "end": "held"},
    "fm_deep": {"slots": list(range(1, 63)), "pick": 1, "keys": presses(["DOWN"] * 62 + ["NO"], 600), "end": "no",
                "shot_at": 61},
    # chatter: DOWN bounces for 8 ms on its press and 5 ms on its release (each edge shorter than the debounce)
    "fm_bounce": {"slots": [1, 2, 5], "pick": 2, "end": "no",
                  "keys": [(600, "DOWN", True), (602, "DOWN", False), (605, "DOWN", True), (606, "DOWN", False),
                           (608, "DOWN", True), (800, "DOWN", False), (801, "DOWN", True), (803, "DOWN", False),
                           (805, "DOWN", True), (807, "DOWN", False)] + press("NO", 1200)},
    # 1.2.1 (the User, 2026-12-18: "can the up down keys repeat after a bit, like normal ones"): DOWN held for six
    # repeats and let go between two of them, then UP held past the top (it stays there), then NO
    "fm_repeat": {"slots": list(range(1, 13)), "pick": 3, "end": "no",
                  "keys": press("DOWN", 600, 568) + press("UP", 1500, 2000) + press("NO", 4000)},
})
for _k, _n in NOTES.items():
    CASES[_k]["notes"] = _n


def card(path: pathlib.Path, case: str, slot_bytes, root_bytes, guest_cont: bytes | None) -> dict:
    c = CASES[case]
    bad, unnamed, gslot = c.get("bad", []), c.get("unnamed", []), c.get("guest")
    with open(path, "wb") as f:
        f.truncate((DRV_BASE + 64 * PART) * 512)
        f.write(bytes.fromhex("beefbace00000001"))          # a formatted +Drive (scripts/drive_card.py)
        if c["pick"] is not None:
            f.seek(DRV_BASE * 512)
            f.write(root_bytes(c["pick"]))
        for s in sorted(c["slots"] + bad):
            f.seek((DRV_BASE + s * PART) * 512)
            name, rec = LONG.format(s).encode(), b"" if s in unnamed else mtid(s)
            note = c.get("notes", {}).get(s, b"")
            note = mt_label.note_record(note, s in BAD_NOTES.get(case, set())) if note else b""
            if s == gslot:
                f.write(slot_bytes(guest_cont, name=name, mtid=rec, note=note))
                f.seek((DRV_BASE + s * PART + 1) * 512)
                f.write(guest_cont)
            else:
                f.write(slot_bytes(bytes(64), name=name, bad_head=s in bad, mtid=rec, note=note))
    return {"slots": c["slots"], "pick": c["pick"], "damaged": bad, "unnamed": unnamed, "guest": gslot}


def labels(case: str) -> list[str]:
    """the menu's rows as the scan makes them (mt_label.row_text, list.c name_row's twin: the number, '*' on the pick,
    the identity with its whole date), after 1.12 + MULTITONE: slot 0, the first row, in the same columns ('*' when the
    root has no pick; the User, 2026-12-02: "1.12 + multitone should be slot zero")"""
    c = CASES[case]
    out = [(" 0*" if not c["pick"] else " 0 ") + "1.12 + MULTITONE"]
    for s in c["slots"]:
        lab = b"" if s in c.get("unnamed", []) else label(s)
        note = b"" if s in BAD_NOTES.get(case, set()) else c.get("notes", {}).get(s, b"")
        out.append(mt_label.row_text(s, lab, s == c["pick"], DATE, note))
    return out


def notes(case: str) -> list[str]:
    """each row's note as the scan keeps it (mt_label.row_note; none for 1.12 + MULTITONE, a note whose CRC fails, or
    none written): menu.c's bottom line when the row is the cursor's (layout D, 2026-12-02)"""
    c = CASES[case]
    return [""] + [mt_label.row_note(b"" if s in BAD_NOTES.get(case, set()) else c.get("notes", {}).get(s, b""))
                   for s in c["slots"]]


DEBOUNCE_MS = 20                                                  # s1.h MT1_FM_DEBOUNCE_MS
REPEAT_MS, REPEAT_EVERY_MS = 200, 67                              # s1.h MT1_FM_REPEAT_MS, MT1_FM_REPEAT_EVERY_MS


def debounced(keys: list[tuple[int, str, bool]]) -> list[tuple[float, str, float]]:
    """the presses the menu acts on, each with the time its key first reads up again: a key's change counts once it
    stayed DEBOUNCE_MS (each key alone: no script here changes two keys within that time)"""
    out = []
    for key in sorted({k for _, k, _ in keys}):
        ev = sorted(((t, d) for t, k, d in keys if k == key), key=lambda e: e[0])
        stable = False
        for i, (t, down) in enumerate(ev):
            nxt = ev[i + 1][0] if i + 1 < len(ev) else float("inf")
            if nxt - t >= DEBOUNCE_MS and down != stable:
                stable = down
                if down:
                    out.append((t + DEBOUNCE_MS, key, next((u for u, d in ev[i + 1:] if not d), float("inf"))))
    return sorted(out)


def moves(keys: list[tuple[int, str, bool]], pace: int = 1) -> list[tuple[float, str, bool]]:
    """(time, key, whether it is a repeat): the presses, and a held UP's or DOWN's repeats until it reads up"""
    out = []
    for t, key, up in debounced(keys):
        out.append((t * pace, key, False))
        at = t * pace + REPEAT_MS
        while key in ("UP", "DOWN") and at < up * pace:
            out.append((at, key, True))
            at += REPEAT_EVERY_MS
    return sorted(out)


NOTE_MS = 300                                                     # s1.h MT1_FM_NOTE_MS


def model(case: str, pace: int = 1) -> list[tuple[int, int, int]]:
    """the (cursor, top, the row whose note the bottom line shows) after the menu opens and after each update the
    script's presses make (menu.c move_to; PACE: the key times scaled, as emu_multitone_early's EARLY_PACE): a move
    redraws its rows, a scroll every page (the bottom line too); after a move without a scroll the bottom line is
    redrawn once no press came for NOTE_MS (the next press later than that, or none); a held arrow's repeat counts as
    a press only when it moves the cursor"""
    c = CASES[case]
    rows = len(c["slots"])
    pick = c["pick"]
    cur = c["slots"].index(pick) + 1 if pick in c["slots"] else 0
    top = 0 if cur < VISIBLE else cur - (VISIBLE - 1)
    note = cur
    states = [(cur, top, note)]
    acts, at = [], cur
    for t, key, rep in moves(c["keys"], pace):
        to = at + {"UP": -1, "DOWN": 1}.get(key, 0)
        if 0 <= to <= rows:
            at = to
        elif rep:
            continue
        acts.append((t, key))
    for n, (t, key) in enumerate(acts):
        if key in ("YES", "NO"):
            break
        new = cur - 1 if key == "UP" else cur + 1
        if not 0 <= new <= rows:
            continue
        cur, before = new, top
        if cur < top:
            top = cur
        elif cur >= top + VISIBLE:
            top = cur - (VISIBLE - 1)
        if top != before:                 # a scroll: every page, the bottom line with them
            note = cur
        states.append((cur, top, note))
        if top == before and (n + 1 == len(acts) or acts[n + 1][0] - t > NOTE_MS):
            note = cur
            states.append((cur, top, note))
    return states


def _glyph(font: bytes, ch: str, k: int) -> int:
    c = ord(ch.upper()) if "a" <= ch <= "z" else ord(ch)
    c = c if 0x20 <= c <= 0x5F else ord("?")
    return font[(c - 0x20) * 5 + k]


def _text(fb: bytearray, page: int, text: str, x0: int, shift: int) -> None:
    for i, ch in enumerate(text[:21]):
        for k in range(5):
            x = x0 + 6 * i + k
            if x < 128:
                fb[page + 8 * x] |= (_glyph(font_cache[0], ch, k) << shift) & 0xFF


def _text_s(fb: bytearray, page: int, text: str, x0: int, shift: int, small: bytes) -> None:
    """menu.c's rows: the 3 x 5 font (a big-endian halfword a glyph, columns in bits 0-4, 5-9, 10-14), 4 px a
    character, 31 at most"""
    for i, ch in enumerate(text[:31]):
        c = ord(ch.upper()) if "a" <= ch <= "z" else ord(ch)
        c = c if 0x20 <= c <= 0x5F else ord("?")
        g = struct.unpack(">H", small[(c - 0x20) * 2:(c - 0x20) * 2 + 2])[0]
        for k in range(3):
            x = x0 + 4 * i + k
            if x < 128:
                fb[page + 8 * x] |= ((g >> (5 * k) & 0x1F) << shift) & 0xFF


font_cache: list[bytes] = [b""]


def render_menu(rows: list[str], cursor: int, top: int, font: bytes, small: bytes, notes: list[str] | None = None,
                note: int | None = None) -> bytes:
    """menu.c's frame: page 7 the title MULTITONE FIRMWARES at x 2 (the 3 x 5 font on rows 1..5), the cursor's place N/T
    right-aligned to x 126, a rule on its row 7 (the 5 x 7 font FONT); pages 6..1 the rows top.. (the 3 x 5 font SMALL
    on rows 2..6 of the page from x 2), the cursor's row inverted; page 0 the note of row NOTE (NOTES; layout D,
    2026-12-02), not inverted"""
    font_cache[0] = font
    fb = bytearray(1024)
    for x in range(128):
        fb[7 + 8 * x] = 0x80
    _text_s(fb, 7, "MULTITONE FIRMWARES", 2, 1, small)
    n = f"{cursor + 1}/{len(rows)}"
    _text(fb, 7, n, 127 - (len(n) * 6 - 1), 0)
    for line in range(VISIBLE):
        i, page = top + line, 6 - line
        if i >= len(rows):
            continue
        _text_s(fb, page, rows[i], 2, 2, small)
        if i == cursor:
            for x in range(128):
                fb[page + 8 * x] ^= 0xFF
    if notes is not None and note is not None:
        _text_s(fb, 0, notes[note], 2, 2, small)
    return bytes(fb)


class Bench:
    """the clock, the keys and the UART ring's completion for one run (see the module's docstring), and the glass
    after each show"""

    def __init__(self, uc, case: str | dict | None, sym: dict):
        self.uc, self.case, self.sym = uc, case, sym
        self.clock, self.armed, self.events = 0, False, []
        self.probe: dict = {}
        self.shows: list[tuple[int, bytes]] = []
        self.usb_writes = 0
        if case is not None:                  # (a dict: another script's case, e.g. emu_multitone_fg.py's: the keys
            c = CASES[case] if isinstance(case, str) else case     # held at power-on in its "held")
            rel = c.get("release", RELEASE)
            ev = [] if rel is None else [(rel, "PLAY", False)]
            self.events = sorted(ev + c["keys"], key=lambda e: e[0])          # (stable: same-time events in order)
            self.state = {"YES": False, "UP": False, "NO": False, "DOWN": False, "PLAY": True, "STOP": False}
            self.state.update(c.get("held", {}))

    def _keys(self) -> None:
        ch1 = sum(bit for k, bit in (("YES", YES), ("UP", UP), ("NO", NO), ("DOWN", DOWN)) if self.state[k])
        ch2 = (PLAY if self.state["PLAY"] else 0) | (STOP if self.state.get("STOP") else 0)
        self.uc.mem_write(KEYS + 1, bytes([ch1, ch2]))

    def ms(self) -> float:
        return self.clock / TICKS_MS

    def at_decision(self, uc) -> None:
        """mt1_late: the probes (the interrupt mask, stock's key queue), then the keys PLAY held, the clock armed"""
        self.probe = {"sr": hex(uc.reg_read(UC_M68K_REG_SR)),
                      "key_queue": hex(struct.unpack(">I", bytes(uc.mem_read(0x4029F0D0, 4)))[0]),
                      "usb_writes_before": self.usb_writes}
        if self.case is not None:
            self.armed = True
            self._keys()

    def complete_dma(self, uc) -> None:
        """stock's TX-done interrupt (0x40001e7c), for a DMA in flight (busy 1)"""
        busy, end, queued = struct.unpack(">I", bytes(uc.mem_read(R_BUSY, 4)))[0], \
            struct.unpack(">I", bytes(uc.mem_read(R_INFLIGHT_END, 4)))[0], \
            struct.unpack(">i", bytes(uc.mem_read(R_QUEUED, 4)))[0]
        if busy != 1:
            return
        uc.mem_write(R_SENT, struct.pack(">I", end))
        if queued > 0:
            base = struct.unpack(">I", bytes(uc.mem_read(R_BASE, 4)))[0]
            uc.mem_write(T_SADDR, struct.pack(">I", (end + base) & 0xFFFFFFFF))
            uc.mem_write(T_CITER, struct.pack(">H", queued & 0xFFFF))
            uc.mem_write(T_BITER, struct.pack(">H", queued & 0xFFFF))
            uc.mem_write(R_INFLIGHT_END, struct.pack(">I", (end + queued) & 0xFFF))
            uc.mem_write(R_QUEUED, struct.pack(">I", 0))
        else:
            uc.mem_write(R_BUSY, struct.pack(">I", 0))

    def on_dtcn(self, uc, access, address, size, value, data) -> None:
        if not self.armed:
            return
        if MT_LOAD <= uc.reg_read(UC_M68K_REG_PC) < MT_TOP:
            self.clock += STEP_TICKS
            changed = False
            while self.events and self.events[0][0] * TICKS_MS <= self.clock:
                _, k, down = self.events.pop(0)
                self.state[k] = down
                changed = True
            if changed:
                self._keys()
            self.complete_dma(uc)
        uc.mem_write(DTCN0, struct.pack(">I", self.clock & 0xFFFFFFFF))

    def on_ring_wait(self, uc, address, size, data) -> None:
        if self.armed:
            self.complete_dma(uc)

    def on_usb(self, uc, access, address, size, value, data) -> None:
        self.usb_writes += 1

    def install(self, uc, glass: bytearray, p_show: int) -> None:
        from unicorn import UC_HOOK_MEM_WRITE
        uc.hook_add(UC_HOOK_MEM_READ, self.on_dtcn, begin=DTCN0, end=DTCN0 + 3)
        uc.hook_add(UC_HOOK_CODE, self.on_ring_wait, begin=RING_WAIT, end=RING_WAIT)
        uc.hook_add(UC_HOOK_MEM_WRITE, self.on_usb, begin=0xFC0B0000, end=0xFC0B7FFF)

        def on_show(u, a, s, d):
            self.shows.append((round(self.ms(), 2), bytes(glass)))
        uc.hook_add(UC_HOOK_CODE, on_show, begin=p_show, end=p_show)

    def fm_state(self, uc) -> dict:
        v = struct.unpack(f">{len(FM_FIELDS)}I", bytes(uc.mem_read(self.sym["mt1_fm"], 4 * len(FM_FIELDS))))
        d = dict(zip(FM_FIELDS, v))
        d["end"] = END[d["end"]] if d["end"] < len(END) else d["end"]
        return d


def root_bytes_play(pick: int) -> bytes:
    """the root a menu pick writes: pick, pending 0, tries 0, last why PLAY (3)"""
    body = struct.pack(">7I", 0x4D54524F, 1, pick, 0, 0, 3, 0)
    return body + struct.pack(">I", zlib.crc32(body))


def checks(r: dict, case: str, font: bytes, booting, self_frame: bytes) -> dict:
    """the menu's run: its end, the root, every update on the glass, the screen it leaves (BOOTING(name, slot): a
    chain's boot frame; SELF_FRAME: stage 1's own, after 1.12 + MULTITONE picked; 2026-11-28)"""
    c = CASES[case]
    fm, rows = r["fm"], labels(case)
    out = {}
    out[f"the menu ended by {c['end']}"] = fm["end"] == c["end"]
    out[f"the menu listed {len(rows) - 1} firmware(s) and 1.12 + MULTITONE"] = fm["rows"] == len(rows) - 1
    states, nts = model(case), notes(case)
    want = [render_menu(rows, cur, top, font, r["font_s"], nts, nt) for cur, top, nt in states]
    menu_shows = [g for _, g in r["show_glass"][:len(want)]]
    out[f"the glass after each of the menu's {len(want)} update(s): the list, the cursor and the scroll as the keys "
        f"moved them (first: the cursor on the pick)"] = menu_shows == want
    if c["end"] == "slot":
        out["the chain's screen after the menu: MULTITONE and its version over the bar at 30 %, BOOTING SLOT n and "
            "the name under it"] = \
            r["glass"] == booting(label(c["guest"]), c["guest"])
        return out
    after = r["show_glass"][len(want):len(want) + 1]
    if c["end"] == "stock":                  # pick 0: stage 1 shows itself over the menu (no blank frame first)
        out["then stage 1's own frame, no bar: MULTITONE / its version / BOOTING / 1.12 + MULTITONE (not cleared)"] = \
            bool(after) and after[0][1] == self_frame and fm["cleared"] == 0 and r["glass"] == self_frame
    else:
        out["then the screen cleared (one show of 8 blank pages)"] = bool(after) and after[0][1] == bytes(1024) \
            and fm["cleared"] == 1
    if c["end"] == "stock" and c["pick"]:
        out["the root written: pick 0, pending 0, tries 0, last why PLAY"] = r["root_after"] == \
            root_bytes_play(0).hex() and r["written_bytes"] == 512
    else:
        out["nothing written to the +Drive"] = r["written_bytes"] == 0
    if c["end"] in ("timeout", "held"):
        start = (RELEASE if c["end"] == "timeout" else 0) * TICKS_MS
        end = r["clock"] - ((r["clock"] - fm["t_end"]) & 0xFFFFFFFF)       # (the counter wraps every 32.5 s)
        out[f"it waited 60 s ({'after PLAY let go' if c['end'] == 'timeout' else 'PLAY held'}) and no longer"] = \
            60_000 * TICKS_MS <= end - start <= 60_100 * TICKS_MS
    if case == "fm_bounce":
        out["the bouncing DOWN made one move"] = fm["moves"] == 1 and fm["presses"] == 2
    if case == "fm_repeat":
        out["DOWN held: one move and six repeats; UP held: ten moves to the top and no further; three presses"] = \
            fm["moves"] == 17 and fm["presses"] == 3 and fm["cursor"] == 0
    return out


def shot_index(case: str) -> int | None:
    return CASES[case].get("shot_at")
