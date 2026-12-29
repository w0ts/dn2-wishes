"""The recall trailer (format MTRL) on the host: read, checked and written as csrc/recall/mtrl.c does it.

A packed project image is one LZ4 frame; a firmware with something of ours in the project adds one LZ4 skippable frame
behind it, which every LZ4 reader passes over. `split` takes the two apart, `parse` reads the trailer, `build` writes
one, `wishes` reads Wishes' own section. The layout: docs/design/system/recall-records.md section 4.

    python -m dnfw.recall.trailer FILE          what is behind a packed project image
"""

from __future__ import annotations

import pathlib
import struct
import sys
import zlib
from dataclasses import dataclass, field

from ..wishes import record

LZ4_FRAME, LZ4_SKIP = 0x184D2204, 0x184D2A57
MAGIC, VERSION = b"MTRL", 1
HEAD, SECTION_HEAD, PART_HEAD, RECORD_HEAD = 28, 8, 6, 12
MUST = 0x8000                                   # a section's flag: a reader that does not know it must ask
MAX_SECTIONS = 64
KERNEL, WISHES = 1, 3                           # firmware numbers (registry/firmwares.txt)
KINDS = {1: "sound", 2: "kit", 3: "pattern", 4: "song", 5: "settings"}

IMAGE_BYTES = 12_890_116
MARK_AT, MARK_BYTES = 12_836_864 + 558, 16      # in the image: the project settings' free bytes
FOLLOWS, NOT_MADE = 1, 2                        # the mark's flags

INSERTS, SEND2, TUNING, PERFORM, FOLDERS, SAMPLES, CMP3 = range(1, 8)   # Wishes' parts (csrc/recall/recall.h RP_*;
CMP3_BYTES = 28                                                         # 2.2.0: CMP3's record, dnfw.cmp3.design REC_BYTES)
FOLDER_BYTES, SHORT_NAME, LONG_NAME, SLOT_HEAD = 32, 8, 36, 72


class TrailerError(ValueError):
    """the trailer is not used: `reason` is none, foreign, newer, damaged or another image"""

    def __init__(self, reason: str, why: str = ""):
        super().__init__(f"{reason}: {why}" if why else reason)
        self.reason = reason


@dataclass(frozen=True)
class Record:
    kind: int
    spelling: int                               # 1 our fields alone, 2 Multitone's envelope
    data: bytes

    @property
    def hash(self) -> tuple[int, int]:
        return record.hash_of(self.data)


@dataclass(frozen=True)
class Section:
    number: int
    data: bytes
    flags: int = 0


@dataclass(frozen=True)
class Trailer:
    sections: tuple[Section, ...]
    stamp: bytes = b""
    records: tuple[Record, ...] = field(default=())

    def section(self, number: int) -> Section | None:
        return next((s for s in self.sections if s.number == number), None)


@dataclass(frozen=True)
class Sample:
    slot: int                                   # 0..511: bank * 128 + its place
    entry: tuple[int, int, int, int]            # address, frames, rate (a float's bits), format | slices << 8 | flags << 16
    total: int                                  # the loader's sum of its frames, 0 not known
    library: int                                # its library sample's adler-32, 0 none
    name: str
    long_name: str
    folder: int = 0xFF
    slices: tuple[tuple[int, int, int], ...] = ()


def frame_bytes(data: bytes) -> int:
    """the bytes of the LZ4 frame DATA begins with, its end mark included; 0 when it is not whole"""
    if len(data) < 11 or struct.unpack_from("<I", data)[0] != LZ4_FRAME:
        return 0
    flags = data[4]
    at = 7 + (8 if flags & 8 else 0) + (4 if flags & 1 else 0)
    while True:
        if len(data) - at < 4:
            return 0
        size = struct.unpack_from("<I", data, at)[0]
        at += 4
        if size == 0:
            break
        at += (size & 0x7FFFFFFF) + (4 if flags & 16 else 0)
        if at > len(data):
            return 0
    at += 4 if flags & 4 else 0
    return at if at <= len(data) else 0


def split(packed: bytes) -> tuple[bytes, bytes]:
    """a packed project (the inner layer of GET 20 1d, what a Live set stores) -> the image's frame, what is behind it"""
    n = frame_bytes(packed)
    if not n:
        raise TrailerError("damaged", "the image's LZ4 frame is not whole")
    return packed[:n], packed[n:]


def _sections(body: bytes, count: int) -> tuple[Section, ...]:
    out, at, last = [], 0, 0
    for _ in range(count):
        if len(body) - at < SECTION_HEAD:
            raise TrailerError("damaged", "a section's head is cut")
        number, flags, n = struct.unpack_from(">HHI", body, at)
        at += SECTION_HEAD
        if number <= last or n > len(body) - at:
            raise TrailerError("damaged", f"section {number}: out of order, or longer than the trailer")
        out.append(Section(number, body[at:at + n], flags))
        last = number
        at += n
    if at != len(body):
        raise TrailerError("damaged", "bytes behind the last section")
    return tuple(out)


def _kernel(data: bytes) -> tuple[bytes, tuple[Record, ...]]:
    """section 1 -> the project stamp, the records"""
    if len(data) < 4:
        raise TrailerError("damaged", "section 1 is cut")
    n = struct.unpack_from(">H", data)[0]
    if n > len(data) - 4:
        raise TrailerError("damaged", "the stamp is longer than its section")
    stamp, count, at = data[2:2 + n], struct.unpack_from(">H", data, 2 + n)[0], 4 + n
    out: list[Record] = []
    for _ in range(count):
        if len(data) - at < RECORD_HEAD:
            raise TrailerError("damaged", "a record's head is cut")
        kind, spelling, size, h0, h1 = struct.unpack_from(">BBHII", data, at)
        rec = data[at + RECORD_HEAD:at + RECORD_HEAD + size]
        at += RECORD_HEAD + size
        if len(rec) != size or not kind or spelling not in (1, 2) or not record.valid(rec) or record.hash_of(rec) != (h0, h1):
            raise TrailerError("damaged", f"record {len(out)} is not what its hash says")
        out.append(Record(kind, spelling, rec))
    if at != len(data):
        raise TrailerError("damaged", "bytes behind the last record")
    return stamp, tuple(out)


def parse(trailer: bytes, frame: bytes) -> Trailer:
    """TRAILER, found behind the packed image FRAME -> its sections, or TrailerError with the reason it is not used"""
    if not trailer:
        raise TrailerError("none")
    if len(trailer) < 12:
        raise TrailerError("damaged", "cut")
    if struct.unpack_from("<I", trailer)[0] != LZ4_SKIP or trailer[8:12] != MAGIC:
        raise TrailerError("foreign")
    if len(trailer) < HEAD or struct.unpack_from("<I", trailer, 4)[0] != len(trailer) - 8:
        raise TrailerError("damaged", "its length is not the bytes that came")
    version, flags, count, size, image, check = struct.unpack_from(">BBHIII", trailer, 12)
    body = trailer[HEAD:]
    if size != len(body) or zlib.crc32(body) != check:
        raise TrailerError("damaged", "the sections' CRC-32")
    if version != VERSION or flags:
        raise TrailerError("newer", f"version {version}, flags {flags}")
    if not 0 < count <= MAX_SECTIONS:
        raise TrailerError("damaged", f"{count} sections")
    sections = _sections(body, count)
    if zlib.crc32(frame) != image:
        raise TrailerError("another image", "the trailer was made for another packed image")
    kernel = next((s for s in sections if s.number == KERNEL), None)
    stamp, records = _kernel(kernel.data) if kernel else (b"", ())
    return Trailer(sections, stamp, records)


def kernel_section(stamp: bytes, records: list[Record]) -> Section:
    data = struct.pack(">H", len(stamp)) + stamp + struct.pack(">H", len(records))
    for r in records:
        data += struct.pack(">BBHII", r.kind, r.spelling, len(r.data), *r.hash) + r.data
    return Section(KERNEL, data)


def parts(data: bytes) -> dict[int, bytes]:
    """a section made of parts -> {tag: bytes}"""
    out, at, last = {}, 0, 0
    while at < len(data):
        if len(data) - at < PART_HEAD:
            raise TrailerError("damaged", "a part's head is cut")
        tag, n = struct.unpack_from(">HI", data, at)
        at += PART_HEAD
        if tag <= last or n > len(data) - at:
            raise TrailerError("damaged", f"part {tag}: out of order, or longer than its section")
        out[tag] = data[at:at + n]
        last = tag
        at += n
    return out


def parts_section(number: int, values: dict[int, bytes]) -> Section:
    return Section(number, b"".join(struct.pack(">HI", t, len(v)) + v for t, v in sorted(values.items())))


def build(sections: list[Section], frame: bytes) -> bytes:
    """the trailer of SECTIONS for the packed image FRAME"""
    body = b"".join(struct.pack(">HHI", s.number, s.flags, len(s.data)) + s.data for s in sorted(sections, key=lambda s: s.number))
    head = struct.pack(">BBHIII", VERSION, 0, len(sections), len(body), zlib.crc32(frame), zlib.crc32(body))
    return struct.pack("<II", LZ4_SKIP, len(MAGIC) + len(head) + len(body)) + MAGIC + head + body


# -- the mark in the image ------------------------------------------------------------------------------------------------

def mark(flags: int, body_crc: int) -> bytes:
    """the 16 bytes at MARK_AT; BODY_CRC: the CRC-32 of the trailer's sections (its header's last word), 0 without one"""
    head = MAGIC + struct.pack(">BBHI", VERSION, flags, 0, body_crc)
    return head + struct.pack(">I", zlib.crc32(head))


def read_mark(image: bytes) -> tuple[int, int] | None:
    """an image's mark -> (flags, the sections' CRC-32), None without one"""
    m = image[MARK_AT:MARK_AT + MARK_BYTES]
    if len(m) != MARK_BYTES or m[:4] != MAGIC or m[4] != VERSION or struct.unpack_from(">I", m, 12)[0] != zlib.crc32(m[:12]):
        return None
    return m[5], struct.unpack_from(">I", m, 8)[0]


# -- Wishes' section --------------------------------------------------------------------------------------------------------

def _text(b: bytes) -> str:
    return b.split(b"\0")[0].decode("latin-1")


def read_folders(data: bytes) -> list[str]:
    return [_text(data[k:k + FOLDER_BYTES]) for k in range(0, len(data), FOLDER_BYTES)]


def read_samples(data: bytes) -> list[Sample]:
    out, at = [], 0
    while at < len(data):
        if len(data) - at < SLOT_HEAD:
            raise TrailerError("damaged", "a sample slot is cut")
        slot, n, folder, *entry = struct.unpack_from(">HBB4I", data, at)
        total, library = struct.unpack_from(">II", data, at + 20)
        short, long_name = data[at + 28:at + 36], data[at + 36:at + 72]
        at += SLOT_HEAD
        if n > 64 or 12 * n > len(data) - at:
            raise TrailerError("damaged", f"sample slot {slot}: its slices are cut")
        slices = tuple(struct.unpack_from(">3I", data, at + 12 * k) for k in range(n))
        at += 12 * n
        out.append(Sample(slot, tuple(entry), total, library, _text(short), _text(long_name), folder, slices))
    return out


def write_samples(samples: list[Sample]) -> bytes:
    out = b""
    for s in samples:
        out += struct.pack(">HBB4III", s.slot, len(s.slices), s.folder, *s.entry, s.total, s.library)
        out += s.name.encode("latin-1")[:SHORT_NAME - 1].ljust(SHORT_NAME, b"\0")
        out += s.long_name.encode("latin-1")[:LONG_NAME - 1].ljust(LONG_NAME, b"\0")
        out += b"".join(struct.pack(">3I", *x) for x in s.slices)
    return out


def wishes(t: Trailer) -> dict[int, bytes]:
    """Wishes' parts, {} when the trailer has no section of ours"""
    s = t.section(WISHES)
    return parts(s.data) if s else {}


def describe(packed: bytes) -> list[str]:
    """a packed project in plain lines: what is behind the image"""
    frame, rest = split(packed)
    out = [f"the packed image: {len(frame)} B"]
    try:
        t = parse(rest, frame)
    except TrailerError as e:
        return [*out, f"behind it: {len(rest)} B, not used ({e})" if rest else "nothing behind it"]
    out.append(f"the trailer: {len(rest)} B, sections {', '.join(str(s.number) for s in t.sections)}")
    for kind, name in KINDS.items():
        n = sum(r.kind == kind for r in t.records)
        if n:
            out.append(f"  records of kind {name}: {n}")
    p = wishes(t)
    if TUNING in p:
        out.append(f"  tuning {p[TUNING][0]}, root {p[TUNING][1]}, tracks {p[TUNING][2:4].hex()}")
    for s in read_samples(p.get(SAMPLES, b"")):
        where = "in the library" if s.library else "no library sample"
        out.append(f"  sample {'ABCD'[s.slot >> 7]}{(s.slot & 127) + 1}: {s.long_name or s.name}, {s.entry[1]} frames, "
                   f"{len(s.slices)} slices, {where}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    print("\n".join(describe(pathlib.Path(argv[0]).read_bytes())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
