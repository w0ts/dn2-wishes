"""Live control's stage 5 on the emulator (csrc/livectl/play.c, msg.c, edit.c; docs/design/live-control/live-control.md "Stage 5"): PLAY,
the TRACK read, MESSAGE.

The ColdFire alone on the coupled emulator (as emu_live_ctl.py: the UI, the audio ISR, the sequencer). Track 1 selected
([TRK] + [TRIG 1]) and KEYBOARD on, in every run. Two runs compared by the gate, then a third:

    (build)   PLAY (53) through lc_rx as the MIDI task calls it: the notes of PLAN, each a request, the UI passes
              playing them; then live control ended four ways (LIVE OFF, the lease run out, REMOTE CONTROL OFF, USB down)
              with notes held: every one must end. TRACK with no argument (49) against stock's select. Bad arguments
              status 2, before LIVE ON status 4, the queue's limit status 5.
    --stock   the stock image: the same notes from stock's own keyboard, [TRIG] keys pressed and let go in KEYBOARD
              mode on the same track, the same velocity set as the track's VEL (what the keys play).
    --msg     the build: MESSAGE (54); the screen before, while it shows and after: the box with the text over the page,
              the page back as it was after its time, a new message replacing one, the kit, the pattern and the
              settings unchanged; refused texts status 2. With usbnote.c in the build, LIVE ON says LAUNCHPAD once in
              this same box for 2 s: the page before is taken once it has come and gone, and no other note follows.

Recorded per note event (both runs, compared by the gate): stock's note on / off calls (0x40121db2, 0x40121b0a) with their
arguments, the event record each hands the voice path (0x4013801c) or the MIDI sender (0x4012bb90), and the voices the
audio ISR gave it (each voice's track, key, velocity and the frame's note-on / note-off masks), read a few periods after;
stock's per-track per-note count (0x445e3364) after each step. A MIDI track (track 4, the kit's MIDI mask bit set in both
runs) plays a note too: its record to the MIDI sender, and what reaches stock's MIDI byte sender 0x40123484 (stubbed, so
nothing is sent).

Usage (bench): python -u scripts/emu_live_ctl5.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock | --msg]
              [--json OUT]"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L2 = importlib.import_module("emu_live_ctl2")          # its setup: the +Drive, SysEx captured, USB up for our code
Paced, SEQ_PATTERN, UI_TRACK, FRAMES, SCRATCH, STRIDE = (L1.Paced, L1.SEQ_PATTERN, L1.UI_TRACK, L1.FRAMES, L1.SCRATCH,
                                                         L1.STRIDE)
usb_setup, TRACK_SELECT = L2.setup, L2.TRACK_SELECT

NOTE_ON, NOTE_OFF, VOICE_EV, MIDI_EV, MIDI_BYTES = 0x40121DB2, 0x40121B0A, 0x4013801C, 0x4012BB90, 0x40123484
CF_FRAME = 0x80005E60
OWNER, KEY16, VEL16 = 0x80005308, 0x8000DDA0, 0x8000DD40
COUNTS = 0x445E3364                                     # stock's s32 [16][128]: note ons not yet ended, per track, note
KIT_PTR, KIT_MIDI, MIDI_MASK = 0x800052A0, 0x5CDA, 0x8000537C
KB_ON = 0x42432A9C
USB_STATE = 0x4058F220
USB_HW = 0xFC0B01C4
T_VEL, T_NOTE = 0x480, 0x485
TRK, KEYBOARD, TRIG1 = 16, 18, 25
KEY_NOTE = {33: 60, 35: 65, 37: 70}                    # [TRIG 9, 11, 13] in KEYBOARD mode on the snapshot's track 1 [M]
#                                                         (its scale: the keys play in key, PLAY plays the note it is given)
TRACK, MIDI_TRACK = 0, 3
SETTLE = 8                                              # periods after a step for the UI pass and the ISR
UN_LAUNCHPAD, UN_KINDS = 2, 8                           # usbnote.c: un_count[] index of "LAUNCHPAD", its length
# the plan: (what, keys/notes, velocity set as the track's VEL first or None, PLAY op and its velocity byte)
PLAN = [                          # one key at a time: stock's keyboard ends a held key's note when another is pressed [M]
    ("on", 33, 100, 2, 0),        # op 2: the track's own NOTE (set to 60) and VEL
    ("off", 33, None, 0, 255),    # note 255: the note op 2 started
    ("on", 35, None, 1, 0),       # op 1, vel 0: the track's VEL
    ("off", 35, None, 0, None),
    ("on", 37, 90, 1, 90),        # an explicit velocity (the keys: the track's VEL set to it)
    ("off", 37, None, 0, None),
]
CHORD = (60, 64, 67)              # PLAY only (the keys cannot hold two): three notes held at once, then ended
ENDS = ("liveoff", "lease", "remote", "usb")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--msg", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
    m, uc = c.machine, c.uc
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    sent, syms = usb_setup(c, a.stock)
    lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    fails: list[str] = []
    rep: dict = {"stock": a.stock, "fails": fails}
    PI = c.panel.panelin

    def press(code):
        ch, bit = divmod(code - 1, 8)
        m.pc = PI.press(m.m, c.panel.profile, ch, bit)

    def release(code):
        ch, bit = divmod(code - 1, 8)
        m.pc = PI.release(m.m, c.panel.profile, ch, bit)

    def tap(code):
        press(code)
        c.periods(3)
        release(code)
        c.periods(3)

    def rx(cmd, args: bytes):
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, r)
        return out[3], out[4:]

    # every call of stock's note on / off and the records they hand on; the MIDI byte sender stubbed and logged
    calls: list[list] = []

    def on_call(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        if address == NOTE_ON:
            calls.append(["on", *struct.unpack(">9i", bytes(uc.mem_read(sp + 4, 36)))])
        elif address == NOTE_OFF:
            calls.append(["off", *struct.unpack(">3i", bytes(uc.mem_read(sp + 4, 12)))])
        elif address in (VOICE_EV, MIDI_EV):
            ev = struct.unpack(">I", bytes(uc.mem_read(sp + 4, 4)))[0]
            calls.append(["voice" if address == VOICE_EV else "midi", bytes(uc.mem_read(ev, 64)).hex()])
        else:
            buf, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            calls.append(["bytes", bytes(uc.mem_read(buf, min(n, 16))).hex()])
    for va in (NOTE_ON, NOTE_OFF, VOICE_EV, MIDI_EV, MIDI_BYTES):
        uc.hook_add(UC_HOOK_CODE, on_call, begin=va, end=va)
    m.write(MIDI_BYTES, bytes.fromhex("70004e75"))
    # the frame's note-on / note-off masks and each voice they name, per period (the ISR's work for the note)
    voices: list = []

    def frame_watch(_c=None):
        f = c.read(CF_FRAME, 64)
        on, off = struct.unpack(">2H", f[34:38])
        if on or off:
            voices.append({"on": on, "off": off,
                           "slots": [[c.read(OWNER + v, 1)[0], c.long(KEY16 + 4 * v) >> 16,
                                      struct.unpack(">H", c.read(VEL16 + 2 * v, 2))[0]] for v in range(16)]})
    # cost: our instructions in play.c's UI pass (lc_play_poll and what it inlines), stock's note calls apart
    cost = {"poll": 0, "poll_max": 0, "stock": 0}
    if not a.stock:
        order = sorted(syms.items(), key=lambda x: x[1])
        lo = syms["lc_play_poll"]
        hi = next(v for k, v in order if v > lo)
        cur = {"n": 0, "depth": 0}

        def on_ours(uc_, address, size, user):
            cost["poll"] += 1
            cur["n"] += 1
        uc.hook_add(UC_HOOK_CODE, on_ours, begin=lo, end=hi - 1)
        for name in ("note_on", "note_off", "track_off", "apply", "track_vel"):
            if name in syms:
                b = syms[name]
                uc.hook_add(UC_HOOK_CODE, on_ours, begin=b, end=next(v for k, v in order if v > b) - 1)

        def on_entry(uc_, address, size, user):
            cost["poll_max"] = max(cost["poll_max"], cur["n"])
            cur["n"] = 0
        uc.hook_add(UC_HOOK_CODE, on_entry, begin=lo, end=lo)
    m.flush()

    def step(n=SETTLE):
        for _ in range(n):
            c.periods(1)
            frame_watch()

    c.periods(8)
    pat = c.long(SEQ_PATTERN)
    press(TRK)
    c.periods(3)
    tap(TRIG1 + TRACK)
    release(TRK)
    c.periods(4)
    if not c.read(KB_ON, 1)[0]:
        tap(KEYBOARD)
    c.periods(4)
    tb = pat + STRIDE * TRACK
    c.poke(tb + T_NOTE, bytes([60]))
    rep["setup"] = {"track": c.read(UI_TRACK, 1)[0], "keyboard": c.read(KB_ON, 1)[0]}
    print(f"  active track {rep['setup']['track'] + 1}, KEYBOARD {rep['setup']['keyboard']}", flush=True)
    if rep["setup"]["track"] != TRACK:
        fails.append(f"setup: active track {rep['setup']['track'] + 1}, not {TRACK + 1}")

    if a.msg:
        return run_msg(a, c, rx, lay, pat, fails, rep)

    lease = {"at": c.long(FRAMES)}

    def keep_lease():
        if not a.stock and c.long(FRAMES) - lease["at"] > 6000:
            rx(44, bytes([0]))
            lease["at"] = c.long(FRAMES)

    if not a.stock:
        for cmd, args, want, what in ((53, bytes([0, 1, 60, 0]), 4, "PLAY before LIVE ON"),
                                      (49, b"", 4, "TRACK read before LIVE ON")):
            st, _ = rx(cmd, args)
            if st != want:
                fails.append(f"{what}: status {st}, not {want}")
        st, d = rx(44, bytes([1, 1]))
        if st != 0 or d[0] != 16 or len(d) != 131:
            fails.append(f"LIVE ON: status {st}, protocol {d[:1].hex()} (16 expected), {len(d)} bytes (131 expected)")
        for bad in (bytes([16, 1, 60, 0]), bytes([0, 4, 60, 0]), bytes([0, 1, 128, 0]), bytes([0, 1, 255, 0]),
                    bytes([0, 1, 60, 128]), bytes([0, 2, 60]), bytes([254, 0, 60, 0])):
            st, _ = rx(53, bad)
            if st != 2:
                fails.append(f"PLAY {bad.hex()}: status {st}, not 2")
        # the TRACK read against stock's select
        reads = []
        for t in (2, 9, 0):
            c.call(TRACK_SELECT, t)
            c.periods(4)
            st, d = rx(49, b"")
            reads.append([t, st, d.hex()])
            if st != 0 or d != bytes([t]) or c.read(UI_TRACK, 1)[0] != t:
                fails.append(f"TRACK read after stock's select of track {t + 1}: status {st}, {d.hex()}")
        rep["track_read"] = reads
        c.periods(4)
    steps = []
    for what, key, vel, op, vb in PLAN:
        note = KEY_NOTE[key]
        if vel is not None:
            c.poke(tb + T_VEL, bytes([vel]))
        n0 = len(calls)
        if a.stock:
            (press if what == "on" else release)(key)
        else:
            nb = 255 if vb == 255 else 0 if op == 2 else note
            st, d = rx(53, bytes([255 if op == 2 else TRACK, op, nb, vb if op == 1 else 0]))
            if st != 0 or d != bytes([TRACK, op]):
                fails.append(f"PLAY {what} {note}: status {st}, {d.hex()}")
        v0 = len(voices)
        step()
        keep_lease()
        cnt = struct.unpack(">i", c.read(COUNTS + 4 * (128 * TRACK + note), 4))[0]
        steps.append({"what": what, "note": note, "calls": calls[n0:], "voices": voices[v0:], "count": cnt})
        print(f"  {what} {note}: {[x[:4] if x[0] in ('on', 'off') else x[0] for x in calls[n0:]]}, "
              f"{len(voices) - v0} frame(s) with note bits, count {cnt}", flush=True)
    rep["steps"] = steps
    if not a.stock:                                     # a chord: every note its own voice, each ended by its own off
        n0, v0 = len(calls), len(voices)
        for n in CHORD:
            rx(53, bytes([TRACK, 1, n, 0]))
        step()
        held = [struct.unpack(">i", c.read(COUNTS + 4 * (128 * TRACK + n), 4))[0] for n in CHORD]
        sounding = sorted({x[1] for v in voices[v0:] for x in v["slots"] if x[0] == TRACK} & set(CHORD))
        for n in CHORD:
            rx(53, bytes([TRACK, 0, n, 0]))
        step()
        left = [struct.unpack(">i", c.read(COUNTS + 4 * (128 * TRACK + n), 4))[0] for n in CHORD]
        ons = [x[2] for x in calls[n0:] if x[0] == "on"]
        offs = [x[2] for x in calls[n0:] if x[0] == "off"]
        rep["chord"] = {"held": held, "voices": sounding, "left": left, "ons": ons, "offs": offs}
        print(f"  chord: {rep['chord']}", flush=True)
        if held != [1, 1, 1] or left != [0, 0, 0] or ons != list(CHORD) or offs != list(CHORD) \
                or sounding != list(CHORD):
            fails.append(f"chord: {rep['chord']}")
    # a MIDI track: the kit's mask bit set (both runs), the track selected, one note on and off
    kit = c.long(KIT_PTR)
    mm = struct.unpack(">H", c.read(kit + KIT_MIDI, 2))[0]
    mm2 = struct.unpack(">H", c.read(MIDI_MASK, 2))[0]
    c.poke(kit + KIT_MIDI, struct.pack(">H", mm | 1 << MIDI_TRACK))
    c.poke(MIDI_MASK, struct.pack(">H", mm2 | 1 << MIDI_TRACK))   # the ISR's copy, what the note's fork reads
    c.periods(4)
    c.call(TRACK_SELECT, MIDI_TRACK)
    c.periods(4)
    mtb = pat + STRIDE * MIDI_TRACK
    c.poke(mtb + T_VEL, bytes([100]))
    midi = []
    for what in ("on", "off"):
        n0 = len(calls)
        if a.stock:
            (press if what == "on" else release)(33)
        else:
            rx(53, bytes([MIDI_TRACK, 1 if what == "on" else 0, 60, 0]))
        step(12)
        keep_lease()
        midi.append({"what": what, "calls": calls[n0:]})
        print(f"  MIDI track {what}: {[x[0] for x in calls[n0:]]}", flush=True)
    rep["midi"] = midi
    c.poke(kit + KIT_MIDI, struct.pack(">H", mm))
    c.poke(MIDI_MASK, struct.pack(">H", mm2))
    c.call(TRACK_SELECT, TRACK)
    c.periods(6)
    # live control ending with notes held (stock: the keys let go at the same point)
    ends = []
    for how in ENDS:
        n0 = len(calls)
        if a.stock:
            press(33)
            step(4)
            ch = (35 - 1) // 8
            m.pc = PI.buttons(m.m, c.panel.profile, ch, (1 << ((33 - 1) % 8)) | (1 << ((35 - 1) % 8)))
            step()
            m.pc = PI.buttons(m.m, c.panel.profile, ch, 0)
        else:
            st, _ = rx(44, bytes([1, 1]))
            rx(53, bytes([TRACK, 1, 60, 0]))
            step(4)
            rx(53, bytes([TRACK, 1, 64, 0]))
            step()
            d = rx(44, bytes([0]))[1]
            held = struct.unpack(">H", d[53:55])[0], d[55]
            if held != (1 << TRACK, 2):
                fails.append(f"{how}: LIVE STATUS held {held}, (track 1, 2 notes) expected")
            if how == "liveoff":
                rx(44, bytes([2]))
            elif how == "lease":
                c.put32(lay["lc_at"], c.long(FRAMES) - 15001)
            elif how == "remote":
                c.poke(lay["set_remote"], bytes([0]))
            else:                                       # (2026-12-01: not configured, ENDPTCTRL1 0; a state 0 alone is
                L2.USB_FAKE[USB_STATE] = 0              #  stock's watchdog, held a second: emu_usb_stall.py part lease)
                L2.USB_FAKE[USB_HW] = 0
        step()
        if not a.stock:
            if how == "remote":
                c.poke(lay["set_remote"], bytes([1]))
            if how == "usb":
                L2.USB_FAKE[USB_STATE] = 1
                L2.USB_FAKE[USB_HW] = 1
            lease["at"] = c.long(FRAMES)
        offs = sorted(x[2] for x in calls[n0:] if x[0] == "off")
        cnts = [struct.unpack(">i", c.read(COUNTS + 4 * (128 * TRACK + n), 4))[0] for n in (60, 64)]
        ends.append({"how": how, "calls": calls[n0:], "offs": offs, "counts": cnts})
        print(f"  end by {how}: note offs {offs}, counts {cnts}", flush=True)
        if not a.stock and (offs != [60, 64] or cnts != [0, 0]):
            fails.append(f"end by {how}: note offs {offs}, stock's counts {cnts}")
        step(4)
    rep["ends"] = ends
    if not a.stock:
        st, d = rx(44, bytes([1, 1]))
        held, n_held, plays, drop = struct.unpack(">HBII", d[53:64])
        rep["status"] = {"held": held, "n": n_held, "plays": plays, "dropped": drop}
        print(f"  LIVE STATUS stage 5: {rep['status']}", flush=True)
        if held or n_held:
            fails.append(f"LIVE STATUS: notes still held {held:#x} / {n_held}")
        # the queue's limit: 32 waiting, the 33rd refused (5); then all played and ended by LIVE OFF
        sts = [rx(53, bytes([TRACK, 1, 40 + k % 8, 0]))[0] for k in range(33)]
        if sts[:32] != [0] * 32 or sts[32] != 5:
            fails.append(f"PLAY queue: statuses {sts}")
        step()
        rx(44, bytes([2]))
        step()
        left = [n for n in range(40, 48) if struct.unpack(">i", c.read(COUNTS + 4 * (128 * TRACK + n), 4))[0]]
        if left:
            fails.append(f"queue run: notes still counted by stock after LIVE OFF: {left}")
        rep["cost"] = cost
        print(f"  our instructions (play.c, UI pass): {cost}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl5 {'stock' if a.stock else 'build'}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


def run_msg(a, c, rx, lay, pat, fails, rep) -> int:
    """MESSAGE: the screens before, during, after; no state changed"""
    def lit():
        f = c.panel.capture.frames
        return frozenset(c.panel.panel.lit(bytes(f[-1]))) if f else frozenset()

    def state():
        kit = c.long(KIT_PTR)
        return hashlib.sha256(c.read(kit, 0x6000) + c.read(pat, 0x1DE70) + c.read(0x42432A60, 0x200)).hexdigest()[:24]

    # usbnote.c (2026-12-02): LIVE ON with the note push is said once, "LAUNCHPAD", 0.5 s after it (750 frames), in this
    # same MESSAGE box for 2 s (lc_msg_local). The page the MESSAGE must give back is the page once that note has come and
    # gone (lc_msg_up 1, then 0).
    popups = "un_count" in lay
    counts = (lambda: [c.long(lay["un_count"] + 4 * k) for k in range(UN_KINDS)]) if popups else (lambda: [])
    n0 = counts()
    st, _ = rx(54, bytes([10]) + b"HI")
    if st != 4:
        fails.append(f"MESSAGE before LIVE ON: status {st}, not 4")
    rx(44, bytes([1, 1]))
    for bad in (bytes([10]), bytes([10]) + b"A" * 21, bytes([10]) + b"A\x7f", bytes([10]) + b"\x1fA",
                bytes([10]) + "é".encode("latin1")):
        st, _ = rx(54, bad)
        if st != 2:
            fails.append(f"MESSAGE {bad.hex()}: status {st}, not 2")
    if popups:
        for _ in range(3000):
            if counts() != n0:
                break
            c.periods(1)
        n1 = counts()
        want = [v + (k == UN_LAUNCHPAD) for k, v in enumerate(n0)]
        f_note = c.long(FRAMES)
        for _ in range(40):                             # taken by the next UI pass: the box up
            if c.read(lay["lc_msg_up"], 1)[0]:
                break
            c.periods(1)
        up_seen = c.read(lay["lc_msg_up"], 1)[0]
        for _ in range(4500):                           # its 2 s: the box gone
            if not c.read(lay["lc_msg_up"], 1)[0]:
                break
            c.periods(1)
        note_frames = c.long(FRAMES) - f_note
        rep["popup"] = {"before": n0, "after_live_on": n1, "box_up": up_seen, "frames_up": note_frames}
        if n1 != want:
            fails.append(f"LIVE ON: the notes shown {n1}, {want} expected (LAUNCHPAD once)")
        if not up_seen or c.read(lay["lc_msg_up"], 1)[0] or not 2900 <= note_frames <= 3200:
            fails.append(f"LIVE ON: LAUNCHPAD's box: up {up_seen}, gone after {note_frames} frames (2 s expected)")
    # the page settled first (KEYBOARD's title notice, "Folded: ...", goes after a while): two looks 300 periods apart equal
    page = lit()
    for _ in range(20):
        c.periods(300)
        now = lit()
        if now == page:
            break
        page = now
    else:
        fails.append("the page never settled before the message")
    c.panel.screen("lc5_msg_before")
    s0 = state()
    shown0 = c.long(lay["lc_msgs_shown"])
    text = b"LAUNCHPAD SCENE 3"
    st, d = rx(54, bytes([15]) + text)                  # 1.5 s
    if st != 0 or d:
        fails.append(f"MESSAGE: status {st}, data {d.hex()}")
    f0 = c.long(FRAMES)
    c.periods(12)
    during = lit()
    up = c.read(lay["lc_msg_up"], 1)[0]
    new = sorted(during - page)
    box = [(x, y) for x, y in during if 2 <= x <= 125 and 25 <= y <= 41]
    rep["during"] = {"up": up, "lit_new": len(new), "box_lit": len(box)}
    c.panel.screen("lc5_msg_during")
    xs = sorted({x for x, y in during - page if 27 <= y <= 39 and 4 <= x <= 123})
    rep["text_cols"] = [xs[0], xs[-1]] if xs else None
    print(f"  during: up {up}, {len(new)} pixels new, text columns {rep['text_cols']}", flush=True)
    if not up or not new:
        fails.append("MESSAGE: nothing drawn")
    if xs and abs((xs[0] + xs[-1]) - 127) > 3:
        fails.append(f"MESSAGE: the text not centred, columns {xs[0]}..{xs[-1]}")
    # a new message replaces the one showing
    st, _ = rx(54, bytes([0]) + b"NEXT")
    c.periods(12)
    second = lit()
    if second == during:
        fails.append("MESSAGE: the second message did not replace the first")
    c.panel.screen("lc5_msg_second")
    # its time: 1 s (duration 0), then the page back
    for _ in range(4000):
        c.periods(1)
        if not c.read(lay["lc_msg_up"], 1)[0]:
            break
    gone_after = c.long(FRAMES) - f0
    c.periods(20)
    after = lit()
    c.panel.screen("lc5_msg_after")
    rep["after"] = {"frames_to_gone": gone_after, "page_back": after == page, "diff": len(after ^ page)}
    print(f"  after: gone {gone_after} frames after the first, page as before: {after == page} "
          f"({len(after ^ page)} pixels differ)", flush=True)
    if after != page:
        fails.append(f"MESSAGE: the page not restored ({len(after ^ page)} pixels differ)")
    if not 1400 <= gone_after <= 2200:
        fails.append(f"MESSAGE: gone {gone_after} frames after the first message (the second's 1 s expected)")
    # playing: a message changes nothing the sequencer does (its builder calls go on at the same pace)
    from unicorn import UC_HOOK_CODE
    ticks = [0]

    def on_tick(uc_, address, size, user):
        ticks[0] += 1
    c.uc.hook_add(UC_HOOK_CODE, on_tick, begin=L1.TICK_SITE, end=L1.TICK_SITE)
    c.panel.tap(divmod(L1.K_PLAY - 1, 8))
    c.periods(600)
    t0 = ticks[0]
    c.periods(1200)
    quiet = ticks[0] - t0
    rx(44, bytes([0]))
    rx(54, bytes([10]) + b"PLAYING")
    t0 = ticks[0]
    c.periods(1200)
    with_msg = ticks[0] - t0
    playing = c.long(L1.SEQ_PLAYING)
    c.panel.tap(divmod(L1.K_STOP - 1, 8))
    c.periods(1600)
    rep["playing"] = {"builder_calls_1200": quiet, "with_message": with_msg, "playing": playing}
    print(f"  playing: {rep['playing']}", flush=True)
    if playing != 1 or not quiet or abs(with_msg - quiet) > 16:
        fails.append(f"MESSAGE while playing: {rep['playing']}")
    s1 = state()
    if s1 != s0:
        fails.append("MESSAGE: the kit, the pattern or the settings changed")
    shown = c.long(lay["lc_msgs_shown"]) - shown0
    if shown != 3:
        fails.append(f"MESSAGE: {shown} shown, 3 expected")
    if popups and counts() != n1:
        fails.append(f"MESSAGE: a USB note shown with it ({n1} -> {counts()}): nothing changed on the link")
    rep["state"] = [s0, s1]
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl5 msg: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
