"""Read-only snapshot of the DN2's USB MIDI / SysEx state (docs/research/coldfire/usb-stall.md, 2026-11-26).

    python scripts/usb_snapshot.py [--count N] [--every S] [--no-peek]

Sends only BUILDINFO, USBBOX (39, the black box: csrc/livectl/usbbox.c) and, while REMOTE CONTROL is ON, PEEK of stock
1.12's USB words (the whitelisted RAM). No write, no key. One JSON line per read; compare with a healthy unit's
(docs/research/coldfire/usb-stall.md "Reading it"). A build without the black box answers USBBOX with status 2: the PEEK part still runs.

At a stall, BEFORE power-cycling: close every web page that talks MIDI, run this from one tool only. If SysEx does
not answer at all, read the black box on the panel instead: hold [TEMPO] (the big meter), keep holding 5 s more.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools/dn2tools/src"))

from dn2tools.usbbox import USBBOX, FPS, WAITS, REGIONS, be32, be16, secs, summary, history, peeks  # the decoders live in dn2tools


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--every", type=float, default=1.0)
    ap.add_argument("--no-peek", action="store_true")
    a = ap.parse_args()
    from dn2tools.channel import TestChannel  # (here: the decoders above serve scripts/emu_usb_stall.py without mido)
    from dn2tools.unit import MidoUnit
    unit = MidoUnit(timeout=2.0, tries=1)
    try:
        ch = TestChannel(unit)
        print("build:", ch.info().label, flush=True)
        for k in range(a.count):
            line: dict = {"t": time.strftime("%H:%M:%S")}
            try:
                line["box"] = summary(unit.call(USBBOX, b"\x00"))
                if k == 0:
                    line["history"] = history(unit.call(USBBOX, b"\x01"))
            except Exception as e:  # a build without the black box: status 2
                line["box"] = f"no black box ({e})"
            if not a.no_peek:
                try:
                    line["peek"] = peeks(ch)
                except Exception as e:  # REMOTE CONTROL OFF: PEEK answers status 7
                    line["peek"] = f"no PEEK ({e})"
            print(json.dumps(line), flush=True)
            if k + 1 < a.count:
                time.sleep(a.every)
    finally:
        unit.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
