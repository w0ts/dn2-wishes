"""The frame record ring's host decoder (dn2tools.framering): a ring built the way csrc/stocklink skl_frring writes it
(the emulator proof of the firmware side is scripts/check_stocklink.py `ring`), read through a fake PEEK."""

from __future__ import annotations

import pathlib
import re
import struct

from dn2tools import framering as FR

REPO = pathlib.Path(__file__).resolve().parents[3]


class FakeUnit:
    """RAM as a dict of bytes; peek like the test channel (128 bytes a request, only what was written is non-zero)"""

    def __init__(self):
        self.mem = bytearray(0xB000)
        self.tear_at = None
        self.peeks = 0

    def peek(self, address, length):
        self.peeks += 1
        off = address - FR.FR_RAM
        out = bytes(self.mem[off:off + length])
        if self.tear_at == off and length > 4:           # a push overwrites this entry just after it was read
            self.tear_at = None
            self.mem[off:off + 4] = struct.pack(">I", 0)
        return out


def header_bytes(slot_on=(), slot_off=(), note=0x3C00):
    h = bytearray(220)
    for t in range(16):
        struct.pack_into(">H", h, FR.NOTE + 2 * t, note + t)
        struct.pack_into(">H", h, FR.MACHINE + 2 * t, 0x20 + t)
    struct.pack_into(">H", h, 34, sum(1 << s for s in slot_on))
    struct.pack_into(">H", h, 36, sum(1 << s for s in slot_off))
    return bytes(h)


def put_ring(u, records, n=160):
    """what skl_frring does: header on the first record, entries round, the sequence number last"""
    mem = u.mem
    struct.pack_into(">7I", mem, 0, FR.MAGIC, FR.ENTRY, n, 0, 220, 2648, 36)
    for seq, (frames, head, mp) in enumerate(records, 1):
        at = FR.HEAD + ((seq - 1) % n) * FR.ENTRY
        mem[at:at + FR.ENTRY] = struct.pack(">4I", seq, frames, seq & 0xFFFF, seq * 3) + head + bytes(2) + mp + bytes(2)
        struct.pack_into(">I", mem, 12, seq)


def slot_map(shift=0):
    return b"".join(struct.pack(">H", (s + shift) % 16) for s in range(16))


def test_the_constants_are_the_firmware_s():
    pages = (REPO / "src" / "dnfw" / "waverider" / "pages.py").read_text()
    assert int(re.search(r"^FR_RAM = (0x[0-9A-Fa-f]+)", pages, re.M).group(1), 16) == FR.FR_RAM
    assert int(re.search(r"^FR_ENTRY = (\d+)", pages, re.M).group(1)) == FR.ENTRY
    assert int(re.search(r"^FR_HEAD = (\d+)", pages, re.M).group(1)) == FR.HEAD
    s = (REPO / "csrc" / "stocklink" / "hooks.S").read_text()
    assert f"{FR.MAGIC:#x}" == "0x46525231" and "0x46525231" in s
    assert "#220, %d2" in s and "#2648, %d2" in s and "#36, %d2" in s
    # the PEEK whitelist covers the ring
    wl = (REPO / "csrc" / "devtest" / "whitelist.c").read_text()
    assert "0x40000000u, 0x48000000u" in wl and 0x40000000 <= FR.FR_RAM and FR.FR_RAM + 0xB000 <= 0x48000000


def test_decode_a_partial_ring():
    u = FakeUnit()
    put_ring(u, [(1000 + 10 * i, header_bytes(slot_on=[i % 16]), slot_map(1)) for i in range(5)])
    ring = FR.read_ring(u)
    assert ring["present"] and ring["total"] == 5 and ring["dropped"] == 0 and len(ring["records"]) == 5
    r = ring["records"][2]
    assert (r["seq"], r["frames"], r["counter"], r["pushes"]) == (3, 1020, 3, 9)
    assert r["slots"]["note_on"] == [2] and r["masks"]["note_on"] == "0x0004" and r["slots"]["note_off"] == []
    assert r["slot_map"][:3] == [1, 2, 3] and r["notes"][0] == 0x3C00 and r["machines"][5] == 0x25
    assert ring["newest_frames"] == 1040
    text = FR.format_text(ring)
    assert "5 records" in text and "s4>t5" in text.splitlines()[-1]


def test_wrap_keeps_the_newest_entries_in_order():
    u = FakeUnit()
    n = 160
    put_ring(u, [(7 * i, header_bytes(slot_on=[i % 16]), slot_map()) for i in range(1, 401)])
    ring = FR.read_ring(u)
    assert ring["total"] == 400 and ring["dropped"] == 400 - n
    assert [r["seq"] for r in ring["records"]] == list(range(241, 401))
    assert FR.read_ring(u, last=3)["records"][0]["seq"] == 398


def test_stale_entries_after_a_restart_are_never_shown():
    u = FakeUnit()
    put_ring(u, [(i, header_bytes(), slot_map()) for i in range(1, 301)])        # the last run
    struct.pack_into(">I", u.mem, 12, 2)                                            # this load: two records made
    for seq in (1, 2):
        at = FR.HEAD + (seq - 1) * FR.ENTRY
        struct.pack_into(">I", u.mem, at, seq)
    ring = FR.read_ring(u)
    assert [r["seq"] for r in ring["records"]] == [1, 2] and ring["skipped"] == []
    # an entry whose slot holds another number (a record being written, or a leftover) is skipped, not trusted
    struct.pack_into(">I", u.mem, FR.HEAD + FR.ENTRY, 0)
    ring = FR.read_ring(u)
    assert [r["seq"] for r in ring["records"]] == [1] and ring["skipped"] == [2]


def test_a_torn_read_is_retried():
    u = FakeUnit()
    put_ring(u, [(i, header_bytes(), slot_map()) for i in range(1, 4)])
    u.tear_at = FR.HEAD + 2 * FR.ENTRY                                # entry 3 is overwritten while it is read
    ring = FR.read_ring(u, retries=0)
    assert ring["skipped"] == [3]
    u2 = FakeUnit()
    put_ring(u2, [(i, header_bytes(), slot_map()) for i in range(1, 4)])
    u2.tear_at = FR.HEAD + 2 * FR.ENTRY
    saved = bytes(u2.mem[FR.HEAD + 2 * FR.ENTRY:FR.HEAD + 3 * FR.ENTRY])

    class Heals(FakeUnit):
        def peek(self, address, length):
            out = FakeUnit.peek(u2, address, length)
            if u2.tear_at is None:                                      # the push finished: the entry is whole again
                u2.mem[FR.HEAD + 2 * FR.ENTRY:FR.HEAD + 3 * FR.ENTRY] = saved
            return out

    assert [r["seq"] for r in FR.read_ring(Heals(), retries=1)["records"]] == [1, 2, 3]


def test_no_ring_is_said_plainly():
    u = FakeUnit()
    ring = FR.read_ring(u)
    assert not ring["present"] and "no ring" in ring["reason"] and ring["records"] == []
    assert "no ring" in FR.format_text(ring)
    struct.pack_into(">7I", u.mem, 0, FR.MAGIC, 999, 160, 1, 220, 2648, 36)
    assert "unknown layout" in FR.read_ring(u)["reason"]
