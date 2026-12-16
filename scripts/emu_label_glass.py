"""The load labels (CLIP, DSP, CPU, RAM: csrc/meter/meter.c) reach the glass on a page with no full redraws, in the
ColdFire emulator, on the build and its own snapshot:

    python scripts/emu_label_glass.py --build BUILD.syx --snapshot SNAP [--work DIR] [--track 10 --taps 4] [--play]
                                      [--labels CLIP,DSP,CPU,RAM]

(--track 10 --taps 4: track 11's SYN page 1/4, ALGO, the DN2 report's page; --play: the sequencer running.)

2026-12-10, on the DN2 (main 482cbbb2): a 16-note chord on track 11 (FM TONE) clipped, mix_clip_at was stamped and the
blink ran alone (mtr_lbl_alone up 4 a second), but the CLIP label never showed on its SYN page, by eye or in the
screenshots. Here the glass is modelled byte for byte from every group sent to the panel controller (stock's sender
0x40131f04, followed at 0x40131f0c past the test channel's jmp), FRAMES follows stock's panel tick at the unit's rate
(tick_clock), and nothing forces a redraw: the page is stock's SYN page of a stock machine (FM TONE) at rest.

For each label (CLIP from a clip of an output in use stamped every tick for 1 s, as a held chord clips; DSP, CPU and RAM
from their event stamps, likewise), against the label as the forced one draws it (MTR_ICON_FORCE, a full redraw):
  - within 0.5 s of the first clip (event) the glass's label rows (54..62, x 100..126) show it lit;
  - at every tick the glass shows the label exactly when the firmware has it shown (MTR_ICON_SHOWN; not while a full
    redraw is due), the glass is BACK in the label rows, it is lit 30..70 % of the live time (the 2 Hz blink) and the
    blinks go alone (mtr_lbl_alone);
  - 3.5 s after the last clip (event) the label rows are the page's own again, on the glass and in BACK.
Exit 0 and "LABELGLASS OK" when every check holds; WORK/label_glass.json the facts (each tick's state).

Measured 2026-12-10 on main 5b88f67e (build 482cbbb2, the DN2's): LABELGLASS OK on track 1's SYN 2/4 and track 11's
SYN 1/4 (stopped; CLIP alone also playing): CLIP lit on the glass from the first tick, lit 124..129 of 242 live ticks, 15..16
blinks alone, glass == BACK at every tick, gone 3.5 s after. The DN2's "nothing shown" is not reproduced here.
"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
EM = importlib.import_module("emu_modulation")   # (scripts/ on the path first)

FB_BACK = 0x402A10CC
SET_DIRTY = 0x4011D5DE
GROUP_CONT = 0x40131F0C                 # stock's group sender past its first two instructions (glass.S)
SYN = (0, 1)
PLAY = (2, 3)
TICKS_S = 121                           # panel ticks a second (emulib.panel UNIT_TICKS)
MTR_AT_D, MTR_SHOWN, MTR_FORCE = 25, 28, 29   # meter.c's block: the label stamps (D, C, M), shown, forced
MTR_START_DONE = "mtr_start_done"
LABELS = (("CLIP", 8, None), ("DSP", 1, 0), ("CPU", 2, 1), ("RAM", 4, 2))   # (word, bit, its stamp's index from D)
X0, X1 = 100, 126                       # the labels' columns (meter.c ICON_TEMPO_X0, ICON_X1)
MASK = {6: 0x03, 7: 0xFE}               # the label rows 54..62 (meter.c LBL_M6, LBL_M7)


def rows(buf) -> bytes:
    """the label rows of BUF (a frame: 8 bytes a column, page p rows 8p..8p+7)"""
    return bytes(buf[8 * x + p] & MASK[p] for x in range(X0, X1 + 1) for p in (6, 7))


class Rig:
    def __init__(self, a, sym, work):
        from emulib.panel import Panel
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K
        self.sym, self.work = sym, work
        self.m = m = EM.machine(a.build, a.snapshot)
        self.pn = Panel(m, png_dir=str(work / "screens"))
        self.pn.tick_clock(EM.FRAMES)
        self.draws = 0
        self.fails, self.facts = [], {}

        def on_group(uc, ad, sz, us):           # (column, page, bytes) at sp + 20 past the 16 bytes saved
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            col, page, ptr = struct.unpack(">3I", m.read(sp + 20, 12))
            for k, b in enumerate(m.read(ptr, 8)):
                self.glass[8 * ((col & 0xFF) + k) + (page & 7)] = b

        def on_screen(uc, ad, sz, us):
            self.draws += 1
        m.uc.hook_add(UC_HOOK_CODE, on_group, begin=GROUP_CONT, end=GROUP_CONT)
        m.uc.hook_add(UC_HOOK_CODE, on_screen, begin=sym["wr_screen"], end=sym["wr_screen"])
        m.flush()
        self.pn.settle(3_000_000)
        self.glass = bytearray(self.back())

    def back(self) -> bytes:
        return bytes(self.m.read(self.m.long(FB_BACK), 1024))

    def long(self, va) -> int:
        return self.m.long(va)

    def wlong(self, va, v) -> None:
        self.m.write(va, struct.pack(">I", v & 0xFFFFFFFF))
        self.m.flush()

    def mtr(self, w) -> int:
        return self.long(self.sym["mtr_ram"] + 4 * w)

    def check(self, what, ok, detail=""):
        print(("  ok    " if ok else "  FAIL  ") + what + (f": {detail}" if detail else ""), flush=True)
        self.facts[what] = bool(ok)
        if not ok:
            self.fails.append(what)

    def redraw(self):
        EM.guest(self.m, SET_DIRTY, self.long(self.sym["wr_screen_obj"]))
        self.pn.run_ticks(4)

    def frames(self) -> int:
        return self.long(EM.FRAMES)

    def png(self, name, buf):
        p = self.work / "screens" / f"{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        self.pn.panel.write_png(bytes(buf), str(p))


def clear_events(r: Rig) -> None:
    for k in range(24):
        r.wlong(r.sym["mix_clip_at"] + 4 * k, 0)
    for k in range(3):
        r.wlong(r.sym["mtr_ram"] + 4 * (MTR_AT_D + k), 0)


def stamp(r: Rig, bit: int, idx) -> None:
    f = r.frames() | 1
    if idx is None:
        r.wlong(r.sym["mix_clip_at"] + 4 * 20, f)           # the analog outputs' clip (always in use)
    else:
        r.wlong(r.sym["mtr_ram"] + 4 * (MTR_AT_D + idx), f)


def forced(r: Rig, bit: int) -> bytes:
    """the label rows as the forced label draws them (steady, by a full redraw)"""
    r.wlong(r.sym["mtr_ram"] + 4 * MTR_FORCE, bit)
    r.redraw()
    out = rows(r.glass)
    r.png(f"forced-{bit}", r.glass)
    r.wlong(r.sym["mtr_ram"] + 4 * MTR_FORCE, 0)
    r.redraw()
    return out


def one_label(r: Rig, word: str, bit: int, idx, rep: dict) -> None:
    clear_events(r)
    r.pn.skip_frames(6000)                                  # every hold over
    r.pn.run_ticks(TICKS_S)
    r.redraw()
    bare = rows(r.glass)
    lit = forced(r, bit)
    r.check(f"{word}: the forced label differs from the page's own rows", lit != bare)
    r.pn.run_ticks(TICKS_S)
    a0, f0, d0 = r.long(r.sym["mtr_lbl_alone"]), r.long(r.sym["mtr_lbl_full"]), r.draws
    scr = r.long(r.sym["wr_screen_obj"])
    log = []
    hold = TICKS_S                                          # 1 s of events, then none
    for t in range(hold + 4 * TICKS_S + TICKS_S // 2):
        if t < hold:
            stamp(r, bit, idx)
        d = r.draws
        r.pn.run_ticks(1)
        g, b = rows(r.glass), rows(r.back())
        log.append({"tick": t, "frames": r.frames(), "shown": r.mtr(MTR_SHOWN), "glass": g == lit, "back": b == lit,
                    "same": g == b, "due": r.m.read(scr + 32, 1)[0], "draws": r.draws - d})
        if t in (TICKS_S // 4, TICKS_S // 2, hold + 4 * TICKS_S):
            r.png(f"{word}-t{t}", r.glass)
    a1, f1 = r.long(r.sym["mtr_lbl_alone"]), r.long(r.sym["mtr_lbl_full"])
    first = next((x["tick"] for x in log if x["glass"]), None)
    live = [x for x in log if x["tick"] < hold + TICKS_S]   # (the hold: 1 s for DSP/CPU/RAM, 3 s for CLIP)
    lit_ticks = sum(1 for x in live if x["glass"])
    # the firmware's belief (MTR_ICON_SHOWN) against the glass, except while a full redraw is due (it draws it next)
    belief = [x["tick"] for x in log if not x["due"] and x["glass"] != bool(x["shown"] & bit)]
    mism = [x["tick"] for x in log if not x["same"]]
    tail = [x for x in log if x["tick"] >= hold + int(3.5 * TICKS_S)]
    rep[word] = {"first_lit_tick": first, "lit_ticks_live": lit_ticks, "live_ticks": len(live), "alone": a1 - a0,
                 "full": f1 - f0, "page_draws": r.draws - d0, "belief_off": belief[:40], "glass_not_back": mism[:20],
                 "log": log}
    print(f"    {word}: first lit on the glass at tick {first}, lit {lit_ticks} of {len(live)} live ticks, blinks alone "
          f"{a1 - a0}, by a full redraw {f1 - f0}, page draws {r.draws - d0}, glass off the firmware's belief at "
          f"{len(belief)} ticks", flush=True)
    r.check(f"{word}: lit on the glass within 0.5 s of the first event", first is not None and first <= TICKS_S // 2,
            f"first lit tick {first}")
    r.check(f"{word}: blinks while live (lit 30..70 % of the time)", 0.3 * len(live) <= lit_ticks <= 0.7 * len(live),
            f"{lit_ticks} of {len(live)}")
    r.check(f"{word}: the glass shows the label exactly when the firmware has it shown", not belief,
            f"ticks {belief[:8]}")
    r.check(f"{word}: the glass is BACK in the label rows at every tick", not mism, f"ticks {mism[:8]}")
    r.check(f"{word}: gone 3.5 s after the last event (glass and BACK), and not shown",
            all(not x["glass"] and not x["back"] and not x["shown"] for x in tail),
            f"end {log[-1]}")
    # (a blink meeting a redraw already due goes with it: counted in mtr_lbl_full, as its coming and going are)
    r.check(f"{word}: the blinks went alone", a1 - a0 >= 5, f"alone {a1 - a0} full {f1 - f0}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", default="out/label_glass")
    p.add_argument("--labels", default="CLIP,DSP,CPU,RAM")
    p.add_argument("--machine", type=int, default=0, help="the track's machine type (0: FM TONE, stock's)")
    p.add_argument("--play", action="store_true", help="the sequencer playing (PLAY tapped)")
    p.add_argument("--taps", type=int, default=1, help="SYN taps (1: its page 2/4 from the snapshot; 4: 1/4, ALGO)")
    p.add_argument("--track", type=int, default=0, help="the track shown, 0..15 (the DN2 report: 10, track 11)")
    a = p.parse_args()
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    sym = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    for need in ("mtr_lbl_alone", "mtr_lbl_full", "mtr_ram", "mix_clip_at", "wr_screen", "wr_screen_obj",
                 MTR_START_DONE):
        if need not in sym:
            print(f"LABELGLASS FAILED: {need} not in the build's layout")
            return 1
    r = Rig(a, sym, work)
    r.wlong(sym[MTR_START_DONE], 1)                         # past the start-up's quiet, as on a unit running a while
    mt = EM.set_machine(r.m, r.pn, a.track, a.machine)
    r.check(f"track {a.track + 1} on machine {a.machine}", mt == a.machine, f"type {mt}")
    r.m.write(EM.UI_TRACK, bytes([a.track]))
    r.m.flush()
    for _ in range(a.taps):
        r.pn.tap(SYN)
    if a.play:
        r.pn.tap(PLAY)
    r.pn.run_ticks(2 * TICKS_S)
    r.png("page", r.glass)
    rep = {}
    for word, bit, idx in LABELS:
        if word in a.labels.split(","):
            print(f"  --- {word} ---", flush=True)
            one_label(r, word, bit, idx, rep)
    clear_events(r)
    (work / "label_glass.json").write_text(json.dumps({"facts": r.facts, "report": rep, "fails": r.fails}, indent=1))
    faults = getattr(r.m, "faults", None)
    print("LABELGLASS OK" if not r.fails and not faults else "LABELGLASS FAILED: " + "; ".join(r.fails[:6]))
    return 0 if not r.fails and not faults else 1


if __name__ == "__main__":
    raise SystemExit(main())
