"""STRETCH's ALGO, knob C of its SYN page (2026-12-25, docs/design/sampling/stretch-capicola.md section 13), on the ColdFire emulator with
the panel's own knobs. A value counts with ALGO's mark in the low byte alone (dnfw.sampler.machines.algo_word):

  knob       MACHINE SEL's commit leaves the record's default (SMOOTH); four detents an algorithm, held at the first and last; [FUNC] +
             turn one a jump; no other word of the sound moves; from a word that is not ALGO's (an older project's, an octave SLICE left)
             a turn goes on from SMOOTH
  shown      the header's text of each word on STRETCH, and OCT's on SLICE still; C's place on both screens: SMOOTH for every word that
             is not ALGO's, another picture for each algorithm, all of it on the page
  once       while C is turned to each algorithm, and with SYN held (every control's value shown), C's place on both screens, its caption's
             line with it, is what it is at rest: the name once, over ALGO on the first screen; TUNE turned still says its value there
  lock       a trig held, C turned: the marked word as its p-lock, the sound's own kept; C's place is the one at rest, inverted
  mod        after the LFOs the heard word is the target's own, whatever was added; and OCT's on SLICE; ONESHOT's slot is left alone
  others     every other knob of the page turned: the word stays; stock's own setter given a word (what a host's edit calls) keeps it whole
  formats    the Monomachine-style controls' 24 header texts (fmt.c MFN: one body, an entry each): every entry on three machines, 128
             values each, against the text of the control its own number names
  choices    with SYN held those controls' captions are their values, but a choice's, whose name is in its box
  preset, project, copy, play      emu_bars16.py's, on ALGO's words: SAVE and LOAD, a whole project written and read, tracks, pages, trigs
             and sounds copied, a voice with a p-lock and a sound lock

Every check prints PASS or FAIL; exit 0 when every one passes.

Usage (bench): python -u scripts/emu_algo.py --build BUILD.syx --snapshot SNAP [--only a,b] [--json OUT]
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
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

import emu_bars16 as B                                                                 # noqa: E402
import emu_rift_pick as RP                                                             # noqa: E402
import emu_slice_oct as OCT                                                            # noqa: E402
from emu_wide40 import SCRATCH                                                         # noqa: E402

from dnfw.sampler import machines as SM                                                # noqa: E402

SLOT, KNOB_C, DETENTS, DEFAULT = SM.RECORDS[SM.ALGO_REC][0], 2, 4, 0x4000
STRETCH, SLICE, ONESHOT = (SM.TYPE_OF[n] for n in ("STRETCH", "SLICE", "ONESHOT"))
WORDS = [SM.algo_word(n) for n in SM.ALGOS]
SMOOTH, BEATS, PADS = WORDS
OCTAVE = SM.oct_word(1)                              # what SLICE may have left: its high byte is no algorithm's
FOREIGN = (DEFAULT, 0x0000, 0x0100, OCTAVE, 1 << 8 | SM.OCT_TAG, len(SM.ALGOS) << 8 | SM.ALGO_MARK, 0x7F5B)
# emu_bars16.py's walks through stock's code, on this slot and these words
B.SLOT, B.MARKED, B.EIGHT, B.OTHER = SLOT, (BEATS, PADS), SMOOTH, DEFAULT


def turns(w: B.Study, t: int, counts: int, n: int) -> tuple[list[int], set[int]]:
    """N turns of C: the word after each, the other slots that moved"""
    seen, other = [], set()
    for _ in range(n):
        other |= set(w.turn([KNOB_C], counts)) - {SLOT}
        seen.append(w.words(t)[SLOT])
    return seen, other


def knob_bad(w: B.Study, t: int, other: int) -> list[str]:
    w.commit(t, STRETCH)
    w.page(0)
    start = w.words(t)[SLOT]
    bad = [] if start == DEFAULT else [f"picked: {start:#06x}, not {DEFAULT:#06x}"]
    up, o1 = turns(w, t, RP.COUNTS, 3 * DETENTS + 1)
    want = [DEFAULT] * (DETENTS - 1) + [BEATS] * DETENTS + [PADS] * (DETENTS + 2)
    bad += [] if up == want else [f"up: {[hex(x) for x in up]}"]
    down, o2 = turns(w, t, -RP.COUNTS, 3 * DETENTS + 1)
    want = [PADS] * (DETENTS - 1) + [BEATS] * DETENTS + [SMOOTH] * (DETENTS + 2)
    bad += [] if down == want else [f"down: {[hex(x) for x in down]}"]
    moved = o1 | o2
    for word in FOREIGN:
        w.put(t, SLOT, word)
        w.panel.settle(4_000_000)
        got, o = turns(w, t, RP.COUNTS, DETENTS)
        moved |= o
        bad += [] if got == [word] * (DETENTS - 1) + [BEATS] else [f"from {word:#06x}: {[hex(x) for x in got]}"]
    for start, counts, steps in ((SMOOTH, RP.COUNTS, WORDS), (PADS, -RP.COUNTS, WORDS[::-1])):
        w.put(t, SLOT, start)
        w.panel.hold(B.FUNC, 3_000_000)
        got, o = turns(w, t, counts, 30)
        w.panel.let_go(B.FUNC, 3_000_000)
        moved |= o
        seen = list(dict.fromkeys([start, *got]))
        bad += [] if seen == steps else [f"[FUNC] from {start:#06x}: {[hex(x) for x in seen]}"]
    return bad + ([f"slots {sorted(moved)} moved too"] if moved else [])


def _text(w: B.Study, word: int, buf: int) -> str:
    w.call(w.m.long(B.RECORDS + 60 * SM.ALGO_REC + B.FORMAT_AT), word, buf)
    return bytes(w.m.read(buf, 12)).split(b"\0")[0].decode("latin1")


def shown_bad(w: B.Study, t: int, other: int) -> list[str]:
    from dn2tools import screen
    bad, buf = [], w.m.alloc(32)
    w.commit(t, SLICE)
    w.page(0)
    got = [_text(w, SM.oct_word(o), buf) for o in (0, 3, 10)] + [_text(w, BEATS, buf)]
    bad += [] if got == ["C0", "C3", "C10", "C2"] else [f"SLICE's texts: {got}"]
    w.commit(t, STRETCH)
    w.page(0)
    got = [_text(w, x, buf) for x in (*WORDS, *FOREIGN)]
    bad += [] if got == [*SM.ALGOS, *["SMOOTH"] * len(FOREIGN)] else [f"STRETCH's texts: {got}"]
    for pg in (0, 1):
        cells, rest = {}, {}

        def draw(word: int, tag: str) -> tuple[list, list]:
            w.put(t, SLOT, word)
            OCT._screen(w, pg)                                          # (the page is drawn anew when it is opened)
            w.panel.settle(8_000_000)
            cell = OCT._cell(w, f"algo_{pg + 1}_{tag}")
            px = screen.rows(bytes(w.panel.capture.frames[-1]))
            return cell, [[v for x, v in enumerate(row) if x not in OCT.CELL[0]] for row in px]
        for word in (*WORDS, *FOREIGN):
            cells[word], rest[word] = draw(word, f"{word:04x}")
        bad += [] if all(any(map(any, c)) for c in cells.values()) else [f"screen {pg + 1}: C's place is dark"]
        bad += [] if len({str(cells[x]) for x in WORDS}) == len(WORDS) else [f"screen {pg + 1}: two algorithms look the same"]
        bad += [f"screen {pg + 1}: {x:#06x} is not drawn as SMOOTH" for x in FOREIGN if cells[x] != cells[SMOOTH]]
        bad += [f"screen {pg + 1}: {x:#06x} draws outside C's place" for x in (BEATS, PADS) if rest[x] != rest[SMOOTH]]
        w.put(t, OCT.SLCE_SLOT, 0x2000)                                 # (SLICE's SLCE left on a slice: nothing to show here)
        bad += [] if draw(SMOOTH, "slce")[0] == cells[SMOOTH] else [f"screen {pg + 1}: slot {OCT.SLCE_SLOT} changes C's place"]
        w.put(t, OCT.SLCE_SLOT, 0)
    return bad


def _rest(w: B.Study, t: int, word: int) -> list[list[int]]:
    w.put(t, SLOT, word)
    OCT.opened(w, 0)
    return OCT.place(w, "lock_rest", KNOB_C)


def once_bad(w: B.Study, t: int, other: int) -> list[str]:
    bad = []
    w.commit(t, STRETCH)
    for pg in (0, 1):
        for start, counts in ((BEATS, -RP.COUNTS), (SMOOTH, RP.COUNTS), (BEATS, RP.COUNTS)):
            w.put(t, SLOT, start)
            bad += OCT.once_bad(w, t, "STRETCH", pg, KNOB_C, counts, DETENTS)
        bad += OCT.says_bad(w, t, "STRETCH", pg, 0, RP.COUNTS)
    return bad


def choices_bad(w: B.Study, t: int, other: int) -> list[str]:
    """the Monomachine-style pages with SYN held: a knob's caption is its value, a choice's (its name is in its box) stays"""
    from dn2tools import screen
    from dnfw.waverider import pages as PG

    def captions(name: str) -> list[list]:
        w.panel.screen(name)
        px = screen.rows(bytes(w.panel.capture.frames[-1]))
        return [[row[21 + 26 * (s & 3):46 + 26 * (s & 3)] for row in px[31 + 27 * (s >> 2):37 + 27 * (s >> 2)]] for s in range(8)]
    bad, seen, n = [], 0, len(PG.MNM_RECS)
    for mi, kind in enumerate(PG.MNM_KINDS):
        widgets = bytes(w.m.read(w.lay["mnm_widget"] + n * mi, n))
        order = PG.mnm_order(PG._mnm.CF_ALL[mi])[:8]
        boxes = [widgets[j] > 1 for j in order]                         # (MW_KNOB 0, MW_EMPTY 1)
        if seen == 3 or not any(boxes) or all(widgets[j] for j in order) or w.call(w.lay["mnm_host"], mi) < 0x80000000:
            continue
        seen += 1
        w.commit(t, kind + 4)
        w.page(0)
        w.panel.settle(OCT.DRAWN)
        rest = captions(f"choices_{kind + 4}_rest")
        w.panel.hold(RP.SYN, 40_000_000)
        held = captions(f"choices_{kind + 4}_syn_held")
        w.panel.let_go(RP.SYN, 6_000_000)
        for s, j in enumerate(order):
            if widgets[j] != 1 and (rest[s] == held[s]) != boxes[s]:
                bad.append(f"type {kind + 4} place {s + 1}: its {'choice is written twice' if boxes[s] else 'value is not shown'}")
    return bad + ([] if seen == 3 else [f"{seen} machines with a choice looked at, not 3"])


def lock_bad(w: B.Study, t: int, other: int) -> list[str]:
    w.commit(t, STRETCH)
    w.page(0)
    rest = {x: _rest(w, t, x) for x in WORDS}
    w.put(t, SLOT, PADS)
    w.combo(B.FUNC, B.PLAY)                                             # (stock's clear)
    w.panel.tap(RP.REC, 10_000_000)
    w.panel.tap(RP.TRIG1, 10_000_000)
    w.hold(RP.TRIG1)
    seen: list[int] = []
    drawn: dict[int, list] = {}
    for _ in range(2 * DETENTS + 1):
        w.turn([KNOB_C], -RP.COUNTS)
        seen.append(w.locks_of(t).get(0, -1))
        w.panel.settle(OCT.DRAWN)
        drawn[seen[-1]] = OCT.place(w, f"lock_{seen[-1] & 0xFFFF:04x}", KNOB_C)
    w.panel.let_go(RP.TRIG1, 4_000_000)
    w.panel.tap(RP.REC, 10_000_000)
    print(f"     locks: {[hex(x) for x in seen]}")
    bad = [] if list(dict.fromkeys(seen)) == [PADS, BEATS, SMOOTH] else [f"the locks: {[hex(x) for x in seen]}"]
    # (cell()'s inverted box: 26 wide, 28 rows)
    bad += [f"the lock {x:#06x} is not drawn as at rest, inverted" for x in WORDS
            if x in drawn and drawn[x] != [[1 - v for v in row] for row in rest[x]]]
    return bad + ([] if w.words(t)[SLOT] == PADS else [f"the sound moved to {w.words(t)[SLOT]:#06x}"])


def mod_bad(w: B.Study, t: int, other: int) -> list[str]:
    bad = []
    was = bytes(w.m.read(OCT.VOICE_SOUND, 4))
    for ty, words, kept in ((STRETCH, (*WORDS, DEFAULT), True), (SLICE, (SM.oct_word(3), DEFAULT), True), (ONESHOT, (DEFAULT,), False)):
        w.commit(t, ty)
        for target in words:
            for heard in (0x2FD1, 0x015B, 0x02A5, 0x7FFF):
                w.m.write(OCT.VOICE_SOUND, struct.pack(">I", w.sound(t)))
                w.m.write(OCT.TARGET + 2 * SLOT, struct.pack(">H", target))
                w.m.write(OCT.MIRROR + 2 * SLOT, struct.pack(">H", heard))
                w.call(w.lay["smp_lfo_fix"])
                got = w.word(OCT.MIRROR + 2 * SLOT)
                bad += [] if got == (target if kept else heard) else [f"type {ty}: {heard:#06x} over {target:#06x} left {got:#06x}"]
    w.m.write(OCT.VOICE_SOUND, was)
    return bad


def others_bad(w: B.Study, t: int, other: int) -> list[str]:
    bad = []
    w.commit(t, STRETCH)
    w.page(0)
    ps = w.call(0x40041A40, w.call(RP.OWNER_FN), SM.ALGO_REC, t)
    for word in WORDS:
        w.put(t, SLOT, word)
        for e in (0, 1, 3, 4, 5, 6, 7):
            w.turn([e], RP.COUNTS)
        bad += [] if w.words(t)[SLOT] == word else [f"{word:#06x} became {w.words(t)[SLOT]:#06x}"]
        for sent in (DEFAULT, word):
            w.call(0x40037326, ps, SM.ALGO_REC, sent, t, 0, 0, 1)
            bad += [] if w.words(t)[SLOT] == sent else [f"stock's setter given {sent:#06x} left {w.words(t)[SLOT]:#06x}"]
    return bad


def formats_bad(w: B.Study, t: int, other: int) -> list[str]:
    """each control's own entry (moveq #number, a branch to the shared body) against mf, which the body calls, called with the number"""
    from dnfw.engines.machines import FIXED_LAMP_TYPES
    from dnfw.waverider import pages as PG
    bad, buf, ref = [], w.m.alloc(32), w.m.alloc(32)
    table = [w.m.long(w.lay["mnm_fmts"] + 4 * j) for j in range(24)]
    code = [bytes(w.m.read(fn, 6)) for fn in table]
    if any(c[:4] != bytes((0x70, j, 0x60, 0)) for j, c in enumerate(code)):
        return [f"the entries: {[c.hex() for c in code]}"]
    bodies = {fn + 4 + struct.unpack(">h", c[4:6])[0] for fn, c in zip(table, code)}
    body = bytes(w.m.read(min(bodies), 24))
    if len(bodies) != 1 or b"\x4e\xb9" not in body:
        return [f"the shared body: {sorted(hex(x) for x in bodies)} {body.hex()}"]
    mf = struct.unpack(">I", body[body.index(b"\x4e\xb9") + 2:][:4])[0]
    for ty in [k + 4 for k in PG.MNM_KINDS if k + 4 not in FIXED_LAMP_TYPES][:3]:
        w.commit(t, ty)
        w.page(0)
        named = 0
        for j, fn in enumerate(table):
            texts = set()
            for v in range(0, 0x8000, 0x100):
                w.m.write(buf, b"\x5a" * 32)
                w.m.write(ref, b"\x5a" * 32)
                w.call(fn, v, buf)
                w.call(mf, j, v, ref)
                a, b = (bytes(w.m.read(x, 32)) for x in (buf, ref))
                texts.add(a)
                if a != b or a == b"\x5a" * 32:
                    bad.append(f"type {ty} control {j + 1} value {v >> 8}: {a[:8]!r}, not {b[:8]!r}")
                    break
            named += len(texts) > 1
        print(f"     type {ty}: {named} of 24 controls' texts follow the value")
        bad += [] if named >= 8 else [f"type {ty}: only {named} controls have a text"]
    return bad


CHECKS = {"knob": knob_bad, "shown": shown_bad, "once": once_bad, "lock": lock_bad, "mod": mod_bad, "others": others_bad, "formats": formats_bad, "choices": choices_bad,
          "preset": B.preset_bad, "project": B.project_bad, "copy": B.copy_bad, "play": B.play_bad}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--only", default=",".join(CHECKS))
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    from unicorn import UC_PROT_ALL, UcError
    m, panel, lay, descs, kit, commit = RP.world(a, "algo")
    try:
        m.uc.mem_map(SCRATCH & ~0xFFFFF, 0x100000, UC_PROT_ALL)
    except UcError:                                  # (the snapshot holds it already)
        pass
    w = B.Study(m, panel, lay, kit, commit)
    w.rift, w.lay = {d.type for d in descs}, lay
    t = w.ui()
    other = 9 if t != 9 else 8
    bads: dict[str, list[str]] = {}
    for name in a.only.split(","):
        w.at = SCRATCH + 0x1000
        bads[name] = bad = CHECKS[name](w, t, other)
        print(f"{'FAIL' if bad else 'PASS'} {name}" + "".join(f"\n     {x}" for x in bad[:20]), flush=True)
    good = not any(bads.values())
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": bads}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
