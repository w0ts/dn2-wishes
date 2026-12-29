"""A guest over 4 MiB unpacked, for the stage-1 gate (Multitone stage 1 1.3.0, the User 2026-12-27: MT1_IMG_MAX raised
from 4 MiB to 5 MiB). Emulator use only: the file is never installed on a DN2.

    python scripts/emu_mt_big.py GUEST.syx OUT.syx [--img-len N]

GUEST's MAIN OS (section 3) with zeros appended after its last byte (after a Wishes build's DNFW area, which the
platform loader reads by its own length) up to N bytes (default s1.h MT1_IMG_MAX, the new bound itself: the image
part of stage 1's window filled to its end); section 3 packed again and the file built again (dnfw.firmware.build:
the trailer, the checksum, the transport). Every byte the guest runs is GUEST's; only the image's length grows: what
stage 1 stages and checks, the kernel copies to 0x40000400, and the receiver writes and reads back. The result goes
through the gate as a v2 slot (s1:big2: staged, booted, equal to its direct boot; rx-checks rx_big: installed through
stage 1's own receiver). Stage 1 1.2.x (img_max 4 MiB) refuses it: big_errors() says so when it does not.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

OLD_IMG_MAX = 0x00400000                     # s1.h MT1_IMG_MAX until stage 1 1.2.x


def img_max() -> int:
    """s1.h MT1_IMG_MAX, read from the header (dnfw.multitone.guestfit)"""
    from dnfw.multitone import guestfit
    return guestfit.limits()["MT1_IMG_MAX"]


def padded_bytes(guest: bytes, img_len: int) -> bytes:
    """GUEST (a .syx) with its MAIN OS zero-padded to IMG_LEN bytes, the file built again"""
    from dnfw.firmware.build import build, replacement
    from dnfw.firmware.load import load
    fw = load(guest)
    sec = fw.container.find(3)
    img = sec.unpack() if sec is not None else None
    if not img:
        raise ValueError("the guest has no MAIN OS that unpacks (section 3)")
    if img_len < len(img):
        raise ValueError(f"the guest's MAIN OS is {len(img):,} B, more than {img_len:,} B already")
    return build(fw, {3: replacement(fw, 3, img + bytes(img_len - len(img)))})


def padded(guest: pathlib.Path, out: pathlib.Path, img_len: int | None = None) -> pathlib.Path:
    """OUT made from GUEST (padded_bytes), with IMG_LEN default MT1_IMG_MAX; OUT is returned"""
    out.write_bytes(padded_bytes(guest.read_bytes(), img_len or img_max()))
    return out


def big_errors(path: pathlib.Path) -> list[str]:
    """why PATH is not a guest over 4 MiB that this stage 1 takes and stage 1 1.2.x refuses ([] when it is)"""
    import mt_slot
    from dnfw.multitone import guestfit
    s2 = mt_slot.slot_v2(guestfit.container_of(path.read_bytes()))
    bad = []
    if s2.img_len <= OLD_IMG_MAX:            # (stage 1 1.2.x's mt1_slot2_room refuses exactly an image over it)
        bad.append(f"its MAIN OS is {s2.img_len:,} B, not over stage 1 1.2.x's {OLD_IMG_MAX:,} B")
    if not mt_slot.room(s2.img_len, s2.ranges, s2.length):
        bad.append("this stage 1's bounds (mt_slot.room) refuse it")
    return bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--img-len", type=int, help="the padded MAIN OS's length (default s1.h MT1_IMG_MAX)")
    a = ap.parse_args(argv)
    padded(a.guest, a.out, a.img_len)
    bad = big_errors(a.out)
    print(f"{a.out.name}: {'; '.join(bad) if bad else 'a guest over 4 MiB this stage 1 takes'}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
