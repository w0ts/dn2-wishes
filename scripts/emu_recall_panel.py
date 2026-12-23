"""The question before a recall that is not supported (csrc/recall/ask.c), with stock's own tasks running: the window on the
screen, the panel's YES and NO, the host's cancel, and the load after YES in stock's message task.

    python -u scripts/emu_recall_panel.py --build BDIR --snapshot ui1200M.snap --layout SYMS.json --get get.bin --out DIR

The machine is emu_slotchk.py's (stock booted, an empty +Drive). The host's messages go through stock's parser as a call in the
paused machine; everything after that is the running firmware's own. get.bin: case `get` of emu_recall.py.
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
import emu_recall as ER
import emu_recall_ask as EA
import emu_slotchk as SC

PROJECT_ID, SLOT, FRAMES = 0x41219978, 0x405CE899, 0x4058F8D4
BOOT_FRAMES, TS_LOADED = 15_000, 3                              # csrc/recall/set.c
POWER_ON = ("ins_st_booted", "tn_owner", "pf_owner", "smp_booted")   # what set.c's booted() waits for
CALL = 2_000_000_000                                            # a whole image packed, unpacked or loaded in one call


class Unit:
    def __init__(self, a, lay):
        from emulib.panel import Panel
        from unicorn import UC_HOOK_CODE
        self.lay = lay
        self.m, _ = E.harness(a, E.Disk(SC.DEVICE))
        SC.watch_exceptions(self.m)
        self.states = []                                        # what the DN2 pushes to the host; no host takes it here, so
        self.m.uc.hook_add(UC_HOOK_CODE, self.on_send, begin=ER.SEND, end=ER.SEND)
        self.m.write(ER.SEND, bytes.fromhex("70014e75"))        # .. the sender answers at once: moveq #1,%d0 ; rts
        self.m.flush()
        self.panel = Panel(self.m, png_dir=a.out / "png")
        self.panel.settle(20_000_000)
        self.rx = self.call(ER.OB_BASE) + 4 + 66632
        self.session = self.call(ER.SESSION)
        self.buf = self.call(ER.HEAP_NEW, 0x4000 + 64)

    def on_send(self, uc, *_):
        from unicorn import m68k_const as K
        a = struct.unpack(">6I", bytes(uc.mem_read(uc.reg_read(K.UC_M68K_REG_A7) + 4, 24)))
        if (a[1] & 0xFF, a[2] & 0xFF) == (0x30, 0x2B):
            self.states.append(bytes(uc.mem_read(a[4], a[5]))[-1])

    def until(self, done, ran):
        for _ in range(60):
            if done():
                break
            ran += self.panel.settle(20_000_000)
        return ran

    def call(self, fn, *args):
        return E.guest_call(self.m, fn, *args, limit=CALL)

    def i32(self, name):
        return struct.unpack(">i", self.m.read(self.lay[name], 4))[0]

    def send(self, kind, cc, payload=b""):
        """one message of the host's, in the pieces Overbridge sends"""
        body, flag = (ER.lz4_stored(payload), 0x80000000) if len(payload) > 255 else (payload, 0)
        for at in range(0, max(len(body), 1), 0x4000):
            part = body[at:at + 0x4000]
            self.m.write(self.buf, struct.pack(">BBIIIBBHIHH2x", 0xE0, 2, 1, 0, at, kind, cc, 0, len(body) | flag, len(part),
                                               sum(body) & 0xFFFF) + part)
            self.call(ER.OB_PARSE, self.rx, self.buf, 28 + len(part))

    def now(self):
        line = self.m.read(self.lay["trc_q_line"], 23).split(b"\0")[0].decode("latin-1")
        return {"window": SC.QUESTION_CLASS in SC.views(self.m), "line": line, "question": self.i32("trc_q_last"), "state": self.i32("trc_q_state"),
                "session": self.m.read(self.session + 28, 1)[0], "states": list(self.states), "id": self.m.read(PROJECT_ID, 4).hex(), "loads": self.i32("trc_loads"),
                "recall": self.i32("trc_state"), "faults": len(E.faults(self.m)),
                "power-on": {k: self.i32(k) for k in POWER_ON}, "frames": struct.unpack(">I", self.m.read(FRAMES, 4))[0]}


def song(path):
    from dnfw.recall import trailer as T
    frame, rest = T.split(path.read_bytes())
    return EA.song(frame, rest, ER.lz4_unpack(frame), (9, "2.1", "Other"))


def run(a, lay):
    from emulib.panel import NO, YES
    other = song(a.get)
    u = Unit(a, lay)
    facts, seen = {}, {"start": u.now()}

    def ask(name):
        u.send(0x50, 0, bytes([EA.DATA]) + bytes(4))
        u.send(0x10, 0x1D, other)
        u.panel.settle(12_000_000)
        seen[name] = {**u.now(), "png": str(u.panel.screen(name.replace(" ", "_")))}
        print(" ", name, seen[name], flush=True)
        return seen[name]

    def after(name, ran):
        seen[name] = {**u.now(), "ran": ran, "png": str(u.panel.screen(name.replace(" ", "_")))}
        print(" ", name, seen[name], flush=True)
        return seen[name]

    mine = seen["start"]["id"]
    x = ask("asked")
    facts["the window is on the screen, nothing is loaded, the host's session waits"] = (
        x["window"] and x["line"] == "MADE WITH OTHER 2.1" and x["question"] == EA.WAITS and x["session"] == EA.DATA and x["id"] == mine)
    x = after("asked, much later", u.panel.settle(200_000_000))
    facts["it stays"] = x["window"] and x["question"] == EA.WAITS and x["id"] == mine
    x = after("NO", u.panel.tap(NO, after=12_000_000))
    facts["the panel's NO: the window goes, nothing is loaded, the session is over"] = (
        not x["window"] and x["question"] == EA.NO and x["session"] == 1 and x["states"] == [11, 3, 1]
        and x["id"] == mine and x["state"] == 0)

    ask("asked again")
    u.send(0x50, 0, bytes([EA.CANCEL]) + bytes(4))
    x = after("the host cancels", u.panel.settle(12_000_000))
    facts["the host cancels: the window goes by itself, nothing is loaded"] = (
        not x["window"] and x["question"] == EA.CLOSED and x["id"] == mine and x["state"] == 0)

    ask("asked a third time")
    ran = u.until(lambda: u.i32("trc_loads") and not u.i32("trc_q_state"), u.panel.tap(YES, after=12_000_000))
    x = after("YES, loaded", ran)
    facts["our values wait for the power-on work of their own polls, 10 s at most"] = x["recall"] == TS_LOADED and x["power-on"]["smp_booted"] != 2
    # No audio and no DSP run in this machine: the sample loader never gets its answer and the frame counter stands still.
    # So the 10 s pass here, by hand; on the DN2 they pass by themselves (and only when the loader is stuck).
    u.m.write(FRAMES, struct.pack(">I", x["frames"] + BOOT_FRAMES + 1))
    x = after("YES", u.until(lambda: not u.i32("trc_state"), 0))
    facts["the panel's YES: stock's message task loads the kept song, state 2, the window is gone"] = (
        not x["window"] and x["question"] == EA.YES and x["session"] == 2 and x["states"][-2:] == [11, 2] and x["id"] != mine and x["loads"] == 1 and x["recall"] == 0
        and u.m.read(SLOT, 1) == b"\xff")
    facts["no fault, no exception"] = x["faults"] == seen["start"]["faults"] and not SC.report.get("exceptions")
    return {"facts": facts, "notes": seen}


def main():
    p = argparse.ArgumentParser()
    for name in ("build", "snapshot"):
        p.add_argument(f"--{name}", required=True)
    for name in ("layout", "get", "out"):
        p.add_argument(f"--{name}", required=True, type=pathlib.Path)
    a = p.parse_args()
    lay = json.loads(a.layout.read_text())
    got = run(a, lay.get("layout", lay))
    (a.out / "panel.json").write_text(json.dumps(got, indent=1, default=str))
    bad = [k for k, v in got["facts"].items() if not v]
    print("recall panel:", "FAIL " + "; ".join(bad) if bad else f"PASS, {len(got['facts'])} facts")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
