"""Live control's stage 8 on the emulator (csrc/livectl/seq.c, live.c; docs/design/live-control/live-control.md "Stage 8"): CHAIN, PATTERN,
TRANSPORT through stock's own code.

The ColdFire alone on the coupled emulator (as emu_live_ctl.py: the UI, the audio ISR, the sequencer), from the
stock-booted snapshot; patterns A01..A16 cut to 4 steps (in both runs) so chains walk quickly. Runs, compared by the gate:

    (build)        `chain`: the moves below through lc_rx as the MIDI task calls it (59 CHAIN, 60 PATTERN, 61 TRANSPORT,
                   58 RECORD);
    --stock        `chainref`: the stock image, the same moves with stock's own keys and code: the PTN gestures (a chain:
                   PTN held, the first TRIG held, the others pressed; PTN + TRIG), [PLAY], [STOP], a MIDI program change
                   in (stock's handler 0x40121296; PATTERN is the program change's way) after stock's mode setter
                   0x40047320(app + 48, 0) when the mode was another, live recording armed by stock's setter
                   0x40055e06(obj, 1);
    --jump         `jump` (build): playing, PATTERN how 1 (jump) in the middle of a step; `jumpref` (build, --jump --keys):
                   DIRECT JUMP turned on with PTN + YES, then PTN + TRIG at the same period. The switch (the step it is made
                   at, the new pattern's start step, every track's step) must be the same.

Recorded after every step (chain / chainref, compared by the gate): stock's chain queue (position, count, each entry's
+0..+13 and +16..+20: +14/+15 and +21..+23 are padding stock leaves unset), the mode word (0x42432a91), the playing and
the armed next pattern (0x42c5b9a0 / 0x42c5b9a4), the armed word 0x42c5baac, the provider (0x42c5bac0), the UI pattern
(0x42432a81), the running words (0x42c5b918, 0x42c5b994), the transport model's + 72 / + 73 (0x4018ad00()), the record
object's + 616..+627, the notice's text (+ 72 of that object: "Playing Chain!", "Live Rec: ..."), every LED of stock's
LedManager (54 ids, colour and mode), the bytes handed to stock's MIDI senders (0x40123484, 0x4012343e) during the step;
and every pattern switch (a write of 0x42c5b9a0: the new pattern, the master step counter 0x42c5b91c, the frame
relative to the step's start is NOT compared: a request reaches the UI pass up to a pass after a key would).

The build alone, after that: CHAIN READ against the RAM; PATTERN read and TRANSPORT read against stock's words and the
provider's peek; LIVE STATUS protocol 13 (125 bytes; stage 8's part, bytes 73..88, unchanged) against them; refusals (2, 4, 5, 7); writes dropped when live control
ends (counted); a PATTERN refused at the pass when 0x446488d0 is 0 (the program change consumer's own guard).

Usage (bench): python -u scripts/emu_live_ctl8.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock]
              [--jump [--keys]] [--json OUT]"""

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
Paced, SCRATCH, FRAMES = L1.Paced, L1.SCRATCH, L1.FRAMES

P0, PS, P_LEN, P_MODE = 0x4121998C, 122478, 0x1DD54, 0x1DD59
Q_POS, Q_N, Q_LIST = 0x42C4F910, 0x42C4F914, 0x42C4F918
SEQ_PAT, SEQ_NEXT, ARMED, PROVIDER, W918, W994 = 0x42C5B9A0, 0x42C5B9A4, 0x42C5BAAC, 0x42C5BAC0, 0x42C5B918, 0x42C5B994
COUNTER, TRACK_CUR, TRACK_NEXT = 0x42C5B91C, 0x42C5B984, 0x42C5B9EA
MODE_WORD, UI_PAT = 0x42432A91, 0x42432A81
PROV_PATTERN = 0x4028C728
REC_OBJ_FN, APP_FN, MODEL_FN = 0x4018B2A4, 0x4018AC5A, 0x4018AD00
MODE_SET, LIVE_SET, LIVE_GET = 0x40047320, 0x40055E06, 0x40055DEC
PC_IN, PC_RX = 0x40121296, 0x42432B2D
MIDI_BYTE, MIDI_RT = 0x40123484, 0x4012343E
LM_PTR = 0x446488E0
K_YES, K_RECORD, K_PLAY, K_STOP, K_PTN, K_TRIG1 = 10, 19, 20, 21, 23, 25
SX_ON = 0x446488D0


def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def pnum(p: int) -> int:
    d = p - P0
    return d // PS if p >= P0 and d % PS == 0 and d // PS < 128 else 255


class Rig:
    """the emulator, the panel's keys by channel mask, the requests, the state"""

    def __init__(self, a):
        self.a = a
        self.c = c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
        self.m, self.uc = c.machine, c.uc
        self.sent, self.syms = L2.setup(c, a.stock)
        self.lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
        self.masks: dict[int, int] = {}
        self.notice_off = False                         # (see chain_runs: after PTN + TRIG's pattern-name notice)
        self.lease = 0
        self.switches: list = []
        self.midi: list = []
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        from unicorn import m68k_const as K
        self.K = K

        def on_switch(uc_, access, address, size, value, user):
            self.switches.append([pnum(value & 0xFFFFFFFF), c.long(COUNTER) >> 16, list(c.read(TRACK_CUR, 16))])
        self.uc.hook_add(UC_HOOK_MEM_WRITE, on_switch, begin=SEQ_PAT, end=SEQ_PAT)

        def on_midi(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            self.midi.append([address, *struct.unpack(">2I", bytes(uc_.mem_read(sp + 4, 8)))])
        for va in (MIDI_BYTE, MIDI_RT):
            self.uc.hook_add(UC_HOOK_CODE, on_midi, begin=va, end=va)
        self.sx_zero = False                            # (after L2's own read hook: 0x446488d0 read as 0 while set)
        from unicorn import UC_HOOK_MEM_READ

        lo = hi = 0
        if not a.stock:                                 # live.c's own reads (its USB test) keep L2's fake value
            order = sorted(self.syms.items(), key=lambda x: x[1])
            lo, hi = self.syms["put_note"], next(v for k, v in order if v > self.syms["lc_start"])

        def on_sx(uc_, access, address, size, value, user):
            if self.sx_zero and not lo <= uc_.reg_read(K.UC_M68K_REG_PC) < hi:
                uc_.mem_write(SX_ON, bytes(4))
        self.uc.hook_add(UC_HOOK_MEM_READ, on_sx, begin=SX_ON, end=SX_ON + 3)
        c.periods(8)
        self.obj = c.call(REC_OBJ_FN)[0] & 0xFFFFFFFF
        self.app = c.call(APP_FN)[0] & 0xFFFFFFFF
        self.model = c.call(MODEL_FN)[0] & 0xFFFFFFFF

    # -- keys
    def keys(self, code, on, n=4):
        ch, b = divmod(code - 1, 8)
        mk = self.masks.get(ch, 0)
        mk = mk | (1 << b) if on else mk & ~(1 << b)
        self.masks[ch] = mk
        self.m.pc = self.c.panel.panelin.buttons(self.m.m, self.c.panel.profile, ch, mk)
        self.c.periods(n)

    def tap(self, code):                                # 8 periods
        self.keys(code, True)
        self.keys(code, False)

    def gesture_chain(self, trigs):
        """PTN held, the first TRIG held, the others pressed and let go, the first let go, PTN let go: 4 + 6 + 12 per
        other + 6 + 10 periods"""
        self.keys(K_PTN, True)
        self.keys(K_TRIG1 + trigs[0], True, 6)
        for t in trigs[1:]:
            self.keys(K_TRIG1 + t, True, 6)
            self.keys(K_TRIG1 + t, False, 6)
        self.keys(K_TRIG1 + trigs[0], False, 6)
        self.keys(K_PTN, False, 10)

    def chain_periods(self, n):
        return 4 + 6 + 12 * (n - 1) + 6 + 10

    def ptn_trig(self, t):                              # PTN + TRIG (pattern t of bank A): 4 + 6 + 6 + 10 periods
        self.keys(K_PTN, True)
        self.keys(K_TRIG1 + t, True, 6)
        self.keys(K_TRIG1 + t, False, 6)
        self.keys(K_PTN, False, 10)

    # -- requests (the build)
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

    def after_switch(self, extra=150, limit=3000):
        """playing: on to the next pattern switch (a write of 0x42c5b9a0), then EXTRA periods: a request a UI pass later
        than a key lands on the same side of the pattern's end in both runs"""
        n0 = len(self.switches)
        for _ in range(limit // 5):
            self.c.periods(5)
            if len(self.switches) > n0:
                break
        self.keep()
        self.run(extra)

    def run(self, n):
        for _ in range(n // 50):
            self.c.periods(50)
            self.keep()
        self.c.periods(n % 50)
        self.keep()

    # -- state
    def leds(self):
        lm = self.c.long(LM_PTR)
        return [[self.c.long(lm + 40 + 4 * i), self.c.long(lm + 256 + 4 * i)] for i in range(54)]

    def notice(self):
        p = self.c.long(self.obj + 72)
        if not p:
            return None
        b = self.c.read(p, 40)
        return b.split(b"\0")[0].decode("latin-1")

    def queue(self):
        c = self.c
        pos = c.long(Q_POS)
        n = c.long(Q_N)
        ent = []
        for k in range(min(n, 64)):
            e = c.read(Q_LIST + 24 * k, 24)
            ent.append((e[:14] + e[16:21]).hex())
        return [pos - (1 << 32) if pos >> 31 else pos, n, ent]

    def state(self, label):
        c = self.c
        s = {"what": label, "queue": self.queue(), "mode": c.long(MODE_WORD), "playing": pnum(c.long(SEQ_PAT)),
             "next": pnum(c.long(SEQ_NEXT)), "armed": c.long(ARMED), "provider": c.long(PROVIDER),
             "ui": c.long(UI_PAT), "words": [c.long(W918), c.long(W994)],
             "model": c.read(self.model + 72, 2).hex(), "rec": c.read(self.obj + 616, 12).hex(),
             "notice": None if self.notice_off else self.notice(), "leds": self.leds(), "switches": self.switches[:], "midi": self.midi[:]}
        self.switches.clear()
        self.midi.clear()
        brief = {k: v for k, v in s.items() if k not in ("leds",)}
        print(f"  [{c.long(FRAMES)}] {label}: {brief}", flush=True)
        return s


def chain_runs(r: Rig, fails: list, rep: dict) -> None:
    """chain / chainref: the same periods in both runs, the build's requests where stock uses its keys and code"""
    a, c = r.a, r.c
    stock = a.stock
    steps = rep["steps"] = []

    def st(label):
        r.c.periods(20)                                 # the LEDs' refresh, the notice drawn
        if (c.long(W918) | c.long(W994)) == 1:          # playing: sampled at the same place of a step in both runs (the
            s0 = c.read(TRACK_CUR, 1)[0]                # beat LEDs follow the playhead; a request lands up to a UI pass
            for _ in range(200):                        # after a key, so a fixed delay can fall either side of a beat)
                c.periods(2)
                if c.read(TRACK_CUR, 1)[0] != s0:
                    break
            r.c.periods(40)
        steps.append(r.state(label))

    def req(cmd, args, want_data=None):
        s, d = r.rx(cmd, args)
        if s != 0 or (want_data is not None and d != want_data):
            fails.append(f"request {cmd} {args.hex()}: status {s}, {d.hex()} ({want_data.hex() if want_data else ''})")
        return d

    def chain(pats):                                    # pattern numbers 0-based
        if stock:
            r.gesture_chain(pats)
        else:
            r.c.periods(r.chain_periods(len(pats)) - 10)    # applied at the pass after PTN's release would be
            req(59, bytes([0, len(pats), *pats]), bytes([0, len(pats)]))
            r.c.periods(10)

    def transport(op, code):
        if stock:
            r.tap(code)
        else:
            r.c.periods(4)
            req(61, bytes([op]), bytes([op]))
            r.c.periods(4)

    def pattern_cue(p):
        """PATTERN p, how 0 / stock: the mode setter (when the mode is another) and a program change in"""
        if stock:
            if c.long(MODE_WORD) != 0:
                c.call(MODE_SET, r.app + 48, 0)
            ch = c.long(0x42432AB9) & 15
            c.poke(SCRATCH, bytes([0xC0 | ch, p, 0, 0]))
            c.call(PC_IN, SCRATCH, 0, 0)
            r.c.periods(26)
        else:
            req(60, bytes([p, 0]), bytes([p, 0]))
            r.c.periods(26)

    for n in range(16):                                 # both runs: A01..A16 4 steps long, per pattern
        c.poke(P0 + PS * n + P_LEN, struct.pack(">H", 4))
        c.poke(P0 + PS * n + P_MODE, bytes([0]))
    c.poke(PC_RX, struct.pack(">I", 1))                 # PROG CH RECEIVE on (stock's program change; both runs)
    c.periods(10)
    if not stock:
        for cmd, args in ((59, bytes([255])), (60, bytes([1, 255])), (61, bytes([255])), (61, bytes([1]))):
            s, _ = r.rx(cmd, args)
            if s != 4:
                fails.append(f"{cmd} {args.hex()} before LIVE ON: status {s}, not 4")
        s, d = r.rx(44, bytes([1, 1]))
        r.lease = c.long(FRAMES)
        if s != 0 or d[0] != 16 or len(d) != 131:
            fails.append(f"LIVE ON: status {s}, protocol {d[:1].hex()} (16), {len(d)} bytes (131)")
    st("start")
    chain([2, 4, 1])
    st("stopped: CHAIN SET 2 4 1 / chain 3, 5, 2")
    transport(1, K_PLAY)
    st("TRANSPORT PLAY / [PLAY]")
    r.run(3000)
    st("the chain walked 3000")
    chain([2, 3, 5])
    st("playing: CHAIN SET 2 3 5 / chain 3, 4, 6")
    r.run(3000)
    st("the second chain walked 3000")
    pattern_cue(8)
    st("chain mode: PATTERN 8 cue / mode 0 + program change 8")
    r.run(2500)
    st("PATTERN 8 taken")
    chain([1, 6])
    r.run(1500)
    st("a chain 1 6 walked 1500")
    p = c.read(SEQ_PAT, 4)
    pl = pnum(struct.unpack(">I", p)[0])
    rep["clear_on"] = pl
    # PTN + TRIG also shows the pressed TRIG's pattern name (the PTN view's 0x400f9ec8, on the key, not the cue); CLEAR
    # presses no key: the notice is not compared from here until a chain or a "Live Rec" notice sets it in both runs
    r.notice_off = True
    if stock:
        r.ptn_trig(pl)
    else:
        r.c.periods(16)
        req(59, bytes([1]), bytes([1, 1]))
        r.c.periods(10)
    st(f"CHAIN CLEAR / PTN + TRIG {pl + 1} (the playing pattern)")
    r.run(2500)
    st("after CLEAR 2500")
    pattern_cue(5)
    st("pattern mode: PATTERN 5 cue / program change 5")
    r.run(2500)
    st("PATTERN 5 taken")
    r.after_switch()
    transport(2, K_PLAY)
    st("TRANSPORT PAUSE / [PLAY] playing")
    r.run(400)
    st("paused 400")
    transport(1, K_PLAY)
    st("TRANSPORT PLAY paused / [PLAY]")
    r.run(600)
    if stock:
        r.c.periods(8)
    else:
        r.c.periods(4)
        req(61, bytes([1]), bytes([1]))                 # PLAY while it plays: nothing (stock: no key)
        r.c.periods(4)
    st("TRANSPORT PLAY playing (nothing) / no key")
    c.call(MODE_SET, r.app + 48, 1)                    # song mode, stock's setter, both runs
    r.run(200)
    st("song mode (stock's setter)")
    chain([3, 4])
    r.notice_off = False
    st("song mode: CHAIN SET 3 4 / chain 4, 5")
    r.run(2000)
    st("chain from song mode walked 2000")
    r.after_switch()
    transport(0, K_STOP)
    st("TRANSPORT STOP / [STOP] playing")
    r.run(300)                                          # (two [STOP] presses close together are stock's double press:
    transport(0, K_STOP)                                #  its 0x400d9932, not made by TRANSPORT; see the doc)
    st("TRANSPORT STOP / [STOP] stopped")
    # live recording armed (build: RECORD 1; stock: its live setter), then PLAY starts live recording as [PLAY] does
    if stock:
        c.call(LIVE_SET, r.obj, 1)
        r.c.periods(6)
    else:
        req(58, bytes([1]), bytes([1]))
        r.c.periods(6)
    st("armed (RECORD 1 / live setter)")
    transport(1, K_PLAY)
    st("armed: TRANSPORT PLAY / [PLAY]")
    r.after_switch()
    transport(2, K_PLAY)
    st("live recording: TRANSPORT PAUSE / [PLAY] (it ends live recording)")
    r.after_switch()
    transport(2, K_PLAY)
    st("TRANSPORT PAUSE / [PLAY] (pause)")
    r.run(300)
    transport(0, K_STOP)
    st("paused: TRANSPORT STOP / [STOP]")
    r.run(300)
    if stock:
        c.call(LIVE_SET, r.obj, 1)
    else:
        req(58, bytes([1]), bytes([1]))
    r.c.periods(6)
    transport(1, K_PLAY)
    r.after_switch()
    transport(0, K_STOP)
    st("armed, PLAY, STOP while live recording / [STOP]")
    if not stock:
        build_only(r, fails, rep)


def build_only(r: Rig, fails: list, rep: dict) -> None:
    c = r.c
    lay = r.lay
    checks = rep["build_only"] = {}

    def read_all():
        s1, ch = r.rx(59, bytes([255, 0]))
        s2, pt = r.rx(60, bytes([0, 255]))
        s3, tr = r.rx(61, bytes([255]))
        s4, ls = r.rx(44, bytes([0]))
        return (s1, ch), (s2, pt), (s3, tr), (s4, ls)

    def expect_reads(label):
        (s1, ch), (s2, pt), (s3, tr), (s4, ls) = read_all()
        q = c.long(Q_N)
        pos = c.long(Q_POS)
        pos16 = 0xFFFF if pos >> 31 else pos
        mode = min(c.long(MODE_WORD), 2)
        w = (c.long(W918), c.long(W994))
        tst = 1 if (w[0] | w[1]) == 1 else 2 if 2 in w else 0
        play = pnum(c.long(SEQ_PAT))
        if c.long(ARMED):
            nx = pnum(c.long(SEQ_NEXT))
        elif c.long(PROVIDER) != PROV_PATTERN:
            nx = 255
        else:
            i = 0 if pos >> 31 else pos + 1
            nx = pnum(c.long(Q_LIST + 24 * (i if i < q else 0)))
        nx = 255 if nx == play else nx
        pats = bytes(pnum(c.long(Q_LIST + 24 * k)) for k in range(min(q, 128)))
        want_ch = bytes([mode]) + struct.pack(">HH", q, pos16) + bytes([0, len(pats)]) + pats
        jb = (c.read(lay["jmp_armed"], 1)[0] and 1) | (c.read(lay["jmp_pending"], 1)[0] and 2) | (c.long(ARMED) and 4)
        want_pt = bytes([play, nx, mode, tst, jb])
        got = {"chain": [s1, ch.hex()], "pattern": [s2, pt.hex()], "transport": [s3, tr.hex()],
               "status": [s4, ls[73:].hex(), len(ls)]}
        checks[label] = got
        bad = []
        if (s1, ch) != (0, want_ch):
            bad.append(f"CHAIN READ {ch.hex()} (want {want_ch.hex()})")
        if (s2, pt) != (0, want_pt):
            bad.append(f"PATTERN read {pt.hex()} (want {want_pt.hex()})")
        if (s3, tr) != (0, bytes([tst])):
            bad.append(f"TRANSPORT read {tr.hex()} (want {tst})")
        if s4 != 0 or len(ls) != 131 or ls[73:81] != bytes([tst, play, nx, mode]) + struct.pack(">HH", q, pos16):
            bad.append(f"LIVE STATUS {len(ls)} bytes, stage 8 part {ls[73:].hex()}")
        if bad:
            fails.append(f"reads {label}: " + "; ".join(bad))
        print(f"  reads {label}: {got}", flush=True)

    expect_reads("stopped")
    r.rx(61, bytes([1]))
    r.run(300)
    expect_reads("playing")
    r.rx(59, bytes([0, 3, 7, 9, 11]))
    r.run(20)
    expect_reads("a chain cued while playing")
    r.run(1500)
    expect_reads("the chain playing")
    s, d = r.rx(59, bytes([255, 1]))
    if s != 0 or d[5:6] != b"\x01" or d[7:8] != b"\x09" or d[6] != 2:
        fails.append(f"CHAIN READ first 1: {s} {d.hex()}")
    r.rx(60, bytes([12, 1]))                            # a jump, playing: jmp_armed set at the pass, taken by the
    c.periods(30)                                       # next tick (jmp_pending until the step's end)
    s, d = r.rx(60, bytes([0, 255]))
    checks["jump_bits_after_jump"] = d.hex()
    if s != 0 or not (d[4] & 7 or pnum(c.long(SEQ_PAT)) == 12):
        fails.append(f"PATTERN 12 jump while playing: jump bits {d.hex()} (a jump bit, or the jump already made, expected)")
    r.run(600)
    if pnum(c.long(SEQ_PAT)) != 12:
        fails.append(f"PATTERN 12 jump: playing {pnum(c.long(SEQ_PAT))} 600 periods later")
    r.rx(61, bytes([2]))
    r.run(30)
    expect_reads("paused")
    r.rx(61, bytes([0]))
    r.run(30)
    expect_reads("stopped again")
    r.rx(60, bytes([3, 1]))                             # a jump while stopped: applied at once, nothing armed
    r.run(10)
    if pnum(c.long(SEQ_PAT)) != 3 or c.read(lay["jmp_armed"], 1)[0]:
        fails.append(f"PATTERN 3 jump stopped: playing {pnum(c.long(SEQ_PAT))}, jmp_armed {c.read(lay['jmp_armed'], 1)[0]}")
    # refusals
    bad = [(59, b""), (59, bytes([0, 1, 3])), (59, bytes([0, 65] + [1] * 65)), (59, bytes([0, 3, 1, 2])),
           (59, bytes([0, 2, 1, 128])), (59, bytes([2])), (60, bytes([1])), (60, bytes([128, 0])), (60, bytes([1, 2])),
           (61, b""), (61, bytes([3]))]
    for cmd, args in bad:
        s, _ = r.rx(cmd, args)
        if s != 2:
            fails.append(f"{cmd} {args[:6].hex()}: status {s}, not 2")
    s, d = r.rx(59, bytes([0, 64] + list(range(64))))
    if s != 0 or d != bytes([0, 64]):
        fails.append(f"CHAIN SET of 64: status {s}, {d.hex()}")
    r.run(10)
    s, d = r.rx(59, bytes([255, 60]))
    if s != 0 or d[:3] != bytes([2, 0, 64]) or d[5:7] != bytes([60, 4]) or d[7:] != bytes([60, 61, 62, 63]):
        fails.append(f"CHAIN SET of 64 read back from 60: {s} {d.hex()}")
    # 8 writes wait, the 9th is refused (5); LIVE OFF drops them (counted)
    s0, d0 = r.rx(44, bytes([0]))
    ref0 = struct.unpack(">I", d0[85:89])[0]
    sts = [r.rx(61, bytes([2]))[0] for _ in range(9)]
    if sts != [0] * 8 + [5]:
        fails.append(f"9 writes before a pass: statuses {sts} (8 x 0, then 5)")
    r.rx(44, bytes([2]))
    c.periods(30)                                       # (a UI pass: a few periods apart in the emulator)
    r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    s, d = r.rx(44, bytes([0]))
    ref1 = struct.unpack(">I", d[85:89])[0]
    checks["dropped"] = [ref0, ref1]
    if ref1 - ref0 != 8:
        fails.append(f"LIVE OFF with 8 writes waiting: refused {ref0} -> {ref1} (8 more expected)")
    # REMOTE CONTROL OFF: 7
    c.poke(lay["set_remote"], bytes([0]))
    for cmd, args in ((59, bytes([255])), (60, bytes([0, 255])), (61, bytes([255]))):
        s, _ = r.rx(cmd, args)
        if s != 7:
            fails.append(f"{cmd} with REMOTE CONTROL OFF: status {s}, not 7")
    c.poke(lay["set_remote"], bytes([1]))
    r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    # the program change consumer's guard: 0x446488d0 0 -> PATTERN refused at the pass, nothing cued
    s, d = r.rx(44, bytes([0]))
    ref0 = struct.unpack(">I", d[85:89])[0]
    orig = c.read(SX_ON, 4)
    n0 = c.long(Q_N), c.read(Q_LIST, 4)
    r.rx(60, bytes([9, 0]))
    r.sx_zero = True
    c.periods(30)
    r.sx_zero = False
    c.poke(SX_ON, orig)
    s, d = r.rx(44, bytes([0]))
    ref1 = struct.unpack(">I", d[85:89])[0]
    checks["sx_guard"] = [ref0, ref1, n0 == (c.long(Q_N), c.read(Q_LIST, 4))]
    if ref1 - ref0 != 1 or n0 != (c.long(Q_N), c.read(Q_LIST, 4)) or d[1] != 1:
        fails.append(f"PATTERN with 0x446488d0 0: refused {ref0} -> {ref1}, queue unchanged {checks['sx_guard'][2]}")
    applied = struct.unpack(">I", d[81:85])[0]
    checks["applied"] = applied
    if not applied:
        fails.append("LIVE STATUS: no write counted applied")


def jump_runs(r: Rig, fails: list, rep: dict) -> None:
    """jump (PATTERN how 1) / jumpref (DIRECT JUMP on by PTN + YES, PTN + TRIG), both on the build"""
    a, c = r.a, r.c
    lay = r.lay
    for n in range(4):
        c.poke(P0 + PS * n + P_LEN, struct.pack(">H", 16))
        c.poke(P0 + PS * n + P_MODE, bytes([0]))
    c.periods(10)
    if not a.keys:
        r.rx(44, bytes([1, 1]))
        r.lease = c.long(FRAMES)
        c.periods(26)
    else:
        r.keys(K_PTN, True)
        r.tap(K_YES)
        r.keys(K_PTN, False, 10)
        if not c.read(lay["jmp_on"], 1)[0]:
            fails.append("PTN + YES: DIRECT JUMP not on")
    r.tap(K_PLAY)
    r.run(900)
    s0 = c.read(TRACK_CUR, 1)[0]                         # the middle of a step: its change, then 60 periods
    for _ in range(400):
        c.periods(2)
        if c.read(TRACK_CUR, 1)[0] != s0:
            break
    c.periods(60)
    r.switches.clear()
    rep["at"] = [c.read(TRACK_CUR, 1)[0], c.long(COUNTER) >> 16]
    if a.keys:
        r.ptn_trig(2)
    else:
        c.periods(4)
        s, d = r.rx(60, bytes([2, 1]))
        if s != 0 or d != bytes([2, 1]):
            fails.append(f"PATTERN 2 jump: status {s}, {d.hex()}")
        c.periods(22)
    r.run(600)
    rep["switches"] = r.switches[:]
    rep["jmp"] = {"count": c.long(lay["jmp_count"]), "last": c.long(lay["jmp_last"]),
                  "playing": pnum(c.long(SEQ_PAT)), "tracks": list(c.read(TRACK_CUR, 16))}
    print(f"  jump at {rep['at']}: switches {rep['switches']}, {rep['jmp']}", flush=True)
    if rep["jmp"]["playing"] != 2 or rep["jmp"]["count"] != 1:
        fails.append(f"jump: {rep['jmp']} (pattern 2, one jump expected)")
    r.tap(K_STOP)
    c.periods(20)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--jump", action="store_true")
    p.add_argument("--keys", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    r = Rig(a)
    fails: list[str] = []
    rep: dict = {"stock": a.stock, "jump": a.jump, "keys": a.keys, "fails": fails}
    if a.jump:
        jump_runs(r, fails, rep)
    else:
        chain_runs(r, fails, rep)
    rep["halt"] = r.c.halt
    if r.c.halt:
        fails.append(f"halt: {r.c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    tag = (" --stock" if a.stock else "") + (" --jump" if a.jump else "") + (" --keys" if a.keys else "")
    print(f"emu_live_ctl8{tag}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
