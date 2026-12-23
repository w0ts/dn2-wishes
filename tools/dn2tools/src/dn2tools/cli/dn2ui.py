"""The Digitone II's screen and keys, remotely (a test build; docs/guides/tools/remote-ui.md).

    dn2ui snap [FILE.png]                     one frame -> PNG (prints the path)
    dn2ui mirror [--fps 8] [--png-dir DIR] [--window] [--seconds S]   the live screen: terminal, PNGs, or a window
    dn2ui show                                one frame as text in the terminal
    dn2ui arm | disarm | status               the handshake; the unit disarms itself after ARMTIME s without a command
    dn2ui press FUNC+SRC [--tap-ms 80]        a key or a chord (modifiers held, the last key tapped)
    dn2ui hold PLAY 600                       a key held for 600 ms
    dn2ui turn A +5 [--push] [--hand]         an encoder (A..H, LEVEL), with its push held if --push;
                                              --hand: as a hand turns (menus, lists: VOICE SETUP)
    dn2ui seq "FUNC+SRC" "turn:A:+3" "wait:0.5" "YES"
    dn2ui wait-for FILE.png|--changed [--timeout 3]
    dn2ui run SCENARIO.json [--out DIR]       a UI scenario file: {"name": ..., "steps": [...]} (docs/guides/tools/remote-ui.md)
    dn2ui read A                              the number in knob A..D's label (screen font reader)
    dn2ui set A 63                            turn knob A until its label reads 63 (closed loop)
    dn2ui list                                the items a list screen shows ('>' marks the highlighted)
    dn2ui pick NAME [--keys DOWN,UP] [--yes]  step through an open list until NAME is highlighted (closed loop),
                                              YES to take it; --keys FUNC+DOWN,FUNC+UP for a category column
    dn2ui insert 2 RECT                       track 2's INSERT (FX page 2, M.SEL) set to RECT, read back
    dn2ui machine 1 MD TRX-SD                 track 1's MACHINE SEL: category, then machine, read back
    dn2ui swap 3 WISHES FLNG                  track 3's FX swap A (FX page 1, A held): category, name; DN2 BR = stock
    dn2ui learn "0=DN2,FM TONE" "1=WISHES"    teach the list reader the glyphs of the open list (line=names)
    dn2ui keys                                the key names

press / hold / turn / seq arm first if the unit is not armed, and leave it armed (it times out by itself).
Destructive keys and chords are refused (SETTINGS; FUNC with anything but the page keys, arrows, PLAY,
STOP, PAGE, encoder pushes); --allow-destructive lifts that and is DANGEROUS: it can save over a project
or start an OS update. Every event goes to the event log (--log, default ~/Library/Caches/dn2tools/dn2ui-events.jsonl).
Driving the UI changes the project in RAM: use a scratch project.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

from .. import keys as K
from .. import listread as LR
from .. import readout as R
from .. import screen as S
from ..channel import TestChannel
from ..keys import CODES, ENCODERS, Blocked, Keys
from ..unit import NoTestChannel, StatusError
from .common import add_target_args, cost, open_unit


def _snap_name() -> str:
    return time.strftime("dn2-screen-%Y%m%d-%H%M%S.png")


def mirror(ch: TestChannel, a) -> int:
    period = 1.0 / max(0.5, min(a.fps, 20.0))
    end = time.monotonic() + a.seconds if a.seconds else None
    win = None
    if a.window:
        try:
            import tkinter as tk                    # the standard library's, when the Python has Tk
        except ImportError:
            print("this Python has no tkinter: showing the screen in the terminal instead")
        else:
            root = tk.Tk()
            root.title("Digitone II")
            img = tk.PhotoImage(width=S.W * a.scale, height=S.H * a.scale)
            tk.Label(root, image=img).pack()
            win = (root, img)
    png_dir = pathlib.Path(a.png_dir) if a.png_dir else None
    last, n, t_frame = None, 0, []
    try:
        while end is None or time.monotonic() < end:
            t0 = time.monotonic()
            h, whole = ch.screen_hash()
            if whole and h != last:
                frame = ch.screen(fresh=False)
                last = h
                n += 1
                if png_dir:
                    S.write_png(frame, png_dir / f"frame-{n:05d}.png", a.scale)
                if win:
                    root, img = win
                    _tk_put(img, frame, a.scale)
                    root.update()
                elif not png_dir:
                    sys.stdout.write("\x1b[H\x1b[2J" + S.text(frame) + f"\n frame {n}  hash {h:08x}\n")
                    sys.stdout.flush()
            elif win:
                win[0].update()
            t_frame.append(time.monotonic() - t0)
            ch.unit.wait(max(0.0, period - (time.monotonic() - t0)))
    except KeyboardInterrupt:
        pass
    if t_frame:
        print(f"{n} new frames; a poll took {1000 * sum(t_frame) / len(t_frame):.1f} ms on average")
    return 0


def _tk_put(img, frame: bytes, scale: int) -> None:
    px = S.rows(frame)
    data = " ".join("{" + " ".join(("#ffffff" if px[y // scale][x // scale] else "#000000")
                                   for x in range(S.W * scale)) + "}" for y in range(S.H * scale))
    img.put(data)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_target_args(ap)
    ap.add_argument("--allow-destructive", action="store_true",
                    help="DANGEROUS: lets SETTINGS and FUNC chords through (project save/overwrite, format, OS update)")
    ap.add_argument("--log", default=str(K.DEFAULT_LOG), help="the event log (JSON lines)")
    ap.add_argument("--fps", type=float, default=8.0)
    ap.add_argument("--seconds", type=float, default=0.0, help="mirror: stop after this long (0: until Ctrl-C)")
    ap.add_argument("--png-dir", default=None)
    ap.add_argument("--window", action="store_true")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--tap-ms", type=int, default=80)
    ap.add_argument("--push", action="store_true", help="turn: hold the encoder's push while turning")
    ap.add_argument("--hand", action="store_true",
                    help="turn: as a hand turns (records of 4 counts, 80 ms apart): menu and list knobs (VOICE SETUP, "
                         "the TYPE list) eat a one-record turn whole; their first ~8 counts are eaten")
    ap.add_argument("--timeout", type=float, default=3.0)
    ap.add_argument("--changed", action="store_true", help="wait-for: any change from the current frame")
    ap.add_argument("--out", default=None, help="run: where the snaps go (default: the scenario's name)")
    ap.add_argument("--keys", default="DOWN,UP", help="pick: the forward and back keys")
    ap.add_argument("--yes", action="store_true", help="pick: press YES once the item is highlighted")
    ap.add_argument("command")
    ap.add_argument("args", nargs="*")
    a = ap.parse_args(argv)
    if a.command == "keys":
        print("keys:", " ".join(CODES), "\nencoders:", " ".join(ENCODERS))
        return 0
    unit = open_unit(a)
    ch = TestChannel(unit)
    keys = Keys(ch, allow_destructive=a.allow_destructive, log=a.log)
    try:
        cmd = a.command
        if cmd in ("press", "hold", "turn", "seq", "run", "set", "pick", "insert", "machine", "swap"):
            if not ch.arm_status().armed:
                s = keys.arm()
                print(f"armed (auto-disarm after {s.timeout_s} s without a command)")
        if cmd == "snap":
            path = S.write_png(ch.screen(), a.args[0] if a.args else _snap_name(), a.scale)
            cost(unit, "SCREEN x8", a.quiet)
            print(path.resolve())
        elif cmd == "show":
            print(S.text(ch.screen()))
        elif cmd == "mirror":
            return mirror(ch, a)
        elif cmd == "arm":
            s = keys.arm()
            print(f"armed{' WITH DESTRUCTIVE KEYS ALLOWED' if s.destructive else ''}; auto-disarm after {s.timeout_s} s")
        elif cmd == "disarm":
            keys.disarm()
            print("disarmed")
        elif cmd == "status":
            s = ch.state()
            print(f"armed {s.armed}{' (destructive)' if s.destructive else ''}, {s.seconds_left} s left, held {s.held}, "
                  f"pending {s.pending}")
        elif cmd == "press":
            for combo in a.args:
                keys.press(combo, a.tap_ms)
                cost(unit, f"KEY {combo}", a.quiet)
        elif cmd == "hold":
            keys.hold(a.args[0], int(a.args[1]))
        elif cmd == "turn":
            keys.turn(a.args[0], int(a.args[1]), push=a.push, hand=a.hand)
        elif cmd == "seq":
            keys.sequence(a.args)
        elif cmd == "read":
            v = R.read_value(ch.screen(), a.args[0])
            print("no number shown (turn the knob first)" if v is None else v)
            return 0 if v is not None else 1
        elif cmd == "set":
            r = R.set_value(lambda e, c: keys.turn(e, c), ch.screen, a.args[0], int(a.args[1]))
            print(f"{'OK' if r.ok else 'FAILED'}: {a.args[0].upper()} reads {r.value} (wanted {a.args[1]}), {r.turns} turns")
            return 0 if r.ok else 1
        elif cmd == "list":
            items = LR.read_items(ch.screen())
            for it in items:
                print(f"{'>' if it.highlighted else ' '} line {it.line} x {it.x0:3d}  {it.text}")
            return 0 if items else 1
        elif cmd == "pick":
            k = tuple(a.keys.split(","))
            if len(k) != 2:
                raise SystemExit("--keys is two keys: forward,back")
            r = LR.pick(lambda key: keys.press(key), ch.screen,
                        lambda ref: keys.wait_for_screen(lambda f: f != ref, timeout=1.0), a.args[0], k)
            print(f"{'OK' if r.ok else 'NOT FOUND'}: {a.args[0].upper()} after {r.presses} presses"
                  + ("" if r.ok else f"; highlighted on the way: {', '.join(r.seen)}"))
            if r.ok and a.yes:
                keys.press("YES")
            return 0 if r.ok else 1
        elif cmd == "insert":
            ok, msg = _insert(keys, ch, int(a.args[0]), a.args[1])
            print(("OK: " if ok else "FAILED: ") + msg)
            return 0 if ok else 1
        elif cmd in ("machine", "swap"):
            ok, msg = _two_column(keys, ch, cmd, int(a.args[0]), a.args[1], a.args[2])
            print(("OK: " if ok else "FAILED: ") + msg)
            return 0 if ok else 1
        elif cmd == "learn":
            labels = {int(k): v.split(",") for k, v in (x.split("=", 1) for x in a.args)}
            font = LR.learn(ch.screen(), labels)
            LR.save_font(font)
            print(f"{len(font)} glyphs: {''.join(sorted(set(font.values())))}")
        elif cmd == "run":
            import json
            sc = json.loads(pathlib.Path(a.args[0]).read_text())
            if set(sc) - {"name", "about", "steps"} or not isinstance(sc.get("steps"), list):
                raise SystemExit("a scenario is {\"name\": str, \"about\": str, \"steps\": [str, ...]}")
            out = pathlib.Path(a.out or sc.get("name", "scenario"))
            try:
                shots = keys.sequence(sc["steps"], out_dir=out)
            except AssertionError as e:
                print(f"FAIL {sc.get('name')}: {e}")
                return 1
            print(f"PASS {sc.get('name')}: {len(sc['steps'])} steps; {', '.join(shots) or 'no snaps'}")
        elif cmd == "wait-for":
            if a.changed:
                ref = ch.screen()
                got = keys.wait_for_screen(lambda f: f != ref, a.timeout)
            else:
                want = _load_png(a.args[0], a.scale)
                got = keys.wait_for_screen(want, a.timeout)
            print("matched" if got is not None else "timed out")
            return 0 if got is not None else 1
        else:
            raise SystemExit(f"unknown command {cmd!r} (dn2ui --help)")
    except Blocked as e:
        print(f"REFUSED: {e} (dn2ui --allow-destructive lifts this; dangerous)")
        return 3
    except NoTestChannel as e:
        print(f"no test channel: {e}")
        return 2
    except StatusError as e:
        print(e)
        return 1
    finally:
        unit.close()
    return 0


def _insert(keys: Keys, ch: TestChannel, track: int, name: str) -> tuple[bool, str]:
    """TRACK's insert to NAME: its FX page 2 found by its M.SEL label (never assumed), the list stepped closed loop,
    YES, then the list opened again to read back what is set."""
    keys.press(f"TRK+T{track}")
    ch.unit.wait(0.3)
    if not _to_fx_page(keys, ch, 2):
        return False, f"track {track}: FX page 2 (M.SEL) not reached"

    def open_list() -> bytes | None:
        keys.turn("A", 1)
        return keys.wait_for_screen(lambda f: not LR.on_insert_page(f) and bool(LR.highlighted(f)), timeout=2.0)

    if open_list() is None:
        return False, "the M.SEL list did not open"
    r = LR.pick(lambda k: keys.press(k), ch.screen,
                lambda ref: keys.wait_for_screen(lambda f: f != ref, timeout=1.0), name)
    if not r.ok:
        keys.press("NO")
        return False, f"{name} not in the list (seen: {', '.join(r.seen)})"
    keys.press("YES")
    if keys.wait_for_screen(LR.on_insert_page, timeout=2.0) is None:
        return False, "YES did not return to the insert page"
    ch.unit.wait(0.5)
    f = open_list()
    got = LR.highlighted(f) if f is not None else []
    keys.press("NO")
    keys.wait_for_screen(LR.on_insert_page, timeout=2.0)
    if name.upper() not in got:
        return False, f"read back {got}, not {name.upper()}"
    return True, f"track {track} insert {name.upper()} ({r.presses} presses), read back"


def _to_fx_page(keys: Keys, ch: TestChannel, page: int) -> bool:
    """FX page PAGE (1 or 2) of the current track. Page 2 is known by its M.SEL label; FX toggles the two pages.
    A message box (POOL FULL) can cover the label for ~2 s: each look waits up to 2.5 s before pressing FX."""
    for _ in range(4):
        if keys.wait_for_screen(LR.on_insert_page, timeout=2.5) is not None:
            if page == 2:
                return True
            keys.press("FX")
            return keys.wait_for_screen(lambda f: not LR.on_insert_page(f), timeout=1.5) is not None
        keys.press("FX")
        ch.unit.wait(0.5)
    return False


def _to_fx_page1(keys: Keys, ch: TestChannel) -> bool:
    return _to_fx_page(keys, ch, 1)


def _two_column(keys: Keys, ch: TestChannel, what: str, track: int, category: str, name: str) -> tuple[bool, str]:
    """MACHINE SEL (FUNC+SRC) or the FX swap A list (FX page 1, A's push held): the category column with
    FUNC+DOWN/UP, then the item with DOWN/UP, YES, then the list opened again to read both back. A list left open
    first is closed with NO, so FUNC+SRC cannot open another (2026-12-14: one left open led to FILTER 2 SEL)."""
    keys.press("NO")
    ch.unit.wait(0.4)
    keys.press(f"TRK+T{track}")
    ch.unit.wait(0.3)
    if what == "swap" and not _to_fx_page1(keys, ch):
        return False, f"track {track}: FX page 1 not reached"

    def open_list() -> bytes | None:
        if what == "machine":
            keys.press("FUNC+SRC")
        else:
            keys.hold("PUSHA", 1000)
        return keys.wait_for_screen(lambda f: len(LR.highlighted(f)) >= 2, timeout=2.0)

    if open_list() is None:
        return False, "the list did not open (or shows no category and item)"
    step = lambda k: keys.press(k)
    changed = lambda ref: keys.wait_for_screen(lambda f: f != ref, timeout=1.0)
    r1 = LR.pick(step, ch.screen, changed, category, ("FUNC+DOWN", "FUNC+UP"))
    r2 = LR.pick(step, ch.screen, changed, name) if r1.ok else r1
    if not (r1.ok and r2.ok):
        keys.press("NO")
        return False, f"{category if not r1.ok else name} not found (seen: {', '.join((r1 if not r1.ok else r2).seen)})"
    keys.press("YES")
    ch.unit.wait(1.0)
    if what == "swap" and not _to_fx_page1(keys, ch):
        return False, "after YES: FX page 1 not found again for the read-back"
    f = open_list()
    got = LR.highlighted(f) if f is not None else []
    keys.press("NO")
    ch.unit.wait(0.5)
    if category.upper() not in got or name.upper() not in got:
        return False, f"read back {got}, not {category.upper()} / {name.upper()}"
    return True, f"track {track} {what} {category.upper()} / {name.upper()} ({r1.presses}+{r2.presses} presses), read back"


def _load_png(path: str, scale: int) -> bytes:
    """a PNG this tool wrote (grey, SCALE) -> a frame"""
    import zlib
    data = pathlib.Path(path).read_bytes()
    i, idat, w = 8, b"", 0
    while i < len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        kind = data[i + 4:i + 8]
        if kind == b"IHDR":
            w = int.from_bytes(data[i + 8:i + 12], "big")
        elif kind == b"IDAT":
            idat += data[i + 8:i + 8 + n]
        i += 12 + n
    raw = zlib.decompress(idat)
    sc = w // S.W
    px = [[raw[(y * sc) * (w + 1) + 1 + x * sc] > 127 for x in range(S.W)] for y in range(S.H)]
    return S.from_rows(px)


if __name__ == "__main__":
    raise SystemExit(main())
