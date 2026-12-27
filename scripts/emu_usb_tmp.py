"""87 USB MODE, a host's temporary USB mode (docs/design/system/usb-temp-mode.md, 2026-12-17): the gate step `usbtmp`.

    emu_usb_tmp.py --build BUILD.syx --snapshot SNAP --work DIR [--parts wire,refuse,wait,ends,note,same,host]

scripts/emu_usb_fs.py's host (stock 1.12's USB bottom half on the snapshot, a high-speed host, stock's sender captured as a host
that reads) sends 87 through smp_rx, the build's UI pass (ut_poll, un_poll) is called as page.c wr_poll calls it, FRAMES
(0x4058f8d4) is this script's clock. Saved setting: OVERBRIDGE (stock's byte 0x405ce898 = 1, mode 6).

  wire    READ: the 18 bytes; SWITCH 2: accepted, the reply out BEFORE anything changes (mode word, USBCMD, the countdown),
          nothing switched before 300 frames, then stock's own switch (mode 2, its entry, the 30-tick countdown); the saved
          byte and WSET never written (set_flag_put never called); READ while temporary; SWITCH BACK: mode 6 again
  refuse  each busy reason with its flag set (status 4, nothing switched), the same request with it clear accepted (the
          control); FORCE skips only 9 and 10; bad arguments (status 2); a full-speed host (4); the pause bit (seq bit 15)
  wait    an accepted switch waits while stock's IN ring holds bytes or a SysEx is open, and gives up after 2 s (11); an
          accept that never went out (ut_rx without ut_sent) is dropped (12)
  ends    suspend (hook U) puts the saved mode back (14); a USB CONFIG row chosen (hook S) ends it, nothing switched back
          over it (13); the lease runs out (15), READ renews it, a stream does not hold it, a transfer does; a full-speed
          SETUP while temporary does not start the automatic switch
  note    the note (csrc/usbfs/usbnote.c): the temporary mode's name, then the saved mode's name when it ends
  same    the switch leaves stock's USB state exactly as stock's own mode switch 0x40006c16 does (the control)
  host    (2026-12-18, hook M) a DAW's host sync in charge (stock's own handler 0x4013831c, states 1 follow, 2 stop, 3 start),
          then each way out of mode 6 (SWITCH, FORCE over a stream, SWITCH BACK, the lease, suspend, the automatic switch, the
          USB CUE row, stock's USB MIDI and USB AUDIO/MIDI rows, stock's switch called alone): the hold ended, the pattern not
          touched, stock's PLAY and STOP work; with stock's bytes back at the hook's site PLAY and STOP are refused (the
          control); no host sync: the same RAM as with stock's bytes there
Exit 0 and "USBTMP OK" when every fact holds (WORK/usbtmp.json)."""

from __future__ import annotations

import argparse
import gc
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
FS = importlib.import_module("emu_usb_fs")            # (after the path is set: the rigs of usbfs and usbstall)
ST = importlib.import_module("emu_usb_stall")

FACTS: dict[str, bool] = {}
NOTES: dict[str, object] = {}

FRAMES, MODE, ENTRY = 0x4058F8D4, 0x4058F2A8, 0x4058F2A4
COUNTDOWN, IN_QUEUED, SX_STATUS, USBCMD = 0x4058F280, 0x4058F224, 0x445090AC, 0xFC0B0140
SETTING, SELECT_MODE, TICK4 = 0x405CE898, 0x40006C16, 0x4000713E
OB_IN_ON, OB_OUT_HD, AM_IN_ON, AM_OUT_HD = 0x4030628C, 0x40306264, 0x4058EEDC, 0x4058EEB0
CMD = 87
OFFERED = (1 << 2) | (1 << 5) | (1 << 6) | (1 << 18)     # 18: USB TRANSFER (2026-12-25)
UN_BACK_OB, UN_BACK_MIDI, UN_BACK_AM = 5, 6, 8


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def note(what: str, v) -> None:
    NOTES[what] = v
    print(f"  ... {what}: {v}", flush=True)


def entry_of(mode: int) -> int:
    return 0x40287AF0 + 40 * mode


class Answer:
    """an 87 reply: status and the 18 bytes"""

    def __init__(self, body: bytes):
        self.raw = body
        self.ok = len(body) == 4 + 18 and body[2] == (CMD | 0x80)
        b = body[4:] if self.ok else bytes(18)
        self.status = body[3] if len(body) > 3 else None
        (self.version, self.op, self.reason, self.action, self.delay, self.mode, self.flags, self.saved, self.word,
         self.busy, self.last, self.lease, self.offered) = struct.unpack(">BBBBHBBBBBBHI", b)

    def __repr__(self):
        return (f"st {self.status} op {self.op} why {self.reason} act {self.action} delay {self.delay} mode {self.mode} "
                f"flags {self.flags:#x} saved {self.saved} word {self.word} busy {self.busy} last {self.last} "
                f"lease {self.lease} offered {self.offered:#x}")


class Dev:
    """a high-speed host on the build, saved setting OVERBRIDGE, the host reading every reply"""

    def __init__(self, a, lay, mode=6, setting=1, speed=2):
        self.h = FS.Host(a.build, a.snapshot, lay, speed=speed, mode=mode)
        self.r, self.m, self.lay = self.h.rig, self.h.m, lay
        self.r.capture = True
        self.seq = 0x0100
        self.setter_puts = 0
        from unicorn import UC_HOOK_CODE

        def put(uc, address, size, user):
            self.setter_puts += 1
        self.m.uc.hook_add(UC_HOOK_CODE, put, begin=lay["set_flag_put"], end=lay["set_flag_put"])
        self.forced: dict[int, int] = {}

        def force(uc, address, size, user):
            if address in self.forced:
                K = self.r.K
                sp = uc.reg_read(K.UC_M68K_REG_A7)
                uc.reg_write(K.UC_M68K_REG_D0, self.forced[address])
                uc.reg_write(K.UC_M68K_REG_PC, struct.unpack(">I", bytes(uc.mem_read(sp, 4)))[0])
                uc.reg_write(K.UC_M68K_REG_A7, sp + 4)
        for name in ("smp_lib_pending", "mt_rx_progress"):
            self.m.uc.hook_add(UC_HOOK_CODE, force, begin=lay[name], end=lay[name])
        self.w8(SETTING, setting)
        self.quiet()
        self.w32(FRAMES, 100_000)

    # ---- memory
    def L(self, va):
        return self.m.long(va)

    def B(self, va):
        return self.m.read(va, 1)[0]

    def w32(self, va, v):
        self.m.write(va, struct.pack(">I", v & 0xFFFFFFFF))
        self.m.flush()

    def w8(self, va, v):
        self.m.write(va, bytes([v & 0xFF]))
        self.m.flush()

    def sym(self, name):
        return self.L(self.lay[name])

    def quiet(self):
        """nothing busy: no countdown, an empty IN ring, no SysEx open, no stream, no transfer"""
        for va in (COUNTDOWN, IN_QUEUED, OB_IN_ON, OB_OUT_HD, AM_IN_ON, AM_OUT_HD):
            self.w32(va, 0)
        self.w8(SX_STATUS, 0)
        for name in ("smp_er_req", "smp_er_lock", "smp_er_state", "ip_phase", "ps_last", "usbfs_saved"):
            self.w32(self.lay[name], 0)
        self.forced.clear()

    def advance(self, frames):
        self.w32(FRAMES, self.L(FRAMES) + frames)

    # ---- our side
    def ask(self, op, args=b"", seq=None):
        seq = self.next_seq() if seq is None else seq
        req = ST.ours(seq, CMD, bytes([op]) + args)
        self.m.write(self.r.buf, req)
        self.m.flush()
        n0 = len(self.r.sent)
        res = self.r.run(self.lay["smp_rx"], self.r.buf, len(req), 2)
        rep = self.r.sent[-1] if len(self.r.sent) > n0 else b""
        body = ST.unpack7(rep[6:-1]) if rep[:6] == ST.HDR else b""
        return res, Answer(body)

    def next_seq(self):
        self.seq += 1
        return self.seq

    def read(self):
        return self.ask(0)[1]

    def switch(self, mode, flags=0, lease=0):
        return self.ask(1, struct.pack(">BBH", mode, flags, lease))[1]

    def back(self):
        return self.ask(2)[1]

    def poll(self):
        return self.r.run(self.lay["ut_poll"])

    def settle(self):
        """the switch's 300 frames, then a UI pass; the countdown run down by the 4 ms tick"""
        self.advance(301)
        self.poll()

    def tick_down(self):
        for _ in range(40):
            if not self.L(COUNTDOWN):
                break
            self.r.call2(TICK4)
        return self.L(COUNTDOWN)

    def mode(self):
        return self.L(MODE)


def part_wire(a, lay):
    d = Dev(a, lay)
    a0 = d.read()
    note("wire: READ", a0)
    fact("wire: READ answers 18 bytes, version 1, op 0, mode 6, saved 6, word 6, not temporary, offered 2/5/6/18",
         a0.ok and a0.status == 0 and a0.version == 1 and a0.op == 0 and a0.mode == 6 and a0.saved == 6 and a0.word == 6
         and a0.flags & 0x05 == 0 and a0.offered == OFFERED and a0.reason == 0 and a0.action == 0, repr(a0))
    d.w8(lay["set_remote"], 0)
    off = d.read()
    d.w8(lay["set_remote"], 1)
    on = d.read()
    fact("wire: flags bit 4 is REMOTE CONTROL (off 0, on 1)", off.flags & 0x10 == 0 and on.flags & 0x10 == 0x10,
         f"{off.flags:#x} {on.flags:#x}")
    d.w8(lay["set_remote"], 0)                             # the User: REMOTE CONTROL is not required
    cmd0, puts0, set0 = d.L(USBCMD), d.setter_puts, d.B(SETTING)
    sw = d.switch(2)
    note("wire: SWITCH 2", sw)
    fact("wire: SWITCH 2 with REMOTE CONTROL off: accepted, action 1, delay 200 ms, pending", sw.ok and sw.status == 0
         and sw.reason == 0 and sw.action == 1 and sw.delay == 200 and sw.flags & 0x04, repr(sw))
    fact("wire: the reply went out before anything changed (mode 6, its entry, USBCMD, no countdown)",
         d.mode() == 6 and d.L(ENTRY) == entry_of(6) and d.L(USBCMD) == cmd0 and d.L(COUNTDOWN) == 0,
         f"mode {d.mode()} entry {d.L(ENTRY):#x} usbcmd {d.L(USBCMD):#x}/{cmd0:#x} countdown {d.L(COUNTDOWN)}")
    fact("wire: the accept went out (ut_sent_at set)", d.sym("ut_sent_at") != 0, str(d.sym("ut_sent_at")))
    d.poll()
    d.advance(298)
    d.poll()
    fact("wire: nothing switched in the first 300 frames", d.mode() == 6 and d.sym("ut_pend") == 2, f"mode {d.mode()}")
    d.advance(3)
    d.poll()
    fact("wire: then stock's switch: mode 2, its entry, the 30-tick countdown, temporary",
         d.mode() == 2 and d.L(ENTRY) == entry_of(2) and d.L(COUNTDOWN) == 30 and d.sym("ut_mode") == 2 and d.sym("ut_pend") == 0,
         f"mode {d.mode()} entry {d.L(ENTRY):#x} countdown {d.L(COUNTDOWN)} ut_mode {d.sym('ut_mode')}")
    fact("wire: the saved setting never written (stock's byte, WSET)", d.B(SETTING) == set0 and d.setter_puts == puts0,
         f"byte {d.B(SETTING)} puts {d.setter_puts}")
    busy = d.switch(6)
    fact("wire: a switch while the reconnect countdown runs: busy, reason 11", busy.status == 4 and busy.reason == 11, repr(busy))
    left = d.tick_down()
    fact("wire: the 4 ms tick runs the countdown down (stock's reconnect)", left == 0, str(left))
    rd = d.read()
    note("wire: READ while temporary", rd)
    fact("wire: READ while temporary: mode 2, flags temporary, saved 6, word 2, last 0", rd.mode == 2 and rd.flags & 1
         and rd.saved == 6 and rd.word == 2 and rd.last == 0 and rd.status == 0, repr(rd))
    again = d.switch(2)
    fact("wire: SWITCH to the mode it is in: ok, no action", again.status == 0 and again.action == 0 and d.sym("ut_pend") == 0,
         repr(again))
    bk = d.back()
    fact("wire: SWITCH BACK accepted, action 1", bk.status == 0 and bk.action == 1, repr(bk))
    d.settle()
    fact("wire: back: mode 6, its entry, not temporary, ut_back 6", d.mode() == 6 and d.L(ENTRY) == entry_of(6)
         and d.sym("ut_mode") == 0 and d.sym("ut_back") == 6, f"mode {d.mode()} ut_mode {d.sym('ut_mode')}")
    d.tick_down()
    bk2 = d.back()
    fact("wire: SWITCH BACK with nothing temporary: ok, no action", bk2.status == 0 and bk2.action == 0, repr(bk2))
    sw5 = d.switch(5)
    d.settle()
    d.tick_down()
    fact("wire: SWITCH 5 (USB AUDIO/MIDI): mode 5, temporary", sw5.status == 0 and d.mode() == 5 and d.sym("ut_mode") == 5,
         f"{sw5} mode {d.mode()}")
    d.back()
    d.settle()
    d.tick_down()
    fact("wire: ... and back to 6", d.mode() == 6 and d.sym("ut_mode") == 0, f"mode {d.mode()}")
    fact("wire: the saved setting never written over the whole part", d.B(SETTING) == set0 and d.setter_puts == puts0,
         f"byte {d.B(SETTING)} puts {d.setter_puts}")
    del d
    gc.collect()


def part_refuse(a, lay):
    d = Dev(a, lay)
    cases = [
        ("an erase asked (smp_er_req)", lambda: d.w32(lay["smp_er_req"], 1), 17),
        ("an erase running (smp_er_state 1)", lambda: d.w32(lay["smp_er_state"], 1), 17),
        ("a Multitone install open (ip_phase 1)", lambda: d.w32(lay["ip_phase"], 1), 6),
        ("a Multitone install reading back (ip_phase 2)", lambda: d.w32(lay["ip_phase"], 2), 6),
        ("a Multitone install receiving (mt_rx_progress 1)", lambda: d.forced.__setitem__(lay["mt_rx_progress"], 1), 6),
        ("a library send queued (smp_lib_pending)", lambda: d.forced.__setitem__(lay["smp_lib_pending"], 1), 5),
        ("a transfer with the pause bit 1 s ago (ps_last)", lambda: d.w32(lay["ps_last"], (d.L(FRAMES) - 1500) | 1), 8),
        ("the reconnect countdown (stock's 0x4058f280)", lambda: d.w32(COUNTDOWN, 12), 11),
        ("the automatic switch on (usbfs_saved)", lambda: d.w32(lay["usbfs_saved"], 6), 4),
        ("an Overbridge IN stream (0x4030628c)", lambda: d.w32(OB_IN_ON, 1), 9),
        ("an Overbridge OUT stream (0x40306264)", lambda: d.w32(OB_OUT_HD, 0x80000400), 9),
    ]
    for what, arm, why in cases:
        d.quiet()
        arm()
        r = d.switch(2)
        d.settle()
        refused = r.status == 4 and r.reason == why and d.mode() == 6 and d.sym("ut_pend") == 0
        d.quiet()
        r2 = d.switch(2)
        d.settle()
        took = r2.status == 0 and d.mode() == 2
        d.tick_down()
        d.back()
        d.settle()
        d.tick_down()
        fact(f"refuse: {what}: status 4 reason {why}, nothing switched; clear: accepted (the control)",
             refused and took and d.mode() == 6, f"{r} / {r2} / mode {d.mode()}")
    for what, arm in (("an Overbridge IN stream", lambda: d.w32(OB_IN_ON, 1)),
                      ("an Overbridge OUT stream", lambda: d.w32(OB_OUT_HD, 0x80000400))):
        d.quiet()
        arm()
        r = d.switch(2, flags=1)
        d.settle()
        fact(f"refuse: FORCE switches over {what}", r.status == 0 and d.mode() == 2, f"{r} mode {d.mode()}")
        d.tick_down()
        d.quiet()
        d.back()
        d.settle()
        d.tick_down()
    d.quiet()
    d.w32(lay["smp_er_req"], 1)
    r = d.switch(2, flags=1)
    fact("refuse: FORCE does not skip a transfer (an erase: 17)", r.status == 4 and r.reason == 17, repr(r))
    d.quiet()
    sw5 = d.switch(5)
    d.settle()
    d.tick_down()
    for what, va, v in (("a USB AUDIO/MIDI IN stream (0x4058eedc)", AM_IN_ON, 1),
                        ("a USB AUDIO/MIDI OUT stream (0x4058eeb0)", AM_OUT_HD, 0x80000800)):
        d.w32(va, v)
        r = d.switch(6)
        rb = d.back()
        d.settle()
        fact(f"refuse: in mode 5, {what}: SWITCH and SWITCH BACK refused, reason 10", sw5.status == 0 and r.status == 4
             and r.reason == 10 and rb.status == 4 and rb.reason == 10 and d.mode() == 5, f"{r} / {rb} / mode {d.mode()}")
        d.w32(va, 0)
    rb = d.back()
    d.settle()
    d.tick_down()
    fact("refuse: ... the stream gone, SWITCH BACK taken", rb.status == 0 and d.mode() == 6, f"{rb} mode {d.mode()}")
    d.quiet()
    bad = [("mode 3 (not offered)", 1, struct.pack(">BBH", 3, 0, 0), 2, 1),
           ("mode 17 (reserved)", 1, struct.pack(">BBH", 17, 0, 0), 2, 1),
           ("mode 16 (USB CUE: reported only)", 1, struct.pack(">BBH", 16, 0, 0), 2, 1),
           ("flags bit 1", 1, struct.pack(">BBH", 2, 2, 0), 2, 2),
           ("lease 3601 s", 1, struct.pack(">BBH", 2, 0, 3601), 2, 2),
           ("SWITCH too short", 1, bytes([2, 0]), 2, 2),
           ("READ with bytes after it", 0, b"\x00", 2, 2),
           ("op 9", 9, b"", 2, 2)]
    for what, op, args, st, why in bad:
        r = d.ask(op, args)[1]
        fact(f"refuse: {what}: status {st} reason {why}, nothing pending", r.ok and r.status == st and r.reason == why
             and d.sym("ut_pend") == 0, repr(r))
    r = d.ask(1, struct.pack(">BBH", 2, 0, 0), seq=0x8001)[1]
    d.settle()
    fact("refuse: the pause bit (seq bit 15) on SWITCH: status 4 reason 8, nothing switched", r.status == 4 and r.reason == 8
         and d.mode() == 6, repr(r))
    del d
    gc.collect()
    d = Dev(a, lay, speed=0)
    d.quiet()
    r = d.switch(2)
    fact("refuse: a full-speed host (PORTSC PSPD 00): status 4 reason 4, flags bit 3", r.status == 4 and r.reason == 4
         and r.flags & 0x08, repr(r))
    del d
    gc.collect()


def part_wait(a, lay):
    d = Dev(a, lay)
    for what, arm, disarm in (("stock's IN ring holds bytes", lambda: d.w32(IN_QUEUED, 64), lambda: d.w32(IN_QUEUED, 0)),
                              ("a SysEx is open in stock's parser", lambda: d.w8(SX_STATUS, 0xF0), lambda: d.w8(SX_STATUS, 0))):
        d.quiet()
        r = d.switch(2)
        arm()
        d.settle()
        held = d.mode() == 6 and d.sym("ut_pend") == 2
        d.advance(1000)
        d.poll()
        held2 = d.mode() == 6
        disarm()
        d.poll()
        fact(f"wait: {what}: the switch waits, then is made once it is clear", r.status == 0 and held and held2 and d.mode() == 2,
             f"{r} held {held} {held2} mode {d.mode()}")
        d.tick_down()
        d.back()
        d.settle()
        d.tick_down()
    d.quiet()
    d.switch(2)
    d.w32(IN_QUEUED, 64)
    d.settle()
    d.advance(3000)
    d.poll()
    fact("wait: still not clear 2 s later: dropped, last result 11, nothing switched", d.mode() == 6 and d.sym("ut_pend") == 0
         and d.sym("ut_last") == 11, f"mode {d.mode()} pend {d.sym('ut_pend')} last {d.sym('ut_last')}")
    d.quiet()
    rd = d.read()
    fact("wait: READ says it (last 11)", rd.last == 11, repr(rd))
    # an accept that never went out: ut_rx called alone (as smp_rx does when ubx_send_ok leaves the reply out)
    body = struct.pack(">HBB", 0x0777, CMD, 1) + struct.pack(">BBH", 2, 0, 0)
    d.m.write(d.r.buf, body)
    d.m.flush()
    rp = d.r.buf + 0x1000
    d.r.run(lay["ut_rx"], d.r.buf, len(body), rp, 4, rp + 3)
    d.advance(100)
    d.poll()
    pend1 = d.sym("ut_pend")
    d.advance(60)
    d.poll()
    d.advance(400)
    d.poll()
    fact("wait: an accept never sent: dropped after 100 ms, last result 12, nothing switched", pend1 == 2 and d.sym("ut_pend") == 0
         and d.sym("ut_last") == 12 and d.mode() == 6, f"pend {pend1} -> {d.sym('ut_pend')} last {d.sym('ut_last')} mode {d.mode()}")
    del d
    gc.collect()


def to_temp(d, mode=2, lease=0):
    d.quiet()
    r = d.switch(mode, lease=lease)
    d.settle()
    d.tick_down()
    return r.status == 0 and d.mode() == mode and d.sym("ut_mode") == mode


def suspend(d):
    d.m.write(0xFC0B0144, struct.pack(">I", d.L(0xFC0B0144) | 0x100))
    d.m.flush()
    d.r.interrupt(0x100)


def part_ends(a, lay):
    d = Dev(a, lay)
    ok = to_temp(d)
    suspend(d)
    fact("ends: suspend (hook U): mode 6 again, not temporary, last 14", ok and d.mode() == 6 and d.sym("ut_mode") == 0
         and d.sym("ut_last") == 14 and d.sym("ut_back") == 6, f"mode {d.mode()} last {d.sym('ut_last')}")
    d.tick_down()
    ok = to_temp(d)
    d.r.call2(lay["usbfs_hand"], 1)                       # USB CONFIG's OVERBRIDGE row chosen (hook S's C side; the hook site: usbfs, usbcue4)
    hand = d.sym("ut_mode") == 0 and d.sym("ut_last") == 13
    d.settle()
    d.advance(60_000)
    d.poll()
    fact("ends: a USB CONFIG row chosen (hook S): not temporary, last 13, nothing switched back over it",
         ok and hand and d.mode() == 2 and d.sym("ut_pend") == 0, f"mode {d.mode()} last {d.sym('ut_last')}")
    d.r.call2(SELECT_MODE, 6)                             # (what the row's YES does next)
    d.tick_down()
    ok = to_temp(d, lease=2)
    d.advance(2 * 1500 - 10)
    d.poll()
    kept = d.mode() == 2
    d.advance(20)
    d.poll()
    d.settle()
    fact("ends: the lease runs out (2 s, no READ): back to 6, last 15", ok and kept and d.mode() == 6 and d.sym("ut_last") == 15
         and d.sym("ut_mode") == 0, f"kept {kept} mode {d.mode()} last {d.sym('ut_last')}")
    d.tick_down()
    ok = to_temp(d, lease=2)
    lease0 = d.read().lease
    for _ in range(4):
        d.advance(2000)
        rd = d.read()
        d.poll()
    fact("ends: READ renews the lease (8 s of READs every 1.3 s: still temporary)", ok and lease0 == 2 and d.mode() == 2
         and rd.lease == 2 and rd.flags & 1, f"lease {lease0} mode {d.mode()} {rd}")
    d.advance(3001)
    d.poll()
    d.settle()
    d.tick_down()
    d.w8(SETTING, 0)                                      # saved USB MIDI (mode 2), temporary OVERBRIDGE with a stream
    d.r.call2(SELECT_MODE, 2)
    d.tick_down()
    ok = to_temp(d, mode=6, lease=2)
    d.w32(OB_IN_ON, 1)                                    # a stream does not hold an expired lease (no owner left)
    refused = d.back()
    d.advance(3001)
    d.poll()
    d.settle()
    fact("ends: an Overbridge stream refuses SWITCH BACK (9) but not an expired lease (back to 2, last 15)", ok
         and refused.status == 4 and refused.reason == 9 and d.mode() == 2 and d.sym("ut_last") == 15,
         f"{refused} mode {d.mode()} last {d.sym('ut_last')}")
    d.quiet()
    d.w8(SETTING, 1)
    d.r.call2(SELECT_MODE, 6)
    d.tick_down()
    ok = to_temp(d, lease=2)
    d.w32(lay["smp_er_req"], 1)                           # a transfer does
    d.advance(3001)
    d.poll()
    d.settle()
    held = d.mode() == 2
    d.w32(lay["smp_er_req"], 0)
    d.advance(400)
    d.poll()
    d.settle()
    fact("ends: an expired lease waits for a transfer, then goes back", ok and held and d.mode() == 6, f"held {held} mode {d.mode()}")
    d.tick_down()
    # a full-speed SETUP while temporary: the automatic switch stays out
    ok = to_temp(d, mode=2)
    d.h.set_speed(0)
    d.h.get_descriptor(1, 18)
    fact("ends: a full-speed SETUP while temporary does not start the automatic switch", ok and d.mode() == 2
         and d.sym("usbfs_saved") == 0, f"mode {d.mode()} saved {d.sym('usbfs_saved')}")
    d.h.set_speed(2)
    del d
    gc.collect()


def part_note(a, lay):
    d = Dev(a, lay)

    def passes(n=3):
        for _ in range(n):
            d.r.run(lay["un_poll"], 0)
            d.advance(800)

    passes()
    c0 = [d.L(lay["un_count"] + 4 * k) for k in range(9)]
    ok = to_temp(d, mode=2)
    passes()
    c1 = [d.L(lay["un_count"] + 4 * k) for k in range(9)]
    fact("note: the temporary mode says its name (USB MIDI)", ok and c1[UN_BACK_MIDI] == c0[UN_BACK_MIDI] + 1
         and d.sym("un_last") == UN_BACK_MIDI and sum(c1) == sum(c0) + 1, f"{c0} -> {c1}")
    d.back()
    d.settle()
    d.tick_down()
    passes()
    c2 = [d.L(lay["un_count"] + 4 * k) for k in range(9)]
    fact("note: back: the saved mode's name (USB OVERBRIDGE)", c2[UN_BACK_OB] == c1[UN_BACK_OB] + 1
         and d.sym("un_last") == UN_BACK_OB and sum(c2) == sum(c1) + 1, f"{c1} -> {c2}")
    ok = to_temp(d, mode=5)
    passes()
    c3 = [d.L(lay["un_count"] + 4 * k) for k in range(9)]
    fact("note: SWITCH 5 says USB AUDIO/MIDI", ok and c3[UN_BACK_AM] == c2[UN_BACK_AM] + 1, f"{c2} -> {c3}")
    d.r.call2(lay["usbfs_hand"], 1)
    d.r.call2(SELECT_MODE, 6)
    passes()
    c4 = [d.L(lay["un_count"] + 4 * k) for k in range(9)]
    fact("note: a USB CONFIG row ending it says nothing (the menu shows it)", c4 == c3, f"{c3} -> {c4}")
    del d
    gc.collect()


def part_same(a, lay):
    ra = Dev(a, lay)
    ra.switch(2)
    ra.settle()
    rb = FS.Host(a.build, a.snapshot, lay, speed=2, mode=6)
    rb.m.write(SETTING, b"\x01")
    for va in (COUNTDOWN, IN_QUEUED):
        rb.m.write(va, bytes(4))
    rb.m.flush()
    rb.rig.call2(SELECT_MODE, 2)
    rb.m.write(FRAMES, struct.pack(">I", ra.L(FRAMES)))
    rb.m.flush()
    xa, xb = bytes(ra.m.uc.mem_read(0x4058E000, 0x2000)), bytes(rb.m.uc.mem_read(0x4058E000, 0x2000))
    regs_a, regs_b = bytes(ra.m.uc.mem_read(0xFC0B0140, 0x90)), bytes(rb.m.uc.mem_read(0xFC0B0140, 0x90))
    diff = [i for i, (x, y) in enumerate(zip(xa, xb)) if x != y]
    rdiff = [i for i, (x, y) in enumerate(zip(regs_a, regs_b)) if x != y]
    note("same: words that differ (stock's USB area, the controller)", [hex(0x4058E000 + i) for i in diff[:16]] + [hex(0xFC0B0140 + i) for i in rdiff[:8]])
    fact("same: the switch leaves stock's USB state and the controller exactly as stock's own mode switch does",
         not diff and not rdiff and ra.mode() == 2, ", ".join(f"{0x4058E000 + i:#x}:{xa[i]:02x}/{xb[i]:02x}" for i in diff[:12]))
    del ra, rb
    gc.collect()


# ---- a host sync's hold ends with mode 6 (usbfs.S usbfs_mode_hook, usbfs.c usbfs_ob_left)
HS_IN, HS_TEST, SEQ_PLAY, SEQ_STOP = 0x4013831C, 0x400256B8, 0x400D806A, 0x400D97CA
HS_KEPT, HS_LEFT, HS_STATE, HS_MARK_A, HS_MARK_B = 0x4058F884, 0x4464167C, 0x446416A8, 0x446416AC, 0x446416BC
CLOCK_BITS, PERIOD, PLAYING, PLAY_ARMED = 0x402A1330, 0x402A132C, 0x42C5B918, 0x42C4F90C
MODE_SITE, MODE_STOCK = 0x40006C28, bytes.fromhex("23c24058f2a8")
ROW_MIDI, ROW_AM = 0x40104DC2, 0x40104DF0             # USB CONFIG's USB MIDI and USB AUDIO/MIDI rows' YES


def value(d, fn, *args):
    """FN(ARGS)'s d0, run to its end"""
    why = d.r.run(fn, *args)
    if why != "returned":
        raise RuntimeError(f"{fn:#x} did not return: {why}")
    return d.m.uc.reg_read(d.r.K.UC_M68K_REG_D0) & 0xFFFFFFFF


def host_message(d, state, bpm=123):
    """one host sync message of STATE given to stock's own handler, as the audio interrupt does in mode 6"""
    body = struct.pack(">BBHIIbbH", 0xEC, 0x20, bpm * 120, 0xFFFFFFFF, 0, 0, state, 1).ljust(80, b"\0")
    d.m.write(d.r.buf + 0x8000, body)
    d.m.flush()
    value(d, HS_IN, d.r.buf + 0x8000, 0)


def in_charge(d, state):
    """a pattern playing by stock's PLAY, then a host in STATE, its next message kept and a phase marker pending"""
    value(d, SEQ_STOP, 0, 0)
    value(d, SEQ_PLAY, 0)
    host_message(d, state)
    for va, v in ((HS_KEPT, 0x40306050), (HS_MARK_A, 1), (HS_MARK_B, 1)):
        d.w32(va, v)
    return d.L(HS_STATE) == state and d.L(CLOCK_BITS) & 4 != 0 and value(d, HS_TEST) == (1 if state >= 2 else 0)


def transport(d):
    """what stock's STOP, PLAY and STOP leave in the playing word -> (0, 1, 0) when they work"""
    out = []
    for fn, args in ((SEQ_STOP, (0, 0)), (SEQ_PLAY, (0,)), (SEQ_STOP, (0, 0))):
        value(d, fn, *args)
        out.append(d.L(PLAYING))
    return tuple(out)


def ways_out(lay):
    """name -> (saved setting, the mode it goes to, what leaves mode 6)"""
    def force(d):
        d.w32(OB_IN_ON, 1)
        d.switch(2, flags=1)
        d.settle()

    def lease(d):
        d.advance(3001)
        d.poll()
        d.settle()

    def auto(d):
        d.h.set_speed(0)
        d.h.get_descriptor(1, 18)

    return {"SWITCH 2": (1, 2, lambda d: (d.switch(2), d.settle())),
            "FORCE over an Overbridge stream": (1, 2, force),
            "SWITCH BACK to a saved USB MIDI": (0, 2, lambda d: (d.back(), d.settle())),
            "the lease runs out": (0, 2, lease),
            "suspend (hook U)": (0, 2, suspend),
            "the automatic switch (a full-speed SETUP)": (1, 5, auto),
            "the USB CUE row": (1, 5, lambda d: value(d, lay["usbcue_choose"])),
            "stock's USB MIDI row": (1, 2, lambda d: value(d, ROW_MIDI)),
            "stock's USB AUDIO/MIDI row": (1, 5, lambda d: value(d, ROW_AM)),
            "stock's mode switch alone": (1, 2, lambda d: d.r.call2(SELECT_MODE, 2))}


def to_six(d, setting):
    """mode 6: saved (SETTING 1), or temporary over a saved USB MIDI with a 2 s lease (SETTING 0)"""
    d.quiet()
    d.h.set_speed(2)
    d.r.call2(d.lay["usbfs_hand"], setting)               # no temporary mode, no automatic switch left from before
    d.w8(SETTING, setting)
    d.r.call2(SELECT_MODE, 6 if setting else 2)
    d.tick_down()
    return d.mode() == 6 if setting else to_temp(d, mode=6, lease=2)


def part_host(a, lay):
    d = Dev(a, lay)
    ways = ways_out(lay)
    for what, (setting, goes, leave) in ways.items():
        bad = []
        for state in (1, 2, 3):
            ready = to_six(d, setting) and in_charge(d, state)
            before = (d.L(PLAYING), d.L(PLAY_ARMED), d.L(PERIOD))
            leave(d)
            held = [d.L(va) for va in (HS_KEPT, HS_LEFT, HS_STATE, HS_MARK_A, HS_MARK_B)] + [d.L(CLOCK_BITS) & 4]
            after = (d.L(PLAYING), d.L(PLAY_ARMED), d.L(PERIOD))
            went, test, keys = d.mode(), value(d, HS_TEST), transport(d)
            d.tick_down()
            if not (ready and went == goes and not any(held) and after == before and test == 0 and keys == (0, 1, 0)):
                bad.append(f"state {state}: ready {ready} mode {went} held {held} playing/armed/tempo {before} -> {after} "
                           f"test {test} STOP/PLAY/STOP {keys}")
        fact(f"host: {what}: in states 1, 2, 3 the hold ends, the pattern and the tempo untouched, PLAY and STOP work",
             not bad, "; ".join(bad))
    to_six(d, 1)
    ok = in_charge(d, 3)
    d.w32(HS_KEPT, 0)
    d.r.call2(SELECT_MODE, 6)
    fact("host: mode 6 chosen while in mode 6: the host stays in charge", ok and d.L(HS_STATE) == 3 and d.L(CLOCK_BITS) & 4,
         f"{ok} state {d.L(HS_STATE)} source {d.L(CLOCK_BITS)}")
    ours = bytes(d.m.uc.mem_read(MODE_SITE, 6))
    starts = bytes(d.m.uc.mem_read(struct.unpack(">I", ours[2:])[0], 6)) if ours[:2] == b"\x4e\xb9" else b""
    fact("host: the hook's site is a jsr to our code, which reads the mode word first", starts == b"\x20\x39" + struct.pack(">I", MODE),
         f"{ours.hex()} -> {starts.hex()}")
    ended = []
    for state in (1, 2, 3):                               # the control: stock's bytes back
        to_six(d, 1)
        in_charge(d, state)
        d.m.write(MODE_SITE, MODE_STOCK)
        d.m.flush()
        d.r.call2(SELECT_MODE, 2)
        ended.append((d.L(HS_STATE), d.L(CLOCK_BITS) & 4, transport(d)))
        d.m.write(MODE_SITE, ours)
        d.m.flush()
        d.tick_down()
        to_six(d, 1)
        host_message(d, 0)                                # the host lets go, for the next state
    note("host: stock's bytes at the site (state, source bit 2, STOP/PLAY/STOP) after mode 6 is left", ended)
    fact("host: with stock's bytes at the site the host stays in charge and in states 2 and 3 STOP and PLAY do nothing (the control)",
         [x[:2] for x in ended] == [(1, 4), (2, 4), (3, 4)] and all(len(set(x[2])) == 1 for x in ended[1:]), str(ended))
    del d
    gc.collect()
    # no host sync: the same RAM either way, the site itself and the dead stack left out; each from its own fresh machine
    rams = []
    for site in (ours, MODE_STOCK):
        d = Dev(a, lay)
        to_six(d, 1)
        d.m.write(MODE_SITE, site)
        d.m.flush()
        d.r.call2(SELECT_MODE, 2)
        ram = bytearray(d.m.uc.mem_read(0x40000000, 0x8000000))
        ram[MODE_SITE - 0x40000000:MODE_SITE - 0x40000000 + 6] = bytes(6)
        for top in (ST.STACK, ST.STACK2):
            ram[top - 0x40000000 - 0x1000:top - 0x40000000 + 0x40] = bytes(0x1040)
        rams.append((bytes(ram), bytes(d.m.uc.mem_read(0x80000000, 0x10000)), d.mode()))
        del d, ram
        gc.collect()
    diff = [hex(base + i) for base, x, y in ((0x40000000, rams[0][0], rams[1][0]), (0x80000000, rams[0][1], rams[1][1])) if x != y
            for i in range(len(x)) if x[i] != y[i]]
    fact("host: no host sync in use: mode 6 left with the hook and with stock's bytes gives the same RAM",
         not diff and rams[0][2] == rams[1][2] == 2, f"{len(diff)}: " + ", ".join(diff[:12]))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--parts", default="wire,refuse,wait,ends,note,same,host")
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    if "ut_rx" not in lay:
        print("USBTMP FAILED: ut_rx not in the layout")
        return 1
    parts = {"wire": part_wire, "refuse": part_refuse, "wait": part_wait, "ends": part_ends, "note": part_note, "same": part_same,
             "host": part_host}
    for n in [x for x in a.parts.split(",") if x]:
        print(f"[{n}]", flush=True)
        try:
            parts[n](a, lay)
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            import traceback
            traceback.print_exc()
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
        gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "usbtmp.json").write_text(json.dumps({"facts": FACTS, "notes": NOTES}, indent=1, default=str))
    print("USBTMP OK" if good else "USBTMP FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
