"""Live control's stage 7 on the emulator (csrc/livectl/rec.c, live.c; docs/design/live-control/live-control.md "Stage 7"): RECORD, stock's
own live recording, and PLAY's notes recorded by it.

The ColdFire alone on the coupled emulator (as emu_live_ctl.py: the UI, the audio ISR, the sequencer), from the
stock-booted snapshot, track 1 selected, KEYBOARD on, the track's VEL 90. Two runs, compared step by step by the gate:

    (build)   RECORD (58) through lc_rx as the MIDI task calls it: armed while stopped, then [PLAY]; notes from the
              [TRIG] keys on track 1 while live recording, unquantised, then quantised (RECORD 1 while playing);
              RECORD 0 ends it; STOP.
    --stock   the stock image: [RECORD] + [PLAY], the same notes from the [TRIG] keys, [PLAY] alone to end live recording
              (stock's own way out), the same quantise setting, STOP.

The notes come from the same keys in both runs, so the record passes compare RECORD's states only, exactly (a PLAY
request reaches stock's note on / off 0..3 frames later than a key pressed at the same period, measured 2026-11-25, and
a frame can change a recorded length or micro timing: PLAY against the keys is stage 5's exact comparison of the calls;
here PLAY's notes are checked in the build alone, below).

Recorded after each step (both runs, compared by the gate): the record state object's bytes +616..+627 (0x4018b2a4(); GRID
+624, LIVE +625, STEP +626), stock's live test 0x40055dec, the RECORD / PLAY LEDs (stock's LedManager, ids 10 / 11), and
at the end of each record pass a hash of the whole playing pattern (122,478 bytes) and track 1's steps (flags, note
entries: note, velocity, length, micro timing); the KEYBOARD (0x42432a9c) and the TransportView's + 136 (GRID RECORDING
took the KEYBOARD).

Then, both runs (the User, 2026-11-25): playing, GRID RECORDING ([RECORD]) and STEP RECORDING ([RECORD] + [STOP]), each
left by RECORD 1 (build) or stock's [RECORD] + [PLAY]: the same state after (GRID, STEP off, live on, the KEYBOARD
given back), then the pass's notes from the [TRIG] keys and the pattern recorded, equal; stock's note on / off calls
(frame, track, note) recorded in both runs.

The build alone, after that: the User's case: GRID RECORDING, RECORD 1, then PLAY notes on track 1: stock's note on /
off called with them, each recorded on the step the playhead was at with its note and velocity; a change made by stock's keys reads back (RECORD 255 and LIVE STATUS's record byte through
[RECORD] + [PLAY], [PLAY], STOP, [RECORD] = GRID RECORDING stopped: RECORD 1 arms it, GRID off, the KEYBOARD back, the
sequencer left stopped); the record byte's quantise bit
against stock's getter 0x4004875e; PLAY on track 3 (not the active track) while live recording: the note lands on track
3's playing step (what stock's note on does for any track it is given); live control ended with live recording on (LIVE
OFF, the lease, REMOTE CONTROL OFF): stock's state left as it is; a RECORD 1 dropped when live control ends before the
pass; an armed RECORD then a MIDI START (the host's clock) and STOP; refusals (2, 4, 7); cost per call.

Usage (bench): python -u scripts/emu_live_ctl7.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock]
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
L2 = importlib.import_module("emu_live_ctl2")
Paced, SEQ_PATTERN, UI_TRACK, SCRATCH, STRIDE, FRAMES = (L1.Paced, L1.SEQ_PATTERN, L1.UI_TRACK, L1.SCRATCH, L1.STRIDE,
                                                         L1.FRAMES)
usb_setup = L2.setup

REC_OBJ_FN, LIVE_GET, RUNNING, QUANT_GET, QUANT_SET, APP_FN = (0x4018B2A4, 0x40055DEC, 0x400D86C0, 0x4004875E,
                                                               0x40048792, 0x4018AC5A)
NOTE_ON, NOTE_OFF = 0x40121DB2, 0x40121B0A
MIDI_START, MIDI_STOP, RX_TRANSPORT = 0x40120CC2, 0x40120DFE, 0x42432B25
LM_PTR, KB_ON = 0x446488E0, 0x42432A9C
MSV, MSV_CB, MSV_TV, TV_VTABLE, TV_REC, TV_KB_TAKEN = 0x44648980, 0x44648984, 420, 0x401E2CA4, 108, 136
P_SIZE, P_POOL, P_FIRST = 122478, 0x6A50, 0x12A50
T_VEL = 0x480
K_TRK, K_KEYBOARD, K_RECORD, K_PLAY, K_STOP, K_TRIG1 = 16, 18, 19, 20, 21, 25
TRACK, OTHER = 0, 2
VEL = 90
# the notes of each pass: (period after live recording began, [TRIG] key, its note on track 1, held periods, PLAY's velocity
# byte: 90 or 0 = the track's VEL, which is 90: what the keys play)
NOTES = [(150, 33, 60, 60, VEL), (420, 35, 65, 90, 0), (640, 37, 70, 30, VEL)]
PASS_LEN = 900


def tview(c, obj: int) -> int:
    """stock's TransportView as rec.c finds it (MainScreenView + 420, checked), 0 when not found"""
    m, cb = c.long(MSV), c.long(MSV_CB)
    if not m or not cb or not c.long(cb + 4):
        return 0
    tv = c.long(m + MSV_TV)
    return tv if tv and c.long(tv) == TV_VTABLE and c.long(tv + TV_REC) == obj else 0


def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
    m, uc = c.machine, c.uc
    from unicorn import UC_HOOK_CODE
    sent, syms = usb_setup(c, a.stock)
    lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    fails: list[str] = []
    rep: dict = {"stock": a.stock, "fails": fails}
    PI = c.panel.panelin
    # our instructions in rec.c, per function (stock's setters apart): each function's total, its calls and its
    # longest call (a call's count closes at the function's next entry)
    cost: dict = {}
    if not a.stock:
        order = sorted(syms.items(), key=lambda x: x[1])

        def counter(name):
            b = syms[name]
            e = next(v for k, v in order if v > b) - 1
            k = {"total": 0, "calls": 0, "max": 0, "cur": 0}
            cost[name] = k

            def on_ins(uc_, address, size, user):
                k["total"] += 1
                k["cur"] += 1

            def on_entry(uc_, address, size, user):
                k["max"] = max(k["max"], k["cur"])
                k["cur"] = 0
                k["calls"] += 1
            uc.hook_add(UC_HOOK_CODE, on_entry, begin=b, end=b)
            uc.hook_add(UC_HOOK_CODE, on_ins, begin=b, end=e)
        for name in ("lc_rec_poll", "lc_rec_bits", "lc_rec_rx"):
            counter(name)
    # stock's note on / off as they are called (both runs): the frame, track, note; what the pass's keys and PLAY hand on
    calls: list = []
    rep["calls"] = calls
    from unicorn import m68k_const as UK

    def on_note(uc_, address, size, user):
        sp = uc_.reg_read(UK.UC_M68K_REG_A7)
        trk, note = struct.unpack(">II", bytes(uc_.mem_read(sp + 4, 8)))
        calls.append(["on" if address == NOTE_ON else "off", c.long(FRAMES), trk, note & 0xFF])
    uc.hook_add(UC_HOOK_CODE, on_note, begin=NOTE_ON, end=NOTE_ON)
    uc.hook_add(UC_HOOK_CODE, on_note, begin=NOTE_OFF, end=NOTE_OFF)
    m.flush()

    def key(code):
        return divmod(code - 1, 8)

    def buttons(code_list, n=4):
        """the keys of CODE_LIST down (one panel channel), the others of it up"""
        ch = key(code_list[0])[0] if code_list else key(K_RECORD)[0]
        mask = 0
        for code in code_list:
            assert key(code)[0] == ch
            mask |= 1 << key(code)[1]
        m.pc = PI.buttons(m.m, c.panel.profile, ch, mask)
        c.periods(n)

    def tap(code):
        buttons([code])
        m.pc = PI.buttons(m.m, c.panel.profile, key(code)[0], 0)
        c.periods(4)

    def rec_play():
        """stock's [RECORD] + [PLAY]: RECORD down, PLAY tapped with it held, both up (one channel)"""
        buttons([K_RECORD])
        buttons([K_RECORD, K_PLAY])
        buttons([K_RECORD])
        m.pc = PI.buttons(m.m, c.panel.profile, key(K_RECORD)[0], 0)
        c.periods(4)

    def rx(cmd, args: bytes):
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, r)
        return out[3], out[4:]

    def leds():
        """the RECORD and PLAY LEDs once a refresh has finished (a refresh clears every LED first); always 20 periods,
        so both runs stay on the same period count"""
        lm = c.long(LM_PTR)
        got = [(c.long(lm + 40 + 4 * i), c.long(lm + 256 + 4 * i)) for i in (10, 11)]
        used = 0
        while used < 20 and not all(v != (0, 0) for v in got):
            c.periods(2)
            used += 2
            got = [(c.long(lm + 40 + 4 * i), c.long(lm + 256 + 4 * i)) for i in (10, 11)]
        c.periods(20 - used)
        return got

    c.periods(8)
    obj = c.call(REC_OBJ_FN)[0] & 0xFFFFFFFF
    app = c.call(APP_FN)[0] & 0xFFFFFFFF
    pat = c.long(SEQ_PATTERN)

    tv = tview(c, obj)
    rep["tview"] = tv
    if not tv:
        fails.append("stock's TransportView not found from MainScreenView + 420")

    def state(label):
        s = {"what": label, "obj": c.read(obj + 616, 12).hex(), "live": c.call(LIVE_GET, obj)[0] & 0xFF,
             "running": c.call(RUNNING)[0] & 0xFFFFFFFF, "leds": leds(), "keyboard": c.read(KB_ON, 1)[0],
             "kb_taken": c.read(tv + TV_KB_TAKEN, 1)[0] if tv else None}
        print(f"  {label}: {s}", flush=True)
        return s

    def track_steps(t):
        out = []
        for s in range(16):
            fl = struct.unpack(">H", c.read(pat + STRIDE * t + 2 * s, 2))[0]
            idx = struct.unpack(">h", c.read(pat + P_FIRST + 256 * t + 2 * s, 2))[0]
            out.append([s, fl, c.read(pat + P_POOL + 6 * idx, 6).hex() if 0 <= idx < 8192 else None])
        return out

    lease = {"at": c.long(FRAMES)}

    def keep_lease():
        if not a.stock and c.long(FRAMES) - lease["at"] > 6000:
            rx(44, bytes([0]))
            lease["at"] = c.long(FRAMES)

    def run(n):
        for _ in range(n // 50):
            c.periods(50)
            keep_lease()
        c.periods(n % 50)
        keep_lease()

    def play_notes(use_play=False):
        """the pass's notes: stock's [TRIG] keys (KEYBOARD mode), both runs; USE_PLAY: PLAY (53) instead (the build)"""
        t = 0
        for at, k, note, dur, vb in NOTES:
            run(at - t)
            if not use_play:
                m.pc = PI.press(m.m, c.panel.profile, *key(k))
            else:
                st, d = rx(53, bytes([TRACK, 1, note, vb]))
                if st != 0:
                    fails.append(f"PLAY {note}: status {st}")
            c.periods(1)
            run(dur - 1)
            if not use_play:
                m.pc = PI.release(m.m, c.panel.profile, *key(k))
            else:
                rx(53, bytes([TRACK, 0, note, 0]))
            c.periods(1)
            t = at + dur
        run(PASS_LEN - t)

    # the setup, both runs: track 1 active (stock's select), KEYBOARD on, the track's VEL 90
    c.call(L2.TRACK_SELECT, TRACK)
    c.periods(4)
    if not c.read(KB_ON, 1)[0]:
        tap(K_KEYBOARD)
    c.poke(pat + STRIDE * TRACK + T_VEL, bytes([VEL]))
    c.periods(4)
    rep["setup"] = {"track": c.read(UI_TRACK, 1)[0], "keyboard": c.read(KB_ON, 1)[0], "obj": obj}
    if rep["setup"]["track"] != TRACK or not rep["setup"]["keyboard"]:
        fails.append(f"setup: {rep['setup']}")
    steps = [state("start")]

    if not a.stock:
        for args, want, what in ((bytes([1]), 4, "RECORD 1 before LIVE ON"), (bytes([255]), 4, "RECORD 255 before LIVE ON")):
            st, _ = rx(58, args)
            if st != want:
                fails.append(f"{what}: status {st}, not {want}")
        st, d = rx(44, bytes([1, 1]))
        lease["at"] = c.long(FRAMES)
        if st != 0 or d[0] != 16 or len(d) != 131 or d[72] != 0:
            fails.append(f"LIVE ON: status {st}, protocol {d[:1].hex()} (16 expected), {len(d)} bytes (131 expected), "
                         f"record byte {d[72:73].hex()} (0 expected)")
        for bad in (b"", bytes([2]), bytes([254])):
            st, _ = rx(58, bad)
            if st != 2:
                fails.append(f"RECORD {bad.hex()}: status {st}, not 2")
        st, d = rx(58, bytes([255]))
        if st != 0 or d != bytes([0]):
            fails.append(f"RECORD 255 at the start: status {st}, {d.hex()}")
        st, d = rx(58, bytes([1]))                      # armed while stopped
        if st != 0 or d != bytes([1]):
            fails.append(f"RECORD 1: status {st}, {d.hex()}")
        c.periods(6)
        arm = state("RECORD 1, stopped (armed)")
        st, d = rx(44, bytes([0]))
        rep["armed"] = {"obj": arm["obj"], "status_byte": d[72] if st == 0 and len(d) == 131 else None}
        if c.read(obj + 625, 1)[0] != 1 or rep["armed"]["status_byte"] != 1 or arm["live"] != 0:
            fails.append(f"armed while stopped: {rep['armed']}, live test {arm['live']} (stock's +625 1, record byte 1, "
                         f"live test 0 expected)")
    else:
        c.periods(26)                                   # the build's arming above: the same periods, stopped
    passes = []
    for quant in (0, 1):
        c0 = len(calls)
        c.call(QUANT_SET, app + 48, quant)             # stock's own setter, both runs
        c.periods(4)
        # 16 periods in both runs (stock's gesture's length): [RECORD] down 4, [PLAY] down with it 4, [PLAY] up 4, both up 4
        if a.stock:
            rec_play()                                  # [RECORD] + [PLAY]: live on (and the sequencer starts, pass 0)
        elif quant == 0:
            c.periods(4)
            tap(K_PLAY)                                 # armed: stock's [PLAY] starts it in live recording (pressed
            c.periods(4)                                # at the same period as stock's, with RECORD held)
        else:
            st, d = rx(58, bytes([1]))
            if st != 0 or d != bytes([1]):
                fails.append(f"RECORD 1 while playing: status {st}, {d.hex()}")
            c.periods(16)
        c.periods(6)
        steps.append(state(f"pass {quant}: live recording on"))
        if not a.stock:
            st, d = rx(44, bytes([0]))
            qb = (d[72] >> 2) & 1 if st == 0 and len(d) == 131 else None
            stock_q = c.call(QUANT_GET, app + 48)[0] & 0xFF
            if d[72] & 3 != 3 or qb != stock_q or stock_q != quant:
                fails.append(f"pass {quant}: record byte {d[72]:#04x} (armed + recording, quantise {stock_q} by stock's getter)")
        play_notes()
        if a.stock:
            tap(K_PLAY)                                 # stock's way out of live recording: [PLAY] while live (8 periods)
        else:
            st, d = rx(58, bytes([0]))
            if st != 0 or d != bytes([0]):
                fails.append(f"RECORD 0: status {st}, {d.hex()}")
            c.periods(8)
        c.periods(6)
        steps.append(state(f"pass {quant}: live recording off"))
        passes.append({"quant": quant, "pattern": h(c.read(pat, P_SIZE)), "track1": track_steps(TRACK),
                       "calls": calls[c0:]})
        print(f"  pass {quant}: pattern {passes[-1]['pattern']}, track 1 "
              f"{[x for x in passes[-1]['track1'] if x[2] is not None]}", flush=True)
    tap(K_STOP)
    c.periods(30)
    steps.append(state("STOP"))
    rep["steps"] = steps
    rep["passes"] = passes
    rep["final"] = h(c.read(pat, P_SIZE))
    # the User, 2026-11-25: RECORD 1 from GRID and from STEP RECORDING (playing) leaves the unit as stock's [RECORD] +
    # [PLAY] does (the record state, the KEYBOARD GRID RECORDING took given back, the LEDs), and PLAY's notes then
    # record as the keys' do; both runs, compared by the gate
    rep["modes"] = []
    for mode in ("grid", "step"):
        c0 = len(calls)
        c.call(QUANT_SET, app + 48, 0)
        tap(K_PLAY)                                     # [PLAY]: the sequencer starts (not live)
        run(10)
        if mode == "grid":
            tap(K_RECORD)                               # [RECORD]: GRID RECORDING (the KEYBOARD taken)
        else:
            buttons([K_RECORD])                         # [RECORD] + [STOP]: STEP RECORDING
            buttons([K_RECORD, K_STOP])
            buttons([K_RECORD])
            m.pc = PI.buttons(m.m, c.panel.profile, key(K_RECORD)[0], 0)
            c.periods(4)
        keep_lease()
        c.periods(6)
        on = state(f"{mode}: on")
        if a.stock:
            rec_play()                                  # 16 periods
        else:
            st, d = rx(58, bytes([1]))
            if st != 0 or d != bytes([1]):
                fails.append(f"RECORD 1 in {mode.upper()} RECORDING: status {st}, {d.hex()} (0, 01 expected)")
            c.periods(16)
        c.periods(6)
        rec = state(f"{mode}: RECORD 1 / [RECORD] + [PLAY]")
        if not a.stock and (rec["obj"][16:22] != "000100" or rec["live"] != 1
                            or (mode == "grid" and (rec["keyboard"] != 1 or rec["kb_taken"] != 0))):
            fails.append(f"RECORD 1 in {mode.upper()} RECORDING: {rec} (GRID / STEP off, live on, the KEYBOARD back "
                         f"expected)")
        kb = 0
        if not c.read(KB_ON, 1)[0]:                     # STEP RECORDING took the KEYBOARD for good (as the key leaves
            tap(K_KEYBOARD)                             # it): [KEYBOARD], both runs, for the keys' notes
            kb = 1
        play_notes()
        if a.stock:
            tap(K_PLAY)
        else:
            rx(58, bytes([0]))
            c.periods(8)
        c.periods(6)
        off = state(f"{mode}: live recording off")
        rep["modes"].append({"mode": mode, "steps": [on, rec, off], "keyboard_tapped": kb,
                             "pattern": h(c.read(pat, P_SIZE)), "track1": track_steps(TRACK),
                             "calls": calls[c0:]})
        print(f"  {mode}: pattern {rep['modes'][-1]['pattern']}, track 1 "
              f"{[x for x in rep['modes'][-1]['track1'] if x[2] is not None]}", flush=True)
        tap(K_STOP)
        c.periods(30)
        keep_lease()
    if not a.stock:
        # the User's case (2026-11-25): GRID RECORDING on, RECORD 1, then the Launchpad's pads: PLAY's notes on track 1
        # sound (stock's note on called with them, stage 5's path) and are recorded live (each on the step the playhead
        # was at, with its note and velocity)
        c.call(QUANT_SET, app + 48, 0)
        tap(K_PLAY)
        run(10)
        tap(K_RECORD)
        c.periods(6)
        g_on = state("PLAY after GRID: GRID on")
        rx(58, bytes([1]))
        c.periods(22)
        g_rec = state("PLAY after GRID: RECORD 1")
        before = track_steps(TRACK)
        c0 = len(calls)
        at_steps = []
        for note, gap in ((62, 100), (67, 460), (72, 460)):   # two steps apart (a step ~245 frames here, measured: one entry
                                                                # a step, a later note on the same step replaces it)
            run(gap)
            s0 = c.read(L1.SEQ_STEP + TRACK, 1)[0]
            st, _ = rx(53, bytes([TRACK, 1, note, 100]))
            c.periods(2)
            at_steps.append([note, st, s0, c.read(L1.SEQ_STEP + TRACK, 1)[0]])
            run(40)
            rx(53, bytes([TRACK, 0, note, 0]))
            c.periods(2)
        run(60)
        rx(58, bytes([0]))
        c.periods(8)
        after = track_steps(TRACK)
        pcalls = calls[c0:]
        rep["play_after_grid"] = {"states": [g_on, g_rec], "notes": at_steps, "calls": pcalls,
                                  "changed": [x for x, y in zip(after, before) if x != y]}
        print(f"  PLAY after GRID: {rep['play_after_grid']}", flush=True)
        if g_on["obj"][16:18] != "01" or g_rec["obj"][16:22] != "000100" or g_rec["keyboard"] != 1:
            fails.append(f"PLAY after GRID: states {g_on}, {g_rec}")
        if [x[0::2] + x[3:] for x in pcalls] != [[k, TRACK, n] for n in (62, 67, 72) for k in ("on", "off")]:
            fails.append(f"PLAY after GRID: stock's note on / off calls {pcalls}")
        for note, st, s0, s1 in at_steps:
            near = {(s0 - 1) % 16, s0 % 16, (s1 - 1) % 16, s1 % 16}
            hit = [x for x in after if x[2] and x[0] in near and x[1] & 1 and x[2][4:8] == f"{note:02x}{100:02x}"]
            if st != 0 or len(hit) != 1:
                fails.append(f"PLAY after GRID: note {note} (status {st}, step counter {s0}..{s1}) recorded {hit}")
        tap(K_STOP)
        c.periods(30)
        build_only(a, c, rx, lay, obj, app, pat, state, tap, rec_play, keep_lease, lease, run, track_steps, fails, rep)
        rep["cost"] = cost
        print(f"  cost: {cost}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl7{' --stock' if a.stock else ''}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


def build_only(a, c, rx, lay, obj, app, pat, state, tap, rec_play, keep_lease, lease, run, track_steps, fails, rep):
    """the reads back, PLAY on another track, the ends of live control, refusals (the build alone)"""
    def rec_read():
        st, d = rx(58, bytes([255]))
        st2, s = rx(44, bytes([0]))
        return (d[0] if st == 0 and d else None), (s[72] if st2 == 0 and len(s) == 131 else None)
    back = []

    def expect(label, want_on, want_bits):
        """WANT None: measured and reported only (stock decides, nothing of ours is involved)"""
        got = rec_read()
        back.append([label, *got])
        if want_on is not None and got != (want_on, want_bits):
            fails.append(f"read back {label}: RECORD {got[0]}, record byte {got[1]} ({want_on}, {want_bits} expected)")
    c.call(QUANT_SET, app + 48, 0)
    c.periods(4)
    expect("stopped", 0, 0)
    rec_play()
    c.periods(6)
    expect("stock's [RECORD] + [PLAY]", 1, 3)
    tap(K_PLAY)
    c.periods(6)
    expect("stock's [PLAY] while live", 0, 0)
    rx(58, bytes([1]))
    c.periods(6)
    expect("RECORD 1 while playing", 1, 3)
    c.call(QUANT_SET, app + 48, 1)
    c.periods(4)
    expect("quantise on (stock's setter)", 1, 7)
    c.call(QUANT_SET, app + 48, 0)
    c.periods(4)
    # PLAY on track 3 (not the active track) while live recording: stock's note on records it on track 3
    before = track_steps(OTHER)
    step_at = c.read(L1.SEQ_STEP + OTHER, 1)[0]
    rx(53, bytes([OTHER, 1, 67, VEL]))
    c.periods(2)
    step_at2 = c.read(L1.SEQ_STEP + OTHER, 1)[0]
    run(40)
    rx(53, bytes([OTHER, 0, 67, 0]))
    run(10)
    after = track_steps(OTHER)
    new = [x for x, y in zip(after, before) if x != y]
    rep["other_track"] = {"steps_at_note": [step_at, step_at2], "changed": new}
    print(f"  PLAY on track 3 while live recording: track 3 steps changed {new} (its step {step_at}..{step_at2})", flush=True)
    # the step counter (0x42c5b964 + track) holds the NEXT step [M]: a note lands on the step before it with a late micro
    # timing, or on it with an early one (stock's own rounding; track 1's notes above: step 1 with micro -10 at counter 1)
    near = {(step_at - 1) % 16, step_at % 16, (step_at2 - 1) % 16, step_at2 % 16}
    if len(new) != 1 or new[0][0] not in near or not new[0][1] & 1 or not new[0][2] \
            or new[0][2][4:8] != f"{67:02x}{VEL:02x}":
        fails.append(f"PLAY on track 3 while live recording: {rep['other_track']}")
    tap(K_STOP)
    c.periods(30)
    expect("stock's STOP (it clears live recording)", 0, 0)
    rx(58, bytes([1]))
    c.periods(6)
    expect("RECORD 1 stopped (armed)", 1, 1)
    tap(K_STOP)
    c.periods(10)
    expect("armed, stock's STOP while stopped", None, None)
    rx(58, bytes([0]))
    c.periods(6)
    # GRID RECORDING ([RECORD]), stopped: RECORD 0 accepted (live is off: nothing changes); RECORD 1 arms (GRID off,
    # the KEYBOARD back, the sequencer left stopped)
    tap(K_RECORD)
    c.periods(10)
    expect("stock's [RECORD] (GRID RECORDING)", 0, 8)
    st, d = rx(58, bytes([0]))
    c.periods(6)
    if st != 0 or c.read(obj + 624, 1)[0] != 1:
        fails.append(f"RECORD 0 in GRID RECORDING: status {st}, grid {c.read(obj + 624, 1)[0]} (left on)")
    st, d = rx(58, bytes([1]))
    c.periods(6)
    if st != 0 or c.read(obj + 624, 1)[0] != 0 or c.read(KB_ON, 1)[0] != 1 or c.call(RUNNING)[0] & 0xFFFFFFFF:
        fails.append(f"RECORD 1 in GRID RECORDING, stopped: status {st}, grid {c.read(obj + 624, 1)[0]}, KEYBOARD "
                     f"{c.read(KB_ON, 1)[0]}, running {c.call(RUNNING)[0] & 0xFFFFFFFF} (0, 0, 1, 0 expected)")
    expect("RECORD 1 in GRID RECORDING, stopped (armed)", 1, 1)
    rx(58, bytes([0]))
    c.periods(6)
    expect("RECORD 0", 0, 0)
    rep["read_back"] = back
    # live control ends with live recording on: stock's state left as it is
    ends = []
    for how in ("liveoff", "lease", "remote", "usb"):
        rx(44, bytes([1, 1]))
        lease["at"] = c.long(L1.FRAMES)
        if not c.call(RUNNING)[0] & 0xFFFFFFFF == 1:
            tap(K_PLAY)
            c.periods(10)
        rx(58, bytes([1]))
        c.periods(6)
        if how == "liveoff":
            rx(44, bytes([2]))
        elif how == "lease":
            c.put32(lay["lc_at"], c.long(L1.FRAMES) - 15001)
        elif how == "remote":
            c.poke(lay["set_remote"], bytes([0]))
        else:                                           # (2026-12-01: not configured; see emu_live_ctl5.py)
            L2.USB_FAKE[L1.USB_STATE] = 0
            L2.USB_FAKE[L1.USB_HW] = 0
        c.periods(8)
        on = c.read(obj + 625, 1)[0]
        live = c.call(LIVE_GET, obj)[0] & 0xFF
        ends.append([how, on, live])
        if how == "remote":
            st, _ = rx(58, bytes([255]))
            if st != 7:
                fails.append(f"RECORD with REMOTE CONTROL OFF: status {st}, not 7")
            c.poke(lay["set_remote"], bytes([1]))
        if how == "usb":
            L2.USB_FAKE[L1.USB_STATE] = 1
            L2.USB_FAKE[L1.USB_HW] = 1
        if (on, live) != (1, 1):
            fails.append(f"live control ended by {how}: stock's live recording {on} / test {live} (left on expected)")
        rx(44, bytes([1, 1]))
        lease["at"] = c.long(L1.FRAMES)
        rx(58, bytes([0]))
        c.periods(6)
    rep["ends"] = ends
    print(f"  ends (how, +625, live test): {ends}", flush=True)
    # a RECORD 1 still waiting when live control ends: dropped, nothing changed
    rx(58, bytes([1]))
    rx(44, bytes([2]))
    c.periods(6)
    if c.read(obj + 625, 1)[0] != 0:
        fails.append("RECORD 1 waiting at LIVE OFF: applied (dropped expected)")
    st, _ = rx(58, bytes([0]))
    if st != 4:
        fails.append(f"RECORD after LIVE OFF: status {st}, not 4")
    rx(44, bytes([1, 1]))
    lease["at"] = c.long(L1.FRAMES)
    # armed, then the host's MIDI START (as jank clocks the DN2), then a MIDI STOP
    tap(K_STOP)
    c.periods(20)
    rx(58, bytes([1]))
    c.periods(6)
    c.poke(RX_TRANSPORT, struct.pack(">I", 1))
    c.call(MIDI_START, 0, 0, 1)
    c.periods(40)
    started = [c.read(obj + 625, 1)[0], c.call(LIVE_GET, obj)[0] & 0xFF, rec_read()]
    c.call(MIDI_STOP, 0, 0, 1)
    c.periods(40)
    stopped = [c.read(obj + 625, 1)[0], c.call(LIVE_GET, obj)[0] & 0xFF, rec_read()]
    rep["midi"] = {"start": started, "stop": stopped}
    print(f"  armed + MIDI START: +625 / live test / (RECORD, byte) {started}; MIDI STOP: {stopped}", flush=True)
    # (stock's own behaviour with the host's clock: measured and reported, not a verdict on our code)


if __name__ == "__main__":
    raise SystemExit(main())
