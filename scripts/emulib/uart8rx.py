"""UART8's receiver, polled: the panel controller's messages for the early keys driver (nobs2 B0, section 2.3).

On the DN2 the panel's microcontroller talks to the ColdFire over UART8. Stock receives through eDMA channel 34 into a
ring (digikit's emu/panelin.py feeds that ring and raises vector 154); the early driver (csrc/multitone/early/, B1)
reads the receiver itself before stock starts: USR bit 0 (RxRDY), then URB. digikit forces USR to 0x0D (RxRDY,
TxRDY, TxEMP) on every read, so a polled reader there reads garbage at once. This model, installed by a harness after
the machine is built (it is opt-in: stock's own path is not changed), gives the receiver's side of USR and URB:

- bytes arrive on the wire at the times the harness gives (`feed(at, data)`, in the units of the harness's clock,
  `BYTE_TICKS` apart: 64 us a byte at 156,250 baud on DMA timer 0's 132 MHz, `DTCN0` 0xFC07000C, stage 1's own
  clock);
- a byte that has arrived waits in the receive FIFO (`FIFO` deep [I: the MCF5441x UART's receiver holds 4 bytes,
  three in its FIFO and one in its shift register]); a byte arriving with the FIFO full is lost and USR bit 4
  (OE, overrun) is set until UCR's "reset error status" (misc field 0b100, `0x40`) or "reset receiver" (`0x20`, which
  also empties the FIFO);
- USR bit 0 (RxRDY) while the FIFO holds a byte, bit 1 (FFULL) while it is full; a read of URB pops the oldest byte
  (an empty FIFO reads its last byte again, as a register would [I]).
USR's other bits are left as the machine (or a transmitter model installed before this one) set them: install this
after `emu_panel_quiet.Uart8` when both are used.

Messages (digikit emu/panelin.py, `display-path.md`): a header `(tag << 4) | channel`; tag 0x2 one byte, a channel's
button state bitmask; tag 0x3 one byte, a signed encoder delta; tag 0x7 eight bytes. `buttons()` and `encoder()`
build them.
"""

from __future__ import annotations

import struct
from collections import deque

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

UART8 = 0xEC070000
USR, UCR, URB = UART8 + 0x04, UART8 + 0x08, UART8 + 0x0C
DTCN0 = 0xFC07000C
BYTE_TICKS = 8_448                     # 64 us a byte x 132 MHz
FIFO = 4
RXRDY, FFULL, OE = 0x01, 0x02, 0x10
UCR_MISC = 0x70
UCR_RESET_RX, UCR_RESET_ERR = 0x20, 0x40
TAG_BUTTON, TAG_ENCODER, TAG_BLOCK = 0x2, 0x3, 0x7


def buttons(channel: int, mask: int) -> bytes:
    """one channel's button state (bit n: button n held)"""
    if not 0 <= channel <= 0x0F or not 0 <= mask <= 0xFF:
        raise ValueError("channel 0..15, mask a byte: %r %r" % (channel, mask))
    return bytes([(TAG_BUTTON << 4) | channel, mask])


def encoder(channel: int, delta: int) -> bytes:
    """one encoder turned DELTA detents (a signed byte)"""
    if not 0 <= channel <= 0x0F or not -128 <= delta <= 127:
        raise ValueError("channel 0..15, delta a signed byte: %r %r" % (channel, delta))
    return bytes([(TAG_ENCODER << 4) | channel, delta & 0xFF])


def dtcn0_clock(uc):
    """DMA timer 0's count, as the machine's memory holds it (the harness moves it)"""
    def now() -> int:
        return struct.unpack(">I", bytes(uc.mem_read(DTCN0, 4)))[0]
    return now


class Uart8Rx:
    """the receiver (module text). `clock()` -> the current time in the units `feed` uses."""

    def __init__(self, m, clock=None, byte_ticks: int = BYTE_TICKS, fifo: int = FIFO) -> None:
        self.m = m
        self.uc = m.uc
        self.clock = clock or dtcn0_clock(self.uc)
        self.byte_ticks = byte_ticks
        self.depth = fifo
        self.wire: deque[tuple[int, int]] = deque()       # (arrival time, byte), in order
        self.fifo: deque[int] = deque()
        self.last = 0
        self.overrun = False
        self.lost: list[int] = []
        self.popped: list[int] = []
        self.free_at = 0

    def feed(self, at: int, data: bytes) -> None:
        """DATA starts on the wire at AT (or when the bytes before it are through), one byte each `byte_ticks`"""
        t = max(at, self.free_at)
        for b in data:
            t += self.byte_ticks
            self.wire.append((t, b))
        self.free_at = t

    def _arrive(self) -> None:
        now = self.clock()
        while self.wire and self.wire[0][0] <= now:
            _, b = self.wire.popleft()
            if len(self.fifo) >= self.depth:
                self.overrun = True
                self.lost.append(b)
            else:
                self.fifo.append(b)

    def usr_bits(self) -> int:
        self._arrive()
        return (RXRDY if self.fifo else 0) | (FFULL if len(self.fifo) >= self.depth else 0) | (OE if self.overrun
                                                                                                else 0)

    def pop(self) -> int:
        self._arrive()
        if self.fifo:
            self.last = self.fifo.popleft()
            self.popped.append(self.last)
        return self.last

    def command(self, ucr: int) -> None:
        misc = ucr & UCR_MISC
        if misc == UCR_RESET_ERR:
            self.overrun = False
        elif misc == UCR_RESET_RX:
            self.fifo.clear()
            self.overrun = False

    def install(self) -> "Uart8Rx":
        mmio = getattr(self.m, "mmio", None)

        def on_usr(u, acc, a, size, v, d):
            cur = u.mem_read(USR, 1)[0] & ~(RXRDY | FFULL | OE)
            val = cur | self.usr_bits()
            if mmio is not None and USR in mmio:              # digikit forces USR from m.mmio on its own read hook
                mmio[USR] = val << 24 | (mmio[USR] & 0xFFFFFF)
            u.mem_write(USR, bytes([val]))

        def on_urb(u, acc, a, size, v, d):
            u.mem_write(URB, bytes([self.pop()]))

        def on_ucr(u, acc, a, size, v, d):
            self.command(v & 0xFF if size == 1 else (v >> (8 * (size - 1))) & 0xFF)

        self.uc.hook_add(UC_HOOK_MEM_READ, on_usr, begin=USR, end=USR)
        self.uc.hook_add(UC_HOOK_MEM_READ, on_urb, begin=URB, end=URB)
        self.uc.hook_add(UC_HOOK_MEM_WRITE, on_ucr, begin=UCR, end=UCR)
        return self

    def summary(self) -> dict:
        return {"popped": bytes(self.popped).hex(), "lost": bytes(self.lost).hex(), "left_on_wire": len(self.wire),
                "in_fifo": len(self.fifo), "overrun": self.overrun}
