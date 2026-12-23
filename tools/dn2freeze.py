"""2.0 freeze capture: what the DN2 still does when it seems frozen, read only, from the Mac, BEFORE any power cycle.

    scratch/remoteui/venv/bin/python tools/dn2freeze.py [--gap 2] [--out DIR]

Sends only reads: BUILDINFO, USBBOX (39, csrc/livectl/usbbox.c) sub 0 twice GAP seconds apart and sub 1 once, PEEK of stock
1.12's USB words, the frame record ring (csrc/stocklink) and DSP peeks of wr_ld's load-on-use words (tools/dn2lou.py's
readout). No write, no key, no note. Each part is tried on its own: one that does not answer is recorded as such and the
next is still tried. Everything goes to DIR/freeze-YYYYmmdd-HHMMSS.json (default: the current folder); the verdict is
printed.

The verdict tells the cases apart by the box's own counters, so it needs no one to say how the freeze was seen:
  audio      the box's frame clock (FRAMES, the audio interrupt's) moved between the two reads: the audio interrupt runs
  UI pass    the box's UI samples (ubx_sample, called once a UI pass in live.c lc_poll) moved: the unit's UI loop runs, the
             unit is not locked; a screen or keys that seem stuck are then the remote's view or one page's (try the
             panel's own keys: [NO], [FUNC]); not moved: the UI pass STOPPED, the box says how long ago and which waits
             were held (who, for how long)
  MIDI task  USBBOX answered at all: the MIDI task runs (it answers SysEx); no answer while the port is there: the
             SysEx path is dead: read the black box on the panel (hold [TEMPO], keep holding 5 s more) and photograph it
  DSP        wr_ld's ST, BLOCKS (one a DSP block: moving = the DSP runs its frames), LIVE / LOADING / WHY, the slots
Needs REMOTE CONTROL ON for PEEK and the DSP peeks (USBBOX answers without it), exactly one Digitone II on USB, and no other
tool or web page talking MIDI to it (close them first).
"""
from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

UB = importlib.import_module("dn2tools.usbbox")
FPS = UB.FPS
HELD_S = 1.0                                    # a wait held this long is named in the verdict


class ChDsp:
    """dn2lou.read_state's `dsp`: words by DSP peeks through one TestChannel"""

    def __init__(self, ch) -> None:
        self.ch = ch

    def words(self, address: int, n: int) -> list[int]:
        out: list[int] = []
        while len(out) < n:
            k = min(7, n - len(out))
            out += self.ch.dsp_peek(address + 4 * len(out), k, timeout_s=2.0)
        return out


def attempt(rec: dict, name: str, fn):
    """REC[NAME] = FN() or the error it raised (as text); -> the value or None"""
    t0 = time.monotonic()
    try:
        v = fn()
        rec[name] = v
        return v
    except Exception as e:  # every failure is a finding here: recorded, the next part still tried
        rec[name] = {"error": f"{type(e).__name__}: {e}", "after_s": round(time.monotonic() - t0, 2)}
        return None


def verdict(b1: dict | None, b2: dict | None, gap: float, dsp1: dict | None, dsp2: dict | None) -> list[str]:
    out = []
    if not isinstance(b1, dict) or "frames" not in b1:
        out.append("MIDI task: USBBOX did not answer: the SysEx path is dead (or this build has no black box). Read the "
                   "black box on the panel: hold [TEMPO], keep holding 5 s more, photograph the screen.")
    else:
        out.append("MIDI task: answers SysEx (USBBOX read).")
    if isinstance(b1, dict) and isinstance(b2, dict) and "frames" in b1 and "frames" in b2:
        df = (b2["frames"] - b1["frames"]) & 0xFFFFFFFF
        out.append(f"audio interrupt: {'RUNS' if df else 'STOPPED'} ({df} frames in {gap:.1f} s; {gap * FPS:.0f} expected)")
        du = (b2["ui_samples"] - b1["ui_samples"]) & 0xFFFFFFFF
        if du:
            out.append(f"UI pass: RUNS ({du} passes in {gap:.1f} s): the unit's UI loop is not locked. If the screen or "
                       "keys seemed stuck, it was the remote's view or one page: try the panel's [NO] and [FUNC].")
        else:
            out.append(f"UI pass: STOPPED, its last sample {b2['ui_sample_s']} s ago: the UI loop is locked.")
        held = [(k, b2[k]) for k in UB.WAITS if isinstance(b2.get(k), dict) and (b2[k]["s"] or 0) >= HELD_S]
        for k, w in held:
            out.append(f"  held: {k} by {w['who']} for {w['s']} s")
        if b2.get("midi_busy_s") and b2["midi_busy_s"] >= HELD_S:
            out.append(f"  the MIDI task busy for {b2['midi_busy_s']} s (in our send: {b2['in_our_send']})")
    if isinstance(dsp1, dict) and isinstance(dsp2, dict) and "BLOCKS" in dsp1 and "BLOCKS" in dsp2:
        db = (dsp2["BLOCKS"] - dsp1["BLOCKS"]) & 0xFFFFFFFF
        out.append(f"DSP: wr_ld ST {dsp2['ST']}, {'RUNS' if db else 'BLOCKS NOT MOVING'} ({db} blocks), LIVE "
                   f"{dsp2['LIVE']:#x}, LOADING {dsp2['LOADING']:#x}, WHY {dsp2['WHY']:#x}, DONE {dsp2['DONE']}")
    else:
        out.append("DSP: not read (REMOTE CONTROL OFF, or the debug monitor does not answer)")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--gap", type=float, default=2.0, help="seconds between the two reads (default 2)")
    p.add_argument("--out", type=pathlib.Path, default=pathlib.Path.cwd())
    p.add_argument("--port", default="Elektron Digitone II")
    a = p.parse_args(argv)
    rec: dict = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "gap_s": a.gap}
    chan = importlib.import_module("dn2tools.channel")
    unitm = importlib.import_module("dn2tools.unit")
    unit = attempt(rec, "port", lambda: unitm.MidoUnit(want=a.port, timeout=2.0, tries=1))
    b1 = b2 = d1 = d2 = None
    if isinstance(unit, unitm.MidoUnit):
        rec["port"] = unit.name
        ch = chan.TestChannel(unit)
        lou = importlib.import_module("dn2lou")
        dsp = ChDsp(ch)
        try:
            attempt(rec, "build", lambda: ch.info().label)
            b1 = attempt(rec, "box1", lambda: UB.summary(unit.call(UB.USBBOX, b"\x00")))
            d1 = attempt(rec, "dsp1", lambda: lou.read_state(dsp))
            attempt(rec, "history", lambda: UB.history(unit.call(UB.USBBOX, b"\x01")))
            time.sleep(a.gap)
            b2 = attempt(rec, "box2", lambda: UB.summary(unit.call(UB.USBBOX, b"\x00")))
            d2 = attempt(rec, "dsp2", lambda: lou.read_state(dsp))
            attempt(rec, "usb_words", lambda: UB.peeks(ch))
            fr = importlib.import_module("dn2tools.framering")
            attempt(rec, "frame_ring", lambda: fr.read_ring(ch, last=40))
        finally:
            unit.close()
    rec["verdict"] = verdict(b1, b2, a.gap, d1, d2)
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"freeze-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print("\n".join(rec["verdict"]))
    print(f"(all of it: {path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
