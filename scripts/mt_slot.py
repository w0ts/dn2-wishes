"""Multitone's slot formats on the Mac side (docs/design/multitone/multiboot.md, "Stage 1 speed, round 2"; csrc/multitone/s1.h).

v1 holds a firmware's OS container as the .syx carries it; stage 1 unpacks its MAIN OS at every chained boot. v2
holds the MAIN OS already unpacked, then the container's other bytes; stage 1 reads and checks it, nothing more.
The unpacking happens here (and in the page's module, site/wishes-multitone.js), with stage 1's own checks:

  main_os(container)       stage1.c main_os(): the ELE3 magic, 1..16 sections, the table inside the container,
                           section 3 with dest 0x40000400, its stored length, its stream length and its byte sum;
  depack(stream, out_max)  depack.S's bounded depacker, step for step: it fails (None) where depack.S returns 0
                           (a byte past the stream, a literal or a copy past out_max, a gamma over 0x02000000, an
                           offset of 0 or before the output, the end marker not the stream's last byte);
  slot_v2(container)       -> the v2 header's fields and the payload, every bound of s1.h mt1_slot2_room checked;
                           its base (base_of: 0x0112 or 0x0111, read from the code, never from the header's text;
                           MT111, 2026-12-28: the kit's mtkit/bases.py, fgsites.h's two tables).

    python scripts/mt_slot.py FIRMWARE.syx      (prints both formats' sizes and CRCs; writes nothing)
"""

from __future__ import annotations

import pathlib
import struct
import sys
import zlib
from dataclasses import dataclass

ELE3 = 0x454C4533
IMAGE = 0x40000400                     # mt.h MT_IMAGE
IMG_MIN = 0x00100000                   # mt.h MT_IMG_MIN
IMG_MAX = 0x00500000                   # s1.h MT1_IMG_MAX (5 MiB since stage 1 1.3.0; 4 MiB until 1.2.x)
CONT_MAX = 0x001F0000                  # s1.h MT1_CONT_MAX (2 MiB - 64 KiB since 1.3.0; 0x2F0000 in 1.1..1.2.x; 0x300000
                                       # until 1.1: the services below the kernel)
V1_ROOM = CONT_MAX - 512               # s1.h: a v1 container's bytes (guestrx.c CONT_ROOM)
V2_ROOM = CONT_MAX - 512               # s1.h MT1_V2_ROOM: a v2 slot's ranges (each padded to 4)
NOR_SPAN = 0x00400000 - 0x00080000     # mt.h MT_CONT_HI - MT_CONT_LO
RANGES = 4                             # mt.h MT_RANGES
MAGIC_SLOT = 0x4D54534C                # 'MTSL'
BASE = 0x0112                          # a v1 slot's (1.12 only); a v2 slot's is its image's (base_of)
CONFORMANCE = pathlib.Path(__file__).resolve().parent.parent / "third_party/multitone/conformance"
GAMMA_MAX = 0x02000000
BIAS, REUSE, FAR = 767, 2, 3328


def be32(b: bytes, at: int) -> int:
    return struct.unpack_from(">I", b, at)[0]


def byte_sum(b: bytes) -> int:
    return sum(b) & 0xFFFFFFFF


def main_os(c: bytes) -> tuple[bytes, int, int] | None:
    """stage1.c main_os(): -> (section 3's stream, its offset in C, its stored length), or None"""
    if len(c) < 0x20 or be32(c, 0) != ELE3:
        return None
    count = be32(c, 0x1C)
    if count == 0 or count > 16 or 0x20 + 16 * count > len(c):
        return None
    for k in range(count):
        sid, off, stored, dest = struct.unpack_from(">4I", c, 0x20 + 16 * k)
        if sid != 3:
            continue
        if dest != IMAGE or stored < 8 or off > len(c) or stored > len(c) - off:
            return None
        n, total = be32(c, off), be32(c, off + 4)
        if n > stored - 8:
            return None
        stream = c[off + 8:off + 8 + n]
        if byte_sum(stream) != total:
            return None
        return stream, off, stored
    return None


class _Fail(Exception):
    pass


def depack(src: bytes, out_max: int) -> bytes | None:
    """depack.S mt1_depack, bounded: -> the output, or None where depack.S returns 0"""
    end = len(src)
    out = bytearray()
    st = {"p": 0, "tag": 0, "left": 0}

    def byte() -> int:
        if st["p"] >= end:
            raise _Fail
        v = src[st["p"]]
        st["p"] += 1
        return v

    def bit() -> int:
        if st["left"] == 0:
            st["tag"], st["left"] = byte(), 8
        st["left"] -= 1
        return (st["tag"] >> st["left"]) & 1

    def gamma() -> int:
        v = 1
        while True:
            v = (v << 1) | bit()
            if bit():
                return v
            if v > GAMMA_MAX:
                raise _Fail

    last = 1
    try:
        while True:
            if bit():
                v = byte()
                if len(out) >= out_max:
                    raise _Fail
                out.append(v)
                continue
            g = gamma()
            if g == REUSE:
                off = last
            else:
                raw = ((g << 8) + byte()) & 0xFFFFFFFF
                if raw == BIAS:
                    return bytes(out) if st["p"] == end else None
                off = (raw - BIAS) & 0xFFFFFFFF
                last = off
            hi = bit()
            n = 2 * hi + bit()
            if n == 0:
                n = gamma() + 2
            if off > FAR:
                n += 1
            n += 1
            if off == 0 or off > len(out) or n > out_max - len(out):
                raise _Fail
            if off >= n:                         # (the same bytes as depack.S's forward copy)
                at = len(out) - off
                out += out[at:at + n]
            else:
                for _ in range(n):               # overlapping copies run forward, byte by byte
                    out.append(out[-off])
    except _Fail:
        return None


@dataclass(frozen=True)
class Slot2:
    """a v2 slot: the header's fields (s1.h struct mt1_slot2, its name apart) and the payload the receiver writes"""
    img_len: int
    img_crc: int
    ranges: tuple[tuple[int, int, int], ...]       # (off in the container, len, crc)
    payload: bytes
    base: int = BASE                               # the stock OS the image is built on (base_of)

    @property
    def length(self) -> int:
        return len(self.payload)

    @property
    def crc(self) -> int:
        return zlib.crc32(self.payload)

    def header(self, name: bytes = b"", flags: int = 0) -> bytes:
        """the 128-byte header stage 1 reads (guestrx.c writes the same from BEGIN2's fields)"""
        rr = list(self.ranges) + [(0, 0, 0)] * (RANGES - len(self.ranges))
        body = struct.pack(">6I", MAGIC_SLOT, 2, self.base, self.length, self.crc, flags) + name[:31].ljust(32, b"\0")
        body += struct.pack(">3I", self.img_len, self.img_crc, len(self.ranges))
        body += b"".join(struct.pack(">3I", *r) for r in rr) + bytes(8)
        return body + struct.pack(">I", zlib.crc32(body))

    def begin2_args(self, slot: int, name: bytes = b"", desc_off: int | None = None,
                    note: bytes | None = None) -> bytes:
        """BEGIN2's arguments (guestrx.c cmd 8); protocol 6: the name is ignored (send zeros), DESC_OFF the MTFW
        descriptor's offset in the image (desc_off()), after the ranges; protocol 7: NOTE (up to 32 bytes, the slot's
        note record written by END) after DESC_OFF (0xFFFFFFFF there when the image has no descriptor)"""
        rr = list(self.ranges) + [(0, 0, 0)] * (RANGES - len(self.ranges))
        if note is not None and desc_off is None:
            desc_off = 0xFFFFFFFF
        return (struct.pack(">4I", slot, self.length, self.crc, self.base) + name[:31].ljust(32, b"\0")
                + struct.pack(">3I", self.img_len, self.img_crc, len(self.ranges))
                + b"".join(struct.pack(">3I", *r) for r in rr)
                + (struct.pack(">I", desc_off) if desc_off is not None else b"")
                + (note[:32].ljust(32, b"\0") if note is not None else b""))

    def desc_off(self) -> int | None:
        """the image's one MTFW descriptor that checks (dnfw.multitone.identity.find), its offset; None when none"""
        from dnfw.multitone import identity as I
        good, _ = I.find(self.payload[:self.img_len])
        return good[0][0] if len(good) == 1 else None


def room(img_len: int, ranges, length: int) -> int:
    """s1.h mt1_slot2_room, the same bounds: -> the ranges' staged bytes, or 0"""
    if img_len < IMG_MIN or img_len > IMG_MAX or not 1 <= len(ranges) <= RANGES or ranges[0][0] != 0:
        return 0
    total = nxt = 0
    for off, ln, _ in ranges:
        if ln == 0 or off < nxt or ln > NOR_SPAN or off > NOR_SPAN - ln:
            return 0
        nxt = off + ln
        padded = (ln + 3) & ~3
        if padded > V2_ROOM - total:
            return 0
        total += padded
    return total if length == ((img_len + 511) & ~511) + total else 0


def base_of(img: bytes) -> int:
    """BEGIN2's base word for IMG (the kit's mtkit.slot.base_of): the stock OS whose every site and anchor it holds,
    else the one whose MAIN OS sectors it keeps, else 0x0112 (the receiver then names the site that differs)"""
    if str(CONFORMANCE) not in sys.path:
        sys.path.insert(0, str(CONFORMANCE))
    from mtkit import slot as kit_slot
    return kit_slot.base_of(img)


def slot_v2(c: bytes) -> Slot2:
    """the container C (from its ELE3 magic) -> its v2 slot; ValueError when stage 1 would refuse it"""
    found = main_os(c)
    if found is None:
        raise ValueError("no MAIN OS stage 1 takes (section 3: its table entry, stream length or byte sum)")
    stream, off, stored = found
    img = depack(stream, IMG_MAX)
    if img is None or len(img) < IMG_MIN:
        raise ValueError("section 3 does not unpack inside stage 1's bounds")
    parts = [(0, c[:off])]
    if off + stored < len(c):
        parts.append((off + stored, c[off + stored:]))
    payload = bytearray(img)
    payload += bytes(-len(payload) % 512)
    ranges = []
    for o, data in parts:
        ranges.append((o, len(data), zlib.crc32(data)))
        payload += data + bytes(-len(data) % 4)
    s = Slot2(len(img), zlib.crc32(img), tuple(ranges), bytes(payload), base_of(bytes(img)))
    if not room(s.img_len, s.ranges, s.length):
        raise ValueError(f"the v2 slot is out of stage 1's bounds (image {s.img_len:,} B, ranges "
                         f"{sum(r[1] for r in s.ranges):,} B)")
    return s


def container(path: pathlib.Path) -> bytes:
    """a firmware .syx -> its OS container from its ELE3 magic (as the SPI NOR keeps it at 0x80000)"""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
    from dnfw.firmware.load import load
    raw = load(path.read_bytes()).raw_container
    at = raw.find(b"ELE3")
    if at < 0:
        raise ValueError("no ELE3 container in that file")
    return bytes(raw[at:])


def main(argv: list[str]) -> int:
    for p in map(pathlib.Path, argv):
        c = container(p)
        s = slot_v2(c)
        print(f"{p.name}: v1 {len(c):,} B (CRC {zlib.crc32(c):08x}); v2 {s.length:,} B (CRC {s.crc:08x}): image "
              f"{s.img_len:,} B (CRC {s.img_crc:08x}), ranges " +
              ", ".join(f"{o:#x}+{n:,} ({k:08x})" for o, n, k in s.ranges))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
