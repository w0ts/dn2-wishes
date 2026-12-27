"""RESTART (7D 03 command 10) and its second half, mt_rx_poll in the UI task (csrc/multitone/guestrx.c; Wishes 2.0.1,
Multitone stage 1 1.2.2), in the ColdFire emulator. Shared by scripts/emu_multitone_rx.py (stage 1's own receiver: the
stage-1 gate's `rx` step) and scripts/emu_mt_route.py (the Wishes guest's receiver: Wishes' gate step `mtroute`, and the
stage-1 gate's `rx` through --guest).

The receiver (the MIDI task) takes the request; the reset comes from a pass of the UI loop once 200 ms have passed (DMA
timer 0, DTCN0, 132 MHz). Here the request's own time (rx_restart_at) is set 200 ms back from DTCN0, or to DTCN0 itself
for "not yet". The reset is seen at the write of RCR SOFTRST (0x80 at 0xEC090000), which comes after mt1_panel_quiet: the
call is stopped there, and the three RAM words the reset clears (the kernel's mark, cached and uncached, and the
bootstrap's reboot marker) are put back, so the next case runs on the same machine.

  wait    a pass before the 200 ms: no reset, the request kept
  busy    the receiver at work (rx_busy 1: the MIDI task inside a 7D 03 request, as an INFO leaves it inside its root's
          +Drive read; emu_mt_route.py reads rx_busy at that read and checks it is 1), 200 ms passed: two passes, no
          reset, the request KEPT; the receiver free again: the next pass resets. (Wishes 2.0.0 and stage 1 1.2.1
          dropped the request at the first such pass: the host saw no restart and asked for the DN2 off and on.)
  held    the receiver held (Wishes: ERASE MOD DATA's lock; stage 1: its decision not taken yet): kept; released: reset
  opened  an install opened since the request (BEGIN2 taken, rx_on 1): the next pass cancels it (the word 0), no
          reset, and none after the install is closed
  (a kept request's word is nonzero, not 1: the pass writes rx_on - 1 there, all ones without an install)
  after   (the caller's own cases) after a slot install, after lamp writes: RESTART taken, 200 ms, the pass resets
"""

from __future__ import annotations

import struct

DTCN0 = 0xFC07000C                               # DMA timer 0's counter (guestrx.c RX_DTCN0)
WAIT = 132_000_000 // 5                          # guestrx.c RX_RESTART_WAIT: 200 ms
RCR = 0xEC090000                                 # RCR: SOFTRST is bit 7
MARK, UC_ALIAS, REBOOT_WORD = 0x47F0FF00, 0x08000000, 0x48000000   # mt.h MT_MARK, s1.h MT1_UC; the bootstrap's word
RESTART = 10


class Restart:
    """the cases above on MACHINE: MT(cmd, args) sends a 7D 03 request and returns its decoded reply, POLL() runs one
    pass of mt_rx_poll (as the UI loop calls it), SYM names rx_restart, rx_restart_at, rx_busy, rx_on"""

    def __init__(self, machine, sym: dict, mt, poll, check, prefix: str):
        self.machine, self.sym, self.mt, self.poll, self.check, self.prefix = machine, sym, mt, poll, check, prefix
        self.record: dict = {}

    def rd(self, name: str) -> int:
        return struct.unpack(">I", self.machine.read(self.sym[name], 4))[0]

    def wr(self, name: str, v: int) -> None:
        self.machine.write(self.sym[name], struct.pack(">I", v & 0xFFFFFFFF))

    def now(self) -> int:
        return struct.unpack(">I", bytes(self.machine.uc.mem_read(DTCN0, 4)))[0]

    def age(self, passed: bool) -> None:
        """the pending request's time: 200 ms (and a tick) before now, or now"""
        self.wr("rx_restart_at", self.now() - (WAIT + 1 if passed else 0))

    def one_pass(self) -> bool:
        """one pass of mt_rx_poll -> whether it made our soft reset (RCR SOFTRST written); the RAM it clears put back"""
        from unicorn import UC_HOOK_MEM_WRITE
        uc = self.machine.uc
        keep = {va: bytes(uc.mem_read(va, 4)) for va in (MARK, REBOOT_WORD)}
        seen: list[int] = []

        def on_rcr(u, acc, a, size, v, d):
            if v & 0x80:
                seen.append(v)
                u.emu_stop()
        h = uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=RCR, end=RCR + 3)
        try:
            self.poll()
        finally:
            uc.hook_del(h)
        if seen:
            for va, b in keep.items():
                uc.mem_write(va, b)
            try:
                uc.mem_write(MARK + UC_ALIAS, keep[MARK])
            except Exception:                    # noqa: BLE001 -- a harness without the alias mapped: the cached word
                pass
        return bool(seen)

    def request(self) -> int | None:
        return self.mt(RESTART).get("status")

    def run(self, hold, release, hold_what: str, open_install, close_install, open_what: str) -> None:
        """the four cases of the module's docstring (wait, busy, held, opened); HOLD()/RELEASE() hold the receiver,
        OPEN_INSTALL()/CLOSE_INSTALL() open one since the request"""
        p, rec = self.prefix, self.record
        # wait, then busy
        st = self.request()
        self.age(False)
        r_wait = self.one_pass()
        kept_wait = self.rd("rx_restart")
        self.age(True)
        self.wr("rx_busy", 1)
        r_b1 = self.one_pass()
        k_b1 = self.rd("rx_restart")
        r_b2 = self.one_pass()
        k_b2 = self.rd("rx_restart")
        self.wr("rx_busy", 0)
        r_free = self.one_pass()
        rec["busy"] = {"status": st, "wait": [r_wait, kept_wait], "busy": [r_b1, k_b1, r_b2, k_b2], "free": r_free}
        self.check(f"{p} RESTART taken (0); a pass before 200 ms: no reset, the request kept",
                   st == 0 and not r_wait and kept_wait == 1, str(rec["busy"]))
        self.check(f"{p} RESTART with a 7D 03 request at work at the 200 ms pass (rx_busy 1, the MIDI task inside its "
                   "+Drive read): two passes, no reset, the request KEPT (2.0.0 / 1.2.1 dropped it); the receiver "
                   "free: the next pass resets", not r_b1 and k_b1 and not r_b2 and k_b2 and r_free,
                   str(rec["busy"]))
        self.wr("rx_restart", 0)
        # held
        st = self.request()
        self.age(True)
        hold()
        r_h = self.one_pass()
        k_h = self.rd("rx_restart")
        release()
        r_rel = self.one_pass()
        rec["held"] = {"status": st, "held": [r_h, k_h], "released": r_rel}
        self.check(f"{p} RESTART, then the receiver held ({hold_what}): no reset, kept; released: the next pass "
                   "resets", st == 0 and not r_h and k_h and r_rel, str(rec["held"]))
        self.wr("rx_restart", 0)
        # opened
        st = self.request()
        o = open_install()
        self.age(True)
        r_o = self.one_pass()
        k_o = self.rd("rx_restart")
        on = self.rd("rx_on")
        close_install()
        r_o2 = self.one_pass()
        rec["opened"] = {"status": st, "open": o, "rx_on": on, "pass": [r_o, k_o], "after_close": r_o2}
        self.check(f"{p} RESTART, then an install opened ({open_what}): the next pass cancels it (no reset, the "
                   "request gone), and no pass after the install is closed resets", st == 0 and on == 1 and not r_o and k_o == 0 and not r_o2,
                   str(rec["opened"]))

    def after(self, what: str) -> bool:
        """RESTART now, 200 ms, one pass: -> it reset (checked as AFTER-WHAT)"""
        st = self.request()
        self.age(True)
        r = self.one_pass()
        self.record["after " + what] = {"status": st, "reset": r}
        self.check(f"{self.prefix} RESTART after {what}: taken (0), the pass after 200 ms resets", st == 0 and r,
                   str(self.record["after " + what]))
        self.wr("rx_restart", 0)
        return st == 0 and r
