"""riftvel: a knob on FM TONE's record 235 (frame slot 62) reaches the DSP whatever the note's velocity (2026-12-19).

Found on the DN2: FASCIA swelled instead of striking, its Q_ATK was the note's velocity (10, 64, 110, 127 played: 10, 64, 110,
127 read) with ATK at 0. csrc/slides/slide.c writes the velocity into that slot of our own machines' voices, and its type test
had grown over RIFT's types and the wide ones, whose knobs may ride the record (FASCIA ATK, ORGAN BLOM, SILT SHAPE, LIGATURE
S11B, JUNCTION RAIL).

On the coupled harness (the ColdFire alone: the build's UI, stock's MIDI note on and allocator, the audio ISR), RIFT's ten
class 3 descriptions put in as csrc/sampler/lamps.c takes them. On track 3 each machine is picked through MACHINE SEL's commit,
the sound's three LFO DESTs set to none, and a note struck by MIDI at velocities 10, 64 and 127. In the frame as sent:
 default  every knob's word is the sound's, at every velocity (but a slot the sound's own velocity modulation moves:
          those are the slots that differ on stock WAVETONE with the same sound, and 62..64 must not be among them)
 lock     a p-lock's value on slots 62..64 (its cells as the lock applier leaves them) is the word sent
 slide    a slide on slot 62 (sl_v, as trigger() leaves it) moves the word up, and it ends on the target
Control: DRUM (type 56, ours) gets the velocity in slot 62, as its voice host reads it there. Last line PASS or FAIL.

Usage (bench, the build's own snapshot):
  python -u scripts/emu_rift_vel.py --build X.syx --stock 1.12.syx --snapshot S [--layout waverider_code.json] [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
Coupled = importlib.import_module("emu_coupled").Coupled
SN = importlib.import_module("emu_coupled_stocknote")
MO = importlib.import_module("emu_modulation")            # the voice rows' cells: SRC, STATE, OUT, idx
RW = importlib.import_module("emu_pararow")               # its cells / restore, the frame's geometry, struct slide
SM = importlib.import_module("dnfw.sampler.machines")     # MIRROR: sl_v lives there
RB = importlib.import_module("dnfw.rift.bench")
RD = importlib.import_module("dnfw.rift.desc")
FM = importlib.import_module("dnfw.rift.fascia.machines")
LDS = importlib.import_module("dnfw.waverider.lampdesc")

NOTE_ON, NOTE_OFF, SRC_MIDI, NONE = 0x40121DB2, 0x40121B0A, 2, 0xFFFFFFFF    # (emu_coupled_velsrc.py)
VELOCITY = 0x8000DD40
TRACK, NOTE, VELS = 2, 60, (10, 64, 127)
WAVETONE, DRUM, VEL_SLOT = 1, 56, 62
LFO_DESTS, VALUES = (4, 12, 20), 0x14
LOCK = {62: 0x1300, 63: 0x2600, 64: 0x3900}               # no velocity of VELS << 8
TOP = 0x7F00
SLIDE_UNITS, SLIDE_FRAMES = 6, 120                       # a quarter step: about 70 frames at 120 BPM; the frames watched


class Bench:
    def __init__(self, a):
        self.c = c = Coupled(a.build, a.snapshot, a.stock, verbose=False, dsp=False)
        c.watchdog()
        SN.install_smoother_model(c)
        spec = json.loads(pathlib.Path(a.layout).read_text())
        self.lay = {**spec.get("c_text_symbols", {}), **spec["layout"]}
        c.periods(8)
        packed = [LDS.pack_machine3(RD.machine3(RD.describe(e))) for e in RD.ENGINES]
        c.poke(self.lay["smp_lamps_d3pool"], b"".join(packed))
        c.poke(self.lay["smp_lamps_d3at"], b"".join(struct.pack(">H", sum(map(len, packed[:k]))) for k in range(len(packed))))
        c.poke(self.lay["smp_lamps_ndesc3"], struct.pack(">I", len(packed)))
        c.call(self.lay["mg_ready"])
        self.owner = c.call(SN.OWNER_FN)[0]
        self.snd = c.long(SN.KIT) + 52 + SN.STRIDE * TRACK

    def pick(self, ty: int) -> int:
        c = self.c
        c.call(self.lay["smp_machine_commit"], self.owner + 0xF4, TRACK, ty, 1, 1)
        for s in LFO_DESTS:
            c.poke(self.snd + VALUES + 2 * s, b"\0\0")
        c.periods(6)
        return c.read(self.snd + SN.SOUND_TYPE, 1)[0]

    def sound(self, slot: int) -> int:
        return struct.unpack(">H", self.c.read(self.snd + VALUES + 2 * slot, 2))[0]

    def sent(self, v: int, slot: int) -> int:
        return struct.unpack_from(">H", self.c.last_frame, RW.FRAME_SLOT0 + RW.FRAME_STRIDE * v + 2 * slot)[0]

    def strike(self, vel: int) -> int:
        """the note by MIDI, held; -> its voice (-1: none took it)"""
        c = self.c
        c.poke(VELOCITY, b"\0" * 32)                       # (so the voice that takes the note shows)
        c.call(NOTE_ON, TRACK, NOTE, vel, SRC_MIDI, 0, NONE, NONE, NONE, NONE)
        c.periods(4)
        cells = struct.unpack(">16H", c.read(VELOCITY, 32))
        tracks = struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))
        return next((v for v in range(16) if cells[v] == vel << 8 and tracks[v] == TRACK), -1)

    def release(self) -> None:
        self.c.call(NOTE_OFF, TRACK, NOTE, SRC_MIDI)
        self.c.periods(3)

    def slide(self, v: int, slot: int, periods: int) -> list[int]:
        """a slide of SLOT from 0 to TOP on voice V as slide.c's trigger() leaves it; -> the words sent"""
        c, sw = self.c, SM.MIRROR + 0x440000 + RW.SLIDE_SIZE * v
        raw = bytearray(RW.SLIDE_SIZE)
        struct.pack_into(">HHII", raw, 0, 0, SLIDE_UNITS, 0, 0x100)
        raw[12] = slot
        struct.pack_into(">H", raw, 316, TOP)
        c.poke(MO.SRC + 2 * MO.idx(v, slot), struct.pack(">H", TOP))
        c.poke(sw, bytes(raw))
        c.poke(self.lay["sl_on"] + v, b"\x01")
        c.poke(sw, struct.pack(">H", 1))
        seen = []
        for _ in range(periods):
            c.periods(1)
            seen.append(self.sent(v, slot))
        return seen


def moved_by_stock(b: Bench) -> set[int]:
    """the slots RIFT's knobs ride whose word is not the sound's on stock WAVETONE: the sound's own velocity modulation"""
    b.pick(WAVETONE)
    slots, moved = {FM.SLOTS[r][1] for e in RD.ENGINES for r in RB.rides(e.upper())}, set()
    for vel in VELS:
        v = b.strike(vel)
        if v < 0:
            raise RuntimeError(f"WAVETONE: no voice took the note at velocity {vel}")
        moved |= {s for s in slots if b.sent(v, s) != b.sound(s)}
        b.release()
    return moved


def machine(b: Bench, e: str, moved: set[int]) -> list[str]:
    """every fault of engine E's words, as text; MOVED: moved_by_stock()"""
    d = RD.describe(e)
    label = dict(zip((FM.SLOTS[r][1] for r in RB.rides(e.upper())), (k.label for k in d.knobs)))
    bad = []
    if (ty := b.pick(d.type)) != d.type:
        return [f"the sound's type is {ty}, not {d.type}"]
    for vel in VELS:
        v = b.strike(vel)
        if v < 0:
            bad.append(f"velocity {vel}: no voice took the note")
            continue
        bad += [f"velocity {vel}: {label[s]} (slot {s}) sent {b.sent(v, s):#06x}, the sound's is {b.sound(s):#06x}"
                for s in label if s not in moved and b.sent(v, s) != b.sound(s)]
        old = RW.cells(b.c, v, LOCK)
        b.c.periods(3)
        bad += [f"velocity {vel}: a lock of {x:#06x} on slot {s} sent {b.sent(v, s):#06x}"
                for s, x in LOCK.items() if b.sent(v, s) != x]
        if vel == VELS[-1]:
            seen = b.slide(v, VEL_SLOT, SLIDE_FRAMES)
            if seen != sorted(seen) or len(set(seen)) < 8 or seen[-1] != TOP:
                bad.append(f"a slide on slot {VEL_SLOT}: {len(set(seen))} values, {seen[:3]} .. {seen[-3:]}")
        RW.restore(b.c, v, old)
        b.release()
    return bad


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--json", default=None)
    a = p.parse_args()
    b = Bench(a)
    report: dict[str, list[str]] = {}
    moved = moved_by_stock(b)
    report["wavetone"] = [f"slots {sorted(moved & set(LOCK))} differ on stock WAVETONE too"] if moved & set(LOCK) else []
    print(f"  {'FAIL' if report['wavetone'] else 'PASS'}  WAVETONE (stock): the sound's own velocity modulation moves slots {sorted(moved)}")
    for e in RD.ENGINES:
        bad = report[e] = machine(b, e, moved)
        print(f"  {'FAIL' if bad else 'PASS'}  {e}: its knobs' words at velocities {VELS}, locks and a slide"
              + "".join(f"\n        {x}" for x in bad[:8]), flush=True)
    b.pick(DRUM)
    got = []
    for vel in VELS:
        v = b.strike(vel)
        got.append(b.sent(v, VEL_SLOT) if v >= 0 else -1)
        b.release()
    report["drum"] = [] if got == [x << 8 for x in VELS] else [f"DRUM's slot {VEL_SLOT}: {got}"]
    print(f"  {'FAIL' if report['drum'] else 'PASS'}  DRUM (ours): slot {VEL_SLOT} carries the velocity: {[x >> 8 for x in got]}")
    report["harness"] = [f"halt {b.c.halt}, faults {len(b.c.faults())}"] if b.c.halt or b.c.faults() else []
    print(f"  {'FAIL' if report['harness'] else 'PASS'}  no halt, no fault {''.join(report['harness'])}")
    ok = not any(report.values())
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": ok, "bad": report}, indent=1))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
