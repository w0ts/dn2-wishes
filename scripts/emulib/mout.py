"""Stock's MIDI-out task's passes on the coupled emulator, observed (2026-12-03, csrc/livectl/rt.c,
docs/design/live-control/live-control.md "Real time").

Stock 1.12's MIDI-out task (prio 8, entry 0x4012ac88, queue 0x445ff870) sends the sequencer's MIDI out and, with
live control's real-time push on, our notes and playhead. The coupled emulator runs it by itself: the UI slice runs
the RTOS, which switches to the task once a message is posted and the UI waits (measured: the task's code runs
outside any harness call). MidiOut only watches: every message posted to the queue (0x40001896), and every pass
the task makes, from its wait's return (0x4012aca4, d0 the message) to its next wait call (0x4012ac9e). While a pass
runs, `current` is its number (-1 otherwise), so a caller's own hooks can tell which pass sent what.

(A first version ran the passes itself after each period: the task then handled every message twice, once there and
once in the UI slice, and its note-off list and note entries went wrong: null reads, passes that never ended.)"""

from __future__ import annotations

import struct

from unicorn import UC_HOOK_CODE
from unicorn import m68k_const as K

Q_MOUT = 0x445FF870
POST = 0x40001896                       # (queue, message)
WAKE = 0x4012ACA4                       # the wait's return: addq #4,%sp; d0 the message
WAIT_CALL = 0x4012AC9E                  # jsr 0x40001928: the next wait (reached from the loop head 0x4012ac98)
FRAMES = 0x4058F8D4


class MidiOut:
    def __init__(self, c) -> None:
        self.c = c
        self.posts: list[dict] = []
        self.passes: list[dict] = []
        self.current = -1
        c.uc.hook_add(UC_HOOK_CODE, self._on_post, begin=POST, end=POST)
        c.uc.hook_add(UC_HOOK_CODE, self._on_wake, begin=WAKE, end=WAKE)
        c.uc.hook_add(UC_HOOK_CODE, self._on_wait, begin=WAIT_CALL, end=WAIT_CALL)

    def _at(self) -> dict:
        return {"period": self.c.blocks, "frames": self.c.long(FRAMES)}

    def _on_post(self, uc, address, size, user) -> None:
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        q, msg = struct.unpack(">II", bytes(uc.mem_read(sp + 4, 8)))
        if q == Q_MOUT:
            typ, now = struct.unpack(">I4xI", bytes(uc.mem_read(msg, 12)))
            self.posts.append(dict(self._at(), msg=msg, type=typ, now=now))

    def _on_wake(self, uc, address, size, user) -> None:
        msg = uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFFFFFF
        typ, now = struct.unpack(">I4xI", bytes(uc.mem_read(msg, 12)))
        self.current = len(self.passes)
        self.passes.append(dict(self._at(), n=self.current, msg=msg, type=typ, now=now))

    def _on_wait(self, uc, address, size, user) -> None:
        if self.current >= 0:
            self.passes[self.current]["end_period"] = self.c.blocks
        self.current = -1
