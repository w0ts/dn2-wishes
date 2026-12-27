"""SLICE's and GRID's OCT, knob C of their SYN page (2026-12-25), on the ColdFire emulator with the panel's own knobs
(emu_rift_pick.py's Turns; the note arithmetic is test/test_slice_octave.py's, KEYBOARD's keys emu_slices_fold.py's):

  pick    MACHINE SEL's commit puts the record at its default, 0x4000: C2 on the DN2's screen, the base as before the knob;
  knob    four turns move it an octave, FUNC + turn an octave a jump, held at C0 and C10; no other word of the sound moves;
  shown   the text in C's place is the octave's on both screens of the page; the box is dotted while SLCE picks the slice;
  lock    a p-lock turned on a held trig carries the whole word, mark included, and leaves the sound's; two held trigs each move;
  save    SAVE and LOAD keep it, and picking another machine and SLICE again puts it back to the default;
  once    a sample machine's control drawn as its value's text (OCT, SLCE on a slice, LEN of slices, BARS, SEG) looks turned, and
          with SYN held, as it does at rest: the text once, over its name; the others (TUNE, GRID, SLCE at NOTE) say their value;
  mod     after the LFOs a SLICE or GRID voice's OCT is its target's word whatever was added; a ONESHOT voice's slot 48 is
          left alone.
Every turn first waits out stock's push guard (PUSH_GUARD below: a knob is deaf 1/3 s after its push and after each wrap of
the panel tick).

Every check prints PASS or FAIL; exit 0 when every one passes.

Usage (bench): python -u scripts/emu_slice_oct.py --build BUILD.syx --snapshot SNAP [--only once,mod] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "tools" / "dn2tools" / "src"))

import emu_rift_pick as RP                                                             # noqa: E402
from emu_wide40 import LOAD, SAVE, SCRATCH, STORED, dots                               # noqa: E402

from dnfw.sampler import machines as SM                                                # noqa: E402

KNOB_C, FUNC, TRIG2 = 2, (2, 0), (3, 1)
SLOT = SM.RECORDS[SM.OCT_REC][0]
SLCE_SLOT = SM.RECORDS[SM.SLICE_REC][0]
DEFAULT = 0x4000
FUNC_TURNS = 14
DETENTS = 4                                          # csrc/sampler/fmt.c CHOICE_DETENTS
VOICE_SOUND, MIRROR, TARGET = 0x800052A8, 0x800068E4 + 34, 0x80003AF0 + 34            # csrc/sampler/link.c, voice 0's
CELL = (range(70, 100), range(10, 26))               # C's place, its label left out (both screens draw the box in here)
# Stock 1.12's encoder driver (0x4011ff0c) drops an encoder's counts while the panel tick less that encoder's last push is 39
# or less (a nudge right after a push). The tick is 12 bits, 120 a second, so a knob not pushed since power-on (push time 0) is
# deaf for the first 1/3 s after every wrap, 34 s apart, on the DN2 as here (measured 2026-12-27: this script's first SAYS turn
# came at tick 27 and was dropped, every run). A turn waits that window out, as a person's next turn would land after it.
PANEL_TICK, PUSHED_AT, PUSH_GUARD = 0x466768B0, 0x445A1D9C, 39
GUARD_MARGIN, GUARD_STEP, GUARD_STEPS = 2, 500_000, 200


class Turns(RP.Turns):
    def turn(self, encs, counts: int) -> dict[int, int]:
        for _ in range(GUARD_STEPS):
            tick = self.m.long(PANEL_TICK)
            if all((tick - self.m.long(PUSHED_AT + 4 * e)) & 0xFFFFFFFF > PUSH_GUARD + GUARD_MARGIN for e in encs):
                return super().turn(encs, counts)
            self.panel.settle(GUARD_STEP)
        raise RuntimeError(f"the panel tick stayed inside stock's push guard of knobs {encs}")


def _oct(o: int) -> int:
    return SM.oct_word(o)


def _shown_page(w: RP.Turns) -> int | None:
    """the screen the page's dots show: the 3-row one's place (the last run is the "+" under them)"""
    big = [k for k, (top, end) in enumerate(dots(w.panel)[:-1]) if end - top == 2]
    return big[0] if len(big) == 1 else None


def _screen(w: RP.Turns, n: int) -> None:
    """screen N (0, 1) of the SYN page, by the SYN key (UP and DOWN are the SLICE menu's here, not the page's)"""
    w.panel.tap(RP.AMP, 6_000_000)
    for _ in range(3):
        w.panel.tap(RP.SYN, 6_000_000)
        w.panel.settle(12_000_000)
        if _shown_page(w) == n:
            return
    raise RuntimeError(f"screen {n + 1} of the page was not reached (the dots: {dots(w.panel)})")


PLACE = 10, 27, 28                                   # a place on the glass: the top row's first row, how far down the bottom one's, how many
DRAWN = 8_000_000                                    # the page drawn again after a turn, its value still up (smp_page.c VALUE_SHOW)
LONG_AGO = 10_000                                    # frames


def place(w: RP.Turns, name: str, knob: int) -> list[list[int]]:
    """knob KNOB's place (A 0 .. H 7) on the screen now, its caption's line with it, kept as NAME.png"""
    from dn2tools import screen
    w.panel.screen(name)
    x0, y0 = 20 + 26 * (knob & 3), PLACE[0] + PLACE[1] * (knob >> 2)                  # (smp_page.c CELL_X - 1)
    return [[int(v) for v in row[x0:x0 + 26]] for row in screen.rows(bytes(w.panel.capture.frames[-1]))[y0:y0 + PLACE[2]]]


def opened(w: RP.Turns, pg: int) -> None:
    """screen PG with no knob just turned (the last one's value would stay up for a second)"""
    w.m.write(w.lay["smp_knob_at"], struct.pack(">I", w.m.long(RP.FRAMES) - LONG_AGO & 0xFFFFFFFF))
    _screen(w, pg)
    w.panel.settle(DRAWN)


def _slot(name: str, knob: int) -> int:
    return SM.RECORDS[SM.PAGES[name][knob][0]][0]


def once_bad(w: RP.Turns, t: int, name: str, pg: int, knob: int, counts: int, n: int) -> list[str]:
    """a control drawn as its value's text: turned N times by COUNTS, then with SYN held, its place, the caption's line with it, is
    what it is at rest: the text once"""
    label, slot = SM.PAGES[name][knob][1], _slot(name, knob)
    start = w.words(t)[slot]
    opened(w, pg)
    for _ in range(n):
        w.turn([knob], counts)
    w.panel.settle(DRAWN)
    word = w.words(t)[slot]
    tag = f"once_{name.lower()}_{pg + 1}_{label}_{word:04x}"
    turned = place(w, tag + "_turned", knob)
    opened(w, pg)
    rest = place(w, tag + "_rest", knob)
    w.panel.hold(RP.SYN, 40_000_000)
    held = place(w, tag + "_syn_held", knob)
    w.panel.let_go(RP.SYN, 6_000_000)
    bad = [] if word != start else [f"{name} {label}: the turn did not move it from {start:#06x}"]
    return bad + [f"{name} {label}, screen {pg + 1}: {word:#06x} {how} is not drawn as at rest"
                  for how, seen in (("turned", turned), ("with SYN held", held)) if seen != rest]


def says_bad(w: RP.Turns, t: int, name: str, pg: int, knob: int, counts: int) -> list[str]:
    """any other control: its caption's line says its value while it is turned"""
    label = SM.PAGES[name][knob][1]
    first = 19 if pg and knob < 4 else 22                               # (the second screen's top row stands three rows higher)
    opened(w, pg)
    was = place(w, f"says_{name.lower()}_{pg + 1}_{label}_rest", knob)[first:first + 5]
    w.turn([knob], counts)
    w.panel.settle(DRAWN)
    now = place(w, f"says_{name.lower()}_{pg + 1}_{label}_turned", knob)[first:first + 5]
    return [] if now != was and any(map(any, now)) else [f"{name} {label}, screen {pg + 1}: turned, it does not say its value"]


# (machine, screen, knob, the word it starts from (None: the default), turns): the sample pages' controls drawn as their value's text
ONCE = (("SLICE", 0, 2, None, DETENTS), ("SLICE", 1, 2, None, DETENTS), ("SLICE", 0, 4, 0x0600, 4), ("SLICE", 0, 5, 0x0400, 4),
        ("GRID", 0, 2, None, DETENTS), ("GRID", 1, 2, None, DETENTS), ("GRID", 0, 4, 0x0600, 4), ("GRID", 0, 5, 0x0400, 4),
        ("STRETCH", 0, 6, 0x1900, DETENTS), ("REPITCH", 0, 6, 0x1900, DETENTS), ("WERP", 0, 6, 0x1900, DETENTS),
        ("WERP", 0, 4, None, DETENTS))
SAYS = (("SLICE", 0, 0), ("GRID", 0, 6), ("STRETCH", 1, 6), ("SLICE", 1, 5))


def once_all(w: RP.Turns, t: int) -> list[str]:
    bad = []
    for name, pg, knob, word, n in ONCE:
        w.commit(t, SM.TYPE_OF[name])
        if word is not None:
            w.put(t, _slot(name, knob), word)
        bad += once_bad(w, t, name, pg, knob, RP.COUNTS, n)
    for name, pg, knob in SAYS:
        w.commit(t, SM.TYPE_OF[name])
        bad += says_bad(w, t, name, pg, knob, RP.COUNTS)
    w.commit(t, SM.TYPE_OF["SLICE"])                                    # SLCE at NOTE is a picture: its caption says NOTE
    w.put(t, SLCE_SLOT, 0)
    return bad + says_bad(w, t, "SLICE", 0, 4, -RP.COUNTS)


def _press_turns(w: RP.Turns, t: int, counts: int, n: int) -> tuple[list[int], set[int]]:
    """N turns of C -> OCT's word after each, the other slots that moved"""
    seen, other = [], set()
    for _ in range(n):
        other |= set(w.turn([KNOB_C], counts)) - {SLOT}
        seen.append(w.words(t)[SLOT])
    return seen, other


def knob_bad(w: RP.Turns, t: int, name: str) -> list[str]:
    w.commit(t, SM.TYPE_OF[name])
    _screen(w, 0)
    start = w.words(t)[SLOT]
    bad = [] if start == DEFAULT else [f"picked: {start:#06x}, not {DEFAULT:#06x}"]
    up, o1 = _press_turns(w, t, RP.COUNTS, 2 * DETENTS)
    want = [DEFAULT] * (DETENTS - 1) + [_oct(3)] * DETENTS + [_oct(4)]
    bad += [] if up == want else [f"up: {[hex(x) for x in up]}"]
    down, o2 = _press_turns(w, t, -RP.COUNTS, DETENTS)
    bad += [] if down == [_oct(4)] * (DETENTS - 1) + [_oct(3)] else [f"down: {[hex(x) for x in down]}"]
    ends, o3 = [], set()
    for word, counts in ((_oct(10), RP.COUNTS), (_oct(0), -RP.COUNTS)):
        w.put(t, SLOT, word)
        got, moved = _press_turns(w, t, counts, DETENTS + 1)
        ends.append(set(got) == {word})
        o3 |= moved
    bad += [] if ends == [True, True] else [f"held at C10, C0: {ends}"]
    # FUNC + turn: stock's own jump comes at stock's rate, and each is one octave (not stock's jump to the default)
    for start, counts, way in ((2, RP.COUNTS, 1), (8, -RP.COUNTS, -1)):
        w.put(t, SLOT, _oct(start))
        w.panel.hold(FUNC, 3_000_000)
        got, moved = _press_turns(w, t, counts, FUNC_TURNS)
        w.panel.let_go(FUNC, 3_000_000)
        o3 |= moved
        steps = [_oct(start)] + [x for x, was in zip(got, [_oct(start), *got]) if x != was]
        bad += [] if len(steps) > 1 and steps == [_oct(start + way * k) for k in range(len(steps))] else [
            f"FUNC {way:+d} from C{start}: {[hex(x) for x in got]}"]
    moved = o1 | o2 | o3
    return bad + ([f"slots {sorted(moved)} moved too"] if moved else [])


def _cell(w: RP.Turns, name: str) -> list[list[int]]:
    from dn2tools import screen
    w.panel.screen(name)
    px = screen.rows(bytes(w.panel.capture.frames[-1]))
    return [[px[y][x] for x in CELL[0]] for y in CELL[1]]


def shown_bad(w: RP.Turns, t: int, name: str) -> list[str]:
    """each screen: another octave another text, the same octave the same; SLCE at a slice changes the box alone"""
    w.commit(t, SM.TYPE_OF[name])
    bad = []
    for pg in (0, 1):
        got = {}
        for tag, word, slce in (("c2", DEFAULT, 0), ("c2 set", _oct(2), 0), ("c1", _oct(1), 0), ("c10", _oct(10), 0),
                                ("left over", 0x2400, 0), ("fixed slice", DEFAULT, 0x0600)):
            w.put(t, SLOT, word)
            w.put(t, SLCE_SLOT, slce)
            _screen(w, pg)
            w.panel.settle(8_000_000)
            got[tag] = _cell(w, f"{name.lower()}_{pg + 1}_{tag.replace(' ', '_')}")
        lit = sum(map(sum, got["c2"]))
        bad += [] if lit else [f"screen {pg + 1}: C's place is dark"]
        bad += [f"screen {pg + 1}: {x} is not drawn as C2" for x in ("c2 set", "left over") if got[x] != got["c2"]]
        bad += [f"screen {pg + 1}: {x} is drawn as C2" for x in ("c1", "c10") if got[x] == got["c2"]]
        fewer = sum(map(sum, got["fixed slice"]))
        bad += [] if fewer < lit else [f"screen {pg + 1}: the box is not dotted with SLCE at a slice ({fewer} lit, {lit})"]
    w.put(t, SLCE_SLOT, 0)
    return bad


def _two_locks_bad(w: RP.Turns) -> list[str]:
    """two trigs held: a turn writes both locks, and each moves an octave every DETENTS turns, from its own value"""
    w.panel.tap(RP.REC, 6_000_000)
    for trig in (RP.TRIG1, TRIG2):
        w.panel.hold(trig, 4_000_000)
    turns = []
    for _ in range(DETENTS + 1):
        w.locks.clear()
        w.turn([KNOB_C], -RP.COUNTS)
        turns.append([v & 0xFFFF for r, v in w.locks if r == SM.OCT_REC])
    for trig in (TRIG2, RP.TRIG1):
        w.panel.let_go(trig, 4_000_000)
    w.panel.tap(RP.REC, 6_000_000)
    ok = all(len(x) == 2 for x in turns) and all(x == turns[0] for x in turns[:DETENTS - 1]) and all(
        SM.oct_base(b) == SM.oct_base(a) - 12 for a, b in zip(turns[0], turns[-1]))
    return [] if ok else [f"two trigs held: {[[hex(v) for v in x] for x in turns]}"]


def lock_bad(w: RP.Turns, t: int, name: str) -> list[str]:
    w.commit(t, SM.TYPE_OF[name])
    _screen(w, 0)
    w.panel.tap(RP.REC, 6_000_000)
    w.panel.hold(RP.TRIG1, 4_000_000)
    w.locks.clear()
    base: dict[int, int] = {}
    for _ in range(2 * DETENTS):
        base.update(w.turn([KNOB_C], RP.COUNTS))
    w.panel.screen(f"{name.lower()}_lock")
    w.panel.let_go(RP.TRIG1, 4_000_000)
    w.panel.tap(RP.REC, 6_000_000)
    got = [v & 0xFFFF for r, v in w.locks if r == SM.OCT_REC]
    recs = {r for r, _v in w.locks}
    print(f"     {name} locks: {[hex(v) for v in got]}")
    # (the first turn makes the lock, at the sound's value, and counts)
    first = got[0] if got else 0                    # (GRID's run finds SLICE's lock on the step: it goes on from there)
    o = SM.oct_base(first) // 12
    ok = got == [first] * (DETENTS - 1) + [_oct(o + 1)] * DETENTS + [_oct(o + 2)]
    bad = [] if ok else [f"the locks written: {[hex(v) for v in got]}"]
    bad += _two_locks_bad(w)
    bad += [] if recs == {SM.OCT_REC} else [f"locks on records {sorted(recs)}"]
    return bad + ([f"the sound moved: {base}"] if base else [])


def save_bad(w: RP.Turns, t: int, other: int) -> list[str]:
    from emu_encoder_trace import guest
    w.commit(t, SM.TYPE_OF["SLICE"])
    w.put(t, SLOT, _oct(7))
    w.panel.settle(4_000_000)
    w.m.write(SCRATCH, bytes(STORED))
    guest(w.m, SAVE, SCRATCH, w.sound(t), 0)
    w.commit(other, RP.FM)
    guest(w.m, LOAD, w.sound(other), SCRATCH)
    w.panel.settle(4_000_000)
    got = w.words(other)[SLOT]
    bad = [] if (w.type_of(other), got) == (SM.TYPE_OF["SLICE"], _oct(7)) else [f"LOADed: type {w.type_of(other)}, {got:#06x}"]
    w.commit(t, SM.TYPE_OF["ONESHOT"])
    w.commit(t, SM.TYPE_OF["SLICE"])
    again = w.words(t)[SLOT]
    return bad + ([] if again == DEFAULT else [f"picked again: {again:#06x}"])


def mod_bad(w: RP.Turns, t: int, lay: dict) -> list[str]:
    from emu_encoder_trace import guest
    m, bad = w.m, []
    was = bytes(m.read(VOICE_SOUND, 4))
    m.write(VOICE_SOUND, struct.pack(">I", w.sound(t)))
    for name, kept in (("SLICE", True), ("GRID", True), ("ONESHOT", False)):
        w.commit(t, SM.TYPE_OF[name])
        for target, heard in ((_oct(3), 0x2FD1), (DEFAULT, 0x31A5), (_oct(0), 0x7FFF)):
            m.write(VOICE_SOUND, struct.pack(">I", w.sound(t)))
            m.write(TARGET + 2 * SLOT, struct.pack(">H", target))
            m.write(MIRROR + 2 * SLOT, struct.pack(">H", heard))
            guest(m, lay["smp_lfo_fix"])
            got = struct.unpack(">H", bytes(m.read(MIRROR + 2 * SLOT, 2)))[0]
            bad += [] if got == (target if kept else heard) else [f"{name}: {heard:#06x} over {target:#06x} left {got:#06x}"]
    m.write(VOICE_SOUND, was)
    return bad


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--only", default="", help="the groups whose name begins so (default: all)")
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    from unicorn import UC_PROT_ALL, UcError
    m, panel, lay, descs, kit, commit = RP.world(a, "slice_oct")
    try:
        m.uc.mem_map(SCRATCH & ~0xFFFFF, 0x100000, UC_PROT_ALL)
    except UcError:                                  # (the snapshot holds it already)
        pass
    w = Turns(m, panel, lay, kit, commit)
    w.rift, w.lay = {d.type for d in descs}, lay
    t = w.ui()
    other = 9 if t != 9 else 8
    checks = {**{f"{what} {n}": lambda n=n, fn=fn: fn(w, t, n) for n in ("SLICE", "GRID")
                 for what, fn in (("knob", knob_bad), ("shown", shown_bad), ("lock", lock_bad))},
              "once: a value drawn as text is not said again under it (OCT, SLCE, LEN, BARS, SEG)": lambda: once_all(w, t),
              "save: SAVE and LOAD keep it, a new pick resets it": lambda: save_bad(w, t, other),
              "mod: the LFOs never move it": lambda: mod_bad(w, t, lay)}
    bads: dict[str, list[str]] = {}
    for name, check in checks.items():
        if not name.startswith(tuple(a.only.split(","))):
            continue
        bads[name] = bad = check()
        print(f"{'FAIL' if bad else 'PASS'} {name}" + "".join(f"\n     {x}" for x in bad[:20]), flush=True)
    good = not any(bads.values())
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": bads}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
