"""Read-only probe of Multitone's +Drive range through the 7D 03 receiver (incident 2026-11-28, slot headers read 0).

Sends ONLY the two read commands of csrc/multitone/guestrx.c: 1 INFO and 7 SLOT (one u32: the slot). Never BEGIN,
WRITE, END, PICK, FORGET, ROUTE or RESTART: the command bytes are a fixed tuple checked before every send.

What it prints, for the record (mt_cli.py slots hides it: an invalid header there is just "used: False"):
  - INFO's words, raw (the root's pick / pending / tries / flags; NOTE: a valid root with pick 0 also reads as zeros,
    and a failed or invalid root read is shown as zeros too: INFO cannot tell a damaged root from an intact one);
  - for each slot 1..62: the SLOT status, how many of the 128 B are non-zero, the magic and version words, a CRC check
    as stage 1 makes it, and a short hex head;
  - the same reads a second time, and whether both passes returned identical bytes.

    python scripts/mt_probe.py [--slots 1-62] [--passes 2] [--out FILE.json]

mido + python-rtmidi are needed (flash_cli.py's); the framing is mt_cli.py's (stock7_cli.Link on F0 00 20 3C 7D 03).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

INFO, SLOT = 1, 7
READ_ONLY = (INFO, SLOT)
MAGIC_SLOT = 0x4D54534C                         # 'MTSL'
INFO_NAMES = ("proto", "receiving", "rx_slot", "next", "pick", "pending", "tries", "booted_as_guest", "slots",
              "healthy_state", "healthy_calls", "root_flags")


def send(lk, cmd: int, args: bytes = b"") -> tuple[int, bytes]:
    if cmd not in READ_ONLY:
        raise SystemExit(f"mt_probe sends only INFO and SLOT (asked for command {cmd})")
    return lk.request(cmd, args, timeout=2.0)


def header_view(st: int, d: bytes) -> dict:
    """one SLOT reply as numbers: status, non-zero bytes, magic, version, stage 1's own validity test"""
    view = {"status": st, "bytes": len(d), "nonzero": sum(1 for b in d if b), "head": d[:32].hex()}
    if st or len(d) < 64:
        return view
    magic, ver = struct.unpack(">II", d[:8])
    view.update(magic=f"{magic:08x}", version=ver)
    if magic == MAGIC_SLOT and ver == 1:
        view["valid"] = zlib.crc32(d[:60]) == struct.unpack(">I", d[60:64])[0]
    elif magic == MAGIC_SLOT and ver == 2 and len(d) >= 128:
        view["valid"] = zlib.crc32(d[:124]) == struct.unpack(">I", d[124:128])[0]
    else:
        view["valid"] = False
    return view


def one_pass(lk, slots: range) -> dict:
    st, d = send(lk, INFO)
    n = min(len(d) // 4, len(INFO_NAMES))
    info = {"status": st, **dict(zip(INFO_NAMES, struct.unpack(f">{n}I", d[:4 * n])))}
    raw, views = {}, {}
    for s in slots:
        st, d = send(lk, SLOT, struct.pack(">I", s))
        raw[s] = (st, bytes(d))
        views[s] = header_view(st, bytes(d))
    return {"info": info, "raw": raw, "views": views}


def parse_slots(text: str) -> range:
    lo, _, hi = text.partition("-")
    a, b = int(lo), int(hi or lo)
    if not 1 <= a <= b <= 62:
        raise SystemExit("slots 1..62")
    return range(a, b + 1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slots", default="1-62")
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--out", type=pathlib.Path)
    a = ap.parse_args(argv)
    from mt_cli import link
    lk = link()
    passes = [one_pass(lk, parse_slots(a.slots)) for _ in range(max(1, a.passes))]
    first = passes[0]
    print("INFO", first["info"])
    for s, v in first["views"].items():
        if v["status"] or v["nonzero"]:
            print(f"slot {s:2d}: {v}")
    zero = [s for s, v in first["views"].items() if not v["status"] and not v["nonzero"]]
    print(f"slots read as 128 B of zeros (status 0): {len(zero)} of {len(first['views'])}")
    same = all(p["raw"] == first["raw"] for p in passes[1:])
    print(f"{len(passes)} passes, identical bytes: {same}")
    if a.out:
        a.out.write_text(json.dumps([{"info": p["info"], "views": p["views"]} for p in passes], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
