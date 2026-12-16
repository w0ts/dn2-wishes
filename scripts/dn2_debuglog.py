"""Read the DN2's debug log (100 DEBUG LOG, csrc/livectl/dbglog.c) over USB, read only, and print it oldest first:

    python scripts/dn2_debuglog.py [--layout src/dnfw/mods/waverider_code.json] [--out FILE.txt] [--raw FILE.bin]

The layout must be the running build's (its waverider_code.json): the ring's address comes from it. Each line: the entry's
number, the DN2's time in seconds since power-on (FRAMES / 1,500), the source (host / dn2), then the bytes in hex; our own
lines (source dn2, format 1) are also decoded: cue_frames, skl_fcount, skl_wd_fires, the IN rate (frames per packet), the
usbfs flags and the USB mode word. Nothing is written to the DN2 (the test channel's PEEK only)."""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent

DL_E, DL_N = 48, 340                                    # dbglog.c
PEEK = 144                                              # bytes a PEEK (the monitor's limit is 148)
FPS = 1500.0                                            # FRAMES a second


def read_ring(ch, base: int) -> bytes:
    size = DL_E * DL_N
    return b"".join(bytes(ch.peek(base + o, min(PEEK, size - o))) for o in range(0, size, PEEK))


def ours(b: bytes) -> str:
    if len(b) != 25 or b[0] != 1:
        return ""
    cue_frames, fcount, wd, rate, flags, mode = struct.unpack(">6I", b[1:])
    return (f"  cue_frames {cue_frames} skl_fcount {fcount} wd_fires {wd} in_rate {rate / 65536:.4f} "
            f"usbfs_on {flags >> 8} usbcue4 {flags & 0xFF} mode {mode}")


def lines(ring: bytes, seq: int) -> list[str]:
    out = []
    for k in range(max(0, seq - DL_N), seq):
        e = ring[(k % DL_N) * DL_E:(k % DL_N + 1) * DL_E]
        n, src, low, frames = e[0], e[1], struct.unpack(">H", e[2:4])[0], struct.unpack(">I", e[4:8])[0]
        body = e[8:8 + n]
        mark = "" if low == (k & 0xFFFF) else "  (overwritten while read)"
        who = ("host", "dn2")[src] if src < 2 else f"src{src}"
        out.append(f"{k:6d} {frames / FPS:10.3f}s {who:4s} {body.hex()}{ours(body) if src == 1 else ''}{mark}")
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--out", help="also write the lines to this file")
    p.add_argument("--raw", help="also write the ring's bytes and its counters to this file")
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    for need in ("dl_ring", "dl_seq", "dl_dropped"):
        if need not in lay:
            print(f"{need} not in {a.layout}: not a build with 100 DEBUG LOG", file=sys.stderr)
            return 2
    sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))   # the repo's copy of dn2tools
    channel = importlib.import_module("dn2tools.channel")
    unit = importlib.import_module("dn2tools.unit")
    ch = channel.TestChannel(unit.MidoUnit())
    seq0 = struct.unpack(">I", bytes(ch.peek(lay["dl_seq"], 4)))[0]
    ring = read_ring(ch, lay["dl_ring"])
    seq1 = struct.unpack(">I", bytes(ch.peek(lay["dl_seq"], 4)))[0]
    dropped = struct.unpack(">I", bytes(ch.peek(lay["dl_dropped"], 4)))[0]
    text = [f"# entries {seq1} (read from {seq0}), host lines dropped {dropped}, the newest {min(seq0, DL_N)} below"]
    text += lines(ring, seq0)
    print("\n".join(text))
    if a.out:
        pathlib.Path(a.out).write_text("\n".join(text) + "\n")
    if a.raw:
        pathlib.Path(a.raw).write_bytes(struct.pack(">3I", seq0, seq1, dropped) + ring)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
