"""A slot's label, as stage 1 makes it (csrc/multitone/stage1.c slot_label, msg.c mt1_name), and the MTID record the
test cards carry (multitone spec/identity.md 3.2; docs/design/multitone/erase-split2.md: END writes it at the header
sector's bytes 128..191).

Since 2026-11-28 (the User: "drop the slot name, bake the id in the protocol") stage 1 never shows a stored free-text
name: the label is "<name> <version> <MM-DD>" from the slot's MTID record when its magic, layout, size and CRC hold,
else empty (the screens then say SLOT n / "SLOT nn").

    record  0 'MTID' | 4 layout 1 | 6 size 64 | 8 the body (3.1: number, flags, version 12..15, brand 16..31,
            name 32..47) | 48 the build date 'YYYY-MM-DD' (zeros: none) | 58 zero | 60 CRC-32 of 0..59
"""

from __future__ import annotations

import pathlib
import struct
import zlib

MTID = 0x4D544944
REC_AT, REC_LEN = 128, 64                     # in the slot's header sector
NAME_LEN = 32                                 # struct mt1_slot2's name: the label's room
MSG_COLS = 21                                 # s1.h MT1_MSG_COLS


def mtid_record(name: bytes, version: tuple[int, int, int, int], date: bytes = b"", brand: bytes = b"w0ts",
                number: int = 3, bad_crc: bool = False) -> bytes:
    """a 64-byte MTID record (BAD_CRC: its CRC off by one bit, so stage 1 must not take it)"""
    body = struct.pack(">HH4B", number, 0, *version) + brand.ljust(16, b"\0") + name.ljust(16, b"\0")
    rec = struct.pack(">IHH", MTID, 1, 64) + body + date.ljust(12, b"\0")
    crc = zlib.crc32(rec) ^ (1 if bad_crc else 0)
    return rec + struct.pack(">I", crc)


def slot_label(rec: bytes) -> bytes:
    """stage1.c slot_label: the 32-byte name stage 1 puts in its copy of the header, from the record REC (64 bytes)"""
    out = bytearray(NAME_LEN)
    if len(rec) < REC_LEN or rec[:8] != struct.pack(">IHH", MTID, 1, 64) \
            or struct.unpack(">I", rec[60:64])[0] != zlib.crc32(rec[:60]):
        return bytes(out)
    j = 0
    for i in range(16):
        if not rec[32 + i] or j >= 16:
            break
        out[j] = rec[32 + i]
        j += 1
    parts = 4 if rec[15] else 3 if rec[14] else 2
    for p in range(parts):
        x = rec[12 + p]
        digits = (([ord("0") + x // 100] if x >= 100 else []) + ([ord("0") + x // 10 % 10] if x >= 10 else [])
                  + [ord("0") + x % 10])
        for ch in [ord("." if p else " ")] + digits:
            out[j] = ch
            j += 1
    if rec[48] and j + 6 < NAME_LEN:                      # the date: MM-DD
        out[j] = ord(" ")
        out[j + 1:j + 6] = rec[53:58]
    return bytes(out)


def record_name(label: bytes, slot: int) -> str:
    """msg.c mt1_name: the progress record's name: the label's printable text (else '?'), 21 characters, or SLOT nn"""
    text = "".join(chr(c) if 32 <= c <= 126 else "?" for c in label[:NAME_LEN].split(b"\0", 1)[0])[:MSG_COLS]
    return text or f"SLOT {slot // 10 % 10}{slot % 10}"


def card_record(card: pathlib.Path, header_sector: int) -> bytes:
    """the 64 bytes at 128 of the header sector HEADER_SECTOR on CARD (what stage 1 reads with the header)"""
    with open(card, "rb") as f:
        f.seek(header_sector * 512 + REC_AT)
        return f.read(REC_LEN).ljust(REC_LEN, b"\0")


def card_label(card: pathlib.Path, header_sector: int) -> bytes:
    return slot_label(card_record(card, header_sector))


# --- the slot's note (protocol 7, the User 2026-11-29: "we should have comment/name for slots"): the MTNT record at the
# header sector's bytes 192..255 (csrc/multitone/guestrx.c note_make): 0 'MTNT' | 4 u16 layout 1 | 6 u16 the text's
# length 1..32 | 8 the text | zeros | 60 CRC-32 of 0..59. Outside both CRCs stage 1 checks; it never decides a boot.
MTNT = 0x4D544E54
NOTE_AT, NOTE_MAX = 192, 32
ROW_COLS = 31                                 # s1.h MT1_ROW_COLS: the PLAY list's row, the 3 x 5 font


def note_record(text: bytes, bad_crc: bool = False) -> bytes:
    """guestrx.c note_make: the 64-byte record of TEXT (to its first NUL, NOTE_MAX at most); zeros when empty"""
    t = text.split(b"\0", 1)[0][:NOTE_MAX]
    if not t:
        return bytes(64)
    rec = (struct.pack(">IHH", MTNT, 1, len(t)) + t).ljust(60, b"\0")
    return rec + struct.pack(">I", zlib.crc32(rec) ^ (1 if bad_crc else 0))


def note_text(rec: bytes) -> bytes:
    """list.c note_len: the record's text, b"" when it does not check"""
    if len(rec) < 64 or rec[:6] != struct.pack(">IH", MTNT, 1) or not 1 <= struct.unpack(">H", rec[6:8])[0] <= 32 \
            or struct.unpack(">I", rec[60:64])[0] != zlib.crc32(rec[:60]):
        return b""
    return rec[8:8 + rec[7]]


def _put(out: list[str], c: str) -> None:
    """list.c put: C upper case and printable, while the line (ROW_COLS characters) has room"""
    if len(out) < ROW_COLS:
        c = c.upper() if "a" <= c <= "z" else c
        out.append(c if " " <= c <= "~" else "?")


def row_text(slot: int, label: bytes, current: bool, date: bytes = b"", note: bytes = b"") -> str:
    """list.c name_row, the row's line (layout D, 2026-12-02): the number (2 columns), '*' on the pick, the identity
    (LABEL, stage 1's slot_label) with its " MM-DD" shown whole: DATE, the MTID record's 'YYYY-MM-DD' (its bytes
    48..57). No identity: the slot's NOTE (the User, 2026-12-06: "if there is no identity we display the
    note/comment"), else "SLOT nn". Upper case, printable, ROW_COLS characters at most"""
    out: list[str] = []
    name = label.split(b"\0", 1)[0][:32].decode("latin-1")
    for c in (f"{slot // 10}" if slot >= 10 else " ") + f"{slot % 10}" + ("*" if current else " "):
        _put(out, c)
    if not name:
        for c in note[:32].decode("latin-1") or record_name(b"", slot):
            _put(out, c)
        return "".join(out)
    if len(name) >= 6 and name[-6] == " " and name[-3] == "-":
        name = name[:-5] + date[:10].decode("latin-1").ljust(10, "\0")
    for c in name:
        _put(out, c)
    return "".join(out)


def row_note(note: bytes) -> str:
    """list.c name_row, the row's note (at MT1_LINE2): the note's text whole, as put makes it (menu.c's bottom line
    when the row is the cursor's)"""
    out: list[str] = []
    for c in note.decode("latin-1"):
        _put(out, c)
    return "".join(out)
