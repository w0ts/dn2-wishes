"""MATRIX EDIT (command 88) and MATRIX NOTICE (89, a push): the wire, pure Python and no I/O (csrc/matrix/mxedit.c is the
firmware's side, docs/design/modulation/matrix-edit.md the spec; tests/test_mxedit.py holds the three together).

Framed as the test channel's (protocol.encode / decode), but not the test channel's: every Wishes 2.0 build answers it,
REMOTE CONTROL on or off. It edits a sound's modulation routes in RAM, as the unit's own popups do (saved with the
project by the next SAVE). All numbers big-endian.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from . import protocol as P

MXEDIT, MXNOTICE = P.MXEDIT, P.MXNOTICE
MX_LIST, MX_ADD, MX_DEPTH, MX_MUTE, MX_REMOVE, MX_NOTICES = range(6)
MX_VERSION = 1
MX_ACTIVE = 255                                   # LIST's / an edit's track: the active one
MX_NO_CHECK = 0xFF                                # an edit's base generation: no check
MX_NONE, MX_TOP = 0x4000, 0x7FFE                  # a depth: none (DEPTH removes), the top
MX_LEASE_MAX = 3600
MX_SOURCES = ("LFO1", "LFO2", "LFO3", "ENV1", "ENV2")
MX_REASONS = {0: "done", 1: "a MIDI track (or no sound)", 2: "destination not offered to this source",
              3: "an LFO control: only as that LFO's first route, and its DEST is in use", 4: "ENV2 / LFO 4 into its own knobs",
              5: "full (LFO pool 11, 8 heard, 4 an envelope, 16 the record)", 6: "the route is there already",
              7: "no such route", 8: "a first route into an LFO control cannot be muted", 9: "the record is not read yet",
              10: "the record is locked", 11: "the record or the table is full", 12: "a DN2 popup is open on that track",
              13: "stale generation", 14: "dropped: the kit changed", 15: "not now (ERASE MOD DATA)"}
MX_FLAGS = {"lfo4": 0x01, "not_editable": 0x02, "not_read": 0x04, "locked": 0x08, "popup": 0x10, "converted": 0x20,
            "notices": 0x40}
MX_STATUS = {P.OK: "ok (an edit: queued)", P.ARGS: "bad arguments", P.BUSY: "ask again (queue full, or the list not made yet)",
             P.RANGE: "not now (ERASE MOD DATA)"}
MX_HEAD = 27                                      # LIST's bytes before the routes


def _mx_edit(op: int, track: int, src: int, dest: int, rest: bytes) -> bytes:
    if not (0 <= track <= 15 or track == MX_ACTIVE) or not 0 <= src < len(MX_SOURCES) or not 1 <= dest <= 255:
        raise ValueError(f"track {track}, source {src}, destination {dest}: out of range")
    return bytes([op, track, src, dest]) + rest


def _mx_gen(gen: int) -> int:
    if not (0 <= gen <= 254 or gen == MX_NO_CHECK):
        raise ValueError(f"generation {gen}: 0..254, or 0xFF for no check")
    return gen


def args_mx_list(track: int = MX_ACTIVE) -> bytes:
    return bytes([MX_LIST, track])


def args_mx_add(track: int, src: int, dest: int, depth: int, gen: int = MX_NO_CHECK) -> bytes:
    if not 0 <= depth <= MX_TOP or depth == MX_NONE:
        raise ValueError(f"depth {depth:#x}: 0..0x7ffe, not 0x4000 (none)")
    return _mx_edit(MX_ADD, track, src, dest, struct.pack(">HB", depth, _mx_gen(gen)))


def args_mx_depth(track: int, src: int, dest: int, depth: int, gen: int = MX_NO_CHECK) -> bytes:
    if not 0 <= depth <= MX_TOP:
        raise ValueError(f"depth {depth:#x}: 0..0x7ffe (0x4000 removes)")
    return _mx_edit(MX_DEPTH, track, src, dest, struct.pack(">HB", depth, _mx_gen(gen)))


def args_mx_mute(track: int, src: int, dest: int, on: bool, gen: int = MX_NO_CHECK) -> bytes:
    return _mx_edit(MX_MUTE, track, src, dest, bytes([1 if on else 0, _mx_gen(gen)]))


def args_mx_remove(track: int, src: int, dest: int, gen: int = MX_NO_CHECK) -> bytes:
    return _mx_edit(MX_REMOVE, track, src, dest, bytes([_mx_gen(gen)]))


def args_mx_notices(lease_s: int) -> bytes:
    if not 0 <= lease_s <= MX_LEASE_MAX:
        raise ValueError(f"lease {lease_s} s: 0 (off) .. {MX_LEASE_MAX}")
    return bytes([MX_NOTICES]) + struct.pack(">H", lease_s)


@dataclass(frozen=True)
class MxRoute:
    src: int
    dest: int
    depth: int
    muted: bool = False
    first: bool = False                           # the LFO's first route: its DEST and DEP
    silent: bool = False                          # past what the frame lays out (heard by none)

    def byte0(self) -> int:
        return self.src | (0x80 if self.muted else 0) | (0x40 if self.first else 0) | (0x20 if self.silent else 0)


@dataclass(frozen=True)
class MxTicket:
    op: int
    ticket: int
    queued: int
    track: int


@dataclass(frozen=True)
class MxList:
    track: int
    gen: int
    flags: int
    queued: int
    pool: int
    lfo: int
    env1: int
    env2: int
    results: tuple                                # ((ticket, reason), ...) newest first; ticket 0: none
    routes: tuple                                 # (MxRoute, ...): first routes, then the record's order

    def has(self, name: str) -> bool:
        return bool(self.flags & MX_FLAGS[name])

    def reason(self, ticket: int) -> int | None:
        return next((r for t, r in self.results if t == ticket and t), None)


def _mx_version(d: bytes) -> None:
    if not d or d[0] != MX_VERSION:
        raise ValueError(f"MATRIX EDIT version {d[:1].hex() or 'none'}: {MX_VERSION} expected")


def parse_mx_ticket(d: bytes) -> MxTicket:
    _mx_version(d)
    if len(d) < 5:
        raise ValueError("an edit's reply: 5 bytes")
    return MxTicket(d[1], d[2], d[3], d[4])


def parse_mx_list(d: bytes) -> MxList:
    _mx_version(d)
    if len(d) < MX_HEAD or len(d) != MX_HEAD + 4 * d[26]:
        raise ValueError(f"LIST: {len(d)} bytes")
    routes = []
    for k in range(d[26]):
        b0, dest, dep = struct.unpack(">BBH", d[MX_HEAD + 4 * k:MX_HEAD + 4 * k + 4])
        routes.append(MxRoute(b0 & 0x1F, dest, dep, bool(b0 & 0x80), bool(b0 & 0x40), bool(b0 & 0x20)))
    return MxList(d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[9],
                  tuple((d[10 + 2 * k], d[11 + 2 * k]) for k in range(8)), tuple(routes))


def mx_list_bytes(m: MxList) -> bytes:
    """LIST's data as the unit sends it (the simulator's side)"""
    out = bytes([MX_VERSION, MX_LIST, m.track, m.gen, m.flags, m.queued, m.pool, m.lfo, m.env1, m.env2])
    out += b"".join(bytes(r) for r in m.results) + bytes([len(m.routes)])
    return out + b"".join(struct.pack(">BBH", r.byte0(), r.dest, r.depth) for r in m.routes)


def parse_mx_notices(d: bytes) -> tuple[int, bool]:
    """NOTICES' reply -> (the lease left in s, on)"""
    _mx_version(d)
    return struct.unpack(">H", d[2:4])[0], bool(d[4])


def parse_mx_notice(d: bytes) -> tuple[int, tuple]:
    """a MATRIX NOTICE's data (a push: Reply cmd 0xD9, status 0) -> (the changed tracks' mask, the 16 generations)"""
    _mx_version(d)
    if len(d) != 19:
        raise ValueError(f"MATRIX NOTICE: {len(d)} bytes, 19 expected")
    return struct.unpack(">H", d[1:3])[0], tuple(d[3:19])
