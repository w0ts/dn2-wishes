"""Read-only probe of the stream words 87 USB MODE refuses on (docs/design/system/usb-temp-mode.md section 5, 2026-12-17).

    python scripts/usb_stream_probe.py --label "OB, no client" [--count 5] [--every 1] [--port Digitone]

USB MODE refuses to switch away from OVERBRIDGE while an Overbridge stream runs (reason 9) and away from USB AUDIO/MIDI while
an audio stream runs (reason 10, unless FORCE). The words it reads were found in stock 1.12's code (its SET_INTERFACE handler
0x40006514 starts and stops the streams), not yet on the DN2. This script reads them on the DN2, with the debug monitor's
PEEK (80; REMOTE CONTROL ON): no write, no key, nothing switched. One JSON line per read.

  mode 6 (OVERBRIDGE):     0x4030628c IN on (0x40003036 sets 1, 0x4000307c clears), 0x40306264 OUT dTD head (0x400030e6
                           clears), and beside them 0x40306294 / 0x40306288 / 0x40306284 / 0x4030625c / 0x4030627c (seen
                           written by the same routines; read for comparison)
  mode 5 (USB AUDIO/MIDI): 0x4058eedc IN on (0x40003b32 sets, 0x40003c02 clears), 0x4058eeb0 OUT dTD head (0x40003ca8
                           clears), and 0x4058eed4 / 0x4058eee0 / 0x4058eed0 beside them

Run each state for a few seconds; the expected verdict is printed with each line ("idle" or "streaming"):
  1. OVERBRIDGE, no Overbridge client (the Overbridge engine and every plug-in closed)  -> expect idle
  2. OVERBRIDGE, the Digitone II plug-in or Overbridge app open and running             -> expect streaming
  3. USB AUDIO/MIDI, no app using the DN2's audio device                                -> expect idle
  4. USB AUDIO/MIDI, an app playing to or recording from it                              -> expect streaming
A state whose verdict is not the expected one means the flag is wrong: tell the main session (usbtmp.c OB_* / AM_*).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools/dn2tools/src"))

MODE = 0x4058F2A8
OB_WORDS = {"ob_in_on": 0x4030628C, "ob_out_head": 0x40306264, "ob_6294": 0x40306294, "ob_6288": 0x40306288,
            "ob_6284": 0x40306284, "ob_625c": 0x4030625C, "ob_627c": 0x4030627C}
AM_WORDS = {"am_in_on": 0x4058EEDC, "am_out_head": 0x4058EEB0, "am_eed4": 0x4058EED4, "am_eee0": 0x4058EEE0,
            "am_eed0": 0x4058EED0}


def be32(b: bytes) -> int:
    return int.from_bytes(b[:4], "big")


def verdict(mode: int, w: dict[str, int]) -> str:
    """what usbtmp.c busy() decides from these words"""
    if mode == 6:
        return "streaming (reason 9)" if w["ob_in_on"] or w["ob_out_head"] else "idle"
    if mode == 5:
        return "streaming (reason 10)" if w["am_in_on"] or w["am_out_head"] else "idle"
    return "idle (no stream check in this mode)"


def read_once(ch) -> dict:
    names = ["mode", *OB_WORDS, *AM_WORDS]
    addrs = [MODE, *OB_WORDS.values(), *AM_WORDS.values()]
    vals = [be32(d) for d in ch.peek_many([(a, 4) for a in addrs])]
    w = dict(zip(names, vals))
    return {"mode": w["mode"], "verdict": verdict(w["mode"], w), "words": {k: f"{v:#x}" for k, v in w.items() if k != "mode"}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True, help="the state being probed, e.g. 'OB, no client'")
    ap.add_argument("--count", type=int, default=5)
    ap.add_argument("--every", type=float, default=1.0)
    ap.add_argument("--port", default="Digitone", help="a part of the MIDI port's name (mode 6: 'Digitone OB')")
    a = ap.parse_args()
    from dn2tools.channel import TestChannel
    from dn2tools.unit import MidoUnit
    unit = MidoUnit(want=a.port, timeout=2.0, tries=1)
    try:
        ch = TestChannel(unit)
        print(json.dumps({"label": a.label, "build": ch.info().label, "port": unit.name}), flush=True)
        for k in range(a.count):
            try:
                line = read_once(ch)
            except Exception as e:  # REMOTE CONTROL OFF or no monitor: PEEK refused; said, not hidden
                line = {"error": f"{type(e).__name__}: {e}"}
            print(json.dumps({"t": time.strftime("%H:%M:%S"), "label": a.label, **line}), flush=True)
            if k + 1 < a.count:
                time.sleep(a.every)
    finally:
        unit.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
