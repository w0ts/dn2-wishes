"""A formatted +Drive for the emulator's card images (docs/design/multitone/format-guard.md, section 6.3).

Stock 1.12 formats a +Drive whose sector 0 does not start with 0xBEEFBACE (MmcFs 0x4012d484: 1, the boot task's
format at 0x4002ed7a), and Multitone's stage 1 now asks before it does (csrc/multitone/fmtguard.c). A card image of
zeros is such a +Drive, so every emulator card that is meant to be the User's +Drive carries stock's store header in
sector 0: `beefbace 00000001` (what stock's format writes there first, and what the format guard's probe used).

    stamp(path)            the header written into sector 0 of an existing image (the rest kept)
    formatted(path, n)     a new sparse image of N sectors with only the header
    with_header(data)      a bytes / bytearray image (or a sector-dict's sector 0) with the header
"""

from __future__ import annotations

import pathlib

STORE_HEADER = bytes.fromhex("beefbace00000001")
SECTOR = 512


def sector0() -> bytes:
    """sector 0 of a formatted +Drive as the cards hold it: the header, then zeros"""
    return STORE_HEADER + bytes(SECTOR - len(STORE_HEADER))


def stamp(path: pathlib.Path | str) -> None:
    """the store header into sector 0 of the image at PATH (created when missing; nothing else changed)"""
    p = pathlib.Path(path)
    mode = "r+b" if p.exists() else "wb"
    with open(p, mode) as f:
        f.seek(0)
        f.write(STORE_HEADER)


def formatted(path: pathlib.Path | str, sectors: int = 0x5D8000) -> pathlib.Path:
    """a sparse image of SECTORS sectors (default: to the end of Multitone's range) with the header in sector 0"""
    p = pathlib.Path(path)
    with open(p, "wb") as f:
        f.truncate(sectors * SECTOR)
        f.seek(0)
        f.write(STORE_HEADER)
    return p


def with_header(data: bytes | bytearray) -> bytes:
    """DATA (an image's first bytes, at least one sector long or shorter) with the header over its first 8 bytes"""
    b = bytearray(data)
    if len(b) < len(STORE_HEADER):
        b += bytes(len(STORE_HEADER) - len(b))
    b[:len(STORE_HEADER)] = STORE_HEADER
    return bytes(b)
