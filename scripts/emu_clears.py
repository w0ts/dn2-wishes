"""A cleared or INIT sound, kit and pattern keep nothing of ours (docs/design/system/wishes-record.md, "How a sound keeps
its record"), and stock's UNDO brings ours back with its own. Stock's tasks and the whole UI pass run; the panel does it.

    DT2_SECTIONS=../sec112 DNFW_EMU_FLAGS='{"weakptr": false}' \\
        python -u scripts/emu_clears.py --build BDIR --snapshot ui1200M.snap --layout SYMS.json --out DIR [--part NAME]

The machine, the values and what "shown" and "played" read are emu_newproject.py's; here also the AMP switch, the lamp's
name, the VOICES put aside and the depth LFO1's DEP knob plays at 100 % (its first route, sent to a slot of its own).
Track 1 gets the values; the same action on track 2, which never had any, is the control.

Each part starts from an untouched project, SAVEd first (row 1 of the list) and LOADed again.

  sound     TRK + PLAY: INIT of a track's sound; again: UNDO; then SAVE AS and LOAD
  paste     TRK + REC on the fresh track 2, TRK + STOP on track 1; UNDO; and track 1's sound onto track 2
  pattern   PTN + trig 1 + PLAY: pattern and kit; again: UNDO; SAVE AS, LOAD
  kit       SETTINGS > PATTERN > CLEAR > KIT DATA (stock has no UNDO there); SAVE AS, LOAD
  sequence  FUNC + PLAY: stock keeps the kit, so ours stays
  stored    a preset and a kit cleared in the +Drive: stock makes a fresh one in heap memory, where an older one's record
            may still be filed
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

import emu_matrix as MX
import emu_modulation as MO
import emu_newproject as NP

LAMPS = "WT_GENIE" in (HERE.parent / "csrc/wishes/wish.h").read_text()     # (2.0: a lamp's name in the sound's record)
AMP_TAG, WAS_TAG, GENIE_TAG, PATTERN_TAG = 0x0014, 0x0017, 0x0019, 0x0201      # (the last: a host's, of no one's here)
PAT0, SOUND_N, KIT_N, TYPE_AT = 0x4121998C, 1163, 23921, 0xDE
CLEAR_PRESET, CLEAR_KIT, HEAP_FREE = 0x4004C53A, 0x400306E2, 0x40120550
FIRST = 42                                                      # the slot LFO1's first route is sent to
FRESH = "7ffe4000" * 3                                          # DEP 100 %, depth 0: a sound as stock starts it, converted
INIT, COPY, PASTE = "+16 key20 wait10", "+16 key19 wait10", "+16 key21 wait10"
TRACK1, TRACK2 = "+16 key25 -16 wait10", "+16 key26 -16 wait10"
CLEAR_KIT_MENU = "no no no key8 up up up up down down yes wait10 up up up up {} yes wait10 up up up down yes wait20 yes wait20 no no no"


class Clears(NP.Unit):
    """emu_newproject's machine, with held keys and one look a track"""

    def keys(self, words, label=""):
        for w in words.split():
            if w[0] in "+-":
                code = int(w[1:]) - 1
                key = (code // 8, code % 8)
                if w[0] == "+":
                    self.panel.hold(key, 12_000_000)
                else:
                    self.panel.let_go(key, 20_000_000)
            else:
                super().keys(w)
        if label:
            self.panel.screen(f"{self.name}_{label}")

    def let(self, words):
        """WORDS, then every key let go"""
        self.keys(words)
        for code in (16, 17, 23, 25):
            if self.panel.held.get((code - 1) // 8, 0) >> (code - 1) % 8 & 1:
                self.keys(f"-{code}")
        self.seconds(2)

    def set_values(self):
        super().set_values()
        s = self.sound()
        t = self.m.read(s + TYPE_AT, 1)
        self.put(s, AMP_TAG, b"\x01")
        self.put(s, WAS_TAG, b"\x00\x04")
        if LAMPS:
            self.put(s, GENIE_TAG, b"\x01" + t + b"LAMP".ljust(8, b"\0") + b"GENIE".ljust(7, b"\0") + b"GEN\0")
        self.put(PAT0, PATTERN_TAG, b"\x05")
        self.seconds(2)

    def first_depth(self, t):
        """how far LFO1 moves the slot its DEST names, DEP at 100 %: its first route's depth, as played on track T"""
        m = self.m
        kept = [(at, m.read(at, n)) for at, n in ((MO.SRC, 4096), (MO.OUT, 4096), (MO.STATE, 8192), (MX.VSOUND, 64), (MO.OWNER, 64))]
        m.write(MX.VSOUND, struct.pack(">I", self.sound(t)))
        m.write(MO.OWNER, struct.pack(">16I", t, *range(1, 16)))
        MX.set_cell(m, 0, FIRST, NP.BASE)
        MX.set_lfo(m, 0, 1, 2, 8, FIRST, MX.ATT_FULL)
        self.call(self.frac)
        heard = []
        for _ in range(90):
            self.call(MO.SMOOTHER, MO.SRC)
            self.call("smp_mod_apply", MO.OUT)
            self.call("mod_eval", MO.OUT, m.long(MO.RATE), 1, 1, self.buf, self.buf + 256, 0)
            heard.append(MO.u16(m, MO.OUT + 2 * MO.idx(0, FIRST)))
        for at, data in kept:
            m.write(at, data)
        return max(heard) - min(heard)

    def played_on(self, t):
        """the route's slot on track T (emu_newproject's played() reads track 1's sound)"""
        real, at = self.sound, self.sound(t)
        self.sound = lambda _=0: at
        owner = self.m.read(MO.OWNER, 64)
        try:
            return self.played()["the route moves its slot by"]
        finally:
            self.sound = real
            self.m.write(MO.OWNER, owner)

    def track(self, t):
        s = self.sound(t)
        get = {k: self.get(s, tag) for k, tag in (("route", MX.TAG), ("ENV2", MX.ENV_TAG), ("AMP switch", AMP_TAG), ("lamp name", GENIE_TAG),
                                                  ("VOICES aside", WAS_TAG), ("LFO1-3", MX.LFO_TAG))}
        return {**get, "type": self.m.read(s + TYPE_AT, 1)[0], "name": self.m.read(s + 4, 16).split(b"\0")[0].decode("latin1"),
                "route plays": self.played_on(t), "first route plays": self.first_depth(t)}

    def see(self, name):
        kit = self.m.long(MO.KIT)
        x = {"track 1": self.track(0), "track 2": self.track(1), "kit record": self.get(kit, NP.CHORUS), "pattern record": self.get(PAT0, PATTERN_TAG),
             "insert": self.m.read(self.lay["ins_sel"], 1)[0], "entries": self.i32("wish_n"), "faults": len(NP.E.faults(self.m)),
             "exceptions": len(NP.SC.report.get("exceptions", []))}
        self.panel.screen(f"{self.name}_{name}".replace(" ", "_"))
        print(f"  {name}:", json.dumps(x), flush=True)
        return x


def ours(x):
    """track X holds the values, shown and played"""
    return (x["route"] == NP.VALUES["route"].hex() and x["ENV2"] == NP.VALUES["ENV2"].hex() and x["AMP switch"] == "01"
            and x["route plays"] > 0x1000 and x["first route plays"] > 0)


def none_of_ours(x):
    """track X as stock starts a sound: nothing shown, nothing played, LFO1's DEP knob at 100 % adds nothing"""
    return not (x["route"] or x["ENV2"] or x["AMP switch"] or x["route plays"] or x["first route plays"]) and x["LFO1-3"] == FRESH


def load(u, facts, row):
    """LOAD row ROW and close what it opened: 2.0 asks about lamps it does not have (the values' insert), YES keeps the
    project, NO would load the one before. A name written over the live sound's must be gone: the LOAD ran"""
    u.m.write(u.sound(0) + 4, b"NOT LOADED\0")
    u.keys(NP.load_row(row) + " wait120 sec5")
    for _ in range(8):
        u.keys("yes" if "lm_visible" in u.lay and u.call("lm_visible") else "no")
        u.seconds(1)
    u.keys(TRACK1)
    facts["every LOAD ran"] = facts.get("every LOAD ran", True) and u.m.read(u.sound(0) + 4, 10) != b"NOT LOADED"


def save_load(u, facts, row):
    """SAVE PROJECT AS row ROW, then LOAD it: what is there comes from the +Drive"""
    u.keys(NP.save_as(row) + " wait60 sec4 no no no")
    load(u, facts, row)


def part_sound(u, facts, row):
    before = u.see("sound: set")
    facts["sound: the values are there, shown and played"] = ours(before["track 1"])
    u.let(INIT)
    x = u.see("sound: INIT")
    facts["sound: INIT leaves none of ours"] = none_of_ours(x["track 1"])
    facts["sound: INIT keeps the machine, and with it its lamp's name and the VOICES put aside"] = all(
        x["track 1"][k] == before["track 1"][k] for k in ("type", "lamp name", "VOICES aside"))
    facts["sound: INIT leaves the kit's record"] = x["kit record"] == before["kit record"] == "07"
    u.let(INIT)
    facts["sound: UNDO brings ours back"] = u.see("sound: UNDO")["track 1"] == before["track 1"]
    u.let(TRACK2 + " " + INIT)
    facts["sound: control, INIT of a sound that never had any"] = none_of_ours(u.see("sound: INIT of track 2")["track 2"])
    u.let(TRACK1 + " " + INIT)
    save_load(u, facts, row)
    facts["sound: SAVEd and LOADed, still none"] = none_of_ours(u.see("sound: INIT, SAVE, LOAD")["track 1"])


def part_paste(u, facts, row):
    before = u.see("paste: set")
    u.let(TRACK2 + " " + INIT)
    u.let(COPY)
    u.let(TRACK1 + " " + PASTE)
    facts["paste: a fresh sound over one with ours leaves none"] = none_of_ours(u.see("paste: fresh onto track 1")["track 1"])
    u.let(PASTE)
    facts["paste: UNDO brings ours back"] = u.see("paste: UNDO")["track 1"] == before["track 1"]
    u.let(COPY)
    u.let(TRACK2 + " " + PASTE)
    facts["paste: control, the sound with ours onto a fresh one brings them"] = ours(u.see("paste: track 1 onto track 2")["track 2"])
    u.let(TRACK2 + " " + INIT)
    u.let(COPY)
    u.let(TRACK1 + " " + PASTE)
    save_load(u, facts, row)
    facts["paste: SAVEd and LOADed, still none"] = none_of_ours(u.see("paste: fresh, SAVE, LOAD")["track 1"])
    u.keys(TRACK1)


def part_pattern(u, facts, row):
    before, clear = u.see("pattern: set"), "+23 +25 key20 wait10"
    u.let(clear)
    x = u.see("pattern: CLEAR")
    facts["pattern: CLEAR leaves none of ours"] = none_of_ours(x["track 1"])
    facts["pattern: ... nor a lamp's name, VOICES put aside, the kit's or the pattern's record"] = not (
        x["track 1"]["lamp name"] or x["track 1"]["VOICES aside"] or x["kit record"] or x["pattern record"])
    facts["pattern: control, track 2"] = none_of_ours(x["track 2"])
    u.let(clear)
    x = u.see("pattern: UNDO")
    facts["pattern: UNDO brings ours back"] = (x["track 1"], x["kit record"], x["pattern record"]) == (
        before["track 1"], before["kit record"], before["pattern record"]) and ours(x["track 1"])
    u.let(clear)
    save_load(u, facts, row)
    x = u.see("pattern: CLEAR, SAVE, LOAD")
    facts["pattern: SAVEd and LOADed, still none"] = none_of_ours(x["track 1"]) and not (x["kit record"] or x["pattern record"])


def part_kit(u, facts, row):
    before = u.see("kit: set")
    u.keys(CLEAR_KIT_MENU.format("down"), "kit_menu")
    u.seconds(2)
    x = u.see("kit: CLEAR")
    facts["kit: CLEAR KIT ran"] = x["track 1"]["name"] != before["track 1"]["name"]
    facts["kit: CLEAR leaves none of ours"] = none_of_ours(x["track 1"]) and not (
        x["track 1"]["lamp name"] or x["track 1"]["VOICES aside"] or x["kit record"])
    facts["kit: control, track 2"] = none_of_ours(x["track 2"])
    facts["kit: the pattern's record stays"] = x["pattern record"] == before["pattern record"] == "05"
    save_load(u, facts, row)
    x = u.see("kit: CLEAR, SAVE, LOAD")
    facts["kit: SAVEd and LOADed, still none"] = none_of_ours(x["track 1"]) and not x["kit record"]


def part_sequence(u, facts, _row):
    before = u.see("sequence: set")
    u.let("+17 key20 wait10")
    x = u.see("sequence: CLEAR")
    facts["sequence: stock keeps the kit, ours stays with it"] = (x["track 1"], x["kit record"]) == (before["track 1"], before["kit record"])
    u.let("+17 key20 wait10")


def part_stored(u, facts, _row):
    """stock's own clears of a stored preset and a stored kit, over heap memory an older object with a record was in"""
    out = u.call(NP.HEAP_NEW, 12000)
    for what, n, fn, at, tag in (("preset", SOUND_N, CLEAR_PRESET, 28, MX.TAG), ("kit", KIT_N, CLEAR_KIT, 10416, NP.CHORUS)):
        got = {}
        for name, plant in (("control", False), ("after an older one", True)):
            heap = u.call(NP.HEAP_NEW, n)
            if plant:
                u.put(heap, tag, NP.VALUES["route"])
            u.call(HEAP_FREE, heap)
            u.m.write(out, b"\xEE" * 12000)
            u.call(fn, out)
            got[name] = u.m.read(out, 10752 if what == "kit" else 359)
        print(f"  stored {what}: link bytes", {k: v[at:at + 72].hex() for k, v in got.items()}, flush=True)
        facts[f"stored: a cleared {what} has no link to an older one's record"] = got["control"] == got["after an older one"]


# (the parts that SAVE first: their rows follow one another in stock's list of projects)
PARTS = {"sound": part_sound, "paste": part_paste, "pattern": part_pattern, "kit": part_kit, "sequence": part_sequence, "stored": part_stored}


def main():
    p = argparse.ArgumentParser()
    for name in ("build", "snapshot"):
        p.add_argument(f"--{name}", required=True)
    for name in ("layout", "out"):
        p.add_argument(f"--{name}", required=True, type=pathlib.Path)
    p.add_argument("--part", choices=[*PARTS, "all"], default="all")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    lay = json.loads(a.layout.read_text())
    u = Clears(a, lay.get("layout", lay), name=a.part)
    u.seconds(16)
    u.keys(NP.save_as(1) + " wait60 sec4 no no no")
    facts = {}
    for row, name in enumerate(PARTS if a.part == "all" else [a.part], 2):
        if row > 2:
            load(u, facts, 1)
        u.set_values()
        PARTS[name](u, facts, row)
    facts["no fault, no exception"] = not NP.E.faults(u.m) and not NP.SC.report.get("exceptions")
    (a.out / "clears.json").write_text(json.dumps({"facts": facts}, indent=1))
    for k, ok in facts.items():
        print("  ok   " if ok else "  FAIL ", k, flush=True)
    bad = [k for k, ok in facts.items() if not ok]
    print("clears:", f"FAIL {len(bad)} of {len(facts)}" if bad else f"PASS, {len(facts)} facts", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
