"""Live control's stage 1 on the emulator (csrc/livectl, docs/design/live-control/live-control.md): the note push, LIVE, MIXER, STEPS.

The ColdFire alone on the coupled emulator (emu_coupled.Coupled, dsp=False: the UI, the audio ISR and the sequencer's
timer ISR at the tempo's rate, as emu_jump_coupled.py runs them). A pattern of known trigs is written straight into the
playing pattern (track 1: four notes, one of them a three-note chord; track 3: two trigs with no note entry, which play
the track's NOTE / VEL / LEN), then PLAY. Every SysEx the firmware hands to stock's sender (0x401236d2) is captured
there (the sender itself is not run: there is no USB host here). Since protocol 16 (2026-12-03, csrc/livectl/rt.c) the
pushes leave from stock's MIDI-out task, in the pass after the audio ISR that releases the notes (one step after the
tick builds them): the emulator runs that task by itself in the UI slice (emulib/mout.py observes its passes, for the
cost's context), and a built record's notes are expected only once the audio ISR has released it (a record still
queued at STOP never plays).

    --push on   LIVE ON (44/1) through lc_rx as the MIDI task would call it; the pushes must be exactly the
                expected notes, in the sequencer's order, each step once, every loop; STEPS and MIXER read back what
                was written. The lease is kept by a LIVE STATUS every 4 s of audio.
    --push off  nothing asked: no message may be sent at all (a unit without a host behaves as stock).
    --stock     the stock image (nothing installed; implies --push off): the control for the sequencer's own work.

Every run writes the sequencer's own results (each builder call's track, step, record and first note entry, read at
the two trigger sites) and a hash of the ColdFire's frame per period to --json, so runs can be compared: the
sequencer's work and the frame must be identical with the push on, off and on stock.

Usage (bench): python -u scripts/emu_live_ctl.py --build X.syx --stock-image STOCK.syx --snapshot S --push on
              [--steps 16] [--loops 2] [--speed 4] [--json OUT]"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_jump as J                                    # noqa: E402
from emu_coupled import CF_FRAME, Coupled               # noqa: E402

SEQ_PATTERN, SEQ_PLAYING, SEQ_STEP = 0x42C5B9A0, 0x42C5B918, 0x42C5B964
SEQ_STARTED = 0x42C5B994                                # (0x42c5b994 | 0x42c5b918) == 1: stock's own test that it plays
KIT_PTR, MUTE, SOLO, UI_TRACK = 0x800052A0, 0x80005218, 0x8000521C, 0x42432A6C
SYSEX_SEND = 0x401236D2
TICK_SITE, START_SITE = 0x400DA0B8, 0x400D9236          # right after the builders return (hooks.S)
REL_SITE = 0x40026186                                   # the audio ISR's per-record dispatch: a0 the record it releases
USB_STATE, USB_HW, SX_ON, USB_QUEUED, USB_WOFF = 0x4058F220, 0xFC0B01C4, 0x446488D0, 0x4058F224, 0x4058F228
FRAMES = 0x4058F8D4
STRIDE, P_POOL, P_FIRST, P_NEXT, P_LEN, P_MODE = 1701, 0x6A50, 0x12A50, 0x13A50, 0x1DD54, 0x1DD59
T_LEN, T_VEL, T_LENGTH, T_NOTE = 0x48C, 0x480, 0x481, 0x485
K_PLAY, K_STOP = 20, 21
SCRATCH = 0x46A1E000                                    # below the harness stack (emu_coupled STACK_TOP 0x46a20000)

# the test pattern: track -> {step: [(note, vel, len), ...]} (an empty list: the trig has no note entry)
PLAN = {0: {0: [(60, 100, 10)], 4: [(62, 90, 20)], 8: [(64, 80, 30), (67, 81, 31), (71, 82, 32)], 12: [(65, 70, 40)]},
        2: {2: [], 10: []}}
DEFAULTS = {2: (48, 110, 6)}                            # track 3's NOTE, VEL, LEN (its +0x485, +0x480, +0x481)
POOL_TOP = 8191                                         # note entries taken from the top of the pool down


def unpack7(b: bytes) -> bytes:
    out, i = bytearray(), 0
    while i < len(b):
        top = b[i]
        i += 1
        for k in range(7):
            if i >= len(b):
                break
            out.append(b[i] | (0x80 if top & (0x40 >> k) else 0))
            i += 1
    return bytes(out)


def pack7(b: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(b), 7):
        g = b[i:i + 7]
        out.append(sum(0x40 >> k for k, x in enumerate(g) if x & 0x80))
        out += bytes(x & 0x7F for x in g)
    return bytes(out)


class Paced(Coupled):
    """the sequencer entered SPEED times as often as the tempo says (the notes come sooner; nothing else changes)"""

    speed = 1
    in_isr = False
    mout = None                                         # emulib.mout.MidiOut: the MIDI-out task's passes, observed

    def _seq_tick(self):
        self.in_isr = True
        try:
            for _ in range(self.speed):
                super()._seq_tick()
        finally:
            self.in_isr = False


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--push", choices=("on", "off"), default="on")
    p.add_argument("--stock", action="store_true")
    p.add_argument("--steps", type=int, default=16)
    p.add_argument("--loops", type=int, default=2, help="pattern loops to play after the first pushed note")
    p.add_argument("--speed", type=int, default=1, help="sequencer entries a tempo tick (over 1 the node pool runs dry: no notes)")
    p.add_argument("--max-periods", type=int, default=20000)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    if a.stock:
        a.push = "off"
    c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
    c.speed = a.speed
    m, uc = c.machine, c.uc
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    from emulib.mout import MidiOut
    c.mout = MidiOut(c)

    # the +Drive, as emu_jump_coupled.py serves it
    disk: dict[int, bytes] = {}

    def blk(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        sector, n, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        if address == J.BLK_READ:
            uc.mem_write(buf, b"".join(disk.get(sector + k, bytes(512)) for k in range(n // 512)))
        else:
            data = bytes(uc.mem_read(buf, n))
            for k in range(n // 512):
                disk[sector + k] = data[512 * k:512 * k + 512]
    for va in (J.BLK_READ, J.BLK_WRITE):
        m.write(va, bytes.fromhex("70004e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    m.write(J.BLK_READY, struct.pack(">I", 1))
    m.write(J.BLK_SECTORS, struct.pack(">I", 0x3A00000))
    # the USB sender: every message captured, none sent (no host here); USB "up" with an empty ring
    sent: list[bytes] = []

    def on_send(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        buf, n, _abort, port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        sent.append(bytes(uc.mem_read(buf, n)) + bytes([port]))
    m.write(SYSEX_SEND, bytes.fromhex("70004e75"))
    uc.hook_add(UC_HOOK_CODE, on_send, begin=SYSEX_SEND, end=SYSEX_SEND)
    # USB "up" with an empty ring for OUR reads only (lc_poll's usb_up / usb_room): stock's own code keeps the
    # snapshot's state (no USB here). Faked for everyone, stock's clock and transport senders filled a ring
    # nothing drains and spun forever (the UI and the sequencer's ISR stopped)
    from unicorn import UC_HOOK_MEM_READ, UcError
    usb_fake = {USB_STATE: 1, USB_HW: 1, SX_ON: 1, USB_QUEUED: 0, USB_WOFF: 0}
    usb_orig = {}
    for va in usb_fake:
        try:
            usb_orig[va] = bytes(uc.mem_read(va, 4))
        except UcError:
            m.write(va, bytes(4))
            usb_orig[va] = bytes(4)
    ours_lo_hi = [0, 0]

    def on_usb_read(uc_, access, address, size, value, user):
        va = address & ~3
        if va not in usb_fake:
            return
        pc = uc_.reg_read(K.UC_M68K_REG_PC)
        mine = ours_lo_hi[0] <= pc < ours_lo_hi[1]
        uc_.mem_write(va, struct.pack(">I", usb_fake[va]) if mine else usb_orig[va])
    for va in usb_fake:
        uc.hook_add(UC_HOOK_MEM_READ, on_usb_read, begin=va, end=va + 3)
    # the sequencer's own results at the two trigger sites (stock code there on --stock, our jmp otherwise:
    # the hook runs before either, d0 the builder's record)
    seq_log: list[list[int]] = []
    period_no = [0]
    # each builder call's record (seq_log's index -> d0), and which of them the audio ISR released (0x40026186, a0)
    # while the sequencer runs (stock's own test 0x400d86c0). A record is pooled, so a release belongs to the last tick
    # build of that address not yet released. A record still queued at STOP is released after the next PLAY, at its own
    # time (measured 2026-12-03: the first STOP's step-9 chord, 277 periods after the second PLAY), and pushed then
    built: list[int] = []
    pend: dict[int, int] = {}
    released: dict[int, int] = {}                       # build -> its release's index in rel_log
    rel_at_build: list[int] = []                        # each build: how many releases before it
    rel_log: list[list[int]] = []                       # [period, record, the build it belongs to or -1, running]

    def on_rel(uc_, address, size, user):
        a0 = uc_.reg_read(K.UC_M68K_REG_A0) & 0xFFFFFFFF
        if not a0:
            return
        i = pend.pop(a0, -1)
        playing, started = struct.unpack(">II", bytes(uc_.mem_read(SEQ_PLAYING, 4)) + bytes(uc_.mem_read(SEQ_STARTED, 4)))
        run = int((playing | started) == 1)
        rel_log.append([period_no[0], a0, i, run])
        if i >= 0 and run:
            released[i] = len(rel_log) - 1
    uc.hook_add(UC_HOOK_CODE, on_rel, begin=REL_SITE, end=REL_SITE)

    def on_site(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        trk, pat, kit, step = struct.unpack(">4I", bytes(uc.mem_read(sp, 16)))
        d0 = uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFFFFFF
        first = struct.unpack(">i", bytes(uc.mem_read(d0 + 32, 4)))[0] if d0 else None
        seq_log.append([period_no[0], int(address == START_SITE), trk, step & 0xFF, int(d0 != 0), first])
        built.append(d0)
        rel_at_build.append(len(rel_log))
        if d0 and address == TICK_SITE:
            pend[d0] = len(seq_log) - 1
    for va in (TICK_SITE, START_SITE):
        uc.hook_add(UC_HOOK_CODE, on_site, begin=va, end=va)
    # the ColdFire instructions our code runs (live.o and hooks.S, by its symbols): in the sequencer's ISR, in the
    # UI pass (lc_poll), in the requests
    cost = {"isr": 0, "isr_entry_max": 0, "ui": 0, "ui_pass_max": 0, "rx": 0, "isr_entries": 0, "mout": 0}
    cur = {"entry": 0, "pass": 0}
    in_rx = [False]
    if not a.stock:
        syms = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
        order = sorted(syms.items(), key=lambda x: x[1])
        lo = syms["put_note"]
        hi = next(v for k, v in order if v > syms["lc_start"])
        ours_lo_hi[:] = [lo, hi]

        def on_ours(uc_, address, size, user):
            if in_rx[0]:
                cost["rx"] += 1
            elif c.mout is not None and c.mout.current >= 0:
                cost["mout"] += 1
            elif c.in_isr:
                cost["isr"] += 1
                cur["entry"] += 1
            else:
                cost["ui"] += 1
                cur["pass"] += 1
        uc.hook_add(UC_HOOK_CODE, on_ours, begin=lo, end=hi - 1)

        def on_isr_entry(uc_, address, size, user):
            cost["isr_entry_max"] = max(cost["isr_entry_max"], cur["entry"])
            cur["entry"] = 0
            cost["isr_entries"] += 1
        uc.hook_add(UC_HOOK_CODE, on_isr_entry, begin=0x400D99DE, end=0x400D99DE)

        def on_poll(uc_, address, size, user):
            cost["ui_pass_max"] = max(cost["ui_pass_max"], cur["pass"])
            cur["pass"] = 0
        uc.hook_add(UC_HOOK_CODE, on_poll, begin=syms["lc_poll"], end=syms["lc_poll"])
    m.flush()

    P = c.panel.panelin

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        c.periods(n)

    def tap(code):
        held(code, True)
        held(code, False)

    def rx(cmd, args: bytes):
        """lc_rx(CMD, ...) as link.c smp_rx calls it -> (status, data)"""
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        in_rx[0] = True
        try:
            r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        finally:
            in_rx[0] = False
        out = c.read(rp, r)
        return out[3], out[4:]

    c.periods(8)
    pat = c.long(SEQ_PATTERN)
    kit = c.long(KIT_PTR)
    midi_mask = struct.unpack(">h", c.read(kit + 0x5CDA, 2))[0] & 0xFFFF
    # a note trig's flag word, as stock writes it (measured by the slides gate, docs/design/modulation/slides.md: 0x0381)
    flags = 0x0381
    tmpl = bytes(6)
    print(f"  pattern {pat:#x}, kit {kit:#x}, MIDI tracks mask {midi_mask:#06x}", flush=True)
    # the plan written into the pattern (pattern and tracks STEPS long)
    c.poke(pat + P_LEN, struct.pack(">h", a.steps))
    for t in range(16):
        c.poke(pat + STRIDE * t + T_LEN, struct.pack(">h", a.steps))
    nxt = POOL_TOP
    for t in range(16):                                 # every other trig of the project's pattern cleared
        steps = PLAN.get(t, {})
        c.poke(pat + STRIDE * t, b"".join(struct.pack(">H", flags if s in steps else 0) for s in range(128)))
        c.poke(pat + P_FIRST + 256 * t, struct.pack(">h", -1) * 128)
    for t, steps in PLAN.items():
        for s, notes in steps.items():
            prev = None
            for note, vel, ln in notes:
                c.poke(pat + P_POOL + 6 * nxt, tmpl[:2] + bytes([note, vel, ln, 0]))
                c.poke(pat + P_NEXT + 2 * nxt, struct.pack(">h", -1))
                if prev is None:
                    c.poke(pat + P_FIRST + 256 * t + 2 * s, struct.pack(">h", nxt))
                else:
                    c.poke(pat + P_NEXT + 2 * prev, struct.pack(">h", nxt))
                prev = nxt
                nxt -= 1
    for t, (note, vel, ln) in DEFAULTS.items():
        c.poke(pat + STRIDE * t + T_NOTE, bytes([note]))
        c.poke(pat + STRIDE * t + T_VEL, bytes([vel]))
        c.poke(pat + STRIDE * t + T_LENGTH, bytes([ln]))
    rep = {"build": a.stock_image if a.stock else a.build, "push": a.push, "stock": a.stock, "flags": flags,
           "midi_mask": midi_mask, "fails": []}
    fails = rep["fails"]

    def expect(t, s):
        """the notes track T's step S must push: [(note, vel, len, chord, default)]"""
        notes = PLAN[t][s]
        if not notes:
            n, v, ln = DEFAULTS[t]
            return [(n, v, ln, 0, 1)]
        return [(n, v, ln, int(k > 0), 0) for k, (n, v, ln) in enumerate(notes)]

    if not a.stock:
        # STEPS and MIXER read back while stopped
        st, d = rx(46, bytes([0, 0]))
        rep["steps_t1"] = d.hex()
        if st != 0 or len(d) != 8 + 16 * 6 + 3:  # + mask 104, loop start 105, loop length 106 (loop v2)
            fails.append(f"STEPS track 1: status {st}, {len(d)} bytes")
        else:
            trk, page, pages, ln, now, playing, act, pidx = d[:8]
            print(f"  STEPS track 1: page {page}/{pages}, length {ln}, step {now}, playing {playing}, active {act}, "
                  f"pattern {pidx}", flush=True)
            if (trk, page, pages, ln, playing) != (0, 0, (a.steps + 15) // 16, a.steps, 0):
                fails.append(f"STEPS track 1 header {d[:8].hex()}")
            for s in range(16):
                e = d[8 + 6 * s:14 + 6 * s]
                fl = e[0] << 8 | e[1]
                want_fl = flags if s in PLAN[0] else 0
                want = (want_fl,) + (PLAN[0][s][0] + (len(PLAN[0][s]),) if s in PLAN[0] else ())
                got = (fl,) + ((e[2], e[3], e[4], e[5]) if s in PLAN[0] else ())
                if got != want:
                    fails.append(f"STEPS track 1 step {s + 1}: {got} != {want}")
        st, d = rx(46, bytes([2, 0]))
        if st != 0 or any((d[8 + 6 * s:14 + 6 * s][2:5] != bytes(DEFAULTS[2]) or d[8 + 6 * s + 5] != 0)
                          for s in PLAN[2]):
            fails.append(f"STEPS track 3 (defaults): status {st}, {d.hex()}")
        st, d = rx(46, bytes([0, 7]))
        if a.steps <= 16 and st != 2:
            fails.append(f"STEPS a page past the length: status {st}")
        st, d = rx(45, b"")
        rep["mixer"] = d.hex()
        if st != 0 or len(d) != 10 + 16 * 6:
            fails.append(f"MIXER: status {st}, {len(d)} bytes")
        else:
            mute, solo = struct.unpack(">II", d[:8])
            if mute != c.long(MUTE) or solo != c.long(SOLO) or d[8] != c.read(UI_TRACK, 1)[0]:
                fails.append("MIXER: mute / solo / active track differ from the RAM")
            for t in range(16):
                snd = kit + 52 + 1163 * t
                # VOL PAN DEL REV CHR, then (stage 4) the track LEVEL: the high byte of the kit's u16 at +0x14 + 2t
                want = (bytes(c.read(snd + 0x14 + 2 * sl, 1)[0] for sl in (90, 89, 86, 87, 88))
                        + c.read(kit + 0x14 + 2 * t, 1))
                if d[10 + 6 * t:16 + 6 * t] != want:
                    fails.append(f"MIXER track {t + 1}: {d[10 + 6 * t:16 + 6 * t].hex()} != {want.hex()}")
            print(f"  MIXER: mute {mute:#x}, solo {solo:#x}, track 1 VOL PAN DEL REV CHR {list(d[10:15])}", flush=True)
        st, d = rx(44, bytes([0]))
        if st != 0 or d[1] != 0:
            fails.append(f"LIVE STATUS before ON: status {st}, on {d[1] if d else None}")
        if a.push == "on":
            st, d = rx(44, bytes([1, 1]))
            if st != 0 or d[1] != 1:
                fails.append(f"LIVE ON: status {st}, {d.hex()}")
        n_before = len(sent)
        if n_before:
            fails.append(f"{n_before} message(s) sent before PLAY")
    def play():
        c.panel.tap(key(K_PLAY))
        for _ in range(60):                             # the start is taken at the sequencer's next entry
            c.periods(1)
            if c.long(SEQ_PLAYING) == 1:
                break
    # PLAY, half a loop, STOP: stock builds each track's start record at STOP (0x400d907a, measured), here from the
    # planned pattern; the second PLAY plays it (its first step is not the tick's), then the loops are measured
    play()
    t1 = sum(1 for e in seq_log if e[2] == 0 and not e[1])
    for _ in range(a.max_periods):
        c.periods(1)
        if sum(1 for e in seq_log if e[2] == 0 and not e[1]) >= t1 + a.steps // 2:
            break
    c.panel.tap(key(K_STOP))
    c.periods(40)
    rep["start_records_at_stop"] = [e for e in seq_log if e[1]]
    play()
    bpm = struct.unpack(">H", c.read(CF_FRAME + 216, 2))[0] / 120.0
    print(f"  PLAY: playing word {c.long(SEQ_PLAYING)}, tempo {bpm} BPM", flush=True)
    if c.long(SEQ_PLAYING) != 1:
        fails.append("PLAY did not start the sequencer")
    # play: until LOOPS whole loops after the first pushed note (or, push off, as many periods as the steps take)
    want_steps = a.steps * (a.loops + 1)
    seen_steps = 0
    last_lease = c.long(FRAMES)
    hashes = []
    for k in range(a.max_periods):
        period_no[0] = k
        if not c.period():
            break
        hashes.append(hashlib.sha256(c.read(CF_FRAME, 2688)).hexdigest()[:16])
        if not a.stock and a.push == "on" and c.long(FRAMES) - last_lease > 6000:
            rx(44, bytes([0]))                          # the host's keep-alive
            last_lease = c.long(FRAMES)
        seen_steps = sum(1 for e in seq_log if e[2] == 0)
        if seen_steps >= want_steps:
            break
    # protocol 16: the last steps built play (and push) a step later: a step's worth more before STOP; only what was
    # built before this is checked
    n_main = len(seq_log)
    for _ in range(int(1500 * 60 / max(bpm, 1.0) / 4) + 50):
        c.period()
    c.panel.tap(key(K_STOP))
    c.periods(20)
    rep["periods"] = len(hashes)
    rep["frame_hashes"] = hashes
    rep["seq"] = seq_log
    rep["sent"] = [x.hex() for x in sent]
    print(f"  {len(hashes)} periods, {seen_steps} track-1 builder calls, {len(seq_log)} in all, {len(sent)} messages",
          flush=True)
    # the pushes, decoded and checked
    events = []
    for x in sent:
        body, port = x[:-1], x[-1]
        if body[:6] != bytes.fromhex("f000203c7d01") or body[-1] != 0xF7 or port != 2:
            fails.append(f"a message not ours or not to USB: {x.hex()}")
            continue
        b = unpack7(body[6:-1])
        if pack7(b) != body[6:-1]:
            fails.append("a message that does not pack back")
        seq, cmd, st, n, lost = b[0] << 8 | b[1], b[2], b[3], b[4], b[5] << 8 | b[6]
        if cmd != 0xAF or st != 0 or len(b) != 7 + 6 * n or not 1 <= n <= 16:
            fails.append(f"a push malformed: {b.hex()}")
            continue
        for j in range(n):
            events.append((seq, lost) + tuple(b[7 + 6 * j:13 + 6 * j]))
    rep["events"] = events
    if a.push == "off":
        if sent:
            fails.append(f"push off: {len(sent)} message(s) sent")
    else:
        seqs = [e[0] for e in events]
        if seqs != sorted(seqs) or len(set(seqs)) != len({e[0] for e in events}):
            fails.append("push sequence numbers out of order")
        if any(e[1] for e in events):
            fails.append(f"notes lost: {max(e[1] for e in events)}")
        # each made record (sequencer side) must be pushed, with the planned notes, when it sounds (protocol 16): a
        # tick's record when the audio ISR releases it; a start record (0x400d907a) replaces its track's kept notes
        # (none if it made nothing), which are pushed when the sequencer starts playing, before what it releases then
        want = []

        def notes(src, trk, step):
            if trk not in PLAN or step not in PLAN[trk]:
                fails.append(f"the sequencer made a note on track {trk + 1} step {step + 1}, not in the plan")
                return []
            midi = (midi_mask >> trk) & 1
            return [(trk, step, n, v, ln, midi | (2 if src else 0) | (4 if chord else 0) | (8 if dflt else 0))
                    for n, v, ln, chord, dflt in expect(trk, step)]
        # in the order they leave: a tick build's notes at its release; a start record's (the last one of its track
        # before then) at the first release with the sequencer running after it was built, before that release
        order = []
        flush: dict[tuple[int, int], int] = {}
        for i, (per, src, trk, step, made_, _) in enumerate(seq_log[:n_main]):
            if src:
                at = next((k for k in range(rel_at_build[i], len(rel_log)) if rel_log[k][3]), None)
                if at is not None:
                    flush[(at, trk)] = i
            elif made_ and i in released:
                order.append((released[i], 1, i))
        order += [(at, 0, i) for (at, _t), i in flush.items() if seq_log[i][4]]
        for _at, _k, i in sorted(order):
            _per, src, trk, step, _m, _f = seq_log[i]
            want += notes(src, trk, step)
        got = [e[2:] for e in events][:len(want)]
        rep["want"] = want
        rep["unreleased_builds"] = [seq_log[i] for i in range(n_main) if seq_log[i][4] and not seq_log[i][1]
                                    and i not in released]
        rep["built_records"] = built[:n_main]
        rep["released_builds"] = sorted(released)
        rep["releases"] = rel_log
        if got != want:
            fails.append(f"pushed {len(got)} notes, {len(want)} expected; first difference at "
                         f"{next((i for i, (g, w) in enumerate(zip(got, want)) if g != w), min(len(got), len(want)))}")
        # every planned step in every whole loop
        loops = {}
        for trk, step, *_ in got:
            loops.setdefault((trk, step), 0)
            loops[(trk, step)] += 1
        rep["per_step"] = {f"{t + 1}:{s + 1}": n for (t, s), n in sorted(loops.items())}
        for t, steps in PLAN.items():
            for s in steps:
                if loops.get((t, s), 0) // max(1, len(expect(t, s))) < a.loops:
                    fails.append(f"track {t + 1} step {s + 1}: pushed in {loops.get((t, s), 0)} notes, "
                                 f"fewer than {a.loops} loops")
        st, d = rx(44, bytes([0]))
        if st == 0:
            made_c, sent_c, lost_c, dropped_c, msgs_c, waits_c = struct.unpack(">6I", d[5:29])
            rep["status"] = {"made": made_c, "sent": sent_c, "lost": lost_c, "dropped": dropped_c, "msgs": msgs_c,
                             "waits": waits_c}
            print(f"  LIVE STATUS: {rep['status']}", flush=True)
            if msgs_c != len(sent) or sent_c != len(events):
                fails.append("LIVE STATUS counters differ from what was captured")
        for e in events[:12]:
            print(f"  push #{e[0]}: track {e[2] + 1} step {e[3] + 1} note {e[4]} vel {e[5]} len {e[6]} flags {e[7]:#x}",
                  flush=True)
        st, d = rx(44, bytes([2]))
        if st != 0 or d[1] != 0:
            fails.append("LIVE OFF did not turn it off")
    if not a.stock:
        cost["isr_entry_max"] = max(cost["isr_entry_max"], cur["entry"])
        cost["notes_made"] = sum(1 for e in seq_log if e[4])
        rep["cost"] = cost
        print(f"  our instructions: {cost}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl {'stock' if a.stock else 'push ' + a.push}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
