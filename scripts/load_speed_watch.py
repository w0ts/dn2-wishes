"""Time the sample loader on the DN2 from its STATUS (docs/design/sampling/load-speed.md, the DN2 plan).

    python scripts/load_speed_watch.py [--port "Digitone II"] [--load] [--every 0.1] [--quiet 3]

Polls SysEx 3 STATUS every EVERY seconds and prints, for each change: the time since the start, the loader's state
(0 idle, 1 read, 2 send, 3 verify, 4 done), the frame bytes sent to the DSP so far (smp_walk: K_FRAMES chunks that
checked out), the chunks sent again, and the rate since the first byte moved. --load first sends SysEx 6 LOAD (the
+Drive's image into the DSP again: the power-on load's own path, without a power cycle; sample tracks go silent and come
back as their samples arrive). Without --load it only watches: start it, then do the action on the DN2 (a LOAD TO
PROJECT from the +Drive browser, a project LOAD). It stops when nothing moved for QUIET seconds after something did.
Writes nothing on the DN2 but what LOAD itself does.
"""

from __future__ import annotations

import argparse
import pathlib
import struct
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

import dn2samples as D                                   # noqa: E402

if sys.platform == "win32":
    import winmidi as midi                                # noqa: E402
else:
    import anymidi as midi                                # noqa: E402  (macOS, Linux: mido)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", default="Digitone II")
    ap.add_argument("--load", action="store_true", help="send LOAD (6) first: the whole image again")
    ap.add_argument("--every", type=float, default=0.1)
    ap.add_argument("--quiet", type=float, default=3.0)
    a = ap.parse_args()
    port = midi.Port(a.port)
    try:
        link = D.Link(port)
        link.proto = struct.unpack(">H", link.call(D.HELLO)[:2])[0]
        t0 = time.monotonic()
        if a.load:
            n = struct.unpack(">I", link.call(D.LOAD, timeout=20.0)[:4])[0]
            print(f"{0.0:7.2f} s  LOAD asked: {n:,} bytes in the image")
        last, first_at, first_b, moved_at, moved = None, None, 0, t0, False
        while True:
            s = D.status(link)
            now = time.monotonic()
            key = (s.get("load_state"), s.get("loaded"), s.get("retried"))
            if key != last:
                if last is not None and s.get("loaded") != last[1]:
                    moved, moved_at = True, now
                    if first_at is None:
                        first_at, first_b = now, last[1]
                rate = ""
                if first_at is not None and now > first_at:
                    rate = f"  {(s['loaded'] - first_b) / (now - first_at) / 1e6:.3f} MB/s since the first byte"
                print(f"{now - t0:7.2f} s  state {s.get('load_state')}  loaded {s.get('loaded'):,}  "
                      f"retried {s.get('retried')}{rate}", flush=True)
                last = key
            if moved and now - moved_at > a.quiet:
                return 0
            time.sleep(a.every)
    except KeyboardInterrupt:
        return 0
    finally:
        port.close()


if __name__ == "__main__":
    raise SystemExit(main())
