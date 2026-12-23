"""(2.0, 2026-12-20, docs/design/dsp-load/wide-40.md) a wide machine with 40 knobs on 5 pages, on the ColdFire emulator: the
gate's `wide40` step.

On the world of emu_rift_pick.py (the build over its UI snapshot, the UI running), one wide machine more, as
csrc/sampler/lamps.c leaves it at power-on (the description pool, the slot's word and description, the count, the generation),
with a knob on each of the 40 records of dnfw.engines.machines WIDE_RECORD_MAP (frame slots 25..64), then mg_ready run.
Track 1 picked onto it with MACHINE SEL's commit, then:
  pages    its SYN page opened on page 1, then the SYN key pressed 6 times: after each press knob A turned shows the page
           (it moves slot 25 + 8 x page), and the page dots (right of x 120) are photographed and counted;
  knobs    each of the 5 pages, its 8 knobs turned 6 counts up and back: each moves its own slot's word and no other, by 2
           whole units (stock's 3 counts a unit) on all but slot 25 (WAVETONE's tune); 208..211 so too (csrc/rift/page.c
           rift_steps); every step stock's knob handler asks for fits the machine;
  save     every slot given its own value, the sound SAVEd (stock 0x400dd80a) and LOADed (0x400dd34e) on another track that
           was on ANALOG 2: that track on the wide machine with the 40 words, none clamped; SAVE of it the same bytes;
  locks    a p-lock (REC, a trig held, the knob turned twice) on FM TONE's record 227, the fine 208 and each record borrowed from
           FM TONE, FM DRUM and SWARMER: the lock is made on the knob's record and the sound's own word does not move;
  empty    (2026-12-21, the DN2: digikit's PLUCK showed knob A's DECA on E..H) the slot's description swapped for PLUCK's
           four knobs (dnfw.lampise.pack desc3) and mg_ready run again: on its page E..H draw nothing of knob A's cell
           (csrc/msel/mgenie.c mg3_page: record 0 past the knobs) and turning them moves no word; A..D each move their own.
Every check prints PASS or FAIL; the last line is PASS or FAIL; exit 0 when every one passes. The pictures are beside JSON.

Usage (bench): python -u scripts/emu_wide40.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

import emu_rift_pick as RP                  # (beside this script, as emu_poolpage.py; it adds src/)

HERE = pathlib.Path(__file__).resolve().parent

LOAD, SAVE = 0x400DD34E, 0x400DD80A
STORED = 359
SCRATCH = 0x46A30000                        # (as emu_widetype.py: mapped here if the snapshot lacks it)
OWNER, NUMBER = 0x3F7F, 40                  # the test owner (tools/dn2lamps.py WIDE_TEST_OWNER), a machine number of its
CONTROL = 51                                # ANALOG 2
SYN_PRESSES = 6
DOT_X0 = 120                                # the page dots: right of the page (emu_poolpage.py RIGHT)
FIRST_SLOT, PAGE_KNOBS, PAGES = 25, 8, 5
TUNE_SLOT = 25
BORROWED_FROM = (0, 2, 3)                   # FM TONE, FM DRUM, SWARMER
WIDE_FINE = (208, 209, 210, 211, 264, 270, 271, 272)    # stock's fine records among the 40 (csrc/rift/page.c rift_steps)
DOT_X, DOT_Y0, DOT_Y1 = (125, 128), 15, 51  # the page dots' column (x 126, the page's a 3 x 3 block), above the "+"
DOT_TOP, DOT_STEP = 19, 7                   # the first dot's row, the rows between two


class WideTurns(RP.Turns):
    """emu_rift_pick's knobs, with the wide machine's fine records: 208..211 take record 257's step on it (rift_steps)"""
    wide: set[int] = set()

    def step_for(self, rid: int, ty: int) -> bytes:
        fine = (rid in RP.FINE and ty in self.rift) or (ty in self.wide and rid in WIDE_FINE)
        at = RP.KIND * (RP.NORMAL if fine else rid) + RP.STEP_AT
        return self.stock[at:at + RP.STEP_LEN]


def description() -> tuple[bytes, int]:
    """the 40-knob wide machine's description as lamps.c hands it out (class 3, on its slot), its machine word"""
    from dnfw.engines.machines import WIDE_FIRST, WIDE_RECORD_MAP
    from dnfw.waverider import lampdesc as LDS
    knobs = tuple(LDS.Knob3(f"S{s}", 32 + (s - FIRST_SLOT), WIDE_RECORD_MAP[s][1]) for s in range(25, 65))
    d = LDS.MachineDesc3(WIDE_FIRST, "WIDE40", "W40", knobs, (1, 2, 62, 65, 127))
    return LDS.pack_machine3(d), LDS.wide_word(OWNER, NUMBER)


def put_wide(m, lay: dict, guest) -> int:
    """the description after the RIFT ones world() put in, on the first wide slot -> its type"""
    from dnfw.engines.machines import WIDE_FIRST
    desc, word = description()
    n = m.long(lay["smp_lamps_ndesc3"])
    at = struct.unpack(">H", bytes(m.read(lay["smp_lamps_d3at"] + 2 * (n - 1), 2)))[0]
    end = at + _desc_len(bytes(m.read(lay["smp_lamps_d3pool"] + at, 1024)))   # past the last RIFT description
    m.write(lay["smp_lamps_d3pool"] + end, desc)
    m.write(lay["smp_wide_d3"], struct.pack(">H", end + 1))
    m.write(lay["smp_wide"], struct.pack(">I", word))
    m.write(lay["smp_wide_n"], struct.pack(">I", 1))
    m.write(lay["smp_wide_gen"], struct.pack(">I", 1))
    guest(m, lay["mg_ready"])
    return WIDE_FIRST


def _desc_len(b: bytes) -> int:
    """a class 3 description's length from its head: 24 + 10 n + 8 x the choice names"""
    n = b[7]
    return 24 + 10 * n + 8 * sum(b[24 + 10 * k + 9] for k in range(n))


def dots(panel) -> list[tuple[int, int]]:
    """the page dots in the last frame: the runs of lit rows in their column -> [(top, bottom)] (the page's run 3 rows)"""
    sys.path.insert(0, str(HERE.parent / "tools" / "dn2tools" / "src"))
    from dn2tools import screen
    if not panel.capture or not panel.capture.frames:
        return []
    px = screen.rows(bytes(panel.capture.frames[-1]))
    lit = [any(px[y][x] for x in range(*DOT_X)) for y in range(DOT_Y0, DOT_Y1 + 1)]
    runs, top = [], None
    for y, on in enumerate(lit + [False]):
        if on and top is None:
            top = y
        elif not on and top is not None:
            runs.append((DOT_Y0 + top, DOT_Y0 + y - 1))
            top = None
    return runs


def dot_page(runs: list[tuple[int, int]]) -> int | None:
    """the page the dots show: the one 3-row run's place, None when not exactly one"""
    big = [t for t, b in runs if b - t == 2]
    return (big[0] + 1 - DOT_TOP) // DOT_STEP if len(big) == 1 else None


def page_shown(w: WideTurns) -> int | None:
    """knob A turned up and back: the page whose first slot it moves, None when it moves no slot of the 40, or several"""
    up = w.turn([0], RP.COUNTS)
    w.turn([0], -RP.COUNTS)
    got = [s for s in up if FIRST_SLOT <= s < FIRST_SLOT + PAGES * PAGE_KNOBS]
    return (got[0] - FIRST_SLOT) // PAGE_KNOBS if len(got) == 1 and len(up) == 1 and (got[0] - FIRST_SLOT) % PAGE_KNOBS == 0 \
        else None


def pages_bad(w: WideTurns, report: dict) -> list[str]:
    w.page(0)
    w.panel.settle(8_000_000)
    runs = [dots(w.panel)]
    w.panel.screen("syn0")
    seen = [page_shown(w)]
    for k in range(SYN_PRESSES):
        w.panel.tap(RP.SYN, 6_000_000)
        w.panel.settle(12_000_000)
        runs.append(dots(w.panel))
        w.panel.screen(f"syn{k + 1}")
        seen.append(page_shown(w))
    shown = [dot_page(r) for r in runs]
    report["pages"] = {"seen": seen, "dots": runs, "dot page": shown}
    print(f"     pages after each SYN press (knob A): {seen}; (the dots): {shown}; dots: {[len(r) for r in runs]}")
    want = [k % PAGES for k in range(SYN_PRESSES + 1)]
    bad = [] if seen == want else [f"the pages shown {seen}, not {want}"]
    bad += [] if shown == want else [f"the dots show pages {shown}, not {want}"]
    return bad + ([] if all(len(r) == PAGES for r in runs) else [f"the dot runs {[len(r) for r in runs]}, not {PAGES} each"])


def knobs_bad(w: WideTurns, t: int, report: dict) -> list[str]:
    bad, moved = [], {}
    for pg in range(PAGES):
        w.page(pg)
        here = {e: FIRST_SLOT + PAGE_KNOBS * pg + e for e in range(PAGE_KNOBS)}
        for s in here.values():
            w.put(t, s, RP.FROM)
        for counts in (RP.COUNTS, -RP.COUNTS):
            got = w.turn(list(here), counts)
            moved[f"{pg + 1}{'+' if counts > 0 else '-'}"] = got
            for e, s in here.items():
                far = got.get(s, 0)
                ok = far * counts > 0 if s == TUNE_SLOT else far == RP.WHOLE * counts // abs(counts)
                bad += [] if ok else [f"page {pg + 1} {'ABCDEFGH'[e]} (slot {s}): {counts:+d} counts moved it {far / 256:+g}"]
            bad += [f"page {pg + 1}: slot {s} moved too" for s in got if s not in here.values()]
    report["knobs"] = {k: {str(s): v for s, v in g.items()} for k, g in moved.items()}
    return bad + w.wrong


def save_bad(w: WideTurns, t: int, other: int, ty: int, report: dict) -> list[str]:
    from emu_encoder_trace import guest
    want = {s: (0x3000 if s == TUNE_SLOT else 0x0800 + 0x100 * (s - FIRST_SLOT)) for s in range(25, 65)}
    for s, v in want.items():
        w.put(t, s, v)
    w.panel.settle(4_000_000)                                       # (the wishes record's UI passes)
    w.m.write(SCRATCH, b"\x91" * STORED)
    guest(w.m, SAVE, SCRATCH, w.sound(t), 0)
    stored = bytes(w.m.read(SCRATCH, STORED))
    w.commit(other, CONTROL)
    guest(w.m, LOAD, w.sound(other), SCRATCH)
    w.panel.settle(4_000_000)
    got = {s: w.words(other)[s] for s in want}
    w.m.write(SCRATCH + 0x200, b"\x91" * STORED)
    guest(w.m, SAVE, SCRATCH + 0x200, w.sound(other), 0)
    again = bytes(w.m.read(SCRATCH + 0x200, STORED))
    report["save"] = {"type": w.type_of(other), "stored": stored.hex(),
                      "differ": {s: f"{got[s]:#06x} for {v:#06x}" for s, v in want.items() if got[s] != v}}
    bad = [] if w.type_of(other) == ty else [f"LOADed on track {other}: type {w.type_of(other)}, not {ty}"]
    bad += [f"slot {s}: {got[s]:#06x} after SAVE and LOAD, not {v:#06x}" for s, v in want.items() if got[s] != v]
    return bad + ([] if again == stored else ["SAVE of the loaded sound: other bytes"])


def locks_bad(w: WideTurns, t: int, report: dict) -> list[str]:
    from dnfw.engines.machines import WIDE_RECORD_MAP
    rows = [(s, r) for s, (m, r) in WIDE_RECORD_MAP.items()        # the borrowed ones (FM TONE's below 227, FM DRUM's,
            if m in BORROWED_FROM and not (227 < r <= 237 or 209 <= r <= 211)]   # SWARMER's), FM TONE's 227 and fine 208
    bad, seen = [], {}
    for s, rid in rows:
        k = s - FIRST_SLOT
        w.page(k // PAGE_KNOBS)
        w.put(t, s, RP.FROM)
        w.panel.tap(RP.REC, 6_000_000)
        w.panel.hold(RP.TRIG1, 4_000_000)
        w.locks.clear()
        base = {**w.turn([k % PAGE_KNOBS], RP.COUNTS), **w.turn([k % PAGE_KNOBS], RP.COUNTS)}
        w.panel.let_go(RP.TRIG1, 4_000_000)
        w.panel.tap(RP.REC, 6_000_000)
        recs = sorted({r for r, _v in w.locks})
        far = [v - RP.FROM for r, v in w.locks if r == rid]
        seen[f"slot {s} record {rid}"] = {"records": recs, "lock": far, "sound": base}
        good = recs == [rid] and len(far) == 2 and far[0] == 0 and far[1] > 0 and base == {}
        bad += [] if good else [f"slot {s} record {rid}: locks on {recs}, the lock {far}, the sound {base}"]
    report["locks"] = seen
    print(f"     p-locks on {len(rows)} records: {[r for _s, r in rows]}")
    return bad


EMPTY_MODULE = "digikit/pluck"
CELL_X0, CELL_W, TOP_ROW, BOTTOM_ROW, CELL_H = 21, 25, 12, 39, 25     # a place's cell: x 24 + 26 s - 3, rows down the glass


def cell(px, s: int) -> tuple[tuple[bool, ...], ...]:
    """place S's cell (A..H) in the frame's rows: its label and widget"""
    x, y = CELL_X0 + 26 * (s & 3), TOP_ROW if s < 4 else BOTTOM_ROW
    return tuple(tuple(r[x:x + CELL_W]) for r in px[y:y + CELL_H])


def empty_bad(w: WideTurns, t: int, lay: dict, report: dict) -> list[str]:
    from emu_encoder_trace import guest

    from dnfw.lampise import dkmodule as DK
    from dnfw.lampise import pack as P
    from dnfw.waverider import lampdesc as LDS
    sys.path.insert(0, str(HERE.parent / "tools" / "dn2tools" / "src"))
    from dn2tools import screen
    d = P.desc3(DK.read(DK.vendored(EMPTY_MODULE)))
    n = len(d.knobs)
    at = struct.unpack(">H", bytes(w.m.read(lay["smp_wide_d3"], 2)))[0] - 1
    w.m.write(lay["smp_lamps_d3pool"] + at, LDS.pack_machine3(d))
    guest(w.m, lay["mg_ready"])
    w.page(0)
    w.panel.settle(8_000_000)
    w.panel.screen("empty")
    if not w.panel.capture or not w.panel.capture.frames:
        return ["no frame of the page"]
    px = screen.rows(bytes(w.panel.capture.frames[-1]))
    lit_a = sum(map(sum, cell(px, 0)))
    same = ["ABCDEFGH"[s] for s in range(n, 8) if cell(px, s) == cell(px, 0)]
    slots = {e: LDS.WIDE_RECORD_SLOT[k.record] for e, k in enumerate(d.knobs)}      # (PLUCK's: slots 30, 40, 41, 42)
    for s in slots.values():
        w.put(t, s, RP.FROM)
    own = w.turn(list(slots), RP.COUNTS)
    w.turn(list(slots), -RP.COUNTS)
    past = w.turn(list(range(n, 8)), RP.COUNTS)
    w.turn(list(range(n, 8)), -RP.COUNTS)
    report["empty"] = {"knobs": n, "labels": [k.label for k in d.knobs], "lit A": lit_a, "like A": same,
                       "own": {str(k): v for k, v in own.items()}, "past": {str(k): v for k, v in past.items()}}
    print(f"     {EMPTY_MODULE}: {n} knobs; places drawn as A's cell: {same}; A..D moved {own}; E..H moved {past}")
    bad = [] if lit_a else ["knob A's cell is dark: the page was not drawn"]
    bad += [f"place {x} draws knob A's cell" for x in same]
    bad += [] if sorted(own) == sorted(slots.values()) else [f"A..D moved slots {sorted(own)}, not {sorted(slots.values())}"]
    return bad + ([f"E..H moved slots {sorted(past)}"] if past else [])


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    from unicorn import UC_PROT_ALL, UcError

    from emu_encoder_trace import guest
    m, panel, lay, descs, kit, commit = RP.world(a, "wide40")
    for page in range(SCRATCH & ~0xFFFFF, SCRATCH + 0x1000, 0x100000):
        try:
            m.uc.mem_map(page, 0x100000, UC_PROT_ALL)
        except UcError:                     # (the snapshot holds it already)
            pass
    ty = put_wide(m, lay, guest)
    w = WideTurns(m, panel, lay, kit, commit)
    w.rift, w.wide = {d.type for d in descs}, {ty}
    t = w.ui()
    other = 9 if t != 9 else 8
    commit(t, ty)
    report: dict = {"type": ty, "track": t, "picked": w.type_of(t)}
    good = w.type_of(t) == ty
    print(f"{'PASS' if good else 'FAIL'} track {t} picked onto the wide machine: type {w.type_of(t)} (want {ty})", flush=True)
    checks = {"pages: the SYN key walks the 5 pages, 5 dots": lambda: pages_bad(w, report),
              "knobs: each of the 40 moves its own slot, whole steps": lambda: knobs_bad(w, t, report),
              "save: SAVE and LOAD keep the 40 words, none clamped": lambda: save_bad(w, t, other, ty, report),
              "locks: a p-lock on each borrowed record and on FM TONE's": lambda: locks_bad(w, t, report),
              "empty: a 4-knob machine's E..H are empty places, no knob A twice": lambda: empty_bad(w, t, lay, report)}
    bads: dict[str, list[str]] = {}
    for name, check in checks.items():
        bads[name] = bad = check()
        good = good and not bad
        print(f"{'PASS' if not bad else 'FAIL'} {name}" + "".join(f"\n     {x}" for x in bad[:40]), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": bads, "report": report}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
