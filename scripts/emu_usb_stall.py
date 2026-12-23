"""The USB SysEx stall (docs/research/coldfire/usb-stall.md, 2026-11-26): the gate step `usbstall`.

    emu_usb_stall.py --build BUILD.syx --snapshot SNAP --work DIR [--parts rx,tx,box,panel] [--stock-image SEC3]

Stock 1.12's USB MIDI path in the emulator, where the controller is not modelled: the few registers its send path and
its watchdog read are modelled here (ENDPTPRIME / ENDPTFLUSH read 0: done at once; FRINDEX 0xfc0b014c is this script's
clock, 8 microframes a millisecond; ENDPTNAK as written). USB is brought up by stock's own SET_CONFIGURATION path
0x400044b8; interrupts reach the running code as the CPU delivers them (an exception frame on its stack, PC at the USB
interrupt's bottom half 0x40006e9a with its latched status 0x4058f284); the 4 ms tick 0x4000713e (the prio-10 task) is
called on a stack of its own. Every SysEx the host sends goes into stock's receive parser 0x4011f3c0 as that bottom half
hands it over; the MIDI task's own steps (its copy 0x4011f234, release 0x4011f1b8) are called as its loop calls them.
The waits on 0x4664c37c, 0x4664c804 and 0x4058f350 are real here (digikit's `unblock` would fake them).

  rx     (stock's receive path; the build's fix when it has one, csrc/livectl/usbrx.c, else stock's behaviour recorded)
         cut      F0 + 400 bytes, no F7, then a whole message: the cut one's blocks left marked
         lone F7  a whole message then a lone F7: the same message posted twice
         full     129 whole messages never taken: the 129th waits on 0x4664c37c inside the interrupt (stock), or is
                  left out (the fix)
         mixed    two messages interleaved three bytes at a time (two senders on one port): blocks left marked, posts
  tx     a host that reads nothing (no transfer ever completes): live control's pushes (lc_push) never spin or wait in
         stock's sender, they stop when a descriptor or the ring runs short (counted); our replies (smp_rx) likewise;
         stock's own sender spins until its watchdog (the control), and the watchdog and the 4 ms tick bring it back
  box    39 USBBOX (sub 0, sub 1) through smp_rx: its words against the memory it reads
  lease  live control outlives stock's watchdog trip (a host that pauses reading IN 50 ms: state 0, then 1 again);
         ENDPTCTRL1 0 or state 0 over a second ends it; CUE SET 76 reaches lc_rx through smp_rx (2026-12-01)
  panel  [TEMPO] held: the meter at a second (2026-12-01), at 6 s the black box's lines on the glass; let go: gone
Exit 0 and "USBSTALL OK" when every fact holds (WORK/usbstall.json, PNGs).
"""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_modulation as EM  # noqa: E402

FACTS: dict[str, bool] = {}
NOTES: dict[str, object] = {}

USB_RX, COPY, RELEASE = 0x4011F3C0, 0x4011F234, 0x4011F1B8
BITMAP, BLOCKS, BLK = 0x4664C384, 0x4664E810, 160
SEM_MSG, EV_BLK, POOL_EV = 0x4664C37C, 0x4664C804, 0x4058F350
SEM_WAIT, EV_WAIT, POST = 0x400013A6, 0x4000141A, 0x40001896
SYSEX_SEND, CONFIGURE, BOTTOM, TICK4 = 0x401236D2, 0x400044B8, 0x40006E9A, 0x4000713E
STATUS = 0x4058F284
SPINS = {0x400047A2: "ring full", 0x40004774: "ring wrap", 0x40005792: "free dTD still active"}
STACK, STACK2 = 0x46A00000, 0x46A0F000
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])
TEMPO = (1, 0)


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def note(what: str, v) -> None:
    NOTES[what] = v
    print(f"  ... {what}: {v}", flush=True)


def pack7(b: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(b), 7):
        g = b[i:i + 7]
        out.append(sum(0x40 >> k for k, x in enumerate(g) if x & 0x80))
        out += bytes(x & 0x7F for x in g)
    return bytes(out)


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


def ours(seq: int, cmd: int, args: bytes = b"") -> bytes:
    return HDR + pack7(struct.pack(">HB", seq, cmd) + args) + b"\xf7"


def sysex(n: int, fill: int = 0x11, end: bool = True) -> bytes:
    body = bytes([0x00, 0x20, 0x3C, 0x7D, 0x01]) + bytes([fill]) * (n - 7)
    return b"\xf0" + body + (b"\xf7" if end else bytes([fill]))


class Rig:
    """the build on the snapshot, the USB controller's few registers modelled, the waits real"""

    def __init__(self, a, lay):
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
        from unicorn import m68k_const as K
        self.K = K
        self.lay = lay
        m = self.m = EM.machine(a.build, a.snapshot)
        self.fr = 0x100
        self.spin_hits: dict[int, int] = {}
        self.waits: list[tuple] = []
        self.posts: list[int] = []
        self.sent: list[bytes] = []
        self.capture = False                       # True: stock's sender captured and returned (a host reading)
        skip = m.ev.get("unblock_skip")
        if skip is not None:
            skip.update({SEM_MSG, EV_BLK, POOL_EV})
        uc = m.uc

        def rd(uc_, access, address, size, value, user):
            if address == 0xFC0B014C:
                uc_.mem_write(address, struct.pack(">I", self.fr & 0x3FFF))
            elif address in (0xFC0B01B0, 0xFC0B01B4):
                uc_.mem_write(address, bytes(4))
        uc.hook_add(UC_HOOK_MEM_READ, rd, begin=0xFC0B0140, end=0xFC0B01CF)

        def spin(uc_, address, size, user):
            n = self.spin_hits.get(address, 0) + 1
            self.spin_hits[address] = n
            if n % 2000 == 0:
                uc_.emu_stop()
        for va in SPINS:
            uc.hook_add(UC_HOOK_CODE, spin, begin=va, end=va)

        def at_wait(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            sem = struct.unpack(">I", bytes(uc_.mem_read(sp + 4, 4)))[0]
            if sem in (SEM_MSG, EV_BLK, POOL_EV) and struct.unpack(">i", bytes(uc_.mem_read(sem, 4)))[0] <= 0:
                self.waits.append((hex(sem), hex(m.long(0x4664BCDC))))
                uc_.emu_stop()
        for va in (SEM_WAIT, EV_WAIT):
            uc.hook_add(UC_HOOK_CODE, at_wait, begin=va, end=va)

        def at_post(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            q, item = struct.unpack(">II", bytes(uc_.mem_read(sp + 4, 8)))
            if q == 0x445F03E0:
                self.posts.append(item)
        uc.hook_add(UC_HOOK_CODE, at_post, begin=POST, end=POST)

        def at_send(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            buf, n = struct.unpack(">II", bytes(uc_.mem_read(sp + 4, 8)))
            self.sent.append(bytes(uc_.mem_read(buf, n)) if 0 < n < 4096 else b"")
            if self.capture:
                uc_.reg_write(K.UC_M68K_REG_D0, 1)
                uc_.reg_write(K.UC_M68K_REG_PC, struct.unpack(">I", bytes(uc_.mem_read(sp, 4)))[0])
                uc_.reg_write(K.UC_M68K_REG_A7, sp + 4)
        uc.hook_add(UC_HOOK_CODE, at_send, begin=SYSEX_SEND, end=SYSEX_SEND)
        # 128 KiB: the bytes fed to stock's receiver at the start (at most 400 B here), the copied message at +64 KiB.
        # (2.0, 2026-12-15: 256 KiB no longer fitted between the build's RAM claims: the C renderer grew to 0x8bfa4 B
        # and the widest gap left is 0x2405c B, emulib/machine.py _free_gap.)
        self.buf = m.alloc(0x20000)
        m.flush()

    # ---- the machine
    def L(self, va):
        return self.m.long(va)

    def sym(self, name):
        return self.m.long(self.lay[name])

    def run(self, fn, *args, budget=4_000_000):
        """FN(ARGS) from the snapshot's context -> 'returned' or why it stopped"""
        K, uc, m = self.K, self.m.uc, self.m
        self.spin_hits.clear()
        self.waits.clear()
        m.write(STACK, struct.pack(">I", m.ret) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
        uc.reg_write(K.UC_M68K_REG_A7, STACK)
        uc.reg_write(K.UC_M68K_REG_A6, 0)
        m.flush()
        uc.emu_start(fn, m.ret, count=budget)
        return self.why()

    def resume(self, budget=4_000_000):
        uc = self.m.uc
        self.spin_hits.clear()
        self.waits.clear()
        uc.emu_start(uc.reg_read(self.K.UC_M68K_REG_PC), self.m.ret, count=budget)
        return self.why()

    def why(self):
        pc = self.m.uc.reg_read(self.K.UC_M68K_REG_PC)
        if pc == self.m.ret:
            return "returned"
        if self.waits:
            return f"waits on {self.waits[-1][0]}"
        hit = [SPINS[va] for va, k in self.spin_hits.items() if k >= 2000]
        return f"spins ({', '.join(hit)})" if hit else f"stopped at {pc:#x}"

    def interrupt(self, bits, into_running=False):
        K, uc, m = self.K, self.m.uc, self.m
        m.write(STATUS, struct.pack(">I", bits))
        m.flush()
        if into_running:
            sp = uc.reg_read(K.UC_M68K_REG_A7) - 8
            uc.mem_write(sp, struct.pack(">II", 0x40000000 | (uc.reg_read(K.UC_M68K_REG_SR) & 0xFFFF),
                                         uc.reg_read(K.UC_M68K_REG_PC)))
            uc.reg_write(K.UC_M68K_REG_A7, sp)
            uc.reg_write(K.UC_M68K_REG_PC, BOTTOM)
            return
        uc.mem_write(STACK2, struct.pack(">II", 0x40002000, m.ret))
        uc.reg_write(K.UC_M68K_REG_A7, STACK2)
        uc.emu_start(BOTTOM, m.ret, count=5_000_000)

    def call2(self, fn, *args):
        K, uc, m = self.K, self.m.uc, self.m
        ctx = uc.context_save()
        uc.mem_write(STACK2, struct.pack(">I", m.ret) + b"".join(struct.pack(">I", x) for x in args))
        uc.reg_write(K.UC_M68K_REG_A7, STACK2)
        uc.emu_start(fn, m.ret, count=5_000_000)
        uc.context_restore(ctx)

    # ---- the USB path
    def rx(self, data: bytes):
        self.m.write(self.buf, data)
        return self.run(USB_RX, self.buf, len(data), budget=60_000_000)

    def take(self, slot):
        """the MIDI task's steps for one posted message: copy, release"""
        out = self.buf + 0x10000
        self.run(COPY, out, slot)
        return self.run(RELEASE, slot)

    def used(self):
        return sum(bin(self.L(BITMAP + 4 * k)).count("1") for k in range(32))

    def dtd_free(self):
        n, p, seen = 0, self.L(0x4058F364), set()
        while p and 0x80000200 <= p < 0x80000A00 and p not in seen:
            seen.add(p)
            n += 1
            p = self.L(p + 52)
        return n

    def words(self):
        return {"state": self.L(0x4058F220), "queued": self.L(0x4058F224), "woff": self.L(0x4058F228),
                "rx_posted": self.L(0x4058F234), "free_dtd": self.dtd_free(), "blocks": self.used(),
                "sx_sem": self.L(SEM_MSG)}

    def usb_up(self):
        self.run(CONFIGURE, 1)
        self.m.write(0xFC0B0178, struct.pack(">I", 1 << 17))
        self.fr += 8
        self.interrupt(1 << 24)
        return self.words()


# ---------------------------------------------------------------- rx
def part_rx(a, lay):
    fixed = "ubx_status_hook" in lay
    note("the build carries the receive fix (usbrx.c)", fixed)
    r = Rig(a, lay)
    # cut, then a whole one
    r.rx(sysex(400, 0x44, end=False))
    r.rx(sysex(13, 0x55))
    posts = list(r.posts)
    for s in posts:
        r.take(s)
    left = r.used()
    note("cut: blocks left marked after every posted message was taken", left)
    if fixed:
        fact("cut: a SysEx cut by the next one leaves no block marked", left == 0, str(left))
        fact("cut: counted (ubx_abandoned)", r.sym("ubx_abandoned") == 1, str(r.sym("ubx_abandoned")))
    del r
    gc.collect()
    # lone F7
    r = Rig(a, lay)
    r.rx(sysex(13, 0x31))
    r.rx(b"\xf7")
    note("lone F7: posts", [hex(p) for p in r.posts])
    if fixed:
        fact("lone F7: the message posted once", len(r.posts) == 1 and r.sym("ubx_lone_f7") == 1,
             f"{[hex(p) for p in r.posts]}, ubx_lone_f7 {r.sym('ubx_lone_f7')}")
    del r
    gc.collect()
    # 129 never taken
    r = Rig(a, lay)
    n, res = 0, "returned"
    for _ in range(129):
        res = r.rx(sysex(13, 0x66))
        if res != "returned":
            break
        n += 1
    note("full: messages handed over before the receive path stopped", n)
    note("full: the 129th", res)
    if fixed:
        fact("full: no wait inside the interrupt, the 129th left out", n == 129 and r.sym("ubx_full_drops") == 1
             and len(r.posts) == 128, f"{n} handed, {res}, drops {r.sym('ubx_full_drops')}, posts {len(r.posts)}")
        before = r.used()
        r.take(r.posts[0])
        r.rx(sysex(13, 0x67))
        fact("full: once one is taken, the next is posted again", len(r.posts) == 129 and r.used() == before,
             f"posts {len(r.posts)}, blocks {before} -> {r.used()}")
    del r
    gc.collect()
    # interleaved
    r = Rig(a, lay)
    x, y = sysex(40, 0x37), sysex(40, 0x48)
    for p in (x[:12], y[:12], x[12:], y[12:]):
        r.rx(p)
    posts = list(r.posts)
    for s in set(posts):
        r.take(s)
    note("mixed: posts, blocks left after taking them", ([hex(p) for p in posts], r.used()))
    if fixed:
        fact("mixed: one post, no block left", len(posts) == 1 and r.used() == 0, f"{len(posts)}, {r.used()}")


# ---------------------------------------------------------------- tx
def part_tx(a, lay):
    r = Rig(a, lay)
    w = r.usb_up()
    fact("tx: USB up through stock's SET_CONFIGURATION", w["state"] == 1 and w["rx_posted"] == 2, str(w))
    body = r.buf + 0x1000
    pushed, res = 0, "returned"
    for k in range(60):
        r.m.write(body, bytes([0, 0, 0xAF, 0, 1, 0, 0, 0, 1, 2, 60, 100, 6, 0]))
        res = r.run(lay["lc_push"], body, 14)
        if res != "returned":
            break
        d0 = r.m.uc.reg_read(r.K.UC_M68K_REG_D0)
        if d0 != 1:
            break
        pushed += 1
        r.fr += 8
    w = r.words()
    fact("tx: our pushes never spin or wait in stock's sender (a host reading nothing)", res == "returned", res)
    fact("tx: they stop with a descriptor to spare, counted", pushed < 31 and w["free_dtd"] >= 1
         and r.sym("ubx_push_skips") >= 1, f"{pushed} sent, {w}, skips {r.sym('ubx_push_skips')}")
    note("tx: pushes sent before the stop, words", (pushed, w))
    # our reply, the pool short
    req = ours(0x0101, 39, b"\x00")
    r.m.write(r.buf, req)
    before = r.sym("ubx_reply_skips")
    res = r.run(lay["smp_rx"], r.buf, len(req), 2)
    fact("tx: our reply never spins or waits either, left out and counted", res == "returned"
         and r.sym("ubx_reply_skips") == before + 1, f"{res}, skips {before} -> {r.sym('ubx_reply_skips')}")
    # the control: stock's own sender
    msg = HDR + bytes([0x11]) * 93 + b"\xf7"
    for _ in range(40):                            # (until the ring or the descriptors run out)
        r.m.write(r.buf, msg)
        res = r.run(SYSEX_SEND, r.buf, len(msg), 0, 2)
        if res != "returned":
            break
        r.fr += 8
    fact("tx (control): stock's own sender spins or waits with the host reading nothing", res != "returned", res)
    note("tx (control): stock's sender", (res, r.words()))
    steps = []
    for _ in range(4):
        r.fr += 8 * 60
        r.interrupt(1 << 24, into_running=True)
        res = r.resume()
        steps.append(("watchdog", res, r.words()["state"]))
        if res == "returned":
            break
        r.call2(TICK4)
        res = r.resume()
        steps.append(("tick", res, r.words()["queued"]))
        if res == "returned":
            break
    note("tx (control): the watchdog and the tick", steps)
    fact("tx (control): stock's watchdog gives up on the host (state 0) and its sender returns", res == "returned"
         and any(s[0] == "watchdog" and s[2] == 0 for s in steps), str(steps))


# ---------------------------------------------------------------- box
def part_box(a, lay):
    r = Rig(a, lay)
    r.usb_up()
    r.capture = True                               # a host reading: stock's sender captured, done at once
    for k in range(3):
        r.rx(sysex(13, 0x20 + k))                  # (three messages in, never taken: SX 125, 3 blocks)
    req = ours(0x0202, 39, b"\x00")
    r.m.write(r.buf, req)
    res = r.run(lay["smp_rx"], r.buf, len(req), 2)
    rep = r.sent[-1] if r.sent else b""
    body = unpack7(rep[6:-1]) if rep[:6] == HDR else b""
    ok = res == "returned" and len(body) >= 4 + 156 and body[2] == 39 | 0x80 and body[3] == 0
    fact("box: USBBOX answers 156 bytes, status 0", ok, f"{res}, {len(body)} bytes {body[:6].hex()}")
    if not ok:
        return
    import usb_snapshot as US                      # (the host's decoder: scripts/usb_snapshot.py)
    got = US.summary(body[4:])
    w = r.words()
    note("box: summary", got)
    fact("box: its words are the memory's", got["magic"] == "UBX1" and got["usb_state"] == w["state"]
         and got["rx_posted"] == w["rx_posted"] and got["dtd_free"] == w["free_dtd"] and got["queued"] == w["queued"]
         and got["sx_blocks"] == w["blocks"] and got["sx_sem"] == w["sx_sem"], f"{got} vs {w}")
    fact("box: the last message in is this request (ours, 39)", got["last_in"]["cmd"] == 39
         and got["last_in"]["kind"] == "ours" and got["rx"] >= 1, str(got["last_in"]))
    req = ours(0x0203, 39, b"\x01")
    r.m.write(r.buf, req)
    r.run(lay["smp_rx"], r.buf, len(req), 2)
    body = unpack7(r.sent[-1][6:-1])
    h = US.history(body[4:])
    note("box: history", h[-5:])
    fact("box: sub 1 lists the messages, the newest last", len(body) == 4 + 4 + 128 and h and h[-1]["cmd"] == 39
         and h[-1]["len"] == len(req) and h[-1]["kind"] == "ours", f"{len(body)} bytes, {h[-3:]}")


# ---------------------------------------------------------------- lease
def part_lease(a, lay):
    """2026-12-01 (jank on the batch build: LIVE STATUS push 0 / lease 0 a third of the time, status 4, JANK NOT
    CONNECTED): a host that pauses reading IN for 50 ms trips stock's watchdog (0x4058f220 1 -> 0, back to 1 when the
    host polls again). Live control must outlive that pause; and every live command reaches lc_rx through smp_rx."""
    r = Rig(a, lay)
    r.usb_up()
    r.m.write(lay["set_remote"], b"\x01")
    r.m.flush()
    r.capture = True                               # a host reading: stock's sender captured, done at once

    def ask(seq, cmd, args=b""):
        req = ours(seq, cmd, args)
        r.m.write(r.buf, req)
        n0 = len(r.sent)
        res = r.run(lay["smp_rx"], r.buf, len(req), 2)
        rep = r.sent[-1] if len(r.sent) > n0 else b""
        body = unpack7(rep[6:-1]) if rep[:6] == HDR else b""
        return res, body

    def lc_on():
        return r.m.read(lay["lc_on"], 1)[0]

    res, body = ask(0x0301, 44, b"\x01\x01")
    fact("lease: LIVE ON answers, push 1, lease 10 s", res == "returned" and len(body) > 6 and body[3] == 0
         and body[5] == 1 and body[6] == 10, f"{res} {body[:8].hex()}")
    r.run(lay["lc_poll"])
    fact("lease: a UI pass keeps it on", lc_on() == 1, str(lc_on()))
    # the host stops reading IN: one reply pending (never completed), 60 ms, stock's watchdog
    r.capture = False
    msg = HDR + bytes([0x11]) * 20 + b"\xf7"
    r.m.write(r.buf, msg)
    r.run(SYSEX_SEND, r.buf, len(msg), 0, 2)
    r.m.write(0xFC0B0178, bytes(4))                # ENDPTNAK: the host not polling IN
    r.m.flush()
    r.fr += 8 * 60
    r.interrupt(1 << 24)
    st0 = r.words()["state"]
    fact("lease: stock's watchdog trips on the paused host (state 0)", st0 == 0, str(r.words()))
    note("lease: after the trip: ENDPTCTRL1, SysEx on, frames, lc_at", (hex(r.L(0xFC0B01C4)), r.L(0x446488D0), r.L(0x4058F8D4), r.L(lay["lc_at"])))
    passes = []
    for _ in range(3):                             # three UI passes while the host is away (well under a second)
        r.run(lay["lc_poll"])
        passes.append(lc_on())
    note("lease: lc_on over the UI passes with state 0", passes)
    # the host polls again: the watchdog's next tick brings state back to 1
    r.m.write(0xFC0B0178, struct.pack(">I", 1 << 17))
    r.m.flush()
    r.fr += 8
    r.interrupt(1 << 24)
    st1 = r.words()["state"]
    r.call2(TICK4)
    r.run(lay["lc_poll"])
    r.capture = True
    res, body = ask(0x0302, 44, b"\x00")
    push, left = (body[5], body[6]) if len(body) > 6 else (None, None)
    note("lease: state back, LIVE STATUS push / lease", (st1, push, left))
    fact("lease: live control outlives a 60 ms pause of the host's reading (push 1)", st1 == 1 and push == 1
         and passes == [1, 1, 1], f"state {st1}, push {push}, lease {left}, passes {passes}")
    res, body = ask(0x0303, 64)
    fact("lease: JANK OPEN after the pause: status 0, not 4", len(body) > 3 and body[3] == 0, body[:6].hex())
    # USB gone for real (ENDPTCTRL1 0: a bus reset / not configured): live control ends at the next pass, as before
    r.m.write(0xFC0B01C4, bytes(4))
    r.m.flush()
    r.run(lay["lc_poll"])
    gone = lc_on()
    r.m.write(0xFC0B01C4, struct.pack(">I", 0x00C800C8))
    r.m.flush()
    fact("lease: USB not configured (ENDPTCTRL1 0) ends it at the next pass", gone == 0, str(gone))
    # a state 0 that lasts past the grace (the host gone without a reset): ended too
    ask(0x0304, 44, b"\x01\x01")
    r.m.write(0x4058F220, bytes(4))
    r.m.flush()
    t0 = r.L(0x4058F8D4)
    r.run(lay["lc_poll"])
    kept = lc_on()
    r.m.write(0x4058F8D4, struct.pack(">I", t0 + 1500 + 2))
    r.m.flush()
    r.run(lay["lc_poll"])
    fact("lease: state 0 for over a second ends it (kept {}, then {})".format(kept, lc_on()), kept == 1 and lc_on() == 0)
    r.m.write(0x4058F220, struct.pack(">I", 1))
    r.m.write(0x4058F8D4, struct.pack(">I", t0))
    r.m.flush()
    # CUE SET 76 is routed to lc_rx by smp_rx (status 2 would be smp_rx's "not mine")
    ask(0x0305, 44, b"\x01\x01")
    res, body = ask(0x0320, 76, b"")
    fact("lease: CUE SET 76 reaches lc_rx through smp_rx (status 0, the cue's 6 bytes)", len(body) == 4 + 6
         and body[3] == 0, body.hex())


# ---------------------------------------------------------------- panel
def part_panel(a, lay, work):
    import emu_mix_overview as MO
    r = MO.Rig(a.build, a.snapshot, work)
    r.lay = lay
    r.p.press_for(TEMPO, 200)
    big = r.long("mtr_big")
    g1 = r.shot("usbstall_1_held")
    fact("panel: [TEMPO] held a second: the meter while held (restored 2026-12-01, 97d39f71; 6 s the box)", big == 1,
         str(big))
    d0 = r.long("ubx_draws")
    r.p.press_for(TEMPO, 560)                      # 6.3 s in all, still held
    g2 = r.shot("usbstall_2_blackbox")
    d1 = r.long("ubx_draws")
    lit = sum(sum(row) for row in g2[10:]) if g2 else 0
    fact("panel: held 6 s: the black box drawn over the page", d1 > d0 and r.long("mtr_box") == 1 and g2 != g1
         and lit > 100, f"draws {d0} -> {d1}, {lit} px lit")
    r.p.release_for(TEMPO, 120)
    g3 = r.shot("usbstall_3_gone")
    fact("panel: let go: the box gone", r.long("mtr_big") == 0 and r.long("mtr_box") == 0
         and g3 != g2, str(r.long("mtr_big")))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--parts", default="rx,tx,box,lease,panel")
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    if "ubx_req" not in lay:
        print("USBSTALL FAILED: ubx_req not in the layout")
        return 1
    parts = {"rx": lambda: part_rx(a, lay), "tx": lambda: part_tx(a, lay), "box": lambda: part_box(a, lay), "lease": lambda: part_lease(a, lay),
             "panel": lambda: part_panel(a, lay, work)}
    for n in [x for x in a.parts.split(",") if x]:
        print(f"[{n}]", flush=True)
        try:
            parts[n]()
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
        gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "usbstall.json").write_text(json.dumps({"facts": FACTS, "notes": NOTES}, indent=1, default=str))
    print("USBSTALL OK" if good else "USBSTALL FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
