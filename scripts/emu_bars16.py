"""STRETCH's and REPITCH's BARS 16 and 32 (2026-12-25, docs/design/sampling/stretch-capicola.md, section 12): the value is 8's (75)
with a mark in its low byte, dnfw.sampler.machines.BARS_WORDS. On the ColdFire emulator:

  knob       knob G through the six choices and back, four detents each; fast; [FUNC] + turn; WERP ends at 8
  shown      the header's text of each word, the page's place of knob G
  lock       a trig held, G turned: the same choices as p-locks; two trigs held: each its own lock on
  mod        LFO1 on BARS at full depth through the frame's real path (smoother, sources, LFOs, routes, smp_lfo_fix): an unmarked value
             never plays 16 or 32, a marked one is heard with its own mark

and on stock's own code paths, the low byte wherever a sound's word goes:

  preset     SAVE of the sound (stock's sound SAVE) and LOAD on another track
  project    the whole project written by stock's serialiser and read back by its deserialiser over a changed one: the kit's sound, a
             p-lock of the pattern, a sound of the project's sound pool
  copy       with the panel: the track's steps ([FUNC] + [RECORD], [FUNC] + [STOP]), a page, one trig, all with a p-lock; the sound
             ([TRK] + [RECORD], [TRK] + [STOP])
  play       a voice: the sound's word, a p-lock's (stock's lock list builder and applier), then the sound's again (stock's undo); a pool
             sound in the voice (a sound lock); each through one real audio interrupt into the frame the DSP gets
  others     every other knob of the page turned: the word stays; stock's own setter given the word (what a host's edit calls)
  today      (by name only, no check) every word BARS' knob and a held trig's turn can store: run on a build before the change

Every check prints PASS or FAIL; exit 0 when every one passes.

Usage (bench): python -u scripts/emu_bars16.py --build BUILD.syx --snapshot SNAP [--only a,b] [--json OUT]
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

import emu_rift_pick as RP                                                             # noqa: E402
from emu_wide40 import LOAD, SAVE, SCRATCH, STORED                                     # noqa: E402

from dnfw.sampler import machines as SM                                                # noqa: E402

SLOT = SM.RECORDS[SM.BARS_REC][0]
STRETCH, REPITCH, WERP = (SM.TYPE_OF[n] for n in ("STRETCH", "REPITCH", "WERP"))
EIGHT, MARKED, OTHER = 0x4B00, SM.BARS_WORDS, 0x3200
CHOICES = (0x0000, 0x1900, OTHER, EIGHT, *MARKED)
DETENTS = 4

LIVE, SERIALISE, DESERIALISE = 0x41219970, 0x400E15F8, 0x400E18E6      # (emu_recall.py; stock 1.12)
IMAGE_ROOM = 0xD00000                                                   # a stored project, in room free in the emulator only
HELD_PTR, SET_FRAC = 0x446488C8, bytes.fromhex("a93c000000204e75")        # (emu_slides.py; the audio interrupt's move.l #32,%macsr)
PATTERN_PTR, TABLE_AT, REC, RECS = 0x42C5B9A0, 97872, 258, 80           # the lock table (emu_slides_paths.py)
APP, TRACK_CTX, SET_LOCK = 0x4018AC5A, 0x4003EFDE, 0x4003CEEE
SYNC, UNDO, BITMAP_CLEAR, BUILD, APPLY = 0x4002549C, 0x400DB0A8, 0x400DB1B6, 0x400D874C, 0x400DB1F6     # (emu_slides.py)
VOICE_SOUND, VOICE_TRACK = 0x800052A8, 0x80005308
TARGETS, MIRROR, STATES = 0x80003AF0, 0x800068E4, 0x8000DE60
INDEX, TABLE_BYTES, LIST_BYTES = 20640, 22256 + 2048, 20 + 202 * 8
FUNC, RECORD, PLAY, STOP, PAGE, TRK = (2, 0), (2, 2), (2, 3), (2, 4), (2, 5), (1, 7)
STEP2, KNOB_G, PRESS_G = (3, 1), 6, (5, 6)
RECORDS, FORMAT_AT = 0x401F83A4, 0x34                                   # the parameter records, 60 B each: the header's text routine
CELL = (range(72, 104), range(40, 64))                                  # knob G's place on the page
SMOOTHER, RATE = 0x400DB28E, 0x402A132C                                 # (emu_modulation.py)


class Study(RP.Turns):
    def __init__(self, *a):
        super().__init__(*a)
        self.at = SCRATCH
        self.frac = 0

    def call(self, fn: int, *args: int, limit: int = 50_000_000) -> int:
        from emu_encoder_trace import guest
        return guest(self.m, fn, *args, limit=limit)

    def word(self, at: int) -> int:
        return struct.unpack(">H", bytes(self.m.read(at, 2)))[0]

    def room(self, n: int) -> int:
        """N bytes of the scratch page"""
        at, self.at = self.at, self.at + (n + 15 & ~15)
        return at

    def bars(self, t: int) -> int:
        return self.words(t)[SLOT]

    def combo(self, mod: tuple, key: tuple) -> None:
        """MOD held, KEY pressed (emu_slides_paths.py combo: a key of MOD's group keeps MOD in its mask)"""
        p, m = self.panel, self.m
        held = 1 << mod[1] if mod[0] == key[0] else 0
        p.hold(mod, 5_000_000)
        m.pc = p.panelin.press(m.m, p.profile, *key, held=held)
        p.settle(10_000_000)
        m.pc = p.panelin.release(m.m, p.profile, *key, held=held)
        p.settle(10_000_000)
        p.let_go(mod)
        p.settle(20_000_000)

    def on_step(self, step: tuple, key: tuple) -> None:
        """STEP held, KEY tapped"""
        p = self.panel
        self.hold(step)
        p.tap(key)
        p.settle(10_000_000)
        p.let_go(step)
        p.settle(10_000_000)

    def hold(self, step: tuple) -> None:
        """STEP held until stock takes it as held (emu_slides.py hold_step)"""
        p = self.panel
        p.hold(step, 5_000_000)
        for _ in range(100):
            o = self.m.long(HELD_PTR)
            if 0x40000000 <= o < 0x48000000 and bytes(self.m.read(o + 616, 1))[0]:
                break
            p.settle(1_000_000)

    # -- the pattern's lock table -------------------------------------------------------------------------------------
    def table(self) -> int:
        return self.m.long(PATTERN_PTR) + TABLE_AT

    def locks_of(self, t: int) -> dict[int, int]:
        """track T's locks of BARS: {step: word}"""
        raw = bytes(self.m.read(self.table(), REC * RECS))
        for i in range(RECS):
            r = raw[REC * i:REC * (i + 1)]
            if (r[0], r[1]) == (SLOT, t):
                return {k: v for k, v in enumerate(struct.unpack(">128H", r[2:])) if v != 0xFFFF}
        return {}

    def set_lock(self, t: int, step: int, word: int) -> None:
        """a p-lock as a knob turned on a held trig stores it: stock's own setter"""
        self.call(SET_LOCK, self.m.long(self.call(TRACK_CTX, self.call(APP)) + 44), t, step, SLOT, word)

    # -- a voice ------------------------------------------------------------------------------------------------------
    def voice(self, sound: int, t: int) -> None:
        self.m.write(VOICE_SOUND, struct.pack(">I", sound))
        self.m.write(VOICE_TRACK, struct.pack(">I", t))
        self.call(SYNC, sound, 0)
        self.call(BITMAP_CLEAR, 0)

    def heard(self) -> tuple[int, int]:
        """voice 0's BARS: (its target, what the frame's own path leaves in the mirror the frame is made from)"""
        target = self.word(TARGETS + 2 * (17 + SLOT))
        self.m.write(STATES + 4 * (17 + SLOT), struct.pack(">I", target << 16))          # (the smoother has arrived)
        self.frac = self.frac or self.m.alloc(len(SET_FRAC))
        self.m.write(self.frac, SET_FRAC)
        self.m.flush()
        self.call(self.frac)
        self.call(SMOOTHER, TARGETS)
        return target, self.word(MIRROR + 2 * (17 + SLOT))

    def play_lock(self, sound: int, word: int) -> None:
        table, lst = self.room(TABLE_BYTES), self.room(LIST_BYTES)
        self.m.write(table, b"\xff" * (REC * RECS))
        self.m.write(table + INDEX, b"\xff" * (16 * 101))
        self.m.write(table, bytes([SLOT, 0]) + b"\xff\xff" * 128)
        self.m.write(table + INDEX + SLOT, b"\0")
        self.m.write(table + 2, struct.pack(">H", word))
        self.m.write(lst, b"\x5a" * LIST_BYTES)
        self.call(BUILD, 0, lst, table, sound + 48, 0, 0, 0)
        self.call(APPLY, 0, lst, TARGETS)


def preset_bad(w: Study, t: int, other: int) -> list[str]:
    bad = []
    for ty in (STRETCH, REPITCH):
        for word in (*MARKED, EIGHT):
            w.commit(t, ty)
            w.put(t, SLOT, word)
            w.m.write(SCRATCH, bytes(STORED))
            w.call(SAVE, SCRATCH, w.sound(t), 0)
            w.commit(other, RP.FM)
            w.call(LOAD, w.sound(other), SCRATCH)
            w.panel.settle(4_000_000)
            got = (w.type_of(other), w.bars(other))
            bad += [] if got == (ty, word) else [f"type {ty} {word:#06x} came back as type {got[0]} {got[1]:#06x}"]
    return bad


def project_bad(w: Study, t: int, other: int) -> list[str]:
    from unicorn import UC_PROT_ALL
    used = [(first, last) for first, last, _prot in w.m.uc.mem_regions()]
    image = next(at for at in range(0x4A000000, 0x80000000, 0x100000) if all(at + IMAGE_ROOM <= a or b < at for a, b in used))
    w.m.uc.mem_map(image, IMAGE_ROOM, UC_PROT_ALL)
    cb, bad = w.room(64), []
    w.m.write(cb, bytes(64))
    w.commit(t, STRETCH)
    w.commit(other, REPITCH)
    w.put(t, SLOT, MARKED[0])
    w.put(other, SLOT, MARKED[1])
    had = w.locks_of(t), w.locks_of(other)                              # (the check before may have left some)
    w.set_lock(t, 3, MARKED[1])
    w.set_lock(t, 5, MARKED[0])
    w.set_lock(other, 4, EIGHT)
    want = (w.locks_of(t), w.locks_of(other))
    if want != ({**had[0], 3: MARKED[1], 5: MARKED[0]}, {**had[1], 4: EIGHT}):
        bad.append(f"the locks as stock stored them: {want}")
    w.call(SERIALISE, image, LIVE, 0, 0xFFFFFFFF, cb, limit=4_000_000_000)
    for x in (t, other):
        w.put(x, SLOT, OTHER)
        for step in (3, 4, 5):
            w.set_lock(x, step, OTHER)
    w.m.write(cb, bytes(64))
    ok = w.call(DESERIALISE, LIVE, image, cb, limit=4_000_000_000) & 0xFF
    got = (w.bars(t), w.bars(other))
    bad += [] if ok else ["stock's deserialiser refused the image"]
    bad += [] if got == MARKED else [f"the kit's sounds: {got[0]:#06x} {got[1]:#06x}"]
    back = (w.locks_of(t), w.locks_of(other))
    bad += [] if back == want else [f"the locks: {back}"]
    return bad


def copy_bad(w: Study, t: int, other: int) -> list[str]:
    bad = []
    w.commit(t, STRETCH)
    for what, mod, before in (("track", FUNC, True), ("page", PAGE, True), ("trig", RP.TRIG1, True)):
        w.panel.tap(RP.REC, 10_000_000)                                 # GRID RECORDING on
        if what == "trig":
            w.combo(FUNC, PLAY)                                         # (stock's clear)
            for step in (RP.TRIG1, STEP2):
                w.panel.tap(step, 10_000_000)                           # a trig each: a step without one is never held
        w.set_lock(t, 0, MARKED[0])
        if what != "trig":
            w.set_lock(t, 2, MARKED[1])
        want = w.locks_of(t)
        w.combo(mod, RECORD) if what != "trig" else w.on_step(RP.TRIG1, RECORD)
        for step in want:
            w.set_lock(t, step, OTHER)
        changed = w.locks_of(t)
        w.panel.settle(20_000_000)                                      # (emu_slides_paths.py EDITS_TOLD)
        w.combo(mod, STOP) if what != "trig" else w.on_step(STEP2, STOP)
        got = w.locks_of(t)
        w.panel.settle(60_000_000)
        w.panel.tap(RP.REC, 10_000_000)
        ok = got == want and changed != want if what != "trig" else got.get(1) == MARKED[0]
        print(f"     {what}: copied {_hex(want)}, changed {_hex(changed)}, pasted {_hex(got)}")
        bad += [] if ok else [f"{what}: {_hex(want)} pasted as {_hex(got)}"]
    w.put(t, SLOT, MARKED[1])
    w.combo(TRK, RECORD)
    w.put(t, SLOT, OTHER)
    w.combo(TRK, STOP)
    got = w.bars(t)
    print(f"     sound: {MARKED[1]:#06x} copied, {OTHER:#06x} put, pasted {got:#06x}")
    return bad + ([] if got == MARKED[1] else [f"the sound pasted: {got:#06x}"])


def _hex(d: dict[int, int]) -> str:
    return " ".join(f"{k + 1}:{v:#06x}" for k, v in sorted(d.items())) or "none"


def play_bad(w: Study, t: int, other: int) -> list[str]:
    bad = []
    w.commit(t, STRETCH)
    snd, pool = w.sound(t), w.m.alloc(1163 + 16)

    def is_(what: str, want: int) -> None:
        got = w.heard()
        bad.extend([] if got == (want, want) else [f"{what}: target {got[0]:#06x}, mirror {got[1]:#06x}, not {want:#06x}"])
    base = w.at
    for word, lock in ((MARKED[0], MARKED[1]), (MARKED[1], EIGHT), (EIGHT, MARKED[0])):
        w.at = base
        w.put(t, SLOT, word)
        w.voice(snd, t)
        is_("the sound's", word)
        w.play_lock(snd, lock)
        is_("a p-lock", lock)
        w.call(UNDO, 0, TARGETS, snd)
        is_("the step after", word)
        w.m.write(pool, bytes(w.m.read(snd, 1163)))
        w.m.write(pool + RP.VALUES + 2 * SLOT, struct.pack(">H", lock))
        w.voice(pool, t)
        is_("a sound lock's sound", lock)
        w.voice(snd, t)
    return bad


def others_bad(w: Study, t: int, other: int) -> list[str]:
    bad = []
    w.commit(t, STRETCH)
    w.page(0)
    for word in MARKED:
        w.put(t, SLOT, word)
        for e in range(8):
            moved = w.turn([e], RP.COUNTS)
            print(f"     knob {'ABCDEFGH'[e]} on {word:#06x}: moved {({k: hex(v & 0xFFFF) for k, v in moved.items()})}")
            if SLOT in moved:
                w.put(t, SLOT, word)
        bad += [] if w.bars(t) == word else [f"{word:#06x} became {w.bars(t):#06x}"]
        ps = w.call(0x40041A40, w.call(RP.OWNER_FN), SM.BARS_REC, t)
        for sent in (OTHER, word):
            w.call(0x40037326, ps, SM.BARS_REC, sent, t, 0, 0, 1)
            bad += [] if w.bars(t) == sent else [f"stock's setter given {sent:#06x} left {w.bars(t):#06x}"]
    return bad


def today_bad(w: Study, t: int, other: int) -> list[str]:
    """(a study, no check) the words BARS' own knob can store: turned, turned with [FUNC], turned pressed"""
    w.commit(t, STRETCH)
    w.page(0)
    seen: dict[str, list[str]] = {}
    for how in ("turn", "func", "press"):
        for start in (0x0000, 0x4B00, 0x4B12, 0x6400):
            for d in (RP.COUNTS, -RP.COUNTS):
                w.put(t, SLOT, start)
                if how == "func":
                    w.panel.hold(FUNC, 5_000_000)
                if how == "press":
                    w.panel.hold(PRESS_G, 5_000_000)
                for _ in range(8):
                    w.m.pc = w.panel.panelin.encoder(w.m.m, w.panel.profile, KNOB_G, d)
                    w.panel.settle(6_000_000)
                    seen.setdefault(f"{how} {start:#06x} {d:+d}", []).append(f"{w.bars(t):#06x}")
                if how != "turn":
                    w.panel.let_go(FUNC if how == "func" else PRESS_G)
    for k, v in seen.items():
        print(f"     {k}: {' '.join(dict.fromkeys(v))}")
    w.combo(FUNC, PLAY)
    w.panel.tap(RP.REC, 10_000_000)
    w.panel.tap(RP.TRIG1, 10_000_000)
    for how, counts in (("turn", 1), ("turn", -1), ("func", 1), ("press", 1), ("press", -1)):
        w.put(t, SLOT, OTHER)
        w.hold(RP.TRIG1)
        if how != "turn":
            w.panel.hold(FUNC if how == "func" else PRESS_G, 5_000_000)
        words = []
        for _ in range(14):
            w.m.pc = w.panel.panelin.encoder(w.m.m, w.panel.profile, KNOB_G, counts)
            w.panel.settle(6_000_000)
            words.append(w.locks_of(t).get(0, 0xFFFF))
        if how != "turn":
            w.panel.let_go(FUNC if how == "func" else PRESS_G)
        w.panel.let_go(RP.TRIG1)
        print(f"     lock, {how} {counts:+d}: {' '.join(f'{x:#06x}' for x in dict.fromkeys(words))}")
        w.combo(FUNC, PLAY)
        w.panel.tap(RP.TRIG1, 10_000_000)
    rec = bytes(w.m.read(0x401F83A4 + 60 * SM.BARS_REC, 60))
    print(f"     record: {rec.hex(' ', 4)}")
    return []


def _turns(w: Study, t: int, counts: int, n: int) -> list[int]:
    out = []
    for _ in range(n):
        w.turn([KNOB_G], counts)
        out.append(w.bars(t))
    return out


def knob_bad(w: Study, t: int, other: int) -> list[str]:
    bad = []
    up = [c for c in CHOICES for _ in range(DETENTS)][1:] + [CHOICES[-1]] * 5
    down = [c for c in CHOICES[::-1] for _ in range(DETENTS)][1:] + [CHOICES[0]] * 5
    for ty in (STRETCH, REPITCH):
        w.commit(t, ty)
        w.page(0)
        w.put(t, SLOT, CHOICES[0])
        got = _turns(w, t, RP.COUNTS, len(up)), _turns(w, t, -RP.COUNTS, len(down))
        bad += [f"type {ty} {way}: {[hex(x) for x in g]}" for way, g, want in zip(("up", "down"), got, (up, down)) if g != want]
        for start, counts, want in ((EIGHT, 1, [*MARKED, MARKED[1]]), (MARKED[1], -1, [MARKED[0], EIGHT, OTHER])):
            w.put(t, SLOT, start)
            w.panel.hold(FUNC, 3_000_000)
            seen = list(dict.fromkeys([start, *_turns(w, t, counts * RP.COUNTS, 40)]))
            w.panel.let_go(FUNC, 3_000_000)
            bad += [] if seen[1:3] == want[:2] else [f"type {ty} [FUNC] {counts:+d} from {start:#06x}: {[hex(x) for x in seen]}"]
        w.put(t, SLOT, OTHER)
        w.panel.hold(PRESS_G, 3_000_000)
        seen = list(dict.fromkeys(_turns(w, t, 8 * RP.COUNTS, 6)))      # (stock: a pressed turn is faster)
        w.panel.let_go(PRESS_G, 3_000_000)
        bad += [] if seen[-1] == MARKED[1] and set(seen) <= set(CHOICES) else [f"type {ty} pressed, fast: {[hex(x) for x in seen]}"]
    w.commit(t, WERP)
    w.page(0)
    w.put(t, SLOT, OTHER)
    seen = list(dict.fromkeys(_turns(w, t, RP.COUNTS, 16)))
    bad += [] if seen == [OTHER, EIGHT] else [f"WERP: {[hex(x) for x in seen]}"]
    return bad


def shown_bad(w: Study, t: int, other: int) -> list[str]:
    from dn2tools import screen
    bad, buf = [], w.m.alloc(32)
    words = (0x0000, 0x1900, OTHER, EIGHT, 0x4B40, 0x5200, 0x4BA5, 0x4B5B, 0x64A5)
    for ty, want in ((STRETCH, "1 2 4 8 8 8 16 32 16"), (REPITCH, "1 2 4 8 8 8 16 32 16"), (WERP, "1 2 4 8 8 8 8 8 8")):
        w.commit(t, ty)
        w.page(0)
        texts, cells = [], {}
        for word in words:
            w.call(w.m.long(RECORDS + 60 * SM.BARS_REC + FORMAT_AT), word, buf)
            texts.append(bytes(w.m.read(buf, 8)).split(b"\0")[0].decode())
            w.put(t, SLOT, word)
            w.page(0)
            w.panel.screen(f"type{ty}_{word:04x}")
            px = screen.rows(bytes(w.panel.capture.frames[-1]))
            cells[word] = tuple(px[y][x] for y in CELL[1] for x in CELL[0])
        bad += [] if " ".join(texts) == want else [f"type {ty}: {' '.join(texts)}, not {want}"]
        as8 = {word for word, c in cells.items() if c == cells[EIGHT]}
        want8 = {word for word, x in zip(words, want.split()) if x == "8"}
        bad += [] if as8 == want8 else [f"type {ty}: drawn as 8: {sorted(hex(x) for x in as8)}, not {sorted(hex(x) for x in want8)}"]
    return bad


def lock_bad(w: Study, t: int, other: int) -> list[str]:
    bad = []
    for ty in (STRETCH, REPITCH):
        w.commit(t, ty)
        w.page(0)
        w.put(t, SLOT, OTHER)
        w.combo(FUNC, PLAY)
        w.panel.tap(RP.REC, 10_000_000)
        for step in (RP.TRIG1, STEP2):
            w.panel.tap(step, 10_000_000)
        for held in ((RP.TRIG1,), (RP.TRIG1, STEP2)):
            for step in held:
                w.hold(step)
            seen = []
            for counts, n in ((RP.COUNTS, 3 * DETENTS + 2), (-RP.COUNTS, 2 * DETENTS)):
                for _ in range(n):
                    w.turn([KNOB_G], counts)
                    locks = w.locks_of(t)
                    if not seen or locks != seen[-1]:
                        seen.append(locks)
            for step in held:
                w.panel.let_go(step, 4_000_000)
            print(f"     type {ty}, {len(held)} held: {' | '.join(_hex(x) for x in seen)}")
            want = [OTHER, EIGHT, *MARKED, MARKED[0], EIGHT]
            first = [x.get(0) for x in seen]
            if len(held) == 1:
                bad += [] if first[-len(want):] == want else [f"type {ty}, a trig held: {[hex(x or 0) for x in first]}"]
            else:                               # (step 1 goes on from 8; step 2 from the sound's 4: each a choice a turn)
                bad += [] if (first[-1], seen[-1].get(1)) == (EIGHT, OTHER) or first[-1] == seen[-1].get(1) == EIGHT else [
                    f"type {ty}, two trigs held: {_hex(seen[-1])}"]
                bad += [] if {*first, *(x.get(1) for x in seen)} <= {*CHOICES, None} else [f"type {ty}: a lock that is no choice"]
        w.panel.tap(RP.REC, 10_000_000)
        bad += [] if w.bars(t) == OTHER else [f"type {ty}: the sound moved to {w.bars(t):#06x}"]
    return bad


def mod_bad(w: Study, t: int, other: int) -> list[str]:
    m, bad = w.m, []
    slot = {"SPD": 1, "MULT": 2, "FADE": 3, "DEST": 4, "WAVE": 5, "SPH": 6, "MODE": 7, "DEP": 8}      # LFO1's
    o1, o2 = m.alloc(256), m.alloc(256)
    w.frac = m.alloc(len(SET_FRAC))
    m.write(w.frac, SET_FRAC)
    m.flush()
    w.call(w.frac)

    def cell(s: int, word: int) -> None:
        m.write(TARGETS + 2 * (17 + s), struct.pack(">H", word))
        m.write(STATES + 4 * (17 + s), struct.pack(">I", word << 16))
    for ty in (STRETCH, REPITCH):
        w.commit(t, ty)
        for word in (OTHER, EIGHT, *MARKED):
            w.put(t, SLOT, word)
            w.voice(w.sound(t), t)
            cell(SLOT, word)
            for depth in (0x4000, 0x7F00):
                for n, v in (("SPD", 0x5800), ("MULT", 0x400), ("FADE", 0x4000), ("DEST", SLOT << 8), ("WAVE", 0), ("SPH", 0), ("MODE", 0),
                             ("DEP", depth)):
                    cell(slot[n], v)
                heard = []
                for _ in range(400):
                    w.call(SMOOTHER, TARGETS)
                    w.call(w.lay["smp_mod_apply"], MIRROR)
                    w.call(w.lay["mod_eval"], MIRROR, m.long(RATE), 1, 1, o1, o2, 0)
                    heard.append(w.word(MIRROR + 2 * (17 + SLOT)))
                plays = sorted({SM.bars_of(x, "STRETCH") for x in heard})
                print(f"     type {ty} {word:#06x}, depth {depth:#06x}: {len(set(heard))} words {min(heard):#06x}..{max(heard):#06x}, bars {plays}")
                own = SM.bars_of(word, "STRETCH")
                if depth == 0x4000:                                     # (the first frame still has the run before's offset)
                    heard = heard[1:]
                    bad += [] if set(heard) == {word} else [f"{word:#06x} at rest is heard as {sorted(hex(x) for x in set(heard))[:4]}"]
                else:
                    bad += [] if len(set(heard)) > 20 else [f"{word:#06x}: the LFO does not move it"]
                    bad += [] if {x & 0xFF for x in heard} == {word & 0xFF} else [f"{word:#06x}: another low byte is heard"]
                    bad += [] if max(plays) <= max(own, 8) and (own <= 8 or own in plays) else [f"{word:#06x} plays {plays}"]
    return bad


CHECKS = {"knob": knob_bad, "shown": shown_bad, "lock": lock_bad, "mod": mod_bad, "preset": preset_bad, "project": project_bad, "copy": copy_bad, "play": play_bad, "others": others_bad, "today": today_bad}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--only", default=",".join(c for c in CHECKS if c != "today"))
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    from unicorn import UC_PROT_ALL, UcError
    m, panel, lay, descs, kit, commit = RP.world(a, "bars16")
    try:
        m.uc.mem_map(SCRATCH & ~0xFFFFF, 0x100000, UC_PROT_ALL)
    except UcError:                                  # (the snapshot holds it already)
        pass
    w = Study(m, panel, lay, kit, commit)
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
