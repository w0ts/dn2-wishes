"""The shell's primitives (layer 1) over a TestChannel. Reads work on every build; the monitor's (peek_any, dump, dsp, log,
ring, fault) and the write side (select, poke, call) need a build with the debug monitor (capability MON, docs/design/system/debug-monitor.md).

    peek / peek_any / peek_many   PEEK (test channel), or the monitor's: any readable range, scattered words
    sym, decode, watch            names, named layouts, change reports
    arm / disarm / select / poke / call
                                  the write side: armed WITH the destructive flag, a region selected first; the host refuses a
                                  poke outside the selected region before sending; the unit enforces the never-writable list
    dsp(peek|regs|stack), dump, log, ring, fault   the monitor's read layer
    ask                           one read-only test-channel command (info, counters, state, tlm, usbbox, mt_info)
"""

from __future__ import annotations

import struct
from collections.abc import Callable
from dataclasses import dataclass

from . import collectors as C
from . import layouts as L
from . import protocol as P
from .layouts import Layout
from .symtab import SymTable
from .unit import NoTestChannel, StatusError

NO_MONITOR = "not supported by this build: it has no debug monitor (BUILDINFO capability MON); flash a newer test build"


class NotSupported(Exception):
    pass


@dataclass(frozen=True)
class Change:
    t: float
    address: int
    old: bytes
    new: bytes


class Session:
    def __init__(self, ch, syms: SymTable, layouts: dict[str, Layout]):
        self.ch, self.syms, self.layouts = ch, syms, layouts

    # --- reads ------------------------------------------------------------------------------------
    def addr(self, text: str | int) -> int:
        return text if isinstance(text, int) else self.syms.resolve(text)

    def peek(self, where: str | int, length: int = 4) -> bytes:
        a = self.addr(where)
        if not 1 <= length <= 4096:
            raise ValueError("PEEK length 1..4096")
        if not C.in_peek_range(a, length):
            raise ValueError(f"{a:#010x}+{length} is outside what PEEK serves (0x40000000..0x48000000, DDR window "
                             f"0x80000000..0x80010000, TDM window 0x4E6E7100..0x4E6E8100)")
        return self.ch.peek(a, length)

    def peek_fmt(self, where: str | int, fmt: str) -> int:
        c, w = L.FMT[fmt]
        return struct.unpack(">" + c, self.peek(where, w))[0]

    def sym(self, text: str) -> list[tuple[str, int]]:
        """a name or address -> [(name, address)]; part of a name: the matches"""
        try:
            a = self.addr(text)
            return [(self.syms.name_of(a) or "?", a)]
        except ValueError:
            return self.syms.search(text)

    def decode(self, layout: str, base: str | int | None = None) -> list[tuple[str, int, int]]:
        lay = self.layouts.get(layout)
        if lay is None:
            raise ValueError(f"no layout {layout!r} (have: {', '.join(sorted(self.layouts))})")
        return L.decode_at(lay, self.peek, self.syms.resolve, None if base is None else self.addr(base))

    def watch(self, where: str | int, length: int, every_ms: int, for_s: float,
              emit: Callable[[Change], None]) -> list[Change]:
        """poll every EVERY_MS for FOR_S seconds (the unit's clock: virtual on the simulator); emit each change"""
        a, u = self.addr(where), self.ch.unit
        last, out, t0 = self.peek(a, length), [], u.clock()
        emit(Change(0.0, a, last, last))
        while u.clock() - t0 < for_s:
            u.wait(every_ms / 1000.0)
            now = self.peek(a, length)
            if now != last:
                c = Change(round(u.clock() - t0, 3), a, last, now)
                out.append(c)
                emit(c)
                last = now
        return out

    def ask(self, name: str) -> dict:
        u = self.ch.unit
        asks = {"info": lambda: C.buildinfo_of(self.ch), "counters": self.ch.counters,
                "state": lambda: C.state_of(self.ch), "tlm": lambda: C.meter_of(u),
                "usbbox": lambda: C.usbbox_of(u), "mt_info": lambda: C.multitone_of(u)}
        if name not in asks:
            raise ValueError(f"ask: {', '.join(asks)}")
        return asks[name]()

    # --- the monitor ---------------------------------------------------------------------------------
    def has_monitor(self) -> bool:
        try:
            return self.ch.info().has("MON")
        except (NoTestChannel, StatusError, ValueError):
            return False

    def _need_monitor(self, what: str) -> None:
        if not self.has_monitor():
            raise NotSupported(f"{what}: {NO_MONITOR}")

    def mon_info(self) -> P.MonInfo:
        self._need_monitor("info")
        return self.ch.mon_info()

    def peek_any(self, where: str | int, length: int, sensitive: bool = False) -> bytes:
        self._need_monitor("peek_any")
        return self.ch.peek_any(self.addr(where), length, sensitive=sensitive)

    def peek_many(self, ranges: list[tuple[str | int, int]], sensitive: bool = False) -> list[bytes]:
        self._need_monitor("peek_many")
        return self.ch.peek_many([(self.addr(a), n) for a, n in ranges], sensitive=sensitive)

    def dump(self, which: str | int, arg: int = 0) -> P.Dump:
        self._need_monitor("dump")
        return self.ch.dump(which, arg)

    def dsp(self, what: str, where: str | int = 0, words: int = 1):
        self._need_monitor("dsp")
        if what == "regs":
            return self.ch.dsp_regs()
        if what == "stack":
            return self.ch.dsp_stack(words if words > 1 else 21)
        if what == "peek":
            return self.ch.dsp_peek(self.addr(where), words)
        raise ValueError("dsp peek ADDR [WORDS] | regs | stack [WORDS]")

    def log(self, since: int = 0) -> tuple[int, list[P.MonLogEntry]]:
        self._need_monitor("log")
        return self.ch.mon_log(since)

    def ring(self, last: int | None = 40) -> dict:
        from . import framering
        return framering.read_ring(self.ch, last)

    def fault(self) -> P.Dump:
        return self.dump("FAULT")

    # --- the write side: armed + destructive, a region, and never before the checks -----------------
    def arm(self, destructive: bool = False) -> P.ArmState:
        return self.ch.arm(destructive)

    def disarm(self) -> P.ArmState:
        self.ch._region = None
        return self.ch.disarm()

    def selected(self) -> P.RegionInfo | None:
        return getattr(self.ch, "_region", None)

    def _need_destructive(self, what: str) -> None:
        st = self.ch.arm_status()
        if not (st.armed and st.destructive):
            raise NotSupported(f"{what}: not armed with the destructive flag: run `arm destructive` first (nothing was sent)")

    def select(self, name: str) -> P.RegionInfo:
        self._need_monitor("select")
        self._need_destructive("select")
        return self.ch.select_region(name)

    def poke(self, where: str | int, data: bytes) -> tuple[bytes, P.RegionInfo]:
        """-> (the old bytes, the region). Refused HERE, nothing sent, unless armed destructive, a region is selected and the
        bytes lie inside it (TestChannel.poke); the unit then checks the never-writable list again."""
        self._need_monitor("poke")
        self._need_destructive("poke")
        g = self.selected()
        old = self.ch.poke(self.addr(where), data)
        return old, g

    def call(self, where: str | int, args: list[int]) -> P.CallResult:
        self._need_monitor("call")
        self._need_destructive("call")
        return self.ch.call(self.addr(where), *args)
