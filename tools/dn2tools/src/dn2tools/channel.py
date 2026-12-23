"""The test channel's client: every command as a method, typed results (protocol.py), the build's
capabilities checked first so an older build or stock firmware gets a clear message, not a timeout.

    from dn2tools.unit import MidoUnit
    from dn2tools.channel import TestChannel
    ch = TestChannel(MidoUnit("Elektron Digitone II"))
    print(ch.info().label, ch.state().machine_types)
    png = ch.screen()                  # 1,024 bytes, column-major (screen.py decodes them)
"""

from __future__ import annotations

import struct

from . import protocol as P
from .unit import NoTestChannel, StatusError, Unit


class TestChannel:
    """the commands 33..43 over a Unit (the real one through mido, or the simulator)"""

    __test__ = False                             # pytest: not a test class

    def __init__(self, unit: Unit):
        self.unit = unit
        self._info: P.BuildInfo | None = None
        self._region: P.RegionInfo | None = None   # the region select_region chose (poke checks it before sending)

    # --- identity -------------------------------------------------------------------------------
    def info(self) -> P.BuildInfo:
        if self._info is None:
            self._info = P.parse_buildinfo(self.unit.call(P.BUILDINFO))
            if self._info.proto != 1:
                raise NoTestChannel(f"test channel protocol {self._info.proto}: this dn2tools speaks 1; update it")
        return self._info

    def identity(self, timeout_s: float = 5.0) -> P.BuildId | None:
        """remoteui-6: the build's identity, asked for and waited on until the unit has its CRC (it computes it
        in slices after the first ask: a fraction of a second, not measured on the unit yet). None from an
        older build; TimeoutError if the CRC is not ready in TIMEOUT_S."""
        waited = 0.0
        while True:
            i = P.parse_buildinfo(self.unit.call(P.BUILDINFO))
            if i.identity is None or i.identity.ready:
                return i.identity
            if waited >= timeout_s:
                raise TimeoutError(f"the unit's build CRC was not ready in {timeout_s} s "
                                   f"({i.identity.ticks} timer ticks spent so far)")
            self.unit.wait(0.1)
            waited += 0.1

    def require(self, cap: str) -> None:
        if not self.info().has(cap):
            raise NoTestChannel(f"the build on the unit ({self.info().label}) has no {cap}: flash a newer test build")

    # --- switches -------------------------------------------------------------------------------
    def switches(self) -> list[P.Switch]:
        self.require("SWITCH")
        return [P.parse_switch_info(self.unit.call(P.SWITCH, P.args_switch_info(k))) for k in range(self.info().switches)]

    def switch_values(self) -> list[int]:
        self.require("SWITCH")
        return P.parse_switch_values(self.unit.call(P.SWITCH, P.args_switch_get()))

    def set_switch(self, name: str, value: int) -> int:
        """-> the value the unit now holds; ValueError if the name is unknown or the value out of its bounds"""
        sw = {s.name.upper(): s for s in self.switches()}
        s = sw.get(name.upper())
        if s is None:
            raise ValueError(f"no switch {name!r} (the build's: {', '.join(sw) or 'none'})")
        if not s.min <= value <= s.max:
            raise ValueError(f"{s.name} takes {s.min}..{s.max}")
        d = self.unit.call(P.SWITCH, P.args_switch_set(s.index, value))
        return struct.unpack(">I", d[1:5])[0]

    # --- reads ----------------------------------------------------------------------------------
    def peek(self, address: int, length: int) -> bytes:
        self.require("PEEK")
        out = bytearray()
        while len(out) < length:
            n = min(128, length - len(out))
            d = self.unit.call(P.PEEK, P.args_peek(address + len(out), n))
            out += d[4:4 + n]
        return bytes(out)

    def counters(self, reset: bool = False) -> dict[str, int]:
        self.require("COUNTERS")
        return P.parse_counters(self.unit.call(P.COUNTERS, P.args_counters(reset)))

    def trace(self, since: int = 0) -> tuple[int, list[P.TraceEntry]]:
        """-> (the next SINCE, the entries since SINCE: the ring keeps the last 64)"""
        self.require("TRACE")
        out: list[P.TraceEntry] = []
        while True:
            total, first, entries = P.parse_trace(self.unit.call(P.TRACE, P.args_trace(since)))
            out += entries
            since = first + len(entries)
            if not entries or since >= total:
                return since, out

    def state(self) -> P.State:
        self.require("STATE")
        return P.parse_state(self.unit.call(P.STATE))

    # --- the screen -----------------------------------------------------------------------------
    def screen_hash(self, drawing: bool = False) -> tuple[int, bool]:
        """-> (a fresh frame's hash, whether it was whole); the frame stays on the unit for screen_chunks"""
        self.require("SCREEN")
        c = P.parse_screen(self.unit.call(P.SCREEN, P.args_screen(0xFF, drawing, fresh=True)))
        return c.hash, c.whole

    def screen(self, drawing: bool = False, fresh: bool = True) -> bytes:
        """-> the 1,024 bytes of the frame on the glass (or, DRAWING, the one being drawn): copied once, served in 8 chunks"""
        self.require("SCREEN")
        first = P.parse_screen(self.unit.call(P.SCREEN, P.args_screen(0, drawing, fresh)))
        if not first.whole:
            raise StatusError(P.SCREEN, P.OK, b"torn")
        data = bytearray(first.data)
        for k in range(1, first.chunks):
            c = P.parse_screen(self.unit.call(P.SCREEN, P.args_screen(k, drawing, False)))
            if c.seq != first.seq:                  # another reader took a new frame: start again
                return self.screen(drawing, True)
            data += c.data
        if P.fnv1a(bytes(data)) != first.hash:
            raise StatusError(P.SCREEN, P.OK, b"hash")
        return bytes(data)

    # --- arming and keys ------------------------------------------------------------------------
    def arm(self, destructive: bool = False) -> P.ArmState:
        self.require("ARM")
        self._region = None                         # a new arm starts with no region selected
        d = self.unit.call(P.ARM, P.args_arm_ask())
        nonce = struct.unpack(">I", d[:4])[0]
        return P.parse_arm(self.unit.call(P.ARM, P.args_arm_confirm(nonce, destructive)))

    def disarm(self) -> P.ArmState:
        self.require("ARM")
        self._region = None                         # the unit drops the selection with the arm
        return P.parse_arm(self.unit.call(P.ARM, P.args_disarm()))

    def arm_status(self) -> P.ArmState:
        """also keeps an armed unit armed (it counts as a command)"""
        self.require("ARM")
        return P.parse_arm(self.unit.call(P.ARM, P.args_arm_status()))

    def send_events(self, events: list[P.Event]) -> int:
        """-> events accepted; StatusError 3 not armed, 4 refused, 5 queue full"""
        self.require("KEY")
        return self.unit.call(P.KEY, P.args_key(events))[0]

    # --- the CPU profiler (43) --------------------------------------------------------------------
    def profile_status(self) -> P.ProfileStatus:
        self.require("PROFILE")
        return P.parse_profile_status(self.unit.call(P.PROFILE, P.args_profile_status()))

    def profile_start(self, rate_hz: int = 997, source: str = "timer") -> P.ProfileStatus:
        """-> the status after START; StatusError 6 (the reason in profile_status().why) if the timer cannot be
        used, 5 if one already runs"""
        self.require("PROFILE")
        src = {"timer": P.PROF_TIMER, "audio": P.PROF_AUDIO}[source]
        return P.parse_profile_status(self.unit.call(P.PROFILE, P.args_profile_start(src, rate_hz)))

    def profile_stop(self) -> P.ProfileStatus:
        self.require("PROFILE")
        return P.parse_profile_status(self.unit.call(P.PROFILE, P.args_profile_stop()))

    def profile_clear(self) -> P.ProfileStatus:
        self.require("PROFILE")
        return P.parse_profile_status(self.unit.call(P.PROFILE, P.args_profile_clear()))

    def profile_read(self, since: int = 0, until: int | None = None) -> list[P.Sample]:
        """-> the samples from SINCE to the end (or UNTIL), 12 a request"""
        self.require("PROFILE")
        out: list[P.Sample] = []
        while True:
            total, first, got = P.parse_profile_read(self.unit.call(P.PROFILE, P.args_profile_read(since)))
            end = total if until is None else min(total, until)
            out += got[:max(0, end - first)]
            since = first + len(got)
            if not got or since >= end:
                return out

    # --- the debug monitor (80, 2026-11-28; docs/design/system/debug-monitor.md) ----------------------------------------
    def mon_info(self) -> P.MonInfo:
        """-> what this build's monitor has (NoTestChannel when it has none: the capability bit MON in BUILDINFO)"""
        self.require("MON")
        return P.parse_mon_info(self.unit.call(P.MONITOR, P.args_mon_info()))

    def peek_any(self, address: int, length: int, *, sensitive: bool = False, window: int = 4) -> bytes:
        """-> LENGTH bytes from ADDRESS: RAM, SRAM, the TDM window, the peripheral registers (those with side effects need
        sensitive=True; the eSDHC data port and the interrupt controllers' IACK registers are never read). A long range is
        read in blocks of the build's block size (INFO max_peek, 148) with WINDOW requests in flight (the unit answers one
        at a time from the MIDI task; a window of 4 keeps its USB transfer descriptors free: usb-stall.md). StatusError
        (status 6) names the first block that could not be read."""
        info = self.mon_info()
        blocks = [(address + o, min(info.max_peek, length - o)) for o in range(0, length, info.max_peek)]
        out = bytearray()
        for lo in range(0, len(blocks), window):
            batch = blocks[lo:lo + window]
            replies = self.unit.call_many(P.MONITOR, [P.args_mon_peek([b], sensitive) for b in batch])
            for (a, n), d in zip(batch, replies):
                (status, data), = P.parse_mon_peek(d)
                if status:
                    raise StatusError(P.MONITOR, P.RANGE, f"{a:#010x}+{n}: {P.PEEK_STATUS.get(status, status)}".encode())
                out += data
        return bytes(out)

    def peek_many(self, ranges: list[tuple[int, int]], *, sensitive: bool = False) -> list[bytes]:
        """-> one bytes a range, many small reads packed into as few requests as fit (8 ranges, 151 bytes a reply); a range
        that cannot be read raises StatusError. For state dumps of scattered words."""
        out: list[bytes] = []
        batch: list[tuple[int, int]] = []

        def flush() -> None:
            if not batch:
                return
            for (a, n), (s, data) in zip(batch, P.parse_mon_peek(self.unit.call(P.MONITOR, P.args_mon_peek(batch, sensitive)))):
                if s:
                    raise StatusError(P.MONITOR, P.RANGE, f"{a:#010x}+{n}: {P.PEEK_STATUS.get(s, s)}".encode())
                out.append(data)
            batch.clear()
        for a, n in ranges:
            if len(batch) == P.MON_PEEK_RANGES or 1 + sum(2 + m for _, m in batch) + 2 + n > 151:
                flush()
            batch.append((a, n))
        flush()
        return out

    def select_region(self, name: str) -> P.RegionInfo:
        """ARMED with the destructive flag: name the region POKE may write ("" or "NONE" clears it): SCRATCH (the monitor's own),
        STOCKRAM (stock's BSS and heap), SRAM (stock's fast SRAM), KITS, PATTERNS, PROJECT (project data: the reply's `.saved`
        says the next SAVE may write it to the +Drive). One at a time; a selection ends at DISARM, the auto-disarm, REMOTE
        CONTROL off and 60 s after the last poke. The regions are listed in mon_info().regions."""
        self.require("MON")
        if name.upper() in ("", "NONE"):
            self._region = None
            P.parse_mon_select(self.unit.call(P.MONITOR, P.args_mon_select(0)))
            return P.RegionInfo(0, 0, "NONE")
        g = self.mon_info().region(name)
        sel = P.parse_mon_select(self.unit.call(P.MONITOR, P.args_mon_select(g.id)))
        self._region = P.RegionInfo(g.id, sel.flags, g.name, sel.ranges)
        return self._region

    def poke(self, address: int, data: bytes) -> bytes:
        """ARMED with the destructive flag, INSIDE THE SELECTED REGION (select_region first; refused here before anything
        is sent when none is selected or the address is outside it): write 1..16 bytes; -> the bytes that were there.
        StatusError 3 not armed, 4 refused (the never-writable list: flash, boot, stock's image, our code, peripherals),
        6 outside the selected region, 8 none selected or it expired. Logged in the unit's TRACE and the monitor's log."""
        self.require("MON")
        g = getattr(self, "_region", None)
        if g is None:
            raise ValueError("POKE needs a region: select_region('SCRATCH' | 'STOCKRAM' | 'SRAM' | 'KITS' | 'PATTERNS' | 'PROJECT') first")
        if not g.contains(address, len(data)):
            raise ValueError(f"{address:#010x}+{len(data)} is outside the selected region {g.name}: {g.ranges}")
        return P.parse_mon_poke(self.unit.call(P.MONITOR, P.args_mon_poke(address, data)))[1]

    def call(self, function: int, *args: int, timeout_s: float = 2.0) -> P.CallResult:
        """ARMED with the destructive flag: run FUNCTION(*args) (up to 4 words) in the unit's UI task (a stock function or
        one of ours); -> the result (d0, a0, the ticks it took). Queued, then polled; TimeoutError if it does not
        return in TIMEOUT_S: it may be hung, the unit then needs a power cycle (nothing can stop a call)."""
        self.require("MON")
        P.parse_mon_call(self.unit.call(P.MONITOR, P.args_mon_call(function, args)))
        waited = 0.0
        while True:
            r = P.parse_mon_callres(self.unit.call(P.MONITOR, P.args_mon_callres()))
            if r.state in (3, 4):
                return r
            if waited >= timeout_s:
                raise TimeoutError(f"call {function:#010x} did not return in {timeout_s} s (state {r.state_text})")
            self.unit.wait(0.05)
            waited += 0.05

    def dump(self, dump_id: int | str, arg: int = 0) -> P.Dump:
        """-> the dump's fields with names, types, values and the addresses they came from (Dump.as_dict()). Builds the
        block on the unit, reads its chunks (128 bytes each), checks the hash. DUMP_IDS names them; dump(0) is the directory."""
        self.require("MON")
        did = P.DUMP_IDS[dump_id.upper()] if isinstance(dump_id, str) else dump_id
        first = P.parse_mon_dump_chunk(self.unit.call(P.MONITOR, P.args_mon_dump(did, arg, 0, True)))
        blob = bytearray(first.data)
        for ch in range(1, first.chunks):
            c = P.parse_mon_dump_chunk(self.unit.call(P.MONITOR, P.args_mon_dump(did, arg, ch)))
            if c.hash != first.hash:                # rebuilt in between by another reader: start again
                return self.dump(did, arg)
            blob += c.data
        if len(blob) != first.length or P.fnv1a(bytes(blob)) != first.hash:
            raise StatusError(P.MONITOR, P.OK, b"dump hash")
        return P.parse_dump(bytes(blob))

    def dsp_peek(self, address: int, words: int = 1, *, kind: int = 0, timeout_s: float = 1.0) -> list[int]:
        """the read-only DSP mailbox: the DSP copies WORDS (1..7) of its memory at ADDRESS (DSP address) into the reply;
        shows the DSP only if it reaches its service point (the DSP's link counters say whether it does). StatusError 2
        when this build has no mailbox; StatusError 5 (BUSY) when no answer came in TIMEOUT_S (on builds before 2026-12-12's
        monitor fix, every peek while the 2.0 loader runs: its page replaced the answer before READ)."""
        self.require("MON")
        self.unit.call(P.MONITOR, P.args_mon_dsp(1, kind, address, words))
        waited = 0.0
        while True:
            try:
                d = self.unit.call(P.MONITOR, P.args_mon_dsp(2))
                return list(struct.unpack(">8I", d[4:36]))[1:1 + words]
            except StatusError as e:
                if e.status != P.BUSY or waited >= timeout_s:
                    raise
            self.unit.wait(0.02)
            waited += 0.02

    def dsp_regs(self) -> dict[str, int]:
        """the DSP's PCSTKP, PCSTK (the top of the hardware PC stack), I6, I7, I12, LADDR and CURLCNTR as the service point sees them, only
        READ (nothing popped or written: the PC stack and the loop stack stay as they were)"""
        w = self.dsp_peek(0, 7, kind=2)
        return dict(zip(("pcstkp", "pcstk", "i6", "i7", "i12", "laddr", "curlcntr"), w))

    def dsp_stack(self, words: int = 21) -> dict:
        """the DSP's call stack AT ITS SERVICE POINT (once a block, in the per-block hook): the registers (dsp_regs) and WORDS raw words of
        the software stack from I7 up (the older frames are above I7; each CALL (db) frame holds the caller's frame pointer and return
        words), with their DSP addresses. `code` lists the words that fall in the DSP's code ranges (a return address, or a pointer):
        a heuristic, the raw words are the evidence. It says nothing about a DSP that is hung or never reaches the service point (no answer:
        TimeoutError / StatusError 5): then DUMP LINK's counters are."""
        regs = self.dsp_regs()
        raw: list[tuple[int, int]] = []
        for k in range((words + 6) // 7):
            for j, w in enumerate(self.dsp_peek(28 * k, 7, kind=1)):
                raw.append((regs["i7"] + 28 * k + 4 * j, w))
        raw = raw[:words]
        code = [(a, w) for a, w in raw if any(lo <= w < hi for lo, hi in P.DSP_CODE_SW)]
        return {"regs": regs, "stack": raw, "code": code}

    def mon_log(self, since: int = 0) -> tuple[int, list[P.MonLogEntry]]:
        """-> (the next SINCE, the pokes and calls since SINCE): address and value of each"""
        self.require("MON")
        out: list[P.MonLogEntry] = []
        while True:
            total, first, entries = P.parse_mon_log(self.unit.call(P.MONITOR, P.args_mon_log(since)))
            out += entries
            since = first + len(entries)
            if not entries or since >= total:
                return since, out
