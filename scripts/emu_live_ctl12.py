"""Live control's requests PAGES (67), LOOP (68), LENGTH (69) entered through the link's own receive path (csrc/sampler/link.c smp_rx), not lc_rx.

The stage 10 / 11 steps (emu_live_ctl10.py, emu_live_ctl11.py) call lc_rx directly, so they never saw that smp_rx answered status 2 to
67..69 (measured 2026-11-30 on the unit). This step sends a SysEx frame to smp_rx exactly as the USB host's arrives (header, 7-bit
packed [id hi, id lo, cmd, args]) and reads the reply the firmware hands to stock's sender:

    LIVE ON (44 [1, 1])     status 0
    LOOP    (68 [0, 8])     status 0, data [0, 8]
    PAGES   (67 [0])        status 0
    LENGTH  (69 [255, 8])   status 0
    a control: cmd 66 (a push only, never a request) keeps answering status 2, so a status 0 above is the dispatch, not a catch-all

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot, the pattern stopped.

Usage (bench): python -u scripts/emu_live_ctl12.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")
SCRATCH = L1.SCRATCH
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])       # link.c's sx_hdr
SOURCE_USB = 2                                          # smp_rx's source argument, as emu_linkread.py calls it

# (label, cmd, args, status wanted, data wanted or None)
CASES = (("LIVE ON", 44, bytes([1, 1]), 0, None),
         ("LOOP 0 8", 68, bytes([0, 8]), 0, bytes([0, 8])),
         ("PAGES 0", 67, bytes([0]), 0, None),
         ("LENGTH 255 8", 69, bytes([255, 8]), 0, None),
         # (dd448d25, stage 15: the Launchpad's commands renumbered: 73 GRID SPEED, 74 STEP NOTES, 75 STEP MUTE; 70 / 71
         # are Multitone's, 72 PRESET, 76 CUE SET; 77 / 78 are the +Drive library's MOVE K / MOVE FOLDER since upstream v0.79
         # (csrc/sampler/lib.c), 80 the debug monitor; 79 has nothing)
         ("STEP NOTES t1 s1 (stage 15)", 74, bytes([0, 0]), 0, bytes([0, 0])),
         ("STEP NOTES bad track (stage 15)", 74, bytes([16, 0]), 2, None),
         ("STEP MUTE bad mute byte (stage 15)", 75, bytes([0, 0, 2]), 2, None),
         ("GRID SPEED read t1 (stage 15)", 73, bytes([0]), 0, bytes([0])),
         ("GRID SPEED bad grid (stage 15)", 73, bytes([0, 4]), 2, None),
         ("control: cmd 79 (nothing there)", 79, bytes(), 2, None),
         ("control: cmd 66 (not a request)", 66, bytes(), 2, None))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    c = r.c
    fails: list[str] = []
    rows: list[dict] = []

    def smp_rx(cmd: int, args: bytes):
        """one request through smp_rx -> (status, data), or (None, b'') when nothing was sent"""
        msg = HDR + L1.pack7(bytes([0x12, 0x34, cmd]) + args) + b"\xF7"
        c.poke(SCRATCH, msg)
        r.sent.clear()
        c.call(r.lay["smp_rx"], SCRATCH, len(msg), SOURCE_USB)
        if not r.sent:
            return None, b""
        out = L1.unpack7(r.sent[-1][6:-1])              # (the frame ends with F7; the capture holds the message only)
        if len(out) < 4 or out[2] != cmd | 0x80:
            print(f"  (cmd {cmd}: {len(r.sent)} sent, last {r.sent[-1].hex()})", flush=True)
            return None, b""
        return out[3], bytes(out[4:])

    for label, cmd, args, want, data in CASES:
        s, d = smp_rx(cmd, args)
        rows.append({"case": label, "cmd": cmd, "args": args.hex(), "status": s, "data": d.hex()})
        print(f"  {label}: status {s}, data {d[:12].hex()} ({len(d)} bytes)", flush=True)
        if cmd == 44:
            r.lease = c.long(L1.FRAMES)
        if s != want:
            fails.append(f"{label}: status {s}, not {want}")
        elif data is not None and d[:len(data)] != data:
            fails.append(f"{label}: data {d[:len(data)].hex()}, not {data.hex()}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"rows": rows, "fails": fails}, indent=1))
    for f in fails:
        print("FAIL", f)
    print("PASS" if not fails else "FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
