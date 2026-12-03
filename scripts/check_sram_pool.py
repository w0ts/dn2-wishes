"""The SRAM the frame borrows from stock (csrc/include/sram_pool.h), checked in the build's MAIN OS (2026-12-02).

    python scripts/check_sram_pool.py STOCK_SECTION_3 BUILD_SECTION_3

O (0x80001000..0x80001a20) is the link send's overflow source: 0x400cf922 copies a frame longer than 2,800 B's tail
there (0x400cf7f8, eDMA ch 15) and only then. Stock 1.12 sends 2,688 B from its two callers (`pea 0xa80` at
0x40025e9a and 0x400d1146), so O is never written or read by stock. This holds only while, in the build's image:

  1. both callers still push 0xa80 right before their `jsr 0x400cf922`, and no other call of 0x400cf922 exists;
  2. 0x400cf922 still compares with 2,800 (`cmpa.l #2800,%a2 ; ble`) before its only call of 0x400cf7f8, and nothing
     else calls 0x400cf7f8;
  3. the stock part of the image (below our appended area) names an address in O or in P0 (the tail,
     0x8000f980..0x80010000) exactly where stock 1.12 does (the same sites, the same values): no edit of ours or of a
     later upstream adds a user of either.

A newer upstream that sends longer frames, or any edit that touches these sites, fails here: then O is not ours.
Last line PASS or FAIL.
"""
from __future__ import annotations

import pathlib
import struct
import sys

BASE = 0x40000400                       # section 3's load address
AREA = 0x4030C980                       # our appended area (dn2_111.h DNFW_AREA): our own code from here
O = (0x80001000, 0x80001A20)
P0 = (0x8000F980, 0x80010000)
SITES = {                               # address: the bytes stock 1.12 has there
    0x40025E9A: bytes.fromhex("48780a80 4eb9400cf922"),                    # pea 0xa80 ; jsr 0x400cf922 (the frame)
    0x400D1146: bytes.fromhex("48780a80 33c04244198c 4eb9400cf922"),       # pea 0xa80 ; ... ; jsr (the service push)
    0x400CF96E: bytes.fromhex("b5fc00000af0 6f12"),                          # cmpa.l #2800,%a2 ; ble.s (no overflow)
    0x400CF980: bytes.fromhex("4ebafe76"),                                   # jsr 0x400cf7f8 (the overflow send)
}
SEND, OVERFLOW = 0x400CF922, 0x400CF7F8


def calls_to(img: bytes, target: int, limit: int) -> list[int]:
    """every jsr (abs.l, pc + d16) and bsr (.w, .l) whose target is TARGET, in the image below LIMIT"""
    out = []
    for off in range(0, min(len(img), limit - BASE) - 6, 2):
        pc = BASE + off
        op = img[off:off + 2]
        if op == b"\x4e\xb9" and struct.unpack(">I", img[off + 2:off + 6])[0] == target:
            out.append(pc)
        elif op == b"\x4e\xba" and pc + 2 + struct.unpack(">h", img[off + 2:off + 4])[0] == target:
            out.append(pc)
        elif op == b"\x61\x00" and pc + 2 + struct.unpack(">h", img[off + 2:off + 4])[0] == target:
            out.append(pc)
        elif op == b"\x61\xff" and pc + 2 + struct.unpack(">i", img[off + 2:off + 6])[0] == target:
            out.append(pc)
    return out


def names(img: bytes, limit: int) -> list[tuple[int, int]]:
    """(site, value) of every big-endian long at an even offset below LIMIT whose value lies in O or P0"""
    out = []
    for off in range(0, min(len(img), limit - BASE) - 4, 2):
        v = struct.unpack(">I", img[off:off + 4])[0]
        if O[0] <= v < O[1] or P0[0] <= v < P0[1]:
            out.append((BASE + off, v))
    return out


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    stock, build = (pathlib.Path(p).read_bytes() for p in sys.argv[1:3])
    bad = []
    for at, want in SITES.items():
        for name, img in (("stock", stock), ("build", build)):
            got = img[at - BASE:at - BASE + len(want)]
            if got != want:
                bad.append(f"{name} {at:#x}: {got.hex()} (expected {want.hex()})")
    for name, img in (("stock", stock), ("build", build)):
        s, o = calls_to(img, SEND, len(img) + BASE), calls_to(img, OVERFLOW, len(img) + BASE)
        if s != [0x40025E9E, 0x400D1150]:
            bad.append(f"{name}: calls of {SEND:#x} at {[hex(x) for x in s]} (expected 0x40025e9e, 0x400d1150)")
        if o != [0x400CF980]:
            bad.append(f"{name}: calls of {OVERFLOW:#x} at {[hex(x) for x in o]} (expected 0x400cf980)")
    ns, nb = names(stock, AREA), names(build, AREA)
    if ns != nb:
        extra = sorted(set(nb) - set(ns))
        gone = sorted(set(ns) - set(nb))
        bad.append(f"names of O / P0 in the stock part: added {[(hex(a), hex(v)) for a, v in extra][:8]}, "
                   f"gone {[(hex(a), hex(v)) for a, v in gone][:8]}")
    for b in bad:
        print("  " + b)
    if bad:
        print(f"FAIL {len(bad)} problem(s): O (the link's overflow source) or P0 may not be ours")
        return 1
    print(f"PASS the link sends 2,688 B from its two callers, the overflow only past 2,800 B; stock names O / P0 at "
          f"{len(ns)} site(s), the build at the same: {', '.join(f'{a:#x}={v:#x}' for a, v in ns)[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
