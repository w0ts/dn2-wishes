"""A NEW project starts empty: what Wishes keeps beside stock's project (docs/design/system/wishes-record.md) after stock's
LOAD PROJECT > CREATE NEW, with stock's own tasks and the whole UI pass running.

    DT2_SECTIONS=../sec112 DNFW_EMU_FLAGS='{"weakptr": false}' \\
        python -u scripts/emu_newproject.py --build BDIR --snapshot ui1200M.snap --layout SYMS.json --out DIR

The machine is emu_slotchk.py's (stock booted, the build installed, an empty +Drive); every menu step goes through the
panel. The project gets, on track 1: a route of LFO1 in the sound's record, ENV2, an insert, a tuning, a PERFORM macro and a
value in the kit's record. Looked at: what the pages read, and what is played (the frame's parameter path, emu_matrix.py's
recipe: the routed slot over 90 frames, the macro's slot).

  control   the untouched project SAVEd into slots 2 and 3; the values set in 3; LOAD of 2: none of them is there
  NEW       the values set again; CREATE NEW: right after, 5 s later, after SAVE PROJECT AS into an empty slot, after a
            LOAD of that slot
  power     the +Drive and stock's working image as they were 5 s after that NEW, in a machine just booted: stock's power-on
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

import emu_erase as E
import emu_matrix as MX
import emu_modulation as MO
import emu_slotchk as SC

SLOT_HEADER, WORK_IMAGE, IMAGE_BYTES = 0x405CE898, 0x405CE96C, 12_890_116
POWER_ON, HEAP_NEW, RESULT = 0x400BB3C0, 0x40120544, 0x4009EA2C
SETTINGS, CHORUS = 0x42432A61, 0x0101                          # the live project's settings (their record: the firmware's stamp)
ROUTED, MACRO, BASE = 41, 60, 0x3000                            # the slots the route and the macro move; their rest value
VALUES = {"route": bytes([0, ROUTED, 0x60, 0x00]), "ENV2": bytes([10, 20, 30, 40, 50, 0, 1, 0])}
PERFORM_OFF = "0000000000000000000000ff0000ff0000ff0000ff0000ff"    # the first macro: no name, no target
INSERT = bytes([1, 100, 64, 64, 64, 64, 64, 64])
SECOND = 30_000_000                                             # instructions run for one second of the counters


class Unit:
    """the running firmware, its panel, and calls made in the paused machine"""

    def __init__(self, a, lay, disk=None, name="unit"):
        from emulib.panel import Panel
        self.lay, self.out, self.name = lay, a.out, name
        self.m, self.state = E.harness(a, disk or E.Disk(SC.DEVICE))         # (state["disk"]: the +Drive)
        SC.watch_exceptions(self.m)
        self.panel = Panel(self.m, png_dir=a.out / "png")
        self.panel.tick_clock(MO.FRAMES)
        self.results, self.proofs, self.marks = [], [], {}
        self.hook_results()
        self.panel.settle(20_000_000)
        self.buf = self.call(HEAP_NEW, 1024)
        frac = self.call(HEAP_NEW, 64)
        self.m.write(frac, MO.SET_FRAC)
        self.m.flush()
        self.frac = frac

    def hook_results(self):
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K
        self.m.uc.hook_add(UC_HOOK_CODE, lambda uc, *_: self.results.append(uc.reg_read(K.UC_M68K_REG_D2)),
                           begin=RESULT, end=RESULT)

    def call(self, fn, *args):
        return E.guest_call(self.m, self.lay.get(fn, fn), *args, limit=2_000_000_000)

    def i32(self, name):
        return struct.unpack(">i", self.m.read(self.lay[name], 4))[0]

    # -- values ------------------------------------------------------------------------------------------------------------
    def sound(self, t=0):
        return self.m.long(MO.KIT) + 52 + 1163 * t

    def put(self, at, tag, data):
        self.m.write(self.buf, data)
        r = self.call("wish_put", at, tag, self.buf, len(data))
        if r:
            raise RuntimeError(f"wish_put {tag:#x}: {r:#x}")

    def get(self, at, tag):
        n = self.call("wish_get", at, tag, self.buf, 256)
        return self.m.read(self.buf, n).hex() if 0 < n < 256 else ""

    def set_values(self):
        s = self.sound()
        self.put(s, MX.TAG, VALUES["route"])
        self.put(s, MX.ENV_TAG, VALUES["ENV2"])
        self.put(self.m.long(MO.KIT), CHORUS, b"\x07")
        self.m.write(self.buf, INSERT)
        self.call("ins_set_record", 0, 0, self.buf)
        self.m.write(self.lay["ins_edits"], struct.pack(">i", self.i32("ins_edits") + 1))
        self.call("tn_set", 3, 2, 0xFFFF)
        self.call("pf_set", 0, 127, 0, 0, MACRO, 40)

    # -- what is there -----------------------------------------------------------------------------------------------------
    def shown(self):
        s, kit = self.sound(), self.m.long(MO.KIT)
        return {"routes": self.get(s, MX.TAG), "ENV2": self.get(s, MX.ENV_TAG), "kit record": self.get(kit, CHORUS),
                "LFO1-3": self.get(s, MX.LFO_TAG), "DEP": self.m.read(s + 20 + 2 * MO.slot(1, "DEP"), 2).hex(),
                "insert": self.m.read(self.lay["ins_sel"], 1)[0], "tuning": (self.i32("tn_cur"), self.i32("tn_root")),
                "PERFORM": self.m.read(self.lay["pf"], 24).hex()}

    def played(self, frames=90):
        """voice 1 plays track 1's sound, its LFO1 runs with no DEST of stock's -> what the frame's path makes of the slots"""
        m, g = self.m, lambda *a: self.call(*a)
        kept = [(at, m.read(at, n)) for at, n in ((MO.SRC, 4096), (MO.OUT, 4096), (MO.STATE, 8192), (MX.VSOUND, 64), (MO.OWNER, 64))]
        m.write(MX.VSOUND, struct.pack(">I", self.sound()))
        m.write(MO.OWNER, struct.pack(">16I", *range(16)))      # (voice -> track)
        for slot in (ROUTED, MACRO):
            MX.set_cell(m, 0, slot, BASE)
        MX.set_lfo(m, 0, 1, 2, 8, 0, MX.ATT_FULL)
        g(self.frac)
        heard = {ROUTED: [], MACRO: []}
        for _ in range(frames):
            g(MO.SMOOTHER, MO.SRC)
            g("smp_mod_apply", MO.OUT)
            g("mod_eval", MO.OUT, m.long(MO.RATE), 1, 1, self.buf, self.buf + 256, 0)
            for slot, v in heard.items():
                v.append(MO.u16(m, MO.OUT + 2 * MO.idx(0, slot)))
        for at, data in kept:
            m.write(at, data)
        return {"the route moves its slot by": max(heard[ROUTED]) - min(heard[ROUTED]), "the macro's slot": heard[MACRO][-1] - BASE}

    def look(self, name):
        png = self.panel.screen(f"{self.name}_{name}".replace(" ", "_"))
        x = {**self.shown(), **self.played(), "slot": self.m.read(SLOT_HEADER + 1, 1)[0], "entries": self.i32("wish_n"), "stamp": bool(self.call("wish_find", SETTINGS)),
             "NEW, LOAD": (self.i32("smp_pj_news"), self.i32("smp_pj_loads")), "results": list(self.results),
             "owners": (self.i32("tn_owner"), self.i32("pf_owner"), self.i32("ins_st_booted"), self.i32("smp_booted")),
             "exceptions": len(SC.report.get("exceptions", [])), "faults": len(E.faults(self.m)), "png": pathlib.Path(png).name}
        print(f"  {name}:", json.dumps(x), flush=True)
        return x

    # -- the panel -----------------------------------------------------------------------------------------------------------
    def keys(self, words, label=""):
        from emulib.panel import DOWN, LEFT, NO, RIGHT, UP, YES
        named = {"down": DOWN, "up": UP, "yes": YES, "no": NO, "left": LEFT, "right": RIGHT}
        for k, w in enumerate(words.split()):
            if w.startswith("sec"):
                self.seconds(int(w[3:]))
            elif w == "set":
                self.set_values()
            elif w.startswith("wait"):
                self.panel.settle(int(w[4:]) * 1_000_000)
            elif w.startswith("key"):
                code = int(w[3:]) - 1
                self.panel.tap((code // 8, code % 8), after=20_000_000)
            else:
                self.panel.tap(named[w], after=12_000_000)
            if label:
                self.panel.screen(f"{self.name}_{label}_{k:02d}_{w}")

    # -- SAVE and LOAD, each proven by what it did (2026-12-18: a menu that opened elsewhere ran neither, and the facts after
    #    them passed all the same) ---------------------------------------------------------------------------------------------
    def save(self, row, after=" wait60 sec4", label=""):
        """SAVE PROJECT AS row ROW. Track 1's sound gets a name no other SAVE has: it must be in the sectors written"""
        mark = b"SAVE %d ROW %d" % (len(self.proofs), row)
        self.m.write(self.sound() + 4, mark.ljust(16, b"\0"))
        before = dict(self.state["disk"].s)
        self.keys(save_as(row) + after, label)
        now = self.state["disk"].s
        new = sorted(k for k, v in now.items() if before.get(k) != v)
        data = b"".join((b"" if k - 1 in now else b"|") + now[k] for k in new)
        self.marks[row] = mark
        self.prove(f"SAVE as row {row}", mark in data, f"{len(new)} sectors changed on the +Drive, the name {mark.decode()} in them: {mark in data}")

    def load(self, row, press, label=""):
        """LOAD row ROW, PRESS(keys) what follows: our count of LOADs is one up, the slot in use is ROW's, and the name is the
        one it was saved under (another is written over the live one first)"""
        ran = self.i32("smp_pj_loads")
        self.m.write(self.sound() + 4, b"NOT LOADED".ljust(16, b"\0"))
        choose, yes = load_row(row).rsplit(" ", 1)
        self.keys(choose, label)
        press(yes)
        loads, slot, name = self.i32("smp_pj_loads") - ran, self.m.read(SLOT_HEADER + 1, 1)[0], self.m.read(self.sound() + 4, 16).split(b"\0")[0]
        self.prove(f"LOAD of row {row}", (loads, slot, name) == (1, row, self.marks.get(row)),
                   f"{loads} LOAD ran, slot {slot} in use, the name {name.decode('latin1')}")

    def prove(self, what, ok, how):
        self.proofs.append((what, ok))
        print(f"  proof {'ok  ' if ok else 'FAIL'} {what}: {how}", flush=True)

    def seconds(self, n):
        """N seconds: the UI and every task running; the audio interrupt's two counters moved by hand, each pass's share
        after it (no audio interrupt runs here)"""
        for _ in range(10 * n):
            self.panel.settle(SECOND // 10)
            self.panel.skip_frames(150)
            self.m.write(self.lay["smp_periods"], struct.pack(">i", self.i32("smp_periods") + 150))


def explore(a, lay):
    """the menus, a screenshot a key (by hand: --explore)"""
    u = Unit(a, lay, name="x")
    u.look("start")
    for n, words in enumerate(a.explore.split("/")):
        u.keys(words, f"{n}")
        u.look(f"after {n}")


# the menu and the list open where they were left: up to the top first
PROJECT_MENU = "no no no key8 up up up up yes up up "
LIST = "wait10 " + "up " * 12              # (the cursor opens on the project in use: the top from any row the checks save)


def load_row(n):
    return PROJECT_MENU + "yes " + LIST + "down " * n + "yes"


def save_as(n):
    return PROJECT_MENU + "down yes " + LIST + "down " * n + "yes wait20 yes"


def power_on(a, lay, disk, header, image):
    """a machine just booted with this +Drive; stock's power-on finds HEADER and IMAGE as its power-fail write left them"""
    u = Unit(a, lay, disk=disk, name="on")
    u.m.write(SLOT_HEADER, header)
    u.m.write(WORK_IMAGE, image)
    u.call(POWER_ON, 0)
    u.seconds(20)
    return u


def empty(x, plain):
    """nothing of SET's values left, shown or played; the LFOs' first routes PLAIN's (a sound as stock starts it)"""
    return (not (x["routes"] or x["ENV2"] or x["kit record"] or x["insert"]) and x["tuning"] == (0, 0)
            and x["PERFORM"] == PERFORM_OFF and x["the route moves its slot by"] == x["the macro's slot"] == 0
            and x["LFO1-3"] == plain)


def run(a, lay):
    u = Unit(a, lay)
    u.seconds(16)
    facts, seen = {}, {}

    def look(name, v=u):
        seen[name] = v.look(name)
        return seen[name]

    def new(name):
        u.keys(load_row(3), name)                               # (001, 002, 003, CREATE NEW)
        had = u.i32("smp_pj_news")
        for _ in range(60):
            if u.i32("smp_pj_news") > had or u.results:
                break
            u.panel.settle(5_000_000)
        u.keys("wait10")

    plain = look("untouched")["LFO1-3"]
    u.save(1, label="save2")
    u.save(2, label="save3")                # (the tuning's and PERFORM's edits go into 003's records)
    u.keys("no no no set sec4")
    x = look("set, in 003")
    facts["the values are there, shown and played"] = (
        x["routes"] == VALUES["route"].hex() and x["ENV2"] == VALUES["ENV2"].hex() and x["kit record"] == "07" and x["insert"] == INSERT[0]
        and x["tuning"] == (3, 2) and x["PERFORM"] != PERFORM_OFF and x["the route moves its slot by"] > 0x1000 and x["slot"] == 2)
    u.load(1, lambda yes: u.keys(yes + " wait120 sec5"), "load2")
    x = look("LOAD 002 (control)")
    facts["control: LOAD of the untouched project leaves none of them"] = empty(x, plain) and x["slot"] == 1 and x["NEW, LOAD"][1] == 1
    u.keys("no no no set sec4")
    seen["set again"] = u.look("set again")
    new("new")
    x = look("NEW, right after")
    facts["CREATE NEW ran, once, SUCCESS"] = x["NEW, LOAD"][0] == 1 and x["slot"] == 255 and not any(x["results"])
    u.seconds(5)
    x = look("NEW, 5 s after")
    fresh = "7ffe4000" * 3                                      # (DEP 0 as stock starts a sound, converted: csrc/matrix/atten.c)
    facts["NEW: none of the old project's values 5 s later, the first routes' depths as stock starts a sound"] = empty(x, fresh)
    facts["NEW: no record there but the playing kit's 16 sounds' and the settings' own stamp"] = x["entries"] - x["stamp"] == 16
    disk = u.state["disk"].copy()
    header, image = bytes(u.m.read(SLOT_HEADER, WORK_IMAGE - SLOT_HEADER)), bytes(u.m.read(WORK_IMAGE, IMAGE_BYTES))
    u.save(3, label="save4")
    facts["SAVEd into an empty slot: the same"] = empty(look("NEW, SAVE AS 004"), fresh)
    u.load(1, lambda yes: u.keys(yes + " wait120 sec5"), "load2b")
    u.load(3, lambda yes: u.keys(yes + " wait120 sec5"), "load4")
    x = look("LOAD 004, the NEW project as saved")
    facts["and LOADed again from it"] = empty(x, fresh) and x["slot"] == 3
    x = look("power-off 5 s after NEW, no SAVE", power_on(a, lay, disk, header, image))
    facts["a power-off without a SAVE: the same"] = empty(x, fresh) and x["owners"][3] == 2
    facts["every SAVE is in the +Drive's bytes, every LOAD opened its project"] = len(u.proofs) == 6 and all(ok for _, ok in u.proofs)
    facts["no fault, no exception"] = not x["faults"] and not x["exceptions"] and not seen["LOAD 004, the NEW project as saved"]["faults"]
    (a.out / "newproject.json").write_text(json.dumps({"facts": facts, "seen": seen}, indent=1))
    bad = [k for k, v in facts.items() if not v]
    print("new project:", "FAIL " + "; ".join(bad) if bad else f"PASS, {len(facts)} facts", flush=True)
    return 1 if bad else 0


def main():
    p = argparse.ArgumentParser()
    for name in ("build", "snapshot"):
        p.add_argument(f"--{name}", required=True)
    for name in ("layout", "out"):
        p.add_argument(f"--{name}", required=True, type=pathlib.Path)
    p.add_argument("--explore")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    lay = json.loads(a.layout.read_text())
    lay = lay.get("layout", lay)
    if a.explore:
        return explore(a, lay)
    return run(a, lay)


if __name__ == "__main__":
    raise SystemExit(main())
