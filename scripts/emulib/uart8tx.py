"""UART8's transmitter on a snapshot machine: the panel link's wire, and stock's TX-done interrupt when the wire has it.

On the DN2 the ColdFire sends the panel its bytes over UART8, through eDMA channel 35 from stock's 4 KiB ring
(0x4000220c's sender; the TX-done interrupt, vector 155 at 0x40001e7c, does the ring's bookkeeping: busy 0x4058E5BC
cleared, or the queued bytes chained). digikit (emu/edma.py) runs a transfer's whole major loop at the SERQ write and
queues the interrupt, but hands it over only in stock's free-space wait (0x4000221c) and the idle spins: code of ours
that waits for the link to go quiet (mt1_panel_quiet, csrc/multitone/msg.c: busy 0, then USR TxEMP) never gets it,
and digikit forces USR to 0x0D (TxEMP always set). Measured 2026-11-28 on ui1200M (scripts/emu_safemode_question.py,
the NO answer): mt1_panel_quiet entered with interrupts on (SR 0x2010) and busy 1; the TX-done interrupt, taken 319
times before, never came in 2,000,000 polls, so the wait ran to its poll bound (DMA timer 0 reads 0 there: it never
moves on that machine) and past the harness's budget. On the unit it comes as soon as the IPL allows.

This model (opt-in, like uart8rx.py: installed by a harness after the machine and its Panel are built) gives the
transmitter as emulib/../emu_panel_quiet.py's Uart8 does for stage 1, on the snapshot's own instruction clock (the
timers' `ips`, so the wire keeps the unit's proportion to the timers the firmware reads):

- every byte the eDMA moves (each SERQ's transfer, counted by digikit's channel) and every byte written to UDR8
  (0xEC07000C) goes out on the wire one after the other, `BYTE_US` (64 us at 156,250 baud) each;
- a transfer's completion interrupt is due when the eDMA has handed UART8 its last byte (one byte left on the wire, in
  the shifter); it is taken at the first boundary at or after that time where the IPL allows it, wherever the CPU is
  (an exact-deadline event of digikit's `spin`, as the SSI0 model is); digikit's own hand-overs (the free-space wait,
  the idle spins) are held to the same time, never earlier;
- USR (0xEC070004) reads TxEMP (bit 3) only when the last byte is off the wire; its other bits stay as digikit set
  them (install uart8rx.Uart8Rx after this one when both are used).

The clock inside a step is the step's start plus the fast stepper's blocks run so far in that step (digikit
`_FastStepper`, the Panel's `fast=True`); outside a fast step (a counted run, or between steps) it is the last
boundary's.
"""

from __future__ import annotations

from collections import deque

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

USR8, UDR8 = 0xEC070004, 0xEC07000C
SERQ = 0xFC044018                      # eDMA set enable request (digikit emu/edma.py)
TXEMP = 0x08
BYTE_US = 64                           # one byte, 10 bits at 156,250 baud


class Uart8Tx:
    """the transmitter (module text): an async event source for digikit's spin (`step`, `service`)"""

    coalesce = False

    def __init__(self, m, ch, ips: float) -> None:
        self.m, self.uc, self.ch = m, m.uc, ch
        self.per_byte = max(1, round(BYTE_US * ips / 1_000_000))
        self.free_at = 0                                # the last byte off the wire
        self.irq_at: deque[int] = deque([0] * ch.pending)   # each queued completion's time (a snapshot's: due now)
        self.seen = ch.bytes
        self.t0 = 0                                     # the last boundary (a step's start, or a service)
        self.steps0 = -1                                # the fast stepper's step count then (-1: not in a step)
        self.bytes = 0
        self.delivered = 0
        self._orig_deliver = ch.deliver
        ch.deliver = self._deliver                      # digikit's own hand-overs, held to the wire's time

    # --- time -----------------------------------------------------------------------------------------------------
    def _mark(self, done, in_step: bool) -> None:
        st = getattr(self.m, "_fast_stepper_obj", None)
        self.t0 = int(done)
        self.steps0 = (st.steps if st is not None else 0) if in_step else -1

    def now(self) -> int:
        st = getattr(self.m, "_fast_stepper_obj", None)
        if st is not None and self.steps0 >= 0 and st.steps == self.steps0 + 1:   # inside the step that began at t0
            return self.t0 + int(st.blocks * st.per_block)
        return self.t0

    def _send(self, n: int) -> int:
        """N bytes onto the wire behind those before -> the time the eDMA has handed UART8 the last of them"""
        self.free_at = max(self.free_at, self.now()) + n * self.per_byte
        self.bytes += n
        return self.free_at - self.per_byte

    def left(self) -> int:
        """bytes not yet off the wire"""
        return max(0, -(-(self.free_at - self.now()) // self.per_byte))

    # --- the interrupt --------------------------------------------------------------------------------------------
    def _deliver(self) -> bool:
        """hand the CPU the oldest completion if it is due and the IPL allows -> taken"""
        if not self.irq_at or not self.ch.pending or self.irq_at[0] > self.now():
            return False
        before = self.ch.pending
        taken = self._orig_deliver()
        if self.ch.pending < before:
            self.irq_at.popleft()
            self.delivered += 1
        return taken

    def step(self, done, remaining=None):
        self._mark(done, True)
        due = [t for t in (self.irq_at[0] if self.irq_at and self.ch.pending else None,
                           self.free_at if self.free_at > done else None) if t is not None]
        if not due:
            return remaining
        nxt = min(due)
        step = nxt - int(done) if nxt > done else self.per_byte    # due but masked: asserted, tried again soon
        return max(1, step if remaining is None else min(step, remaining))

    def service(self, done) -> None:
        self._mark(done, False)
        self._deliver()                                 # one at a time: the handler runs before the next

    # --- the registers --------------------------------------------------------------------------------------------
    def install(self) -> "Uart8Tx":
        mmio = getattr(self.m, "mmio", None)

        def on_serq(u, acc, a, size, v, d):             # (after digikit's own hook: its transfer has run)
            n = self.ch.bytes - self.seen
            self.seen = self.ch.bytes
            if n > 0:
                self.irq_at.append(self._send(n))

        def on_udr(u, acc, a, size, v, d):
            self._send(1)

        def on_usr(u, acc, a, size, v, d):              # (after digikit's forced value: this one wins)
            val = (u.mem_read(USR8, 1)[0] & ~TXEMP) | (TXEMP if self.left() == 0 else 0)
            if mmio is not None and USR8 in mmio:
                mmio[USR8] = val << 24 | (mmio[USR8] & 0xFFFFFF)
            u.mem_write(USR8, bytes([val]))

        self.uc.hook_add(UC_HOOK_MEM_WRITE, on_serq, begin=SERQ, end=SERQ)
        self.uc.hook_add(UC_HOOK_MEM_WRITE, on_udr, begin=UDR8, end=UDR8)
        self.uc.hook_add(UC_HOOK_MEM_READ, on_usr, begin=USR8, end=USR8)
        return self

    def summary(self) -> dict:
        return {"per_byte": self.per_byte, "bytes": self.bytes, "delivered": self.delivered,
                "pending": self.ch.pending, "left": self.left()}


def install(panel) -> Uart8Tx:
    """the transmitter on PANEL's machine (emulib.panel.Panel), added to the events its settle runs"""
    m = panel.m.m
    ch = panel.m.ev.get("edma_tx") if hasattr(panel.m, "ev") else None
    if ch is None:
        raise SystemExit("no eDMA UART channel in this machine (ev['edma_tx']): no transmitter to model")
    tx = Uart8Tx(m, ch, panel.timers.sources[0].ips).install()
    panel.events = tuple(panel.events) + (tx,)
    return tx
