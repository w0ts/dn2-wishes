"""KIT (command 92) and PRESET STORE (93): the wire, pure Python and no I/O (csrc/kitcmd/kitcmd.c is the firmware's
side, app/design/kit-preset-commands.md the spec; tests/test_kitstore.py holds the two together).

Framed as the test channel's (protocol.encode / decode). Every write is ONE job: the reply carries a ticket, the outcome
comes later in STATE's results. STATE and LIST may answer status 5 (ask again, ~100 ms later) until the DN2's UI pass
made the snapshot. These commands write the User's project and +Drive: the host asks the User before each write, and a
used slot is written only with OVERWRITE. All numbers big-endian.

Wire 2 (2026-12-20, the preset browser): STATE asked with version 2 (``args_state(2)``) answers 66 bytes, version 2,
with three directory serials (presets, library kits, the project's kits) and the largest LIST page (99). A firmware
of wire 1 ignores the extra byte and answers version 1, 53 bytes: then pages stay at 7 and there are no serials. LIST
pages of up to 99 entries come back at once (no status 5, except the project's kits before the UI's snapshot). The
browser keeps the lists and filters them itself (no search on the DN2): it reads STATE, the pages, STATE again, and
keeps the pages when the serial did not change; later it reads only STATE and fetches again when a serial moved.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import protocol as P

KIT, PRESET_STORE = P.KIT, P.PRESET_STORE
OP_STATE, OP_LIST, OP_SAVE, OP_LOAD = 0, 1, 2, 3
VERSION = 1
VERSION_2 = 2                                     # STATE asked with it: the serials and the page size
WHERE_PROJECT, WHERE_LIBRARY = 0, 1
OWN = 0xFFFF                                      # a project target / source: the active pattern's own slot
NO_BASE = 0xFF                                    # base_pattern: no check
ACTIVE_TRACK = 0xFF
OVERWRITE = 0x01
PAGE_MAX_V1 = 7                                   # LIST entries a wire 1 firmware gives at most
PAGE_MAX = 99                                     # wire 2 (kitcmd.c PAGE_MAX; the reply fits link.c RP_MAX)
RESULTS, RESULT_BYTES = 4, 8
STATE_BYTES = 2 + 19 + RESULTS * RESULT_BYTES     # 53
STATE_V2_BYTES = STATE_BYTES + 3 * 4 + 1          # 66: + u32 serials (presets, library kits, project kits), page max
ONE_KIT_INDEX = 128                               # a project that plays one kit in every pattern lists only this one
ST_OK, ST_ARGS, ST_AGAIN, ST_NOTNOW = 0, 2, 5, 6
STATUS = {ST_OK: "ok (a write: queued, ticket given)", ST_ARGS: "bad arguments",
          ST_AGAIN: "ask again (the DN2's snapshot is being made)", ST_NOTNOW: "not now: a job is pending (data: its ticket)"}
OUTCOMES = {0: "done", 1: "the project is not saved (or its slot is not ready)", 2: "write-protected",
            3: "the slot is in use and OVERWRITE was not set", 4: "a stock dialog or menu is open on the DN2",
            5: "+Drive error (code: stock's)", 6: "the source is empty", 7: "the pattern changed", 8: "the DN2 is busy",
            9: "a MIDI track (stock refuses it too)", 10: "dropped: the DN2 stayed busy for 10 s",
            11: "the project plays one kit in every pattern", 0xFF: "pending"}
FLAGS = {"saved": 0x01, "write_protected": 0x02, "view_open": 0x04, "job_pending": 0x08}
ENTRY_FLAGS = {"used": 0x01, "active": 0x02, "write_protected": 0x04}


def _name(name: str | bytes) -> bytes:
    b = name.encode("ascii") if isinstance(name, str) else bytes(name)
    if len(b) > 16 or any(not 0x20 <= c <= 0x7E for c in b):
        raise ValueError(f"name {name!r}: at most 16 printable ASCII characters")
    return b.ljust(16, b"\0")


def _u16(v: int) -> bytes:
    return bytes([v >> 8 & 0xFF, v & 0xFF])


def _base(base: int) -> int:
    if not (0 <= base <= 127 or base == NO_BASE):
        raise ValueError(f"base pattern {base}: 0..127, or 0xFF for no check")
    return base


def _kit_index(where: int, index: int) -> int:
    if where == WHERE_PROJECT and not (0 <= index <= 127 or index == OWN):
        raise ValueError(f"project kit {index}: a pattern 0..127, or 0xFFFF for the active pattern's own")
    if where == WHERE_LIBRARY and not 0 <= index <= 1023:
        raise ValueError(f"library kit {index}: 0..1023 (bank x 128 + slot - 1)")
    if where not in (WHERE_PROJECT, WHERE_LIBRARY):
        raise ValueError(f"where {where}: 0 project, 1 library")
    return index


def library_index(bank: int, slot: int) -> int:
    """a library kit's index from its bank (0..7, A..H) and slot (1..128)"""
    if not 0 <= bank <= 7 or not 1 <= slot <= 128:
        raise ValueError(f"bank {bank}, slot {slot}: 0..7, 1..128")
    return bank * 128 + slot - 1


def args_state(version: int = VERSION) -> bytes:
    """version 1: the op alone (53 bytes back); 2: the serials and the page size too (66 bytes from a wire 2 firmware)"""
    if version not in (VERSION, VERSION_2):
        raise ValueError(f"STATE version {version}: 1 or 2")
    return bytes([OP_STATE]) if version == VERSION else bytes([OP_STATE, VERSION_2])


def page_spans(first: int, total: int, page: int = PAGE_MAX) -> tuple:
    """(first, count) of the LIST requests that cover TOTAL entries from FIRST, PAGE at a time (a preset bank: 3 of 99)"""
    if not 1 <= page <= PAGE_MAX or total < 0:
        raise ValueError(f"page {page}: 1..{PAGE_MAX}; total {total}")
    return tuple((first + k, min(page, total - k)) for k in range(0, total, page))


def args_kit_list(where: int, first: int, count: int = PAGE_MAX_V1) -> bytes:
    if where == WHERE_PROJECT and not 0 <= first <= 128 or where == WHERE_LIBRARY and not 0 <= first <= 1023:
        raise ValueError(f"first {first}: out of range")
    if where not in (WHERE_PROJECT, WHERE_LIBRARY) or not 1 <= count <= PAGE_MAX:
        raise ValueError(f"where {where}, count {count}: 0 or 1, 1..{PAGE_MAX}")
    return bytes([OP_LIST, where]) + _u16(first) + bytes([count])


def args_kit_save(where: int, target: int, overwrite: bool = False, base: int = NO_BASE, name: str | bytes = b"") -> bytes:
    return (bytes([OP_SAVE, where]) + _u16(_kit_index(where, target)) + bytes([OVERWRITE if overwrite else 0, _base(base)])
            + _name(name))


def args_kit_load(where: int, source: int, base: int = NO_BASE) -> bytes:
    return bytes([OP_LOAD, where]) + _u16(_kit_index(where, source)) + bytes([_base(base)])


def args_preset_list(bank: int, first: int, count: int = PAGE_MAX_V1) -> bytes:
    if not 0 <= bank <= 7 or not 1 <= first <= 256 or not 1 <= count <= PAGE_MAX:
        raise ValueError(f"bank {bank}, first {first}, count {count}: 0..7, 1..256, 1..{PAGE_MAX}")
    return bytes([OP_LIST, bank]) + _u16(first) + bytes([count])


def args_preset_save(bank: int, slot: int, track: int = ACTIVE_TRACK, overwrite: bool = False,
                     name: str | bytes = b"") -> bytes:
    if not 0 <= bank <= 7 or not 1 <= slot <= 256 or not (0 <= track <= 15 or track == ACTIVE_TRACK):
        raise ValueError(f"bank {bank}, slot {slot}, track {track}: 0..7, 1..256, 0..15 or 0xFF")
    return bytes([OP_SAVE, track, bank]) + _u16(slot) + bytes([OVERWRITE if overwrite else 0]) + _name(name)


@dataclass(frozen=True)
class Result:
    ticket: int
    cmd: int
    op: int
    where: int                                    # KIT: 0 / 1; PRESET STORE: the bank
    target: int
    outcome: int
    code: int                                     # stock's code (outcome 5), or what held a dropped job (outcome 10)

    @property
    def text(self) -> str:
        return OUTCOMES.get(self.outcome, f"outcome {self.outcome}")


@dataclass(frozen=True)
class Serials:
    """wire 2: each changes whenever its directory may have changed (compare for equality only)"""
    presets: int
    library_kits: int
    project_kits: int                             # the project's live kit names (and one-kit mode)


@dataclass(frozen=True)
class State:
    slot: int                                     # KIT: the project's slot, 0xFF never saved; PRESET STORE: 0xFF
    flags: int
    index: int                                    # KIT: the active pattern; PRESET STORE: the active track
    name: str                                     # the active kit's / track sound's name
    results: tuple                                # (Result, ...) newest first, ticket 0: none
    version: int = VERSION
    serials: Serials | None = None                # wire 2 only
    page_max: int = PAGE_MAX_V1                   # the largest LIST count this firmware takes

    def has(self, flag: str) -> bool:
        return bool(self.flags & FLAGS[flag])

    def result(self, ticket: int) -> Result | None:
        return next((r for r in self.results if r.ticket == ticket and ticket), None)


@dataclass(frozen=True)
class Entry:
    index: int                                    # KIT: a pattern / library index; PRESET STORE: the slot 1..256
    flags: int
    name: str
    machine: int | None = None                    # PRESET STORE only

    def has(self, flag: str) -> bool:
        return bool(self.flags & ENTRY_FLAGS[flag])


def _version(d: bytes, op: int, versions: tuple = (VERSION,)) -> None:
    if len(d) < 2 or d[0] not in versions or d[1] != op:
        raise ValueError(f"reply {d[:2].hex() or 'empty'}: version {'/'.join(map(str, versions))}, op {op} expected")


def _text(b: bytes) -> str:
    return b.split(b"\0", 1)[0].decode("latin1").rstrip()


def parse_ticket(d: bytes, op: int) -> int:
    _version(d, op)
    if len(d) != 3 or not 1 <= d[2] <= 255:
        raise ValueError(f"a write's reply: 3 bytes, a ticket 1..255 ({d.hex()})")
    return d[2]


def parse_state(d: bytes) -> State:
    _version(d, OP_STATE, (VERSION, VERSION_2))
    want = STATE_BYTES if d[0] == VERSION else STATE_V2_BYTES
    if len(d) != want:
        raise ValueError(f"STATE version {d[0]}: {len(d)} bytes, {want} expected")
    res = []
    for k in range(RESULTS):
        e = d[21 + RESULT_BYTES * k:21 + RESULT_BYTES * (k + 1)]
        res.append(Result(e[0], e[1], e[2], e[3], e[4] << 8 | e[5], e[6], e[7]))
    if d[0] == VERSION:
        return State(d[2], d[3], d[4], _text(d[5:21]), tuple(res))
    ser = Serials(*(int.from_bytes(d[53 + 4 * k:57 + 4 * k], "big") for k in range(3)))
    if not 1 <= d[65] <= PAGE_MAX:
        raise ValueError(f"STATE: page max {d[65]}, 1..{PAGE_MAX} expected")
    return State(d[2], d[3], d[4], _text(d[5:21]), tuple(res), VERSION_2, ser, d[65])


def parse_list(d: bytes, cmd: int) -> tuple[int, int, tuple]:
    """-> (where or bank, first, entries)"""
    _version(d, OP_LIST)
    if len(d) < 6:
        raise ValueError("LIST: 6 bytes at least")
    size = 19 if cmd == KIT else 20
    n = d[5]
    if n > PAGE_MAX or len(d) != 6 + size * n:
        raise ValueError(f"LIST: {len(d)} bytes for {n} entries of {size}")
    out = []
    for k in range(n):
        e = d[6 + size * k:6 + size * (k + 1)]
        if cmd == KIT:
            out.append(Entry(e[0] << 8 | e[1], e[2], _text(e[3:19])))
        else:
            out.append(Entry(e[0] << 8 | e[1], e[2], _text(e[4:20]), e[3]))
    return d[2], d[3] << 8 | d[4], tuple(out)
