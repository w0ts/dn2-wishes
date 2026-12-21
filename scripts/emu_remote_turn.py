"""Remote knob turns through the test channel move the knob (2026-12-17; docs/guides/tools/remote-ui.md, "Turns").

The test channel's turns reach stock's knob step like the panel's own records (csrc/devtest/devtest.c play():
0x4011ff0c, the panel's encoder driver). Stock's knob step 0x4011364e keeps a REST per encoder (+16 of its 20 bytes;
scripts/emu_encoder_trace.py): +1 a knob tick up to 48; while it is above 24 a record is eaten (3 a count) instead of
moving the value. A remote turn after a pause is one or two short records, so it was eaten whole: `dn2ui turn B +5`
moved nothing on the DN2 while key presses worked (2026-11-14, 12-14, 12-15, 12-17). This step drives the turns the
way the tool does: dn2tools' own Keys and TestChannel (the same event encoding, the same ARM handshake), each request
a SysEx frame through the link's receive path (csrc/sampler/link.c smp_rx -> dt_rx), the UI task's dt_poll playing
the events, on the coupled emulator (the ColdFire alone) from the stock-booted ui1200M with the build installed.

    BUILDINFO must have TURN (the knob step's entry is dt_knob's). AMP's page by a remote press (the key path), knob A
    (ATK, record 62, unipolar: no notch) set mid-range, then each turn as dn2ui sends it, the knob left alone 2 s
    before (its rest full: checked at the knob step's entry, else the case is not the DN2's):
      turn A +5                   (one record)           ATK must move up
      turn A -5                   (one record, at once)  ATK must move down
      turn A +3                   (one record)           ATK must move up (the case the DN2 showed)
      turn A +5 --hand            (records of 4 and 1)   ATK must move up
      turn LEVEL +3, then -3      (one record each)      LEVEL's knob step (encoder 8 here) must move
    Every knob step is logged: its counts, the rest at its entry, the rest stock's step tested (0x40113656, after
    dt_knob), the rest after, the steps it moved. A record stock's step tested with the rest above 24 fails the step.
    The control, on any build: disarmed, 2 s, armed, the harness itself empties the rest at 0x40113656 and turns A +5:
    ATK must move (so a failure above is the rest's doing, not the page, the knob or the record).

Measured 2026-12-17 on main 8b33cd9e (before the fix): every turn reached the knob step with the rest at 48 and was
eaten; ATK never moved (the negative control of this step).

Usage (bench): python -u scripts/emu_remote_turn.py --build X.syx --stock-image STOCK.syx --snapshot ui1200M.snap
               [--json OUT]
Last line PASS or FAIL."""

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
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")

from dn2tools import protocol as P                                   # noqa: E402
from dn2tools.channel import TestChannel                             # noqa: E402
from dn2tools.keys import Keys                                       # noqa: E402
from dn2tools.unit import Unit                                       # noqa: E402

SCRATCH, FRAMES = L1.SCRATCH, L1.FRAMES
SOURCE_USB = 2                                  # smp_rx's source argument (emu_live_ctl12.py)
HZ = 1500                                       # audio frames a second: the coupled emulator's periods
KNOB_STEP = 0x4011364E                          # stock's knob step (state, encoder, counts, table, pushed)
KNOB_GO = 0x40113656                            # its third instruction: where stock's step goes on (glass.S dt_knob_stock)
RECORDS = 0x401F83A4                            # stock's parameter records, 60 bytes each (emu_modulation.py)
KIT = 0x800052A0
ATK = 62                                        # AMP's attack (record 62), knob A on AMP's page
REST_GUARD = 24                                 # the knob step eats a record while its rest is above this


class EmuUnit(Unit):
    """the unit as dn2tools sees it, on the coupled emulator: every request a SysEx frame through smp_rx, the reply
    taken at stock's SysEx sender; `wait` runs the emulator that long in audio frames"""

    def __init__(self, rig):
        self.r = rig
        self.seq = 0

    def _note(self, on, ch, note, vel):
        raise NotImplementedError

    def _cc(self, ch, cc, value):
        raise NotImplementedError

    def _exchange(self, cmd: int, payload: bytes):
        c, r = self.r.c, self.r
        self.seq = (self.seq + 1) & 0xFFFF
        msg = P.encode(self.seq, cmd, payload)
        c.poke(SCRATCH, msg)
        r.sent.clear()
        c.call(r.lay["smp_rx"], SCRATCH, len(msg), SOURCE_USB)
        for sx in r.sent:
            rep = P.decode(bytes(sx) if bytes(sx)[:1] == b"\xF0" else b"\xF0" + bytes(sx))
            if rep is not None and rep.cmd == cmd | 0x80 and rep.seq == self.seq:
                return rep
        return None

    def wait(self, seconds: float) -> None:
        self.r.c.periods(max(1, round(seconds * HZ)))

    def clock(self) -> float:
        return self.r.c.long(FRAMES) / HZ


def slot_of(c, rid: int) -> int:
    return struct.unpack(">15i", c.read(RECORDS + 60 * rid, 60))[1]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    c = r.c
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    snd = c.long(KIT) + 52                      # track 1's sound (the UI's track in this snapshot)
    slot = slot_of(c, ATK)

    def word(s):
        return struct.unpack(">H", c.read(snd + 20 + 2 * s, 2))[0]

    steps: list[dict] = []
    pending: list[dict] = []
    ctl = {"empty": 0}                          # the causal control: the harness empties the rest itself

    def on_entry(uc, ad, sz, us):               # the knob step's entry (a jmp to dt_knob on a build with the fix)
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        obj, enc, n = struct.unpack(">2Ii", bytes(uc.mem_read(sp + 4, 12)))
        st = obj + 32 + 20 * enc if enc <= 9 else obj + 232
        e = {"enc": enc, "counts": n, "state": st, "frame": c.long(FRAMES),
             "rest_entry": struct.unpack(">i", bytes(uc.mem_read(st + 16, 4)))[0]}
        steps.append(e)
        pending.append(e)

    def on_go(uc, ad, sz, us):                  # stock's step goes on (0x40113656): the rest it is about to test
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        ret, obj, enc = struct.unpack(">3I", bytes(uc.mem_read(sp + 48, 12)))
        st = obj + 32 + 20 * enc if enc <= 9 else obj + 232
        if ctl["empty"]:
            uc.mem_write(st + 16, bytes(4))
        e = next((x for x in reversed(pending) if x["state"] == st and "rest_seen" not in x), None)
        if e is not None:
            e["rest_seen"] = struct.unpack(">i", bytes(uc.mem_read(st + 16, 4)))[0]
            e["ret"] = ret
            watch(ret)

    def on_ret(uc, ad, sz, us):                 # back from stock's step: the steps it moved (%d0)
        for e in [x for x in pending if x.get("ret") == ad]:
            e["moved"] = uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFFFFFF
            e["rest_out"] = struct.unpack(">i", bytes(uc.mem_read(e["state"] + 16, 4)))[0]
            pending.remove(e)
    rets: set[int] = set()

    def watch(ret):
        if ret not in rets:
            rets.add(ret)
            c.uc.hook_add(UC_HOOK_CODE, on_ret, begin=ret, end=ret)
            c.machine.flush()                   # (a code hook sees only blocks translated after it)
    c.uc.hook_add(UC_HOOK_CODE, on_entry, begin=KNOB_STEP, end=KNOB_STEP)
    c.uc.hook_add(UC_HOOK_CODE, on_go, begin=KNOB_GO, end=KNOB_GO)
    c.machine.flush()

    unit = EmuUnit(r)
    ch = TestChannel(unit)
    keys = Keys(ch, log=None, gap_s=0.0, warn=lambda w: print(f"  (tool) {w}", flush=True))
    fails: list[str] = []
    rows: list[dict] = []
    info = ch.info()
    print(f"  BUILDINFO: {info.label}, caps {info.caps:#06x}, TURN {info.has('TURN')}", flush=True)
    if not info.has("TURN"):
        fails.append("BUILDINFO has no TURN: the knob step's entry is not the test channel's (dt_knob)")
    print(f"  armed: {keys.arm()}", flush=True)
    keys.press("AMP")                           # the key path (the control: ATK below moves only on AMP's page)
    unit.wait(0.5)
    c.poke(snd + 20 + 2 * slot, struct.pack(">H", 0x4000))   # ATK mid-range: room both ways

    def turn(label: str, enc: str, d: int, rest_s: float, hand: bool = False, want: int | None = None,
             after_pause: bool = True):
        if rest_s:
            unit.wait(rest_s)
            if not ch.arm_status().armed:
                keys.arm()
        n0 = len(steps)
        v0 = word(slot)
        keys.turn(enc, d, hand=hand)
        unit.wait(0.5)
        v1 = word(slot)
        encs = (8, 9) if enc == "LEVEL" else ("ABCDEFGH".index(enc),)
        mine = [e for e in steps[n0:] if e["enc"] in encs]
        eaten = [e for e in mine if e.get("rest_seen", 99) > REST_GUARD]
        moved = sum((x if x < 0x80000000 else x - 0x100000000) for x in (e.get("moved", 0) for e in mine))
        rows.append({"turn": label, "value_before": v0, "value_after": v1, "moved": moved, "steps": mine})
        print(f"  {label}: ATK {v0:#06x} -> {v1:#06x}, steps moved {moved}; records "
              + ", ".join(f"enc {e['enc']} {e['counts']:+d} rest {e['rest_entry']}/{e.get('rest_seen')}->"
                          f"{e.get('rest_out')}" for e in mine), flush=True)
        if not mine:
            fails.append(f"{label}: no knob step ran for the turn (the events never reached stock's knob)")
            return
        if after_pause and mine[0]["rest_entry"] <= REST_GUARD:
            fails.append(f"{label}: the knob was not at rest before the turn (rest {mine[0]['rest_entry']}): "
                         "the case is not the one the DN2 showed")
        if eaten:
            fails.append(f"{label}: {len(eaten)} of {len(mine)} records eaten by stock's knob rest "
                         f"(rest {[e.get('rest_seen') for e in eaten]} when stock's step tested it, above {REST_GUARD})")
        if moved == 0:
            fails.append(f"{label}: stock's knob step moved nothing")
        if want is not None and (v1 - v0) * want <= 0:
            fails.append(f"{label}: ATK did not move {'up' if want > 0 else 'down'} ({v0:#06x} -> {v1:#06x})")

    turn("pause 2 s, turn A +5", "A", +5, 2.0, want=+1)
    turn("turn A -5 at once", "A", -5, 0.0, want=-1, after_pause=False)
    turn("pause 2 s, turn A +3", "A", +3, 2.0, want=+1)
    turn("pause 2 s, turn A +5 --hand", "A", +5, 2.0, hand=True, want=+1)
    turn("pause 2 s, turn LEVEL +3", "LEVEL", +3, 2.0)
    turn("turn LEVEL -3 at once", "LEVEL", -3, 0.0, after_pause=False)
    keys.disarm()                               # disarmed: the panel's (and so any) turn keeps stock's guard
    unit.wait(2.0)
    n0 = len(steps)
    ctl["empty"] = 1                            # the causal control, on any build: the rest emptied, the same turn moves
    keys.arm()
    v0 = word(slot)
    keys.turn("A", +5)
    unit.wait(0.5)
    ctl["empty"] = 0
    v1 = word(slot)
    ok_ctl = v1 > v0
    print(f"  control, the rest emptied by the harness: turn A +5: ATK {v0:#06x} -> {v1:#06x}", flush=True)
    rows.append({"turn": "control: the rest emptied by the harness, turn A +5", "value_before": v0, "value_after": v1,
                 "steps": steps[n0:]})
    if not ok_ctl:
        fails.append("control: with the rest emptied by the harness the turn did not move ATK either: the page, "
                     "the knob or the record is not the one this step expects (not the rest's doing)")
    counters = ch.counters()
    print(f"  counters: {counters}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"rows": rows, "fails": fails, "buildinfo": str(info),
                                                    "counters": str(counters)}, indent=1, default=str))
    for f in fails:
        print("FAIL", f)
    print("PASS" if not fails else "FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
