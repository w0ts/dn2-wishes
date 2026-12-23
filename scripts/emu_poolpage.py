"""A machine the pool has no room for: its page says NOT LOADED / POOL FULL in place of its knobs, for as long as it is refused
(csrc/waverider/page.c refused_draw, csrc/sampler/lou.c lou_type_refused; docs/design/dsp-load/rift-lamp.md).

On the build over its UI snapshot, the UI running: the active track on a machine (RIFT's STRATA, its LIGATURE whose page 1 is
drawn over the left strip too, our own type 5), its SYN page opened. Then, with no key pressed, what the plan leaves behind is written
as the plan writes it (lou_full's bit of a unit whose key is the type; the plan itself: test/lou_host.c `alone`):
  1. nothing refused: the knobs; another machine refused: the same picture;
  2. this machine refused: the page is drawn again by itself, another picture, the same for all three machines in its middle;
  3. refused no more (room came free, the machine loads): the first picture again, by itself.
Then the box POOL FULL: NAME (lou.c note_true, lou_note_off), over MACHINE SEL with the cursor on FASCIA, RIFT's first row:
  4. FASCIA refused: the box is up; DOWN: it is gone while the track is still on FASCIA; the cursor rested: the track is on ORGAN;
  5. the box about another machine stays when the cursor moves, and goes by itself once that one is refused no more;
  6. (the DN2: POOL FULL: MD over ORGAN) refused while the cursor is on its way: not said; refused no more before the cursor
     rests: never said; still refused once it has rested: said;
  7. down the list from FM TONE to ORGAN, a step each 0.1 s, then YES, the machine halfway down refused whenever the track is on
     it (the plan's answer): never on the track, no box; the same with one step late, on that machine: its box, gone with the next
     step. (On the DN2 it was MACHINEDRUM, a lamp's: not in this list, which is the base's own and RIFT's.)
Prints PASS or FAIL a machine, then one line. The pictures are in JSON's folder.

Usage (bench): python -u scripts/emu_poolpage.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import struct

import emu_updown_pages as U                # (beside this script, as emu_rift_pick, which adds src/)
from emu_rift_pick import KIT_PTR, STRIDE, TYPE_AT, UI_TRACK, world

HERE = pathlib.Path(__file__).resolve().parent
FASCIA, ORGAN = 36, 37                      # (their types: RIFT's first two rows)
BOX_FACTS = 12
FM_TONE = 0
STEP = 12                                   # ticks: 0.1 s (120 a second)
LATE = 45                                   # ticks: longer than LIVE SELECT's rest (30)
MACHINES = (("STRATA", 47), ("LIGATURE", 39), ("ours, type 5", 5))
UNIT, OTHER = 3, 40                         # two units of the library (OTHER: in the mask's second word)
NO_TYPE = 200                               # a key no track's machine has
MASK_WORDS = 2
LEFT, RIGHT, TOP, BOTTOM = 24, 120, 12, 63  # the middle the refused page owns whole: inside the strip and the page's dots
STRATA_TYPE = MACHINES[0][1]
MOMENT = 6                                  # ticks: a few UI passes, far less than LIVE SELECT's rest (30)
WAIT_TICKS = 120                            # about a second of the UI
FRAMES = U.EM.FRAMES


def box_facts(m, panel, lay: dict, commit, track: int) -> dict[str, bool]:
    """4. and 5.: the box over MACHINE SEL"""
    def put(name: str, *words: int) -> None:
        m.write(lay[name], struct.pack(f">{len(words)}I", *words))

    def refused(ty: int | None) -> None:
        """the plan's answer, newly: the unit UNIT of type TY refused (None: no unit)"""
        if ty is not None:
            m.write(lay["u_key"] + 2 * UNIT, struct.pack(">H", ty))
            put("note_new", 1 << UNIT, 0)
        put("lou_full", 1 << UNIT if ty is not None else 0, 0)

    def up() -> bool:
        return m.read(lay["lc_msg_up"], 1)[0] != 0

    def on() -> int:
        return m.read(m.long(KIT_PTR) + 52 + STRIDE * track + TYPE_AT, 1)[0]

    def tap(code: int, after: int) -> None:
        panel.press_for(U.key_of(code), U.TAP_TICKS)
        panel.release_for(U.key_of(code), after)
    commit(track, FASCIA)
    put("smp_lamps_units", UNIT + 1)                 # (the name is looked up among the library's units)
    panel.press_for(U.key_of(U.FUNC), 4)
    tap(U.KEYS["SYN"], U.AFTER_TICKS)
    panel.release_for(U.key_of(U.FUNC), WAIT_TICKS)
    facts: dict[str, bool] = {}
    refused(FASCIA)
    panel.run_ticks(2 * MOMENT)                      # (the pass that says it, then the one that puts it up: not both within 6 ticks here)
    facts["the cursor on FASCIA, refused: the box is up"] = up() and on() == FASCIA
    panel.screen("box_1_on_fascia")
    tap(U.DOWN, MOMENT)
    facts["DOWN: the box is gone, the track still on FASCIA"] = not up() and on() == FASCIA
    refused(None)
    panel.run_ticks(WAIT_TICKS)
    panel.screen("box_2_on_organ")
    facts["the cursor rested: the track is on ORGAN, no box"] = not up() and on() == ORGAN
    refused(STRATA_TYPE)
    panel.run_ticks(2 * MOMENT)
    was = up()
    tap(U.DOWN, MOMENT)
    facts["another machine's box stays when the cursor moves"] = was and up()
    refused(None)
    panel.run_ticks(2 * MOMENT)
    facts["... and goes once that machine is refused no more"] = not up()
    panel.run_ticks(WAIT_TICKS)
    tap(U.DOWN, 1)
    refused(STRATA_TYPE)
    panel.run_ticks(2 * MOMENT)
    moving = up()
    panel.screen("box_3_moving")
    refused(None)
    panel.run_ticks(WAIT_TICKS)
    facts["refused while the cursor is on its way: no box"] = not moving
    facts["... refused no more before it rested: never said"] = not up()
    tap(U.UP, 1)
    refused(STRATA_TYPE)
    panel.run_ticks(WAIT_TICKS)
    panel.screen("box_4_rested")
    facts["... still refused once it has rested: said"] = up()
    refused(None)
    panel.run_ticks(MOMENT)
    tap(U.NO, WAIT_TICKS)
    facts |= walk_facts(m, panel, lay, commit, track, refused, up, on, tap)
    put("smp_lamps_units", 0)
    return facts


def walk_facts(m, panel, lay: dict, commit, track: int, refused, up, on, tap) -> dict[str, bool]:
    """7.: the walk down the list, without and with a step late"""
    at = lay["msel_list"]
    rows = [m.long(a) for a in range(at, m.long(lay["msel_list_end"]), 4)]
    first, last = (rows.index(t) for t in (FM_TONE, ORGAN))
    mid = (first + last) // 2
    passed = rows[mid]
    facts: dict[str, bool] = {}
    for late in (False, True):
        commit(track, FM_TONE)
        panel.press_for(U.key_of(U.FUNC), 4)
        tap(U.KEYS["SYN"], U.AFTER_TICKS)
        panel.release_for(U.key_of(U.FUNC), WAIT_TICKS)
        seen: list[tuple[int, int, bool]] = []
        for row in range(first + 1, last + 1):
            tap(U.DOWN, STEP - U.TAP_TICKS)
            if late and row == mid:
                panel.run_ticks(LATE)
            if on() == passed and (not seen or seen[-1][1] != passed):
                refused(passed)
                panel.run_ticks(2 * MOMENT)
            elif on() != passed:
                refused(None)
            seen.append((row, on(), up()))
        tap(U.YES, WAIT_TICKS)
        panel.screen(f"box_5_walk_{'late' if late else 'even'}")
        boxes, was_on = [r for r, _t, b in seen if b], [r for r, t, _b in seen if t == passed]
        what = "one step late, halfway" if late else "a step each 0.1 s"
        print(f"  walk ({what}): {last - first} steps, type {passed}'s row {mid}; on the track at {was_on}, a box at {boxes}", flush=True)
        facts[f"down to ORGAN, {what}: {'its box on that row only' if late else 'never on the track, no box'}"] = boxes == ([mid] if late else [])
        facts[f"... then YES, {what}: the track is on ORGAN, no box"] = on() == ORGAN and not up() and (late or not was_on)
    return facts


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default="out/poolpage.json")
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    m, panel, lay, _descs, _kit, commit = world(a, "poolpage")
    panel.tick_clock(FRAMES)
    track = m.read(UI_TRACK, 1)[0] & 0xF

    def refuse(*units: tuple[int, int]) -> None:
        """the plan's answer: (unit, its machine's type) refused, every other unit not"""
        mask = [0] * MASK_WORDS
        for k, ty in units:
            m.write(lay["u_key"] + 2 * k, struct.pack(">H", ty))
            mask[k >> 5] |= 1 << (k & 31)
        m.write(lay["lou_full"], struct.pack(f">{MASK_WORDS}I", *mask))

    def seen(name: str) -> list[str]:
        """the page under the title bar, once the UI has run WAIT_TICKS with no key pressed"""
        panel.run_ticks(WAIT_TICKS)
        panel.screen(name)
        return panel.panel.ascii_art(U.EM.glass(m))[TOP:BOTTOM]

    def lit(page: list[str]) -> int:
        return sum(row[LEFT:RIGHT].count(c) for row in page for c in set(row) - {" ", "."})

    refuse((UNIT, NO_TYPE), (OTHER, NO_TYPE))
    refuse()
    facts: dict[str, bool] = {}
    middles = []
    for name, ty in MACHINES:
        commit(track, ty)
        is_type = m.read(m.long(KIT_PTR) + 52 + STRIDE * track + TYPE_AT, 1)[0] == ty
        for key in ("TRIG", "SYN"):
            panel.press_for(U.key_of(U.KEYS[key]), U.TAP_TICKS)
            panel.release_for(U.key_of(U.KEYS[key]), U.AFTER_TICKS)
        tag = f"{ty}"
        knobs = seen(f"{tag}_1_knobs")
        refuse((OTHER, NO_TYPE))
        other = seen(f"{tag}_2_another_refused")
        pages = []
        for unit in (UNIT, OTHER):
            refuse((unit, ty))
            pages.append(seen(f"{tag}_3_refused_unit{unit}"))
            refuse()
            back = seen(f"{tag}_4_room_again")
            facts[f"{name}: refused as unit {unit}: another picture; room again: the knobs as before"] = (
                pages[-1] != knobs and back == knobs)
        facts[f"{name}: picked, and its knobs drawn"] = is_type and lit(knobs) > 0
        facts[f"{name}: another machine refused: the knobs as before"] = other == knobs
        facts[f"{name}: the same words whichever unit it is"] = pages[0] == pages[1]
        middles.append([row[LEFT:RIGHT] for row in pages[0]])
    facts["the same words for every machine, nothing of its knobs left"] = all(x == middles[0] for x in middles) and any(
        len(set(row)) > 1 for row in middles[0])
    facts |= box_facts(m, panel, lay, commit, track)
    for what, ok in facts.items():
        print(f"{'PASS' if ok else 'FAIL'} {what}", flush=True)
    good = len(facts) == 5 * len(MACHINES) + 1 + BOX_FACTS and all(facts.values())
    pathlib.Path(a.json).write_text(json.dumps({"pass": good, "facts": facts}, indent=1))
    print(f"{'PASS' if good else 'FAIL'}: {sum(facts.values())} of {5 * len(MACHINES) + 1 + BOX_FACTS}")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
